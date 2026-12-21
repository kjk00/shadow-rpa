# Claim recovery wire 结果矩阵对齐记录

日期：2026-12-21。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围为纯规格测试计划与已冻结 claim wire outcome 的一致性，不实现 HTTP 服务、Agent 行为或数据库恢复。

本轮将 `docs/test-plans/s3-claim-response-recovery-v1.md` 的状态矩阵和场景说明对齐当前 OpenAPI/Agent 协议：同 key、同 ClaimRequest 的 committed 重放返回 HTTP 200 原 ClaimResponse 历史快照；`no_candidate` 返回 HTTP 204 且保留同一 reservation，允许后续同 key 重评。明确 commit-unknown、稳定拒绝和墓碑其余 HTTP 映射仍待服务合同，避免把已冻结的两个 wire outcome 与尚未冻结部分混为一谈。

一致性守卫已扩展为检查测试计划中的 200/204 断言和待决边界。successor manifest 记录测试计划、守卫及本报告，历史父 manifest 未修改。

验证结果：spec 801/801、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 为 32 个 planned 测试路径尚未实现；`git diff --check` 通过。该静态规格节点不证明 HTTP replay、Agent 重启恢复或 commit-unknown 运行行为；AC/trace 状态不变。
