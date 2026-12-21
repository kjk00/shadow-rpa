"""Supplemental complete-wire contract vectors for ADR-0016.

This offline schema gate does not prove HTTP, reducer, lease, persistence, or
business acceptance behavior. All fixtures contain synthetic identifiers.
"""

from __future__ import annotations

import calendar
import copy
import json
from pathlib import Path
import re
import unittest

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry
from referencing.exceptions import NoSuchResource, Unresolvable


ROOT = Path(__file__).resolve().parents[2]
OPENAPI = json.loads((ROOT / "docs/contracts/openapi.json").read_text(encoding="utf-8"))
FIXTURE = json.loads(
    (ROOT / "docs/test-fixtures/s3-event-envelope-edge-v1.json").read_text(encoding="utf-8")
)
SCHEMAS = OPENAPI["components"]["schemas"]
DATE_TIME_PATTERN = re.compile(
    r"(?P<year>[0-9]{4})-(?P<month>[0-9]{2})-(?P<day>[0-9]{2})[Tt]"
    r"(?P<hour>[0-9]{2}):(?P<minute>[0-9]{2}):(?P<second>[0-9]{2})"
    r"(?:\.(?P<fraction>[0-9]+))?"
    r"(?P<zone>Z|z|(?P<offset_sign>[+-])(?P<offset_hour>[0-9]{2}):(?P<offset_minute>[0-9]{2}))"
)


def is_project_date_time(value: object) -> bool:
    """Validate the frozen RFC3339 subset without truncating long fractions."""
    if not isinstance(value, str):
        return False
    match = DATE_TIME_PATTERN.fullmatch(value)
    if match is None:
        return False

    try:
        year, month, day = (int(match.group(name)) for name in ("year", "month", "day"))
        hour, minute, second = (int(match.group(name)) for name in ("hour", "minute", "second"))
        if not 1 <= month <= 12:
            return False
        if not 0 <= hour <= 23 or not 0 <= minute <= 59 or not 0 <= second <= 59:
            return False
        if day < 1 or day > calendar.monthrange(year, month)[1]:
            return False

        offset_hour, offset_minute = match.group("offset_hour"), match.group("offset_minute")
        if offset_hour is not None and (int(offset_hour) > 23 or int(offset_minute) > 59):
            return False
    except (TypeError, ValueError, OverflowError):
        return False
    # -00:00 has a valid UTC instant with an unknown local offset; it is valid.
    return True


EDGE_FORMAT_CHECKER = FormatChecker()
EDGE_FORMAT_CHECKER.checks("date-time")(is_project_date_time)


def deny_retrieval(uri: str):
    raise NoSuchResource(ref=uri)


def schema_wrapper(name: str) -> dict:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": "#/components/schemas/" + name,
        "components": {"schemas": SCHEMAS},
    }


def validator(name: str) -> Draft202012Validator:
    return Draft202012Validator(
        schema_wrapper(name),
        format_checker=EDGE_FORMAT_CHECKER,
        registry=Registry(retrieve=deny_retrieval),
    )


def materialize(vector: dict) -> str:
    if "value" in vector:
        return vector["value"]
    return vector["prefix"] + vector["repeat_character"] * vector["repeat_count"]


def template(case_id: str) -> dict:
    return copy.deepcopy(next(item["event"] for item in FIXTURE["event_templates"]["steps"]
                              if item["case_id"] == case_id))


