# ADR-0025：拒收批次的持久交接与原子停止

状态：拟定；日期：2026-12-09。S3.8 仅为 M0 内部规格切片，待独立规格核对；不表示业务批准、服务 Ready 或业务实现。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整42条 AC/trace 保持 `planned/not_run`。

## 1. 问题、后继路径与边界

[ADR-0024](0024-rejected-batch-stop-and-recovery.md) 明确保留“普通事务全部回滚并释放 → 独立stop事务提交”的崩溃间隙；在该间隙没有持久stop、接收或原拒因恢复承诺。本 ADR 为后续服务选择一条先完整试算、再决定提交种类的持久交接路径：原请求事务不先写普通业务，在合格拒收时同事务保存handoff与原attempt停止，随后独立物化ADR-0024接收和拒绝缓存。

这是新的服务处理路线，不追改ADR-0024的两事务历史断言或S3.7合成用例，不把旧路线事后描述成原子。它只覆盖ADR-0024第2节的已知step.failed或active step.cancelled合法前缀；不扩大到所有拒绝、未知结果或任意客户端停止声明。不新增HTTP路径、DTO、状态码、公开job/attempt状态、函数API、表迁移、依赖或基础设施，不修改src、OpenAPI、工作流Schema、既有示例或完整trace。handoff、marker、pending/finalized等均为内部规格符号。

目标是消除**已成功提交handoff之后**等待独立stop造成的持久停止缺口，不承诺“服务一得知信号就已持久停止”。进程可能在首次提交之前崩溃；仍在途的平台请求、浏览器停止、结果结清、SAFE、attempt关闭和生产恢复目标均不能由本交接推导。

## 2. Plan-first原事务与合格裁决

将原事务锁内准入与私有试算记为H0，原事务handoff/stop/marker原子提交记为H1，独立接收物化记为H2。H0通过不等于H1已发生，H2也不是首次持久停止时点；ADR-0024的T1/T2仍保持其旧路线含义。

原普通请求先按原操作scope预约key，再按第7节锁序取得权威资源。原完整结构、当前身份/归属、活动配对、执行租约、held与fencing、停止/incident准入、账本三元组和连续序号全部按 [ADR-0023](0023-step-service-state-linkage.md) 核验；过滤历史重放后，仅在私有scratch内逐事件试算。完整批次被接受之前，不落普通step/job/attempt公开态、事件账本/水位、receipt/artifact、预算或外部副作用。

scratch是内存中的计划，不是先持久写入再用savepoint撤销。不得在普通写失败后“保留前缀”、提交scratch，或在同一事务已经发出外部动作之后声称走本路径。不能持原锁等待另一连接完成独立stop。已有同key响应/marker时先走第4节恢复，不从命中缓存重新生成候选。

| 完整试算与提交决策 | 原事务可提交内容 | 普通事件是否接受 |
| --- | --- | --- |
| 全批合法且提交边界当前准入仍成立 | 完整普通计划、账本/水位、原响应及audit/outbox按ADR-0023同事务提交 | 全批接受；无handoff分支 |
| 全批语义拒绝，满足本节全部交接条件 | 仅第3节handoff/stop/marker/fact关联及audit/outbox | 全批拒绝，普通计划全部丢弃 |
| 结构、身份/绑定、序号、证据或交接条件不满足 | 不得提交本ADR的handoff/stop；普通拒绝按既有合同 | 全批不接受；无本交接持久保证 |
| 发现可信新unknown、副作用风险或同结果可信矛盾 | 不降级为known-stop；普通事务释放后按ADR-0021独立风险路径 | 不借handoff吞掉风险，不声称本ADR已建立账号隔离 |

交接资格必须同时满足：

