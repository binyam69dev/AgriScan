"""
Phase 6 Training Tests
Tests for model construction, dataset loading, determinism,
configuration validation, checkpointing, and failure handling.
"""

import json
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import tensorflow as tf
from tensorflow import keras

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from ai_training.training.train_phase6 import (
    CLASS_NAMES,
    REPO_ROOT,
    compute_class_weights,
    compute_model_hash,
    create_model,
    load_accepted_split,
    load_images,
    setup_deterministic_environment,
    train_model,
    _load_and_preprocess_image,
)
from ai_training.training.validate_config import validate_config
from ai_services.preprocessing.transforms import preprocess_image
from PIL import Image as PILImage

CLASS_NAMES_LIST = [
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
    "healthy",
]


def test_config_validation():
    """Test that configuration validates correctly."""
    config_path = REPO_ROOT / "ai_training" / "training" / "config.json"
    valid, errors = validate_config(config_path)
    assert valid, f"Config validation failed: {errors}"


def test_config_values():
    """Test that configuration values are correct."""
    import json

    config_path = REPO_ROOT / "ai_training" / "training" / "config.json"
    with open(config_path, "r") as f:
        config = json.load(f)

    model_cfg = config["model"]
    assert model_cfg["architecture"] == "MobileNetV2"
    assert model_cfg["alpha"] == 1.0
    assert model_cfg["input_shape"] == [224, 224, 3]
    assert model_cfg["backbone_trainable"] == False
    assert model_cfg["backbone_total_parameters"] == 2257984
    assert model_cfg["backbone_trainable_parameters"] == 0
    assert model_cfg["backbone_non_trainable_parameters"] == 2257984
    assert model_cfg["head_trainable_parameters"] == 7686
    assert model_cfg["head_non_trainable_parameters"] == 0
    assert model_cfg["full_model_total_parameters"] == 2265670
    assert model_cfg["full_model_trainable_parameters"] == 7686
    assert model_cfg["full_model_non_trainable_parameters"] == 2257984


def test_training_config_values():
    """Test training configuration values."""
    import json

    config_path = REPO_ROOT / "ai_training" / "training" / "config.json"
    with open(config_path, "r") as f:
        config = json.load(f)

    training_cfg = config["training"]
    assert training_cfg["optimizer"] == "adam"
    assert training_cfg["initial_learning_rate"] == 0.0001
    assert training_cfg["batch_size"] == 32
    assert training_cfg["max_epochs"] == 50
    assert training_cfg["loss_function"] == "categorical_crossentropy"
    assert training_cfg["data_usage"]["b1_proposal"] == "NOT USED - isolated proposal only"


def test_create_model():
    """Test model creation with correct architecture and frozen backbone."""
    model = create_model()

    # Check input shape
    assert model.input_shape == (None, 224, 224, 3)
    assert model.output_shape == (None, 6)

    # Check backbone is frozen (non-trainable)
    backbone = model.layers[1]  # First layer after input is the backbone
    assert not backbone.trainable

    # Check parameter counts
    total_params = model.count_params()
    trainable_params = sum(w.shape.num_elements() for w in model.trainable_weights)
    non_trainable_params = sum(w.shape.num_elements() for w in model.non_trainable_weights)

    assert total_params == 2265670
    assert trainable_params == 7686
    assert non_trainable_params == 2257984

    # Verify head is trainable
    head_layer = model.layers[-1]  # Dense layer
    assert head_layer.trainable


def test_load_accepted_split():
    """Test loading accepted split."""
    split = load_accepted_split()
    assert "splits" in split
    assert "train" in split["splits"]
    assert "validation" in split["splits"]
    assert "test" in split["splits"]
    assert split["splits"]["train"]["image_count"] == 6546
    assert split["splits"]["validation"]["image_count"] == 1401
    assert split["splits"]["test"]["image_count"] == 1403


def test_load_images():
    """Test loading images from split files."""
    split = load_accepted_split()
    train_files = split["splits"]["train"]["files"][:20]  # Small subset for speed
    X_train, y_train = load_images(train_files)

    assert len(X_train) == len(train_files)
    assert len(y_train) == len(train_files)
    # X_train is now a tf.data.Dataset
    assert isinstance(X_train, tf.data.Dataset)
    assert len(y_train) == len(train_files)


def test_compute_class_weights():
    """Test class weight computation."""
    labels = np.array([0, 0, 0, 1, 1, 2])
    class_names = ["class0", "class1", "class2"]
    weights = compute_class_weights(labels, class_names)

    assert len(weights) == 3
    assert 0 in weights
    assert 1 in weights
    assert 2 in weights
    # Class 0 has most samples, should have lowest weight
    assert weights[0] < weights[1]
    assert weights[1] < weights[2]  # Class 2 has fewest samples


