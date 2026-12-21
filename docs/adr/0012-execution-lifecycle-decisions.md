# ADR-0012：执行生命周期终结权与全批投影前置决策

状态：业务政策方向已裁决，服务执行合同仍未冻结；S3.3c 的独立纯层合同见 ADR-0014，已完成其自身 Ready，后续实际 Red/实现/Green分别记录，不代表服务或相关草案整体获批。业务决策人于 2026-12-04 对 D1a–D9 均选择方案 A。日期：2026-12-04。关联 REQ-EXEC-001/003/004/005、REQ-DATA-002；AC-EXEC-001-01/003-01/003-02/004-01/004-02/004-03/005-01、AC-DATA-002-01。

## 1. 背景与目的

S3.3b 已实现七种 `step.*` 事件的单事件纯裁决；它只接受一个步骤快照和一条新事件，返回该步骤状态/版本及停止或隔离意图。[ADR-0009](0009-event-sequence-planning.md) 为同一 attempt 的事件序号与重放比较返回 `new_events`，但不映射业务状态。[ADR-0010](0010-execution-evidence-contract.md) §4 与 [ADR-0011](0011-step-event-projection.md) §5 明确保留 attempt 事件、`complete`、取消竞争、未知结果传播、完整流程和持久化边界。

在定义全批投影或将其接入服务前，须确定终结权、取消竞争证据、未知结果屏障和批内停止规则。下列政策方向已由业务决策人逐项选择方案 A；选择记录只冻结方向，不替代合同细节、跨文档同步、Ready 审查或实现验收。现行需求和协议仍是草案基线；相关具体实现保持未 Ready。

## 2. 业务政策裁决记录

