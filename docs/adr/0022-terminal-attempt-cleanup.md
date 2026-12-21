# ADR-0022：已终结 attempt 的受限步骤清扫

状态：拟定；日期：2026-12-08。S3.5d 仅为 M0 内部规格切片，待独立规格核对；不代表业务批准、服务 Ready 或行为实现。主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整42条 AC/trace 保持 `planned/not_run`。

## 1. 最小范围与既有合同

[ADR-0019](0019-attempt-event-and-retry-matrix.md) 的 failed/uncertain 关闭事务保留步骤真实记录；[ADR-0020](0020-terminal-attempt-confirmation.md) 首次同结局 complete 只确认历史结局并封闭普通账本，不要求先清扫全部步骤。本 ADR 仅细化**原 failed/uncertain attempt 首确认前、没有 active 步骤时的 pending→cancelled 清扫**，允许按发布顺序分批记录剩余未执行步骤。清扫不重算失败、未知、安全停止或重试，不把 pending 取消说成外部操作已停止。

本轮不新增 HTTP 路径、DTO、错误码、事实布尔字段、公开状态、函数签名、表迁移或依赖；不修改 OpenAPI、工作流 Schema、示例、src 或追踪矩阵。[ADR-0014](0014-step-batch-projection.md) 的既有纯计划器不变；其 `attempt_started=True` 前置不能伪造。已关闭的 leased attempt 可从未 started、全步骤 pending，权威首个 failed/uncertain 事件已使水位由0变1；本清扫资格不要求补造 started。从未 started 的初始全 pending 经合法清扫后可为 `cancelled* + pending*` 甚至全 cancelled，后续按序清扫及合法历史重放仍不要求 started，不能仅因 `attempt_started=False` 拒绝这些布局。

running/waiting_human 步骤残留时，本切片拒绝任何新增清扫，不改成 cancelled，也不接收它们的在途终态。已终结 attempt 的在途结果接收仍需另行合同；可信新增风险按 [ADR-0021](0021-safety-incident-admission-and-recovery.md) 独立登记。没有 active 步骤不独立证明没有平台在途操作，清扫成功也不产生该证明。

## 2. 关闭时建立独立有限清扫资格

服务权威关闭事务保存原终结证据与独立 cleanup 资格记录，绑定 tenant、原 Agent、account、job、attempt、历史 fencing token、关闭/停止代次及固定发布流程版本。资格只授予本 ADR 的历史步骤元数据写入，不是执行租约，也不能由 ADR-0020 的确认资格、客户端 `cleanup_authorized`、error、时间戳或持有历史 token 自动推导。可信签发、验证与撤销方案在服务实现 Ready 前另行冻结。

清扫窗口须为服务端明确配置的有限正值；实际合法类型、上下界和时间单位在实现 Ready 冻结，不提供默认秒数。由数据库 UTC 时钟保存 `closed_at`、`cleanup_expires_at`；新 key 严格要求 `closed_at <= now < cleanup_expires_at`，相等到期、时间倒退至关闭前、资格撤销、缺省/非法配置或无法可靠计算均拒绝。窗口与确认窗口独立，不假定相同，也不因查询、重试、清扫进度、确认失败或凭据轮换而延长。资格只可单向撤销，首确认封账使其不可再接受新增清扫。

无法生成清扫资格时，原 failed/uncertain 关闭、job 收敛及隔离仍须正常提交，同时保存 cleanup 禁用状态；不能回滚、推迟或隐藏风险关闭。资格到期不自动取消步骤、不解除隔离，也不改变 ADR-0020 的独立确认条件。清扫尚未完成或窗口已过不阻止合法同结局确认；首确认之后剩余 pending 保留真实历史。

