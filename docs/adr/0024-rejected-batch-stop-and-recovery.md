# ADR-0024：已拒批次的独立停止与拒绝恢复

状态：拟定；日期：2026-12-08。S3.7 仅为 M0 内部规格切片，独立静态核对结果单独记录；不表示业务批准、服务 Ready 或业务实现。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整42条 AC/trace 保持 `planned/not_run`。

## 1. 问题与最小范围

[ADR-0023](0023-step-service-state-linkage.md) 的活动步骤批次可能先合法试算step.failed或active step.cancelled，再因后项语义非法整体拒绝；普通全回滚也撤销前缀的停止元数据。若没有 [ADR-0021](0021-safety-incident-admission-and-recovery.md) 要求的可信新风险，不能伪造incident、账号quarantine或用户取消来保存停止。本 ADR 单独冻结这一已核验合法停止前缀的**独立stop接收与原拒绝恢复**。

目标仅为收紧原attempt的新动作资格，不部分接受原步骤事件、不关闭attempt/job、不释放锁、不清扫或授权后续执行。stop持久化不证明浏览器已停、无活动操作、结果已结清或可安全重试。本文不新增HTTP路径、DTO、错误码、客户端guard、公开状态、函数API、表迁移、依赖或基础设施；不修改旧ADR、src、OpenAPI、工作流Schema、示例或trace。

## 2. 候选停止前缀：原普通事务的必要条件

将原普通准入/候选前缀核验时点记为T1，将独立stop事务重读权威快照的时点记为T2；二者不能混作一个原子快照。本切片资格只能来自T1同时满足下列条件的原普通请求，不能从任意被拒材料提取一个failed字符串就阻止某个账号：

1. 原step-only完整1..100条请求的结构/大小/字段边界全部通过；原当前Agent身份、租户可见性与资源归属、活动job/attempt配对、有效执行租约、当前fencing、同属原attempt的held账号锁、无incident动作屏障等ADR-0023活动准入均已通过。
2. 整批账本三元组及连续序号检查通过；重放前缀已过滤，不重复投影。结构、事件冲突或缺口先失败时，本 ADR 不授予资格。
3. 按scratch顺序、源态、归属、逐事件证据试算，在**首个语义非法项之前**已存在合法step.failed，或从running/waiting_human到cancelled的合法active step.cancelled。首项即非法、非法项本身或其后任意材料、pending→cancelled清扫均不是本切片触发。
4. 服务还能独立核验与该停止事件、完整内容/三元组、原attempt/fencing、固定流程步骤、真实原操作/启动及原主体相绑定的可信执行证据。step.failed须为已知失败；active step.cancelled须有safe_stop_confirmed与result_known。客户端reason、retryable、时间、布尔值或任意制品引用不能替代该核验。

合法试算前缀可能包含本批新step.started，回滚后该started也从未成为已提交历史。此时必须额外独立核实真实原操作/启动来源与绑定；不能拿回滚scratch、未提交事件或Agent自报“曾启动”充当持久证据。缺少独立核验材料则不放行本切片，Agent保持停止并由另行授权渠道核对，不能声称控制面已持久停止。

以上只是服务内候选事实和拒绝裁决，不是已提交事件、停止资格或成功结果。独立事务须重新核验，不能复用回滚前的授权快照。已缓存同body或异body的普通请求本身不重跑前缀，也不自动产生T1候选资格；只有此前已合法核验的context才能进入本切片，包含原回滚释放后另一个同key异body缓存抢先提交的竞争。完整结构失败、冲突/缺口先失败、无合法停止前缀、独立来源缺失或其他不在本范围的拒绝，继续保持明确门禁；本 ADR 不声称覆盖所有无效请求。

可信新unknown/副作用风险或同一结果的可信矛盾，须按ADR-0021独立核验风险，不能降级为known-stop以避免隔离。沿ADR-0023，同结果unknown_result与known_failure、step_success_verified、result_known任一同真不能任选分支；safe_stop_confirmed单独与未知并存不证明结果已知。仅客户端矛盾声明也不能自动成为可隔离他人的可信风险。

## 3. 独立stop接收资格与当前原attempt

