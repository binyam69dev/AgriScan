"""Placeholder for the future trained-model provider.

Phase 3 deliberately contains **no TensorFlow/Keras import and no model
loading**. This class exists so selecting ``AGRISCAN_PREDICTION_PROVIDER=model``
still starts the Flask application (health, logging and error handling keep
working) while every prediction attempt fails safely with a clear 503-class
error until the AI team delivers:

* the trained artifact,
* class labels,
* input dimensions, colour order and normalisation,
* loading and output-format instructions.

At that point this file becomes the real integration point; routes, the
prediction service, storage and the Flutter app do not change.
"""

from __future__ import annotations

from pathlib import Path

from image_processing import ProcessedImage
from providers.base_provider import PredictionProvider, ProviderUnavailableError


class ModelPredictionProvider(PredictionProvider):
    """Always-unavailable stand-in for the real model provider."""

    name = "model"

    def __init__(self, model_dir: str | Path, threshold: float = 0.80) -> None:
        if not 0.0 <= float(threshold) <= 1.0:
            raise ValueError("threshold must be between 0.0 and 1.0.")
        self._model_dir = Path(model_dir)
        self._threshold = float(threshold)

    @property
    def model_dir(self) -> Path:
        return self._model_dir

    @property
    def threshold(self) -> float:
        return self._threshold

    def predict(self, image: ProcessedImage):
        raise ProviderUnavailableError(
            "The trained model provider is not implemented yet. Deliver the "
            "artifact and its preprocessing specification, then integrate it "
            "in providers/model_provider.py; use AGRISCAN_PREDICTION_PROVIDER=mock "
            "until then."
        )