1. 原完整1..100条step-only请求全部结构/大小/字段合法；活动准入、归属和整批账本/序号检查通过。结构错误、冲突/缺口先失败不能生成资格。
2. 首个语义非法项之前存在经scratch合法核验的新step.failed，或从running/waiting_human到cancelled的active step.cancelled。pending清扫、首项即非法、非法项自身或其后材料不触发。failed为已知失败；active cancelled须safe_stop_confirmed与result_known。
3. 服务独立核实停止事实与完整事件/三元组、原tenant/Agent/account/job/attempt/fencing、固定步骤、真实原操作/启动及原主体的绑定。若本批此前只有未提交step.started，须另有独立真实操作/启动证据；scratch、Agent自报或布尔值不是已提交启动历史。证据引用须有归属、可核验来源和脱敏约束。
4. 提交决策边界仍核验当前认证/授权、租户可见性、原活动配对、有效执行租约、held/token和风险门禁。锁不会冻结时钟、凭据撤销或授权版本；早期准入快照不提供跨时点资格。具体权威授权版本、时间判定及提交竞争协议须在实现Ready冻结，不能以单次早期检查替代。

已有stop不提供新的专用准入。仅当ADR-0023本来允许的当前active唯一在途终态资格也被独立核实时，已stop请求才可能合法试算failed/active cancelled前缀，随后因后项非法形成交接；started/waiting_human/resumed仍禁止，未获唯一在途资格则不能生成候选。此时沿用已有停止代次，原attempt version增量0；不是由handoff倒推出继续动作权限。

若试算期间原lease过期、凭据撤销或其他当前准入失效，本原事务不能仅凭早期合格快照提交handoff；整体放弃该分支并释放普通reservation/锁。随后只有ADR-0024当前有效Agent下的独立stop-only接收，或另行具有当前授权的核对/风险流程可能适用；吊销Agent不能借此绕过。该降级仍保留ADR-0024间隙，不纳入本ADR的已提交交接保证。未来若拟允许原事务直接转换为过期stop-only，须另冻结精确转换资格，不能自行类推。

## 3. 原子handoff提交及零变化

合格交接分支在原普通事务内一次提交：不可变handoff、服务核验的stop事实身份/去重与候选关联、原attempt首次stop metadata及停止代次、原scope/key的handoff marker、audit/outbox。任一必需写失败则整体回滚，不存在“marker已成功但stop未保存”的合法中间态。

不可变handoff至少绑定原tenant/Agent/account/job/attempt/历史fencing、原操作scope/key/canonical digest、原拒绝裁决快照、合法停止事件/三元组及可信证据引用、真实原操作/启动来源，以及H1原attempt的公开源态/所有权、stop前后值、原版本与提交版本、实际版本增量和stop代次。该H1 stop提交快照不是H2采样当前态。保存足以恢复与复核的脱敏引用和摘要，不保存原始敏感请求、凭据、Cookie、任意页面内容；引用不得依赖随后已丢弃的scratch。拒绝裁决不是完整HTTP响应。证据来源、规范化、身份算法、保留与权限仍须精确Ready。

| 资源 | 首次合格交接提交 | 同一交接重放/只读查询 |
| --- | --- | --- |
| 不可变handoff与原key marker | 当前原scope/key/digest/裁决恰一份；marker指向该交接 | 返回原记录，不重算当前拒因 |
| stop事实身份 | 跨handoff和ADR-0024接收去重；既有事实沿用 | 0新增事实 |
| 合格候选关联 | 本次原scope/key/digest/裁决关联恰+1；已有完全相同关联为0 | 0；另一独立合格原请求只能追加其自身关联 |
| 原attempt.stop metadata/version | false→true时恰+1；已有stop时0且沿用既有代次 | 0；后续物化也不得再增一次 |
| 原attempt公开状态、关闭/首确认/历史响应 | 0 | 0 |
| job、所有step、普通ledger/watermark、业务receipt/artifact | 0；scratch中的started/failed/cancelled/cleanup均不落账 | 0 |
| account_lock/安全聚合/incident集、新holder、其他attempt | 0；不隔离、不释放、不换绑或推进token | 0 |
| lease、attempts_started/重试预算、新attempt、cancel_command | 0 | 0 |

原job.cancel_requested已存在时保留其命令和公开态；它不代替首次attempt.stop_required写入，不引入job.stop字段。首次stop同事务改变多个内部字段仍只使原attempt version+1；通知意图随首次stop持久保存，同一事实重复或关联追加不重复建立停止通知。已stop后发现新的可信事实可新增事实/交接，但不重置stop代次或再增attempt版本。

本分支不会在原请求事务内生成独立stop接收成功，更不生成普通业务receipt。停止在handoff提交时已持久；后续接收物化只是另一个明确可核对的持久阶段。handoff不是incident，不使账号version增加，不保证无在途副作用或新claim可用。

