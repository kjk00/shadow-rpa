"""Static S3.5a specification checks; no attempt reducer or service evidence."""
from __future__ import annotations

import io
from tools.m0_trace_migration import normalize_traceability_bytes
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "docs/test-fixtures/s3-attempt-event-matrix-v1.json"
FIXTURE = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


class AttemptEventMatrixSpecTests(unittest.TestCase):
    def test_fixture_identity_scope_and_traceability(self):
        self.assertEqual(hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest(),
                         "66bde82d741588c15bc0d4cca9fb3a1a553bb8885cab792e3b5f680e5b4981b8")
        self.assertEqual(FIXTURE["fixture_id"], "s3-attempt-event-matrix-v1")
        self.assertEqual(FIXTURE["version"], "v1")
        self.assertEqual(FIXTURE["classification"], "synthetic_only")
        self.assertEqual(FIXTURE["status"], "oracle_draft_pending_independent_ready")
        self.assertEqual(FIXTURE["requirement_chain"],
                         ["REQ-EXEC-001", "AC-EXEC-001-01", "T-EXEC-001-01"])
        self.assertEqual(set(FIXTURE["related_requirements"]),
                         {"REQ-EXEC-003", "REQ-EXEC-004", "REQ-EXEC-005", "REQ-DATA-002"})
        self.assertTrue(FIXTURE["evidence_symbols_are_trusted_spec_not_wire_booleans"])
        self.assertTrue(FIXTURE["closed_is_required_transaction_postcondition_not_input_fact"])
        self.assertTrue(FIXTURE["synthetic_snapshot_is_not_dto_or_function_signature"])
        adr = (ROOT / "docs/adr/0019-attempt-event-and-retry-matrix.md").read_text(encoding="utf-8")
        for token in (*FIXTURE["requirement_chain"], "planned/not_run", "CLOSED", "attempt.started", "attempt.failed", "attempt.uncertain"):
            self.assertIn(token, adr)
        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 42)
        for row in rows:
            self.assertEqual((row["status"], row["evidence"]), ("planned", "not_run"))

    def test_case_matrix_and_expected_shape(self):
        cases = FIXTURE["cases"]
        self.assertEqual(len(cases), 138)
        all_ids = [c["case_id"] for c in cases + FIXTURE["replay_cases"] + FIXTURE["budget_scenarios"] + FIXTURE["context_only_cases"]]
        self.assertEqual(len(all_ids), len(set(all_ids)))
        self.assertEqual({c["expected"]["disposition"] for c in cases}, {"accept", "reject"})
        self.assertEqual(sum(c["expected"]["disposition"] == "accept" for c in cases), 61)
        self.assertEqual(sum(c["expected"]["disposition"] == "reject" for c in cases), 77)
        for case in cases:
            self.assertEqual(set(case), {"case_id", "input", "expected", "contract_rule"})
            inp, exp = case["input"], case["expected"]
            self.assertEqual(set(inp), {"operation", "snapshot", "event", "trusted_facts", "admission", "untrusted_agent_claims"})
            self.assertEqual(set(exp), {"disposition", "rule_row", "snapshot", "deltas", "required_complete_outcome", "external_incident"})
            self.assertEqual(set(exp["deltas"]), {"event_append_count", "job_version", "attempt_version", "account_lock_version", "attempts_started", "new_attempts", "new_fencing_tokens", "step_version_changes"})
            self.assertTrue(case["contract_rule"])
            if exp["disposition"] == "reject":
                self.assertEqual(exp["deltas"], {k: 0 for k in exp["deltas"]})
                self.assertEqual(exp["snapshot"], inp["snapshot"])
            else:
                self.assertEqual(exp["deltas"]["event_append_count"], 1)
                self.assertEqual(exp["deltas"]["attempts_started"], 0)
                self.assertEqual(exp["deltas"]["new_attempts"], 0)
                self.assertEqual(exp["deltas"]["new_fencing_tokens"], 0)
                self.assertEqual(exp["deltas"]["step_version_changes"], 0)
                self.assertEqual(exp["snapshot"]["steps"], inp["snapshot"]["steps"])
                self.assertEqual(exp["snapshot"]["job"]["attempts_started"], inp["snapshot"]["job"]["attempts_started"])
                self.assertEqual(exp["snapshot"]["job"]["max_attempts"], inp["snapshot"]["job"]["max_attempts"])
                self.assertEqual(exp["snapshot"]["account_lock"]["fencing_token"], inp["snapshot"]["account_lock"]["fencing_token"])
                self.assertEqual(exp["snapshot"]["job"]["cancel_requested"], inp["snapshot"]["job"]["cancel_requested"])
                self.assertEqual(exp["snapshot"]["ledger"]["last_sequence"], inp["snapshot"]["ledger"]["last_sequence"] + 1)
                for resource in ("job", "attempt", "account_lock"):
                    self.assertIn(exp["deltas"][resource + "_version"], (0, 1))
                    self.assertEqual(exp["snapshot"][resource]["version"],
                                     inp["snapshot"][resource]["version"] + exp["deltas"][resource + "_version"])
                if inp["event"]["type"] != "attempt.started":
                    self.assertIs(exp["snapshot"]["attempt"]["closed"], True)
                    self.assertIs(exp["snapshot"]["attempt"]["stop_required"], True)
                    self.assertEqual(exp["required_complete_outcome"], exp["snapshot"]["attempt"]["state"])
        self.assertEqual({c["expected"]["rule_row"] for c in cases if c["expected"]["disposition"] == "accept"},
                         {"AE-START", "AE-UNKNOWN", "AF-UNSAFE", "AF-LEASED-RETRY",
                          "AF-RUNNING-RETRY", "AF-LEASED-FINAL", "AF-RUNNING-FINAL", "AF-WAIT-FINAL", "AF-CANCEL-FINAL"})
        core = [c for c in cases if c["case_id"].startswith("matrix_")]
        self.assertEqual(len(core), 18)
        self.assertEqual(len({(c["input"]["event"]["type"], c["input"]["snapshot"]["job"]["state"],
                              c["input"]["snapshot"]["attempt"]["state"]) for c in core}), 18)

    def test_event_coverage_and_source_rules(self):
        events = {case["input"]["event"]["type"] for case in FIXTURE["cases"]}
        self.assertEqual(events, {"attempt.started", "attempt.failed", "attempt.uncertain"})
        started = [c for c in FIXTURE["cases"] if c["input"]["event"]["type"] == "attempt.started"]
        accepted_started = [c for c in started if c["expected"]["disposition"] == "accept"]
        self.assertEqual(len(accepted_started), 1)
        self.assertEqual(accepted_started[0]["expected"]["rule_row"], "AE-START")
        self.assertEqual(accepted_started[0]["input"]["snapshot"]["job"]["state"], "leased")
        self.assertEqual(accepted_started[0]["input"]["snapshot"]["attempt"]["state"], "leased")
        self.assertEqual(accepted_started[0]["input"]["event"]["sequence"], 1)
        for case in started:
            if case not in accepted_started:
                self.assertNotEqual(case["expected"]["rule_row"], "AE-START")
        self.assertTrue(any(c["expected"]["rule_row"] == "AE-UNKNOWN" for c in FIXTURE["cases"]))
        self.assertTrue(any(c["expected"]["rule_row"] == "AF-UNSAFE" for c in FIXTURE["cases"]))
        for case in FIXTURE["cases"]:
            event = case["input"]["event"]["type"]
            facts = case["input"]["trusted_facts"]
            if event == "attempt.started":
                if case["expected"]["disposition"] == "accept":
                    self.assertIn("START", facts)
            elif event == "attempt.failed":
                if case["expected"]["disposition"] == "accept":
                    self.assertIn("KNOWN", facts)
            else:
                if case["expected"]["disposition"] == "accept":
                    self.assertIn("UNKNOWN", facts)

    def test_replay_budget_and_context_boundaries(self):
        replays = FIXTURE["replay_cases"]
        self.assertEqual(len(replays), 6)
        for case in replays:
            self.assertEqual(case["expected"]["deltas"], {k: 0 for k in case["expected"]["deltas"]})
            self.assertEqual(case["expected"]["snapshot"], case["input"]["snapshot"])
        self.assertEqual(len(FIXTURE["budget_scenarios"]), 14)
        for case in FIXTURE["budget_scenarios"]:
            inp, exp = case["input"], case["expected"]
            self.assertIs(type(inp["max_attempts"]), int)
            self.assertIs(type(inp["attempts_started"]), int)
            self.assertEqual(exp["budget_remaining"], exp["max_attempts"] - exp["attempts_started"])
            self.assertEqual(exp["attempts_started"], inp["attempts_started"] + exp["new_attempts"])
            self.assertEqual(exp["max_attempts"], inp["max_attempts"])
            self.assertFalse(exp["old_attempt_revived"])
            if inp["operation"] in {"safe_requeue", "attempt.failed", "attempt.uncertain"}:
                self.assertEqual(exp["new_attempts"], 0)
        invalid_counts = [c for c in FIXTURE["cases"] if c["case_id"].startswith("invalid_count__")]
        self.assertEqual(len(invalid_counts), 9)
        for case in invalid_counts:
            self.assertEqual(case["expected"]["rule_row"], "BUDGET-INVALID")
            self.assertEqual(case["expected"]["disposition"], "reject")
        contexts = FIXTURE["context_only_cases"]
        self.assertEqual(len(contexts), 11)
        for context in contexts:
            self.assertEqual((context["status"], context["evidence"]), ("planned", "not_run"))

    def test_no_business_reducer_or_wire_contract_claim(self):
        self.assertNotIn("api", FIXTURE)
        self.assertNotIn("function", FIXTURE)
        self.assertIn("static specification matrix only", FIXTURE["scope"])
        self.assertIn("not applied", json.dumps(FIXTURE, ensure_ascii=False))
        for filename in ("01-requirements.md", "03-architecture.md", "04-domain-and-data.md",
                         "07-test-and-acceptance.md", "08-delivery-roadmap.md", "m0-review.md",
                         "contracts/agent-protocol.md", "adr/0004-slice-readiness.md"):
            self.assertIn("0019-attempt-event-and-retry-matrix.md",
                          (ROOT / "docs" / filename).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
