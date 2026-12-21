# Claim reservation 锁序边界修订记录

日期：2026-12-21。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围仅为 Agent 协议对逻辑 claim reservation 与资源锁序的静态合同边界；不指定物理锁方案，不实现服务或数据库行为。

复核发现 Agent 协议 §5 曾把 claim 与其他幂等操作一并写为“先处理 key reservation，然后按 account_lock 起始的资源锁序”。ADR-0060 §3 规定 claim 的逻辑顺序为认证/可见性、唯一 operation reservation、账号门禁内重新核验候选，并明确 reservation 与账号锁的物理协调、死锁和提交未知处置留给服务 Ready。前一表述可能被误读为 claim 的物理 reservation 锁序已冻结。

现已将协议段落拆分：非 claim 操作继续适用既有资源锁序；claim 保留“reservation 先于候选选择、账号门禁内重核验”的逻辑合同，同时明确物理协调仍待服务 Ready 验证。新增静态守卫检查此边界，successor manifest 记录新的协议与守卫输入，历史父 manifest 未覆盖。

验证结果：spec 800/800、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，唯一 warning 是 32 个 planned 测试路径尚未实现；`git diff --check` 通过。该节点不证明真实 MySQL 锁顺序、死锁避免、事务原子性、commit-unknown 恢复或业务 AC。
