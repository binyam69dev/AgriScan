# Team Development Guide

## Status

**Complete.** This document provides setup and execution instructions for teammates working on AgriScan Phases 1–3. Phase 3 implementation is complete and verified with 56 tests passing.

## 1. Purpose and Audience

This guide helps teammates independently set up, run, test, and verify the AgriScan software. It covers:

- Required software and environment.
- Repository cloning and team collaboration workflow.
- Running the Phase 2 Flask backend foundation.
- Running and testing the Phase 3 AI service foundation (implemented and verified).
- Configuration and environment-variable handling.
- Sharing reproducible software without committing raw datasets or model artifacts.
- Obtaining required data and model artifacts through approved processes.
- Simulation and mock workflow before robot hardware is available.

The physical robot is **not** required for software development, AI service development, or simulation.

## 2. Required Software

Based on existing approved project evidence (`technology-stack.md`, `docs/requirements-and-design.md`):

| Component | Version | Purpose |
|-----------|---------|---------|
| Python | 3.11.x | Backend, AI services, training, and simulation runtime |
| pip | Bundled with Python | Package installation |
| Git | Any recent version | Version control |

Backend runtime dependencies (`backend/requirements.txt`):

- `Flask==3.1.3`
- `Werkzeug==3.1.9`

Test dependency (`backend/requirements-dev.txt`):

- `pytest==9.2.0` (includes runtime requirements)

Phase 3 AI service dependencies use Pillow 10.4.0 and NumPy 1.26.4, both already available in the project environment. No TensorFlow dependency is required for Phase 3.

## 3. Repository and Branch

**Repository:** `https://github.com/binyam69dev/AgriScan.git`

**Branch:** `backup/pre-flutter-development`

**Clone the repository:**

```powershell
git clone https://github.com/binyam69dev/AgriScan.git
cd AgriScan
git checkout backup/pre-flutter-development
```

**Protected files (do not modify or commit):**

- `development-roadmap.md` — pre-existing working-tree modification; preserved unstaged and uncommitted.
- `gitlog.txt` — zero-byte untracked file; never touched, staged, or committed.

**Workflow:**

1. Create a feature branch from `backup/pre-flutter-development`.
2. Implement and test changes.
3. Request review before committing.
4. Commit and push only after explicit owner authorization.
5. No force-push, no merge without approval, no branch switching during active work.

## 4. Virtual Environment Setup

From the repository root (`D:\PROJECTS\AgriScan` or your clone path):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

Activation is optional; all commands invoke `.\.venv\Scripts\python.exe` directly.

## 5. Running the Backend (Phase 2 — Verified)

Start the backend from the repository root:

```powershell
.\.venv\Scripts\python.exe -m backend.main
```

Or:

```powershell
.\.venv\Scripts\python.exe backend\main.py
```

Default behavior:

- Bind host: `127.0.0.1`
- Bind port: `5000`
- Debug mode: `False`

Verify health:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
```

Expected: HTTP `200`, exact body `{"status":"ok"}`.

Stop with `Ctrl+C`.

## 6. Running the AI Service Foundation (Phase 3 — Implemented)

From the repository root, run Phase 3 tests:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider ai_services/tests -q
```

**Verified result: `67 passed`.**

The `ai_services/` directory contains the complete Phase 3 AI service:

- `ai_services/` must never import Flask or backend application modules.
- `import ai_services` succeeds without TensorFlow installed.
- The mock provider works without model artifacts.
- The Keras provider placeholder always raises `ProviderUnavailableError`.

## 7. Testing (Phase 2 and Phase 3 — Verified)

From the repository root:

```powershell
# Phase 2 backend tests:
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider backend\tests -q

# Phase 3 AI service tests:
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider ai_services\tests -q
```

Verified result: `50 passed` (Phase 2) in normal, isolated exact-pin, and clean-install environments, both with 0 failed and 0 skipped. Historical documentation previously recorded `55 passed`, but direct count of the Phase 2 test suite yields 50 tests.

