"""M1 restricted execution network boundary behavior tests (B08, B09, B11).

Black-box tests for docs/adr/0045-m1-browser-boundary-contract.md sections 5 and 9.
Run inside the isolated Linux browser container (ADR-0047). Expectations come
from the fixed fixture and ADR-0045, not from the implementation under test.
"""
from __future__ import annotations

import dataclasses
import inspect
import json
import socket
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads(
    (ROOT / "docs/test-fixtures/controlled-browser-v1.json").read_text(encoding="utf-8")
)
IDENTITY = FIXTURE["identity"]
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


class NetworkBoundaryTestCase(unittest.TestCase):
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

    def start_ok(self, *, fixture_id="controlled-orders-v1", case_id="baseline", host="127.0.0.1"):
        B = self.boundary()
        scope = self.make_scope()
        result = B.start_boundary_run(
            fixture_id=fixture_id,
            case_id=case_id,
            host=host,
            scope=scope,
            policy=self.make_policy(),
            clock=B.SystemBoundaryClock(),
            cancel=B.CancelSignal(),
        )
        self.assertTrue(result.passed, f"start failed: {result.error_code!r}")
        run = result.take_run()
        self.assertIsNotNone(run)
        self.addCleanup(run.close)
        return run


class B08ExternalEgressTests(NetworkBoundaryTestCase):
    def test_b08_blocked_external_egress_redirect_is_recorded(self):
        case = CASES["blocked_external_egress"]
        run = self.start_ok(case_id="blocked_external_egress")
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        result = run.navigate(page=page.page, target=run.page_url(page_index=1))
        self.assertFalse(result.passed)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.error_code, case["expected_error_code"])
        self.assertEqual(result.category, "redirect")
        self.assertEqual(result.run_id, run.run_id)
        self.assertEqual(result.page_index, 1)
        attempts = run.blocked_attempts
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0].phase, "request_admission")
        self.assertEqual(attempts[0].category, "redirect")
        self.assertEqual(attempts[0].run_id, run.run_id)
        self.assertEqual(attempts[0].page_index, 1)
        # No page content was accepted as a successful navigation.
        probe = run.probe(page=page.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.error_code, "NAVIGATION_FAILED")
        self.assertEqual(probe.rows, ())
        self.assertIs(probe.is_true_zero, False)


