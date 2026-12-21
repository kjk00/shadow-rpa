# ADR-0027：receipt 与 persist 步骤的可信来源

状态：拟定；日期：2026-12-09。S3.10 仅为 M0 内部规格切片，待独立规格核对，不表示业务批准、服务 Ready 或业务实现。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-EXEC-001/002/003、REQ-WF-001/002、REQ-TEN-001、REQ-AGT-001。完整42条 AC/trace 保持 `planned/not_run`。

## 1. 缺口与范围

[ADR-0010](0010-execution-evidence-contract.md) 要求成功 complete 精确引用 attempt 的已确认 receipt 全集，并核验逐步 persist/verify；[ADR-0026](0026-attempt-receipt-budget.md) 已规定 attempt 共享1000份预算，但明确保留可信 receipt-step 绑定。只有 attempt 全集及总计数，仍无法证明每份 receipt 来自哪个 persist，或某步的 verify 是否用了另一 persist 的回执。

本项冻结内部来源不变量、批次复用、逐步集合/计数和恢复限制，不修改 OpenAPI、workflow Schema、示例、历史 ADR、src 或完整追踪表，不新增字段、端点、业务错误码、函数 API、表或依赖。当前 RecordsRequest 禁止额外字段且没有 step_id，Receipt 也没有来源字段；现有 wire 不因此获得无歧义来源能力。请求如何关联已签发执行上下文，须另行 Ready；不能偷偷传新字段，或以“当前唯一 running 步骤”代替该协议。

本项不实现完整 records 普通准入矩阵、来源签发、运行输入登记、完整 verify、检查点或数据库。records 与随后的 step 事件仍是独立提交单元，不提供跨步骤自动续跑。

## 2. 可信来源 Origin

Origin 是以下事实的逻辑组合，不是客户端 DTO 或已确定的存储编码：

| 来源事实 | 必须核验的关系 |
| --- | --- |
| tenant、account、job、attempt | 当前认证可见性及原历史归属一致，不能从 records 内同名字段选租户或跨 attempt 借用 |
| 固定发布版本及不可变定义身份 | 与该 job/attempt 固定的已发布流程一致；可变草稿、后续版本及同名流程不可替代 |
| persist step_id 及发布顺序 ordinal | 该定义中确有此唯一步骤且 type=persist；不能只核验字符串格式或当前 UI/Agent 指针 |
| entity | 与该 persist 固定配置、标准化实体及本批实际记录类型一致 |
| 发布配置中的规范 source 引用 | 精确指向该 persist 声明的前序标准 rows；同一 source 被两步引用不使两步合并 |
| 该 attempt 的同源运行输入身份 | 与该 source 的实际标准 rows 及可信执行上下文绑定；不能借另一 attempt 的同名输出、原始 rows 或任意重新计算输入 |

服务必须核验这些事实间的绑定与适用权限；客户端 step_id、entity、摘要、accepted_count、布尔“已验证”、本地 SQLite 或页面时间均不能自行构成 Origin。服务读取到一个 running 步骤也不足以证明本次请求属于它。具体上下文的签发、传递、持久身份、可信输入摘要/成员与规范化、撤销及脱敏保留仍是后续 Ready 门禁。没有可核验且无歧义的 Origin，不能首次接受该批并事后补猜来源。

Origin 在首次成功摄取时不可变绑定到该唯一 receipt 和 batch 身份，保留原历史 attempt/fencing 关联；当前持有者改变、步骤推进或流程升级不重绑旧来源。相同 step_id 出现在不同发布版本、attempt 或 ordinal 均不能视为同一来源。不得复制 receipt 或改写其 entity/source，使其同时归属多个 persist。来源引用只保存政策允许的脱敏身份/摘要，不保存凭据、Cookie、完整业务输入或原始页面作为来源标记。

## 3. 请求键、批次与来源复用

沿 ADR-0026 保留请求键与批次两层身份；content_sha256 只标识 records 内容，不能单独证明 Origin 或完整请求相同。来源必须纳入未来已签发上下文与请求身份的无歧义绑定，具体规范化编码在后续 Ready 冻结，不能因 wire 尚无字段就把来源差异当作无条件重放。

新 batch 的首次摄取还必须有当前该 persist 的执行资格及其当前输入事实，不能凭另一时点的旧上下文提交新的数据；适用状态和资格签发仍待完整普通准入 Ready。旧 batch 复用只恢复原摄取事实，不产生新的 persist 进度，所以不能额外要求原 persist 仍 running，亦不能按当前步骤指针替换原 Origin。

