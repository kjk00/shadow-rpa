# S3.8 持久拒绝交接规格静态计划

日期：2026-12-09。依据 [ADR-0025](../adr/0025-durable-rejection-handoff.md)，主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-TEN-001、REQ-DATA-002。全部42条AC/trace仍planned/not_run。

本轮只建立M0合成规格向量和独立静态判定，不调用业务实现、HTTP、数据库、broker、Agent或浏览器；不得称业务TDD、Red/Green、服务Ready、真实崩溃/并发证据、业务批准或生产验收。可信证明、服务身份和租约是已经服务核验的规格符号，不能转为Agent自报布尔字段。错误标签不是wire错误码，内部pending/finalized/escalation不是公共job状态。

本切片阶段命名与ADR25一致：H0为T1已提交普通源历史及scratch试算，H1为原请求事务handoff提交决策，H2为T2后续物化观察；它们不是ADR24的两事务时点。固定94例、20个planned/not_run真实运行上下文。目标把已提交T1历史、私有scratch前缀、原请求事务提交决策与提交后的T2恢复分开。测试独立重建单步骤a的连续历史、step状态/版本、watermark和启动marker，核对真实waiting源态、新scratch started不能替代真实启动证明、active cancelled的safe_stop/result_known、failed的known_failure、首个非法项前的严格合法前缀，以及结构/ledger/活动准入先行。普通业务投影始终0。

原事务分支在仍持原key reservation和资源锁且当前auth/lease/fencing/held仍有效时，原子保存handoff、拒绝原快照/证明引用、首stop、key marker、audit/outbox。首次stop仅attempt version+1，已有stop0。commit前失效/回滚/崩溃不得声称持久停止；提交未知必须查明，不能解释成成功、SAFE或可重试。旧ADR24回滚后独立stop路径保持原稿与证据。

提交后worker使用当前内部服务身份及持久T1上下文，旧Agent租约过期或身份撤销不删除stop。Agent查询仍须当前合法身份和原租户/所有权绑定。worker不得重跑原普通投影、重算拒因、续租、授予执行/重试/终结/清扫权限或修改closed历史/新holder。proof缺失、撤销、矛盾，原key不一致，claim/CAS过期和预算耗尽须有明确保持/升级结果；预算具体数值、TTL、真实索引与锁仍未决定。

固定向量明确记录预期持久变更、原普通快照、stop保证与响应/恢复边界。独立审查逐向量复核历史和期望，不导入本测试oracle。静态测试覆盖固定数据、文档规定和受保护输入身份；每次执行独有原始输出及metadata（命令、UTC起止、退出码、前后SHA256、保护manifest和输出摘要），所有失败和中间结果均保留。新增原始证据仅用代码路径引用。

保护范围为S3.7最终31项输入与5项integration原始日志以及13项精确非pycache源码文件集。manifest：`docs/test-reports/evidence/s3-durable-rejection-handoff-test-protected-inputs-2026-12-09.json`。继承S3.7的744/744单元与627/627静态基线仅是历史执行，本轮源码不变时不重复单元测试。测试角色只写本计划、新fixture、新静态测试、新报告及专属evidence/s3-durable-rejection-handoff-test-*；开发只写ADR25，主代理同步主文档，审查独立记录。

拟执行目标静态检查与完整tests/spec，实际次数和结果写入[报告](../test-reports/s3-durable-rejection-handoff-2026-12-09.md)。真实可信证明签发/撤销、wire/错误顺序、MySQL key预留/锁/CAS/隔离级别、事务原子性、崩溃窗口、outbox、worker预算/保留、旧路由迁移、浏览器SAFE、商家UAT、Docker新构建与生产验收均planned/not_run。未来业务实现须需求精确Ready、先实际观察缺失行为失败，再实现并独立回归。
