"""M1 bounded order collection and standard mapping behavior tests (C01-C12).

Black-box tests for the frozen contract in
docs/adr/0049-m1-bounded-order-collection-contract.md r3. They must run in the
isolated Linux browser container described in ADR-0047. Expectations come from
the fixed fixture and ADR-0049, never from the implementation under test.

Before the target module exists these tests fail with an explicit missing-module
Red; environment/dependency failures are not business Red.
"""
from __future__ import annotations

import ast
import copy
import inspect
import json
import pickle
import sys
import threading
import unittest
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType
from uuid import UUID

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads(
    (ROOT / "docs/test-fixtures/controlled-browser-v1.json").read_text(encoding="utf-8")
)
IDENTITY = FIXTURE["identity"]
BASELINE_ORDERS = FIXTURE["baseline"]["orders"]

try:
    from shadow_rpa.browser import boundary  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - Red phase path
    if exc.name in {"shadow_rpa.browser", "shadow_rpa.browser.boundary"}:
        boundary = None
    else:
        raise

try:
    from shadow_rpa.collection import bounded  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - Red phase path
    if exc.name in {"shadow_rpa.collection", "shadow_rpa.collection.bounded"}:
        bounded = None
    else:
        raise

from shadow_rpa.domain.orders import RecordScope  # noqa: E402

MISSING_BOUNDARY = (
    "RED: target module shadow_rpa.browser.boundary is not implemented; "
    "environment Ready is recorded in ADR-0047, implementation must follow ADR-0045"
)
MISSING_COLLECTION = (
    "RED: target module shadow_rpa.collection.bounded is not implemented; "
    "spec Ready is recorded in ADR-0049 r3"
)


def baseline_source_pages() -> dict[int, list[dict]]:
    pages: dict[int, list[dict]] = {}
    for row in BASELINE_ORDERS:
        source = copy.deepcopy(row["source"])
        pages.setdefault(source["page"], []).append(source)
    return pages


def single_page_source_rows(page_override: int = 1) -> dict[int, list[dict]]:
    pages = baseline_source_pages()
    rows: list[dict] = []
    for page in sorted(pages):
        for source in pages[page]:
            adjusted = copy.deepcopy(source)
            adjusted["page"] = page_override
            rows.append(adjusted)
    return {1: rows}


def baseline_expected(*, case_id: str = "baseline", page_override: int | None = None) -> list[dict]:
    expected: list[dict] = []
    for row in BASELINE_ORDERS:
        item = copy.deepcopy(row["expected"])
        if case_id != "baseline":
            item["provenance"]["case_id"] = case_id
        if page_override is not None:
            item["provenance"]["page"] = page_override
        expected.append(item)
    return expected


