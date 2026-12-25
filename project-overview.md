# AgriScan — Project Overview

## 1. Project Objectives

AgriScan is a tomato leaf disease detection software system designed to support image-based plant health assessment and demonstrate an agricultural robot workflow through software simulation.

The project aims to:

1. Accept an image of a tomato leaf and return `healthy`, `diseased`, or `unknown`, together with a confidence value.
2. Provide prediction functionality through a Flask HTTP API with replaceable mock and real AI providers.
3. Keep AI services independent of the Flask backend.
4. Make dataset preparation, model training, evaluation, and artifact verification reproducible.
5. Demonstrate camera submission, prediction processing, and robot decision workflows through software simulation without requiring physical hardware.
6. Preserve approved interfaces, phase boundaries, and architecture throughout incremental development.

## 2. Project Scope

### In Scope

The software development scope for Phases 1–7 includes:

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

### Out of Scope for Phases 1–7

- Arduino firmware and physical robot controller implementation
- Physical robot assembly, wiring, and electrical integration
- Real actuator control and field deployment
- Hardware validation using a completed robot

The Flutter mobile application is a separate software workstream and is not part of the implementation scope defined by Phases 1–7.

**Physical robot availability is not a blocker for backend, AI service, dataset, training, or simulation development.**

## 3. Initial Model Coverage

The initial AI model is designed for **tomato leaf images only**.

The intended six-class dataset coverage is:

- Healthy
- Bacterial Spot
- Early Blight
- Late Blight
- Leaf Mold
- Septoria Leaf Spot

The model is not a general plant disease detector.

It must not be assumed to recognize all tomato diseases, other plant species, or every possible cause of leaf damage.

Images outside the supported scope may produce incorrect or overconfident predictions. This limitation must be clearly documented and considered during testing and evaluation.

## 4. Actors and External Components

| Actor / Component                     | Interaction                                                                              |
| ------------------------------------- | ---------------------------------------------------------------------------------------- |
| API client                            | Submits images and receives prediction responses                                         |
| Developer                             | Configures, runs, tests, and integrates the software                                     |
| Simulated camera                      | Produces sample images and submits them through the API                                  |
| Simulated robot                       | Uses prediction results to demonstrate software decision workflows                       |
| Future ESP32-CAM and robot controller | Intended to use the established HTTP contract; hardware compatibility remains unverified |
| ML engineer                           | Prepares datasets, trains models, evaluates results, and reviews model artifacts         |
| PlantVillage dataset source           | Provides initial training and evaluation images, subject to licensing review             |
| Mock AI provider                      | Supports backend and integration development without a trained model                     |
| Keras AI provider                     | Loads the approved model artifact and performs real inference when available             |

## 5. Approved Architecture

The approved target architecture is:

```text
AgriScan/
├── backend/
│   ├── app/
│   │   ├── routes/
│   │   │   ├── health.py
│   │   │   └── predict.py
│   │   ├── services/
│   │   ├── config.py
│   │   └── __init__.py
│   ├── tests/
│   ├── requirements.txt
│   └── main.py
├── ai_services/
│   ├── preprocessing/
│   ├── providers/
│   │   ├── mock_provider.py
│   │   └── keras_provider.py
│   ├── models/
│   ├── utils/
│   ├── tests/
│   └── main.py
├── ai_training/
│   ├── dataset/
│   ├── training/
│   ├── evaluation/
│   └── main.py
├── simulation/
│   ├── camera_simulator.py
│   ├── robot_simulator.py
│   └── main.py
├── data/
│   ├── raw/
│   └── processed/
├── models/
├── tests/
├── docs/
├── .gitignore
└── README.md
```

This is the approved target structure. Individual phases create only the files and modules needed for their implementation; all folders do not need to exist during Phase 1.

## 6. Core System Interfaces

### Health Endpoint

`GET /api/health`

The approved response is HTTP 200 with the exact JSON:

```json
{
  "status": "ok"
}
```

The health endpoint must remain independent of:

- AI provider availability
- Trained model artifacts
- TensorFlow installation
- Image preprocessing
- Prediction confidence thresholds

This endpoint is part of the Phase 2 backend foundation.

### Prediction Endpoint

`POST /api/predict`

The prediction endpoint is implemented in Phase 4.

It will:

1. Accept an image through the approved multipart request contract.
2. Validate the upload.
3. Decode and preprocess the image.
4. Coordinate prediction through the AI service.
5. Return the established prediction result contract.
6. Avoid permanently storing uploaded images.

The endpoint must support the approved error handling and validation behavior.

## 7. Assumptions

- A1: Development and inference target Windows 10/11, 64-bit environments.
- A2: CPU-based development and inference are supported; GPU availability is not required.
- A3: One prediction request carries one image of one leaf.
- A4: The software may run on a developer machine or an explicitly configured trusted local network.
- A5: User accounts and prediction history are not required in the initial backend and AI scope.
- A6: Backend and AI development can proceed using mock providers, sample images, and software simulation.
- A7: Physical robot and ESP32-CAM integration will be performed only when hardware becomes available.
- A8: The approved target architecture is the source of truth for module placement and dependencies.
- A9: Python 3.11 and the approved technology versions are used as the development baseline.

## 8. Constraints

- Implementation must follow the approved architecture and phase roadmap.
- AI services must not import or depend on Flask backend modules.
- Phase 2 must not depend on AI providers, model artifacts, or TensorFlow.
- `/api/predict` and actual image upload validation belong to Phase 4.
- Dataset preparation belongs to Phase 5.
- Training and evaluation belong to Phase 6.
- Real-model integration and software simulation belong to Phase 7.
- Raw and processed dataset images, secrets, and unapproved model artifacts must not be committed to Git.
- Dataset or model redistribution must not occur without appropriate licensing and approval.
- The backend must bind to `127.0.0.1` by default. LAN access is opt-in and requires security review.
- No commit or push may occur without explicit approval.
- A phase must not proceed to the next phase without user approval.

