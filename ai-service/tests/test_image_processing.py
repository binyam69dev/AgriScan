"""Image validation and preprocessing behaviour."""

from __future__ import annotations

import numpy as np
import pytest

from image_processing import (
    EmptyImageError,
    ImageTooLargeError,
    InvalidImageError,
    InvalidProcessedImageError,
    ProcessedImage,
    UnsupportedImageFormatError,
    preprocess_image,
    validate_processed_image,
)


def test_valid_jpeg_produces_model_ready_array(image_factory):
    processed = preprocess_image(image_factory("JPEG"))

    assert isinstance(processed, ProcessedImage)
    assert processed.source_format == "JPEG"
    assert processed.array.shape == (224, 224, 3)
    assert processed.array.dtype == np.float32
    assert processed.width == 224
    assert processed.height == 224


def test_valid_png_produces_model_ready_array(image_factory):
    processed = preprocess_image(image_factory("PNG"))

    assert processed.source_format == "PNG"
    assert processed.array.shape == (224, 224, 3)


def test_non_square_image_is_resized_to_target(image_factory):
    processed = preprocess_image(image_factory("PNG", size=(300, 150)))

    assert processed.array.shape == (224, 224, 3)
    assert (processed.original_width, processed.original_height) == (300, 150)


def test_rgba_png_is_converted_to_three_channel_rgb(image_factory):
    data = image_factory("PNG", color=(0, 255, 0, 128), mode="RGBA")
    processed = preprocess_image(data)

    assert processed.array.shape[2] == 3


def test_pixels_are_normalised_to_the_unit_range(image_factory):
    processed = preprocess_image(image_factory("PNG", color=(255, 0, 0)))

    # PNG is lossless, so a solid red image must decode exactly.
    assert np.allclose(processed.array[0, 0], [1.0, 0.0, 0.0], atol=1e-6)
    assert processed.array.min() >= 0.0
    assert processed.array.max() <= 1.0


def test_preprocessing_is_deterministic(image_factory):
    data = image_factory("JPEG")

    first = preprocess_image(data)
    second = preprocess_image(data)

    assert np.array_equal(first.array, second.array)


def test_empty_bytes_are_rejected():
    with pytest.raises(EmptyImageError):
        preprocess_image(b"")


def test_none_is_rejected():
    with pytest.raises(EmptyImageError):
        preprocess_image(None)


def test_non_bytes_input_is_rejected():
    with pytest.raises(InvalidImageError):
        preprocess_image("not-bytes")  # type: ignore[arg-type]


def test_corrupt_data_is_rejected():
    with pytest.raises(InvalidImageError):
        preprocess_image(b"this is definitely not an image file")


def test_truncated_png_is_rejected(image_factory):
    data = image_factory("PNG")

    with pytest.raises(InvalidImageError):
        preprocess_image(data[: len(data) // 2])


def test_unsupported_format_is_rejected(image_factory):
    with pytest.raises(UnsupportedImageFormatError):
        preprocess_image(image_factory("BMP"))


def test_oversized_upload_is_rejected_before_decoding(image_factory):
    with pytest.raises(ImageTooLargeError):
        preprocess_image(image_factory("JPEG"), max_bytes=10)


def test_too_small_dimensions_are_rejected(image_factory):
    with pytest.raises(InvalidImageError):
        preprocess_image(image_factory("PNG", size=(16, 16)))


def test_too_large_dimensions_are_rejected(image_factory):
    with pytest.raises(ImageTooLargeError):
        preprocess_image(image_factory("PNG", size=(200, 200)), max_dimension=100)


def test_custom_target_size_is_respected(image_factory):
    processed = preprocess_image(
        image_factory("PNG", size=(300, 300)), target_size=(128, 128)
    )

    assert processed.array.shape == (128, 128, 3)
    assert (processed.width, processed.height) == (128, 128)


def test_processor_validates_its_own_output(image_factory):
    processed = preprocess_image(image_factory("PNG"))

    # Should not raise.
    validate_processed_image(processed, expected_size=(224, 224))


def test_validation_rejects_wrong_type():
    with pytest.raises(InvalidProcessedImageError):
        validate_processed_image({"array": np.zeros((224, 224, 3))})


def test_validation_rejects_float64_arrays():
    image = ProcessedImage(
        array=np.zeros((224, 224, 3), dtype=np.float64),
        width=224,
        height=224,
        source_format="JPEG",
        original_width=224,
        original_height=224,
    )

    with pytest.raises(InvalidProcessedImageError):
        validate_processed_image(image)


def test_validation_rejects_wrong_channel_count():
    image = ProcessedImage(
        array=np.zeros((224, 224), dtype=np.float32),
        width=224,
        height=224,
        source_format="JPEG",
        original_width=224,
        original_height=224,
    )

    with pytest.raises(InvalidProcessedImageError):
        validate_processed_image(image)


def test_validation_rejects_out_of_range_values():
    image = ProcessedImage(
        array=np.full((224, 224, 3), 2.0, dtype=np.float32),
        width=224,
        height=224,
        source_format="JPEG",
        original_width=224,
        original_height=224,
    )

    with pytest.raises(InvalidProcessedImageError):
        validate_processed_image(image)


def test_validation_rejects_nan_values():
    array = np.zeros((224, 224, 3), dtype=np.float32)
    array[0, 0, 0] = np.nan
    image = ProcessedImage(
        array=array,
        width=224,
        height=224,
        source_format="JPEG",
        original_width=224,
        original_height=224,
    )

    with pytest.raises(InvalidProcessedImageError):
        validate_processed_image(image)


def test_validation_rejects_size_mismatch(processed_image):
    with pytest.raises(InvalidProcessedImageError):
        validate_processed_image(processed_image, expected_size=(100, 100))
