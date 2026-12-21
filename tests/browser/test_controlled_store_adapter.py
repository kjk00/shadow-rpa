"""M1 controlled browser boundary behavior tests (B01-B07, B10, B12-B15).

Black-box tests for the frozen contract in docs/adr/0045-m1-browser-boundary-contract.md.
They must be executed inside the isolated Linux browser container described in
docs/adr/0047-m1-browser-isolated-environment.md (default Chromium sandbox +
loopback-only network namespace). Expectations are built from the fixed fixture
and ADR-0045, never from the implementation under test.

Before implementation exists these tests fail with an explicit missing-module
Red; environment/dependency failures must not be reported as business Red.
"""
from __future__ import annotations

import json
import socket
import threading
import time
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads(
    (ROOT / "docs/test-fixtures/controlled-browser-v1.json").read_text(encoding="utf-8")
)
IDENTITY = FIXTURE["identity"]
BASELINE_PARTITION = tuple(tuple(page) for page in FIXTURE["baseline"]["page_partition"])
CASES = {case["case_id"]: case for case in FIXTURE["cases"]}
FIXTURE_V2 = json.loads(
    (ROOT / "docs/test-fixtures/controlled-browser-v2.json").read_text(encoding="utf-8")
)
CASES_V2 = {case["case_id"]: case for case in FIXTURE_V2["cases"]}

try:
    from shadow_rpa.browser import boundary  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - Red phase path
    if exc.name in {"shadow_rpa.browser", "shadow_rpa.browser.boundary"}:
        boundary = None
    else:
        raise

MISSING_MESSAGE = (
    "RED: target module shadow_rpa.browser.boundary is not implemented; "
    "environment Ready is recorded in ADR-0047, implementation must follow ADR-0045"
)


class BoundaryTestCase(unittest.TestCase):
    def boundary(self):
        if boundary is None:
            self.fail(MISSING_MESSAGE)
        return boundary

    def make_scope(self, **overrides):
        B = self.boundary()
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

    def make_policy(self, **overrides):
        B = self.boundary()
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

    def start(self, *, fixture_id="controlled-orders-v1", case_id="baseline",
              host="127.0.0.1", scope=None, policy=None, clock=None, cancel=None):
        B = self.boundary()
        scope = scope if scope is not None else self.make_scope()
        policy = policy if policy is not None else self.make_policy()
        clock = clock if clock is not None else B.SystemBoundaryClock()
        cancel = cancel if cancel is not None else B.CancelSignal()
        result = B.start_boundary_run(
            fixture_id=fixture_id,
            case_id=case_id,
            host=host,
            scope=scope,
            policy=policy,
            clock=clock,
            cancel=cancel,
        )
        return result, scope

    def start_ok(self, **kwargs):
        result, scope = self.start(**kwargs)
        self.assertTrue(result.passed, f"start failed: {result.error_code!r}")
        self.assertIsNone(result.error_code)
        self.assertEqual(result.run_id, scope.run_id)
        run = result.take_run()
        self.assertIsNotNone(run)
        self.addCleanup(run.close)
        return result, scope, run

    def navigate_ok(self, run, page, page_index):
        result = run.navigate(page=page, target=run.page_url(page_index=page_index))
        self.assertTrue(result.passed, f"navigate failed: {result.error_code!r}")
        self.assertEqual(result.status, "navigated")
        self.assertIsNone(result.error_code)
        self.assertIsNone(result.category)
        self.assertEqual(result.run_id, run.run_id)
        self.assertEqual(result.page_index, page_index)
        return result


class B01HarnessLifecycleTests(BoundaryTestCase):
    def test_b01_start_navigate_close_ipv4_harness(self):
        result, scope, run = self.start_ok(host="127.0.0.1", case_id="baseline")
        self.assertEqual(run.run_id, scope.run_id)
        self.assertEqual(run.blocked_attempts, ())
        origin = run.origin
        self.assertTrue(origin.startswith("http://127.0.0.1:"), origin)
        port = int(origin.rsplit(":", 1)[1])
        self.assertGreaterEqual(port, 1)
        self.assertLessEqual(port, 65535)
        self.assertEqual(run.page_url(page_index=1), f"{origin}/orders?page=1")
        self.assertEqual(run.page_url(page_index=2), f"{origin}/orders?page=2")
        self.assertIsNone(run.page_url(page_index=0))
        self.assertIsNone(run.page_url(page_index=3))

        opened = run.open_page(page_index=1)
        self.assertTrue(opened.passed)
        self.assertIsNone(opened.error_code)
        self.assertIsNotNone(opened.page)
        self.navigate_ok(run, opened.page, 1)

        cleanup = run.close()
        self.assertTrue(cleanup.closed)
        self.assertIsNone(cleanup.error_code)
        self.assertEqual(cleanup.remaining, ())
        self.assertEqual(cleanup.run_id, scope.run_id)
        self.assertIsNone(run.page_url(page_index=1))
        self.assertEqual(run.close(), cleanup)
        self.assertIs(result.take_run(), run)
        # Listener must be gone after close.
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", port), timeout=0.5).close()


