"""Image preprocessing foundation for the AgriScan AI service.

Phase 3 receives an already-decoded PIL.Image.Image and performs the
approved preprocessing transformations:

1. Convert to RGB.
2. Resize to 224x224 using bilinear interpolation, without cropping.
3. Convert to float32.
4. Normalize by dividing pixel values by 255.0 (values in [0,1]).
5. Add batch dimension -> shape (1, 224, 224, 3).

Output: numpy.ndarray with shape (1, 224, 224, 3), dtype float32,
values in [0,1].

EXIF orientation correction and transparent-image white-background
compositing are explicitly deferred and are NOT implemented here.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from PIL import Image

EXPECTED_SHAPE: tuple[int, int, int, int] = (1, 224, 224, 3)
EXPECTED_DTYPE = np.float32
VALUE_MIN: float = 0.0
VALUE_MAX: float = 1.0


def preprocess_image(image: Image.Image) -> np.ndarray:
    """Preprocess an already-decoded PIL image into a model input tensor.

    Args:
        image: An already-decoded PIL.Image.Image object.

    Returns:
        A numpy.ndarray with shape (1, 224, 224, 3), dtype float32,
        values in [0, 1].

    Raises:
        PreprocessingError: If preprocessing fails or output validation fails.
    """
    from .validation import validate_preprocessed_output
    from ..errors import PreprocessingError

    if not isinstance(image, Image.Image):
        raise PreprocessingError(
            "Preprocessing error: input must be a PIL.Image.Image object."
        )

    try:
        # Step 1: Convert to RGB
        rgb_image = image.convert("RGB")

        # Step 2: Resize to 224x224 using bilinear interpolation, no cropping
        resized_image = rgb_image.resize((224, 224), Image.BILINEAR)

        # Step 3-4: Convert to float32 and normalize by dividing by 255.0
        array = np.asarray(resized_image, dtype=np.float32) / 255.0

        # Step 5: Add batch dimension -> (1, 224, 224, 3)
        tensor = np.expand_dims(array, axis=0)

        return validate_preprocessed_output(tensor)

    except PreprocessingError:
        raise
    except Exception as exc:
        raise PreprocessingError(
            f"Preprocessing error: unexpected failure during preprocessing: {exc}"
        ) from exc


def validate_preprocessed_output(tensor: Any) -> np.ndarray:
    """Validate that a preprocessed tensor meets the approved contract.

    Checks:
    - Type is numpy.ndarray
    - Shape is (1, 224, 224, 3)
    - Dtype is float32
    - All values are within [0, 1]

    Args:
        tensor: The preprocessed tensor to validate.

    Returns:
        The validated tensor.

    Raises:
        PreprocessingError: If any validation check fails.
    """
    if not isinstance(tensor, np.ndarray):
        raise PreprocessingError(
            "Preprocessing error: output must be a numpy.ndarray, "
            f"got {type(tensor).__name__}."
        )

    if tensor.shape != EXPECTED_SHAPE:
        raise PreprocessingError(
            f"Preprocessing error: output shape {EXPECTED_SHAPE} expected, "
            f"got {tensor.shape}."
        )

    if tensor.dtype != EXPECTED_DTYPE:
        raise PreprocessingError(
            f"Preprocessing error: output dtype {EXPECTED_DTYPE} expected, "
            f"got {tensor.dtype}."
        )

    if np.any(tensor < VALUE_MIN) or np.any(tensor > VALUE_MAX):
        raise PreprocessingError(
            f"Preprocessing error: output values must be in [{VALUE_MIN}, {VALUE_MAX}]."
        )

    return tensor
