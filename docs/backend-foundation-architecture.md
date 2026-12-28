# AgriScan — Backend Foundation Architecture (Phase 2)

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Phase:** 2 — Backend Foundation
**Status:** Approved and finalized
**Canonical source:** `docs/backend-foundation-architecture.md`

---

## 1. Purpose and Scope

Phase 2 establishes the minimal Flask backend foundation for AgriScan. It is the first implementation phase, following Phase 1 (requirements, design, and documentation only). Phase 2 implements only the backend foundation subset approved in Phase 1.

**Phase 2 purpose:** Provide a configured, testable HTTP application with an independent health check, centralized foundational error handling, safe logging, and a documented local startup path.

**Phase 2 objectives:**

- Start the Flask application through an application factory.
- Load and validate the approved backend foundation configuration.
- Provide `GET /api/health` with the exact approved response.
- Return approved JSON error responses for foundational 404, 405, and 500 cases.
- Log startup and internal application errors without exposing sensitive data.
- Provide backend unit and API tests for the implemented foundation.
- Keep the backend independent of AI services, model artifacts, training, and prediction functionality.

---

## 2. Backend Directory Structure

Phase 2 implements only the following subset of the approved target architecture:

```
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

**Note on later-phase additions:** `backend/app/routes/predict.py` was added in a later phase (Phase 4) and is not part of the original Phase 2 implementation or scope; `/api/predict` is not registered by `create_app()`. `backend/app/services/prediction.py` was also added in a later phase. Phase 2 contains no implementation in `ai_services/` and imports no AI service modules.

---

## 3. Flask Application Factory and Startup Lifecycle

`backend/app/__init__.py` defines the `create_app()` application factory:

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
7. Registers the `health` blueprint (`GET /api/health`).
8. Registers centralized 404, 405, and 500 JSON error handlers.
9. Logs the generic startup message `AgriScan backend application initialized`.
10. Returns the configured Flask application.

**Important:** Importing `backend.app` does not start a server. `app.run()` is only invoked inside `backend/main.py` under the `if __name__ == "__main__"` guard.

`backend/main.py` is the startup entry point. It calls `create_app()`, catches `ConfigurationError` at the startup boundary (printing a concise safe message to stderr and exiting with status `1` without a traceback), and runs the application with `debug=False` when executed directly.

---

## 4. Configuration and Environment Variables

Phase 2 supports exactly two runtime environment settings:

| Setting | Default | Accepted values |
|---------|---------|-----------------|
| `HOST` | `127.0.0.1` | Non-empty string; `localhost` (any letter case); or any valid IPv4/IPv6 address |
| `PORT` | `5000` | Integer or numeric string in range 1–65535 (booleans rejected) |

`backend/app/config.py` provides:

- `load_config(environ=None)`: Reads `HOST` and `PORT` from `os.environ` (or a supplied mapping), applies defaults when absent, validates both, and returns `{"HOST": host, "PORT": port}`.
- `validate_config(config)`: Validates `HOST` and `PORT` values already present in application configuration.
- `ConfigurationError`: A `ValueError` subclass raised for invalid configuration.

Configuration is validated in `create_app()` before application startup proceeds. Invalid values raise `ConfigurationError`, which is caught at the startup boundary in `backend/main.py` — a concise safe message is printed to stderr, the process exits with status `1`, no traceback is emitted, and no server starts.

Phase 2 does not validate AI, provider, preprocessing, confidence, upload, or model settings because those settings belong to later phases.

---

## 5. Host, Port, and Debug Defaults

| Setting | Default | Notes |
|---------|---------|-------|
| `HOST` | `127.0.0.1` | Non-loopback bind requires explicit opt-in and security review |
| `PORT` | `5000` | Configurable via environment variable |
| `DEBUG` | `False` | Always `False` in the supported startup path; `FLASK_DEBUG=1` does not enable debug |

---

## 6. Health Endpoint Behavior and AI-Service Independence

**Contract:**

| Item | Value |
|------|-------|
| Route | `GET /api/health` |
| HTTP status | `200` |
| Content type | `application/json` |
| Exact body | `b'{"status":"ok"}'` |

The endpoint is implemented in `backend/app/routes/health.py`. It does not import or call AI services, providers, preprocessing, confidence logic, datasets, training code, model artifacts, or TensorFlow/Keras. Unsupported methods such as `POST /api/health` return the approved 405 JSON response.

**AI-service independence:** The health endpoint remains independent of Phase 3 and Phase 4 resources. The Phase 2 independence test blocks imports of `tensorflow`, `keras`, `ai_services`, `ai_training`, `PIL`, `numpy`, `sklearn`, `simulation`, and `models`, then imports `backend.app`, creates the application, requests `GET /api/health`, verifies HTTP `200` with `{"status":"ok"}`, confirms none of the blocked modules loaded, and confirms `/api/predict` is not registered.

---

## 7. Error Handlers and Safe JSON Responses

Phase 2 uses this JSON error envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description."
  }
}
```

