# S3.7 已拒批次独立停止规格静态核对报告

日期：2026-12-08。依据 [ADR-0024](../adr/0024-rejected-batch-stop-and-recovery.md)、[计划](../test-plans/s3-rejected-batch-stop-v1.md)及[固定矩阵](../test-fixtures/s3-rejected-batch-stop-v1.json)。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整42条AC/trace仍planned/not_run。

最终105个固定向量、18项目标检查和完整627项规格检查全部通过，退出码0，无失败、错误或跳过。本轮是M0合成规格静态核对，不是业务Red/Green、真实事务/并发/崩溃证据、完整服务Ready、业务批准或生产验收。24个真实运行上下文仍planned/not_run；可信T1候选/当前T2事实为服务核验后的规格符号，未执行原始普通请求解析、真实资格签发或服务接收。测试不调用业务reducer、HTTP、数据库、Agent或旧纯planner。

测试角色先读取仓库AGENTS.md并保存25项保护输入manifest，与S3.6最终src、OpenAPI、两份Schema、示例、trace和历史ADR身份完全相同；精确非pycache源码文件集未变。沿用S3.6已执行744/744单元基线，本轮未无理由重复单元测试。使用已有Python 3.12.15 / macOS 15.7.7 arm64环境，没有安装依赖、创建基础设施或访问旧归档。开发维护新ADR、主代理同步主规格、测试仅写计划/fixture/静态测试/报告及专属证据，审查独立核对。

固定流程明确只有步骤a。T1/T2各自保存连续已提交历史，静态检查独立推导step状态、版本、启动marker及水位，并核对源态、候选scratch与账号绑定。已确认waiting_human历史之后的scratch resumed→failed→非法后缀不改变T2等待状态；新started→failed有独立真实启动证据才有stop候选，两种结果都不把回滚started写进历史。attempt.failed/uncertain在间隙消费独立序号而保留active步骤；安全failed释放旧绑定，uncertain保留历史绑定及quarantine而不伪造incident；同job已有新running holder时当前job为running。已cancelled明确存在用户取消、已确认step.cancelled和complete来源；已succeeded与同结果可信known failed矛盾转ADR21交接。

结果区分stop事实接收、receipt候选拒因关联、原events单key恢复索引和普通cache。不同digest冲突仍保存本次合格候选快照，但不覆盖旧key索引/cache；独立stop传输scope同key异内容保持旧stop响应/冲突，与原events key竞争分别覆盖。查询可读自身receipt快照，但不因此取得冲突原key的恢复权限。T2已核验incident的同原绑定quarantine窄例外、无依据quarantine矛盾、active换holder拒绝、closed原attempt不改新holder、风险优先ADR21、提交未知及四类故障窗口均有固定向量。静态交接标记不代表真实incident事务已经执行。

准备与检查中发现的缺陷均保留原始证据，不能称缺失业务行为Red。首轮100例/16项目标01实际有1项失败：负例类别实际25，测试计数误写26，其余显式oracle通过。补入新的边界后，105例目标02为17/17、完整规格01为626/626，但这些早期通过的断言不足以证明T1/T2历史可解释，不能替代最终结果。

主代理及独立审查随后发现waiting源态仍配running步骤、水位未消费attempt终结、新holder同job仍queued，以及complete终结步骤不全terminal。先新增历史一致性断言实际运行目标03-history-check，18项检查产生11个失败subtest，原输出未覆盖。随后补全单步T1/T2历史和账号处置，目标04-history-fixed为18/18。替补审查再指出三个activecancelled候选符号仍继承step.failed scratch；先新增一致性断言运行目标05-scratch-check，18项检查产生3个失败subtest，再修正scratch并增加逐项源态推导。retired最终只作真实failed attempt的历史角色描述，不是新状态。上述均为规格数据/静态检查修订。

最终目标命令：`.venv/bin/python -m unittest discover -s tests/spec -p test_rejected_batch_stop_spec.py -v`。目标06-final UTC开始2026-12-08T11:13:28.479397+00:00，结束2026-12-08T11:13:28.577166+00:00，18/18通过。完整命令：`.venv/bin/python -m unittest discover -s tests/spec -v`。完整规格02-final UTC开始2026-12-08T11:13:37.518012+00:00，结束2026-12-08T11:13:39.004159+00:00，627/627通过。两轮均记录77项输入前后SHA-256一致，25项受保护输入与基线相同。早期目标01记录48项输入，后续扩大为77项，所有历史轮次均保持其各自运行前后身份相同且保护基线匹配。

最终运行身份：

- ADR-0024：`6bbc061dc5b57bf1e1fbf90aaa9164cdc72ff0504b67c2d0cd37163a0d5e793d`。
- fixture：`3b172aaa351327506751b570da484c38c781c857048b630134816452e1089ee7`。
- 静态测试：`d5152cb0538e31b30467d3274f3227d8db552bd3e78d0e8bc3dd632b435a6f01`。
- 计划：`98ab32e644c285abd8191354953bac3c00d7496a237933456d08726fbb8d0236`。

每次运行的原始输出和metadata均独立留存；metadata含精确命令、环境、UTC起止、退出码、输入前后及输出摘要。新原始证据使用代码路径，保持Docker既有排除边界：

- `docs/test-reports/evidence/s3-rejected-batch-stop-target-01-20261208T105950094344Z.txt`，同前缀`-metadata.json`，保留1项静态失败。
- `docs/test-reports/evidence/s3-rejected-batch-stop-target-02-20261208T110556740050Z.txt`，同前缀`-metadata.json`，早期17项通过。
- `docs/test-reports/evidence/s3-rejected-batch-stop-full-spec-01-20261208T110613295794Z.txt`，同前缀`-metadata.json`，早期626项通过。
- `docs/test-reports/evidence/s3-rejected-batch-stop-target-03-history-check-20261208T110750126776Z.txt`，同前缀`-metadata.json`，保留11个失败subtest。
- `docs/test-reports/evidence/s3-rejected-batch-stop-target-04-history-fixed-20261208T111111241805Z.txt`，同前缀`-metadata.json`，18项中间通过。
- `docs/test-reports/evidence/s3-rejected-batch-stop-target-05-scratch-check-20261208T111219000595Z.txt`，同前缀`-metadata.json`，保留3个失败subtest。
- `docs/test-reports/evidence/s3-rejected-batch-stop-target-06-final-20261208T111328479397Z.txt`，同前缀`-metadata.json`，最终18项通过。
- `docs/test-reports/evidence/s3-rejected-batch-stop-full-spec-02-final-20261208T111337518012Z.txt`，同前缀`-metadata.json`，最终627项通过。
- `docs/test-reports/evidence/s3-rejected-batch-stop-protected-inputs-2026-12-08.json`，只读保护基线。

报告收尾已重新核对以上原始输出摘要及metadata，保留全部失败和中间通过；hash只证明输入身份，不替代语义审查。独立审查的目标复跑及手算结果在其review记录单列，本报告不预报尚未发生的审查结果。主代理后续M0、Poetry锁及差异检查亦单列。

stop接收不证明SAFE、浏览器停止或平台结果结清，不授予终结、重试、清扫、续租、claim或解除隔离权限。真实可信源/撤销、完整wire/查询/错误顺序、规范化/保留/去重/预算、普通回滚到独立stop提交间隙的持久handoff、未提交active步骤修复、过期终结、完整complete、MySQL锁/索引/CAS/并发/原子性/崩溃/outbox、浏览器、商家UAT、Docker新构建及生产验收均未执行，仍planned/not_run。相应业务实现仍须精确Ready、实际观察目标缺失行为Red、实现并独立Green/Review。