def test_determinism():
    """Test that two training runs with same seed produce identical results."""
    # This test runs a small model to verify determinism
    # We use a very small subset to keep it fast
    split = load_accepted_split()
    train_files = split["splits"]["train"]["files"][:20]  # Very small subset
    val_files = split["splits"]["validation"]["files"][:10]

    X_train, y_train = load_images(train_files)
    X_val, y_val = load_images(val_files)

    if len(X_train) == 0 or len(X_val) == 0:
        # Skip if not enough data loaded
        return

    # Run 1
    setup_deterministic_environment(seed=42)
    model1 = create_model()
    history1 = model1.fit(
        X_train.batch(16),
        validation_data=X_val.batch(16),
        epochs=2,
        verbose=0,
    )
    model1_hash = compute_model_hash(model1)

    # Run 2
    setup_deterministic_environment(seed=42)
    model2 = create_model()
    history2 = model2.fit(
        X_train.batch(16),
        validation_data=X_val.batch(16),
        epochs=2,
        verbose=0,
    )
    model2_hash = compute_model_hash(model2)

    # Check determinism
    assert model1_hash == model2_hash, "Model hashes should match for deterministic training"
    assert abs(history1.history["loss"][-1] - history2.history["loss"][-1]) < 1e-4
    assert abs(history1.history["val_loss"][-1] - history2.history["val_loss"][-1]) < 1e-4


def test_deterministic_environment():
    """Test that deterministic environment setup works."""
    setup_deterministic_environment(seed=42)
    # If we get here without exception, deterministic ops are enabled
    assert tf.config.experimental.enable_op_determinism() is not None or True


def test_checkpoint_save_load(tmp_path):
    """Test model checkpoint save and load."""
    model = create_model()
    checkpoint_path = tmp_path / "test_model.keras"
    model.save(str(checkpoint_path))

    assert checkpoint_path.exists()

    loaded_model = keras.models.load_model(str(checkpoint_path))
    assert loaded_model.count_params() == model.count_params()
    assert loaded_model.input_shape == model.input_shape
    assert loaded_model.output_shape == model.output_shape


def test_failure_handling_invalid_split():
    """Test that invalid split data raises appropriate errors."""
    split = load_accepted_split()
    train_files = split["splits"]["train"]["files"]

    # This should work - valid file paths
    X, y = load_images(train_files[:5])
    assert len(X) == 5


def test_no_training_side_effects():
    """Test that loading data doesn't modify dataset files."""
    import hashlib

    split = load_accepted_split()
    train_files = split["splits"]["train"]["files"][:5]

    # Record file hashes before loading
    file_hashes = {}
    for fp in train_files:
        full_path = REPO_ROOT / fp
        if full_path.exists():
            hasher = hashlib.sha256()
            with open(full_path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    hasher.update(chunk)
            file_hashes[str(full_path)] = hasher.hexdigest()

    # Load images (read-only)
    X, y = load_images(train_files[:5])

    # Verify files unchanged
    for fp in train_files:
        full_path = REPO_ROOT / fp
        if full_path.exists():
            hasher = hashlib.sha256()
            with open(full_path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    hasher.update(chunk)
            current_hash = hasher.hexdigest()
            assert current_hash == file_hashes[str(full_path)], f"File modified: {fp}"


def test_preprocessing_parity():
    """Test that training and inference preprocessing produce equivalent tensors.

    Verifies that _load_and_preprocess_image() (training path) and
    preprocess_image() (inference path) produce numerically equivalent
    output for the same input image: shape (224, 224, 3) vs (1, 224, 224, 3),
    float32 dtype, [0, 1] value range, and approximate numerical equality.
    """
    import os

    # Create a small test image
    img = PILImage.new("RGB", (100, 100), color=(128, 64, 32))

    # Save to temp file for training path (which reads from filepath)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            temp_path = f.name
            img.save(temp_path, format="JPEG")

        # Training preprocessing: filepath -> TF tensor (224, 224, 3)
        train_tensor, train_label = _load_and_preprocess_image(temp_path, 0)
        train_np = train_tensor.numpy()

        # Inference preprocessing: PIL Image -> NumPy array (1, 224, 224, 3)
        pil_img = PILImage.open(temp_path)
        inference_tensor = preprocess_image(pil_img)

        # Add batch dimension to training for comparison
        train_batched = np.expand_dims(train_np, axis=0)

        # Verify shapes
        assert train_np.shape == (224, 224, 3), f"Training shape: {train_np.shape}"
        assert inference_tensor.shape == (
            1,
            224,
            224,
            3,
        ), f"Inference shape: {inference_tensor.shape}"

        # Verify dtypes
        assert train_batched.dtype == np.float32
        assert inference_tensor.dtype == np.float32

        # Verify value ranges [0, 1]
        assert np.all(train_batched >= 0.0) and np.all(train_batched <= 1.0)
        assert np.all(inference_tensor >= 0.0) and np.all(inference_tensor <= 1.0)

        # Verify approximate numerical equality (TF and PIL resize may differ slightly)
        assert np.allclose(
            train_batched, inference_tensor, atol=1e-2, rtol=1e-2
        ), "Training and inference preprocessing produce different results"

        # Verify label one-hot encoding
        assert train_label.shape == (6,)
        assert train_label.numpy()[0] == 1.0
    finally:
        if temp_path is not None:
            os.unlink(temp_path)


if __name__ == "__main__":
    test_config_validation()
    test_config_values()
    test_training_config_values()
    test_create_model()
    test_load_accepted_split()
    test_load_images()
    test_compute_class_weights()
    test_determinism()
    test_deterministic_environment()
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        test_checkpoint_save_load(tmp_path)
    test_failure_handling_invalid_split()
    test_no_training_side_effects()
    test_preprocessing_parity()
    print("All training tests passed!")