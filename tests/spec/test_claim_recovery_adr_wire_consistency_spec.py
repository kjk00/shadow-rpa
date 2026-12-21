"""Guard ADR-0060's current wire status and implementation boundary."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
ADR = ROOT / "docs/adr/0060-claim-operation-identity-and-response-recovery.md"


class ClaimRecoveryAdrWireConsistencyTests(unittest.TestCase):
    def test_adr_records_synced_wire_and_unimplemented_runtime_boundary(self) -> None:
        text = ADR.read_text(encoding="utf-8")
        self.assertIn("已按本 ADR 同步到当前 OpenAPI 与 Agent 协议", text)
        self.assertIn("不表示服务端运行时重放或恢复已经实现", text)
        self.assertNotIn("本 ADR 不修改 OpenAPI", text)

    def test_adr_keeps_business_acceptance_open(self) -> None:
        text = ADR.read_text(encoding="utf-8")
        for phrase in ("服务实现 Ready 前", "AC-EXEC-001-01", "trace、商家 UAT 和生产验收保持原状态"):
            self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
