"""No-I/O state transition裁决 for jobs and workflow steps.

The caller supplies facts already checked by an outer service.  This module
does not authenticate those facts, inspect a clock or lease, persist a change,
or emit an event.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Any


JOB_STATES = (
    "queued",
    "leased",
    "running",
    "waiting_human",
    "cancel_requested",
    "succeeded",
    "failed",
    "cancelled",
    "uncertain",
)
STEP_STATES = (
    "pending",
    "running",
    "waiting_human",
    "succeeded",
    "failed",
    "cancelled",
    "uncertain",
)


@dataclass(frozen=True, slots=True)
class TransitionResult:
    """Immutable outcome of one proposed state transition."""

    accepted: bool
    state: str | None
    version: int | None
    error_code: str | None = None


_JOB_EDGES: dict[tuple[str, str], tuple[str, ...]] = {
    ("queued", "leased"): ("authorized_agent", "capability_match", "account_available", "next_eligible", "attempt_created"),
    ("queued", "cancelled"): ("cancel_authorized", "no_valid_attempt"),
    ("leased", "running"): ("valid_lease", "attempt_started"),
    ("leased", "queued"): ("attempt_proven_not_started", "no_side_effects", "safe_to_retry", "retry_budget_remaining", "attempt_closed"),
    ("leased", "cancel_requested"): ("cancel_authorized",),
    ("leased", "failed"): ("known_failure",),
    ("leased", "uncertain"): ("unknown_result",),
    ("running", "waiting_human"): ("human_wait_defined",),
    ("running", "queued"): ("no_unresolved_side_effects", "safe_to_retry", "retry_budget_remaining", "attempt_closed"),
    ("running", "cancel_requested"): ("cancel_authorized",),
    ("running", "succeeded"): ("all_required_steps_succeeded", "final_verification_passed"),
    ("running", "failed"): ("known_failure",),
    ("running", "uncertain"): ("unknown_result",),
    ("waiting_human", "running"): ("valid_lease", "human_probe_passed"),
    ("waiting_human", "cancel_requested"): ("cancel_authorized",),
    ("waiting_human", "failed"): ("known_failure",),
    ("waiting_human", "uncertain"): ("unknown_result",),
    ("cancel_requested", "cancelled"): ("safe_stop_confirmed", "result_known"),
    ("cancel_requested", "succeeded"): ("success_evidence_complete",),
    ("cancel_requested", "failed"): ("known_failure",),
    ("cancel_requested", "uncertain"): ("unknown_result",),
    ("uncertain", "succeeded"): ("reconciliation_authorized", "reconciliation_evidence", "success_evidence_complete"),
    ("uncertain", "failed"): ("reconciliation_authorized", "reconciliation_evidence", "known_failure"),
    ("uncertain", "cancelled"): ("reconciliation_authorized", "reconciliation_evidence", "safe_stop_confirmed"),
}
_STEP_EDGES: dict[tuple[str, str], tuple[str, ...]] = {
    ("pending", "running"): ("step_is_current", "sequence_is_next", "step_start_allowed"),
    ("pending", "cancelled"): ("cancel_authorized",),
    ("running", "succeeded"): ("step_success_verified",),
    ("running", "waiting_human"): ("human_wait_defined",),
    ("running", "failed"): ("known_failure",),
    ("running", "uncertain"): ("unknown_result",),
    ("running", "cancelled"): ("safe_stop_confirmed", "result_known"),
    ("waiting_human", "running"): ("human_probe_passed",),
    ("waiting_human", "failed"): ("known_failure",),
    ("waiting_human", "uncertain"): ("unknown_result",),
    ("waiting_human", "cancelled"): ("safe_stop_confirmed", "result_known"),
}


def _rejected(state: str | None, version: int | None, code: str) -> TransitionResult:
    return TransitionResult(False, state, version, code)


def _valid_version(value: Any) -> bool:
    # bool is an int subclass but is not a version.  Exact int also prevents
    # callers from smuggling custom numeric behavior into this pure function.
    return type(value) is int and value >= 0


def _transition(
    current_state: Any,
    target_state: Any,
    current_version: Any,
    expected_version: Any,
    guards: Mapping[str, Any] | Any,
    states: tuple[str, ...],
    edges: Mapping[tuple[str, str], tuple[str, ...]],
) -> TransitionResult:
    safe_state = current_state if type(current_state) is str and current_state in states else None
    safe_version = current_version if _valid_version(current_version) else None

    if safe_state is None:
        return _rejected(None, safe_version, "INVALID_STATE")
    if type(target_state) is not str or target_state not in states:
        return _rejected(safe_state, safe_version, "INVALID_STATE")
    if current_state == target_state:
        return _rejected(safe_state, safe_version, "NOOP_TRANSITION")
    if not _valid_version(current_version) or not _valid_version(expected_version):
        return _rejected(safe_state, safe_version, "INVALID_VERSION")
    if expected_version != current_version:
        return _rejected(safe_state, safe_version, "STALE_VERSION")
    required = edges.get((current_state, target_state))
    if required is None:
        return _rejected(safe_state, safe_version, "INVALID_STATE")
    if not isinstance(guards, Mapping) or any(guards.get(name) is not True for name in required):
        return _rejected(safe_state, safe_version, "TRANSITION_GUARD_FAILED")
    return TransitionResult(True, target_state, current_version + 1, None)


def transition_job(
    current_state: Any,
    target_state: Any,
    current_version: Any,
    expected_version: Any,
    guards: Mapping[str, Any] | Any,
) -> TransitionResult:
    """裁决 one job state edge without persistence or external inspection."""

    return _transition(current_state, target_state, current_version, expected_version, guards, JOB_STATES, _JOB_EDGES)


def transition_step(
    current_state: Any,
    target_state: Any,
    current_version: Any,
    expected_version: Any,
    guards: Mapping[str, Any] | Any,
) -> TransitionResult:
    """裁决 one step state edge without persistence or external inspection."""

    return _transition(current_state, target_state, current_version, expected_version, guards, STEP_STATES, _STEP_EDGES)
