"""ADR-0017 offline wire shapes; no runtime authorization/transaction proof."""
from __future__ import annotations

import io
from tools.m0_trace_migration import normalize_traceability_bytes
import calendar
import copy
import csv
import hashlib
import json
from pathlib import Path
import re
import unittest

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry
from referencing.exceptions import NoSuchResource, Unresolvable

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "docs/test-fixtures/s3-cancel-observation-v1.json"
FIXTURE = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
OPENAPI = json.loads((ROOT / "docs/contracts/openapi.json").read_text(encoding="utf-8"))
SCHEMAS = OPENAPI["components"]["schemas"]
FIXTURE_SHA256 = "430c638cd46456c7034e6c5ad1a4307b0de61e327e6ca0cacb2928c1520c8bf1"
DATE_PATTERN = re.compile(
    r"([0-9]{4})-([0-9]{2})-([0-9]{2})[Tt]([0-9]{2}):([0-9]{2}):([0-9]{2})"
    r"(?:\.[0-9]+)?(?:[Zz]|[+-]([0-9]{2}):([0-9]{2}))"
)


def valid_date_time(value):
    """Provide the missing optional format checker on this test instance only."""
    if not isinstance(value, str):
        return False
    match = DATE_PATTERN.fullmatch(value)
    if match is None:
        return False
    year, month, day, hour, minute, second = map(int, match.groups()[:6])
    if not 1 <= month <= 12 or not 1 <= day <= calendar.monthrange(year, month)[1]:
        return False
    if hour > 23 or minute > 59 or second > 59:
        return False
    offset_hour, offset_minute = match.groups()[6:]
    return offset_hour is None or (int(offset_hour) <= 23 and int(offset_minute) <= 59)


CHECKER = FormatChecker()
CHECKER.checks("date-time")(valid_date_time)


def deny_retrieval(uri):
    raise NoSuchResource(ref=uri)


def wrapper(name):
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "$ref": "#/components/schemas/" + name,
            "components": {"schemas": SCHEMAS}}


def validator(name):
    return Draft202012Validator(wrapper(name), format_checker=CHECKER,
                                registry=Registry(retrieve=deny_retrieval))


def local_ref(ref):
    if not ref.startswith("#/"):
        raise AssertionError("contract reference must remain local")
    result = OPENAPI
    for part in ref[2:].split("/"):
        result = result[part.replace("~1", "/").replace("~0", "~")]
    return result


def resolve(value):
    return local_ref(value["$ref"]) if "$ref" in value else value


