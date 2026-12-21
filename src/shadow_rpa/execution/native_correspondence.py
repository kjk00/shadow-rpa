"""Bounded correspondence of given native snapshots (REQ-DATA-002).

Passing describes only the supplied values, not their authority, completeness
of retrieval, storage encoding, source authenticity or execution permissions.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re

from .non_empty import assess_non_empty


_SOURCE = re.compile(r"steps\.[A-Za-z][A-Za-z0-9_-]{0,127}\.rows")


@dataclass(frozen=True, slots=True)
class NativeCorrespondenceDecision:
    """Immutable scalar result retaining no supplied content or metadata."""

    passed: bool
    row_count: int | None
    error_code: str | None


def _reject(code: str) -> NativeCorrespondenceDecision:
    return NativeCorrespondenceDecision(False, None, code)


def _payloads_correspond(left: dict, right: dict) -> bool:
    # Both trees have already passed complete native-type, finite-float,
    # cycle and budget checks. A continuation retains only one iterator pair
    # per active container; siblings are never expanded together onto the stack.
    stack = [("value", left, right)]
    while stack:
        event, left, right = stack.pop()
        if event == "dict_next" or event == "list_next":
            try:
                left_item = next(left)
            except StopIteration:
                # Container lengths were equal when this iterator pair was
                # created; callers must not mutate either input during a call.
                continue
            right_item = next(right)
            stack.append((event, left, right))
            if event == "dict_next":
                left_key, left_value = left_item
                right_key, right_value = right_item
                if left_key != right_key:
                    return False
                stack.append(("value", left_value, right_value))
            else:
                stack.append(("value", left_item, right_item))
            continue

        kind = type(left)
        if kind is not type(right):
            return False
        if kind is dict:
            if len(left) != len(right):
                return False
            stack.append(("dict_next", iter(left.items()), iter(right.items())))
        elif kind is list:
            if len(left) != len(right):
                return False
            stack.append(("list_next", iter(left), iter(right)))
        else:
            # Equality is used only after exact native scalar type identity.
            # No container equality, type coercion or object-identity shortcut
            # can collapse bool/int, int/float, order or repeated aliases.
            if left != right:
                return False
            if kind is float and left == 0.0:
                if math.copysign(1.0, left) != math.copysign(1.0, right):
                    return False
    return True


def assess_native_correspondence(
    original: object,
    adapted: object,
    *,
    expected_source: object,
    row_budget: object,
    node_budget: object,
    text_budget: object,
    depth_budget: object,
    integer_bit_budget: object,
) -> NativeCorrespondenceDecision:
    """Apply ADR-0036's ordered validation and correspondence gates."""

    # Phase 1 precedes reading either snapshot or invoking any input hooks.
    for budget in (row_budget, node_budget, text_budget, depth_budget, integer_bit_budget):
        if type(budget) is not int or budget < 0:
            return _reject("INVALID_CORRESPONDENCE_INPUT")
    if (type(expected_source) is not str or len(expected_source) > 139
            or _SOURCE.fullmatch(expected_source) is None):
        return _reject("INVALID_CORRESPONDENCE_INPUT")

    # Phases 2/3 each receive the same original explicit budgets, accumulated
    # independently across that side's complete payloads. The first side's
    # entire validation precedes the second side, then any correspondence.
    for snapshot, prefix in ((original, "ORIGINAL_"), (adapted, "ADAPTED_")):
        decision = assess_non_empty(
            snapshot, expected_source=expected_source, row_budget=row_budget,
            node_budget=node_budget, text_budget=text_budget, depth_budget=depth_budget,
            integer_bit_budget=integer_bit_budget,
        )
        if not decision.passed and decision.error_code != "EMPTY_ROWS":
            return _reject(prefix + decision.error_code)

    # Phase 4 preserves the independent member sequence, not just its set.
    original_members = original["member_ids"]
    adapted_members = adapted["member_ids"]
    if len(original_members) != len(adapted_members):
        return _reject("MEMBER_SEQUENCE_MISMATCH")
    for left, right in zip(original_members, adapted_members):
        if left != right:
            return _reject("MEMBER_SEQUENCE_MISMATCH")

    # Phase 5 compares all occurrence positions before any payload. Each
    # validated side is bijective, so phase 4 also establishes equal row counts.
    original_rows = original["rows"]
    adapted_rows = adapted["rows"]
    for left, right in zip(original_rows, adapted_rows):
        if left["occurrence_id"] != right["occurrence_id"]:
            return _reject("ROW_OCCURRENCE_SEQUENCE_MISMATCH")

    # Phase 6 ignores only snapshot/row envelope key insertion order. Every
    # payload key, scalar and nested container remains part of correspondence.
    for left, right in zip(original_rows, adapted_rows):
        if not _payloads_correspond(left["value"], right["value"]):
            return _reject("CONTENT_MISMATCH")

    return NativeCorrespondenceDecision(True, len(original_rows), None)
