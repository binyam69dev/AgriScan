# AgriScan Backend (Python 3.11.9)

Flask REST API for the AgriScan robotic plant-disease detection prototype.

Phase 3 status: **backend foundation** — configuration, health endpoint,
logging, error handling, image validation/preprocessing, and a replaceable
prediction provider that raises ``ProviderUnavailableError`` until the trained
artifact and preprocessing specification are delivered.

The ``ModelPredictionProvider`` implements the Phase 3 contract: it accepts a
``model_dir`` configuration path, stores it via the ``model_dir`` property, and
raises ``ProviderUnavailableError`` on ``predict()``. It does not import
TensorFlow or Keras at any level (module-level or lazy). A verified December 16
pilot artifact exists for future real-model integration, but the provider itself
remains a TensorFlow/Keras‑free stand-in.

TensorFlow is **not** imported in the provider layer. The ``mock`` provider is
the usable provider in Phase 3. Selecting ``AGRISCAN_PREDICTION_PROVIDER=model``
starts the application (health, logging and error handling keep working) but
uses a placeholder provider that rejects every prediction with
``ProviderUnavailableError`` until the AI team delivers the trained artifact,
class labels, input dimensions, colour order and normalisation, loading and
output‑format instructions.

No `/api/predict` route exists in Phase 3; that arrives with detection storage
in Phase 4.

---

## 1. Setup (Windows PowerShell)

```powershell
cd D:\PROJECTS\AgriScan\ai-service
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If script execution is blocked:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

You can also run the interpreter directly without activating:

```powershell
D:\PROJECTS\AgriScan\ai-service\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Verified environment (Phase 3):

| Component | Version | Compatibility |
|---|---|---|
| Python | 3.11.9 | — |
| Flask | 3.0.3 | — |
| Pillow | 10.4.0 | `Requires-Python >=3.8`, cp311 win_amd64 wheel |
| NumPy | 1.26.4 | `Requires-Python >=3.9`, cp311 win_amd64 wheel |
| waitress | 3.0.0 | — |
| pytest | 8.3.2 | — |

No TensorFlow package is installed or imported in this phase.

---

## 2. Run the backend

Development / demonstration (recommended, listens on the whole LAN):

```powershell
cd D:\PROJECTS\AgriScan\ai-service
.\venv\Scripts\python.exe app.py
```

Production-style server (no Flask dev server warnings):

```powershell
cd D:\PROJECTS\AgriScan\ai-service
.\venv\Scripts\\waitress-serve.exe --listen=0.0.0.0:5000 --call app:create_app
```

Expected console output:

```
AgriScan backend initialised | provider=mock | env=development | debug=False | model_dir=...\model
Listening on http://0.0.0.0:5000
LAN access enabled: use the laptop's IPv4 address, not localhost.
```

`0.0.0.0` is intentional: it binds every network interface so the ESP32-CAM
and the Android phone can connect. Do **not** expose this prototype to the
public internet.

---

## 3. Environment variables

All optional; the defaults are demo-safe.

| Variable | Default | Meaning |
|---|---|---|
| `AGRISCAN_HOST` | `0.0.0.0` | Bind interface |
| `AGRISCAN_PORT` | `5000` | TCP port |
| `AGRISCAN_DEBUG` | `0` | `1` enables Flask debug (development only) |
| `AGRISCAN_PREDICTION_PROVIDER` | `mock` | `mock` (working) or `model` (placeholder, rejects predictions) |
| `AGRISCAN_CONFIDENCE_THRESHOLD` | `0.80` | Experimental: below this a result is uncertain |
| `AGRISCAN_IMAGE_WIDTH` | `224` | Model input width (32–1024) |
| `AGRISCAN_IMAGE_HEIGHT` | `224` | Model input height (32–1024) |
| `AGRISCAN_MAX_UPLOAD_MB` | `8` | Upload size limit |
| `AGRISCAN_CORS_ORIGINS` | `*` | Comma-separated origins or `*` |
| `AGRISCAN_LOG_LEVEL` | `INFO` | `DEBUG`…`CRITICAL` |
| `AGRISCAN_LOG_DIR` | `ai-service\\logs` | Rotating log location |
| `AGRISCAN_MODEL_DIR` | `ai-service\\model` | Future trained artifact location |
| `AGRISCAN_STORAGE_PATH` | `ai-service\\storage\\data\\detections.json` | Reserved for Phase 4 |

