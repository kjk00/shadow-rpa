# ADR-0019：attempt 事件与安全重试裁决矩阵

状态：拟定；日期：2026-12-08。S3.5a 仅为 M0 规格切片，待独立 Ready；尚未获业务批准，不实现服务或纯 reducer。主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-DATA-002、AC-EXEC-003-01/003-02、AC-EXEC-004-01/02/03、AC-EXEC-005-01、AC-DATA-002-01。完整42条 AC/trace 保持 `planned/not_run`。

## 1. 决策范围与既有边界

[ADR-0012](0012-execution-lifecycle-decisions.md) 已裁定：`attempt.failed`/`attempt.uncertain` 在权威事件事务中关闭 attempt，job 同事务收敛；未知不能自动重试，取消命令粘滞，后续 `complete` 必须确认该 attempt 原结局。本 ADR 细化三类 attempt 事件的源态、失败分层、预算计数和本事件子范围的目标事务不变量，不将政策方向描述成已运行的服务。

本 ADR 保留 [ADR-0008](0008-execution-state-transition-core.md) 的 job 允许边、既有纯状态核心及 [ADR-0014](0014-step-batch-projection.md) 的 step-only 计划器行为。不新增 job/attempt 状态，不让 `waiting_human` 直接进入 `queued`，不把 `failed` 终态回退。`cancel_requested` 仅是 job 命令状态，attempt 不增加同名状态。

原始请求仍按 ADR-0015 在重放过滤前限定为单条 attempt 事件，三个类型共享既有连续账本；`attempt.started` 须先单独确认，步骤计划器仍不接受 attempt 事件。本文不定义新 HTTP 路由、DTO、错误码、纯函数签名、表迁移或客户端事实字段。

## 2. 可信输入与准入顺序

下列符号是服务权威证据的规格名称，不是 Agent 可自选的 JSON 布尔字段。证据须绑定认证 tenant/Agent、job/account、当前 attempt/fencing、对应事件 ID/sequence/摘要和执行/停止代次；调用原有纯函数时传入 guard 并不能证明证据真实。客户端 `occurred_at`、`error.retryable`、错误码、超时或连接断开均不能独自提供这些事实。

| 符号 | 必须证明的事实 |
| --- | --- |
| `START` | 当前 attempt 的可信开始记录；不含执行新步骤的隐式许可。 |
| `KNOWN` | 可核对的已知失败分类与该 attempt 的失败证据；不能仅据 error 文本认定平台结果。 |
| `UNKNOWN` | 可信材料证明存在无法确认的执行/副作用结果，而非把未知包装成已知失败。 |
| `SETTLED` | 相关结果已核对且无未决副作用（`no_unresolved_side_effects`）。 |
| `STOPPED` | 旧执行已在安全边界停止（`safe_stop_confirmed`）。 |
| `IDLE` | 没有仍在进行或结果未收敛的旧操作（`no_active_operations`）。 |
| `RETRY_SAFE` | 适配器/动作的安全重试条件有可信证据（`safe_to_retry`）；不由 `error.retryable` 替代。 |
| `POLICY` | 服务端冻结的重试策略允许（`retry_policy_allows`），且仍通过 deadline/总时限准入；具体时间算法另行冻结。 |
| `NOT_STARTED` / `NO_EFFECTS` | leased 重排专用：执行确未开始（`attempt_proven_not_started`）且无副作用（`no_side_effects`）。 |
| `CLOSED` | 本事务已使旧 attempt 终结且停止新动作；是事务后置条件（`attempt_closed`），不是请求中预先声称的事实，也不是用来在 SAFE 分支之间选择的外部输入。所有被接受的 failed/uncertain 事务必须以 `CLOSED=true` 提交；若无法做到则整事务回滚。 |
| `BUDGET` | 第5节中 `attempts_started < max_attempts`。 |

