"""Prediction service orchestration and its guards."""

from __future__ import annotations

import numpy as np
import pytest

from image_processing import (
    InvalidProcessedImageError,
    ProcessedImage,
)
from providers.base_provider import (
    InvalidPredictionError,
    PredictionProvider,
    PredictionProviderError,
    PredictionResult,
    ProviderUnavailableError,
)
from providers.mock_provider import MockPredictionProvider
from services.prediction_service import PredictionService


class StubProvider(PredictionProvider):
    """Provider with an injectable fixed result or exception."""

    name = "stub"

    def __init__(self, result=None, error: Exception | None = None) -> None:
        self._result = result
        self._error = error

    def predict(self, image: ProcessedImage) -> PredictionResult:
        if self._error is not None:
            raise self._error
        return self._result


def _service(result=None, error=None, threshold=0.80) -> PredictionService:
    provider = StubProvider(result=result, error=error)
    return PredictionService(provider, threshold=threshold, expected_size=(224, 224))


def _result(label="healthy", confidence=0.9, provider="stub", is_uncertain=False):
    return PredictionResult(
        label=label,
        confidence=confidence,
        provider=provider,
        is_uncertain=is_uncertain,
    )


def test_successful_mock_prediction(processed_image):
    service = PredictionService(
        MockPredictionProvider(threshold=0.80),
        threshold=0.80,
        expected_size=(224, 224),
    )

    result = service.predict(processed_image)

    assert result.provider == "mock"
    assert result.label in ("healthy", "diseased")
    assert 0.0 <= result.confidence <= 1.0


def test_app_factory_registers_the_prediction_service(app):
    service = app.extensions["prediction_service"]

    assert isinstance(service, PredictionService)
    assert service.provider_name == "mock"
    assert service.threshold == pytest.approx(0.80)


def test_service_rejects_none_input():
    with pytest.raises(InvalidProcessedImageError):
        _service(result=_result()).predict(None)  # type: ignore[arg-type]


def test_service_rejects_wrong_dtype(processed_image):
    bad = ProcessedImage(
        array=processed_image.array.astype(np.float64),
        width=224,
        height=224,
        source_format="JPEG",
        original_width=224,
        original_height=224,
    )

    with pytest.raises(InvalidProcessedImageError):
        _service(result=_result()).predict(bad)


def test_service_rejects_wrong_dimensions(processed_image):
    bad = ProcessedImage(
        array=np.zeros((100, 100, 3), dtype=np.float32),
        width=100,
        height=100,
        source_format="JPEG",
        original_width=100,
        original_height=100,
    )

    with pytest.raises(InvalidProcessedImageError):
        _service(result=_result()).predict(bad)


def test_provider_invalid_label_is_rejected(processed_image):
    service = _service(result=_result(label="powdery_mildew"))

    with pytest.raises(InvalidPredictionError, match="label"):
        service.predict(processed_image)


def test_provider_invalid_confidence_is_rejected(processed_image):
    service = _service(result=_result(confidence=1.5))

    with pytest.raises(InvalidPredictionError, match="confidence"):
        service.predict(processed_image)


def test_provider_returning_wrong_type_is_rejected(processed_image):
    service = _service(result={"label": "healthy", "confidence": 0.9})

    with pytest.raises(InvalidPredictionError):
        service.predict(processed_image)


def test_unexpected_provider_exception_is_wrapped_safely(processed_image):
    service = _service(error=RuntimeError("GPU driver secret stack"))

    with pytest.raises(PredictionProviderError) as excinfo:
        service.predict(processed_image)

    assert "secret" not in str(excinfo.value)
    assert isinstance(excinfo.value.__cause__, RuntimeError)


def test_provider_unavailable_error_is_preserved(processed_image):
    service = _service(error=ProviderUnavailableError("model file missing"))

    with pytest.raises(ProviderUnavailableError, match="model file missing"):
        service.predict(processed_image)


def test_service_recomputes_uncertainty_from_its_threshold(processed_image):
    # Provider claims certainty; service must override with threshold 0.80.
    service = _service(result=_result(confidence=0.5, is_uncertain=False))

    assert service.predict(processed_image).is_uncertain is True


def test_service_can_mark_a_confident_prediction_certain(processed_image):
    # Even if a provider over-flags uncertainty, the authoritative threshold wins.
    service = _service(result=_result(confidence=0.9, is_uncertain=True))

    assert service.predict(processed_image).is_uncertain is False


def test_invalid_service_threshold_is_rejected():
    with pytest.raises(ValueError):
        PredictionService(
            MockPredictionProvider(), threshold=1.4, expected_size=(224, 224)
        )


def test_invalid_expected_size_is_rejected():
    with pytest.raises(ValueError):
        PredictionService(
            MockPredictionProvider(), threshold=0.8, expected_size=(0, 224)
        )
