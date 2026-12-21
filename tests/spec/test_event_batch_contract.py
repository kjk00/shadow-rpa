"""ADR-0015 request-shape contract; no HTTP, ledger, lease or UAT proof.

Fixed expected validity was reviewed before Schema repair. Diagnostics exclude
payload contents, and tests do not depend on evidence omitted from the image.
"""
from __future__ import annotations

import io
from tools.m0_trace_migration import normalize_traceability_bytes
import copy
import csv
import hashlib
import itertools
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry
from referencing.exceptions import NoSuchResource, Unresolvable


ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "docs/test-fixtures/s3-event-batch-contract-v1.json"
FIXTURE = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
OPENAPI = json.loads((ROOT / "docs/contracts/openapi.json").read_text(encoding="utf-8"))
SCHEMAS = OPENAPI["components"]["schemas"]
FIXTURE_SHA256 = "733fe42e8f33ea81dde0f35ba965701126e20d1f491544a33c7631147c446134"
PRESERVED_OPENAPI_SHA256 = "ef899628c5f2d9c14f5aaf412a8d42ac470aa85b2507ec47304fc70357df54e2"
ADR = "0015-event-batch-request-boundary.md"


def deny_retrieval(uri):
    raise NoSuchResource(ref=uri)


def wrapper(name):
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": "#/components/schemas/" + name,
        "components": {"schemas": SCHEMAS},
    }


def validator(name):
    # This environment has no date-time checker. Configuration alone does
    # not establish format coverage; occurred_at regression tests use type.
    return Draft202012Validator(wrapper(name), format_checker=FormatChecker(),
                                  registry=Registry(retrieve=deny_retrieval))


