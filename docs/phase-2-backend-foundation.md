# Phase 2 — Backend Foundation

**Status: Approved and finalized (2026-12-23).** Phase 2 implements only the Flask backend foundation subset approved in Phase 1. Phase 3 has not started.

## 1. Purpose and Objectives

Phase 2 establishes the minimal Flask backend foundation for AgriScan. Its purpose is to provide a configured, testable HTTP application with an independent health check, centralized foundational error handling, safe logging, and a documented local startup path.

The Phase 2 objectives are:

- Start the Flask application through an application factory.
- Load and validate the approved backend foundation configuration.
- Provide `GET /api/health` with the exact approved response.
- Return approved JSON error responses for foundational 404, 405, and 500 cases.
- Log startup and internal application errors without exposing sensitive data.
- Provide backend unit and API tests for the implemented foundation.
- Keep the backend independent of AI services, model artifacts, training, and prediction functionality.

## 2. Scope

### Included Responsibilities

- Flask application initialization through `backend/app/__init__.py`.
- Phase 2 `HOST` and `PORT` configuration loading and validation through `backend/app/config.py`.
- The `GET /api/health` endpoint in `backend/app/routes/health.py`.
- Centralized JSON handlers for 404, 405, and unexpected 500 errors.
- Basic safe logging for application initialization and internal errors.
- Safe startup configuration failure reporting through `backend/main.py`.
- Local backend startup through `backend/main.py`.
- Backend runtime and development/test dependency files.
- Backend tests under `backend/tests/`.

### Explicitly Excluded Responsibilities

- AI service or provider implementation (Phase 3).
- Confidence thresholds or uncertainty decision logic (Phase 3).
- `POST /api/predict`, image reception, upload validation, image decoding, or preprocessing integration (Phase 4).
- Dataset preparation, duplicate detection, or splitting (Phase 5).
- Model training, evaluation, or artifact export (Phase 6).
- Real-model loading, model inference, end-to-end integration, or software simulation (Phase 7).
- Flutter mobile application work.
- TensorFlow, Keras, Pillow, NumPy, scikit-learn, or training dependencies in the backend runtime.

Phase 2 implements only the foundation contracts owned by Phase 2. Planned modules in the approved target architecture are not implemented unless they appear in the Phase 2 backend structure below.

## 3. Backend Directory Structure

The Phase 2 implementation uses this subset of the approved target architecture:

```text
backend/
├── app/
│   ├── routes/
│   │   ├── __init__.py       # Routes package marker
│   │   └── health.py         # GET /api/health
│   ├── services/
│   │   └── __init__.py       # Services package marker only
│   ├── __init__.py           # Flask application package and application factory
│   └── config.py             # Phase 2 configuration loading and validation
├── tests/
│   ├── conftest.py
│   ├── test_app_factory.py
│   ├── test_config.py
│   ├── test_errors.py
│   ├── test_health.py
│   ├── test_logging.py
│   └── test_main.py
├── main.py                   # Backend startup entry point
├── requirements.txt          # Runtime dependencies
└── requirements-dev.txt      # Runtime plus development/testing dependencies
```

`backend/app/routes/predict.py` is not present in Phase 2 and `/api/predict` is not registered. `backend/app/services/__init__.py` contains only a package docstring; no prediction coordination service exists yet.

## 4. Module Responsibilities

| Module | Implemented responsibility |
|---|---|
| `backend/app/__init__.py` | Defines `create_app()`, initializes the Flask application, applies configuration, configures safe logging, registers the health blueprint, and registers 404/405/500 JSON error handlers. |
| `backend/app/config.py` | Defines `ConfigurationError`, defaults `DEFAULT_HOST="127.0.0.1"` and `DEFAULT_PORT=5000`, environment loading through `load_config()`, and validation helpers. |
| `backend/app/routes/health.py` | Defines the `health` blueprint and the `GET /api/health` handler. |
| `backend/app/routes/__init__.py` | Package marker for route modules. |
| `backend/app/services/__init__.py` | Package marker documenting that Phase 2 does not implement prediction coordination services. |
| `backend/main.py` | Creates the module-level `app` from `create_app()`, catches `ConfigurationError` at the startup boundary to print a concise safe stderr message and exit with status `1` without a traceback, and runs locally with configured host and port, explicitly passing `debug=False`. |
| `backend/requirements.txt` | Pins Phase 2 backend runtime dependencies. |
| `backend/requirements-dev.txt` | Includes `requirements.txt` and pins the testing dependency separately. |
| `backend/tests/` | Verifies factory, configuration, health, errors, logging, startup, import-failure, and AI-independence behavior. |

