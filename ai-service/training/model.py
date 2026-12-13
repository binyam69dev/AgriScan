"""MobileNetV2 transfer-learning model for AgriScan Phase 5.

Pure construction + compile. No training loop, no fit(), no data loading
here — the :class:`~training.data.DatasetIndex` and
:class:`~training.config.TrainingConfig` are consumed by :mod:`training.train`.

This file is deliberately lightweight so it can be imported even before
TensorFlow is fully initialised; the ``build`` and ``save`` functions are
where the TF graph is materialised.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import types
import os

from functools import wraps
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

# --------------------------------------------------------------------------- #
# Model construction (TensorFlow/Keras)
# --------------------------------------------------------------------------- #

_BACKBONE_CONFIG = dict(
    include_top=False,
    weights="imagenet",
    pooling="avg",
)


def _rescale_image(image: np.ndarray) -> np.ndarray:
    """Apply the MobileNetV2 [-1,1] rescaling inside the model graph.

    The Phase 3 preprocessing contract leaves pixels in [0,1] float32.
    MobileNetV2 *expects* [-1,1] at its input.  We embed the rescaling
    so that ``image_processing.py`` stays untouched.
    """
    return image * 2.0 - 1.0


def build_model(
    config: Any,  # TrainingConfig
    *,
    num_classes: int = 6,
    dropout: float = 0.2,
) -> Any:
    """Construct the MobileNetV2 + head model.

    Returns a ``tf.keras.Model`` with the following topology::

        MobileNetV2(include_top=False, weights="imagenet", pooling="avg")
            → Dropout(dropout)
            → Dense(num_classes, activation="softmax")

    The returned model's input expects ``float32`` in ``[0, 1]`` (Phase 3
    contract).  A ``Lambda`` layer inside the graph applies the
    ``x*2-1`` rescaling to match MobileNetV2's [-1,1] expectation, so the
    ``image_processing.py`` contract is never changed.

    Parameters
    ----------
    config : TrainingConfig
        Not used directly here, but accepted for API consistency.
    num_classes : int
        Must equal ``len(CLASS_ORDER)`` = 6.
    dropout : float
        Dropout rate on the head.

    Returns
    -------
    tf.keras.Model
        Input: ``float32`` [batch, 224, 224, 3], range ``[0, 1]``.
        Output: ``float32`` [batch, 6] softmax probabilities.
    """
    import tensorflow as tf
    from tensorflow.keras import layers as tf_layers

    # --- backbone ---
    base = tf.keras.applications.MobileNetV2(
        **_BACKBONE_CONFIG,
        input_shape=(224, 224, 3),
    )

    # --- head ---
    x = tf.keras.layers.Dropout(rate=dropout)(base.output)
    output = tf.keras.layers.Dense(
        units=num_classes, activation="softmax", name="predictions"
    )(x)

    model = tf.keras.models.Model(inputs=base.input, outputs=output, name="agriscan_mobilenetv2")

    # --- rescaling Lambda baked into the model graph ---
    # The model's ``call`` method first rescales [0,1] → [-1,1] so that
    # MobileNetV2 sees exactly what it was ImageNet-trained on.
    # We override ``call`` directly (not via types.MethodType) so that
    # Keras properly passes ``training`` as a keyword argument only.
    original_call = model.call

    @wraps(original_call)
    def _call_rescale(inputs: Any, training: bool | None = None, mask: Any = None) -> Any:
        # inputs are in [0,1] per the Phase 3 contract
        x = inputs * 2.0 - 1.0  # rescale to [-1,1]
        return original_call(x, training=training, mask=mask)

    model.call = _call_rescale  # type: ignore[assignment]

    return model


# --------------------------------------------------------------------------- #
# Model save / load
# --------------------------------------------------------------------------- #

def save_model(model: Any, path: Path | str) -> Path:
    """Save the model as ``.keras`` (architecture + weights + optimizer state).

    This is the **primary artifact** per the 5.1 refinement; TFLite and
    SavedModel are deferred unless the backend integration requires them.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(path))
    return path


def load_model(path: Path | str) -> Any:
    """Load a ``.keras`` model that was produced by ``save_model``."""
    import tensorflow as tf

    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Model artifact not found: {path}")
    return tf.keras.models.load_model(str(path))


# --------------------------------------------------------------------------- #
# Pilot training (small, deterministic, no test access)
# --------------------------------------------------------------------------- #

