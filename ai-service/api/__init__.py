"""API package: mounts every blueprint under the shared ``/api`` prefix."""

from __future__ import annotations

from flask import Flask

from api.routes.health_routes import bp as health_bp

API_PREFIX = "/api"


def register_blueprints(app: Flask) -> None:
    app.register_blueprint(health_bp, url_prefix=API_PREFIX)
