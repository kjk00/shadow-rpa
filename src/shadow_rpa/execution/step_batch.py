"""Atomic, pure step-event plans over a trusted complete step snapshot.

Evidence provenance, attempt isolation and committing the plan belong to the
authoritative caller.  Stop and quarantine outputs are intentions, not effects.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

from .event_sequence import EventSummary
from .state_machine import STEP_STATES


_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_STEP_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,127}")
_SNAPSHOT_KEYS = frozenset(("steps", "last_sequence", "attempt_started", "stop_required", "quarantine_required"))
_STEP_KEYS = frozenset(("step_id", "state", "version"))
_EVENT_KEYS = frozenset(("event_id", "sequence", "payload_sha256", "type", "step_id"))
_EVIDENCE_KEYS = frozenset(("event_id", "sequence", "payload_sha256", "facts"))
_IDENTITY_KEYS = ("event_id", "sequence", "payload_sha256")
_ACTIVE_STATES = frozenset(("running", "waiting_human"))
_BLOCKED_EVENTS = frozenset(("step.started", "step.waiting_human", "step.resumed"))
_STOP_EVENTS = frozenset(("step.failed", "step.uncertain", "step.cancelled"))
_EVENT_RULES = {
    "step.started": ("running", ("pending",), ("step_start_allowed",)),
    "step.waiting_human": ("waiting_human", ("running",), ("human_wait_defined",)),
    "step.resumed": ("running", ("waiting_human",), ("human_probe_passed",)),
    "step.succeeded": ("succeeded", ("running",), ("step_success_verified",)),
    "step.failed": ("failed", ("running", "waiting_human"), ("known_failure",)),
    "step.uncertain": ("uncertain", ("running", "waiting_human"), ("unknown_result",)),
    "step.cancelled": ("cancelled", ("pending", "running", "waiting_human"), ("safe_stop_confirmed", "result_known")),
}


@dataclass(frozen=True, slots=True)
class StepChange:
    """One event's versioned change, in input event order."""

    step_id: str
    from_state: str
    from_version: int
    state: str
    version: int


@dataclass(frozen=True, slots=True)
class StepBatchDecision:
    """An immutable whole-batch plan without execution or persistence."""

    accepted: bool
    changes: tuple[StepChange, ...]
    last_planned_sequence: int | None
    stop_required: bool
    quarantine_required: bool
    error_code: str | None


def _has_keys(value: object, required: frozenset[str]) -> bool:
    # Validate every key before lookup or set comparison: native dicts may
    # contain hostile keys whose hashes collide with the expected strings.
    return (
        type(value) is dict
        and all(type(key) is str for key in value)
        and value.keys() == required
    )


def _matches(value: object, pattern: re.Pattern[str]) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


def _valid_integer(value: object, minimum: int) -> bool:
    return type(value) is int and value >= minimum


def _valid_layout(states: list[str]) -> bool:
    """Recognize succeeded* followed by one ordered execution/cleanup tail."""
    index = 0
    while index < len(states) and states[index] == "succeeded":
        index += 1
    if index == len(states):
        return True
    if states[index] in _ACTIVE_STATES:
        index += 1
    elif states[index] in ("failed", "uncertain", "cancelled"):
        index += 1
        while index < len(states) and states[index] == "cancelled":
            index += 1
    return all(state == "pending" for state in states[index:])


def _valid_snapshot(value: object) -> bool:
    if not _has_keys(value, _SNAPSHOT_KEYS):
        return False
    if (
        not _valid_integer(value["last_sequence"], 1)
        or type(value["attempt_started"]) is not bool
        or value["attempt_started"] is not True
        or type(value["stop_required"]) is not bool
        or type(value["quarantine_required"]) is not bool
        or (value["quarantine_required"] and not value["stop_required"])
    ):
        return False
    steps = value["steps"]
    if (type(steps) is not list and type(steps) is not tuple) or not 1 <= len(steps) <= 100:
        return False
    seen: set[str] = set()
    states: list[str] = []
    for step in steps:
        if (
            not _has_keys(step, _STEP_KEYS)
            or not _matches(step["step_id"], _STEP_ID)
            or type(step["state"]) is not str
            or step["state"] not in STEP_STATES
            or not _valid_integer(step["version"], 0)
        ):
            return False
        if step["step_id"] in seen:
            return False
        seen.add(step["step_id"])
        state = step["state"]
        if state in ("failed", "uncertain", "cancelled") and not value["stop_required"]:
            return False
        if state == "uncertain" and not value["quarantine_required"]:
            return False
        states.append(state)
    return _valid_layout(states)


def _valid_identity(event_id: object, sequence: object, digest: object) -> bool:
    return (
        _matches(event_id, _UUID)
        and _valid_integer(sequence, 1)
        and _matches(digest, _SHA256)
    )


def _valid_summary(value: object) -> bool:
    if type(value) is not EventSummary:
        return False
    # An exact slots dataclass can still be allocated without initializing its
    # members; this malformed input is a rejection, not an AttributeError.
    try:
        return _valid_identity(value.event_id, value.sequence, value.payload_sha256)
    except AttributeError:
        return False


