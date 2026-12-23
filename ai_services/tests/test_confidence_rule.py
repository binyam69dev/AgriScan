"""Confidence rule and D2 decision rule tests.

Tests boundary conditions for the approved D2 rule:

- Confidence 0.80 with p_healthy 0.20 -> diseased (threshold inclusive)
- Confidence 0.80 with p_healthy 0.80 -> healthy
- Confidence 0.79 -> unknown
- Confidence 0.50 -> unknown (below 0.80)
- Confidence 0.95 with p_healthy 0.95 -> healthy
- Confidence 0.95 with p_healthy 0.05 -> diseased
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_services.utils.confidence import aggregate_and_decide

CONFIDENCE_THRESHOLD = 0.80
HEALTHY_BOUNDARY = 0.50


def make_probs(healthy: float, diseased_total: float) -> dict:
    """Create a six-class probability mapping with the given healthy and
    total disease probability, distributing disease equally."""
    per_disease = diseased_total / 5.0
    return {
        "Bacterial_spot": per_disease,
        "Early_blight": per_disease,
        "Late_blight": per_disease,
        "Leaf_Mold": per_disease,
        "Septoria_leaf_spot": per_disease,
        "healthy": healthy,
    }


def test_confidence_0_80_healthy_0_20_returns_diseased():
    result = aggregate_and_decide(make_probs(0.20, 0.80), provider_id="mock")
    assert result["confidence"] == 0.80
    assert result["label"] == "diseased"
    assert result["is_uncertain"] is False
    assert result["provider"] == "mock"


def test_confidence_0_80_healthy_0_80_returns_healthy():
    result = aggregate_and_decide(make_probs(0.80, 0.20), provider_id="mock")
    assert result["confidence"] == 0.80
    assert result["label"] == "healthy"
    assert result["is_uncertain"] is False


def test_confidence_0_79_returns_unknown():
    result = aggregate_and_decide(make_probs(0.79, 0.21), provider_id="mock")
    assert result["confidence"] == 0.79
    assert result["label"] == "unknown"
    assert result["is_uncertain"] is True


def test_confidence_0_50_returns_unknown():
    result = aggregate_and_decide(make_probs(0.50, 0.50), provider_id="mock")
    assert result["confidence"] == 0.50
    assert result["label"] == "unknown"
    assert result["is_uncertain"] is True


def test_confidence_0_95_healthy_0_95_returns_healthy():
    result = aggregate_and_decide(make_probs(0.95, 0.05), provider_id="mock")
    assert result["confidence"] == 0.95
    assert result["label"] == "healthy"
    assert result["is_uncertain"] is False


def test_confidence_0_95_healthy_0_05_returns_diseased():
    result = aggregate_and_decide(make_probs(0.05, 0.95), provider_id="mock")
    assert result["confidence"] == 0.95
    assert result["label"] == "diseased"
    assert result["is_uncertain"] is False


def test_result_has_exactly_four_fields():
    result = aggregate_and_decide(make_probs(0.90, 0.10), provider_id="mock")
    assert set(result.keys()) == {"label", "confidence", "provider", "is_uncertain"}


def test_result_fields_types():
    result = aggregate_and_decide(make_probs(0.90, 0.10), provider_id="mock")
    assert isinstance(result["label"], str)
    assert isinstance(result["confidence"], float)
    assert isinstance(result["provider"], str)
    assert isinstance(result["is_uncertain"], bool)


def test_is_uncertain_true_only_for_unknown():
    result_unknown = aggregate_and_decide(make_probs(0.70, 0.30), provider_id="mock")
    assert result_unknown["label"] == "unknown"
    assert result_unknown["is_uncertain"] is True

    result_healthy = aggregate_and_decide(make_probs(0.90, 0.10), provider_id="mock")
    assert result_healthy["label"] == "healthy"
    assert result_healthy["is_uncertain"] is False

    result_diseased = aggregate_and_decide(make_probs(0.10, 0.90), provider_id="mock")
    assert result_diseased["label"] == "diseased"
    assert result_diseased["is_uncertain"] is False


def test_provider_id_in_result():
    result = aggregate_and_decide(make_probs(0.90, 0.10), provider_id="keras")
    assert result["provider"] == "keras"


def test_confidence_is_max_of_p_healthy_and_p_diseased():
    result = aggregate_and_decide(make_probs(0.20, 0.80), provider_id="mock")
    assert result["confidence"] == 0.80
    assert result["label"] == "diseased"