class CollectionTestCase(unittest.TestCase):
    def boundary_module(self):
        if boundary is None:
            self.fail(MISSING_BOUNDARY)
        return boundary

    def bounded_module(self):
        if bounded is None:
            self.fail(MISSING_COLLECTION)
        return bounded

    def make_boundary_scope(self, **overrides):
        B = self.boundary_module()
        values = {
            "run_id": str(uuid.uuid4()),
            "tenant_id": IDENTITY["tenant_id"],
            "account_id": IDENTITY["account_id"],
            "job_id": IDENTITY["job_id"],
            "attempt_id": IDENTITY["attempt_id"],
            "platform": IDENTITY["platform"],
            "shop_external_id": IDENTITY["shop_external_id"],
        }
        values.update(overrides)
        return B.BoundaryScope(**values)

    def make_record_scope(self, **overrides) -> RecordScope:
        values = {
            "tenant_id": UUID(IDENTITY["tenant_id"]),
            "account_id": UUID(IDENTITY["account_id"]),
            "platform": IDENTITY["platform"],
            "shop_external_id": IDENTITY["shop_external_id"],
            "job_id": UUID(IDENTITY["job_id"]),
            "attempt_id": UUID(IDENTITY["attempt_id"]),
            "batch_id": IDENTITY["batch_id"],
            "observed_at": datetime.fromisoformat(
                IDENTITY["observed_at"].replace("Z", "+00:00")
            ),
        }
        values.update(overrides)
        return RecordScope(**values)

    def make_policy(self, **overrides):
        B = self.boundary_module()
        values = {
            "max_pages": 2,
            "max_startup_ms": 10000,
            "max_navigation_ms": 5000,
            "max_load_wait_ms": 3000,
            "max_probe_ms": 3000,
            "max_total_ms": 30000,
            "max_cleanup_ms": 5000,
            "max_browser_processes": 1,
        }
        values.update(overrides)
        return B.BoundaryPolicy(**values)

    def start_ok(
        self,
        *,
        case_id: str = "baseline",
        host: str = "127.0.0.1",
        policy=None,
        clock=None,
        cancel=None,
        record_scope=None,
    ):
        B = self.boundary_module()
        clock = clock if clock is not None else B.ManualBoundaryClock(initial_ms=0)
        cancel = cancel if cancel is not None else B.CancelSignal()
        policy = policy if policy is not None else self.make_policy()
        result = B.start_boundary_run(
            fixture_id="controlled-orders-v1",
            case_id=case_id,
            host=host,
            scope=self.make_boundary_scope(),
            policy=policy,
            clock=clock,
            cancel=cancel,
        )
        self.assertTrue(result.passed, f"start failed: {result.error_code!r}")
        run = result.take_run()
        self.assertIsNotNone(run)
        self.addCleanup(run.close)
        scope = record_scope if record_scope is not None else self.make_record_scope()
        return run, scope, clock, cancel

    def make_budget(self, **overrides):
        B = self.bounded_module()
        values = {"max_pages": 5, "max_records": 10, "max_total_ms": 1000}
        values.update(overrides)
        return B.CollectionBudget(**values)

    def collect(
        self,
        *,
        run,
        case_id: str = "baseline",
        source_pages=None,
        budget=None,
        clock,
        cancel,
        record_scope,
        start_page: int = 1,
    ):
        B = self.bounded_module()
        if source_pages is None:
            source_pages = baseline_source_pages()
        if budget is None:
            budget = self.make_budget()
        request = B.CollectionRequest(
            fixture_id="controlled-orders-v1",
            case_id=case_id,
            scope=record_scope,
            budget=budget,
        )
        return B.collect_bounded_orders(
            run=run,
            request=request,
            source_rows=B.SourceRows.from_pages(source_pages),
            clock=clock,
            cancel=cancel,
            start_page=start_page,
        )


