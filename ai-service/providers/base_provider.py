"""Prediction provider contract shared by mock and future real providers.

Nothing here imports TensorFlow. A real provider only has to implement
``predict`` and return a ``PredictionResult``; the rest of the backend does not
change.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from image_processing import ProcessedImage

# Labels the AI model / providers may emit. ``unknown`` is NOT a model output:
# it is reserved for the backend's safe fallback when a prediction cannot be
# trusted. Keeping it out of this list stops a provider from claiming it.
ALLOWED_LABELS: tuple[str, ...] = ("healthy", "diseased")

# Full set of labels that may appear in an API response, including the
# backend-generated safety state.
API_LABELS: tuple[str, ...] = ALLOWED_LABELS + ("unknown",)


class PredictionProviderError(RuntimeError):
    """Base class for provider failures that are safe to report to callers."""


class ProviderUnavailableError(PredictionProviderError):
    """The configured provider cannot run (for example: model not delivered)."""


class InvalidPredictionError(PredictionProviderError):
    """A provider returned a result that violates the prediction contract."""


@dataclass(frozen=True)
class PredictionResult:
    """Standardised provider output.

    ``is_uncertain`` is computed by the provider for convenience and recomputed
    by the prediction service with the authoritative threshold.
    """

    label: str
    confidence: float
    provider: str
    is_uncertain: bool = False


def resolve_uncertainty(label: str, confidence: float, threshold: float) -> bool:
    """A prediction is uncertain when the label is unknown or confidence is low."""
    return label == "unknown" or confidence < threshold


class PredictionProvider(ABC):
    """Interface implemented by ``mock`` and, later, ``model`` providers."""

    name: str = "provider"

    @abstractmethod
    def predict(self, image: ProcessedImage) -> PredictionResult:
        """Return one prediction for an already-preprocessed image."""


def validate_prediction(result: Any, threshold: float) -> PredictionResult:
    """Validate and normalise a provider result.

    Never trust a provider blindly: bad labels or confidences are rejected here
    instead of being returned as a successful prediction by the API.

    Raises:
        InvalidPredictionError: the result violates the contract.
    """
    if not isinstance(threshold, (int, float)) or not 0.0 <= float(threshold) <= 1.0:
        raise ValueError("threshold must be between 0.0 and 1.0.")

    if not isinstance(result, PredictionResult):
        raise InvalidPredictionError(
            "Prediction provider returned an unexpected result type."
        )

    if not isinstance(result.label, str):
        raise InvalidPredictionError(
            "Prediction provider returned a non-text label."
        )
    label = result.label.strip().lower()
    if label not in ALLOWED_LABELS:
        raise InvalidPredictionError(
            f"Prediction provider returned an unsupported label: {result.label!r}. "
            f"Allowed provider labels: {', '.join(ALLOWED_LABELS)}."
        )

    try:
        confidence = float(result.confidence)
    except (TypeError, ValueError) as exc:
        raise InvalidPredictionError(
            "Prediction provider returned a non-numeric confidence."
        ) from exc
    if not math.isfinite(confidence) or not 0.0 <= confidence <= 1.0:
        raise InvalidPredictionError(
            "Prediction provider returned a confidence outside [0.0, 1.0]."
        )

    provider = result.provider.strip() if isinstance(result.provider, str) else ""
    if not provider:
        raise InvalidPredictionError(
            "Prediction provider did not identify itself."
        )

    return PredictionResult(
        label=label,
        confidence=confidence,
        provider=provider,
        is_uncertain=resolve_uncertainty(label, confidence, float(threshold)),
    )