## 4. 原key marker、事实去重与不可变拒绝

原scope/key必须区分“已提交普通响应”“已提交handoff marker”“未见已提交结果/结果未知”。marker保存digest及handoff引用，不伪装为普通成功响应或已完整生成的拒绝HTTP响应；它仍占用原key，禁止同key请求重新进入普通投影。原key marker与同一原请求的普通提交互斥。

| 情境 | 恢复与去重语义 |
| --- | --- |
| 原key同digest命中已提交marker | 当前身份/历史归属后读取原handoff/原裁决和物化阶段；不重跑普通试算，不按现在stop/lease/state更换拒因 |
| 原key异digest命中marker | 保留幂等冲突和原marker，不覆盖交接、摘要或原裁决；本请求不能仅凭冲突生成新的合格前缀 |
| 原key已有确定普通响应、其他摘要marker或旧恢复索引 | 按原规则只读同摘要结果/保持异摘要冲突；本分支不能覆盖或新增自己的marker，也不能事后从缓存生成资格。若另有此前已核验的合格候选，只可按ADR-0024保存其独立候选关联；该旧路线仍有首次提交前间隙 |
| 新原key中同一可信stop事实再次形成独立合格拒收 | 复用事实身份；保存本请求独立handoff/候选关联/marker，不新增stop版本或重复停止通知 |
| 相同handoff被重试物化 | 接收记录/事实身份/关联恰一次；不覆盖先前不可变接收快照，不将新状态重算为原接收结果 |
| 同一事实已有ADR-0024接收 | 沿用既有事实和不可变接收；可追加本次合格handoff关联，不新造第二份事实接收，不重复置stop |

持有原reservation直到handoff/marker提交，意味着本次合格原scope/key不会再出现ADR-0024“普通回滚释放后异digest缓存抢先提交”的间隙。不得据此覆盖本次开始前已存在的缓存，或把ADR-0024历史候选关联/单key恢复索引规则改写为新保证。事实跨key去重与原scope/key单key索引是不同约束；不同合格原请求的候选关联可以多份，某个原key只能引用自己的immutable digest/decision。

之后物化普通拒绝cache时，只能从已保存裁决和原digest生成/关联；须核对原marker仍指向同一交接。缓存提交、marker关联至已生成响应的处理状态可单独原子推进，但不得删除原marker历史或覆盖其他确定响应。若出现本不应存在的marker/响应摘要或引用冲突，保留历史并升级核对，不猜测哪个响应正确。具体marker编码/唯一索引/冲突与查询wire仍是实现Ready门禁。

## 5. 接收物化、后台维护权限与工作代次

交接提交后，独立维护事务基于持久handoff物化ADR-0024范围的不可变接收及原请求恢复关联。H2接收描述**H1已经提交的stop处置**，不能重新执行停止或按H2当前态改写H1快照。须核验原tenant/历史绑定、持久stop记录和保存材料仍可信，并为发现源态矛盾而核对当前原attempt/持有者；该核对不是重新执行普通活动准入，也不要求原执行lease仍有效。不能拿历史快照向当前新holder施加停止。

| 物化时当前权威情况 | 可作出的处理 |
| --- | --- |
| 原attempt仍活动、同一正确holder/token，handoff stop仍存在 | 仅按H1 stop提交快照物化接收；attempt stop/version为0新增，不再执行首次stop |
| 原attempt其后合法关闭，历史可核验；账号可已有新holder | 仍按H1 stop提交快照物化接收，不能改成H2的already_closed结果；原结局、新holder及其账号状态全部0变化。当前closed/holder只由另行限权查询展示，不并入原接收快照 |
| 已有同一事实不可变接收 | 沿用原快照，补充缺失的合格关联/物化引用；不按当前态覆盖旧结果 |
| 原attempt仍active但holder/token已换、stop丢失、配对矛盾，或材料/绑定不可核验 | 保留已提交handoff/stop及原裁决，进入独立授权核对；不伪造接收、不修复新holder或清除屏障 |
| 新可信unknown或同结果可信矛盾 | 按ADR-0021当前限权风险路径处理；不能改原拒因、把风险降级或自动删除旧stop |