The implemented Phase 2 handlers:

| HTTP status | Code | Message | Condition |
|-------------|------|---------|-----------|
| `404` | `NOT_FOUND` | The requested resource was not found. | Unknown route |
| `405` | `METHOD_NOT_ALLOWED` | The requested method is not allowed for this resource. | Route exists but method is unsupported |
| `500` | `INTERNAL_ERROR` | An unexpected internal error occurred. | Unexpected application/internal error |

Other error codes documented in `api-reference.md` belong to later phases and are not implemented in Phase 2. The 500 response is generic and does not include exception messages, class names, tracebacks, or request secrets.

Sensitive-information protection: `_AgriScanFlask.log_exception()` is a no-op so default Flask exception logging does not dump sensitive exception details. Tests verify that unrelated environment secrets, exception messages, request query values, and traceback text do not appear in captured logs or 500 response bodies.

---

## 8. Dependency Ownership and Version Pins

**Backend runtime dependencies (`backend/requirements.txt`):**

- `Flask==3.1.3`
- `Werkzeug==3.1.9`

`Pillow==10.4.0` was added during Phase 4 for image processing but is not part of the Phase 2 backend foundation. It is declared in `ai_services/requirements.txt` alongside NumPy, as it is imported by Phase 3 preprocessing and Phase 4 prediction services, not by Phase 2 backend code.

**Development/test dependencies (`backend/requirements-dev.txt`):**

- `-r requirements.txt`
- `pytest==9.2.0`

Test dependencies are not mandatory production runtime dependencies. Phase 2 does not include TensorFlow, Keras, NumPy, scikit-learn, `requests`, or `ruff` in backend requirements.

Dependency direction: Backend runtime dependencies must remain separate from AI training dependencies. TensorFlow must not be a Phase 2 backend dependency.

---

## 9. Logging Behavior

- Application logging uses the Flask application logger (`app.logger`) configured at `INFO` level with the format `%(asctime)s %(levelname)s %(name)s: %(message)s`.
- Application initialization logs only the fixed message `AgriScan backend application initialized`.
- Internal 500 handling logs only the fixed message `Unhandled application error`.
- Invalid startup configuration is reported only through a concise stderr `ConfigurationError` message; no traceback or unrelated environment values are printed.
- Tests verify that unrelated environment secrets, exception messages, request query values, and traceback text do not appear in captured logs or 500 response bodies.
- Debug mode remains disabled by default; the supported startup path calls `app.run(..., debug=False)`.

---

## 10. Testing Architecture and Test Commands

**Phase 2 test files** (under `backend/tests/`):

| Test file | Coverage |
|-----------|----------|
| `test_app_factory.py` | Factory creation, defaults, environment configuration, invalid configuration, only health route registered |
| `test_config.py` | Default values, accepted host/port values, whitespace trimming, case-insensitive `localhost`, invalid host/port values, boolean/non-integer port rejection, loaded-value validation |
| `test_errors.py` | 404, 405, and 500 JSON response structure, exact documented error messages, safe 500 response body |
| `test_health.py` | Byte-exact health response, unsupported method handling, isolated-subprocess AI/training dependency independence |
| `test_logging.py` | Generic startup/error logs, sensitive-information non-disclosure |
| `test_main.py` | Startup defaults, configured host/port, module invocation, invalid-configuration exit with status `1`, no traceback, secret non-disclosure, no server listener, genuine import failure preservation |
| `conftest.py` | Test application/client fixtures with testing configuration |

**Test commands** (run from the repository root):

```powershell
\.venv\Scripts\python.exe -m pytest backend\tests -q
```

To avoid creating Python bytecode or pytest cache files:

```powershell
\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider backend\tests -q
```

---

## 11. Original Phase 2 Test Evidence

**Recorded verification results (2026-12-23):**

| Check | Command / method | Result |
|-------|------------------|--------|
| Normal development tests | `python -B -m pytest -p no:cacheprovider backend\tests -q` | `50 passed` (Phase 2 test suite only; excludes Phase 4 prediction test files) |
| Existing isolated exact-pin environment tests | Isolated Python 3.11.9 environment with exact approved pins plus pytest | `50 passed` (Phase 2 test suite only; excludes Phase 4 prediction test files) |
| Fresh clean-install tests | Temporary Python 3.11.9 virtual environment outside the repository; exact documented `pip install` commands | `50 passed` (Phase 2 test suite only; excludes Phase 4 prediction test files) |
| Installed clean-environment versions | `importlib.metadata.version()` and `pip list --format=freeze` | Python `3.11.9`, Flask `3.1.3`, Werkzeug `3.1.9`, pytest `9.2.0` |
| Live server — package mode | `python -B -m backend.main` | HTTP `200`, byte-exact body `b'{"status":"ok"}'`, content type `application/json`, listener `127.0.0.1:5000`, debug mode off, no debugger |
| Live server — direct-script mode | `python -B backend/main.py` with alternate `PORT` | HTTP `200`, byte-exact body `b'{"status":"ok"}'`, content type `application/json`, loopback listener on configured port, debug mode off, no debugger |
| Invalid configuration startup | `PORT=not-a-port` and unrelated secret variable | Exit status `1`, concise safe stderr `ConfigurationError` message, no traceback, no secret leak, no listener started |
| Process and port cleanup | Verified PIDs absent and listeners released | All test processes exited; no tested ports remained occupied |
| Temporary clean environment cleanup | Temporary virtual environment removed | Removed and confirmed absent |

