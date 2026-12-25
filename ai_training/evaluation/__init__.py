"""Proposal-only evaluation audit tooling for AgriScan Phase 5.

This package does not approve or apply any split or evaluation policy.
It builds deterministic, read-only derived audit artifacts from the accepted
Phase 5 artifacts and the isolated B1 proposal, writing only to isolated
evaluation paths.
"""

from .build_evaluation_audit import (
    DEFAULT_OUTPUT_PATH,
    DEFAULT_POLICY_PATH,
    EXPECTED_SOURCE_HASHES,
    assert_required_companion_metric_sets,
    generate_evaluation_audit,
    validate_audit_artifact,
)

__all__ = [
    "DEFAULT_OUTPUT_PATH",
    "DEFAULT_POLICY_PATH",
    "EXPECTED_SOURCE_HASHES",
    "assert_required_companion_metric_sets",
    "generate_evaluation_audit",
    "validate_audit_artifact",
]
