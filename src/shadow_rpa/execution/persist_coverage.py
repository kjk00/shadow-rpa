"""Pure persist/member occurrence coverage assessment.

The caller supplies a bounded, independently authenticated snapshot.  This
module only checks the relationships represented by that snapshot; it does not
authenticate origins, inspect storage, or perform a persist operation.
"""

from __future__ import annotations

from dataclasses import dataclass
import re


_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_STEP_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,127}")

_PERSIST_FIELDS = (
    "step_id", "origin_id", "registration_id", "registration_revision",
    "trust_epoch", "member_ids",
)
_RECEIPT_FIELDS = (
    "receipt_id", "step_id", "origin_id", "registration_id",
    "registration_revision", "trust_epoch", "member_ids", "accepted_count",
    "inserted_count", "updated_count", "unchanged_count",
)
_OUTPUT_FIELDS = ("step_id", "receipt_ids", "accepted_count")
_PERSIST_KEYS = frozenset(_PERSIST_FIELDS)
_RECEIPT_KEYS = frozenset(_RECEIPT_FIELDS)
_OUTPUT_KEYS = frozenset(_OUTPUT_FIELDS)


@dataclass(frozen=True, slots=True)
class PersistCoverage:
    """Coverage summary for one declared persist step."""

    step_id: str
    receipt_ids: tuple[str, ...]
    input_count: int
    accepted_count: int


@dataclass(frozen=True, slots=True)
class PersistCoverageDecision:
    """Immutable result of the whole coverage assessment."""

    eligible: bool
    coverage: tuple[PersistCoverage, ...]
    error_code: str | None


def _reject(code: str) -> PersistCoverageDecision:
    return PersistCoverageDecision(False, (), code)


def _exact_keys(value: object, expected: frozenset[str]) -> bool:
    """Check a native dict's keys without invoking untrusted key behavior."""

    if type(value) is not dict:
        return False
    # Do this before set/frozenset operations: a non-string key can have
    # arbitrary equality/hash behavior, and the contract rejects it outright.
    if any(type(key) is not str for key in value):
        return False
    return len(value) == len(expected) and set(value) == expected


def _uuid(value: object) -> bool:
    return type(value) is str and _UUID.fullmatch(value) is not None


def _step(value: object) -> bool:
    return type(value) is str and _STEP_ID.fullmatch(value) is not None


def _count(value: object, minimum: int = 0) -> bool:
    return type(value) is int and value >= minimum


def _member_list(value: object) -> bool:
    if type(value) is not list:
        return False
    return all(_uuid(member) for member in value)


def _receipt_ids(value: object) -> bool:
    if type(value) is not list or len(value) > 1000:
        return False
    return all(_uuid(receipt_id) for receipt_id in value)


def _prescan_member_budget(
    persists: list[object], receipts: list[object], budget: int,
) -> bool:
    """Count only safe native member-list lengths, in the required order."""

    total = 0
    for rows in (persists, receipts):
        for row in rows:
            if type(row) is not dict:
                continue
            # Iterating items avoids lookups on malformed/hostile keys. Only
            # an exact builtin str key may identify the pre-scan field.
            for key, value in row.items():
                if type(key) is str and key == "member_ids" and type(value) is list:
                    total += len(value)
                    if total > budget:
                        return False
                    break
    return True


def _valid_persist(row: object) -> bool:
    if not _exact_keys(row, _PERSIST_KEYS):
        return False
    return (
        _step(row["step_id"])
        and _uuid(row["origin_id"])
        and _uuid(row["registration_id"])
        and _count(row["registration_revision"], 1)
        and _count(row["trust_epoch"], 1)
        and _member_list(row["member_ids"])
    )


def _valid_receipt(row: object) -> bool:
    if not _exact_keys(row, _RECEIPT_KEYS):
        return False
    return (
        _uuid(row["receipt_id"])
        and _step(row["step_id"])
        and _uuid(row["origin_id"])
        and _uuid(row["registration_id"])
        and _count(row["registration_revision"], 1)
        and _count(row["trust_epoch"], 1)
        and _member_list(row["member_ids"])
        and _count(row["accepted_count"])
        and _count(row["inserted_count"])
        and _count(row["updated_count"])
        and _count(row["unchanged_count"])
    )


def _valid_output(row: object) -> bool:
    if not _exact_keys(row, _OUTPUT_KEYS):
        return False
    return (
        _step(row["step_id"])
        and _receipt_ids(row["receipt_ids"])
        and _count(row["accepted_count"])
    )


