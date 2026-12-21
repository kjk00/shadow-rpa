"""M1 control-plane order ingestion contract tests (U01-U08).

Black-box tests for the frozen contract in
docs/adr/0050-m1-control-plane-order-ingestion-contract.md r4. They must run
without MySQL or the optional control dependency group. Expectations come from
the fixed fixture and ADR-0050, never from the implementation under test.

Before the target package exists these tests fail with an explicit missing-module
Red; environment/dependency failures are not business Red.
"""
from __future__ import annotations

import ast
import copy
import dataclasses
import json
import pickle
import sys
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from typing import Mapping
from uuid import UUID
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads(
    (ROOT / "docs/test-fixtures/controlled-browser-v1.json").read_text(encoding="utf-8")
)
IDENTITY = FIXTURE["identity"]
BASELINE_ORDERS = FIXTURE["baseline"]["orders"]
BASELINE_EXPECTED = [row["expected"] for row in BASELINE_ORDERS]
REPEAT_RUN = FIXTURE["baseline"]["expected_receipts"]["repeat_run"]
CONTROL_DIR = ROOT / "src/shadow_rpa/control"

CONTENT_SHA256 = "492430528bf779ce8c02027621f89bad043c330805a2fbc02a723c8e26e55806"
REQUEST_SHA256 = "2d5f1feeadcb4fa50aca26f6a9a11fc98e67cac92c724f72ec868277ce010657"
SYNTHETIC_SECRET = "SYN-PRIVATE-VALUE-DO-NOT-ECHO"

try:
    from shadow_rpa.control import ingestion  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - Red phase path
    if exc.name in {"shadow_rpa.control", "shadow_rpa.control.ingestion"}:
        ingestion = None
    else:
        raise

try:
    from shadow_rpa.control import mysql_store  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - Red phase path
    if exc.name in {"shadow_rpa.control", "shadow_rpa.control.mysql_store"}:
        mysql_store = None
    else:
        raise


def parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def format_utc(value: datetime) -> str:
    normalized = value.astimezone(timezone.utc)
    if normalized.microsecond:
        return normalized.isoformat(timespec="microseconds").replace("+00:00", "Z")
    return normalized.isoformat(timespec="seconds").replace("+00:00", "Z")


def make_context(**overrides):
    base = dict(
        tenant_id=UUID(IDENTITY["tenant_id"]),
        account_id=UUID(IDENTITY["account_id"]),
        platform=IDENTITY["platform"],
        shop_external_id=IDENTITY["shop_external_id"],
        job_id=UUID(IDENTITY["job_id"]),
        attempt_id=UUID(IDENTITY["attempt_id"]),
        batch_id=IDENTITY["batch_id"],
        idempotency_key="KEY-0001",
        observed_at=parse_utc(IDENTITY["observed_at"]),
    )
    base.update(overrides)
    return ingestion.IngestionContext(**base)


def make_order(exp: dict, *, provenance=None, **overrides):
    prov = dict(exp["provenance"]) if provenance is None else provenance
    values = dict(
        tenant_id=UUID(exp["tenant_id"]),
        account_id=UUID(exp["account_id"]),
        external_id=exp["external_id"],
        status=exp["status"],
        total_amount=Decimal(exp["total_amount"]),
        currency=exp["currency"],
        source_created_at=parse_utc(exp["source_created_at"]),
        source_created_at_raw=exp["source_created_at_raw"],
        source_updated_at=parse_utc(exp["source_updated_at"]),
        source_updated_at_raw=exp["source_updated_at_raw"],
        source_timezone=exp["source_timezone"],
        provenance=prov,
    )
    values.update(overrides)
    return ingestion_domain_order(**values)


def ingestion_domain_order(**values):
    from shadow_rpa.domain.orders import CanonicalOrder

    return CanonicalOrder(**values)


def baseline_orders():
    return tuple(make_order(exp) for exp in BASELINE_EXPECTED)