每次请求、同 key 重放和只读查询均先核验**当前**凭据有效、用途为 Agent、租户可见性、资源归属及原 Agent 身份，再核实请求历史 attempt/token 等绑定。吊销凭据不得借缓存绕过认证；同一 Agent 轮换后的有效凭据可代表原主体。其他 Agent、用户 Token、自报 tenant/account 或当前新 token 均不能替代原绑定。历史绑定不可核验即拒绝，不泄漏不可见资源。

有效 cleanup 资格只替代本次清扫的当前执行租约门禁：原租约已过期、原锁已释放、账号 token 推进、其他 attempt/job 已持锁、账号已有 incident/quarantine 或原 job 已授权调和，都不单独拒绝纯旧元数据清扫。请求仍须使用原历史 token，且不能修改当前持有者或依此授权 heartbeat、普通业务 events、records、artifacts、cancel-observed、claim、complete 或任何外部动作。complete 仍只按其独立门禁受理。

## 3. 可信输入、步骤布局与新增后缀

以下是服务内的权威规格输入，不是新增 wire shape：

| 输入 | 必须可核验的内容 |
| --- | --- |
| 原关闭历史 | 原 attempt 结局 failed/uncertain、原关闭/停止代次、stop 已建立、固定流程与原 tenant/Agent/account/job/attempt/历史 token 绑定 |
| 原终结快照 | 四种 `(attempt, job, lock)`：`(failed, queued, released)`、`(failed, failed, released)`、`(failed, uncertain, quarantined)`、`(uncertain, uncertain, quarantined)`；这是关闭时历史，不要求当前 job/锁仍等于它 |
| 资格与封账 | cleanup 启用/未撤销及服务端窗口；旧 attempt 尚未首次 confirmed、普通账本未 sealed；confirmation 资格不是替代品 |
| 账本 | 同一旧 attempt 的完整一致事件摘要与连续已确认水位；关闭事件已提交，水位至少1；事件 ID/sequence/digest 绑定完整原始事件 |
| 步骤 | 同一旧 attempt、固定发布顺序的完整1..100项步骤及原版本；ID唯一，版本非负，流程与历史可解释，无 running/waiting_human |
| 请求 | 既有结构合法的非空1..100条 step-only `step.cancelled` 事件；每条绑定历史 attempt、步骤与关闭/停止代次；规范化摘要和三元组按后续实现合同核验 |

无 active 的合法布局精确沿 ADR-0014 已停止布局：`succeeded* + pending*`、`succeeded* + (failed 或 uncertain) + cancelled* + pending*`、`succeeded* + cancelled+ + pending*`。也允许全 succeeded、全 pending、全 cancelled 及这些表达式的合法空后缀；完整步骤总数仍至少1。failed/uncertain 屏障最多一个，不能夹杂多个已执行屏障、在 pending 后插入 terminal 或出现 barrier 后 succeeded。任何 uncertain 步骤须有该原历史的 quarantine/stop 证据；当前隔离后来被授权调和不改写该历史。矛盾快照拒绝并核对，不通过清扫修复。

重放过滤后，仅对新增后缀逐项检查：每个事件须将**当前剩余 pending 的最早一项**变为 cancelled，之后重新定位最早 pending。可取剩余 pending 的任意非空连续前缀，不强迫一次清完；不能跳步、倒序、重复变更、取消 succeeded/failed/uncertain/cancelled，也不能混入 started/waiting_human/resumed/succeeded/failed/uncertain 或 attempt 事件。全部通过才一次提交；任一后项非法则整个新增后缀零写入。

不要求用户曾取消、不生成取消命令或观察回执，也不把 `attempt_accepts_step_events` 置真。独立清扫事实只证明这一原归属、停止代次与顺序上的元数据权限；它不证明 safe_stop/no_active_operations、无未决副作用或安全重试。

## 4. 必要拒绝偏序与重放

必要偏序如下；完整 HTTP 错误优先级及规范化算法仍需实现 Ready，不新增 wire 错误标签：