def assess_persist_coverage(
    persists: object,
    receipts: object,
    outputs: object,
    *,
    member_budget: object,
) -> PersistCoverageDecision:
    """Assess exact per-step occurrence coverage in ordered validation phases."""

    # Phase 1a: budget, top-level native containers and list bounds.
    if not _count(member_budget):
        return _reject("INVALID_COVERAGE_INPUT")
    if type(persists) is not list or len(persists) > 100:
        return _reject("INVALID_COVERAGE_INPUT")
    if type(receipts) is not list or len(receipts) > 1000:
        return _reject("INVALID_COVERAGE_INPUT")
    if type(outputs) is not list or len(outputs) > 100:
        return _reject("INVALID_COVERAGE_INPUT")

    # Phase 1b: budget pre-scan must precede all shape and relation checks.
    if not _prescan_member_budget(persists, receipts, member_budget):
        return _reject("MEMBER_BUDGET_EXCEEDED")

    # Phase 1c: complete shape validation, in persist/receipt/output order.
    if any(not _valid_persist(row) for row in persists):
        return _reject("INVALID_COVERAGE_INPUT")
    if any(not _valid_receipt(row) for row in receipts):
        return _reject("INVALID_COVERAGE_INPUT")
    if any(not _valid_output(row) for row in outputs):
        return _reject("INVALID_COVERAGE_INPUT")

    # Phase 2: identity uniqueness. Output receipt IDs are scoped to each
    # output row; cross-step reuse is rejected by the phase-7 set comparison.
    persist_steps: set[str] = set()
    persist_origins: set[str] = set()
    for row in persists:
        if row["step_id"] in persist_steps or row["origin_id"] in persist_origins:
            return _reject("DUPLICATE_IDENTITY")
        persist_steps.add(row["step_id"])
        persist_origins.add(row["origin_id"])

    receipt_ids: set[str] = set()
    for row in receipts:
        if row["receipt_id"] in receipt_ids:
            return _reject("DUPLICATE_IDENTITY")
        receipt_ids.add(row["receipt_id"])

    output_steps: set[str] = set()
    for row in outputs:
        if row["step_id"] in output_steps:
            return _reject("DUPLICATE_IDENTITY")
        output_steps.add(row["step_id"])
        seen_output_receipts: set[str] = set()
        for receipt_id in row["receipt_ids"]:
            if receipt_id in seen_output_receipts:
                return _reject("DUPLICATE_IDENTITY")
            seen_output_receipts.add(receipt_id)

    # Phase 3: one immutable registration snapshot per registration ID.
    registrations: dict[str, tuple[int, int, frozenset[str]]] = {}
    for row in persists:
        registration = row["registration_id"]
        snapshot = (
            row["registration_revision"], row["trust_epoch"],
            frozenset(row["member_ids"]),
        )
        previous = registrations.get(registration)
        if previous is not None:
            if snapshot[0] != previous[0] or snapshot[1] != previous[1] or snapshot[2] != previous[2]:
                return _reject("REGISTRATION_MISMATCH")
        else:
            registrations[registration] = snapshot

    # Phase 4: every receipt is bound to its own declared persist.
    persist_by_step = {row["step_id"]: row for row in persists}
    receipts_by_step: dict[str, list[dict[str, object]]] = {row["step_id"]: [] for row in persists}
    for row in receipts:
        persist = persist_by_step.get(row["step_id"])
        if persist is None:
            return _reject("ORIGIN_BINDING_MISMATCH")
        for field in ("origin_id", "registration_id", "registration_revision", "trust_epoch"):
            if row[field] != persist[field]:
                return _reject("ORIGIN_BINDING_MISMATCH")
        receipts_by_step[row["step_id"]].append(row)

    # Phase 5: receipt cardinality and count decomposition.
    for row in receipts:
        if row["accepted_count"] < 1:
            return _reject("RECEIPT_COUNT_MISMATCH")
        if row["accepted_count"] != len(row["member_ids"]):
            return _reject("RECEIPT_COUNT_MISMATCH")
        if row["accepted_count"] != (
            row["inserted_count"] + row["updated_count"] + row["unchanged_count"]
        ):
            return _reject("RECEIPT_COUNT_MISMATCH")

    # Phase 6: exact occurrence coverage, independently for every persist.
    for persist in persists:
        input_members = persist["member_ids"]
        input_set: set[str] = set()
        for member in input_members:
            if member in input_set:
                return _reject("COVERAGE_MISMATCH")
            input_set.add(member)

        covered: set[str] = set()
        for receipt in receipts_by_step[persist["step_id"]]:
            for member in receipt["member_ids"]:
                if member in covered:
                    return _reject("COVERAGE_MISMATCH")
                covered.add(member)
        if covered != input_set:
            return _reject("COVERAGE_MISMATCH")

    # Phase 7: outputs must describe precisely the declared persist set and
    # each persist's complete receipt partition.
    if output_steps != persist_steps:
        return _reject("OUTPUT_MISMATCH")
    output_by_step = {row["step_id"]: row for row in outputs}
    for persist in persists:
        step_id = persist["step_id"]
        expected_receipts = receipts_by_step[step_id]
        expected_receipt_ids = {row["receipt_id"] for row in expected_receipts}
        output = output_by_step[step_id]
        if set(output["receipt_ids"]) != expected_receipt_ids:
            return _reject("OUTPUT_MISMATCH")
        accepted = sum(row["accepted_count"] for row in expected_receipts)
        if output["accepted_count"] != accepted:
            return _reject("OUTPUT_MISMATCH")

    coverage = tuple(
        PersistCoverage(
            step_id=persist["step_id"],
            receipt_ids=tuple(row["receipt_id"] for row in receipts_by_step[persist["step_id"]]),
            input_count=len(persist["member_ids"]),
            accepted_count=sum(row["accepted_count"] for row in receipts_by_step[persist["step_id"]]),
        )
        for persist in persists
    )
    return PersistCoverageDecision(True, coverage, None)

