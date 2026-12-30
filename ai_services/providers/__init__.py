"""AI providers package initialization.

Exposes the provider interface and both provider implementations.
"""

from .base import AIProvider
from .mock_provider import MockProvider

__all__ = ["AIProvider", "KerasProvider", "MockProvider"]


def __getattr__(name: str):
    """Lazy attribute access for backward compatibility.

    ``from ai_services.providers import KerasProvider`` continues to work
    by lazily importing KerasProvider (and therefore TensorFlow) only
    when it is actually accessed.
    """
    if name == "KerasProvider":
        from .keras_provider import KerasProvider

        return KerasProvider
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