`SAFE = SETTLED ∧ STOPPED ∧ IDLE`。任何一项证据缺失或未被证明均不能认定 SAFE；安全失败重排额外要求 RETRY_SAFE、POLICY、BUDGET，且事务必须最终提交 `CLOSED=true`。`CLOSED` 不可为 false 时落入另一个 job 目标。`KNOWN` 和 `UNKNOWN` 同时成立为矛盾输入，不定义普通投影放行结果。

受理顺序：

1. 原始结构、认证/资源归属及幂等 key 按既有合同核验。已提交同 key 同内容只读返回原响应；不同内容冲突。结构合法的新 key 仍须当前有效租约。
2. 对新 key 请求，先在锁内重验当前租约、fencing、源态、版本、取消/停止和账号锁，再允许事件三元组/连续序号比较；租约失效、旧 token、隔离、已关闭 attempt 或终态 job 直接拒绝，不得用“全是历史重放”绕过新请求门禁。只有已提交同 key 同内容才按已保存响应只读重放，且不重新投影。
3. 对通过新 key 门禁的请求，依 ADR-0009 核对事件三元组与连续序号。已确认同一事件重放不再次投影；新 ID 即使 payload/类型相同也不是重放。冲突优先缺口，拒绝不追加新后缀。
4. 对可受理的新事件应用第3、4节。普通新事件要求当前锁由该 attempt 持有且未 quarantined，job 与 attempt 均为第3节可接受的活动源态；账号已隔离、租约失效、旧 token、已关闭 attempt 或终态 job 不因新风险上报而放宽这些门禁。可信 unknown 的安全优先级高于重试资格、预算与取消意图，但不绕过前述认证、租约、终态或账本准入。

普通投影拒绝不证明平台未执行，也不意味着可以继续动作。若被拒绝的请求包含可信 unknown/安全风险，必须沿 ADR-0012 独立持久 incident 屏障处理；其接收权限、幂等、事务与恢复本轮仍 `planned/not_run`。不能删除 unknown、换 key 或删事件继续运行；本 ADR 不能以一句“走 incident”宣称该屏障已实现。

## 3. 新事件源态与 attempt 结局

非取消活动配对仅为 `(job, attempt)=(leased, leased)、(running, running)、(waiting_human, waiting_human)`；`job=cancel_requested` 可绑定这三种活动 attempt 源态。其余配对不属于本轮普通新事件的有效快照，须拒绝并核对，不虚构中间迁移修补。

源快照还须与完整权威账本和发布步骤历史一致：leased attempt 尚无已确认 started/步骤事件，水位为0；running/waiting_human attempt 须已有唯一已确认 started，且步骤历史能解释当前状态。取消观察可采样水位0，但不消费事件序号。新 started 的 sequence 恰为1；leased 上的 failed/uncertain 也可作为尚未开始就终结的首事件，使水位0→1。不能仅凭状态配对相同就忽略已经存在的矛盾历史，或在 step 已发生后补造第一次 started。

| 行号 | 新事件 | job / attempt 源态 | 额外条件 | attempt 目标 | job 裁决 |
| --- | --- | --- | --- | --- | --- |
| AE-START | `attempt.started` | `leased / leased` | START，且无取消、stop 或 quarantine | `running` | `running` |
| AE-START-STOP | `attempt.started` | `cancel_requested / leased` 或任何已有 stop 的快照 | 任意 START/客户端时间 | 拒绝，不变 | 拒绝，不变 |
| AE-FAIL | `attempt.failed` | 上述任一活动配对（含取消） | KNOWN 且无矛盾 UNKNOWN | `failed`，设置 stop、关闭旧 attempt | 按第4节 |
| AE-UNKNOWN | `attempt.uncertain` | 上述任一活动配对（含取消） | UNKNOWN 且无矛盾 KNOWN | `uncertain`，设置 stop、关闭旧 attempt | `uncertain`，账号 quarantined |
| AE-OTHER | 三种类型 | 其他源态/配对、相同目标的新事件、终结 attempt 或终态/uncertain job | 任意 | 拒绝，不变 | 拒绝，不变 |

