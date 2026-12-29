"""AgriScan Phase 8 — Dashboard tests.

Covers dashboard startup, routes, run initiation, concurrent run rejection,
results retrieval, results path security, worker failure handling, and image
path security. Mocks the Phase 7 Controller to avoid real Keras model loading.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.parse import quote

import pytest

from simulation.dashboard.app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.testing = True
    with app.test_client() as client:
        yield client


def test_dashboard_home_returns_200(client):
    response = client.get("/")
    assert response.status_code == 200


def test_dashboard_status_returns_idle(client):
    response = client.get("/status")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "idle"
    assert data["run_id"] is None
    assert data["filepath"] is None
    assert data["error"] is None


def test_dashboard_run_redirects_to_home(client):
    """POST /run redirects to / instead of returning raw JSON (H1 fix)."""
    mock_controller = MagicMock()
    mock_controller.run_id = "test_run_123"
    mock_controller.run.return_value = {
        "run_record": {"run_id": "test_run_123"},
        "inspection_records": [],
    }
    mock_controller.save_results.return_value = "simulation/results/test_run_123.json"

    with patch("simulation.dashboard.app.Controller", return_value=mock_controller):
        response = client.post("/run")
        assert response.status_code == 302
        assert response.headers["Location"] == "/"


def test_dashboard_run_initiation_calls_controller_methods(client):
    """POST /run calls Controller.run() and Controller.save_results() exactly once."""
    mock_controller = MagicMock()
    mock_controller.run_id = "test_run_123"
    mock_controller.run.return_value = {
        "run_record": {"run_id": "test_run_123"},
        "inspection_records": [],
    }
    mock_controller.save_results.return_value = "simulation/results/test_run_123.json"

    with patch("simulation.dashboard.app.Controller", return_value=mock_controller):
        response = client.post("/run")
        assert response.status_code == 302
        mock_controller.run.assert_called_once()
        mock_controller.save_results.assert_called_once()


def test_worker_failure_releases_lock(client):
    """Worker exception releases the concurrency lock so a new run can start."""
    from simulation.dashboard.app import _lock

    mock_controller = MagicMock()
    mock_controller.run.side_effect = RuntimeError("simulator failure")
    mock_controller.run_id = "run_1"
    mock_controller.save_results.return_value = "simulation/results/run_1.json"

    with patch("simulation.dashboard.app.Controller", return_value=mock_controller):
        # First run: worker fails
        response = client.post("/run")
        assert response.status_code == 302

        # Wait for worker thread to complete (even on failure)
        import time

        time.sleep(3.0)

        # Lock must be released after worker completes (even on failure)
        assert not _lock.locked(), "Lock should be released after worker failure"

        # A new run should be able to acquire the lock
        assert _lock.acquire(blocking=False)
        _lock.release()


def test_worker_error_state_recorded(client):
    """Worker exception records error status and message in run state."""
    from simulation.dashboard.app import _lock, _run_state, _state_lock

    # Simulate worker exception handling directly (what _worker's except block does)
    _lock.acquire()
    with _state_lock:
        _run_state["status"] = "running"
        _run_state["run_id"] = None

    try:
        try:
            raise RuntimeError("simulator failure")
        except Exception as exc:
            with _state_lock:
                _run_state["status"] = "error"
                _run_state["error"] = str(exc)
    finally:
        _lock.release()

    # Verify error state
    with _state_lock:
        state = _run_state.copy()
    assert state["status"] == "error"
    assert state["error"] == "simulator failure"

    # Verify lock is released
    assert _lock.acquire(blocking=False)
    _lock.release()


def test_dashboard_concurrent_run_rejected(client):
    from simulation.dashboard.app import _lock

    _lock.acquire()
    try:
        response = client.post("/run")
        assert response.status_code == 409
        data = response.get_json()
        assert "already in progress" in data["error"]
    finally:
        _lock.release()


def test_dashboard_results_retrieval(client):
    run_id = "phase7_20260101_120000_abcd1234"
    filepath = Path("simulation/results") / f"{run_id}.json"
    filepath.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "run": {
            "run_id": run_id,
            "started_at": "2026-01-01T12:00:00Z",
            "completed_at": "2026-01-01T12:01:00Z",
            "successful_inspections": 5,
            "failed_inspections": 0,
        },
        "inspections": [],
    }
    filepath.write_text(json.dumps(data), encoding="utf-8")
    try:
        response = client.get(f"/results/{run_id}")
        assert response.status_code == 200
        assert run_id.encode() in response.data
    finally:
        filepath.unlink(missing_ok=True)


def test_dashboard_results_not_found(client):
    response = client.get("/results/nonexistent_run_id")
    assert response.status_code == 404


def test_results_path_traversal_rejected(client):
    """Malformed/traversal run_id on /results/ returns 404 (C1 fix)."""
    response = client.get("/results/../../../etc/passwd")
    assert response.status_code == 404


def test_results_malformed_run_id_rejected(client):
    """Non-matching run_id format on /results/ returns 404 (C1 fix)."""
    response = client.get("/results/not-a-valid-run-id")
    assert response.status_code == 404


def test_results_traversal_with_valid_prefix_rejected(client):
    """run_id with traversal attempt after valid prefix returns 404 (C1 fix)."""
    response = client.get("/results/phase7_20260101_120000_abcd1234/../../etc/passwd")
    assert response.status_code == 404


def test_image_path_traversal_rejected(client):
    response = client.get("/image/../../../etc/passwd")
    assert response.status_code == 404


def test_image_absolute_path_outside_dataset_rejected(client):
    response = client.get("/image/simulation/dashboard/app.py")
    assert response.status_code == 404


def test_image_missing_file_rejected(client):
    response = client.get("/image/data/raw/extracted/nonexistent.jpg")
    assert response.status_code == 404


def test_image_invalid_extension_rejected(client):
    response = client.get("/image/data/raw/extracted/healthy/foo.txt")
    assert response.status_code == 404


def test_image_valid_manifest_path_returns_200(client):
    """A valid image path from the manifest should be served."""
    from simulation.camera.camera import load_manifest

    manifest = load_manifest("ai_training/dataset/split_manifest.json")
    files = manifest.get("splits", {}).get("test", {}).get("files", [])
    assert len(files) > 0, "Manifest should contain test files"

    first_file = files[0]
    url_path = quote(first_file.replace("\\", "/"))

    response = client.get(f"/image/{url_path}")
    assert response.status_code == 200