若同一事实在H1之前已有不可变ADR-0024接收，沿用那份原接收快照而不生成第二份；本handoff自身仍保存其H1快照，物化关联明确区分“所引用原事实接收”与“本次H1交接历史”。不得为了让两个时点看似一致而覆盖任一历史快照。

原执行lease到期本身不撤销已提交handoff的维护义务。物化不是普通执行、终结、清扫或租约延期，不借本交接取得任何此类资格。ADR-0024对历史已closed、新holder、既存可信incident/quarantine与源态矛盾的资源保护边界仍适用，但其T2首次stop接收的当前态裁决不用于重算本H1既存stop快照。并发incident后仍保留handoff历史，不降级风险、不为“修复”现状新增账号风险或更改生命周期。

后台worker每次须持有**当前有效、租户与操作范围受限的控制面服务维护权限**，只能完成已经提交的handoff义务。这是新内部路线，不是ADR-0024公共Agent认证的旁路，也不由原请求携带worker身份。原Agent凭据后来撤销，不单独抹去此前合法提交的交接或阻止受授权维护服务物化；同时原Agent已失去读取marker、缓存或查询结果的权限。H0/H1原来源/历史绑定和证据可核验性必须保留；证据或签发信任被撤销、绑定缺失时不得盲目物化，须保留已有stop/原裁决并独立授权升级。服务维护凭据失效亦不得继续推进。实际维护主体、策略、撤销与审计协议仍为Ready门禁。

交接的事实、原裁决、归属、digest和首次stop快照不可变；可变的只是受控处理元数据。内部初始pending仅表示尚待接收物化。finalized精确定义为“该handoff对应的不可变事实接收及候选恢复关联已经同一物化事务持久保存/引用”；**不表示普通拒绝cache或完整HTTP响应已提交**。cache完成与否须另行记录。授权核对/升级不得伪记finalized，不得把恢复失败替换成新的原拒因。

worker领取通过有界CAS取得内部处理代次；它不是Agent执行lease、fencing token或恢复动作许可。worker写入物化/finalized须在同事务核验自己仍持当前代次与维护权限；丢失代次的旧worker不能终结新worker工作或覆盖已保存快照。claim到期可由当前受权worker有界接管，不删除handoff/证据/stop，不重置事实身份或原裁决。次数、退避、claim时长、升级阈值、队列恢复与保留均须显式冻结，不编造默认生产值。

## 6. 崩溃、未知结果与真正终结

| 故障/观察点 | 允许结论与恢复 |
| --- | --- |
| handoff提交之前进程崩溃/事务回滚 | 无本次持久handoff/stop/marker保证；未提交scratch全部丢弃。Agent保持停止，沿原key有界核对/重传，不能声称从学到信号起零间隙 |
| 原事务提交结果未知 | 不认定成功或回滚；先按原scope/key/digest查询marker或普通响应，不能改key重跑普通行为；未见记录不证明从未执行或安全 |
| handoff/stop/marker已提交，worker尚未运行或通知丢失 | 原attempt新动作已由持久stop阻止；依marker恢复并由受权维护服务接管，不等独立stop再首次建屏障 |
| 物化事务失败/结果未知 | 已提交handoff/stop不撤销；按事实身份、关联与worker代次有界核对，不能重复增stop或伪记finalized |
| 接收已物化、普通拒绝cache未提交 | finalized只表示接收阶段；从原裁决恢复cache，不重跑普通投影，不称两阶段原子响应 |
| 拒绝cache已提交但响应丢失 | 当前身份/归属后只读原确定响应；保留handoff与接收历史，0生命周期/version变化 |
| worker/Agent权限撤销、证据不可核验或升级耗尽 | 不继续无授权处理；保留stop与原裁决，进入当前受权核对；不删除义务、解锁、清屏障或允许恢复执行 |

handoff先提交后，所有新普通动作必须在相同权威门禁看到stop，不能继续started/waiting/resumed。它不阻断本来合法的独立安全终结或风险报告；[ADR-0019](0019-attempt-event-and-retry-matrix.md) 的attempt.failed/uncertain仍要求自己的当前执行租约、原held/token、可信KNOWN/UNKNOWN及完整源态/安全条件，不需要先重发被拒step。active cancelled不能伪造KNOWN失败；lease过期不因handoff获得终结豁免。