class C01BaselineCollectionTests(CollectionTestCase):
    def test_c01_baseline_two_pages_field_by_field(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        result = self.collect(
            run=run,
            case_id="baseline",
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "succeeded")
        self.assertIsNone(result.error_code)
        self.assertIsNone(result.reason_code)
        self.assertEqual(result.run_id, run.run_id)
        self.assertEqual(result.pages_observed, (1, 2))
        self.assertEqual(result.accepted_count, 3)
        self.assertEqual(result.field_issues, ())
        self.assertEqual([order.to_dict() for order in result.orders], baseline_expected())
        self.assertEqual(result.to_dict()["orders"], baseline_expected())
        for order in result.orders:
            self.assertIsInstance(order.total_amount, Decimal)
        cleanup = run.close()
        self.assertTrue(cleanup.closed)
        self.assertEqual(cleanup.remaining, ())

    def test_c02_new_scope_and_untrusted_source_fields(self):
        B = self.bounded_module()
        new_scope = self.make_record_scope(
            job_id=UUID("55555555-5555-4555-8555-555555555555"),
            attempt_id=UUID("66666666-6666-4666-8666-666666666666"),
            batch_id="SYN-BATCH-002",
            observed_at=datetime(2026, 12, 2, 1, 0, 0, tzinfo=timezone.utc),
        )
        run, _, clock, cancel = self.start_ok(case_id="baseline", record_scope=new_scope)
        pages = baseline_source_pages()
        untrusted = {
            "tenant_id": "UNTRUSTED-TENANT",
            "account_id": "UNTRUSTED-ACCOUNT",
            "platform": "untrusted-platform",
            "shop_external_id": "UNTRUSTED-SHOP",
            "job_id": "UNTRUSTED-JOB",
            "attempt_id": "UNTRUSTED-ATTEMPT",
            "batch_id": "UNTRUSTED-BATCH",
            "observed_at": "not-a-trusted-timestamp",
            "fixture_id": "untrusted-fixture",
            "case_id": "untrusted-case",
        }
        for rows in pages.values():
            for source in rows:
                source.update(untrusted)
        result = self.collect(
            run=run,
            case_id="baseline",
            source_pages=pages,
            clock=clock,
            cancel=cancel,
            record_scope=new_scope,
        )
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(result.accepted_count, 3)
        expected = baseline_expected()
        for item in expected:
            provenance = item["provenance"]
            provenance["job_id"] = str(new_scope.job_id)
            provenance["attempt_id"] = str(new_scope.attempt_id)
            provenance["batch_id"] = new_scope.batch_id
            provenance["observed_at"] = "2026-12-02T01:00:00Z"
        self.assertEqual([order.to_dict() for order in result.orders], expected)
        self.assertEqual(result.orders[0].tenant_id, new_scope.tenant_id)
        self.assertEqual(result.orders[0].account_id, new_scope.account_id)
        self.assertEqual(
            result.orders[0].shop_key,
            (new_scope.tenant_id, new_scope.platform, new_scope.shop_external_id),
        )
        self.assertEqual(B.CollectionResult.__name__, "CollectionResult")


class C03EmptyPageTests(CollectionTestCase):
    def test_c03_empty_page_true_zero_succeeds(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="empty_page")
        result = self.collect(
            run=run,
            case_id="empty_page",
            source_pages={1: []},
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "succeeded")
        self.assertIsNone(result.error_code)
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, (1,))
        self.assertEqual(result.field_issues, ())


class C04VariantTests(CollectionTestCase):
    def test_c04_iframe_rows_matches_expected(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="iframe_rows")
        result = self.collect(
            run=run,
            case_id="iframe_rows",
            source_pages=single_page_source_rows(1),
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(result.pages_observed, (1,))
        self.assertEqual(
            [order.to_dict() for order in result.orders],
            baseline_expected(case_id="iframe_rows", page_override=1),
        )

    def test_c04_delayed_load_matches_expected(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="delayed_load")
        result = self.collect(
            run=run,
            case_id="delayed_load",
            source_pages=single_page_source_rows(1),
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(result.pages_observed, (1,))
        self.assertEqual(
            [order.to_dict() for order in result.orders],
            baseline_expected(case_id="delayed_load", page_override=1),
        )


class C05SessionInvalidTests(CollectionTestCase):
    def test_c05_session_invalid_waiting_human(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="session_invalid")
        result = self.collect(
            run=run,
            case_id="session_invalid",
            source_pages={},
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "waiting_human")
        self.assertIsNone(result.error_code)
        self.assertEqual(result.reason_code, "login")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, (1,))
        self.assertEqual(result.field_issues, ())


class C06BoundaryFailureTests(CollectionTestCase):
    def test_c06_selector_drift_fails_structure(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="selector_drift")
        result = self.collect(
            run=run,
            case_id="selector_drift",
            source_pages={},
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "ADAPTER_STRUCTURE_ERROR")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, (1,))

    def test_c06_blocked_external_egress_fails_network(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="blocked_external_egress")
        result = self.collect(
            run=run,
            case_id="blocked_external_egress",
            source_pages={},
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "NETWORK_TARGET_BLOCKED")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, ())


