# ADR-0023：成功活动步骤批次的联动与回滚边界

状态：拟定；日期：2026-12-08。S3.6 仅冻结 M0 内部目标矩阵，待独立规格核对；不表示业务批准、完整服务 Ready 或实现。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-HUM-001、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整42条 AC/trace 保持 `planned/not_run`。

## 1. 范围与终结权

[ADR-0011](0011-step-event-projection.md)/[ADR-0014](0014-step-batch-projection.md) 仅给步骤纯计划；[ADR-0019](0019-attempt-event-and-retry-matrix.md) 仅细化 attempt 事件。本 ADR 冻结七类 step 事件到 job、attempt、账号锁的内部联动与同批试算，不新增 wire 路径、DTO、错误码、客户端事实字段、公开状态、函数API、表迁移、依赖或基础设施，不修改 src、OpenAPI、工作流 Schema、示例、既有 ADR 或 trace。

终结权保持 [ADR-0012](0012-execution-lifecycle-decisions.md) 已选方向：`step.uncertain` 在接受事务中立即关闭 attempt 并使 job uncertain、账号 quarantined；`step.failed` 只记录步骤已知失败及停止屏障，**不直接关闭 attempt、不使 job failed/queued、不释放账号**。之后独立 `attempt.failed`/`attempt.uncertain` 按 ADR-0019 关闭并收敛，不需要重复发送相同 step.failed。此项保留既有 `step.failed → attempt.failed` 历史的可解释性；不得把 step 的失败与 attempt 的终结合为两个竞争写入者。

`step.succeeded` 不终结整个 attempt/job；`step.cancelled` 也只记录该步骤终态与停止，不直接终结 attempt/job。succeeded/cancelled 仍由独立 complete 在其全部条件通过后终结。无用户取消的 active step.cancelled 不补造 cancel_command，也不新增 running/waiting_human→cancelled 的 job 边，不放宽 complete(cancelled) 的既有 cancel_requested 门禁。完整 complete 服务证据和恢复合同继续独立 Ready。

## 2. 活动普通批次的权威输入与准入

所有事实均由服务核验，绑定当前认证 tenant/Agent/account/job/attempt/fencing、固定发布流程、事件三元组/完整内容、步骤启动记录和适用停止代次；客户端时间、reason、retryable、URL、制品ID或布尔字段不授予事实。资格签发/验证、摘要规范化及资源限制仍待实现 Ready。

| 输入/门禁 | 精确子范围 |
| --- | --- |
| 原始请求 | 沿 ADR-0015：完整结构合法的1..100条 step-only 事件，禁止混 attempt、拆批、排序、部分接收；全批结构在历史重放过滤前检查 |
| 当前主体 | 每次请求、同 key 缓存重放及查询均核验当前有效 Agent 认证、租户可见性、原资源归属与历史主体/token绑定；吊销不能借缓存读结果 |
| 新 key 活动资格 | 当前有效执行租约、当前 fencing 与 held 账号锁同属该 attempt，无 quarantine、未解决安全风险或 incident 动作屏障；未终结、未确认/封账 |
| job/attempt 源态 | 非取消仅 `(running,running)`、`(waiting_human,waiting_human)`；取消为 `job=cancel_requested`、`attempt=running或waiting_human`。leased/leased、错配、终结或 uncertain 均不属于活动普通批次 |
| 已开始历史 | 唯一 attempt.started 已在独立请求确认；权威连续水位至少1，步骤历史可解释当前状态。不能补造 started 或把普通 step 请求当 first-event 开始 |
| 全流程快照 | 固定发布顺序1..100步、唯一ID、非负版本、至多一个 active；完整布局沿 ADR-0014，并检查与当前 job/attempt 人工等待及停止记录相容 |
| 停止事实 | 持久 `attempt.stop_required` 或 `job=cancel_requested` 任一成立即 effective_stop；stop与停止代次由服务保存，不能因新请求、成功、清扫或重放清除 |

未停止的 waiting_human attempt 必须有唯一 waiting_human 当前步骤；未停止 running attempt 不得有 waiting_human 当前步骤。已停止的 running/waiting_human attempt 允许对应步骤已 failed/cancelled、没有 active 而仍有 pending 后缀；这是等待权威终结的真实中间记录，不能为了匹配步骤布局把 waiting_human attempt/job改回 running。取消状态保留原 attempt 状态/步骤来源。仅由取消命令触发effective_stop而attempt.stop_required尚为false时，停止上下文取服务端cancel_command的原主体/attempt/fencing绑定；不从客户端自报代次，也不为了记录在途成功而伪增attempt版本，精确代次存储/签发仍待实现Ready。

