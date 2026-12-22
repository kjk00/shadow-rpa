# Claim recovery 并发矩阵锁序边界修订

日期：2026-12-22。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围为准入故障矩阵中的 claim/incident/quarantine 竞争描述，不冻结真实数据库锁方案。

准入矩阵原写法“沿冻结的账号门禁和锁序串行”，可能被理解为 claim reservation 与 account_lock 的完整物理锁序已经冻结。现改为引用已冻结的逻辑顺序：先取得 ADR-0060 operation reservation，再在账号门禁下按 ADR-0017 顺序重核验候选；reservation 与资源锁的物理协调仍待服务 Ready。状态矩阵中的历史恢复不授权当前执行、quarantine 不得由旧响应清除等不变量保持。

第 3 节持久化门禁同步区分逻辑状态顺序与待验证物理锁协调。新增守卫检查准入矩阵不越过 ADR-0060 的 Ready 边界；successor manifest 记录计划和守卫输入，父 manifest 保持不变。

验证结果：spec 808/808、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 为 32 个 planned 测试路径尚未实现；`git diff --check` 通过。未测试 MySQL 锁顺序、死锁、提交未知或事务原子性；业务 AC/trace 状态不变。
