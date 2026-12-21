"""Keep claim reservation's physical lock coordination behind service Ready."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "docs/contracts/agent-protocol.md"
ADR = ROOT / "docs/adr/0060-claim-operation-identity-and-response-recovery.md"


class ClaimRecoveryLockBoundaryTests(unittest.TestCase):
    def test_agent_protocol_preserves_logical_claim_order_and_defers_physical_coordination(self) -> None:
        protocol = PROTOCOL.read_text(encoding="utf-8")
        self.assertIn("claim 的逻辑合同要求先取得唯一 operation reservation", protocol)
        self.assertIn("reservation 与该资源锁序如何物理协调仍待服务 Ready 验证", protocol)
        self.assertNotIn("取消登记、claim、新 attempt", protocol)

    def test_adr_is_authoritative_for_claim_reservation_boundary(self) -> None:
        adr = ADR.read_text(encoding="utf-8")
        self.assertIn("reservation 在候选选择前建立", adr)
        self.assertIn("物理 reservation 锁如何与账号锁避免反向等待、死锁和提交未知，留给服务 Ready 验证", adr)


if __name__ == "__main__":
    unittest.main()