新 key 先重验活动准入，再按 ADR-0009 比较历史三元组；已确认前缀只过滤不再投影，冲突优先缺口，不能以“全为历史”绕过租约/隔离门禁。全部原始结构/摘要/事件/证据绑定检查通过后，在私有快照逐事件试算；不循环旧纯函数并逐条写库。已提交同 key 同内容只读原响应、异内容保持幂等冲突，当前认证/历史绑定先于缓存；缓存不复活租约、不采样新水位或授权动作。

已关闭 failed/uncertain 的独立新请求不使用本节活动资格；只允许另行 [ADR-0022](0022-terminal-attempt-cleanup.md) 的有限清扫准入或 [ADR-0020](0020-terminal-attempt-confirmation.md) 的同结局确认。已有 incident/quarantine 下普通活动批次拒绝不吞风险，可信材料沿 [ADR-0021](0021-safety-incident-admission-and-recovery.md) 限权登记。

## 3. 七类事件的逐项联动

始终根据**当前 scratch**的唯一 active/最早 pending 判断顺序与源态，不复用入批时 current-step 事实。每项须核对该事件内容、三元组、步骤归属及其独立可信事实。有效停止后禁止 started/waiting_human/resumed；唯一在途结果只允许当前 active 的一条终态，随后只能授权 pending 清扫。waiting_human 不可直接 succeeded，取消后也不能通过 resumed绕过此限制。

| 事件 | 步骤源态→目标及必需事实 | job/attempt/账号联动 |
| --- | --- | --- |
| `step.started` | 无active、前序全succeeded、最早pending→running；step_start_allowed，且未effective_stop | job/attempt保持running；锁held不变，不隐含新租约/操作授权 |
| `step.waiting_human` | 当前running→waiting_human；human_wait_defined且未停止/取消 | job running→waiting_human；attempt running→waiting_human；held锁/租约保持，不暂停到期 |
| `step.resumed` | 当前waiting_human→running；human_probe_passed且未停止/取消 | job waiting_human→running；attempt waiting_human→running；held锁/租约保持 |
| `step.succeeded` | 当前running→succeeded；step_success_verified；已停止时额外核验唯一在途结果资格 | job/attempt公开状态及held锁不变；取消命令和effective_stop不清除，最后一步成功也仍须complete |
| `step.failed` | 当前running/waiting_human→failed；known_failure；已停止时额外核验唯一在途结果资格 | 仅首次置attempt.stop_required及停止代次；job/attempt公开源态不变，账号仍held，不创建终结资格、不重排 |
| `step.uncertain` | 当前running/waiting_human→uncertain；unknown_result；已停止时额外核验唯一在途结果资格 | 同事务attempt→uncertain并关闭、job→uncertain、账号held→quarantined；保留历史绑定，建立/保留stop，保存原终结与确认/清扫资格状态 |
| `step.cancelled`（active） | 当前running/waiting_human→cancelled；safe_stop_confirmed与result_known；已停止时额外核验唯一在途结果资格 | 与step.failed同样只首次置attempt.stop；job/attempt公开源态及held锁不变，不造取消命令、不终结整体 |
| `step.cancelled`（pending清扫） | 无active、effective_stop、最早pending→cancelled；逐事件cleanup_authorized，绑定当前请求/attempt/停止代次 | 不改变job/attempt公开态或既有stop/资格/version，不改变held或quarantined锁；按第4节区分活动停止与本批关闭后后缀 |

表中事实是内部服务核验结果，不是新 Agent guard。对绑定同一事件结果的事实，`unknown_result=True` 与 `known_failure`、`step_success_verified`、`result_known` 任一为True同时成立时，属于矛盾输入，普通批次必须拒绝，不能任选有利分支；`safe_stop_confirmed=True` 单独可与unknown_result并存，因为已停止不证明结果已知。step.failed的已知步骤失败不证明SAFE；在后续独立 attempt.failed 时，仍须核验 ADR-0019 的 SETTLED/STOPPED/IDLE、重试策略/预算和当时真实源态。step.failed 从waiting_human发生后不能先回running借 AF-RUNNING-RETRY重排；取消源态同样不直达queued。旧attempt停止不阻断该安全终结路径，但不恢复任何执行动作。

