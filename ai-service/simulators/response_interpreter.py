"""Response interpreter for AgriScan Phase 7 simulators.

Preserves the backend's ``is_uncertain`` value exactly as returned by
the Flask ``/api/predict`` endpoint.  Does NOT independently recalculate
uncertainty — the Phase 3 ``resolve_uncertainty`` behavior is respected
but the simulator simply passes through the value provided by the
prediction provider.

Integrates exclusively through the existing ``PredictionResult`` contract
without modifying any Phase 1–6 code, providers, or endpoints.
"""

from __future__ import annotations

from providers.base_provider import ALLOWED_LABELS, resolve_uncertainty


def interpret_prediction_result(result: dict) -> dict:
    """Interpret a ``/api/predict`` JSON response.

    Validates that the required fields are present and that ``label``
    is one of the allowed labels (`"healthy"` or `"diseased"`).
    The ``is_uncertain`` value is preserved exactly as returned by the
    backend — no independent recalculation is performed.

    Parameters
    ----------
    result:
        JSON response dict from ``POST /api/predict``, expected to
        contain ``{label, confidence, provider, is_uncertain}``.

    Returns
    -------
    Validated and normalized prediction dict.

    Raises
    ------
    ValueError:
        If ``label`` is not in ``ALLOWED_LABELS`` or required fields
        are missing.
    """
    if not isinstance(result, dict):
        raise ValueError("Prediction result must be a JSON object.")

    # Extract and validate required fields
    label = result.get("label")
    confidence = result.get("confidence")
    provider = result.get("provider")
    is_uncertain = result.get("is_uncertain")

    if label is None or confidence is None or provider is None or is_uncertain is None:
        missing = [k for k in ("label", "confidence", "provider", "is_uncertain") if result.get(k) is None]
        raise ValueError(f"Missing required fields: {missing}")

    # Validate label is one of the allowed values
    label_lower = str(label).strip().lower()
    if label_lower not in ALLOWED_LABELS:
        raise ValueError(
            f"Unsupported label: {label!r}. Allowed: {ALLOWED_LABELS}"
        )

    # Validate confidence is a finite number in [0, 1]
    try:
        _confidence = float(confidence)
    except (TypeError, ValueError):
        raise ValueError("Confidence must be a numeric value.")
    if not (_confidence == _confidence and -1e6 < _confidence < 1e6) or not 0.0 <= _confidence <= 1.0:
        raise ValueError("Confidence must be in the range [0.0, 1.0].")

    # Validate provider is a non-empty string
    if not isinstance(provider, str) or not provider:
        raise ValueError("Provider must be a non-empty string.")

    # Validate is_uncertain is a bool — preserve exactly as returned
    if not isinstance(is_uncertain, bool):
        raise ValueError("is_uncertain must be a boolean value.")

    # NOTE: We do NOT recalculate is_uncertain using resolve_uncertainty().
    # The backend's value is preserved as-is.  The Phase 3
    # ``resolve_uncertainty(label, confidence, threshold)`` behavior is
    # respected conceptually, but the simulator passes through the
    # value provided by the prediction provider without modification.

    return {
        "label": label_lower,
        "confidence": _confidence,
        "provider": str(provider),
        "is_uncertain": is_uncertain,  # preserved as returned
    }


# ---------------------------------------------------------------------------
# Module export symbols
# ---------------------------------------------------------------------------

__all__ = [
    "interpret_prediction_result",
]