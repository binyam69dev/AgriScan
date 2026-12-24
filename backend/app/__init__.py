"""AgriScan Flask backend application factory."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from flask import Flask, jsonify

from .config import load_config, validate_config


class _AgriScanFlask(Flask):
    """Flask application that avoids logging sensitive exception details."""

    def log_exception(self, exc_info: Any) -> None:
        # The centralized 500 handler emits a generic, safe error message.
        return None


def _configure_logging(app: Flask) -> None:
    app.logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    for handler in app.logger.handlers:
        if not getattr(handler, "_agriscan_formatter", False):
            handler.setFormatter(formatter)
            handler._agriscan_formatter = True


def _error_response(status_code: int, code: str, message: str):
    response = jsonify({"error": {"code": code, "message": message}})
    response.status_code = status_code
    return response


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(404)
    def handle_not_found(_error):
        return _error_response(
            404,
            "NOT_FOUND",
            "The requested resource was not found.",
        )

    @app.errorhandler(405)
    def handle_method_not_allowed(_error):
        return _error_response(
            405,
            "METHOD_NOT_ALLOWED",
            "The requested method is not allowed for this resource.",
        )

    @app.errorhandler(500)
    def handle_internal_error(_error):
        app.logger.error("Unhandled application error")
        return _error_response(
            500,
            "INTERNAL_ERROR",
            "An unexpected internal error occurred.",
        )


def create_app(
    config: Mapping[str, Any] | object | None = None,
    environ: Mapping[str, str] | None = None,
) -> Flask:
    """Create and configure the AgriScan Flask backend application."""
    app = _AgriScanFlask(__name__, static_folder=None)
    app.config["DEBUG"] = False
    app.config.from_mapping(load_config(environ))

    if config is not None:
        if isinstance(config, Mapping):
            app.config.from_mapping(config)
        else:
            app.config.from_object(config)

    validate_config(app.config)
    _configure_logging(app)

    from .routes.health import health_bp
    from .routes.predict import predict_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(predict_bp)
    _register_error_handlers(app)

    app.logger.info("AgriScan backend application initialized")
    return app