class EventBatchContractTests(unittest.TestCase):
    def check_case(self, case):
        instance = copy.deepcopy(case["input"])
        before = copy.deepcopy(instance)
        errors = list(validator(case["schema"]).iter_errors(instance))
        keywords = sorted({str(error.validator) for error in errors})
        self.assertEqual(not errors, case["expected_valid"],
                         "case=" + case["case_id"] + "; failed_keywords=" + str(keywords))
        self.assertTrue(instance == before, "case=" + case["case_id"] + "; input mutated")

    def test_meta_schema_and_actual_local_references(self):
        for name in ("EventBatchRequest", "ExecutionEvent", "FailureDetail", "Uuid", "FencingToken"):
            with self.subTest(schema=name):
                Draft202012Validator.check_schema(SCHEMAS[name])
                Draft202012Validator.check_schema(wrapper(name))
        good = next(c for c in FIXTURE["cases"] if c["case_id"] == "single_attempt_failed")
        self.check_case(good)
        self.assertFalse(validator("FailureDetail").is_valid({"message": "Synthetic"}))
        self.assertFalse(validator("Uuid").is_valid("not-a-uuid"))
        self.assertFalse(validator("FencingToken").is_valid("0"))
        sample = copy.deepcopy(good["input"]["events"][0])
        sample["occurred_at"] = None
        self.assertFalse(validator("ExecutionEvent").is_valid(sample))

    def test_remote_retrieval_is_explicitly_denied(self):
        seen = []

        def deny(uri):
            seen.append(uri)
            raise NoSuchResource(ref=uri)

        remote = "https://schema.invalid/s3-event-batch-contract-must-not-retrieve"
        check = Draft202012Validator({"$ref": remote}, registry=Registry(retrieve=deny))
        with self.assertRaises(Unresolvable):
            list(check.iter_errors({}))
        self.assertEqual(seen, [remote])

    def test_fixture_identity_matrix_trace_and_contexts(self):
        self.assertEqual(hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest(), FIXTURE_SHA256)
        self.assertEqual(FIXTURE["classification"], "synthetic_only")
        self.assertEqual(FIXTURE["status"], "oracle_draft_pending_independent_ready")
        self.assertEqual(FIXTURE["requirement_chain"], ["REQ-EXEC-001", "AC-EXEC-001-01", "T-EXEC-001-01"])
        cases = FIXTURE["cases"]
        self.assertEqual(len(cases), 195)
        self.assertEqual(len({c["case_id"] for c in cases}), 195)
        self.assertEqual(sum(c["expected_valid"] for c in cases), 73)
        types = set(FIXTURE["step_event_types"]) | set(FIXTURE["attempt_event_types"])
        self.assertEqual((len(FIXTURE["step_event_types"]), len(FIXTURE["attempt_event_types"])), (7, 3))
        matrix = [c for c in cases if c["case_id"].startswith("pair_")]
        self.assertEqual(len(matrix), 100)
        self.assertEqual(sum(c["expected_valid"] for c in matrix), 49)
        self.assertEqual({tuple(e["type"] for e in c["input"]["events"]) for c in matrix},
                         set(itertools.product(types, repeat=2)))
        for case in cases:
            self.assertEqual(set(case), {"case_id", "schema", "input", "expected_valid", "contract_rule"})
            self.assertEqual(case["schema"], "EventBatchRequest")
            self.assertIs(type(case["expected_valid"]), bool)
            self.assertTrue(case["contract_rule"])
        contexts = FIXTURE["context_only_cases"]
        self.assertEqual(len(contexts), 13)
        self.assertEqual(len({c["case_id"] for c in contexts}), 13)
        case_ids = {c["case_id"] for c in cases}
        for context in contexts:
            self.assertEqual((context["status"], context["evidence"]), ("planned", "not_run"))
            self.assertIn(context["schema_case_id"], case_ids)
            self.assertEqual(context["planned_layer"], "service_semantics_and_real_dependency_acceptance")
        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 42)
        for row in rows:
            self.assertEqual((row["status"], row["evidence"]), ("planned", "not_run"))

    def test_public_event_array_bounds_and_two_branches(self):
        request = SCHEMAS["EventBatchRequest"]
        self.assertEqual(set(request["required"]), {"fencing_token", "events"})
        self.assertIs(request["additionalProperties"], False)
        self.assertEqual(set(request["properties"]), {"fencing_token", "events"})
        events = request["properties"]["events"]
        self.assertEqual((events["type"], events["minItems"], events["maxItems"]), ("array", 1, 100))
        self.assertEqual(events["items"], {"$ref": "#/components/schemas/ExecutionEvent"})
        self.assertNotIn("uniqueItems", events)
        self.assertEqual(len(events.get("oneOf", [])), 2, "ADR-0015 requires two exclusive raw-array branches")

    def test_non_target_openapi_objects_preserved(self):
        preserved = copy.deepcopy(OPENAPI)
        token = preserved["components"]["schemas"]["FencingToken"]
        self.assertEqual(token["pattern"], r"^[1-9][0-9]*(?![\s\S])",
                         "ADR-0018 authorizes only the exact absolute-end token pattern")
        # Undo this separately reviewed single-field delta on the private
        # comparison copy; retain all ADR-0017 checks and historical hashes.
        token["pattern"] = "^[1-9][0-9]*$"

        def remove_reviewed(container, key, expected_sha256):
            # ADR-0017 adds only these reviewed objects/fields. Check each
            # exact increment before undoing it on this private copy, so the
            # original historical digest still protects every other field.
            value = container[key]
            encoded = json.dumps(value, sort_keys=True, separators=(",", ":"),
                                 ensure_ascii=False).encode()
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), expected_sha256,
                             "unreviewed ADR-0017 increment: " + str(key))
            del container[key]

        for path, expected in {
            "/jobs/{job_id}/cancel": "ee4479aa420b3025de165ab9ce115d88fa7aa4f69cd843d06701bf7ff532b09d",
            "/agents/attempts/{attempt_id}/cancel-observed": "68427861c5d04326065f29129863d273962e11132c28ad4bd23b8d00dc384404",
        }.items():
            remove_reviewed(preserved["paths"], path, expected)
        components = preserved["components"]
        remove_reviewed(components["parameters"], "JobId",
                        "1a85cf82b1bd3353dcb97a695f9001071a6226dd379692d6fc8edc41e8dbcd2f")
        remove_reviewed(components["securitySchemes"], "userBearerAuth",
                        "6f06b0d98ff445166848386adb367f3a68c6eb6f28cdf178a63115d531e8aa5a")
        schemas = components["schemas"]
        for name, expected in {
            "JobCancelResponse": "02642d03f451314d460831d5d99b6397065aa74e01b8514541752646c7d4a405",
            "CancelObservedRequest": "1a9a85af8ad2a3c2ef4b455f3838a0b99652829ef77bb40a287af2d68e95cc4b",
            "CancelObservation": "40c93335f9f6912cdeca23082ae474a3ffe8fcaba0da9fd6589f6f85bafc0a12",
            "CancelCommandStatus": "754345e09bc20f33ee5ce8e215a55e24e6dcc65daefe445f26845aacc0426abe",
        }.items():
            remove_reviewed(schemas, name, expected)
        uuid_ref_sha256 = "9951d32ac3c7c878da53664f906da8fef29511452924b79065d16fda7dbedf57"
        remove_reviewed(schemas["HeartbeatResponse"]["properties"], "cancel_command_id", uuid_ref_sha256)
        remove_reviewed(schemas["HeartbeatResponse"], "allOf",
                        "583ea346e901a2c4493f4979e110b2b7b75919b9c74434991e3b165a19f41d6b")
        remove_reviewed(schemas["CompleteRequest"]["properties"], "cancel_observation_id", uuid_ref_sha256)
        complete_conditions = schemas["CompleteRequest"]["allOf"]
        self.assertEqual(len(complete_conditions), 3)
        remove_reviewed(complete_conditions, 2,
                        "d001964dbe1d5e3e4169d3b8c876ab1dcde2a2bd6e34952e692483cdc08d0674")
        remove_reviewed(schemas["AttemptStatus"]["properties"], "cancel_command",
                        "e957c29ef4eb6093b68e23467d8bb699386d2fcea83fc088df46f509a2697894")
        step_id = preserved["components"]["schemas"]["ExecutionEvent"]["properties"]["step_id"]
        self.assertEqual(step_id["pattern"], r"^[A-Za-z][A-Za-z0-9_-]{0,127}(?![\s\S])",
                         "ADR-0016 authorizes only the exact absolute-end step_id pattern")
        # Compare ADR-0015's frozen remainder after undoing only ADR-0016's
        # separately checked, single-property change on this private copy.
        step_id["pattern"] = "^[A-Za-z][A-Za-z0-9_-]{0,127}$"
        del preserved["components"]["schemas"]["EventBatchRequest"]
        preserved["paths"]["/agents/attempts/{attempt_id}/events"]["post"].pop("description", None)
        canonical = json.dumps(preserved, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        self.assertEqual(hashlib.sha256(canonical).hexdigest(), PRESERVED_OPENAPI_SHA256,
                         "Only ADR-0015/0016/0018 and the exactly checked ADR-0017 increments are authorized")

    def test_main_specification_crosslinks(self):
        for name in ("01-requirements.md", "04-domain-and-data.md", "contracts/agent-protocol.md",
                     "07-test-and-acceptance.md", "adr/0004-slice-readiness.md",
                     "adr/0012-execution-lifecycle-decisions.md"):
            self.assertIn(ADR, (ROOT / "docs" / name).read_text(encoding="utf-8"))
        for name in ("docs/adr/" + ADR, "docs/test-plans/s3-event-batch-contract-v1.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            for token in (*FIXTURE["requirement_chain"], "planned/not_run"):
                self.assertIn(token, text)


def fixture_test(case):
    def test(self):
        self.check_case(case)
    test.__doc__ = case["case_id"] + " — " + case["contract_rule"]
    return test


for _case in FIXTURE["cases"]:
    setattr(EventBatchContractTests, "test_fixture_" + _case["case_id"], fixture_test(_case))


if __name__ == "__main__":
    unittest.main()