class B02IPv6HarnessTests(BoundaryTestCase):
    def test_b02_start_navigate_close_ipv6_harness(self):
        self.boundary()
        probe = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
        try:
            probe.bind(("::1", 0))
        except OSError:
            self.skipTest("IPv6 loopback unavailable in execution environment")
        finally:
            probe.close()

        result, scope, run = self.start_ok(host="::1", case_id="baseline")
        origin = run.origin
        self.assertTrue(origin.startswith("http://[::1]:"), origin)
        opened = run.open_page(page_index=1)
        self.assertTrue(opened.passed)
        self.navigate_ok(run, opened.page, 1)
        port = int(origin.rsplit(":", 1)[1])
        canonical_target = f"http://[0:0:0:0:0:0:0:1]:{port}/orders?page=1"
        canonical = run.navigate(page=opened.page, target=canonical_target)
        self.assertTrue(canonical.passed, canonical.error_code)
        self.assertEqual(canonical.status, "navigated")
        self.assertIsNone(canonical.category)
        cleanup = run.close()
        self.assertTrue(cleanup.closed)
        self.assertEqual(cleanup.remaining, ())
        self.assertEqual(cleanup.run_id, scope.run_id)


class B03BaselinePagesTests(BoundaryTestCase):
    def test_b03_two_pages_match_fixture_partition_and_end_flag(self):
        _, _, run = self.start_ok(case_id="baseline")
        page1 = run.open_page(page_index=1)
        self.assertTrue(page1.passed)
        self.navigate_ok(run, page1.page, 1)
        probe1 = run.probe(page=page1.page)
        self.assertTrue(probe1.passed, probe1.error_code)
        self.assertEqual(probe1.status, "rows")
        self.assertIsNone(probe1.error_code)
        self.assertIsNone(probe1.reason_code)
        self.assertEqual(probe1.session_state, "authenticated")
        self.assertIs(probe1.shop_matches, True)
        self.assertIs(probe1.load_complete, True)
        self.assertIs(probe1.structure_valid, True)
        self.assertIs(probe1.end_of_pages, False)
        self.assertIs(probe1.is_true_zero, False)
        self.assertEqual(probe1.rows, BASELINE_PARTITION[0])
        self.assertEqual(probe1.run_id, run.run_id)
        self.assertEqual(probe1.page_index, 1)

        page2 = run.open_page(page_index=2)
        self.assertTrue(page2.passed)
        self.navigate_ok(run, page2.page, 2)
        probe2 = run.probe(page=page2.page)
        self.assertTrue(probe2.passed, probe2.error_code)
        self.assertEqual(probe2.status, "rows")
        self.assertIs(probe2.end_of_pages, True)
        self.assertIs(probe2.is_true_zero, False)
        self.assertEqual(probe2.rows, BASELINE_PARTITION[1])
        self.assertEqual(probe2.page_index, 2)

    def test_b03_reopening_same_page_fails_without_handle(self):
        _, _, run = self.start_ok(case_id="baseline")
        first = run.open_page(page_index=1)
        self.assertTrue(first.passed)
        again = run.open_page(page_index=1)
        self.assertFalse(again.passed)
        self.assertEqual(again.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
        self.assertIsNone(again.page)


class B04IframeAndDelayedLoadTests(BoundaryTestCase):
    def test_b04_iframe_rows_read_from_same_origin_iframe(self):
        case = CASES["iframe_rows"]
        _, _, run = self.start_ok(case_id="iframe_rows")
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        probe = run.probe(page=page.page)
        self.assertTrue(probe.passed, probe.error_code)
        self.assertEqual(probe.status, "rows")
        self.assertEqual(probe.rows, tuple(case["expected_external_ids"]))
        self.assertIs(probe.end_of_pages, True)
        self.assertIs(probe.is_true_zero, False)

    def test_b04_delayed_load_waits_for_rows(self):
        case = CASES["delayed_load"]
        _, _, run = self.start_ok(
            case_id="delayed_load",
            policy=self.make_policy(max_load_wait_ms=3000, max_probe_ms=5000),
        )
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        probe = run.probe(page=page.page)
        self.assertTrue(probe.passed, probe.error_code)
        self.assertEqual(probe.status, "rows")
        self.assertIs(probe.load_complete, True)
        self.assertEqual(probe.rows, tuple(case["expected_external_ids"]))
        self.assertIs(probe.is_true_zero, False)

    def test_b04_delayed_load_timeout_is_not_true_zero(self):
        case = CASES["delayed_load"]
        timeout = max(1, int(case["rows_visible_after_ms"]) // 2)
        _, _, run = self.start_ok(
            case_id="delayed_load",
            policy=self.make_policy(max_load_wait_ms=timeout, max_probe_ms=3000),
        )
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        probe = run.probe(page=page.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "rejected")
        self.assertEqual(probe.error_code, "BOUNDARY_TIME_BUDGET_EXCEEDED")
        self.assertIs(probe.load_complete, False)
        self.assertIs(probe.structure_valid, True)
        self.assertIs(probe.is_true_zero, False)
        self.assertEqual(probe.rows, ())


class B05TrueZeroTests(BoundaryTestCase):
    def test_b05_empty_page_is_true_zero_only_when_fully_qualified(self):
        _, _, run = self.start_ok(case_id="empty_page")
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        probe = run.probe(page=page.page)
        self.assertTrue(probe.passed, probe.error_code)
        self.assertEqual(probe.status, "true_zero")
        self.assertIsNone(probe.error_code)
        self.assertEqual(probe.session_state, "authenticated")
        self.assertIs(probe.shop_matches, True)
        self.assertIs(probe.load_complete, True)
        self.assertIs(probe.structure_valid, True)
        self.assertIs(probe.end_of_pages, True)
        self.assertIs(probe.is_true_zero, True)
        self.assertEqual(probe.rows, ())

    def test_b05_unloaded_or_failed_page_is_not_true_zero(self):
        _, _, run = self.start_ok(case_id="empty_page")
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        before_navigation = run.probe(page=page.page)
        self.assertFalse(before_navigation.passed)
        self.assertEqual(before_navigation.status, "rejected")
        self.assertEqual(before_navigation.error_code, "NAVIGATION_FAILED")
        self.assertIs(before_navigation.is_true_zero, False)
        self.assertEqual(before_navigation.rows, ())


class B06SessionAndShopIdentityTests(BoundaryTestCase):
    def test_b06_session_invalid_waiting_human_login(self):
        case = CASES["session_invalid"]
        _, _, run = self.start_ok(case_id="session_invalid")
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        probe = run.probe(page=page.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "waiting_human")
        self.assertIsNone(probe.error_code)
        self.assertEqual(probe.reason_code, case["expected_dsl_reason_code"])
        self.assertEqual(probe.session_state, "expired")
        self.assertIsNone(probe.shop_matches)
        self.assertIs(probe.load_complete, False)
        self.assertIs(probe.structure_valid, False)
        self.assertIsNone(probe.end_of_pages)
        self.assertIs(probe.is_true_zero, False)
        self.assertEqual(probe.rows, ())

    def test_b06_shop_identity_mismatch_rejected(self):
        scope = self.make_scope(shop_external_id="SYN-SHOP-OTHER")
        _, _, run = self.start_ok(case_id="baseline", scope=scope)
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        probe = run.probe(page=page.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "rejected")
        self.assertEqual(probe.error_code, "SHOP_IDENTITY_MISMATCH")
        self.assertEqual(probe.session_state, "authenticated")
        self.assertIs(probe.shop_matches, False)
        self.assertIs(probe.load_complete, False)
        self.assertIs(probe.structure_valid, False)
        self.assertIs(probe.is_true_zero, False)
        self.assertEqual(probe.rows, ())


class B07SelectorDriftTests(BoundaryTestCase):
    def test_b07_selector_drift_reports_structure_error(self):
        case = CASES["selector_drift"]
        _, _, run = self.start_ok(case_id="selector_drift")
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        probe = run.probe(page=page.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "rejected")
        self.assertEqual(probe.error_code, case["expected_error_code"])
        self.assertEqual(probe.session_state, "authenticated")
        self.assertIs(probe.shop_matches, True)
        self.assertIs(probe.load_complete, False)
        self.assertIs(probe.structure_valid, False)
        self.assertIsNone(probe.end_of_pages)
        self.assertIs(probe.is_true_zero, False)
        self.assertEqual(probe.rows, ())


class B10RedirectAndDownloadTests(BoundaryTestCase):
    def test_b10_external_redirect_blocked_without_following(self):
        case = CASES["blocked_external_egress"]
        _, _, run = self.start_ok(case_id="blocked_external_egress")
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        result = run.navigate(page=page.page, target=run.page_url(page_index=1))
        self.assertFalse(result.passed)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.error_code, case["expected_error_code"])
        self.assertEqual(result.category, "redirect")
        self.assertEqual(result.page_index, 1)
        attempts = run.blocked_attempts
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0].phase, "request_admission")
        self.assertEqual(attempts[0].category, "redirect")
        self.assertEqual(attempts[0].run_id, run.run_id)
        self.assertEqual(attempts[0].page_index, 1)
        probe = run.probe(page=page.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "rejected")
        self.assertEqual(probe.error_code, "NAVIGATION_FAILED")
        self.assertIs(probe.is_true_zero, False)
        self.assertEqual(probe.rows, ())


