# GitHub and Data Management

## 1. Purpose and Scope

This document covers Git collaboration, phase-gate authorization, dataset and model artifact management, secrets handling, reproducibility policies, terminology, accepted limitations, and testing strategy for AgriScan. No files are created or modified by this document except itself.

## 2. Repository and Branch

**Repository:** `https://github.com/binyam69dev/AgriScan.git`

**Default branch:** `backup/pre-flutter-development`

**Remote tracking:** `origin/backup/pre-flutter-development`

## 3. Collaboration Workflow

1. Clone the repository:

   ```powershell
   git clone https://github.com/binyam69dev/AgriScan.git
   cd AgriScan
   ```

2. Verify the branch:

   ```powershell
   git branch --show-current
   ```

   Expected: `backup/pre-flutter-development`

3. Create a feature branch for new work.
4. Implement and test changes.
5. Request review before committing.
6. Commit and push only after explicit owner authorization.

**Rules:**

- Do not force-push.
- Do not merge without approval.
- Do not switch branches during active work.
- Do not stage, commit, push, merge, reset, stash, or clean without authorization.

## 4. Phase Gates and Authorization

Per `development-roadmap.md`:

- A phase must not begin implementation until its required technical dependencies and contracts are satisfied and the user explicitly authorizes proceeding.
- Commit and push occur only after the user approves the exact file list and completed phase.
- A phase is not considered complete merely because implementation has started.
- No phase automatically authorizes the next phase.
- Phase 1, Phase 2, Phase 3, and Phase 4 have been reviewed and explicitly approved. Phases 5–7 remain planned.

## 5. Protected and Locally Maintained Files

The following files are protected and must not be modified, deleted, staged, or committed:

| File | Status | Hash | Size |
|------|--------|------|------|
| `development-roadmap.md` | Tracked, pre-existing modification, unstaged, uncommitted | `0fed4db6e13cd82eea987731c04adf6474f6180f` | N/A (text file) |
| `gitlog.txt` | Untracked, zero bytes | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | 0 |

## 6. Dataset and Model Artifact Management

### Dataset (Phase 5)

- Source: PlantVillage tomato leaf images from `mohanty/PlantVillage` at approved revision `9e975...fa1e7`.
- Raw dataset images stored under `data/raw/`.
- Processed dataset images stored under `data/processed/`.
- Raw and processed images must **not** be committed to Git or publicly redistributed without appropriate licensing and approval (`NFR-P5-002`).
- Licensing is unresolved; assume the stricter applicable terms.
- Preserve attribution to Hughes, Salathé, and Mohanty where required.

### Model Artifacts (Phase 6)

- Trained `.keras` model artifacts stored under `models/`.
- Model artifacts must not be committed to Git or publicly redistributed without approval.
- Artifacts include model file, mapping, metadata, configuration, seed, logs, metrics, duration, size, and SHA-256 checksum.

**Excluded classes:** `Target_Spot`, `Tomato_Yellow_Leaf_Curl_Virus`, `Tomato_mosaic_virus`, `Spider_mites` are outside the initial six-class scope and must not be treated as supported diagnoses.

## 7. Raw and Processed Dataset Exclusions

Raw and processed dataset images are large binary files that must not be casually committed.

**Exclusion pattern in root `.gitignore`:**

```gitignore
data/**
!data/.gitkeep
```

**Git behavior note:**

- `data/*` matches only immediate children of `data/` and does **not** recursively exclude nested subdirectories such as `data/raw/` or `data/processed/`.
- `data/**` recursively matches all files and directories under `data/`.
- `!data/.gitkeep` re-includes the placeholder file so the directory structure can be tracked.
- `data/**` is the more robust pattern for complete recursive exclusion.

### Model Artifact Exclusions

**Exclusion pattern in root `.gitignore`:**

```gitignore
models/**
!models/.gitkeep
```

This excludes trained model artifacts under `models/` while allowing a `.gitkeep` placeholder.

