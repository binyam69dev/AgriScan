# AgriScan

AgriScan is a tomato leaf disease classification application. It accepts an image of a tomato leaf and returns one of three labels — `healthy`, `diseased`, or `unknown` — together with a confidence value.

## Capabilities

- Health endpoint (`GET /api/health`) that reports service status
- Prediction endpoint (`POST /api/predict`) that accepts an uploaded image and returns a classification result
- Image validation: rejects missing, empty, corrupt, oversized, or unsupported-format images
- Six-class tomato leaf classification: Bacterial_spot, Early_blight, Late_blight, Leaf_Mold, Septoria_leaf_spot, healthy
- Replaceable AI providers: mock provider (default, no model required) and Keras provider (real model inference)

## Prerequisites

- Windows 10/11
- Python 3.11.x

## Installation

See [installation-and-setup.md](docs/installation-and-setup.md) for environment setup, dependency installation, and model artifact preparation.

## Running the application

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m backend.main
```

The backend starts at `http://127.0.0.1:5000` by default.

### Health check

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
```

Expected response: `{"status":"ok"}`

### Prediction

Submit a JPEG or PNG image through `POST /api/predict` with a multipart form field named `image`. See [api-reference.md](api-reference.md) for the full request and response contract.

## Model artifact

The Keras provider loads a trained model from `models/best_model.keras`. This file is not tracked in Git and must be provisioned separately (see installation instructions). Without it, the mock provider is used by default and no TensorFlow is required.

## Limitations

- The model is a research baseline trained on PlantVillage tomato leaf data; it does not establish real-world outdoor performance.
- The API does not identify specific disease subtypes; it reports `healthy`, `diseased`, or `unknown` only.
- Dataset and model redistribution requires separate legal review (CC BY-SA 3.0 ShareAlike).
