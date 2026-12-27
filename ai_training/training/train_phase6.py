"""
Phase 6 Training Script - Production Training
Performs CPU training of MobileNetV2 on the accepted seed-42 split.

This script implements the approved Phase 6 training configuration:
- MobileNetV2 alpha=1.0, backbone frozen
- Classification head: GlobalAveragePooling2D -> Dropout(0.2) -> Dense(6, softmax)
- Adam optimizer, lr=0.0001, batch_size=32, max_epochs=50
- ReduceLROnPlateau, EarlyStopping (val_loss, patience=10)
- Categorical cross-entropy loss
- No data augmentation applied (see Deviation 1 in FINAL_PHASE_6_DECISION_PACKAGE.md)
- Class weights computed from accepted training counts
- Deterministic: seed 42, deterministic operations enabled

Read-only with respect to accepted dataset artifacts.
No images, labels, or splits are modified.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models
from PIL import Image

from ai_training.training.acceptance_criteria import evaluate_acceptance

REPO_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = REPO_ROOT / "ai_training" / "dataset"
CONFIG_PATH = REPO_ROOT / "ai_training" / "training" / "config.json"
MODEL_DIR = REPO_ROOT / "models"
LOG_DIR = REPO_ROOT / "logs"

CLASS_NAMES = [
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
    "healthy",
]


def setup_deterministic_environment(seed: int = 42) -> None:
    """Set random seeds and enable deterministic operations."""
    os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
    os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

    tf.keras.utils.set_random_seed(seed)
    np.random.seed(seed)

    # Enable deterministic operations
    tf.config.experimental.enable_op_determinism()


def load_accepted_split() -> dict:
    """Load accepted seed-42 split manifest."""
    split_path = DATASET_DIR / "split_manifest.json"
    with open(split_path, "r") as f:
        return json.load(f)


def load_images(
    file_list: list, max_per_class: int | None = None
) -> tuple[tf.data.Dataset, list[int]]:
    """Load images lazily using tf.data.Dataset.

    Images are loaded and preprocessed on-the-fly during training,
    avoiding loading all images into memory at once.

    Returns:
        A tuple of (tf.data.Dataset, list[int]) where the dataset yields
        (image_tensor, label_int) pairs and labels is the list of class indices.
    """
    # Filter files by class and max_per_class
    filtered_files = []
    filtered_labels = []
    class_counts = {c: 0 for c in CLASS_NAMES}

    if max_per_class is None:
        max_per_class = float("inf")

    for fp in file_list:
        parts = fp.replace("\\", "/").split("/")
        if len(parts) < 3:
            continue
        class_name = parts[-2]

        if class_name not in CLASS_NAMES:
            continue
        if class_counts[class_name] >= max_per_class:
            continue

        full_path = REPO_ROOT / fp
        if not full_path.exists():
            continue

        filtered_files.append(str(full_path))
        filtered_labels.append(CLASS_NAMES.index(class_name))
        class_counts[class_name] += 1

    # Create tf.data.Dataset
    file_tensor = tf.constant(filtered_files, dtype=tf.string)
    label_tensor = tf.constant(filtered_labels, dtype=tf.int32)

    dataset = tf.data.Dataset.from_tensor_slices((file_tensor, label_tensor))
    dataset = dataset.map(
        lambda f, l: _load_and_preprocess_image(f, l),
        num_parallel_calls=tf.data.AUTOTUNE,
    )

    return dataset, filtered_labels


def _load_and_preprocess_image(filepath: str, label: int) -> tuple[tf.Tensor, tf.Tensor]:
    """Load, decode, resize, and normalize a single image on-the-fly."""
    img = tf.io.read_file(filepath)
    img = tf.io.decode_jpeg(img, channels=3)
    img = tf.image.resize(img, [224, 224])
    img = tf.cast(img, tf.float32) / 255.0
    label = tf.cast(label, tf.int32)
    label_one_hot = tf.one_hot(label, depth=6)
    return img, label_one_hot


def compute_class_weights(
    labels: list[int], class_names: list[str]
) -> dict[int, float]:
    """Compute class weights from training labels."""
    from collections import Counter

    label_counts = Counter(labels)
    total = len(labels)
    n_classes = len(class_names)

    weights = {}
    for class_idx, class_name in enumerate(class_names):
        count = label_counts.get(class_idx, 0)
        if count == 0:
            weights[class_idx] = 1.0
        else:
            weights[class_idx] = total / (n_classes * count)

    return weights


def create_model() -> keras.Model:
    """Create MobileNetV2 model with frozen backbone and classification head."""
    backbone = tf.keras.applications.MobileNetV2(
        input_shape=(224, 224, 3),
        alpha=1.0,
        include_top=False,
        weights="imagenet",
    )
    backbone.trainable = False

    inputs = keras.Input(shape=(224, 224, 3))
    x = backbone(inputs, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.2)(x)
    outputs = layers.Dense(6, activation="softmax")(x)
    model = keras.Model(inputs, outputs)

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.0001),
        loss="categorical_crossentropy",
        metrics=[
            "accuracy",
            tf.keras.metrics.Precision(name="precision"),
            tf.keras.metrics.Recall(name="recall"),
        ],
    )
    return model


def train_model(
    config_path: str = "ai_training/training/config.json",
    split_manifest_path: str = "ai_training/dataset/split_manifest.json",
    model_dir: str = "models",
    log_dir: str = "logs",
) -> dict:
    """Run a single training run with fixed seed and deterministic operations."""
    # Load configuration
    config_path = REPO_ROOT / config_path
    with open(config_path, "r") as f:
        config = json.load(f)

    training_cfg = config["training"]
    dataset_cfg = config["dataset"]
    model_cfg = config["model"]

    # Set up deterministic environment
    setup_deterministic_environment(seed=config["training"]["random_seed"])

    # Load accepted split
    split = load_accepted_split()
    train_files = split["splits"]["train"]["files"]
    val_files = split["splits"]["validation"]["files"]
    test_files = split["splits"]["test"]["files"]

    print(f"Loading {len(train_files)} train, {len(val_files)} validation, {len(test_files)} test images...")

    # Load data as tf.data.Dataset (lazy loading)
    X_train, y_train = load_images(train_files)
    X_val, y_val = load_images(val_files)
    X_test, y_test = load_images(test_files)

    # Batch the datasets
    BATCH_SIZE = training_cfg["batch_size"]
    X_train = X_train.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    X_val = X_val.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    X_test = X_test.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)

    # Compute class weights from label lists
    class_weights = compute_class_weights(y_train, CLASS_NAMES)
    print(f"Class weights: {class_weights}")

    # Create model
    model = create_model()
    model.summary()

    # Callbacks
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    checkpoint_path = MODEL_DIR / "best_model.keras"
    checkpoint_callback = keras.callbacks.ModelCheckpoint(
        filepath=str(checkpoint_path),
        monitor="val_loss",
        save_best_only=True,
        save_weights_only=False,
        verbose=1,
    )

    early_stopping = keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=training_cfg["early_stopping"]["patience"],
        restore_best_weights=training_cfg["early_stopping"]["restore_best_weights"],
        verbose=1,
    )

    lr_schedule = keras.callbacks.ReduceLROnPlateau(
        monitor=training_cfg["lr_schedule_params"]["monitor"],
        factor=training_cfg["lr_schedule_params"]["factor"],
        patience=training_cfg["lr_schedule_params"]["patience"],
        min_lr=training_cfg["lr_schedule_params"]["min_lr"],
        verbose=1,
    )

    tensorboard_callback = keras.callbacks.TensorBoard(
        log_dir=str(LOG_DIR),
        histogram_freq=1,
    )

    # Train
    print(f"\nTraining for {training_cfg['max_epochs']} epochs with batch_size={training_cfg['batch_size']}...")
    train_start = time.time()
    history = model.fit(
        X_train,
        validation_data=X_val,
        epochs=training_cfg["max_epochs"],
        class_weight=class_weights,
        callbacks=[checkpoint_callback, early_stopping, lr_schedule, tensorboard_callback],
        verbose=1,
    )
    train_time = time.time() - train_start

    # Evaluate on test set
    val_start = time.time()
    test_loss, test_acc, test_prec, test_rec = model.evaluate(X_test, verbose=0)
    val_time = time.time() - val_start

    # Get probability vectors for Brier score computation
    probabilities = model.predict(X_test, verbose=0)
    predictions = np.argmax(probabilities, axis=1)
    true_labels_list = [int(l) for l in y_test]

    # Compute per-class F1 scores from predictions and true labels
    per_class_f1 = {}
    true_labels_arr = np.array(true_labels_list)
    for class_idx, class_name in enumerate(CLASS_NAMES):
        tp = int(np.sum((predictions == class_idx) & (true_labels_arr == class_idx)))
        fp = int(np.sum((predictions == class_idx) & (true_labels_arr != class_idx)))
        fn = int(np.sum((predictions != class_idx) & (true_labels_arr == class_idx)))
        if tp + fp == 0 or tp + fn == 0:
            per_class_f1[class_name] = 0.0
        else:
            precision = tp / (tp + fp)
            recall = tp / (tp + fn)
            if precision + recall == 0:
                per_class_f1[class_name] = 0.0
            else:
                per_class_f1[class_name] = 2 * precision * recall / (precision + recall)

    # Compute model hash for reproducibility
    model_hash = compute_model_hash(model)

    # Evaluate acceptance criteria
    results = evaluate_acceptance(
        per_class_f1=per_class_f1,
        total_correct=int(np.sum(predictions == true_labels_arr)),
        total_samples=len(true_labels_list),
        probabilities=probabilities.tolist(),
        true_labels=true_labels_list,
        expected_classes=CLASS_NAMES,
    )

    # Merge training metadata into results
    results.update({
        "seed": config["training"]["random_seed"],
        "epochs": training_cfg["max_epochs"],
        "epochs_completed": len(history.history["loss"]),
        "train_samples": len(y_train),
        "val_samples": len(y_val),
        "test_samples": len(y_test),
        "train_time_seconds": train_time,
        "val_time_seconds": val_time,
        "final_train_loss": float(history.history["loss"][-1]),
        "final_train_acc": float(history.history["accuracy"][-1]),
        "final_val_loss": float(history.history["val_loss"][-1]),
        "final_val_acc": float(history.history["val_accuracy"][-1]),
        "final_test_loss": float(test_loss),
        "final_test_acc": float(test_acc),
        "final_test_precision": float(test_prec),
        "final_test_recall": float(test_rec),
        "model_hash": model_hash,
        "model_path": str(checkpoint_path),
        "config_path": str(CONFIG_PATH),
    })

    # Save results
    results_path = MODEL_DIR / "training_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n{'=' * 70}")
    print("TRAINING COMPLETE")
    print(f"{'=' * 70}")
    print(f"  Training time: {train_time:.2f} seconds")
    print(f"  Validation time: {val_time:.2f} seconds")
    print(f"  Epochs completed: {len(history.history['loss'])}")
    print(f"  Final train loss: {results['final_train_loss']:.4f}")
    print(f"  Final train acc: {results['final_train_acc']:.4f}")
    print(f"  Final val loss: {results['final_val_loss']:.4f}")
    print(f"  Final val acc: {results['final_val_acc']:.4f}")
    print(f"  Final test loss: {results['final_test_loss']:.4f}")
    print(f"  Final test acc: {results['final_test_acc']:.4f}")
    print(f"  Model saved to: {checkpoint_path}")
    print(f"  Results saved to: {results_path}")

    return results


def compute_model_hash(model: keras.Model) -> str:
    """Compute SHA-256 of model weights for reproducibility check."""
    hasher = hashlib.sha256()
    weights = model.get_weights()
    for w in weights:
        hasher.update(w.tobytes())
    return hasher.hexdigest()


if __name__ == "__main__":
    results = train_model()
    print(f"\nFinal test accuracy: {results['final_test_acc']:.4f}")
    print(f"Final test loss: {results['final_test_loss']:.4f}")
    print(f"Model hash: {results['model_hash'][:16]}...")
