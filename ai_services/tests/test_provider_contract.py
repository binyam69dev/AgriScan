"""Provider interface contract tests.

Tests that both MockProvider and KerasProvider implement the same
AIProvider interface and return valid six-class probability mappings.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_services.errors import InvalidProviderOutputError, ProviderUnavailableError
from ai_services.models import validate_probabilities
from ai_services.providers.base import AIProvider
from ai_services.providers.keras_provider import KerasProvider
from ai_services.providers.mock_provider import MockProvider

ALL_CLASSES = (
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
    "healthy",
)


def test_mock_provider_implements_ai_provider_interface():
    provider = MockProvider()
    assert isinstance(provider, AIProvider)
    assert provider.provider_id == "mock"


def test_keras_provider_implements_ai_provider_interface():
    provider = KerasProvider()
    assert isinstance(provider, AIProvider)
    assert provider.provider_id == "keras"


def test_mock_provider_returns_six_class_probabilities():
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result = MockProvider().predict(tensor)
    assert set(result.keys()) == set(ALL_CLASSES)
    for cls in ALL_CLASSES:
        assert isinstance(result[cls], float)
        assert result[cls] >= 0.0
        assert result[cls] <= 1.0
    assert abs(sum(result.values()) - 1.0) <= 1e-6


def test_keras_provider_is_unavailable_placeholder():
    provider = KerasProvider()
    assert provider.provider_id == "keras"
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    with pytest.raises(ProviderUnavailableError, match="unavailable"):
        provider.predict(tensor)


def test_validate_probabilities_accepts_valid_distribution():
    probs = {
        "Bacterial_spot": 0.05,
        "Early_blight": 0.05,
        "Late_blight": 0.05,
        "Leaf_Mold": 0.05,
        "Septoria_leaf_spot": 0.05,
        "healthy": 0.75,
    }
    result = validate_probabilities(probs)
    assert result["healthy"] == 0.75


def test_validate_probabilities_rejects_missing_key():
    probs = {
        "Early_blight": 0.2,
        "Late_blight": 0.2,
        "Leaf_Mold": 0.2,
        "Septoria_leaf_spot": 0.2,
        "healthy": 0.2,
    }
    with pytest.raises(InvalidProviderOutputError, match="missing class key"):
        validate_probabilities(probs)


def test_validate_probabilities_rejects_extra_key():
    probs = {
        "Bacterial_spot": 0.1,
        "Early_blight": 0.1,
        "Late_blight": 0.1,
        "Leaf_Mold": 0.1,
        "Septoria_leaf_spot": 0.1,
        "healthy": 0.5,
        "Target_Spot": 0.0,
    }
    with pytest.raises(InvalidProviderOutputError, match="extra class key"):
        validate_probabilities(probs)


def test_validate_probabilities_rejects_misspelled_key():
    probs = {
        "Bacterial_spot": 0.1,
        "Early_blight": 0.1,
        "Late_blight": 0.1,
        "Leaf_Mold": 0.1,
        "Septoria_leaf_spot": 0.1,
        "health": 0.5,
    }
    with pytest.raises(InvalidProviderOutputError, match="missing class key"):
        validate_probabilities(probs)


def test_validate_probabilities_rejects_boolean_value():
    probs = {
        "Bacterial_spot": 0.1,
        "Early_blight": 0.1,
        "Late_blight": 0.1,
        "Leaf_Mold": 0.1,
        "Septoria_leaf_spot": 0.1,
        "healthy": True,
    }
    with pytest.raises(InvalidProviderOutputError, match="must be a numeric value"):
        validate_probabilities(probs)


def test_validate_probabilities_rejects_nan():
    probs = {
        "Bacterial_spot": 0.1,
        "Early_blight": 0.1,
        "Late_blight": 0.1,
        "Leaf_Mold": 0.1,
        "Septoria_leaf_spot": 0.1,
        "healthy": float("nan"),
    }
    with pytest.raises(InvalidProviderOutputError, match="must be finite"):
        validate_probabilities(probs)


def test_validate_probabilities_rejects_infinity():
    probs = {
        "Bacterial_spot": 0.1,
        "Early_blight": 0.1,
        "Late_blight": 0.1,
        "Leaf_Mold": 0.1,
        "Septoria_leaf_spot": 0.1,
        "healthy": float("inf"),
    }
    with pytest.raises(InvalidProviderOutputError, match="must be finite"):
        validate_probabilities(probs)


def test_validate_probabilities_rejects_negative_value():
    probs = {
        "Bacterial_spot": -0.1,
        "Early_blight": 0.2,
        "Late_blight": 0.2,
        "Leaf_Mold": 0.2,
        "Septoria_leaf_spot": 0.2,
        "healthy": 0.5,
    }
    with pytest.raises(InvalidProviderOutputError, match="must be in \\[0.0, 1.0\\]"):
        validate_probabilities(probs)


def test_validate_probabilities_rejects_above_one():
    probs = {
        "Bacterial_spot": 1.5,
        "Early_blight": 0.0,
        "Late_blight": 0.0,
        "Leaf_Mold": 0.0,
        "Septoria_leaf_spot": 0.0,
        "healthy": 0.0,
    }
    with pytest.raises(InvalidProviderOutputError, match="must be in \\[0.0, 1.0\\]"):
        validate_probabilities(probs)


def test_validate_probabilities_rejects_sum_outside_tolerance():
    probs = {
        "Bacterial_spot": 0.2,
        "Early_blight": 0.2,
        "Late_blight": 0.2,
        "Leaf_Mold": 0.2,
        "Septoria_leaf_spot": 0.2,
        "healthy": 0.1,
    }
    with pytest.raises(InvalidProviderOutputError, match="probabilities sum to"):
        validate_probabilities(probs)


def test_validate_probabilities_accepts_tolerance_boundary():
    probs = {
        "Bacterial_spot": 0.1666666,
        "Early_blight": 0.1666667,
        "Late_blight": 0.1666667,
        "Leaf_Mold": 0.1666666,
        "Septoria_leaf_spot": 0.1666667,
        "healthy": 0.1666667,
    }
    result = validate_probabilities(probs)
    assert abs(sum(result.values()) - 1.0) <= 1e-6


def test_validate_probabilities_rejects_non_dict():
    with pytest.raises(InvalidProviderOutputError, match="must be a mapping"):
        validate_probabilities([0.1, 0.1, 0.1, 0.1, 0.1, 0.5])
