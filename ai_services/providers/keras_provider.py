"""Keras provider for Phase 6 real model inference.

Loads the approved MobileNetV2 checkpoint and serves real predictions
through the approved AI provider interface.

provider_id == "keras"
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import tensorflow as tf

from ..errors import ProviderUnavailableError
from ..models import SixClassProbabilities, validate_probabilities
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
    """Keras provider that loads and runs the trained MobileNetV2 checkpoint.

    Loads the model once during initialization and reuses it for every
    prediction call, avoiding repeated model loading overhead.
    """

    provider_id: str = "keras"

    def __init__(self, model_path: str | None = None) -> None:
        self._model = None
        self._model_path = model_path or self._default_model_path()
        self._load_model()

    @staticmethod
    def _default_model_path() -> str:
        repo_root = Path(__file__).resolve().parents[2]
        return str(repo_root / "models" / "best_model.keras")

    def _load_model(self) -> None:
        try:
            self._model = tf.keras.models.load_model(self._model_path)
        except Exception as exc:
            raise ProviderUnavailableError(
                f"Provider 'keras' unavailable: failed to load model artifact: {exc}"
            ) from exc

    def predict(self, input_tensor: Any) -> SixClassProbabilities:
        """Run inference on a preprocessed input tensor.

        Args:
            input_tensor: A preprocessed numpy tensor with shape
                (1, 224, 224, 3), dtype float32, values in [0, 1].

        Returns:
            A SixClassProbabilities mapping with exactly the six
            canonical class keys.

        Raises:
            ProviderUnavailableError: If the model cannot be loaded
                or inference fails.
        """
        if self._model is None:
            raise ProviderUnavailableError(
                "Provider 'keras' unavailable: model not loaded."
            )

        try:
            probabilities = self._model.predict(input_tensor, verbose=0)[0]
        except Exception as exc:
            raise ProviderUnavailableError(
                f"Provider 'keras' unavailable: inference failed: {exc}"
            ) from exc

        # Convert to probabilities dict in canonical class order
        probs_dict: dict[str, float] = {}
        for i, class_name in enumerate(CLASS_NAMES):
            probs_dict[class_name] = float(probabilities[i])

        # Validate output shape, type, finiteness, range, and sum tolerance
        validated = validate_probabilities(probs_dict)

        return SixClassProbabilities(validated)