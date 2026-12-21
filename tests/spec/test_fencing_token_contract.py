"""ADR-0018 offline token shapes; no lease or authorization proof."""
from __future__ import annotations

import io
from tools.m0_trace_migration import normalize_traceability_bytes
import copy
import csv
import hashlib
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource, Unresolvable

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "docs/test-fixtures/s3-fencing-token-v1.json"
PLAN_PATH = ROOT / "docs/test-plans/s3-fencing-token-v1.md"
OPENAPI_PATH = ROOT / "docs/contracts/openapi.json"
FIXTURE = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
OPENAPI = json.loads(OPENAPI_PATH.read_text(encoding="utf-8"))
SCHEMAS = OPENAPI["components"]["schemas"]
WORKFLOW = json.loads((ROOT / "docs/contracts/workflow.schema.json").read_text(encoding="utf-8"))
FIXTURE_SHA256 = "cbb5a27e2944add2ca94bd82bdceaf1f545b5601689ef595918aacbccf482413"
PLAN_SHA256 = "be68298042c75877a03a351b9a37f91d6a8f613a960b59f81e7e9257291f673c"
BASELINE_SHA256 = "4c9de69552e555fee229bbadecce07440f58cdd88b70cb73e126270bcbc386e6"
OLD_PATTERN = r"^[1-9][0-9]*$"
NEW_PATTERN = r"^[1-9][0-9]*(?![\s\S])"
BASE_URI = "https://shadow-rpa.invalid/contracts/openapi.json"
WORKFLOW_URI = "https://shadow-rpa.invalid/contracts/workflow.schema.json"
DIRECT_SCHEMAS = {
    "ClaimResponse", "HeartbeatRequest", "HeartbeatResponse", "EventBatchRequest",
    "RecordsRequest", "CompleteRequest", "AttemptStatus", "ArtifactUploadRequest",
    "ArtifactConfirmRequest", "CancelObservedRequest", "CancelObservation",
    "CancelCommandStatus",
}


def deny_retrieval(uri):
    raise NoSuchResource(ref=uri)


REGISTRY = Registry(retrieve=deny_retrieval).with_resource(
    WORKFLOW_URI, Resource.from_contents(WORKFLOW),
)


def wrapper(name):
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": BASE_URI, "$ref": "#/components/schemas/" + name,
            "components": {"schemas": SCHEMAS}}


def validator(name):
    return Draft202012Validator(wrapper(name), registry=REGISTRY, format_checker=FormatChecker())