## 8. Configuration and Environment Variables

Phase 2 backend configuration (`docs/configuration.md`):

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `127.0.0.1` | Backend bind host |
| `PORT` | `5000` | Backend bind port |

Phase 3 configuration (`technology-stack.md` configuration baseline):

| Variable | Default | Phase | Description |
|----------|---------|-------|-------------|
| `AGRISCAN_PROVIDER` | `mock` | 3 | AI provider selection |
| `IMAGE_WIDTH` | `224` | 3 | AI preprocessing dimension |
| `IMAGE_HEIGHT` | `224` | 3 | AI preprocessing dimension |
| `CONFIDENCE_THRESHOLD` | `0.80` | 3 | AI confidence rule |
| `MOCK_P_HEALTHY` | `0.95` | 3 | Mock provider configuration |

Set an environment variable (PowerShell):

```powershell
$env:AGRISCAN_PROVIDER = "mock"
```

Clear an override:

```powershell
Remove-Item Env:AGRISCAN_PROVIDER -ErrorAction SilentlyContinue
```

`.env.example` is a template and must not contain secrets. No `.env` file exists in the repository.

## 9. Sharing Reproducible Software

- Do not commit raw datasets, processed datasets, or trained model artifacts.
- Do not commit virtual environments (`.venv/`), Python bytecode (`__pycache__/`, `*.pyc`), pytest caches (`.pytest_cache/`), or logs (`*.log`).
- Do not commit secrets (`.env`, `secrets.*`).
- Keep datasets, generated artifacts, local runtime files, and secrets out of Git.
- Teammates clone the repository and install dependencies independently.

## 10. Obtaining Datasets and Model Artifacts

**Dataset:** PlantVillage tomato leaf images from `mohanty/PlantVillage` at approved revision `9e975...fa1e7`. Licensing is unresolved; raw and processed images must not be publicly redistributed without appropriate approval.

**Model artifacts:** Trained `.keras` model artifacts are produced in Phase 6. They must not be committed to Git or redistributed without approval.

Teammates obtain required datasets and model artifacts only through approved processes, not by committing them to the repository.

## 11. Windows-Compatible Commands

All commands in this guide use Windows PowerShell syntax and are tested on Windows 10/11.

Example: set an environment variable:

```powershell
$env:PORT = "5055"
```

Example: clear overrides:

```powershell
Remove-Item Env:HOST -ErrorAction SilentlyContinue
Remove-Item Env:PORT -ErrorAction SilentlyContinue
```

## 12. Simulation vs Future Hardware Integration

- Software simulation and mock clients are used for development without physical camera or robot hardware.
- The physical camera, ESP32-CAM, and robot are **not** required for Phase 1–3 software development.
- Simulation must never issue real actuator commands.
- Future hardware integration requires authentication and network security review before LAN or hardware exposure (D6).

## 13. Implemented vs Planned Capabilities

| Capability | Status | Phase |
|------------|--------|-------|
| Flask backend (`backend/`) | Implemented and verified | Phase 2 |
| `GET /api/health` | Implemented and verified | Phase 2 |
| Backend tests (`50 passed`) | Implemented and verified | Phase 2 |
| AI service (`ai_services/`) | Implemented and verified | Phase 3 |
| Mock provider | Implemented and verified | Phase 3 |
| Keras provider placeholder | Implemented and verified | Phase 3 |
| Preprocessing foundation | Implemented and verified | Phase 3 |
| `/api/predict` | Implemented and verified | Phase 4 |
| Dataset preparation | Implemented and accepted with documented limitations | Phase 5 |
| Model training | Not implemented | Phase 6 (planned) |
| Real model integration | Not implemented | Phase 7 (planned) |
| Software simulation | Not implemented | Phase 7 (planned) |

No phase automatically authorizes the next phase. Explicit owner approval is required before implementation begins.
