"""AI service configuration loading and validation.

Phase 3 owns these configuration variables:
- AGRISCAN_PROVIDER: AI provider selection ("mock" or "keras")
- IMAGE_WIDTH / IMAGE_HEIGHT: AI preprocessing dimensions
- CONFIDENCE_THRESHOLD: AI confidence rule threshold
- MOCK_P_HEALTHY: Mock provider healthy probability
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any

DEFAULT_PROVIDER = "mock"
DEFAULT_IMAGE_WIDTH = 224
DEFAULT_IMAGE_HEIGHT = 224
DEFAULT_CONFIDENCE_THRESHOLD = 0.80
DEFAULT_MOCK_P_HEALTHY = 0.95

VALID_PROVIDERS = frozenset({"mock", "keras"})


class AIServiceConfigError(ValueError):
    """Raised when AI service configuration is invalid."""


def _validate_provider(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AIServiceConfigError(
            "AGRISCAN_PROVIDER must be a non-empty string: 'mock' or 'keras'."
        )
    provider = value.strip()
    if provider not in VALID_PROVIDERS:
        raise AIServiceConfigError(
            f"Invalid AGRISCAN_PROVIDER value {value!r}: must be 'mock' or 'keras'."
        )
    return provider


def _validate_image_dimension(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise AIServiceConfigError(
            f"Invalid {name} value {value!r}: must be a positive integer."
        )
    if value <= 0:
        raise AIServiceConfigError(
            f"Invalid {name} value {value!r}: must be a positive integer."
        )
    return value


def _validate_confidence_threshold(value: Any) -> float:
    if isinstance(value, bool):
        raise AIServiceConfigError(
            f"Invalid CONFIDENCE_THRESHOLD value {value!r}: must be a number between 0.5 and 1.0."
        )
    try:
        threshold = float(value)
    except (TypeError, ValueError) as exc:
        raise AIServiceConfigError(
            f"Invalid CONFIDENCE_THRESHOLD value {value!r}: must be a number between 0.5 and 1.0."
        ) from exc
    if not 0.5 <= threshold <= 1.0:
        raise AIServiceConfigError(
            f"Invalid CONFIDENCE_THRESHOLD value {value!r}: must be a number between 0.5 and 1.0."
        )
    return threshold


def _validate_mock_p_healthy(value: Any) -> float:
    if isinstance(value, bool):
        raise AIServiceConfigError(
            f"Invalid MOCK_P_HEALTHY value {value!r}: must be a number between 0.0 and 1.0."
        )
    try:
        p_healthy = float(value)
    except (TypeError, ValueError) as exc:
        raise AIServiceConfigError(
            f"Invalid MOCK_P_HEALTHY value {value!r}: must be a number between 0.0 and 1.0."
        ) from exc
    if not 0.0 <= p_healthy <= 1.0:
        raise AIServiceConfigError(
            f"Invalid MOCK_P_HEALTHY value {value!r}: must be a number between 0.0 and 1.0."
        )
    return p_healthy


def load_config(environ: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Load and validate AI service settings from environment variables."""
    source = os.environ if environ is None else environ

    provider = _validate_provider(source.get("AGRISCAN_PROVIDER", DEFAULT_PROVIDER))
    image_width = _validate_image_dimension(
        int(source.get("IMAGE_WIDTH", str(DEFAULT_IMAGE_WIDTH))),
        "IMAGE_WIDTH",
    )
    image_height = _validate_image_dimension(
        int(source.get("IMAGE_HEIGHT", str(DEFAULT_IMAGE_HEIGHT))),
        "IMAGE_HEIGHT",
    )
    confidence_threshold = _validate_confidence_threshold(
        source.get("CONFIDENCE_THRESHOLD", str(DEFAULT_CONFIDENCE_THRESHOLD))
    )
    mock_p_healthy = _validate_mock_p_healthy(
        source.get("MOCK_P_HEALTHY", str(DEFAULT_MOCK_P_HEALTHY))
    )

    return {
        "AGRISCAN_PROVIDER": provider,
        "IMAGE_WIDTH": image_width,
        "IMAGE_HEIGHT": image_height,
        "CONFIDENCE_THRESHOLD": confidence_threshold,
        "MOCK_P_HEALTHY": mock_p_healthy,
    }


def validate_config(config: Mapping[str, Any]) -> None:
    """Validate AI service settings already loaded into configuration."""
    _validate_provider(config.get("AGRISCAN_PROVIDER", DEFAULT_PROVIDER))
    _validate_image_dimension(
        config.get("IMAGE_WIDTH", DEFAULT_IMAGE_WIDTH), "IMAGE_WIDTH"
    )
    _validate_image_dimension(
        config.get("IMAGE_HEIGHT", DEFAULT_IMAGE_HEIGHT), "IMAGE_HEIGHT"
    )
    _validate_confidence_threshold(
        config.get("CONFIDENCE_THRESHOLD", DEFAULT_CONFIDENCE_THRESHOLD)
    )
    _validate_mock_p_healthy(
        config.get("MOCK_P_HEALTHY", DEFAULT_MOCK_P_HEALTHY)
    )
