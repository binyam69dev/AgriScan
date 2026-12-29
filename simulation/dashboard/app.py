"""AgriScan Phase 8 — Dashboard Flask app.

Separate Flask application instance for the browser dashboard.
Reuses the Phase 7 simulation controller for execution.
Runs the simulation in a background worker thread to avoid blocking
the browser request. All inference flows through the Phase 7 controller
-> Flask test client -> backend /api/predict -> Keras provider.

Dashboard run status is in-memory and resets when the dashboard restarts.
Existing JSON result files remain the persistent run history.
"""

from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any

from flask import Flask, abort, jsonify, redirect, render_template, send_file, url_for

from simulation.camera.camera import load_manifest
from simulation.controller import Controller
from simulation.results import RESULTS_DIR

# --- Run ID format: phase7_YYYYMMDD_HHMMSS_xxxxxxxx (8 hex chars) ---
RUN_ID_PATTERN: re.Pattern[str] = re.compile(r"^phase7_\d{8}_\d{6}_[0-9a-f]{8}$")

# --- Paths ---
RESULTS_DIR_RESOLVED: Path = Path(RESULTS_DIR).resolve()
DATASET_ROOT: Path = Path("data/raw/extracted").resolve()
MANIFEST_PATH: Path = Path("ai_training/dataset/split_manifest.json")
ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png"})


def _is_valid_run_id(run_id: str) -> bool:
    """Return True if run_id matches the format produced by generate_run_id()."""
    return bool(RUN_ID_PATTERN.match(run_id))


def _is_path_within_results_dir(filepath: Path) -> bool:
    """Return True if resolved filepath is contained within RESULTS_DIR."""
    try:
        filepath.resolve().relative_to(RESULTS_DIR_RESOLVED)
        return True
    except ValueError:
        return False


# --- Module-level state (in-memory, resets on restart) ---
_lock: threading.Lock = threading.Lock()
_state_lock: threading.Lock = threading.Lock()
_run_state: dict[str, Any] = {
    "run_id": None,
    "status": "idle",  # idle | running | completed | error
    "filepath": None,
    "error": None,
}


def _load_approved_resolved_paths() -> set[Path]:
    """Load the set of resolved, approved image paths from the manifest."""
    try:
        manifest = load_manifest(str(MANIFEST_PATH))
    except Exception:
        return set()
    splits = manifest.get("splits", {})
    test_split = splits.get("test", {})
    files = test_split.get("files", [])
    approved: set[Path] = set()
    for entry in files:
        p = Path(entry)
        if not p.is_absolute():
            p = Path.cwd() / p
        try:
            approved.add(p.resolve(strict=False))
        except (OSError, RuntimeError):
            continue
    return approved


_APPROVED_RESOLVED: set[Path] = _load_approved_resolved_paths()


def _safe_image_path(image_identifier: str) -> Path | None:
    """Validate and resolve an image path against the dataset root and manifest.

    Returns the resolved Path if safe and approved, else None.
    Rejects path traversal, symlink escapes, missing files, and unapproved
    paths.
    """
    candidate = Path(image_identifier)
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate

    try:
        resolved = candidate.resolve(strict=False)
    except (OSError, RuntimeError):
        return None

    # Must be under DATASET_ROOT (rejects traversal and symlink escapes)
    try:
        resolved.relative_to(DATASET_ROOT)
    except ValueError:
        return None

    # Must be a regular file
    if not resolved.is_file():
        return None

    # Must have an allowed extension
    if resolved.suffix.lower() not in ALLOWED_EXTENSIONS:
        return None

    # Must be in the manifest's approved file list
    if resolved not in _APPROVED_RESOLVED:
        return None

    return resolved


def _list_saved_runs() -> list[dict[str, str]]:
    """List saved run result files from the results directory."""
    results_dir = Path(RESULTS_DIR)
    if not results_dir.is_dir():
        return []
    runs: list[dict[str, str]] = []
    for filepath in sorted(
        results_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True
    ):
        try:
            with open(filepath, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            run_record = data.get("run", {})
            runs.append(
                {
                    "run_id": run_record.get("run_id", filepath.stem),
                    "filepath": filepath.name,
                    "started_at": run_record.get("started_at", ""),
                    "completed_at": run_record.get("completed_at", ""),
                    "successful": str(run_record.get("successful_inspections", 0)),
                    "failed": str(run_record.get("failed_inspections", 0)),
                }
            )
        except (OSError, json.JSONDecodeError):
            continue
    return runs


def create_app() -> Flask:
    """Create and return the dashboard Flask application instance."""
    app = Flask(__name__, template_folder="templates")

    @app.get("/")
    def index():
        runs = _list_saved_runs()
        with _state_lock:
            state = _run_state.copy()
        return render_template("index.html", runs=runs, state=state)

    @app.post("/run")
    def run_simulation():
        if not _lock.acquire(blocking=False):
            return (
                jsonify({"error": "A simulation run is already in progress."}),
                409,
            )

        def _worker() -> None:
            try:
                controller = Controller()
                controller.run()
                filepath = controller.save_results()
                with _state_lock:
                    _run_state["run_id"] = controller.run_id
                    _run_state["status"] = "completed"
                    _run_state["filepath"] = filepath
                    _run_state["error"] = None
            except Exception as exc:  # noqa: BLE001
                with _state_lock:
                    _run_state["status"] = "error"
                    _run_state["error"] = str(exc)
            finally:
                _lock.release()

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()
        with _state_lock:
            _run_state["run_id"] = None
            _run_state["status"] = "running"
            _run_state["filepath"] = None
            _run_state["error"] = None
        return redirect(url_for("index"))

    @app.get("/status")
    def status():
        with _state_lock:
            state = _run_state.copy()
        return jsonify(state)

    @app.get("/results/<run_id>")
    def results(run_id: str):
        if not _is_valid_run_id(run_id):
            abort(404)
        filepath = (Path(RESULTS_DIR) / f"{run_id}.json").resolve()
        if not _is_path_within_results_dir(filepath):
            abort(404)
        if not filepath.is_file():
            abort(404)
        with open(filepath, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return render_template("run_result.html", run_id=run_id, data=data)

    @app.get("/image/<path:image_identifier>")
    def image(image_identifier: str):
        safe_path = _safe_image_path(image_identifier)
        if safe_path is None:
            abort(404)
        return send_file(safe_path)

    return app


# create_app is already defined at module level for imports (e.g., tests).
