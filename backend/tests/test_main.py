"""Startup entry point and command-line launch behavior tests."""

from __future__ import annotations

import os
import runpy
import socket
import subprocess
import sys
from pathlib import Path

import pytest
from flask import Flask

MAIN_PATH = Path(__file__).resolve().parents[1] / "main.py"
REPO_ROOT = Path(__file__).resolve().parents[2]


def _run_main(monkeypatch, environ, *, as_module=False):
    for key in ("HOST", "PORT", "FLASK_DEBUG", "DEBUG"):
        monkeypatch.delenv(key, raising=False)
    for key, value in environ.items():
        monkeypatch.setenv(key, value)

    calls = []

    def fake_run(self, *args, **kwargs):
        calls.append({"app": self, "args": args, "kwargs": kwargs})

    monkeypatch.setattr(Flask, "run", fake_run)

    if as_module:
        monkeypatch.syspath_prepend(str(REPO_ROOT))
        module = runpy.run_module("backend.main", run_name="__main__")
    else:
        module = runpy.run_path(str(MAIN_PATH), run_name="__main__")

    return module["app"], calls


def test_main_defaults_to_localhost_port_5000_and_debug_false(monkeypatch):
    app, calls = _run_main(monkeypatch, {})

    assert app.config["HOST"] == "127.0.0.1"
    assert app.config["PORT"] == 5000
    assert app.config["DEBUG"] is False
    assert len(calls) == 1
    assert calls[0]["args"] == ()
    assert calls[0]["kwargs"] == {
        "host": "127.0.0.1",
        "port": 5000,
        "debug": False,
    }
    assert calls[0]["kwargs"]["host"] not in {"0.0.0.0", "::"}


def test_main_uses_configured_host_and_port_without_enabling_debug(monkeypatch):
    app, calls = _run_main(
        monkeypatch,
        {"HOST": "127.0.0.2", "PORT": "5055", "FLASK_DEBUG": "1"},
    )

    assert app.config["HOST"] == "127.0.0.2"
    assert app.config["PORT"] == 5055
    assert app.config["DEBUG"] is False
    assert calls[0]["kwargs"] == {
        "host": "127.0.0.2",
        "port": 5055,
        "debug": False,
    }


def test_main_supports_module_invocation(monkeypatch):
    app, calls = _run_main(monkeypatch, {}, as_module=True)

    assert app.config["HOST"] == "127.0.0.1"
    assert app.config["PORT"] == 5000
    assert calls[0]["kwargs"] == {
        "host": "127.0.0.1",
        "port": 5000,
        "debug": False,
    }


def test_main_rejects_invalid_port_without_starting(monkeypatch, capsys):
    with pytest.raises(SystemExit) as exc_info:
        _run_main(
            monkeypatch,
            {"PORT": "not-a-port", "SECRET_TOKEN": "super-secret-value"},
        )

    captured = capsys.readouterr()
    assert exc_info.value.code == 1
    assert "ConfigurationError" in captured.err
    assert "PORT" in captured.err
    assert "super-secret-value" not in captured.err
    assert "super-secret-value" not in captured.out
    assert "Traceback" not in captured.err
    assert "Traceback" not in captured.out


def test_main_rejects_invalid_host_without_starting(monkeypatch, capsys):
    with pytest.raises(SystemExit) as exc_info:
        _run_main(monkeypatch, {"HOST": "invalid host"})

    captured = capsys.readouterr()
    assert exc_info.value.code == 1
    assert "ConfigurationError" in captured.err
    assert "HOST" in captured.err
    assert "Traceback" not in captured.err
    assert "Traceback" not in captured.out


def test_main_invalid_port_subprocess_is_traceback_free_and_secret_safe():
    env = os.environ.copy()
    for key in ("HOST", "PORT", "FLASK_DEBUG", "DEBUG"):
        env.pop(key, None)
    env.update(
        {
            "PORT": "not-a-port",
            "SECRET_TOKEN": "subprocess-secret-value",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )

    result = subprocess.run(
        [sys.executable, "-B", "-m", "backend.main"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    combined = result.stdout + result.stderr
    assert result.returncode != 0
    assert "ConfigurationError" in result.stderr
    assert "PORT" in result.stderr
    assert "Traceback" not in combined
    assert "subprocess-secret-value" not in combined


def test_main_invalid_host_subprocess_leaves_no_server_listener():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    env = os.environ.copy()
    for key in ("HOST", "PORT", "FLASK_DEBUG", "DEBUG"):
        env.pop(key, None)
    env.update(
        {
            "HOST": "invalid host",
            "PORT": str(port),
            "SECRET_TOKEN": "subprocess-secret-value",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )

    result = subprocess.run(
        [sys.executable, "-B", "-m", "backend.main"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    combined = result.stdout + result.stderr
    assert result.returncode != 0
    assert "ConfigurationError" in result.stderr
    assert "Traceback" not in combined
    assert "subprocess-secret-value" not in combined

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", port))


def test_main_does_not_mask_genuine_dependency_import_errors():
    script = """
import builtins

real_import = builtins.__import__


def blocked_import(name, globals=None, locals=None, fromlist=(), level=0):
    if name == "flask" or name.startswith("flask."):
        raise ModuleNotFoundError("No module named 'flask'", name="flask")
    return real_import(name, globals, locals, fromlist, level)


builtins.__import__ = blocked_import
try:
    import backend.main
except ModuleNotFoundError as exc:
    assert exc.name == "flask", f"misleading missing module: {exc.name}"
else:
    raise SystemExit("expected ModuleNotFoundError")
print("ok")
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", script],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "ok"
