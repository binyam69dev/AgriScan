"""AgriScan AI service package.

This package provides independent AI inference and provider functionality.
It must never import or depend on Flask or backend application modules.
"""

from .config import DEFAULT_PROVIDER, load_config, validate_config
from .errors import (
    AIServiceError,
    InvalidProviderOutputError,
    PreprocessingError,
    ProviderUnavailableError,
)
from .providers.base import AIProvider
from .providers.mock_provider import MockProvider
from .models.classes import DISEASE_CLASSES, HEALTHY_CLASS, ALL_CLASSES
from .utils.confidence import aggregate_and_decide, PredictionResult

__all__ = [
    "DEFAULT_PROVIDER",
    "load_config",
    "validate_config",
    "AIServiceError",
    "InvalidProviderOutputError",
    "PreprocessingError",
    "ProviderUnavailableError",
    "AIProvider",
    "MockProvider",
    "DISEASE_CLASSES",
    "HEALTHY_CLASS",
    "ALL_CLASSES",
    "aggregate_and_decide",
    "PredictionResult",
]

__version__ = "0.1.0"


def __getattr__(name: str):
    """Lazy attribute access for backward compatibility.

    ``from ai_services import KerasProvider`` continues to work by
    lazily importing KerasProvider (and therefore TensorFlow) only
    when it is actually accessed.
    """
    if name == "KerasProvider":
        from .providers.keras_provider import KerasProvider

        return KerasProvider
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