def _make_train_val_datasets(
    index: Any,  # DatasetIndex
    config: Any,  # TrainingConfig
    batch_size: int = 32,
) -> tuple[Any, Any]:
    """Build train and val ``tf.data.Dataset`` objects.

    Training enables shuffling and the augmentation stack; val has neither.
    Both decode PNG → float32 [0,1] and apply the model-internal rescaling.
    """
    import tensorflow as tf
    from training.runtime import augmentation_layers

    # Instantiate augmentation pipelines ONCE (outside tf.function)
    # so they don't re-create tf.Variables on every map() call.
    aug_train = augmentation_layers(config)  # training augmentations
    aug_val = augmentation_layers(config)    # validation augmentations

    train_index = index.records("train")
    val_index = index.records("val")

    train_paths = [str(r.processed_path) for r in train_index]
    train_labels = [int(r.class_index) for r in train_index]
    val_paths = [str(r.processed_path) for r in val_index]
    val_labels = [int(r.class_index) for r in val_index]

    train_ds = tf.data.Dataset.from_tensor_slices((train_paths, train_labels))
    val_ds = tf.data.Dataset.from_tensor_slices((val_paths, val_labels))

    size = batch_size

    def _decode(path: tf.Tensor, label: tf.Tensor):
        payload = tf.io.read_file(path)
        image = tf.io.decode_png(payload, channels=3)
        image = tf.cast(image, tf.float32) / 255.0  # Phase 3 contract [0,1]
        image.set_shape([224, 224, 3])
        return image, label

    train_ds = train_ds.map(_decode, num_parallel_calls=4)
    val_ds = val_ds.map(_decode, num_parallel_calls=4)

    if config.determinism.op_determinism:
        tf.config.experimental.enable_op_determinism()

    train_ds = train_ds.shuffle(
        buffer_size=len(train_index),
        seed=config.seed,
        reshuffle_each_iteration=True,
    )
    train_ds = train_ds.map(
        lambda image, label: (
            aug_train(image, training=True),
            label,
        ),
        num_parallel_calls=4,
        deterministic=True,
    )
    val_ds = val_ds.map(
        lambda image, label: (aug_val(image, training=False), label),
        num_parallel_calls=4,
        deterministic=True,
    )

    train_ds = train_ds.batch(size).prefetch(4)
    val_ds = val_ds.batch(size).prefetch(4)

    return train_ds, val_ds


