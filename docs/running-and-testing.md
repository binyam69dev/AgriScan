# Running and Testing the Backend — Phase 2

## 1. Working Directory Requirements

Run all documented backend startup, test, and verification commands from the
repository root. This workspace root is:

```text
D:\PROJECTS\AgriScan
```

Navigate there in PowerShell (or use your own clone path):

```powershell
Set-Location D:\PROJECTS\AgriScan
```

The documented launch modes rely on running from the repository root so that
module and package imports resolve correctly. Do not run the documented
commands from arbitrary unrelated directories.

Virtual environment activation is optional because every command invokes the
virtual environment's Python executable directly. Installation and dependency
setup are documented in [installation-and-setup.md](installation-and-setup.md).

## 2. Supported Startup Methods

From the repository root, both of these startup methods are supported:

```powershell
.\.venv\Scripts\python.exe -m backend.main
```

```powershell
.\.venv\Scripts\python.exe backend\main.py
```

- `-m backend.main` imports `backend/main.py` as part of the `backend` package.
- `backend\main.py` runs the entry-point file directly, where Python puts the
  script's `backend` directory on the import path so the `app` package is
  available.
- `backend/main.py` selects the package-aware import using `if __package__:`, calls `create_app()`, and runs the application only when `__name__ == "__main__"`.

## 3. Default Runtime Behavior

With no `HOST` or `PORT` overrides:

- Bind host: `127.0.0.1`
- Bind port: `5000`
- Flask debug mode: `False`

At startup, the backend logs:

```text
AgriScan backend application initialized
```

The Flask development server reports that it is running on
`http://127.0.0.1:5000` and displays its development-server warning. Phase 2 is
a local backend foundation, not a production deployment configuration.

`backend/main.py` calls:

```python
app.run(host=app.config["HOST"], port=app.config["PORT"], debug=False)
```

Debug mode is therefore explicitly disabled in the supported runtime launch
path.

## 4. Configuration Override Examples

Phase 2 supports only `HOST` and `PORT` environment variables. See
[configuration.md](configuration.md) for full validation rules.

Set an explicit port:

```powershell
$env:PORT = "5055"
.\.venv\Scripts\python.exe -m backend.main
```

Verify health on that port from a second PowerShell window:

```powershell
Invoke-RestMethod http://127.0.0.1:5055/api/health
```

Set an explicit host (the default is `127.0.0.1`):

```powershell
$env:HOST = "127.0.0.1"
```

Remove overrides and return to defaults:

```powershell
Remove-Item Env:HOST -ErrorAction SilentlyContinue
Remove-Item Env:PORT -ErrorAction SilentlyContinue
```

`FLASK_DEBUG=1` does not enable debug mode in the verified startup path:
`backend/main.py` still passes `debug=False`, and a recorded startup test
verifies `app.config["DEBUG"]` remains `False`. Non-loopback host settings are
explicit opt-in; LAN/network exposure requires security review before use.

## 5. Stopping the Backend

Stop the running Flask development server with `Ctrl+C` in the PowerShell
window that started it. Wait for the process to exit before starting another
server on the same port.

## 6. Health Endpoint Verification

With the backend running, request:

```http
GET /api/health
```

From a second PowerShell window:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
```

`Invoke-RestMethod` displays the parsed JSON property:

```text
status
------
ok
```

The actual contract verified by the Phase 2 tests and startup smoke checks is:

- HTTP status: `200`
- Content type: application/json
- Exact response body: `{"status":"ok"}`

The health endpoint is independent of AI providers, model artifacts, TensorFlow,
preprocessing, confidence thresholds, datasets, and training status.
Unsupported methods on `/api/health`, such as `POST`, return HTTP `405` with
the Phase 2 `METHOD_NOT_ALLOWED` JSON error.

## 7. Running the Phase 2 Tests

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -q
```

