"""M0 static checks for the specification and contract baseline.

These checks use only the Python standard library. They validate static
evidence available before business code and dependencies exist; they do not
claim runtime or business acceptance.
"""

from __future__ import annotations

import csv
import json
import re
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[2]


def load_json(relative_path: str) -> Any:
    path = ROOT / relative_path
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def json_pointer(document: Any, pointer: str) -> Any:
    """Resolve an internal JSON Pointer used by OpenAPI refs."""
    if not pointer.startswith("#/"):
        raise AssertionError(f"only internal refs are supported: {pointer}")
    value = document
    for token in pointer[2:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            value = value[int(token)]
        else:
            value = value[token]
    return value


def collect_refs(value: Any) -> list[str]:
    refs: list[str] = []
    if isinstance(value, dict):
        ref = value.get("$ref")
        if isinstance(ref, str):
            refs.append(ref)
        for child in value.values():
            refs.extend(collect_refs(child))
    elif isinstance(value, list):
        for child in value:
            refs.extend(collect_refs(child))
    return refs


def resolve_openapi_ref(ref: str) -> Any:
    """Resolve an OpenAPI internal pointer or a local relative JSON ref."""
    if ref.startswith("#/"):
        return json_pointer(load_json("docs/contracts/openapi.json"), ref)

    parsed = urlsplit(ref)
    if parsed.scheme or parsed.netloc or parsed.query or not parsed.path:
        raise AssertionError(f"only internal or local relative refs are supported: {ref}")
    contract_dir = (ROOT / "docs/contracts").resolve()
    target = (contract_dir / unquote(parsed.path)).resolve()
    if contract_dir not in target.parents or not target.is_file():
        raise AssertionError(f"external ref escapes contract directory or is missing: {ref}")
    with target.open(encoding="utf-8") as handle:
        document = json.load(handle)
    if parsed.fragment:
        return json_pointer(document, "#/" + parsed.fragment.lstrip("/"))
    return document


class M0StaticChecks(unittest.TestCase):
    def test_contract_json_and_workflow_example_are_present_and_parseable(self) -> None:
        openapi = load_json("docs/contracts/openapi.json")
        schema = load_json("docs/contracts/workflow.schema.json")
        example = load_json("docs/contracts/examples/collection.workflow.json")
        self.assertEqual(openapi["openapi"], "3.1.0")
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(schema["properties"]["schema_version"]["const"], "1.0")
        self.assertEqual(example["schema_version"], "1.0")
        self.assertIn("components", openapi)
        self.assertIn("paths", openapi)
        self.assertTrue(example["steps"])

    def test_openapi_refs_resolve_and_api_prefix_is_consistent(self) -> None:
        openapi = load_json("docs/contracts/openapi.json")
        refs = collect_refs(openapi)
        self.assertTrue(refs)
        for ref in refs:
            with self.subTest(ref=ref):
                resolve_openapi_ref(ref)
        self.assertIn("./workflow.schema.json", refs)
        servers = openapi.get("servers", [])
        self.assertTrue(servers)
        self.assertTrue(any("/api/v1" in server.get("url", "") for server in servers))
        self.assertTrue(openapi["paths"])
        for path in openapi["paths"]:
            with self.subTest(path=path):
                self.assertTrue(path.startswith("/agents/"), path)

    def test_agent_protocol_paths_match_openapi(self) -> None:
        openapi = load_json("docs/contracts/openapi.json")
        protocol = (ROOT / "docs/contracts/agent-protocol.md").read_text(encoding="utf-8")
        path_literals = re.findall(r"`(/[^`]+)`", protocol)
        endpoint_paths = [path for path in path_literals if path.startswith(("/api/v1/agents/", "/artifacts/"))]
        self.assertTrue(endpoint_paths, "Agent protocol must document endpoint paths")
        for path in endpoint_paths:
            with self.subTest(path=path):
                self.assertTrue(path.startswith("/api/v1/agents/"), path)
                self.assertIn(path.removeprefix("/api/v1"), openapi["paths"])

    def test_markdown_relative_links_exist(self) -> None:
        link_pattern = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
        missing: list[str] = []
        for document in sorted(ROOT.rglob("*.md")):
            if ".legacy" in document.parts or ".git" in document.parts:
                continue
            text = document.read_text(encoding="utf-8")
            for target in link_pattern.findall(text):
                target = target.strip().split("#", 1)[0]
                if not target or target.startswith(("https://", "http://", "mailto:")):
                    continue
                resolved = (document.parent / target).resolve()
                if not resolved.exists():
                    missing.append(f"{document.relative_to(ROOT)} -> {target}")
        self.assertEqual(missing, [], "missing relative links: " + "; ".join(missing))

    def test_workflow_example_has_bounded_allowlisted_steps_and_safe_refs(self) -> None:
        schema = load_json("docs/contracts/workflow.schema.json")
        workflow = load_json("docs/contracts/examples/collection.workflow.json")
        allowed = {"navigate", "wait", "extract", "paginate", "normalize", "persist", "wait_for_human", "verify"}
        self.assertEqual(schema["properties"]["steps"]["maxItems"], 100)
        self.assertGreaterEqual(workflow["execution"]["max_records"], 1)
        self.assertLessEqual(workflow["execution"]["max_records"], 10000)
        self.assertLessEqual(len(workflow["steps"]), 100)
        step_ids = [step["step_id"] for step in workflow["steps"]]
        self.assertEqual(len(step_ids), len(set(step_ids)))
        seen: set[str] = set()
        for step in workflow["steps"]:
            with self.subTest(step=step["step_id"]):
                self.assertIn(step["type"], allowed)
                self.assertGreaterEqual(step["timeout_seconds"], 1)
                self.assertLessEqual(step["timeout_seconds"], 900)
                for forbidden in ("url", "javascript", "script", "shell", "sql"):
                    self.assertNotIn(forbidden, step["config"])
                if step["type"] == "navigate":
                    for parameter in step["config"]["params"].values():
                        self.assertRegex(parameter["ref"], r"^inputs\.[a-z][a-z0-9_]{0,63}$")
                for ref in collect_refs(step["config"]):
                    if ref.startswith("steps."):
                        source_step = ref.split(".", 2)[1]
                        self.assertIn(source_step, seen, ref)
            seen.add(step["step_id"])
        self.assertEqual(workflow["steps"][-1]["type"], "verify")
        self.assertEqual(workflow["steps"][-1]["config"]["check"], "persist_count_equals_source")

    def test_controlled_browser_fixture_is_complete_and_local(self) -> None:
        fixture = load_json("docs/test-fixtures/controlled-browser-v1.json")
        self.assertEqual(fixture["schema_version"], "controlled-browser-fixture/1.0")
        network = fixture["network"]
        self.assertEqual(set(network["bind_hosts"]), {"127.0.0.1", "::1"})
        self.assertFalse(network["allow_non_loopback"])
        self.assertFalse(network["allow_public_dns"])
        self.assertFalse(network["allow_redirects"])
        self.assertTrue(network["blocked_attempts_must_fail_before_dns_or_connect"])

        baseline = fixture["baseline"]
        orders = baseline["orders"]
        ids = [row["source"]["external_id"] for row in orders]
        self.assertEqual(ids, ["SYN-O-001", "SYN-O-002", "SYN-O-003"])
        self.assertTrue(all(isinstance(external_id, str) for external_id in ids))
        page_ids = [external_id for page in baseline["page_partition"] for external_id in page]
        self.assertEqual(page_ids, ids)
        self.assertEqual(len(baseline["page_partition"]), 2)
        for page_number, page in enumerate(baseline["page_partition"], start=1):
            actual_page = [row["source"]["external_id"] for row in orders if row["source"]["page"] == page_number]
            self.assertEqual(actual_page, page)

        required_fields = {
            "tenant_id", "account_id", "external_id", "status", "total_amount",
            "currency", "source_created_at", "source_created_at_raw",
            "source_updated_at", "source_updated_at_raw", "source_timezone", "provenance",
        }
        for row in orders:
            with self.subTest(external_id=row["source"]["external_id"]):
                source = row["source"]
                expected = row["expected"]
                self.assertTrue(required_fields.issubset(expected))
                self.assertEqual(expected["external_id"], source["external_id"])
                self.assertEqual(expected["status"], source["status"])
                self.assertEqual(expected["tenant_id"], fixture["identity"]["tenant_id"])
                self.assertEqual(expected["account_id"], fixture["identity"]["account_id"])
                self.assertEqual(expected["source_timezone"], source["source_timezone"])
                zone = ZoneInfo(source["source_timezone"])
                for source_key, expected_key in (("created_at_raw", "source_created_at"), ("updated_at_raw", "source_updated_at")):
                    original = datetime.fromisoformat(source[source_key])
                    self.assertEqual(original.utcoffset(), original.astimezone(zone).utcoffset())
                    utc_value = original.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    self.assertEqual(expected[expected_key], utc_value)
                self.assertEqual(expected["source_created_at_raw"], source["created_at_raw"])
                self.assertEqual(expected["source_updated_at_raw"], source["updated_at_raw"])
                scaled_amount = format(Decimal(source["total_amount"]).quantize(Decimal("0.0001")), "f")
                self.assertEqual(expected["total_amount"], scaled_amount)
                self.assertEqual(expected["currency"], source["currency"])
                self.assertEqual(expected["provenance"]["job_id"], fixture["identity"]["job_id"])
                self.assertEqual(expected["provenance"]["attempt_id"], fixture["identity"]["attempt_id"])
                self.assertEqual(expected["provenance"]["batch_id"], fixture["identity"]["batch_id"])
                self.assertEqual(expected["provenance"]["page"], source["page"])
                self.assertEqual(expected["provenance"]["observed_at"], fixture["identity"]["observed_at"])

        first = baseline["expected_receipts"]["first_run"]
        repeat = baseline["expected_receipts"]["repeat_run"]
        self.assertEqual((first["accepted_count"], first["inserted_count"], first["updated_count"], first["unchanged_count"], first["stored_row_count"]), (3, 3, 0, 0, 3))
        self.assertEqual((repeat["accepted_count"], repeat["inserted_count"], repeat["updated_count"], repeat["unchanged_count"], repeat["stored_row_count"]), (3, 0, 0, 3, 3))
        self.assertEqual(first["accepted_count"], first["inserted_count"] + first["updated_count"] + first["unchanged_count"])
        self.assertEqual(repeat["accepted_count"], repeat["inserted_count"] + repeat["updated_count"] + repeat["unchanged_count"])
        self.assertNotEqual(fixture["identity"]["batch_id"], repeat["batch_id"])
        self.assertNotEqual(fixture["identity"]["attempt_id"], repeat["attempt_id"])
        self.assertGreater(repeat["observed_at"], fixture["identity"]["observed_at"])
        self.assertEqual([item["external_id"] for item in repeat["expected_latest_provenance"]], ids)
        for item in repeat["expected_latest_provenance"]:
            self.assertEqual(item["job_id"], repeat["job_id"])
            self.assertEqual(item["attempt_id"], repeat["attempt_id"])
            self.assertEqual(item["batch_id"], repeat["batch_id"])
            self.assertEqual(item["observed_at"], repeat["observed_at"])

        cases = {case["case_id"]: case for case in fixture["cases"]}
        self.assertEqual(set(cases), {
            "empty_page", "iframe_rows", "delayed_load", "session_invalid", "selector_drift",
            "missing_required_field", "duplicate_external_id", "invalid_money_precision", "blocked_external_egress",
            "loopback_denied_by_standard_and_production_policy", "loopback_allowance_cannot_be_enabled_by_input",
        })
        self.assertEqual(cases["empty_page"]["expected_count"], 0)
        self.assertEqual(cases["iframe_rows"]["expected_external_ids"], ids)
        self.assertEqual(cases["delayed_load"]["rows_visible_after_ms"], 250)
        self.assertTrue(cases["session_invalid"]["must_not_report_success_or_empty"])
        self.assertEqual(cases["session_invalid"]["expected_terminal_state"], "waiting_human")
        self.assertEqual(cases["session_invalid"]["expected_dsl_reason_code"], "login")
        self.assertEqual(cases["selector_drift"]["expected_error_code"], "ADAPTER_STRUCTURE_ERROR")
        self.assertEqual(cases["missing_required_field"]["missing_fields"], ["total_amount"])
        self.assertEqual(cases["duplicate_external_id"]["input_external_ids"][0], cases["duplicate_external_id"]["input_external_ids"][1])
        self.assertEqual(cases["invalid_money_precision"]["input_total_amount"], "12.34567")
        for case_id, error_code in (("selector_drift", "ADAPTER_STRUCTURE_ERROR"), ("missing_required_field", "REQUIRED_FIELD_MISSING"), ("duplicate_external_id", "DUPLICATE_EXTERNAL_ID"), ("invalid_money_precision", "MONEY_SCALE_EXCEEDED")):
            with self.subTest(case_id=case_id):
                self.assertEqual(cases[case_id]["expected_error_code"], error_code)
                self.assertEqual(cases[case_id]["expected_terminal_state"], "failed")
                self.assertEqual(cases[case_id]["expected_persisted_count"], 0)
                self.assertEqual(cases[case_id]["expected_accepted_count"], 0)
        self.assertFalse(cases["missing_required_field"]["expected_batch_commit"])
        self.assertFalse(cases["duplicate_external_id"]["expected_batch_commit"])
        self.assertFalse(cases["invalid_money_precision"]["expected_batch_commit"])
        self.assertTrue(cases["blocked_external_egress"]["must_fail_before_dns_or_connect"])
        self.assertEqual(cases["blocked_external_egress"]["redirect_target"], "https://example.invalid/")
        loopback_denied = cases["loopback_denied_by_standard_and_production_policy"]
        self.assertEqual(set(loopback_denied["policies"]), {"ordinary", "production"})
        self.assertEqual(set(loopback_denied["targets"]), {"http://127.0.0.1/", "http://[::1]/"})
        self.assertEqual(loopback_denied["expected_error_code"], "NETWORK_TARGET_BLOCKED")
        self.assertTrue(loopback_denied["must_fail_before_dns_or_connect"])
        loopback_overrides = cases["loopback_allowance_cannot_be_enabled_by_input"]
        self.assertEqual(
            {attempt["source"] for attempt in loopback_overrides["attempts"]},
            {"workflow_dsl", "adapter_configuration", "release_configuration"},
        )
        self.assertTrue(all(attempt["setting"] == "network.allow_loopback" for attempt in loopback_overrides["attempts"]))
        self.assertTrue(all(attempt["expected_action"] == "reject_before_execution" for attempt in loopback_overrides["attempts"]))
        self.assertEqual(loopback_overrides["denial_case_id"], loopback_denied["case_id"])
        self.assertIn("product_record", fixture["acceptance_scope"]["does_not_cover"])

        workflow_schema = load_json("docs/contracts/workflow.schema.json")
        self.assertIs(workflow_schema["additionalProperties"], False)
        step_variants = workflow_schema["properties"]["steps"]["items"]["oneOf"]
        for step_variant in step_variants:
            self.assertIs(step_variant["additionalProperties"], False)
            config_schema = step_variant["properties"]["config"]
            config_variants = config_schema.get("oneOf", [config_schema])
            for config_variant in config_variants:
                with self.subTest(step_type=step_variant["properties"]["type"]["const"]):
                    self.assertIs(config_variant["additionalProperties"], False)
        self.assertNotIn("allow_loopback", json.dumps(workflow_schema))
        def walk_schema(value: Any):
            if isinstance(value, dict):
                yield value
                for child in value.values():
                    yield from walk_schema(child)
            elif isinstance(value, list):
                for child in value:
                    yield from walk_schema(child)

        wait_for_human = [
            node for node in walk_schema(workflow_schema)
            if isinstance(node.get("properties"), dict)
            and node["properties"].get("type", {}).get("const") == "wait_for_human"
        ]
        self.assertEqual(len(wait_for_human), 1)
        reason_codes = wait_for_human[0]["properties"]["config"]["properties"]["reason_code"]["enum"]
        self.assertIn(cases["session_invalid"]["expected_dsl_reason_code"], reason_codes)

    def test_traceability_is_explicitly_planned_and_not_run(self) -> None:
        path = ROOT / "docs/traceability.csv"
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertGreater(len(rows), 0)
        required = {"requirement_id", "acceptance_id", "test_id", "priority", "milestone", "spec_path", "planned_test_path", "status", "evidence"}
        self.assertTrue(required.issubset(rows[0]))
        self.assertEqual(len({row["test_id"] for row in rows}), len(rows))
        self.assertEqual(len({row["acceptance_id"] for row in rows}), len(rows))
        for row in rows:
            with self.subTest(test_id=row["test_id"]):
                self.assertEqual(row["status"], "planned")
                self.assertEqual(row["evidence"], "not_run")
                self.assertIn(row["milestone"], {"M0", "M1", "M2", "M3", "M4"})

    def test_requirements_and_acceptance_scenarios_are_traced(self) -> None:
        requirements = (ROOT / "docs/01-requirements.md").read_text(encoding="utf-8")
        acceptance = (ROOT / "docs/07-test-and-acceptance.md").read_text(encoding="utf-8")
        with (ROOT / "docs/traceability.csv").open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        requirement_ids = set(re.findall(r"\bREQ-[A-Z]+-\d{3}\b", requirements))
        acceptance_ids = set(re.findall(r"\bAC-[A-Z]+-\d{3}-\d{2}\b", acceptance))
        self.assertEqual({row["requirement_id"] for row in rows}, requirement_ids)
        self.assertEqual({row["acceptance_id"] for row in rows}, acceptance_ids)


if __name__ == "__main__":
    unittest.main()
