# ADR-0031：受限验证权限、来源接纳与见证原子绑定

状态：拟定；日期：2026-12-10。S3.14 为 M0 内部逻辑合同，待独立规格核对，不表示业务批准、可信验证根已配置或服务 Ready。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-EXEC-001/002/003/004/005、REQ-WF-001/002、REQ-TEN-001、REQ-AGT-001。完整42条 AC/trace 保持 planned/not_run。

## 1. 收敛范围与不授予的能力

[ADR-0030](0030-successful-completion-evidence.md) 要求成功 complete 核验不可变 verify 见证，但尚未确定谁能生成见证、实际重算能证明什么，以及见证与唯一成功事件如何原子绑定。本项新增受权来源接纳、内容重算和全批绑定的逻辑协议，不以另一个“已验证”符号替代验证责任。

控制面读取完整实际值后，可重算 non_empty、required_fields 与 persist_count_equals_source 的内容条件；这只证明所读快照满足该检查。它不能从 Agent 签名、hash、count、截图、报送者认证或内容自洽中推出数据来自实际商家页面、指定账号、完整分页或可信执行。来源资格与内容结果必须分别成立，缺一不可。验证方不能自选一个未知根、扩大自己 scope 或向客户端委托签发权。

本轮仅冻结逻辑实体、唯一性、能力边界、当前撤销及事务/恢复效果；不新增函数 API、wire 字段/端点/错误码、Schema、DSL 动作、src、存储表、依赖或基础设施，不改旧 ADR。不授予终态步骤补证/重跑，不定义真实平台验证根或配置默认值，不实现验证器/注册中心/数据库。真实根缺失时，相应来源/可用见证路径 disabled；不能以本文存在代替可用验证根。

## 2. 服务策略与独立来源接纳

验证策略由明确受权的控制面配置主体管理，其授权、变更审计、规则版本和撤销在服务端登记；普通 Agent 和执行重算的主体不能自行建立或提升该策略。实际配置主体、验证根、规则代码及可信分发机制须后续 Ready，不假设仓库已有这些设施。

| 逻辑实体 | 固定身份、能力和当前门禁 |
| --- | --- |
| SourceRootPolicy | 不可变 root_id/规则版本及实现身份、指定受权来源验证主体、tenant/platform/account/entity/sourceKind、固定发布/adapter精确版本和可接纳的执行槽/断言 scope；当前 operation_authorization_revision/state 与独立 evidence_trust_epoch/state。不能以任意名称或签名算法自行注册根 |
| RecomputeAuthority | 不可变 authority_id/实现版本及受权服务主体，精确限定 tenant、platform/account、D/adapter版本、sourceKind/entity、check/config策略和操作 prepare/bind；当前写授权修订/状态，另有独立实现证据信任代次/状态。只允许读取固定值并重算，不含 SourceAdmission、浏览器动作、records、完成或解除隔离能力 |
| SourceAdmission | 服务不可变 admission_id，绑定接纳槽、SourceRootPolicy版本、原受权验证主体、实际执行身份、完整输出身份/修订、实际成员/内容及独立可复核来源证据；记录明确已核验的断言及其证据引用，另有当前 admission/input evidence_trust_epoch/state |
| BoundVerificationWitness | 固定 witness_id、verify执行槽、签发主体/authority与实现版本、精确局部读集/重算结果及唯一成功事件关联；仅成功事件所属普通全批事务提交后存在。另有独立当前证据信任代次/状态，既有事实与信任状态分开 |

SourceRootPolicy 的能力必须显式区分 execution_origin（实际执行/输出绑定）、platform_authenticity（指定平台/账号数据来源）与 pagination_end（完整提取结束及截断/异常区分）等断言。服务依据固定 D、adapter、源类型及固定引用的 source lineage 受控规则确定本次必须的断言集合，不对所有流程一律要求平台/分页断言；验证者不能自己减少要求、用一个通用 trusted 字段覆盖断言，或把仅 execution_origin 的根升级成完整平台/分页根。不适用某断言也须有固定规则依据，不能由 Agent 声明 not_applicable。实际输出的 lineage 含 paginate 祖先时，接纳必须核验该祖先完整结束、无截断/加载/会话异常的独立证据；normalize 或同源复制不能抹掉该依赖。无 paginate 的纯转换不虚构分页要求，但也不能由此绕过其真实上游来源要求。

有效接纳要求：当前源验证者确在该根精确 scope 与规则版本中受权；生产者已在该attempt/D的前序已确认执行记录中成功产出该输出，而不是当前被拒/未提交批次的scratch来源；独立验证覆盖本次所需全部断言；证据与本 attempt/D/输出槽实际内容和全部 occurrence 精确绑定；证据引用可由受权服务复核；所有相关当前证据信任门禁成立。仅收到完整列表并重算摘要不满足来源验证。缺平台/分页能力而该流程需要它、证据不可读取/复核、范围越界、内容不完整或规则未配置，均不产生有效 SourceAdmission。一个字段名为 admitted 的请求或一条来源登记记录本身不构成证明。

