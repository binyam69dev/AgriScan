# Installation and Setup

## Prerequisites

- Windows 10/11
- Python 3.11.x

## Create a virtual environment

From the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

## Install dependencies

Backend runtime dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Declared: `Flask==3.1.3`, `Werkzeug==3.1.9`.

AI service dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r ai_services\requirements.txt
```

Declared: `NumPy==1.26.4`, `Pillow==10.4.0`, `tensorflow==2.15.1`.

> Note: The backend imports Pillow directly for image decoding, but Pillow is declared in `ai_services/requirements.txt`, not in `backend/requirements.txt`. Install both manifests to ensure all runtime imports resolve.

## Prepare the model artifact (optional)

The Keras provider requires a trained model artifact at `models/best_model.keras`. This file is not tracked in Git and must be provisioned separately:

1. Obtain `models/best_model.keras` through the approved distribution channel.
2. Verify the SHA-256 checksum: `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`
3. Expected file size: 9,662,605 bytes

Without the model artifact, the mock provider is used by default and no TensorFlow is required.

## Configure the application

Configuration is provided through environment variables. See [configuration.md](configuration.md) for the complete variable reference.

Common examples:

```powershell
$env:PORT = "5055"
.\.venv\Scripts\python.exe -m backend.main
```

Clear overrides:

```powershell
Remove-Item Env:HOST -ErrorAction SilentlyContinue
Remove-Item Env:PORT -ErrorAction SilentlyContinue
```

## Start the application

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m backend.main
```

The backend starts at `http://127.0.0.1:5000` by default with debug mode disabled.

## Verify the installation

1. Start the backend.
2. Request `GET /api/health` and confirm the response is `{"status":"ok"}`.
3. Submit a JPEG or PNG image to `POST /api/predict` and confirm a four-field prediction result is returned.

## Troubleshooting

| Issue | Cause | Resolution |
|-------|-------|------------|
| `ConfigurationError` for `HOST` or `PORT` | Invalid or empty environment variable | Clear with `Remove-Item Env:HOST` / `Remove-Item Env:PORT` or set a valid value |
| Connection refused on health request | Backend not running or wrong port | Confirm the backend is running and the URL host/port match the configured values |
| Port already in use | Another process is listening on the configured port | Choose another port with `$env:PORT` |
| `ModuleNotFoundError` for `flask` | Runtime dependencies not installed | Install `backend\requirements.txt` into the virtual environment |
| `ModuleNotFoundError` for `PIL` | Pillow not installed | Install `ai_services\requirements.txt` (Pillow is declared there) |
| `ProviderUnavailableError` → HTTP 503 | Keras provider selected but model artifact missing | Provide `models/best_model.keras` or use the default mock provider |
