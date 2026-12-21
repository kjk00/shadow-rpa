# ADR-0017：取消命令与观察回执合同

状态：拟定；初稿 2026-12-06，合同细化 2026-12-07。关联 REQ-EXEC-005 → AC-EXEC-005-01 → T-EXEC-005-01；S3.4a 的 T-EXEC-005-02 仅为该完整场景下的文档附属合同测试标识，不新增 CSV 完整验收行，也不关闭既有 planned/not_run 记录。并覆盖 REQ-EXEC-001 → AC-EXEC-001-01；政策依据为 ADR-0012 D1a/D1b/D1c/D2/D7/D8/D9。只冻结未发布 v1 的 HTTP/Schema/恢复合同，不实现控制服务、数据库、事件归约或 Agent 运行逻辑。草案尚未获业务批准。

## 背景与范围

ADR-0012 已裁定 queued 任务可直接取消；执行中的任务进入粘滞 `cancel_requested`，服务端产生绑定当前 attempt/fencing 的命令；认证 Agent 确认观察命令时，服务端记录此前已提交的连续事件水位。只有在该水位内已接受的成功事件及完整步骤/verify/receipt 证据才能支持取消竞争中的 `complete(succeeded)`。客户端时间、`occurred_at`、布尔声明和 `HeartbeatRequest.last_event_sequence` 均不是权威观察证据。

本切片开始前，OpenAPI 只有 Agent heartbeat/events/complete/attempt 查询，没有用户取消路由、命令 ID、观察回执 DTO 或完成请求凭证引用。此 ADR 定义本切片传输合同及静态可验证部分，主链沿用 REQ/AC，仅新增附属合同测试标识，不增加新的完整业务 AC。

## 决策

### 1. 用户取消与命令身份

1. 新增 `POST /jobs/{job_id}/cancel`，仅允许用户 Bearer 身份；操作者必须通过服务端任务归属及取消权限检查。租户和用户来自已认证上下文，不能由 URL 以外字段自报。操作要求 `Idempotency-Key`，不接受请求体。OpenAPI 对该 operation 用 `userBearerAuth` 覆盖全局 Agent 身份；本合同不冻结用户 Token 签发/刷新实现。
2. 若锁序事务看到 job 为 `queued` 且无 attempt，则直接置 `cancelled`，响应只含 job_id/job_state。若看到当前 attempt 为 leased/running/waiting_human，则置 job 为 `cancel_requested` 并在同一事务生成服务端 UUID `cancel_command_id`，响应含 job_id/job_state/attempt_id/cancel_command_id。结构 Schema 用状态分支约束两种响应。其他终态拒绝为 409；已经 `cancelled` 的重放可返回 cancelled。
3. 同一 job 的取消为粘滞命令：重复用户请求不得生成新 command ID；其当前 attempt、tenant、job、所属 agent、fencing_token 及取消代次绑定不可变。该命令不独立设置业务有效期或撤销/替换机制；Agent 确认时必须仍匹配当前 attempt/Agent/fencing 且租约有效。若租约失效，旧 Agent 确认不得授权成功，尝试按既有 uncertain/quarantine 规则处理，不得盲目重领。
4. HeartbeatResponse 的 `command=cancel` 必须含 `cancel_command_id`，可带 `cancel_reason`；`command=continue` 必须同时禁止这两个取消专属字段。heartbeat 只传达既有命令，不创建新命令，不接受客户端提供命令 ID。

### 2. Agent 观察确认与服务端水位

