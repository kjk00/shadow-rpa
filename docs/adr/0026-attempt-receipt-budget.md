# ADR-0026：attempt 级 receipt 预算与摄取恢复

状态：拟定；日期：2026-12-09。S3.9 是 M0 内部规格切片，待独立规格核对，不表示业务批准、服务 Ready 或实现。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-EXEC-002/001/003/004、REQ-TEN-001、REQ-AGT-001、REQ-WF-001。完整42条 AC/trace 保持 planned/not_run。

## 1. 问题与范围

[ADR-0010](0010-execution-evidence-contract.md) 已要求 complete.receipt_ids 最多1000项且唯一，成功时精确覆盖本 attempt 全部已确认 persist receipt。records 每批1..500条、编码后最多2 MiB，但此前未限制同 attempt 能提交多少个不同批次；若先接受第1001份 receipt，再要求一次成功 complete 精确列出全集，就出现无法表示的完成证据。

本 ADR 将新摄取的总 receipt 数限制在既有完成请求可表示范围内，冻结准入、去重、事务与恢复的内部目标，不修改 OpenAPI、workflow Schema、示例、历史 ADR、src 或完整追踪表，不新增字段、端点、错误码、函数 API、表迁移、依赖或基础设施。1000是当前未发布 v1 合同的证据表示上限，不是已测吞吐、业务记录容量、生产配额或用户规模承诺；具体生产目标仍按 DEC-002/007d 决策。

本项不实现摄取服务、完整 complete、receipt/step 可信绑定、RFC8785规范化器或数据库，也不提供跨步骤自动续跑。records 与随后步骤事件仍是两个独立提交单元，receipt 预算不使它们天然原子。

## 2. 权威成员集、共享范围与预算

令 R 为服务权威存储中绑定同一 tenant/attempt 的**全部已成功提交的唯一 ingestion receipt**成员集，U=|R|，B=1000。Agent 未收到响应、没有在 complete 中引用或本地缓存丢失，不会使已提交 receipt 退出 R。R 不是客户端 receipt_ids 列表、batch计数、自报 accepted_count、step输出、Redis或SQLite缓存。

| 情境 | 对本 attempt 预算的影响 |
| --- | --- |
| 新 batch 首次摄取成功并提交唯一 receipt | U 恰+1，不按records条数、inserted或updated数量计数 |
| 新 batch 的所有记录均计 unchanged | 仍创建其合法 receipt，U 恰+1；它是新的已接收批次证据 |
| 相同 records 内容使用另一个 batch_id | 属于新批次，仍需全部准入与剩余额度，成功后 U 恰+1；不能按内容全局合并 receipt |
| 同 batch 的合法复用或原 key 的已保存响应重放 | U不变，不另造 receipt、不重算原计数或再次写业务观测 |
| 结构/内容/归属/版本冲突、预算不足或事务已确认回滚 | 本次 U 不变、无新 receipt 或局部业务行 |
| 提交结果未知 | 不能认定 U已增加或未增加；先从权威原 key/batch身份核对 |
| 真正零行 persist 或没有 persist | 零行不调用最少一条records的API、不生成空 receipt，U不变；二者的verify证据仍不同 |

order、product、所有 persist 步骤及所有 Idempotency-Key 共享同一个 attempt 的 R，不能按 entity、step、请求键或设备缓存各领1000份。不同 attempt 独立计数，但后继 attempt 必须经过原 claim/安全重试权限，不能为绕预算擅自创建或复活 attempt。工作流 execution.max_records、分页上限、单批条数/字节预算与本预算分别生效，不相乘、不互相取代。

预算只在新唯一 receipt 与摄取成功同一提交时消费，不提前按未提交请求永久占位，不因请求超时预扣，不由重传再次扣。可在实现中使用成员集计数、受保护计数或成员版本，但必须证明计数等于权威唯一 receipt 集；需要的内部成员修订代次与新 receipt 同事务推进，不是 attempt 生命周期 version、事件 sequence、水位或 fencing token。本 ADR 不新增公开 budget/count 字段。

