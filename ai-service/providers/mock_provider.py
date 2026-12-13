"""Development-only mock prediction provider.

WARNING: this provider does NOT analyse the plant. It derives a stable pseudo
result from the image content so dashboard, history and integration work can
proceed before the trained model exists. Every result carries
``provider="mock"`` and must never be presented as real plant-disease
detection.
"""

from __future__ import annotations

import hashlib

from image_processing import ProcessedImage
from providers.base_provider import (
    InvalidPredictionError,
    PredictionProvider,
    PredictionResult,
    resolve_uncertainty,
)


class MockPredictionProvider(PredictionProvider):
    """Deterministic placeholder provider for development and testing."""

    name = "mock"

    def __init__(self, threshold: float = 0.80) -> None:
        if not 0.0 <= float(threshold) <= 1.0:
            raise ValueError("threshold must be between 0.0 and 1.0.")
        self._threshold = float(threshold)

    @property
    def threshold(self) -> float:
        return self._threshold

    def predict(self, image: ProcessedImage) -> PredictionResult:
        if not isinstance(image, ProcessedImage):
            raise InvalidPredictionError(
                "Mock provider expected a ProcessedImage instance."
            )

        digest = hashlib.sha256(image.array.tobytes()).digest()
        label = "diseased" if digest[0] % 2 == 0 else "healthy"
        # Map a digest byte to a plausible 0.55 - 0.99 range. The value is
        # fabricated, not measured.
        confidence = round(0.55 + (digest[1] / 255.0) * 0.44, 4)

        return PredictionResult(
            label=label,
            confidence=confidence,
            provider=self.name,
            is_uncertain=resolve_uncertainty(label, confidence, self._threshold),
        )
