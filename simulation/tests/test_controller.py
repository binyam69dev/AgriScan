"""AgriScan Phase 7 — Controller tests.

Full inspection cycle with mocked API: camera → API → record per location.
Tests error handling: 503 retry, timeout, invalid image, recoverable/fatal.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from simulation.camera.camera import ImageSelection
from simulation.camera.camera import select_test_images
from simulation.controller import Controller, ControllerError
from simulation.results import ensure_results_dir


class MockResponse:
    """Mock Flask response object."""

    def __init__(self, status_code: int, json_data: dict | None = None) -> None:
        self.status_code = status_code
        self._json = json_data

    def get_json(self) -> dict | None:
        return self._json


class MockClient:
    """Mock Flask test client with configurable responses."""

    def __init__(self, responses: list[tuple[int, dict | None]]) -> None:
        self._responses = list(responses)
        self.call_count = 0
        self.last_content_type: str | None = None
        self.last_data: dict | None = None

    def post(self, url: str, data: dict, content_type: str):
        """Mock POST that returns the next configured response."""
        self.call_count += 1
        self.last_content_type = content_type
        self.last_data = data
        status_code, json_data = self._responses.pop(0)
        return MockResponse(status_code, json_data)


def _make_selection(location: str, image_id: str) -> ImageSelection:
    return ImageSelection(
        location=location,
        image_identifier=image_id,
        source_partition="test",
    )


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _existing_test_image() -> str:
    """Return the path to an existing test image from the manifest."""
    from simulation.camera.camera import select_test_images

    selections = select_test_images(num_images=1)
    return selections[0].image_identifier


def test_controller_successful_inspection():
    """Successful inspection: valid image, valid prediction, robot returns to IDLE."""
    image_path = _existing_test_image()
    client = MockClient([(200, {"label": "healthy", "confidence": 0.95, "provider": "keras", "is_uncertain": False})])
    controller = Controller(client=client)

    selection = _make_selection("Location_1", image_path)
    record = controller.run_inspection(selection, 0)

    assert record["status"] == "completed"
    assert record["virtual_location"] == "Location_1"
    assert record["image_identifier"] == image_path
    assert record["source_partition"] == "test"
    assert record["prediction_label"] == "healthy"
    assert record["confidence"] == 0.95
    assert record["provider"] == "keras"
    assert record["is_uncertain"] is False
    assert record["error"] is None

    # Robot should be back at IDLE
    assert controller.robot.state == "IDLE"
    assert controller.robot.inspection_count == 1

    # API called once
    assert client.call_count == 1
    assert client.last_content_type == "multipart/form-data"


def test_controller_recoverable_failure_returns_to_idle():
    """Invalid image (HTTP 400): robot returns to IDLE, next inspection proceeds."""
    image_path = _existing_test_image()
    client = MockClient([(400, None)])
    controller = Controller(client=client)

    selection = _make_selection("Location_1", image_path)
    record = controller.run_inspection(selection, 0)

    assert record["status"] == "failed"
    assert record["prediction_label"] is None
    assert record["confidence"] is None
    assert record["provider"] is None
    assert record["is_uncertain"] is None
    assert record["error"] is not None

    # Robot back at IDLE, can continue
    assert controller.robot.state == "IDLE"
    assert controller.robot.inspection_count == 0


def test_controller_provider_unavailable_retry_limit():
    """HTTP 503 on first 3 attempts, success on 4th: retries 3 times, succeeds."""
    image_path = _existing_test_image()
    responses = [
        (503, None),
        (503, None),
        (503, None),
        (200, {"label": "diseased", "confidence": 0.88, "provider": "keras", "is_uncertain": False}),
    ]
    client = MockClient(responses)
    controller = Controller(client=client)

    selection = _make_selection("Location_1", image_path)
    record = controller.run_inspection(selection, 0)

    assert record["status"] == "completed"
    assert record["prediction_label"] == "diseased"
    assert controller.robot.state == "IDLE"
    assert client.call_count == 4  # 1 initial + 3 retries


def test_controller_provider_unavailable_exhausted():
    """HTTP 503 on all 4 attempts: record failure, continue to next location."""
    image_path = _existing_test_image()
    client = MockClient([(503, None), (503, None), (503, None), (503, None)])
    controller = Controller(client=client)

    selection = _make_selection("Location_1", image_path)
    record = controller.run_inspection(selection, 0)

    assert record["status"] == "failed"
    assert "provider unavailable after 4 attempts" in record["error"]
    assert controller.robot.state == "IDLE"
    assert client.call_count == 4


def test_controller_timeout_no_retry():
    """API timeout (non-503 error): no retry, record failure, continue."""
    image_path = _existing_test_image()
    client = MockClient([(504, None)])  # Gateway timeout, not 503
    controller = Controller(client=client)

    selection = _make_selection("Location_1", image_path)
    record = controller.run_inspection(selection, 0)

    assert record["status"] == "failed"
    assert controller.robot.state == "IDLE"
    assert client.call_count == 1  # No retry


def test_controller_missing_image_file():
    """Missing image file: record failure, continue to next location."""
    client = MockClient([])
    controller = Controller(client=client)

    selection = _make_selection("Location_1", "nonexistent/path/to/image.jpg")
    record = controller.run_inspection(selection, 0)

    assert record["status"] == "failed"
    assert record["virtual_location"] == "Location_1"
    assert record["image_identifier"] == "nonexistent/path/to/image.jpg"
    assert record["error"] is not None
    assert controller.robot.state == "IDLE"
    assert client.call_count == 0  # No API call made


def test_controller_exactly_five_records():
    """Full run produces exactly 5 inspection records."""
    image_path = _existing_test_image()
    client = MockClient([(200, {"label": "healthy", "confidence": 0.95, "provider": "keras", "is_uncertain": False})] * 5)
    controller = Controller(client=client)

    result = controller.run()

    assert len(result["inspection_records"]) == 5
    for i, record in enumerate(result["inspection_records"]):
        assert record["virtual_location"] == f"Location_{i + 1}"
        assert record["status"] == "completed"

    run_record = result["run_record"]
    assert run_record["total_inspections"] == 5
    assert run_record["successful_inspections"] == 5
    assert run_record["failed_inspections"] == 0
    assert run_record["run_id"] is not None
    assert run_record["started_at"] is not None
    assert run_record["completed_at"] is not None

    assert controller.robot.state == "RETURNING_HOME"


def test_controller_single_run_id_per_run():
    """One run ID is generated per simulation run; persistence reuses it."""
    image_path = _existing_test_image()
    client = MockClient([(200, {"label": "healthy", "confidence": 0.95, "provider": "keras", "is_uncertain": False})] * 5)
    controller = Controller(client=client)

    # Before run(): no run ID yet
    assert controller.run_id is None

    # After run(): run ID is generated and retained
    result = controller.run()
    run_id_from_run = controller.run_id
    assert run_id_from_run is not None
    assert result["run_record"]["run_id"] == run_id_from_run

    # Persistence reuses the same run ID (does not generate another)
    filepath = controller.save_results()
    assert run_id_from_run in filepath  # filename contains the run ID

    # Read back the saved file and verify run_id matches
    import json
    with open(filepath, "r", encoding="utf-8") as fh:
        saved = json.load(fh)
    assert saved["run"]["run_id"] == run_id_from_run


def test_controller_no_overwrite_on_duplicate_run_id():
    """save_results() refuses to overwrite an existing result file."""
    image_path = _existing_test_image()
    client = MockClient([(200, {"label": "healthy", "confidence": 0.95, "provider": "keras", "is_uncertain": False})] * 5)
    controller = Controller(client=client)

    # First run + save
    controller.run()
    filepath1 = controller.save_results()

    # Second run with a different controller (new run ID)
    controller2 = Controller(client=MockClient([(200, {"label": "healthy", "confidence": 0.95, "provider": "keras", "is_uncertain": False})] * 5))
    controller2.run()
    filepath2 = controller2.save_results()

    # Different run IDs → different files
    assert filepath1 != filepath2

    # Now force a duplicate: save the first controller's results again
    # (same run_id) — should raise ControllerError because file exists
    try:
        controller.save_results()
        assert False, "Should have raised ControllerError for duplicate run_id"
    except ControllerError:
        pass


def test_controller_persistence_failure(tmp_path: Path, monkeypatch) -> None:
    """Persistence failure raises ControllerError and robot enters ERROR state."""
    image_path = _existing_test_image()
    client = MockClient([(200, {"label": "healthy", "confidence": 0.95, "provider": "keras", "is_uncertain": False})] * 5)
    controller = Controller(client=client)
    controller.run()

    assert controller.robot.state == "RETURNING_HOME"

    # Simulate OSError during directory creation
    def mock_makedirs(*args, **kwargs):
        raise OSError("mocked disk failure")

    monkeypatch.setattr("os.makedirs", mock_makedirs)

    try:
        controller.save_results(results_dir=str(tmp_path / "results"))
        assert False, "Should have raised ControllerError"
    except ControllerError:
        pass

    assert controller.robot.state == "ERROR"


def test_duplicate_run_id_separate_controllers(tmp_path: Path) -> None:
    """save_results() refuses to overwrite an existing result file
    when two separate Controller instances share the same run ID."""
    image_path = select_test_images(num_images=1)[0].image_identifier

    # First controller with its own run ID
    client1 = MockClient([(200, {"label": "healthy", "confidence": 0.95, "provider": "keras", "is_uncertain": False})] * 5)
    controller1 = Controller(client=client1)
    controller1.run()
    filepath1 = controller1.save_results(results_dir=str(tmp_path / "results"))

    # Second controller with its own run ID
    client2 = MockClient([(200, {"label": "healthy", "confidence": 0.95, "provider": "keras", "is_uncertain": False})] * 5)
    controller2 = Controller(client=client2)
    controller2.run()

    # Force same run ID so the second save conflicts
    controller2.run_id = controller1.run_id

    # Second save should fail because file already exists from controller1
    try:
        controller2.save_results(results_dir=str(tmp_path / "results"))
        assert False, "Should have raised ControllerError for duplicate run_id"
    except ControllerError:
        pass


def test_controller_unreadable_image(tmp_path: Path, monkeypatch) -> None:
    """Unreadable image file records failed inspection and robot returns to IDLE."""
    import builtins

    image_path = _existing_test_image()
    client = MockClient([(200, {"label": "healthy", "confidence": 0.95, "provider": "keras", "is_uncertain": False})] * 5)
    controller = Controller(client=client)

    # Monkeypatch open() to raise PermissionError for the image file
    original_open = builtins.open

    def mock_open(*args, **kwargs):
        if args[0] == image_path:
            raise PermissionError("mocked permission error")
        return original_open(*args, **kwargs)

    monkeypatch.setattr("builtins.open", mock_open)

    selection = _make_selection("Location_1", image_path)
    record = controller.run_inspection(selection, 0)

    assert record["status"] == "failed"
    assert record["error"] is not None
    assert controller.robot.state == "IDLE"
    assert client.call_count == 0  # No API call made


def test_ensure_results_dir_creates(tmp_path: Path) -> None:
    """ensure_results_dir() creates the directory when it does not exist."""
    target = tmp_path / "simulation" / "results"
    assert not target.exists()

    result = ensure_results_dir(str(target))

    assert target.exists()
    assert result == str(target)


def test_save_results_creates_dir(tmp_path: Path) -> None:
    """save_results() creates the results directory if missing."""
    selections = select_test_images(num_images=1)
    image_path = selections[0].image_identifier

    # Use tmp_path as the results directory to avoid polluting the real results directory
    client = MockClient([(200, {"label": "healthy", "confidence": 0.95, "provider": "keras", "is_uncertain": False})] * 5)
    controller = Controller(client=client)
    controller.run()

    results_dir = tmp_path / "results"
    assert not results_dir.exists()

    filepath = controller.save_results(results_dir=str(results_dir))

    assert results_dir.exists()
    assert filepath.startswith(str(results_dir))


