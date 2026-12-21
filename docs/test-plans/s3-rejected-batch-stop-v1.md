# S3.7 已拒批次独立停止与拒绝恢复规格计划

日期：2026-12-08。依据 [ADR-0024](../adr/0024-rejected-batch-stop-and-recovery.md) 及[固定矩阵](../test-fixtures/s3-rejected-batch-stop-v1.json)。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整42条 AC/trace 保持 planned/not_run。

本轮仅为M0合成规格静态核对：105个固定向量、18项检查及24个planned/not_run运行上下文。不导入业务reducer、HTTP、数据库、Agent或既有planner，不称业务Red/Green、真实并发/崩溃测试或服务Ready。T1候选核验与T2当前快照明确分离；可信事实为服务已核验的规格符号，不能映射为Agent提交布尔字段。错误标签不是新wire错误码。

目标覆盖：完整结构/活动准入/全部事件身份连续性先于语义；首个非法项前合法failed/activecancelled与独立同结果/真实启动证据；pending清扫、非法后项、缓存命中本身不生候选；当前身份与历史绑定先于缓存/查询；原lease后来过期仅停止；活动原attempt首次stop+1、已有stop0、取消命令仍需独立stop首写；T2 incident已隔离但同绑定保持时账号/风险全0；closed/retired只历史接收、新holder0，active换holder矛盾拒绝；可信新增unknown/矛盾优先ADR21，检查只输出交接必要性，不能假称已运行incident事务。

事实身份、独立stop传输key、原events key和拒绝恢复关联分别检查：同事实同/新key不新增接收或attempt版本，另一个合格原拒绝请求仅可新增不可变候选关联；digest冲突/已有响应不覆写，已合法核验候选可在cache抢先后独立登记。receipt_candidate_associations保存本次合格候选拒因，即使原events key冲突仍+1；original_key_recovery_index在不同digest已占用时0，不能覆盖。独立stop同key异内容保持旧stop响应/冲突，其合格新事实接收结果只另行查询；无T1候选不能借冲突取得资格。查询可读自身receipt候选快照但无原cache恢复权。普通回滚释放全部锁之后才开始独立事务，接收/首stop/关联/audit同提交，拒绝cache另事务；崩溃前、提交未知、提交后cache前及响应丢失区分，查询未见不授执行权。浏览器停止、结果结清、SAFE、重试、终结与清扫权限均不由stop推导。

显式T2普通快照保存真实step状态/版本、水位和step启动marker：T1已确认waiting_human→scratch resumed→failed→非法后缀，独立stop后仍waiting且无步骤或job版本变化，不能借running重排；本批新started→failed有独立真实启动证据时可stop，无证据拒绝，两者都不把回滚started写为普通历史。retired仅为真实终结attempt的历史角色描述。T2 quarantine例外只允许同原holder/token且已核验既存incident；没有该安全依据时授权核对。

矩阵固定为单步骤发布流程a，逐例给出T1/T2已提交连续历史。历史检查独立重建step状态、版本、启动marker及水位；attempt.failed/uncertain终结另消费一个序号而保留active步骤；已cancelled须用户取消、已确认step.cancelled及complete来源；已succeeded与同结果已知失败冲突进入ADR21交接，不作正常known-stop接收。新holder同job已running时保留旧attempt失败历史和当前job running，历史响应快照与当前快照分别核对。这里只核验合成历史/事实符号，未执行真实原批解析、签发、事务或控制面权限。

测试保护25项src/wire/两份Schema/示例/trace/历史ADR，精确身份来自S3.6最终基线，保留744/744单元基线且源码未变时不无理由复跑。开发仅写新ADR；主代理同步主规格；测试仅写本计划、fixture、对应静态测试/报告与evidence/s3-rejected-batch-stop-*；审查独立核对。每次执行唯一原始输出与metadata，记录命令、UTC起止、退出码、输入前后SHA-256、保护基线和输出摘要，静态失败不覆盖。新原始证据仅使用代码路径，保持Docker构建上下文边界。

计划执行目标静态检查和完整tests/spec回归；实际结果由[测试报告](../test-reports/s3-rejected-batch-stop-2026-12-08.md)记录。可信来源/撤销、完整wire/错误顺序/规范化/保留/预算、原回滚至独立提交间隙持久handoff、未提交active步骤修复/过期终结、完整complete、真实MySQL锁/CAS/并发/原子性/崩溃/outbox、浏览器、商家UAT、Docker新构建与生产验收均另列planned/not_run。未来实现须精确Ready、观察真实缺失业务行为Red，再实现并独立Green/Review。
