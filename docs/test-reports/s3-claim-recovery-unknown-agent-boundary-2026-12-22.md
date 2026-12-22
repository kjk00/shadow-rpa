# Claim recovery commit-unknown Agent 边界对齐记录

日期：2026-12-22。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围是纯规格准入清单对 ADR-0060 commit-unknown 与 Agent 工作范围的准确表达，不实现运行恢复。

准入清单原文把未知期间是否停止 Agent 工作整体留给未来合同，且以条件语气描述同 key 已提交快照恢复。现已与 ADR-0060 对齐：unknown 时不能以新 key 重做同一逻辑领取，也不能据未知结果启动浏览器副作用；这不自动禁止不同账号的独立 claim；同账号/同 job 新操作仍须服务端按当前锁、活动 attempt、隔离和预算门禁重新裁决。只有权威确认 `rolled_back_without_creation` 且证明无残留副作用后，后续独立领取才可用新 key。已提交同 key 重放按冻结 wire 返回 HTTP 200 原 ClaimResponse，且不续租或重复副作用。

额外只读查询、恢复升级预算及未知/拒绝/墓碑 HTTP 映射仍待服务合同。successor manifest 更新准入清单与守卫摘要，历史父 manifest 保持原样。

验证结果：spec 807/807、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 为 32 个 planned 测试路径尚未实现；`git diff --check` 通过。没有验证真实 Agent 恢复或服务端事务，AC/trace 状态不变。
