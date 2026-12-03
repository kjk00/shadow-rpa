"""Pure S1.1 order values and normalization functions."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Mapping, Sequence
from uuid import UUID

# Keep these shared types available from the original orders import path.
from .common import (
    FieldIssue, InvalidInput, RecordScope, _copy_json, _format_utc, _freeze_json,
    _invalid, _normalize_money, _parse_source_time, _precheck_duplicate_ids,
    _record_provenance, _valid_currency, _valid_external_id, _valid_source_timezone,
)


@dataclass(frozen=True)
class CanonicalOrder:
    tenant_id: UUID
    account_id: UUID
    external_id: str
    status: str
    total_amount: Decimal
    currency: str
    source_created_at: datetime
    source_created_at_raw: str
    source_updated_at: datetime
    source_updated_at_raw: str
    source_timezone: str
    provenance: Mapping[str, object] = field(repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "provenance", _freeze_json(self.provenance))

    @property
    def shop_key(self) -> tuple[UUID, str, str]:
        return (
            self.tenant_id,
            str(self.provenance["platform"]),
            str(self.provenance["shop_external_id"]),
        )

    @property
    def order_key(self) -> tuple[UUID, UUID, str]:
        return (self.tenant_id, self.account_id, self.external_id)

    def to_dict(self) -> dict[str, object]:
        return {
            "tenant_id": str(self.tenant_id),
            "account_id": str(self.account_id),
            "external_id": self.external_id,
            "status": self.status,
            "total_amount": format(self.total_amount, ".4f"),
            "currency": self.currency,
            "source_created_at": _format_utc(self.source_created_at),
            "source_created_at_raw": self.source_created_at_raw,
            "source_updated_at": _format_utc(self.source_updated_at),
            "source_updated_at_raw": self.source_updated_at_raw,
            "source_timezone": self.source_timezone,
            "provenance": _copy_json(self.provenance),
        }


def normalize_order(
    source: Mapping[str, object], *, scope: RecordScope
) -> CanonicalOrder | InvalidInput:
    required = (
        "external_id",
        "status",
        "total_amount",
        "currency",
        "created_at_raw",
        "updated_at_raw",
        "source_timezone",
    )
    missing = tuple(name for name in required if name not in source)
    if missing:
        return InvalidInput(tuple(FieldIssue(name, "REQUIRED_FIELD_MISSING") for name in missing))

    external_id = source["external_id"]
    status = source["status"]
    currency = source["currency"]
    source_created_at_raw = source["created_at_raw"]
    source_updated_at_raw = source["updated_at_raw"]
    source_timezone = source["source_timezone"]
    if not _valid_external_id(external_id):
        return _invalid("external_id", "INVALID_INPUT")
    if not isinstance(status, str) or not 1 <= len(status) <= 64:
        return _invalid("status", "INVALID_INPUT")
    if not _valid_currency(currency):
        return _invalid("currency", "INVALID_INPUT")
    if not isinstance(source_created_at_raw, str):
        return _invalid("created_at_raw", "INVALID_INPUT")
    if not isinstance(source_updated_at_raw, str):
        return _invalid("updated_at_raw", "INVALID_INPUT")
    if not isinstance(source_timezone, str):
        return _invalid("source_timezone", "INVALID_INPUT")

    total_amount = _normalize_money(source["total_amount"], field="total_amount")
    if isinstance(total_amount, InvalidInput):
        return total_amount

    created_at = _parse_source_time(source_created_at_raw)
    if created_at is None:
        return _invalid("created_at_raw", "INVALID_INPUT")
    updated_at = _parse_source_time(source_updated_at_raw)
    if updated_at is None:
        return _invalid("updated_at_raw", "INVALID_INPUT")
    if not _valid_source_timezone(source_timezone):
        return _invalid("source_timezone", "INVALID_INPUT")

    return CanonicalOrder(
        tenant_id=scope.tenant_id,
        account_id=scope.account_id,
        external_id=external_id,
        status=status,
        total_amount=total_amount,
        currency=currency,
        source_created_at=created_at,
        source_created_at_raw=source_created_at_raw,
        source_updated_at=updated_at,
        source_updated_at_raw=source_updated_at_raw,
        source_timezone=source_timezone,
        provenance=_record_provenance(source, scope),
    )


def precheck_duplicate_order_ids(
    sources: Sequence[Mapping[str, object]],
) -> InvalidInput | None:
    return _precheck_duplicate_ids(sources, missing_id_code="INVALID_INPUT")
