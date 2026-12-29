# Backend Configuration — Phase 2

## 1. Purpose and Scope

This document defines the configuration implemented by the Phase 2 Flask backend foundation. Phase 2 supports only the backend foundation settings owned by Phase 2: `HOST` and `PORT`. Configuration is loaded from environment variables by `backend/app/config.py` and validated before the application is used or started.

No AI provider, preprocessing, confidence-threshold, image-upload, prediction, model, dataset, or training configuration is loaded or validated in Phase 2. Those settings belong to their later owning phases.

## 2. Supported Settings

| Setting | Default | Accepted values | Validation behavior | Source |
|---|---|---|---|---|
| `HOST` | `127.0.0.1` | Non-empty string after trimming whitespace; `localhost` in any letter case; or any valid IPv4/IPv6 address accepted by Python `ipaddress.ip_address`, such as `127.0.0.1` or `::1`. | Blank, whitespace-only, non-string, or non-IP/non-`localhost` values raise `ConfigurationError`. Valid values are returned with surrounding whitespace removed. | `backend/app/config.py:10`, `:18-35` |
| `PORT` | `5000` | Non-empty ASCII digit string after trimming whitespace, or an integer (excluding booleans), in range `1` through `65535`. String values are parsed in base 10. | Empty, whitespace-only, non-digit, non-ASCII-digit, decimal, signed, out-of-range, non-integer, or boolean values raise `ConfigurationError`. | `backend/app/config.py:11`, `:38-59` |

### Host behavior and security default

- Missing or unset `HOST` uses `127.0.0.1`.
- `localhost` is accepted case-insensitively.
- Other hostnames are not accepted; the non-`localhost` value must be a valid IPv4 or IPv6 address.
- The default bind address remains `127.0.0.1`. Setting a non-loopback address is explicit opt-in, and LAN or network exposure requires security review before use.
- `0.0.0.0` and `::` are accepted as valid IP addresses by the validator, but they are not defaults and must not be used without explicit review and approval.

### Port behavior

- Missing or unset `PORT` uses `5000`.
- Environment values such as `1`, `5000`, and `65535` are valid strings.
- Values such as `""`, `"   "`, `"abc"`, `"0"`, `"65536"`, `"-1"`, and `"5000.0"` are invalid.
- Programmatic configuration can pass an integer or a numeric string, but `True`/`False` are rejected because booleans are not valid ports.

## 3. How Configuration Is Loaded

`backend/app/config.py` provides:

- `load_config(environ=None)`: Uses `os.environ` when `environ is None`; otherwise uses the supplied mapping. It reads `HOST` and `PORT`, applies defaults when absent, validates both, and returns:

  ```python
  {"HOST": host, "PORT": port}
  ```

- `validate_config(config)`: Validates the `HOST` and `PORT` values already present in application configuration, applying the same defaults if a key is missing.
- `ConfigurationError`: A `ValueError` subclass raised for invalid configuration.

`backend/app/__init__.py::create_app()` integrates configuration in this order:

1. Sets `app.config["DEBUG"] = False`.
2. Loads `HOST` and `PORT` through `load_config(environ)`.
3. Optionally applies an explicit `config` mapping or object passed to the factory.
4. Calls `validate_config(app.config)` before logging setup, route registration, or returning the app.

The normal documented startup path in `backend/main.py` calls `create_app()` without programmatic overrides, so environment variables `HOST` and `PORT` are the supported runtime configuration inputs for developers.

## 4. Debug Behavior

Phase 2 keeps debug mode disabled in the supported runtime path:

- `create_app()` initializes `app.config["DEBUG"] = False` (`backend/app/__init__.py:72`).
- `backend/main.py:20` calls:

  ```python
  app.run(host=app.config["HOST"], port=app.config["PORT"], debug=False)
  ```

- `DEBUG` and `FLASK_DEBUG` are not Phase 2 environment settings read by `load_config()`.
- Startup tests set `FLASK_DEBUG=1` and verify the application configuration remains `DEBUG is False` and `app.run` receives `debug: False`.
- Do not enable Flask debug mode for normal Phase 2 operation.

## 5. Invalid Configuration Behavior

Invalid configuration raises `ConfigurationError` during `load_config()` or `validate_config()`, before `create_app()` completes and before `app.run()` can bind a server. When launched through the documented entry point, `backend/main.py:12-16` catches `ConfigurationError` at the startup boundary, prints a concise safe error message to stderr prefixed with `ConfigurationError:`, and exits with status `1`. No traceback is emitted, and no server starts.

Representative validation messages from the implementation:

```text
ConfigurationError: Invalid PORT value 'not-a-port': must be an integer between 1 and 65535.
ConfigurationError: Invalid HOST value 'invalid host': must be a valid IP address or 'localhost'.
ConfigurationError: HOST must be a non-empty IP address or 'localhost'.
ConfigurationError: PORT must be an integer between 1 and 65535.
```

Validation errors are limited to the relevant setting and do not include unrelated environment variables. Startup tests verify that invalid `PORT` and `HOST` values exit with status `1` without traceback, do not expose unrelated secret environment values, and do not start a server listener.

## 6. Windows PowerShell Examples

Run commands from the repository root `D:\PROJECTS\AgriScan` (or the developer's equivalent clone path). Virtual-environment activation is optional because the commands invoke the virtual environment's Python executable directly.

Set an explicit port and start the backend:

```powershell
$env:PORT = "5055"
.\.venv\Scripts\python.exe -m backend.main
```

Check health on the configured port from a second PowerShell window:

```powershell
Invoke-RestMethod http://127.0.0.1:5055/api/health
```

Expected PowerShell object output:

```text
status
------
ok
```

Set the host explicitly (the default is already `127.0.0.1`):

```powershell
$env:HOST = "127.0.0.1"
```

Clear overrides before returning to defaults:

```powershell
Remove-Item Env:HOST -ErrorAction SilentlyContinue
Remove-Item Env:PORT -ErrorAction SilentlyContinue
```

Invalid port example:

```powershell
$env:PORT = "not-a-port"
.\.venv\Scripts\python.exe -m backend.main
```

This fails before starting the Flask server, prints a concise `ConfigurationError` message for `PORT` to stderr, and exits with status `1` without a traceback.

## 7. Distinction from Future Configuration

The following are explicitly not Phase 2 configuration:

- AI provider selection or provider availability settings.
- Preprocessing dimensions, color/range settings, or normalization settings.
- Confidence thresholds.
- Image upload byte/pixel limits or accepted format settings.
- Real model loading or model checksum settings.
- Dataset, training, evaluation, or simulation settings.

Approved Phase 1 documents define those settings for their owning later phases. Phase 2 code does not read, require, validate, or expose them. Unrelated environment variables present in the process are ignored by Phase 2 configuration loading.

## 8. Source References

- `backend/app/config.py:10-73` — defaults, validators, `load_config()`, and `validate_config()`.
- `backend/app/__init__.py:66-90` — application factory configuration integration.
- `backend/main.py:12-20` — `ConfigurationError` startup boundary, safe stderr reporting, exit status `1`, and explicit `debug=False`.
- `backend/tests/test_config.py` — valid, invalid, and default configuration tests.
- `backend/tests/test_app_factory.py` — factory default/environment/invalid configuration tests.
- `backend/tests/test_main.py` — startup default/override/invalid configuration tests.

## 9. Related Phase 2 Documentation

- [Phase 2 — Backend Foundation](docs/backend-foundation-architecture.md)
- [Backend Installation and Setup — Phase 2](installation-and-setup.md)
- [Running and Testing the Backend — Phase 2](running-and-testing.md)