AE-START 只能从 leased 开始一次；`running` 上的新 `attempt.started` 即使声称幂等也拒绝。取消登记先提交时 AE-START-STOP 拒绝新的 started，不凭更早 `occurred_at` 补记授权；已经提交的相同 started 走事件重放，不能因当前 job 已取消而重新投影。拒绝新 started 不证明执行实际从未开始；可信风险须独立 incident 处理。已接受 started 也不抵消后续串行提交的取消命令。

`attempt.failed` 的原结局始终为 failed：即使第4节因无法证明安全而使 job uncertain，attempt 仍保留已知失败结局。`attempt.uncertain` 则以 unknown 结局关闭 attempt。不得因 job uncertain 就将 failed attempt 改写 uncertain，也不得据 attempt failed 就释放账号。后续 `complete` 只能核对该 attempt 原结局；授权调和后的 job 决议和已经安排的安全重试均不能被迟到确认覆盖。终结后的确认权限/有效期及租约例外本轮不冻结。

## 4. 已知失败的 job 与账号矩阵

以下均以前述 AE-FAIL 已通过准入、KNOWN 成立且旧 attempt 在同事务变为 failed 为前提。按表中顺序判定；SAFE 的缺失优先于 BUDGET 耗尽、RETRY_SAFE 为假及取消意图，不能将“不能重试”推断成“可以安全释放”。

| 行号 | job 源态 | 条件 | job 目标 | 账号处理 |
| --- | --- | --- | --- | --- |
| AF-UNSAFE | `leased/running/waiting_human/cancel_requested` | SAFE 未全部证明 | `uncertain` | 同事务 quarantined，保留旧绑定/证据，禁止 claim |
| AF-LEASED-RETRY | `leased` | SAFE、RETRY_SAFE、POLICY、BUDGET、NOT_STARTED、NO_EFFECTS 全成立；事务最终 CLOSED=true | `queued` | 安全释放旧活动绑定 |
| AF-RUNNING-RETRY | `running` | SAFE、RETRY_SAFE、POLICY、BUDGET 全成立；事务最终 CLOSED=true | `queued` | 安全释放旧活动绑定 |
| AF-LEASED-FINAL | `leased` | SAFE 成立，但该源态重排条件任一不满足 | `failed` | 安全释放旧活动绑定 |
| AF-RUNNING-FINAL | `running` | SAFE 成立，但 RETRY_SAFE/POLICY/BUDGET 任一不满足；事务最终 CLOSED=true | `failed` | 安全释放旧活动绑定 |
| AF-WAIT-FINAL | `waiting_human` | SAFE 成立（即使全部重试事实与预算齐备） | `failed` | 安全释放旧活动绑定；不得直接 queued |
| AF-CANCEL-FINAL | `cancel_requested` | SAFE 成立（即使全部重试事实与预算齐备） | `failed` | 安全释放旧活动绑定；取消命令/审计保留，不重排 |

只有 SAFE 成立而“不满足重试条件”才走已知失败终态；结果结清/停止/无活动证明不全必须 AF-UNSAFE。leased 的 NOT_STARTED 未能证明但 SAFE 已充分证明时可安全终结 failed，仍禁止 leased→queued。NOT_STARTED 与可信已开始事实矛盾则不属于有效证据组合，不能挑选有利事实放行。

关闭 attempt、使 job queued 与释放旧活动绑定是同一个目标事务。不能先提交 job.failed 再回 queued；不能以重试决策复活旧 attempt、增加旧 token 权限，或清除既有 quarantine。取消先登记就没有自动重排路径；保留 cancel_command_id、观察回执和历史取消事实，结果失败/未知不伪称 cancelled。unknown 分支不因“预算为0”或“已请求取消”而改成 failed/cancelled。