def _valid_event(value: object) -> bool:
    return (
        _has_keys(value, _EVENT_KEYS)
        and _valid_identity(*(value[key] for key in _IDENTITY_KEYS))
        and type(value["type"]) is str
        and value["type"] in _EVENT_RULES
        and _matches(value["step_id"], _STEP_ID)
    )


def _valid_evidence(value: object) -> bool:
    return (
        _has_keys(value, _EVIDENCE_KEYS)
        and _valid_identity(*(value[key] for key in _IDENTITY_KEYS))
        and type(value["facts"]) is dict
        and all(type(key) is str and type(item) is bool for key, item in value["facts"].items())
    )


def _valid_rows(value: object, validator) -> bool:
    return (
        (type(value) is list or type(value) is tuple)
        and len(value) <= 100
        and all(validator(row) for row in value)
    )


def plan_step_event_batch(
    snapshot: object,
    new_events: object,
    events: object,
    evidences: object,
    *,
    cancel_requested: object,
) -> StepBatchDecision:
    """Plan all new events or reject all changes under ADR-0014.

    Inputs must already be authenticated and bound to one trusted attempt.
    Matching identity triples cannot prove that provenance.  Neither accepted
    plans nor rejected unknown batches apply an authoritative safety barrier.
    """
    if not _valid_snapshot(snapshot):
        return StepBatchDecision(False, (), None, True, False, "INVALID_BATCH_SNAPSHOT")

    last = snapshot["last_sequence"]
    initial_quarantine = snapshot["quarantine_required"]

    def reject(code: str) -> StepBatchDecision:
        return StepBatchDecision(False, (), last, True, initial_quarantine, code)

    if type(cancel_requested) is not bool:
        return reject("INVALID_CANCEL_CONTEXT")
    if (
        type(new_events) is not tuple
        or len(new_events) > 100
        or not all(_valid_summary(row) for row in new_events)
    ):
        return reject("INVALID_NEW_EVENTS")

    seen_ids: set[str] = set()
    seen_sequences: set[int] = set()
    for row in new_events:
        if row.event_id in seen_ids or row.sequence in seen_sequences:
            return reject("IDEMPOTENCY_CONFLICT")
        seen_ids.add(row.event_id)
        seen_sequences.add(row.sequence)
    if any(row.sequence != last + offset for offset, row in enumerate(new_events, start=1)):
        return reject("EVENT_SEQUENCE_GAP")
    if not _valid_rows(events, _valid_event):
        return reject("INVALID_STEP_EVENT")
    if not _valid_rows(evidences, _valid_evidence):
        return reject("INVALID_EVENT_EVIDENCE")
    if not len(new_events) == len(events) == len(evidences):
        return reject("BATCH_BINDING_MISMATCH")
    for summary, event, evidence in zip(new_events, events, evidences):
        if any(event[key] != getattr(summary, key) or evidence[key] != getattr(summary, key) for key in _IDENTITY_KEYS):
            return reject("BATCH_BINDING_MISMATCH")

    # All input validation precedes semantics.  These native, validated copies
    # are private: a later event failure cannot leak any partial changes.
    steps = [dict(step) for step in snapshot["steps"]]
    step_indexes = {step["step_id"]: index for index, step in enumerate(steps)}
    changes: list[StepChange] = []
    stopped = snapshot["stop_required"] or cancel_requested
    quarantined = initial_quarantine
    for event, evidence in zip(events, evidences):
        index = step_indexes.get(event["step_id"])
        if index is None:
            return reject("EVENT_STEP_MISMATCH")
        step = steps[index]
        state = step["state"]
        kind = event["type"]
        target, sources, edge_facts = _EVENT_RULES[kind]
        if state == target:
            return reject("NOOP_TRANSITION")
        if state not in sources:
            return reject("INVALID_STATE")

        active = next((i for i, row in enumerate(steps) if row["state"] in _ACTIVE_STATES), None)
        pending = next((i for i, row in enumerate(steps) if row["state"] == "pending"), None)
        cleanup = kind == "step.cancelled" and state == "pending"
        if kind == "step.started":
            if active is not None or index != pending or any(row["state"] != "succeeded" for row in steps[:index]):
                return reject("EVENT_OUT_OF_ORDER")
        elif cleanup:
            if active is not None or index != pending:
                return reject("EVENT_OUT_OF_ORDER")
        elif index != active:
            return reject("EVENT_OUT_OF_ORDER")
        if (stopped and kind in _BLOCKED_EVENTS) or (cleanup and not stopped):
            return reject("EVENT_BLOCKED_BY_STOP")

        facts = evidence["facts"]
        if cleanup:
            required = ("step_belongs_to_attempt", "cleanup_authorized")
        else:
            authorization = "inflight_result_authorized" if stopped else "attempt_accepts_step_events"
            required = ("step_belongs_to_attempt", authorization) + edge_facts
        if any(facts.get(name) is not True for name in required):
            return reject("TRANSITION_GUARD_FAILED")

        version = step["version"]
        changes.append(StepChange(step["step_id"], state, version, target, version + 1))
        step.update(state=target, version=version + 1)
        stopped = stopped or kind in _STOP_EVENTS
        quarantined = quarantined or kind == "step.uncertain"

    return StepBatchDecision(
        True, tuple(changes), new_events[-1].sequence if new_events else last,
        stopped, quarantined, None,
    )