接纳槽为 (tenant,account,job,attempt,历史fencing,D,生产者step_id/ordinal,输出槽,sourceKind/entity)。同槽同完整输出身份/内容/证据可在当前同等权限下复用原接纳，异内容/执行来源/证据冲突，不能覆盖赢家或新建revision2绕过。未适用字段由固定源类型规则处理，不允许客户端省略归属。实际输出身份不可由内容hash全局合并：不同attempt、槽或相同内容的两个occurrence分别保留身份。

SourceAdmission 不要求已有 persist/receipt/context，避免前置 required_fields 依赖未来摄取的因果死锁。它可以在 normalize 输出已独立核验后、字段 verify 前建立。标准输入若随后依 ADR-0028 登记，InputRegistration 必须精确指向同一接纳槽/实际输出身份/修订/成员/内容；若已登记则接纳须核对同一事实。新增登记不能重命名、补改或刷新旧见证不可变读集。绑定及后续complete必须通过该固定槽/输出身份关联反查当前InputRegistration信任，即使见证早于登记也不能省略适用的当前registration trust核验；关联缺失/矛盾则拒绝核对，不复制输入信任标签。原始 rows 也须同等受权输出接纳，但不伪造标准 InputRegistration。接纳不授予 records、新步骤或跨步骤续跑。

新key的接纳新建及同槽复用均要求当前认证/归属、受权来源验证者、原attempt当前有效lease、held/fencing、活动执行归属、无stop/取消/风险，并在提交点重验；关闭/取消/到期后不得新接纳或用新key复用形成有效接纳，不设无界事后补证资格。原已提交key限权只读恢复按§6，不重新授信。接纳事实、接纳操作的确定响应和 audit/outbox 同提交；回滚不留有效接纳，提交未知不称已接纳。单独接纳不改 job/attempt/step version、W、receipt/预算/账号锁。它不是 ADR-0028 InputRegistration 的全部普通准入替代品；需要登记的操作仍满足其全部独立门禁。

## 3. 控制面实际重算与私有候选

服务先从固定发布 D 解析唯一 verify 配置与前序引用，再用服务权威读取器取完整实际值、occurrence与必要 R_p；不读取 Agent 自选的替代输入、临时计数或任意函数。RecomputeAuthority 的 scope 必须同时覆盖该 check、源类型/实体、精确配置策略、实现版本与所有资源归属，且只能使用已经独立有效接纳的来源。SourceRootPolicy 与 RecomputeAuthority 即使由同一运行主体执行，也不能合并权限；它必须分别具备两种受权能力并完成两项独立核验。

| check | 重算的实际内容责任 |
| --- | --- |
| non_empty | 读取已接纳固定 raw/标准 rows 的全部实际行，验证其完整身份/成员与值快照，实际长度大于0；非空字符串/自报count不能替代 |
| required_fields | 读取已接纳标准 rows，按固定 D 字段集合逐 occurrence 核验；采用明确版本的对应实体逐字段规则并核验所有声明额外字段，合法 None 等沿该规则，不统一 not-null。额外字段缺可用类型/值规则时拒绝可用候选，不凭“键存在”通过。实体字段或配置规则缺版本/能力也拒绝 |
| persist_count_equals_source | 读取固定 source 实际行与固定 p 原输出、完整 R_p、receipt原计数/实际摄取occurrence；独立重算原计数分解、source_count及逐步精确覆盖/输出一致。不能只读取persist输出总数；ADR-0029纯层可作其中受限关系核对，不能替代来源/信任或实际值读取 |

私有候选的完整逻辑身份是：tenant/account/job/attempt/历史fencing、D、verify step_id/ordinal/check/精确config、authority/实际服务主体/实现版本及授权修订、SourceAdmission及根策略版本、全部实际局部读集/内容修订/证据信任代次、重算结果。count候选额外绑定p/Origin、R_p精确成员及其原计数/occurrence；前置字段候选不依赖未来receipt。证据引用不代替服务实际读取与规则执行，摘要只是未来编码方案中的辅助，不是信任来源。

候选仅存在于正在处理的完整普通事件请求的私有 scratch，**不持久、不可由客户端持有、不分配已生效 witness_id**；prepared不是公开或持久状态。只有独立来源接纳合格且实际内容通过才构成可供绑定的候选。内容pass但source未接纳、来源合格但内容fail、授权/规则不足均不得绑定；失败诊断仅保留政策允许的代码/脱敏引用，不回显原始值或凭据。