### Secrets, `.env`, and Environment Files

| Item | Policy |
|------|--------|
| `.env` | Must not be committed. Contains real secrets. |
| `.env.*` | Must not be committed. Environment-specific secrets. |
| `secrets.*` | Must not be committed. |
| `*.secret` | Must not be committed. |
| `.env.example` | Template only. Must not contain secrets. May be tracked. |

**Current state:** No `.env` or `.env.example` file exists in the repository.

**Exclusion in root `.gitignore`:**

```gitignore
.env
.env.*
secrets.*
*.secret

# Preserve example environment file
!.env.example
```

### Caches, Logs, and Temporary Files

**Exclusions in root `.gitignore`:**

| Pattern | Purpose |
|---------|---------|
| `.venv/`, `venv/`, `env/`, `ENV/` | Python virtual environments |
| `__pycache__/`, `*.py[cod]`, `*.pyo`, `*.pyd` | Python bytecode and caches |
| `.pytest_cache/`, `.coverage`, `htmlcov/`, `coverage.xml` | pytest and coverage caches |
| `*.log`, `logs/`, `tmp/`, `temp/` | Logs and temporary runtime files |
| `.idea/`, `.vscode/`, `*.swp`, `*.swo` | IDE files |
| `.DS_Store`, `Thumbs.db` | OS files |

### Flutter Build Outputs (Future)

Flutter is not part of the current repository. When Flutter is introduced, add:

```gitignore
build/
.dart_tool/
*.apk
```

This is a future consideration, not a current requirement.

## 8. Reproducibility and Provenance

- Record dataset source, revision, retrieval details, licensing evidence, and preparation configuration.
- Record training configuration, seed, data manifest, software environment, and training evidence.
- Record dependency versions (pinned exact versions in requirements files).
- Record test results and verification evidence.
- Teammates must be able to reproduce setup using project documentation on Windows 10/11 without physical robot hardware (`NFR-P7-004`).

## 9. Obtaining Datasets and Model Artifacts Independently

Teammates obtain required datasets and model artifacts only through approved processes:

- Dataset: Download from the approved source at the pinned revision. Verify file existence, decoding, class membership, and counts.
- Model artifacts: Produced in Phase 6 training. Not available for download until Phase 6 implementation is authorized.
- Neither datasets nor model artifacts are committed to the repository.

## 10. Avoiding Accidental Large-File Commits or Sensitive Data Exposure

- Review `git status` and `git diff --stat` before committing.
- Do not use `git add .` or `git add -A`. Stage only explicitly reviewed files.
- Check for large files before committing.
- Never commit secrets, API keys, passwords, or tokens.
- Verify that dataset, model, cache, log, and temporary files are not staged.

## 11. Decisions Requiring Owner Approval

| Decision | Status |
|----------|--------|
| Creation of `.gitignore` | Outside Phase 3; separate repository-hygiene decision |
| Exact `.gitignore` content | Proposed, not yet approved |
| Dataset download and redistribution | Licensing unresolved; requires approval before public redistribution |
| Model artifact redistribution | Requires approval |

## 12. Glossary

### AI Service and Providers

| Term | Definition |
|------|-----------|
| AI service | The independent software component under `ai_services/` that provides image preprocessing, provider interface, provider selection, confidence rules, and provider-unavailability handling. Must never import Flask or backend application modules. |
| Provider | A replaceable implementation of the `AIProvider` interface that produces six-class probability predictions from a preprocessed input tensor. Initial providers: `mock` and `keras`. |
| Mock provider | A deterministic provider (`provider_id == "mock"`) used for development and testing without a trained model artifact. Always available in Phase 3. |
| Keras provider | A provider (`provider_id == "keras"`) for real model inference through TensorFlow/Keras. Requires `models/best_model.keras` and TensorFlow. |
| AIProvider interface | The abstract base class defining `provider_id` and `predict(input_tensor)` that all providers must implement. |

### Class Probabilities and Decision Rule

