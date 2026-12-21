"""REQ-WF-001 / T-WF-001-01: local DSL validation, never execution."""

from __future__ import annotations

import copy
import importlib
import importlib.util
import json
import unittest
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import shadow_rpa

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / "docs/test-fixtures/s2-workflow-v1.json").read_text(encoding="utf-8"))
ORIGINAL_FIXTURE = copy.deepcopy(FIXTURE)
BASES = {row["case_id"]: row["definition"] for row in FIXTURE["valid_cases"] + FIXTURE["auxiliary_bases"]}
SECRET = "syn_private_validation_marker"


def patched_definition(case: dict) -> dict:
    definition = copy.deepcopy(BASES[case["base_id"]])
    for operation in case["patches"]:
        target = definition
        for part in operation["path"][:-1]:
            target = target[part]
        key = operation["path"][-1]
        if operation["op"] == "set":
            target[key] = copy.deepcopy(operation["value"])
        elif operation["op"] == "remove":
            del target[key]
        else:
            raise AssertionError("Only fixed set/remove data patches are supported")
    return definition


class DSLValidationTests(unittest.TestCase):
    def tearDown(self) -> None:
        self.assertEqual(FIXTURE, ORIGINAL_FIXTURE)

    def api(self):
        self.assertIsNotNone(
            importlib.util.find_spec("shadow_rpa.workflow"),
            "REQ-WF-001 missing business API: workflow.validation.validate_workflow",
        )
        self.assertIsNotNone(
            importlib.util.find_spec("shadow_rpa.workflow.validation"),
            "REQ-WF-001 missing business API: workflow.validation.validate_workflow",
        )
        module = importlib.import_module("shadow_rpa.workflow.validation")
        self.assertTrue(callable(getattr(module, "validate_workflow", None)), "Missing validate_workflow business API")
        return module.validate_workflow

    def validate(self, definition):
        before = copy.deepcopy(definition)
        try:
            return self.api()(definition)
        finally:
            self.assertEqual(definition, before, "Validation must not mutate its input")

    def assert_result(self, result, expected: dict | None) -> None:
        self.assertIs(type(result.valid), bool)
        self.assertIs(type(result.issues), tuple)
        self.assertEqual(result.valid, expected is None)
        actual = [{"path": issue.path, "code": issue.code} for issue in result.issues]
        self.assertEqual(actual, [] if expected is None else [expected])
        for issue in result.issues:
            if hasattr(issue, "__dict__"):
                self.assertEqual(set(vars(issue)), {"path", "code"})
        self.assertNotIn(SECRET, repr(result) + str(result) + json.dumps(actual))

    def test_timeout_sum_is_not_an_execution_budget_rule(self):
        definition = copy.deepcopy(BASES["order_example"])
        self.assertGreater(sum(step["timeout_seconds"] for step in definition["steps"]), definition["execution"]["max_duration_seconds"])
        self.assert_result(self.validate(definition), None)

    def test_actual_future_source_is_rejected_before_guard_analysis(self):
        definition = copy.deepcopy(BASES["order_example"])
        definition["steps"][4]["config"]["source"]["ref"] = "steps.persist_orders.rows"
        self.assert_result(self.validate(definition), {"path": "/steps/4/config/source/ref", "code": "INVALID_STEP_REFERENCE"})

    def test_actual_future_persisted_is_rejected(self):
        definition = copy.deepcopy(BASES["multiple_persist"])
        # Obtain the actual later persist identifier from this fixed vector.
        definition["steps"][7]["config"]["persisted"]["ref"] = "steps." + definition["steps"][8]["step_id"] + ".accepted_count"
        self.assert_result(self.validate(definition), {"path": "/steps/7/config/persisted/ref", "code": "INVALID_STEP_REFERENCE"})

    def test_shared_acyclic_json_containers_are_accepted(self):
        definition = copy.deepcopy(BASES["multiple_persist"])
        first, second = definition["steps"][6], definition["steps"][8]
        second["config"] = first["config"]
        self.assertIs(first["config"], second["config"])
        self.assert_result(self.validate(definition), None)
        self.assertIs(first["config"], second["config"])

    def test_cycle_is_rejected_without_recursing_or_mutating(self):
        definition = copy.deepcopy(BASES["order_example"])
        definition[SECRET] = definition
        result = self.api()(definition)
        self.assert_result(result, {"path": "", "code": "INVALID_JSON_VALUE"})
        self.assertIs(definition[SECRET], definition)

    def test_deep_native_json_returns_schema_error_without_recursion_exception(self):
        definition = copy.deepcopy(BASES["order_example"])
        nested = None
        for _ in range(3000):
            nested = [nested]
        definition[SECRET] = nested
        result = self.api()(definition)
        self.assert_result(result, {"path": "", "code": "SCHEMA_INVALID"})
        current = definition[SECRET]
        for _ in range(3000):
            self.assertIs(type(current), list)
            self.assertEqual(len(current), 1)
            current = current[0]
        self.assertIsNone(current)

    def test_result_and_issue_are_immutable(self):
        definition = patched_definition(next(case for case in FIXTURE["invalid_cases"] if case["case_id"] == "duplicate_input"))
        result = self.validate(definition)
        self.assert_result(result, {"path": "/inputs/1/name", "code": "DUPLICATE_INPUT_NAME"})
        for name, value in (("valid", True), ("issues", ())):
            with self.assertRaises((AttributeError, TypeError)):
                setattr(result, name, value)
        for name in ("path", "code"):
            with self.assertRaises((AttributeError, TypeError)):
                setattr(result.issues[0], name, SECRET)

    def test_success_result_is_immutable(self):
        result = self.validate(copy.deepcopy(BASES["order_example"]))
        self.assert_result(result, None)
        with self.assertRaises((AttributeError, TypeError)):
            result.issues = (SECRET,)

    def test_validation_never_opens_network_and_redacts_dynamic_names(self):
        cases = [(copy.deepcopy(BASES["order_example"]), None)]
        for field in ("$schema", "$ref"):
            definition = copy.deepcopy(BASES["order_example"])
            definition[field] = "https://example.invalid/" + SECRET
            cases.append((definition, {"path": "", "code": "SCHEMA_INVALID"}))
        definition = copy.deepcopy(BASES["order_example"])
        definition[SECRET] = {"password": SECRET}
        cases.append((definition, {"path": "", "code": "SCHEMA_INVALID"}))
        definition = copy.deepcopy(BASES["order_example"])
        definition["steps"][1]["config"]["params"] = {SECRET: {"ref": "inputs." + SECRET}}
        cases.append((definition, {"path": "/steps/1/config/params/*/ref", "code": "UNKNOWN_INPUT_REFERENCE"}))
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("Validation attempted network access"))) for target in (
                "socket.create_connection", "socket.getaddrinfo", "socket.socket.connect",
                "socket.socket.connect_ex", "urllib.request.urlopen",
            )]
            for definition, expected in cases:
                with self.subTest(expected=expected):
                    self.assert_result(self.validate(definition), expected)
            for guard in guards:
                guard.assert_not_called()


