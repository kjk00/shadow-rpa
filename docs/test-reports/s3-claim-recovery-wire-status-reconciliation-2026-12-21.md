# Claim recovery wire 状态一致性修订记录

日期：2026-12-21。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围仅为当前 ADR-0060 与 claim recovery 准入清单的规格文字一致性，以及对应静态守卫；不新增服务行为、不改变 trace 状态。

本轮发现 ADR-0060 §4 仍称“本 ADR 不修改 OpenAPI”，与已提交的 OpenAPI/Agent wire 同步提交 `805adfd` 不一致。已改为准确说明 `Idempotency-Key` 已同步到当前 OpenAPI 与 Agent 协议，并明确 wire 合同不等于服务端重放或恢复实现。准入清单已于提交 `d1be9ae` 记录相同边界；未修改历史 review 报告。

新增 `tests/spec/test_claim_recovery_adr_wire_consistency_spec.py`，并扩展当前 successor protected-input manifest，继续保留 2026-12-19 父 manifest 和既有 2026-12-21 历史 manifest。该守卫锁定当前合同状态及未实现边界，不验证运行时行为。

验证结果：完整 spec 798/798、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 为 32 个 planned 测试路径尚未实现；`git diff --check` 通过。AC/trace、业务验收和服务 Ready 状态均未升级。