class CancelObservationContractTests(unittest.TestCase):
    def check_case(self, case):
        name = case["schema"]
        self.assertTrue(name in SCHEMAS, "missing ADR-0017 contract: " + name)
        instance = copy.deepcopy(case["input"])
        before = copy.deepcopy(instance)
        errors = list(validator(name).iter_errors(instance))
        keywords = sorted({str(error.validator) for error in errors})
        self.assertEqual(not errors, case["expected_valid"],
                         "case=" + case["case_id"] + "; schema=" + name +
                         "; failed_keywords=" + str(keywords))
        self.assertEqual(instance, before, "case=" + case["case_id"] + "; input mutated")

    def test_fixture_identity_oracle_and_planned_contexts(self):
        self.assertEqual(hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest(), FIXTURE_SHA256)
        self.assertEqual(FIXTURE["classification"], "synthetic_only")
        self.assertEqual(FIXTURE["requirement_chain"],
                         ["REQ-EXEC-005", "AC-EXEC-005-01", "T-EXEC-005-02"])
        self.assertEqual(FIXTURE["parent_test_id"], "T-EXEC-005-01")
        cases = FIXTURE["cases"]
        self.assertEqual((len(cases), sum(c["expected_valid"] for c in cases)), (167, 23))
        self.assertEqual(len({c["case_id"] for c in cases}), 167)
        for case in cases:
            self.assertIs(type(case["expected_valid"]), bool)
            self.assertTrue(case["contract_rule"])
        contexts = FIXTURE["context_only_cases"]
        self.assertEqual(len(contexts), 12)
        self.assertEqual(len({c["case_id"] for c in contexts}), 12)
        for context in contexts:
            self.assertEqual((context["status"], context["evidence"]), ("planned", "not_run"))
        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 42)
        self.assertTrue(any(r["test_id"] == "T-EXEC-005-01" for r in rows))
        for row in rows:
            self.assertEqual((row["status"], row["evidence"]), ("planned", "not_run"))

    def test_meta_schema_and_complete_local_references(self):
        names = {c["schema"] for c in FIXTURE["cases"]} | {"Uuid", "FencingToken", "UtcTimestamp"}
        self.assertFalse(names - SCHEMAS.keys(), "missing ADR-0017 schemas: " + str(sorted(names - SCHEMAS.keys())))
        for name in sorted(names):
            Draft202012Validator.check_schema(SCHEMAS[name])
            Draft202012Validator.check_schema(wrapper(name))

        def visit(node):
            if isinstance(node, dict):
                if "$ref" in node:
                    local_ref(node["$ref"])
                for value in node.values():
                    visit(value)
            elif isinstance(node, list):
                for value in node:
                    visit(value)
        for name in sorted(names):
            visit(SCHEMAS[name])
        for path in ("/jobs/{job_id}/cancel", "/agents/attempts/{attempt_id}/cancel-observed"):
            visit(OPENAPI["paths"][path])
        self.assertFalse(validator("Uuid").is_valid("not-a-uuid"))
        self.assertFalse(validator("FencingToken").is_valid("0"))

    def test_date_checker_executes_without_global_format_mutation(self):
        self.assertIn("date-time", CHECKER.checkers)
        self.assertNotIn("date-time", FormatChecker().checkers)
        time_cases = [c for c in FIXTURE["cases"] if c["case_id"].startswith("receipt_time_")]
        self.assertEqual(len(time_cases), 16)
        for case in time_cases:
            with self.subTest(case_id=case["case_id"]):
                value = case["input"]["observed_at"]
                self.assertEqual(validator("UtcTimestamp").is_valid(value), case["expected_valid"],
                                 "case=" + case["case_id"] + "; schema=UtcTimestamp")
        self.assertFalse(CHECKER.conforms("2026-02-29T00:00:00Z", "date-time"))
        self.assertTrue(CHECKER.conforms("2024-02-29T00:00:00Z", "date-time"))

    def test_remote_reference_retrieval_is_explicitly_denied(self):
        uri = "https://schema.invalid/cancel-observation-must-not-retrieve"
        remote = Draft202012Validator({"$ref": uri}, registry=Registry(retrieve=deny_retrieval))
        with self.assertRaises(Unresolvable):
            list(remote.iter_errors({}))

    def check_route(self, path, expected_security, path_name, response_schema, request_schema=None):
        self.assertTrue(path in OPENAPI["paths"], "missing ADR-0017 route: " + path)
        item = OPENAPI["paths"][path]
        self.assertIn("post", item)
        operation = item["post"]
        self.assertEqual(operation.get("security", OPENAPI["security"]), expected_security)
        params = [resolve(p) for p in item.get("parameters", []) + operation.get("parameters", [])]
        by_name = {p["name"]: p for p in params}
        self.assertIn(path_name, by_name)
        path_param = by_name[path_name]
        self.assertEqual((path_param["in"], path_param["required"]), ("path", True))
        self.assertEqual(resolve(path_param["schema"])["format"], "uuid")
        self.assertIn("Idempotency-Key", by_name)
        idem = by_name["Idempotency-Key"]
        self.assertEqual((idem["in"], idem["required"]), ("header", True))
        self.assertEqual(idem["schema"]["type"], "string")
        self.assertEqual((idem["schema"]["minLength"], idem["schema"]["maxLength"]), (1, 255))
        self.assertTrue({"200", "401", "403", "404", "409", "422", "503"} <= operation["responses"].keys())
        self.assertEqual(operation["responses"]["200"]["content"]["application/json"]["schema"],
                         {"$ref": "#/components/schemas/" + response_schema})
        if request_schema is None:
            self.assertNotIn("requestBody", operation)
        else:
            self.assertIs(operation["requestBody"]["required"], True)
            self.assertEqual(operation["requestBody"]["content"]["application/json"]["schema"],
                             {"$ref": "#/components/schemas/" + request_schema})

    def test_user_cancel_route_authentication_shape(self):
        self.check_route("/jobs/{job_id}/cancel", [{"userBearerAuth": []}],
                         "job_id", "JobCancelResponse")
        scheme = OPENAPI["components"]["securitySchemes"]["userBearerAuth"]
        self.assertEqual((scheme["type"], scheme["scheme"]), ("http", "bearer"))

    def test_agent_observation_route_authentication_shape(self):
        self.check_route("/agents/attempts/{attempt_id}/cancel-observed", [{"agentBearerAuth": ["agent:execute"]}],
                         "attempt_id", "CancelObservation", "CancelObservedRequest")

    def test_recovery_stays_get_with_attempt_status_response(self):
        operation = OPENAPI["paths"]["/agents/attempts/{attempt_id}"]["get"]
        self.assertEqual(operation.get("security", OPENAPI["security"]), [{"agentBearerAuth": ["agent:execute"]}])
        self.assertNotIn("requestBody", operation)
        self.assertEqual(operation["responses"]["200"]["content"]["application/json"]["schema"],
                         {"$ref": "#/components/schemas/AttemptStatus"})


def fixture_test(case):
    def test(self):
        self.check_case(case)
    test.__doc__ = case["case_id"] + " — " + case["contract_rule"]
    return test


for _case in FIXTURE["cases"]:
    setattr(CancelObservationContractTests, "test_fixture_" + _case["case_id"], fixture_test(_case))


if __name__ == "__main__":
    unittest.main()
