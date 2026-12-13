"""Configuration loading and validation for the AgriScan backend.

Every value can be supplied through an ``AGRISCAN_*`` environment variable so
the same code runs in development, tests and the demonstration without edits.
Invalid values fail fast with a clear message instead of surfacing as a
mysterious runtime error later.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping

from image_processing import ALLOWED_IMAGE_FORMATS

BASE_DIR = Path(__file__).resolve().parent

SUPPORTED_PROVIDERS = ("mock", "model")
VALID_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")

DEFAULT_HOST = "0.0.0.0"  # listen on every interface so the robot/phone can connect
DEFAULT_PORT = 5000


class ConfigurationError(RuntimeError):
    """Raised when the backend configuration is invalid."""


def _as_bool(value: Any, env_name: str) -> bool:
    normalised = str(value).strip().lower()
    if normalised in ("1", "true", "yes", "on"):
        return True
    if normalised in ("0", "false", "no", "off"):
        return False
    raise ConfigurationError(
        f"{env_name} must be a boolean (true/false), got {value!r}."
    )


def _as_int(value: Any, env_name: str, minimum: int) -> int:
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ConfigurationError(
            f"{env_name} must be an integer, got {value!r}."
        ) from exc
    if number < minimum:
        raise ConfigurationError(f"{env_name} must be >= {minimum}, got {number}.")
    return number


def _as_float(value: Any, env_name: str, minimum: float, maximum: float) -> float:
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ConfigurationError(
            f"{env_name} must be a number, got {value!r}."
        ) from exc
    if not minimum <= number <= maximum:
        raise ConfigurationError(
            f"{env_name} must be between {minimum} and {maximum}, got {number}."
        )
    return number


def _parse_origins(raw: Any) -> str | list[str]:
    """Return ``"*"`` or an explicit list of allowed CORS origins."""
    text = str(raw).strip()
    if text in ("", "*"):
        return "*"
    origins = [origin.strip() for origin in text.split(",") if origin.strip()]
    return origins or "*"


def load_config(overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Build the application configuration dictionary.

    ``overrides`` is used by tests to replace individual values; keys are
    upper-cased so they match Flask's uppercase configuration convention.
    """
    env = os.environ
    config: dict[str, Any] = {
        "SERVICE_NAME": "agriscan-backend",
        "SERVICE_VERSION": "1.0.0",
        "ENV": env.get("AGRISCAN_ENV", "development").strip().lower(),
        "DEBUG": _as_bool(env.get("AGRISCAN_DEBUG", "0"), "AGRISCAN_DEBUG"),
        "HOST": env.get("AGRISCAN_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST,
        "PORT": _as_int(env.get("AGRISCAN_PORT", DEFAULT_PORT), "AGRISCAN_PORT", 1),
        "PREDICTION_PROVIDER": env.get(
            "AGRISCAN_PREDICTION_PROVIDER", "mock"
        ).strip().lower(),
        # Experimental value for the prototype, not a scientifically validated
        # threshold. The ESP32 firmware applies its own safety threshold too.
        "CONFIDENCE_THRESHOLD": _as_float(
            env.get("AGRISCAN_CONFIDENCE_THRESHOLD", "0.80"),
            "AGRISCAN_CONFIDENCE_THRESHOLD",
            0.0,
            1.0,
        ),
        "IMAGE_WIDTH": _as_int(
            env.get("AGRISCAN_IMAGE_WIDTH", "224"), "AGRISCAN_IMAGE_WIDTH", 32
        ),
        "IMAGE_HEIGHT": _as_int(
            env.get("AGRISCAN_IMAGE_HEIGHT", "224"), "AGRISCAN_IMAGE_HEIGHT", 32
        ),
        "ALLOWED_IMAGE_FORMATS": tuple(ALLOWED_IMAGE_FORMATS),
        "MAX_CONTENT_LENGTH": _as_int(
            env.get("AGRISCAN_MAX_UPLOAD_MB", "8"), "AGRISCAN_MAX_UPLOAD_MB", 1
        )
        * 1024
        * 1024,
        "CORS_ORIGINS": _parse_origins(env.get("AGRISCAN_CORS_ORIGINS", "*")),
        "LOG_DIR": str(
            Path(env.get("AGRISCAN_LOG_DIR", BASE_DIR / "logs")).expanduser()
        ),
        "LOG_LEVEL": env.get("AGRISCAN_LOG_LEVEL", "INFO").strip().upper(),
        "MODEL_DIR": str(
            Path(env.get("AGRISCAN_MODEL_DIR", BASE_DIR / "model")).expanduser()
        ),
        # Reserved for Phase 4 (detection storage); defined now so the contract
        # is visible in one place.
        "STORAGE_PATH": str(
            Path(
                env.get(
                    "AGRISCAN_STORAGE_PATH",
                    BASE_DIR / "storage" / "data" / "detections.json",
                )
            ).expanduser()
        ),
        "JSON_SORT_KEYS": False,
    }

    if overrides:
        config.update({str(key).upper(): value for key, value in overrides.items()})

    _validate(config)
    return config


def _validate(config: Mapping[str, Any]) -> None:
    provider = config["PREDICTION_PROVIDER"]
    if provider not in SUPPORTED_PROVIDERS:
        raise ConfigurationError(
            "AGRISCAN_PREDICTION_PROVIDER must be one of "
            f"{', '.join(SUPPORTED_PROVIDERS)}; got {provider!r}."
        )

    if config["LOG_LEVEL"] not in VALID_LOG_LEVELS:
        raise ConfigurationError(
            "AGRISCAN_LOG_LEVEL must be one of "
            f"{', '.join(VALID_LOG_LEVELS)}; got {config['LOG_LEVEL']!r}."
        )

    port = config["PORT"]
    if not isinstance(port, int) or not 1 <= port <= 65535:
        raise ConfigurationError(f"PORT must be between 1 and 65535, got {port!r}.")

    threshold = config["CONFIDENCE_THRESHOLD"]
    if not isinstance(threshold, (int, float)) or not 0.0 <= float(threshold) <= 1.0:
        raise ConfigurationError(
            f"CONFIDENCE_THRESHOLD must be between 0.0 and 1.0, got {threshold!r}."
        )

    max_length = config["MAX_CONTENT_LENGTH"]
    if not isinstance(max_length, int) or max_length < 1024:
        raise ConfigurationError(
            f"MAX_CONTENT_LENGTH must be at least 1024 bytes, got {max_length!r}."
        )

    for key in ("IMAGE_WIDTH", "IMAGE_HEIGHT"):
        value = config[key]
        if not isinstance(value, int) or not 32 <= value <= 1024:
            raise ConfigurationError(
                f"{key} must be an integer between 32 and 1024, got {value!r}."
            )

    if not isinstance(config["DEBUG"], bool):
        raise ConfigurationError(f"DEBUG must be a boolean, got {config['DEBUG']!r}.")