job.cancel_requested对普通步骤成功/失败/取消/清扫粘滞；waiting/resumed本身被取消门禁拒绝，不能将其改回running。已批准step.uncertain须使cancel_requested→uncertain，后续独立attempt.failed/uncertain按ADR-0019收敛也可结束取消状态；“粘滞”不代表拒绝安全终结。

step.uncertain关闭时，保存原 `(attempt,job,lock)=(uncertain,uncertain,quarantined)` 终结快照及原未知证据，供ADR-0020同结局确认；确认/清扫窗口缺省非法只能禁用未来对应资格，不阻止本次关闭或隔离。接收该事件不清扫其他步骤、不新增receipt、不覆盖已提交业务数据，也不授调和/解除隔离权限。

## 4. 停止后后缀、同批关闭与下一请求

普通活动批次内step.failed或active step.cancelled使effective_stop粘滞后，当前步骤已terminal，后缀只能按发布顺序清扫最早pending的任意非空前缀；每项需要独立cleanup事实。attempt仍活动、锁仍held、租约不延长。同批不允许再次started、waiting/resumed、重写terminal或混attempt事件。后续独立step批次若仍符合第2节当前有效活动准入，也只能按相同停止/清扫规则记账；必须重做held绑定、有效租约、无incident屏障等活动准入并取得新的逐项可信cleanup授权，不继承上一批事务资格，也不能借ADR-0022取得资格（旧attempt尚未关闭）。

step.uncertain在批次中间关闭attempt后，本次已通过活动准入的**同一完整请求**可继续清扫其pending后缀。此处使用只在该事务scratch内成立的清扫后缀资格：绑定原认证主体、固定完整请求/key/摘要、attempt/fencing、刚建立的关闭/停止代次和逐事件cleanup事实；只覆盖剩余原批次，受既有1..100条完整批次上限与当前事务约束。它不转移、不续期、不生成长期凭证、不跨事务授予新写入，不能每项重跑“新请求的attempt已关闭/账号隔离”门禁而把已授权的原批后缀误拒绝。

该事务内资格由本 ADR 单独定义，**不由 ADR-0022 的独立窗口配置授予**。ADR-0022要求“关闭已经提交”才能接受另一个终结后新请求；此处关闭与后缀尚在同一个待提交普通事务里。确认/清扫窗口缺省或禁用时，本次可信unknown仍立即关闭，合法事务内pending后缀也不因此失去本次资格；不得反向把这一规则用于下一新key请求。

原批重传不携带可延续资格：若已提交同key同内容，只读原响应；若未提交，重新按**当时权威状态**执行请求准入，不相信旧scratch。重新发起新key也必须重新准入；关闭已提交之后，只能按ADR-0022的独立有限资格受理新的清扫（窗口禁用则拒绝）。任何独立请求均不得借本事务内资格接收已终结attempt的在途终态。

未知后只有pending清扫，不再有另一个active；不能再追加step.failed/uncertain/succeeded/cancelled active终态。之后发现可信在途结果、未知副作用或证据矛盾走ADR-0021，不改原结局。首确认封账后新普通事件全部拒绝；同key已提交只读响应及限权风险登记仍各按原合同。

## 5. 每事件版本、账本与全批原子性

以下仅覆盖**新增**step事件；历史前缀不重新投影。每个新增事件使对应step version恰+1、账本追加1且连续水位+1。job、attempt、account_lock各自只有该事件实际改变其权威字段时version恰+1，同事件同资源多个字段变化只增一次；跨多个事件累计，不因批末状态回到入批状态就抵销。

| 新事件 | job version | attempt version | account_lock version |
| --- | --- | --- | --- |
| started、普通succeeded | 0 | 0 | 0 |
| waiting_human | +1 | +1 | 0 |
| resumed | +1 | +1 | 0 |
| failed或active cancelled | 0 | stop metadata首次false→true时+1，已有stop时0 | 0 |
| uncertain | +1 | +1（结局/关闭/stop/资格状态等同事件只计一次） | +1（held→quarantined并保存原绑定处置） |
| pending cancelled清扫 | 0 | 0（含本批已关闭后的清扫） | 0 |

本 ADR 将新增持久停止字段仅置于旧attempt，不另给job发明stop字段。job.cancel_requested本身已是持久停止命令；取消下在途succeeded保留该命令，不仅因为pure planner返回stop意图就制造额外job/attempt版本。failed/active cancelled仍保存attempt.stop_required，首次写+1；stop代次已存在时沿用，不反复分配新代次。uncertain同事件改变stop与公开结局也只使attempt+1。