每次stop接收、重传、同key缓存读取和查询，均先核验**当前**有效Agent认证、用途、租户可见性及原tenant/Agent/account/job/attempt/历史fencing归属，再核验第2节可信材料和原候选前缀/拒绝请求关联。吊销凭据不能借旧缓存绕过；同Agent轮换后的有效凭据可代表原主体。用户Token、其他Agent/tenant、自报身份、当前账号的新token均不能替代原绑定。

这一限权资格允许原执行租约在原普通回滚后已到期；历史token仅核验原绑定，不据此取得当前执行资格。它只允许登记本范围stop与读取本主体接收结果，不放宽heartbeat、普通events、records、artifacts、cancel-observed、claim、complete、清扫或ADR-0019的终结请求门禁。凭据撤销、原绑定/材料不可核验或源态矛盾时拒绝并走独立当前授权核对，不能换身份绕过。T2须重新当前认证、原历史归属与可信T1 context关联，但不将T1的普通租约/序号准入按T2重跑：例如合法attempt终结可能已消费T1原拟用序号，仍只按当前closed登记，不重算原拒因、不补原step或覆盖新账本。

| 独立事务锁内当前原attempt | 处置 | 允许生命周期变化 |
| --- | --- | --- |
| running/waiting_human，job配对合法，仍为同一原attempt/account/token活动所有权绑定（held，或已核实存在既有incident屏障及其依据、保留同一绑定的quarantine），stop_required=false | 保存接收并首次置原attempt.stop_required；建立或沿用服务权威停止代次 | 仅该attempt内部metadata与version恰+1 |
| 相同活动配对/同一活动所有权绑定，stop_required=true | 保存或去重接收；沿用已有stop/代次 | 所有生命周期/version为0 |
| 原attempt已closed/retired，历史归属和原结局可核验 | 只保存不可变already_closed接收快照，不改旧终态、确认或响应 | 所有生命周期/version为0 |
| 原attempt仍active，但原所有权绑定已释放/换为另一持有者或token，或job配对不一致 | 源态矛盾，拒绝并授权核对 | 0；不为修补矛盾自动隔离账号或修改新holder |
| 未进入本次合法步骤执行上下文的leased等其他源态，或绑定不可核验 | 不由本资格放行 | 0 |

活动非取消配对仅running/running、waiting_human/waiting_human；取消配对为job.cancel_requested与原running/waiting_human attempt。窗口中租约过期不使仍被权威记录为同一活动持有者的attempt自动获得新权限，也不阻止仅stop的单向收紧；过期终结仍走后续既有保守扫描/风险核对门禁。本 ADR 不改变租约、token或账号锁。

cancel_command已存在时，首次attempt.stop_required=false→true仍仅使原attempt version+1；保留用户取消命令与原公开源态，不补造新取消、观察回执或job.stop字段。T1必须held且无incident；T2若其后ADR-0021已隔离，但仍保留同一原attempt/token所有权绑定且公开job/attempt配对合法，仍可登记known-stop并首次置自身stop字段，不能因并发incident吞掉已核验停止信号。此时账号/已有风险集/incident动作屏障及其版本全部0变化，已有屏障不等于stop_required字段，也不证明SAFE；独立接收不降级风险、不解除屏障，T2可信新增风险/同结果矛盾仍优先按ADR-0021。

上述quarantine例外必须核实既存incident屏障及其依据；仅见quarantined标签、缺少该可信既有依据时属于源态矛盾，拒绝并授权核对，不能将任意quarantine自动视为合格停止源态。

账号当前已有新job/attempt持有者时，只接受“原attempt已closed/retired”的可解释快照，并只登记历史接收；当前持有者、当前job、账号锁/安全风险集均不变化。retired仅描述已经权威关闭、没有活动资格的历史attempt，不是新attempt状态；不能把仍active但换holder的矛盾快照称作retired放行。旧安全停止材料不授予停止或隔离新holder的权力；若出现真正新风险，另按ADR-0021核验，不借本报告下结论。already_closed是接收结果符号，不是新公开attempt状态，也不证明该账号当前可用。

## 4. 两事务边界、持久记录和版本