The clean-install environment was newly created outside the repository and installed the exact documented requirements. These results are recorded verification evidence for the current repository state, not a universal guarantee for every environment.

The Phase 2 test suite covers: application factory behavior, configuration defaults and invalid values (including whitespace trimming, case-insensitive `localhost`, boolean rejection, and non-string/non-integer port values), exact health response, HTTP method handling, 404/405/500 errors including exact documented JSON messages, logging safety, startup behavior, controlled invalid startup configuration without traceback or secret leakage, no server listener on invalid host, genuine import failure behavior, and AI/training independence.

---

## 12. Later Phase 4 Additions and Separation from Original Phase 2 Scope

`backend/app/routes/predict.py` and `backend/app/services/prediction.py` were added during Phase 4 to implement `POST /api/predict` image upload validation, decoding, preprocessing integration, and prediction coordination. These files are **not** imported or registered by Phase 2's `create_app()`. The `test_phase_2_registers_only_health_endpoint` test verifies that `create_app()` registers only `/api/health`.

Phase 4 test files (`backend/tests/test_predict.py` and `backend/tests/test_keras_inference.py`) exist under `backend/tests/` but are separate from the original Phase 2 test suite. The recorded Phase 2 test count of 50 passed refers to the original Phase 2 test files only and excludes these Phase 4 prediction-related tests. Historical documentation previously recorded `55 passed`; direct count of the Phase 2 test suite yields 50 tests.

Phase 2 does not implement: AI inference, image upload reception or validation, image decoding, preprocessing integration, dataset preparation, model training, real-model loading, software simulation, Flutter mobile application, or physical robot/actuator control.

---

## 13. Explicit Exclusions

The following are explicitly **not** part of Phase 2:

- AI service or provider implementation (Phase 3 — `ai_services/`)
- Confidence thresholds or uncertainty decision logic (Phase 3)
- `POST /api/predict`, image reception, upload validation, image decoding, or preprocessing integration (Phase 4)
- Dataset preparation, duplicate detection, or splitting (Phase 5)
- Model training, evaluation, or artifact export (Phase 6)
- Real-model loading, model inference, end-to-end integration, or software simulation (Phase 7)
- Flutter mobile application work
- Physical robot hardware, actuator control, or field deployment
- TensorFlow, Keras, Pillow, NumPy, scikit-learn, or training dependencies in the backend runtime

Phase 2 implements only the foundation contracts owned by Phase 2. Planned modules in the approved target architecture are not implemented unless they appear in the Phase 2 backend structure above.

---

## 14. Known Limitations and Phase Boundaries

- Phase 2 is a local backend foundation, not a production deployment configuration.
- The default bind address is `127.0.0.1`; LAN exposure is opt-in and requires security review before exposure.
- Authentication is outside the Phase 2 API scope.
- Phase 2 does not validate AI, provider, preprocessing, confidence, upload, or model settings — those belong to later phases.
- Passing Phase 2 checks does not authorize Phase 3. No phase automatically authorizes the next phase.
- The recorded test-pass counts depend on the repository state and installed environment and are not a universal guarantee for every environment.

---

## 15. Relevant Documentation References

| Document | Path | Relationship |
|----------|------|--------------|
| Backend Configuration — Phase 2 | `docs/configuration.md` | `HOST` and `PORT` configuration, validation, and startup failure behavior |
| Backend Installation and Setup — Phase 2 | `docs/installation-and-setup.md` | Windows PowerShell installation, test, and startup instructions |
| Running and Testing the Backend — Phase 2 | `docs/running-and-testing.md` | Runtime behavior, health checks, test results, and troubleshooting |
| System Architecture | `architecture.md` | Approved target architecture, module boundaries, dependency rules |
| API and Interface Contracts | `api-reference.md` | HTTP API, exact health response, Phase 2 ownership of 404/405/500 |
| Requirements Registry | `requirements.md` | `FR-P2-001` through `FR-P2-004` and `NFR-P2-001` through `NFR-P2-003` |
| Testing and Acceptance Plan | `testing-and-acceptance.md` | Test strategy, phase ownership, acceptance gates |
| Phase 1 Requirements and Design | `docs/requirements-and-design.md` | Phase 1 scope, design record, and verification evidence |
| Project Overview | `project-overview.md` | Project scope, phase boundaries, approved technical decisions |

---

**End of document.**