| 情境 | 本项要求 |
| --- | --- |
| 原 key 已提交同完整请求确定响应 | 当前认证、tenant 可见性及历史归属成立后只读返回原响应，不按当前 step 重算来源、计数或普通准入；当前步骤已推进也不重绑 |
| 原 key 异完整请求 | 保持既有幂等冲突，不覆盖原来源、请求摘要或确定响应 |
| 新 key、同 batch/entity/实际核验内容、同 Origin | 仍通过 ADR-0026 当前普通准入后复用原 receipt/原计数；原 persist 不必仍 running，不能因当前步骤已推进就把旧来源改成当前步骤 |
| 新 key、同 batch 但 Origin 不同 | 冲突；即使 entity、source、内容及计数相同，也不能归到另一 persist 或消费第二次预算 |
| 新 key、同 batch、来源缺失/无法核验 | 不猜测同源，不新增、复用成另一来源或改变旧 receipt；保留事实并授权核对 |
| 新 key、新 batch、可信同一 persist Origin | 在全部普通门禁与预算成立时可产生下一份 receipt；一个 persist 可有多批，每个新 batch 仍消费1份共享额度 |

新 key 的来源核对不授予旧 lease、stop、取消、关闭或隔离例外；当前普通准入沿 ADR-0026，本项不扩大或缩小尚未冻结的完整状态矩阵。历史同 key 恢复不要求当前步骤与原步骤相同，但不能用当前上下文拼出“同请求”或读取无权见到的原响应。receipt_id、batch_id、来源引用和旧成功响应都不是新的执行授权。

## 4. 每步集合、计数与成功核验

令 R 为 ADR-0026 的同 tenant/attempt 全部已提交唯一 receipt。对每个固定发布 persist 步骤 p，R_p 只能包含可信 Origin 归属 p 的成员；各 R_p 两两不相交，完整可核验来源时其并集恰为 R。不能把一份 receipt 计入两个步骤，也不能忽略来源未知成员后声称分区完整。order/product、多 persist 及所有 key 仍共享 |R|≤1000。

该步权威 accepted_count 为 R_p 中每份唯一 receipt 原 accepted_count 之和；每份仍满足 accepted=inserted+updated+unchanged。同 batch 重放不再次计数，全部 unchanged 的新 batch 仍计其 accepted；不同 batch 不按相同内容全局折叠。Agent 输出只可供核对，不能覆盖原 receipt 计数。

persist 的计数 verify 必须使用本步骤 R_p 与其固定 source 的可信实际标准 rows 数量，不得使用全 attempt 总数、另一 persist 输出、客户端自报 source_count、原始提取 count 或新版本 source。数量相等只是必要条件；重复/遗漏不同输入可能等量，不能据此单独证明内容覆盖、完整分页、来源真实性或 verify 已通过。实际输入成员/分批覆盖与全部 verify 证据仍须后续 Ready。

成功 complete 必须同时满足精确全 R、来源分区可核验、每个必需 persist 的实际同源计数与结果核对，以及既有步骤终态、最终 verify、水位、取消和普通完成权限等全部门禁。全 R 正确不能代替逐步核验；逐步计数正确不能代替全 R。来源成员与核对修订须一致，不能从不同时点拼一份看似完整的成功证据。

真实零输入的 persist 要有该 Origin 的可信同源零行及适用 verify 证据，R_p 必须为空、输出 accepted_count=0，不调用 records、不制造空 receipt。缺少输入、异常空页、会话失效或“未见 receipt”都不证明零；有非空 R_p 而声称零同样不通过。没有 persist 的流程虽可 R 为空，仍需其最终 verify，不能虚构一个零输入 persist。

failed/cancelled/uncertain 仍可按既有规则引用本 attempt 已确认 receipt 子集；来源缺失不撤销已确认摄取，也不能一刀切阻断 ADR-0020 原 failed/uncertain 同结局安全元数据确认。该路径仍核验当前认证、tenant/attempt 原归属及全部原有限资格，来源缺失必须保留并展示为待核对，不证明步骤已结清、结果安全或能够成功完成。未知或跨 tenant/attempt receipt 仍拒绝。

## 5. 提交、竞争与恢复

