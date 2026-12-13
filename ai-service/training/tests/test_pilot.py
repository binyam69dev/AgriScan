"""Phase 5.3 pilot tests: thread settings, model construction and pilot run.

The pilot runs a handful of epochs on the train/val splits only. The test
split is never opened. One pilot run is shared by the assertion tests through
a session-scoped fixture so the whole file costs a single training pass.

Thread configuration contract
-----------------------------
* ``run_pilot()`` explicitly applies intra_op=2 / inter_op=1 *before*
  ``configure_tensorflow()`` is called, so the limits are explicit and are
  not silently clamped by ``runtime.py``.
* The normal training path keeps the production values (4/2) from
  ``training_configs/mobilenetv2_baseline.json``.
"""

from __future__ import annotations

import inspect
import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

SERVICE_ROOT = Path(__file__).resolve().parents[2]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from training.config import TrainingConfig  # noqa: E402
from training.data import DatasetPaths, load_index  # noqa: E402
from training.model import build_model, run_pilot  # noqa: E402

CONFIG_PATH = SERVICE_ROOT / "training_configs" / "mobilenetv2_baseline.json"
PILOT_EPOCHS = 2
PILOT_BATCH_SIZE = 8

pytestmark = pytest.mark.realdata


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session", autouse=True)
def _service_root_cwd():
    """run_pilot() writes artifacts with paths relative to ai-service/."""
    previous = os.getcwd()
    os.chdir(SERVICE_ROOT)
    try:
        yield
    finally:
        os.chdir(previous)


@pytest.fixture(scope="session")
def config() -> TrainingConfig:
    return TrainingConfig.load(str(CONFIG_PATH))


@pytest.fixture(scope="session")
def index(config: TrainingConfig) -> Any:
    return load_index(
        DatasetPaths.default(),
        verify_images="none",
        verify_sources="none",
    )


@pytest.fixture(scope="session")
def pilot_result() -> dict[str, Any]:
    """One pilot run, shared by every assertion that needs metrics."""
    return run_pilot(
        str(CONFIG_PATH),
        pilot_epochs=PILOT_EPOCHS,
        batch_size=PILOT_BATCH_SIZE,
    )


# ---------------------------------------------------------------------------
# Thread configuration
# ---------------------------------------------------------------------------

def test_run_pilot_applies_pilot_thread_settings():
    """run_pilot() sets 2/1 explicitly, before TensorFlow is configured."""
    source = inspect.getsource(run_pilot)

    intra = 'object.__setattr__(config.threads, "intra_op", 2)'
    inter = 'object.__setattr__(config.threads, "inter_op", 1)'
    assert intra in source
    assert inter in source

    configured_at = source.index("configure_tensorflow(config)")
    assert source.index(intra) < configured_at
    assert source.index(inter) < configured_at


def test_run_pilot_batch_size_default_is_32():
    """The normal default stays 32; the CLI opts into 8 for pilot runs."""
    default = inspect.signature(run_pilot).parameters["batch_size"].default
    assert default == 32


def test_cli_pilot_uses_batch_size_8_without_preconfiguring_tf():
    """The CLI passes batch_size=8 and lets run_pilot() configure TF first."""
    cli = (SERVICE_ROOT / "train_model.py").read_text(encoding="utf-8")
    assert "run_pilot(args.config, batch_size=8)" in cli

    pilot_branch = cli.split("if args.pilot:", 1)[1].split("return 0", 1)[0]
    assert "configure_tensorflow(config)" not in pilot_branch, (
        "The CLI must not initialise TensorFlow before run_pilot(), otherwise "
        "the pilot thread limits (2/1) are silently ignored."
    )


def test_production_config_keeps_4_2_threads(config: TrainingConfig):
    """The production configuration is not mutated by the pilot path."""
    assert config.threads.intra_op == 4
    assert config.threads.inter_op == 2


# ---------------------------------------------------------------------------
# Construction and pilot run
# ---------------------------------------------------------------------------

def test_model_constructs(config: TrainingConfig, index: Any):
    """MobileNetV2 builds with the expected input contract."""
    model = build_model(
        config,
        num_classes=len(index.stats["class_order"]),
        dropout=config.model.dropout,
    )
    assert model is not None
    assert model.input_shape == (None, 224, 224, 3)
    assert model.output_shape == (None, len(index.stats["class_order"]))


def test_pilot_returns_complete_result(pilot_result: dict[str, Any]):
    """The pilot reports timing, memory, artifact and metric fields."""
    expected = {
        "wall_time_seconds",
        "peak_rss_bytes",
        "model_path",
        "model_size_bytes",
        "history",
        "val_macro_f1",
        "val_diseased_recall",
        "val_accuracy",
        "val_f1_micro",
    }
    assert expected.issubset(pilot_result)

    assert isinstance(pilot_result, dict)
    assert np.isfinite(pilot_result["wall_time_seconds"])
    assert pilot_result["wall_time_seconds"] > 0
    assert pilot_result["peak_rss_bytes"] > 0

    history = pilot_result["history"]
    assert len(history["loss"]) == PILOT_EPOCHS
    assert len(history["val_loss"]) == PILOT_EPOCHS


def test_pilot_does_not_start_full_training(pilot_result: dict[str, Any]):
    """The pilot is bounded: only PILOT_EPOCHS epochs are run."""
    assert len(pilot_result["history"]["loss"]) == PILOT_EPOCHS
    assert PILOT_EPOCHS < 5


def test_pilot_model_artifact(pilot_result: dict[str, Any]):
    """The saved .keras artifact exists, is small, and reloads."""
    import tensorflow as tf

    model_path = Path(pilot_result["model_path"])
    assert model_path.is_file()
    assert model_path.suffix == ".keras"
    assert pilot_result["model_size_bytes"] < 50 * 1024 * 1024
    assert model_path.stat().st_size == pilot_result["model_size_bytes"]

    loaded = tf.keras.models.load_model(str(model_path), compile=False)
    sample = np.random.rand(2, 224, 224, 3).astype(np.float32)
    output = loaded(sample, training=False)
    assert tuple(output.shape) == (2, 6)
    assert np.all(np.isfinite(output.numpy()))


# ---------------------------------------------------------------------------
# Metric validity
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "key",
    ["val_macro_f1", "val_diseased_recall", "val_accuracy", "val_f1_micro"],
)
def test_metric_is_valid_score(pilot_result: dict[str, Any], key: str):
    value = pilot_result[key]
    assert isinstance(value, float)
    assert np.isfinite(value)
    assert 0.0 <= value <= 1.0


def test_val_macro_f1_is_not_a_loss_value(pilot_result: dict[str, Any]):
    """val_macro_f1 must be a score, never the loss it must not fall back to."""
    assert 0.0 <= pilot_result["val_macro_f1"] <= 1.0
    losses = pilot_result["history"]["val_loss"]
    assert all(isinstance(loss, float) for loss in losses)


def test_pilot_metrics_json_saved(pilot_result: dict[str, Any]):
    """pilot_metrics.json is written next to the model artifact."""
    metrics_path = Path(pilot_result["model_path"]).parent / "pilot_metrics.json"
    assert metrics_path.is_file()

    with metrics_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    required = {"val_macro_f1", "val_diseased_recall", "val_accuracy", "val_f1_micro"}
    assert required.issubset(data)
    for key in required:
        assert data[key] == pytest.approx(pilot_result[key])
