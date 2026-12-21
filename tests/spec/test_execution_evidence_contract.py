"""ADR-0010 real JSON Schema instances; contract repair, not business TDD.

Context-only receipt/state/transaction cases deliberately remain planned.
Failure diagnostics contain case IDs and schema keywords, never long inputs.
"""

from __future__ import annotations

import io
from tools.m0_trace_migration import normalize_traceability_bytes
import copy
import csv
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry
from referencing.exceptions import NoSuchResource, Unresolvable


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / "docs/test-fixtures/s3-execution-evidence-v1.json").read_text(encoding="utf-8"))
OPENAPI = json.loads((ROOT / "docs/contracts/openapi.json").read_text(encoding="utf-8"))
SCHEMAS = OPENAPI["components"]["schemas"]
CASES = {case["case_id"]: case for case in FIXTURE["cases"]}
WHITESPACE_RANGES = (
    (0x0009, 0x000D), (0x0020, 0x0020), (0x0085, 0x0085),
    (0x00A0, 0x00A0), (0x1680, 0x1680), (0x2000, 0x200A),
    (0x2028, 0x2029), (0x202F, 0x202F), (0x205F, 0x205F),
    (0x3000, 0x3000), (0xFEFF, 0xFEFF),
)
WHITESPACE = tuple(chr(code) for start, end in WHITESPACE_RANGES for code in range(start, end + 1))


def deny_retrieval(uri: str):
    raise NoSuchResource(ref=uri)


def schema_wrapper(name: str) -> dict:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": f"#/components/schemas/{name}",
        "components": {"schemas": SCHEMAS},
    }


def validator(name: str) -> Draft202012Validator:
    return Draft202012Validator(
        schema_wrapper(name),
        format_checker=FormatChecker(),
        registry=Registry(retrieve=deny_retrieval),
    )


def base(case_id: str) -> dict:
    return copy.deepcopy(CASES[case_id]["input"])


def reason_targets():
    return (
        ("ExecutionEvent", base("step_uncertain_valid"), ("data", "uncertain_reason")),
        ("ExecutionEvent", base("attempt_uncertain_valid"), ("data", "uncertain_reason")),
        ("CompleteRequest", base("complete_uncertain_empty_receipts_valid"), ("uncertain_reason",)),
    )


def replace_path(instance: dict, path: tuple[str, ...], value) -> None:
    for field in path[:-1]:
        instance = instance[field]
    instance[path[-1]] = value


