"""Deterministic mock provider for development and testing.

The mock provider supports development and testing without a trained
model artifact. It implements the approved provider interface and
returns deterministic predictions following the approved confidence
and uncertainty behavior.

provider_id == "mock"
"""

from __future__ import annotations

from typing import Any

from ..config import DEFAULT_MOCK_P_HEALTHY
from ..errors import ProviderUnavailableError
from ..models import SixClassProbabilities, validate_probabilities
from .base import AIProvider

MOCK_P_HEALTHY: float = DEFAULT_MOCK_P_HEALTHY

DISEASE_CLASSES: tuple[str, ...] = (
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
)

HEALTHY_CLASS: str = "healthy"

ALL_CLASSES: tuple[str, ...] = DISEASE_CLASSES + (HEALTHY_CLASS,)


class MockProvider(AIProvider):
    """Deterministic mock AI provider.

    Returns fixed six-class probabilities based on MOCK_P_HEALTHY,
    distributing the remaining probability equally across the five
    disease classes. Output is deterministic for identical inputs.
    """

    provider_id: str = "mock"

    def __init__(self, p_healthy: float = MOCK_P_HEALTHY) -> None:
        if not 0.0 <= p_healthy <= 1.0:
            raise ValueError("p_healthy must be in [0.0, 1.0].")
        self._p_healthy = float(p_healthy)

    def predict(self, input_tensor: Any) -> SixClassProbabilities:
        """Return deterministic six-class probabilities.

        Args:
            input_tensor: A preprocessed numpy tensor (validated by
                the AI service before being passed to the provider).

        Returns:
            A SixClassProbabilities mapping.

        Raises:
            ProviderUnavailableError: Never raised by the mock provider.
        """
        p_diseased_total = 1.0 - self._p_healthy
        per_disease = p_diseased_total / len(DISEASE_CLASSES)

        probabilities: dict[str, float] = {}
        for cls in DISEASE_CLASSES:
            probabilities[cls] = per_disease
        probabilities[HEALTHY_CLASS] = self._p_healthy

        return SixClassProbabilities(validate_probabilities(probabilities))
