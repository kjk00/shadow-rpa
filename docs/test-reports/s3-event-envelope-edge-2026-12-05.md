# S3.3e 执行事件原始格式执行记录

当前状态：2026-12-05 本地 Schema 子范围已完成本轮独立 Ready、真实 step_id 合同 Red、限定 OpenAPI 修订、独立 Green、代码及最终文档 Review，整合静态复核通过。需求链：REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-AGT-001 的事件协议。完整 AC/trace 仍为 planned/not_run。本记录是本地 Schema 合同证据，不是业务 TDD、服务行为、UAT 或生产验收。

以下至原始 Red 身份清单保留早前 Red 时的记录；本轮接续、已授权旧保留门禁维护及当前证据见后续章节。计划和 fixture 中的待 Ready 状态字段保留其冻结快照身份，不代表本轮门禁仍未执行，也不表示草案已获业务批准。

测试角色在独立 Review Ready 后，仅运行计划中的目标 spec；未修改 OpenAPI、pyproject、poetry.lock 或旧 S3.3a/S3.3d 测试/向量。运行环境：Python 3.12.15，macOS 15.7.7 arm64，jsonschema 4.26.0，referencing 0.37.0。UTC 开始和结束时间均记录到秒：2026-12-05 07:43:22 UTC。

精确命令：.venv/bin/python -m unittest discover -s tests/spec -p test_execution_event_edge_contract.py -v

结果：运行 5 个 unittest 方法，失败 7 个固定向量子断言，0 errors，退出码 1。七个失败全部是 ExecutionEvent.step_id 接受 step_one 后附一个 LF；分别覆盖 step.started、step.succeeded、step.failed、step.waiting_human、step.resumed、step.cancelled、step.uncertain。失败诊断仅含合成 case ID、schema 名、失败关键字集合；没有打印输入载荷。

29 个 occurred_at 固定向量全部通过专用 checker 的 FormatChecker.conforms、完整 ExecutionEvent 与完整嵌套 EventBatchRequest 实例检查；checker 本身的日历/时钟/offset 预期没有失败。step_id 的非 LF 末尾向量均通过预期。Harness 元模式、组件本地引用、远程 retrieval 拒绝、checker 隔离及输入无变异检查通过。上述环境和测试基础设施错误为 0；Red 是旧 OpenAPI 的目标 pattern 边界误接受，不是环境错误。完整原始输出位于 [Red 输出](evidence/s3-event-envelope-edge-red-2026-12-05.txt)。

执行时冻结身份 SHA-256：

- 计划 docs/test-plans/s3-event-envelope-edge-v1.md：72a0526d61c3b4a471c0f92246b2a5802182dd11769baf194f609a9dd5c91623
- 固定向量 docs/test-fixtures/s3-event-envelope-edge-v1.json：cd06637e3d015dc69d9964d874fdb53e31f67d824abdfb39dd2067628d242fba
- 目标 spec tests/spec/test_execution_event_edge_contract.py：f2790279f082c0ced7488fef98a3a9350cab315c6f8128b419f255ece9e252f0
- 旧 OpenAPI docs/contracts/openapi.json：7f3453c350a8c4fef03acaca9e5823cabc34e6ba61217557273841ebc997e642
- 原始 Red 输出：7e4de99c8611a8c29196609d845e961b9c57322168d8e416b62809455bf30db2（101 行）

原始 Red 时仅授权主代理核验失败与文件身份；任何 Green 前的 OpenAPI 修订必须由主代理按冻结白名单另行授权。当时计划中的全量单元/spec 回归、M0、锁、差异检查、独立 ECMAScript 锚点探针、服务/数据库/容器/浏览器验收均尚未执行；当前本地检查状态如下。

## 本轮接续 Ready 与实际 Red