原普通事务须先全部回滚，释放原操作scope的key reservation及account/job/attempt/水位/step等锁，保留的只能是待重新核验的候选材料。随后以独立stop操作scope预约key，重新当前认证/归属、核实第2节前缀与可信证据，在账号门禁内重读当前原attempt。不能持原key等待另一个连接的stop提交，不复用原普通幂等行存stop结果。

独立事务必须将下列内容同事务提交：不可变stop接收结果、事实身份去重、原操作scope/key/规范化请求摘要及原拒绝裁决恢复关联、所需attempt.stop首写、审计与outbox。恢复关联保存回滚前已确定的原拒绝裁决快照；若有既存确定响应则引用其不可变记录。它不保存完整原始敏感请求，也不声称拒绝快照已是完整HTTP响应。具体编码、规范化及存储方案在实现Ready冻结。

必须区分接收记录下的不可变**候选关联追加**与原scope/key的**单key恢复索引**。T1已合法核验的本次候选，即使T2发现另一个不同摘要请求已抢占同key普通cache或旧拒绝关联，也须在独立stop接收事务内保存本次原scope/key/canonical digest/拒绝decision快照的候选关联；可标记原key摘要冲突、无该原cache恢复权，但不能丢弃当前快照或覆盖旧关联/cache。新增独立事实的接收记录保存本次关联；同一事实已有接收时，可在该既有接收下追加另一合格context的关联，仍与本次独立stop接收结果同事务原子提交。

| 资源 | 新可信stop事实首次登记 | 相同事实重放/查询 |
| --- | --- | --- |
| stop接收记录/事实身份 | 恰一份接收与不可变结果；可关联原拒绝请求 | 返回原记录，不重复登记事实 |
| 接收记录下候选关联 | 本次合格context的不可变scope/key/digest/decision关联恰+1；已有完全相同关联则0 | 另一合格context首次关联+1，已存在相同关联或纯查询为0；不新增事实接收记录 |
| 原scope/key单key恢复索引 | 仅未占用且满足摘要/权限条件时可首次新增；同key不同digest已占用时0 | 不因候选关联追加而必然新增，不覆盖已存在的其他digest索引或cache |
| 原活动attempt.stop metadata/version | 仅stop false→true时恰+1；已有stop为0 | 0 |
| 已closed/retired原attempt、终结/确认/历史响应 | 0 | 0 |
| job、所有step、普通ledger/watermark、receipt/artifact | 0；不保存已回滚的failed/cancelled/started或其他事件 | 0 |
| account_lock/安全聚合、incident集、当前新holder/其他attempt | 0；不quarantine、不释放或重绑、不建立账号屏障 | 0 |
| token、lease、attempts_started/预算、新attempt、cancel_command | 0 | 0 |

首写stop不因本次关联多个字段重复增加attempt版本，已有停止代次不重置；同一事实重复不新增停止通知。新的可信stop事实遇已有stop时可登记新的接收，但不再增原attempt版本或重复建立停止。任何必需持久写失败则该独立事务整体回滚，不留下“接收成功但stop未保存”或未保存响应。

本 ADR 的stop不是incident，不纳入账号未解决风险集，不使account version增加，也不伪造step.failed/cancelled已提交。stop接收成功仅说明本范围原attempt动作资格已收紧，或权威已关闭无需再置位；不能据此认为相关操作SAFE、无未决副作用或当前账号可领取。

## 5. key、事实身份与拒绝恢复

传输key按tenant、当前认证主体、独立stop操作scope隔离，不能与原events/complete key混用。stop事实身份由服务核实的原tenant/account/attempt/历史token、执行/启动来源、步骤/停止种类、稳定观察标识与证据摘要绑定；它不等于原批key或整批摘要。相同可信事实在不同key/拒绝请求中出现仍只登记一次；Agent不能任意换event ID/摘要使未经核验声明成为新事实。相同事实对应另一个独立合格T1原拒绝请求时，按第4节追加该context的不可变候选关联，接收记录与attempt版本均不增加；即使同scope/key不同digest已有恢复索引或缓存，本次合格候选快照也必须保存，但没有覆盖旧索引/cache的权限。新独立事实也必须有自己的合格context；独立接收不冒充原key的拒绝恢复权限，查询须区分所询digest与当前原key的摘要冲突。精确身份算法、唯一索引、关联集合、规范化和保留在实际Ready冻结。