| Term | Definition |
|------|-----------|
| Class probability | A numeric value in `[0.0, 1.0]` representing the model's estimated probability for one of the six tomato leaf classes. |
| Six-class probability mapping | An ordered dictionary keyed by class name containing exactly six probabilities: `Bacterial_spot`, `Early_blight`, `Late_blight`, `Leaf_Mold`, `Septoria_leaf_spot`, `healthy`. |
| Canonical class order | The fixed insertion order of the six classes: 1) `Bacterial_spot`, 2) `Early_blight`, 3) `Late_blight`, 4) `Leaf_Mold`, 5) `Septoria_leaf_spot`, 6) `healthy`. |
| `p_healthy` | The probability of the `healthy` class, extracted from the six-class probability mapping. |
| `p_diseased` | The sum of the probabilities of the five disease classes: `Bacterial_spot` + `Early_blight` + `Late_blight` + `Leaf_Mold` + `Septoria_leaf_spot`. |
| Confidence | `max(p_healthy, p_diseased)`. A model score, not a calibrated probability of correctness. |
| Confidence threshold | `0.80`, inclusive. Confidence below 0.80 returns `unknown`. Confidence at least 0.80 proceeds to the healthy/diseased decision. |
| Healthy decision boundary | `0.50`. When confidence >= 0.80 and `p_healthy` >= 0.50, the label is `healthy`. When confidence >= 0.80 and `p_healthy` < 0.50, the label is `diseased`. |
| Label | The public API output: one of `healthy`, `diseased`, or `unknown`. |
| `is_uncertain` | A boolean that is `true` exactly when `label` is `unknown`, otherwise `false`. |
| Decision rule D2 | The approved confidence and uncertainty rule: aggregate six-class probabilities into `p_healthy` and `p_diseased`, compute `confidence = max(p_healthy, p_diseased)`, apply the 0.80 threshold and 0.50 healthy boundary. |

### Preprocessing, Image, Tensor, and Inference

| Term | Definition |
|------|-----------|
| Preprocessing | The approved image transformation pipeline: RGB conversion, resize to 224×224 using bilinear interpolation without cropping, float32 conversion, normalization by `/255.0`, and batch dimension addition. Owned by Phase 3 `ai_services/preprocessing/`. |
| Decoded image | An already-decoded `PIL.Image.Image` object produced by Phase 4 upload validation and decoding. Phase 3 receives this as input to preprocessing. |
| Normalized tensor | The preprocessed output: a `numpy.ndarray` with shape `(1, 224, 224, 3)`, dtype `float32`, values in `[0,1]`. |
| Batch dimension | The leading dimension of size 1 in the normalized tensor shape `(1, 224, 224, 3)`, representing a single-image batch. |
| Inference | The process of running a provider's `predict()` method on a normalized tensor to produce six-class probabilities, followed by aggregation into the public prediction result. |
| MobileNetV2 rescaling | The model-specific conversion from `[0,1]` to `[-1,1]`, performed inside the Keras provider/model (Phase 7), not in shared preprocessing. |

### Dataset, Raw Data, Processed Data, Split, and Model Artifact

| Term | Definition |
|------|-----------|
| Dataset | The approved PlantVillage tomato leaf image collection from `mohanty/PlantVillage` at approved revision `9e975...fa1e7`. Initial scope: six tomato leaf classes. |
| Raw data | Original dataset images stored under `data/raw/`. Must not be committed to Git or redistributed without approval. |
| Processed data | Prepared dataset images stored under `data/processed/`. Must remain traceable to source images and manifests. Must not be committed to Git or redistributed without approval. |
| Data split | The group-based 70/15/15 training/validation/test split with no group or hash crossing split boundaries. Owned by Phase 5. |
| Model artifact | The trained `.keras` model file plus mapping, metadata, configuration, seed, logs, metrics, duration, size, and SHA-256 checksum. Owned by Phase 6. |
| Excluded classes | `Target_Spot`, `Tomato_Yellow_Leaf_Curl_Virus`, `Tomato_mosaic_virus`, `Spider_mites` — outside the initial six-class scope and not supported diagnoses. |

