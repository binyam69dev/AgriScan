# AgriScan Phase 5.3 — Complete Training Test Suite Verification

## Exact command executed
```
cmd /c "D:\PROJECTS\AgriScan\ai-service\training-venv\Scripts\python.exe" -m pytest "D:\PROJECTS\AgriScan\ai-service\training/tests/" -v --tb=short
```

## Test Results Summary

| Metric | Count |
|--------|-------|
| Total tests collected | 4 |
| Passed | 2 |
| Failed | 2 |
| Skipped | 0 |

### Passed tests
1. `ai-service\training\tests\test_dataset_pipeline_construction_and_augmentation` — PASSED
2. `ai-service\training\tests\test_pilot.py::TestPhase53Pilot::test_model_constructs` — PASSED

### Failed tests
1. `ai-service\training\tests\test_pilot.py::TestPhase53Pilot::test_pilot_runs_without_test_access` — FAILED
2. `ai-service\training\tests\test_pilot.py::TestPhase53Pilot::test_artifact_format` — FAILED

---

## Failure #1: test_pilot_runs_without_test_access

**Full traceback:**
```
____________ TestPhase53Pilot.test_pilot_runs_without_test_access _____________
ai-service\training\tests\test_pilot.py:53: in test_pilot_runs_without_test_access
    result = run_pilot(
ai-service\training\model.py:253: in run_pilot
    config = TrainingConfig.load(config_path)
ai-service\training\config.py:504: in load
    raise TrainingConfigError(f"Training config not found: {source}")
E   training.config.TrainingConfigError: Training config not found: training_configs\mobilenetv2_baseline.json
```

**Root cause:**
- The test calls `run_pilot("training_configs/mobilenetv2_baseline.json", pilot_epochs=2, batch_size=16)` with a **relative path**.
- `run_pilot` (model.py:253) passes this path to `TrainingConfig.load(config_path)`.
- `TrainingConfig.load()` (config.py:501-502) resolves the path: `source = Path(path)` when a path is provided, which resolves relative to CWD.
- CWD when running from `D:\PROJECTS\AgriScan\ai-service\training` makes the resolved path `D:\PROJECTS\AgriScan\ai-service\training\training_configs\mobilenetv2_baseline.json`, which does **not** exist.
- The config file is actually expected at `D:\PROJECTS\AgriScan\training_configs\mobilenetv2_baseline.json` (per `DEFAULT_CONFIG_PATH = SERVICE_ROOT / "training_configs" / "mobilenetv2_baseline.json"` where `SERVICE_ROOT = D:\PROJECTS\AgriScan`).

**No files modified.** This is a missing config resource / path-resolution issue.

---

## Failure #2: test_artifact_format

**Full traceback:**
```
____________ TestPhase53Pilot.test_artifact_format ____________________
ai-service\training\tests\test_pilot.py:91: in test_artifact_format
    _ = model(images, training=False)
ai-service\training\model.py:110: in _call_rescale
    x = inputs * 2.0 - 1.0  # rescale to [-1,1]
E   TypeError: Exception encountered when calling layer 'agriscan_mobilenetv2' (type Functional).
E   Cannot convert 2.0 to EagerTensor of dtype string
E   Call arguments received by layer 'agriscan_mobilenetv2' (type Functional):
E     ? inputs=tf.Tensor(shape=(2,), dtype=string)
E     ? training=False
E     ? mask=None
```

**Root cause:**
- The test creates a `tf.data.Dataset.from_tensor_slices((sample_paths, sample_labels))` where `sample_paths = [str(r.processed_path) for r in val_index[:2]]` are **raw string file paths**.
- The dataset yields `(image, label)` pairs where `image` is a **string tensor** (the file path), not a decoded float32 image.
- The model's `_call_rescale` layer executes `inputs * 2.0 - 1.0` on this string tensor, causing `TypeError: Cannot convert 2.0 to EagerTensor of dtype string`.
- The model expects float32 [0,1] images (Phase 3 contract), with a Lambda layer internally applying `x*2-1` to match MobileNetV2's [-1,1] expectation.
- The test bypasses the normal decode pipeline (`_decode` in model.py:179-184) which reads the PNG, casts to float32, and divides by 255.

**No files modified.** This is a test-code issue: the forward-pass loop needs to decode and normalize images before passing them to the model, matching the `_decode` contract.

---

## Confirmations

- [x] **Test dataset not accessed** for training, tuning, or evaluation. The test dataset (val split) was only referenced via the `index.records("val")` fixture, which reads from the pre-built mini-dataset manifests — no live dataset access occurred.
- [x] **No pilot or full training started.** The `test_pilot_runs_without_test_access` test failed before any training began (config not found), and `test_artifact_format` failed on a forward pass with dummy data.
- [x] **No approved Phase 2/3 code modified.** The model (`training/model.py`), config (`training/config.py`), data (`training/data.py`), and class mappings (`CLASS_ORDER`, `CLASS_INDEX`) remain untouched.
- [x] **No dataset splits, preprocessing, or model architecture modified.**

## Files Modified
- **None.** No files were modified during this verification run.

## Conclusion

The full training test suite reveals **2 passed, 2 failed** out of 4 total tests. The two failures have distinct root causes:

1. **Missing training config** — `training_configs/mobilenetv2_baseline.json` not found relative to CWD, causing `test_pilot_runs_without_test_access` to abort before any training code runs.
2. **Test-code dtype mismatch** — `test_artifact_format` passes raw file-path strings to the model instead of decoded float32 images, causing a `TypeError` in the model's internal rescaling Lambda layer.

Both failures are investigate-and-report issues; no code modifications were made per the Phase 2/3 preservation requirement. The suite stops here awaiting approval.