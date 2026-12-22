"""Prevent normal claim polling numbers from becoming recovery guarantees."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "docs/contracts/agent-protocol.md"
ADR = ROOT / "docs/adr/0060-claim-operation-identity-and-response-recovery.md"


class ClaimRecoveryWaitBudgetBoundaryTests(unittest.TestCase):
    def test_protocol_qualifies_historical_polling_numbers(self) -> None:
        text = PROTOCOL.read_text(encoding="utf-8")
        self.assertIn("仅保留为历史正常领取轮询描述", text)
        self.assertIn("不是 commit-unknown 恢复预算、重试期限或服务 SLA", text)
        self.assertIn("恢复/核对预算与退避仍须服务及部署合同冻结", text)

    def test_adr_does_not_approve_recovery_numbers(self) -> None:
        text = ADR.read_text(encoding="utf-8")
        self.assertIn("退避/核对预算及运维升级阈值没有已批准输入", text)
        self.assertIn("本 ADR 不设数值", text)


if __name__ == "__main__":
    unittest.main()
