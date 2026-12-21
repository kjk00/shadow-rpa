# ADR-0028：来源输入登记、上下文签发与提交核验

状态：拟定；日期：2026-12-09。S3.11 为 M0 内部逻辑协议，待独立规格核对；不表示业务批准、实现 Ready 或已运行。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-WF-001/002、REQ-EXEC-001/002/003、REQ-TEN-001、REQ-AGT-001。完整42条 AC/trace 保持 planned/not_run。

## 1. 范围与可信边界

[ADR-0027](0027-receipt-persist-provenance.md) 已定义不可变 Origin，却未冻结输入登记及请求如何无歧义关联来源。本项选定登记、签发、别名、关闭/撤销与提交决策的内部逻辑协议；当前 records wire 无 context 字段，不能据此发送额外字段或声称现有请求已支持来源。OpenAPI、workflow Schema、示例、旧 ADR、src、trace、依赖和基础设施均不变。

Agent 只能提交候选输入、身份引用与证据，不能靠自报 hash/count、客户端 step_id、身份签名或服务校验格式取得“可信输入”。受权控制面验证者必须能读取并独立核验完整实际标准成员，或独立验证来自已明确受信的执行验证根、覆盖实际成员及执行来源的证据；单纯证明报送者是某 Agent 不等于证明输入。无可用验证器、成员不完整、来源不可验证或证据信任失效时，不得有效登记。

最低核验包括固定发布 normalize 定义/版本、该 attempt 已确认的执行来源、准确的标准输出槽与 entity、前序 source 关系、标准成员及 count/摘要一致性；不能用另一 attempt 或重新运行的同名输出替代。服务取得一份 Agent 提交的成员列表并重算 hash，只证明内容自洽，仍缺执行来源证明。

该登记证明受控执行链的结构、成员与来源绑定，不独立证明平台数据真实、分页完整、商家业务正确或外部无副作用；这些仍由适配器、受控执行验证、verify 与业务 UAT 分别验收。具体可信执行验证根和验证器必须在使用前独立 Ready；本项没有指定现成可信根或虚构平台凭据。

## 2. 逻辑实体与身份

| 实体 | 固定事实与可变门禁 |
| --- | --- |
| InputRegistration | 固定 registration_id/revision，tenant/account/job/attempt、固定发布定义、normalize step/ordinal/标准输出槽、entity、实际执行身份、标准输入成员身份及服务核验的 count/摘要/证据引用；另有可变 trust_state、trust_epoch |
| CanonicalOrigin | ADR-0027 的全部 Origin 分量，以固定 registration_id/revision 表达同源运行输入身份；canonical_origin_id 唯一指向这一完整逻辑组合，不含可变 trust_epoch |
| OriginGrantGroup | 固定 group_id、CanonicalOrigin、原 Agent、tenant/attempt/历史 fencing；共享 state、current_generation、authorization_revision 和每次变更的原因/审计 |
| ContextHandle | 不透明 context_id，固定 group_id、issued_generation、Origin、registration_id/revision、issued_trust_epoch 及原主体绑定；不独立持有可提升的权限状态 |
| OperationRecord | tenant+当前认证主体+操作 scope+key 的完整请求身份、确定响应或未决状态；与 canonical 身份去重分别约束，不覆盖历史 |

registration revision 是不可变内容修订身份，初始有效登记取 revision=1；本普通协议不替换或自动升级同一 attempt 的标准输出槽。trust_epoch 初始1，是当前信任门禁，不是内容身份、生命周期 version 或事件水位。不可变证据与当前信任状态分别保存，不能因撤销改写旧 Origin 或 receipt。

OriginGrantGroup 对 (CanonicalOrigin, 原Agent, attempt, 历史fencing) 唯一。初始 generation=1、authorization_revision=1；所有别名共享该组的当前状态与代次。context_id 非 bearer，知晓它不授读写权限，必须核验当前认证、tenant可见性、原主体/资源绑定及本次操作适用门禁。凭据轮换保持同一主体；主体撤销不能靠旧 handle 读取缓存。

## 3. 登记、签发与别名操作

登记/签发操作先核验当前认证和资源归属。已提交同 key 同完整请求的确定响应优先限权恢复，不重跑普通门禁；异请求保持冲突。原响应中的 trusted/issued 是当时快照，不是当前状态或新执行许可。未提交的新操作按下表核验并同事务保存事实、该操作确定响应及 audit/outbox。

