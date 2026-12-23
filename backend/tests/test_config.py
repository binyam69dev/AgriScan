"""Configuration loading and validation tests."""

from __future__ import annotations

import pytest

from app.config import ConfigurationError, load_config, validate_config


def test_load_config_defaults_to_localhost_and_port_5000():
    assert load_config({}) == {"HOST": "127.0.0.1", "PORT": 5000}


@pytest.mark.parametrize("host", ["127.0.0.1", "0.0.0.0", "192.168.1.20", "::1", "localhost"])
def test_load_config_accepts_valid_hosts(host):
    assert load_config({"HOST": host})["HOST"] == host


@pytest.mark.parametrize("host", ["LOCALHOST", "LocalHost", "Localhost", "lOcAlHoSt"])
def test_load_config_accepts_localhost_case_insensitively(host):
    assert load_config({"HOST": host})["HOST"] == host


def test_load_config_trims_surrounding_whitespace():
    assert load_config({"HOST": "  127.0.0.1  ", "PORT": "  5055  "}) == {
        "HOST": "127.0.0.1",
        "PORT": 5055,
    }
    assert load_config({"HOST": "  LocalHost  ", "PORT": "\t5000\n"}) == {
        "HOST": "LocalHost",
        "PORT": 5000,
    }


@pytest.mark.parametrize("port", ["1", "5000", "65535"])
def test_load_config_accepts_valid_ports(port):
    assert load_config({"PORT": port})["PORT"] == int(port)


@pytest.mark.parametrize("host", ["", "   ", "not a host", "999.999.999.999", "http://127.0.0.1"])
def test_load_config_rejects_invalid_host(host):
    with pytest.raises(ConfigurationError, match="HOST"):
        load_config({"HOST": host})


@pytest.mark.parametrize("port", ["", "abc", "0", "65536", "-1", "5000.0", "  "])
def test_load_config_rejects_invalid_port(port):
    with pytest.raises(ConfigurationError, match="PORT"):
        load_config({"PORT": port})


@pytest.mark.parametrize("port", [True, False])
def test_load_config_rejects_boolean_port(port):
    with pytest.raises(ConfigurationError, match="PORT"):
        load_config({"PORT": port})


@pytest.mark.parametrize(
    "port",
    [None, 5000.0, [5000], {"port": 5000}],
    ids=["none", "float", "list", "dict"],
)
def test_load_config_rejects_non_string_non_integer_port(port):
    with pytest.raises(ConfigurationError, match="PORT"):
        load_config({"PORT": port})


def test_validate_config_rejects_invalid_loaded_values():
    with pytest.raises(ConfigurationError):
        validate_config({"HOST": "invalid host", "PORT": 5000})
    with pytest.raises(ConfigurationError):
        validate_config({"HOST": "127.0.0.1", "PORT": 70000})
