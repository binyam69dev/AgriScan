
# AgriScan — System Architecture

## 1. Purpose

This document defines AgriScan's approved target software architecture, module responsibilities, dependency boundaries, and incremental implementation structure.

The architecture separates backend request handling, AI inference, model training, dataset management, software simulation, and testing.

The approved target structure is the source of truth. Individual phases create only the files and modules required for their authorized implementation. All folders and files do not need to exist during Phase 1.

## 2. Approved Target Folder Structure

```text
AgriScan/
│
├── backend/                         # Flask HTTP backend and request coordination
│   ├── app/
│   │   ├── routes/                  # HTTP endpoint handlers
│   │   │   ├── health.py            # GET /api/health; independent backend health check
│   │   │   └── predict.py            # POST /api/predict; prediction request endpoint (Phase 4)
│   │   ├── services/                # Backend business logic and prediction coordination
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
│   ├── camera_simulator.py           # Simulates image capture and camera submission
│   ├── robot_simulator.py            # Simulates robot decision-making workflows
│   └── main.py                      # Simulation entry point and orchestration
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
└── README.md                        # Project overview, setup, execution, and development guidance
```

## 3. Component Responsibilities

### 3.1 Backend

Location: `backend/`

The backend provides the Flask HTTP interface and coordinates incoming requests.

Responsibilities:

- Initialize and configure the Flask application.
- Register HTTP routes and centralized error handlers.
- Provide the independent health endpoint.
- Receive and coordinate prediction requests when implemented in Phase 4.
- Coordinate prediction processing through the AI service interface.
- Return the established API response and error contracts.
- Manage backend logging and application configuration.

The backend must not implement AI model training or own AI inference logic.

### 3.2 Backend Routes

Location: `backend/app/routes/`

**health.py**

- Implements `GET /api/health`.
- Returns HTTP 200 with the exact JSON response `{"status":"ok"}`.
- Remains independent of AI providers, model artifacts, TensorFlow, preprocessing, confidence thresholds, and prediction functionality.
- Belongs to Phase 2.

**predict.py**

- Implements `POST /api/predict`.
- Accepts prediction requests through the approved multipart image contract.
- Coordinates image reception, validation, preprocessing, and AI prediction through the approved interfaces.
- Returns the established prediction result and error contracts.
- Belongs to Phase 4.
- Must not introduce AI dependencies into the Phase 2 health endpoint.

### 3.3 Backend Services

Location: `backend/app/services/`

Responsibilities:

- Coordinate backend business logic.
- Manage prediction request flow between routes and AI services.
- Translate service outcomes into appropriate API responses.
- Keep route handlers focused on HTTP request and response handling.

Backend services may depend on the AI service interface when prediction functionality is implemented, but AI services must never depend on backend modules.

### 3.4 AI Services

Location: `ai_services/`

Responsibilities:

- Provide independent image preprocessing and prediction functionality.
- Define and maintain the AI provider interface and prediction result contract.
- Apply the approved confidence and uncertainty decision rule.
- Support deterministic mock predictions.
- Support real model inference through the Keras provider.
- Report provider unavailability through the approved mechanism.
- Remain independently testable without Flask.

AI services must never import or depend on Flask or backend application modules.

### 3.5 AI Providers

Location: `ai_services/providers/`

**mock_provider.py**

- Provides deterministic predictions for development and testing.
- Allows backend and simulation development without a trained model artifact.
- Must conform to the approved provider interface and prediction result contract.

**keras_provider.py**

- Loads and executes the approved trained model.
- Validates model artifact availability and compatibility.
- Performs real inference when the approved artifact is available.
- Applies model-specific input rescaling internally when required by the approved model design.
- Produces the approved six-class probability output.
- Preserves the established provider result contract.
- Must conform to the same provider interface as the mock provider.

The six-class model output must be aggregated according to the approved binary API decision rule:

- `p_healthy` is the healthy-class probability.
- `p_diseased` is the sum of the five disease-class probabilities.
- Confidence is `max(p_healthy, p_diseased)`.
- Confidence below `0.80` returns `unknown`.
- Confidence at least `0.80` with `p_healthy` at least `0.50` returns `healthy`.
- Confidence at least `0.80` with `p_healthy` below `0.50` returns `diseased`.

The six-class model output must not be confused with the binary API prediction result.

### 3.6 AI Preprocessing

Location: `ai_services/preprocessing/`

Responsibilities:

- Provide the shared image preprocessing foundation.
- Define the approved image transformation behavior for inference and training.
- Support RGB conversion, resizing to 224×224, and normalization.
- Produce the approved float32 model input with shape `(1, 224, 224, 3)` and values in `[0,1]`.
- Maintain consistent preprocessing behavior between training and inference.
- Avoid permanent storage of prediction uploads.

**Phase ownership:**

- Phase 3 establishes the independent AI service and preprocessing foundations and contracts without implementing the prediction API's actual upload workflow.
- Phase 4 implements actual image reception, upload validation, decoding, and integration of preprocessing into the prediction API.
- Phase 7 verifies compatibility between real model inference and the established preprocessing contract.

Actual prediction API image reception and upload validation belong to Phase 4.

The shared preprocessing contract remains `[0,1]`. MobileNetV2 rescaling from `[0,1]` to `[-1,1]` belongs inside the Keras model/provider, not shared preprocessing.

### 3.7 AI Training

Location: `ai_training/`

Responsibilities:

