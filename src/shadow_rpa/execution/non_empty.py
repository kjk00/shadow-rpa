"""Bounded non-empty assessment of given native content snapshots.

Passing describes only the supplied content.  It does not authenticate a
source, grant execution rights, or create a verification witness.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re


_SOURCE = re.compile(r"steps\.[A-Za-z][A-Za-z0-9_-]{0,127}\.rows")
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_SNAPSHOT_KEYS = frozenset(("source_ref", "member_ids", "rows"))
_ROW_KEYS = frozenset(("occurrence_id", "value"))


@dataclass(frozen=True, slots=True)
class NonEmptyDecision:
    """Content-only result, retaining no supplied payload or metadata."""

    passed: bool
    row_count: int | None
    error_code: str | None


def _reject(code: str) -> NonEmptyDecision:
    return NonEmptyDecision(False, None, code)


def _source(value: object) -> bool:
    return (type(value) is str and len(value) <= 139
            and _SOURCE.fullmatch(value) is not None)


def _uuid(value: object) -> bool:
    return (type(value) is str and len(value) == 36
            and _UUID.fullmatch(value) is not None)


def _exact_keys(value: object, keys: frozenset[str]) -> bool:
    if type(value) is not dict or len(value) != len(keys):
        return False
    # Check types before hashing/comparing keys; malformed keys may have hooks.
    if any(type(key) is not str for key in value):
        return False
    return set(value) == keys


def _check_payloads(
    rows: list[dict[str, object]],
    node_budget: int,
    text_budget: int,
    depth_budget: int,
    integer_bit_budget: int,
) -> str | None:
    nodes = 0
    text = 0
    active: set[int] = set()

    for row in rows:
        # An iterator continuation schedules only one child (or key/value
        # pair) at a time. The stack and active set grow with depth, not width.
        stack = [("value", row["value"], 0)]
        while stack:
            event, value, depth = stack.pop()
            if event == "list_next" or event == "dict_next":
                iterator, identity = value
                try:
                    child = next(iterator)
                except StopIteration:
                    active.remove(identity)
                    continue
                stack.append((event, value, depth))
                if event == "dict_next":
                    key, child_value = child
                    stack.append(("value", child_value, depth))
                    stack.append(("key", key, depth))
                else:
                    stack.append(("value", child, depth))
                continue

            kind = type(value)
            if event == "key":
                if kind is not str:
                    return "INVALID_NON_EMPTY_CONTENT"
            elif not (kind is dict or kind is list or kind is str
                      or kind is int or kind is float or kind is bool
                      or value is None):
                # Identity tests also avoid invoking an unknown metaclass's
                # equality/hash through a type-membership operation.
                return "INVALID_NON_EMPTY_CONTENT"
            if kind is float and not math.isfinite(value):
                return "INVALID_NON_EMPTY_CONTENT"

            container = kind is dict or kind is list
            if container and id(value) in active:
                return "INVALID_NON_EMPTY_CONTENT"
            if depth > depth_budget:
                return "CONTENT_DEPTH_EXCEEDED"
            nodes += 1
            if nodes > node_budget:
                return "CONTENT_NODE_BUDGET_EXCEEDED"
            if kind is int and int.bit_length(value) > integer_bit_budget:
                return "CONTENT_INTEGER_BUDGET_EXCEEDED"
            if kind is str:
                length = len(value)
                if length > text_budget - text:
                    return "CONTENT_TEXT_BUDGET_EXCEEDED"
                text += length
            if container:
                # The direct-child lower bound precedes scanning those
                # children, including malformed keys and cyclic descendants.
                minimum = len(value) * (2 if kind is dict else 1)
                if minimum > node_budget - nodes:
                    return "CONTENT_NODE_BUDGET_EXCEEDED"
                identity = id(value)
                active.add(identity)
                if kind is dict:
                    stack.append(("dict_next", (iter(value.items()), identity), depth + 1))
                else:
                    stack.append(("list_next", (iter(value), identity), depth + 1))
    return None


def assess_non_empty(
    snapshot: object,
    *,
    expected_source: object,
    row_budget: object,
    node_budget: object,
    text_budget: object,
    depth_budget: object,
    integer_bit_budget: object,
) -> NonEmptyDecision:
    """Assess a whole native snapshot through ADR-0032's ordered gates."""

    # Phase 1: explicit resource policy, fixed reference, bounded envelope.
    for budget in (row_budget, node_budget, text_budget, depth_budget, integer_bit_budget):
        if type(budget) is not int or budget < 0:
            return _reject("INVALID_NON_EMPTY_INPUT")
    if not _source(expected_source) or not _exact_keys(snapshot, _SNAPSHOT_KEYS):
        return _reject("INVALID_NON_EMPTY_INPUT")
    if not _source(snapshot["source_ref"]):
        return _reject("INVALID_NON_EMPTY_INPUT")
    members = snapshot["member_ids"]
    rows = snapshot["rows"]
    if type(members) is not list or type(rows) is not list:
        return _reject("INVALID_NON_EMPTY_INPUT")
    if len(members) > row_budget or len(rows) > row_budget:
        return _reject("ROW_BUDGET_EXCEEDED")

    # Phase 2: all metadata must be valid before any payload is visited.
    if any(not _uuid(member) for member in members):
        return _reject("INVALID_NON_EMPTY_INPUT")
    for row in rows:
        if not _exact_keys(row, _ROW_KEYS):
            return _reject("INVALID_NON_EMPTY_INPUT")
        if not _uuid(row["occurrence_id"]) or type(row["value"]) is not dict:
            return _reject("INVALID_NON_EMPTY_INPUT")

    # Phase 3: complete, bounded traversal; a first row cannot imply success.
    error = _check_payloads(rows, node_budget, text_budget, depth_budget, integer_bit_budget)
    if error is not None:
        return _reject(error)

    # Phase 4: unique occurrences and exact membership, regardless of order.
    member_set: set[str] = set()
    for member in members:
        if member in member_set:
            return _reject("DUPLICATE_OCCURRENCE")
        member_set.add(member)
    row_set: set[str] = set()
    for row in rows:
        occurrence = row["occurrence_id"]
        if occurrence in row_set:
            return _reject("DUPLICATE_OCCURRENCE")
        row_set.add(occurrence)
    if member_set != row_set:
        return _reject("OCCURRENCE_MISMATCH")

    # Phases 5/6: fixed local reference followed by the content-only predicate.
    if snapshot["source_ref"] != expected_source:
        return _reject("SOURCE_REFERENCE_MISMATCH")
    count = len(rows)
    if count == 0:
        return NonEmptyDecision(False, 0, "EMPTY_ROWS")
    return NonEmptyDecision(True, count, None)