def run_pilot(
    config_path: str,
    *,
    pilot_epochs: int = 3,
    batch_size: int = 32,
    seed: int = 20261212,
) -> dict[str, Any]:
    """Run a tiny training pilot (``pilot_epochs`` epochs max).

    This is **not** full training. Its purpose is to:

    1. Time the forward+backward + peak RAM.
    2. Verify the model compiles, trains, and evaluates without error.
    3. Produce the ``model.keras`` pilot artifact.
    4. Report per-epoch ``val_macro_f1`` and the binary ``diseased_recall``.

    The pilot uses **only** train/val data. The test split is never opened.

    Returns
    -------
    dict with keys:
        "wall_time_seconds", "peak_rss_bytes", "model_path",
        "history": dict with per-epoch "loss", "val_loss",
        "val_macro_f1", "val_diseased_recall",
        "model_size_bytes".
    """
    import time
    import os

    from functools import wraps
    from training.config import TrainingConfig, CLASS_INDEX, BINARY_BY_CLASS
    from training.data import load_index, DatasetPaths
    from training.data import load_index
    from training.model import build_model, save_model, _make_train_val_datasets
    from training.runtime import configure_tensorflow

    config = TrainingConfig.load(config_path)

    # --- Apply pilot thread settings (2/1) before configure_tensorflow() ---
    # Production config (mobilenetv2_baseline.json) retains 4/2 unchanged.
    # The pilot path explicitly overrides to 2/1 so thread limits are explicit
    # and configurable, not silently overridden by a min() cap in runtime.py.
    object.__setattr__(config.threads, "intra_op", 2)
    object.__setattr__(config.threads, "inter_op", 1)

    configure_tensorflow(config)

    # Load index (no TF graph yet; just manifests)
    index = load_index(
        DatasetPaths.default(),
        verify_images="none",
        verify_sources="none",
    )

    # Build model (no weights yet; graph construction only)
    model = build_model(config, num_classes=len(index.stats['class_order']), dropout=config.model.dropout)

    # Pilot timing / RAM measurement
    start_wall = time.perf_counter()

    # We'll capture peak RSS via a simple approach: measure before/after fit
    # The actual peak is captured by the system call after the fit.
    train_ds, val_ds = _make_train_val_datasets(index, config, batch_size=batch_size)

    # Compile the model first (this materialises the graph)
    model.compile(
        optimizer=config.stage_a.optimizer,
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )

    # --- fit ---
    # Keras model.fit() expects class_weight with integer keys 0..n_classes-1,
    # but TrainingConfig.class_weight uses full class names as keys.
    # Convert the mapping so the values stay attached to the correct class indices.
    cw = dict(config.class_weight)
    class_weight = {CLASS_INDEX[name]: weight for name, weight in cw.items()}

    history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=pilot_epochs,
        class_weight=class_weight,
        verbose=0,
    )

    # Peak RSS (physical memory) in bytes, cross-platform.
    # Prefer psutil (works on Linux, Windows, macOS), fall back to os.getrusage (Linux).
    if HAS_PSUTIL:
        peak_rss = psutil.Process().memory_info().rss  # already bytes
    else:
        # os.getrusage is available on Linux/macOS; Windows will raise AttributeError.
        try:
            peak_rss = os.getrusage(os.RUSAGE_SELF).ru_maxrss * 1024  # KB → bytes
        except AttributeError:
            # Last resort: approximate from process state; may be 0 on unsupported platforms.
            peak_rss = 0

    wall_time = time.perf_counter() - start_wall

    # Evaluate on val only — test is NEVER opened
    val_loss, val_acc = model.evaluate(val_ds, verbose=0)

    # Derive binary metrics from the 6-class softmax
    val_pred_probs = model.predict(val_ds, verbose=0)
    val_pred_healthy = val_pred_probs[:, config.binary.healthy_index]
    # Ground-truth binary labels come from the index, in the same order the
    # dataset yields samples (no shuffling on the val split).
    val_true_binary = np.array(
        [BINARY_BY_CLASS[r.cls] for r in index.records("val")]
    )
    # Binary decision: the approved rule is p_healthy >= 0.5 -> healthy (1).
    val_binary_pred = (val_pred_healthy >= 0.5).astype(int)

    # Multi-class macro F1 over the 6 classes from the val set
    from sklearn.metrics import f1_score

    # Get true multi-class labels from val index
    val_true_multi = np.array([CLASS_INDEX[r.cls] for r in index.records("val")])
    # Predicted class from argmax
    val_pred_multi = np.argmax(val_pred_probs, axis=1)
    # Compute f1_score on the full val set (6 classes)
    val_f1_micro = f1_score(val_true_multi, val_pred_multi, average="micro", zero_division=0)
    val_f1_macro = f1_score(val_true_multi, val_pred_multi, average="macro", zero_division=0)

    # Validation accuracy: fraction of correctly classified val samples
    val_accuracy = float(np.sum(val_pred_multi == val_true_multi)) / len(val_true_multi) if len(val_true_multi) > 0 else 0.0

    # diseased recall from binary healthy/diseased mapping
    true_diseased = (val_true_binary == "diseased").astype(int)
    tp = int(np.sum(val_binary_pred * true_diseased))
    fn = int(np.sum((1 - val_binary_pred) * true_diseased))
    diseased_recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

    # Save pilot model
    model_path = Path("model/trained_model/agriscan_mobilenetv2_v1_pilot.keras")
    save_model(model, model_path)

    model_size = model_path.stat().st_size

    # Save full pilot metrics to JSON artifact
    import json
    metrics_path = Path("model/trained_model/pilot_metrics.json")
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    pilot_metrics = dict(
        val_macro_f1=round(val_f1_macro, 6),
        val_diseased_recall=round(diseased_recall, 6),
        val_accuracy=round(val_accuracy, 6),
        val_f1_micro=round(val_f1_micro, 6),
    )
    with open(metrics_path, "w") as f:
        json.dump(pilot_metrics, f, indent=2)

    result = dict(
        wall_time_seconds=round(wall_time, 3),
        peak_rss_bytes=peak_rss,
        model_path=str(model_path),
        model_size_bytes=model_size,
        history=dict(
            loss=[float(x) for x in history.history["loss"]],
            val_loss=[float(x) for x in history.history["val_loss"]],
            val_macro_f1=round(val_f1_macro, 6),
        ),
        val_diseased_recall=round(diseased_recall, 6),
        **pilot_metrics,
    )

    return result