# Claim recovery 路线图状态对齐记录

日期：2026-12-21。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围限于当前路线图的状态陈述与静态一致性守卫，不改变业务合同或 trace 状态。

路线图曾把 claim 的 OpenAPI/Agent wire 同步列为进入服务实现前尚待工作。该项已由既有提交完成：必需 `Idempotency-Key`、HTTP 200 committed snapshot 与 HTTP 204 非终结 `no_candidate` 已同步。路线图现将这三项标为已完成，并明确剩余 HTTP 冲突/未知/墓碑映射、可见性优先级、查询/重传、事务及物理存储等服务门禁仍待 Ready。

ADR-0019 中“claim 无 Idempotency-Key/恢复协议尚未冻结”的原句是其冻结时历史合同，受既有守卫保护，本轮保持原字节不变。路线图新增当前状态索引说明，现行口径以 ADR-0060 和 wire 文档为准；历史报告仍按生成时口径保存。静态守卫覆盖该边界及受控输入 manifest。

验证结果：spec 802/802、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 为 32 个 planned 测试路径尚未实现；`git diff --check` 通过。AC-EXEC-001-01 与其余业务 AC/trace 未升级，服务运行时能力未验证。
