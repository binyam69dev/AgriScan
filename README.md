# AgriScan — Agricultural AI Software Project

AgriScan is a software research project for tomato leaf disease classification using AI-based image analysis. The project consists of:

- A Python Flask backend with a prediction API (`POST /api/predict`)
- An independent AI service layer with preprocessing and provider architecture
- A trained MobileNetV2 model artifact for six-class leaf classification
- A software-only virtual inspection simulation pipeline

## Current Capabilities

- **Health endpoint** — `GET /api/health` returns `{"status":"ok"}`
- **Prediction endpoint** — `POST /api/predict` accepts a multipart/form-data `image` field and returns `label`, `confidence`, `provider`, and `is_uncertain`
- **Image validation** — rejects missing, empty, corrupt, oversized, unsupported-format, and decompression-bomb images with appropriate HTTP error codes
- **Image preprocessing** — RGB conversion, 224×224 resize, float32 normalization to [0,1], batch dimension
- **Six-class classification** — `Bacterial_spot`, `Early_blight`, `Late_blight`, `Leaf_Mold`, `Septoria_leaf_spot`, `healthy`
- **Real Keras inference** — loads `models/best_model.keras` via TensorFlow/Keras with SHA-256 verification before loading
- **Mock provider** — deterministic test provider without TensorFlow or model artifact
- **Software simulation** — `python -m simulation.run` performs five end-to-end inspections through the prediction API using real model inference

## Project Status

| Phase | Focus | Status |
|-------|-------|--------|
| 1 | Requirements, system analysis, software design | Approved |
| 2 | Flask backend foundation | Completed |
| 3 | Independent AI service foundation | Completed |
| 4 | Prediction API and image processing | Completed |
| 5 | Dataset preparation and verification | Completed (accepted with documented limitations) |
| 6 | AI model training and evaluation | Completed (research baseline accepted with documented limitations) |
| 7 | Model integration, end-to-end testing, software simulation | Completed and verified |

This is a research codebase. The model checkpoint is a research baseline, not field-validated or production-certified. See [limitations-and-future-work.md](limitations-and-future-work.md) for accepted limitations.

## Model Artifact

| Attribute | Value |
|-----------|-------|
| Path | `models/best_model.keras` |
| Size | 9,662,605 bytes |
| SHA-256 | `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a` |
| Architecture | MobileNetV2 alpha=1.0, backbone frozen |
| Input shape | 224×224×3 RGB |
| Output classes | `Bacterial_spot`, `Early_blight`, `Late_blight`, `Leaf_Mold`, `Septoria_leaf_spot`, `healthy` |

The model checkpoint is **not** committed to Git. It must be obtained through an approved private distribution channel and placed at `models/best_model.keras`. Verify the SHA-256 checksum before use:

```powershell
Get-FileHash -Path "models\best_model.keras" -Algorithm SHA256
```

## Installation and Running

### Prerequisites

- Windows 10/11
- Python 3.11.x

### Backend Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Backend dependencies: `Flask==3.1.3`, `Werkzeug==3.1.9`.

### AI Service Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r ai_services\requirements.txt
```

AI service dependencies: `NumPy==1.26.4`, `Pillow==10.4.0`, `tensorflow==2.15.1`.

### Test Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
```

### Running the Backend

```powershell
.\.venv\Scripts\python.exe -m backend.main
```

The backend starts at `http://127.0.0.1:5000`. Health check: `GET /api/health` returns `{"status":"ok"}`.

### Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests/ ai_services/tests/ simulation/tests/
```

Latest verified result: **179 passed, 0 failed**.

### Running the Simulation

The software simulation performs five end-to-end inspections through the prediction API using real Keras model inference. It requires `models/best_model.keras` and test-partition images at `data/raw/extracted/`.

```powershell
.\.venv\Scripts\python.exe -m simulation.run
```

See [integration-guide.md](integration-guide.md) for model setup, image setup, and troubleshooting details.

## API Usage

### Health Check

```
GET /api/health
```

Returns:
```json
{"status": "ok"}
```

### Prediction

```
POST /api/predict
Content-Type: multipart/form-data
```

Body: file field named `image`.

Returns:
```json
{
  "error": null,
  "label": "healthy",
  "confidence": 0.95,
  "provider": "keras",
  "is_uncertain": false
}
```

Error responses return an `error` object with `code` and `message` fields and an appropriate HTTP status code (400, 404, 405, 413, 415, 500, 503).

## Documentation

| Document | Location | Content |
|----------|----------|---------|
| Project Overview | `project-overview.md` | Purpose, boundaries, actors, assumptions, risks, decisions |
| Requirements | `requirements.md` | Central functional and non-functional requirements |
| Architecture | `architecture.md` | Module responsibilities and diagrams |
| API Reference | `api-reference.md` | HTTP and internal contracts, preprocessing, prediction rules |
| Dataset & Model | `data-and-model.md` | Dataset, licensing, training, evaluation |
| Technology Stack | `technology-stack.md` | Technology versions, dependency policy |
| Development Roadmap | `development-roadmap.md` | Phase plan and approval gates |
| Testing & Acceptance | `testing-and-acceptance.md` | Test strategy, verification, acceptance criteria |
| AI Service Architecture | `docs/ai-service-architecture.md` | Provider interface, preprocessing contract, confidence rule |
| AI Training | `docs/ai-training.md` | Training workflow, evaluation, acceptance criteria, limitations |
| Backend Foundation | `docs/backend-foundation-architecture.md` | Backend architecture, contracts, setup |
| Configuration | `docs/configuration.md` | HOST/PORT configuration and validation |
| Installation & Setup | `docs/installation-and-setup.md` | Windows PowerShell installation, test, startup |
| Running & Testing | `docs/running-and-testing.md` | Runtime behavior, health checks, test results |
| Prediction API | `docs/prediction-api.md` | Phase 4 prediction API decisions and documentation |
| Dataset | `docs/dataset.md` | Phase 5 dataset preparation, split, licensing |
| Integration Guide | `integration-guide.md` | Phase 7 prerequisites, model setup, simulation execution |
| Limitations & Future Work | `limitations-and-future-work.md` | Accepted limitations, unresolved issues, future work |
| Team Development Guide | `team-development-guide.md` | Team setup, workflow, environment setup |
| GitHub & Data Management | `github-and-data-management.md` | Git workflow, dataset/model management |
| Glossary | `glossary.md` | Terminology, decision rules, phase responsibilities |

## Limitations

- The model is a research baseline trained on PlantVillage tomato leaf data; it does not establish real-world outdoor performance.
- 2,353 images (25.17% of the dataset) lack verified biological leaf identity; biological-leaf-independent performance cannot be claimed.
- Preprocessing normalizes to [0,1]; MobileNetV2 pretrained weights expect [-1,1] inputs. This is a documented distribution-shift deviation, not silently corrected.
- Dataset and trained model weights are approved for internal use only. No redistribution without separate legal review and owner approval.
- No physical robot, camera hardware, ESP32-CAM, actuator integration, Flutter/mobile application, or field diagnosis is in the current scope.
- The software simulation runs offline using Flask's test client; no live HTTP server is required for simulation.

## Development Principles

- Preserve the approved architecture and module ownership.
- Keep AI services independent of Flask and backend application modules.
- Develop and test software without requiring physical robot hardware.
- Keep datasets, generated artifacts, local runtime files, and secrets out of Git.
- Verify each phase against its requirements and acceptance criteria.
- Review changes for compatibility with earlier phases.
- Do not begin a new phase without explicit approval.

## Development Roadmap

| Phase | Focus |
|-------|-------|
| 1 | Requirements, system analysis, software design |
| 2 | Flask backend foundation |
| 3 | Independent AI service foundation |
| 4 | Prediction API and image processing |
| 5 | Dataset preparation and verification |
| 6 | AI model training and evaluation |
| 7 | Model integration, end-to-end testing, software simulation |

See [development-roadmap.md](development-roadmap.md) for the detailed phase plan and approval gates.
