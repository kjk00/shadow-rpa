"""Bounded given-content persist count assessment (REQ-DATA-002).

Passing describes the supplied values only. Source authority, completeness of
stored receipts, current trust and execution rights remain caller obligations.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

from .non_empty import assess_non_empty
from .persist_coverage import assess_persist_coverage


_SOURCE = re.compile(r"steps\.[A-Za-z][A-Za-z0-9_-]{0,127}\.rows")
_PERSISTED = re.compile(r"steps\.[A-Za-z][A-Za-z0-9_-]{0,127}\.accepted_count")
_STEP = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,127}")
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_INVALID = "INVALID_PERSIST_COUNT_INPUT"

# Field order is also validation order; it is independent of dict insertion order.
_PERSIST_FIELDS = (
    ("step_id", "step"), ("source_ref", "source"),
    ("origin_id", "uuid"), ("registration_id", "uuid"),
    ("registration_revision", "positive"), ("trust_epoch", "positive"),
    ("member_ids", "members"),
)
_RECEIPT_FIELDS = (
    ("receipt_id", "uuid"), ("step_id", "step"),
    ("origin_id", "uuid"), ("registration_id", "uuid"),
    ("registration_revision", "positive"), ("trust_epoch", "positive"),
    ("member_ids", "members"), ("accepted_count", "count"),
    ("inserted_count", "count"), ("updated_count", "count"),
    ("unchanged_count", "count"),
)
_OUTPUT_FIELDS = (
    ("step_id", "step"), ("receipt_ids", "receipts"),
    ("accepted_count", "count"),
)


@dataclass(frozen=True, slots=True)
class PersistCountDecision:
    """Immutable scalar result retaining no supplied content or metadata."""

    passed: bool
    source_count: int | None
    accepted_count: int | None
    error_code: str | None


def _reject(code: str) -> PersistCountDecision:
    return PersistCountDecision(False, None, None, code)


def _source(value: object) -> bool:
    return (type(value) is str and len(value) <= 139
            and _SOURCE.fullmatch(value) is not None)


def _persisted(value: object) -> bool:
    return (type(value) is str and len(value) <= 149
            and _PERSISTED.fullmatch(value) is not None)


def _uuid(value: object) -> bool:
    return (type(value) is str and len(value) == 36
            and _UUID.fullmatch(value) is not None)


def _step(value: object) -> bool:
    return (type(value) is str and len(value) <= 128
            and _STEP.fullmatch(value) is not None)


def _member_lengths_within(
    persist: dict, receipts: list, budget: int,
) -> bool:
    total = 0
    for rows in ([persist], receipts):
        for row in rows:
            # Width and native dict type have already been checked. Iterating
            # items avoids hashing or comparing any unvalidated key.
            for key, value in row.items():
                if type(key) is str and key == "member_ids" and type(value) is list:
                    total += len(value)
                    if total > budget:
                        return False
                    break
    return True


def _metadata_error(
    row: dict, fields: tuple[tuple[str, str], ...], integer_bit_budget: int,
) -> str | None:
    # Width is checked for every envelope before this phase. Reject unknown
    # key types before set construction or any keyed lookup.
    if any(type(key) is not str for key in row):
        return _INVALID
    if set(row) != {field for field, _ in fields}:
        return _INVALID
    for field, kind in fields:
        value = row[field]
        if kind == "step":
            if not _step(value):
                return _INVALID
        elif kind == "source":
            if not _source(value):
                return _INVALID
        elif kind == "uuid":
            if not _uuid(value):
                return _INVALID
        elif kind == "positive" or kind == "count":
            minimum = 1 if kind == "positive" else 0
            if type(value) is not int or value < minimum:
                return _INVALID
            if int.bit_length(value) > integer_bit_budget:
                return "COUNT_INTEGER_BUDGET_EXCEEDED"
        else:  # The only remaining declared kinds are native UUID lists.
            if type(value) is not list:
                return _INVALID
            if kind == "receipts" and len(value) > 1000:
                return _INVALID
            if any(not _uuid(member) for member in value):
                return _INVALID
    return None


def assess_persist_count(
    source_snapshot: object,
    persist: object,
    receipts: object,
    output: object,
    *,
    expected_source: object,
    expected_persisted: object,
    row_budget: object,
    node_budget: object,
    text_budget: object,
    depth_budget: object,
    integer_bit_budget: object,
    member_budget: object,
) -> PersistCountDecision:
    """Apply ADR-0033's six ordered content-only validation phases."""

    # Phase 1: explicit policy and fixed references, before reading snapshots.
    for budget in (row_budget, node_budget, text_budget, depth_budget,
                   integer_bit_budget, member_budget):
        if type(budget) is not int or budget < 0:
            return _reject(_INVALID)
    if not _source(expected_source) or not _persisted(expected_persisted):
        return _reject(_INVALID)

    # Phase 2: independently recompute the complete source. Only a fully
    # validated empty snapshot may continue as zero.
    source = assess_non_empty(
        source_snapshot, expected_source=expected_source, row_budget=row_budget,
        node_budget=node_budget, text_budget=text_budget, depth_budget=depth_budget,
        integer_bit_budget=integer_bit_budget,
    )
    if not source.passed and source.error_code != "EMPTY_ROWS":
        return _reject(source.error_code)

    # Phase 3a: validate all native envelope widths before iterating any keys.
    if type(persist) is not dict or len(persist) != 7:
        return _reject(_INVALID)
    if type(receipts) is not list or len(receipts) > 1000:
        return _reject(_INVALID)
    if type(output) is not dict or len(output) != 3:
        return _reject(_INVALID)
    for receipt in receipts:
        if type(receipt) is not dict or len(receipt) != 11:
            return _reject(_INVALID)

    # Phase 3b: bounded list-length pre-scan precedes all element validation.
    if not _member_lengths_within(persist, receipts, member_budget):
        return _reject("MEMBER_BUDGET_EXCEEDED")

    # Phase 3c: all raw metadata and integer limits precede relation checks
    # and count arithmetic in the reused coverage layer.
    error = _metadata_error(persist, _PERSIST_FIELDS, integer_bit_budget)
    if error is not None:
        return _reject(error)
    for receipt in receipts:
        error = _metadata_error(receipt, _RECEIPT_FIELDS, integer_bit_budget)
        if error is not None:
            return _reject(error)
    error = _metadata_error(output, _OUTPUT_FIELDS, integer_bit_budget)
    if error is not None:
        return _reject(error)

    # Phase 4: preserve every raw member/count and the original output; only
    # remove the adapter-only source_ref field from the fixed persist.
    adapted = {field: persist[field] for field, _ in _PERSIST_FIELDS
               if field != "source_ref"}
    coverage = assess_persist_coverage(
        [adapted], receipts, [output], member_budget=member_budget,
    )
    if not coverage.eligible:
        return _reject(coverage.error_code)

    # Phase 5: local fixed-step/source binding and exact occurrence identity.
    step_id = expected_persisted[len("steps."):-len(".accepted_count")]
    if persist["step_id"] != step_id:
        return _reject("PERSIST_REFERENCE_MISMATCH")
    if persist["source_ref"] != expected_source:
        return _reject("PERSIST_SOURCE_REFERENCE_MISMATCH")
    if set(source_snapshot["member_ids"]) != set(persist["member_ids"]):
        return _reject("SOURCE_MEMBERSHIP_MISMATCH")

    # Phase 6: count equality follows from the validated occurrence bijection
    # and coverage. No raw output/count is substituted for the recomputation.
    return PersistCountDecision(
        True, source.row_count, coverage.coverage[0].accepted_count, None,
    )
