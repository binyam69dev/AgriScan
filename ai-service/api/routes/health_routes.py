"""Health endpoint.

Contract (Phase 1, section 3.5)::

    GET /api/health
    {"success": true, "status": "ok", "service": "agriscan-backend",
     "version": "1.0.0", "provider": "mock", "model_available": false,
     "time": "2026-12-11T10:30:00Z"}
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from flask import Blueprint, current_app

from utils.responses import success_response

bp = Blueprint("health", __name__)

# Presence check only: an artifact file being on disk does not prove it loads
# or that it was produced by the AI team. Provider validation arrives in Phase 3.
_MODEL_ARTIFACT_PATTERNS = ("*.keras", "*.h5", "*.tflite")


@bp.get("/health")
def health():
    config = current_app.config
    return success_response(
        {
            "status": "ok",
            "service": config["SERVICE_NAME"],
            "version": config["SERVICE_VERSION"],
            "provider": config["PREDICTION_PROVIDER"],
            "model_available": _model_artifact_present(config["MODEL_DIR"]),
            "time": _utc_now_iso(),
        }
    )


def _utc_now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _model_artifact_present(model_dir: str) -> bool:
    directory = Path(model_dir)
    if not directory.is_dir():
        return False
    return any(
        candidate
        for pattern in _MODEL_ARTIFACT_PATTERNS
        for candidate in directory.rglob(pattern)
    )