To avoid creating Python bytecode or pytest cache files in the repository, the
verification used:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider backend\tests -q
```

Fresh Phase 2 verification results (2026-12-23):

- Normal development environment (Python 3.11.9): `50 passed`.
- Existing isolated environment with exact approved pins (`Flask==3.1.3`,
  `Werkzeug==3.1.9`, `pytest==9.2.0`): `50 passed`.
- Newly created temporary clean-install Python 3.11.9 environment outside the
  repository, using the documented installation commands: `50 passed` with
  Flask `3.1.3`, Werkzeug `3.1.9`, and pytest `9.2.0` verified.

Live-server verification on 2026-12-23 confirmed both `-m backend.main` and
`backend/main.py` startup modes returned HTTP `200`, exact body
`b'{"status":"ok"}'`, content type `application/json`, a `127.0.0.1` listener
on the configured port, debug mode off, and no debugger. Invalid `PORT`
configuration in both modes exited with status `1`, printed the concise
`ConfigurationError` message to stderr without a traceback or secret leakage,
and started no listener. All started launcher/listener processes were
terminated; no tested ports remained occupied and the temporary clean-install
environment was removed.

Those results are recorded verification evidence for the current implementation,
not a guarantee for every environment. The test suite covers the application
factory, configuration defaults and invalid values (including whitespace
trimming, case-insensitive `localhost`, boolean rejection, and non-string or
non-integer port values), exact health response, HTTP method handling,
404/405/500 errors including exact documented JSON messages, logging safety,
startup behavior, controlled invalid startup configuration without traceback or
secret leakage, no server listener on invalid host, genuine import failure
behavior, and AI/training independence.

## 8. Invalid Configuration Behavior

Configuration is validated before the application can start serving requests.
Invalid values raise `ConfigurationError` during application creation. When
launched through `backend/main.py`, `ConfigurationError` is caught at the startup
boundary (`backend/main.py:12-16`): a concise safe message prefixed
`ConfigurationError:` is written to stderr, the process exits with status `1`,
no traceback is printed, and no server or listener is created. The message
covers the invalid setting and does not expose unrelated environment values.

Invalid port example:

```powershell
$env:PORT = "not-a-port"
.\.venv\Scripts\python.exe -m backend.main
```

Representative controlled error from recorded verification:

```text
ConfigurationError: Invalid PORT value 'not-a-port': must be an integer between 1 and 65535.
```

Invalid host example:

```powershell
$env:HOST = "invalid host"
.\.venv\Scripts\python.exe -m backend.main
```

Representative controlled error from implementation/tests:

```text
ConfigurationError: Invalid HOST value 'invalid host': must be a valid IP address or 'localhost'.
```

Startup verification and regression tests confirm invalid configuration exits
with status `1`, prints no traceback, does not start a server or listener, and
does not expose unrelated secret environment values. Clear invalid overrides
before retrying:

```powershell
Remove-Item Env:HOST -ErrorAction SilentlyContinue
Remove-Item Env:PORT -ErrorAction SilentlyContinue
```

## 9. Implemented Error Response Contracts

Phase 2 error responses use this JSON envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description."
  }
}
```

Implemented Phase 2 errors:

| HTTP status | Code | Message | Verified example |
|---|---|---|---|
| `404` | `NOT_FOUND` | `The requested resource was not found.` | `GET /api/does-not-exist` |
| `405` | `METHOD_NOT_ALLOWED` | `The requested method is not allowed for this resource.` | `POST` or `DELETE` on `/api/health` |
| `500` | `INTERNAL_ERROR` | `An unexpected internal error occurred.` | Unexpected exception raised by a route |

Error codes documented for image validation, uploads, or provider failures in
`api-reference.md` belong to their assigned later phases, including Phase 3
provider-unavailability work and Phase 4 upload validation, and are not
implemented in Phase 2.

## 10. Logging and Sensitive-Information Protection

- Startup logging is the fixed generic message
  `AgriScan backend application initialized`.
- Internal 500 handling logs the fixed generic message
  `Unhandled application error`.
- Default Flask exception-detail logging is suppressed through the internal
  `_AgriScanFlask.log_exception()` override.
- Tests verify that unrelated environment secrets, exception messages, query
  values, and traceback text do not appear in the captured logs or the HTTP 500
  response body.
- Response error messages are fixed generic strings; they do not include
  exception details or tracebacks.
- Debug mode remains disabled in the supported runtime startup path.