首次新 batch 的业务行/观测、唯一 receipt、不可变 Origin、权威 R/预算成员、该 key 确定响应及摄取 audit/outbox 必须同一个 MySQL 事务提交或回滚。不能先提交无来源 receipt 再异步补来源，也不能先占来源后在失败时留下半份业务证据。来源本身不推进生命周期 version、事件账本/水位或 step 状态/version，不设置 stop、不释放或解除账号隔离；records 不等于 step.succeeded。

锁序继续沿 ADR-0026/0017 的统一稳定资源顺序；来源核对与 attempt 成员门禁在同一受保护提交决策内重验，账号、job/attempt、步骤、receipt 不反向加锁。具体来源索引、锁行位置、唯一约束、成员修订/CAS、当前授权时效、输入稳定性及真实 MySQL 竞争须在实现 Ready 冻结。

| 竞争或故障 | 必须保留的事实与边界 |
| --- | --- |
| 同 batch、同 Origin 并发 | 至多一份新 receipt、一次业务投影及一次预算消费，其余合法复用原快照 |
| 同 batch、不同 Origin 并发 | 至多一个来源成功绑定，另一个冲突；不能产生两个来源、覆盖赢家或额外计数 |
| 新 receipt 与步骤/来源上下文推进、stop 或 complete 竞争 | 提交点按适用普通门禁及可信请求来源重验；不把早期指针冻结为权限。新 receipt 先提交则成功核验须看到扩大的 R 与 R_p；成功关闭先提交则后续新 key records 拒绝 |
| 业务或来源必需写失败、已确认回滚 | 新 receipt、来源、成员、响应与业务一起零提交，保留先前全部成员和数据 |
| 提交未知或响应丢失 | 保留原 key、batch、entity、内容及原来源上下文身份，在当前授权下核对原确定响应/权威批次；不换来源或换 key 猜测重做 |
| 原 key 响应已保存而当前步骤/持有者已改变 | 只读恢复原快照；来源与原计数不重算，不授权浏览器动作或跨步骤续跑 |

一次查询 not_found、输出计数相同或后续步骤成功不证明摄取未提交。恢复查询/保留、授权维护和有界退避/升级的具体协议仍待 Ready，不发明生产次数或总时限。

## 6. 既有不完整来源与迁移

若权威 R 含缺失、矛盾或无法核验的 Origin，保留原业务数据、receipt、预算和历史响应并进入授权核对；不按 entity、当前 running 步骤、同名 source、计数或时间邻近性补猜来源，不删成员凑分区，不重置预算、不转移到新 attempt。缺口未解决前，不接受该 attempt 的新摄取或依赖该来源完整性的 succeeded；已提交原 key 的合法只读响应及前述安全元数据确认仍按其独立权限处理。

实际兼容/迁移需冻结可接受的历史权威证据、授权主体、不可变补证记录、审计、回滚及无法补证时的处置，并独立验证；本项不声称现有部署已有数据，也不提供自动修复。任何后续来源补证均不能追改原不可变响应、摄取计数或历史 outcome。

来源证据在提交后被撤销信任时，同样保留历史摄取与待核对事实，不凭该 receipt 授予新的执行或成功资格；具体撤销与补证处置须独立 Ready。原 key 的历史确定响应仍只依当前认证/资源归属限权恢复，不因后来的证据信任变化而重算或改写。

## 7. 计划验证与剩余门禁

固定合成案例应覆盖可信/缺失/矛盾 Origin、发布版本与同名步骤、非 persist、entity/source/运行输入错绑、多批同一步与多步同源、重复 key/batch 与跨步冲突、原 key 历史只读/new key 普通准入、R_p 互斥/并集及计数、全 unchanged、真实零/伪零、数量相同而覆盖未证、成功全集与失败子集、同源/异源竞争、整体回滚/提交未知、成员竞争与旧来源迁移边界。案例中的可信事实是服务已核验的符号，不是新增 wire 或信任客户端的实现。

本 ADR 只提出 M0 目标，静态案例不证明鉴权、来源签发、HTTP、真实并发/原子性或业务 Red/Green。来源的实际无歧义传递、固定发布/执行上下文与标准输入权威身份、完整请求规范化、精确准入/错误/查询、完整 verify/覆盖、checkpoint、存储索引/锁/CAS、MySQL 崩溃/提交未知/outbox、兼容迁移、Agent/浏览器/商家 UAT、Docker 新构建及生产验收均仍待相应 Ready、实际缺失行为 Red、实现及独立 Green/Review；完整 AC/trace 继续 `planned/not_run`。