class B12RunIsolationTests(BoundaryTestCase):
    def test_b12_runs_have_independent_origin_profile_and_lifecycle(self):
        _, scope_a, run_a = self.start_ok(case_id="baseline")
        _, scope_b, run_b = self.start_ok(case_id="baseline")
        self.assertNotEqual(scope_a.run_id, scope_b.run_id)
        self.assertNotEqual(run_a.origin, run_b.origin)

        page_a = run_a.open_page(page_index=1)
        page_b = run_b.open_page(page_index=1)
        self.assertTrue(page_a.passed)
        self.assertTrue(page_b.passed)
        self.assertNotEqual(page_a.page, page_b.page)
        self.assertNotEqual(hash(page_a.page), hash(page_b.page))
        self.navigate_ok(run_a, page_a.page, 1)
        self.navigate_ok(run_b, page_b.page, 1)

        cleanup_a = run_a.close()
        self.assertTrue(cleanup_a.closed)
        self.assertIsNone(run_a.page_url(page_index=1))
        self.assertEqual(run_b.page_url(page_index=1), f"{run_b.origin}/orders?page=1")
        probe_b = run_b.probe(page=page_b.page)
        self.assertTrue(probe_b.passed, probe_b.error_code)
        self.assertEqual(probe_b.rows, BASELINE_PARTITION[0])
        cleanup_b = run_b.close()
        self.assertTrue(cleanup_b.closed)
        self.assertEqual(cleanup_b.remaining, ())

    def test_b12_cross_run_handle_is_rejected(self):
        _, _, run_a = self.start_ok(case_id="baseline")
        _, _, run_b = self.start_ok(case_id="baseline")
        page_b = run_b.open_page(page_index=1)
        self.assertTrue(page_b.passed)
        navigate = run_a.navigate(page=page_b.page, target=run_a.page_url(page_index=1))
        self.assertFalse(navigate.passed)
        self.assertEqual(navigate.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
        self.assertIsNone(navigate.page_index)
        probe = run_a.probe(page=page_b.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "rejected")
        self.assertEqual(probe.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
        self.assertIsNone(probe.page_index)
        self.assertEqual(probe.rows, ())

    def test_b12_active_run_id_must_be_unique_but_reusable_after_close(self):
        scope = self.make_scope()
        result1, _ = self.start(case_id="baseline", scope=scope)
        self.assertTrue(result1.passed)
        run1 = result1.take_run()
        self.addCleanup(run1.close)
        conflict, _ = self.start(case_id="baseline", scope=scope)
        self.assertFalse(conflict.passed)
        self.assertEqual(conflict.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
        self.assertIsNone(conflict.run_id)
        self.assertTrue(conflict.cleanup.closed)
        self.assertEqual(conflict.cleanup.remaining, ())
        old_handle = run1.open_page(page_index=1).page
        self.assertTrue(run1.close().closed)

        result2, _ = self.start(case_id="baseline", scope=scope)
        self.assertTrue(result2.passed)
        run2 = result2.take_run()
        self.addCleanup(run2.close)
        self.assertIsNot(run2, run1)
        navigate = run2.navigate(page=old_handle, target=run2.page_url(page_index=1))
        self.assertFalse(navigate.passed)
        self.assertEqual(navigate.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")


class B13BudgetAndInterruptTests(BoundaryTestCase):
    def test_b13_manual_clock_and_cancel_signal_are_thread_safe(self):
        B = self.boundary()
        clock = B.ManualBoundaryClock(initial_ms=0)
        self.assertEqual(clock.monotonic_ms(), 0)
        with self.assertRaises(TypeError):
            B.ManualBoundaryClock(initial_ms=True)
        with self.assertRaises(TypeError):
            clock.advance_ms(delta_ms=True)
        with self.assertRaises(ValueError):
            clock.advance_ms(delta_ms=-1)

        def advance():
            for _ in range(100):
                clock.advance_ms(delta_ms=1)

        threads = [threading.Thread(target=advance) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5)
        self.assertEqual(clock.monotonic_ms(), 800)

        cancel = B.CancelSignal()
        self.assertFalse(cancel.is_cancelled())
        cancel.cancel()
        cancel.cancel()
        self.assertTrue(cancel.is_cancelled())
        cancel2 = B.CancelSignal()

        def trigger():
            cancel2.cancel()

        threads = [threading.Thread(target=trigger) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5)
        self.assertTrue(cancel2.is_cancelled())

    def test_b13_page_budget_and_strict_total_time_boundary(self):
        B = self.boundary()
        clock = B.ManualBoundaryClock(initial_ms=0)
        policy = self.make_policy(max_pages=1, max_total_ms=1000)
        result, _, run = self.start_ok(case_id="baseline", policy=policy, clock=clock)
        self.assertTrue(result.passed)
        first = run.open_page(page_index=1)
        self.assertTrue(first.passed)
        second = run.open_page(page_index=2)
        self.assertFalse(second.passed)
        self.assertEqual(second.error_code, "BOUNDARY_PAGE_BUDGET_EXCEEDED")
        self.assertIsNone(second.page)

        # Separate run for the strict '>' total time boundary.
        clock2 = B.ManualBoundaryClock(initial_ms=0)
        policy2 = self.make_policy(max_pages=2, max_total_ms=1000)
        _, _, run2 = self.start_ok(case_id="baseline", policy=policy2, clock=clock2)
        clock2.advance_ms(delta_ms=1000)
        at_boundary = run2.open_page(page_index=1)
        self.assertTrue(at_boundary.passed, at_boundary.error_code)
        clock2.advance_ms(delta_ms=1)
        over_boundary = run2.open_page(page_index=2)
        self.assertFalse(over_boundary.passed)
        self.assertEqual(over_boundary.error_code, "BOUNDARY_TIME_BUDGET_EXCEEDED")

    def test_b13_pre_cancelled_start_and_cancel_during_probe_wait(self):
        B = self.boundary()
        cancel = B.CancelSignal()
        cancel.cancel()
        result, scope = self.start(case_id="baseline", cancel=cancel)
        self.assertFalse(result.passed)
        self.assertEqual(result.error_code, "BOUNDARY_CANCELLED")
        self.assertEqual(result.run_id, scope.run_id)
        self.assertIsNone(result.take_run())
        self.assertTrue(result.cleanup.closed)
        self.assertEqual(result.cleanup.remaining, ())
        self.assertEqual(result.cleanup.run_id, scope.run_id)

        cancel2 = B.CancelSignal()
        policy = self.make_policy(max_load_wait_ms=5000, max_probe_ms=5000, max_total_ms=30000)
        _, _, run = self.start_ok(case_id="delayed_load", policy=policy, cancel=cancel2)
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        timer = threading.Timer(0.05, cancel2.cancel)
        timer.start()
        try:
            probe = run.probe(page=page.page)
        finally:
            timer.cancel()
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "rejected")
        self.assertEqual(probe.error_code, "BOUNDARY_CANCELLED")
        self.assertIs(probe.is_true_zero, False)
        self.assertEqual(probe.rows, ())
        # Cancellation is sticky for later non-close operations.
        again = run.open_page(page_index=2)
        self.assertFalse(again.passed)
        self.assertEqual(again.error_code, "BOUNDARY_CANCELLED")

    def test_b13_navigation_time_budget_priority_and_open_page_post_check(self):
        B = self.boundary()
        clock = B.ManualBoundaryClock(initial_ms=0)
        policy = self.make_policy(
            max_navigation_ms=1000, max_total_ms=30000,
        )
        _, _, run = self.start_ok(
            case_id="blocked_external_egress", policy=policy, clock=clock,
        )
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed, page.error_code)
        timer = threading.Timer(0.005, lambda: clock.advance_ms(delta_ms=2000))
        timer.start()
        try:
            result = run.navigate(page=page.page, target=run.page_url(page_index=1))
        finally:
            timer.cancel()
        self.assertFalse(result.passed)
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "BOUNDARY_TIME_BUDGET_EXCEEDED")
        self.assertIsNone(result.category)
        # The navigation executed and recorded the redirect attempt before the
        # post-operation time budget check won.
        self.assertEqual(len(run.blocked_attempts), 1)
        self.assertEqual(run.blocked_attempts[0].category, "redirect")

    def test_b13_open_page_post_operation_time_check(self):
        B = self.boundary()
        clock = B.ManualBoundaryClock(initial_ms=0)
        policy = self.make_policy(max_total_ms=1000)
        _, _, run = self.start_ok(case_id="baseline", policy=policy, clock=clock)
        timer = threading.Timer(0.002, lambda: clock.advance_ms(delta_ms=1001))
        timer.start()
        try:
            opened = run.open_page(page_index=1)
        finally:
            timer.cancel()
        self.assertFalse(opened.passed)
        self.assertEqual(opened.error_code, "BOUNDARY_TIME_BUDGET_EXCEEDED")
        self.assertIsNone(opened.page)

    def test_b13_max_browser_processes_policy_range(self):
        _, _, run = self.start_ok(
            case_id="baseline",
            policy=self.make_policy(max_browser_processes=1),
        )
        self.assertTrue(run.close().closed)
        _, _, run8 = self.start_ok(
            case_id="baseline",
            policy=self.make_policy(max_browser_processes=8),
        )
        self.assertTrue(run8.close().closed)


class B14StartValidationAndClosedStateTests(BoundaryTestCase):
    def test_b14_invalid_inputs_and_policies_fail_before_resources(self):
        B = self.boundary()
        scope = self.make_scope()
        policy = self.make_policy()
        clock = B.SystemBoundaryClock()
        cancel = B.CancelSignal()

        bad_scope, _ = self.start(scope={"run_id": scope.run_id})
        self.assertFalse(bad_scope.passed)
        self.assertEqual(bad_scope.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
        self.assertIsNone(bad_scope.run_id)
        self.assertEqual(bad_scope.cleanup.closed, True)
        self.assertEqual(bad_scope.cleanup.remaining, ())

        for overrides in (
            {"tenant_id": 123},
            {"run_id": "NOT-A-UUID"},
            {"platform": " padded "},
            {"shop_external_id": ""},
            {"platform": "x" * 129},
        ):
            with self.subTest(scope=overrides):
                result, _ = self.start(scope=self.make_scope(**overrides))
                self.assertFalse(result.passed)
                self.assertEqual(result.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
                self.assertIsNone(result.run_id)

        for overrides in (
            {"max_pages": 0},
            {"max_pages": 101},
            {"max_pages": True},
            {"max_pages": 1.0},
            {"max_startup_ms": 0},
            {"max_navigation_ms": 60001},
            {"max_load_wait_ms": 30001},
            {"max_probe_ms": 0},
            {"max_total_ms": 300001},
            {"max_cleanup_ms": 0},
            {"max_browser_processes": 0},
            {"max_browser_processes": 9},
        ):
            with self.subTest(policy=overrides):
                result, _ = self.start(scope=self.make_scope(), policy=self.make_policy(**overrides))
                self.assertFalse(result.passed)
                self.assertEqual(result.error_code, "INVALID_BOUNDARY_POLICY")
                self.assertIsNone(result.run_id)

        result, _ = self.start(fixture_id="other-fixture")
        self.assertEqual(result.error_code, "FIXTURE_CASE_UNKNOWN")
        self.assertIsNone(result.run_id)
        for case_id in (
            "missing_required_field",
            "duplicate_external_id",
            "invalid_money_precision",
            "loopback_denied_by_standard_and_production_policy",
            "loopback_allowance_cannot_be_enabled_by_input",
        ):
            with self.subTest(case_id=case_id):
                result, _ = self.start(case_id=case_id)
                self.assertEqual(result.error_code, "FIXTURE_CASE_UNKNOWN")
                self.assertIsNone(result.run_id)
                self.assertEqual(result.cleanup.closed, True)

        result, _ = self.start(host="localhost")
        self.assertEqual(result.error_code, "HARNESS_HOST_UNSUPPORTED")
        self.assertIsNone(result.run_id)

        result, _ = self.start(clock=object())
        self.assertEqual(result.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
        self.assertIsNone(result.run_id)

        with self.assertRaises(TypeError):
            B.start_boundary_run(
                fixture_id="controlled-orders-v1",
                case_id="baseline",
                host="127.0.0.1",
                scope=scope,
                policy=policy,
                clock=clock,
                cancel=cancel,
                allow_loopback=True,
            )

    def test_b14_result_and_run_types_are_not_constructible(self):
        B = self.boundary()
        for name in (
            "BoundaryStartResult", "BoundaryRun", "PageHandle", "PageOpenResult",
            "NavigationResult", "PageProbe", "CleanupResult", "BlockedAttempt",
            "NetworkTargetDecision",
        ):
            with self.subTest(name=name):
                cls = getattr(B, name)
                with self.assertRaises(TypeError):
                    cls()
                with self.assertRaises(TypeError):
                    cls(run_id="x")
        self.assertEqual(
            set(B.__all__),
            {
                "start_boundary_run", "check_network_target", "BoundaryScope",
                "BoundaryPolicy", "SystemBoundaryClock", "ManualBoundaryClock",
                "CancelSignal", "BoundaryStartResult", "BoundaryRun", "PageHandle",
                "PageOpenResult", "NavigationResult", "PageProbe", "CleanupResult",
                "BlockedAttempt", "NetworkTargetDecision",
            },
        )

    def test_b14_sealed_types_reject_copy_deepcopy_and_pickle(self):
        import copy
        import pickle
        B = self.boundary()

        def assert_sealed(value):
            for label, operation in (
                ("copy", lambda v: copy.copy(v)),
                ("deepcopy", lambda v: copy.deepcopy(v)),
                ("pickle", lambda v: pickle.loads(pickle.dumps(v))),
            ):
                with self.subTest(type=type(value).__name__, operation=label):
                    with self.assertRaises(TypeError):
                        operation(value)

        decision = B.check_network_target(mode="ordinary", target="https://example.com/")
        result, _, run = self.start_ok(case_id="baseline")
        opened = run.open_page(page_index=1)
        self.assertTrue(opened.passed)
        navigated = run.navigate(page=opened.page, target=run.page_url(page_index=1))
        self.assertTrue(navigated.passed, navigated.error_code)
        probed = run.probe(page=opened.page)
        self.assertTrue(probed.passed, probed.error_code)
        blocked = run.navigate(page=opened.page, target="http://blocked.invalid/x")
        self.assertFalse(blocked.passed)
        cleanup = run.close()
        self.assertTrue(cleanup.closed)
        values = [
            decision, result, run, opened.page, opened, navigated, probed,
            blocked, cleanup,
        ]
        attempts = run.blocked_attempts
        self.assertTrue(attempts)
        values.append(attempts[0])
        for value in values:
            assert_sealed(value)

    def test_b14_closed_run_state_matrix(self):
        _, _, run = self.start_ok(case_id="baseline")
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        cleanup = run.close()
        self.assertTrue(cleanup.closed)

        opened = run.open_page(page_index=2)
        self.assertFalse(opened.passed)
        self.assertEqual(opened.error_code, "BOUNDARY_RUN_CLOSED")
        self.assertIsNone(opened.page)
        navigated = run.navigate(page=page.page, target=f"{run.origin}/orders?page=1")
        self.assertFalse(navigated.passed)
        self.assertEqual(navigated.status, "failed")
        self.assertEqual(navigated.error_code, "BOUNDARY_RUN_CLOSED")
        self.assertIsNone(navigated.category)
        self.assertEqual(navigated.page_index, 1)
        probed = run.probe(page=page.page)
        self.assertFalse(probed.passed)
        self.assertEqual(probed.status, "rejected")
        self.assertEqual(probed.error_code, "BOUNDARY_RUN_CLOSED")
        self.assertEqual(probed.rows, ())
        self.assertIsNone(run.page_url(page_index=1))
        self.assertEqual(run.run_id, page.page.run_id)
        self.assertEqual(run.blocked_attempts, ())
        self.assertEqual(run.close(), cleanup)

    def test_b14_invalid_handle_and_navigation_input_mapping(self):
        B = self.boundary()
        _, _, run = self.start_ok(case_id="baseline")
        for page_index in (0, 3, True, "1"):
            with self.subTest(page_index=page_index):
                opened = run.open_page(page_index=page_index)
                self.assertFalse(opened.passed)
                self.assertEqual(opened.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
                self.assertIsNone(opened.page)
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        for target in ("", "http://127.0.0.1:1/x" + "\x00", "x" * 2049):
            with self.subTest(target=target[:30]):
                navigated = run.navigate(page=page.page, target=target)
                self.assertFalse(navigated.passed)
                self.assertEqual(navigated.status, "failed")
                self.assertEqual(navigated.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
                self.assertIsNone(navigated.category)
        self.assertEqual(run.blocked_attempts, ())


class B15RedactionTests(BoundaryTestCase):
    def test_b15_results_do_not_leak_urls_paths_or_raw_content(self):
        _, _, run = self.start_ok(case_id="baseline")
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        probe = run.probe(page=page.page)
        self.assertTrue(probe.passed, probe.error_code)
        blocked = run.navigate(
            page=page.page,
            target="http://secret.invalid/orders?page=1",
        )
        self.assertFalse(blocked.passed)
        self.assertEqual(blocked.error_code, "NETWORK_TARGET_BLOCKED")
        self.assertEqual(blocked.category, "non_loopback_host")
        cleanup = run.close()
        self.assertTrue(cleanup.closed)

        origin = run.origin
        url = f"{origin}/orders?page=1"
        for value in (
            run, page.page, page, probe, blocked, cleanup,
            run.blocked_attempts[0], run.blocked_attempts,
        ):
            text = repr(value) + " " + str(value)
            self.assertNotIn(origin, text)
            self.assertNotIn(url, text)
            self.assertNotIn("secret.invalid", text)
            self.assertNotIn("/orders?page", text)
            self.assertNotIn("<html", text)
            self.assertNotIn("profile", text.lower())
            self.assertNotIn("/tmp/", text)
        self.assertNotIn(origin, repr(run))
        self.assertNotIn(origin, repr(page.page))



class B07MissingEndFlagV2Tests(BoundaryTestCase):
    def test_b07_v2_missing_end_flag_is_structure_error_not_true_zero(self):
        case = CASES_V2["missing_end_flag"]
        _, _, run = self.start_ok(
            fixture_id="controlled-orders-v2", case_id="missing_end_flag"
        )
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        self.navigate_ok(run, page.page, 1)
        probe = run.probe(page=page.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "rejected")
        self.assertEqual(probe.error_code, case["expected_error_code"])
        self.assertEqual(probe.session_state, "authenticated")
        self.assertIs(probe.shop_matches, True)
        self.assertIs(probe.load_complete, False)
        self.assertIs(probe.structure_valid, False)
        self.assertIsNone(probe.end_of_pages)
        self.assertIs(probe.is_true_zero, False)
        self.assertEqual(probe.rows, ())


class B10RedirectDownloadPopupV2Tests(BoundaryTestCase):
    def test_b10_v2_download_attempt_blocked_without_writing_file(self):
        case = CASES_V2["download_attempt"]
        _, _, run = self.start_ok(
            fixture_id="controlled-orders-v2", case_id="download_attempt"
        )
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        result = run.navigate(page=page.page, target=run.page_url(page_index=1))
        self.assertFalse(result.passed)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.error_code, case["expected_error_code"])
        self.assertEqual(result.category, case["expected_category"])
        self.assertEqual(result.page_index, 1)
        self.assertEqual(
            [(item.phase, item.category) for item in run.blocked_attempts],
            [(item["phase"], item["category"]) for item in case["expected_blocked_attempts"]],
        )
        for item in run.blocked_attempts:
            self.assertEqual(item.run_id, run.run_id)
            self.assertEqual(item.page_index, 1)
        probe = run.probe(page=page.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "rejected")
        self.assertEqual(probe.error_code, "NAVIGATION_FAILED")
        self.assertEqual(probe.rows, ())
        self.assertIs(probe.is_true_zero, False)

    def test_b10_v2_popup_attempt_blocked_without_escaping_scope(self):
        case = CASES_V2["popup_attempt"]
        _, _, run = self.start_ok(
            fixture_id="controlled-orders-v2", case_id="popup_attempt"
        )
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        result = run.navigate(page=page.page, target=run.page_url(page_index=1))
        self.assertFalse(result.passed)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.error_code, case["expected_error_code"])
        self.assertEqual(result.category, case["expected_category"])
        self.assertEqual(
            [(item.phase, item.category) for item in run.blocked_attempts],
            [(item["phase"], item["category"]) for item in case["expected_blocked_attempts"]],
        )
        probe = run.probe(page=page.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "rejected")
        self.assertEqual(probe.error_code, "NAVIGATION_FAILED")
        self.assertEqual(probe.rows, ())


class B13FaultProcessLimitV2Tests(BoundaryTestCase):
    def faults(self):
        self.boundary()
        try:
            from shadow_rpa.browser import _faults  # type: ignore
        except ModuleNotFoundError:
            self.fail(
                "RED: missing test fault injection seam shadow_rpa.browser._faults (ADR-0048)"
            )
        return _faults

    def test_b13_v2_max_browser_processes_rejection_is_deterministic(self):
        faults = self.faults()
        self.addCleanup(faults.clear_faults)
        faults.arm_fault("live_browser_instances", count=1)
        result, scope = self.start(
            case_id="baseline",
            policy=self.make_policy(max_browser_processes=1),
        )
        self.assertFalse(result.passed)
        self.assertEqual(result.error_code, "BOUNDARY_RESOURCE_BUDGET_EXCEEDED")
        self.assertEqual(result.run_id, scope.run_id)
        self.assertIsNone(result.take_run())
        self.assertTrue(result.cleanup.closed)
        self.assertIsNone(result.cleanup.error_code)
        self.assertEqual(result.cleanup.remaining, ())
        self.assertEqual(result.cleanup.run_id, scope.run_id)


class B14FaultInjectionV2Tests(BoundaryTestCase):
    def faults(self):
        self.boundary()
        try:
            from shadow_rpa.browser import _faults  # type: ignore
        except ModuleNotFoundError:
            self.fail(
                "RED: missing test fault injection seam shadow_rpa.browser._faults (ADR-0048)"
            )
        return _faults

    def test_b14_v2_harness_bind_failure_reports_and_cleans_up(self):
        faults = self.faults()
        self.addCleanup(faults.clear_faults)
        faults.arm_fault("harness_bind_failure")
        result, scope = self.start(case_id="baseline")
        self.assertFalse(result.passed)
        self.assertEqual(result.error_code, "HARNESS_START_FAILED")
        self.assertEqual(result.run_id, scope.run_id)
        self.assertIsNone(result.take_run())
        self.assertTrue(result.cleanup.closed)
        self.assertIsNone(result.cleanup.error_code)
        self.assertEqual(result.cleanup.remaining, ())
        self.assertEqual(result.cleanup.run_id, scope.run_id)

    def test_b14_v2_browser_launch_failure_reports_and_cleans_up(self):
        faults = self.faults()
        self.addCleanup(faults.clear_faults)
        faults.arm_fault("browser_launch_failure")
        result, scope = self.start(case_id="baseline")
        self.assertFalse(result.passed)
        self.assertEqual(result.error_code, "BROWSER_LAUNCH_FAILED")
        self.assertEqual(result.run_id, scope.run_id)
        self.assertIsNone(result.take_run())
        self.assertTrue(result.cleanup.closed)
        self.assertIsNone(result.cleanup.error_code)
        self.assertEqual(result.cleanup.remaining, ())
        self.assertEqual(result.cleanup.run_id, scope.run_id)

    def test_b14_v2_cleanup_partial_temp_profile_is_incomplete_and_idempotent(self):
        faults = self.faults()
        self.addCleanup(faults.clear_faults)
        faults.arm_fault("cleanup_partial_temp_profile")
        _, scope, run = self.start_ok(case_id="baseline")
        cleanup = run.close()
        self.assertFalse(cleanup.closed)
        self.assertEqual(cleanup.error_code, "CLEANUP_INCOMPLETE")
        self.assertEqual(cleanup.remaining, ("temp_profile",))
        self.assertEqual(cleanup.run_id, scope.run_id)
        self.assertEqual(run.close(), cleanup)

    def test_b14_v2_cleanup_clock_invalid_stops_cleanup_and_reports_remaining(self):
        faults = self.faults()
        self.addCleanup(faults.clear_faults)
        faults.arm_fault("cleanup_clock_invalid")
        _, scope, run = self.start_ok(case_id="baseline")
        cleanup = run.close()
        self.assertFalse(cleanup.closed)
        self.assertEqual(cleanup.error_code, "CLEANUP_INCOMPLETE")
        self.assertEqual(
            cleanup.remaining,
            ("browser_process", "fixture_listener", "temp_profile"),
        )
        self.assertEqual(cleanup.run_id, scope.run_id)
        self.assertEqual(run.close(), cleanup)



if __name__ == "__main__":
    unittest.main()