## 5. Flask Application Factory

`backend/app/__init__.py` defines:

```python
create_app(
    config: Mapping[str, Any] | object | None = None,
    environ: Mapping[str, str] | None = None,
) -> Flask
```

The factory performs these steps in order:

1. Creates the Flask application using the internal `_AgriScanFlask` subclass with `static_folder=None`.
2. Sets `app.config["DEBUG"] = False`.
3. Loads and validates `HOST` and `PORT` from `environ` (or `os.environ` when no mapping is supplied) and applies them to application configuration.
4. Optionally applies an explicit programmatic configuration mapping or object when `config` is passed.
5. Calls `validate_config()` on the resulting configuration.
6. Configures the application logger.
7. Registers the `health` blueprint.
8. Registers centralized 404, 405, and 500 error handlers.
9. Logs the generic startup message `AgriScan backend application initialized`.

Configuration details are documented in [configuration.md](configuration.md).

## 6. Configuration Integration

Phase 2 supports exactly two runtime environment settings:

- `HOST`, default `127.0.0.1`.
- `PORT`, default `5000`.

Invalid values raise `ConfigurationError` during `create_app()` before application startup proceeds. When started through `backend/main.py`, `ConfigurationError` is caught at the startup boundary (`backend/main.py:12-16`): a concise, safe message prefixed `ConfigurationError:` is printed to stderr, startup exits with status `1`, no traceback is emitted, and no server starts. Phase 2 does not validate AI, provider, preprocessing, confidence, upload, or model settings because those settings belong to later phases. See [configuration.md](configuration.md) for accepted values, validation rules, examples, and error behavior.

## 7. Health Endpoint Contract

The approved Phase 2 health contract is:

```http
GET /api/health
```

Success response:

- HTTP status: `200`
- Content type: JSON
- Exact body: `{"status":"ok"}`

The endpoint is implemented in `backend/app/routes/health.py`. It does not import or call AI services, providers, preprocessing, confidence logic, datasets, training code, model artifacts, or TensorFlow/Keras. Unsupported methods such as `POST /api/health` return the approved 405 JSON response.

## 8. JSON Error-Handling Contract

