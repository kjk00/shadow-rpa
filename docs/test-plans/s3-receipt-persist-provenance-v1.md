# S3.10 receipt/persist 可信来源静态核对计划

日期：2026-12-09。依据 [ADR-0027](../adr/0027-receipt-persist-provenance.md)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-EXEC-001/002/003、REQ-WF-001/002、REQ-TEN-001、REQ-AGT-001。M0 拟定规格，非业务批准或服务 Ready。

固定输入为 [67个显式合成案例](../test-fixtures/s3-receipt-persist-provenance-v1.json)，检查文件为 `tests/spec/test_receipt_persist_provenance_spec.py`。分类为来源16、当前准入4、批次复用8、原key恢复9、完成集合/计数16、零行6、原子提交6、迁移2。案例标签仅表达内部规格子门禁，不能当作 HTTP 错误码或新增 wire。

## 方法与目标

- 逐分量改变 tenant/account/job/attempt、固定发布版本/定义、persist step/ordinal、entity、规范 source 引用及同源运行输入身份，确认来源不相同；客户端声称及非 persist 定义不能代替服务核验。source_ref 使用简写符号，例如 normal.rows，表示已规范化的发布引用，不是待校验 DSL 字符串。
- 两个 persist 可共享同 source 和实际输入；pA、pB 仅 step/ordinal 不同，分别接收5行。相同 batch 和内容不能跨步复用；原来源 new-key 合法复用不要求原步骤仍 running，但仍须当前普通准入；新 batch 要有当前 persist 执行资格与当前可信输入。
- 原 key 已保存同完整请求响应在当前认证、可见性和历史归属成立后只读恢复；关闭、lease 到期、步骤推进、来源缺失或后来证据信任撤销不重绑或重算。跨租户/主体及摘要冲突保持拒绝。
- 从 registry 的不可变 Origin 分出 R_p，核对不相交、并集、每步唯一 receipt 原 accepted 累计和同源 count。pA 的2+3来自两个批次，第二批全 unchanged 仍计3；pB 单批5。全R相同、每步计数也相同但互换成员仍拒绝；覆盖重复、遗漏、孤儿、计数错误和未知 source_count。合法全集/计数只通过子门禁，不能证明实际输入覆盖、分页或完整 verify。
- failed/uncertain 可在原 tenant/attempt 归属成立时引用缺来源历史 receipt 的合法子集，不从中推导安全停止或放宽有限确认资格。未知/跨归属成员仍拒绝。
- 真零要求可信同源零行、空分区、accepted=0 且不调用 records；异常空页、未知输入、虚造 receipt 或调用空 records 均不成立。
- 零行来源本身亦须有效核验，不能仅凭 verified_zero 标签忽略 Origin 撤销；提交点普通门禁丧失只保留原事实，不提交新摄取组。
- 业务/receipt/Origin/成员/响应/audit/outbox 为目标提交组；全部成功、回滚、提交未知及提交前证据信任失效分别核对，生命周期/步骤/事件零变化。旧缺来源或来源歧义阻断新摄取与成功，保留历史并授权核对。

registry 是案例可引用的符号名册，不是一份所有案例共享的运行数据库。每个 completion 案例的 authoritative_receipts 才是其 R；每个 standalone 零行案例的 receipt_ids 表示该案例 R_p。其他类案例独立，不将多个提案串成真实已提交历史。布尔门禁、source_count 和证据标签均假设来自服务核验，不授予 Agent 自报权；真实传递、签发与执行仍未 Ready。

completion 检查只针对案例提供的 step_outputs 及 R 的来源分区/计数子门禁，不穷举固定发布流程的全部必需 persist。registry 的 pP/rP1 不在这些案例的 R，不能据此推导 pP 已运行、真实零行或可忽略；即使 valid 也不证明全部必需步骤与 verify 已完成。相同/不同 Origin 并发和成员竞争仅保留在真实运行计划，本轮没有串行竞争历史或真实并发执行证据。

测试仅用标准库做独立集合/身份/计数不变量核对，不导入业务代码、不构造服务实现，不访问数据库/broker/浏览器。普通准入符号不展开完整未冻结状态矩阵；原子增量目标和提交未知不证明真实事务。

## 执行与证据

先确认 ADR27 稳定，再执行现有 `.venv/bin/python -B -m unittest discover -s tests/spec -p test_receipt_persist_provenance_spec.py -v`，然后完整 `tests/spec`。不新增依赖，不更改旧 ADR、src、wire/schema、示例或 trace，不改旧 hash 门禁；既有全规格保护检查同时回归。当前仅新增静态规格，不制造缺失业务 Red，也不称业务 TDD。真实失败（如有）保留原输出并说明原因。

测试独占本计划、fixture、spec、[测试报告](../test-reports/s3-receipt-persist-provenance-2026-12-09.md)及 test 前缀证据。开发独占 ADR27，审查独占 review 记录，主代理整合主文档。原始命令/UTC/退出码/输入身份与输出写入 `docs/test-reports/evidence/s3-receipt-persist-provenance-test-*.txt`，避免把新 evidence 加入 Docker 上下文。

## 未执行的运行验收

fixture 中11项真实上下文均 planned/not_run：来源传递/签发、可信输入及撤销、请求身份编码、MySQL 原子性/索引、提交授权竞争、records/complete 竞争、崩溃/提交未知、HTTP/恢复查询、旧来源兼容迁移、完整 verify/覆盖、Agent/浏览器/商家 UAT。完整42条 AC/trace 保持 planned/not_run；单元744/744是本轮进展检查已独立复验的既有范围，不为 S3.10 新运行验收。Docker 新构建及生产验收不在本计划已执行范围。