class FencingTokenContractTests(unittest.TestCase):
    def check_vectors(self, template=None):
        name = template["schema"] if template else "FencingToken"
        check = validator(name)
        for vector in FIXTURE["vectors"]:
            with self.subTest(vector=vector["case_id"]):
                instance = copy.deepcopy(template["input"] if template else vector["value"])
                if template:
                    target = instance
                    for key in template["token_path"][:-1]:
                        target = target[key]
                    target[template["token_path"][-1]] = copy.deepcopy(vector["value"])
                before = copy.deepcopy(instance)
                errors = list(check.iter_errors(instance))
                self.assertEqual(instance, before, "validator mutated its input")
                self.assertEqual(not errors, vector["expected_valid"],
                                 "schema=" + name + "; template=" +
                                 (template["case_id"] if template else "scalar") +
                                 "; failed_keywords=" + str(sorted({str(e.validator) for e in errors})))

    def test_scalar_vectors(self):
        self.check_vectors()

    def test_fixture_identity_trace_and_contexts(self):
        self.assertEqual(hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest(), FIXTURE_SHA256)
        self.assertEqual(hashlib.sha256(PLAN_PATH.read_bytes()).hexdigest(), PLAN_SHA256)
        self.assertEqual(FIXTURE["classification"], "synthetic_only")
        self.assertEqual(FIXTURE["requirement_chain"],
                         ["REQ-EXEC-003", "AC-EXEC-003-01", "T-EXEC-003-01"])
        self.assertEqual(FIXTURE["baseline_openapi_sha256"], BASELINE_SHA256)
        vectors = FIXTURE["vectors"]
        self.assertEqual((len(vectors), sum(v["expected_valid"] for v in vectors)), (49, 6))
        self.assertEqual(len({v["case_id"] for v in vectors}), 49)
        for vector in vectors:
            self.assertIs(type(vector["expected_valid"]), bool)
            self.assertTrue(vector["contract_rule"])
        contexts = FIXTURE["context_only_cases"]
        self.assertEqual(len(contexts), 6)
        self.assertEqual(len({c["case_id"] for c in contexts}), 6)
        for context in contexts:
            self.assertEqual((context["status"], context["evidence"]), ("planned", "not_run"))
        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 42)
        self.assertTrue(any(row["test_id"] == "T-EXEC-003-01" for row in rows))
        for row in rows:
            self.assertEqual((row["status"], row["evidence"]), ("planned", "not_run"))

    def test_meta_schemas_and_original_local_references(self):
        names = DIRECT_SCHEMAS | {"FencingToken"}
        for name in sorted(names):
            Draft202012Validator.check_schema(SCHEMAS[name])
            Draft202012Validator.check_schema(wrapper(name))
        Draft202012Validator.check_schema(WORKFLOW)
        external_refs = []

        def visit(node):
            if isinstance(node, dict):
                if "$ref" in node:
                    ref = node["$ref"]
                    if ref.startswith("#/"):
                        target = OPENAPI
                        for part in ref[2:].split("/"):
                            target = target[part.replace("~1", "/").replace("~0", "~")]
                    else:
                        external_refs.append(ref)
                for child in node.values():
                    visit(child)
            elif isinstance(node, list):
                for child in node:
                    visit(child)
        visit(SCHEMAS)
        self.assertEqual(external_refs, ["./workflow.schema.json"])
        self.assertEqual(REGISTRY.contents(WORKFLOW_URI), WORKFLOW)
        self.assertFalse(validator("Uuid").is_valid("not-a-uuid"))

    def test_unregistered_remote_reference_is_denied(self):
        remote = Draft202012Validator({"$ref": "https://schema.invalid/fencing-must-not-retrieve"},
                                     registry=REGISTRY)
        with self.assertRaises(Unresolvable):
            list(remote.iter_errors({}))

    def test_exact_direct_shared_reference_paths(self):
        paths = []

        def visit(node, path=()):
            if isinstance(node, dict):
                if node.get("$ref") == "#/components/schemas/FencingToken":
                    self.assertEqual(node, {"$ref": "#/components/schemas/FencingToken"})
                    paths.append(path)
                for key, child in node.items():
                    visit(child, path + (key,))
            elif isinstance(node, list):
                for index, child in enumerate(node):
                    visit(child, path + (index,))
        visit(OPENAPI)
        expected = {("components", "schemas", name, "properties", "fencing_token")
                    for name in DIRECT_SCHEMAS}
        self.assertEqual(len(paths), 12)
        self.assertEqual(set(paths), expected)
        self.assertEqual(set(FIXTURE["direct_reference_schemas"]), DIRECT_SCHEMAS)

    def test_complete_template_baselines_and_nested_paths(self):
        templates = FIXTURE["templates"]
        self.assertEqual(len(templates), 22)
        self.assertEqual(len({t["case_id"] for t in templates}), 22)
        direct = {t["schema"] for t in templates if t["token_path"] == ["fencing_token"]}
        self.assertEqual(direct, DIRECT_SCHEMAS)
        nested = {(t["schema"], tuple(t["token_path"])) for t in templates
                  if t["token_path"] != ["fencing_token"]}
        self.assertEqual(nested, {
            ("CancelCommandStatus", ("observation", "fencing_token")),
            ("AttemptStatus", ("cancel_command", "fencing_token")),
            ("AttemptStatus", ("cancel_command", "observation", "fencing_token")),
        })
        for template in templates:
            with self.subTest(template=template["case_id"]):
                instance = copy.deepcopy(template["input"])
                target = instance
                for key in template["token_path"]:
                    target = target[key]
                self.assertEqual(target, "7")
                before = copy.deepcopy(instance)
                errors = list(validator(template["schema"]).iter_errors(instance))
                self.assertEqual(errors, [])
                self.assertEqual(instance, before)

    def test_only_authorized_pattern_delta_preserves_complete_openapi(self):
        preserved = copy.deepcopy(OPENAPI)
        token = preserved["components"]["schemas"]["FencingToken"]
        self.assertIn(token["pattern"], (OLD_PATTERN, NEW_PATTERN))
        token["pattern"] = OLD_PATTERN
        encoded = (json.dumps(preserved, indent=2, ensure_ascii=False) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), BASELINE_SHA256,
                         "OpenAPI changed outside the single authorized pattern")


def template_test(template):
    def test(self):
        self.check_vectors(template)
    test.__doc__ = template["case_id"] + " — complete object with only the target token replaced"
    return test


for _template in FIXTURE["templates"]:
    setattr(FencingTokenContractTests, "test_template_" + _template["case_id"],
            template_test(_template))


if __name__ == "__main__":
    unittest.main()
