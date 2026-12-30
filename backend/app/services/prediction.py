"""Prediction service for Phase 4 image upload and prediction coordination.

Coordinates image upload validation, decoding, preprocessing integration,
and AI prediction through the Phase 3 AI service.
"""

from __future__ import annotations

import io
import logging
from typing import Any

MAX_UPLOAD_BYTES = 5242880
MAX_IMAGE_PIXELS = 25_000_000

logger = logging.getLogger(__name__)


class PredictionServiceError(Exception):
    """Base class for prediction service errors."""

    def __init__(self, status_code: int, error_code: str, message: str):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        super().__init__(message)


class MissingImageError(PredictionServiceError):
    def __init__(self):
        super().__init__(400, "MISSING_IMAGE", "Field 'image' is required.")


class EmptyFileError(PredictionServiceError):
    def __init__(self):
        super().__init__(400, "EMPTY_FILE", "Uploaded file is empty.")


class InvalidImageError(PredictionServiceError):
    def __init__(self):
        super().__init__(400, "INVALID_IMAGE", "Image is corrupt, undecodable, or invalid.")


class FileTooLargeError(PredictionServiceError):
    def __init__(self):
        super().__init__(413, "FILE_TOO_LARGE", "Image exceeds the approved size limit.")


class UnsupportedFormatError(PredictionServiceError):
    def __init__(self):
        super().__init__(
            415,
            "UNSUPPORTED_FORMAT",
            "Image format is not supported. Only JPEG and PNG are accepted.",
        )


def process_upload(file_bytes: bytes) -> dict:
    """Process an uploaded image file through validation, preprocessing,
    and AI prediction.

    Args:
        file_bytes: The raw bytes of the uploaded image file.

    Returns:
        A dict with the four-field prediction result:
        label, confidence, provider, is_uncertain.

    Raises:
        PredictionServiceError: If validation or processing fails.
    """
    if len(file_bytes) == 0:
        raise EmptyFileError()

    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise FileTooLargeError()

    # Decode and validate the image using Pillow
    from PIL import Image

    try:
        image = Image.open(io.BytesIO(file_bytes))
    except Image.DecompressionBombError:
        raise FileTooLargeError()
    except Exception:
        raise InvalidImageError()

    # Detect actual image format from content (not filename extension)
    image_format = image.format
    if image_format not in ("JPEG", "PNG"):
        raise UnsupportedFormatError()

    # Check pixel limit before full decoding where technically possible
    width, height = image.size
    if width * height > MAX_IMAGE_PIXELS:
        raise FileTooLargeError()

    # Fully decode and validate integrity
    try:
        image.load()
    except Exception:
        raise InvalidImageError()

    # Pass through Phase 3 preprocessing
    try:
        from ai_services.preprocessing.transforms import preprocess_image

        tensor = preprocess_image(image)
    except Exception as exc:
        logger.warning("Preprocessing failed: %s", exc)
        raise PredictionServiceError(500, "INTERNAL_ERROR", "An unexpected internal error occurred.")

    # Run prediction through Phase 3 AI service
    try:
        from ai_services.errors import InvalidProviderOutputError
        from ai_services.errors import ProviderUnavailableError
        from ai_services.main import predict as ai_predict

        result = ai_predict(tensor)
    except InvalidProviderOutputError as exc:
        logger.warning("Invalid provider output: %s", exc)
        raise PredictionServiceError(500, "INTERNAL_ERROR", "An unexpected internal error occurred.")
    except ProviderUnavailableError as exc:
        logger.warning("Provider unavailable: %s", exc)
        raise PredictionServiceError(503, "PROVIDER_UNAVAILABLE", "AI provider is unavailable.")

    return dict(result)
