# S3.10 receipt/persist 可信来源静态核对报告

日期：2026-12-09。依据 [ADR-0027](../adr/0027-receipt-persist-provenance.md)、[计划](../test-plans/s3-receipt-persist-provenance-v1.md)及[固定案例](../test-fixtures/s3-receipt-persist-provenance-v1.json)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。

目标13/13及完整规格687/687实际通过，退出码均0，无失败、错误或跳过；67个显式合成案例及6份 receipt 名册由13个方法分组核对。本轮只证明 M0 拟定来源/集合/计数不变量与旧规格回归，不是服务 Ready、业务批准、业务 TDD/Red/Green、真实 MySQL 事务/并发/崩溃或 HTTP/Agent/浏览器验证。完整42条 AC/trace 与11项运行上下文继续 planned/not_run。

## 覆盖与边界

Origin 核对 tenant/account/job/attempt、固定发布版本/不可变定义、persist step/ordinal、entity、规范 source 与该 attempt 运行输入身份。16例中逐分量错绑及客户端单方声称、缺证据、非 persist 均拒绝。4例新 batch 当前准入区分当前 persist 资格、输入时效和信任撤销；普通准入仍为服务核验符号，不是完整状态矩阵实现。

8例批次复用区分同源、同 source 但不同 persist、不同 entity/内容、停止、旧 Origin 缺失或撤销。原来源同 batch new-key 复用不要求原步骤仍 running，不能重绑当前步骤；仍须普通门禁。9例原 key 恢复先验当前认证/可见性/历史主体，随后只读原响应；步骤推进、关闭、过期、缺来源、后来信任撤销不改原响应或来源。

16例完成集合/计数核对仅针对案例提供的 step_outputs 及其权威 R 的分区。pA 两批2+3行、第二批全 unchanged；pB 同一 source 的另一 persist 接收5行。全R及各步数量相同但互换成员仍拒绝，覆盖重复、遗漏、孤儿、错计数、未知/客户端自报/其他 source count，以及信任撤销。合法分区/计数只通过子门禁，不能证明实际输入成员覆盖、全部必需步骤、完整 verify 或成功 complete。registry 中 pP/rP1 不属这些案例的 R，不能据此假定 pP 已运行、真实零行或可被忽略。

failed/uncertain 的缺来源历史 receipt 合法子集只通过原归属子门禁，不能跳过既有有限确认资格，未知/跨域成员仍拒绝。6例零行须同时核验 Origin、可信同源零行、空分区、accepted=0 且不调用 records；异常空页、未知、虚造 receipt、空 records 调用及 Origin 撤销均拒绝。2例迁移保留历史，不从当前步骤或同源数量补猜来源，不新增摄取或产生成功结论。

6例提交检查业务/receipt/Origin/成员/响应/audit/outbox 的统一目标增量，区分成功、回滚、未知、证据撤销/缺失及提交普通门禁失效。生命周期、事件、step 均零增量，不授执行权。这里只核对显式提交目标；本轮无串行并发历史、真实锁竞争或数据库原子性证据，同/异来源并发与成员竞争仍在计划上下文中。

## 实际执行

沿用现有 `.venv` 的 Python 3.12.15，无新增依赖。目标命令 `.venv/bin/python -B -m unittest discover -s tests/spec -p test_receipt_persist_provenance_spec.py -v`：UTC 2026-12-09T05:20:34.820332+00:00 至05:20:34.879660+00:00，13/13、退出0。完整命令 `.venv/bin/python -B -m unittest discover -s tests/spec`：UTC 2026-12-09T05:20:51.471435+00:00 至05:20:52.971272+00:00，687/687、退出0。两次均设置 PYTHONDONTWRITEBYTECODE=1，未执行真实平台或连接数据库/broker。

两次共54项核心/旧保护输入前后完全一致，既有S3.9的50项保护身份及13项非缓存源码精确集合均匹配。新增前独立进展核对已实际复验744/744单元；S3.10未再次运行单元，不将该历史代码测试归作新来源业务行为证据。完整规格运行时本报告是明确“尚未执行”的准备文本，先建立有效引用；本段结果为随后补记，主代理最终文档整合回归另记。

执行前开发/审查/主代理指出补缺，61例扩展为67例，增加同 batch 缺/撤销 Origin、非可信/不同 source count、零行 Origin 和提交点门禁失效；这些均发生在首次实际测试之前，不称业务 Red。最初一次 fixture 生成工具请求自身解析失败，脚本和测试均未启动；随后生成成功。本轮没有 unittest 失败，不制造 TDD 证据。

原始证据使用代码路径引用，不扩大 Docker 上下文：`docs/test-reports/evidence/s3-receipt-persist-provenance-test-target-01.txt` 与 `docs/test-reports/evidence/s3-receipt-persist-provenance-test-full-spec-01.txt`，均含实际命令、UTC、退出码、54项输入摘要、保护核验及原始 unittest 输出。

冻结四核心 SHA-256：

- ADR27：c6b38c97a539596c235386206dea3915d9147ee799bcf5bb79c651aa751203d2。
- fixture：710c09f723b3e2d0f191ef829ec26ea3a878027ea96e758b8019d336d01110f5。
- 计划：2596b1603506d9148f3a59f5cee4481f2a40fd7fafc6ee73cf193d7058196bb8。
- 静态测试：4ee594d5fe92d8711ea816d5a36d302ea28f50614e02e91663bade6e11107a7a。

测试角色只写本轮 fixture/计划/spec/报告及 test 前缀证据；开发写 ADR27、独审另记，主代理整合主文档。旧 ADR、src、wire/schema、示例、trace 和依赖未由测试修改。现有 wire 无来源字段，本轮不解决无歧义传递；来源签发/输入成员/撤销、完整请求规范化、真实授权提交、MySQL索引/锁/CAS/唯一约束/原子性/崩溃/提交未知、HTTP错误/授权恢复、旧来源兼容迁移、完整 verify/检查点、Agent/浏览器/商家UAT、Docker新构建及生产验收仍须后续 Ready 与实际缺失行为 Red、实现和独立 Green/Review。
