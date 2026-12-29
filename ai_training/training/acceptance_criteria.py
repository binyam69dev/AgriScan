"""
Phase 6 Model Acceptance Criteria - Executable Evaluator
Read-only verification: checks metrics against owner-approved thresholds.
Default thresholds are owner-approved M-4 values.
No training is performed - only validation of metric computation.
"""
import json
import math
import numpy as np
from typing import Dict, List, Optional, Tuple
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

class AcceptanceError(Exception):
    """Raised when an acceptance criterion fails."""
    pass


def compute_macro_f1(per_class_f1: dict) -> float:
    """Compute macro F1 as the unweighted mean of per-class F1 scores."""
    if not per_class_f1:
        raise AcceptanceError("No per-class F1 scores provided")
    return sum(per_class_f1.values()) / len(per_class_f1)


def compute_overall_accuracy(total_correct: int, total_samples: int) -> float:
    """Compute overall accuracy."""
    if total_samples == 0:
        raise AcceptanceError("Total samples must be > 0")
    return total_correct / total_samples


def compute_brier_score(probabilities: list, true_labels: list) -> float:
    """Compute Brier score for multiclass classification.
    
    Brier score = (1/N) * sum_i sum_c (p_ic - y_ic)^2
    where p_ic is predicted probability for class c for sample i,
    y_ic is 1 if c is the true class, 0 otherwise.
    
    Validates that:
      - Each probability is in [0, 1]
      - Each probability vector is normalized to sum to 1 before computation
      - Each true label is a valid class index
    """
    if len(probabilities) != len(true_labels):
        raise AcceptanceError("Probabilities and labels must have same length")
    if len(probabilities) == 0:
        raise AcceptanceError("At least one sample required")
    
    n_classes = len(probabilities[0])
    
    # Validate all probability vectors have consistent length
    for i, probs in enumerate(probabilities):
        if len(probs) != n_classes:
            raise AcceptanceError(
                f"Sample {i}: probability vector has {len(probs)} classes, "
                f"expected {n_classes}"
            )
    
    # Validate probability values are in [0, 1]
    for i, probs in enumerate(probabilities):
        for c, p in enumerate(probs):
            if not (0.0 <= p <= 1.0):
                raise AcceptanceError(
                    f"Sample {i}, class {c}: probability {p} not in [0, 1]"
                )
    
    # Normalize each probability vector to sum to 1 before computing Brier score.
    # Non-normalized but valid-range probability vectors are normalized rather than
    # rejected, so that the Brier score reflects calibration quality rather than
    # input formatting.
    normalized_probabilities = []
    for i, probs in enumerate(probabilities):
        prob_sum = sum(probs)
        if prob_sum == 0.0:
            raise AcceptanceError(
                f"Sample {i}: probabilities sum to 0, cannot normalize"
            )
        normalized_probabilities.append([p / prob_sum for p in probs])
    
    # Validate true labels are valid class indices
    for i, label in enumerate(true_labels):
        if not isinstance(label, (int, np.integer)) or label < 0 or label >= n_classes:
            raise AcceptanceError(
                f"Sample {i}: true label {label} is not a valid class index "
                f"(0 to {n_classes - 1})"
            )
    
    total_brier = 0.0
    for probs, true_label in zip(normalized_probabilities, true_labels):
        for c in range(n_classes):
            y_ic = 1.0 if c == true_label else 0.0
            total_brier += (probs[c] - y_ic) ** 2
    return total_brier / len(probabilities)


def check_macro_f1(per_class_f1: dict, threshold: float) -> Tuple[bool, str]:
    """Check if macro F1 meets threshold."""
    macro_f1 = compute_macro_f1(per_class_f1)
    passed = macro_f1 >= threshold
    return passed, f"Macro F1: {macro_f1:.4f} (threshold: {threshold}) - {'PASS' if passed else 'FAIL'}"


def check_per_class_f1(per_class_f1: dict, threshold: float) -> Tuple[bool, List[str]]:
    """Check if all per-class F1 scores meet threshold."""
    failures = []
    for class_name, f1 in per_class_f1.items():
        if f1 < threshold:
            failures.append(f"  {class_name}: F1={f1:.4f} < {threshold}")
    return len(failures) == 0, failures


def check_overall_accuracy(total_correct: int, total_samples: int, threshold: float) -> Tuple[bool, str]:
    """Check if overall accuracy meets threshold."""
    accuracy = compute_overall_accuracy(total_correct, total_samples)
    passed = accuracy >= threshold
    return passed, f"Accuracy: {accuracy:.4f} ({total_correct}/{total_samples}) (threshold: {threshold}) - {'PASS' if passed else 'FAIL'}"


def check_brier_score(probabilities: list, true_labels: list, threshold: float) -> Tuple[bool, str]:
    """Check if Brier score meets threshold (lower is better)."""
    brier = compute_brier_score(probabilities, true_labels)
    passed = brier <= threshold
    return passed, f"Brier score: {brier:.4f} (threshold: {threshold}) - {'PASS' if passed else 'FAIL'}"


