# ADR-0030：成功完成的权威证据快照

状态：拟定；日期：2026-12-10。S3.13 是 M0 内部逻辑合同，待独立规格核对，不表示业务批准、完整 verify/complete Ready 或服务实现。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-EXEC-001/002/003/004/005、REQ-WF-001/002、REQ-TEN-001、REQ-AGT-001。完整42条 AC/trace 保持 planned/not_run。

## 1. 缺口与范围

[ADR-0029](0029-persist-member-coverage.md) 的纯层 eligible 只证明给定快照内逐 persist occurrence 关系，不能证明来源真实、当前信任、verify 已执行或流程成功。[ADR-0010](0010-execution-evidence-contract.md)、[ADR-0026](0026-attempt-receipt-budget.md)、[ADR-0027](0027-receipt-persist-provenance.md) 已要求成功 complete 精确引用权威 receipt 全集，尚需明确完整步骤、局部 verify 见证与提交时快照如何一起核验。仅 step.succeeded、最后一步为 verify、数量相等或 Agent 自报通过均不足。

本项冻结成功候选的逻辑证据对象、依赖、核验顺序及串行提交目标，不新增函数 API、HTTP 字段/端点/业务错误码、Schema、workflow 动作、表迁移、依赖或基础设施，不修改历史 ADR、wire 或完整追踪矩阵。不定义 complete(cancelled) 的完整合同，不扩大 ADR-0020 的 failed/uncertain 历史同结局确认，不实现验证器、持久化或外部副作用保证。

以下“权威”“已核验”“见证”描述服务必须独立建立的事实，不允许 Agent 提供任意 facts 字典、trusted 布尔或签名后直接获得成功资格。真实执行验证根、输入/分页完整性验证、见证签发与防伪、当前撤销时效、物理锁/CAS、请求规范化/错误/查询/保留仍须后续独立 Ready。缺少这些前提不得把符号模型落为成功服务。

## 2. 完成快照与局部见证

一次新成功裁决必须在同一受保护提交决策中取得相互绑定的逻辑读集 C；可采用锁内读取或经验证的修订/CAS，不能拼接不同时点已过期缓存。这里不冻结存储编码、摘要算法或具体字段 DTO。

| 读集 | 权威身份与不变量 |
| --- | --- |
| 归属及发布 D | 当前认证主体、tenant/account/job/attempt/fencing 与固定发布版本/不可变定义完全绑定；D 含全部步骤唯一 step_id、ordinal、type、config 和规范引用，不取客户端步骤列表或后续草稿 |
| 步骤及账本 S/W | D 中全部步骤当前状态/版本及已提交成功事件关联、同 attempt 连续账本水位 W；不是客户端 step 输出。无漏步、额外步骤，事件归属、顺序、发布绑定可核验 |
| 摄取 R | 同 tenant/attempt 全部已提交唯一 receipt，含未收到响应或未被客户端引用者；原 Origin、实际摄取 occurrence、计数及权威成员修订可核验。按固定 persist 分区为 R_p，全部成员有唯一归属 |
| 输入 I | 每个被引用运行输出槽的完整不可变实际值/成员身份及修订；标准 rows 沿 ADR-0028 的登记、registration_revision、当前 trust_epoch 与 Origin 绑定。原始 rows 也须独立可核验实际输出身份，不因未 persist 免除来源/完整性核验 |
| 验证 V | 每个 D 中 verify 的不可变验证见证及其唯一已提交 step.succeeded 权威关联；见证记录具体 check/config、局部依赖及验证结论，不能只存 passed=true |
| 当前完成门禁 A | 当前认证/归属、租约/fencing、job/attempt 状态和版本、账号绑定/锁及 incident/stop 屏障、必要取消命令/观察、安全停止及无活动操作证据；最终提交点仍成立 |

见证逻辑身份包括同一 tenant/account/job/attempt/fencing、固定 D、verify step_id/ordinal/check/精确配置、执行来源、不可变局部依赖读集及验证结论。符号或摘要相同不证明真实；服务须依据可信执行验证根独立核验实际输入、检查执行及完整依赖，或由受权服务在该读集独立核验并生成见证。制品 ID、截图、事件 data、Agent 自报 count/hash 不能替代见证。