1. 新增 `POST /agents/attempts/{attempt_id}/cancel-observed`，要求 Agent Bearer 及 `Idempotency-Key`。请求仅含 `cancel_command_id` 和 `fencing_token`；不接受 tenant/job/agent/attempt 影子字段、`observed_at`、事件水位、客户端布尔值或扩展属性。attempt 从路径取得，其余身份从认证和权威记录取得。
2. 服务端只对该当前活动命令的一次有效确认写入不可变观察回执：`observation_id`、command/attempt/fencing 绑定、服务端 `observed_at` 和 `observed_event_sequence`。后者由同一事务中权威事件账本读取，为该 attempt 已提交的连续水位；不能取自 heartbeat、complete 或 Agent 本地缓存。响应丢失后的只读查询必须返回同一回执。
3. 事件追加、取消确认和完成按共享行锁/串行化顺序执行。先于确认提交的事件水位 ≤ 回执水位；确认之后新追加事件的序号必大于回执水位，即使 Agent 提供更早的 occurred_at 也不能改变归属。纯历史事件重放不追加事件或推进水位，不能因重放请求晚于确认就把既有事件变为确认后事件。
4. 同 Idempotency-Key + 同请求重放返回原响应；同 key + 异请求返回冲突。已提交请求的重放仍核验认证和资源归属，但不要求租约仍有效，不重新授权执行或采样水位。对同一 cancel_command 使用新 key 的第二个确认，只有重新核验当前 attempt/Agent/fencing 和有效租约后才返回既存不可变回执，不重新采样/推进水位。回执不是 bearer capability，ID 单独不能授权跨租户、跨 attempt 或过期 fencing 的新操作。
5. Agent 收到 heartbeat 的 cancel 后立即停止新动作并及时确认观察；确认前仅可先冲刷收到命令前已完成且已知的合法事件，不得等待在途动作结束以推迟观察并提高水位。在途动作确认后才确定的结果按停止后在途规则上报，不能以更早 occurred_at 回填到观察前。服务水位只证明已接受事件先于确认提交，不独立证明外部平台真实完成时间；既有可信结果、verify 与 receipt 链仍必须核验。此执行顺序与事件真伪是后续 Agent/服务验收门禁，不属于 Schema 可证明内容。

### 3. 完成与只读恢复

1. CompleteRequest 新增可选 `cancel_observation_id`。Schema 仅允许该字段与 `outcome=succeeded` 同现，但不能要求每个 succeeded 都携带它：是否处于取消竞争只能由运行时状态判断。若取消已登记，服务端只有在回执属于当前 tenant/job/attempt/Agent/fencing/command，且要求的成功事件均已在回执水位前提交时才可接受成功；还须通过现有完整步骤、最终核对、receipt 集合和最终事件水位校验。正常无取消成功不要求回执。`failed`/`cancelled`/`uncertain` 不得附带该成功凭证。
2. 缺失、错绑、未知或未观察的回执不得产生 succeeded。若动作可能已产生外部副作用而无法证明结果，服务端必须保持 fail-closed，进入已有 uncertain/quarantine 核对路径，不得把拒绝成功等同于动作未发生。完整 409/incident 事务响应优先级仍按后续服务 Ready 规格冻结。
3. 现有 `GET /agents/attempts/{attempt_id}` 为响应丢失恢复入口：`AttemptStatus.cancel_command` 可省略（无取消命令），或包含 command ID、fencing 与 `awaiting_observation`/`observed` 状态；observed 时返回不可变观察回执。查询只读、只对有权 Agent 暴露，不续租、不更改水位、不重发新命令、不清 quarantine、不恢复 attempt。完成响应仍按原 Idempotency-Key 重放；查询不能替代授权调和。

### 3.1. 传输形状与本地验收边界

所有新增对象均为封闭对象（`additionalProperties:false`）；未知字段、显式 null、影子 tenant/job/agent/attempt 字段均不得透传。UUID 字段复用 `Uuid`，fencing_token 复用正十进制字符串 `FencingToken`。服务端回执的 observed_at 复用 `UtcTimestamp`，仅 UTC `Z`、小数秒最多六位，并由启用格式检查的接收端校验实际日期/时刻；本地测试须显式注册 checker，不能仅凭 format 注解声称时间合法性已执行。

| Schema | 必填和条件 |
| --- | --- |
| `JobCancelResponse` | 必填 job_id/job_state。job_state=cancelled 时仅允许这两字段；job_state=cancel_requested 时还须 attempt_id/cancel_command_id。其余 job_state 均非法。 |
| `CancelObservedRequest` | 仅且必须 cancel_command_id/fencing_token。 |
| `CancelObservation` | 仅且必须 observation_id/cancel_command_id/attempt_id/fencing_token/observed_at/observed_event_sequence。水位为 integer 且最小 0，不接受字符串或 bool。 |
| `CancelCommandStatus` | 必填 cancel_command_id/fencing_token/state。state=awaiting_observation 禁止 observation；state=observed 必须 observation（`CancelObservation`）。不含客户端确认布尔值。 |
| `HeartbeatResponse` 扩展 | command=cancel 必填 cancel_command_id，可带既有 cancel_reason（string，最多1024字符）；command=continue 禁止两个字段。其余字段保持原合同。 |
| `CompleteRequest` 扩展 | 可选 cancel_observation_id（Uuid）只允许 outcome=succeeded；普通 succeeded 不因此新增必填字段。其余字段、receipt/失败/未知原因规则保持原合同。 |
| `AttemptStatus` 扩展 | 可选 cancel_command（`CancelCommandStatus`），无命令时省略，不能显式 null；其他字段保持原合同。 |

