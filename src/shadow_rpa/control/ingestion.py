"""M1 control-plane order ingestion contract (ADR-0050 r4).

Only the 6 names in ``__all__`` are public. This module validates immutable
ingestion values, recomputes the independent digests and drives an
``OrderIngestionPort``. It imports only the standard library and
``shadow_rpa.domain`` and never touches a database driver.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Protocol, runtime_checkable
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from shadow_rpa.domain.orders import CanonicalOrder

__all__ = [
    "IngestionContext",
    "OrderIngestionRequest",
    "IngestionReceipt",
    "IngestionResult",
    "OrderIngestionPort",
    "ingest_order_batch",
]

_MAX_BATCH_ORDERS = 500
_MAX_PAYLOAD_BYTES = 2 * 1024 * 1024
_IDEMPOTENCY_KEY_RE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_SHA256_RE = re.compile(r"\A[0-9a-f]{64}\Z")
_CURRENCY_RE = re.compile(r"\A[A-Z]{3}\Z")
_REQUIRED_PROVENANCE = frozenset(
    {
        "platform",
        "shop_external_id",
        "job_id",
        "attempt_id",
        "observed_at",
        "batch_id",
        "page",
    }
)
_OPTIONAL_PROVENANCE = frozenset({"fixture_id", "case_id"})
_ALLOWED_PROVENANCE = _REQUIRED_PROVENANCE | _OPTIONAL_PROVENANCE
_COUNT_FIELDS = (
    "inserted_count",
    "updated_count",
    "unchanged_count",
    "accepted_count",
)


def _has_control_chars(value: str) -> bool:
    return any(ord(ch) < 32 or ord(ch) == 127 for ch in value)


def _check_native_str(value: object, name: str) -> None:
    if type(value) is not str:
        raise TypeError(f"{name} must be a native str")


def _check_utc_datetime(value: object, name: str) -> None:
    if type(value) is not datetime:
        raise TypeError(f"{name} must be an exact datetime")
    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise ValueError(f"{name} must be a UTC aware datetime")


def _format_utc(value: datetime) -> str:
    normalized = value.astimezone(timezone.utc)
    if normalized.microsecond:
        return normalized.isoformat(timespec="microseconds").replace("+00:00", "Z")
    return normalized.isoformat(timespec="seconds").replace("+00:00", "Z")


def _encode_json(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


@dataclass(frozen=True, slots=True, kw_only=True)
class IngestionContext:
    tenant_id: UUID
    account_id: UUID
    platform: str
    shop_external_id: str
    job_id: UUID
    attempt_id: UUID
    batch_id: str
    idempotency_key: str
    observed_at: datetime

    def __post_init__(self) -> None:
        for name in ("tenant_id", "account_id", "job_id", "attempt_id"):
            if type(getattr(self, name)) is not UUID:
                raise TypeError(f"{name} must be an exact UUID")
        for name, limit in (
            ("platform", 64),
            ("shop_external_id", 256),
            ("batch_id", 128),
        ):
            value = getattr(self, name)
            _check_native_str(value, name)
            if not 1 <= len(value) <= limit or _has_control_chars(value):
                raise ValueError(f"{name} is invalid")
        _check_native_str(self.idempotency_key, "idempotency_key")
        if _IDEMPOTENCY_KEY_RE.fullmatch(self.idempotency_key) is None:
            raise ValueError("idempotency_key is invalid")
        _check_utc_datetime(self.observed_at, "observed_at")


def _validate_order_fields(order: CanonicalOrder, context: IngestionContext) -> None:
    if type(order.tenant_id) is not UUID:
        raise TypeError("order tenant_id must be an exact UUID")
    if type(order.account_id) is not UUID:
        raise TypeError("order account_id must be an exact UUID")
    if order.tenant_id != context.tenant_id or order.account_id != context.account_id:
        raise ValueError("order tenant_id/account_id does not match context")

    _check_native_str(order.external_id, "external_id")
    if not 1 <= len(order.external_id) <= 256:
        raise ValueError("external_id is invalid")
    _check_native_str(order.status, "status")
    if not 1 <= len(order.status) <= 64:
        raise ValueError("status is invalid")

    amount = order.total_amount
    if type(amount) is not Decimal:
        raise TypeError("total_amount must be an exact Decimal")
    if not amount.is_finite() or amount < 0:
        raise ValueError("total_amount is invalid")
    _sign, digits, exponent = amount.as_tuple()
    if exponent < 0:
        fractional_digits = -exponent
        integer_digits = max(0, len(digits) + exponent)
    else:
        fractional_digits = 0
        integer_digits = len(digits) + exponent
    if fractional_digits > 4 or integer_digits > 16:
        raise ValueError("total_amount precision is invalid")

    _check_native_str(order.currency, "currency")
    if _CURRENCY_RE.fullmatch(order.currency) is None:
        raise ValueError("currency is invalid")
    _check_utc_datetime(order.source_created_at, "source_created_at")
    _check_utc_datetime(order.source_updated_at, "source_updated_at")
    _check_native_str(order.source_created_at_raw, "source_created_at_raw")
    if not 1 <= len(order.source_created_at_raw) <= 128:
        raise ValueError("source_created_at_raw is invalid")
    _check_native_str(order.source_updated_at_raw, "source_updated_at_raw")
    if not 1 <= len(order.source_updated_at_raw) <= 128:
        raise ValueError("source_updated_at_raw is invalid")
    _check_native_str(order.source_timezone, "source_timezone")
    if not 1 <= len(order.source_timezone) <= 64:
        raise ValueError("source_timezone is invalid")
    try:
        ZoneInfo(order.source_timezone)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        raise ValueError("source_timezone is invalid") from None


def _validate_provenance(provenance: object, context: IngestionContext) -> None:
    if not isinstance(provenance, Mapping):
        raise TypeError("provenance must be a mapping")
    keys = set(provenance.keys())
    if not _REQUIRED_PROVENANCE <= keys or not keys <= _ALLOWED_PROVENANCE:
        raise ValueError("provenance keys are invalid")
    expected = {
        "platform": context.platform,
        "shop_external_id": context.shop_external_id,
        "job_id": str(context.job_id),
        "attempt_id": str(context.attempt_id),
        "observed_at": _format_utc(context.observed_at),
        "batch_id": context.batch_id,
    }
    for name, expected_value in expected.items():
        value = provenance[name]
        if type(value) is not str:
            raise TypeError(f"provenance {name} must be a native str")
        if value != expected_value:
            raise ValueError(f"provenance {name} does not match context")
    page = provenance["page"]
    if type(page) is not int:
        raise TypeError("provenance page must be a native int")
    if page < 1:
        raise ValueError("provenance page must be >= 1")
    for name in ("fixture_id", "case_id"):
        if name in provenance:
            value = provenance[name]
            if type(value) is not str:
                raise TypeError(f"provenance {name} must be a native str")
            if not 1 <= len(value) <= 128:
                raise ValueError(f"provenance {name} is invalid")


@dataclass(frozen=True, slots=True, kw_only=True, repr=False)
class OrderIngestionRequest:
    context: IngestionContext
    orders: tuple[CanonicalOrder, ...]
    content_sha256: str
    request_sha256: str

    def __post_init__(self) -> None:
        context = self.context
        if type(context) is not IngestionContext:
            raise TypeError("context must be an exact IngestionContext")
        orders = self.orders
        if type(orders) is not tuple:
            raise TypeError("orders must be an exact tuple")
        for order in orders:
            if type(order) is not CanonicalOrder:
                raise TypeError("orders must contain exact CanonicalOrder values")
        if not 1 <= len(orders) <= _MAX_BATCH_ORDERS:
            raise ValueError("orders length must be in 1..500")
        for order in orders:
            _validate_order_fields(order, context)
        seen: set[str] = set()
        for order in orders:
            if order.external_id in seen:
                raise ValueError("duplicate external_id in batch")
            seen.add(order.external_id)
        for order in orders:
            _validate_provenance(order.provenance, context)

        records = [order.to_dict() for order in orders]
        payload = _encode_json(records)
        if len(payload) > _MAX_PAYLOAD_BYTES:
            raise ValueError("batch payload exceeds 2 MiB")
        content_sha256 = hashlib.sha256(payload).hexdigest()
        request_object = {
            "entity": "order",
            "scope": "order_ingestion",
            "context": {
                "tenant_id": str(context.tenant_id),
                "account_id": str(context.account_id),
                "platform": context.platform,
                "shop_external_id": context.shop_external_id,
                "job_id": str(context.job_id),
                "attempt_id": str(context.attempt_id),
                "batch_id": context.batch_id,
                "observed_at": _format_utc(context.observed_at),
            },
            "content_sha256": content_sha256,
        }
        request_sha256 = hashlib.sha256(_encode_json(request_object)).hexdigest()

        for name in ("content_sha256", "request_sha256"):
            value = getattr(self, name)
            _check_native_str(value, name)
            if _SHA256_RE.fullmatch(value) is None:
                raise ValueError(f"{name} must be 64 lowercase hex characters")
        if self.content_sha256 != content_sha256:
            raise ValueError("content_sha256 does not match orders")
        if self.request_sha256 != request_sha256:
            raise ValueError("request_sha256 does not match request")

    def __repr__(self) -> str:
        return (
            "OrderIngestionRequest("
            f"tenant_id={str(self.context.tenant_id)!r}, "
            f"attempt_id={str(self.context.attempt_id)!r}, "
            f"batch_id={self.context.batch_id!r}, "
            f"order_count={len(self.orders)!r}, "
            f"request_sha256={self.request_sha256!r})"
        )

    __str__ = __repr__


@dataclass(frozen=True, slots=True, kw_only=True, repr=False)
class IngestionReceipt:
    receipt_id: str
    batch_id: str
    entity: str
    inserted_count: int
    updated_count: int
    unchanged_count: int
    accepted_count: int

    def __post_init__(self) -> None:
        for name in ("receipt_id", "batch_id", "entity"):
            _check_native_str(getattr(self, name), name)
        for name in _COUNT_FIELDS:
            if type(getattr(self, name)) is not int:
                raise TypeError(f"{name} must be a native int")
        try:
            parsed = UUID(self.receipt_id)
        except (ValueError, AttributeError, TypeError):
            raise ValueError("receipt_id must be a lowercase hyphenated UUID") from None
        if str(parsed) != self.receipt_id:
            raise ValueError("receipt_id must be a lowercase hyphenated UUID")
        if not 1 <= len(self.batch_id) <= 128:
            raise ValueError("batch_id is invalid")
        if self.entity != "order":
            raise ValueError("entity must be 'order'")
        for name in _COUNT_FIELDS:
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must be >= 0")
        if self.accepted_count != (
            self.inserted_count + self.updated_count + self.unchanged_count
        ):
            raise ValueError("accepted_count must equal inserted + updated + unchanged")
        if not 1 <= self.accepted_count <= _MAX_BATCH_ORDERS:
            raise ValueError("accepted_count must be in 1..500")

    def to_dict(self) -> dict[str, object]:
        return {
            "receipt_id": self.receipt_id,
            "batch_id": self.batch_id,
            "entity": self.entity,
            "inserted_count": self.inserted_count,
            "updated_count": self.updated_count,
            "unchanged_count": self.unchanged_count,
            "accepted_count": self.accepted_count,
        }

    def __repr__(self) -> str:
        return (
            "IngestionReceipt("
            f"receipt_id={self.receipt_id!r}, batch_id={self.batch_id!r}, "
            f"entity={self.entity!r}, inserted_count={self.inserted_count!r}, "
            f"updated_count={self.updated_count!r}, "
            f"unchanged_count={self.unchanged_count!r}, "
            f"accepted_count={self.accepted_count!r})"
        )

    __str__ = __repr__


class _SealedMeta(type):
    def __new__(mcls, name, bases, namespace, **kwargs):
        for base in bases:
            if base.__dict__.get("_sealed_type", False):
                raise TypeError(f"{name} cannot be subclassed")
        return super().__new__(mcls, name, bases, namespace, **kwargs)

    def __call__(cls, *args, **kwargs):
        raise TypeError(f"{cls.__name__} cannot be constructed directly")


class _Sealed(metaclass=_SealedMeta):
    __slots__ = ()

    def __new__(cls, *args, **kwargs):
        raise TypeError(f"{cls.__name__} cannot be constructed directly")

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    def __copy__(self):
        raise TypeError(f"{type(self).__name__} cannot be copied")

    def __deepcopy__(self, memo):
        raise TypeError(f"{type(self).__name__} cannot be copied")

    def __replace__(self, **changes):
        raise TypeError(f"{type(self).__name__} cannot be replaced")

    def __reduce__(self):
        raise TypeError(f"{type(self).__name__} cannot be serialized")

    def __reduce_ex__(self, protocol):
        raise TypeError(f"{type(self).__name__} cannot be serialized")


def _new_sealed(cls, **values):
    instance = object.__new__(cls)
    for name, value in values.items():
        object.__setattr__(instance, name, value)
    return instance


class IngestionResult(_Sealed):
    __slots__ = ("status", "error_code", "receipt", "created_new_receipt")
    _sealed_type = True

    def __repr__(self) -> str:
        return (
            "IngestionResult("
            f"status={self.status!r}, error_code={self.error_code!r}, "
            f"created_new_receipt={self.created_new_receipt!r})"
        )

    __str__ = __repr__

    def to_dict(self) -> dict[str, object]:
        receipt = self.receipt
        return {
            "status": self.status,
            "error_code": self.error_code,
            "created_new_receipt": self.created_new_receipt,
            "receipt": None if receipt is None else receipt.to_dict(),
        }


def _succeeded_result(
    receipt: IngestionReceipt, created_new_receipt: bool
) -> IngestionResult:
    return _new_sealed(
        IngestionResult,
        status="succeeded",
        error_code=None,
        receipt=receipt,
        created_new_receipt=created_new_receipt,
    )


def _failed_result(error_code: str) -> IngestionResult:
    return _new_sealed(
        IngestionResult,
        status="failed",
        error_code=error_code,
        receipt=None,
        created_new_receipt=False,
    )


@runtime_checkable
class OrderIngestionPort(Protocol):
    def ingest(self, request: OrderIngestionRequest) -> IngestionResult:
        ...


def _build_request(
    context: IngestionContext, orders: tuple[CanonicalOrder, ...]
) -> OrderIngestionRequest:
    records = [order.to_dict() for order in orders]
    payload = _encode_json(records)
    content_sha256 = hashlib.sha256(payload).hexdigest()
    request_object = {
        "entity": "order",
        "scope": "order_ingestion",
        "context": {
            "tenant_id": str(context.tenant_id),
            "account_id": str(context.account_id),
            "platform": context.platform,
            "shop_external_id": context.shop_external_id,
            "job_id": str(context.job_id),
            "attempt_id": str(context.attempt_id),
            "batch_id": context.batch_id,
            "observed_at": _format_utc(context.observed_at),
        },
        "content_sha256": content_sha256,
    }
    request_sha256 = hashlib.sha256(_encode_json(request_object)).hexdigest()
    return OrderIngestionRequest(
        context=context,
        orders=orders,
        content_sha256=content_sha256,
        request_sha256=request_sha256,
    )


def ingest_order_batch(*, port, context, orders) -> IngestionResult:
    if not isinstance(port, OrderIngestionPort) or not callable(
        getattr(port, "ingest", None)
    ):
        return _failed_result("INVALID_INGESTION_INPUT")
    if type(context) is not IngestionContext:
        return _failed_result("INVALID_INGESTION_INPUT")
    if type(orders) is not tuple:
        return _failed_result("INVALID_INGESTION_INPUT")
    if len(orders) == 0:
        return _failed_result("INVALID_INGESTION_INPUT")
    if len(orders) > _MAX_BATCH_ORDERS:
        return _failed_result("BATCH_TOO_LARGE")
    for order in orders:
        if type(order) is not CanonicalOrder:
            return _failed_result("INVALID_INGESTION_INPUT")
        try:
            _validate_order_fields(order, context)
        except (TypeError, ValueError):
            return _failed_result("INVALID_INGESTION_INPUT")
    seen: set[str] = set()
    for order in orders:
        if order.external_id in seen:
            return _failed_result("DUPLICATE_EXTERNAL_ID")
        seen.add(order.external_id)
    for order in orders:
        try:
            _validate_provenance(order.provenance, context)
        except (TypeError, ValueError):
            return _failed_result("INVALID_INGESTION_INPUT")
    records = [order.to_dict() for order in orders]
    payload = _encode_json(records)
    if len(payload) > _MAX_PAYLOAD_BYTES:
        return _failed_result("BATCH_TOO_LARGE")
    request = _build_request(context, orders)
    return port.ingest(request)
