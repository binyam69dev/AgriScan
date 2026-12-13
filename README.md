# AgriScan

AgriScan is an interdisciplinary engineering project from Addis Ababa Science and Technology University (IETP4115). It is a low-cost, autonomous ground robot that navigates crop rows, detects plant diseases offline using a TensorFlow Lite model on an ESP32-CAM, and sprays only diseased plants via a relay-controlled pump. A mobile app provides live video and spray logs. The project aims to reduce pesticide exposure for Ethiopian smallholder farmers while minimizing chemical waste and environmental contamination.

## Repository layout

| Path | Description |
| --- | --- |
| `ai-service/` | Python AI service: FastAPI inference API, prediction service, training pipeline, dataset tooling and tests |
| `mobile_app/` | Flutter application (live monitor and spray-log screens) |
| `communication/` | API documentation and robot/app integration notes |
| `.github/workflows/` | Continuous integration workflows |

## AI service

The `ai-service` directory holds the inference and training side of the project.

- `app.py` — FastAPI application entry point
- `api/` — HTTP routes (health and prediction endpoints)
- `services/` — prediction service layer
- `providers/` — pluggable model/backend providers (model, mock)
- `training/` — training pipeline: data loading, model definition, runtime and system checks
- `tools/` — dataset tooling: fetch, build-processed, build-splits and audit
- `tests/` — unit and integration tests
- `model/` — model metadata. Trained binaries (`*.keras`, `*.h5`, `*.tflite`) are intentionally excluded from version control.
- `dataset/` — dataset manifests, split CSVs and provenance records. Raw and processed images are intentionally excluded from version control.

### Setup

```cmd
cd ai-service
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Run the API:

```cmd
python app.py
```

Run the tests:

```cmd
run_tests.bat
```

Training dependencies live in `requirements-train.txt` and are installed into the isolated `training-venv` environment.

## Datasets and model artifacts

Raw and processed image datasets, the PlantVillage source images, virtual environments and trained model binaries are **not** committed. Dataset manifests, split CSVs and audit reports are committed so the datasets remain reproducible from their source records.

## mobile_app

The Flutter client lives in `mobile_app/` and provides the live camera monitor and spray-log views described above.

## License

See [LICENSE](LICENSE).
