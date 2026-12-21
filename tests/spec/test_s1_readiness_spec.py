"""Read-only specification gates for the planned S1 domain slice.

These checks validate document traceability and synthetic fixture consistency.
They are not business behavior tests and do not establish TDD Red evidence.
"""

from __future__ import annotations

import io
from tools.m0_trace_migration import normalize_traceability_bytes
import csv
import json
import re
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "docs/test-fixtures/controlled-browser-v1.json"
S1_PLAN_PATH = ROOT / "docs/test-plans/s1-canonical-data-v1.md"


def load_fixture() -> dict:
    with FIXTURE_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def load_s1_adr(test: unittest.TestCase) -> str:
    """Require one ADR-0004 file without coupling to its final filename."""
    candidates = sorted((ROOT / "docs/adr").glob("0004-*.md"))
    test.assertEqual(
        len(candidates),
        1,
        "S1 readiness requires one reviewable ADR-0004 document",
    )
    return candidates[0].read_text(encoding="utf-8")


class S1ReadinessSpec(unittest.TestCase):
    def test_s1_test_plan_is_traceable_and_marks_partial_ac_coverage(self) -> None:
        self.assertTrue(S1_PLAN_PATH.is_file(), "S1 behavior plan must exist before implementation")
        plan = S1_PLAN_PATH.read_text(encoding="utf-8")
        self.assertIn("REQ-DATA-001 → AC-DATA-001-01 → T-DATA-001-01", plan)
        self.assertIn("planned/not_run", plan)
        self.assertIn("不宣称覆盖完整 AC-DATA-001-01", plan)
        self.assertIn("product_record", plan)
        self.assertIn("AC-TEN-001-03", plan)
        self.assertIn("运行时授权或隔离", plan)
        self.assertIn("纯内存批次预校验", plan)

        fixture = load_fixture()
        for order in fixture["baseline"]["orders"]:
            with self.subTest(external_id=order["source"]["external_id"]):
                self.assertIn(order["source"]["external_id"], plan)
        for case_id in ("missing_required_field", "duplicate_external_id", "invalid_money_precision"):
            with self.subTest(case_id=case_id):
                self.assertIn(case_id, plan)

        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            trace_rows = list(csv.DictReader(handle))
        data_trace = [
            row for row in trace_rows
            if row["requirement_id"] == "REQ-DATA-001"
            and row["acceptance_id"] == "AC-DATA-001-01"
        ]
        self.assertEqual(len(data_trace), 1)
        self.assertEqual(data_trace[0]["test_id"], "T-DATA-001-01")
        self.assertEqual(data_trace[0]["status"], "planned")
        self.assertEqual(data_trace[0]["evidence"], "not_run")

    def test_adr_scope_links_s1_requirement_acceptance_and_trace(self) -> None:
        adr = load_s1_adr(self)
        self.assertRegex(adr, r"(?m)^#.*ADR-0004")
        self.assertIn("REQ-DATA-001", adr)
        self.assertIn("AC-DATA-001-01", adr)

        requirements = (ROOT / "docs/01-requirements.md").read_text(encoding="utf-8")
        acceptance = (ROOT / "docs/07-test-and-acceptance.md").read_text(encoding="utf-8")
        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            trace_rows = list(csv.DictReader(handle))

        self.assertIn("REQ-DATA-001", requirements)
        self.assertIn("AC-DATA-001-01", acceptance)
        matching = [
            row for row in trace_rows
            if row["requirement_id"] == "REQ-DATA-001"
            and row["acceptance_id"] == "AC-DATA-001-01"
        ]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0]["test_id"], "T-DATA-001-01")
        self.assertEqual(matching[0]["milestone"], "M1")

    def test_s1_scope_excludes_database_browser_and_queue_dependencies(self) -> None:
        adr = load_s1_adr(self)
        s1_row = next((line for line in adr.splitlines() if line.startswith("| S1.1 ")), "")
        self.assertTrue(s1_row, "ADR-0004 must list the S1 scope and readiness gate")
        self.assertRegex(s1_row, r"(?i)纯数据|纯领域|pure\s+domain")
        self.assertRegex(s1_row, r"不依赖|无需|不需要|does\s+not")
        s1_product_row = next((line for line in adr.splitlines() if line.startswith("| S1.2 ")), "")
        self.assertTrue(s1_product_row, "S1 scope must preserve the separately planned product sub-slice")

        excluded_dependencies = {
            "database": r"数据库|mysql|postgres(?:ql)?|sqlite|\bdb\b",
            "browser": r"浏览器|browser|playwright|chromium",
            "queue": r"队列|redis|broker|\bqueue\b",
        }
        for dependency, pattern in excluded_dependencies.items():
            with self.subTest(dependency=dependency):
                self.assertRegex(
                    s1_row,
                    pattern,
                    f"S1 scope must explicitly exclude {dependency} dependencies",
                )

    def test_s1_tenant_scope_is_limited_and_runtime_acceptance_remains_planned(self) -> None:
        adr = load_s1_adr(self)
        tenant_scope = "\n".join(
            line for line in adr.splitlines()
            if "REQ-TEN-001" in line and "AC-TEN-001-03" in line
        )
        self.assertTrue(tenant_scope, "ADR-0004 must locate the S1 tenant sub-scope")
        self.assertRegex(tenant_scope, r"纯数据|纯领域|domain")
        self.assertIn("归属值", tenant_scope)
        self.assertIn("复合键规则", tenant_scope)
        self.assertRegex(tenant_scope, r"不声明已实现或通过运行时租户隔离")
        self.assertRegex(tenant_scope, r"AC-TEN-001-03.{0,80}仍须独立验收")

        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            trace_rows = list(csv.DictReader(handle))
        matching = [
            row for row in trace_rows
            if row["requirement_id"] == "REQ-TEN-001"
            and row["acceptance_id"] == "AC-TEN-001-03"
        ]
        self.assertEqual(len(matching), 1)
        trace = matching[0]
        self.assertEqual(trace["test_id"], "T-TEN-001-03")
        self.assertEqual(trace["milestone"], "M1")
        self.assertEqual(trace["status"], "planned")
        self.assertEqual(trace["evidence"], "not_run")
        self.assertIn("integration", Path(trace["planned_test_path"]).parts)

    def test_domain_amount_external_id_and_timezone_rules_match_synthetic_fixture(self) -> None:
        domain = (ROOT / "docs/04-domain-and-data.md").read_text(encoding="utf-8")
        self.assertRegex(domain, r"外部 ID.{0,30}字符串")
        self.assertRegex(domain, r"金额.{0,60}(?:十进制字符串|DECIMAL\(20,4\))")
        self.assertIn("禁止 float", domain)
        self.assertRegex(domain, r"source_timezone.{0,80}IANA")
        self.assertRegex(domain, r"UTC.{0,100}source_timezone")

        fixture = load_fixture()
        orders = fixture["baseline"]["orders"]
        self.assertGreaterEqual(len(orders), 1)
        for row in orders:
            source = row["source"]
            expected = row["expected"]
            with self.subTest(external_id=source.get("external_id")):
                self.assertIsInstance(source["external_id"], str)
                self.assertTrue(source["external_id"].startswith("SYN-"))
                self.assertIsInstance(source["total_amount"], str)
                amount = Decimal(source["total_amount"]).quantize(Decimal("0.0001"))
                self.assertEqual(expected["total_amount"], format(amount, "f"))

                source_timezone = source["source_timezone"]
                self.assertIsInstance(source_timezone, str)
                zone = ZoneInfo(source_timezone)
                self.assertEqual(expected["source_timezone"], source_timezone)
                for raw_key, utc_key in (
                    ("created_at_raw", "source_created_at"),
                    ("updated_at_raw", "source_updated_at"),
                ):
                    original = datetime.fromisoformat(source[raw_key])
                    self.assertEqual(original.utcoffset(), original.astimezone(zone).utcoffset())
                    converted = original.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    self.assertEqual(expected[utc_key], converted)
                    self.assertEqual(expected[f"{utc_key}_raw"], source[raw_key])

    def test_draft_2020_12_validation_is_a_dsl_ready_not_s1_ready_gate(self) -> None:
        adr = load_s1_adr(self)
        s1_row = next((line for line in adr.splitlines() if line.startswith("| S1.1 ")), "")
        dsl_row = next((line for line in adr.splitlines() if line.startswith("| DSL ")), "")
        self.assertTrue(s1_row, "ADR-0004 must list the S1 readiness gate")
        self.assertTrue(dsl_row, "ADR-0004 must list a separate DSL readiness gate")
        self.assertNotRegex(s1_row, r"(?i)Draft\s*2020-12|JSON\s*Schema.{0,40}validator|validator")
        self.assertRegex(dsl_row, r"(?i)Draft\s*2020-12.{0,40}validator")
        self.assertRegex(dsl_row, r"(?i)元模式.{0,40}示例实例|示例实例.{0,40}元模式")
        self.assertIn("OpenAPI", dsl_row)

        acceptance = (ROOT / "docs/07-test-and-acceptance.md").read_text(encoding="utf-8")
        roadmap = (ROOT / "docs/08-delivery-roadmap.md").read_text(encoding="utf-8")
        dsl_ready_statement = next(
            (line for line in acceptance.splitlines() if "首个涉及工作流 DSL 的 M1 切片进入 Ready 前" in line),
            "",
        )
        m1_roadmap_row = next(
            (line for line in roadmap.splitlines() if line.startswith("| M1 ")),
            "",
        )
        self.assertIn("Draft 2020-12 validator", dsl_ready_statement)
        self.assertIn("示例实例", dsl_ready_statement)
        self.assertIn("OpenAPI", dsl_ready_statement)
        self.assertIn("Ready", m1_roadmap_row)
        self.assertIn("Draft 2020-12 validator", m1_roadmap_row)


if __name__ == "__main__":
    unittest.main()
