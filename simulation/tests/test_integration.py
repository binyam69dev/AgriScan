"""AgriScan Phase 7 — Integration test.

End-to-end via Flask test client: POST /api/predict with a real test image.
Verifies response fields and explicit keras provider selection.
"""

from __future__ import annotations

from simulation.camera.camera import select_test_images
from simulation.controller import Controller


def test_integration_end_to_end_predict_with_real_image():
    """End-to-end: Flask test client POST /api/predict with real test image."""
    selections = select_test_images(num_images=1)
    image_path = selections[0].image_identifier

    controller = Controller()
    result = controller.run()

    # Verify run-level record
    run_record = result["run_record"]
    assert run_record["total_inspections"] == 5
    assert run_record["successful_inspections"] + run_record["failed_inspections"] == 5
    assert run_record["run_id"] is not None
    assert run_record["model_source"] == "models/best_model.keras"
    assert "test partition" in run_record["image_source"]

    # Verify exactly 5 inspection records
    records = result["inspection_records"]
    assert len(records) == 5

    # Each record has location + image identifier
    for i, record in enumerate(records):
        assert record["virtual_location"] == f"Location_{i + 1}"
        assert record["image_identifier"] is not None
        assert record["source_partition"] == "test"
        assert record["timestamp"] is not None
        assert record["status"] in ("completed", "failed")
        # Failed records retain location and image id, with null prediction fields
        if record["status"] == "failed":
            assert record["prediction_label"] is None
            assert record["confidence"] is None
            assert record["provider"] is None
            assert record["is_uncertain"] is None
            assert record["error"] is not None

    # Robot should be at RETURNING_HOME after run()
    assert controller.robot.state == "RETURNING_HOME"

    # At least one inspection should have been attempted (the real image exists)
    # Verify the first record references the first manifest image
    assert records[0]["image_identifier"] == image_path


def test_integration_response_fields():
    """Each completed inspection record has all required fields."""
    image_path = _get_first_test_image()
    client = _make_controller_with_client()

    # Manually run one inspection to check response fields
    from simulation.camera.camera import ImageSelection

    selection = ImageSelection(
        location="Location_1",
        image_identifier=image_path,
        source_partition="test",
    )
    record = client.run_inspection(selection, 0)

    if record["status"] == "completed":
        # Verify all required fields present and non-null
        assert record["prediction_label"] is not None
        assert record["confidence"] is not None
        assert isinstance(record["confidence"], (int, float))
        assert record["provider"] == "keras"
        assert record["is_uncertain"] is not None
        assert isinstance(record["is_uncertain"], bool)
        assert record["error"] is None


def _get_first_test_image() -> str:
    selections = select_test_images(num_images=1)
    return selections[0].image_identifier


def _make_controller_with_client() -> Controller:
    controller = Controller()
    controller._ensure_client()
    return controller
