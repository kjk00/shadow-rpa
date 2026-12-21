"""Evidence input-identity three-way guard (ADR-0059).

Pure, standard-library-only helper that compares three input-identity maps:
the baseline declaration, the hashes observed before a run, and the hashes
observed after a run. It closes final-integration review N1: existing runners
only asserted ``before == after`` and never checked ``before == baseline``.

This is an engineering/evidence guard, not business behavior. It has no side
effects, performs no file or network I/O, and mutates none of its inputs.
"""
from __future__ import annotations

from typing import Any, Mapping


def verify_input_identity(
    baseline_declared: Mapping[str, Any],
    before: Mapping[str, Any],
    after: Mapping[str, Any],
) -> dict:
    """Compare three input-identity maps and return a structured drift report.

    ``stable`` is true iff the three key sets are identical and, for every
    key, ``baseline_declared[k] == before[k] == after[k]``.

    Drift categories are mutually exclusive per key:
    - ``baseline_drift``: key present in all three but ``before[k] != baseline_declared[k]``.
    - ``window_drift``: key present in all three, ``before[k] == baseline_declared[k]``
      (i.e. not already in ``baseline_drift``) but ``after[k] != before[k]``.
    - ``missing_in_before`` / ``missing_in_after``: key declared in baseline but
      absent from the respective observation.
    - ``extra_in_before`` / ``extra_in_after``: key present in the respective
      observation but not declared in baseline.

    All returned lists are deterministically sorted. Inputs are read only.
    """
    base = dict(baseline_declared)
    pre = dict(before)
    post = dict(after)

    baseline_keys = set(base)
    before_keys = set(pre)
    after_keys = set(post)

    missing_in_before = sorted(baseline_keys - before_keys)
    missing_in_after = sorted(baseline_keys - after_keys)
    extra_in_before = sorted(before_keys - baseline_keys)
    extra_in_after = sorted(after_keys - baseline_keys)

    shared = baseline_keys & before_keys & after_keys
    baseline_drift = sorted(k for k in shared if pre[k] != base[k])
    baseline_drift_set = set(baseline_drift)
    window_drift = sorted(
        k for k in shared
        if k not in baseline_drift_set and post[k] != pre[k]
    )

    stable = (
        not missing_in_before
        and not missing_in_after
        and not extra_in_before
        and not extra_in_after
        and not baseline_drift
        and not window_drift
    )

    return {
        "stable": stable,
        "baseline_drift": baseline_drift,
        "window_drift": window_drift,
        "missing_in_before": missing_in_before,
        "missing_in_after": missing_in_after,
        "extra_in_before": extra_in_before,
        "extra_in_after": extra_in_after,
    }
