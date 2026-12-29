# AgriScan — System Architecture

## 1. Purpose

AgriScan is a tomato leaf disease classification software system. It accepts an image of a tomato leaf and returns one of three labels — `healthy`, `diseased`, or `unknown` — together with a confidence value.

The project aims to:

- Accept a tomato leaf image and return `healthy`, `diseased`, or `unknown`, with a confidence value.
- Provide prediction functionality through a Flask HTTP API with replaceable mock and real AI providers.
- Keep AI services independent of the Flask backend.
- Make dataset preparation, model training, evaluation, and artifact verification reproducible.
- Demonstrate camera submission, prediction processing, and robot decision workflows through software simulation without requiring physical hardware.
- Preserve approved interfaces, phase boundaries, and architecture throughout incremental development.

## 2. Scope

**In scope for Phases 1–7:**

- Requirements, architecture, and technical documentation
- Flask backend and HTTP API
- Independent AI services and provider interfaces
- Image validation, decoding, and preprocessing
- Dataset verification and preparation
- Model training and evaluation
- Model artifact export and verification
- Software simulation of camera and robot workflows
- Unit, integration, API, and regression testing
- Security, reliability, and reproducibility checks

**Out of scope for Phases 1–7:**

- Arduino firmware and physical robot controller implementation
- Physical robot assembly, wiring, and electrical integration
- Real actuator control and field deployment
- Hardware validation using a completed robot

The Flutter mobile application is a separate software workstream and is not part of Phases 1–7. Physical robot availability is not a blocker for backend, AI service, dataset, training, or simulation development.

## 3. Initial Model Coverage

The initial AI model is designed for **tomato leaf images only**. The six canonical classes are:

1. `Bacterial_spot`
2. `Early_blight`
3. `Late_blight`
4. `Leaf_Mold`
5. `Septoria_leaf_spot`
6. `healthy`

The model is not a general plant disease detector. It must not be assumed to recognize all tomato diseases, other plant species, or every possible cause of leaf damage. Images outside the supported scope may produce incorrect or overconfident predictions.

## 4. Approved Target Folder Structure

```
AgriScan/
│
├── backend/                         # Flask HTTP backend and request coordination
│   ├── app/
│   │   ├── routes/
│   │   │   ├── health.py            # GET /api/health; independent backend health check
│   │   │   └── predict.py           # POST /api/predict; prediction request endpoint (Phase 4)
│   │   ├── services/                # Backend business logic and prediction coordination
│   │   │   ├── prediction.py        # Phase 4: prediction coordination service
│   │   │   └── __init__.py          # Phase 2: package marker only
│   │   ├── config.py                # Backend configuration and environment settings
│   │   └── __init__.py              # Flask application package and application factory
│   ├── tests/                       # Backend unit, configuration, and API tests
│   ├── requirements.txt             # Backend runtime dependencies
│   └── main.py                      # Backend application startup entry point
│
├── ai_services/                     # Independent AI inference and provider system
│   ├── preprocessing/               # Image preprocessing foundations and shared transformations
│   ├── providers/                   # Replaceable AI prediction provider implementations
│   │   ├── mock_provider.py          # Deterministic mock predictions for development and testing
│   │   └── keras_provider.py         # Real model inference through the Keras provider
│   ├── models/                      # AI model-loading and model-related definitions
│   ├── utils/                       # Shared AI-service utilities
│   ├── tests/                       # AI service, preprocessing, and provider contract tests
│   └── main.py                      # AI service entry point
│
├── ai_training/                     # Dataset preparation, model training, and evaluation pipeline
│   ├── dataset/                     # Dataset manifests, verification, preparation, and group-based splitting
│   ├── training/                    # Model training scripts and training configuration
│   ├── evaluation/                  # Evaluation metrics, reports, and model acceptance checks
│   └── main.py                      # AI training pipeline entry point
│
├── simulation/                      # Hardware-free software simulation
│   ├── camera/
│   ├── robot/
│   ├── navigation/
│   ├── controller.py
│   ├── results.py
│   ├── run.py
│   └── tests/
│
├── data/                            # Dataset storage; image data excluded from Git as appropriate
│   ├── raw/                         # Original downloaded dataset images
│   └── processed/                   # Prepared images used for training and evaluation
│
├── models/                          # Exported and approved model artifacts for inference
│
├── tests/                           # Cross-component integration and regression tests
│
├── docs/                            # Requirements, architecture, API, decisions, and development documentation
│
├── .gitignore                       # Excludes datasets, artifacts, environments, secrets, and runtime files
│
├── README.md                        # Project overview, setup, execution, and development guidance
│
├── api-reference.md                 # HTTP API contract and prediction response format
│
├── development-roadmap.md           # Phase plan and approval gates (protected)
│
├── github-and-data-management.md    # Git workflow, artifact management, provenance, limitations
│
└── technology-stack.md              # Technology versions and dependency policy
```