class ExecutionEvidenceContractTests(unittest.TestCase):
    def assert_validity(self, schema_name: str, instance: dict, expected: bool, label: str):
        errors = list(validator(schema_name).iter_errors(instance))
        # Never include ValidationError.message or instance repr: reasons may
        # be long and real future inputs may contain sensitive information.
        keywords = sorted({str(error.validator) for error in errors})
        self.assertEqual(not errors, expected, f"case={label}; schema={schema_name}; failed_keywords={keywords}")

    def check_fixture(self, case: dict):
        instance = copy.deepcopy(case["input"])
        before = copy.deepcopy(instance)
        self.assert_validity(case["schema"], instance, case["expected_valid"], case["case_id"])
        self.assertEqual(instance, before, f"Schema mutated fixture {case['case_id']}")

    def test_meta_schemas_and_local_reference_validation_are_available(self):
        for name in ("ExecutionEvent", "CompleteRequest", "FailureDetail"):
            with self.subTest(schema=name):
                Draft202012Validator.check_schema(SCHEMAS[name])
                Draft202012Validator.check_schema(schema_wrapper(name))
        self.assert_validity("FailureDetail", {"code": "SYNTHETIC_FAILURE", "message": "Synthetic"}, True, "local_failure_ref_valid")
        self.assert_validity("FailureDetail", {"message": "Synthetic"}, False, "local_failure_ref_missing_code")
        self.assert_validity("CompleteRequest", base("complete_failed_distinct_receipts_valid"), True, "complete_local_failure_uuid_fence_refs")

    def test_remote_schema_retrieval_is_explicitly_denied(self):
        seen = []

        def deny(uri: str):
            seen.append(uri)
            raise NoSuchResource(ref=uri)

        remote = "https://schema.invalid/s3-test-must-not-retrieve"
        instance_validator = Draft202012Validator({"$ref": remote}, registry=Registry(retrieve=deny))
        with self.assertRaises(Unresolvable):
            list(instance_validator.iter_errors({}))
        self.assertEqual(seen, [remote])

    def test_fixture_identity_rules_and_contexts_are_not_business_passes(self):
        self.assertEqual(FIXTURE["classification"], "synthetic_only")
        self.assertEqual(len(CASES), len(FIXTURE["cases"]))
        self.assertEqual(FIXTURE["reason_whitespace_ranges"], [list(pair) for pair in WHITESPACE_RANGES])
        self.assertEqual(FIXTURE["reason_max_length"], 2048)
        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            matching = [row for row in csv.DictReader(handle) if row["test_id"] == FIXTURE["test_id"]]
        self.assertEqual(len(matching), 1)
        self.assertEqual((matching[0]["requirement_id"], matching[0]["acceptance_id"], matching[0]["status"], matching[0]["evidence"]), ("REQ-EXEC-001", "AC-EXEC-001-01", "planned", "not_run"))
        contexts = FIXTURE["context_only_cases"]
        self.assertTrue(contexts)
        self.assertEqual(len({case["case_id"] for case in contexts}), len(contexts))
        for context in contexts:
            with self.subTest(context=context["case_id"]):
                self.assertEqual((context["status"], context["evidence"]), ("planned", "not_run"))
                self.assertEqual(context["planned_layer"], "semantic_and_real_dependency_acceptance")
                case = CASES[context["schema_case_id"]]
                self.assertTrue(case["expected_valid"])
                if "submitted_receipt_ids" in context["context"]:
                    self.assertEqual(case["input"]["receipt_ids"], context["context"]["submitted_receipt_ids"])

    def test_each_defined_whitespace_codepoint_alone_is_rejected(self):
        self.assertEqual(len(WHITESPACE), 26)
        for schema_name, original, path in reason_targets():
            for char in WHITESPACE:
                label = f"{original.get('type', 'complete')}_only_U+{ord(char):04X}"
                with self.subTest(case=label):
                    instance = copy.deepcopy(original)
                    replace_path(instance, path, char)
                    self.assert_validity(schema_name, instance, False, label)

    def test_defined_whitespace_around_chinese_is_allowed_without_trimming(self):
        for schema_name, original, path in reason_targets():
            for char in WHITESPACE:
                label = f"{original.get('type', 'complete')}_mixed_U+{ord(char):04X}"
                with self.subTest(case=label):
                    instance = copy.deepcopy(original)
                    replace_path(instance, path, char + "中" + char)
                    before = copy.deepcopy(instance)
                    self.assert_validity(schema_name, instance, True, label)
                    self.assertEqual(instance, before)

    def test_combination_of_every_defined_whitespace_is_rejected(self):
        for schema_name, instance, path in reason_targets():
            label = instance.get("type", "complete") + "_all_defined_whitespace"
            with self.subTest(case=label):
                replace_path(instance, path, "".join(WHITESPACE))
                self.assert_validity(schema_name, instance, False, label)

    def test_uncertain_reason_requires_string_at_all_three_paths(self):
        for schema_name, original, path in reason_targets():
            for value in (None, 1, True, [], {}):
                label = f"{original.get('type', 'complete')}_reason_type_{type(value).__name__}"
                with self.subTest(case=label):
                    instance = copy.deepcopy(original)
                    replace_path(instance, path, value)
                    self.assert_validity(schema_name, instance, False, label)

    def test_non_uncertain_completion_preserves_empty_and_whitespace_reason(self):
        for outcome in ("succeeded", "failed", "cancelled"):
            for value in ("", "".join(WHITESPACE), "中" * 2048):
                label = f"complete_{outcome}_non_uncertain_reason_length_{len(value)}"
                with self.subTest(case=label):
                    instance = base(f"complete_{outcome}_distinct_receipts_valid")
                    instance["uncertain_reason"] = value
                    self.assert_validity("CompleteRequest", instance, True, label)

    def test_non_uncertain_completion_keeps_existing_reason_type_and_max_length(self):
        for outcome in ("succeeded", "failed", "cancelled"):
            for value in (None, 1, True, [], {}, "中" * 2049):
                label = f"complete_{outcome}_existing_reason_bound_{type(value).__name__}"
                with self.subTest(case=label):
                    instance = base(f"complete_{outcome}_distinct_receipts_valid")
                    instance["uncertain_reason"] = value
                    self.assert_validity("CompleteRequest", instance, False, label)

    def test_all_completion_outcomes_require_receipt_array(self):
        for outcome in ("succeeded", "failed", "cancelled", "uncertain"):
            instance = base(f"complete_{outcome}_distinct_receipts_valid")
            del instance["receipt_ids"]
            with self.subTest(outcome=outcome, case="missing"):
                self.assert_validity("CompleteRequest", instance, False, outcome + "_missing_receipts")
            for value in (None, 1, True, "synthetic-marker", {}):
                label = f"{outcome}_receipt_type_{type(value).__name__}"
                with self.subTest(case=label):
                    instance = base(f"complete_{outcome}_distinct_receipts_valid")
                    instance["receipt_ids"] = value
                    self.assert_validity("CompleteRequest", instance, False, label)

    def test_all_completion_outcomes_keep_one_thousand_receipt_limit(self):
        ids = [f"00000000-0000-4000-8000-{number:012x}" for number in range(1, 1002)]
        for outcome in ("succeeded", "failed", "cancelled", "uncertain"):
            for length, expected in ((1000, True), (1001, False)):
                label = f"{outcome}_receipt_length_{length}"
                with self.subTest(case=label):
                    instance = base(f"complete_{outcome}_distinct_receipts_valid")
                    instance["receipt_ids"] = ids[:length]
                    self.assert_validity("CompleteRequest", instance, expected, label)

    def test_all_completion_outcomes_reject_nonadjacent_duplicate_receipts(self):
        for outcome in ("succeeded", "failed", "cancelled", "uncertain"):
            instance = base(f"complete_{outcome}_distinct_receipts_valid")
            instance["receipt_ids"].append(instance["receipt_ids"][0])
            with self.subTest(outcome=outcome):
                self.assert_validity("CompleteRequest", instance, False, outcome + "_nonadjacent_duplicate")

    def test_event_data_keeps_existing_object_type(self):
        for event_type in FIXTURE["event_types"]:
            original = base(event_type.replace(".", "_") + "_valid")
            for value in (None, 1, True, [], "synthetic-marker"):
                label = f"{event_type}_data_type_{type(value).__name__}"
                with self.subTest(case=label):
                    instance = copy.deepcopy(original)
                    instance["data"] = value
                    self.assert_validity("ExecutionEvent", instance, False, label)

    def test_failure_events_apply_shared_failure_detail_types_and_bounds(self):
        invalid_details = (
            {"code": 1, "message": "Synthetic"},
            {"code": "X", "message": "Synthetic"},
            {"code": "SYNTHETIC_FAILURE", "message": {}},
            {"code": "SYNTHETIC_FAILURE", "message": "中" * 2049},
            {"code": "SYNTHETIC_FAILURE", "message": "Synthetic", "retryable": "false"},
            {"code": "SYNTHETIC_FAILURE", "message": "Synthetic", "synthetic_extra": True},
        )
        valid_details = (
            {"code": "SYNTHETIC_FAILURE", "message": ""},
            {"code": "SYNTHETIC_FAILURE", "message": "中" * 2048, "retryable": True},
        )
        for event_type in FIXTURE["failed_event_types"]:
            for expected, details in ((False, invalid_details), (True, valid_details)):
                for index, detail in enumerate(details):
                    label = f"{event_type}_shared_detail_valid_{expected}_case_{index}"
                    with self.subTest(case=label):
                        instance = base(event_type.replace(".", "_") + "_valid")
                        instance["data"]["error"] = copy.deepcopy(detail)
                        self.assert_validity("ExecutionEvent", instance, expected, label)

    def test_failure_detail_base_contract_is_preserved(self):
        for outcome in ("failed",):
            instance = base(f"complete_{outcome}_distinct_receipts_valid")
            instance["error"] = {"code": "SYNTHETIC_FAILURE", "message": "", "retryable": True}
            self.assert_validity("CompleteRequest", instance, True, "failure_detail_empty_message_kept")
            instance["error"]["retryable"] = "false"
            self.assert_validity("CompleteRequest", instance, False, "failure_detail_retryable_still_boolean")

    def test_event_core_fields_and_closed_top_level_are_preserved(self):
        for event_type in FIXTURE["event_types"]:
            for field in ("event_id", "sequence", "occurred_at", "type"):
                label = f"{event_type}_missing_{field}"
                with self.subTest(case=label):
                    instance = base(event_type.replace(".", "_") + "_valid")
                    del instance[field]
                    self.assert_validity("ExecutionEvent", instance, False, label)

    def test_schema_validation_does_not_mutate_any_reviewed_input(self):
        for case in FIXTURE["cases"]:
            with self.subTest(case=case["case_id"]):
                instance = copy.deepcopy(case["input"])
                before = copy.deepcopy(instance)
                list(validator(case["schema"]).iter_errors(instance))
                self.assertEqual(instance, before)


def fixture_test(case):
    def test(self):
        self.check_fixture(case)
    test.__doc__ = "Reviewed JSON Schema case: " + case["case_id"]
    return test


for _case in FIXTURE["cases"]:
    setattr(ExecutionEvidenceContractTests, "test_fixture_" + _case["case_id"], fixture_test(_case))


if __name__ == "__main__":
    unittest.main()
