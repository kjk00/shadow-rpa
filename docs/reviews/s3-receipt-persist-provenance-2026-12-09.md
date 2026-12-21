# S3.10 receipt 与 persist 可信来源独立审查

日期：2026-12-09。结论：当前局部 M0 内部规格未见剩余阻断，独立静态审查通过。依据 [ADR-0027](../adr/0027-receipt-persist-provenance.md)，主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-EXEC-001/002/003、REQ-WF-001/002、REQ-TEN-001、REQ-AGT-001。不表示业务批准、服务 Ready、业务实现或生产验收。完整42条 AC/trace 继续 planned/not_run。

审查角色只写本记录及本切片 review 前缀证据；其余文件只读，不读取恢复归档、不安装依赖、不提交或发布。

## 预审范围

独立读取 ADR-0010、ADR-0026、工作流 persist/verify 规则、RecordsRequest/Receipt/CompleteRequest 和 Agent 协议，逐行核对 ADR-0027。现有 RecordsRequest 拒绝额外字段且没有 step_id，Receipt 也没有来源字段；内部 Origin 不因此成为现有 wire 的能力。实际无歧义来源传递、签发、输入成员身份和撤销机制仍须 Ready。

已向开发/测试指出并核对：同 source、entity、内容和计数不能合并不同 persist；原 key 已提交恢复不按当前步骤重绑；new-key 旧 batch 复用仍需普通准入和原 Origin，但不额外要求原步骤仍 running；新 batch 则须当前该 persist 的执行资格与输入事实。R_p 必须互斥分割 R，唯一 receipt 原计数求和；计数相等并不证明内容覆盖或完整 verify。真实零输入须同源可信证据且 R_p 为空；缺来源或后撤销不能删除历史、编造补证、放行新摄取或成功，但不能一刀切阻断合法原 key 恢复和原 failed/uncertain 限权安全确认。

预审后继续独立核对最终固定案例与身份。审查开始时捕获45项保护身份：26份既有 ADR、13份非 pycache 源码及6份 wire/Schema/示例/trace/依赖文件。记录在 `docs/test-reports/evidence/s3-receipt-persist-provenance-review-protected-inputs.txt`。

## 执行与剩余门禁

最终独立 audit02 对67个显式案例重建身份逐分量比较、原 key 限权恢复、新 key 原来源复用、权威成员分区/原计数、可信零行、统一提交目标及旧来源保留，共338项断言、0失败，退出码0。审计不导入测试 oracle 或业务实现。另有3条审查专用同 batch 同/异 Origin 串行符号历史，分别核对单一赢家、来源不可变及不重复计数；这是独立的逻辑核对，不属于测试 fixture 的运行历史，不证明真实并发或 MySQL 锁行为。

audit02 UTC 2026-12-09T05:21:22.226106+00:00 至05:21:22.282873+00:00；独立 target01 UTC 2026-12-09T05:21:22.229887+00:00 至05:21:22.290444+00:00，目标13/13、退出码0。两次六项直接执行输入前后相同；45项保护文件和13项非缓存源码精确集合均匹配。原始输出和各自 metadata 位于代码路径前缀 `docs/test-reports/evidence/s3-receipt-persist-provenance-review-audit02`、`docs/test-reports/evidence/s3-receipt-persist-provenance-review-target01`（.txt及-metadata.txt），脚本为同目录 `s3-receipt-persist-provenance-review-audit.py`。

首次 audit01 在 same_batch_same_origin 失败，是独审脚本预先将来源证据词汇假定为 valid，而最终 fixture 使用 service_verified。不是 fixture 裁决问题，也不是业务 Red；保留原输出/metadata，按最终词汇修正审查脚本，并补核最终新增的同源 count 证据、零行 Origin 和提交点普通门禁后才执行 audit02。audit01 输入前后稳定，但未完成全部案例。审查准备工具曾有 JavaScript 请求解析错误，执行尚未启动，不计入静态审计或 TDD。

复读测试角色 [计划](../test-plans/s3-receipt-persist-provenance-v1.md) 与 [报告](../test-reports/s3-receipt-persist-provenance-2026-12-09.md)，以及 test-target-01/test-full-spec-01 原始输出，目标13/13及完整规格687/687为实际执行；两次54项输入稳定及旧50项保护/精确源码集合匹配。完成案例只对给出的 step_outputs 和 R 核对来源分区/计数，不穷举全部必需 persist；pP/rP1 不在案例 R 不证明它已运行或真实零输入。计数符合仍不证明完整输入覆盖、verify 或成功，所有 success_proven 均为 false。测试角色明确无串行并发历史，与本审查另列的3条符号历史不混算。744/744单元是此前本轮进展盘点的复验，S3.10没有再次运行，也不冒充新来源行为测试。

最终四核心 SHA-256：

- ADR27：c6b38c97a539596c235386206dea3915d9147ee799bcf5bb79c651aa751203d2。
- fixture：710c09f723b3e2d0f191ef829ec26ea3a878027ea96e758b8019d336d01110f5。
- 计划：2596b1603506d9148f3a59f5cee4481f2a40fd7fafc6ee73cf193d7058196bb8。
- 静态测试：4ee594d5fe92d8711ea816d5a36d302ea28f50614e02e91663bade6e11107a7a。

以上仅证明 M0 合成规格与文件身份的一致性，不称业务 TDD/Red/Green、完整 AC、真实事务或并发通过。最终主文档整合检查由主代理另记。

来源传递与签发、输入权威身份、规范化、完整普通准入/错误/查询、verify/覆盖、checkpoint、MySQL 索引/锁/CAS/回滚/提交未知/outbox、迁移、Agent/浏览器/商家 UAT、Docker 新构建及生产验收均未由本项闭合。
