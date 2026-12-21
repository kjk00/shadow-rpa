# S3.8 持久拒绝交接规格静态核对报告

日期：2026-12-09。依据 [ADR-0025](../adr/0025-durable-rejection-handoff.md)、[计划](../test-plans/s3-durable-rejection-handoff-v1.md)和[固定矩阵](../test-fixtures/s3-durable-rejection-handoff-v1.json)。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-TEN-001、REQ-DATA-002。全部42条AC/trace与20个真实运行上下文仍planned/not_run。

本轮最终94个合成固定向量、28项目标静态检查及完整655项规格检查通过，退出码0。它们只核对拟定M0规格、固定数据和文件身份，不是业务TDD/Red/Green、真实MySQL事务/并发/崩溃测试、Agent/浏览器验证、服务Ready、业务批准或生产验收。测试没有导入业务reducer、调用HTTP/数据库/broker或执行工作流。可信证明/认证/租约均为服务已核验的规格符号，不能转成Agent自报布尔字段，错误标签也不是wire错误码。

阶段明确映射为H0（T1已提交普通源历史及私有scratch试算）、H1（原请求事务提交决策）、H2（T2后续物化观察），不是ADR24的历史两事务时点。单步骤a的H0/H2历史独立重建step状态/版本、启动marker及连续水位；H1保存源态stop快照，H2接收沿用该快照或既有ADR24不可变接收，不因closed或新holder重新计算。waiting→scratch resumed/failed→非法后缀保留原waiting；scratch started须独立真实启动证据且从不回写普通历史。H1以后不出现新started/waiting/resumed，合法attempt.failed/uncertain单独消费序号并保留active步骤。

固定边界包含完整结构/账本/活动准入先于候选、failed/active cancelled双触发、pending取消与无真实启动拒绝、H1当前auth/tenant/ownership/public pair/incident/lease/held/fencing及原reservation/锁失效、提交前崩溃与提交未知、首次stop+1/已有stop0、跨key同事实与原key摘要独占。已有stop必须具ADR23唯一在途终态资格，不能借handoff重启新动作。marker恢复只需当前Agent认证与历史归属，不重新要求原执行lease或当前active/held；撤销Agent不能读marker或cache。

worker使用当前受限服务身份和持久资格，租户/历史绑定不符、旧claim/CAS不能推进；原Agent撤销或旧lease过期不删除stop。closed原attempt/新holder、原quarantine及已有可信incident边界均保持0账号/生命周期修改。proof缺失/撤销/矛盾、新风险、异常marker/cache、stop丢失、active换holder或预算耗尽保留原裁决并限权升级。未知/矛盾只表示ADR21交接必要性，未执行真实风险事务。receipt/关联/finalized同一物化事务，普通拒绝cache另事务；finalized且cache absent有独立固定例。fallback_adr24仅表示先前合格T1可另按ADR24重新核验，绝不是停止接收、认证豁免或持久保证。结构/账本/不可信前缀失败不授该标记。

测试角色只写新fixture、计划、静态测试、本报告及专属证据。开发写ADR25、主代理同步主规格、审查独立复核。沿用已有Python 3.12.15环境，没有安装依赖、新建基础设施或读取旧归档。S3.7最终31项保护输入、5项旧integration日志及13项精确非pycache源码文件集全部不变；包括OpenAPI、两份Schema、既有示例、完整trace、ADR24与S3.7 fixture/test/plan/report/review。744/744单元与627/627规格是S3.7历史执行基线，本轮没有重复执行单元检查，最终655是本轮实际完整规格执行。

准备中独立读审发现的时序缺陷在首轮前修正：失败支路不能无原因继承T2首stop；waiting不能在H1 stop后新增普通等待；H2 receipt必须保存H1快照，finalized与cache分开。target01为当时79例/18项通过，含局部csv文件未关闭ResourceWarning；target02改用read_text并补历史/快照/跨key/quarantine检查后为83例/21项通过。早期通过不代表后来新增边界已核验。

主代理及审查再发现marker恢复误依赖完整普通准入、H1缺显式当前tenant/ownership/incident/public pair、无资格前缀误置fallback，以及worker缺服务租户/历史绑定检查。先新增独立断言执行target03-boundary-check，25项产生4项真实静态失败，原输出保留；随后补齐字段、负例和判定，target04-boundary-fixed为92例/25项通过。这是规格数据/静态检查修订，不称缺失业务行为Red。全合法且无后续错误的批次归ADR23普通接受，本矩阵改用合法非stop前缀后语义拒绝，不用0普通增量冒充完整合法批次结果。

