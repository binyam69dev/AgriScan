"""Backend configuration loading and validation."""

from __future__ import annotations

import ipaddress
import os
from collections.abc import Mapping
from typing import Any

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5000


class ConfigurationError(ValueError):
    """Raised when backend configuration is invalid."""


def _validate_host(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigurationError(
            "HOST must be a non-empty IP address or 'localhost'."
        )

    host = value.strip()
    if host.lower() == "localhost":
        return host

    try:
        ipaddress.ip_address(host)
    except ValueError as exc:
        raise ConfigurationError(
            f"Invalid HOST value {value!r}: must be a valid IP address or 'localhost'."
        ) from exc

    return host


def _validate_port(value: Any) -> int:
    if isinstance(value, bool):
        raise ConfigurationError("PORT must be an integer between 1 and 65535.")

    if isinstance(value, str):
        text = value.strip()
        if not text or not text.isascii() or not text.isdigit():
            raise ConfigurationError(
                f"Invalid PORT value {value!r}: must be an integer between 1 and 65535."
            )
        port = int(text, 10)
    elif isinstance(value, int):
        port = value
    else:
        raise ConfigurationError("PORT must be an integer between 1 and 65535.")

    if not 1 <= port <= 65535:
        raise ConfigurationError(
            f"Invalid PORT value {value!r}: must be between 1 and 65535."
        )

    return port


def load_config(environ: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Load and validate backend settings from environment variables."""
    source = os.environ if environ is None else environ
    host = _validate_host(source.get("HOST", DEFAULT_HOST))
    port = _validate_port(source.get("PORT", str(DEFAULT_PORT)))
    return {"HOST": host, "PORT": port}


def validate_config(config: Mapping[str, Any]) -> None:
    """Validate backend settings already loaded into application config."""
    _validate_host(config.get("HOST", DEFAULT_HOST))
    _validate_port(config.get("PORT", DEFAULT_PORT))