| 操作 | 前置条件与成功后置条件 |
| --- | --- |
| 登记标准输入 | 受权控制面验证者、当前有效执行归属/租约、原 held/fencing、无 stop/取消/风险、可信执行来源及完整成员验证通过；创建唯一有效 InputRegistration，不创建 receipt、不消费预算、不改变步骤 |
| 同输出槽再次登记 | 在当前同等登记权限且原登记仍trusted时核对原不可变全部输入身份/成员/证据；相同则返回原 registration，异成员/实体/执行身份冲突；原trust已revoked则拒绝new-key登记，不返回成有效登记、不创建修订2或替换原来源 |
| 首次签发 context | 原 Agent 当前普通准入、该 persist 当前执行资格、当前输入 trusted、固定发布配置与 Origin 全量一致；创建或复用唯一 CanonicalOrigin/issued GrantGroup及其 canonical handle |
| 新 key 重复签发 | 仍核验全部当前签发条件，仅返回同组 canonical handle；不能因同 Origin 重领 generation、重开 closed/revoked 或另建组绕过拒绝 |
| 显式登记 handle 别名 | 当前签发条件同上，受权操作明确引用原组和当前 generation；新 handle 只映射同一组/Origin/输入修订/信任代次，不独立授权、不改变预算 |

有效登记槽按 (tenant,attempt,固定发布定义,normalize step/ordinal,标准输出槽) 唯一；同 source 被两个 persist 引用时可共用这份输入登记，但 CanonicalOrigin 仍因 persist step/ordinal 不同而不同。同内容来自另一执行身份或 attempt 不相同，不能按摘要全局合并。登记零成员需同样可信执行来源，不用“未收到输入”创建零行登记。

规范化绑定选择为：来源相等比较 CanonicalOrigin 的全部逻辑分量，不比较 handle 字符串；同 Origin 的别名不换输入，也不额外消费预算。完整操作请求身份仍绑定调用时确切 context_id 及原请求全部内容；同 key 换别名保持异请求冲突，不因两个 handle 同源就改写原 key 的摘要。新 key 同 batch 可用合法同源别名核对原 receipt。精确字节规范化与 wire 表达仍待 Ready，逻辑等价与请求相同已在此分开。

## 4. 关闭、撤销与信任代次

| 变化 | 原子状态/版本及后续权限 |
| --- | --- |
| persist 已不可逆离开新写执行资格（该步终态、权威推进到后续步骤或永久终止本步） | 组 issued→closed，authorization_revision恰+1，generation不变；拒新 batch/新 key签发，保留当前普通准入下已提交同源 batch复用 |
| 当前授权主体撤销该组使用资格 | issued或closed→revoked，authorization_revision恰+1且current_generation恰+1，所有旧代 handle 一起失效；拒全部new-key使用，不撤销已提交receipt证据 |
| 底层输入证据信任撤销 | InputRegistration trusted→revoked，trust_epoch恰+1，所有依赖组/handle 的新 key 使用及依赖该来源的新 succeeded 均拒绝；Origin与历史receipt不改 |
| 重复关闭/同一已撤销状态重试 | 不再增加版本/代次，不重开、不刷新租约或信任 |

closed/revoked 保留为历史授权记录，不能删除 handle 后重新签发一个“干净”别名绕过原组。本普通协议不重开 closed/revoked、不恢复已撤销输入信任；同 attempt 的补授权、证据纠正及历史补证必须另走明确受权恢复合同，不能自动创建 revision2、新组或更高代绕过。组授权撤销本身不设置风险、不改变输入真实性或推翻已提交receipt成功证据；输入信任撤销才阻断依赖该来源的新成功裁决。既有已提交成功结局不追改，风险另按独立incident/授权核对。

关闭须与权威步骤离开新写资格同提交，或由同一权威门禁即时判定已关闭，不能等待异步更新才阻止摄取。租约到期、主体失效或执行时限到期直接使普通准入失败，即使组仍显示 issued；不靠复制一个过期 handle 推导权限。未指定独立 context 到期时限，组状态不延长任何既有期限。

waiting_human、临时暂停、暂时lease或其他普通门禁失败不单独永久关闭组，只拒绝当下不满足条件的新操作；可保留issued。合法resume后仍须重新核验当前步骤/输入及全部普通门禁，不恢复已closed/revoked的组。本项不从“可resume”推导等待时允许records，也不扩展完整等待/恢复准入矩阵。

## 5. records 的提交裁决顺序

1. 先核验当前认证、tenant可见性、原Agent与历史attempt归属；任何缓存或handle读取均不能绕过。原key已提交同完整请求先返回原确定响应，异请求保持冲突，不要求context当前issued、不重算Origin或输入信任。
2. 新key须通过ADR-0026当前普通attempt准入：适用活动归属、有效lease、held/fencing、无effective_stop/取消/风险及原有全部门禁。handle须绑定原主体/attempt/token与准确Origin，issued_generation等于组current_generation，组非revoked；输入仍trusted且issued_trust_epoch等于当前trust_epoch。
3. 已提交batch先核对实际内容、entity及原不可变Origin；同源时返回原receipt/计数，不要求原persist仍running，组closed允许复用；异源/内容冲突或原来源缺失不猜补，不另写业务/预算。
4. 真正新batch额外要求组issued、该persist当前执行资格、当前可信输入事实与固定配置一致、结构/内容/版本全部有效且预算可用；完整准入矩阵未被本项替换。拒绝不能留下半份来源或业务数据。
5. 在提交决策点重验以上适用门禁及当前授权修订、group generation、registration trust_epoch；早期核验、锁、客户端时间或保存的issued快照不冻结时钟或撤销。新receipt、Origin关联、业务/观测、预算成员、key响应与audit/outbox仍同事务。

