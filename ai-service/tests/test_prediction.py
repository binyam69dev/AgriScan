"""Prediction provider contract, mock provider and provider factory."""

from __future__ import annotations

import math

import pytest

from prediction import create_prediction_provider, create_prediction_service
from providers.base_provider import (
    ALLOWED_LABELS,
    API_LABELS,
    InvalidPredictionError,
    PredictionProvider,
    PredictionResult,
    ProviderUnavailableError,
    validate_prediction,
)
from providers.mock_provider import MockPredictionProvider


def _config(**overrides):
    config = {
        "PREDICTION_PROVIDER": "mock",
        "CONFIDENCE_THRESHOLD": 0.80,
        "IMAGE_WIDTH": 224,
        "IMAGE_HEIGHT": 224,
        "MODEL_DIR": "model",
    }
    config.update(overrides)
    return config


# ---------------------------------------------------------------------------
# Mock provider
# ---------------------------------------------------------------------------


def test_mock_provider_returns_contract_shaped_result(processed_image):
    result = MockPredictionProvider(threshold=0.80).predict(processed_image)

    assert isinstance(result, PredictionResult)
    assert result.label in ALLOWED_LABELS
    assert result.provider == "mock"
    assert 0.0 <= result.confidence <= 1.0
    assert result.is_uncertain == (result.confidence < 0.80)


def test_mock_provider_is_deterministic(processed_image):
    provider = MockPredictionProvider(threshold=0.80)

    assert provider.predict(processed_image) == provider.predict(processed_image)


def test_mock_provider_flags_uncertainty_with_high_threshold(processed_image):
    result = MockPredictionProvider(threshold=1.0).predict(processed_image)

    # Derived confidence can never reach 1.0, so it must be uncertain.
    assert result.is_uncertain is True


def test_mock_provider_rejects_non_processed_input():
    with pytest.raises(InvalidPredictionError):
        MockPredictionProvider().predict("not-an-image")  # type: ignore[arg-type]


def test_mock_provider_rejects_invalid_threshold():
    with pytest.raises(ValueError):
        MockPredictionProvider(threshold=1.5)


# ---------------------------------------------------------------------------
# Result validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("label", "confidence", "expected_uncertain"),
    [
        ("healthy", 0.91, False),
        ("diseased", 0.80, False),
        ("diseased", 0.79, True),
        ("  DISEASED  ", 0.95, False),
    ],
)
def test_valid_predictions_are_normalised(label, confidence, expected_uncertain):
    result = validate_prediction(
        PredictionResult(
            label=label, confidence=confidence, provider="stub", is_uncertain=False
        ),
        threshold=0.80,
    )

    assert result.label == label.strip().lower()
    assert result.confidence == pytest.approx(confidence)
    assert result.is_uncertain is expected_uncertain


@pytest.mark.parametrize("label", ["rust", "", "HEALTHY-ISH", "healthy leaf", "unknown"])
def test_unsupported_labels_are_rejected(label):
    with pytest.raises(InvalidPredictionError, match="label"):
        validate_prediction(
            PredictionResult(label=label, confidence=0.9, provider="stub"),
            threshold=0.80,
        )


def test_non_text_label_is_rejected():
    with pytest.raises(InvalidPredictionError):
        validate_prediction(
            PredictionResult(label=1, confidence=0.9, provider="stub"),  # type: ignore[arg-type]
            threshold=0.80,
        )


@pytest.mark.parametrize("confidence", [1.2, -0.1, float("nan"), float("inf")])
def test_out_of_range_confidence_is_rejected(confidence):
    with pytest.raises(InvalidPredictionError, match="confidence"):
        validate_prediction(
            PredictionResult(label="healthy", confidence=confidence, provider="stub"),
            threshold=0.80,
        )


def test_non_numeric_confidence_is_rejected():
    with pytest.raises(InvalidPredictionError):
        validate_prediction(
            PredictionResult(label="healthy", confidence="high", provider="stub"),  # type: ignore[arg-type]
            threshold=0.80,
        )


def test_non_prediction_result_is_rejected():
    with pytest.raises(InvalidPredictionError):
        validate_prediction({"label": "healthy", "confidence": 0.9}, 0.80)


def test_missing_provider_identity_is_rejected():
    with pytest.raises(InvalidPredictionError, match="identify"):
        validate_prediction(
            PredictionResult(label="healthy", confidence=0.9, provider=""),
            threshold=0.80,
        )


def test_invalid_threshold_is_a_value_error():
    with pytest.raises(ValueError):
        validate_prediction(
            PredictionResult(label="healthy", confidence=0.9, provider="stub"),
            threshold=2.0,
        )


def test_unknown_is_reserved_for_backend_fallback():
    # The API may report "unknown", but a provider must never claim it.
    assert "unknown" in API_LABELS
    assert "unknown" not in ALLOWED_LABELS


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


def test_factory_builds_mock_provider_from_config():
    provider = create_prediction_provider(_config())

    assert isinstance(provider, MockPredictionProvider)
    assert provider.name == "mock"


def test_factory_builds_prediction_service_from_config():
    service = create_prediction_service(_config())

    assert service.provider_name == "mock"
    assert service.threshold == pytest.approx(0.80)


def test_model_provider_is_a_safe_placeholder(processed_image):
    provider = create_prediction_provider(_config(PREDICTION_PROVIDER="model"))

    assert provider.name == "model"
    with pytest.raises(ProviderUnavailableError, match="not implemented"):
        provider.predict(processed_image)


def test_mock_provider_satisfies_the_interface():
    assert isinstance(MockPredictionProvider(), PredictionProvider)


def test_reported_confidence_range_is_plausible(processed_image):
    result = MockPredictionProvider().predict(processed_image)

    # Fabricated values only, but they must stay inside the documented range.
    assert 0.55 <= result.confidence <= 0.99
    assert not math.isnan(result.confidence)