**因果关系：**验证运行产生见证时，自身 step.succeeded 和后继步骤尚可不存在。见证只绑定当时已有局部依赖，随后权威事件接收把合格见证与该 verify 唯一成功事件关联。complete 再核对该关联、当前相关依赖及最终 S/W，不要求早期见证预知自己的成功事件、最终水位或所有后继步骤版本。

只有相关依赖变化才使见证不适用于当前成功裁决。无关后继事件、全局 W 增加、另一 persist 的合法 R_q 增加，不单独使早期 required_fields 或针对 p 的 count 见证失效。相关 source 身份/修订/内容/信任、配置或 R_p/成员计数变化时，不能套用旧见证：拒绝该成功候选并进入授权核对。本项不授权为已终态 verify 附加新见证、改写旧成功事件或重新运行步骤；补证/受权重验与见证替代协议另行 Ready。正常终态步骤及 ADR-0028 组关闭门禁已阻止其新 batch，针对已完成 p 的成员改变反例是损坏/不一致快照或提交校验防御，不能声称当前合法 records 路径可对终态 p 追加。其他 p 合法新增仅在发布执行拓扑及其自身准入允许时发生。

## 3. 三类 verify 的精确依赖

check 仍仅为 [ADR-0007](0007-local-workflow-validation.md) 的三类；所有声明 verify 都须核验，不能只核验最后一步或一个有利子集。DSL 静态合法只证明定义结构，不证明运行检查通过。

| check | 实际条件与局部依赖 |
| --- | --- |
| non_empty | 固定 source 精确指向本 attempt/D 前序 raw 或标准 rows 实际输出；完整实际行数大于0。绑定输出槽、输入身份/修订、成员及内容，不以字符串、摘要、自报数量或另一 source 代替 rows |
| required_fields | source 是固定前序标准 rows；逐个实际 occurrence 按 D 精确 required_fields 核验，覆盖 ADR-0007 对应实体必填集合并核验声明额外字段。不是只查键集合、第一行或 receipt 数量；缺失/非法规范必填值不能用空串/0补齐，值合法性沿实体逐字段规范，允许该规范合法的 None 等值，不统一要求所有字段非 null/非空，不新增另一套金额/时间/状态规则。绑定 source 输出槽、登记/修订、完整成员及标准内容、实体和精确字段集合，不依赖未来 R 或最终全局水位 |
| persist_count_equals_source | source 是固定前序标准 rows；persisted 精确引用固定 persist p.accepted_count，p.source 相同。绑定 p 的 Origin、完整 R_p、每份 receipt 原计数/摄取 occurrence 及该源实际成员；source_count 等于该步权威 accepted_count，并满足 ADR-0029 精确 occurrence 覆盖和输出核对。不仅比较两个自报数字、全 attempt 计数或其他同源 persist 输出 |

登记证明的受控来源结构不自动证明真实商家页面、分页终止或业务正确。任何相关 paginate 的完整结束证据、无 truncated/加载/会话故障及适配器结果条件，必须由相应真实验证根核验；触及 max_pages/max_records 但仍有后页不得成功。本项明确成功依赖，尚未定义这些真实验证器，合成符号不能作为平台验收。

真实零输入须为已独立核验的完整同源空输入。required_fields 对零个 occurrence 无逐行缺失反例，但仍须完整字段配置、可信输入及适用实体规范；count 核验 source_count=0、R_p=[]、输出 receipt_ids=[]/accepted_count=0，禁止空 receipt。声明 non_empty 的空输入必不通过，不能忽略该 verify。非零输入无 receipt、缺失登记或查询未见 receipt 均不证明真实零。无 persist 的 D 要求 R=[]，仍核验全部步骤及其声明最终 verify，不虚构零输入 persist。

## 4. 新成功候选的核验门禁

下表为内部逻辑拒绝优先级，不定义 HTTP 错误映射。每层通过后进入下一层；任一事实未能独立证明均不授予成功，不返回部分成功计划。该顺序不免除所有状态变更路径提交前的共同安全核验。