本矩阵使所有 step 行（状态与版本）完全不变，不批量伪造 step.failed/cancelled，不把 STOPPED/IDLE 等同于所有 pending 步骤已清扫。步骤历史、已确认 receipt、事件证据均保留。终结后如何接收清扫、confirm/complete、旧 Agent 回传与所需权限/有效期须另行 Ready；ADR-0014 的清扫计划只是既有纯层能力，不自动授权终结后的服务请求。

## 5. 重试预算：只在新 claim 创建 attempt 时消费

`max_attempts` 是该 job 有界的正原生整数执行尝试总上限，**包含首次 attempt**，不是“首轮之外还能重试几次”。job 创建时由明确执行策略冻结该值并置 `attempts_started=0`，不设本 ADR 默认值。`attempts_started` 是该 job 已成功创建并提交的 attempt 数；它按领取创建计数，不按是否收到 `attempt.started` 计数，字段名不能导致漏算 leased 后失败/崩溃的 attempt。`budget_remaining = max_attempts - attempts_started`，已有 `retry_budget` 只可表达这一派生剩余量，不另双写可漂移的第二套权威计数。

合法不变量为 `0 ≤ attempts_started ≤ max_attempts`；有当前活动 attempt 时必须 `1 ≤ attempts_started ≤ max_attempts`，该 attempt 已计入该值。`BUDGET = attempts_started < max_attempts`。参数必须是精确原生整数，不能接受 bool、浮点数、负数或运行中隐式重置；本切片不定义修改已领取 job 上限的接口或策略。未知/不一致计数不授权排队或 claim，须核对，不把缺省视为无限预算。

| 操作 | attempt 创建 | attempts_started | token / 资格 |
| --- | --- | --- | --- |
| 首次或安全重排后的成功 claim | 同事务创建新 UUID、新 attempt_no 和租约 | 原子 +1（须先核验 BUDGET、next_eligible/deadline、账号可用及既有领取门禁） | 账号 token 严格增大并绑定新 attempt；原子 job→leased |
| `attempt.started` | 无 | 不变 | 不增加 token、不另消费预算 |
| `attempt.failed` / `attempt.uncertain` 关闭旧 attempt | 无 | 不变 | 不生成新 token、不授予新资格 |
| 安全失败使 job→queued | 无；只是安排后续可领取任务 | 不变，不重复扣减预算 | 释放已证明安全的旧绑定；等待独立 claim |
| 事件/请求重放、拒绝、未提交事务回滚 | 无新增已提交 attempt | 不变 | 不改变旧 token/资格 |

例如 `max_attempts=1`、当前 `attempts_started=1` 时首次安全失败直接 failed；`max_attempts=3`、当前值1时安全重排仍为1，后续独立 claim 提交后才为2。同一个已提交的 attempt 创建操作/事务只计数一次；不能为该已存在 attempt 再+1或再分配一个 token。并发 claim 必须由同一账号/任务事务串行核验。事务未提交失败不消费次数。创建过但未开始、崩溃或租约过期的已提交 attempt 不退款。

现有 `/agents/claim` 没有 Idempotency-Key；相同 ClaimRequest 不等于同一个创建操作，本 ADR 不保证 HTTP claim 天然幂等。claim 响应丢失时的关联键、是否返回先前分配、重领/恢复及队列重复投递关联协议尚未冻结，继续 `planned/not_run`；不能把事件/完成请求的已保存幂等响应规则套用于 claim。

`next_eligible_at` 仍为 queued 的领取时间门禁；重排本身不表示立即可领。退避、抖动、deadline/总时限和 next_eligible_at 的计算必须有界并单独冻结，不凭空提供秒数、次数或业务规模默认值。排队不改变安全条件；后续 claim 仍重验当前取消、隔离、预算、时间门禁、身份和能力。

## 6. 本事件子范围的原子性与版本