若发现 U>1000、成员/计数不一致、原 receipt 重复绑定或预算权威不可核验，禁止新摄取并保留已提交数据与证据，进入授权核对；不能自动删 receipt、归零计数、扩大上限或猜测修复。已保存响应的合法只读恢复不因此被改写成新的摄取失败。实际异常恢复与迁移须后续 Ready，不假设清理能“退还”已消费额度。业务保留/删除策略仍由 DEC-007b 决定；任何归档方案均须保留仍需完成/核对的权威成员与去重事实，不能以清理规避预算。

## 3. 两层身份与受理偏序

普通请求身份沿用 tenant+当前认证主体+records操作scope+Idempotency-Key，并绑定该 key 的完整规范化请求摘要。它与批次身份 (tenant, attempt, batch_id) 是两层不同约束；content_sha256仍只标识原records数组的既定规范化内容，不能当作包含entity、fencing或路径绑定的完整请求摘要。

批次身份一经成功提交，至少将entity、已核验的records规范化内容/摘要、原attempt归属与原不可变 receipt 绑定。相同batch_id但entity不同，即使records摘要碰巧相同也属冲突；原内容、归属或摘要不同亦不能复用。不得把原receipt移到另一tenant/attempt、重绑定新token或用客户端自报摘要证明内容相同。服务仍须核对实际内容与摘要；规范化算法及完整请求身份的精确编码在相应实现 Ready 冻结。

| 请求情境 | 当前权限与结果 |
| --- | --- |
| 原 key 已提交同内容确定响应 | 先核验当前有效Agent凭据、tenant可见性、原Agent及历史attempt归属；只读返回原响应。原执行lease过期、attempt其后关闭、账号已有新holder或预算已满，不重跑普通准入或摄取 |
| 原 key 已提交异内容 | 仍先当前认证/可见性，再保持原幂等冲突；不覆盖原摘要/响应，不从冲突生成新批次 |
| 新 key，已提交同batch/同entity/同核验内容 | 必须通过当前普通records准入，包括有效执行lease、原held/fencing与本节停止/风险门禁；通过后复用原receipt及原计数，即使U=1000也不消费新额度 |
| 新 key，同batch但entity、内容或绑定冲突 | 不覆盖旧receipt或重新计数；保持冲突，普通摄取零写入 |
| 新 key，新batch，当前普通准入与全部内容校验有效，且U<1000 | 原子摄取，创建一份receipt并使U恰+1 |
| 新 key，新batch，U=1000 | 只拒绝本次新摄取；不能创建第1001份receipt、部分入库或先写后丢证据 |
| 当前凭据撤销、跨租户/其他Agent或历史归属不可见 | 在读取原缓存/receipt之前拒绝；receipt_id、batch_id或旧key不是授权能力 |

同 key 的历史响应恢复与新 key 的同batch复用不能混为过期例外。后者没有 [ADR-0020](0020-terminal-attempt-confirmation.md) 的有限历史确认资格，也不能继承 ADR-0024/0025 的stop-only或内部维护权限；新 key 即使只想取回旧 receipt，也不能借普通records接口绕过当前租约、停止或账号隔离门禁。若有独立授权只读查询，其权限和wire须另行冻结，本项不新增查询入口。

本轮新冻结的M0技术准入边界为：effective_stop = attempt.stop_required 或 job.cancel_requested。任一已生效即拒绝所有 new-key records，包括同batch复用；不得以“唯一在途数据”“只是取旧receipt”或ADR-0023的events终态例外放行。原key已成功提交同内容确定响应仍按当前认证/资源可见性核验后只读恢复，不因effective_stop改写。这是本S3.9的新records约束，不声称此前完整records准入矩阵已冻结，也不从steps/events允许迟到终态推导records写权限；其余完整准入矩阵及HTTP映射仍待Ready。

必要偏序为：当前认证/可见性先于原响应恢复；原 key 同内容已有确定响应先于普通lease/预算再核验；未提交新 key 仍通过完整结构/当前普通准入及批次内容核验；在该受理范围内先判断已提交batch复用/冲突，再对真正新batch检查剩余预算，不能以预算满掩盖相同batch的合法0消耗复用。完整HTTP错误优先级与预算错误映射仍待 Ready，不在此新增业务错误码或声明全管线已实现。

## 4. 原子摄取与资源增量