| 决策 | 方案 A | 方案 B | 需要明确的后果 |
|---|---|---|---|
| D1a：attempt 何时由谁终结？ | `attempt.failed` / `attempt.uncertain` 在权威事件事务中终结 attempt；后续 `complete` 只能核对并确认相同结局或按既定幂等规则回原结果，不能改写；相反结局拒绝。 | attempt 事件是持久的停止/结果证据，先阻止新动作但 attempt 尚未终结；`complete` 权威终结。必须定义可持久表示的中间状态以及进程崩溃/租约过期扫描时的 fail-closed 结果。 | `attempt.started` 的唯一合法准入、状态/版本增量、终结后事件权限、同结局 complete 的全部证据检查/响应丢失行为、相反结局错误、重复事件和过期 fencing 行为。不能让 attempt event 与 complete 形成 last-write-wins。 |
| D1b：job 何时由谁终结或重新排队？ | job 在相同权威状态事务中按 attempt 结果收敛；只有仍处于可重试非终态的 job 才可依据批准的 safe-to-retry 条件进入 queued 并创建新 attempt；终态 failed 不回退。 | attempt 先终结；job 最终态或安全重试由指定控制面策略处理，但必须定义唯一持久权威者、扫描时序和中间状态。 | 明确 job 与 attempt 终态一致性、版本变化、重试预算扣减/重置、旧 attempt 关闭与新 attempt 创建的原子边界；状态不能由后台扫描器无条件改写。如业务要求 failed job 回 queued，须同步修订现有状态表/需求后再实现。 |
| D1c：账号锁何时释放或隔离？ | attempt/job 终结时，在同一权威事务释放已证实安全的活动锁，或对未知结果置 quarantined。 | 只有指定核对或授权调和事务可以释放/变更锁；在等待期间通过持久 fencing/claim gate 禁止新尝试。 | 明确 tenant/account/attempt/token 绑定、锁版本、同事务资源集、调和权限；不能把步骤 stop/quarantine 意图当成锁状态已经改变。 |
| D2：已登记用户取消后，何时可接受 `complete(succeeded)`？ | 保留现有未批准草案的语义：服务端用一致锁顺序串行化取消和完成，但提交先后本身不证明外部动作完成先后；取消先登记时仍只在 attempt 绑定的可信材料证明执行端观察取消前已完成、且完整步骤/verify/receipt 检查通过时接受成功。须定义材料签发方、字段、校验及重放边界。 | 将现有草案改为取消先登记后不得接受 succeeded（改归 cancelled 或按指定规则进入 uncertain），即使 Agent 之后声明在观察取消前完成；须同步修订领域/协议/AC 并说明已发生外部副作用如何对账。 | 两种方案都须说明凭证缺失/失效的最终状态；不能用 `occurred_at`、客户端布尔值、单纯服务端请求到达顺序或最后写入者获胜。取消、complete、扫描器必须使用同一锁顺序。 |
| D3：步骤级未知何时传播到 job/attempt 与账号锁？ | `step.uncertain` 被接受的同一权威事务立即阻止新动作、隔离账号并传播未知状态；后续 `complete(uncertain)` 仅按规定补充/确认终结证据。 | 步骤事件先记录未知证据；收到 `complete(uncertain)` 或完成特定服务端核对后才传播终态，但此前必须有持久等效机制阻止新动作、claim 和过期节点提交，并定义崩溃恢复。 | 明确同事务资源及各版本、锁快照/输出计划范围、账号何时可释放及调和权限。若一次全批语义校验失败或响应丢失使包含 uncertain 的计划未确认，须规定怎样不丢未知证据并保持 fail-closed；仅有空内存计划不能保证安全。`quarantined` 不能因普通事件、取消或迟到 complete 自动清除。 |
| D4：已知失败的安全终止与重试怎样区分？ | attempt 记为 failed；只有 `no_unresolved_side_effects`、`safe_to_retry`、`retry_budget_remaining`、`attempt_closed` 均有可信证据，且现有 ADR-0008 允许的 job 源态仍可重试时，才在一致事务内关闭旧 attempt、调整锁/job、扣减预算并安排新 attempt。job.failed 终态不回退。 | attempt.failed 仅给出失败证据；唯一指定服务端策略在独立核对后决定 job 终态或重试，并在一个定义好的事务中更新状态、预算、attempt 与账号锁。 | 对齐 ADR-0008 允许边；明确每类 known error 能否证明可重试、预算时点/重置规则、旧步骤关闭及账号锁释放条件。错误码本身不证明网页动作未生效或执行已停止。 |
| D5：全批出现停止/隔离意图后允许哪些后续事件？若整批拒绝，如何 fail-closed？ | 停止边界后禁止新动作事件；允许明确列出的已在途结果和/或用户取消后的 pending-step 清扫事件，且定顺序。遇后项非法时，全批不落局部投影；服务须由明确持久机制阻止继续动作。 | 任一停止边界后立即封闭批次，剩余事件拆批重传/独立清理；需定义原请求幂等键和 event identity 在已提交、未提交、响应丢失时的规则，以及如何防止重复事件或丢失未知证据。 | 明确失败/取消/未知后的事件白名单、首/中/末项失败、幂等重试与切批恢复路径；unknown/stop 不能因 all-or-nothing 空计划而丢失，亦不能令 Agent/服务错误地继续执行。重放仍由 S3.2 前置过滤。 |
| D6：候选计划器接受哪些 `new_events` 类型？ | 严格 step-only；attempt.started 必须已在权威快照之前成功处理，候选投影快照显示 attempt 可接收步骤事件；complete 是独立请求，不在事件批里。其他 `attempt.*` 整批明确作为范围外拒绝。 | 同一投影覆盖 `attempt.started` 及其后的 step.*，对开始/步骤共享有序状态与版本；`attempt.failed`/`attempt.uncertain` 是否纳入仍须另行裁决并冻结具体规则。 | 明确 `new_events` 与输入 attempt 快照的边界、事件/attempt 版本推进、first-event 顺序以及服务端批次拆分/幂等影响；不得把 complete 偷塞入事件投影。 |
| D7：是否仍需 complete？ | 所有 outcome 仍要求 complete 最终确认。failed/uncertain 只能确认该 attempt 已经终结的相同结局；succeeded/cancelled 由完整核验后的 complete 终结。 | 终态事件后无需 complete。 | 确认缺失不阻止隔离，确认不能改写终态。 |
| D8：如何证明取消已被观察？ | 认证 Agent 按服务端取消命令 ID、attempt/fencing 绑定作有序确认；成功事件必须位于观察确认之前。 | 信任客户端时间戳或布尔声明。 | 命令确认与事件由服务端串行核验，不信任 occurred_at。 |
| D9：停止后允许哪些后缀？ | 至多记录当前唯一在途步骤的一条终态，之后只按流程顺序将 pending 后缀标 cancelled；uncertain 后也允许清扫。 | 停止后拒绝所有事件。 | 清扫不复活步骤，也不清除 uncertain/quarantine。 |

**裁决：D1a–D9 均选择方案 A。**2026-12-04 业务决策人后续授权“选什么由你判断”，主代理因此对剩余技术细节作安全且可测试的选择，不再重复要求业务二选一。这不代表所有相关需求、合同或持久化设计整体获批。