class ExecutionEventEdgeContractTests(unittest.TestCase):
    def assert_schema_validity(self, schema_name: str, instance: dict, expected: bool,
                               case_id: str) -> None:
        errors = list(validator(schema_name).iter_errors(instance))
        failed_keywords = sorted({str(error.validator) for error in errors})
        self.assertEqual(
            not errors,
            expected,
            f"case={case_id}; schema={schema_name}; failed_keywords={failed_keywords}",
        )

    def assert_date_time_vector(self, vector: dict, event_case_id: str) -> None:
        value = vector["value"]
        self.assertNotIn("date-time", FormatChecker().checkers)
        checker = EDGE_FORMAT_CHECKER
        self.assertIn("date-time", checker.checkers, f"case={vector['case_id']}; checker=date-time")
        self.assertEqual(
            checker.conforms(value, "date-time"),
            vector["expected_valid"],
            f"case={vector['case_id']}; checker=date-time",
        )
        instance = template(event_case_id)
        instance["occurred_at"] = value
        self.assert_schema_validity("ExecutionEvent", instance, vector["expected_valid"], vector["case_id"])
        request = {"fencing_token": FIXTURE["request_template"]["fencing_token"], "events": [instance]}
        self.assert_schema_validity("EventBatchRequest", request, vector["expected_valid"], vector["case_id"])

    def assert_step_id_vector(self, vector: dict, event_case: dict) -> None:
        instance = copy.deepcopy(event_case["event"])
        instance["step_id"] = materialize(vector)
        expected = vector["expected_valid"]
        self.assert_schema_validity("ExecutionEvent", instance, expected, vector["case_id"])
        request = {"fencing_token": FIXTURE["request_template"]["fencing_token"], "events": [instance]}
        self.assert_schema_validity("EventBatchRequest", request, expected, vector["case_id"])

    def test_date_time_checker_is_registered_and_executes(self) -> None:
        self.assertNotIn("date-time", FormatChecker().checkers)
        checker = EDGE_FORMAT_CHECKER
        self.assertIn("date-time", checker.checkers)
        for vector in FIXTURE["date_time_vectors"]:
            with self.subTest(case_id=vector["case_id"]):
                self.assertEqual(
                    checker.conforms(vector["value"], "date-time"),
                    vector["expected_valid"],
                    f"case={vector['case_id']}; checker=date-time",
                )
        self.assertFalse(checker.conforms("not-a-date-time", "date-time"), "case=checker_rejects_bad")

    def test_complete_date_time_vectors_at_event_and_nested_request_paths(self) -> None:
        for vector in FIXTURE["date_time_vectors"]:
            with self.subTest(case_id=vector["case_id"]):
                self.assert_date_time_vector(vector, "step_started")

    def test_step_id_vectors_cover_all_seven_complete_step_events(self) -> None:
        for event_case in FIXTURE["event_templates"]["steps"]:
            for vector in FIXTURE["step_id_vectors"]:
                with self.subTest(event_case=event_case["case_id"], case_id=vector["case_id"]):
                    self.assert_step_id_vector(vector, event_case)

    def test_meta_schema_local_references_and_offline_retrieval(self) -> None:
        self.assertNotIn("date-time", FormatChecker().checkers)
        for name in ("ExecutionEvent", "EventBatchRequest", "DateTime", "FailureDetail", "Uuid", "FencingToken"):
            with self.subTest(schema=name):
                Draft202012Validator.check_schema(SCHEMAS[name])
                Draft202012Validator.check_schema(schema_wrapper(name))

        failure = next(item["event"] for item in FIXTURE["event_templates"]["steps"]
                       if item["case_id"] == "step_failed")
        self.assert_schema_validity("ExecutionEvent", failure, True, "local_failure_detail_ref")
        attempt = copy.deepcopy(FIXTURE["event_templates"]["attempt"])
        self.assert_schema_validity("ExecutionEvent", attempt, True, "local_attempt_event_ref")

        remote_uri = "https://schema.invalid/execution-event-edge-must-not-retrieve"
        remote = Draft202012Validator({"$ref": remote_uri}, registry=Registry(retrieve=deny_retrieval))
        with self.assertRaises(Unresolvable):
            list(remote.iter_errors({}))

    def test_event_and_nested_request_validation_do_not_mutate_inputs(self) -> None:
        instance = template("step_uncertain")
        before = copy.deepcopy(instance)
        list(validator("ExecutionEvent").iter_errors(instance))
        self.assertEqual(instance, before, "case=input_not_mutated; schema=ExecutionEvent")

        request = {"fencing_token": FIXTURE["request_template"]["fencing_token"], "events": [instance]}
        request_before = copy.deepcopy(request)
        list(validator("EventBatchRequest").iter_errors(request))
        self.assertEqual(request, request_before, "case=input_not_mutated; schema=EventBatchRequest")


if __name__ == "__main__":
    unittest.main()
