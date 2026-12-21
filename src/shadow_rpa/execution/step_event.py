"""Pure decisions for one new step event and externally verified facts.

This module neither authenticates evidence nor commits changes.  Stop and
quarantine fields are intentions for a future authoritative service to consume.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

from .state_machine import STEP_STATES


_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_STEP_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,127}")
_SNAPSHOT_KEYS = frozenset(("step_id", "state", "version"))
_EVENT_KEYS = frozenset(("event_id", "sequence", "payload_sha256", "type", "step_id"))
_EVIDENCE_KEYS = frozenset(("event_id", "sequence", "payload_sha256", "facts"))
_IDENTITY_KEYS = ("event_id", "sequence", "payload_sha256")
_COMMON_FACTS = ("attempt_accepts_step_events", "step_belongs_to_attempt")

# Event identity matters: started and resumed both target running, but have
# different source states and facts.  These rules preserve the existing step
# state machine while adding event binding, current-step and cancellation gates.
_EVENT_RULES = {
    "step.started": ("running", ("pending",), ("step_is_current", "sequence_is_next", "step_start_allowed")),
    "step.succeeded": ("succeeded", ("running",), ("step_is_current", "step_success_verified")),
    "step.waiting_human": ("waiting_human", ("running",), ("step_is_current", "human_wait_defined")),
    "step.resumed": ("running", ("waiting_human",), ("step_is_current", "human_probe_passed")),
    "step.failed": ("failed", ("running", "waiting_human"), ("step_is_current", "known_failure")),
    "step.uncertain": ("uncertain", ("running", "waiting_human"), ("step_is_current", "unknown_result")),
    "step.cancelled": ("cancelled", ("pending", "running", "waiting_human"), ("step_is_current", "safe_stop_confirmed", "result_known")),
}
_CANCEL_BLOCKED_EVENTS = frozenset(("step.started", "step.waiting_human", "step.resumed"))
_STOP_EVENTS = frozenset(("step.failed", "step.cancelled", "step.uncertain"))


@dataclass(frozen=True, slots=True)
class StepEventDecision:
    """An immutable state/version plan, without execution or persistence."""

    accepted: bool
    state: str | None
    version: int | None
    stop_required: bool
    quarantine_required: bool
    error_code: str | None


def _valid_version(value: object) -> bool:
    return type(value) is int and value >= 0


def _safe_snapshot(value: object) -> tuple[str | None, int | None]:
    if type(value) is not dict:
        return None, None
    state = None
    version = None
    # A native dict may contain hostile keys colliding with known-key hashes.
    # Iteration and exact type checks avoid their equality/hash callbacks, even
    # when other fields make the snapshot invalid.
    for key, item in value.items():
        if type(key) is not str:
            continue
        if key == "state" and type(item) is str and item in STEP_STATES:
            state = item
        elif key == "version" and _valid_version(item):
            version = item
    return state, version


def _has_keys(value: object, required: frozenset[str]) -> bool:
    # Only perform lookups/set comparisons after every key is a native string.
    return (
        type(value) is dict
        and all(type(key) is str for key in value)
        and value.keys() == required
    )


def _matches(value: object, pattern: re.Pattern[str]) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


def _valid_snapshot(value: object) -> bool:
    return (
        _has_keys(value, _SNAPSHOT_KEYS)
        and _matches(value["step_id"], _STEP_ID)
        and type(value["state"]) is str
        and value["state"] in STEP_STATES
        and _valid_version(value["version"])
    )


def _valid_identity(value: dict) -> bool:
    return (
        _matches(value["event_id"], _UUID)
        and type(value["sequence"]) is int
        and value["sequence"] > 0
        and _matches(value["payload_sha256"], _SHA256)
    )


def _valid_event(value: object) -> bool:
    return (
        _has_keys(value, _EVENT_KEYS)
        and _valid_identity(value)
        and type(value["type"]) is str
        and value["type"] in _EVENT_RULES
        and _matches(value["step_id"], _STEP_ID)
    )


def _valid_evidence(value: object) -> bool:
    return (
        _has_keys(value, _EVIDENCE_KEYS)
        and _valid_identity(value)
        and type(value["facts"]) is dict
        and all(type(key) is str and type(item) is bool for key, item in value["facts"].items())
    )


def project_step_event(
    current_step: object,
    event: object,
    evidence: object,
    expected_version: object,
    *,
    cancel_requested: object,
) -> StepEventDecision:
    """Assess one new event using the ADR-0011 validation phase order.

    Facts must come from a trusted outer service.  Matching identifiers only
    prevent accidental evidence mixups; this function cannot establish trust,
    detect replay, authenticate leases, or authorize browser actions.
    """

    safe_state, safe_version = _safe_snapshot(current_step)

    def reject(code: str) -> StepEventDecision:
        return StepEventDecision(False, safe_state, safe_version, True, False, code)

    if not _valid_snapshot(current_step):
        return reject("INVALID_STEP_SNAPSHOT")
    if not _valid_event(event):
        return reject("INVALID_STEP_EVENT")
    if type(cancel_requested) is not bool:
        return reject("INVALID_CANCEL_CONTEXT")
    if not _valid_version(expected_version):
        return reject("INVALID_VERSION")
    if expected_version != current_step["version"]:
        return reject("STALE_VERSION")
    if not _valid_evidence(evidence):
        return reject("INVALID_EVENT_EVIDENCE")
    if any(event[key] != evidence[key] for key in _IDENTITY_KEYS):
        return reject("EVENT_EVIDENCE_MISMATCH")
    if event["step_id"] != current_step["step_id"]:
        return reject("EVENT_STEP_MISMATCH")

    event_type = event["type"]
    state = current_step["state"]
    target, sources, required_facts = _EVENT_RULES[event_type]
    if state == target:
        return reject("NOOP_TRANSITION")
    if state not in sources:
        return reject("INVALID_STATE")

    facts = evidence["facts"]
    if any(facts.get(name) is not True for name in _COMMON_FACTS):
        return reject("TRANSITION_GUARD_FAILED")
    pending_cancellation = event_type == "step.cancelled" and state == "pending"
    if (cancel_requested and event_type in _CANCEL_BLOCKED_EVENTS) or (pending_cancellation and not cancel_requested):
        return reject("EVENT_BLOCKED_BY_CANCEL")
    if pending_cancellation:
        required_facts = ("cancel_authorized",)
    if any(facts.get(name) is not True for name in required_facts):
        return reject("TRANSITION_GUARD_FAILED")

    return StepEventDecision(
        True,
        target,
        current_step["version"] + 1,
        cancel_requested or event_type in _STOP_EVENTS,
        event_type == "step.uncertain",
        None,
    )