def reference_digests(context, orders):
    records = [order.to_dict() for order in orders]
    payload = json.dumps(
        records, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    content = __import__("hashlib").sha256(payload).hexdigest()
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
            "observed_at": format_utc(context.observed_at),
        },
        "content_sha256": content,
    }
    request_payload = json.dumps(
        request_object, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return content, __import__("hashlib").sha256(request_payload).hexdigest(), len(payload)


def make_request(context=None, orders=None):
    context = make_context() if context is None else context
    orders = baseline_orders() if orders is None else tuple(orders)
    content, request, _ = reference_digests(context, orders)
    return ingestion.OrderIngestionRequest(
        context=context, orders=orders, content_sha256=content, request_sha256=request
    )


class _RecordingPort:
    def __init__(self, *, raise_error: Exception | None = None):
        self.requests = []
        self._raise_error = raise_error

    def ingest(self, request):
        self.requests.append(request)
        if self._raise_error is not None:
            raise self._raise_error
        raise AssertionError("recording port must not be used for success results")


class _StrSub(str):
    pass


class _UUIDSub(UUID):
    pass


class _IntSub(int):
    pass


class _OrderSub:
    pass


class ContractUnitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assertIsNotNone(
            ingestion, "target module shadow_rpa.control.ingestion is missing (Red)"
        )
        self.assertIsNotNone(
            mysql_store, "target module shadow_rpa.control.mysql_store is missing (Red)"
        )

    # U01
    def test_u01_public_api_surface(self) -> None:
        init_path = CONTROL_DIR / "__init__.py"
        self.assertTrue(init_path.exists(), "shadow_rpa/control/__init__.py missing")
        self.assertEqual(init_path.read_text(encoding="utf-8").strip(), "")
        import shadow_rpa.control as pkg

        for name in (
            "IngestionContext",
            "OrderIngestionRequest",
            "IngestionReceipt",
            "IngestionResult",
            "OrderIngestionPort",
            "ingest_order_batch",
            "MySqlConnectionConfig",
            "MigrationStatus",
            "MigrationError",
            "apply_migrations",
            "MySqlIngestionStore",
        ):
            self.assertNotIn(name, vars(pkg))
        self.assertEqual(
            list(ingestion.__all__),
            [
                "IngestionContext",
                "OrderIngestionRequest",
                "IngestionReceipt",
                "IngestionResult",
                "OrderIngestionPort",
                "ingest_order_batch",
            ],
        )
        self.assertEqual(
            list(mysql_store.__all__),
            [
                "MySqlConnectionConfig",
                "MigrationStatus",
                "MigrationError",
                "apply_migrations",
                "MySqlIngestionStore",
            ],
        )
        port = ingestion.OrderIngestionPort
        self.assertTrue(getattr(port, "_is_runtime_protocol", False))
        self.assertEqual(
            [name for name in dir(port) if not name.startswith("_")], ["ingest"]
        )
        self.assertNotIn("migrations", ingestion.__all__)
        self.assertNotIn("migrations", mysql_store.__all__)

    # U02
    def test_u02_ingestion_context_validation(self) -> None:
        ctx = make_context()
        self.assertEqual(ctx.tenant_id, UUID(IDENTITY["tenant_id"]))
        self.assertEqual(ctx.batch_id, "SYN-BATCH-001")
        self.assertEqual(ctx.observed_at, parse_utc(IDENTITY["observed_at"]))

        valid_extra = make_context(batch_id="A-1.b_c:d", idempotency_key="A-1.b_c:d")
        self.assertEqual(valid_extra.idempotency_key, "A-1.b_c:d")
        self.assertEqual(
            make_context(observed_at=parse_utc("2026-12-02T00:00:00.123456Z")).observed_at.microsecond,
            123456,
        )

        uuid_fields = ("tenant_id", "account_id", "job_id", "attempt_id")
        for field in uuid_fields:
            for bad in ("11111111-1111-4111-8111-111111111111", 123, None, _UUIDSub(IDENTITY[field])):
                with self.subTest(field=field, bad=type(bad).__name__):
                    with self.assertRaises(TypeError):
                        make_context(**{field: bad})

        str_fields = ("platform", "shop_external_id", "batch_id", "idempotency_key")
        for field in str_fields:
            for bad in (123, None, _StrSub("abc")):
                with self.subTest(field=field, bad=type(bad).__name__):
                    with self.assertRaises(TypeError):
                        make_context(**{field: bad})

        for value in ("", "a" * 65, "bad\x00", "bad\n", "bad\x7f"):
            with self.subTest(field="platform", value=value):
                with self.assertRaises(ValueError):
                    make_context(platform=value)
        for value in ("", "a" * 257, "bad\t"):
            with self.subTest(field="shop_external_id", value=value):
                with self.assertRaises(ValueError):
                    make_context(shop_external_id=value)
        for value in ("", "a" * 129, "bad\r"):
            with self.subTest(field="batch_id", value=value):
                with self.assertRaises(ValueError):
                    make_context(batch_id=value)
        for value in (
            "",
            " abc",
            "-abc",
            ".abc",
            "_abc",
            ":abc",
            "a" * 129,
            "abc\n",
            "中文",
            "a/b",
            "a b",
        ):
            with self.subTest(field="idempotency_key", value=value):
                with self.assertRaises(ValueError):
                    make_context(idempotency_key=value)

        naive = datetime(2026, 12, 2, 0, 0, 0)
        with self.assertRaises(ValueError):
            make_context(observed_at=naive)
        with self.assertRaises(ValueError):
            make_context(observed_at=datetime(2026, 12, 2, 8, 0, 0, tzinfo=timezone(timedelta(hours=8))))
        for bad in ("2026-12-02T00:00:00Z", datetime(2026, 12, 2).date(), 123):
            with self.assertRaises(TypeError):
                make_context(observed_at=bad)

        with self.assertRaises((AttributeError, dataclasses.FrozenInstanceError)):
            ctx.platform = "other"

    # U03
    def test_u03_order_ingestion_request_and_digest_vectors(self) -> None:
        ctx = make_context()
        orders = baseline_orders()
        content, request_sha, payload_bytes = reference_digests(ctx, orders)
        self.assertEqual(payload_bytes, 2163)
        self.assertEqual(content, CONTENT_SHA256)
        self.assertEqual(request_sha, REQUEST_SHA256)
        request = make_request(ctx, orders)
        self.assertEqual(request.context, ctx)
        self.assertEqual(request.orders, orders)
        self.assertEqual(request.content_sha256, CONTENT_SHA256)
        self.assertEqual(request.request_sha256, REQUEST_SHA256)
        self.assertEqual(type(request.content_sha256), str)
        self.assertEqual(type(request.request_sha256), str)
        self.assertEqual(type(request.orders), tuple)

        rendered = repr(request)
        self.assertEqual(str(request), rendered)
        for forbidden in (
            "SYN-O-001",
            "SYN-O-002",
            "12.3000",
            "paid",
            "2026-11-30T09:15:00+08:00",
            "controlled-orders-v1",
        ):
            self.assertNotIn(forbidden, rendered)
        self.assertIn(IDENTITY["tenant_id"], rendered)
        self.assertIn(IDENTITY["batch_id"], rendered)
        self.assertIn(REQUEST_SHA256, rendered)

        # order sensitivity and key exclusion
        swapped = (orders[1], orders[0], orders[2])
        swapped_content, swapped_request, _ = reference_digests(ctx, swapped)
        self.assertNotEqual(swapped_content, content)
        self.assertNotEqual(swapped_request, request_sha)
        make_request(ctx, swapped)
        other_key = make_request(make_context(idempotency_key="KEY-9999"), orders)
        self.assertEqual(other_key.request_sha256, REQUEST_SHA256)
        self.assertNotEqual(other_key.context.idempotency_key, ctx.idempotency_key)

        # microsecond observed_at formatting
        micro_ctx = make_context(observed_at=parse_utc("2026-12-02T00:00:00.123456Z"))
        micro_prov = dict(BASELINE_EXPECTED[0]["provenance"])
        micro_prov["observed_at"] = "2026-12-02T00:00:00.123456Z"
        micro_order = make_order(BASELINE_EXPECTED[0], provenance=micro_prov)
        micro_request = make_request(micro_ctx, (micro_order,))
        self.assertEqual(micro_request.context.observed_at.microsecond, 123456)

        # container / type errors
        with self.assertRaises(TypeError):
            ingestion.OrderIngestionRequest(
                context=SimpleNamespace(**{f.name: getattr(ctx, f.name) for f in dataclasses.fields(ctx)}),
                orders=orders,
                content_sha256=content,
                request_sha256=request_sha,
            )
        with self.assertRaises(TypeError):
            ingestion.OrderIngestionRequest(
                context=ctx, orders=list(orders), content_sha256=content, request_sha256=request_sha
            )
        with self.assertRaises(TypeError):
            ingestion.OrderIngestionRequest(
                context=ctx, orders=(_StrSub("x"),), content_sha256=content, request_sha256=request_sha
            )
        class TupleSub(tuple):
            pass

        with self.assertRaises(TypeError):
            ingestion.OrderIngestionRequest(
                context=ctx, orders=TupleSub(orders), content_sha256=content, request_sha256=request_sha
            )
        with self.assertRaises(ValueError):
            ingestion.OrderIngestionRequest(
                context=ctx, orders=(), content_sha256=content, request_sha256=request_sha
            )
        with self.assertRaises(ValueError):
            make_request(ctx, (orders[0],) * 501)

        # order field validation
        def bad_order(**overrides):
            return make_order(BASELINE_EXPECTED[0], **overrides)

        def request_for(order):
            try:
                content_value, request_value, _ = reference_digests(ctx, (order,))
            except (AttributeError, TypeError, ValueError):
                content_value = request_value = "0" * 64
            return ingestion.OrderIngestionRequest(
                context=ctx,
                orders=(order,),
                content_sha256=content_value,
                request_sha256=request_value,
            )

        type_errors = [
            {"tenant_id": IDENTITY["tenant_id"]},
            {"account_id": IDENTITY["account_id"]},
            {"external_id": 123},
            {"status": 123},
            {"total_amount": 12.3},
            {"currency": 123},
            {"source_created_at": "2026-11-30T01:15:00Z"},
            {"source_updated_at": "2026-11-30T01:20:00Z"},
            {"source_created_at_raw": 123},
            {"source_updated_at_raw": 123},
            {"source_timezone": 123},
        ]
        for overrides in type_errors:
            with self.subTest(field=next(iter(overrides))):
                with self.assertRaises((TypeError, ValueError)):
                    request_for(bad_order(**overrides))

        value_errors = [
            {"tenant_id": UUID("99999999-9999-4999-8999-999999999999")},
            {"account_id": UUID("99999999-9999-4999-8999-999999999999")},
            {"external_id": ""},
            {"external_id": "x" * 257},
            {"status": ""},
            {"status": "x" * 65},
            {"total_amount": Decimal("NaN")},
            {"total_amount": Decimal("Infinity")},
            {"total_amount": Decimal("-1.0000")},
            {"total_amount": Decimal("1.23456")},
            {"total_amount": Decimal("10000000000000000.0000")},
            {"currency": "cny"},
            {"currency": "CN"},
            {"currency": "C1Y"},
            {"source_created_at": datetime(2026, 11, 30, 1, 15, 0)},
            {"source_created_at": datetime(2026, 11, 30, 9, 15, 0, tzinfo=timezone(timedelta(hours=8)))},
            {"source_updated_at": datetime(2026, 11, 30, 1, 20, 0)},
            {"source_created_at_raw": ""},
            {"source_created_at_raw": "x" * 129},
            {"source_updated_at_raw": ""},
            {"source_updated_at_raw": "x" * 129},
            {"source_timezone": "Not/AZone"},
            {"source_timezone": ""},
            {"source_timezone": "x" * 65},
        ]
        for overrides in value_errors:
            with self.subTest(field=next(iter(overrides))):
                with self.assertRaises(ValueError):
                    request_for(bad_order(**overrides))

        # provenance validation
        base_prov = dict(BASELINE_EXPECTED[0]["provenance"])
        bad_provenance_cases = [
            ("non_mapping", ["not", "mapping"]),
            ("missing_platform", {k: v for k, v in base_prov.items() if k != "platform"}),
            ("missing_observed_at", {k: v for k, v in base_prov.items() if k != "observed_at"}),
            ("extra_key", {**base_prov, "unexpected": "x"}),
            ("platform_mismatch", {**base_prov, "platform": "other-platform"}),
            ("shop_mismatch", {**base_prov, "shop_external_id": "OTHER-SHOP"}),
            ("job_mismatch", {**base_prov, "job_id": str(uuid.uuid4())}),
            ("attempt_mismatch", {**base_prov, "attempt_id": str(uuid.uuid4())}),
            ("batch_mismatch", {**base_prov, "batch_id": "SYN-BATCH-999"}),
            ("observed_mismatch", {**base_prov, "observed_at": "2026-12-02T00:00:01Z"}),
            ("page_zero", {**base_prov, "page": 0}),
            ("page_negative", {**base_prov, "page": -1}),
            ("fixture_empty", {**base_prov, "fixture_id": ""}),
            ("fixture_too_long", {**base_prov, "fixture_id": "x" * 129}),
            ("case_empty", {**base_prov, "case_id": ""}),
            ("case_too_long", {**base_prov, "case_id": "x" * 129}),
        ]
        for name, prov in bad_provenance_cases:
            with self.subTest(case=name):
                with self.assertRaises((TypeError, ValueError)):
                    request_for(bad_order(provenance=prov))

        for bad_page in (True, "1", 1.0):
            with self.subTest(page=bad_page):
                with self.assertRaises((TypeError, ValueError)):
                    request_for(bad_order(provenance={**base_prov, "page": bad_page}))
        for field in ("fixture_id", "case_id"):
            with self.subTest(field=field):
                with self.assertRaises((TypeError, ValueError)):
                    request_for(bad_order(provenance={**base_prov, field: 123}))

        # duplicate external_id
        duplicate = (make_order(BASELINE_EXPECTED[0]), make_order(BASELINE_EXPECTED[0]))
        with self.assertRaises(ValueError):
            make_request(ctx, duplicate)

        # digest field validation
        for field in ("content_sha256", "request_sha256"):
            for bad in (
                CONTENT_SHA256.upper(),
                CONTENT_SHA256[:-1],
                "z" * 64,
                "0" * 64,
                123,
            ):
                kwargs = dict(
                    context=ctx,
                    orders=orders,
                    content_sha256=CONTENT_SHA256,
                    request_sha256=REQUEST_SHA256,
                )
                kwargs[field] = bad
                with self.subTest(field=field, bad=bad):
                    with self.assertRaises((TypeError, ValueError)):
                        ingestion.OrderIngestionRequest(**kwargs)

        # > 2 MiB valid batch
        cjk = "汉"
        big_platform = cjk * 64
        big_shop = cjk * 256
        big_batch = cjk * 128
        big_ctx = make_context(
            platform=big_platform,
            shop_external_id=big_shop,
            batch_id=big_batch,
            observed_at=parse_utc("2026-12-02T00:00:00Z"),
        )
        big_orders = []
        for i in range(500):
            ext = cjk * 250 + f"{i:06d}"
            prov = {
                "platform": big_platform,
                "shop_external_id": big_shop,
                "job_id": IDENTITY["job_id"],
                "attempt_id": IDENTITY["attempt_id"],
                "observed_at": "2026-12-02T00:00:00Z",
                "batch_id": big_batch,
                "page": 1,
                "fixture_id": cjk * 128,
                "case_id": cjk * 128,
            }
            big_orders.append(
                make_order(
                    BASELINE_EXPECTED[0],
                    provenance=prov,
                    tenant_id=big_ctx.tenant_id,
                    account_id=big_ctx.account_id,
                    external_id=ext,
                    status=cjk * 64,
                    total_amount=Decimal("9999999999999999.9999"),
                    source_created_at_raw=cjk * 128,
                    source_updated_at_raw=cjk * 128,
                    source_timezone="America/Argentina/ComodRivadavia",
                )
            )
        big_content, big_request_sha, big_bytes = reference_digests(big_ctx, tuple(big_orders))
        self.assertGreater(big_bytes, 2 * 1024 * 1024)
        with self.assertRaises(ValueError):
            ingestion.OrderIngestionRequest(
                context=big_ctx,
                orders=tuple(big_orders),
                content_sha256=big_content,
                request_sha256=big_request_sha,
            )

    # U04
    def test_u04_ingestion_receipt(self) -> None:
        receipt = ingestion.IngestionReceipt(
            receipt_id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            batch_id="SYN-BATCH-001",
            entity="order",
            inserted_count=3,
            updated_count=0,
            unchanged_count=0,
            accepted_count=3,
        )
        self.assertEqual(
            receipt.to_dict(),
            {
                "receipt_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
                "batch_id": "SYN-BATCH-001",
                "entity": "order",
                "inserted_count": 3,
                "updated_count": 0,
                "unchanged_count": 0,
                "accepted_count": 3,
            },
        )
        expected_repr = (
            "IngestionReceipt(receipt_id='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', "
            "batch_id='SYN-BATCH-001', entity='order', inserted_count=3, "
            "updated_count=0, unchanged_count=0, accepted_count=3)"
        )
        self.assertEqual(repr(receipt), expected_repr)
        self.assertEqual(str(receipt), expected_repr)
        with self.assertRaises((AttributeError, dataclasses.FrozenInstanceError)):
            receipt.inserted_count = 4

        base = dict(
            receipt_id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            batch_id="SYN-BATCH-001",
            entity="order",
            inserted_count=3,
            updated_count=0,
            unchanged_count=0,
            accepted_count=3,
        )
        type_cases = [
            {"receipt_id": 123},
            {"receipt_id": _StrSub("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")},
            {"batch_id": 123},
            {"entity": 123},
            {"inserted_count": True},
            {"updated_count": "0"},
            {"unchanged_count": 0.0},
            {"accepted_count": None},
        ]
        for override in type_cases:
            with self.subTest(override=override):
                with self.assertRaises(TypeError):
                    ingestion.IngestionReceipt(**{**base, **override})
        value_cases = [
            {"receipt_id": "AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA"},
            {"receipt_id": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
            {"receipt_id": "not-a-uuid"},
            {"batch_id": ""},
            {"batch_id": "x" * 129},
            {"entity": "product"},
            {"inserted_count": -1},
            {"updated_count": -1},
            {"unchanged_count": -1},
            {"accepted_count": 4},
            {"accepted_count": 0},
            {"inserted_count": 501, "accepted_count": 501},
            {"accepted_count": 0, "inserted_count": 0, "updated_count": 0, "unchanged_count": 0},
        ]
        for override in value_cases:
            with self.subTest(override=override):
                with self.assertRaises(ValueError):
                    ingestion.IngestionReceipt(**{**base, **override})

    # U05
    def test_u05_ingestion_result_sealed_and_failed_shape(self) -> None:
        result_cls = ingestion.IngestionResult
        self.assertEqual(
            tuple(result_cls.__slots__),
            ("status", "error_code", "receipt", "created_new_receipt"),
        )
        with self.assertRaises(TypeError):
            result_cls(status="failed", error_code="INVALID_INGESTION_INPUT", receipt=None, created_new_receipt=False)
        with self.assertRaises(TypeError):
            type("SubResult", (result_cls,), {})
        failed = ingestion.ingest_order_batch(
            port=object(), context=make_context(), orders=baseline_orders()
        )
        self.assertIsInstance(failed, result_cls)
        self.assertEqual(failed.status, "failed")
        self.assertEqual(failed.error_code, "INVALID_INGESTION_INPUT")
        self.assertIsNone(failed.receipt)
        self.assertIs(failed.created_new_receipt, False)
        self.assertEqual(
            failed.to_dict(),
            {
                "status": "failed",
                "error_code": "INVALID_INGESTION_INPUT",
                "created_new_receipt": False,
                "receipt": None,
            },
        )
        self.assertEqual(set(failed.to_dict()), {"status", "error_code", "created_new_receipt", "receipt"})
        self.assertEqual(
            repr(failed),
            "IngestionResult(status='failed', error_code='INVALID_INGESTION_INPUT', created_new_receipt=False)",
        )
        self.assertEqual(str(failed), repr(failed))
        with self.assertRaises(TypeError):
            copy.copy(failed)
        with self.assertRaises(TypeError):
            copy.deepcopy(failed)
        with self.assertRaises((TypeError, pickle.PicklingError)):
            pickle.dumps(failed)
        with self.assertRaises(TypeError):
            dataclasses.replace(failed, status="succeeded")
        with self.assertRaises(AttributeError):
            failed.status = "succeeded"
        with self.assertRaises(AttributeError):
            del failed.status
        with self.assertRaises(TypeError):
            json.dumps(failed)

    # U06
    def test_u06_ingest_order_batch_validation_order_and_port(self) -> None:
        ctx = make_context()
        orders = baseline_orders()
        with self.assertRaises(TypeError):
            ingestion.ingest_order_batch(_RecordingPort(), ctx, orders)

        for bad_port in (object(), SimpleNamespace(ingest=123), SimpleNamespace()):
            result = ingestion.ingest_order_batch(port=bad_port, context=ctx, orders=orders)
            self.assertEqual(result.error_code, "INVALID_INGESTION_INPUT")
            self.assertEqual(result.status, "failed")
            self.assertIsNone(result.receipt)
            self.assertIs(result.created_new_receipt, False)

        bad_contexts = (
            None,
            SimpleNamespace(**{f.name: getattr(ctx, f.name) for f in dataclasses.fields(ctx)}),
            dict(tenant_id=ctx.tenant_id),
        )
        for bad in bad_contexts:
            result = ingestion.ingest_order_batch(port=_RecordingPort(), context=bad, orders=orders)
            self.assertEqual(result.error_code, "INVALID_INGESTION_INPUT")

        for bad_orders in (None, list(orders), (o for o in orders), (), (_StrSub("x"),)):
            result = ingestion.ingest_order_batch(port=_RecordingPort(), context=ctx, orders=bad_orders)
            self.assertEqual(result.error_code, "INVALID_INGESTION_INPUT")

        invalid_field_order = make_order(BASELINE_EXPECTED[0], status="")
        result = ingestion.ingest_order_batch(
            port=_RecordingPort(), context=ctx, orders=(invalid_field_order,)
        )
        self.assertEqual(result.error_code, "INVALID_INGESTION_INPUT")

        bad_prov = dict(BASELINE_EXPECTED[0]["provenance"])
        bad_prov["platform"] = "other"
        result = ingestion.ingest_order_batch(
            port=_RecordingPort(),
            context=ctx,
            orders=(make_order(BASELINE_EXPECTED[0], provenance=bad_prov),),
        )
        self.assertEqual(result.error_code, "INVALID_INGESTION_INPUT")

        extra_prov = dict(BASELINE_EXPECTED[0]["provenance"])
        extra_prov["unknown_key"] = "x"
        result = ingestion.ingest_order_batch(
            port=_RecordingPort(),
            context=ctx,
            orders=(make_order(BASELINE_EXPECTED[0], provenance=extra_prov),),
        )
        self.assertEqual(result.error_code, "INVALID_INGESTION_INPUT")

        many_invalid = tuple(
            make_order(BASELINE_EXPECTED[0], external_id=f"SYN-X-{i}", status="") for i in range(501)
        )
        result = ingestion.ingest_order_batch(port=_RecordingPort(), context=ctx, orders=many_invalid)
        self.assertEqual(result.error_code, "BATCH_TOO_LARGE")

        duplicate_orders = (
            make_order(BASELINE_EXPECTED[0]),
            make_order(BASELINE_EXPECTED[0], provenance=bad_prov),
        )
        result = ingestion.ingest_order_batch(
            port=_RecordingPort(), context=ctx, orders=duplicate_orders
        )
        self.assertEqual(result.error_code, "DUPLICATE_EXTERNAL_ID")

        # > 2 MiB valid batch
        cjk = "汉"
        big_platform = cjk * 64
        big_shop = cjk * 256
        big_batch = cjk * 128
        big_ctx = make_context(platform=big_platform, shop_external_id=big_shop, batch_id=big_batch)
        big_orders = []
        for i in range(500):
            prov = {
                "platform": big_platform,
                "shop_external_id": big_shop,
                "job_id": IDENTITY["job_id"],
                "attempt_id": IDENTITY["attempt_id"],
                "observed_at": "2026-12-02T00:00:00Z",
                "batch_id": big_batch,
                "page": 1,
                "fixture_id": cjk * 128,
                "case_id": cjk * 128,
            }
            big_orders.append(
                make_order(
                    BASELINE_EXPECTED[0],
                    provenance=prov,
                    tenant_id=big_ctx.tenant_id,
                    account_id=big_ctx.account_id,
                    external_id=cjk * 250 + f"{i:06d}",
                    status=cjk * 64,
                    total_amount=Decimal("9999999999999999.9999"),
                    source_created_at_raw=cjk * 128,
                    source_updated_at_raw=cjk * 128,
                    source_timezone="America/Argentina/ComodRivadavia",
                )
            )
        result = ingestion.ingest_order_batch(
            port=_RecordingPort(), context=big_ctx, orders=tuple(big_orders)
        )
        self.assertEqual(result.error_code, "BATCH_TOO_LARGE")

        # valid request passed to port; unexpected exceptions propagate
        port = _RecordingPort(raise_error=RuntimeError("port-sentinel"))
        with self.assertRaisesRegex(RuntimeError, "port-sentinel"):
            ingestion.ingest_order_batch(port=port, context=ctx, orders=orders)
        self.assertEqual(len(port.requests), 1)
        sent = port.requests[0]
        self.assertIs(type(sent), ingestion.OrderIngestionRequest)
        self.assertEqual(sent.context, ctx)
        self.assertEqual(sent.orders, orders)
        self.assertEqual(sent.content_sha256, CONTENT_SHA256)
        self.assertEqual(sent.request_sha256, REQUEST_SHA256)

    # U07
    def test_u07_mysql_store_pure_value_contracts(self) -> None:
        config = mysql_store.MySqlConnectionConfig(
            host="127.0.0.1", port=3306, user="root", password=SYNTHETIC_SECRET, database="db"
        )
        self.assertEqual(config.connect_timeout_ms, 5000)
        self.assertNotIn(SYNTHETIC_SECRET, repr(config))
        self.assertEqual(
            mysql_store.MySqlConnectionConfig(
                host="127.0.0.1", port=3306, user="root", password="", database="db"
            ).password,
            "",
        )
        with self.assertRaises((AttributeError, dataclasses.FrozenInstanceError)):
            config.host = "other"

        base_config = dict(host="127.0.0.1", port=3306, user="root", password="pw", database="db")
        type_cases = [
            {"host": 123},
            {"host": _StrSub("localhost")},
            {"port": True},
            {"port": "3306"},
            {"user": 123},
            {"password": 123},
            {"password": _StrSub("pw")},
            {"database": 123},
            {"connect_timeout_ms": True},
            {"connect_timeout_ms": 5000.0},
        ]
        for override in type_cases:
            with self.subTest(override=override):
                with self.assertRaises(TypeError):
                    mysql_store.MySqlConnectionConfig(**{**base_config, **override})
        value_cases = [
            {"host": ""},
            {"host": "x" * 256},
            {"port": 0},
            {"port": 65536},
            {"user": ""},
            {"user": "x" * 129},
            {"database": ""},
            {"database": "x" * 65},
            {"connect_timeout_ms": 99},
            {"connect_timeout_ms": 60001},
        ]
        for override in value_cases:
            with self.subTest(override=override):
                with self.assertRaises(ValueError):
                    mysql_store.MySqlConnectionConfig(**{**base_config, **override})

        status = mysql_store.MigrationStatus(applied_versions=(1,), current_version=1)
        self.assertEqual(status.to_dict(), {"applied_versions": [1], "current_version": 1})
        self.assertEqual(type(status.to_dict()["applied_versions"]), list)
        self.assertIn("applied_versions", repr(status))
        self.assertEqual(
            mysql_store.MigrationStatus(applied_versions=(), current_version=0).to_dict(),
            {"applied_versions": [], "current_version": 0},
        )
        with self.assertRaises((AttributeError, dataclasses.FrozenInstanceError)):
            status.current_version = 2
        for kwargs in (
            {"applied_versions": [1], "current_version": 1},
            {"applied_versions": (True,), "current_version": 1},
            {"applied_versions": ("1",), "current_version": 1},
            {"current_version": "1"},
            {"current_version": True},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(TypeError):
                    mysql_store.MigrationStatus(**{"applied_versions": (1,), "current_version": 1, **kwargs})
        for kwargs in (
            {"applied_versions": (2, 1), "current_version": 2},
            {"applied_versions": (1, 1), "current_version": 1},
            {"current_version": -1},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    mysql_store.MigrationStatus(**{"applied_versions": (1,), "current_version": 1, **kwargs})

        err = mysql_store.MigrationError("MIGRATION_FAILED", "synthetic message")
        self.assertEqual(err.code, "MIGRATION_FAILED")
        self.assertEqual(str(err), "synthetic message")
        with self.assertRaises(AttributeError):
            err.code = "MIGRATION_NEWER_THAN_CODE"
        with self.assertRaises(ValueError):
            mysql_store.MigrationError("NOT_A_CODE", "msg")

    # U08
    def test_u08_static_dependency_and_security_boundaries(self) -> None:
        control_files = {
            "__init__.py": CONTROL_DIR / "__init__.py",
            "ingestion.py": CONTROL_DIR / "ingestion.py",
            "mysql_store.py": CONTROL_DIR / "mysql_store.py",
            "migrations.py": CONTROL_DIR / "migrations.py",
        }
        for name, path in control_files.items():
            self.assertTrue(path.exists(), f"{name} missing")
        self.assertEqual(control_files["__init__.py"].read_text(encoding="utf-8").strip(), "")

        stdlib = set(sys.stdlib_module_names)
        driver_names = {"pymysql", "cryptography", "cffi"}

        def parse(path):
            return ast.parse(path.read_text(encoding="utf-8"))

        def top_level_imports(tree):
            names = []
            for node in tree.body:
                if isinstance(node, ast.Import):
                    names.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    names.append("." * node.level + (node.module or ""))
            return names

        def all_imports(tree):
            names = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    names.append("." * node.level + (node.module or ""))
            return names

        def root(name):
            return name.lstrip(".").split(".")[0]

        ingestion_tree = parse(control_files["ingestion.py"])
        for name in all_imports(ingestion_tree):
            if name.startswith("."):
                self.fail(f"ingestion.py must not use relative imports: {name}")
            top = root(name)
            allowed = top in stdlib or name == "shadow_rpa.domain" or name.startswith("shadow_rpa.domain.")
            self.assertTrue(allowed, f"ingestion.py forbidden import: {name}")
        forbidden = {
            "shadow_rpa.browser", "shadow_rpa.collection", "shadow_rpa.cli",
            "shadow_rpa.execution", "shadow_rpa.workflow", "shadow_rpa.control.mysql_store",
            "shadow_rpa.control.migrations",
        }
        for name in all_imports(ingestion_tree):
            for prefix in forbidden:
                self.assertFalse(name == prefix or name.startswith(prefix + "."), name)
            self.assertNotIn(root(name), driver_names)

        store_tree = parse(control_files["mysql_store.py"])
        for name in top_level_imports(store_tree):
            self.assertNotIn(root(name), driver_names, "driver must be lazily imported")
        for name in all_imports(store_tree):
            top = root(name)
            allowed = (
                top in stdlib
                or name in {"shadow_rpa.control.ingestion", "shadow_rpa.control.migrations"}
                or top in driver_names
            )
            self.assertTrue(allowed, f"mysql_store.py forbidden import: {name}")
            for prefix in ("shadow_rpa.browser", "shadow_rpa.collection", "shadow_rpa.cli",
                           "shadow_rpa.execution", "shadow_rpa.workflow"):
                self.assertFalse(name == prefix or name.startswith(prefix + "."), name)
        migrations_tree = parse(control_files["migrations.py"])
        for name in top_level_imports(migrations_tree):
            self.assertNotIn(root(name), driver_names, "driver must be lazily imported")
        for name in all_imports(migrations_tree):
            top = root(name)
            allowed = top in stdlib or top in driver_names
            self.assertTrue(allowed, f"migrations.py forbidden import: {name}")

        for tree in (ingestion_tree, store_tree, migrations_tree):
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self.assertNotIn("subprocess", [a.name for a in node.names])
                if isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotEqual(root(node.module), "subprocess")
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec", "getenv"}:
                        self.fail(f"forbidden call {node.func.id}")
                    if isinstance(node.func, ast.Attribute):
                        if node.func.attr == "system":
                            self.fail("os.system forbidden")
                        if node.func.attr == "getenv":
                            self.fail("getenv forbidden")
                        if node.func.attr == "execute" and node.args:
                            arg = node.args[0]
                            self.assertNotIsInstance(arg, (ast.JoinedStr, ast.BinOp, ast.Mod))
                if isinstance(node, ast.Attribute) and node.attr == "environ":
                    self.fail("os.environ forbidden")

        for package in ("domain", "browser", "collection", "execution", "workflow"):
            package_dir = ROOT / "src/shadow_rpa" / package
            if not package_dir.exists():
                continue
            for path in package_dir.rglob("*.py"):
                tree = ast.parse(path.read_text(encoding="utf-8"))
                for name in all_imports(tree):
                    self.assertFalse(
                        name == "shadow_rpa.control" or name.startswith("shadow_rpa.control."),
                        f"{path} imports {name}",
                    )
                    self.assertNotIn(root(name), driver_names, f"{path} imports {name}")


if __name__ == "__main__":
    unittest.main()