Phase 2 uses this envelope for errors:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description."
  }
}
```

The implemented Phase 2 handlers are:

| HTTP status | Code | Message | Condition |
|---|---|---|---|
| `404` | `NOT_FOUND` | `The requested resource was not found.` | Unknown route |
| `405` | `METHOD_NOT_ALLOWED` | `The requested method is not allowed for this resource.` | Route exists but method is unsupported |
| `500` | `INTERNAL_ERROR` | `An unexpected internal error occurred.` | Unexpected application/internal error |

Other error codes documented in `api-reference.md` belong to later phases and are not implemented in Phase 2. The 500 response is generic and does not include exception messages, class names, tracebacks, or request secrets.

## 9. Logging and Security Considerations

- Application logging uses the Flask application logger (`app.logger`) configured at `INFO` level with the format `%(asctime)s %(levelname)s %(name)s: %(message)s`.
- Application initialization logs only the fixed message `AgriScan backend application initialized`.
- Internal 500 handling logs only the fixed message `Unhandled application error`.
- Invalid startup configuration is reported only through a concise stderr `ConfigurationError` message; no traceback or unrelated environment values are printed.
- `_AgriScanFlask.log_exception()` is a no-op so default Flask exception logging does not dump sensitive exception details.
- Tests verify that unrelated environment secrets, exception messages, request query values, and traceback text do not appear in captured logs or 500 response bodies.
- Debug mode remains disabled by default; the supported startup path calls `app.run(..., debug=False)`. `FLASK_DEBUG=1` does not enable debug in the verified startup path.
- The default bind address is `127.0.0.1`. A non-default host may be configured explicitly, but LAN or network exposure is opt-in and requires security review before exposure.
- Authentication is outside the Phase 2 API scope.

## 10. Runtime and Testing Dependency Ownership

`backend/requirements.txt` contains only backend runtime dependencies:

- `Flask==3.1.3`
- `Werkzeug==3.1.9`

`backend/requirements-dev.txt` contains the runtime requirements plus the separate testing dependency:

- `-r requirements.txt`
- `pytest==9.2.0`

Test dependencies are not mandatory production runtime dependencies. Phase 2 does not include TensorFlow, Keras, Pillow, NumPy, scikit-learn, `requests`, or `ruff` in backend requirements. Installation commands are in [installation-and-setup.md](installation-and-setup.md).

## 11. Testing Strategy and Acceptance Criteria

Phase 2 tests are located under `backend/tests/`:

- `test_app_factory.py`: factory creation, defaults, environment configuration, invalid configuration, and only the health route being registered.
- `test_config.py`: default values, accepted host/port values including whitespace trimming and case-insensitive `localhost`, invalid host/port values including boolean and non-string/non-integer port types, and loaded-value validation.
- `test_health.py`: byte-exact health response, unsupported method handling, and isolated-subprocess AI/training dependency independence.
- `test_errors.py`: 404, 405, and 500 JSON response structure, exact documented error messages, and safe 500 response body.
- `test_logging.py`: generic startup/error logs and sensitive-information non-disclosure.
- `test_main.py`: startup defaults and configured host/port use, debug disabled, module invocation, controlled invalid-configuration exit with status `1`, no traceback, secret non-disclosure, no server listener, and preservation of genuine import failures.
- `conftest.py`: test application/client fixtures with testing configuration.

Run the suite from the repository root with the installed test dependencies:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

To avoid creating Python bytecode or pytest cache files in the repository:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider backend\tests -q
```

Phase 2 acceptance requires the application factory, default/configured configuration behavior, exact health contract, foundational JSON errors, safe logging, startup behavior, dependency separation, and AI-independence checks to pass their tests and review. Passing these checks does not authorize Phase 3.

## 12. Installation, Execution, and Verification Evidence

### 12.1 Installation

From the repository root on Windows 10/11 with Python 3.11.x:

```powershell
Set-Location D:\PROJECTS\AgriScan
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

Activation is optional because the commands invoke `.\.venv\Scripts\python.exe` directly. The runtime file installs only `Flask==3.1.3` and `Werkzeug==3.1.9`; the development file includes the runtime requirements and `pytest==9.2.0`. Full setup details are in [installation-and-setup.md](installation-and-setup.md).

### 12.2 Execution

Start the backend from the repository root using either supported method:

```powershell
.\.venv\Scripts\python.exe -m backend.main
```

```powershell
.\.venv\Scripts\python.exe backend\main.py
```

The default startup path binds to `127.0.0.1:5000`, sets `DEBUG=False`, passes `debug=False` explicitly to `app.run()`, and logs the fixed message `AgriScan backend application initialized`. Start it on an alternate port with `$env:PORT`, then verify from a second PowerShell window:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
```

Expected HTTP contract: status `200`, content type `application/json`, and exact body bytes `b'{"status":"ok"}'`. Stop the server with `Ctrl+C`. Operational details are in [running-and-testing.md](running-and-testing.md).

### 12.3 Final verification evidence (2026-12-23)