## 3. 技术选择与尚未 Ready 的服务合同

1. D3 明确为：接受 step.uncertain 的同一权威事务立即将 step、attempt、job 置 uncertain，账号锁 quarantined，同时提交事件/水位、相应版本、审计/outbox 及幂等响应。普通事件不得再改变该结局；后续新 attempt.uncertain 拒绝，同一已提交事件由重放层返回原结果。complete(uncertain) 只确认原 unknown 证据与最新已确认水位，不二次迁移或解除隔离。
2. D7 明确为：attempt.failed 先关闭旧 attempt，job 按 D4 同事务收敛为 queued（仅允许源态、安全证据与预算齐备）、failed 或 uncertain，不得先 job.failed 再回退；attempt.uncertain/step.uncertain 则关闭 attempt 并使 job 安全挂起 uncertain、账号隔离。complete 必需但只是该 attempt 原 outcome 的确认，须核对原终结 error/unknown incident、水位、receipt 归属及证据。相反 attempt outcome 返回 COMPLETION_CONFLICT；比对 attempt 原结局，不比对已经授权调和后的 job 决议，确认不得覆盖该决议或撤销安全重试。succeeded/cancelled 由 complete 核验全部步骤终态、无活动操作、receipt/verify/安全停止后终结并安全释放锁。同 key 同内容返回原响应，不二次更新；同 key 异内容冲突。终结后补交确认的权限、有效期与 DTO 仍须在服务 Ready 前冻结，不得直接绕过既有租约门禁。
3. D8 的候选实现：服务端持久生成绑定 tenant/job/agent/attempt/fencing 的 cancel_command_id；认证 Agent 确认观察时在统一锁序内记录已提交事件水位。取消后的成功只能使用该水位包含的成功事件与完整核验；确认先提交则之后新追加的成功事件不能授权成功，历史重放不改变原事件归属。缺失/错绑/未知或不满足当前租约的确认不得授权新操作；可能副作用而无法证明结果则 uncertain/quarantine。2026-12-07，命令/确认 HTTP 字段、回执、只读恢复与逻辑锁序由 [ADR-0017](0017-cancel-command-observation-contract.md) 单独细化，不设独立撤销/替换或业务有效期。同 key 已提交响应只读重放与新 key 的当前租约门禁分别定义。先独立合同 Ready、Red、结构修订与 Green，再做真实竞争测试，不提前实现服务；水位不独立证明外部完成时间。
4. D9 明确为：stop 粘滞，禁止 started/waiting_human/resumed；同时最多一个活动步骤，只接受与此前已确认启动记录、attempt/fencing/停止代次绑定的一条在途终态。此后仅按发布流程顺序逐一 pending→cancelled，需可信 cleanup_authorized；不得跳步、回退或混入其他类型。unknown 后也仅允许该清扫，attempt/job/lock 结果不变。S3.3b 的单事件 pending 清扫例外不能单独授权全批提交。
5. 安全重试：Agent 的 error.retryable 和错误码不是安全证明；只接受服务端核对/受控适配器证据证明无未决副作用、safe_to_retry、旧 attempt 已关闭。任务创建时冻结包含首次尝试的 max_attempts，每次新 attempt 原子创建时递增 attempts_started；失败排队不重复扣减。取消/终态/预算耗尽不得重试。只允许 ADR-0008 的非终态源态重排；可能副作用且证据不足则 uncertain，已知失败且预算耗尽则 failed。不得凭空指定默认业务容量。
6. 全批拒绝：纯 planner 只能返回空计划，不能伪造已隔离。服务核验主体/attempt 绑定的未知报告后，即使后项非法，也须在拒绝前独立持久登记 safety incident 与 account quarantine/attempt 动作屏障；incident 不消费普通事件序号，不伪装成部分接受。必须幂等、审计、与 claim/扫描器同锁序，不能据任意原始 data 隔离其他账号。正常接受未知事件则全部联动同事务提交。超时/响应丢失后 Agent 立即停动作、同 key 同内容重传并查询，不得删去 unknown 或换序继续。服务尚未收到报告/事务未提交时依活动锁和过期扫描保守隔离，不承诺网络分区期间即时获知未知。incident 的持久 DTO、拒绝/查询/清扫恢复和崩溃点仍须真实 MySQL 切片冻结与实测。
7. attempt 事件与 step-only 接缝：S3.3c 不处理 attempt 类型，不能把它的范围外拒绝误作全 HTTP API 禁止 attempt 事件。候选外层约束为 attempt 类型单事件请求、step/attempt 混批整批拒绝、不拆分重排、共享连续账本；attempt.started 必须先确认再提交 step。该请求结构子范围由 [ADR-0015](0015-event-batch-request-boundary.md) 单独冻结并执行合同 Ready/Red/Green；它不实现共享账本或状态迁移。完整服务语义须同步并实测后，再实现独立 attempt reducer。
8. 调和：uncertain attempt 保留历史结局；只有授权调和接口可按证据更新 job 决议。同事务确认外部结果已结清、旧 attempt 被 fencing 且无活动操作后才可释放 quarantined 锁；普通取消、迟到 complete、清扫或新 job 都不能解除隔离。证据不足继续 quarantine。

