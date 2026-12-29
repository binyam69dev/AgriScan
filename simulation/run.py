"""AgriScan Phase 7 — CLI entry point.

Run via: python -m simulation.run
"""

from __future__ import annotations

import sys
from typing import Any

from simulation.controller import Controller


def main(argv: Any = None) -> int:
    """Run a single Phase 7 simulation.

    Args:
        argv: Command-line arguments (unused, accepted for compatibility).

    Returns:
        Exit status: 0 on success, non-zero on failure.
    """
    try:
        controller = Controller()
        result = controller.run()
        run_record = result["run_record"]
        inspections = result["inspection_records"]

        print(f"Phase 7 simulation run completed: {run_record['run_id']}")
        print(f"  Total inspections: {run_record['total_inspections']}")
        print(f"  Successful: {run_record['successful_inspections']}")
        print(f"  Failed: {run_record['failed_inspections']}")
        print(f"  Robot state: COMPLETED")

        filepath = controller.save_results()
        print(f"  Results saved to: {filepath}")

        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"Simulation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
