# Claim recovery 准入重放边界对齐记录

日期：2026-12-21。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围为准入清单的安全性质文字与已冻结 claim wire 的一致性，不实现 HTTP 服务或恢复流程。

准入清单原先把已提交 claim 的恢复写成“若未来合同允许”，并称 claim 重传是否返回历史创建结果仍待决定。当前 wire 已冻结同 key、同请求的已提交重传返回 HTTP 200 原 ClaimResponse；重放不得二次创建 attempt、重复增加预算、推进 fencing token 或延长原 lease。现已修正文档，并保留额外只读查询、commit-unknown、稳定拒绝和墓碑映射仍待服务合同的边界。

新增/扩展一致性守卫检查准入清单不回退已冻结重放 outcome，successor manifest 记录清单与测试输入摘要，历史父 manifest 保持原样。

验证结果：spec 805/805、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 为 32 个 planned 测试路径尚未实现；`git diff --check` 通过。该节点不证明运行时 replay 或恢复行为，AC/trace 状态不变。
