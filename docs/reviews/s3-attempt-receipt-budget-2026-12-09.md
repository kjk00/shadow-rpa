# S3.9 attempt receipt 预算规格独立审查

日期：2026-12-09。结论：当前局部 M0 内部规格未见剩余阻断，独立静态审查通过；不表示用户业务批准、服务 Ready、业务实现或生产验收。依据 [ADR-0026](../adr/0026-attempt-receipt-budget.md)，主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-EXEC-002/001/003/004、REQ-TEN-001、REQ-AGT-001、REQ-WF-001。完整42条 AC/trace 和18项真实运行上下文继续 planned/not_run。

原审查角色完成设计预审后无法继续执行，本角色接替并确认了真实文件和执行环境；本记录取代先前“预审未完成”状态，但不把原角色计为完成最终执行。审查独占本文件及 review 专属证据，不修改 ADR、测试产物、主文档或 src，不读取恢复归档、安装依赖、提交或发布。

## 核对范围与结论

独立读取 ADR26、[固定矩阵](../test-fixtures/s3-attempt-receipt-budget-v1.json)、[计划](../test-plans/s3-attempt-receipt-budget-v1.md)、静态测试及[测试报告](../test-reports/s3-attempt-receipt-budget-2026-12-09.md)，并核对 README、需求、架构、领域、流程、安全、验收、路线、运维、Agent 协议和 M0 审查主文档。既有 complete.receipt_ids 最多1000项且成功必须精确全集，是本次预算的证据表示依据，不能改称业务批准容量或生产吞吐。

权威 R 绑定 tenant/attempt，order/product、所有 persist/key 共享预算。新 batch（包括同内容新 batch_id、全 updated 或 unchanged）产生一份 receipt 并消费1；相同 batch/entity/实际核验内容合法复用原不可变 receipt/计数，预算0。content_sha256仅标识records内容，不能替代 entity、路径/fencing 和完整 key 请求身份。满额拒绝新摄取并保留历史数据，不自动关闭、停止、释放锁或推导 SAFE；提交未知不猜测+0/+1。

当前 auth/tenant/历史归属先于缓存与 receipt 读取。只有已保存同 key 同内容响应可在原 lease 过期、关闭、新 holder、取消/stop或成员异常后只读恢复；new-key 同 batch 复用仍须当前普通门禁，并在提交点重核。effective_stop 后拒绝全部 new-key records 是本轮明确的新技术边界；ADR-0023 events 在途终态、历史确认和 stop-only/维护不授 records 例外。

业务行/观测、receipt、预算成员/代次、原响应和 audit/outbox 的原子性是目标要求；预算不改变生命周期 version、事件水位或步骤。records 与 complete 必须保护同一 attempt 成员集；数量相等和 final_event_sequence相等都不等于全集相等。成功不得截断、分页或拆分证据，失败/取消/未知合法子集不撤销实际全集；真实零输入不造空 receipt。

独审补查了两处静态说明/覆盖缺口，均已关闭：草稿新 key batch_replay 分支在提交点检查前返回，测试角色在首次实际执行前补入 lease/cancel 提交失效负例和 guard；各 standalone case 中 r-new 表示独立新提案，计划与报告已明确 registry 仅定义 snapshot/schedule 持久成员，不能跨 case 合并成一份会改变 entity/计数的历史 receipt。新增预算不改变旧 ADR、wire、Schema、示例、src 或完整 trace；保护输入复验匹配。

## 实际独立执行

审计脚本不导入测试 oracle/infer/derive 或业务实现，独立重建 registry 的 tenant/attempt/batch 身份与计数等式、边界快照、全部案例裁决、资源增量、receipt 子集/全集、最后槽位两种顺序、同 batch 双 key、回滚、取消和 records/complete 顺序。1004项registry为1001份显式边界成员加3份新/其他/跨域对照，不误报为1001项总名册。新提案必须不覆盖其输入 snapshot 中的 receipt/batch 身份。

首次 audit01 在早期78案例和6组串行目标上完成5589项断言、0失败。补齐最终85案例、8组串行目标和case作用域后，最终 audit03 完成5777项不变量断言、0失败；独立目标 target02 为19/19，退出码均0。audit03 UTC 2026-12-09T05:04:45.850252+00:00 至05:04:45.893704+00:00；target02 UTC 2026-12-09T05:04:45.850250+00:00 至05:04:45.919569+00:00。最终两轮56项输入前后相同，50项保护身份和13项非pycache源码精确集合匹配；历史audit02/target01保留。

测试角色执行目标19/19和完整规格674/674；首完整规格674项中的2项静态失败是测试报告尚不存在造成相对链接和M0包装检查失败，原输出保留，不称业务 Red。full-spec02使用当时计划 b0df91…，其后仅计划增加case作用域说明并以最终plan再执行目标；完整最终主文档整合回归由主代理另记。744/744单元是历史证据，本轮未重跑。

审查准备运行包装脚本时曾因换行字符串转义出现 SyntaxError，审计未启动；修正为 chr(10) 后才生成audit01，不将准备错误计为规格失败或业务 Red。最终独审没有业务运行、数据库并发、HTTP或浏览器验收证据。

最终四核心 SHA-256：

- ADR26：d6903eda4eddafb07b82c4d7a9ff57eb6d8316fb97ddcc42da72a1504bd79f42。
- fixture：6e1390df403b902db1ecc1d28d7a0d49774d65b29b3ffab01121a96d897acb1c。
- 静态测试：0277e629240f43bc16dc37fd15aa50e7896fc969e938e0f7976a7928e732a0aa。
- 计划：61edecd3c58074005e6e57f8b3c2c3515dfe9182896678864b5fef116c50792e。

原始证据使用代码路径引用，不扩大 Docker 构建上下文：`docs/test-reports/evidence/s3-attempt-receipt-budget-review-independent-audit.py`；`docs/test-reports/evidence/s3-attempt-receipt-budget-review-run.py`；输出/元数据前缀 `docs/test-reports/evidence/s3-attempt-receipt-budget-review-audit01/02/03` 与 `docs/test-reports/evidence/s3-attempt-receipt-budget-review-target01/02`（raw .txt及-metadata.txt）。逐份重算4份测试和5份审查raw摘要均匹配metadata，输入前后一致，最终审查四核心与当前身份相同，见 `docs/test-reports/evidence/s3-attempt-receipt-budget-review-evidence-verification-2026-12-09.txt`。

## 剩余门禁

完整规范化与key保留、可信receipt-step绑定、真实授权提交/撤销代次、预算权威存储/CAS/索引/锁序、MySQL唯一约束/死锁/回滚/崩溃/提交未知/outbox演练、精确HTTP错误/授权查询/保留、完整complete/检查点仍须独立 Ready、实际缺失行为 Red、实现和 Green/Review。Agent/浏览器、商家UAT、Docker新构建及生产验收均未执行；合成串行历史不证明真实并发或外部恰好一次。