| 情境 | 结果 |
| --- | --- |
| 独立stop同key同内容已提交 | 当前认证/历史归属后只读原接收快照，不再次置stop或增版本 |
| 独立stop scope同key异内容 | 保留旧stop传输缓存及幂等冲突，不覆写其摘要或响应；具有合格T1 context的新可信事实及候选关联仍按独立接收规则原子保存，仅经另行限权查询恢复，不冒充冲突key的原响应。原events scope摘要竞争另行判断，精确wire与恢复关联方式仍须实现Ready |
| 新key同一可信事实 | 返回同一事实接收快照；生命周期/version零变化；另一个合格原请求可新增不可变恢复关联，不重新计算当前处置来覆盖原结果 |
| 新可信事实，原attempt已有stop或已closed | 只按第3/4节登记相应接收，不改生命周期历史或新holder |
| 已有普通原key缓存/拒绝恢复索引，或回滚释放后不同摘要请求抢先提交 | 保留原cache/索引；本次合格候选scope/key/digest/decision快照仍须在stop接收事务内追加保存，可标摘要冲突/无原cache恢复权；stop单独查询，不塞入/覆盖原响应，不借新stop状态重算原拒因 |

stop提交后，重传恢复须**先查已保存关联**，不得重新执行原普通试算、按现在的stop/lease/fencing/步骤状态重算原拒因，或把原拒绝改成新原因。原拒绝cache作为另一个事务写入；若原scope/key仍未被占用且摘要匹配，可按保存裁决恢复拒绝响应，仍须重验当前身份/归属和原key。若已有同key同摘要确定响应则只读它；同key异内容已先提交则维持冲突，不能覆盖。stop接收快照/关联和普通响应各按其权限恢复，不把两者说成同一个已原子完成的响应。

独立stop传输key冲突也不能产生T1候选资格；冲突key的reservation与锁须先释放，不能持它等待另一连接接收。原events单key恢复索引是否可建立独立判断，不从stop传输key冲突推导。

不可变接收快照描述当时原attempt的stop或already_closed处置，不是查询时当前状态、最新水位或账号安全视图。只读查询可另行返回可见的当前事实，但须与原快照区分；查询不采样为新确认、不写普通事件、不续租、不赋新资格或解除任何屏障。材料/绑定被清理而不可核验时不得猜测归属；证据、去重与恢复关联保留须与DEC-007b及审计政策一起冻结。

## 6. 提交顺序、故障与锁序

已核实本范围停止事实时，stop独立事务提交前，不允许返回表达“该停止请求的业务拒绝已确定完成”的承诺而掩盖尚未持久停止。普通业务事件始终未接受；stop提交后也不暗示原failed/cancelled部分落账。实际HTTP组合响应、错误优先级、接收/查询字段继续实现Ready，不新增状态码。

| 崩溃/观察点 | 可作出的结论与恢复 |
| --- | --- |
| 普通回滚后、stop提交前崩溃 | 无本次持久stop/接收/原拒因承诺；Agent停止并有界重传/核对。两事务不原子，跨间隙持久handoff仍须后续合同，不能宣称此时已由服务阻止动作 |
| stop事务失败/回滚、处理中或提交未知 | 不缓存stop成功或返回确定停止；保持停止并沿原key有界核对/授权升级，不把未知当作已回滚或已提交 |
| stop提交后、普通拒绝cache之前崩溃 | 接收、stop及原拒绝裁决恢复关联已同事务保存；先查关联，再按第5节恢复，不重算拒因 |
| 普通拒绝cache已保存、响应丢失 | 当前认证/归属后只读原key原响应，stop结果另按独立scope查询；不再增版本 |
| 权威查询未见记录 | 仅说明查询当时无已提交接收，不证明未执行、安全、已停止或可以继续；保持停止并按原材料重传或授权核对 |

stop独立事务沿稳定账号门禁→相关job（UUID稳定顺序）→相关attempt（UUID稳定顺序）→必要cancel_command/水位/发布顺序step/receipt的统一后缀锁序；有独立key时先预约该scope的key。只锁实际所需资源，缺少account_lock行不能跳过稳定账号门禁；不得持旧attempt反向等待账号，原普通锁必须先释放。精确索引/行位置、去重锁、CAS、死锁及有界重试仍为真实MySQL门禁。

