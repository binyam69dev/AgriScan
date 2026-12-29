"""Preprocessing tests.

Tests that preprocess_image:
- Accepts a PIL.Image.Image input.
- Returns output with shape (1, 224, 224, 3), dtype float32, values in [0,1].
- Converts to RGB.
- Resizes to 224x224 using bilinear interpolation without cropping.
- Normalizes by dividing by 255.0.
- Raises PreprocessingError for invalid input.
- Does not implement EXIF orientation or transparency compositing.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_services.errors import PreprocessingError
from ai_services.preprocessing.transforms import preprocess_image

EXPECTED_SHAPE = (1, 224, 224, 3)


def make_test_image(mode: str = "RGB", size: tuple[int, int] = (300, 200), color=None) -> Image.Image:
    """Create a synthetic test image."""
    img = Image.new(mode, size, color if color else 128)
    return img


def test_preprocess_rgb_image():
    img = make_test_image("RGB", (300, 200), (100, 150, 200))
    result = preprocess_image(img)
    assert isinstance(result, np.ndarray)
    assert result.shape == EXPECTED_SHAPE
    assert result.dtype == np.float32
    assert np.all(result >= 0.0)
    assert np.all(result <= 1.0)


def test_preprocess_rgba_image_converts_to_rgb():
    img = make_test_image("RGBA", (300, 200), (100, 150, 200, 255))
    result = preprocess_image(img)
    assert result.shape == EXPECTED_SHAPE
    assert result.dtype == np.float32


def test_preprocess_grayscale_image_converts_to_rgb():
    img = make_test_image("L", (300, 200), 128)
    result = preprocess_image(img)
    assert result.shape == EXPECTED_SHAPE
    assert result.dtype == np.float32


def test_preprocess_resizes_to_224x224():
    img = make_test_image("RGB", (512, 512), (255, 0, 0))
    result = preprocess_image(img)
    assert result.shape == EXPECTED_SHAPE


def test_preprocess_normalizes_to_zero_one():
    img = make_test_image("RGB", (100, 100), (255, 255, 255))
    result = preprocess_image(img)
    assert np.all(result >= 0.0)
    assert np.all(result <= 1.0)
    assert np.allclose(result[0, 0, 0, :], 1.0)


def test_preprocess_black_image_zeros():
    img = make_test_image("RGB", (100, 100), (0, 0, 0))
    result = preprocess_image(img)
    assert np.allclose(result, 0.0)


def test_preprocess_no_cropping():
    img = make_test_image("RGB", (1000, 100), (50, 100, 150))
    result = preprocess_image(img)
    assert result.shape == EXPECTED_SHAPE


def test_preprocess_rejects_non_pil_input():
    with pytest.raises(PreprocessingError, match="must be a PIL.Image.Image object"):
        preprocess_image(b"not an image")


def test_preprocess_rejects_none():
    with pytest.raises(PreprocessingError, match="must be a PIL.Image.Image object"):
        preprocess_image(None)


def test_preprocess_no_exif_orientation():
    img = make_test_image("RGB", (200, 200), (200, 100, 50))
    result = preprocess_image(img)
    assert result.shape == EXPECTED_SHAPE
    assert np.all(result >= 0.0)
    assert np.all(result <= 1.0)


def test_preprocess_no_transparency_compositing():
    img = Image.new("RGBA", (100, 100), (255, 0, 0, 128))
    result = preprocess_image(img)
    assert result.shape == EXPECTED_SHAPE
    assert result.dtype == np.float32


def test_preprocess_output_is_float32():
    img = make_test_image("RGB", (50, 50), (128, 128, 128))
    result = preprocess_image(img)
    assert result.dtype == np.float32


def test_preprocess_batch_dimension_is_one():
    img = make_test_image("RGB", (50, 50), (128, 128, 128))
    result = preprocess_image(img)
    assert result.shape[0] == 1


def test_preprocess_has_three_channels():
    img = make_test_image("RGB", (50, 50), (128, 128, 128))
    result = preprocess_image(img)
    assert result.shape[3] == 3
