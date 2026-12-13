"""Image validation and preprocessing for the AgriScan backend.

This module is deliberately independent of Flask and of any AI framework. It
turns raw upload bytes into the array shape the prediction providers expect.

Current contract (NOT yet confirmed by the AI team, hence centralised here):

* accepted formats: JPEG and PNG only;
* colour: RGB, 3 channels;
* size: 224 x 224 (configurable through ``IMAGE_WIDTH`` / ``IMAGE_HEIGHT``);
* dtype: ``float32``;
* range: ``0.0`` - ``1.0`` (division by 255).

When the trained model's real preprocessing requirements arrive, only this
module (and the configuration values) need to change.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Sequence

import numpy as np
from PIL import Image, UnidentifiedImageError

ALLOWED_IMAGE_FORMATS: tuple[str, ...] = ("JPEG", "PNG")
DEFAULT_TARGET_SIZE: tuple[int, int] = (224, 224)
MIN_IMAGE_DIMENSION = 32
MAX_IMAGE_DIMENSION = 4096


class ImageProcessingError(ValueError):
    """Base error for rejected image input.

    ``code`` matches the machine-readable API error codes so the future
    ``/api/predict`` route can map exceptions without guessing.
    """

    code = "INVALID_IMAGE"
    default_message = "The image could not be processed."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class EmptyImageError(ImageProcessingError):
    code = "EMPTY_IMAGE"
    default_message = "No image data was provided."


class InvalidImageError(ImageProcessingError):
    code = "INVALID_IMAGE"
    default_message = "The uploaded file is not a valid image."


class UnsupportedImageFormatError(ImageProcessingError):
    code = "UNSUPPORTED_FORMAT"
    default_message = "Only JPEG and PNG images are supported."


class ImageTooLargeError(ImageProcessingError):
    code = "FILE_TOO_LARGE"
    default_message = "The uploaded image is too large."


class InvalidProcessedImageError(ImageProcessingError):
    code = "INVALID_IMAGE"
    default_message = "The prediction input is not a valid processed image."


@dataclass(frozen=True)
class ProcessedImage:
    """Result of preprocessing, ready for a prediction provider.

    Attributes:
        array: ``float32`` array of shape ``(height, width, 3)`` in [0, 1].
        width: Target width in pixels.
        height: Target height in pixels.
        source_format: Detected source format (``"JPEG"`` or ``"PNG"``).
        original_width: Width of the uploaded image before resizing.
        original_height: Height of the uploaded image before resizing.
    """

    array: np.ndarray
    width: int
    height: int
    source_format: str
    original_width: int
    original_height: int


def preprocess_image(
    data: bytes | bytearray | memoryview | None,
    *,
    target_size: tuple[int, int] = DEFAULT_TARGET_SIZE,
    max_bytes: int = 8 * 1024 * 1024,
    allowed_formats: Sequence[str] = ALLOWED_IMAGE_FORMATS,
    min_dimension: int = MIN_IMAGE_DIMENSION,
    max_dimension: int = MAX_IMAGE_DIMENSION,
) -> ProcessedImage:
    """Validate raw image bytes and return a model-ready ``ProcessedImage``.

    Raises:
        EmptyImageError: no bytes were supplied.
        ImageTooLargeError: byte size or pixel dimensions exceed the limits.
        UnsupportedImageFormatError: decoded format is not allowed.
        InvalidImageError: corrupt, truncated or dimensionally invalid image.
    """
    target_width, target_height = _validate_target_size(target_size)
    if max_bytes < 1:
        raise ValueError("max_bytes must be positive.")
    normalised_formats = tuple(str(fmt).upper() for fmt in allowed_formats)
    if not normalised_formats:
        raise ValueError("allowed_formats must not be empty.")

    if data is None:
        raise EmptyImageError()
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise InvalidImageError("Image data must be raw bytes.")
    raw = bytes(data)
    if not raw:
        raise EmptyImageError()
    if len(raw) > max_bytes:
        raise ImageTooLargeError(
            f"The uploaded image exceeds the {max_bytes} byte limit."
        )

    try:
        with Image.open(io.BytesIO(raw)) as source:
            source_format = (source.format or "").upper()
            if source_format not in normalised_formats:
                raise UnsupportedImageFormatError(
                    "Unsupported image format "
                    f"'{source_format or 'unknown'}'; allowed: "
                    f"{', '.join(normalised_formats)}."
                )
            # Force a full decode so truncated/corrupt files fail here rather
            # than inside the prediction provider.
            source.load()
            original_width, original_height = source.size
            _check_source_dimensions(
                original_width, original_height, min_dimension, max_dimension
            )
            rgb_image = source.convert("RGB")
    except UnsupportedImageFormatError:
        raise
    except Image.DecompressionBombError as exc:
        raise ImageTooLargeError() from exc
    except UnidentifiedImageError as exc:
        raise InvalidImageError(
            "The uploaded file is not a recognisable JPEG or PNG image."
        ) from exc
    except OSError as exc:
        raise InvalidImageError(
            "The uploaded image appears to be corrupted or truncated."
        ) from exc

    resized = rgb_image.resize(
        (target_width, target_height), Image.Resampling.BILINEAR
    )
    array = np.asarray(resized, dtype=np.float32) / np.float32(255.0)

    processed = ProcessedImage(
        array=array,
        width=target_width,
        height=target_height,
        source_format=source_format,
        original_width=original_width,
        original_height=original_height,
    )
    # Guard against a silent Pillow/NumPy behaviour change.
    validate_processed_image(processed)
    return processed


def validate_processed_image(
    image: object,
    *,
    expected_size: tuple[int, int] | None = None,
    tolerance: float = 1e-6,
) -> None:
    """Ensure ``image`` is a sane ``ProcessedImage`` before it reaches a model.

    Raises:
        InvalidProcessedImageError: wrong type, shape, dtype, range or size.
    """
    if not isinstance(image, ProcessedImage):
        raise InvalidProcessedImageError(
            "The prediction input must be a ProcessedImage instance."
        )

    array = image.array
    if not isinstance(array, np.ndarray):
        raise InvalidProcessedImageError("The processed image array is missing.")
    if array.dtype != np.float32:
        raise InvalidProcessedImageError(
            f"The processed image must use float32, got {array.dtype}."
        )
    if array.ndim != 3 or array.shape[2] != 3:
        raise InvalidProcessedImageError(
            f"The processed image must have shape (h, w, 3), got {array.shape}."
        )
    if array.shape[0] != image.height or array.shape[1] != image.width:
        raise InvalidProcessedImageError(
            "The processed image shape does not match its recorded dimensions."
        )
    if expected_size is not None:
        expected_width, expected_height = expected_size
        if (image.width, image.height) != (expected_width, expected_height):
            raise InvalidProcessedImageError(
                "The processed image size does not match the configured model "
                f"input ({expected_width}x{expected_height})."
            )
    if not np.isfinite(array).all():
        raise InvalidProcessedImageError(
            "The processed image contains NaN or infinite values."
        )
    if array.min() < -tolerance or array.max() > 1.0 + tolerance:
        raise InvalidProcessedImageError(
            "The processed image pixel values must be within [0.0, 1.0]."
        )


def _validate_target_size(target_size: tuple[int, int]) -> tuple[int, int]:
    if not isinstance(target_size, tuple) or len(target_size) != 2:
        raise ValueError("target_size must be a (width, height) tuple.")
    width, height = target_size
    for value in (width, height):
        if not isinstance(value, int) or value < MIN_IMAGE_DIMENSION:
            raise ValueError(
                f"target_size values must be integers >= {MIN_IMAGE_DIMENSION}."
            )
    return width, height


def _check_source_dimensions(
    width: int, height: int, min_dimension: int, max_dimension: int
) -> None:
    if width < min_dimension or height < min_dimension:
        raise InvalidImageError(
            f"Image dimensions must be at least {min_dimension}x{min_dimension}; "
            f"got {width}x{height}."
        )
    if width > max_dimension or height > max_dimension:
        raise ImageTooLargeError(
            f"Image dimensions must not exceed {max_dimension}x{max_dimension}; "
            f"got {width}x{height}."
        )
