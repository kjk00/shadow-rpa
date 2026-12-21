"""T-EXEC-001-00: finite declarations; independent semantic review is required."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JOB = {"queued", "leased", "running", "waiting_human", "cancel_requested", "succeeded", "failed", "cancelled", "uncertain"}
STEP = {"pending", "running", "waiting_human", "succeeded", "failed", "cancelled", "uncertain"}
TERMINAL = {"succeeded", "failed", "cancelled"}


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    tail = text.split(heading, 1)[1]
    return re.split(r"\n## ", tail, maxsplit=1)[0]


def states(text: str) -> set[str]:
    return set(re.findall(r"\b[a-z]+(?:_[a-z]+)*\b", text))


def table_edges(text: str) -> set[tuple[str, str]]:
    edges = set()
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2 or cells[0] in {"当前状态", "当前"} or re.fullmatch(r"[-: ]+", cells[0]):
            continue
        sources, targets = states(cells[0]), states(cells[1])
        if not sources or not sources.issubset(JOB) or (cells[1] != "无" and (not targets or not targets.issubset(JOB))):
            raise AssertionError(f"unknown state in explicit transition row: {line}")
        for source in states(cells[0]):
            for target in states(cells[1]):
                edges.add((source, target))
    return edges


class StateSpecificationConsistencyTests(unittest.TestCase):
    def test_openapi_job_attempt_and_complete_outcome_are_distinct(self) -> None:
        schemas = json.loads(read("docs/contracts/openapi.json"))["components"]["schemas"]
        self.assertEqual(set(schemas["JobState"]["enum"]), JOB)
        self.assertEqual(set(schemas["AttemptState"]["enum"]), JOB - {"queued", "cancel_requested"})
        self.assertEqual(set(schemas["CompleteRequest"]["properties"]["outcome"]["enum"]), TERMINAL | {"uncertain"})

    def test_architecture_and_acceptance_job_enumerations_match(self) -> None:
        architecture = read("docs/03-architecture.md")
        declaration = re.search(r"任务状态仅允许 ([^；]+)；步骤状态仅允许 ([^。]+)", architecture)
        self.assertIsNotNone(declaration)
        self.assertEqual(states(declaration[1]), JOB)
        self.assertEqual(states(declaration[2]), STEP)
        acceptance = section(read("docs/07-test-and-acceptance.md"), "## 5. 统一任务状态与断言边界")
        declaration = re.search(r"所有契约、界面、日志与测试统一使用：([^。]+)", acceptance)
        self.assertIsNotNone(declaration)
        self.assertEqual(states(declaration[1]), JOB)
        operations = read("docs/09-operations.md").split("任务状态统一为：", 1)[1].split("。", 1)[0]
        self.assertEqual(states(operations), JOB)

    def test_domain_job_edges_match_independent_guard_contract(self) -> None:
        domain = section(read("docs/04-domain-and-data.md"), "## 3. 任务状态机")
        adr = read("docs/adr/0008-execution-state-transition-core.md").split("任务允许边及 guard：", 1)[1].split("步骤允许边及 guard", 1)[0]
        domain_table = domain.split("| 当前状态 |", 1)[1].split("\n\n", 1)[0]
        domain_edges = table_edges("| 当前状态 |" + domain_table)
        self.assertTrue(domain_edges)
        self.assertEqual(domain_edges, table_edges(adr))
        self.assertTrue(all(a in JOB and b in JOB for a, b in domain_edges))
        self.assertEqual({target for source, target in domain_edges if source == "uncertain"}, TERMINAL)
        self.assertFalse(any(source in TERMINAL for source, _ in domain_edges))
        self.assertIn("终态不可改写", domain)
        self.assertIn("禁止 uncertain → queued/leased/running", domain)

    def test_step_declaration_is_not_a_job_or_attempt_state(self) -> None:
        adr = read("docs/adr/0008-execution-state-transition-core.md")
        declaration = re.search(r"步骤状态枚举固定为([^。]+)", adr)
        self.assertIsNotNone(declaration)
        self.assertEqual(states(declaration[1]), STEP)
        self.assertNotIn("pending", JOB)
        self.assertIn("步骤 `uncertain` 在此切片为无出边挂起态", adr)
        event = json.loads(read("docs/contracts/openapi.json"))["components"]["schemas"]["ExecutionEvent"]
        expected_events = {"step.started", "step.succeeded", "step.failed", "step.waiting_human", "step.resumed", "step.cancelled", "step.uncertain"}
        self.assertEqual({value for value in event["properties"]["type"]["enum"] if value.startswith("step.")}, expected_events)
        step_branches = [branch for branch in event["allOf"] if set(branch["if"]["properties"]["type"]["enum"]) == expected_events]
        self.assertEqual(len(step_branches), 1)
        self.assertIn("step_id", step_branches[0]["then"]["required"])

    def test_cancel_unknown_and_recovery_have_explicit_safety_boundaries(self) -> None:
        acceptance = section(read("docs/07-test-and-acceptance.md"), "## 5. 统一任务状态与断言边界")
        for phrase in ("不证明外部操作没有发生", "不撤销已发生的外部副作用", "禁止自动重排队", "授权核对和审计证据", "人工核对本身不能把任务转回可执行状态", "恢复时重新取得有效执行资格"):
            self.assertIn(phrase, acceptance)
        domain = section(read("docs/04-domain-and-data.md"), "## 3. 任务状态机")
        cancel = next(line for line in domain.splitlines() if line.startswith("| cancel_requested | cancelled |"))
        self.assertIn("安全边界停止", cancel)
        self.assertIn("没有无法判断的操作结果", cancel)

    def test_known_failure_from_wait_or_cancel_requires_complete_safe_evidence(self) -> None:
        domain = section(read("docs/04-domain-and-data.md"), "## 3. 任务状态机")
        adr = read("docs/adr/0019-attempt-event-and-retry-matrix.md")
        waiting = next(line for line in domain.splitlines() if line.startswith("| waiting_human | cancel_requested / failed / uncertain |"))
        cancelling = next(line for line in domain.splitlines() if line.startswith("| cancel_requested | failed / uncertain |"))

        self.assertIn("SAFE = SETTLED∧STOPPED∧IDLE", waiting)
        for fact in ("结果已结清", "执行已安全停止", "无活动操作"):
            self.assertIn(fact, cancelling)
        self.assertIn("SAFE 未全部证明", adr)
        self.assertIn("job uncertain", adr)
        self.assertIn("账号 quarantined", adr)
        self.assertIn("AF-WAIT-FINAL", adr)
        self.assertIn("AF-CANCEL-FINAL", adr)

    def test_wait_and_cancel_have_no_retry_edge_and_budget_is_claim_scoped(self) -> None:
        domain = section(read("docs/04-domain-and-data.md"), "## 3. 任务状态机")
        adr = read("docs/adr/0019-attempt-event-and-retry-matrix.md")
        table = "| 当前状态 |" + domain.split("| 当前状态 |", 1)[1].split("\n\n", 1)[0]
        edges = table_edges(table)

        self.assertNotIn(("waiting_human", "queued"), edges)
        self.assertNotIn(("cancel_requested", "queued"), edges)
        domain_document = read("docs/04-domain-and-data.md")
        self.assertIn("job 创建时冻结正整数 max_attempts（包含首次）", domain_document)
        self.assertIn("新领取产生新 UUID 和更大的 fencing_token", domain_document)
        self.assertIn("BUDGET = attempts_started < max_attempts", adr)
        self.assertIn("安全失败使 job→queued", adr)
        self.assertIn("不变，不重复扣减预算", adr)

    def test_job_budget_fields_match_attempt_retry_contract(self) -> None:
        domain_document = read("docs/04-domain-and-data.md")
        job_row = next(line for line in domain_document.splitlines() if line.startswith("| job |"))
        adr = read("docs/adr/0019-attempt-event-and-retry-matrix.md")

        for field in ("max_attempts", "attempts_started"):
            self.assertIn(field, job_row)
        self.assertIn("retry_budget（仅表达 max_attempts−attempts_started 的派生剩余量）", job_row)
        self.assertIn("budget_remaining = max_attempts - attempts_started", adr)
        self.assertIn("安全失败使 job→queued", adr)
        self.assertIn("不变，不重复扣减预算", adr)

    def test_claim_wire_does_not_accept_or_return_retry_budget_authority(self) -> None:
        schemas = json.loads(read("docs/contracts/openapi.json"))["components"]["schemas"]
        request_fields = set(schemas["ClaimRequest"]["properties"])
        response_fields = set(schemas["ClaimResponse"]["properties"])
        claimed_job_fields = set(schemas["ClaimedJob"]["properties"])
        budget_names = {"max_attempts", "attempts_started", "retry_budget", "budget_remaining"}

        self.assertTrue(budget_names.isdisjoint(request_fields))
        self.assertTrue(budget_names.isdisjoint(response_fields))
        self.assertTrue(budget_names.isdisjoint(claimed_job_fields))
        domain = read("docs/04-domain-and-data.md")
        job_row = next(line for line in domain.splitlines() if line.startswith("| job |"))
        self.assertIn("retry_budget（仅表达 max_attempts−attempts_started 的派生剩余量）", job_row)
        self.assertIn("attempts_started` 是该 job 已成功创建并提交的 attempt 数", read("docs/adr/0019-attempt-event-and-retry-matrix.md"))

    def test_attempt_limit_requires_explicit_policy_and_has_no_default(self) -> None:
        domain = read("docs/04-domain-and-data.md")
        adr = read("docs/adr/0019-attempt-event-and-retry-matrix.md")

        self.assertIn("max_attempts 创建时冻结并包含首次 attempt", domain)
        self.assertIn("由明确执行策略冻结该值", adr)
        self.assertIn("不设本 ADR 默认值", adr)
        self.assertIn("不凭空提供秒数、次数或业务规模默认值", adr)

    def test_retry_policy_input_remains_service_owned_and_uninvented(self) -> None:
        adr = read("docs/adr/0019-attempt-event-and-retry-matrix.md")
        plan = read("docs/test-plans/s3-attempt-event-matrix-v1.md")
        protocol = read("docs/contracts/agent-protocol.md")

        self.assertIn("服务端冻结的重试策略允许", adr)
        self.assertIn("具体时间算法另行冻结", adr)
        self.assertIn("退避、抖动、deadline/总时限", adr)
        self.assertIn("不构成默认容量/业务策略", plan)
        self.assertIn("退避/deadline/检查点/receipt预算", plan)
        self.assertNotIn("retry_policy", json.loads(read("docs/contracts/openapi.json"))["components"]["schemas"]["ClaimRequest"]["properties"])
        self.assertIn("不定义新 HTTP 路由、DTO", adr)

    def test_claim_response_recovery_wire_matches_ready_internal_protocol(self) -> None:
        adr = read("docs/adr/0019-attempt-event-and-retry-matrix.md")
        recovery_adr = read("docs/adr/0060-claim-operation-identity-and-response-recovery.md")
        domain = read("docs/04-domain-and-data.md")
        protocol = read("docs/contracts/agent-protocol.md")
        openapi = json.loads(read("docs/contracts/openapi.json"))
        claim = openapi["paths"]["/agents/claim"]["post"]
        claim_schema = openapi["components"]["schemas"]["ClaimRequest"]
        digest_vectors = json.loads(read("docs/test-fixtures/s3-claim-response-recovery-vectors-v1.json"))

        # Preserve ADR-0019's dated statement as historical truth; ADR-0060 is current.
        self.assertIn("现有 `/agents/claim` 没有 Idempotency-Key", adr)
        self.assertIn("claim 响应丢失时的关联键", adr)
        self.assertIn("按 M0 Ready 的 [ADR-0060]", domain)
        self.assertNotIn("当前 claim 无幂等键", domain)
        self.assertIn("内部协议目标 Ready", recovery_adr)
        self.assertIn("每次逻辑领取使用由 Agent 生成并持久化的 `Idempotency-Key`", recovery_adr)
        self.assertIn("RFC 8785", recovery_adr)
        self.assertIn("SHA-256", recovery_adr)
        self.assertIn("拒绝重复对象键", recovery_adr)
        self.assertIn("不得 trim、改大小写或做 Unicode 归一化", recovery_adr)
        self.assertIn("UTF-16 code unit", recovery_adr)
        self.assertIn("s3-claim-response-recovery-vectors-v1.json", recovery_adr)
        self.assertEqual(len(digest_vectors["vectors"]), 13)
        self.assertEqual(digest_vectors["base_sha256"], "9cb1edb2112d583562741af844aef8cbe763b45d8178f159308854ea0a91ca97")
        jcs_order_vector = digest_vectors["vectors"][8]
        self.assertEqual(jcs_order_vector["kind"], "jcs-primitive-probe-not-a-ClaimRequest")
        self.assertEqual(jcs_order_vector["canonical_property_order"], ["U+10000 (UTF-16 D800 DC00)", "U+E000"])
        self.assertNotIn("sha256", jcs_order_vector)
        self.assertEqual(jcs_order_vector["canonical_utf8_hex"], "7b22f0908080223a2232222c22ee8080223a2231227d")
        self.assertEqual(jcs_order_vector["canonical_sha256"], "459bc94d3974e6d9ad96bb68ee8de32fe4ce183cd9bcaef4ba38cfeae08c2756")
        parser_rejections = digest_vectors["vectors"][9]
        self.assertEqual(parser_rejections["kind"], "raw-json-parser-rejection")
        self.assertGreaterEqual(len(parser_rejections["raw_json_cases"]), 6)
        self.assertIn("Valid surrogate pairs remain allowed", parser_rejections["expected"])
        self.assertEqual(set(claim_schema["properties"]), {"os", "os_version", "architecture", "agent_version", "dsl_versions", "adapters"})
        self.assertIn("RFC 8785 JCS and SHA-256", claim["description"])
        self.assertEqual(claim.get("parameters"), [{"$ref": "#/components/parameters/IdempotencyKey"}])
        idem_param = openapi["components"]["parameters"]["IdempotencyKey"]
        self.assertEqual((idem_param["name"], idem_param["in"], idem_param["required"]), ("Idempotency-Key", "header", True))
        self.assertEqual((idem_param["schema"]["type"], idem_param["schema"]["minLength"], idem_param["schema"]["maxLength"]), ("string", 1, 255))
        self.assertEqual(claim["responses"]["200"]["content"]["application/json"]["schema"]["$ref"], "#/components/schemas/ClaimResponse")
        self.assertEqual(claim["responses"]["204"]["description"], "No claim candidate; reservation remains non-terminal as no_candidate")
        self.assertIn("同一逻辑 claim", protocol)
        self.assertIn("no_candidate", protocol)
        self.assertIn("相同 ClaimRequest 本身不代表同一操作", protocol)
        self.assertNotIn("Idempotency-Key", claim_schema["properties"])

    def test_current_execution_and_historical_confirmation_are_separate(self) -> None:
        operations = read("docs/09-operations.md")
        self.assertIn("普通执行结果、进度和后续执行授权都核对当前尝试、有效租约及 token", operations)
        self.assertRegex(operations, r"ADR-0020[^。]+限权历史确认[^。]+不授权执行")
        protocol = read("docs/contracts/agent-protocol.md")
        self.assertIn("未成功提交的普通执行请求仍必须检查有效租约", protocol)
        self.assertIn("不能替代其他路由的活动租约门禁", protocol)


if __name__ == "__main__":
    unittest.main()