随后合法终结先于worker物化时仍按第5节恢复H1 stop快照，不能改成already_closed接收或追改原结局、首确认、响应。complete(succeeded/cancelled)仍须全部适用步骤terminal等完整门禁；[ADR-0020](0020-terminal-attempt-confirmation.md) 同结局确认不证明步骤修复，[ADR-0022](0022-terminal-attempt-cleanup.md) 只允许已关闭且无active步骤的pending清扫。原被拒active步骤如何可信修复、在途结果接收、无独立终结事实和过期终结仍未闭合。stop不证明SAFE=SETTLED∧STOPPED∧IDLE，不证明浏览器停止、外部恰一次或账号可安全重试。

## 7. 锁序与竞争边界

原事务先预约原scope/key，再按ADR-0023稳定账号门禁 → 相关job（UUID稳定顺序）→ 相关attempt（UUID稳定顺序）→ 必需cancel_command/水位 → 发布顺序step → 必需receipt（UUID稳定顺序）。仅锁实际所需资源；缺少account_lock行不得跳过稳定账号门禁。事实去重、handoff、marker与处理元数据锁必须位于该统一逻辑后缀，不能因恢复查询先取旧attempt或marker而反向等待账号。精确索引、claim扫描、CAS、授权版本核验与数据库锁方案须在真实MySQL Ready明确并验证。

worker claim可在独立短事务中CAS领取；领取后不得持其claim行锁等待账号。真正物化在统一账号锁序内重读并核验当前worker代次，再保存接收/关联与finalized；失效worker不产生部分写入。原请求事务不等待worker、不等待另一个stop连接、不在持原reservation时反向请求独立key。普通拒绝cache另行事务须重验marker/digest与当前认证或维护权限。

同原key两个请求由reservation裁定：一个普通响应或一个handoff marker成功后，另一个只能按其摘要恢复/冲突，不能产生第二条普通分支。不同原key同事实在相同账号门禁和事实唯一性下复用事实，首次stop仅一次。取消、终结、incident、claim与交接使用相同资源门禁：先提交者决定后者重读快照，交接准入失效不得沿早期scratch提交；已提交交接后的合法终结/新holder不受旧worker反向干预。incident新增风险不得被已有stop或handoff吞掉。

## 8. 计划验收、证据层级与剩余Ready

独立合成矩阵须覆盖：完整结构/活动准入/账本先于语义前缀；failed与active cancelled双触发、pending/首项非法/非法项后/冲突缺口/可信启动缺失拒绝；全部普通计划只在scratch，接受与handoff互斥；提交边界lease/凭据/归属/held/fencing/incident变化与保守降级；首次/已有stop、取消命令、每资源零增量；handoff/marker/stop/fact/audit/outbox整体成功或回滚；同/异digest marker、跨key同事实、原key前置占位转旧路线、ADR-0024既有接收互通与不可变候选关联；原裁决不随当前态重算；物化保留H1快照与H2活动/closed/新holder/矛盾/新风险分开；Agent撤销与维护权限分离、证据信任撤销；worker claim到期、陈旧代次和处理中崩溃；finalized与cache独立；提交前/未知/提交后各崩溃点；真正终结和全部未Ready边界。

本ADR只是拟定规格；静态向量通过不证明数据库原子性、真实并发、可信证据安全、HTTP恢复或业务Red/Green，不等于完整AC、服务Ready、业务UAT或生产验收。独立核对结果由各自计划/报告记录，不在本ADR虚构已执行结果。

仍须冻结并以实际缺失行为Red、实现及独立Green/Review验证：精确wire/查询/错误优先级；marker/事实/关联身份与编码；真实启动/证据签发、撤销及保留；当前授权与提交边界协议；受限服务维护策略；worker claim/CAS/恢复预算；MySQL索引、唯一约束、锁序、死锁、事务/提交未知/崩溃/outbox演练；原被拒active步骤修复、在途结果与过期终结；完整complete；Agent/浏览器/商家UAT、Docker新构建及生产验收。提出的持久交接路线不代表这些门禁已闭合，完整42条AC/trace继续 `planned/not_run`。