receipt归属与去重按CanonicalOrigin，不按handle数量；新key同源别名可复用旧batch，同key更换handle仍冲突。原key只读恢复可在组closed/revoked、输入撤销、步骤推进或attempt关闭后进行，仍不授执行权。安全元数据确认继续按ADR-0020/0027独立有限资格，不能被来源写资格撤销一刀切阻断。

## 6. 统一串行门禁与竞争

所有登记、签发/别名、关闭/撤销、records及依赖来源的complete共用稳定账号门禁；先预约本操作key，再按实际所需 account_lock → job → attempt → cancel_command → event_watermark → 发布顺序step → 稳定UUID顺序receipt → 来源元数据。来源元数据后缀内按登记槽/registration、CanonicalOrigin、GrantGroup、handle的稳定身份顺序；不得先持handle/registration锁再反向等待attempt或账号。缺少account_lock行不能跳过稳定账号门禁，缺行身份与创建竞争也在该门禁内。此处冻结逻辑顺序，物理行/索引方案另验。

| 串行先后 | 可观察结果 |
| --- | --- |
| records先提交，随后组授权撤销 | receipt/预算/Origin保留；撤销使全部旧handle后续newkey使用拒绝，原key响应可限权恢复；输入信任仍有效，不单由组撤销否定成功证据 |
| 组授权撤销先提交，随后records | 新key看到新generation/revoked后拒绝，无receipt/业务/预算增量；不能换alias或从早期issued快照继续 |
| records先提交，随后输入信任撤销 | 保留摄取与原响应，当前trust_epoch推进；后续新key及依赖该来源的新succeeded拒绝，不追删数据或改写历史结局 |
| 输入信任撤销先提交，随后records | 新key在提交门禁拒绝，即使payload/handle仍持旧可信快照；无新摄取 |
| 同槽登记/同Origin签发并发 | 相同事实只有一登记/组/canonical handle，同槽异内容冲突不覆盖；不同槽可在各自门禁成立时独立登记，显式alias只加映射不加授权/预算 |
| step推进或complete与新batch竞争 | 先提交者由共用门禁决定后者重读；步骤推进使新写资格关闭，成功先关闭attempt则新key拒绝；records先提交则complete核对扩大的R/R_p |

单独来源操作只修改其登记/授权元数据、操作响应及审计/outbox，不推进job/attempt生命周期version、步骤version、事件水位或预算，不停止浏览器、不隔离/释放账号。真实业务动作与持久事实之间仍无外部恰好一次保证。

## 7. 原子失败、有界恢复与落地门禁

登记/签发/关闭/撤销的各自事实、修订/代次、操作响应及audit/outbox是一个提交单元；必需写失败整体回滚。登记未提交不签发可用context，签发未提交不声称handle生效，撤销提交未知不声称已撤销或仍可用；调用方停止依赖未决权限并核对原操作。records回滚/未知按ADR-0026/0027保留原key/batch/内容/Origin/context身份；不得轮换标识试写。

响应丢失后原key同请求只读恢复当时响应，必要的当前状态须另在当前授权下核对；一次not_found不证明未提交。恢复只可重复原身份、重读权威状态，采用策略配置的有限次数与总时限，耗尽则停止重试并交当前受权主体核对；未配置有效预算时不启动自动恢复循环。本项不虚构具体生产次数/时限，不允许无限发别名、无限换key或重跑浏览器动作；策略/容量与精确保留在落地前冻结。

日志和恢复材料仅保留政策允许的脱敏身份/摘要与状态引用；context_id虽非bearer也不作为公开业务数据展示，不打印原请求payload、完整输入成员、凭据、Cookie或原始执行证据。原key登记响应中的trusted是历史快照，不能因重复读取或再次登记变为当前有效信任。

本项已选定逻辑实体、唯一性、状态/代次、别名归一、权限分层和提交先后规则；后续须落实来源上下文的wire传递、精确请求规范化/错误/查询、context不透明编码/签发与防伪、可信执行验证根/成员验证器、物理存储/索引/CAS/锁与撤销时效、MySQL回滚/崩溃/提交未知/outbox、兼容迁移、完整verify/覆盖/checkpoint及运行恢复策略。没有这些Ready和实际缺失行为Red，不实现业务或称服务Ready。

合成静态核对须覆盖候选hash不可信、来源/成员核验、登记槽冲突、Origin/alias/完整key的区别、group与trust两种撤销、关闭后旧batch复用、当前提交门禁、撤销两顺序、回滚/未知与原key恢复。真实HTTP、数据库并发、Agent/浏览器、商家UAT、Docker新构建和生产验收仍 planned/not_run；静态通过不称业务TDD或完整AC通过。