新batch只在统一资源门禁下确认U<1000后提交。业务行及观测来源更新、唯一batch/receipt、R成员或一致预算计数/成员代次、该key确定响应、摄取audit/outbox必须同一个MySQL事务成功或回滚。receipt.accepted_count仍等于inserted+updated+unchanged，已接受批次rejected_count为0；一次冲突不能留下其余合法行或一个无成员预算的receipt。

| 资源 | 一个新的成功batch | 复用原receipt/已确认回滚/预算拒绝 |
| --- | --- | --- |
| 本attempt的唯一receipt成员数U | 恰+1且提交后≤1000 | 0；提交未知另核对 |
| 本batch不可变receipt/原计数 | 创建一份，与原业务结果同事务 | 复用原快照或无新receipt，不重算原inserted/updated/unchanged |
| 业务行与最近观测来源 | 按既有版本比较规则原子写入，计数可解释 | 不重复投影；本次拒绝/回滚零写入 |
| attempt/job公开状态、生命周期version、stop/关闭/确认 | 0 | 0 |
| 普通事件账本/水位、step状态/version | 0；随后step事件另事务 | 0 |
| account_lock状态/version、holder、租约/token、安全聚合 | 0 | 0；不解隔离、不换持有者 |
| attempts_started、重试次数与新attempt | 0 | 0 |

新key同batch复用可保存该新key指向原receipt的确定响应，但不再产生业务写入、摄取成员、重复摄取audit/outbox或旧receipt计数变化。普通拒绝可以按既有错误响应规则保存本key拒绝结果及拒绝审计；它们不属于成功摄取，不消费预算，不产生成功摄取outbox。确切错误缓存与审计存储细节须在实现Ready冻结，不能将“普通业务零变化”误说成所有诊断记录必为0。

达到预算上限本身不直接设置stop、failed、uncertain或quarantine，不释放账号、不回滚先前已提交数据、不证明SAFE。执行器须停止无意义地换batch/key重试并按受控错误路径处理；是否存在独立失败/unknown/安全证据，仍由原事件与生命周期合同单独判断。可信新风险不能因预算拒绝而被丢弃，应按 ADR-0021 的独立风险边界核验，不能仅由“配额满”签发incident。

## 5. 最后槽位、锁序与完成竞争

沿 [ADR-0017](0017-cancel-command-observation-contract.md) 先预约Idempotency-Key，再按实际所需 account_lock → job → attempt → cancel_command → event_watermark → 发布顺序step → 稳定UUID顺序receipt 的统一逻辑锁序核验；预算成员/批次唯一性与当前attempt门禁在同一受保护事务中串行化。不能在读到U=999后无条件各自提交，不能只靠Redis计数、进程内锁或客户端剩余数。精确预算行位置、业务实体行的稳定顺序、唯一索引、CAS/隔离与死锁恢复须在真实MySQL Ready明确；本项不虚构SQL或已验证的锁性质。

| 竞争 | 必须可观察的结果 |
| --- | --- |
| U=999，两不同新batch均有普通权限 | 至多一个创建新receipt并使U=1000；后者重读后预算拒绝；不能先接受两份再截断 |
| 同batch/同entity/同核验内容并发 | 只有一个成功摄取、一份receipt及一次预算消费；其余在各自当前权限成立时返回原快照 |
| 同batch异entity/内容并发 | 最多一个批次身份可被提交；另一个保持冲突，不覆盖赢家或额外消费 |
| 新records与成功complete竞争 | 共用attempt/receipt成员门禁。records先提交则complete必须核验增加后的完整R；complete先合法终结则之后新key records按当前普通门禁拒绝，不能追加完成后receipt |
| 新records与failed/uncertain关闭或首确认竞争 | 先提交者决定后者重读；关闭后无新普通records资格，同结局确认不增加receipt。不能让有限确认/清扫恢复摄取 |
| 新records与取消/stop/incident/lease到期竞争 | 提交点重新核验当前适用门禁；effective_stop生效后新key拒绝，早期通过不冻结时钟或权限。本文不创造停止后records例外，也不让预算检查覆盖可信风险接收 |

成功complete核验R时必须采用事务内一致成员集与成员修订条件，不能只比较缓存中的U或旧receipt_ids数量。同数量但不同成员不等于全集一致，不能按U=1000就认定成功。records不会推进event sequence，因此final_event_sequence相等也不能代替receipt成员竞争检查。

## 6. 完成证据、失败和保留