| Check | Command / method | Result |
|---|---|---|
| Normal development tests | `python -B -m pytest -p no:cacheprovider backend\tests -q` | `55 passed` |
| Existing isolated exact-pin environment tests | Isolated Python 3.11.9 environment with the exact approved pins plus pytest | `55 passed` |
| Fresh clean-install tests | New temporary Python 3.11.9 virtual environment outside the repository created with `py -3.11 -m venv`; exact documented `pip install` commands; tests run with `-B -m pytest -p no:cacheprovider backend\tests -q` | `55 passed` |
| Installed clean-environment versions | `importlib.metadata.version()` and `pip list --format=freeze` | Python `3.11.9`, Flask `3.1.3`, Werkzeug `3.1.9`, pytest `9.2.0` |
| Live server — package mode | `python -B -m backend.main` | HTTP `200`, byte-exact body `b'{"status":"ok"}'`, content type `application/json`, listener `127.0.0.1:5000`, debug mode off, no debugger |
| Live server — direct-script mode | `python -B backend/main.py` with an alternate `PORT` | HTTP `200`, byte-exact body `b'{"status":"ok"}'`, content type `application/json`, loopback listener on configured port, debug mode off, no debugger |
| Invalid configuration startup | Package and direct-script modes with `PORT=not-a-port` and an unrelated secret variable | Exit status `1`, concise safe stderr `ConfigurationError` message mentioning `PORT`, no traceback, no secret leak, no listener started |
| Process and port cleanup | Terminated only the started launcher/listener processes via `CTRL_BREAK_EVENT`; verified PIDs absent and checked listeners | All test processes exited; no tested ports remained occupied |
| Temporary clean environment cleanup | Removed the temporary virtual environment outside the repository | Removed and confirmed absent |

The clean-install environment was newly created outside the repository and installed the exact documented requirements. Pip used its normal local package cache where available; package versions in the new environment were verified independently. Because test results can vary with local state, these results are recorded verification evidence for the current repository state, not a universal guarantee for every environment.

## 13. Integration Continuity with Phase 1

Phase 2 follows the approved Phase 1 architecture and contracts recorded at the repository root:

- [architecture.md](../architecture.md) defines the backend structure, module responsibilities, dependency boundaries, localhost default, and Phase 2 ownership.
- [api-reference.md](../api-reference.md) defines the exact health response, Phase 2 ownership of 404/405/500, and Phase 2/4/7 boundaries.
- [technology-stack.md](../technology-stack.md) defines Flask/Werkzeug ownership, pytest as a development/testing dependency, and the `HOST`/`PORT` configuration baseline.
- [requirements.md](../requirements.md) defines `FR-P2-001` through `FR-P2-004` and `NFR-P2-001` through `NFR-P2-003`.
- [testing-and-acceptance.md](../testing-and-acceptance.md) defines Phase 2 API, error, startup, and dependency-independence verification.
- [phase-1-requirements-and-design.md](../phase-1-requirements-and-design.md) and [project-overview.md](../project-overview.md) define phase boundaries, scope, and approved technical decisions.

The Phase 2 implementation does not modify those approved contracts or redefine their requirements.

## 14. Separation from Phase 3 and Phase 4

- **Phase 3 — AI service and provider foundation:** provider interface, confidence and uncertainty rules, mock provider, provider selection/unavailability, and preprocessing foundations belong to `ai_services/`. Phase 2 contains no implementation in `ai_services/` and imports no AI service modules.
- **Phase 4 — Prediction API and upload workflow:** `POST /api/predict`, `backend/app/routes/predict.py`, image upload reception, validation, decoding, preprocessing integration, and prediction coordination belong to Phase 4 and later. Phase 2 does not implement them and does not register `/api/predict`.
- The health endpoint remains independent of Phase 3 and Phase 4 resources. The Phase 2 independence test blocks imports of AI/training dependencies, verifies `/api/health` still returns `200 {"status":"ok"}`, confirms no blocked module is loaded, and confirms `/api/predict` is not registered.

## 15. Related Phase 2 Documentation

- [Configuration — Phase 2](configuration.md)
- [Backend Installation and Setup — Phase 2](installation-and-setup.md)
- [Running and Testing the Backend — Phase 2](running-and-testing.md)
