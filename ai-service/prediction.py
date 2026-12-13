"""Prediction wiring: provider selection and service construction.

This module is the single seam between configuration and prediction code. When
the AI team delivers the trained artifact, a ``ModelPredictionProvider`` is
added to ``providers/`` and registered in ``create_prediction_provider``; the
routes, service, storage and Flutter app stay unchanged.
"""

from __future__ import annotations

from typing import Any, Mapping

from providers.base_provider import PredictionProvider
from providers.mock_provider import MockPredictionProvider
from providers.model_provider import ModelPredictionProvider
from services.prediction_service import PredictionService


def create_prediction_provider(config: Mapping[str, Any]) -> PredictionProvider:
    """Build the provider selected by ``PREDICTION_PROVIDER``."""
    name = str(config["PREDICTION_PROVIDER"]).strip().lower()
    threshold = float(config["CONFIDENCE_THRESHOLD"])

    if name == "mock":
        return MockPredictionProvider(threshold=threshold)

    if name == "model":
        # Placeholder: starts the app, rejects predictions until the real
        # artifact and preprocessing specification are integrated.
        return ModelPredictionProvider(
            model_dir=config["MODEL_DIR"], threshold=threshold
        )

    raise ValueError(f"Unknown prediction provider: {name!r}.")


def create_prediction_service(config: Mapping[str, Any]) -> PredictionService:
    """Build the prediction service for the current configuration."""
    return PredictionService(
        provider=create_prediction_provider(config),
        threshold=float(config["CONFIDENCE_THRESHOLD"]),
        expected_size=(int(config["IMAGE_WIDTH"]), int(config["IMAGE_HEIGHT"])),
    )