class C07RowValidationTests(CollectionTestCase):
    def test_c07_missing_required_amount_reports_field_issue(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        pages = baseline_source_pages()
        pages[1][0].pop("total_amount")
        result = self.collect(
            run=run,
            case_id="baseline",
            source_pages=pages,
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "ROW_VALIDATION_FAILED")
        self.assertEqual(
            [(issue.field, issue.code) for issue in result.field_issues],
            [("total_amount", "REQUIRED_FIELD_MISSING")],
        )
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, (1,))

    def test_c07_excess_money_precision_reports_field_issue(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        pages = baseline_source_pages()
        pages[1][0]["total_amount"] = "12.34567"
        result = self.collect(
            run=run,
            case_id="baseline",
            source_pages=pages,
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "ROW_VALIDATION_FAILED")
        self.assertEqual(
            [(issue.field, issue.code) for issue in result.field_issues],
            [("total_amount", "MONEY_SCALE_EXCEEDED")],
        )
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, (1,))
        self.assertNotIn("12.34567", repr(result))
        self.assertNotIn("12.34567", json.dumps(result.to_dict()))

    def test_c07_duplicate_external_id_within_page(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        pages = baseline_source_pages()
        pages[1] = [copy.deepcopy(pages[1][0]), copy.deepcopy(pages[1][0])]
        result = self.collect(
            run=run,
            case_id="baseline",
            source_pages=pages,
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "DUPLICATE_EXTERNAL_ID")
        self.assertEqual(result.field_issues, ())
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, (1,))
        self.assertNotIn("SYN-O-001", repr(result))
        self.assertNotIn("SYN-O-001", json.dumps(result.to_dict()))


class C08SourceMismatchTests(CollectionTestCase):
    def test_c08_missing_extra_and_reordered_rows_mismatch(self):
        self.bounded_module()
        scenarios = {}
        missing = baseline_source_pages()
        missing[1] = missing[1][:1]
        scenarios["missing"] = missing
        extra = baseline_source_pages()
        extra[1].append({**copy.deepcopy(extra[1][0]), "external_id": "SYN-O-EXTRA", "page": 1})
        scenarios["extra"] = extra
        reordered = baseline_source_pages()
        reordered[1] = list(reversed(reordered[1]))
        scenarios["reordered"] = reordered
        for name, pages in scenarios.items():
            with self.subTest(scenario=name):
                run, scope, clock, cancel = self.start_ok(case_id="baseline")
                result = self.collect(
                    run=run,
                    case_id="baseline",
                    source_pages=pages,
                    clock=clock,
                    cancel=cancel,
                    record_scope=scope,
                )
                self.assertEqual(result.status, "failed")
                self.assertEqual(result.error_code, "SOURCE_ROW_MISMATCH")
                self.assertEqual(result.orders, ())
                self.assertEqual(result.accepted_count, 0)
                self.assertEqual(result.pages_observed, (1,))
                self.assertNotIn("SYN-O-", json.dumps(result.to_dict()))

    def test_c08_wrong_page_mismatch(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        pages = baseline_source_pages()
        pages[1][0]["page"] = 2
        result = self.collect(
            run=run,
            case_id="baseline",
            source_pages=pages,
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "SOURCE_PAGE_MISMATCH")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.pages_observed, (1,))

    def test_c08_cross_page_duplicate(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        pages = baseline_source_pages()
        duplicate = copy.deepcopy(pages[1][0])
        duplicate["page"] = 2
        pages[2] = [duplicate]
        result = self.collect(
            run=run,
            case_id="baseline",
            source_pages=pages,
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "DUPLICATE_EXTERNAL_ID")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, (1, 2))