## 9. Risks

| ID  | Risk                                                                           | Effect                                                         | Mitigation                                                                                       |
| --- | ------------------------------------------------------------------------------ | -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| R1  | Tomato conditions outside the model's six supported classes may be encountered | A diseased leaf may be incorrectly reported as healthy         | Document coverage limits and evaluate excluded classes separately                                |
| R2  | Softmax confidence does not reliably detect non-leaf or non-tomato images      | Confident but incorrect predictions                            | Test out-of-scope images and evaluate an appropriate rejection approach                          |
| R3  | PlantVillage images are controlled and may differ from field or camera images  | Lower real-world accuracy                                      | Avoid field-performance claims without field validation; seek a suitably licensed field test set |
| R4  | Dataset licensing statements may conflict or remain incomplete                 | Data or model redistribution may be restricted                 | Preserve licensing evidence and do not redistribute without approval                             |
| R5  | Dataset grouping may not identify all related images                           | Train/validation/test leakage may inflate evaluation metrics   | Use duplicate detection, group-based splitting, and review of unresolved cases                   |
| R6  | Pillow versions may have security or compatibility concerns                    | Security exposure or preprocessing differences                 | Follow the approved version decision and complete runtime compatibility verification             |
| R7  | TensorFlow 2.15.1 constrains the runtime stack                                 | Upgrade and compatibility challenges                           | Keep TensorFlow isolated behind the Keras provider interface                                     |
| R8  | The backend has no authentication in its initial scope                         | Unauthorized access if exposed to a network                    | Bind to localhost by default and require a security review before LAN or hardware exposure       |
| R9  | The physical camera and robot are not yet available                            | Hardware behavior cannot be validated                          | Continue software development with mock clients, sample images, and simulation                   |
| R10 | Model performance may not generalize to real-world images                      | Incorrect disease assessments outside the dataset distribution | Report limitations and require approved acceptance criteria before production claims             |

## 10. Approved Technical Decisions

| ID | Decision                           | Approved Direction / Status                                                                                                                                                                                                                                                                                  |
| -- | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| D1 | Pillow runtime version             | Pillow 10.4.0 remains the baseline. Pillow 13.0.0 is proposed as a replacement. Runtime compatibility and preprocessing output parity must be verified before approval.                                                                                                                                      |
| D2 | Confidence and uncertainty rule    | `p_diseased` is the sum of the five disease-class probabilities. `confidence = max(p_healthy, p_diseased)`. Confidence below 0.80 returns `unknown`. Confidence at least 0.80 and `p_healthy` at least 0.50 returns `healthy`; otherwise, it returns `diseased`. Both boundaries must be tested. |
| D3 | Model input range                  | Shared preprocessing produces float32 values in `[0,1]`. MobileNetV2 rescaling to `[-1,1]` is performed inside the Keras provider/model.                                                                                                                                                                 |
| D4 | Model acceptance criteria          | Phase 6 evaluation targets are six-class macro F1 ≥ 0.90, diseased-to-healthy error ≤ 2%, healthy-to-healthy accuracy ≥ 90%, and unknown rate ≤ 10%. These are evaluation targets, not guaranteed field-performance results. Production acceptance requires evaluation evidence and explicit approval.   |
| D5 | Upload limit, retries, and timeout | The upload limit is 5 MB. Eligible transient HTTP client failures may be retried up to twice. Request timeout is 5 seconds. Permanent client errors such as 400, 413, and 415 must not be retried. Actual upload validation belongs to Phase 4 and is performed by the backend.                              |
| D6 | LAN access and security            | Default bind address is `127.0.0.1`. LAN access is opt-in. Authentication and network security must be reviewed before ESP32-CAM integration.                                                                                                                                                              |
| D7 | Development dependencies           | `requests` is for simulation/client use and `ruff` is for linting. Both are development dependencies, not production environment configuration requirements.                                                                                                                                             |

## 11. Development and Acceptance Principles

- Development is incremental and phase-based.
- Each phase must preserve approved contracts and module ownership.
- Tests and verification evidence are required before phase acceptance.
- Changes must be reviewed for regressions in earlier phases, interfaces, tests, datasets, and artifacts.
- Mock-based development remains supported until the real model artifact is approved.
- Software simulation must remain available without physical robot hardware.
- Proposed performance targets must not be treated as verified results.
- Production model acceptance requires explicit criteria, evaluation evidence, and approval.

## 12. Current Implementation Status

- **Phase 1 — Requirements, System Analysis, and Software Design:** Approved.
- **Phase 2 — Backend Foundation:** Approved; implements the Flask application factory, `HOST`/`PORT` configuration, `GET /api/health`, foundational JSON errors, safe logging, startup entry point, dependencies, and backend tests under `backend/` and `docs/`. The health contract remains byte-exact and independent of AI services and model artifacts.
- **Phase 3 — AI Service and Providers:** Approved — implementation complete, documentation complete.
- **Phase 4 — Prediction API and Image Processing:** Approved — implementation complete, documentation complete.
- **Phase 5 — Dataset Preparation:** Accepted with documented limitations; accepted seed-42 split remains official; B1 proposal remains isolated and unapplied.
- **Phases 6–7:** Planned and not started.

Phase 2 implements only its approved responsibilities. `ai_services/`, `backend/app/routes/predict.py`, `backend/app/services/prediction.py`, and `backend/tests/test_predict.py` are implemented under Phases 3 and 4. `data/raw/` contains the downloaded PlantVillage dataset archive; Phase 5 preparation is complete.
