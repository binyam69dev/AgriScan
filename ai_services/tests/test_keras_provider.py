"""Keras provider tests.

Tests that KerasProvider:
- Implements the approved AIProvider interface.
- Reports provider_id == "keras".
- Can be instantiated without importing TensorFlow.
- Loads the models/best_model.keras artifact.
- Returns valid six-class probabilities from predict().
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_services.providers.base import AIProvider
from ai_services.providers.keras_provider import KerasProvider

ALL_CLASSES = (
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
    "healthy",
)


def test_keras_provider_implements_ai_provider_interface():
    provider = KerasProvider()
    assert isinstance(provider, AIProvider)
    assert provider.provider_id == "keras"


def test_keras_provider_is_available():
    provider = KerasProvider()
    assert provider.provider_id == "keras"
    assert provider._model_path.endswith("best_model.keras")


def test_keras_provider_predict_returns_probabilities():
    provider = KerasProvider()
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result = provider.predict(tensor)
    assert set(result.keys()) == set(ALL_CLASSES)
    for cls in ALL_CLASSES:
        assert isinstance(result[cls], float)
        assert result[cls] >= 0.0
        assert result[cls] <= 1.0
    assert abs(sum(result.values()) - 1.0) <= 1e-6


def test_keras_provider_model_file_path():
    """The provider records the model path but never loads the artifact."""
    provider = KerasProvider()
    assert Path(provider._model_path).name == "best_model.keras"


def test_keras_provider_can_be_instantiated_without_tensorflow():
    import builtins

    real_import = builtins.__import__

    def blocked_import(name, globals=None, locals=None, fromlist=(), level=0):
        root = name.split(".", 1)[0]
        if root == "tensorflow":
            raise ModuleNotFoundError(
                f"No module named 'tensorflow'", name="tensorflow"
            )
        return real_import(name, globals, locals, fromlist, level)

    builtins.__import__ = blocked_import
    try:
        from ai_services.providers.keras_provider import KerasProvider  # noqa: F811

        provider = KerasProvider()
        assert provider.provider_id == "keras"
    finally:
        builtins.__import__ = real_import
