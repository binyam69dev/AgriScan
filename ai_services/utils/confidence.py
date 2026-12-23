"""Confidence aggregation and D2 decision rule.

Implements the approved D2 confidence and uncertainty decision rule:

- p_healthy = probability of the healthy class.
- p_diseased = sum of the five disease-class probabilities.
- confidence = max(p_healthy, p_diseased).
- Confidence below 0.80 returns unknown.
- Confidence at least 0.80 and p_healthy at least 0.50 returns healthy.
- Confidence at least 0.80 and p_healthy below 0.50 returns diseased.
- Threshold is inclusive at 0.80.
"""

from __future__ import annotations

from typing import Any

from ..errors import InvalidProviderOutputError
from ..models.classes import DISEASE_CLASSES, HEALTHY_CLASS
from ..models import SixClassProbabilities, p_diseased, p_healthy, validate_probabilities

CONFIDENCE_THRESHOLD: float = 0.80
HEALTHY_PROBABILITY_BOUNDARY: float = 0.50


class PredictionResult(dict[str, Any]):
    """The public prediction result contract.

    Exactly four fields:

    - label: "healthy", "diseased", or "unknown"
    - confidence: max(p_healthy, p_diseased)
    - provider: "mock" or "keras"
    - is_uncertain: true exactly when label == "unknown"
    """


def aggregate_and_decide(
    probabilities: Any, provider_id: str = "mock"
) -> PredictionResult:
    """Validate six-class probabilities and apply the D2 decision rule.

    Args:
        probabilities: Six-class probability mapping from a provider.
        provider_id: Provider identifier ("mock" or "keras").

    Returns:
        A PredictionResult dict with exactly four fields:
        label, confidence, provider, is_uncertain.

    Raises:
        InvalidProviderOutputError: If probabilities fail validation.
    """
    validated = validate_probabilities(probabilities)

    p_healthy_value = p_healthy(validated)
    p_diseased_value = p_diseased(validated)
    confidence = max(p_healthy_value, p_diseased_value)

    if confidence < CONFIDENCE_THRESHOLD:
        label = "unknown"
        is_uncertain = True
    elif p_healthy_value >= HEALTHY_PROBABILITY_BOUNDARY:
        label = "healthy"
        is_uncertain = False
    else:
        label = "diseased"
        is_uncertain = False

    return PredictionResult(
        {
            "label": label,
            "confidence": confidence,
            "provider": provider_id,
            "is_uncertain": is_uncertain,
        }
    )