def valid_check(case):
    def check(self):
        self.assert_result(self.validate(copy.deepcopy(case["definition"])), None)
    return check


def invalid_check(case):
    def check(self):
        self.assert_result(self.validate(patched_definition(case)), case["expected_issue"])
    return check


def boundary_check(value_factory):
    def check(self):
        value = value_factory()
        self.assert_result(self.api()(value), {"path": "", "code": "INVALID_JSON_VALUE"})
    return check


for vector in FIXTURE["valid_cases"]:
    setattr(DSLValidationTests, "test_valid_" + vector["case_id"], valid_check(vector))
for vector in FIXTURE["invalid_cases"]:
    setattr(DSLValidationTests, "test_invalid_" + vector["case_id"], invalid_check(vector))
for name, factory in {
    "non_string_key": lambda: {1: "value"}, "tuple": lambda: (),
    "decimal": lambda: Decimal("1"), "nan": lambda: float("nan"),
    "infinity": lambda: float("inf"), "negative_infinity": lambda: float("-inf"),
    "object": object,
}.items():
    setattr(DSLValidationTests, "test_json_boundary_" + name, boundary_check(factory))
for base_type, value in ((dict, {}), (list, []), (str, "text"), (int, 1), (float, 1.0)):
    subclass = type("Custom" + base_type.__name__, (base_type,), {})
    setattr(DSLValidationTests, "test_json_subclass_" + base_type.__name__, boundary_check(lambda cls=subclass, value=value: cls(value)))


if __name__ == "__main__":
    unittest.main()