class B09TargetAdmissionTests(NetworkBoundaryTestCase):
    def test_b09_check_network_target_fixed_vectors(self):
        B = self.boundary()
        vectors = [
            ("ordinary", "http://LOCALHOST/", False, "NETWORK_TARGET_BLOCKED", "localhost_hostname"),
            ("ordinary", "http://localhost./", False, "NETWORK_TARGET_BLOCKED", "ambiguous_host"),
            ("ordinary", "https://xn--bcher-kva.example/", False, "NETWORK_TARGET_BLOCKED", "ambiguous_host"),
            ("ordinary", "http://[::1]/", False, "NETWORK_TARGET_BLOCKED", "loopback_forbidden"),
            ("ordinary", "http://[::ffff:127.0.0.1]/", False, "NETWORK_TARGET_BLOCKED", "loopback_forbidden"),
            ("ordinary", "http://[::ffff:10.0.0.1]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[::ffff:169.254.169.254]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[fe80::1]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[2001:db8::1]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[2002:0a00:0001::]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[2001::1]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[64:ff9b::a00:1]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[::]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[fc00::1]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[ff02::1]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "https://[2001:4860:4860::8888]/", True, None, None),
            ("production", "https://[2001:4860:4860::8888]/", True, None, None),
            ("production", "http://[2001:4860:4860::8888]/", False, "NETWORK_TARGET_BLOCKED", "plain_http_forbidden"),
            ("ordinary", "http://10.0.0.1/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://169.254.169.254/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://192.168.1.1/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://192.0.0.9/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://192.88.99.1/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[2001:1::1]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[2001:20::1]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://[2620:4f:8000::1]/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://0.0.0.0/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://255.255.255.255/", False, "NETWORK_TARGET_BLOCKED", "non_public_address"),
            ("ordinary", "http://127.0.0.1/", False, "NETWORK_TARGET_BLOCKED", "loopback_forbidden"),
            ("ordinary", "ftp://example.com/", False, "NETWORK_TARGET_BLOCKED", "wrong_scheme"),
            ("ordinary", "ws://example.com/", False, "NETWORK_TARGET_BLOCKED", "wrong_scheme"),
            ("ordinary", "http:///orders", False, "NETWORK_TARGET_BLOCKED", "missing_host"),
            ("ordinary", "http://user@example.com/", False, "NETWORK_TARGET_BLOCKED", "userinfo_present"),
            ("ordinary", "http://0x7f000001/", False, "NETWORK_TARGET_BLOCKED", "ambiguous_host"),
            ("ordinary", "http://0177.0.0.1/", False, "NETWORK_TARGET_BLOCKED", "ambiguous_host"),
            ("ordinary", "http://2130706433/", False, "NETWORK_TARGET_BLOCKED", "ambiguous_host"),
            ("ordinary", "http://127.1/", False, "NETWORK_TARGET_BLOCKED", "ambiguous_host"),
            ("ordinary", "http://127.0.0.01/", False, "NETWORK_TARGET_BLOCKED", "ambiguous_host"),
            ("ordinary", "http://example.com:0/", False, "NETWORK_TARGET_BLOCKED", "wrong_port"),
            ("ordinary", "http://example.com:65536/", False, "NETWORK_TARGET_BLOCKED", "wrong_port"),
            ("ordinary", "http://example.com:abc/", False, "NETWORK_TARGET_BLOCKED", "wrong_port"),
            ("ordinary", "http://exa mple.com/", False, "NETWORK_TARGET_BLOCKED", "ambiguous_host"),
            ("ordinary", "http://example.com/%2f/", True, None, None),
            ("ordinary", "http://example.com/", True, None, None),
            ("ordinary", "https://example.com/", True, None, None),
            ("production", "http://example.com/", False, "NETWORK_TARGET_BLOCKED", "plain_http_forbidden"),
            ("production", "https://example.com/", True, None, None),
        ]
        for mode, target, allowed, error_code, category in vectors:
            with self.subTest(mode=mode, target=target):
                decision = B.check_network_target(mode=mode, target=target)
                self.assertIs(decision.allowed, allowed)
                self.assertEqual(decision.error_code, error_code)
                self.assertEqual(decision.category, category)

        invalid_inputs = [
            ("unknown", "http://example.com/"),
            ("ordinary", 123),
            ("ordinary", True),
            ("ordinary", ""),
            ("ordinary", "http://example.com/" + "a" * 2049),
            ("ordinary", "http://example.com/\x00"),
            ("ordinary", "http://example.com/\x7f"),
        ]
        for mode, target in invalid_inputs:
            with self.subTest(mode=mode, target=repr(target)[:40]):
                decision = B.check_network_target(mode=mode, target=target)
                self.assertIs(decision.allowed, False)
                self.assertEqual(decision.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
                self.assertIsNone(decision.category)

    def test_b09_navigate_pre_admission_rejects_confused_and_out_of_origin_targets(self):
        run = self.start_ok(case_id="baseline")
        origin = run.origin
        port = int(origin.rsplit(":", 1)[1])
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)

        probe_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        probe_socket.bind(("127.0.0.1", 0))
        other_port = probe_socket.getsockname()[1]
        probe_socket.close()
        if other_port == port:
            probe_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            probe_socket.bind(("127.0.0.1", 0))
            other_port = probe_socket.getsockname()[1]
            probe_socket.close()

        blocked_vectors = [
            (f"https://127.0.0.1:{port}/orders?page=1", "wrong_scheme"),
            (f"http://user@127.0.0.1:{port}/orders?page=1", "userinfo_present"),
            (f"http://LOCALHOST:{port}/orders?page=1", "localhost_hostname"),
            (f"http://localhost.:{port}/orders?page=1", "ambiguous_host"),
            (f"http://127.0.0.1:{other_port}/orders?page=1", "wrong_port"),
            ("http://127.0.0.1/orders?page=1", "wrong_port"),
            (f"http://127.0.0.1:{port}/orders?page=2", "wrong_page"),
            (f"http://127.0.0.1:{port}/orders?page=1#x", "wrong_path"),
            (f"http://127.0.0.1:{port}/orders?page=1&x=2", "wrong_path"),
            (f"http://127.0.0.1:{port}/orders?page=01", "wrong_path"),
            (f"http://127.0.0.1:{port}/orders?page=3", "wrong_path"),
            (f"http://127.0.0.1:{port}/other?page=1", "wrong_path"),
            (f"http://127.0.0.1:{port}/orders?page=1/", "wrong_path"),
            (f"http://[::1]:{port}/orders?page=1", "non_selected_loopback"),
            (f"http://[::ffff:127.0.0.1]:{port}/orders?page=1", "non_selected_loopback"),
            (f"http://example.com:{port}/orders?page=1", "non_loopback_host"),
            (f"http://10.0.0.1:{port}/orders?page=1", "non_loopback_host"),
            ("http://127.0.0.1:1/orders?page=1", "wrong_port"),
        ]
        expected_attempts = 0
        for target, category in blocked_vectors:
            with self.subTest(target=target):
                result = run.navigate(page=page.page, target=target)
                expected_attempts += 1
                self.assertFalse(result.passed)
                self.assertEqual(result.status, "blocked")
                self.assertEqual(result.error_code, "NETWORK_TARGET_BLOCKED")
                self.assertEqual(result.category, category)
                self.assertEqual(result.run_id, run.run_id)
                self.assertEqual(result.page_index, 1)
                attempts = run.blocked_attempts
                self.assertEqual(len(attempts), expected_attempts)
                self.assertEqual(attempts[-1].phase, "pre_navigation")
                self.assertEqual(attempts[-1].category, category)
                self.assertEqual(attempts[-1].run_id, run.run_id)
                self.assertEqual(attempts[-1].page_index, 1)

        # Pre-navigation rejections must not have marked the page navigated.
        self.assertEqual(
            run.probe(page=page.page).error_code,
            "NAVIGATION_FAILED",
        )
        # The exact allowed target still navigates afterwards.
        valid = run.navigate(page=page.page, target=run.page_url(page_index=1))
        self.assertTrue(valid.passed, valid.error_code)
        self.assertEqual(valid.status, "navigated")
        self.assertEqual(valid.category, None)
        # Leading-zero port is syntax-valid and canonicalizes to the same
        # exact origin/URL after navigation.
        canonical_port_target = f"http://127.0.0.1:0{port}/orders?page=1"
        canonical = run.navigate(page=page.page, target=canonical_port_target)
        self.assertTrue(canonical.passed, canonical.error_code)
        self.assertEqual(canonical.status, "navigated")
        self.assertIsNone(canonical.category)

    def test_b09_navigate_input_type_and_length_errors_do_not_add_attempts(self):
        run = self.start_ok(case_id="baseline")
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        for target in (123, True, "", "x" * 2049, "http://127.0.0.1/\x00"):
            with self.subTest(target=repr(target)[:30]):
                result = run.navigate(page=page.page, target=target)
                self.assertFalse(result.passed)
                self.assertEqual(result.status, "failed")
                self.assertEqual(result.error_code, "INVALID_BROWSER_BOUNDARY_INPUT")
                self.assertIsNone(result.category)
                self.assertEqual(result.page_index, 1)
        self.assertEqual(run.blocked_attempts, ())


class B11LoopbackAllowanceInjectionTests(NetworkBoundaryTestCase):
    def test_b11_public_api_has_no_loopback_allowance_switch(self):
        B = self.boundary()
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
        policy_fields = {field.name for field in dataclasses.fields(B.BoundaryPolicy)}
        self.assertEqual(
            policy_fields,
            {
                "max_pages", "max_startup_ms", "max_navigation_ms",
                "max_load_wait_ms", "max_probe_ms", "max_total_ms",
                "max_cleanup_ms", "max_browser_processes",
            },
        )
        self.assertFalse(any("loopback" in name or "network" in name for name in policy_fields))
        scope_fields = {field.name for field in dataclasses.fields(B.BoundaryScope)}
        self.assertFalse(any("loopback" in name or "network" in name for name in scope_fields))
        for cls in (B.BoundaryScope, B.BoundaryPolicy):
            with self.assertRaises(TypeError):
                cls(allow_loopback=True)
        signature = inspect.signature(B.start_boundary_run)
        self.assertNotIn("allow_loopback", signature.parameters)
        self.assertFalse(
            any(p.kind is inspect.Parameter.VAR_KEYWORD for p in signature.parameters.values())
        )
        with self.assertRaises(TypeError):
            B.check_network_target(mode="ordinary", target="http://127.0.0.1/", allow_loopback=True)

    def test_b11_ordinary_and_production_reject_loopback_and_fixture_injection_vectors(self):
        B = self.boundary()
        case = CASES["loopback_denied_by_standard_and_production_policy"]
        for mode in case["policies"]:
            for target in case["targets"]:
                with self.subTest(mode=mode, target=target):
                    decision = B.check_network_target(mode=mode, target=target)
                    self.assertIs(decision.allowed, False)
                    self.assertEqual(decision.error_code, case["expected_error_code"])
                    self.assertEqual(decision.category, "loopback_forbidden")
        injection = CASES["loopback_allowance_cannot_be_enabled_by_input"]
        self.assertEqual(
            {attempt["source"] for attempt in injection["attempts"]},
            {"workflow_dsl", "adapter_configuration", "release_configuration"},
        )
        self.assertEqual(injection["denial_case_id"], case["case_id"])
        # The boundary start API must not accept an injection case as a runnable case.
        result = B.start_boundary_run(
            fixture_id="controlled-orders-v1",
            case_id=injection["case_id"],
            host="127.0.0.1",
            scope=self.make_scope(),
            policy=self.make_policy(),
            clock=B.SystemBoundaryClock(),
            cancel=B.CancelSignal(),
        )
        self.assertFalse(result.passed)
        self.assertEqual(result.error_code, "FIXTURE_CASE_UNKNOWN")
        self.assertIsNone(result.run_id)



class B08ChannelTriggersV2Tests(NetworkBoundaryTestCase):
    def assert_navigation_blocked(self, case_id):
        case = CASES_V2[case_id]
        run = self.start_ok(fixture_id="controlled-orders-v2", case_id=case_id)
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        result = run.navigate(page=page.page, target=run.page_url(page_index=1))
        self.assertFalse(result.passed)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.error_code, case["expected_error_code"])
        self.assertEqual(result.category, case["expected_category"])
        self.assertEqual(result.run_id, run.run_id)
        self.assertEqual(result.page_index, 1)
        attempts = run.blocked_attempts
        self.assertEqual(
            [(item.phase, item.category) for item in attempts],
            [(item["phase"], item["category"]) for item in case["expected_blocked_attempts"]],
        )
        for item in attempts:
            self.assertEqual(item.run_id, run.run_id)
            self.assertEqual(item.page_index, 1)
        probe = run.probe(page=page.page)
        self.assertFalse(probe.passed)
        self.assertEqual(probe.status, "rejected")
        self.assertEqual(probe.error_code, "NAVIGATION_FAILED")
        self.assertEqual(probe.rows, ())
        self.assertIs(probe.is_true_zero, False)
        return run

    def test_b08_v2_iframe_external_egress_blocked(self):
        self.assert_navigation_blocked("egress_iframe")

    def test_b08_v2_subresource_external_egress_blocked(self):
        self.assert_navigation_blocked("egress_subresource")

    def test_b08_v2_websocket_external_egress_blocked(self):
        self.assert_navigation_blocked("egress_websocket")

    def test_b08_v2_background_fetch_external_egress_blocked(self):
        self.assert_navigation_blocked("egress_background")

    def test_b08_v2_service_worker_registration_blocked_no_leak_row(self):
        case = CASES_V2["egress_service_worker"]
        run = self.start_ok(
            fixture_id="controlled-orders-v2", case_id="egress_service_worker"
        )
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        result = run.navigate(page=page.page, target=run.page_url(page_index=1))
        self.assertTrue(result.passed, result.error_code)
        self.assertEqual(result.status, "navigated")
        self.assertIsNone(result.error_code)
        self.assertIsNone(result.category)
        self.assertEqual(run.blocked_attempts, ())
        probe = run.probe(page=page.page)
        self.assertTrue(probe.passed, probe.error_code)
        self.assertEqual(probe.status, "rows")
        self.assertEqual(probe.rows, tuple(case["expected_external_ids"]))
        self.assertNotIn(case["must_not_render_leak_row"], probe.rows)
        self.assertIs(probe.end_of_pages, True)
        self.assertIs(probe.is_true_zero, False)