### Backend, API, Simulation, and Hardware

| Term | Definition |
|------|-----------|
| Backend | The Flask HTTP application under `backend/` providing application factory, configuration, health endpoint, error handling, logging, and startup. Owned by Phase 2. |
| API | The HTTP interface. Phase 2 provides `GET /api/health`. Phase 4 provides `POST /api/predict`. |
| Health endpoint | `GET /api/health` returning HTTP `200` with exact body `{"status":"ok"}`. Independent of AI providers, model artifacts, TensorFlow, preprocessing, and prediction logic. |
| Simulation | Hardware-free software simulation under `simulation/`, owned by Phase 7. Uses mock clients, sample images, and software workflows. No physical robot or ESP32-CAM required. |
| Hardware integration | Future integration with physical camera and robot. Not available for Phase 1–3. Requires authentication and network security review before LAN or hardware exposure. |

### Phase-Specific Responsibilities and Boundaries

| Phase | Focus | Location |
|-------|-------|----------|
| Phase 1 | Requirements, system analysis, software design | Repository root Markdown documentation |
| Phase 2 | Flask backend foundation | `backend/` |
| Phase 3 | Independent AI service contracts, confidence rules, provider selection, mock provider, preprocessing foundations, provider-unavailability handling | `ai_services/` |
| Phase 4 | Prediction API, image reception, upload validation, decoding, preprocessing integration, prediction coordination | `backend/app/routes/predict.py`, `backend/app/services/`, `ai_services/preprocessing/` |
| Phase 5 | Dataset preparation, verification, duplicate detection, manifests, group-based splitting | `ai_training/dataset/`, `data/` |
| Phase 6 | Six-class model training, evaluation, artifact export | `ai_training/training/`, `ai_training/evaluation/`, `models/` |
| Phase 7 | Real model integration, API compatibility, simulation, end-to-end testing | `ai_services/providers/keras_provider.py`, `backend/`, `simulation/`, `tests/` |

### Notes

- The public prediction result contains exactly four fields: `label`, `confidence`, `provider`, `is_uncertain`. Six-class probabilities are internal and not exposed publicly.
- TensorFlow is not a Phase 3 dependency. `import ai_services` must succeed without TensorFlow installed.
- EXIF orientation correction and transparent-image compositing are explicitly deferred. They are not implemented in Phase 3 and are not assumed approved for future phases.
- `.gitignore` does not exist in the repository. Dataset, model, cache, log, and secret exclusions are recommended but not enforced.

## 13. Accepted Limitations

### Dataset Limitations

- **PlantVillage-only data:** Evaluation uses PlantVillage data and does not establish real-world outdoor performance. Performance with different cameras, lighting, backgrounds, and field conditions is unverified.
- **Unresolved biological leaf identity:** 2,353 images (25.2% of the full dataset) have unresolved biological leaf identity, which may introduce label noise. Biological-leaf-independent, unseen-leaf, or field-level performance cannot be claimed without appropriate independent evaluation.
- **Near-duplicate pairs crossing splits:** 4,252 near-duplicate pairs cross train/validation/test splits (3,038 same-class, 1,214 cross-class), introducing potential optimistic bias in evaluation. Tier 2 and Tier 3 reduce but do not eliminate leakage.
- **Class imbalance:** `Leaf_Mold` (664 training images) and `Early_blight` (683 training images) are the smallest classes and carry the highest risk of per-class failure.

### Model Performance Limitations

