"""AgriScan Phase 7 — Camera tests.

Camera loads images from test-partition manifest only.
"""

from __future__ import annotations

from simulation.camera.camera import ImageSelection, select_test_images


def test_camera_selects_first_five_test_images_in_manifest_order():
    """Camera selects the first 5 images from test partition in manifest order."""
    selections = select_test_images(num_images=5)

    assert len(selections) == 5

    # Each selection should have a location, image identifier, and test partition
    for i, sel in enumerate(selections):
        assert isinstance(sel, ImageSelection)
        assert sel.location == f"Location_{i + 1}"
        assert sel.source_partition == "test"
        assert sel.image_identifier is not None
        assert isinstance(sel.image_identifier, str)
        assert len(sel.image_identifier) > 0

    # Locations should be in order: Location_1, Location_2, ..., Location_5
    locations = [sel.location for sel in selections]
    assert locations == ["Location_1", "Location_2", "Location_3", "Location_4", "Location_5"]

    # Image identifiers should be unique (first 5 distinct entries)
    identifiers = [sel.image_identifier for sel in selections]
    assert len(set(identifiers)) == 5


def test_camera_manifest_has_test_partition():
    """Camera reads from the test partition of the manifest."""
    selections = select_test_images(num_images=5)
    for sel in selections:
        assert sel.source_partition == "test"