- Prepare and verify the approved dataset.
- Record dataset source, revision, licensing, hashes, and preparation metadata.
- Detect corrupt images, exact duplicates, and near-duplicates.
- Create group-based training, validation, and test splits.
- Train the approved six-class model architecture and class mapping.
- Evaluate the model and record measured results.
- Export model artifacts and required metadata.

Dataset preparation belongs to Phase 5. Model training and evaluation belong to Phase 6.

### 3.8 Dataset Storage

Location: `data/`

**raw/**

- Stores original dataset images locally.
- Must not be committed to Git or redistributed without appropriate licensing and approval.

**processed/**

- Stores prepared dataset images used by the training and evaluation pipeline.
- Must remain traceable to source images and dataset manifests.
- Must not be committed to Git or redistributed without appropriate approval.

### 3.9 Model Artifacts

Location: `models/`

Responsibilities:

- Store exported trained model artifacts intended for approved inference integration.
- Preserve required model metadata and checksums.
- Support model artifact verification and loading by the Keras provider.
- Keep trained model artifacts separate from training source code and dataset images.

Model acceptance and production use require the approved evaluation criteria and explicit acceptance.

### 3.10 Simulation

Location: `simulation/`

**camera_simulator.py**

- Simulates camera image capture and multipart image submission.
- Supports testing without physical camera hardware.

**robot_simulator.py**

- Simulates robot decision-making based on prediction results.
- Demonstrates software workflow and future hardware integration boundaries.
- Must not issue real actuator commands.

**main.py**

- Starts and coordinates simulation components.

Simulation supports Phase 7 and must remain usable without a physical robot.

### 3.11 Testing

**backend/tests/**

- Backend application, configuration, health, error handling, and API tests.

**ai_services/tests/**

- AI service contracts, preprocessing, confidence logic, provider selection, and provider tests.

**tests/**

- Cross-component integration, end-to-end, and regression tests.
- Verifies that integration preserves approved earlier contracts and module ownership.

Testing must distinguish implemented behavior from planned functionality and simulated outcomes.

## 4. Dependency Boundaries

The approved dependency direction is:

```text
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

```text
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

```text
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

## 5. Phase-Based Implementation Alignment

| Phase   | Main Responsibility                                                                                                                                    | Architecture Location                                                                        |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------- |
| Phase 1 | Requirements, design, architecture, and documentation only                                                                                             | `docs/`, root Markdown documentation                                                       |
| Phase 2 | Flask foundation, configuration, health endpoint, centralized errors, logging, and backend tests                                                       | `backend/`                                                                                 |
| Phase 3 | Independent AI service contracts, confidence logic, provider selection, mock provider, preprocessing foundations, and provider-unavailability handling | `ai_services/`                                                                             |
| Phase 4 | Prediction API, actual image reception, upload validation, decoding, preprocessing integration, and prediction coordination                            | `backend/app/routes/predict.py`, `backend/app/services/`, `ai_services/preprocessing/` |
| Phase 5 | Dataset preparation, verification, duplicate detection, manifests, and group-based splitting                                                           | `ai_training/dataset/`, `data/`                                                          |
| Phase 6 | Six-class model training, evaluation, and artifact export                                                                                              | `ai_training/training/`, `ai_training/evaluation/`, `models/`                          |
| Phase 7 | Approved real-model integration, six-class-to-binary API decision integration, end-to-end testing, and software simulation                             | `ai_services/providers/keras_provider.py`, `backend/`, `simulation/`, `tests/`       |

A phase may create only the files and functionality authorized for that phase.

The target architecture does not imply that all folders or files must exist during Phase 1 or Phase 2.

No phase may begin without explicit user approval.

## 6. Configuration and Runtime Boundaries

- Backend runtime dependencies must remain separate from AI training dependencies.
- TensorFlow must not be a Phase 2 backend dependency.
- The backend must bind to `127.0.0.1` by default.
- LAN access is opt-in and requires security review before network or hardware exposure.
- Runtime configuration must use approved environment settings.
- Development and testing dependencies must not be treated as mandatory production runtime configuration.
- Mock-based development must remain supported without a trained model artifact.

## 7. Architecture Acceptance Rules

- The approved target folder structure must remain unchanged unless the owner explicitly approves an architecture change.
- Module ownership and dependency boundaries must be preserved across all phases.
- Changes must be reviewed for regressions in earlier phases, interfaces, tests, datasets, and artifacts.
- Planned, simulated, implemented, tested, and accepted functionality must be clearly distinguished.
- Hardware integration must not block software development or simulation.
- Model production acceptance requires approved criteria, evaluation evidence, and explicit approval.
- Phase completion does not automatically authorize the next phase.

## 8. Architecture Status

**Target architecture: Owner-approved.**

This document records the approved target architecture and responsibilities. Implementation is incremental and must follow the authorized phase roadmap.

Phase 1 design and Phase 2 are approved. Phase 2 implements only the approved backend foundation subset under `backend/`:

- `backend/app/__init__.py` — Flask application factory, configuration integration, logging, health blueprint registration, and 404/405/500 JSON error handlers.
- `backend/app/config.py` — Phase 2 `HOST`/`PORT` defaults, loading, and validation.
- `backend/app/routes/health.py` — `GET /api/health`.
- `backend/app/routes/__init__.py` and `backend/app/services/__init__.py` — package markers only.
- `backend/main.py`, `backend/requirements.txt`, `backend/requirements-dev.txt`, and `backend/tests/`.

All other target modules and folders remain planned for Phases 3–7. No AI service, prediction endpoint, dataset, training, model, simulation, or Flutter implementation exists in Phase 2. No architecture redesign or phase advancement is authorized by this document alone.