## 11. AI-Independence Verification

Phase 2 includes an isolated-subprocess test that blocks imports of:

- `tensorflow`
- `keras`
- `ai_services`
- `ai_training`
- `PIL`
- `numpy`
- `sklearn`
- `simulation`
- `models`

The test then imports `backend.app`, creates the application, requests
`GET /api/health`, verifies HTTP `200` with `{"status":"ok"}`, confirms none of
the blocked modules loaded, and confirms `/api/predict` is not registered.

The Phase 2 route map contains only `/api/health`. Backend runtime requirements
contain only Flask and Werkzeug. No AI inference, upload, dataset, training, or
model-loading functionality is required or available in Phase 2. Fresh
clean-environment verification confirmed startup and health behavior in an
environment without TensorFlow, Keras, Pillow, NumPy, or scikit-learn.

## 12. Phase 2 Acceptance Checklist

The following technical checks are recorded by the Phase 2 tests and audit
evidence:

- [x] Flask application factory creates and configures the application.
- [x] Default configuration is `HOST=127.0.0.1`, `PORT=5000`, `DEBUG=False`.
- [x] Invalid host/port configuration is caught at startup, prints a safe stderr message, exits with status `1`, and emits no traceback.
- [x] `GET /api/health` returns HTTP `200` and exact body `{"status":"ok"}`.
- [x] Unsupported methods on the health route return 405 JSON.
- [x] Unknown routes return 404 `NOT_FOUND` JSON with the exact documented message.
- [x] Unsupported methods return 405 `METHOD_NOT_ALLOWED` JSON with the exact documented message.
- [x] Unexpected errors return safe 500 `INTERNAL_ERROR` JSON with the exact documented message.
- [x] Startup/error logs do not expose tested sensitive details.
- [x] Both documented startup modes work from the repository root.
- [x] Configured host/port are used and debug remains disabled.
- [x] Genuine dependency import errors are preserved and not masked.
- [x] Health and app creation work without AI/training dependencies.
- [x] `/api/predict` is not implemented or registered in Phase 2.
- [x] Runtime and test dependencies are separated with exact pins.
- [x] Recorded test results: `50 passed` in normal, exact-pin isolated, and
  clean-install environments. Historical documentation previously recorded `55 passed`; direct count of the Phase 2 test suite yields 50 tests.

This checklist records technical Phase 2 verification evidence; it does not
replace explicit human approval or authorize Phase 3.

## 13. Troubleshooting

- **`ConfigurationError` for `HOST` or `PORT`:** the environment variable is
  invalid or empty. Clear it with `Remove-Item Env:HOST` / `Remove-Item Env:PORT`
  or set a valid value as defined in [configuration.md](configuration.md).
- **Health request connection refused:** confirm the backend is still running in
  the first PowerShell window and that the URL host and port match the configured
  values. With defaults, use `http://127.0.0.1:5000/api/health`.
- **Port 5000 already in use:** choose another valid port with `$env:PORT`, start
  the backend, and use that port in the health URL. The startup tests verify a
  configured port is passed to Flask; recorded smoke testing verified startup on
  an alternate port.
- **`ModuleNotFoundError` for `flask`:** the interpreter being used does not have
  the runtime dependencies installed. Install `backend\requirements.txt` into
  the `.venv` and run commands from the repository root. The startup import path
  preserves the genuine missing-module error.
- **404 or 405 response:** confirm the request uses `GET /api/health` for the
  health endpoint. Unknown paths return 404 and unsupported methods return 405
  by design.
- **500 response:** this is the generic unexpected-error contract. Check the
  server log for the generic internal-error message; detailed exception content
  is intentionally not exposed in responses or logs.
- **Tests not found or import failure:** run the test command from the repository
  root with the `.venv` Python and ensure `backend\requirements-dev.txt` was
  installed so `pytest` is available.

## 14. Related Phase 2 Documentation

- [Phase 2 — Backend Foundation](docs/backend-foundation-architecture.md)
- [Backend Configuration — Phase 2](configuration.md)
- [Backend Installation and Setup — Phase 2](installation-and-setup.md)