class C09BudgetTests(CollectionTestCase):
    def test_c09_page_limit(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        result = self.collect(
            run=run,
            case_id="baseline",
            budget=self.make_budget(max_pages=1),
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "PAGE_LIMIT_EXCEEDED")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, (1,))

    def test_c09_boundary_page_budget_maps_to_page_limit(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(
            case_id="baseline", policy=self.make_policy(max_pages=1)
        )
        result = self.collect(
            run=run,
            case_id="baseline",
            budget=self.make_budget(max_pages=2),
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "PAGE_LIMIT_EXCEEDED")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.pages_observed, (1,))

    def test_c09_record_limit(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        result = self.collect(
            run=run,
            case_id="baseline",
            budget=self.make_budget(max_records=2),
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "RECORD_LIMIT_EXCEEDED")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, (1, 2))

    def test_c09_time_budget_during_delayed_load(self):
        B = self.bounded_module()
        for round_index in range(3):
            with self.subTest(round=round_index):
                clock = B.ManualBoundaryClock(initial_ms=0)
                cancel = B.CancelSignal()
                run, scope, _, _ = self.start_ok(
                    case_id="delayed_load", clock=clock, cancel=cancel
                )
                # The timer must fire before the 250ms delayed-load probe
                # returns; navigation has no contract upper bound, so either
                # pages_observed=() or (1,) is a valid observation.
                timer = threading.Timer(0.05, lambda: clock.advance_ms(delta_ms=200))
                timer.start()
                try:
                    result = self.collect(
                        run=run,
                        case_id="delayed_load",
                        source_pages=single_page_source_rows(1),
                        budget=self.make_budget(max_total_ms=100),
                        clock=clock,
                        cancel=cancel,
                        record_scope=scope,
                    )
                finally:
                    timer.cancel()
                    timer.join()
                self.assertEqual(result.status, "failed")
                self.assertEqual(result.error_code, "COLLECTION_TIME_BUDGET_EXCEEDED")
                self.assertEqual(result.orders, ())
                self.assertEqual(result.accepted_count, 0)
                self.assertIn(result.pages_observed, ((), (1,)))

    def test_c09_budget_checked_after_page_url_before_open_page(self):
        B = self.bounded_module()
        clock = B.ManualBoundaryClock(initial_ms=0)
        cancel = B.CancelSignal()
        run, scope, _, _ = self.start_ok(
            case_id="baseline",
            policy=self.make_policy(max_total_ms=5000),
            clock=clock,
            cancel=cancel,
        )
        open_page_calls: list[int] = []
        fired = False

        def trace(frame, event, arg):
            nonlocal fired
            if event == "call":
                if frame.f_locals.get("self") is run:
                    name = frame.f_code.co_name
                    if name == "open_page":
                        open_page_calls.append(1)
                        return None
                    if name == "page_url":
                        return trace
                return None
            if event == "return" and frame.f_code.co_name == "page_url":
                if not fired:
                    fired = True
                    clock.advance_ms(delta_ms=200)
            return None

        sys.settrace(trace)
        try:
            result = self.collect(
                run=run,
                case_id="baseline",
                budget=self.make_budget(max_total_ms=100),
                clock=clock,
                cancel=cancel,
                record_scope=scope,
            )
        finally:
            sys.settrace(None)
        self.assertTrue(fired)
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "COLLECTION_TIME_BUDGET_EXCEEDED")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, ())
        self.assertEqual(open_page_calls, [])
        # The stopped collection did not consume page 1 on the boundary run.
        self.assertTrue(run.open_page(page_index=1).passed)

    def test_c09_pre_cancel(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        cancel.cancel()
        result = self.collect(
            run=run,
            case_id="baseline",
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "canceled")
        self.assertEqual(result.error_code, "COLLECTION_CANCELLED")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, ())


