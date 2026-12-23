"""Keras provider placeholder for Phase 3.

The Keras provider in Phase 3 is an unavailable placeholder:

- Implements the same AIProvider interface as MockProvider.
- provider_id == "keras".
- Never loads, inspects, or executes a model artifact during Phase 3.
- Always raises ProviderUnavailableError when predict() is requested.
- Does not import TensorFlow at module import time.
- Does not require TensorFlow as a Phase 3 dependency.

Real model loading, artifact verification, and inference are deferred
to Phase 7.
"""

from __future__ import annotations

from typing import Any

from ..errors import ProviderUnavailableError
from ..models import SixClassProbabilities
from .base import AIProvider


class KerasProvider(AIProvider):
    """Phase 3 placeholder Keras provider.

    Always raises ProviderUnavailableError when predict() is called.
    Does not import TensorFlow or load any model artifact.
    """

    provider_id: str = "keras"

    def predict(self, input_tensor: Any) -> SixClassProbabilities:
        """Always raises ProviderUnavailableError in Phase 3.

        Args:
            input_tensor: A preprocessed numpy tensor (unused in Phase 3).

        Raises:
            ProviderUnavailableError: Always, because no model artifact
                is available in Phase 3.
        """
        raise ProviderUnavailableError(
            "Provider 'keras' is unavailable: no model artifact loaded in Phase 3."
        )