- **Research baseline, not production-ready:** The Phase 6 checkpoint (`models/best_model.keras`) is accepted as a research baseline with documented deviations. It is not field-ready, not production-ready, and not fully compliant with the originally approved training protocol.
- **Documented training deviations:**
  1. Data augmentation not implemented (config specifies augmentation; training applied none).
  2. Preprocessing configuration mismatch (config specifies `[-1,1]` rescaling; implementation uses `[0,1]` — parity preserved but MobileNetV2 pretrained weights expect `[-1,1]`).
  3. Stricter evaluator thresholds applied by default without owner authorization.
  4. Training evidence incomplete (`train_time_seconds`, `final_train_loss`, `final_train_acc` are null).
  5. Checkpoint test fixture defect (`tmp_path` not declared as parameter — test-code defect only, checkpoint unaffected).
- **MobileNetV2 inference on CPU:** The model has 2,265,670 parameters. CPU inference may be slow for sequential inspections. No real-time requirement exists for the simulation.
- **No retraining:** D-09 authorized only the first controlled MobileNetV2 training run; no further training without owner approval.

### Licensing and Redistribution Restrictions

| Attribute | Value |
|-----------|-------|
| Dataset license | CC BY-SA 3.0 ShareAlike |
| Attribution | Required — Hughes, Salathé, and Mohanty, PlantVillage Dataset, Digital Epidemiology Lab, EPFL (HuggingFace revision `9e97599868962bd0079b8db4b7f1efa9185fa1e7`) |
| Pretrained weights license | Unverified — CC BY-SA 3.0 ShareAlike inferred, no authoritative evidence verified |
| Internal dataset use / model training | Permitted internally |
| Internal model retention | Permitted internally |
| Redistribution of dataset subsets | NOT APPROVED — legal review required |
| Redistribution of trained weights | NOT APPROVED — legal review required |
| External model sharing | NOT APPROVED |
| Production deployment / field diagnosis claims | Not authorized |

**No redistribution** of datasets, trained weights, or model artifacts is authorized without separate legal review. Internal use only.

### Software-Only Virtual Robot

- **No physical robot hardware:** The robot is software-only and virtual. No physical robot, GUI, actuators, or hardware dependencies are required or supported.
- **No camera hardware integration:** Images are loaded from disk via manifest paths, not captured from a physical camera.
- **No Flutter/mobile implementation:** The current scope is Python CLI simulation only. No mobile application exists.

### Flask Version Discrepancy (R-P7-009)

| Item | Value |
|------|-------|
| Declared in `backend/requirements.txt` | `Flask==3.1.3` |
| Installed runtime version | `Flask 3.0.3` |
| Status | Environment verification item; no dependency changes made |

The simulation runs with the installed Flask 3.0.3. The declared requirement (3.1.3) and installed version (3.0.3) do not match. This discrepancy is documented but not resolved.

## 14. Proposed Future Work

The following items are **proposed future work only**. None are implemented, authorized, or in progress.

### Hardware Integration

- Physical robot hardware integration for real-world inspection.
- Camera hardware integration for live image capture.
- Actuator control for robot movement between locations.

### Mobile Application

- Flutter mobile application for field deployment.
- Mobile camera capture and image upload.
- On-device or remote model inference.

### Model Improvement

- Additional authorized training runs (requires separate owner decision).
- Data augmentation implementation to match approved configuration.
- Preprocessing configuration correction to match MobileNetV2 expectations (`[-1,1]` rescaling).
- Model evidence completion (persist `train_time_seconds`, `final_train_loss`, `final_train_acc`).

### Broader Real-World Dataset Validation

- Evaluation on non-PlantVillage datasets.
- Field condition testing (different cameras, lighting, backgrounds).
- Biological-leaf-independent validation.
- Unseen-leaf and field-level performance claims.

### Deployment and Licensing Review

- Legal review for dataset and model redistribution.
- Production deployment authorization.
- Field diagnosis claim authorization.
- Flask version alignment (declare 3.1.3 vs installed 3.0.3).

Future work items are **not** implied to be implemented. Each requires separate owner approval, technical design, and implementation before inclusion.

## 15. Testing Strategy

### Testing Levels and Phase Ownership