The accepted image formats (`JPEG`, `PNG`) are fixed in
`image_processing.ALLOWED_IMAGE_FORMATS`; changing them also requires a
preprocessing review.

PowerShell example:

```powershell
$env:AGRISCAN_PORT = "5050"
$env:AGRISCAN_LOG_LEVEL = "DEBUG"
.\venv\Scripts\python.exe app.py
```

The variables are per-terminal. Do not commit them; the repository ships no
secrets.

---

## 4. API (Phase 3 scope)

`GET /api/health` is the only endpoint. `POST /api/predict` is intentionally
not exposed until Phase 4, so no incomplete prediction can reach the robot.

### `GET /api/health`

```powershell
Invoke-RestMethod http://localhost:5000/api/health | ConvertTo-Json
```

```json
{
  "success": true,
  "status": "ok",
  "service": "agriscan-backend",
  "version": "1.0.0",
  "provider": "mock",
  "model_available": false,
  "time": "2026-12-11T10:30:00Z"
}
```

`model_available` only reports whether a model artifact file exists; it does
not prove the file loads. The mock provider is the only usable provider in
Phase 3.

### Image processing and prediction (internal, no endpoint)

`image_processing.preprocess_image()` accepts raw bytes and returns a
`ProcessedImage`:

| Property | Value |
|---|---|
| Formats | JPEG, PNG (verified by decoding, not by extension) |
| Colour | RGB, 3 channels |
| Size | 224×224 default (`IMAGE_WIDTH`/`IMAGE_HEIGHT`) |
| dtype / range | `float32`, 0.0–1.0 |
| Limits | 8 MB upload, 32–4096 px per side, full decode required |

`PredictionService.predict()` validates the processed image, calls the
configured provider, validates the output (label must be `healthy` or
`diseased`; confidence finite and in `[0,1]`) and recomputes uncertainty from
the configured threshold. `unknown` is **not** a provider label: it is reserved
for the backend's future safety fallback when no trustworthy prediction can be
returned. Provider exceptions are wrapped so internals never reach an API
consumer.

The mock provider is **not AI**. It hashes the image bytes to produce a stable
label and confidence in the 0.55–0.99 range, and always reports
`provider="mock"`. Identical images always produce identical placeholder
results.

Selecting `AGRISCAN_PREDICTION_PROVIDER=model` starts the application (health
still works) but uses a placeholder provider that rejects every prediction with
`ProviderUnavailableError` until the trained artifact and preprocessing
specification are delivered.

### Errors

Every failure uses the frozen envelope:

```json
{"success": false, "error": {"code": "NOT_FOUND", "message": "The requested resource was not found."}}
```

| Status | Code |
|---|---|
| 400 | `BAD_REQUEST` |
| 404 | `NOT_FOUND` |
| 405 | `METHOD_NOT_ALLOWED` |
| 413 | `FILE_TOO_LARGE` |
| 415 | `UNSUPPORTED_FORMAT` |
| 500 | `INTERNAL_ERROR` |
| 503 | `SERVICE_UNAVAILABLE` |

---

## 5. Access from the robot and phone (same Wi-Fi)

### 5.1 Find the laptop IPv4 address

```powershell
Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike "127.*" } |
    Select-Object IPAddress, InterfaceAlias
```

Example in this lab: `10.2.23.222` on `Ethernet 2`. **Do not use
`localhost`/`127.0.0.1` from the phone or ESP32** — there it means the device
itself.

### 5.2 Windows Firewall

