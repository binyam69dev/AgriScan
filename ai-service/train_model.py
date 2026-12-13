"""AgriScan Phase 5 training entrypoint.

Phase 5.2 implements the data-side commands only:

    python train_model.py --check-data
    python train_model.py --benchmark-data

Full training (``--stage``), evaluation and artifact export arrive in 5.3.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parent
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from training.config import (  # noqa: E402
    DEFAULT_CONFIG_PATH,
    TrainingConfig,
    TrainingConfigError,
)
from training.data import (  # noqa: E402
    SPLIT_NAMES,
    DatasetError,
    DatasetPaths,
    benchmark_pipeline,
    dataset_report,
    load_index,
    strict_subsets,
)
from training.model import run_pilot  # noqa: E402
from training.system import environment  # noqa: E402

DESCRIPTION = (
    "AgriScan Phase 5 training entrypoint. Phase 5.2 provides --check-data and "
    "--benchmark-data; model training arrives in 5.3."
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="training configuration JSON (default: %(default)s)",
    )
    parser.add_argument(
        "--dataset-root",
        default=None,
        help="override dataset root (default: AGRISCAN_DATASET_ROOT or ai-service/dataset)",
    )
    parser.add_argument(
        "--check-data",
        action="store_true",
        help="verify manifests/cache and print the dataset plus strict-subset report",
    )
    parser.add_argument(
        "--benchmark-data",
        action="store_true",
        help="measure decode(+augmentation) throughput and peak RSS",
    )
    parser.add_argument(
        "--pilot",
        action="store_true",
        help="run a small training pilot (3 epochs max, train/val only, no test access)",
    )
    parser.add_argument(
        "--batches",
        type=int,
        default=30,
        help="batches to measure in --benchmark-data (default: %(default)s)",
    )
    parser.add_argument(
        "--split",
        choices=SPLIT_NAMES,
        default="train",
        help="split to benchmark (default: %(default)s)",
    )
    parser.add_argument(
        "--no-augment",
        action="store_true",
        help="benchmark decode only, without the train augmentation stack",
    )
    parser.add_argument(
        "--deep",
        action="store_true",
        help="decode every cached PNG instead of a deterministic sample",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not (args.check_data or args.benchmark_data or args.pilot):
        parser.error(
            "choose --check-data, --benchmark-data, or --pilot; model training arrives in Phase 5.3."
        )
    if args.batches < 1:
        parser.error("--batches must be positive.")

    try:
        config = TrainingConfig.load(args.config)
        paths = (
            DatasetPaths(Path(args.dataset_root).expanduser().resolve())
            if args.dataset_root
            else DatasetPaths.default()
        )
        index = load_index(
            paths,
            verify_images="full" if args.deep else "sample",
            verify_sources="sample" if args.check_data else "none",
        )
        strict = strict_subsets(index, paths)

        if args.check_data:
            print(json.dumps(dataset_report(index, strict), indent=2))

        if args.benchmark_data:
            try:
                from training.runtime import configure_tensorflow
            except ImportError as exc:
                print(
                    "error: TensorFlow is not available. Use the training venv: "
                    r".\training-venv\Scripts\python.exe -m pip install -r requirements-train.txt",
                    file=sys.stderr,
                )
                return 2
            configure_tensorflow(config)
            result = benchmark_pipeline(
                index,
                config,
                split=args.split,
                batches=args.batches,
                augment=not args.no_augment,
            )
            result["environment"] = environment()
            print(json.dumps(result, indent=2))

        if args.pilot:
            # run_pilot() applies the pilot thread limits (2/1) itself, before
            # TensorFlow is initialised. Calling configure_tensorflow() here
            # first would initialise TF with the production 4/2 values and make
            # the pilot limits silently ineffective.
            result = run_pilot(args.config, batch_size=8)
            print(json.dumps(result, indent=2))

        return 0
    except (TrainingConfigError, DatasetError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except ImportError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