| Test Level | Coverage | Owning Phase |
|------------|----------|--------------|
| Unit | Backend configuration, startup behavior, foundational error handling | 2 |
| AI service unit | Provider contracts, mock behavior, confidence rules, invalid provider output | 3 |
| Preprocessing unit | Image decoding, validation, RGB conversion, resizing, normalization, output shape | 4 |
| API foundation | Health endpoint, 404, 405, and foundational 500 behavior | 2 |
| Prediction API | Actual upload validation, success response, prediction coordination, and applicable error codes | 4 |
| Provider integration | AI service and mock provider contract | 3 |
| Prediction integration | Flask prediction route, backend service, and AI provider | 4 |
| Real-model integration | Keras provider, model artifact, inference, and API compatibility | 7 |
| Contract regression | Health response, provider result contract, prediction response schema, and approved earlier interfaces | From Phase 2 onward |
| Dataset integrity | Source revision, counts, decoding, hashes, duplicates, groups, split integrity, and leakage | 5 |
| Model training | Six-class training configuration, reproducibility, pilot, and approved full run | 6 |
| Model evaluation | Validation/test separation, six-class metrics, binary API aggregation, class mapping, and acceptance criteria | 6 |
| Artifact verification | Model file, metadata, checksum, and reloadability | 6; real provider loading in 7 |
| Simulation | Camera submission, robot workflow, timeouts, eligible retries, and failures | 7 |
| Security and regression | Upload limits, data handling, dependency changes, and earlier-phase compatibility | Across applicable phases |

A later phase may add integration or regression tests for earlier contracts, but it must not redefine or weaken those contracts.

### Test Data Policy

- Generate synthetic images programmatically for software and preprocessing tests.
- Use approved sample images where real image behavior must be verified.
- Synthetic images are test fixtures only and must never be used as model accuracy evidence.
- Dataset accuracy evaluation must use the approved dataset manifests and official training, validation, and test splits.
- Test images must not be silently added to training or evaluation datasets.
- Test fixtures must cover valid and invalid image inputs without requiring physical camera hardware.

### Decision Rule Boundary Tests

The approved decision rule uses a six-class model output aggregated into a binary healthy/diseased decision:

- `p_healthy` = probability of the healthy class.
- `p_diseased` = sum of the five disease-class probabilities.
- Confidence = `max(p_healthy, p_diseased)`.
- Confidence below `0.80` returns `unknown`.
- Confidence at least `0.80` and `p_healthy` at least `0.50` returns `healthy`.
- Confidence at least `0.80` and `p_healthy` below `0.50` returns `diseased`.

The confidence threshold is inclusive at `0.80`.

Additional tests:

- `is_uncertain` is true exactly when the label is `unknown`.
- NaN, infinity, negative probabilities, probabilities above 1, malformed vectors, and invalid probability distributions are rejected as provider errors.
- Invalid provider output must not be converted into an `unknown` prediction.
- Confidence threshold configuration must be validated within the approved `[0.5, 1.0]` range.
- Six-class probability aggregation must preserve the approved class mapping.
- Disease probability must equal the sum of the five disease-class probabilities.
- Binary API output must not be confused with six-class model training or evaluation output.

These tests belong to Phase 3 for the provider result and decision rule foundations, and must be repeated through the prediction API in applicable later phases.

### Backend API Tests — Phase 2

Verify:

- Backend application starts successfully.
- Configuration validation behaves as approved, including `HOST=127.0.0.1`, `PORT=5000`, and `DEBUG=False` defaults.
- Invalid configuration is caught at startup, prints a concise safe stderr message, exits with status `1`, emits no traceback, and starts no server or listener.
- `GET /api/health` returns HTTP 200.
- Health response exactly matches `{"status":"ok"}` with no trailing newline or extra whitespace.
- Health works without AI providers, TensorFlow, or model artifacts.
- Unknown routes return the approved 404 response.
- Unsupported methods return the approved 405 response.
- Unexpected backend errors return the approved 500 response.
- Error responses use the approved JSON structure and exact Phase 2 messages.
- Logs do not expose tested secrets, request query values, exception details, or tracebacks.

