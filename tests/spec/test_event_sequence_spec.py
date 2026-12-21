"""Static S3.2 Ready consistency checks; no business API imports or TDD Red."""

from __future__ import annotations

import io
from tools.m0_trace_migration import normalize_traceability_bytes
import csv
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "docs/test-fixtures/s3-event-sequence-v1.json"
ADR_PATH = ROOT / "docs/adr/0009-event-sequence-planning.md"
PLAN_PATH = ROOT / "docs/test-plans/s3-event-sequence-v1.md"
PRIORITY = ("INVALID_EVENT_HISTORY", "INVALID_EVENT_BATCH", "IDEMPOTENCY_CONFLICT", "EVENT_SEQUENCE_GAP")


class EventSequenceSpecTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))

    def test_requirement_chain_and_complete_acceptance_remain_planned(self):
        fixture = self.fixture
        self.assertEqual(fixture["classification"], "synthetic_only")
        self.assertEqual((fixture["requirement_id"], fixture["acceptance_id"], fixture["test_id"]), ("REQ-EXEC-001", "AC-EXEC-001-01", "T-EXEC-001-01"))
        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            matching = [row for row in csv.DictReader(handle) if row["test_id"] == fixture["test_id"]]
        self.assertEqual(len(matching), 1)
        self.assertEqual((matching[0]["status"], matching[0]["evidence"]), ("planned", "not_run"))
        for path in (ADR_PATH, PLAN_PATH):
            text = path.read_text(encoding="utf-8")
            for identifier in (fixture["requirement_id"], fixture["acceptance_id"], fixture["test_id"], "planned/not_run"):
                self.assertIn(identifier, text)
        self.assertIn(fixture["requirement_id"], (ROOT / "docs/01-requirements.md").read_text(encoding="utf-8"))
        self.assertIn(fixture["acceptance_id"], (ROOT / "docs/07-test-and-acceptance.md").read_text(encoding="utf-8"))

    def test_catalog_is_canonical_synthetic_summary_data(self):
        self.assertEqual(self.fixture["summary_keys"], ["event_id", "sequence", "payload_sha256"])
        self.assertTrue(self.fixture["catalog"])
        for ref, row in self.fixture["catalog"].items():
            with self.subTest(ref=ref):
                self.assertEqual(set(row), set(self.fixture["summary_keys"]))
                self.assertIs(type(row["sequence"]), int)
                self.assertGreaterEqual(row["sequence"], 1)
                self.assertIsNotNone(re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", row["event_id"]))
                self.assertIsNotNone(re.fullmatch(r"[0-9a-f]{64}", row["payload_sha256"]))
        self.assertEqual(self.fixture["batch_bounds"], {"minimum": 1, "maximum": 100})
        self.assertEqual(tuple(self.fixture["error_priority"]), PRIORITY)

    def test_case_references_edits_and_result_invariants_are_well_formed(self):
        catalog = self.fixture["catalog"]
        cases = self.fixture["cases"]
        self.assertTrue(cases)
        self.assertEqual(len({case["case_id"] for case in cases}), len(cases))
        for case in cases:
            with self.subTest(case=case["case_id"]):
                for scope in ("confirmed", "incoming"):
                    self.assertTrue(all(ref in catalog for ref in case[scope]))
                for edit in case.get("edits", []):
                    self.assertIn(edit["scope"], ("confirmed", "incoming"))
                    self.assertIs(type(edit["index"]), int)
                    self.assertGreaterEqual(edit["index"], 0)
                    self.assertLess(edit["index"], len(case[edit["scope"]]))
                    self.assertIn(edit["delete"], catalog[case[edit["scope"]][edit["index"]]])
                expected = case["expected"]
                self.assertEqual(set(expected), {"accepted", "last", "ack_refs", "new_refs", "error"})
                self.assertIs(type(expected["accepted"]), bool)
                self.assertTrue(all(ref in catalog for key in ("ack_refs", "new_refs") for ref in expected[key]))
                if expected["accepted"]:
                    self.assertIsNone(expected["error"])
                    self.assertEqual(expected["ack_refs"], case["incoming"])
                    n = len(case["confirmed"])
                    self.assertEqual(expected["new_refs"], [ref for ref in case["incoming"] if catalog[ref]["sequence"] > n])
                    self.assertEqual(expected["last"], max(n, catalog[case["incoming"][-1]]["sequence"]))
                else:
                    self.assertIn(expected["error"], PRIORITY)
                    self.assertEqual(expected["ack_refs"], [])
                    self.assertEqual(expected["new_refs"], [])
                    self.assertEqual(expected["last"], None if expected["error"] == "INVALID_EVENT_HISTORY" else len(case["confirmed"]))

    def test_reviewed_mixed_priorities_and_replay_watermark_are_explicit(self):
        cases = {case["case_id"]: case for case in self.fixture["cases"]}
        for case_id, expected_error in (
            ("history_error_precedes_batch_error", "INVALID_EVENT_HISTORY"),
            ("malformed_batch_has_priority_over_conflict", "INVALID_EVENT_BATCH"),
            ("conflict_has_priority_over_earlier_gap", "IDEMPOTENCY_CONFLICT"),
            ("same_triple_twice", "IDEMPOTENCY_CONFLICT"),
            ("late_gap_is_atomic", "EVENT_SEQUENCE_GAP"),
            ("late_conflict_is_atomic", "IDEMPOTENCY_CONFLICT"),
        ):
            with self.subTest(case=case_id):
                self.assertIn(case_id, cases)
                self.assertEqual(cases[case_id]["expected"]["error"], expected_error)
        middle = cases["middle_subrange_keeps_watermark"]
        self.assertEqual(middle["incoming"], ["b2", "c3"])
        self.assertEqual(middle["expected"], {"accepted": True, "last": 5, "ack_refs": ["b2", "c3"], "new_refs": [], "error": None})
        for case_id in ("nil_uuid_is_canonical", "max_uuid_without_version_restriction", "equal_digest_distinct_ids"):
            self.assertTrue(cases[case_id]["expected"]["accepted"])

    def test_wire_contract_preserves_event_shape_limits_and_ack_semantics(self):
        document = json.loads((ROOT / "docs/contracts/openapi.json").read_text(encoding="utf-8"))
        schemas = document["components"]["schemas"]
        wire_event = schemas["ExecutionEvent"]
        self.assertNotIn("payload_sha256", wire_event["properties"])
        self.assertFalse(wire_event["additionalProperties"])
        self.assertEqual(wire_event["properties"]["sequence"], {"type": "integer", "minimum": 1})
        events = schemas["EventBatchRequest"]["properties"]["events"]
        self.assertEqual((events["minItems"], events["maxItems"]), (1, 100))
        self.assertEqual(events["items"], {"$ref": "#/components/schemas/ExecutionEvent"})
        response = schemas["EventBatchResponse"]
        self.assertEqual(set(response["required"]), {"attempt_id", "last_accepted_sequence", "accepted_event_ids"})
        self.assertEqual(response["properties"]["last_accepted_sequence"], {"type": "integer", "minimum": 0})
        self.assertIn("input order", response["description"])
        self.assertIn("Idempotency-Key", response["description"])
        protocol = (ROOT / "docs/contracts/agent-protocol.md").read_text(encoding="utf-8")
        domain = (ROOT / "docs/04-domain-and-data.md").read_text(encoding="utf-8")
        for text in (protocol, domain):
            self.assertIn(ADR_PATH.name, text)
        self.assertIn("事件重放", protocol)
        self.assertIn("跨 attempt", domain)


if __name__ == "__main__":
    unittest.main()