本节作出了技术选择，仍未提供完整 DTO、版本增量/锁顺序、取消确认、incident 恢复或真实故障证据。相关服务继续非 Ready；检查点和 receipt 总量预算按 ADR-0010 §4 单独冻结。不得把技术选择记为业务 UAT。

## 4. 纯计划器后续门禁

2026-12-04 后续切片说明：[ADR-0014](0014-step-batch-projection.md) 单独冻结完整步骤快照、scratch 顺序和纯计划输出，不含本 ADR 未就绪的服务资源/事务合同。可在该纯层自身独立 Ready→Red→Green 后提供本地计划能力，但服务接入仍被第3节全部相关门禁阻断，不能通过重命名切片规避它们。

候选全批 planner 继续严格 step-only；attempt.started 必须是已确认历史，complete 独立。ADR-0009 的 new_events 仅含 event_id/sequence/digest，外层必须按序绑定完整已验证事件与逐事件可信 facts。Ready 前须在独立 ADR 冻结精确输入/输出、工作流和步骤初态、总量、空后缀、绑定/错误优先级、scratch state 当前步骤及版本推进、停止后唯一在途结果和按序清扫、不可变拒绝输出，再独立冻结 fixture 和测试计划。不能复用仅对初始快照为真的 current-step facts 作为后续事件授权。

纯计划返回 stop/quarantine 意图不等于账号已隔离，不证明 job/attempt/lock 联动、HTTP 鉴权/租约/幂等、MySQL CAS/事务、取消竞争或恢复。全批语义失败/超时/响应丢失的持久 incident 路径属于后续服务切片。Ready 之后测试先观察缺失行为 Red，再开发实现、独立 Green/Review。完整 42 条 AC/trace、业务 UAT、生产验收继续 planned/not_run。

## 5. 2026-12-08 attempt矩阵细化范围

[ADR-0019](0019-attempt-event-and-retry-matrix.md) 单独细化S3.5a的三个attempt事件、失败安全性分层与重试次数：新started取消后拒绝；已知failed attempt可对应job uncertain/账号隔离；安全重排不复活旧attempt，次数仅新claim创建提交时+1。该规格保留D1a–D9选择及旧job状态边，step行不变，不授予终结后complete/清扫权限。独立规格Ready和静态自检不替代真实业务Red/Green、incident/恢复、完整step状态联动、MySQL事务或业务批准；完整42条AC/trace继续planned/not_run。

表中 D4 方案 A 的“扣减预算并安排新 attempt”保留为原政策选项摘要，其精确时点由第3节第5项及 ADR-0019 §5 限定：旧 attempt 失败、关闭及 job→queued 的事务均不消费次数，也不创建新 attempt；后续独立 claim 在创建并提交新 attempt 的同一事务内才增加 attempts_started、生成新 token。该限定不改变用户选择的安全重试方向。stop 粘滞于旧 attempt/执行代次；安排 queued 不恢复旧 attempt 的资格，新 claim 仍须独立核验当前取消、隔离、安全与预算等门禁。

## 6. 2026-12-08 历史终结确认细化范围

[ADR-0020](0020-terminal-attempt-confirmation.md) 为 S3.5b 细化 D7：failed/uncertain 的原结局确认使用原主体/历史 fencing 绑定的有限资格，不复活旧执行租约；首确认只写确认元数据并封普通账本，不改变 job/锁/步骤/预算/水位。响应 job_state/account_lock_state 固定原终结事务快照。此为前文“终结后确认尚未冻结”的局部后续细化，不改变 D1a–D9 选择，也不授权新服务接入。清扫仅未来专用资格在首确认前受理；确认后风险须独立 incident/授权恢复，不能因封账丢弃。可信事实、具体有限窗口配置、幂等保留/规范化、完整服务联动及真实事务仍未 Ready。