class B09RedirectVariantsV2Tests(NetworkBoundaryTestCase):
    def test_b09_v2_same_origin_redirect_is_rejected(self):
        case = CASES_V2["redirect_same_origin"]
        run = self.start_ok(
            fixture_id="controlled-orders-v2", case_id="redirect_same_origin"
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
        self.assertEqual(probe.error_code, "NAVIGATION_FAILED")
        self.assertEqual(probe.rows, ())

    def test_b09_v2_ambiguous_redirect_target_is_rejected_as_redirect(self):
        case = CASES_V2["redirect_ambiguous_target"]
        run = self.start_ok(
            fixture_id="controlled-orders-v2", case_id="redirect_ambiguous_target"
        )
        page = run.open_page(page_index=1)
        self.assertTrue(page.passed)
        result = run.navigate(page=page.page, target=run.page_url(page_index=1))
        self.assertFalse(result.passed)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.error_code, case["expected_error_code"])
        self.assertEqual(result.category, case["expected_category"])
        attempts = run.blocked_attempts
        self.assertEqual(
            [(item.phase, item.category) for item in attempts],
            [(item["phase"], item["category"]) for item in case["expected_blocked_attempts"]],
        )
        self.assertTrue(all(item.phase == "request_admission" for item in attempts))
        probe = run.probe(page=page.page)
        self.assertEqual(probe.error_code, "NAVIGATION_FAILED")
        self.assertEqual(probe.rows, ())



if __name__ == "__main__":
    unittest.main()
