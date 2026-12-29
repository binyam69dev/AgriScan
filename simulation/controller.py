"""AgriScan Phase 7 — Inspection controller.

Drives one full inspection cycle per location: camera → POST /api/predict
→ record result. Applies the approved retry and error policy.
"""

from __future__ import annotations

import os
from typing import Any, Callable, Dict, List, Optional, Tuple

from simulation.camera.camera import ImageSelection, select_test_images
from simulation.results import (
    build_inspection_record,
    build_run_record,
    generate_run_id,
    save_run_results,
)
from simulation.robot.robot import (
    CAPTURING,
    COMPLETED,
    ERROR,
    IDLE,
    MOVING,
    PROCESSING,
    RETURNING_HOME,
    Robot,
)

# Flask test client is created lazily to avoid importing backend at module load
# time (backend imports TensorFlow via ai_services).
_CREATE_APP: Any = None


def _get_create_app() -> Any:
    """Lazily import and return the Flask application factory."""
    global _CREATE_APP
    if _CREATE_APP is None:
        from backend.app import create_app

        _CREATE_APP = create_app
    return _CREATE_APP


def _make_api_call(
    image_bytes: bytes,
    client: Any,
) -> Tuple[int, Optional[Dict[str, Any]]]:
    """Send one prediction request via Flask test client.

    Uses multipart/form-data with the file field named ``image``.
    Explicitly selects the keras provider by setting AGRISCAN_PROVIDER=keras
    in the environment before the request, so the backend route's
    select_provider() resolves to KerasProvider rather than the default mock.

    Args:
        image_bytes: Raw image file bytes.
        client: Flask test client.

    Returns:
        A tuple of (status_code, result_dict_or_none). On success, result_dict
        contains the four-field prediction result. On error, result_dict is None.
    """
    # Ensure keras provider is selected (not the default mock).
    os.environ["AGRISCAN_PROVIDER"] = "keras"

    io = __import__("io")
    data = {
        "image": (io.BytesIO(image_bytes), "image.jpg"),
    }
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")

    if response.status_code == 200:
        return response.status_code, response.get_json()
    return response.status_code, None


class ControllerError(Exception):
    """Raised when the controller encounters an unrecoverable error."""