Inspect the network profile first:

```powershell
Get-NetConnectionProfile | Select-Object Name, InterfaceAlias, NetworkCategory
```

If the profile is `Public`, either classify the lab network as private
(preferred):

```powershell
# Run PowerShell as Administrator
Set-NetConnectionProfile -InterfaceAlias "Ethernet 2" -NetworkCategory Private
```

or explicitly allow the port for the public profile (less strict):

```powershell
# Run PowerShell as Administrator
New-NetFirewallRule -DisplayName "AgriScan Backend TCP 5000" `
    -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow `
    -Profile Private,Domain,Public
```

If access still fails, confirm nothing else owns port 5000:

```powershell
Get-NetTCPConnection -LocalPort 5000 -State Listen
```

### 5.3 Verify from another device

On the phone or another laptop on the same Wi-Fi, open:

```
http://<laptop-ip>:5000/api/health
```

Or from PowerShell on that device:

```powershell
Invoke-RestMethod http://10.2.23.222:5000/api/health | ConvertTo-Json
```

Success proves: backend bound to `0.0.0.0`, firewall open, same subnet.

### 5.4 ESP32-CAM configuration (Phase 8)

The firmware will POST to:

```
http://<laptop-ip>:5000/api/predict
Content-Type: multipart/form-data
field: image
```

The IP must be configurable in the firmware; it changes between networks.

---

## 6. Tests

```powershell
cd D:\PROJECTS\AgriScan\ai-service
.\venv\Scripts\python.exe -m pytest -q
```

Coverage in Phase 3:

- `tests/test_config.py` — defaults, env overrides, image-size validation,
  invalid values rejected.
- `tests/test_health.py` — contract fields, UTC timestamp, provider name,
  model-artifact reporting, CORS header, 405 handling.
- `tests/test_api.py` — JSON 404/405/413/500 envelopes, internals not leaked,
  request logging, 8 MB default limit.
- `tests/test_image_processing.py` — JPEG/PNG success, RGB conversion, resize,
  `/255` normalisation, empty/corrupt/truncated/unsupported/oversized input,
  dimension limits, processed-array guards.
- `tests/test_prediction.py` — mock determinism and uncertainty, label and
  confidence validation (bad label, >1, <0, NaN, inf, non-numeric, missing
  provider), factory selection, model provider still unavailable.
- `tests/test_prediction_service.py` — successful mock run, app wiring, invalid
  input image, provider output guards, safe wrapping of provider crashes,
  threshold-authoritative uncertainty.
- `tests/test_dataset_grouping.py` — dataset grouping and organization.

**Phase 3 results: 38/38 provider/service tests pass, 23/23 Phase 2 foundation
tests pass, 61/61 Phase 2–3 combined tests pass.**

The test ``test_model_provider_loads_artifact_and_predicts`` is retained in the
suite as a Phase 6 regression test and **excluded from Phase 2–3 test counts**.
It exercises real-model inference, which is outside the Phase 3 placeholder
contract (``predict()`` raises ``ProviderUnavailableError``).

Tests never write to the real `logs/` directory or store images.

---

## 7. Logs

`ai-service/logs/agriscan.log` (rotating, 3 × 1 MB). Each request line records
method, path, status, duration and client IP — use it to diagnose robot
connection attempts. The `logs/` directory is gitignored.

---

## 8. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Browser on phone cannot connect | Wrong IP, firewall, or different Wi-Fi network |
| `Port 5000 already in use` | Set `AGRISCAN_PORT` or stop the other process |
| `Configuration error: ...` | Fix the named environment variable; the message states the range |
| `model_available: false` | Expected until the AI team delivers a model artifact |
| `ProviderUnavailableError` when predicting | `AGRISCAN_PREDICTION_PROVIDER=model` uses the Phase 3 placeholder; switch to `mock` |
| Requests logged with `client=...` but no response | `/api/predict` is not exposed yet; prediction foundation is internal in Phase 3 |

---