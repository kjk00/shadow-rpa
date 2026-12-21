"""Static S3.3b specification checks; these are not behavior Red evidence."""
from __future__ import annotations

import io
from tools.m0_trace_migration import normalize_traceability_bytes
import csv
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
ADR_NAME = "0011-step-event-projection.md"
FIELDS = {"accepted", "state", "version", "stop_required", "quarantine_required", "error_code"}


class StepEventSpecTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads((ROOT / "docs/test-fixtures/s3-step-event-v1.json").read_text(encoding="utf-8"))

    def test_synthetic_fixture_identity_and_requirement_chain(self):
        f = self.fixture
        self.assertEqual(f["fixture_id"], "s3-step-event-v1")
        self.assertEqual(f["classification"], "synthetic_only")
        self.assertEqual((f["requirement_id"], f["acceptance_id"], f["test_id"]), ("REQ-EXEC-001", "AC-EXEC-001-01", "T-EXEC-001-01"))
        self.assertEqual(f["related_requirement_ids"], ["REQ-EXEC-004", "REQ-EXEC-005"])
        for path in (ROOT / "docs/adr" / ADR_NAME, ROOT / "docs/test-plans/s3-step-event-v1.md"):
            text = path.read_text(encoding="utf-8")
            for value in (f["requirement_id"], f["acceptance_id"], f["test_id"], "planned/not_run"):
                self.assertIn(value, text)

    def test_complete_acceptance_and_context_cases_remain_planned(self):
        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 42)
        for row in rows:
            self.assertEqual((row["status"], row["evidence"]), ("planned", "not_run"))
        contexts = self.fixture["context_only_cases"]
        self.assertEqual(len(contexts), 8)
        self.assertEqual(len({case["case_id"] for case in contexts}), 8)
        for case in contexts:
            self.assertEqual((case["status"], case["evidence"]), ("planned", "not_run"))

    def test_all_seven_events_times_seven_states_have_fixed_results(self):
        f = self.fixture
        self.assertEqual(len(f["event_types"]), 7)
        self.assertEqual(set(f["states"]), {"pending", "running", "waiting_human", "succeeded", "failed", "cancelled", "uncertain"})
        matrix = [case for case in f["cases"] if case["case_id"].startswith("matrix_")]
        self.assertEqual(len(matrix), 49)
        self.assertEqual({(case["input"]["event"]["type"], case["input"]["current_step"]["state"]) for case in matrix}, {(event, state) for event in f["event_types"] for state in f["states"]})
        cases = f["cases"]
        self.assertEqual(len(cases), 149)
        self.assertEqual(len({case["case_id"] for case in cases}), 149)
        self.assertEqual(sum(case["expected"]["accepted"] for case in cases), 22)
        for case in cases:
            self.assertEqual(set(case["input"]), {"current_step", "event", "evidence", "expected_version", "cancel_requested"})
            self.assertEqual(set(case["expected"]), FIELDS)
            self.assertTrue(case["contract_rule"])
            if case["expected"]["accepted"]:
                self.assertIsNone(case["expected"]["error_code"])
                self.assertEqual(case["expected"]["version"], case["input"]["current_step"]["version"] + 1)
            else:
                self.assertTrue(case["expected"]["stop_required"])
                self.assertFalse(case["expected"]["quarantine_required"])

    def test_error_priority_and_scope_are_explicit_and_cross_linked(self):
        self.assertEqual(self.fixture["error_priority"], [
            "INVALID_STEP_SNAPSHOT", "INVALID_STEP_EVENT", "INVALID_CANCEL_CONTEXT",
            "INVALID_VERSION", "STALE_VERSION", "INVALID_EVENT_EVIDENCE",
            "EVENT_EVIDENCE_MISMATCH", "EVENT_STEP_MISMATCH", "NOOP_TRANSITION",
            "INVALID_STATE", "TRANSITION_GUARD_FAILED:common",
            "EVENT_BLOCKED_BY_CANCEL", "TRANSITION_GUARD_FAILED:edge",
        ])
        for relative in ("01-requirements.md", "04-domain-and-data.md", "07-test-and-acceptance.md", "08-delivery-roadmap.md", "contracts/agent-protocol.md", "adr/0004-slice-readiness.md"):
            self.assertIn(ADR_NAME, (ROOT / "docs" / relative).read_text(encoding="utf-8"))
        wire = json.loads((ROOT / "docs/contracts/openapi.json").read_text(encoding="utf-8"))["components"]["schemas"]["ExecutionEvent"]["properties"]
        self.assertNotIn("payload_sha256", wire)
        self.assertNotIn("facts", wire)
        self.assertIn("data", wire)
        self.assertIn("occurred_at", wire)

if __name__ == "__main__":
    unittest.main()
