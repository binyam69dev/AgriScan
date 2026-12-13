"""Prediction orchestration, independent of Flask request objects."""

from __future__ import annotations

from providers.base_provider import (
    PredictionProvider,
    PredictionProviderError,
    PredictionResult,
    validate_prediction,
)
from image_processing import ProcessedImage, validate_processed_image


class PredictionService:
    """Runs the configured provider and enforces the prediction contract."""

    def __init__(
        self,
        provider: PredictionProvider,
        threshold: float,
        expected_size: tuple[int, int],
    ) -> None:
        if not 0.0 <= float(threshold) <= 1.0:
            raise ValueError("threshold must be between 0.0 and 1.0.")
        if (
            not isinstance(expected_size, tuple)
            or len(expected_size) != 2
            or not all(isinstance(v, int) and v > 0 for v in expected_size)
        ):
            raise ValueError("expected_size must be a (width, height) tuple.")

        self._provider = provider
        self._threshold = float(threshold)
        self._expected_size = expected_size

    @property
    def provider_name(self) -> str:
        return self._provider.name

    @property
    def threshold(self) -> float:
        return self._threshold

    def predict(self, image: ProcessedImage) -> PredictionResult:
        """Validate the input, run the provider, validate its output.

        Raises:
            InvalidProcessedImageError: the input is not a sane processed image.
            InvalidPredictionError: the provider output violates the contract.
            PredictionProviderError: the provider failed or is unavailable.
        """
        validate_processed_image(image, expected_size=self._expected_size)

        try:
            raw_result = self._provider.predict(image)
        except PredictionProviderError:
            # Already a safe, intentional provider error.
            raise
        except Exception as exc:  # defensive: never leak provider internals
            raise PredictionProviderError(
                "The prediction provider failed to produce a result."
            ) from exc

        # Recompute uncertainty with the authoritative threshold; a provider
        # must not be able to understate it.
        return validate_prediction(raw_result, self._threshold)
