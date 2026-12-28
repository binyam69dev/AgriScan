# Technology Stack and Dependency Policy

## 1. Python Runtime

| Component          | Version                          | Environment / Ownership                                                                |
| ------------------ | -------------------------------- | -------------------------------------------------------------------------------------- |
| Python             | 3.11.x                           | Backend, AI services, training, and simulation; exact runtime version must be recorded |
| Flask              | 3.1.3                            | Backend only                                                                           |
| Werkzeug           | 3.1.9                            | Backend runtime                                                                        |
| Pillow             | 10.4.0 baseline; 13.0.0 proposed | Image processing; D1 compatibility verification and approval pending                   |
| NumPy              | 1.26.4                           | AI preprocessing and training, where required                                          |
| TensorFlow / Keras | 2.15.1                           | Isolated model inference provider and training environment                             |
| scikit-learn       | 1.3.2                            | Training and evaluation environment                                                    |
| pytest             | 9.2.0                            | Development and testing                                                                |
| requests           | 2.34.2                           | Simulation and HTTP client development                                                 |
| ruff               | 0.17.8                           | Development linting                                                                    |

Exact versions are a development baseline. Changes require a stated need, compatibility review, testing, and approval.

Pillow 10.4.0 remains the baseline unless the proposed Pillow 13.0.0 upgrade completes D1 compatibility verification and receives explicit approval.

## 2. Environment and Dependency Ownership

AgriScan must keep its backend, AI services, and model training responsibilities separated.

### Backend — `backend/`

- Flask and Werkzeug are backend runtime dependencies.
- Backend startup, configuration, and `GET /api/health` must work without TensorFlow or a trained model.
- Phase 2 must not import AI services or model-training modules.
- Image upload validation and prediction API integration are introduced in Phase 4.
- Backend dependencies must not include training-only packages unless an explicit runtime need is approved.
- Pillow may be introduced as a backend dependency in Phase 4 for actual image upload validation and decoding, but must not be required by the Phase 2 backend foundation.

### AI Services — `ai_services/`

- Pillow and NumPy support image decoding, preprocessing, and array handling where required. Declared in `ai_services/requirements.txt`.
- Phase 3 establishes the AI service, provider interface, mock provider, and confidence decision rule without requiring TensorFlow.
- Phase 3 preprocessing foundations must not be confused with Phase 4 actual API upload validation and image reception.
- Phase 4 integrates actual decoded and preprocessed images into the prediction workflow.
- TensorFlow/Keras is required only by the real model provider.
- Model loading and inference must remain behind the approved provider interface.
- Shared preprocessing must output float32 data in the `[0,1]` range.
- MobileNetV2-specific rescaling to `[-1,1]` must occur inside the Keras provider/model, not in shared preprocessing.

### Training and Evaluation — `ai_training/`

- TensorFlow/Keras supports six-class model training and evaluation.
- NumPy supports dataset and model input processing where required.
- scikit-learn supports approved evaluation metrics.
- Training dependencies must not become mandatory backend runtime dependencies.
- Training must use its approved isolated environment.
- Training and inference preprocessing must use the same approved implementation or demonstrate verified output equivalence.

### Simulation — `simulation/`

- `requests` supports HTTP client and camera-submission simulation.
- Simulation must work with the mock provider and sample images.
- Physical camera or robot hardware is not required for software simulation.

## 3. Dependency Compatibility Evidence

**Evidence recorded: 2026-12-22**

A `pip install --dry-run` dependency resolution check for Windows amd64 and CPython 3.11 wheels resolved both:

- The baseline dependency set using Pillow 10.4.0
- The proposed dependency set using Pillow 13.0.0

This demonstrates dependency resolution only.

The check does not establish:

- Successful package installation on Windows
- Runtime compatibility
- Successful image decoding and preprocessing
- Identical preprocessing output between Pillow versions
- TensorFlow inference correctness
- Model accuracy or production readiness

Phase 2 backend dependency verification on 2026-12-23 installed the exact pins `Flask==3.1.3`, `Werkzeug==3.1.9`, and `pytest==9.2.0` in a newly created clean Python 3.11.9 virtual environment outside the repository and passed the 55-test backend suite. This verifies the Phase 2 dependency baseline only; it does not establish compatibility for later-phase dependencies.

Runtime preprocessing output comparison between Pillow 10.4.0 and Pillow 13.0.0 verified under decision D1 across 19 test cases with exact pixel parity for tested inputs. Pillow 13.0.0 remains a proposed dependency; compatibility is confirmed for tested inputs only, not all possible image modes or inputs.