## 5. Component Responsibilities

### 5.1 Backend

Location: `backend/`

Responsibilities:

- Initialize and configure the Flask application.
- Register HTTP routes and centralized error handlers.
- Provide the independent health endpoint (`GET /api/health`).
- Receive and coordinate prediction requests (`POST /api/predict`).
- Coordinate prediction processing through the AI service interface.
- Return the established API response and error contracts.
- Manage backend logging and application configuration.

The backend must not implement AI model training or own AI inference logic.

### 5.2 Backend Routes

Location: `backend/app/routes/`

**health.py** — `GET /api/health`
- Returns HTTP 200 with the exact JSON response `{"status":"ok"}`.
- Remains independent of AI providers, model artifacts, TensorFlow, preprocessing, confidence thresholds, and prediction functionality.
- Belongs to Phase 2.

**predict.py** — `POST /api/predict`
- Accepts prediction requests through the approved multipart image contract.
- Coordinates image reception, validation, preprocessing, and AI prediction through the approved interfaces.
- Returns the established prediction result and error contracts.
- Belongs to Phase 4.
- Must not introduce AI dependencies into the Phase 2 health endpoint.

### 5.3 Backend Services

Location: `backend/app/services/`

Responsibilities:

- Coordinate backend business logic.
- Manage prediction request flow between routes and AI services.
- Translate service outcomes into appropriate API responses.
- Keep route handlers focused on HTTP request and response handling.

Backend services may depend on the AI service interface when prediction functionality is implemented, but AI services must never depend on backend modules.

### 5.4 AI Services

Location: `ai_services/`

Responsibilities:

- Provide independent image preprocessing and prediction functionality.
- Define and maintain the AI provider interface and prediction result contract.
- Apply the approved confidence and uncertainty decision rule (D2).
- Support deterministic mock predictions.
- Support real model inference through the Keras provider.
- Report provider unavailability through the approved mechanism.
- Remain independently testable without Flask.

AI services must never import or depend on Flask or backend application modules.

### 5.5 AI Providers

Location: `ai_services/providers/`

**mock_provider.py** — `provider_id == "mock"`
- Provides deterministic predictions for development and testing without a trained model artifact.
- Returns `healthy` probability of `MOCK_P_HEALTHY` (0.95 default); remaining probability distributed equally across the five disease classes.

**keras_provider.py** — `provider_id == "keras"`
- Loads and executes the approved trained model (`models/best_model.keras`) when available.
- Performs real six-class inference when the artifact is available.
- Produces the approved six-class probability output.
- Provider unavailability is raised when the model artifact is missing or invalid.

### 5.6 AI Preprocessing

Location: `ai_services/preprocessing/`

Responsibilities:

- RGB conversion, resize to 224×224 using bilinear interpolation without cropping.
- Convert to `float32`, normalize by dividing by `255.0` (values in `[0,1]`).
- Add batch dimension → shape `(1, 224, 224, 3)`.
- Maintain consistent preprocessing behavior between training and inference.
- Avoid permanent storage of prediction uploads.

