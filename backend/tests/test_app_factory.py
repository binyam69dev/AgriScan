"""Application factory tests."""

from __future__ import annotations

import pytest
from flask import Flask

from app import create_app
from app.config import ConfigurationError


def test_create_app_builds_flask_application(app):
    assert isinstance(app, Flask)
    assert app.config["HOST"] == "127.0.0.1"
    assert app.config["PORT"] == 5000
    assert app.config["DEBUG"] is False


def test_create_app_uses_default_localhost_configuration():
    app = create_app(environ={})
    assert app.config["HOST"] == "127.0.0.1"
    assert app.config["PORT"] == 5000
    assert app.config["DEBUG"] is False


def test_create_app_loads_environment_configuration():
    app = create_app(environ={"HOST": "127.0.0.2", "PORT": "5050"})
    assert app.config["HOST"] == "127.0.0.2"
    assert app.config["PORT"] == 5050


def test_create_app_rejects_invalid_environment_configuration():
    with pytest.raises(ConfigurationError):
        create_app(environ={"PORT": "not-a-port"})
    with pytest.raises(ConfigurationError):
        create_app(environ={"HOST": "invalid host"})


def test_create_app_rejects_invalid_explicit_configuration():
    with pytest.raises(ConfigurationError):
        create_app({"HOST": "127.0.0.1", "PORT": 0}, environ={})


def test_phase_2_registers_only_health_endpoint(app):
    rules = {rule.rule for rule in app.url_map.iter_rules() if rule.endpoint != "static"}
    assert rules == {"/api/health"}


def test_phase_4_registers_prediction_endpoint(app):
    from backend.app.routes.predict import register_prediction_routes

    register_prediction_routes(app)
    rules = {rule.rule for rule in app.url_map.iter_rules() if rule.endpoint != "static"}
    assert rules == {"/api/health", "/api/predict"}