1. 先完整结构和大小边界检查、当前认证/可见性及原资源/历史主体/token 绑定；均须在使用缓存前成立。非法结构不因某些事件已提交而忽略，不能拆批、重排或隐式 trim。
2. 对既有 key，同内容只读返回其已保存响应；不同内容保持既有 `IDEMPOTENCY_CONFLICT`。已提交同 key 响应不受后来租约/资格到期、撤销、封账、新 holder 或隔离影响，但仍受上项当前认证和历史绑定约束；不重新采样水位、不重新投影。
3. 对未提交新 key，在统一锁序内重新核验原 failed/uncertain 关闭、独立 cleanup 资格、窗口、历史绑定、未 confirmed/未 sealed 及完整快照。即使该请求全为历史事件，资格失效或已封账也拒绝，不能以新 key 绕过限制。
4. 对通过门禁的新 key，按 ADR-0009 比较完整批次三元组。已确认同 ID/sequence/digest 的前缀只过滤，不重新要求其步骤为 pending；ID、序号或摘要冲突优先于缺口，任一冲突/缺口整批不追加。新 ID 即使类型/data相同也不是历史重放。
5. 全为已确认合法前缀时，返回只读账本结果，所有业务资源零变化；有新后缀时才按第3节逐项检查步骤源态/顺序及绑定，全部通过再原子提交。

新 key 的全历史重放不再次取消已 cancelled 的步骤；新 key 混合已确认前缀和新增后缀时，只有新增部分消耗序号与步骤版本。普通请求拒绝不证明没有外部风险，也不允许改 key、删去 unknown 或拆批继续动作。若拒绝材料含可独立核验的新风险，须沿 ADR-0021 回滚释放普通事务/key/锁后另行安全登记；不能把安全写入伪称为普通事件部分成功，不能用本 ADR 拦截该限权风险通道。

## 5. 原子提交、精确增量与锁序

对通过全部检查的 **N 条新增清扫事件**（N≥1），下列变化同一事务可见；任一必需写失败则整体回滚，不保存成功响应：

| 资源 | 新增清扫 | 只读重放、查询或普通拒绝 |
| --- | --- | --- |
| event ledger / watermark | 恰追加N条新事件，连续水位恰+N | 0 |
| 本次N个不同 step | 各 pending→cancelled，各自 version 恰+1；未涉及行不变 | 0 |
| 旧 attempt | 原结局/stop/关闭代次/资格/确认metadata/version均不变；不封账 | 0 |
| 当前与历史 job / account_lock | 状态、绑定、风险集、动作屏障、版本均不变 | 0 |
| 新 holder / 其他 attempt / cancel_command | 状态、版本及资格均不变 | 0 |
| receipt / artifact / token / attempts_started / budget / lease | 不创建、不改写、不续期 | 0 |
| 请求结果 | 保存该key请求摘要、不可变批次响应及关联audit/outbox；响应水位为本事务提交后的旧attempt水位 | 不追加业务事件；按幂等合同保存必要的只读/拒绝响应不构成业务增量 |

事件账本/水位独立保护本次 CAS；它不是旧 attempt 元数据版本的别名。ADR-0019 §6 的“每个新接受 attempt 事件使改变的聚合version+1”仅适用于该处 attempt.* 子范围，不扩展成任意步骤账本追加都使旧 attempt version 增加。此处明确旧 attempt version 为0增量，后续 ADR-0020 首确认仍仅使其 version 恰+1。不存在以此零增量跳过锁内资格/确认/水位重验的许可。

沿 ADR-0017/0020：先预约本操作 scope 的 Idempotency-Key，再按实际资源 `account_lock → job → attempt → cancel_command → event_watermark → step rows（发布顺序）→ receipt rows（UUID稳定顺序）` 锁定；只锁实际所需资源，资格/确认记录随旧 attempt 一起核对。无 account_lock 行不能跳过账号串行门禁：已有/缺行均须沿 ADR-0021 的同一稳定账号门禁与 claim/incident 串行，具体锁行在实现 Ready 冻结。账号当前安全聚合/holder须在账号门禁内读取，不能持旧 attempt 反向等待账号。跨旧/当前 job/attempt时保持 ADR-0021 的稳定资源顺序；清扫不写新 holder。精确表索引、资格行位置、CAS、并发死锁及有界重试仍需真实 MySQL Ready。

