# Backend Installation and Setup — Phase 2

This document provides the Windows PowerShell commands for installing the
Phase 2 Flask backend runtime and its separate test dependency, running the
Phase 2 tests, and starting the backend locally.

## Requirements

- Windows 10/11
- Python 3.11.x available as `py -3.11` or `python`
- Commands are run from the repository root. This workspace root is:

  ```text
  D:\PROJECTS\AgriScan
  ```

  If you cloned the repository elsewhere, substitute your own repository root.

## Navigate to the repository root

```powershell
Set-Location D:\PROJECTS\AgriScan
```

## Create an isolated environment

Run these commands from the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

## Activate the environment (optional)

To activate the virtual environment in the current PowerShell session:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activation is optional: all commands in this document invoke
`.\.venv\Scripts\python.exe` directly, so they work without activation as long
as they are run from the repository root.

## Install runtime dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Runtime pins:

- `Flask==3.1.3`
- `Werkzeug==3.1.9`

These are the only backend runtime dependencies. TensorFlow, Keras, Pillow,
NumPy, scikit-learn, and other AI/training dependencies are not part of the
Phase 2 backend runtime.

## Install test dependencies

Test dependencies are kept separate from backend runtime dependencies. The
development requirements file installs the runtime requirements plus the
approved pytest version:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

Test dependency pin:

- `pytest==9.2.0`

## Run Phase 2 tests

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

To avoid creating Python bytecode or pytest cache files in the workspace, the
verification commands used:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider backend\tests -q
```

Fresh Phase 2 verification evidence (2026-12-23): `50 passed` in the normal
development environment, `50 passed` in the existing isolated environment with
the exact approved pins, and `50 passed` in a newly created temporary clean
Python 3.11.9 environment outside the repository after running the documented
installation commands above. The clean environment reported Flask `3.1.3`,
Werkzeug `3.1.9`, and pytest `9.2.0`; both documented startup modes were also
verified before the temporary environment was removed. That is recorded
verification evidence, not a guarantee for every environment.

## Start the backend

From the repository root, using module invocation:

```powershell
.\.venv\Scripts\python.exe -m backend.main
```

Alternative script launch from the repository root:

```powershell
.\.venv\Scripts\python.exe backend\main.py
```

Both methods support the documented startup path. The default configuration
binds to `127.0.0.1:5000` with debug mode disabled. `HOST` and `PORT` may be set
through environment variables for explicit local configuration; the default
must remain `127.0.0.1` unless LAN exposure is explicitly reviewed and
approved. Stop the backend with `Ctrl+C` in the terminal running it.

See [running-and-testing.md](running-and-testing.md) for configuration
overrides, stopping behavior, error cases, and acceptance checks.

## Check the health endpoint

In a second PowerShell window, with the backend running on the default port:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
```

Expected HTTP contract:

- Status: HTTP `200`
- Exact JSON body: `{"status":"ok"}`

PowerShell's `Invoke-RestMethod` parses the JSON into an object and displays:

```text
status
------
ok
```

If `PORT` was changed, use the configured port in the URL, for example
`http://127.0.0.1:5055/api/health`.

## Installation verification summary

A completed installation can be checked by:

1. Running the Phase 2 tests and observing a successful collection and pass
   result in the installed test environment.
2. Starting the backend with one of the two documented startup commands.
3. Requesting `GET /api/health` and observing HTTP `200` with body
   `{"status":"ok"}`.

Fresh Phase 2 verification recorded `50 passed` in normal, isolated exact-pin,
and clean-install environments and HTTP `200` with exact body `{"status":"ok"}`
from both startup modes; see [running-and-testing.md](running-and-testing.md)
for exact verification details.

## Limitations and scope notes

- The setup commands are Windows PowerShell examples for the approved Windows
  10/11 target.
- The repository path above is workspace-specific; use your clone's root.
- Recorded test-pass counts depend on the repository state and installed
  environment and are not a universal guarantee.
- Phase 2 provides `/api/health` only. It does not provide `/api/predict`, image
  upload, AI inference, dataset processing, training, or model loading.

## Related Phase 2 Documentation

- [Phase 2 — Backend Foundation](docs/backend-foundation-architecture.md)
- [Backend Configuration — Phase 2](configuration.md)
- [Running and Testing the Backend — Phase 2](running-and-testing.md)
