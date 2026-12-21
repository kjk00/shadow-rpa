"""Guard the claim recovery entry checklist against the current wire contract."""

from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ENTRY = ROOT / "docs/test-plans/s3-claim-response-recovery-entry-v1.md"
OPENAPI = ROOT / "docs/contracts/openapi.json"
AGENT_PROTOCOL = ROOT / "docs/contracts/agent-protocol.md"


class ClaimRecoveryEntryConsistencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.entry = ENTRY.read_text(encoding="utf-8")
        cls.openapi = json.loads(OPENAPI.read_text(encoding="utf-8"))
        cls.protocol = AGENT_PROTOCOL.read_text(encoding="utf-8")

    def test_entry_records_wire_sync_and_runtime_boundary(self) -> None:
        self.assertIn("HTTP/Agent wire 已按 ADR-0060 同步", self.entry)
        self.assertIn("服务实现与业务验收仍未 Ready", self.entry)
        self.assertNotIn("HTTP/Agent wire 尚待受控同步", self.entry)
        self.assertNotIn("当前 `POST /agents/claim` 没有 `Idempotency-Key`", self.entry)

    def test_claim_contract_declares_idempotency_key(self) -> None:
        claim = next(
            operation
            for path in self.openapi["paths"].values()
            for operation in path.values()
            if isinstance(operation, dict) and operation.get("operationId") == "agentClaim"
        )
        parameters = claim.get("parameters", [])
        self.assertIn("#/components/parameters/IdempotencyKey", [parameter.get("$ref") for parameter in parameters])
        self.assertTrue(self.openapi["components"]["parameters"]["IdempotencyKey"]["required"])
        self.assertIn("Idempotency-Key", self.protocol)

    def test_entry_preserves_implementation_and_trace_boundaries(self) -> None:
        for phrase in (
            "不新增数据库结构或业务行为",
            "服务实现与业务验收仍未 Ready",
            "AC-EXEC-001-01",
            "planned/not_run",
        ):
            self.assertIn(phrase, self.entry)

    def test_claim_test_plan_matches_frozen_success_and_no_candidate_wire(self) -> None:
        plan = (ROOT / "docs/test-plans/s3-claim-response-recovery-v1.md").read_text(encoding="utf-8")
        self.assertIn("已提交重放返回 HTTP 200 原 ClaimResponse", plan)
        self.assertIn("当前 wire 返回 HTTP 204 非终结观察", plan)
        self.assertIn("commit-unknown、稳定拒绝和墓碑的其他 HTTP 映射仍待服务合同", plan)
        self.assertNotIn("claim 重传是否可返回历史创建结果仍待决定", plan)
        self.assertIn("异摘要冲突及不可见情形的 HTTP 行为", plan)
        self.assertNotIn("本纯规格计划不选择 HTTP 状态码", plan)


if __name__ == "__main__":
    unittest.main()