class Controller:
    """Inspection controller: camera → API → record per location."""

    MAX_RETRIES_AFTER_INITIAL: int = 3  # 3 retries after initial = 4 total attempts
    RETRYABLE_STATUS: int = 503  # HTTP 503 provider unavailable

    def __init__(
        self,
        client: Any = None,
        max_inspections: int = 5,
    ) -> None:
        self.client = client
        self._owns_client = client is None
        self.max_inspections = max_inspections
        self.robot = Robot()
        self.inspections: List[Dict[str, Any]] = []
        self.started_at: Optional[str] = None
        self.completed_at: Optional[str] = None
        self.run_id: Optional[str] = None

    def _ensure_client(self) -> None:
        """Create the Flask test client if not already provided."""
        if self.client is None:
            create_app = _get_create_app()
            app = create_app()
            self.client = app.test_client()
            self._owns_client = True

    def _call_api_with_retry(self, image_bytes: bytes) -> Tuple[int, Optional[Dict[str, Any]], int]:
        """Call the prediction API with HTTP 503 retry policy.

        Only HTTP 503 is retried, up to 3 retries after the initial attempt
        (4 attempts total). Timeouts and other errors are not retried.

        Returns:
            (final_status_code, result_dict_or_none, total_attempts)
        """
        self._ensure_client()
        client = self.client

        total_attempts = 0
        while True:
            total_attempts += 1
            status_code, result = _make_api_call(image_bytes, client)

            if status_code == 200:
                return status_code, result, total_attempts

            if status_code == self.RETRYABLE_STATUS and total_attempts <= self.MAX_RETRIES_AFTER_INITIAL:
                # Retry: PROCESSING -> CAPTURING -> PROCESSING
                continue

            # No more retries: exhausted or non-retryable error
            return status_code, None, total_attempts

    def run_inspection(self, selection: ImageSelection, inspection_index: int) -> Dict[str, Any]:
        """Run one inspection for a given image selection.

        Args:
            selection: The image selection for this location.
            inspection_index: Zero-based index (0..4) for inspection_id.

        Returns:
            A per-inspection result dictionary.
        """
        from datetime import datetime, timezone

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        inspection_id = f"inspection_{inspection_index + 1:03d}"

        # Robot: IDLE -> MOVING -> CAPTURING
        self.robot.begin_inspection()           # IDLE -> MOVING
        self.robot.arrive_at_location()          # MOVING -> CAPTURING
        self.robot.submit_to_api()               # CAPTURING -> PROCESSING

        # Read image bytes
        image_identifier = selection.image_identifier
        try:
            with open(image_identifier, "rb") as fh:
                image_bytes = fh.read()
        except OSError as exc:
            # Missing/invalid image: recoverable failure
            self.robot.inspection_failed_recoverable()  # PROCESSING -> IDLE
            return build_inspection_record(
                inspection_id=inspection_id,
                virtual_location=selection.location,
                image_identifier=image_identifier,
                source_partition=selection.source_partition,
                timestamp=timestamp,
                status="failed",
                error=f"Image file inaccessible: {exc}",
            )

        # Call API with retry policy
        status_code, result, attempts = self._call_api_with_retry(image_bytes)

        if status_code == 200 and result is not None:
            # Success: PROCESSING -> IDLE
            self.robot.inspection_succeeded()  # PROCESSING -> IDLE
            return build_inspection_record(
                inspection_id=inspection_id,
                virtual_location=selection.location,
                image_identifier=image_identifier,
                source_partition=selection.source_partition,
                timestamp=timestamp,
                status="completed",
                prediction_label=result.get("label"),
                confidence=result.get("confidence"),
                provider=result.get("provider"),
                is_uncertain=result.get("is_uncertain"),
                error=None,
            )

        # Non-success: record failure, PROCESSING -> IDLE (recoverable)
        error_message = f"API returned HTTP {status_code}"
        if status_code == self.RETRYABLE_STATUS:
            error_message += f" (provider unavailable after {attempts} attempts)"
        self.robot.inspection_failed_recoverable()  # PROCESSING -> IDLE
        return build_inspection_record(
            inspection_id=inspection_id,
            virtual_location=selection.location,
            image_identifier=image_identifier,
            source_partition=selection.source_partition,
            timestamp=timestamp,
            status="failed",
            error=error_message,
        )

    def run(self) -> Dict[str, Any]:
        """Run the full simulation: 5 inspections, then persist results.

        Returns:
            A dictionary with 'run_record' and 'inspection_records'.
        """
        from datetime import datetime, timezone

        self._ensure_client()
        self.started_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Select images from manifest
        selections = select_test_images(num_images=self.max_inspections)

        # Run inspections
        for i, selection in enumerate(selections):
            record = self.run_inspection(selection, i)
            self.inspections.append(record)

        # After all 5 inspections: IDLE -> RETURNING_HOME
        self.robot.all_inspections_processed()  # IDLE -> RETURNING_HOME

        successful = sum(1 for r in self.inspections if r["status"] == "completed")
        failed = self.max_inspections - successful

        self.completed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Generate run ID once per simulation run and retain it for persistence.
        self.run_id = generate_run_id()

        run_record = build_run_record(
            run_id=self.run_id,
            started_at=self.started_at,
            completed_at=self.completed_at,
            total_inspections=self.max_inspections,
            successful_inspections=successful,
            failed_inspections=failed,
        )

        return {
            "run_record": run_record,
            "inspection_records": self.inspections,
        }

    def save_results(self, results_dir: str = "simulation/results") -> str:
        """Persist the run results to JSON.

        Must be called after run(). Transitions RETURNING_HOME -> COMPLETED
        on success, or RETURNING_HOME -> ERROR on failure.

        Args:
            results_dir: Directory to write results to.

        Returns:
            The path to the written result file.

        Raises:
            ControllerError: If run() hasn't been called or persistence fails.
        """
        from simulation.robot.robot import RobotError

        if not self.inspections or self.started_at is None:
            raise ControllerError("run() must be called before save_results()")

        run_record = build_run_record(
            run_id=self.run_id,
            started_at=self.started_at,
            completed_at=self.completed_at,
            total_inspections=self.max_inspections,
            successful_inspections=sum(
                1 for r in self.inspections if r["status"] == "completed"
            ),
            failed_inspections=sum(
                1 for r in self.inspections if r["status"] == "failed"
            ),
        )

        try:
            filepath = save_run_results(
                run_record=run_record,
                inspection_records=self.inspections,
                results_dir=results_dir,
            )
            # Persistence succeeded: RETURNING_HOME -> COMPLETED
            self.robot.return_home_success()  # RETURNING_HOME -> COMPLETED
            return filepath
        except Exception as exc:
            # Persistence failed: RETURNING_HOME -> ERROR (terminal)
            try:
                self.robot.persistence_failed()  # RETURNING_HOME -> ERROR
            except RobotError:
                pass
            raise ControllerError(f"Failed to persist results: {exc}") from exc