准备候选不追加事件、改变step、增加version、W或receipt，不建立“以后一定绑定”的承诺；超时/退出/后项拒绝后可以直接丢弃。重算只读固定快照，不执行浏览器、不重新normalize生产新输出、不发records。完整输入尚未取齐、超过策略资源上限或读取失败时不生成成功候选；本项不发明字节/行数/计算预算默认值，资源策略及其严格类型/边界仍待实现Ready。

## 4. 唯一绑定及全批原子边界

verify执行槽按 (tenant,attempt,D,verify step_id/ordinal) 唯一，固定account/job/历史fencing必须与原attempt完全一致。一个执行槽至多一份已提交见证、一条绑定成功事件；一个见证和一条成功事件分别不能归到另一槽。事件同时遵守既有event_id/sequence/内容唯一性与重放规则，不能只以随机witness_id避开槽唯一性。

本轮只允许在首次接受该verify的 step.succeeded 时绑定：该step必须是发布顺序中的当前running步骤，已有可信启动记录，当前请求满足ADR-0023普通活动/在途成功准入。服务从该已核验事件定位槽并在私有全批试算中准备候选，不能让客户端在开放data里指定authority/根/见证后直接引用生效。若批内同有started，须先按完整批次顺序试算并核验真实执行来源，不以scratch事件本身证明来源。取消后在途成功准入不自动授予取消竞争complete成功，后者仍完整满足ADR-0030观察水位与可信材料条件。

提交前在同一共享门禁内重核：当前认证/租户/原归属及普通事件租约/fencing/held、步骤当前状态/版本与唯一执行槽、候选authority当前写权限/精确scope/授权修订、来源接纳与根/实现当前证据信任、完整相关读集/信任代次未变，以及全批所有事件都可接受。来源根仅停止后续接纳的写授权，不自动使其历史有效接纳失败；候选绑定仍须当前RecomputeAuthority拥有bind权限。无关后继或其他p成员变化按局部依赖判断，不能硬绑定最终全局水位，也不能忽略相关变化。

成功事件/全部普通批次账本、该step状态与version/W、既有job/attempt/账号锁联动、唯一BoundVerificationWitness及其事件关联、该完整请求确定响应、audit/outbox是一个提交单元。见证信任初始代次为1、状态eligible；这只是当前内部资格，不授完整complete成功。见证自身不另加step/attempt/job version或W：版本/水位仅按原事件联动规则计算。任何必写失败全批回滚，不留bound见证、可用绑定或部分成功事件。

后项非法时，所有私有候选丢弃，普通写入为零。可信未知风险或合格已知停止前缀仍按ADR-0021/0024/0025独立incident/stop/handoff路径处理；这些受限事务不保存候选、见证或verify成功绑定，不把已拒scratch步骤冒充已确认。不得因为见证试算通过便跳过全批拒绝，亦不得因丢弃候选屏蔽安全报告。

已终态verify若没有匹配bound见证，拒绝依赖它的新成功并授权核对，不补发、不改绑、不重跑、不增加revision“修复”。同槽不同事件/内容/依赖不能发第二份或覆盖原见证；即使旧见证已被撤销也不能按本普通协议重新签发。补证/恢复及历史兼容另行Ready。

## 5. 授权、证据信任与撤销竞争

| 变化 | 新接纳/候选/绑定与历史证据效果 |
| --- | --- |
| 来源根或重算主体写授权撤销/收窄 | operation_authorization_revision恰+1，拒绝不满足当前scope的新操作。RecomputeAuthority撤销阻断所有未提交候选的绑定；SourceRoot停止接纳不单独撤销已提交Admission。历史bound见证不因签发者后来不再有写权限而失效，不重新签发/换scope/实现版本 |
| SourceAdmission/输入证据信任撤销 | 对应evidence_trust_epoch恰+1、eligible→revoked；依赖者后续新候选/绑定/complete成功拒绝。标准输入与ADR-0028当前trust门禁保持一致，不可保留一个旧admission标签绕过已撤销registration |
| 根规则或重算实现被认定不可信 | 受权信任管理者撤销该精确根/规则/实现版本的evidence trust，代次恰+1；所有引用该版本的接纳/见证在当前提交门禁立即不可用，无需等异步逐条改写。仅撤销写授权不足以处置证据风险，不能宣称风险已解决 |
| 某份bound见证证据信任撤销 | witness evidence_trust_epoch恰+1、eligible→revoked，阻断依赖它的新成功；历史事件/内容/响应不改，不授权补发 |
| 重复同一已撤销状态 | 不反复增代、不恢复、不借新key/新别名/新版本刷新旧证据 |

所有撤销必须由服务策略指定的受权主体执行，不能由Agent任意隔离其他租户。scope/规则/实现更新使用明确版本，不追改原见证身份；本协议只允许收紧现有权限或证据信任，不自动恢复revoked事实。新版本不能自动把旧依赖升级成新见证。

