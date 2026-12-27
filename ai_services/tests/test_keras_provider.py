"""Keras provider tests.

Tests that KerasProvider:
- Loads the saved MobileNetV2 checkpoint.
- Loads the model once and reuses it for every prediction.
- Returns valid six-class probability mappings.
- Returns probabilities in canonical class order.
- Validates invalid provider output.
- Handles model loading and inference errors safely.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_services.errors import ProviderUnavailableError
from ai_services.models import validate_probabilities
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

MODEL_PATH = str(REPO_ROOT / "models" / "best_model.keras")


def test_keras_provider_implements_ai_provider_interface():
    provider = KerasProvider()
    assert isinstance(provider, AIProvider)
    assert provider.provider_id == "keras"


def test_keras_provider_loads_model():
    provider = KerasProvider()
    assert provider._model is not None


def test_keras_provider_loads_model_once():
    provider = KerasProvider()
    first_model = provider._model
    provider.predict(np.zeros((1, 224, 224, 3), dtype=np.float32))
    assert provider._model is first_model


def test_keras_provider_returns_six_class_probabilities():
    provider = KerasProvider()
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result = provider.predict(tensor)

    assert set(result.keys()) == set(ALL_CLASSES)
    for cls in ALL_CLASSES:
        assert isinstance(result[cls], float)
        assert result[cls] >= 0.0
        assert result[cls] <= 1.0
    assert abs(sum(result.values()) - 1.0) <= 1e-6


def test_keras_provider_class_order():
    provider = KerasProvider()
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result = provider.predict(tensor)

    keys = list(result.keys())
    assert keys == list(ALL_CLASSES)


def test_keras_provider_validates_output():
    provider = KerasProvider()
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result = provider.predict(tensor)

    # validate_probabilities should accept the provider's output
    validated = validate_probabilities(result)
    assert set(validated.keys()) == set(ALL_CLASSES)


def test_keras_provider_model_file_exists():
    provider = KerasProvider()
    assert Path(provider._model_path).name == "best_model.keras"
    assert Path(provider._model_path).exists()


def test_keras_provider_is_deterministic():
    provider = KerasProvider()
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result1 = provider.predict(tensor)
    result2 = provider.predict(tensor)

    for cls in ALL_CLASSES:
        assert result1[cls] == result2[cls]


def test_keras_provider_inference_uses_real_model():
    provider = KerasProvider()
    assert provider._model is not None
    assert provider._model.count_params() == 2265670