例如一批同一步waiting→resumed→succeeded：step累计+3、job/attempt各+2，锁0，水位+3。另一批failed→两项pending清扫：step各+1、attempt仅首次stop+1、job/锁0、水位+3。unknown→两项清扫：job/attempt/锁各+1、三步各+1、水位+3；unknown后清扫不再增加旧attempt版本，与ADR-0022一致。

所有普通状态/stop/资格状态、事件与水位、步骤版本、请求摘要/不可变响应、audit/outbox同事务提交；任一后项结构、绑定、序号、证据、源态/顺序或资格非法，整个新增后缀的普通变更全部回滚，包含前面已试算的unknown传播和停止。零普通变更不表示安全风险不存在。可信unknown/风险须按ADR-0021先释放普通事务/key/全部锁，再独立安全提交，不能部分接受原批、消费普通序号或凭任意data隔离账号。

仅known failed/cancelled停止但后项非法时，若没有ADR-0021要求的可信新风险，不能伪造incident来声称服务已持久停止；独立拒绝后持久停止屏障/恢复合同仍为明确未Ready门禁。Agent立即停动作不证明控制面屏障已落地。此缺口不以“全批回滚”或“走incident”隐藏，也不允许完整服务接入。

## 6. 锁序、竞争和恢复

沿ADR-0017/0019/0021/0022：先预约本操作scope的key，账号稳定门禁在先，再按实际资源 `account_lock → job → attempt → cancel_command → event_watermark → step rows（发布顺序）→ receipt rows（UUID稳定顺序）`，锁内重验身份/归属/版本/租约、取消、风险、源态和步骤历史。缺少account_lock行也不能跳过稳定账号门禁；不能持旧attempt反向等待账号。精确行位置、索引、CAS、死锁与有界重试仍待真实MySQL Ready。

取消先提交：新started/waiting/resumed拒绝，在途已知终态可按证据记录，job不恢复running；步骤批先提交：取消随后按最新权威状态登记，不抹已提交事件。成功步骤水位不独立证明整任务先于取消观察完成；complete(succeeded)仍按ADR-0017的观察回执、水位与完整证据。

完整步骤批与complete共用旧attempt/水位锁：批先提交则complete核对新水位；首确认先提交则新key普通批拒绝。unknown关闭后只有ADR-0020同结局确认；后续授权调和不改写原attempt或原响应。incident先提交使普通活动准入关闭，可信材料仍有独立安全通道；批先提交不阻止随后新风险屏障。新claim不能越过held/quarantined账号，stop-only步骤失败不释放锁或消费预算，unknown禁止claim。

响应丢失/处理中/提交未知/数据库回滚/查询未见记录时，Agent保持停止、按原key同内容有界重传或授权查询，不删unknown、换序、拆批继续动作。查询只读，不续租、不创建资格、不采样取消水位或确认、不解隔离。不可变响应只表达原批次当时的接收，不保证当前锁、最新水位、全部步骤已terminal、浏览器已停或外部结果结清。真实HTTP恢复形状、规范化/保留、窗口/预算/升级仍单列冻结，不编造默认业务值。

## 7. 计划核对与未Ready边界

独立合成矩阵须覆盖七类型×合法/非法step源态、活动配对/leased与错配、开始历史、取消粘滞与唯一在途结果、waiting/resumed同步及取消拒绝、waiting失败不伪回running、stepfailed stop-only后独立attempt终结、无取消active cancelled不造命令、stepunknown立即传播/关闭、同一事件结果的unknown_result与known_failure/step_success_verified/result_known任一同真均拒绝而safe_stop_confirmed单独与unknown并存不作矛盾、窗口禁用不阻关闭/同批后缀、内批后缀与独立ADR-0022请求区分、全历史/前缀重放、冲突优先缺口、首中末非法全批回滚、每事件累计版本、取消/complete/incident/claim竞争、丢响应/未知/未见记录，以及不能把普通回滚伪称持久安全屏障。

本轮仅静态核对内部矩阵，不称业务 Red/Green、完整AC通过或服务 Ready。可信事实与资格签发/验证/撤销、拒绝后独立停止屏障、完整complete证据/窗口/存储、终结后在途结果服务接收、幂等规范化与保留、HTTP/查询/精确错误顺序、授权调和、claim响应丢失关联、deadline/检查点/receipt预算、真实MySQL并发/CAS/事务崩溃/outbox、Agent/浏览器/商家UAT、Docker新构建及生产验收继续 `planned/not_run`。相应实现仍须独立精确Ready、观察目标缺失行为Red、实现并独立Green/Review。
