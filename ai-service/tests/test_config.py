"""Configuration loading, environment overrides and validation."""

from __future__ import annotations

import pytest

from config import ConfigurationError, load_config


def test_defaults_match_the_documented_baseline():
    config = load_config()

    assert config["SERVICE_NAME"] == "agriscan-backend"
    assert config["HOST"] == "0.0.0.0"  # LAN reachable by design
    assert config["PORT"] == 5000
    assert config["DEBUG"] is False
    assert config["PREDICTION_PROVIDER"] == "mock"
    assert config["CONFIDENCE_THRESHOLD"] == 0.80
    assert config["IMAGE_WIDTH"] == 224
    assert config["IMAGE_HEIGHT"] == 224
    assert config["ALLOWED_IMAGE_FORMATS"] == ("JPEG", "PNG")
    assert config["MAX_CONTENT_LENGTH"] == 8 * 1024 * 1024
    assert config["CORS_ORIGINS"] == "*"


def test_environment_variables_override_defaults(monkeypatch, tmp_path):
    monkeypatch.setenv("AGRISCAN_PORT", "5050")
    monkeypatch.setenv("AGRISCAN_DEBUG", "true")
    monkeypatch.setenv("AGRISCAN_MAX_UPLOAD_MB", "2")
    monkeypatch.setenv("AGRISCAN_CORS_ORIGINS", "http://10.2.23.222:5000, http://localhost:3000")
    monkeypatch.setenv("AGRISCAN_LOG_DIR", str(tmp_path / "logs"))

    config = load_config()

    assert config["PORT"] == 5050
    assert config["DEBUG"] is True
    assert config["MAX_CONTENT_LENGTH"] == 2 * 1024 * 1024
    assert config["CORS_ORIGINS"] == [
        "http://10.2.23.222:5000",
        "http://localhost:3000",
    ]
    assert config["LOG_DIR"] == str(tmp_path / "logs")


def test_invalid_provider_is_rejected(monkeypatch):
    monkeypatch.setenv("AGRISCAN_PREDICTION_PROVIDER", "tensorflow-magic")

    with pytest.raises(ConfigurationError, match="PREDICTION_PROVIDER"):
        load_config()


def test_image_dimensions_are_configurable(monkeypatch):
    monkeypatch.setenv("AGRISCAN_IMAGE_WIDTH", "128")
    monkeypatch.setenv("AGRISCAN_IMAGE_HEIGHT", "160")

    config = load_config()

    assert config["IMAGE_WIDTH"] == 128
    assert config["IMAGE_HEIGHT"] == 160


def test_invalid_image_dimension_is_rejected(monkeypatch):
    monkeypatch.setenv("AGRISCAN_IMAGE_WIDTH", "8")

    with pytest.raises(ConfigurationError, match="IMAGE_WIDTH"):
        load_config()


def test_invalid_port_is_rejected(monkeypatch):
    monkeypatch.setenv("AGRISCAN_PORT", "not-a-port")

    with pytest.raises(ConfigurationError, match="AGRISCAN_PORT"):
        load_config()


def test_port_out_of_range_is_rejected(monkeypatch):
    monkeypatch.setenv("AGRISCAN_PORT", "70000")

    with pytest.raises(ConfigurationError, match="PORT"):
        load_config()


def test_invalid_log_level_is_rejected(monkeypatch):
    monkeypatch.setenv("AGRISCAN_LOG_LEVEL", "LOUD")

    with pytest.raises(ConfigurationError, match="LOG_LEVEL"):
        load_config()


def test_confidence_threshold_boundaries_are_enforced(monkeypatch):
    monkeypatch.setenv("AGRISCAN_CONFIDENCE_THRESHOLD", "1.5")

    with pytest.raises(ConfigurationError, match="CONFIDENCE_THRESHOLD"):
        load_config()


def test_overrides_take_precedence_over_environment(monkeypatch):
    monkeypatch.setenv("AGRISCAN_PORT", "5050")

    config = load_config({"PORT": 6000})

    assert config["PORT"] == 6000
