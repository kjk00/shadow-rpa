"""Bounded canonical business-field content assessment (REQ-DATA-002).

A passing result describes only the supplied values. It does not authenticate
metadata, establish source completeness or grant execution authority.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re

from .non_empty import assess_non_empty


_INVALID_INPUT = "INVALID_REQUIRED_FIELDS_INPUT"
_INVALID_VALUE = "INVALID_REQUIRED_FIELD_VALUE"
_UNAVAILABLE = "FIELD_POLICY_UNAVAILABLE"
_SOURCE = re.compile(r"steps\.[A-Za-z][A-Za-z0-9_-]{0,127}\.rows")
_IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")
_FIELD = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
_MONEY = re.compile(r"(?:0|[1-9][0-9]{0,15})\.[0-9]{4}")
_CURRENCY = re.compile(r"[A-Z]{3}")
_TIME_PREFIX = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
_STANDARD_TIME = re.compile(_TIME_PREFIX + r"(?:\.([0-9]{6}))?Z")
_RAW_TIME = re.compile(_TIME_PREFIX + r"(?:\.([0-9]{1,6}))?(Z|[+-][0-9]{2}:[0-9]{2})")
_ORDER_FIELDS = (
    "external_id", "status", "total_amount", "currency",
    "source_created_at", "source_created_at_raw",
    "source_updated_at", "source_updated_at_raw", "source_timezone",
)
_PRODUCT_FIELDS = (
    "external_id", "title", "price", "currency",
    "source_updated_at", "source_updated_at_raw", "source_timezone",
)
_POLICIES = {
    ("order", "order_canonical_utc_v1"): _ORDER_FIELDS,
    ("product", "product_canonical_utc_v1"): _PRODUCT_FIELDS,
}


@dataclass(frozen=True, slots=True)
class RequiredFieldsDecision:
    """Immutable scalar conclusion retaining no input content or metadata."""

    passed: bool
    row_count: int | None
    error_code: str | None


def _reject(code: str) -> RequiredFieldsDecision:
    return RequiredFieldsDecision(False, None, code)


def _identifier(value: object, pattern: re.Pattern[str], maximum: int) -> bool:
    return (type(value) is str and 1 <= len(value) <= maximum
            and pattern.fullmatch(value) is not None)


def _parse_time(value: object, *, raw: bool) -> tuple[datetime | None, str | None]:
    # Only bounded native ASCII syntax reaches numeric parsing or the pure
    # Gregorian constructor. No timezone lookup or offset conversion occurs.
    if type(value) is not str:
        return None, _INVALID_VALUE
    if raw:
        if not 20 <= len(value) <= 32:
            return None, _INVALID_VALUE
        match = _RAW_TIME.fullmatch(value)
    else:
        if len(value) != 20 and len(value) != 27:
            return None, _INVALID_VALUE
        match = _STANDARD_TIME.fullmatch(value)
    if match is None:
        return None, _INVALID_VALUE
    fraction = match.group(1)
    if not raw and fraction == "000000":
        return None, _INVALID_VALUE
    microsecond = int(fraction.ljust(6, "0")) if fraction is not None else 0
    try:
        parsed = datetime(
            int(value[0:4]), int(value[5:7]), int(value[8:10]),
            int(value[11:13]), int(value[14:16]), int(value[17:19]), microsecond,
        )
    except ValueError:
        return None, _INVALID_VALUE
    if raw:
        zone = match.group(2)
        if zone != "Z":
            if int(zone[1:3]) > 23 or int(zone[4:6]) > 59:
                return None, _INVALID_VALUE
            return None, _UNAVAILABLE
    return parsed, None


def _field_error(field: str, value: object) -> str | None:
    if field == "external_id" or field == "status" or field == "title":
        maximum = 256 if field == "external_id" else 64 if field == "status" else 2048
        return None if type(value) is str and 1 <= len(value) <= maximum else _INVALID_VALUE
    if field == "total_amount" or field == "price":
        valid = (type(value) is str and 6 <= len(value) <= 21
                 and _MONEY.fullmatch(value) is not None)
        return None if valid else _INVALID_VALUE
    if field == "currency":
        valid = (type(value) is str and len(value) == 3
                 and _CURRENCY.fullmatch(value) is not None)
        return None if valid else _INVALID_VALUE
    if field == "source_timezone":
        if type(value) is not str or len(value) == 0:
            return _INVALID_VALUE
        return None if value == "UTC" else _UNAVAILABLE
    # The frozen field lists leave only the two standard/raw time pairs.
    return _parse_time(value, raw=field.endswith("_raw"))[1]


def assess_required_fields(
    snapshot: object,
    *,
    expected_source: object,
    entity: object,
    policy_version: object,
    required_fields: object,
    row_budget: object,
    node_budget: object,
    text_budget: object,
    depth_budget: object,
    integer_bit_budget: object,
) -> RequiredFieldsDecision:
    """Apply ADR-0034's ordered, given-content-only validation phases."""

    # Phase 1 never visits the snapshot or invokes unknown input methods.
    for budget in (row_budget, node_budget, text_budget, depth_budget, integer_bit_budget):
        if type(budget) is not int or budget < 0:
            return _reject(_INVALID_INPUT)
    if not _identifier(expected_source, _SOURCE, 139):
        return _reject(_INVALID_INPUT)
    if not _identifier(entity, _IDENTIFIER, 64):
        return _reject(_INVALID_INPUT)
    if not _identifier(policy_version, _IDENTIFIER, 64):
        return _reject(_INVALID_INPUT)
    if type(required_fields) is not list or not 1 <= len(required_fields) <= 64:
        return _reject(_INVALID_INPUT)
    for field in required_fields:
        if not _identifier(field, _FIELD, 64):
            return _reject(_INVALID_INPUT)
    declared = set(required_fields)
    if len(declared) != len(required_fields):
        return _reject(_INVALID_INPUT)

    # Phase 2 scans every payload, metadata envelope and source relation with
    # the caller's original budgets. Only a validated empty source continues.
    source = assess_non_empty(
        snapshot, expected_source=expected_source, row_budget=row_budget,
        node_budget=node_budget, text_budget=text_budget, depth_budget=depth_budget,
        integer_bit_budget=integer_bit_budget,
    )
    if not source.passed and source.error_code != "EMPTY_ROWS":
        return _reject(source.error_code)

    # Phase 3 checks capability even for zero rows and before missing fields.
    fields = _POLICIES.get((entity, policy_version))
    if fields is None:
        return _reject(_UNAVAILABLE)
    for field in required_fields:
        if field not in fields:
            return _reject(_UNAVAILABLE)
    if any(field not in declared for field in fields):
        return _reject("REQUIRED_FIELD_SET_INCOMPLETE")

    # Phase 4 uses only the native dict/string keys proven by phase 2. Each
    # row's missing keys precede its values; fixed policy order is independent
    # of declarations and insertion order. All rows precede pair comparisons.
    rows = snapshot["rows"]
    for row in rows:
        value = row["value"]
        for field in fields:
            if field not in value:
                return _reject("REQUIRED_FIELD_MISSING")
        for field in fields:
            error = _field_error(field, value[field])
            if error is not None:
                return _reject(error)

    # Phase 5 performs no conversion: supported Z values compare their exact
    # Gregorian components, with raw fractions right-padded to microseconds.
    pairs = ("source_created_at", "source_updated_at") if entity == "order" else ("source_updated_at",)
    for row in rows:
        value = row["value"]
        for field in pairs:
            standard, _ = _parse_time(value[field], raw=False)
            raw, _ = _parse_time(value[field + "_raw"], raw=True)
            if standard != raw:
                return _reject("SOURCE_TIME_VALUE_MISMATCH")

    return RequiredFieldsDecision(True, len(rows), None)