class C10PriorityTests(CollectionTestCase):
    def test_c10_cancel_overrides_budget_and_probe_result(self):
        B = self.bounded_module()
        for round_index in range(3):
            with self.subTest(round=round_index):
                clock = B.ManualBoundaryClock(initial_ms=0)
                cancel = B.CancelSignal()
                run, scope, _, _ = self.start_ok(
                    case_id="delayed_load", clock=clock, cancel=cancel
                )

                def fire() -> None:
                    # Set cancellation before advancing the clock so both are
                    # effective before the next post-operation check.
                    cancel.cancel()
                    clock.advance_ms(delta_ms=200)

                # Timer must take effect before the 250ms delayed-load probe
                # returns; navigation has no contract upper bound, so either
                # pages_observed=() or (1,) is a valid observation.
                timer = threading.Timer(0.05, fire)
                timer.start()
                try:
                    result = self.collect(
                        run=run,
                        case_id="delayed_load",
                        source_pages=single_page_source_rows(1),
                        budget=self.make_budget(max_total_ms=100),
                        clock=clock,
                        cancel=cancel,
                        record_scope=scope,
                    )
                finally:
                    timer.cancel()
                    timer.join()
                self.assertEqual(result.status, "canceled")
                self.assertEqual(result.error_code, "COLLECTION_CANCELLED")
                self.assertEqual(result.orders, ())
                self.assertEqual(result.accepted_count, 0)
                self.assertIn(result.pages_observed, ((), (1,)))


    def test_c10_cancel_checked_after_page_url_before_open_page(self):
        B = self.bounded_module()
        clock = B.ManualBoundaryClock(initial_ms=0)
        cancel = B.CancelSignal()
        run, scope, _, _ = self.start_ok(case_id="baseline", clock=clock, cancel=cancel)
        open_page_calls: list[int] = []
        fired = False

        def trace(frame, event, arg):
            nonlocal fired
            if event == "call":
                if frame.f_locals.get("self") is run:
                    name = frame.f_code.co_name
                    if name == "open_page":
                        open_page_calls.append(1)
                        return None
                    if name == "page_url":
                        return trace
                return None
            if event == "return" and frame.f_code.co_name == "page_url":
                if not fired:
                    fired = True
                    cancel.cancel()
            return None

        sys.settrace(trace)
        try:
            result = self.collect(
                run=run,
                case_id="baseline",
                clock=clock,
                cancel=cancel,
                record_scope=scope,
            )
        finally:
            sys.settrace(None)
        self.assertTrue(fired)
        self.assertEqual(result.status, "canceled")
        self.assertEqual(result.error_code, "COLLECTION_CANCELLED")
        self.assertEqual(result.orders, ())
        self.assertEqual(result.accepted_count, 0)
        self.assertEqual(result.pages_observed, ())
        self.assertEqual(open_page_calls, [])


