"""Pure event-summary replay and append decisions for one trusted attempt.

The caller supplies complete, consistent confirmed history and precomputed
digests.  A decision neither authenticates the caller nor commits any events.
"""

from __future__ import annotations

from dataclasses import dataclass
import re


_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_SUMMARY_KEYS = frozenset(("event_id", "sequence", "payload_sha256"))


@dataclass(frozen=True, slots=True)
class EventSummary:
    """Canonical scalar snapshot included in a successful append plan."""

    event_id: str
    sequence: int
    payload_sha256: str


@dataclass(frozen=True, slots=True)
class EventBatchDecision:
    """An immutable whole-batch decision, without persistence or side effects."""

    accepted: bool
    last_accepted_sequence: int | None
    accepted_event_ids: tuple[str, ...]
    new_events: tuple[EventSummary, ...]
    error_code: str | None


def _reject(last: int | None, code: str) -> EventBatchDecision:
    return EventBatchDecision(False, last, (), (), code)


def _summary(value: object) -> EventSummary | None:
    # Exact builtin types avoid coercion, custom Mapping calls and retention
    # of dynamic or mutable objects in an assessment result.
    if type(value) is not dict:
        return None
    if any(type(key) is not str for key in value) or value.keys() != _SUMMARY_KEYS:
        return None
    event_id = value["event_id"]
    sequence = value["sequence"]
    digest = value["payload_sha256"]
    if type(event_id) is not str or _UUID.fullmatch(event_id) is None:
        return None
    if type(sequence) is not int or sequence < 1:
        return None
    if type(digest) is not str or _SHA256.fullmatch(digest) is None:
        return None
    return EventSummary(event_id, sequence, digest)


def assess_event_batch(
    confirmed_events: object, incoming_events: object,
) -> EventBatchDecision:
    """Compare canonical summaries and return an atomic append plan.

    Rejections are ordered by complete phases: invalid history, invalid batch
    shape, identity/content conflict, then sequence gap.  No input is changed.
    """

    if type(confirmed_events) not in (list, tuple):
        return _reject(None, "INVALID_EVENT_HISTORY")

    history: list[EventSummary] = []
    history_by_id: dict[str, EventSummary] = {}
    for sequence, value in enumerate(confirmed_events, start=1):
        row = _summary(value)
        if row is None or row.sequence != sequence or row.event_id in history_by_id:
            return _reject(None, "INVALID_EVENT_HISTORY")
        history.append(row)
        history_by_id[row.event_id] = row
    last = len(history)

    if type(incoming_events) not in (list, tuple) or not 1 <= len(incoming_events) <= 100:
        return _reject(last, "INVALID_EVENT_BATCH")
    incoming: list[EventSummary] = []
    for value in incoming_events:
        row = _summary(value)
        if row is None:
            return _reject(last, "INVALID_EVENT_BATCH")
        incoming.append(row)

    seen_ids: set[str] = set()
    seen_sequences: set[int] = set()
    for row in incoming:
        if row.event_id in seen_ids or row.sequence in seen_sequences:
            return _reject(last, "IDEMPOTENCY_CONFLICT")
        seen_ids.add(row.event_id)
        seen_sequences.add(row.sequence)
        historical_identity = history_by_id.get(row.event_id)
        if historical_identity is not None and historical_identity != row:
            return _reject(last, "IDEMPOTENCY_CONFLICT")
        if row.sequence <= last and history[row.sequence - 1] != row:
            return _reject(last, "IDEMPOTENCY_CONFLICT")

    if incoming[0].sequence > last + 1:
        return _reject(last, "EVENT_SEQUENCE_GAP")
    if any(right.sequence != left.sequence + 1 for left, right in zip(incoming, incoming[1:])):
        return _reject(last, "EVENT_SEQUENCE_GAP")

    return EventBatchDecision(
        True,
        max(last, incoming[-1].sequence),
        tuple(row.event_id for row in incoming),
        tuple(row for row in incoming if row.sequence > last),
        None,
    )