Phase 2 must not require `/api/predict`, image preprocessing, AI provider logic, or TensorFlow.

### Backend API Tests — Phase 4

Verify:

- Valid image upload returns the approved prediction response contract.
- Missing image returns 400 `MISSING_IMAGE`.
- Empty file returns 400 `EMPTY_FILE`.
- Invalid image returns 400 `INVALID_IMAGE`.
- Oversized request returns 413 `FILE_TOO_LARGE`.
- Unsupported format returns 415 `UNSUPPORTED_FORMAT`.
- Provider-unavailable behavior is handled according to the approved contract.
- Prediction request processing does not permanently store uploaded images.
- Health response and behavior remain unchanged.

### Error Verification Rule

A documented error code or simulated response is not sufficient evidence that the underlying feature works. Acceptance requires testing the actual implemented behavior through the owning module or API.

### Dataset Integrity Tests — Phase 5

Verify:

- Dataset source and pinned revision.
- Licensing records and attribution.
- Expected class folders.
- File counts and final retained counts.
- Image decoding and integrity.
- SHA-256 hashes.
- Exact duplicate detection.
- Cross-class duplicate identification.
- Near-duplicate grouping.
- Group manifest consistency.
- Split ratios and recorded seed.
- Class distribution across splits.
- Group-based train/validation/test separation.
- No exact hash crossing splits.
- No approved group crossing splits.
- Exclusion log completeness.
- Dataset preparation reproducibility.

Counts must be derived from actual prepared data and manifests. Historical counts in documentation must not replace verification.

### Training and Evaluation Tests — Phase 6

Verify:

- Approved MobileNetV2 model architecture and six-class output mapping.
- Approved training configuration and seed.
- Training data used only for training.
- Validation data used for model selection and permitted threshold decisions.
- Test set remains untouched until final evaluation.
- Training and validation metrics are recorded.
- Test metrics are computed only after model selection.
- Six-class evaluation metrics are reported correctly.
- Six-class macro F1 is calculated correctly.
- Per-class precision, recall, F1, and confusion matrix are reported.
- Binary API aggregation is evaluated separately from six-class model performance.
- Confusion matrix and false-healthy rate are calculated correctly.
- Unknown prediction rate is reported.
- Training duration and resource usage are recorded.
- Model size and checksum are recorded.
- Artifact and metadata export succeeds.
- Model artifact can be reloaded in the approved training environment.

### Phase 6 Model Acceptance Targets

The approved targets are:

- Six-class macro F1 ≥ 0.90
- Diseased-to-healthy error rate ≤ 2%
- Healthy-to-healthy accuracy ≥ 90%
- Unknown prediction rate ≤ 10%

These are evaluation targets, not guarantees of field performance. Model acceptance requires evaluation evidence against these approved criteria. Any unmet target must be explicitly reported and reviewed; it must not be silently redefined.

### Model Artifact and Integration Tests — Phase 6

Verify:

- Expected model artifact exists.
- Artifact checksum matches recorded metadata.
- Six-class mapping and configuration are present.
- Artifact is reloadable in the approved environment.
- Evaluation results correspond to the artifact being accepted.

### Phase 7

Verify:

- Keras provider loads the approved artifact.
- Missing artifact produces the approved provider-unavailable behavior.
- Invalid or tampered artifact is rejected.
- Real inference returns the established provider result contract.
- Six-class model output is aggregated according to the approved binary decision rule.
- Prediction API integration preserves response schema.
- Mock provider remains usable.
- Health endpoint remains independent of model availability.
- Real inference and preprocessing are compatible.
- Full regression tests pass.

### Simulation Tests — Phase 7

Verify software-only scenarios:

- Simulated camera produces a valid image.
- Camera submits an image using the approved HTTP contract.
- Backend processes the request.
- Simulated robot receives the result.
- Healthy result produces the approved software decision.
- Diseased result produces the approved software decision.
- Unknown result is handled safely.
- Invalid upload and provider failures are handled correctly.
- Timeout behavior is tested.
- Eligible transient errors are retried according to the approved retry policy.
- Permanent 400, 413, and 415 errors are not retried.
- Simulation never sends real actuator commands.