沿用 ADR-0017 的逻辑锁序：有 Idempotency-Key 时先预约 key，再锁实际存在的 `account_lock → job → attempt → cancel_command → event_watermark → step rows（发布顺序）→ receipt rows（UUID稳定顺序）`；最后同事务提交幂等响应、audit/outbox。锁前可定位候选但不能授权，锁内重验所有前提及初始版本，不能反向持 job 等 account_lock。首次锁行、精确索引、CAS/行锁及死锁恢复仍需真实 MySQL 决策与测试。

对**一个新接受的 attempt 事件**：事件账本追加且连续水位恰 +1；job、attempt、account_lock 的权威状态/stop/绑定等聚合只要实际改变，各自 version 恰 +1，同资源在此事件内同时改变多个字段也只 +1；无变化资源版本不变。AE-START 改 job/attempt，各 +1，账号锁不变；AE-FAIL/AE-UNKNOWN 改 job/attempt，各 +1，并按释放旧绑定或隔离使 account_lock +1。终结、stop、job 收敛、锁处理、事件/水位和幂等响应必须同事务可见，失败回滚不得留下局部成功。

同一事件重放不追加、不投影、不再关闭、不改变 version/stop/账号锁/计数。新 key 的全事件重放仍受既有有效租约门禁约束，不能借历史事件取得新的写入资格。同 key 已提交同内容只返回原响应；租约过期后的这种只读重放不复活执行。普通拒绝为零状态/水位/预算变化；可信风险的独立 incident 可有其自身持久变更，但不得冒充普通事件被接受，本切片不冻结其版本或事务。

本文只给 attempt 事件的版本增量，不由此推导 heartbeat、complete、取消登记/观察、step 全批、scanner、调和或配置更新的全局版本算法。持久化 CAS、跨资源事务和“每事件一次”的真实实现仍未测试。

## 7. 计划验证与剩余门禁

测试/审查须独立核对每行固定向量及原状态边：started 唯一准入与取消先提交拒绝；三种活动源态与取消配对；SAFE 每项缺失、error.retryable 不替代事实、leased 专有证明、waiting_human 禁止直 queued、取消粘滞、预算边界及 unknown 优先；attempt.failed/job.uncertain 的分层；版本、水位、stop、锁和计数前后值；关闭重排不创建新 attempt 与 claim 恰一次计数；矛盾事实、终态新事件、全重放与拒绝不变性。

本轮可以执行规格文件/固定向量一致性检查，须如实称为静态规格检查，不称业务 Red/Green、数据库/服务通过或完整 AC 验收。未来引入相应业务行为前，仍须先独立冻结实现合同并实际观察缺失行为 Red，再实现并独立 Green/Review。

仍为 `planned/not_run` 的服务门禁包括：可信事实签发/验证；新事件真实接收与租约/权限；终结后 complete/清扫权限及租约例外；unknown 拒绝/超时/响应丢失的持久 incident 与恢复；step 事件到 job/attempt 的完整联动；退避/总时限/检查点与 receipt 预算；真实 MySQL 并发、事务崩溃与 outbox/幂等恢复；授权调和和解除隔离。Docker 新构建、Agent/浏览器、商家平台、业务 UAT 与生产验收也不由本规格推进完成。

## 8. S3.5b 后续细化边界（2026-12-08）

前文保留 S3.5a 当时的普通新 key 租约门禁和剩余项。[ADR-0020](0020-terminal-attempt-confirmation.md) 仅为已关闭 failed/uncertain attempt 的同结局 complete 定义限权确认：原主体/历史 fencing、有限窗口和证据核对，不要求旧活动锁继续持有，也不复活执行。首次确认只变确认元数据及旧 attempt version，job/锁/步骤/预算/水位不变；历史响应取原终结事务快照。本文普通新事件门禁没有因此放宽；终结后清扫、incident 和真实服务事务仍单列未 Ready。本节不改写 S3.5a 固定矩阵或其历史执行证据。