## 4. Security Findings and Review Policy

**Security review status: dated findings requiring source verification and reassessment.**

The following findings were recorded in a review dated 2026-12-22:

- The review reported multiple CVE identifiers associated with Pillow 10.4.0.
- The review reported no listed vulnerabilities for Pillow 13.0.0 on the check date.
- Pillow 12.3.0 was also reported to have listed vulnerability entries.
- scikit-learn 1.3.2 was reported as affected by CVE-2024-5206, involving text-vectorizer data leakage. The project's current metric usage does not use that affected functionality; the dependency is retained for its required evaluation use.

These findings must not be treated as independently verified or as a guarantee of current security status without authoritative vulnerability records and package-specific evidence.

Security checks must be repeated at phase gates and before deployment or network exposure. New findings must be reviewed for actual project exposure, available fixes, compatibility, and required action.

## 5. Dependency Policy

1. Pin exact dependency versions in the appropriate environment files.
2. Add a package only when a clear implementation or testing requirement exists.
3. Keep backend runtime, AI inference, training, and development dependencies appropriately separated.
4. Avoid introducing TensorFlow into the backend foundation or mock-only runtime.
5. Record dependency changes, compatibility evidence, security findings, and approval.
6. Recheck package vulnerabilities at each phase gate.
7. Use native Windows TensorFlow 2.15.1 as a CPU-only baseline.
8. Do not claim runtime compatibility based only on dependency resolution.
9. Do not upgrade or downgrade dependencies without reviewing effects on earlier approved phases and contracts.
10. Keep proposed dependency changes clearly identified until compatibility evidence and approval are complete.

## 6. Configuration Baseline

The following configuration values define the approved or planned baseline. Each setting is introduced and validated in the phase that owns its behavior.

| Variable                  | Default       | Ownership / Phase                                         |
| ------------------------- | ------------- | --------------------------------------------------------- |
| `AGRISCAN_PROVIDER`     | `mock`      | AI provider selection; Phase 3                            |
| `IMAGE_WIDTH`           | `224`       | AI preprocessing; Phase 3 foundation, Phase 4 integration |
| `IMAGE_HEIGHT`          | `224`       | AI preprocessing; Phase 3 foundation, Phase 4 integration |
| `ALLOWED_IMAGE_FORMATS` | `JPEG,PNG`  | Actual image validation; Phase 4                          |
| `CONFIDENCE_THRESHOLD`  | `0.80`      | AI confidence rule; Phase 3                               |
| `MAX_UPLOAD_BYTES`      | `5242880`   | Backend upload validation; Phase 4                        |
| `MAX_IMAGE_PIXELS`      | `25000000`  | Image decoding safety; Phase 4                            |
| `MOCK_P_HEALTHY`        | `0.95`      | Mock provider configuration; Phase 3                      |
| `MODEL_PATH`            | Unset         | Real model provider; Phase 7                              |
| `MODEL_SHA256`          | Unset         | Real model artifact verification; Phase 7                 |
| `HOST`                  | `127.0.0.1` | Backend configuration; Phase 2                            |
| `PORT`                  | `5000`      | Backend configuration; Phase 2                            |

Configuration values must be validated by their owning module.

Invalid values must prevent the relevant application or service from starting with a clear error message.

Phase 2 must validate only the configuration required by the backend foundation. AI, upload, and real-model settings must not become Phase 2 startup requirements before their respective phases.

The approved backend default bind address is `127.0.0.1`. LAN access is opt-in and requires security review; unauthenticated LAN exposure is not enabled by default.

Environment variables provide runtime configuration. `.env.example` is a template and must not contain secrets.

## 7. Windows PowerShell Example

Set the mock provider configuration for local development:

```powershell
$env:AGRISCAN_PROVIDER = "mock"
```

The backend must continue to use the approved localhost default unless LAN access is explicitly enabled and reviewed.

## 8. Approval and Change Control

- This document defines the technology baseline; it does not authorize new phases.
- Dependency changes must preserve approved interfaces and phase boundaries.
- Compatibility must be tested in the actual intended runtime environment.
- Training and inference environments must remain appropriately isolated.
- Security, runtime compatibility, and model acceptance are separate verification concerns.
- Pillow 13.0.0 remains proposed until D1 verification and approval are complete.
- Security findings must be supported by authoritative evidence before being treated as confirmed.
- Proposed upgrades and unresolved compatibility checks must remain clearly identified until evidence and approval are available.
