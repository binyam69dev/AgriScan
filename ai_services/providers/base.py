"""AI provider abstract interface.

Defines the approved provider interface that all providers must implement.
Providers must remain replaceable without introducing Flask dependencies
into ai_services/.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..models import SixClassProbabilities


class AIProvider(ABC):
    """Abstract base class for AI prediction providers.

    Providers receive a preprocessed numpy tensor with shape
    (1, 224, 224, 3), dtype float32, values in [0, 1], and return a
    six-class probability mapping.
    """

    @property
    @abstractmethod
    def provider_id(self) -> str:
        """Return the provider identifier string ("mock" or "keras")."""

    @abstractmethod
    def predict(self, input_tensor: Any) -> SixClassProbabilities:
        """Run prediction on a preprocessed input tensor.

        Args:
            input_tensor: A numpy.ndarray with shape (1, 224, 224, 3),
                dtype float32, values in [0, 1].

        Returns:
            A SixClassProbabilities mapping with exactly the six
            canonical class keys.

        Raises:
            ProviderUnavailableError: If the provider cannot produce
                a prediction (e.g., no model artifact).
        """
