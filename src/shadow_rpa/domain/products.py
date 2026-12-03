"""Pure S1.2 product values; no HTTP or persistence behavior."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Mapping, Sequence
from uuid import UUID

from .common import (
    FieldIssue, InvalidInput, RecordScope, _copy_json, _format_utc, _freeze_json,
    _invalid, _normalize_money, _parse_source_time, _precheck_duplicate_ids,
    _record_provenance, _valid_currency, _valid_external_id, _valid_source_timezone,
)


@dataclass(frozen=True)
class CanonicalProduct:
    tenant_id: UUID
    account_id: UUID
    external_id: str
    title: str
    price: Decimal
    currency: str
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
    def product_key(self) -> tuple[UUID, UUID, str]:
        return (self.tenant_id, self.account_id, self.external_id)

    def to_dict(self) -> dict[str, object]:
        return {
            "tenant_id": str(self.tenant_id),
            "account_id": str(self.account_id),
            "external_id": self.external_id,
            "title": self.title,
            "price": format(self.price, ".4f"),
            "currency": self.currency,
            "source_updated_at": _format_utc(self.source_updated_at),
            "source_updated_at_raw": self.source_updated_at_raw,
            "source_timezone": self.source_timezone,
            "provenance": _copy_json(self.provenance),
        }


def normalize_product(
    source: Mapping[str, object], *, scope: RecordScope
) -> CanonicalProduct | InvalidInput:
    required = (
        "external_id", "title", "price", "currency",
        "updated_at_raw", "source_timezone",
    )
    missing = tuple(name for name in required if name not in source)
    if missing:
        return InvalidInput(tuple(FieldIssue(name, "REQUIRED_FIELD_MISSING") for name in missing))

    external_id = source["external_id"]
    if not _valid_external_id(external_id):
        return _invalid("external_id", "INVALID_INPUT")
    title = source["title"]
    if not isinstance(title, str) or not 1 <= len(title) <= 2048:
        return _invalid("title", "INVALID_INPUT")
    price = _normalize_money(source["price"], field="price")
    if isinstance(price, InvalidInput):
        return price
    currency = source["currency"]
    if not _valid_currency(currency):
        return _invalid("currency", "INVALID_INPUT")
    source_updated_at_raw = source["updated_at_raw"]
    updated_at = _parse_source_time(source_updated_at_raw)
    if updated_at is None:
        return _invalid("updated_at_raw", "INVALID_INPUT")
    source_timezone = source["source_timezone"]
    if not _valid_source_timezone(source_timezone):
        return _invalid("source_timezone", "INVALID_INPUT")

    return CanonicalProduct(
        tenant_id=scope.tenant_id,
        account_id=scope.account_id,
        external_id=external_id,
        title=title,
        price=price,
        currency=currency,
        source_updated_at=updated_at,
        source_updated_at_raw=source_updated_at_raw,
        source_timezone=source_timezone,
        provenance=_record_provenance(source, scope),
    )


def precheck_duplicate_product_ids(
    sources: Sequence[Mapping[str, object]],
) -> InvalidInput | None:
    return _precheck_duplicate_ids(sources, missing_id_code="REQUIRED_FIELD_MISSING")