两条新增 POST 均返回 HTTP 200：用户取消返回 `JobCancelResponse`，cancel-observed 直接返回 `CancelObservation`，不另包 data/receipt 外层。均声明 401/403/404/409/422/503；409 使用 `ErrorResponse` 描述状态、绑定、租约或幂等冲突，本切片不发明未冻结的精确业务码或 incident 优先级。用户路由显式 `security:[{userBearerAuth:[]}]`，观察路由继承全局 Agent Bearer；每条路由均要求 Idempotency-Key，job_id/attempt_id 为必填 UUID 路径参数，取消无 requestBody。Schema 只校验形状，不能保证嵌套回执与外层命令/attempt/fencing 相等，这些属于下游运行时门禁。

### 4. 事务串行化边界

取消登记、claim、新 attempt、heartbeat、事件追加、观察确认、complete 与 lease-expiry scanner 必须在同一账号/attempt 资源锁序中核验和修改权威状态。需要 Idempotency-Key 的操作先处理其 key reservation；之后统一按以下顺序锁定实际存在的行：`account_lock → job → attempt → cancel_command → event_watermark → step rows (published workflow ordinal) → receipt rows (stable UUID order)`；最后写入该事务的幂等响应、audit 和 outbox。无 key 的 heartbeat/claim/scanner 从 account_lock 起采用同一后缀顺序。事务内重新核验认证主体、资源归属、attempt/fencing/lease、取消命令状态和事件水位；不能在锁前检查后盲目写入。读取 AttemptStatus 为授权只读快照，不取得执行资格。

这冻结逻辑锁序与事务可观察结果，尚不证明 MySQL 行锁/CAS、死锁恢复或进程崩溃性质。进入服务实现前须以真实 MySQL 验证各竞争交错、所有状态/版本更新、审计/outbox/幂等原子性及同 key 响应丢失恢复。

## 可独立验证与明确排除

本地 Schema 合同可验证：用户取消响应的两分支；heartbeat 命令字段条件；观察请求/回执必填、类型和未知字段拒绝；完成回执只对 succeeded 合法；AttemptStatus pending/observed 回执形状；路由、认证覆盖、Idempotency-Key、本地 $ref 和 Draft 2020-12。所有合成向量禁止敏感数据。

Schema 不能证明 command/observation 的跨对象身份相等、当前租约/fencing、取消权限、单次水位快照、事件 happens-before、同 key/异 key 事务幂等、取消/事件/complete/scanner/claim 的真实串行化、未知结果隔离或 MySQL 崩溃恢复；这些仍 planned/not_run，且完整 AC 与 trace 不能因 Schema Green 关闭。不得新增 `src/` 行为实现、伪造业务 Red 或将本 ADR 当作生产授权。

2026-12-07 审查发现既有共享 `FencingToken.pattern=^[1-9][0-9]*$` 在 Python re 下接受尾换行。这是全局格式合同的既有债务，本切片不修订该共享 Schema，也不对新增字段叠加另一套 token 规则；其对象保持不变，不能把复用它的 Schema Green 报告成已证明绝对末尾的严格十进制格式。绝对末尾修复须以单独合同切片先定义跨调用方影响、独立格式向量、实际 Red 与旧合同守恒维护；当前目标正十进制语义及后续服务接收门禁不因此取消。

本轮授权维护两项旧静态门禁，必须先保留首次回归失败：其一，ADR-0015 的全 OpenAPI 非目标对象守恒检查，须对 ADR-0017 的每个精确增量先固定并验证对象摘要，再在私有副本撤回四个新 DTO、两条新路径、JobId/userBearerAuth 和 HeartbeatResponse/CompleteRequest/AttemptStatus 的对应增量，复核原历史摘要；不能删除整个旧对象、重写原历史摘要或放行任意变更。其二，旧 M0 的仅 Agent 路径约束，须只增加 `/jobs/{job_id}/cancel` 的明确用户路径例外，并核验其 POST/userBearerAuth 边界，仍拒绝所有其他未定义的非 Agent 路径。两项维护均不得修改本轮固定合同 oracle，不据此宣称运行时鉴权或完整业务 AC 通过。
