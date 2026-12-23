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
from .providers.keras_provider import KerasProvider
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
    "KerasProvider",
    "DISEASE_CLASSES",
    "HEALTHY_CLASS",
    "ALL_CLASSES",
    "aggregate_and_decide",
    "PredictionResult",
]

__version__ = "0.1.0"
