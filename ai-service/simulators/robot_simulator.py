"""Robot simulation orchestrator for AgriScan Phase 7.

Coordinates the complete simulation workflow:
  1. Sample image -> simulated camera -> existing Flask prediction endpoint
  2. Existing prediction provider returns a result
  3. Response interpreter receives and interprets the result
  4. Communication and prediction failures are handled explicitly

This module integrates ONLY through the existing approved Phase 1–6 interfaces.
No Phase 1–6 source code, tests, datasets, configurations, or model artifacts
are modified or assumed to change.
"""

from __future__ import annotations

from simulators.esp32_cam_simulator import predict_via_flask_app
from simulators.response_interpreter import interpret_prediction_result
from simulators.communication_failure import (
    attempt_prediction,
    simulate_connection_refused,
    simulate_server_error,
    ServerError,
)


def run_simulation_workflow(
    app: Flask,
    *,
    image_bytes: bytes | None = None,
    format_hint: str = "jpeg",
    timeout_seconds: float = 10.0,
    max_retries: int = 1,
) -> dict:
    """Run the complete simulated robot workflow.

    Parameters
    ----------
    app:
        The AgriScan Flask application (created by ``app.py:create_app()``).
    image_bytes:
        Raw image bytes.  If ``None``, an authorized sample image is
        loaded automatically.
    format_hint:
        ``"jpeg"`` or ``"png"`` — format of the image to transmit.
    timeout_seconds:
        Maximum time in seconds for the prediction operation.
    max_retries:
        Maximum number of retries for safe 503 errors.

    Returns
    -------
    Interpreted prediction result dict with keys:
        ``label``, ``confidence``, ``provider``, ``is_uncertain``.

    Raises
    ------
    CommunicationError:
        If communication with the backend fails.
    ValueError:
        If the prediction result is invalid.
    """
    # Phase 7: P7.9 integration workflow step 1
    # Simulated camera captures/transmits image
    # (using authorized sample images; no permanent storage)

    # Phase 7: P7.9 integration workflow step 2
    # Existing Flask backend validates and processes image,
    # existing prediction provider returns a result

    # Use attempt_prediction for bounded retry / timeout logic
    def predict_with_retry():
        raw_result = predict_via_flask_app(
            app, image_bytes=image_bytes, format_hint=format_hint
        )
        return raw_result

    # P7.6: Communication failure handling with bounded retry
    raw_result = attempt_prediction(
        predict_with_retry,
        max_retries=max_retries,
        timeout_seconds=timeout_seconds,
    )

    # P7.4: Preserve existing uncertainty contract
    # The is_uncertain value is preserved exactly as returned by the
    # backend; we do NOT independently recalculate uncertainty.
    interpreted = interpret_prediction_result(raw_result)

    # P7.5: Invalid image handling is handled by the backend /
    # attempt_prediction; if we get here, the image was valid and
    # the prediction succeeded (or was gracefully handled).

    return interpreted


# ---------------------------------------------------------------------------
# Convenience function for common simulation scenarios
# ---------------------------------------------------------------------------

def simulate_robot_camera(
    app: Flask,
    *,
    image_bytes: bytes | None = None,
    format_hint: str = "jpeg",
) -> dict:
    """Simulate the ESP32-CAM capturing and transmitting an image.

    A convenience wrapper around the full workflow that only performs
    steps 1–2 (camera -> backend prediction) without the response
    interpretation step.

    Parameters
    ----------
    app:
        The AgriScan Flask application.
    image_bytes:
        Raw image bytes.  If ``None``, an authorized sample image is
        loaded.
    format_hint:
        ``"jpeg"`` or ``"png"``.

    Returns
    -------
    Raw JSON response from ``/api/predict``.
    """
    # Use attempt_prediction for bounded retry / timeout logic
    def predict_with_retry():
        return predict_via_flask_app(
            app, image_bytes=image_bytes, format_hint=format_hint
        )

    return attempt_prediction(
        predict_with_retry,
        max_retries=0,  # No retries for simple camera simulation
        timeout_seconds=10.0,
    )


# ---------------------------------------------------------------------------
# Module export symbols
# ---------------------------------------------------------------------------

__all__ = [
    "run_simulation_workflow",
    "simulate_robot_camera",
]