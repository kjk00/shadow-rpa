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

    def test_roadmap_and_historical_adr_status_are_currently_qualified(self) -> None:
        roadmap = (ROOT / "docs/08-delivery-roadmap.md").read_text(encoding="utf-8")
        adr0019 = (ROOT / "docs/adr/0019-attempt-event-and-retry-matrix.md").read_text(encoding="utf-8")
        self.assertIn("已同步到 OpenAPI/Agent wire", roadmap)
        self.assertNotIn("仍须完成 claim 的 OpenAPI/Agent wire 同步", roadmap)
        self.assertIn("现行 claim wire 与内部协议状态以 ADR-0060、OpenAPI 和 Agent 协议为准", roadmap)
        self.assertIn("没有 Idempotency-Key", adr0019)

    def test_entry_does_not_reopen_completed_internal_wire_prerequisites(self) -> None:
        entry = ENTRY.read_text(encoding="utf-8")
        self.assertIn("内部协议矩阵与 wire 同步已完成", entry)
        self.assertIn("仍须先形成对应服务/API Ready", entry)
        self.assertNotIn("责任方决策已记录；内部协议 ADR 与需求/领域/Agent/OpenAPI 一致性矩阵冻结", entry)
        self.assertIn("AC-EXEC-001-01", entry)
        self.assertIn("planned/not_run", entry)

    def test_recovery_plan_prohibits_new_mappings_but_keeps_frozen_200_204(self) -> None:
        plan = (ROOT / "docs/test-plans/s3-claim-response-recovery-v1.md").read_text(encoding="utf-8")
        self.assertIn("遵守已冻结的 HTTP 200 committed snapshot 与 HTTP 204 `no_candidate`", plan)
        self.assertIn("不得自行指定其他 HTTP 状态码", plan)
        self.assertNotIn("不得自行指定 HTTP 状态码", plan.replace("不得自行指定其他 HTTP 状态码", ""))

    def test_entry_security_properties_match_frozen_replay_outcome(self) -> None:
        self.assertIn("同 key、同请求的已提交重放返回 HTTP 200 原 ClaimResponse", self.entry)
        self.assertIn("不得二次创建 attempt、重复增加预算或再次推进 fencing token，也不得延长原 lease", self.entry)
        self.assertNotIn("若未来合同允许恢复", self.entry)
        self.assertNotIn("claim 重传是否可返回历史创建结果仍待决定", self.entry)

    def test_entry_unknown_commit_scope_and_authoritative_rollback_match_adr(self) -> None:
        adr = (ROOT / "docs/adr/0060-claim-operation-identity-and-response-recovery.md").read_text(encoding="utf-8")
        self.assertIn("不得以新 key 重做该逻辑领取", adr)
        self.assertIn("不自动禁止 Agent 为不同账号的独立 claim 工作", adr)
        self.assertIn("同账号/同 job 的新操作是否可发起须服从当前锁", adr)
        self.assertIn("只有上述权威终结结果允许后续独立领取使用新 key", adr)
        self.assertIn("未知状态不要求停止不同账号的独立 claim 工作", self.entry)
        self.assertIn("同账号/同 job 的新操作仍须由服务按当前锁、活动 attempt、隔离和预算门禁裁决", self.entry)
        self.assertIn("只有服务权威确认 `rolled_back_without_creation` 且证明不存在残留副作用后", self.entry)
        self.assertNotIn("Agent 是否必须停止、可否开始其他 claim", self.entry)

    def test_entry_does_not_make_committed_response_recovery_conditional(self) -> None:
        self.assertIn("HTTP 200 原 ClaimResponse", self.entry)
        self.assertNotIn("若冻结协议提供恢复", self.entry)

    def test_entry_concurrency_matrix_does_not_freeze_physical_claim_lock_order(self) -> None:
        self.assertIn("claim 先按 ADR-0060 取得 operation reservation，再在账号门禁下按 ADR-0017 顺序重核验候选", self.entry)
        self.assertIn("reservation 与资源锁的物理协调仍待服务 Ready", self.entry)
        self.assertNotIn("沿冻结的账号门禁和锁序串行", self.entry)


if __name__ == "__main__":
    unittest.main()
