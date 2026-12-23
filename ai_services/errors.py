"""Internal exception types for the AgriScan AI service.

All exceptions inherit from a common ``AIServiceError`` base class.
These exceptions are internal to ``ai_services/`` and must never be
exposed directly through the public HTTP API. Phase 4 is responsible
for catching these exceptions and translating them into generic
approved HTTP error responses.
"""


class AIServiceError(Exception):
    """Base class for all AI service errors."""


class InvalidProviderOutputError(AIServiceError):
    """Raised when a provider returns invalid probability output."""


class ProviderUnavailableError(AIServiceError):
    """Raised when a provider is unavailable (e.g., no model artifact)."""


class PreprocessingError(AIServiceError):
    """Raised when image preprocessing fails or produces invalid output."""
