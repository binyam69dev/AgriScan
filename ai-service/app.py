"""AgriScan backend entrypoint and Flask application factory.

Run from the ``ai-service`` directory on Windows::

    venv\\Scripts\\python.exe app.py

The server listens on ``0.0.0.0:5000`` by default so the ESP32-CAM and the
Android phone on the same Wi-Fi network can reach it at the laptop's LAN IP.
"""

from __future__ import annotations

import time

from flask import Flask, g, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from api import register_blueprints
from config import ConfigurationError, load_config
from prediction import create_prediction_service
from providers.base_provider import ProviderUnavailableError
from utils.logging_config import configure_logging
from utils.responses import default_error_code, default_error_message, error_response


def create_app(overrides: dict | None = None) -> Flask:
    """Build and configure a Flask application instance."""
    config = load_config(overrides)

    app = Flask(__name__)
    app.config.update(config)
    app.json.sort_keys = False
    app.json.ensure_ascii = False

    configure_logging(app)
    _configure_cors(app)

    # Phase 3: the prediction service exists but no HTTP route exposes it yet.
    # It is shared through extensions so the Phase 4 route does not rebuild it.
    try:
        app.extensions["prediction_service"] = create_prediction_service(app.config)
    except ProviderUnavailableError as exc:
        raise ConfigurationError(str(exc)) from exc

    register_blueprints(app)
    _register_error_handlers(app)
    _register_request_logging(app)

    app.logger.info(
        "AgriScan backend initialised | provider=%s | env=%s | debug=%s | model_dir=%s",
        app.config["PREDICTION_PROVIDER"],
        app.config["ENV"],
        app.config["DEBUG"],
        app.config["MODEL_DIR"],
    )
    return app


def _configure_cors(app: Flask) -> None:
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        status = exc.code or 500
        if status >= 500:
            app.logger.error(
                "HTTP %s on %s %s: %s",
                status,
                request.method,
                request.path,
                exc.description,
            )
        return error_response(
            default_error_code(status), default_error_message(status), status
        )

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception):
        # Log the full traceback; never expose internals to the robot or app.
        app.logger.exception(
            "Unhandled error on %s %s", request.method, request.path
        )
        return error_response(
            "INTERNAL_ERROR", "An unexpected server error occurred.", 500
        )


def _register_request_logging(app: Flask) -> None:
    @app.before_request
    def start_request_timer():
        g.request_started_at = time.perf_counter()

    @app.after_request
    def log_request(response):
        started_at = getattr(g, "request_started_at", None)
        duration_ms = (
            (time.perf_counter() - started_at) * 1000 if started_at else 0.0
        )
        app.logger.info(
            "%s %s -> %s (%.1f ms) client=%s",
            request.method,
            request.full_path.rstrip("?"),
            response.status_code,
            duration_ms,
            request.remote_addr or "-",
        )
        return response


def main() -> None:
    try:
        application = create_app()
    except ConfigurationError as exc:
        raise SystemExit(f"Configuration error: {exc}") from exc

    host = application.config["HOST"]
    port = application.config["PORT"]
    debug = application.config["DEBUG"]

    application.logger.info("Listening on http://%s:%s", host, port)
    if host == "0.0.0.0":
        application.logger.info(
            "LAN access enabled: use the laptop's IPv4 address, not localhost."
        )
    # The reloader is disabled on purpose: it would start two processes and
    # duplicate log output, which complicates robot-side debugging.
    application.run(host=host, port=port, debug=debug, use_reloader=False)


if __name__ == "__main__":
    main()
