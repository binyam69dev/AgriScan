"""AI service entry point.

Provides provider selection and the high-level predict() function that
validates provider output, applies the D2 decision rule, and returns
the public four-field prediction result.
"""

from __future__ import annotations

import os
from typing import Any

from ai_services.config import load_config
from ai_services.errors import ProviderUnavailableError
from ai_services.models import validate_probabilities
from ai_services.providers.base import AIProvider
from ai_services.providers.mock_provider import MockProvider
from ai_services.utils.confidence import aggregate_and_decide, PredictionResult


def select_provider(provider_id: str | None = None) -> AIProvider:
    """Select and instantiate an AI provider.

    Args:
        provider_id: Provider identifier ("mock" or "keras").
            Defaults to the AGRISCAN_PROVIDER environment variable
            or "mock" if unset.

    Returns:
        An AIProvider instance.

    Raises:
        ValueError: If provider_id is not "mock" or "keras".
    """
    if provider_id is None:
        provider_id = os.environ.get("AGRISCAN_PROVIDER", "mock")

    if provider_id == "mock":
        return MockProvider()
    if provider_id == "keras":
        from ai_services.providers.keras_provider import KerasProvider  # lazy import

        model_path = os.environ.get("MODEL_PATH")
        return KerasProvider(model_path=model_path)

    raise ValueError(
        f"Invalid provider_id {provider_id!r}: must be 'mock' or 'keras'."
    )


def predict(
    input_tensor: Any, provider: AIProvider | None = None
) -> PredictionResult:
    """Run prediction through the selected provider and apply D2.

    Args:
        input_tensor: A preprocessed numpy tensor with shape
            (1, 224, 224, 3), dtype float32, values in [0, 1].
        provider: An AIProvider instance. Defaults to the provider
            selected by select_provider().

    Returns:
        A PredictionResult dict with exactly four fields:
        label, confidence, provider, is_uncertain.

    Raises:
        InvalidProviderOutputError: If provider output fails validation.
        ProviderUnavailableError: If the provider is unavailable.
    """
    if provider is None:
        provider = select_provider()

    probabilities = provider.predict(input_tensor)
    return aggregate_and_decide(probabilities, provider.provider_id)


def load_config_from_env() -> dict[str, Any]:
    """Load AI service configuration from environment variables."""
    return load_config()