| 顺序 | 成功必须同时满足的事实 |
| --- | --- |
| G1 归属/发布 | 当前认证、tenant/资源归属成立；请求绑定原 attempt/fencing/D，固定发布定义可核验，不从 Agent 自选租户/步骤/定义 |
| G2 当前完成资格 | 普通结果变更资格有效：数据库 now 严格小于 lease_expires_at，当前 token/held 账号绑定，attempt running；job running，或满足下述可信取消例外的 cancel_requested。持久 attempt.stop_required、未知 incident/隔离、其他关闭结局均禁止成功；job.cancel_requested 产生的 effective_stop 本身仅在完整取消例外成立时可不阻止成功，不清除该命令或另造执行许可。可信无活动操作、已停止及结果结清证据齐备，步骤终态本身不证明浏览器已停止 |
| G3 步骤/水位 | S 精确覆盖 D 全部步骤且全部 succeeded，包括最终 verify；无 pending/running/waiting_human/failed/cancelled/uncertain、缺失/额外或错绑步骤。请求 final_event_sequence 精确等于 W，不能用旧水位、未来水位或只有数量相等的账本 |
| G4 摄取/输入 | 请求 receipt_ids 精确等于 R，不按顺序比较，但未知/跨归属/遗漏/额外均拒绝。R≤1000，各 R_p 互斥并完整分割 R；每个 persist 的 Origin/登记/原计数及实际输入当前信任可核验，逐步 occurrence/输出按 ADR-0029 全部通过。来源缺失、输入信任撤销、修订不一致均拒绝新成功 |
| G5 verify/结果 | D 中每个 verify 有合格不可变见证及成功事件关联；check/config/source/persisted 和当前相关读集精确一致，实际条件通过；全部相关声明结果、完整输入及分页结束条件可核验。末步 succeeded、coverage.eligible、精确全 R 都不能代替本门禁 |
| G6 提交 | 在共享门禁内重验 A、S/W、R/R_p、I 当前修订/信任及 V 相关依赖。竞争使依据不成立则拒绝或重读后完整裁决；无关版本变化可以重读并在所有门禁仍成立时通过，不能沿用过期授权。规范化请求身份、防重及所有必写记录原子提交 |

取消例外保留 ADR-0012 D2/D8 与 ADR-0017：取消先登记不单凭到达顺序拒绝成功，也不自动授权成功。须核对当前命令、原主体/attempt/fencing 的服务端不可变观察回执；全部成功事件在 observed_event_sequence 内，并有独立可信材料证明执行端观察取消前已完成，同时满足其他 G1–G6。水位、客户端 occurred_at 不能单独证明外部动作时间。回执缺失/错绑、所需成功事件在观察之后或可信材料不足，均不授予成功；不得自动改为 cancelled 或凭空推导安全失败。可能副作用而无法结清时走独立安全路径。

句柄组授权撤销/关闭阻止新摄取，**本身不撤销输入信任或否定已提交历史 receipt/已核验结果**；当前输入 trust 撤销拒绝依赖它的新成功。组撤销不绕过 G2、不替代信任核验。历史 succeeded 不由后来撤销自动改写；可信新风险按 ADR-0021 独立 incident/授权调和。

## 5. 提交、竞争与历史恢复

合法成功提交将 attempt/job 从相应活动源态收敛为 succeeded、封闭该 attempt 普通写入/账本并安全释放原 held 账号锁，同事务保存首次确认元数据、不可变完成请求身份/响应、完成证据快照关联、audit/outbox。实际改变的 job/attempt/account_lock 聚合 version 各恰+1；步骤状态/version、W、receipt/业务数据/预算及输入信任不变。complete 不新增 attempt.succeeded 事件、不重算 receipt、不回滚早先独立摄取、不解 quarantined 锁。必写失败则本完成事务整体回滚，先前独立提交事实保留。