测试与审查分别复核固定 oracle、完整事件及嵌套请求、离线引用、实例级 checker 注册和白名单后，主代理确认局部 Ready。测试在 OpenAPI 修改前以同一精确目标命令于 UTC 14:58:53.976353–14:58:54.119669 复跑，仍为5方法、7个 LF 子断言失败、0 errors、退出1；[本轮 Red 原始输出](evidence/s3-event-envelope-edge-continuation-red-2026-12-05.txt)的 SHA-256 为 030156f9d442445c926ece6e87206926c91e243c9fe7184717beeec15e02f914。命令、起止时间、环境、输入和输出身份见同前缀 continuation-red-metadata-2026-12-05.json。计划、fixture、目标 spec 与旧 OpenAPI 的四项身份均与上列原始 Red 一致。

日期格式部分另用[只读对照源码](evidence/s3-event-envelope-edge-bare-checker-probe-2026-12-05.py)及[原始输出](evidence/s3-event-envelope-edge-bare-checker-probe-2026-12-05.txt)实测：同一19个固定非法时间分别用于完整 ExecutionEvent 和嵌套 EventBatchRequest，共38检查；裸 FormatChecker 全部误接受，专用 checker 全部以 format 关键字拒绝，0偏差、退出0。此为本轮补充格式覆盖证据；专用 checker 在早前 Red 时已存在，不能补称为历史日期 Red、业务 TDD 或生产入口验证。该对照输出 SHA-256 为 042b75751a4774caa49f304d5824d9ec3929ee4249ef874c3fbe26ea243d2387。

## 限定修订与真实回归发现

主代理核验本轮 Red 后授权开发，只修改 ExecutionEvent.properties.step_id.pattern 的末尾锚点为绝对末尾约束；DateTime、其他 OpenAPI 对象、依赖和 src 均未修改。新 OpenAPI SHA-256 为 1d89e0539f49d444cca19c645f0cced9c5ecf4699898675a591bd17607aed556。

首次独立回归的目标5/5、单元744/744、锁与差异检查通过，但全量规格351方法出现1项真实维护冲突：S3.3d 的 test_non_target_openapi_objects_preserved 将新获授权的 step_id.pattern 也纳入历史非目标 hash。该首次失败原始文件名为 [spec-green-2026-12-05.txt](evidence/s3-event-envelope-edge-spec-green-2026-12-05.txt)，**文件名虽含 green，实际退出1、1 failure、0 errors**；对应 metadata 保留实际退出码，未覆盖或隐藏此结果。

主代理先在 ADR-0016 记录范围，独立审查同意后，测试仅维护旧 spec 的这一方法：先断言 pattern 精确等于 ADR-0016 的新值，再仅在私有副本中还原旧值，沿用原 PRESERVED_OPENAPI_SHA256 常量。没有重算 hash、扩大对象豁免或改写195个固定实例预期。tests/spec/test_event_batch_contract.py 的前/后 SHA-256 分别为 5bb3cbb9db1d4bb3d8187c46e22a5c6ee45bb751b7fd28b22fb534d3746b9fd1、de972b837fb2ee6481572202dc9c94dfa738a9d8caf3ceb3488f4817c0247e11。

[保留门禁变异探针](evidence/s3-event-envelope-edge-preservation-mutation-probe-2026-12-05.py)运行真实维护后的方法：现合同通过；旧 pattern、任意 pattern、DateTime.format、ExecutionEvent.sequence.minimum、step_id.type、EventBatchResponse.type 六种漂移均拒绝，共7检查、0偏差，原始对象未变异。输出见 [变异检查](evidence/s3-event-envelope-edge-preservation-mutation-2026-12-05.txt)。这只维护静态保留门禁，不更改业务 oracle 或新增生产行为。

## 独立 Green 与实际检查

所有下列最终检查退出0，没有失败、错误或跳过；各原始日志同前缀 metadata 记录精确命令、UTC、输入/输出 SHA-256 和环境。解释性证据与 unittest 方法数分开统计。