MobileNetV2-specific rescaling from `[0,1]` to `[-1,1]` belongs inside the Keras model/provider, not shared preprocessing.

### 5.7 AI Training

Location: `ai_training/`

Responsibilities:

- Prepare and verify the approved dataset (Phase 5).
- Record dataset source, revision, licensing, hashes, and preparation metadata.
- Detect corrupt images, exact duplicates, and near-duplicates.
- Create group-based training, validation, and test splits (70/15/15).
- Train the approved six-class MobileNetV2 model (Phase 6).
- Evaluate the model and record measured results (Phase 6).
- Export model artifacts and required metadata.

Dataset preparation belongs to Phase 5. Model training and evaluation belong to Phase 6.

### 5.8 Dataset Storage

Location: `data/`

- `raw/` — Stores original dataset images locally. Must not be committed to Git or redistributed without appropriate licensing and approval.
- `processed/` — Stores prepared dataset images used by the training and evaluation pipeline. Must remain traceable to source images and dataset manifests.

### 5.9 Model Artifacts

Location: `models/`

- Store exported trained model artifacts intended for approved inference integration.
- Preserve required model metadata and checksums.
- Support model artifact verification and loading by the Keras provider.
- Keep trained model artifacts separate from training source code and dataset images.

Model acceptance and production use require approved evaluation criteria and explicit acceptance.

### 5.10 Simulation

Location: `simulation/`

Software-only digital simulation that exercises the prediction endpoint through `POST /api/predict` using Flask's test client. No physical robot hardware, actuator commands, or real-world camera integration.

- Camera: loads images from the accepted test-partition manifest.
- Navigation: five fixed virtual inspection locations.
- Robot: virtual state machine governing the inspection lifecycle.
- Controller: drives one inspection cycle per location (camera → API → record).
- Results: persists run-level and per-inspection results as JSON.

### 5.11 Testing

- `backend/tests/` — Backend application, configuration, health, error handling, and API tests.
- `ai_services/tests/` — AI service contracts, preprocessing, confidence logic, provider selection, and provider tests.
- `tests/` — Cross-component integration, end-to-end, and regression tests.

Testing must distinguish implemented behavior from planned functionality and simulated outcomes.

## 6. Dependency Boundaries

```
API Client
    |
    v
Backend Routes
    |
    v
Backend Services
    |
    v
AI Service Interface
    |
    v
AI Provider
    |
    v
Model Artifact
```

Training and dataset preparation are separate development workflows:

```
Dataset Source
    |
    v
ai_training/dataset/
    |
    v
ai_training/training/
    |
    v
ai_training/evaluation/
    |
    v
models/
    |
    v
Keras AI Provider
```

Simulation uses the established software interfaces:

```
Camera Simulator
    |
    v
Prediction API
    |
    v
AI Service
    |
    v
Robot Simulator
```

### Dependency Rules

1. Backend routes may depend on backend services.
2. Backend services may call the established AI service interface.
3. AI services must not import Flask or backend application modules.
4. AI providers must conform to the approved provider interface.
5. Shared preprocessing must not contain backend-specific HTTP handling.
6. Training code must remain separate from runtime backend and AI inference code.
7. Dataset preparation must remain separate from prediction upload validation.
8. Model artifacts must remain separate from dataset storage and source code.
9. Simulation must use approved software interfaces and must not control real hardware.
10. Cross-component tests may exercise multiple components but must not redefine their ownership.

## 7. Phase-Based Implementation Alignment

| Phase | Main Responsibility | Architecture Location |
|-------|---------------------|----------------------|
| Phase 1 | Requirements, design, architecture, and documentation only | `docs/`, root Markdown documentation |
| Phase 2 | Flask foundation, configuration, health endpoint, centralized errors, logging, and backend tests | `backend/` |
| Phase 3 | Independent AI service contracts, confidence logic, provider selection, mock provider, preprocessing foundations, and provider-unavailability handling | `ai_services/` |
| Phase 4 | Prediction API, actual image reception, upload validation, decoding, preprocessing integration, and prediction coordination | `backend/app/routes/predict.py`, `backend/app/services/`, `ai_services/preprocessing/` |
| Phase 5 | Dataset preparation, verification, duplicate detection, manifests, and group-based splitting | `ai_training/dataset/`, `data/` |
| Phase 6 | Six-class model training, evaluation, and artifact export | `ai_training/training/`, `ai_training/evaluation/`, `models/` |
| Phase 7 | Approved real-model integration, six-class-to-binary API decision integration, end-to-end testing, and software simulation | `ai_services/providers/keras_provider.py`, `backend/`, `simulation/`, `tests/` |