共享逻辑门禁逐字沿 ADR-0028 §6：所有登记、签发/别名、关闭/撤销、records及依赖来源的complete共用稳定账号门禁；先预约本操作key，再按实际所需 account_lock → job → attempt → cancel_command → event_watermark → 发布顺序step → 稳定UUID顺序receipt → 来源元数据。来源元数据后缀内按登记槽/registration、CanonicalOrigin、GrantGroup、handle的稳定身份顺序；不得先持handle/registration锁再反向等待attempt或账号。缺少account_lock行不能跳过稳定账号门禁，缺行身份与创建竞争也在该门禁内。准确物理行/索引、成员修订/CAS、MySQL 隔离须服务 Ready 时统一冻结实测，不能将逻辑顺序称可执行锁实现。

| 串行先后 | 后者必须看到的结果 |
| --- | --- |
| 合法新 receipt 先提交，成功候选随后 | 完成重读扩大 R/R_p，旧请求全集不再精确则拒绝；即使 W 未变或数量偶合也不能放行。合法新增必须满足其步骤当前准入，不给已终态 p 开新 batch 例外；若权威 R_p 与其 count 见证矛盾则拒绝核对 |
| 成功关闭先提交，新 key records/普通新事件随后 | 重核关闭门禁拒绝新写，不增加 R/预算/步骤/W；已提交原 key 只读恢复不属于新写 |
| 输入 trust 撤销先提交，成功候选随后 | 当前 epoch/revoked 门禁拒绝新成功，旧见证及历史 trusted 响应不能恢复信任 |
| 成功先提交，随后输入 trust 撤销 | 保留历史 succeeded 和原响应；新风险独立 incident/调和，不追改旧完成，不声称后来风险已解决 |
| 仅组授权撤销先提交，成功候选随后 | 单独撤销不使历史输入/verify失败；其他 G1–G6 仍全核验，不授新 records |
| 取消/观察/步骤事件/扫描/可信 incident 先提交 | 完成重核状态、命令/回执/成功事件顺序、水位及屏障；适用完整取消例外才可能成功，已关闭/隔离不得覆盖 |
| 两个成功 complete 竞争或完成响应丢失 | 至多一次终结/释放/version增量，不重执行动作。已提交同 key 同完整请求按当前认证/归属及保留门禁只读原响应，同 key 异完整请求保留既有幂等冲突 |

本项不新增 succeeded 终结后“新 key”读取资格。ADR-0020 的新 key 有限确认仅适用原 failed/uncertain，不能套用绕过成功关闭后的活动租约门禁；succeeded 新 key 的精确恢复/错误映射与保留须后续冻结，此前不放行。吊销凭据/无权主体不能读缓存；历史响应不报告当前账号已可领取。

提交未知保留原 key/完整请求/全部证据身份，停止新动作，在当前授权下恢复原确定响应或核对权威完成状态。一次 not_found、超时或未收到响应不证明未提交；不换 key、不重跑浏览器或重新摄取。恢复用后续冻结策略的有限次数/总时限；未配置有效预算不启动自动恢复循环，耗尽交受权主体核对。本项不发明生产次数/时限/保留期限。

## 6. 独立规格核对与未完成验收

固定合成模型须覆盖正常多步/多 persist/同源两步、全 unchanged、无 persist 最终 verify、真实零/伪零/non_empty零拒绝、步骤/水位缺失错绑、精确 R 与等量异成员/receipt响应丢失、逐步 occurrence、全部verify/source/config/persisted绑定、局部依赖变化与无关后继不失效、group与trust撤销区别、取消观察先后/可信材料缺失、当前门禁到期/版本改变、竞争两顺序、整体回滚/提交未知及原 key历史只读。合成权威身份/见证关系只用于独立逻辑核对，不是客户端运行事实。

本轮仅 M0 内部规格；静态检查与独立审查结果另记，不称业务 Red/Green。真实验证根/输入与分页验证器、见证签发/防伪/撤销/补证、wire传递/精确规范化/错误/查询/保留、成功新 key 恢复、取消可信材料、checkpoint、存储约束/锁/CAS/MySQL并发/崩溃/outbox、完整 complete(cancelled)、Agent/浏览器、商家 UAT、Docker 新构建及生产验收继续 planned/not_run。对应 Ready 及实际缺失行为 Red 前不创建业务实现；本项不升级完整42条 AC/trace。