若R有1000份合法receipt，唯一receipt_ids全集恰1000项仍可在既有结构内表示；是否成功还须有效普通complete资格、全部必需步骤/verify、准确事件水位、取消观察及原有结果条件。R为0只有无persist或已证明真实零行等适用上下文才可成功，不能以空列表推断真实空页。

succeeded必须精确列出R，不截断到999/1000、分页complete、拆成多次成功请求、遗漏此前响应丢失的receipt、造摘要receipt或新attempt来规避。集合顺序与请求key的规范化重放是不同问题；本项不承诺任意数组重排视为相同完整请求摘要。

failed/cancelled/uncertain仍可引用该attempt已确认receipt子集，未知或跨归属receipt仍拒绝。省略某receipt、终结失败、确认、清扫、风险登记或后续调和都不会退还U或撤销先前已确认业务数据；服务保留实际全集及部分数据已接收的事实。历史 failed/uncertain同结局确认继续按ADR-0020的独立有限资格，不以预算尚余为理由恢复records写入。

本项不解决完整verify证据、每receipt与persist步骤可信归属、checkpoint字段或精确保留策略。若已有权威数据不满足上限或成员可核验性，不能通过删除历史、部分成功或扩大Schema来假装可完成，须先授权核对并为相应兼容方案另行Ready。

## 7. 崩溃、响应丢失与有界恢复

| 故障点 | 恢复事实与限制 |
| --- | --- |
| 成功摄取提交前回滚/进程退出 | 本次无新receipt、成员消费或局部业务行；先前R和业务数据保留。未确认回滚不能凭本地超时认定 |
| 业务行/receipt/预算/响应/audit/outbox任一必需写失败 | 成功摄取整体不提交，不留下无预算receipt或无receipt业务行 |
| 提交结果未知 | 保持原key、batch_id、entity和内容，先在当前授权下核对原确定响应/权威batch；未见记录不证明从未提交或可换标识重做 |
| 全部成功提交但HTTP响应丢失 | 原receipt和U已持久；原key同内容在当前认证/历史归属下恢复原响应，0新预算/业务副作用，不要求旧执行lease仍有效 |
| 新key希望复用旧batch但当前lease过期/stop/账号隔离/attempt关闭 | 普通records拒绝，不能把复用意图当历史恢复权限；使用已提交原key或未来独立授权查询，不换key绕门禁 |
| outbox投递丢失/重复 | 从MySQL已提交摄取事实恢复与去重，不因投递重试新建receipt、消费预算或重放平台动作 |
| Agent凭据撤销或原资源不可见 | 缓存/receipt恢复也先拒绝，不删除已提交事实；由当前受权主体核对，不冒充原Agent |

Agent保留政策允许的非敏感原身份/摘要与待核对状态，有界退避和升级；具体次数、总时限、幂等保留、查询与授权恢复wire在后续Ready冻结，不编造生产值。预算、receipt、一次查询not_found、旧成功响应或outbox已送达都不能授权新浏览器动作或证明外部恰好一次。

## 8. 计划验证与剩余Ready

独立合成向量须覆盖0/1/999/1000边界、order/product及多persist共享、每批1与500/all unchanged、新batch同内容仍消费、同batch同/异entity/内容与同/异key、新key普通准入及原key历史恢复分离、零行不造receipt、结构/摘要/数据版本失败、全回滚/提交未知/响应丢失、成员计数不一致、最后槽位两种交错、完整receipt成员竞争而非只比数量、成功全集/失败子集/1001不可表示与不可截断、所有生命周期/事件/账号零变化、独立风险与既有终结/确认边界。

本ADR仅拟定目标；固定向量和静态脚本不证明真实事务、并发、权限、规范化安全、HTTP或业务TDD。后续业务实现仍须精确Ready，实际观察缺失行为Red，再实现与独立Green/Review。具体批次/完整请求规范化身份、receipt-step可信绑定、当前授权提交协议、预算权威结构/CAS/索引/业务行锁序、MySQL唯一约束/死锁/回滚/提交未知/崩溃/outbox演练、错误映射/恢复查询/保留、完整complete与checkpoint、Agent/浏览器/商家UAT、Docker新构建和生产验收均未由本项闭合，完整42条AC/trace继续planned/not_run。
