"""Check that the claim recovery plan covers ADR-0060's state model."""

from __future__ import annotations

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ADR = ROOT / "docs/adr/0060-claim-operation-identity-and-response-recovery.md"
PLAN = ROOT / "docs/test-plans/s3-claim-response-recovery-v1.md"


class ClaimRecoveryStateMatrixConsistencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.adr = ADR.read_text(encoding="utf-8")
        cls.plan = PLAN.read_text(encoding="utf-8")

    def test_plan_rows_cover_every_authoritative_operation_state(self) -> None:
        authoritative = {
            "unreserved",
            "reserved",
            "processing",
            "no_candidate",
            "rejected_without_creation",
            "committed",
            "rolled_back_without_creation",
            "commit_unknown",
            "tombstoned",
        }
        self.assertTrue(all(f"`{state}`" in self.adr for state in authoritative))

        rows = set(re.findall(r"^\| `([^`]+)`(?:（[^|]*）)? \|", self.plan, flags=re.MULTILINE))
        self.assertTrue(authoritative.issubset(rows), f"missing state rows: {sorted(authoritative - rows)}")

    def test_observation_results_are_not_operation_states(self) -> None:
        for observation in ("not_found", "invisible", "unavailable"):
            with self.subTest(observation=observation):
                self.assertIn(f"`{observation}`", self.adr)
                self.assertIn(f"`{observation}`", self.plan)
                self.assertIn("是观察结果，不是操作结论", self.adr)
                self.assertIn("是观察结果，不是操作结论", self.plan)

    def test_snapshot_cleanup_preserves_terminal_conclusion(self) -> None:
        self.assertIn("快照清理只把可恢复载荷折叠为携带原终态的 `tombstoned`，不改变原终态", self.adr)
        self.assertIn("tombstoned 不改变 committed/rejected/rolled_back/commit_unknown 原终态", self.plan)
        self.assertIn("不重建响应或重跑 claim", self.plan)

    def test_version_matrix_keeps_unknown_and_rollback_authoritative(self) -> None:
        for transition in (
            "processing → commit_unknown",
            "commit_unknown → committed",
            "commit_unknown → rolled_back_without_creation",
        ):
            with self.subTest(transition=transition):
                self.assertIn(transition, self.adr)
                self.assertIn(transition, self.plan)
        self.assertIn("权威证据确认回滚 → `rolled_back_without_creation`", self.adr)
        self.assertIn("只有权威无残留回滚证据才能得到该终态", self.plan)
        self.assertIn("不得根据观察推断任一资源 version/token/预算是否增减", self.plan)


if __name__ == "__main__":
    unittest.main()
