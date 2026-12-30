"""Six-class probability mapping type and validation helpers."""

from __future__ import annotations

import math
from typing import Any

from .classes import ALL_CLASSES, DISEASE_CLASSES, HEALTHY_CLASS

PROBABILITY_SUM_TOLERANCE: float = 1e-6


class SixClassProbabilities(dict[str, float]):
    """An ordered dictionary of six class probabilities.

    Keys must be exactly the six canonical class names:
    Bacterial_spot, Early_blight, Late_blight, Leaf_Mold,
    Septoria_leaf_spot, healthy.
    """

    def __init__(self, mapping: dict[str, float]) -> None:
        super().__init__(mapping)


def validate_probabilities(probabilities: Any) -> SixClassProbabilities:
    """Validate provider output probabilities before aggregation.

    Checks:
    - Exactly the six canonical keys are present (no missing, extra, or misspelled).
    - Each value is numeric (int/float, not bool).
    - Each value is finite (not NaN, not ±inf).
    - Each value is within inclusive [0.0, 1.0].
    - The probability distribution sums to approximately 1.0 within
      the approved tolerance (1e-6).

    Raises:
        InvalidProviderOutputError: If any validation check fails.
    """
    from ..errors import InvalidProviderOutputError

    if not isinstance(probabilities, dict):
        raise InvalidProviderOutputError(
            "Invalid provider output: probabilities must be a mapping of class name to probability."
        )

    keys = set(probabilities.keys())
    expected_keys = set(ALL_CLASSES)

    missing = expected_keys - keys
    extra = keys - expected_keys

    if missing:
        missing_sorted = sorted(missing)
        raise InvalidProviderOutputError(
            "Invalid provider output: missing class key(s): "
            + ", ".join(repr(k) for k in missing_sorted)
        )

    if extra:
        extra_sorted = sorted(extra)
        raise InvalidProviderOutputError(
            "Invalid provider output: extra class key(s): "
            + ", ".join(repr(k) for k in extra_sorted)
        )

    validated: dict[str, float] = {}
    for class_name in ALL_CLASSES:
        value = probabilities[class_name]

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InvalidProviderOutputError(
                f"Invalid provider output: probability for '{class_name}' "
                f"must be a numeric value, got {type(value).__name__}."
            )

        if not math.isfinite(value):
            raise InvalidProviderOutputError(
                f"Invalid provider output: probability for '{class_name}' "
                f"must be finite, got {value!r}."
            )

        if value < 0.0 or value > 1.0:
            raise InvalidProviderOutputError(
                f"Invalid provider output: probability for '{class_name}' "
                f"must be in [0.0, 1.0], got {value!r}."
            )

        validated[class_name] = float(value)

    total = sum(validated.values())
    if abs(total - 1.0) > PROBABILITY_SUM_TOLERANCE:
        raise InvalidProviderOutputError(
            "Invalid provider output: probabilities sum to "
            f"{total!r}, expected approximately 1.0 "
            f"(tolerance {PROBABILITY_SUM_TOLERANCE!r})."
        )

    return SixClassProbabilities(validated)


def p_healthy(probabilities: SixClassProbabilities) -> float:
    """Return the healthy-class probability."""
    return probabilities[HEALTHY_CLASS]


def p_diseased(probabilities: SixClassProbabilities) -> float:
    """Return the sum of the five disease-class probabilities."""
    return sum(probabilities[cls] for cls in DISEASE_CLASSES)
