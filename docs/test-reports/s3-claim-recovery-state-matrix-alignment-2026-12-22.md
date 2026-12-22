# Claim recovery 状态矩阵对齐记录

日期：2026-12-22。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围为 ADR-0060 与纯规格测试计划的状态/迁移/version 矩阵一致性，不实现服务或数据库行为。

本轮将计划中的墓碑行改为 `tombstoned` 存储形态，明确它携带原终态且不产生新的 operation 状态迁移；同时补出 `processing → commit_unknown`、`commit_unknown → committed` 和 `commit_unknown → rolled_back_without_creation` 的 operation version 与资源增量边界。新增状态矩阵守卫检查 ADR 状态覆盖、`not_found/invisible/unavailable` 观察结果与 operation state 分离、快照清理保留原终态，以及 unknown 的权威核对路径。

successor manifest 记录测试计划和守卫摘要，父 manifest 保持不变。验证结果：spec 812/812、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 为 32 个 planned 测试路径尚未实现；`git diff --check` 通过。未验证真实事务、CAS、MySQL 并发或恢复执行，AC/trace 状态不变。
