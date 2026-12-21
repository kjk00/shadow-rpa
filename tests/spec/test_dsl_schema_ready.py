"""Actual Draft 2020-12 Ready regression and packaged-resource parity.

Schema instance validation does not establish semantic/execution acceptance.
The package-resource check is reported separately when implementation is absent.
"""

from __future__ import annotations

import copy
import importlib.resources
import importlib.util
import json
import unittest
from contextlib import ExitStack
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry
from referencing.exceptions import NoSuchResource


ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "docs/contracts/workflow.schema.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((ROOT / "docs/test-fixtures/s2-workflow-v1.json").read_text(encoding="utf-8"))
BASES = {case["case_id"]: case["definition"] for case in FIXTURE["valid_cases"] + FIXTURE["auxiliary_bases"]}


def patched_definition(case):
    result = copy.deepcopy(BASES[case["base_id"]])
    for operation in case["patches"]:
        target = result
        for key in operation["path"][:-1]:
            target = target[key]
        key = operation["path"][-1]
        if operation["op"] == "set":
            target[key] = copy.deepcopy(operation["value"])
        elif operation["op"] == "remove":
            del target[key]
        else:
            raise AssertionError("Unknown fixture patch operation")
    return result


def reject_retrieval(uri):
    raise NoSuchResource(ref=uri)


def validator():
    return Draft202012Validator(
        SCHEMA, format_checker=FormatChecker(), registry=Registry(retrieve=reject_retrieval),
    )


class DSLSchemaReadyTests(unittest.TestCase):
    def test_pinned_validator_validates_actual_meta_schema_and_example(self):
        self.assertEqual(version("jsonschema"), "4.26.0")
        self.assertEqual(version("referencing"), "0.37.0")
        self.assertEqual(SCHEMA["$schema"], "https://json-schema.org/draft/2020-12/schema")
        Draft202012Validator.check_schema(SCHEMA)
        example = json.loads((ROOT / "docs/contracts/examples/collection.workflow.json").read_text(encoding="utf-8"))
        validator().validate(example)
        self.assertEqual(example, BASES["order_example"])

    def test_openapi_definition_points_to_same_authoritative_schema(self):
        api_path = ROOT / "docs/contracts/openapi.json"
        api = json.loads(api_path.read_text(encoding="utf-8"))
        definition = api["components"]["schemas"]["WorkflowSnapshot"]["properties"]["definition"]
        self.assertEqual(definition, {"$ref": "./workflow.schema.json"})
        self.assertEqual(json.loads((api_path.parent / definition["$ref"]).read_text(encoding="utf-8")), SCHEMA)

    def test_valid_fixtures_and_structural_rejections_use_real_validator(self):
        checker = validator()
        for case in FIXTURE["valid_cases"]:
            with self.subTest(valid=case["case_id"]):
                self.assertEqual(list(checker.iter_errors(case["definition"])), [])
        counts = {"schema": 0, "semantic_only": 0}
        for case in FIXTURE["invalid_cases"]:
            with self.subTest(invalid=case["case_id"]):
                errors = list(checker.iter_errors(patched_definition(case)))
                structural = case["expected_issue"]["code"] == "SCHEMA_INVALID"
                self.assertEqual(bool(errors), structural)
                counts["schema" if structural else "semantic_only"] += 1
        self.assertEqual(counts, {"schema": 24, "semantic_only": 34})

    def test_schema_validation_does_not_resolve_input_network_references(self):
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("No network in schema Ready checks"))) for target in (
                "socket.create_connection", "socket.getaddrinfo", "socket.socket.connect",
                "socket.socket.connect_ex", "urllib.request.urlopen",
            )]
            checker = validator()
            checker.validate(BASES["order_example"])
            for name in ("input_schema_override", "remote_ref_field", "invalid_uuid", "unknown_step", "platform_newline"):
                case = next(case for case in FIXTURE["invalid_cases"] if case["case_id"] == name)
                self.assertTrue(list(checker.iter_errors(patched_definition(case))))
            for guard in guards:
                guard.assert_not_called()

    def test_packaged_schema_resource_matches_authoritative_document(self):
        self.assertIsNotNone(
            importlib.util.find_spec("shadow_rpa.workflow"),
            "Missing implementation resource package shadow_rpa.workflow; docs-only Ready is separate",
        )
        resource = importlib.resources.files("shadow_rpa.workflow").joinpath("workflow.schema.json")
        self.assertTrue(resource.is_file(), "Missing packaged workflow.schema.json resource")
        self.assertEqual(json.loads(resource.read_text(encoding="utf-8")), SCHEMA)


if __name__ == "__main__":
    unittest.main()
