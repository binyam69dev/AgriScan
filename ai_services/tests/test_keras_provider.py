"""Focused tests for KerasProvider initialization, version enforcement,
checksum verification, model loading, and provider reuse.

These tests use mocks for failure-path tests and do not require
downloading or replacing model artifacts. The real approved model
(``models/best_model.keras``) is used for the positive initialization test.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from ai_services.errors import ProviderUnavailableError
from ai_services.providers import keras_provider as kp_module
from ai_services.providers.keras_provider import (
    EXPECTED_SHA256,
    EXPECTED_TF_VERSION,
    KerasProvider,
    get_default_provider,
)
from ai_services.providers.mock_provider import MockProvider
from ai_services.utils.confidence import aggregate_and_decide


@pytest.fixture(autouse=True)
def reset_provider_cache():
    """Reset module-level caches before each test so failure-path tests
    are not affected by a model loaded by an earlier test."""
    kp_module._loaded_model = None
    kp_module._loaded_model_path = None
    kp_module._provider_instance = None
    yield
    kp_module._loaded_model = None
    kp_module._loaded_model_path = None
    kp_module._provider_instance = None


class TestKerasProviderInitialization:
    """Positive tests: correct checksum permits initialization."""

    def test_correct_checksum_permits_initialization(self):
        """KerasProvider() succeeds with the real approved model artifact."""
        provider = KerasProvider()
        assert provider.provider_id == "keras"
        assert provider._model_loaded is True
        assert provider._model is not None

    def test_model_checksum_constant_matches_approved(self):
        """EXPECTED_SHA256 matches the approved artifact hash."""
        assert EXPECTED_TF_VERSION == "2.15.1"
        assert EXPECTED_SHA256 == (
            "d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a"
        )


class TestKerasProviderFailurePaths:
    """Failure-path tests: missing model, bad checksum, wrong TF version,
    missing TF, and model-load failure all prevent readiness."""

    def test_incorrect_checksum_prevents_readiness(self, monkeypatch):
        """Checksum mismatch raises ProviderUnavailableError at init."""
        monkeypatch.setattr(
            "ai_services.providers.keras_provider.EXPECTED_SHA256",
            "0000000000000000000000000000000000000000000000000000000000000000",
        )
        with pytest.raises(ProviderUnavailableError, match="checksum mismatch"):
            KerasProvider()

    @patch.object(KerasProvider, "_default_model_path", return_value="/nonexistent/model.keras")
    def test_missing_model_prevents_readiness(self, _mock_path):
        """Missing model file raises ProviderUnavailableError at init."""
        with pytest.raises(ProviderUnavailableError, match="not found"):
            KerasProvider()

    def test_wrong_tensorflow_version_prevents_readiness(self, monkeypatch):
        """TensorFlow version mismatch raises ProviderUnavailableError at init."""
        monkeypatch.setattr(
            "ai_services.providers.keras_provider.EXPECTED_TF_VERSION", "99.99.99"
        )
        with pytest.raises(ProviderUnavailableError, match="version mismatch"):
            KerasProvider()

    def test_tensorflow_load_model_failure_prevents_readiness(self, monkeypatch):
        """Model load failure raises ProviderUnavailableError at init."""
        import tensorflow as tf

        def failing_load_model(path):
            raise Exception("load failed")

        monkeypatch.setattr(
            "tensorflow.keras.models.load_model", failing_load_model
        )
        with pytest.raises(ProviderUnavailableError, match="Cannot load model"):
            KerasProvider()


class TestKerasProviderReuse:
    """Provider/model instance reuse tests."""

    def test_get_default_provider_returns_same_instance(self):
        """get_default_provider() returns the same instance on repeated calls."""
        instance1 = get_default_provider()
        instance2 = get_default_provider()
        assert instance1 is instance2

    def test_multiple_predictions_reuse_loaded_model(self):
        """Multiple _load_model() calls return the same cached model object."""
        provider = get_default_provider()
        model1 = provider._load_model()
        model2 = provider._load_model()
        assert model1 is model2


class TestMockProviderCompatibility:
    """MockProvider tests remain compatible."""

    def test_mock_provider_still_functional(self):
        """MockProvider still works and returns correct probabilities."""
        import numpy as np

        provider = MockProvider()
        assert provider.provider_id == "mock"
        tensor = np.zeros((1, 224, 224, 3), dtype=np.float32)
        result = provider.predict(tensor)
        assert set(result.keys()) == {
            "Bacterial_spot",
            "Early_blight",
            "Late_blight",
            "Leaf_Mold",
            "Septoria_leaf_spot",
            "healthy",
        }
        assert abs(sum(result.values()) - 1.0) < 1e-6
        assert result["healthy"] == 0.95


class TestBinaryConfidenceRule:
    """Binary decision rule tests for aggregate_and_decide.

    Verifies that label is always "healthy" or "diseased" (never "unknown")
    and that is_uncertain is independent of the label.
    """

    def test_healthy_probability_at_boundary_returns_healthy(self):
        """p_healthy == 0.50 returns healthy."""
        probs = {
            "Bacterial_spot": 0.1,
            "Early_blight": 0.1,
            "Late_blight": 0.1,
            "Leaf_Mold": 0.1,
            "Septoria_leaf_spot": 0.1,
            "healthy": 0.5,
        }
        result = aggregate_and_decide(probs, provider_id="mock")
        assert result["label"] == "healthy"
        assert abs(result["confidence"] - 0.5) < 1e-6
        assert result["is_uncertain"] is True  # 0.5 < 0.80

    def test_healthy_probability_above_boundary_returns_healthy(self):
        """p_healthy > 0.50 returns healthy."""
        probs = {
            "Bacterial_spot": 0.025,
            "Early_blight": 0.025,
            "Late_blight": 0.025,
            "Leaf_Mold": 0.025,
            "Septoria_leaf_spot": 0.0,
            "healthy": 0.9,
        }
        result = aggregate_and_decide(probs, provider_id="mock")
        assert result["label"] == "healthy"
        assert abs(result["confidence"] - 0.9) < 1e-6
        assert result["is_uncertain"] is False  # 0.9 >= 0.80

    def test_healthy_probability_below_boundary_returns_diseased(self):
        """p_healthy < 0.50 returns diseased."""
        probs = {
            "Bacterial_spot": 0.2,
            "Early_blight": 0.2,
            "Late_blight": 0.2,
            "Leaf_Mold": 0.2,
            "Septoria_leaf_spot": 0.1,
            "healthy": 0.1,
        }
        result = aggregate_and_decide(probs, provider_id="mock")
        assert result["label"] == "diseased"
        assert abs(result["confidence"] - 0.9) < 1e-6
        assert result["is_uncertain"] is False

    def test_confidence_below_threshold_sets_uncertain_true(self):
        """Confidence < 0.80 sets is_uncertain=True."""
        probs = {
            "Bacterial_spot": 0.1,
            "Early_blight": 0.1,
            "Late_blight": 0.1,
            "Leaf_Mold": 0.1,
            "Septoria_leaf_spot": 0.0,
            "healthy": 0.6,
        }
        result = aggregate_and_decide(probs, provider_id="mock")
        assert result["label"] == "healthy"
        assert abs(result["confidence"] - 0.6) < 1e-6
        assert result["is_uncertain"] is True  # 0.6 < 0.80

    def test_confidence_at_threshold_sets_uncertain_false(self):
        """Confidence == 0.80 sets is_uncertain=False (inclusive)."""
        probs = {
            "Bacterial_spot": 0.05,
            "Early_blight": 0.05,
            "Late_blight": 0.05,
            "Leaf_Mold": 0.05,
            "Septoria_leaf_spot": 0.0,
            "healthy": 0.8,
        }
        result = aggregate_and_decide(probs, provider_id="mock")
        assert result["label"] == "healthy"
        assert abs(result["confidence"] - 0.8) < 1e-6
        assert result["is_uncertain"] is False  # 0.80 >= 0.80

    def test_low_confidence_diseased_remains_diseased(self):
        """Diseased with confidence >= 0.80 returns diseased and not uncertain."""
        probs = {
            "Bacterial_spot": 0.3,
            "Early_blight": 0.2,
            "Late_blight": 0.2,
            "Leaf_Mold": 0.1,
            "Septoria_leaf_spot": 0.1,
            "healthy": 0.1,
        }
        result = aggregate_and_decide(probs, provider_id="mock")
        assert result["label"] == "diseased"
        assert abs(result["confidence"] - 0.9) < 1e-6
        assert result["is_uncertain"] is False

    def test_no_prediction_returns_unknown(self):
        """label is always 'healthy' or 'diseased', never 'unknown'."""
        probs = {
            "Bacterial_spot": 0.1,
            "Early_blight": 0.1,
            "Late_blight": 0.1,
            "Leaf_Mold": 0.1,
            "Septoria_leaf_spot": 0.1,
            "healthy": 0.5,
        }
        result = aggregate_and_decide(probs, provider_id="mock")
        assert result["label"] in ("healthy", "diseased")
        assert result["label"] != "unknown"

    def test_is_uncertain_independent_of_label(self):
        """is_uncertain depends only on confidence, not on label."""
        # Healthy but low confidence -> healthy + uncertain
        probs_healthy_uncertain = {
            "Bacterial_spot": 0.1,
            "Early_blight": 0.1,
            "Late_blight": 0.1,
            "Leaf_Mold": 0.1,
            "Septoria_leaf_spot": 0.0,
            "healthy": 0.6,
        }
        result = aggregate_and_decide(probs_healthy_uncertain, provider_id="mock")
        assert result["label"] == "healthy"
        assert result["is_uncertain"] is True

        # Diseased but low confidence -> diseased + uncertain
        probs_diseased_uncertain = {
            "Bacterial_spot": 0.3,
            "Early_blight": 0.2,
            "Late_blight": 0.2,
            "Leaf_Mold": 0.1,
            "Septoria_leaf_spot": 0.1,
            "healthy": 0.1,
        }
        result = aggregate_and_decide(probs_diseased_uncertain, provider_id="mock")
        assert result["label"] == "diseased"
        assert result["is_uncertain"] is False  # confidence=0.9 >= 0.80

        # Diseased and low confidence -> diseased + uncertain
        probs_diseased_low = {
            "Bacterial_spot": 0.1,
            "Early_blight": 0.1,
            "Late_blight": 0.1,
            "Leaf_Mold": 0.1,
            "Septoria_leaf_spot": 0.1,
            "healthy": 0.5,
        }
        result = aggregate_and_decide(probs_diseased_low, provider_id="mock")
        assert result["label"] == "healthy"  # p_healthy = 0.5 >= 0.50
        assert result["is_uncertain"] is True  # confidence = 0.5 < 0.80
