"""Deterministic mock provider tests.

Tests that MockProvider:
- Returns valid six-class probability mappings.
- Is deterministic for identical inputs.
- Has provider_id == "mock".
- Must not depend on TensorFlow or a trained model.
- Must satisfy the approved provider interface.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_services.config import DEFAULT_MOCK_P_HEALTHY
from ai_services.providers.mock_provider import MockProvider

ALL_CLASSES = (
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
    "healthy",
)
DISEASE_CLASSES = ALL_CLASSES[:-1]


def test_mock_provider_id():
    provider = MockProvider()
    assert provider.provider_id == "mock"


def test_mock_provider_returns_valid_distribution():
    provider = MockProvider()
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result = provider.predict(tensor)

    assert set(result.keys()) == set(ALL_CLASSES)
    for cls in ALL_CLASSES:
        assert isinstance(result[cls], float)
        assert result[cls] >= 0.0
        assert result[cls] <= 1.0
    assert abs(sum(result.values()) - 1.0) <= 1e-6


def test_mock_provider_is_deterministic():
    provider = MockProvider()
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result1 = provider.predict(tensor)
    result2 = provider.predict(tensor)
    assert result1 == result2


def test_mock_provider_default_p_healthy():
    provider = MockProvider()
    assert provider._p_healthy == DEFAULT_MOCK_P_HEALTHY


def test_mock_provider_disease_probabilities_sum_to_one_minus_healthy():
    provider = MockProvider()
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result = provider.predict(tensor)

    disease_sum = sum(result[cls] for cls in DISEASE_CLASSES)
    assert abs(disease_sum + result["healthy"] - 1.0) <= 1e-6


def test_mock_provider_equal_disease_probabilities():
    provider = MockProvider()
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result = provider.predict(tensor)

    disease_values = [result[cls] for cls in DISEASE_CLASSES]
    for v in disease_values:
        assert v == disease_values[0]


def test_mock_provider_custom_p_healthy():
    provider = MockProvider(p_healthy=0.75)
    tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
    result = provider.predict(tensor)
    assert abs(result["healthy"] - 0.75) <= 1e-6


def test_mock_provider_without_tensorflow():
    import builtins

    real_import = builtins.__import__

    def blocked_import(name, globals=None, locals=None, fromlist=(), level=0):
        root = name.split(".", 1)[0]
        if root == "tensorflow":
            raise ModuleNotFoundError(f"No module named 'tensorflow'", name="tensorflow")
        return real_import(name, globals, locals, fromlist, level)

    builtins.__import__ = blocked_import
    try:
        from ai_services.providers.mock_provider import MockProvider
        provider = MockProvider()
        tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
        result = provider.predict(tensor)
        assert result["healthy"] == DEFAULT_MOCK_P_HEALTHY
    finally:
        builtins.__import__ = real_import