A phase may create only the files and functionality authorized for that phase. The target architecture does not imply that all folders or files must exist during Phase 1 or Phase 2. No phase may begin without explicit user approval.

## 8. Configuration and Runtime Boundaries

- Backend runtime dependencies must remain separate from AI training dependencies.
- TensorFlow must not be a Phase 2 backend dependency.
- The backend must bind to `127.0.0.1` by default.
- LAN access is opt-in and requires security review before network or hardware exposure.
- Runtime configuration must use approved environment settings.
- Development and testing dependencies must not be treated as mandatory production runtime configuration.
- Mock-based development must remain supported without a trained model artifact.

## 9. Architecture Acceptance Rules

- The approved target folder structure must remain unchanged unless the owner explicitly approves an architecture change.
- Module ownership and dependency boundaries must be preserved across all phases.
- Changes must be reviewed for regressions in earlier phases, interfaces, tests, datasets, and artifacts.
- Planned, simulated, implemented, tested, and accepted functionality must be clearly distinguished.
- Hardware integration must not block software development or simulation.
- Model production acceptance requires approved criteria, evaluation evidence, and explicit approval.
- Phase completion does not automatically authorize the next phase.

## 10. Architecture Status

**Target architecture: Owner-approved.**

This document records the approved target architecture and responsibilities. Implementation is incremental and must follow the authorized phase roadmap.

## 11. Approved Design Decisions (D1–D7)

| ID | Decision | Approved Direction / Status |
|----|----------|-----------------------------|
| D1 | Pillow runtime version | Pillow 10.4.0 remains the baseline. Pillow 13.0.0 is proposed, subject to compatibility verification and approval. |
| D2 | Confidence and uncertainty rule | `p_diseased` is the sum of the five disease-class probabilities. `confidence = max(p_healthy, p_diseased)`. Confidence below 0.80 returns `unknown`. Confidence at least 0.80 and `p_healthy` at least 0.50 returns `healthy`; otherwise `diseased`. Both boundaries must be tested. |
| D3 | Model input range | Shared preprocessing produces float32 values in `[0,1]`. MobileNetV2 rescaling to `[-1,1]` is performed inside the Keras provider/model. |
| D4 | Model acceptance criteria | Phase 6 evaluation targets are six-class macro F1 ≥ 0.90, diseased-to-healthy error ≤ 2%, healthy-to-healthy accuracy ≥ 90%, and unknown rate ≤ 10%. These are evaluation targets, not guaranteed field-performance results. Production acceptance requires evaluation evidence and explicit approval. |
| D5 | Upload limit, retries, and timeout | Upload limit is 5 MB. Eligible transient HTTP client failures may be retried up to twice. Request timeout is 5 seconds. Permanent client errors such as 400, 413, and 415 must not be retried. Actual upload validation belongs to Phase 4 and is performed by the backend. |
| D6 | LAN access and security | Default bind address is `127.0.0.1`. LAN access is opt-in. Authentication and network security must be reviewed before ESP32-CAM integration. |
| D7 | Development dependencies | `requests` is for simulation/client use and `ruff` is for linting. Both are development dependencies, not production environment configuration requirements. |

## 12. Technology Stack