class C11ApiShapeTests(CollectionTestCase):
    def test_c11_public_exports_and_signature(self):
        B = self.bounded_module()
        self.assertEqual(
            tuple(B.__all__),
            (
                "CollectionBudget",
                "CollectionRequest",
                "SourceRows",
                "CollectionResult",
                "collect_bounded_orders",
            ),
        )
        import shadow_rpa.collection as package

        package_source = Path(package.__file__).read_text(encoding="utf-8")
        self.assertEqual(package_source.strip(), "")
        self.assertFalse(hasattr(package, "__all__"))
        signature = inspect.signature(B.collect_bounded_orders)
        self.assertEqual(
            list(signature.parameters),
            ["run", "request", "source_rows", "clock", "cancel", "start_page"],
        )
        for name in ("run", "request", "source_rows", "clock", "cancel"):
            self.assertEqual(signature.parameters[name].kind, inspect.Parameter.KEYWORD_ONLY)
        self.assertEqual(signature.parameters["start_page"].default, 1)

    def test_c11_budget_and_request_validation(self):
        B = self.bounded_module()
        for field, value, error in (
            ("max_pages", True, TypeError),
            ("max_pages", "1", TypeError),
            ("max_pages", 0, ValueError),
            ("max_pages", 101, ValueError),
            ("max_records", 0, ValueError),
            ("max_records", 10001, ValueError),
            ("max_total_ms", 0, ValueError),
            ("max_total_ms", 300001, ValueError),
        ):
            values = {"max_pages": 1, "max_records": 1, "max_total_ms": 1}
            values[field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(error):
                    B.CollectionBudget(**values)
        scope = self.make_record_scope()
        budget = self.make_budget()
        for kwargs in (
            {"fixture_id": 1, "case_id": "baseline", "scope": scope, "budget": budget},
            {"fixture_id": "controlled-orders-v1", "case_id": None, "scope": scope, "budget": budget},
            {"fixture_id": "controlled-orders-v1", "case_id": "baseline", "scope": {}, "budget": budget},
            {"fixture_id": "controlled-orders-v1", "case_id": "baseline", "scope": scope, "budget": None},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(TypeError):
                    B.CollectionRequest(**kwargs)

    def test_c11_source_rows_validation_and_snapshot(self):
        B = self.bounded_module()
        with self.assertRaises(TypeError):
            B.SourceRows.from_pages([(1, [])])
        with self.assertRaises(TypeError):
            B.SourceRows.from_pages({True: []})
        with self.assertRaises(ValueError):
            B.SourceRows.from_pages({0: []})
        with self.assertRaises(TypeError):
            B.SourceRows.from_pages({1: (row for row in [])})
        with self.assertRaises(TypeError):
            B.SourceRows.from_pages({1: [{"amount": Decimal("1.0000")}]})
        with self.assertRaises(TypeError):
            B.SourceRows.from_pages({1: [{"value": lambda: 1}]})
        with self.assertRaises(TypeError):
            B.SourceRows.from_pages({1: [{"value": MappingProxyType({})}]})
        with self.assertRaises(TypeError):
            B.SourceRows.from_pages({1: [{1: "non-string-key"}]})
        with self.assertRaises(TypeError):
            B.SourceRows.from_pages({1: ["not-a-mapping"]})

        original = {
            "external_id": "SYN-O-001",
            "meta": {"tags": ["a"]},
        }
        rows = B.SourceRows.from_pages({1: [original]})
        original["external_id"] = "MUTATED"
        original["meta"]["tags"].append("b")
        stored = rows.rows_for_page(1)
        self.assertEqual(len(stored), 1)
        self.assertEqual(stored[0]["external_id"], "SYN-O-001")
        self.assertEqual(stored[0]["meta"]["tags"], ("a",))
        with self.assertRaises(TypeError):
            stored[0]["external_id"] = "X"
        self.assertEqual(rows.rows_for_page("1"), ())
        self.assertEqual(rows.rows_for_page(0), ())
        self.assertEqual(rows.rows_for_page(2), ())
        self.assertNotIn("SYN-O-001", repr(rows))

    def test_c11_start_page_and_argument_validation(self):
        B = self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        for start_page in (True, "1", 0, 101):
            with self.subTest(start_page=start_page):
                result = self.collect(
                    run=run,
                    case_id="baseline",
                    clock=clock,
                    cancel=cancel,
                    record_scope=scope,
                    start_page=start_page,
                )
                self.assertEqual(result.status, "failed")
                self.assertEqual(result.error_code, "INVALID_COLLECTION_INPUT")
                self.assertEqual(result.run_id, run.run_id)
                self.assertEqual(result.orders, ())
                self.assertEqual(result.pages_observed, ())
        request = B.CollectionRequest(
            fixture_id="controlled-orders-v1",
            case_id="baseline",
            scope=scope,
            budget=self.make_budget(),
        )
        source_rows = B.SourceRows.from_pages(baseline_source_pages())
        for bad_kwargs in (
            {"run": object(), "request": request, "source_rows": source_rows, "clock": clock, "cancel": cancel},
            {"run": run, "request": object(), "source_rows": source_rows, "clock": clock, "cancel": cancel},
            {"run": run, "request": request, "source_rows": {}, "clock": clock, "cancel": cancel},
            {"run": run, "request": request, "source_rows": source_rows, "clock": object(), "cancel": cancel},
            {"run": run, "request": request, "source_rows": source_rows, "clock": clock, "cancel": object()},
        ):
            with self.subTest(bad_kwargs=list(bad_kwargs)):
                result = B.collect_bounded_orders(**bad_kwargs)
                self.assertEqual(result.status, "failed")
                self.assertEqual(result.error_code, "INVALID_COLLECTION_INPUT")
                self.assertEqual(result.orders, ())
                self.assertEqual(result.pages_observed, ())
        for bad_request in (
            B.CollectionRequest(
                fixture_id="other-fixture",
                case_id="baseline",
                scope=scope,
                budget=self.make_budget(),
            ),
            B.CollectionRequest(
                fixture_id="controlled-orders-v1",
                case_id="missing_required_field",
                scope=scope,
                budget=self.make_budget(),
            ),
        ):
            result = B.collect_bounded_orders(
                run=run,
                request=bad_request,
                source_rows=source_rows,
                clock=clock,
                cancel=cancel,
            )
            self.assertEqual(result.status, "failed")
            self.assertEqual(result.error_code, "INVALID_COLLECTION_INPUT")
            self.assertEqual(result.pages_observed, ())

    def test_c11_result_sealed_and_shape(self):
        B = self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="empty_page")
        result = self.collect(
            run=run,
            case_id="empty_page",
            source_pages={1: []},
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        with self.assertRaises(TypeError):
            B.CollectionResult()
        with self.assertRaises(TypeError):
            class Subclass(B.CollectionResult):
                pass
        for operation in (copy.copy, copy.deepcopy, pickle.dumps, json.dumps):
            with self.subTest(operation=operation):
                with self.assertRaises(TypeError):
                    operation(result)
        self.assertEqual(
            set(result.to_dict()),
            {
                "status",
                "error_code",
                "reason_code",
                "run_id",
                "orders",
                "pages_observed",
                "accepted_count",
                "field_issues",
            },
        )
        self.assertEqual(result.to_dict()["status"], "succeeded")
        self.assertEqual(result.to_dict()["pages_observed"], [1])
        self.assertEqual(result.to_dict()["field_issues"], [])
        self.assertEqual(json.loads(json.dumps(result.to_dict())), result.to_dict())
        self.assertNotIn("http://", repr(result))
        self.assertNotIn("SYN-", repr(result))
        self.assertNotIn("12.3", repr(result))


class C12StaticAndOwnershipTests(CollectionTestCase):
    def test_c12_static_imports_and_no_bypass_switches(self):
        B = self.bounded_module()
        source = inspect.getsource(B)
        tree = ast.parse(source)
        allowed_roots = {
            "__future__",
            "collections.abc",
            "dataclasses",
            "datetime",
            "decimal",
            "types",
            "typing",
            "uuid",
            "shadow_rpa.browser.boundary",
            "shadow_rpa.domain.common",
            "shadow_rpa.domain.orders",
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertIn(alias.name, allowed_roots)
            elif isinstance(node, ast.ImportFrom):
                self.assertIn(node.module, allowed_roots)
        for forbidden in (
            "allow_loopback",
            "mysql",
            "sqlite",
            "subprocess",
            "socket",
            "requests",
            "urllib",
            "eval(",
            "exec(",
        ):
            self.assertNotIn(forbidden, source)

    def test_c12_run_not_closed_by_collection(self):
        self.bounded_module()
        run, scope, clock, cancel = self.start_ok(case_id="baseline")
        result = self.collect(
            run=run,
            case_id="baseline",
            clock=clock,
            cancel=cancel,
            record_scope=scope,
        )
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(run.blocked_attempts, ())
        self.assertIsNotNone(run.page_url(page_index=1))
        cleanup = run.close()
        self.assertTrue(cleanup.closed)
        self.assertIsNone(run.page_url(page_index=1))


if __name__ == "__main__":
    unittest.main()