## 6. complete、incident、claim 与恢复竞争

| 竞争/观察 | 确定语义 |
| --- | --- |
| 清扫先提交，随后首次complete | complete锁内核对最新水位；旧 `final_event_sequence` 拒绝，更新到最新且全部独立确认前提成立才可首确认；不能为确认重写清扫 |
| 首确认先提交，随后未提交新key清扫 | confirmed/sealed 门禁拒绝，即使是全历史重放；同key已提交响应仍按第4节只读恢复 |
| 两个新key对同一pending步骤竞争 | 账号/旧attempt/水位/step锁内串行重读；后者只有相同已确认三元组可只读重放，新事件身份/序号冲突或重复取消均不追加 |
| incident先提交或后提交 | 独立风险集与当前屏障按ADR-0021生效；清扫只改旧步骤/账本，既不吞新风险，也不解除/覆盖屏障，不声称浏览器已停 |
| 新claim先提交或后提交 | claim独立重验账号、取消、预算和风险门禁；清扫不创建attempt/token、不消费次数、不撤销新持有者，也不把旧token当当前token |
| 清扫成功响应丢失 | Agent保持停止，用同key同内容重传/授权查询恢复原响应；不能因查询结果或水位推进继续外部动作 |
| 事务回滚、处理中、提交未知或查询未见记录 | 不宣称已清扫/安全/未执行；保持停止并有界核对，按原key恢复或另行授权升级，不延长资格 |
| 查询时资格过期、封账或新风险已发生 | 只读历史已提交结果可在当前认证/历史绑定后读取；查询不授新清扫资格、不采样成新确认、不续租、不解除隔离 |

已保存响应只表达该原批次当时的接收与水位，不保证当前水位仍相等、全部步骤已terminal、当前账号可用或风险已结清。清扫/查询不改变 ADR-0020 的原终结响应快照；后续确认引用的是确认时最新连续水位。保留、请求规范化、查询DTO、key作用域/期限、窗口精确配置、容量/退避/升级预算与风险墓碑须在实际服务 Ready 冻结，并与 DEC-007b核对；不得静默删除未解决风险。

## 7. 计划核对与剩余门禁

独立测试/审查须覆盖四种原关闭快照、all-pending且never-started、合法停止布局与非法夹杂、active残留、最早pending部分/全量清扫、后项失败全回滚；当前身份与全部历史绑定反例、轮换与吊销先于缓存；窗口起止/倒退/缺省/非法/撤销、与确认窗口独立；旧租约/新token/新holder/原job调和/账号quarantine不改变纯元数据权限；同key与新key重放、冲突优先缺口、重放前缀不重验pending；每新事件step+1/水位+1而旧attempt及其他资源0变化；complete两个提交顺序、incident与claim两个顺序、响应丢失/回滚/未知/未找到均不授权动作。

本轮仅可提供合成矩阵与文档静态一致性证据，不能称业务 Red/Green、真实竞争/崩溃通过、完整AC验收或生产放行。未来业务实现须另行完成精确服务/存储合同 Ready，观察由缺失行为导致的实际 Red，再实现并独立 Green/Review。

可信资格签发/撤销、窗口及保留实际配置、HTTP清扫/恢复查询/错误顺序、在途终态服务合同、完整step→job/attempt联动、授权调和/解除隔离、claim响应丢失关联、检查点/receipt预算、真实MySQL事务/CAS/并发/崩溃/outbox、Agent/浏览器/真实商家UAT、Docker新构建与生产验收均未由本 ADR 完成，继续 `planned/not_run`。