| Component | Baseline Version | Ownership / Rationale |
|-----------|-----------------|----------------------|
| Python | `3.11.x` | Common backend, AI service, training, and simulation runtime baseline |
| Flask | `3.1.3` | Lightweight HTTP backend foundation |
| Werkzeug | `3.1.9` | Backend WSGI/runtime dependency |
| Pillow | `10.4.0` | Image processing; upgrade subject to D1 compatibility verification and approval |
| NumPy | `1.26.4` | AI preprocessing and training array handling |
| TensorFlow / Keras | `2.15.1` | Isolated training and real-model inference provider |
| pytest | `9.2.0` | Development and testing |

Exact versions are a development baseline. Changes require a stated need, compatibility review, testing, and approval.

## 13. Configuration Baseline

| Variable | Default | Ownership / Phase |
|----------|---------|-------------------|
| `AGRISCAN_PROVIDER` | `mock` | AI provider selection; Phase 3 |
| `IMAGE_WIDTH` | `224` | AI preprocessing; Phase 3 foundation, Phase 4 integration |
| `IMAGE_HEIGHT` | `224` | AI preprocessing; Phase 3 foundation, Phase 4 integration |
| `CONFIDENCE_THRESHOLD` | `0.80` | AI confidence rule; Phase 3 |
| `MOCK_P_HEALTHY` | `0.95` | Mock provider configuration; Phase 3 |
| `MODEL_PATH` | `models/best_model.keras` | Real model provider; Phase 7 |
| `HOST` | `127.0.0.1` | Backend configuration; Phase 2 |
| `PORT` | `5000` | Backend configuration; Phase 2 |

Configuration values must be validated by their owning module. Invalid values must prevent the relevant application or service from starting with a clear error message. Phase 2 must validate only the configuration required by the backend foundation. AI, upload, and real-model settings must not become Phase 2 startup requirements.

Environment variables provide runtime configuration.

## 14. Security, Privacy, Data Management, and Licensing Constraints

### Dataset Licensing

- Approved dataset source: PlantVillage tomato leaf images from `mohanty/PlantVillage` at approved revision `9e97599868962bd0079b8db4b7f1efa9185fa1e7`.
- Initial scope: six tomato classes; excluded classes (`Target_Spot`, `Tomato_Yellow_Leaf_Curl_Virus`, `Tomato_mosaic_virus`, `Spider_mites`) must not be treated as supported diagnoses.
- Phase 5 verifies existence, decoding, class membership, counts, hashes, exact duplicates, near-duplicates, leaf-group construction, and group-based 70/15/15 splits with no group or hash crossing splits.
- Phase 5 must produce manifests, exclusion reports, and leakage verification evidence using actual prepared data.
- **Licensing remains unresolved; raw/processed images and trained model weights must not be publicly redistributed without appropriate approval.**

### Data Management

- Dataset preparation belongs to Phase 5. Model training and evaluation belong to Phase 6. Real-model integration belongs to Phase 7.
- Phase 6 trains the approved six-class MobileNetV2 model, evaluates it on validation and untouched test data, records measured metrics, and exports the model artifact, mappings, metadata, and SHA-256 checksum.
- Phase 1 records dataset/model strategy only; no dataset processing, training, or artifacts are produced in Phase 1.
- Model artifacts must remain separate from dataset storage and source code.

### Security

- Authentication is outside the Phase 2 API scope.
- LAN access is opt-in and requires security review before network or hardware exposure.
- The approved backend default bind address is `127.0.0.1`. LAN access is opt-in and requires security review; unauthenticated LAN exposure is not enabled by default.
- Security findings must be supported by authoritative evidence before being treated as confirmed.

## 15. Limitations

- The model is a research baseline trained on PlantVillage tomato leaf data; it does not establish real-world outdoor performance.
- The API does not identify specific disease subtypes; it reports `healthy`, `diseased`, or `unknown` only.
- Softmax confidence is not a guarantee of correctness.
- Out-of-scope or non-leaf images may receive incorrect predictions.
- Test-set performance does not guarantee field performance.
- Licensing and redistribution remain subject to review and approval.
- No physical robot, camera hardware, ESP32-CAM, actuator integration, Flutter/mobile application, or field diagnosis is in the current scope.