Simulation must not require physical robot or ESP32-CAM hardware.

### Regression and Change Review

Before phase acceptance:

1. Inspect the actual implementation and changed files.
2. Run the phase-specific tests.
3. Record all test failures.
4. Verify interfaces and earlier approved contracts.
5. Check for unintended regressions in earlier phases.
6. Review dependency and configuration changes.
7. Verify tests have not been removed, weakened, or bypassed to obtain a passing result.
8. Update affected documentation.
9. Record exact test commands and output.
10. List unresolved issues and limitations.
11. Present verification evidence for review.
12. Wait for explicit user acceptance.

Failing tests must not be deleted, weakened, skipped, or hidden simply to make a phase pass.

### Phase Acceptance Gates

| Phase | Required Acceptance Evidence |
|-------|------------------------------|
| 1 | Approved requirements, architecture, contracts, roadmap, and design documentation |
| 2 | Backend startup, configuration, health endpoint, foundational errors, and tests |
| 3 | AI provider interface, mock provider, confidence rule, invalid output handling, and tests |
| 4 | Actual image upload, validation, preprocessing, prediction API, response/error contracts, and tests |
| 5 | Verified dataset source, manifests, grouping, splits, duplicate analysis, and leakage report |
| 6 | Approved six-class training configuration, pilot/full run evidence as authorized, evaluation, artifact, and metrics |
| 7 | Real model integration, API compatibility, simulation, end-to-end tests, and regression evidence |

Phase 1, Phase 2, Phase 3, and Phase 4 have been reviewed and explicitly approved by the project owner. Phase 2 verification evidence is recorded in `docs/ai-service-architecture.md` and `docs/installation-and-setup.md`. Phase 4 verification evidence is recorded in `backend/tests/test_predict.py` and `api-reference.md`. Phase 5 preparation evidence is recorded in `docs/dataset.md` and `ai_training/dataset/` and has been accepted with documented limitations. Phases 6–7 remain planned.

### Final Acceptance

AgriScan Phases 1–7 may be considered complete only when:

- Each phase has been explicitly accepted.
- Every approved requirement is traced to verification evidence.
- All applicable tests pass, or remaining failures have explicit approved dispositions.
- Approved interfaces and earlier-phase contracts are preserved.
- Dataset integrity and leakage controls are verified.
- Model evaluation follows the approved data-split procedure.
- Six-class model acceptance criteria have been approved and satisfied or have an explicitly approved disposition.
- Binary API decision behavior is verified independently of six-class model evaluation.
- Licensing, redistribution restrictions, and dataset attribution are documented.
- Security, performance, and generalization limitations are documented.
- Simulation and software setup work without physical robot hardware.
- Documentation accurately describes implemented and verified behavior.
- Final review is completed and explicit user approval is received.

Passing tests does not by itself establish field readiness or guarantee real-world disease detection performance.

## 16. Related Documents

| Document | Path | Relationship |
|----------|------|--------------|
| System Architecture | `architecture.md` | Approved target architecture, module boundaries, dependency rules |
| AI Service Architecture | `docs/ai-service-architecture.md` | AI service provider interface, preprocessing, confidence rule |
| Dataset Preparation | `docs/dataset.md` | Dataset provenance, preparation, training, evaluation |
| Digital Simulation | `docs/simulation.md` | Simulation architecture, execution, safety boundaries |
| Backend Installation and Setup | `docs/installation-and-setup.md` | Windows PowerShell installation, test, startup |
| Backend Configuration | `docs/configuration.md` | `HOST` and `PORT` configuration, validation |
| API Reference | `api-reference.md` | HTTP API contract, prediction response format |
| Development Roadmap | `development-roadmap.md` | Phase plan and approval gates (protected) |
