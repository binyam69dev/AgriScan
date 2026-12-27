"""AgriScan Phase 7 — Simulated camera.

Loads images exclusively from the accepted seed-42 test partition of
ai_training/dataset/split_manifest.json, in manifest order.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Final, List, Tuple

MANIFEST_PATH: Final[str] = "ai_training/dataset/split_manifest.json"
TEST_PARTITION: Final[str] = "test"
NUM_IMAGES: Final[int] = 5


class CameraError(Exception):
    """Raised when the camera cannot load a required image."""


class ImageSelection:
    """A single selected image with its manifest metadata."""

    def __init__(
        self,
        location: str,
        image_identifier: str,
        source_partition: str,
    ) -> None:
        self.location = location
        self.image_identifier = image_identifier
        self.source_partition = source_partition

    def __repr__(self) -> str:
        return (
            f"ImageSelection(location={self.location!r}, "
            f"image_identifier={self.image_identifier!r}, "
            f"source_partition={self.source_partition!r})"
        )


def load_manifest(manifest_path: str = MANIFEST_PATH) -> dict:
    """Load and return the split manifest JSON.

    Args:
        manifest_path: Path to the split manifest JSON file.

    Returns:
        The parsed manifest dictionary.

    Raises:
        CameraError: If the manifest cannot be read or parsed.
    """
    try:
        with open(manifest_path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise CameraError(f"Failed to load manifest {manifest_path}: {exc}") from exc


def select_test_images(
    manifest_path: str = MANIFEST_PATH,
    num_images: int = NUM_IMAGES,
) -> List[ImageSelection]:
    """Select the first N images from the test partition in manifest order.

    Args:
        manifest_path: Path to the split manifest JSON file.
        num_images: Number of images to select (default 5).

    Returns:
        A list of ImageSelection objects, one per location, in manifest order.

    Raises:
        CameraError: If the manifest has no test partition or insufficient images.
    """
    manifest = load_manifest(manifest_path)

    splits = manifest.get("splits")
    if not isinstance(splits, dict):
        raise CameraError("Manifest missing 'splits' section.")

    test_split = splits.get(TEST_PARTITION)
    if not isinstance(test_split, dict):
        raise CameraError(
            f"Manifest missing test partition ('{TEST_PARTITION}')."
        )

    files = test_split.get("files")
    if not isinstance(files, list) or len(files) == 0:
        raise CameraError("Test partition contains no image files.")

    if len(files) < num_images:
        raise CameraError(
            f"Test partition has {len(files)} images, "
            f"but {num_images} are required."
        )

    selections: List[ImageSelection] = []
    for i in range(num_images):
        from simulation.navigation.navigation import get_location

        location = get_location(i)
        image_identifier = files[i]
        selections.append(
            ImageSelection(
                location=location,
                image_identifier=image_identifier,
                source_partition=TEST_PARTITION,
            )
        )

    return selections


def image_exists(image_identifier: str) -> bool:
    """Return True if the image file exists on disk."""
    return os.path.exists(image_identifier)
