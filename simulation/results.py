"""AgriScan Phase 7 — Results persistence.

Persists run-level and per-inspection results as JSON to simulation/results/
with a unique run identifier per run. Never overwrites existing results.
Never persists probability vectors or image bytes.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Final, List, Optional

RESULTS_DIR: Final[str] = "simulation/results"
RUN_ID_PREFIX: Final[str] = "phase7"


def _utc_now_iso() -> str:
    """Return current UTC time as ISO 8601 string."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_run_id() -> str:
    """Generate a unique run identifier."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return f"{RUN_ID_PREFIX}_{timestamp}_{uuid.uuid4().hex[:8]}"


class ResultsError(Exception):
    """Raised when result persistence fails."""


def ensure_results_dir(results_dir: str = RESULTS_DIR) -> str:
    """Ensure the results directory exists and return its path."""
    os.makedirs(results_dir, exist_ok=True)
    return results_dir


def build_run_record(
    run_id: str,
    started_at: str,
    completed_at: Optional[str],
    total_inspections: int,
    successful_inspections: int,
    failed_inspections: int,
    model_source: str = "models/best_model.keras",
    image_source: str = "ai_training/dataset/split_manifest.json (test partition)",
) -> Dict[str, Any]:
    """Build a run-level result record."""
    return {
        "run_id": run_id,
        "started_at": started_at,
        "completed_at": completed_at,
        "total_inspections": total_inspections,
        "successful_inspections": successful_inspections,
        "failed_inspections": failed_inspections,
        "model_source": model_source,
        "image_source": image_source,
    }


def build_inspection_record(
    inspection_id: str,
    virtual_location: str,
    image_identifier: str,
    source_partition: str,
    timestamp: str,
    status: str,
    prediction_label: Optional[str] = None,
    confidence: Optional[float] = None,
    provider: Optional[str] = None,
    is_uncertain: Optional[bool] = None,
    error: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a per-inspection result record."""
    return {
        "inspection_id": inspection_id,
        "virtual_location": virtual_location,
        "image_identifier": image_identifier,
        "source_partition": source_partition,
        "timestamp": timestamp,
        "prediction_label": prediction_label,
        "confidence": confidence,
        "provider": provider,
        "is_uncertain": is_uncertain,
        "status": status,
        "error": error,
    }


def save_run_results(
    run_record: Dict[str, Any],
    inspection_records: List[Dict[str, Any]],
    results_dir: str = RESULTS_DIR,
) -> str:
    """Persist run-level and per-inspection results as JSON.

    Each run generates a unique output file. Existing run results are never
    overwritten.

    Args:
        run_record: Run-level result dictionary.
        inspection_records: List of per-inspection result dictionaries.
        results_dir: Directory to write results to.

    Returns:
        The path to the written result file.

    Raises:
        ResultsError: If persistence fails or a file with the same run_id
            already exists.
    """
    ensure_results_dir(results_dir)

    run_id = run_record["run_id"]
    filename = f"{run_id}.json"
    filepath = os.path.join(results_dir, filename)

    if os.path.exists(filepath):
        raise ResultsError(
            f"Result file already exists for run_id {run_id}: {filepath}"
        )

    output = {
        "run": run_record,
        "inspections": inspection_records,
    }

    try:
        with open(filepath, "w", encoding="utf-8") as fh:
            json.dump(output, fh, indent=2, ensure_ascii=False)
    except OSError as exc:
        raise ResultsError(
            f"Failed to write results to {filepath}: {exc}"
        ) from exc

    return filepath