def check_class_coverage(per_class_f1: dict, expected_classes: list) -> Tuple[bool, str]:
    """Check that all expected classes have F1 scores reported."""
    missing = [c for c in expected_classes if c not in per_class_f1]
    if missing:
        return False, f"Missing per-class F1 for: {missing}"
    return True, f"All {len(expected_classes)} classes have F1 scores"


def check_artifact_integrity(model_path: Path, expected_sha256: str) -> Tuple[bool, str]:
    """Verify model artifact SHA-256 checksum."""
    import hashlib
    if not model_path.exists():
        return False, f"Model artifact not found: {model_path} - FAIL"
    sha256 = hashlib.sha256()
    with open(model_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            sha256.update(chunk)
    actual = sha256.hexdigest()
    passed = actual == expected_sha256
    return passed, f"Model SHA-256: {actual} (expected: {expected_sha256}) - {'PASS' if passed else 'FAIL'}"
    

def check_input_contract(input_shape: tuple, expected_shape: tuple = (1, 224, 224, 3)) -> Tuple[bool, str]:
    """Verify model input shape contract."""
    passed = input_shape == expected_shape
    return passed, f"Input shape: {input_shape} (expected: {expected_shape}) - {'PASS' if passed else 'FAIL'}"


def evaluate_acceptance(
    per_class_f1: dict,
    total_correct: int,
    total_samples: int,
    probabilities: list,
    true_labels: list,
    expected_classes: list,
    model_path: Path = None,
    expected_sha256: str = None,
    input_shape: tuple = (1, 224, 224, 3),
    targets: dict = None
) -> dict:
    """Run all acceptance criteria checks.
    
    Returns a dict with pass/fail status for each criterion.
    All thresholds are PROPOSED and require owner approval.
    
    Fail-closed behavior: any check that raises an exception is recorded
    as a failure with the error message, rather than crashing the evaluator.
    """
    if targets is None:
        targets = {
            "macro_f1_test": 0.75,
            "per_class_f1_min": 0.70,
            "overall_accuracy_test": 0.78,
            "brier_score_max": 0.20,
        }
    
    results = {}
    
    def _run_check(name, check_fn, *args, **kwargs):
        """Run a single check, catching exceptions as failures."""
        try:
            passed, msg = check_fn(*args, **kwargs)
            return {"passed": passed, "message": msg}
        except AcceptanceError as e:
            return {"passed": False, "message": f"FAIL - {e}"}
        except Exception as e:
            return {"passed": False, "message": f"FAIL - unexpected error: {e}"}


    def _run_check_per_class_f1(per_class_f1, threshold):
        """Run per-class F1 check (returns list of failures), catching exceptions."""
        try:
            passed, failures = check_per_class_f1(per_class_f1, threshold)
            return {"passed": passed, "message": "; ".join(failures) if failures else "All classes pass"}
        except AcceptanceError as e:
            return {"passed": False, "message": f"FAIL - {e}"}
        except Exception as e:
            return {"passed": False, "message": f"FAIL - unexpected error: {e}"}
    
    # Macro F1
    results["macro_f1"] = _run_check(
        "macro_f1", check_macro_f1, per_class_f1,
        targets.get("macro_f1_test", 0.75)
    )
    
    # Per-class F1
    results["per_class_f1"] = _run_check_per_class_f1(
        per_class_f1, targets.get("per_class_f1_min", 0.70)
    )
    
    # Overall accuracy
    results["overall_accuracy"] = _run_check(
        "overall_accuracy", check_overall_accuracy, total_correct, total_samples,
        targets.get("overall_accuracy_test", 0.78)
    )
    
    # Brier score
    results["brier_score"] = _run_check(
        "brier_score", check_brier_score, probabilities, true_labels,
        targets.get("brier_score_max", 0.20)
    )
    
    # Class coverage
    results["class_coverage"] = _run_check(
        "class_coverage", check_class_coverage, per_class_f1, expected_classes
    )
    
    # Artifact integrity
    if model_path is not None and expected_sha256 is not None:
        results["artifact_integrity"] = _run_check(
            "artifact_integrity", check_artifact_integrity, model_path, expected_sha256
        )
    else:
        results["artifact_integrity"] = {"passed": None, "message": "Not evaluated (no model path/hash provided)"}
    
    # Input contract
    results["input_contract"] = _run_check(
        "input_contract", check_input_contract, input_shape
    )
    
    # Overall pass/fail
    all_passed = all(
        r["passed"] is True
        for r in results.values()
        if r["passed"] is not None
    )
    results["overall_passed"] = all_passed
    
    return results


# Example usage with synthetic data (for testing only)
if __name__ == "__main__":
    import numpy as np
    
    # Example: synthetic test results
    per_class_f1 = {
        "Bacterial_spot": 0.85,
        "Early_blight": 0.75,
        "Late_blight": 0.88,
        "Leaf_Mold": 0.72,
        "Septoria_leaf_spot": 0.78,
        "healthy": 0.82,
    }
    
    total_correct = 1150
    total_samples = 1403
    
    # Synthetic probabilities and labels for Brier score
    np.random.seed(42)
    probabilities = []
    true_labels = []
    for i in range(100):
        probs = np.random.dirichlet([1, 1, 1, 1, 1, 1])
        true_label = np.random.randint(0, 6)
        probabilities.append(probs.tolist())
        true_labels.append(true_label)
    
    results = evaluate_acceptance(
        per_class_f1=per_class_f1,
        total_correct=total_correct,
        total_samples=total_samples,
        probabilities=probabilities,
        true_labels=true_labels,
        expected_classes=list(per_class_f1.keys()),
    )
    
    print("Acceptance Criteria Evaluation:")
    print("=" * 60)
    for criterion, result in results.items():
        if criterion == "overall_passed":
            continue
        status = "PASS" if result["passed"] is True else ("FAIL" if result["passed"] is False else "SKIP")
        print(f"  {criterion}: {status} - {result['message']}")
    print(f"\nOverall: {'PASS' if results['overall_passed'] else 'FAIL'}")
    print("\nNOTE: Default thresholds are owner-approved M-4 values.")

    # --- Focused tests: default and partial-target behavior ---
    # Use data that passes M-4 but would fail unapproved D4 thresholds:
    #   macro_f1=0.78 (passes M-4 0.75, fails D4 0.80)
    #   accuracy=0.90 (passes both M-4 0.78 and D4 0.82)
    #   brier=0.045 (passes both M-4 0.20 and D4 0.15)
    per_class_f1_partial = {
        "Bacterial_spot": 0.85,
        "Early_blight": 0.72,
        "Late_blight": 0.88,
        "Leaf_Mold": 0.72,
        "Septoria_leaf_spot": 0.78,
        "healthy": 0.82,
    }
    macro_f1_partial = sum(per_class_f1_partial.values()) / len(per_class_f1_partial)
    total_correct_partial = 1263  # 0.90 * 1403
    total_samples_partial = 1403
    brier_partial = 0.045

    # Well-calibrated probabilities: correct class p=0.85, one wrong class p=0.15
    probs_partial = []
    labels_partial = []
    for i in range(total_samples_partial):
        p = [0.0] * 6
        true_label = i % 6
        wrong_label = (i + 1) % 6
        p[true_label] = 0.85
        p[wrong_label] = 0.15
        probs_partial.append(p)
        labels_partial.append(true_label)

    # Test 1: Default targets (targets=None) must use M-4 values
    results_default = evaluate_acceptance(
        per_class_f1=per_class_f1_partial,
        total_correct=total_correct_partial,
        total_samples=total_samples_partial,
        probabilities=probs_partial,
        true_labels=labels_partial,
        expected_classes=list(per_class_f1_partial.keys()),
    )
    assert results_default["macro_f1"]["passed"] is True, (
        f"Default macro_f1 should pass with M-4 (0.75), got: {results_default['macro_f1']['message']}"
    )
    assert results_default["overall_accuracy"]["passed"] is True, (
        f"Default accuracy should pass with M-4 (0.78), got: {results_default['overall_accuracy']['message']}"
    )
    assert results_default["brier_score"]["passed"] is True, (
        f"Default brier should pass with M-4 (0.20), got: {results_default['brier_score']['message']}"
    )
    assert results_default["per_class_f1"]["passed"] is True, (
        f"Default per_class_f1 should pass with M-4 (0.70), got: {results_default['per_class_f1']['message']}"
    )
    assert results_default["overall_passed"] is True

    # Test 2: Partial target dict must not silently fall back to unapproved D4 values
    # Explicitly set macro_f1_test=0.80 (D4 value) — macro_f1=0.78 should FAIL
    results_partial = evaluate_acceptance(
        per_class_f1=per_class_f1_partial,
        total_correct=total_correct_partial,
        total_samples=total_samples_partial,
        probabilities=probs_partial,
        true_labels=labels_partial,
        expected_classes=list(per_class_f1_partial.keys()),
        targets={"macro_f1_test": 0.80},
    )
    assert results_partial["macro_f1"]["passed"] is False, (
        f"macro_f1=0.78 should FAIL with explicit threshold 0.80, got: {results_partial['macro_f1']['message']}"
    )
    # Non-overridden metrics must fall back to M-4 (not D4)
    assert results_partial["overall_accuracy"]["passed"] is True, (
        f"Accuracy should pass with M-4 fallback (0.78), got: {results_partial['overall_accuracy']['message']}"
    )
    assert results_partial["brier_score"]["passed"] is True, (
        f"Brier should pass with M-4 fallback (0.20), got: {results_partial['brier_score']['message']}"
    )
    assert results_partial["per_class_f1"]["passed"] is True, (
        f"Per-class F1 should pass with M-4 fallback (0.70), got: {results_partial['per_class_f1']['message']}"
    )

    print("\n--- Default and partial-target threshold tests PASSED ---")