并发正常终结先提交时，stop锁内重读只登记already_closed，不覆写终结/确认；stop先提交时，随后受理普通动作必须看到停止，不能继续started/waiting/resumed。新claim不得越过原held或任何quarantine；若先前合法终结已让新holder存在，旧stop只登记历史，不反向干预新holder。incident并发仍按ADR-0021处理可信新风险和当前持有者，本ADR不删除或替代风险处置。查询/通知丢失不撤销已提交stop，通知本身不证明浏览器已停。

## 7. 停止后真正终结的权限边界

持久stop不阻断独立安全终结和风险报告；但不授予这些操作的新权限。按 [ADR-0019](0019-attempt-event-and-retry-matrix.md)，独立attempt.failed/attempt.uncertain的新key仍须当前有效执行租约、原held/token、源态/归属和各自独立可信KNOWN/UNKNOWN等全部前提。SAFE仍须SETTLED/STOPPED/IDLE另行核对，不能由step.failed、stop接收或active step.cancelled推导。已停止waiting_human来源不先伪回running以获得重排；取消态仍保留相应约束。

真正终结不要求先补交已拒step事件，也不把被拒步骤改成terminal；ADR-0019可在保留原step历史的同时关闭原attempt。active step.cancelled不是KNOWN失败，不能为了终结凭空发送attempt.failed；若确有独立失败/未知证据，则依其自身合同核验。原lease已过期时，本stop资格不能用来绕过attempt终结门禁，按另行冻结的扫描/授权核对处理。

complete(succeeded/cancelled)仍核验全部适用步骤terminal、结果/安全停止、receipt与完整证据及既有job源态；无用户取消不补造cancel命令或running→cancelled边。[ADR-0022](0022-terminal-attempt-cleanup.md) 仅已关闭且无active步骤的pending清扫，不修复已回滚而仍running/waiting_human的步骤。已终结同结局确认按ADR-0020不要求全步骤terminal，也不证明这些步骤已修复。

因此本 ADR 不声称单stop能闭合全部终结路径：未提交active步骤的可信修复/在途结果接收、没有独立KNOWN/UNKNOWN时的终结、过期终结及跨回滚间隙handoff仍是明确服务Ready门禁。新可信风险始终沿ADR-0021，不因已stop、已关闭、确认封账或恢复缓存而丢弃。

## 8. 计划核对与剩余门禁

补充固定反例：T2 quarantine缺少已核实既存incident依据时不得放行；独立stop传输key冲突与原events摘要竞争分开，前者不覆写旧stop响应、不生成候选，已合格事实及候选关联仍可保存并限权查询。

独立合成矩阵须核对：T1原完整结构/活动准入/序号全部通过及首语义非法前停止前缀，与T2独立stop当前快照分开；failed与activecancelled触发、pending清扫/首项非法/后项材料/结构/冲突/缺口不授权；本批started的额外真实启动证据；当前认证/轮换/吊销先于缓存与历史绑定；原lease后来过期仅stop、active正确配对首次/已有stop、取消命令、已closed已消费原序号与新holder、active错holder拒绝；独立stop/version及全部其他资源零增量；两事务释放/重取、事实跨key去重但新增合格拒绝恢复关联、同key异内容及digest冲突不覆写、已缓存请求不重新生成候选、cache竞争/不可变拒因；四类崩溃点与未见记录；独立终结不补步骤但仍要求当前租约/可信证据，activecancelled不伪KNOWN；风险不降级及未Ready边界。

本轮仅内部规格及合成静态核对，不称业务Red/Green、真实并发/崩溃通过、完整AC通过或生产验收。可信证据/资格签发验证撤销、精确wire/查询/错误顺序、原请求规范化与拒绝恢复编码、事实身份/保留/请求和退避升级预算、持久handoff、未提交active步骤修复/过期终结、完整complete服务、MySQL索引/CAS/事务/并发/崩溃/outbox、Agent/浏览器/商家UAT、Docker新构建与生产验收继续 `planned/not_run`。未来相应实现仍须独立精确Ready、实际缺失行为Red、实现及独立Green/Review。
