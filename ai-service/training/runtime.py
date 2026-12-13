"""TensorFlow runtime setup: determinism, thread limits and augmentation.

TensorFlow is imported here (lazily) and only in the training path. The data
integrity checks and the strict-subset rules can be tested without loading the
training framework.
"""

from __future__ import annotations

import os
from typing import Any

from .config import TrainingConfig


def augmentation_layers(config: TrainingConfig) -> Any:
    """Build the augmentation layer stack for the given config.

    This is instantiated once outside tf.data.map() lambdas to avoid
    tf.function variable-recreation errors.
    """
    import tensorflow as tf

    # Build augmentation layers from approved AugmentationConfig fields.
    # Only use: horizontal_flip, rotation, zoom, translate, brightness, contrast.
    aug = config.augmentation
    layers = []

    if aug.horizontal_flip:
        layers.append(tf.keras.layers.RandomFlip("horizontal"))

    if aug.rotation > 0:
        layers.append(tf.keras.layers.RandomRotation(aug.rotation))

    if aug.zoom > 0:
        layers.append(tf.keras.layers.RandomZoom(aug.zoom))

    if aug.translate > 0:
        layers.append(
            tf.keras.layers.RandomTranslation(aug.translate, aug.translate)
        )

    if aug.brightness > 0:
        layers.append(tf.keras.layers.RandomBrightness(aug.brightness))

    if aug.contrast > 0:
        layers.append(tf.keras.layers.RandomContrast(aug.contrast))

    return tf.keras.Sequential(layers)


def configure_tensorflow(config: TrainingConfig) -> Any:
    """Apply seeds/threads/determinism before any model is built.

    Returns the imported ``tensorflow`` module so callers do not import it
    twice. Environment variables that must be visible at import time are set
    here; call this before other modules import TensorFlow.
    """
    os.environ.setdefault("TF_DETERMINISTIC_OPS", "1")
    os.environ.setdefault("PYTHONHASHSEED", str(config.seed))

    import tensorflow as tf

    # Apply threading configuration safely — may fail if TF already initialized.
    # This prevents RuntimeError: "Intra op parallelism cannot be modified
    # after initialization" in test environments where TF is already set up.
    # Applies the exact thread values from configuration.
    try:
        tf.config.threading.set_intra_op_parallelism_threads(config.threads.intra_op)
        tf.config.threading.set_inter_op_parallelism_threads(config.threads.inter_op)
    except (ValueError, RuntimeError):
        # TF already initialized — cannot modify parallelism threads after init;
        # best-effort only. This avoids RuntimeError in test environments.
        pass

    if config.determinism.op_determinism:
        try:
            tf.config.experimental.enable_op_determinism()
        except (ValueError, RuntimeError):
            pass
    tf.keras.utils.set_random_seed(config.seed)
    return tf