| 检查 | 精确命令 | 实际结果与证据 |
|---|---|---|
| 目标 Schema | .venv/bin/python -m unittest discover -s tests/spec -p test_execution_event_edge_contract.py -v | 5/5；29时间向量、18 step_id向量×7类型；[日志](evidence/s3-event-envelope-edge-target-green-2026-12-05.txt) |
| 全量单元 | .venv/bin/python -m unittest discover -s tests/unit -v | 744/744；[日志](evidence/s3-event-envelope-edge-unit-green-2026-12-05.txt)；旧门禁维护后无业务修改，无需重复 |
| 受影响 S3.3d | .venv/bin/python -m unittest discover -s tests/spec -p test_event_batch_contract.py -v | 201/201；[最终日志](evidence/s3-event-envelope-edge-affected-final-green-2026-12-05.txt) |
| 全量规格 | .venv/bin/python -m unittest discover -s tests/spec -v | 351/351；UTC15:04:14.632414–15:04:15.551248；[最终日志](evidence/s3-event-envelope-edge-final-spec-green-2026-12-05.txt)，SHA-256 2aebc45c734cc468e1cde89f30e31574fa40b49f1850bf014decf1964c3158bd |
| 锁 | /Users/jj/.local/bin/poetry check --lock | All set；[日志](evidence/s3-event-envelope-edge-lock-green-2026-12-05.txt) |
| 差异 | git diff --check | 通过；[日志](evidence/s3-event-envelope-edge-diff-green-2026-12-05.txt) |
| M0静态 | .venv/bin/python tools/check_m0.py | metadata增加前归档33 OK/1预期warning/0失败；全部14份metadata落盘后实跑35 OK/1预期warning/0失败；39个未来路径，最终整合复核另记 |

ECMAScript 使用 Node v26.13.1 原生 RegExp 与相同18个固定 step_id 向量，当前新 pattern 和历史旧 pattern 各18/18、0偏差、退出0。精确命令分别为 node docs/test-reports/evidence/s3-event-envelope-edge-ecmascript-probe-2026-12-05.cjs，以及追加 --historical-pattern；源码和[当前输出](evidence/s3-event-envelope-edge-ecmascript-current-final-2026-12-05.txt)、[历史 pattern 输出](evidence/s3-event-envelope-edge-ecmascript-historical-final-2026-12-05.txt)均保存。Node 旧 pattern 没有重现 Python/jsonschema 的 LF 误接受；此结果只证明相应引擎的实际行为和新约束的预期语义，不宣称所有消费者正则语义一致。

10项预存身份见 evidence/s3-event-envelope-edge-preserved-inputs-2026-12-05.txt，其中9项守恒：本切片 plan/fixture/spec、旧S3.3a ADR/fixture/spec、旧S3.3d ADR/fixture、traceability。唯一授权例外为上述 S3.3d spec 保留门禁维护；不能宣称全部旧测试文件身份不变。原始 Red 日志及全部固定向量未改。

## Review 与未执行验收

审查角色独立复验目标5/5、受影响 S3.3d 201/201及全量规格351/351；另对五类负向漂移检查通过，确认OpenAPI仅单字段变化和保留门禁的最小维护，无剩余代码阻断。主代理负责文档整合后的最终静态复核和状态同步。

最终整合补记：主代理同步 README、需求、Agent协议、验收、路线、ADR和M0记录后，定向复核 M0 为35 OK/1预期warning/0失败（39个未来测试路径），锁与差异检查通过；审查角色独立复读全部上述现状文档和本报告，无剩余阻断。旧 S3.3d 段落中日期/末尾边界的现状引用已明确指向 S3.3e 本地补充证据。下一切片 S3.4a 取消命令与观察确认仅为规格候选，仍未 Ready，不包含服务实现或验收。

已计划但不在本切片执行的项目继续未验收：生产日期入口、认证及租户/attempt归属、可信 fencing/租约、共享账本、服务状态归约、取消确认、HTTP、真实 MySQL 事务、容器/浏览器、真实商家平台、业务 UAT 和生产容量/发布。完整42条 AC/trace 保持 planned/not_run，草案不因局部检查通过而变成业务批准。
