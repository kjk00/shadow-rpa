"""Red-baseline (legacy two-way) implementation of the input-identity guard.

This is historical evidence for ADR-0059: it mirrors the pre-existing runner
logic (`input_stable = before == after`) and intentionally does NOT compare
`before` against the baseline declaration. It must fail the G02/G04/G05/G06/G07
behavior tests with AssertionError (not import/signature errors). Kept as
original bytes; not the delivered implementation.
"""
from __future__ import annotations


def verify_input_identity(baseline_declared, before, after):
    """Legacy two-way-only comparison: stable iff before == after."""
    return {
        "stable": before == after,
        "baseline_drift": [],
        "window_drift": [],
        "missing_in_before": [],
        "missing_in_after": [],
        "extra_in_before": [],
        "extra_in_after": [],
    }
