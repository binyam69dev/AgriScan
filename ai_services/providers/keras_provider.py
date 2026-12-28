"""Keras provider placeholder for Phase 3.

Implements the approved AIProvider interface but remains unavailable in
Phase 3: it never imports TensorFlow at module import time, never loads,
inspects, or executes the ``models/best_model.keras`` artifact, and always
raises ``ProviderUnavailableError`` when ``predict()`` is requested.

Real TensorFlow/Keras import, model artifact loading, SHA-256 checksum
verification, and real six-class inference are deferred to Phase 7.

provider_id == "keras"
"""

from __future__ import annotations

import logging
from typing import Any

from ..errors import ProviderUnavailableError
from ..models import SixClassProbabilities
from .base import AIProvider

logger = logging.getLogger(__name__)

CLASS_NAMES = (
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
    "healthy",
)


class KerasProvider(AIProvider):
    """Keras provider placeholder.

    In Phase 3 this provider is always unavailable. It implements the
    approved ``AIProvider`` interface but raises
    ``ProviderUnavailableError`` when ``predict()`` is requested, because
    real model loading and inference are deferred to Phase 7. It never
    imports TensorFlow at module import time and never loads or executes a
    model artifact.
    """

    provider_id: str = "keras"

    def __init__(self, model_path: str | None = None) -> None:
        self._model_path = model_path or self._default_model_path()

    @staticmethod
    def _default_model_path() -> str:
        """Return the expected model artifact path without loading it.

        The path is reported only for diagnostic purposes; the artifact is
        never loaded, inspected, or executed in Phase 3.
        """
        from pathlib import Path

        repo_root = Path(__file__).resolve().parents[2]
        return str(repo_root / "models" / "best_model.keras")

    def predict(self, input_tensor: Any) -> SixClassProbabilities:
        """Raise ProviderUnavailableError; real inference is deferred to Phase 7.

        Args:
            input_tensor: A preprocessed numpy tensor (unused in Phase 3).

        Returns:
            Never returns; always raises ProviderUnavailableError.

        Raises:
            ProviderUnavailableError: Always, because the Keras provider is
                unavailable in Phase 3.
        """
        raise ProviderUnavailableError(
            "Provider 'keras' is unavailable: real model loading and "
            "inference are deferred to Phase 7."
        )