当前资格是Admission/输入、根/规则、验证实现与见证的各个当前证据信任门禁的合取，不只比较候选保存的epoch或调用一个trusted布尔。根/实现范围撤销须按该版本的反向依赖逻辑直接阻断，不依赖异步子记录最终一致；信任操作与绑定/complete使用同一受保护提交决策/CAS。真实撤销权限配置、修订存储、依赖索引和MySQL时效需Ready与实测。

| 串行先后 | 目标结果 |
| --- | --- |
| 重算授权撤销先提交，随后候选绑定 | 重验当前授权拒绝，普通全批零见证绑定；不能沿用准备时权限 |
| 绑定先提交，随后仅写授权撤销 | bound事实保留；其证据信任与来源仍有效时，可参加后续0030完整核验，不授新绑定 |
| 输入/根/实现证据信任撤销先提交，随后绑定或新成功complete | 当前信任门禁拒绝；旧epoch/原响应不能放行 |
| 绑定先提交，随后证据信任撤销 | 原见证/事件保留，后续新complete成功被拒；不改步骤为失败，不声称浏览器已停 |
| complete成功先提交，随后可信证据风险撤销 | 历史outcome/响应不追改，风险走独立incident/授权调和，不因历史成功忽略风险 |

## 6. 重放、锁序、恢复和边界

所有缓存前先核验当前认证、tenant可见性与原主体/资源绑定。原已提交同key同完整事件请求只读原响应，不因当前authority或证据信任撤销而重算、重新绑定或改写历史；吊销凭据不能读取缓存。同key异内容保持既有幂等冲突。新key即使全历史事件也先通过其当前适用普通准入；合法历史event重放复用原绑定，不二次见证/加version。新key/新event不能为终态verify另发证，当前原key响应不是当前执行/信任许可。

锁序保留ADR-0028：先预约本操作key，再按实际所需 account_lock → job → attempt → cancel_command → event_watermark → 发布顺序step → 稳定UUID顺序receipt → 来源元数据；来源后缀按登记槽/registration、CanonicalOrigin、GrantGroup、handle稳定身份。新来源接纳/authority/见证内部行的准确锁位与索引必须在服务Ready统一冻结，不先持这些行再反向等账号/attempt；策略/信任修订采用同门禁内读取或经验证CAS，不能破坏撤销偏序。缺少account_lock行不能跳过稳定账号门禁。这里不是已实现的物理锁计划。

提交未知或响应丢失保留原完整事件请求/key/事件身份及候选读取身份，立即停止新动作，在当前授权下核对原确定响应和权威事件/绑定。候选已丢失可以对原请求重新只读核验，但只有证明尚未提交且全部普通门禁仍有效时才可再次尝试原提交；不得借一次not_found证明未提交、换key/事件重做或忽略已存在唯一槽。恢复受后续冻结的有限次数/总时限策略约束，未配置有效预算不启动自动循环，耗尽交受权主体核对。

实际内容/证据按数据保护规则保存与读取，日志仅政策允许的脱敏引用/代码，不输出完整rows、Cookie、凭据、原始页面或任意异常repr。本项不发明生产保留期限；必要证据在其参与新绑定/成功裁决期间必须可独立复核，证据不可读取不能按历史pass放行。

## 7. 纯内容 API 决策与计划验证

本轮选择**不冻结、不实现新的标准库纯内容验证API**。纯non_empty或count关系数学上可实现，但三check共同API尚缺：raw/标准实际快照精确shape和不可变编码、实体标准rows与额外字段的版本化值策略、内容/occurrence读取资源预算、完整输入取得与SourceAdmission实际映射。为实现硬塞任意values/facts/trusted会掩盖这些缺口。后续可单独冻结纯内容结论API，其结果只能是给定值的内容结论，绝不签发来源/见证/执行资格；先独立Ready、实际缺失行为Red，再实现及独立Green。ADR-0029现有纯层不因此扩权。

本项合成规格核对须分别检查：内容pass/来源fail及反向组合，逐scope越界/自选根拒绝，零行/None/额外字段策略缺失，真实值与Agent count/hash不同，前置字段因果关系，同槽复用/异内容冲突，候选不持久/唯一执行槽/唯一事件，后项拒批与独立stop/handoff隔离，全部必写回滚，授权与各类证据信任撤销的两顺序、原key只读/新key重放/换event拒绝及提交未知。测试模型可实际重算合成rows/count，但这些测试不是平台验证根或业务Red/Green。

真实源根/策略配置、可信证据格式/独立复核器、标准内容规则/资源预算、registry/撤销实现、wire无歧义传递/请求规范化/错误/查询/保留、物理唯一约束/锁/CAS/MySQL并发/崩溃/outbox、补证/兼容、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建和生产验收继续planned/not_run。独立静态结果另记；本项不升级完整42条AC/trace，不授权业务src。