独立审查随后指出未提交分支仍把计划命名为handoff快照、普通H2已物化接收误标ADR24来源，以及marker/query读取把finalized等同cache已存。先新增断言执行target05-snapshot-cache-check，28项产生3项静态失败，原输出保留；随后把planned_handoff_snapshot与已持久handoff_snapshot分开（未提交/未知为None）、既存ADR24与H2_prior_materialization来源分开，增加finalized/cache absent的同key恢复和查询，target06-final为94例/28项通过。完整规格01-final的652项是修订前身份中间结果，完整规格02-final的655项是最终身份。上述失败均是规格/静态断言缺口，不是业务Red。

最终目标命令：`.venv/bin/python -m unittest discover -s tests/spec -p test_durable_rejection_handoff_spec.py -v`。target06 UTC开始2026-12-09T02:38:15.553150+00:00，结束2026-12-09T02:38:15.636258+00:00，28/28通过。完整命令：`.venv/bin/python -m unittest discover -s tests/spec -v`。完整规格02-final UTC开始2026-12-09T02:38:31.521036+00:00，结束2026-12-09T02:38:32.900724+00:00，655/655通过，无失败、错误、跳过或ResourceWarning。两轮均91项输入前后SHA256一致，36项保护身份匹配。

最终四核心身份：

- ADR25：`7f58288bddc106cc93c3687f05445fb811c05987fdd442d18c1ed4816ce97866`。
- fixture：`b6b3498d90d575bc6937f28b1326f632f3cbb00bcf933ba29e316d89b64c8f50`。
- 静态测试：`89717156e6dd0207131b36bdae8257807e92d5c11905732be2dd430251ade41e`。
- 计划：`c2ac6845dc29b07daf903e5da18e5d514b5d822540d2af856d79e0386f90d664`。

每次执行保留独有raw和metadata（精确命令、UTC起止、环境、退出码、91项输入前后身份、保护manifest摘要和raw摘要）；各轮当时输入稳定且36项保护相符。原始证据只使用代码路径，保持Docker上下文排除边界：

- `docs/test-reports/evidence/s3-durable-rejection-handoff-test-target-01-20261209T023233063853Z.txt`，同前缀`.metadata.json`，18项早期通过及ResourceWarning。
- `docs/test-reports/evidence/s3-durable-rejection-handoff-test-target-02-20261209T023340304882Z.txt`，同前缀`.metadata.json`，21项中间通过。
- `docs/test-reports/evidence/s3-durable-rejection-handoff-test-target-03-boundary-check-20261209T023415839351Z.txt`，同前缀`.metadata.json`，25项中4项静态失败，退出码1。
- `docs/test-reports/evidence/s3-durable-rejection-handoff-test-target-04-boundary-fixed-20261209T023458007962Z.txt`，同前缀`.metadata.json`，修订前25项通过。
- `docs/test-reports/evidence/s3-durable-rejection-handoff-test-full-spec-01-final-20261209T023547128689Z.txt`，同前缀`.metadata.json`，修订前652项通过。
- `docs/test-reports/evidence/s3-durable-rejection-handoff-test-target-05-snapshot-cache-check-20261209T023717492838Z.txt`，同前缀`.metadata.json`，28项中3项静态失败，退出码1。
- `docs/test-reports/evidence/s3-durable-rejection-handoff-test-target-06-final-20261209T023815553150Z.txt`，同前缀`.metadata.json`，最终28项通过。
- `docs/test-reports/evidence/s3-durable-rejection-handoff-test-full-spec-02-final-20261209T023831521036Z.txt`，同前缀`.metadata.json`，最终655项通过。
- `docs/test-reports/evidence/s3-durable-rejection-handoff-test-protected-inputs-2026-12-09.json`，只读保护manifest。
- `docs/test-reports/evidence/s3-durable-rejection-handoff-test-final-identities-2026-12-09.json`，核心/报告及raw/metadata摘要核对。

报告收尾重新核对所有raw摘要、metadata输入一致和保护身份；hash只证明身份，不替代语义评审。独立审查结果由其review记录，主代理M0/Poetry/diff及integration检查单列，本报告不预报未执行结果。

真实可信证明签发/撤销、wire/查询/错误顺序、H1当前授权提交协议、真实MySQL唯一约束/锁/CAS/隔离/死锁、崩溃与提交未知/outbox演练、worker预算/TTL/保留/接管、旧路由迁移、被拒active步骤修复/在途结果/过期终结、完整complete、浏览器SAFE、商家UAT、Docker新构建和生产验收仍planned/not_run。stop不证明SAFE=SETTLED∧STOPPED∧IDLE，不授续租、终结、清扫、重试、新claim、解除隔离或外部恰一次保证。后续业务实现仍须精确Ready，实际观察缺失行为失败，再实现及独立回归。
