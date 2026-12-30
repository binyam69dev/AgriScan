# AgriScan

AgriScan is a tomato leaf disease classification application. It accepts an image of a tomato leaf and returns one of two labels — `healthy` or `diseased` — together with a confidence value.

## Capabilities

- Health endpoint (`GET /api/health`) that reports service status
- Prediction endpoint (`POST /api/predict`) that accepts an uploaded image and returns a classification result
- Image validation: rejects missing, empty, corrupt, oversized, or unsupported-format images
- Six-class tomato leaf classification: Bacterial_spot, Early_blight, Late_blight, Leaf_Mold, Septoria_leaf_spot, healthy
- Replaceable AI providers: Keras provider (default, real model inference) and mock provider (development and testing)

## Dependencies

| Dependency | Required Version | Purpose | Runtime Verified |
|------------|------------------|---------|------------------|
| Python | 3.11.x | Runtime | Yes (3.11.9) |
| Flask | 3.1.3 | Backend API | No — declared 3.1.3; previously tested with 3.0.3 |
| Werkzeug | 3.1.9 | Flask backend support | Yes (3.1.9) |
| Pillow | 10.4.0 | Image processing | Yes (10.4.0) |
| NumPy | 1.26.4 | Numerical operations | Yes (1.26.4) |
| TensorFlow | 2.15.1 | Load and run production Keras model | Yes (2.15.1) |

Dependencies are declared in `backend/requirements.txt`.

Install dependencies:

```powershell
pip install -r backend/requirements.txt
```

pytest is available for development testing but is not a runtime dependency.

## Prerequisites

1. Obtain authorized access to the AgriScan repository and source code.
2. Install the required Python version and explicitly listed dependencies.
3. Obtain the approved `best_model.keras` artifact through the authorized internal distribution process.
4. Place the model at `models/best_model.keras` and verify its SHA-256 checksum:

   `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`

5. Configure the real Keras provider and successfully verify model initialization, backend health, and an actual image prediction.

## Installation

See [installation-and-setup.md](docs/installation-and-setup.md) for environment setup, dependency installation, and model artifact preparation.

## Running the application

Production runs the Keras provider by default. The model artifact must be present at `models/best_model.keras`.

From the repository root:

```powershell
$env:PYTHONPATH = (Get-Location).Path
python backend\main.py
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

The Keras provider loads a trained model from `models/best_model.keras`. This file is not tracked in Git and must be provisioned separately through the authorized internal distribution process. Verify the SHA-256 checksum after placement:

```powershell
Get-FileHash models\best_model.keras -Algorithm SHA256
```

Expected: `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`

## Production restrictions

- Production must use the Keras provider, not MockProvider. MockProvider is reserved for development and testing.
- The model is for authorized internal use only.
- Model weights and datasets must not be redistributed through GitHub.
- Prediction accuracy has not yet been established through a sufficiently large independent evaluation.

## Limitations

- The model is a research baseline trained on PlantVillage tomato leaf data; it does not establish real-world outdoor performance.
- The API does not identify specific disease subtypes; it reports `healthy` or `diseased` only.
- Dataset and model redistribution requires separate legal review (CC BY-SA 3.0 ShareAlike).
