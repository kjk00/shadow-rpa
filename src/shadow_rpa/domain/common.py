"""Shared pure record values and lossless normalization helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import (
    Context, Decimal, DecimalException, Inexact, InvalidOperation,
    ROUND_HALF_EVEN, Rounded, localcontext,
)
from types import MappingProxyType
from typing import Mapping, Sequence
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


_RFC3339_OFFSET_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?"
    r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$"
)


@dataclass(frozen=True)
class RecordScope:
    """Trusted collection context, supplied separately from mapped records."""

    tenant_id: UUID
    account_id: UUID
    platform: str
    shop_external_id: str
    job_id: UUID
    attempt_id: UUID
    batch_id: str
    observed_at: datetime

    def __post_init__(self) -> None:
        if self.observed_at.tzinfo is None or self.observed_at.utcoffset() is None:
            raise ValueError("observed_at must include an explicit UTC offset")
        if self.observed_at.utcoffset() != timezone.utc.utcoffset(self.observed_at):
            raise ValueError("observed_at must be UTC")


@dataclass(frozen=True)
class FieldIssue:
    field: str
    code: str


@dataclass(frozen=True)
class InvalidInput:
    issues: tuple[FieldIssue, ...]


def _invalid(field: str, code: str) -> InvalidInput:
    return InvalidInput((FieldIssue(field=field, code=code),))


def _valid_external_id(value: object) -> bool:
    return isinstance(value, str) and 1 <= len(value) <= 256


def _valid_currency(value: object) -> bool:
    return (
        isinstance(value, str) and len(value) == 3
        and value.isascii() and value.isupper() and value.isalpha()
    )


def _valid_source_timezone(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError):
        return False
    return True


def _normalize_money(value: object, *, field: str) -> Decimal | InvalidInput:
    if not isinstance(value, str):
        return _invalid(field, "INVALID_INPUT")
    # Parsing can set flags too. Isolate the complete amount path with an
    # explicit context rather than copying the caller's precision or traps.
    amount_context = Context(
        prec=20, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999,
        capitals=1, clamp=0, flags=[], traps=[InvalidOperation, Inexact, Rounded],
    )
    with localcontext(amount_context):
        try:
            amount = Decimal(value)
            if not amount.is_finite() or amount < 0:
                return _invalid(field, "INVALID_INPUT")
            decimal_tuple = amount.as_tuple()
            if -decimal_tuple.exponent > 4:
                return _invalid(field, "MONEY_SCALE_EXCEEDED")
            integer_digits = max(len(decimal_tuple.digits) + decimal_tuple.exponent, 0)
            if integer_digits > 16:
                return _invalid(field, "INVALID_INPUT")
            if amount.is_zero():
                amount = amount.copy_abs()
            return amount.quantize(Decimal("0.0000"))
        except (DecimalException, ValueError):
            return _invalid(field, "INVALID_INPUT")


def _format_utc(value: datetime) -> str:
    normalized = value.astimezone(timezone.utc)
    if normalized.microsecond:
        return normalized.isoformat(timespec="microseconds").replace("+00:00", "Z")
    return normalized.isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse_source_time(value: object) -> datetime | None:
    if not isinstance(value, str) or not _RFC3339_OFFSET_RE.fullmatch(value):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def _freeze_json(value: object) -> object:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze_json(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json(item) for item in value)
    return value


def _copy_json(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _copy_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_copy_json(item) for item in value]
    return value


def _record_provenance(source: Mapping[str, object], scope: RecordScope) -> dict[str, object]:
    return {
        "platform": scope.platform,
        "shop_external_id": scope.shop_external_id,
        "job_id": str(scope.job_id),
        "attempt_id": str(scope.attempt_id),
        "observed_at": _format_utc(scope.observed_at),
        "batch_id": scope.batch_id,
        "page": source.get("page"),
    }


def _precheck_duplicate_ids(
    sources: Sequence[Mapping[str, object]], *, missing_id_code: str
) -> InvalidInput | None:
    seen: set[str] = set()
    for source in sources:
        if "external_id" not in source:
            return _invalid("external_id", missing_id_code)
        external_id = source["external_id"]
        if not _valid_external_id(external_id):
            return _invalid("external_id", "INVALID_INPUT")
        if external_id in seen:
            return _invalid("external_id", "DUPLICATE_EXTERNAL_ID")
        seen.add(external_id)
    return None
