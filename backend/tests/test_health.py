"""Health endpoint contract tests."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_health_returns_exact_contract(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() == {"status": "ok"}
    assert response.data == b'{"status":"ok"}'


def test_health_rejects_unsupported_method(client):
    response = client.post("/api/health")
    assert response.status_code == 405
    assert response.is_json
    assert response.get_json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_health_is_independent_of_ai_and_training_dependencies():
    script = """
import builtins
import sys

FORBIDDEN = {
    "tensorflow",
    "keras",
    "ai_services",
    "ai_training",
    "PIL",
    "numpy",
    "sklearn",
    "simulation",
    "models",
}

real_import = builtins.__import__


def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
    root = name.split(".", 1)[0]
    if root in FORBIDDEN:
        raise ModuleNotFoundError(f"blocked import: {name}", name=name)
    return real_import(name, globals, locals, fromlist, level)


builtins.__import__ = guarded_import
from backend.app import create_app

app = create_app(environ={})
response = app.test_client().get("/api/health")

assert response.status_code == 200
assert response.get_json() == {"status": "ok"}
assert [module for module in sys.modules if module.split(".", 1)[0] in FORBIDDEN] == []
assert "/api/predict" not in {rule.rule for rule in app.url_map.iter_rules()}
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
