"""Provider selection tests.

Tests that select_provider:
- Returns MockProvider for provider_id="mock" or AGRISCAN_PROVIDER=mock.
- Returns KerasProvider for provider_id="keras" or AGRISCAN_PROVIDER=keras.
- Raises ValueError for invalid provider_id.
- Defaults to "mock" when no provider_id is given.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_services.main import select_provider
from ai_services.providers.keras_provider import KerasProvider
from ai_services.providers.mock_provider import MockProvider


def test_select_provider_defaults_to_mock():
    provider = select_provider()
    assert isinstance(provider, MockProvider)
    assert provider.provider_id == "mock"


def test_select_provider_mock_explicit():
    provider = select_provider("mock")
    assert isinstance(provider, MockProvider)
    assert provider.provider_id == "mock"


def test_select_provider_keras():
    provider = select_provider("keras")
    assert isinstance(provider, KerasProvider)
    assert provider.provider_id == "keras"


def test_select_provider_invalid():
    with pytest.raises(ValueError, match="Invalid provider_id"):
        select_provider("invalid")


def test_select_provider_from_env_mock(monkeypatch):
    monkeypatch.setenv("AGRISCAN_PROVIDER", "mock")
    provider = select_provider()
    assert isinstance(provider, MockProvider)


def test_select_provider_from_env_keras(monkeypatch):
    monkeypatch.setenv("AGRISCAN_PROVIDER", "keras")
    provider = select_provider()
    assert isinstance(provider, KerasProvider)


def test_select_provider_from_env_invalid(monkeypatch):
    monkeypatch.setenv("AGRISCAN_PROVIDER", "invalid")
    with pytest.raises(ValueError, match="Invalid provider_id"):
        select_provider()
