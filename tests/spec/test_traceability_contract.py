"""T-WF-001-00: read-only baseline characterization, not runtime acceptance."""
from __future__ import annotations

import csv
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


class TraceabilityContractTests(unittest.TestCase):
    def setUp(self) -> None:
        with (ROOT / "docs/traceability.csv").open(encoding="utf-8", newline="") as handle:
            self.rows = list(csv.DictReader(handle))

    def test_requirement_and_acceptance_declarations_have_bidirectional_mapping(self) -> None:
        requirements = re.findall(r"^\| (REQ-[A-Z]+-\d{3}) \|", read("docs/01-requirements.md"), re.M)
        acceptance = re.findall(r"^- \*\*(AC-[A-Z]+-\d{3}-\d{2})\*\*", read("docs/07-test-and-acceptance.md"), re.M)
        self.assertTrue(requirements)
        self.assertTrue(acceptance)
        self.assertEqual(len(requirements), len(set(requirements)))
        self.assertEqual(len(acceptance), len(set(acceptance)))
        self.assertEqual(set(requirements), {r["requirement_id"] for r in self.rows})
        self.assertEqual(set(acceptance), {r["acceptance_id"] for r in self.rows})
        self.assertEqual(len(self.rows), len({r["test_id"] for r in self.rows}))
        self.assertEqual(len(self.rows), len({r["acceptance_id"] for r in self.rows}))
        for row in self.rows:
            with self.subTest(test_id=row["test_id"]):
                self.assertEqual(row["test_id"], row["acceptance_id"].replace("AC-", "T-", 1))
                self.assertEqual(row["requirement_id"], "REQ-" + row["acceptance_id"][3:].rsplit("-", 1)[0])

    def test_paths_and_status_evidence_are_consistent(self) -> None:
        for row in self.rows:
            with self.subTest(test_id=row["test_id"]):
                self.assertIn(row["milestone"], {"M0", "M1", "M2", "M3", "M4"})
                self.assertIn(row["priority"], {"P0", "P1"})
                self.assertIn(row["status"], {"planned", "implemented", "passed", "failed", "blocked"})
                for key in ("spec_path", "planned_test_path"):
                    path = Path(row[key])
                    self.assertTrue(row[key])
                    self.assertFalse(path.is_absolute())
                    self.assertFalse({"..", ".legacy", ".git", ".venv"}.intersection(path.parts))
                    self.assertIn(ROOT, (ROOT / path).resolve().parents)
                self.assertTrue((ROOT / row["spec_path"]).is_file())
                if row["status"] == "planned":
                    self.assertEqual(row["evidence"], "not_run")
                else:
                    self.assertTrue(row["evidence"].strip())
                    self.assertNotEqual(row["evidence"], "not_run")
                if row["status"] in {"implemented", "passed"}:
                    self.assertTrue((ROOT / row["planned_test_path"]).is_file())

    def test_m0_test_ids_keep_their_dedicated_plan_paths(self) -> None:
        expected = {
            "T-WF-001-00": "test_traceability_contract.py",
            "T-EXEC-001-00": "test_state_spec_consistency.py",
            "T-OPS-001-00": "test_proposed_operating_targets.py",
        }
        by_id = {r["test_id"]: r for r in self.rows}
        for test_id, filename in expected.items():
            self.assertEqual(by_id[test_id]["milestone"], "M0")
            self.assertEqual(by_id[test_id]["planned_test_path"], "tests/spec/" + filename)

    def test_dsl_version_inputs_actions_and_budgets_have_static_contracts(self) -> None:
        schema = json.loads(read("docs/contracts/workflow.schema.json"))
        example = json.loads(read("docs/contracts/examples/collection.workflow.json"))
        props = schema["properties"]
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(props["schema_version"]["const"], "1.0")
        self.assertEqual(example["schema_version"], props["schema_version"]["const"])
        inputs = props["inputs"]["items"]
        self.assertFalse(inputs["additionalProperties"])
        self.assertEqual(set(inputs["properties"]["type"]["enum"]), {"string", "integer", "boolean"})
        self.assertTrue({"name", "type", "required"}.issubset(inputs["required"]))
        actions = {entry["properties"]["type"]["const"] for entry in props["steps"]["items"]["oneOf"]}
        self.assertEqual(actions, {"navigate", "wait", "extract", "paginate", "normalize", "persist", "wait_for_human", "verify"})
        self.assertGreater(props["steps"]["minItems"], 0)
        self.assertGreater(props["steps"]["maxItems"], 0)
        for budget in ("max_records", "max_duration_seconds"):
            bounds = props["execution"]["properties"][budget]
            self.assertGreater(bounds["minimum"], 0)
            self.assertGreaterEqual(bounds["maximum"], bounds["minimum"])

    def test_dsl_errors_and_prohibited_capabilities_are_explicit(self) -> None:
        workflow = read("docs/05-workflow-spec.md")
        for phrase in ("未声明参数拒绝", "版本缺失或不匹配应拒绝执行", "不使用 eval", "系统命令", "页面 evaluate", "任意 SQL", "DSL 不可提交任意 URL", "PAGINATION_LIMIT_REACHED", "禁止默默截断"):
            self.assertIn(phrase, workflow)
        openapi = json.loads(read("docs/contracts/openapi.json"))
        self.assertIn("ValidationError", openapi["components"]["responses"])
        self.assertIn("ErrorResponse", openapi["components"]["schemas"])

    def test_checker_prunes_excluded_trees_before_visiting_contents(self) -> None:
        spec = importlib.util.spec_from_file_location("m0_boundary_check", ROOT / "tools/check_m0.py")
        self.assertIsNotNone(spec)
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        with tempfile.TemporaryDirectory(prefix="m0-baseline-") as owned:
            root = Path(owned)
            (root / "docs").mkdir()
            (root / "docs/visible.json").write_text("{}", encoding="utf-8")
            for name in (".git", ".legacy", ".venv"):
                (root / name).mkdir()
                (root / name / "must-not-read.json").write_text("invalid sentinel", encoding="utf-8")
            checker.ROOT = root
            self.assertEqual({p.relative_to(root).as_posix() for p in checker.files_with_suffix(".json")}, {"docs/visible.json"})


if __name__ == "__main__":
    unittest.main()
