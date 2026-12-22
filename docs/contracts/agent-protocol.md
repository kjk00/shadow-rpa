# Agent HTTPS 协议 v1

状态：拟定；M0 静态规范一致性复核于 2026-12-02 完成，草案尚未获业务批准。OpenAPI 是字段和路径契约，本协议补充顺序、事务与故障语义；二者冲突时必须修订基线，不得自行选一份实现。对应 REQ-AGT-001、REQ-ACC-001、REQ-EXEC-001 至 REQ-EXEC-005、REQ-HUM-001、REQ-OBS-001。

## 1. 连接与身份

Agent 在 macOS、Windows、Linux 主动通过 HTTPS 连接 `/api/v1`，不直连数据库、Redis 或 Celery。设备凭据按 tenant/agent 签发与撤销；用户 Token 不能调用 Agent 接口，Agent Token 不能调用用户工作流/任务管理接口。tenant_id 与 agent_id 由认证上下文取得，请求体不接受租户覆盖字段。设备注册与凭据轮换的完整管理接口留在后续 IAM 切片，本协议以已完成安全注册为前提，不提供“自报 agent_id 即可信”的捷径。安全细节见 [安全规范](../06-security.md)。

## 2. 正常时序

1. `POST /api/v1/agents/claim` 携带必需的 `Idempotency-Key`、本机系统与已安装适配器/DSL 能力；服务端仅将能力与注册授权取交集。Agent 在发送前持久保存 key 与原 ClaimRequest；网络重试、进程重启恢复和同一队列投递重复处理复用原 key/请求，新逻辑领取使用新 key。相同 ClaimRequest 本身不代表同一操作。request body 摘要覆盖全部 ClaimRequest 字段，遵循 ADR-0060 冻结的 RFC 8785 JCS + SHA-256 规则与[固定向量](../test-fixtures/s3-claim-response-recovery-vectors-v1.json)；数组顺序敏感，字符串不做 trim/case-fold/Unicode normalization，Schema/重复对象键/孤立 surrogate 在摘要前拒绝。无候选返回 204，是该 reservation 下非终结 `no_candidate` 观察；同 key 后续请求可重新评估，不证明回滚或授权改用新 key。既有 0–25 秒等待及随机退避仅保留为历史正常领取轮询描述，不是 commit-unknown 恢复预算、重试期限或服务 SLA；恢复/核对预算与退避仍须服务及部署合同冻结。
2. 200 响应返回 job、account_context、不可变流程定义与摘要、attempt_id、fencing_token、lease_expires_at、server_time。Agent 检查兼容性、摘要、账号上下文和本地隔离目录。
3. `POST /api/v1/agents/attempts/{attempt_id}/events` 上报 attempt.started；只有当前有效租约可从 leased 变 running。之后依次报告步骤事件。
4. 独立心跳通道每约 20 秒调用 `/api/v1/agents/attempts/{attempt_id}/heartbeat`。不能让浏览器阻塞、人工等待或大文件上传阻止续租。
5. persist 通过 `/api/v1/agents/attempts/{attempt_id}/records` 提交结构化批次，使用 receipt 核对；事件只携带脱敏摘要，不塞入整批订单。
6. `/api/v1/agents/attempts/{attempt_id}/complete` 提交最终结果和已确认的事件序号/receipt。普通终结请求验证后原子收敛状态；已关闭 failed/uncertain 仅按 ADR-0020 确认原结局元数据。Agent 确认响应后清理政策允许清理的临时材料，保留仍需核验的证据和政策允许的诊断摘要。

## 3. 租约与账号锁

初始拟定租约 120 秒、心跳 20 秒；响应给出实际截止时间与下一心跳建议，参数以服务端为准。服务端以数据库 UTC 时钟计算过期，条件为 now < lease_expires_at；Agent 用响应 server_time、单调时钟和往返时延估计剩余租期，在到期前至少 5 秒停止新动作。

每次领取产生新 attempt_id 和按账号严格递增的 fencing_token。token 在 JSON 中是正十进制字符串，不是浮点数。所有续租、事件、数据和完成请求带 token；普通执行请求同时校验当前 Agent、账号锁、attempt、租约与任务状态。普通过期请求返回 409 LEASE_EXPIRED，旧 token 返回 409 STALE_FENCE，禁止续租复活。已关闭 failed/uncertain attempt 的同结局 complete 仅按 ADR-0020 的历史绑定和有限确认资格受理，不恢复执行租约，不能用这一例外提交新事件或业务数据。

[ADR-0018](../adr/0018-fencing-token-wire-format.md) 的 S3.4b 只细化未发布传输合同：共享 FencingToken 仅接受 ASCII `1` 至 `9` 开头、后续仅 ASCII `0` 至 `9` 的完整字符串，拒绝零、前导零、正负号、小数/指数、所有空白或尾换行、Unicode 数字及 JSON 数字/bool/null 等非字符串。不 trim 或转型，不凭空添加长度上限，超出 IEEE-754 精度的十进制文本也不转成浮点数。pattern 从 `^[1-9][0-9]*$` 改为 `^[1-9][0-9]*(?![\s\S])`，以绝对末尾修复 Python 旧合同接受单个尾 LF 的缺口；ECMAScript 是否有旧误判按本地探针实际结果分别报告。

共享格式约束统一传播到 ClaimResponse、HeartbeatRequest/Response、EventBatchRequest、RecordsRequest、CompleteRequest、AttemptStatus、ArtifactUploadRequest、ArtifactConfirmRequest、CancelObservedRequest、CancelObservation、CancelCommandStatus 的12个直接 fencing_token 字段，以及 CancelCommandStatus.observation、AttemptStatus.cancel_command 和 AttemptStatus.cancel_command.observation 的嵌套 token，不叠加各自局部规则。仅形状合法不代表 token 当前有效、单调或绑定正确，更不授予续租/执行资格；真实接收、持久化宽度、资源限制、并发 fencing 与租约验收仍待后续门禁。此合同切片的 Red/Green 不等于服务业务 TDD 或完整 AC-EXEC-003-01/REQ-AGT-001 验收。

Agent 遇到这两个错误立即停止执行和新提交，关闭或冻结受控浏览器，报告本地诊断并等待服务端指派。无法中止的在途网页请求结果不能被推定为未发生。控制面将未知执行结果置 uncertain，账号锁 quarantined，不能让另一 Agent 接力盲跑。

## 4. 事件顺序与幂等

S3.5c 的独立风险通道目标见 [ADR-0021](../adr/0021-safety-incident-admission-and-recovery.md)。普通执行请求被拒绝、租约过期、确认窗口到期或账本封闭后，原主体仍须经当前认证和历史资源绑定核验才能报告可信新风险；该权限不能用于提交普通事件、数据或恢复执行。服务独立登记风险及账号屏障，原请求仍拒绝、不伪造事件接受或推进水位。响应丢失时停止新动作，保留原 key/内容并重传或授权查询；not_seen、旧请求成功快照或一次查询失败均不能授权继续。此为内部语义，尚未增加 incident HTTP 路由、DTO 或新错误码；未冻结与实现前不得宣称 Agent 已支持此通道。

事件带 UUID event_id、单调递增 sequence（从 1 起）、表示 UTC 瞬时的 occurred_at、type、按类型约束的 step_id 与受限 data。occurred_at 的原始 RFC3339 时间戳必须带 Z 或 ±HH:MM offset；接收端按 UTC 语义解释/归一化，不能用客户端时间裁决租约。ADR-0016 冻结的本地格式 checker 子集拒绝秒值 60 闰秒。sequence 在同一 attempt 连续递增；服务端在事务内校验并追加，批次内也必须连续。attempt.started 必须先于第一条 step.started；步骤完成必须匹配当前步骤。

依 [ADR-0010](../adr/0010-execution-evidence-contract.md) 对齐当前未发布草案：step.* 必须携带 step_id，attempt.* 禁止 step_id；新增 step.uncertain 表达步骤未知结果。step.failed/attempt.failed 必须携带 data.error（FailureDetail），step.uncertain/attempt.uncertain 必须携带 data.uncertain_reason。原因长度 1..2048，至少包含一个不属于 ADR 固定空白集合的字符；不 trim。其余 data 仍只受现有 object/32 个属性限制，本轮不冻结完整 payload 或从 Agent data 推导可信 guard。step_id 的归属、当前步骤、已知错误分类及全类型状态联动须后续语义校验。

2026-12-05 的 [ADR-0016](../adr/0016-execution-event-wire-edge-contract.md) 本地合同补充已通过局部独立验证：step_id 仅接受 ASCII 字母开头、后续 ASCII 字母/数字/下划线/连字符，总长 1..128，并以绝对末尾约束拒绝尾换行。完整 ExecutionEvent/EventBatchRequest 的时间向量使用实例级注册的测试专用 date-time checker；该 checker 不是生产接收入口。字段归属、认证、租约、状态联动和真实 HTTP 格式执行仍须后续门禁，详见[执行记录](../test-reports/s3-event-envelope-edge-2026-12-05.md)。

每次 events 最多 100 条；event_id/sequence 与内容摘要一致的已确认事件允许重放，内容不同返回 409 IDEMPOTENCY_CONFLICT，出现缺口返回 409 EVENT_SEQUENCE_GAP。允许批次含已确认前缀，但新增后缀必须紧接服务端序号，不能修改前缀。事件实际到达时间另由服务端记录，不能信任本地 occurred_at 作租约裁决。

按 [ADR-0015](../adr/0015-event-batch-request-boundary.md) 冻结原始请求结构：attempt.started/failed/uncertain 每次恰一条，step 请求只能包含七种 step.* 的1..100条。针对整个原始 events（含已确认前缀）先校验分支；step/attempt 混批、多个 attempt 即使完全重放仍为422，不排序、去重、过滤后放行或自动拆批。两类共享同一连续账本，attempt.started 须先单独确认；单条 attempt 的重放及纯 step 的重放前缀仍依原规则确认，不重复投影或回退水位。Schema 不强制单条 attempt 的 sequence=1，也不将纯 step 重复ID/sequence归为结构错误。

完整原始请求的结构错误优先于事件冲突/缺口，沿用422 ValidationError/ErrorResponse，不新增HTTP错误码；结构合法后冲突优先缺口。此处只冻结偏序，不宣称已实现完整认证、缓存或租约管线：相同已提交key同内容返回原保存响应，新key即使全事件重放仍须有效租约，认证/租户可见性不能由缓存绕过。包含可信unknown的拒绝请求仍需ADR-0012独立持久incident；Agent停止新动作，不能删unknown或换key拆批继续。实际incident/恢复和服务映射仍未Ready。

依 [ADR-0009](../adr/0009-event-sequence-planning.md) 细化未发布草案：一次批次含 1..100 条并保持输入顺序；只有 event_id、sequence 与完整事件内容摘要三者相同才是事件重放。同序号换 ID、同 ID 换序号、同 ID/序号换摘要及批内任意重复 ID/序号（即使完全相同）均为 IDEMPOTENCY_CONFLICT。全批无冲突后，跳号或不连续倒序为 EVENT_SEQUENCE_GAP；拒绝时不接受任何新增后缀。请求校验错误优先于这些业务冲突，冲突优先于缺口；不排序或去重修补。

对新受理的合法请求，accepted_event_ids 按输入顺序包含重放及新增事件；last_accepted_sequence 返回当前或新增后的确认水位。重放历史中任意连续子区间不回退水位。同 Idempotency-Key 重放已提交请求的原响应规则见下段：它与新请求内的事件重放比较不同。S3.2 仅在内存中比较上层已准备的摘要和同 attempt 完整历史，不计算摘要，不实现原始事件校验、全局 ID 唯一、HTTP 缓存、租约、状态联动或事务；通过纯比较不能授权过期租约下的新请求或新增后缀。

events、records、complete、cancel-observed、用户创建任务及取消/调和操作均要求 Idempotency-Key；key 在 tenant+认证主体+操作范围内唯一。相同 key 不同规范化请求返回 409。已完成请求的同内容重放仍核验认证和资源归属，只返回已保存结果，不再次延长租约或产生副作用，因此在租约过期后仍可返回先前已提交的确定响应；未成功提交的普通执行请求仍必须检查有效租约。ADR-0020 仅为历史 failed/uncertain 同结局确认定义独立的有限资格，不能替代其他路由的活动租约门禁。

Agent 可以在 SQLite 缓冲非敏感事件与 receipt 摘要以便网络恢复重传，但缓冲不是授权，租约失效不能继续排空成新业务写入。缓存丢失可重建，不能作为权威执行恢复依据。

## 5. 心跳、人工处理和取消

heartbeat 返回已确认的任务状态、租约截止时间、server_time、command=continue/cancel 与 next_heartbeat_seconds。状态上报不能越过 events 状态机直接使任务成功。leased 状态应先尽快发送 attempt.started；等待人工时继续发送心跳并遵守步骤及任务总时限。

人工处理在本地 CLI/PySide6 完成；进入时发送 step.waiting_human，控制面显示 waiting_human。人工继续后执行适配器 success_probe，成功才发送 step.resumed，并回到 running；点击继续本身不是登录成功证据。

用户取消后控制面置 cancel_requested，后续心跳 command=cancel。Agent 停止新步骤，在安全边界先核对唯一在途步骤的结果；仅在确定终态后按发布流程顺序清扫 pending 后缀，全部步骤终态且安全停止通过后 complete(cancelled)。取消响应只证明请求登记；queued 任务例外，可直接终结。若动作结果不确定则 complete(uncertain)，而不是谎称 cancelled。若操作在 Agent 观察取消前已完成且证据完整，可 complete(succeeded)，控制面保留取消竞争审计。`attempt.failed` 在 cancel_requested 下的 job/账号最终处置沿 ADR-0019：SAFE（SETTLED∧STOPPED∧IDLE）完整成立才可安全释放并转 failed，任一事实未证明则 job uncertain、账号 quarantine。

按 [ADR-0017](../adr/0017-cancel-command-observation-contract.md) 定义 S3.4a 未发布合同：用户以用户 Bearer 调用 `POST /api/v1/jobs/{job_id}/cancel`，要求 Idempotency-Key、无请求体，租户/用户/权限由认证和任务归属核验。响应 `JobCancelResponse` 必含 job_id/job_state；queued 且无 attempt 时直接 cancelled，响应禁止 attempt_id/cancel_command_id；活动 attempt 则 cancel_requested，必含 attempt_id/cancel_command_id。同一 job 的重复取消保持同一服务端命令 UUID，不替换或撤销绑定；其他终态拒绝409，已 cancelled 的重放可返回原结局。

HeartbeatResponse 的 command=cancel 必含 cancel_command_id，可附既有最大1024字符的 cancel_reason；command=continue 禁止二者。heartbeat 传达既有命令，不创建命令。Agent 停止新动作后，以 Agent Bearer 和 Idempotency-Key 调用 `POST /api/v1/agents/attempts/{attempt_id}/cancel-observed`；`CancelObservedRequest` 仅有 cancel_command_id/fencing_token，不接受 observed_at、观察水位、布尔确认或 tenant/job/agent/attempt 影子字段。两条新增 POST 的成功响应均为200，观察确认直接返回 `CancelObservation`。

观察回执仅含且必须含 observation_id、cancel_command_id、attempt_id、fencing_token、observed_at、observed_event_sequence。observed_at 是服务端 UTC Z 时间（小数秒最多六位，实际日期/时刻仍须启用格式校验）；observed_event_sequence 是同事务权威连续账本水位（integer≥0）。首次有效确认冻结回执；新 key 的再次确认须重新核验当前 attempt/Agent/fencing/有效租约，再返回原回执，不重新采样水位。同 key 已提交同请求则按已保存响应只读重放，仍核验认证/归属而不再次要求有效租约。客户端 occurred_at、agent_time、last_event_sequence 或本地缓存均不能替代回执。

Agent 收到 cancel 即停止新动作并及时确认；确认前仅可冲刷收到命令前已完成且已知的合法事件，禁止等待在途动作完成来延迟确认、提高水位。确认后才确定的在途结果按停止后规则提交，不能用更早 occurred_at 归入观察前。服务水位仅证明事件提交先后，不独立证明平台真实完成时间，仍须既有可信结果/verify/receipt 链。确认响应丢失后仅同 key 重放或只读查询，不换 key 试图重采水位。

取消登记、新 attempt、heartbeat、事件追加、观察确认、complete 与租约扫描器按同一资源锁序串行化：先按实际存在资源 `account_lock → job → attempt → cancel_command → event_watermark → step rows (published workflow ordinal) → receipt rows (stable UUID order)`，最后提交幂等响应、audit/outbox，并在事务内重验认证/归属/版本及适用的执行租约或 ADR-0020 限权确认资格。claim 的逻辑合同要求先取得唯一 operation reservation，再在账号门禁内按 ADR-0017 顺序重核验候选；reservation 与该资源锁序如何物理协调仍待服务 Ready 验证，不由本段指定物理锁序。其他有 Idempotency-Key 的操作仍须在相应幂等提交边界内处理 reservation；无 key 操作从 account_lock 起使用上述资源顺序。确认之前已提交事件属于回执水位内；确认后新增事件的序号大于水位，历史事件重放不会推进水位。该约束是目标事务合同，真实 MySQL 并发/崩溃性质仍未验证。

取消已登记时，`complete(succeeded)` 必须引用当前绑定回执的 cancel_observation_id，要求的成功事件先于确认提交，且既有完整步骤/最终核对/receipt 全集/最新水位检查均通过。普通无取消 succeeded 不要求该字段；failed/cancelled/uncertain 禁止携带。缺失/错绑/未知回执不能产生成功；可能已有副作用则走 uncertain/quarantine 核对，不能把拒绝成功理解为未执行。Schema 只验证字段条件，跨对象身份和先后关系仍是运行时门禁。

## 6. 数据与证据

`/api/v1/agents/attempts/{attempt_id}/records` 只接受当前有效 attempt 的规范订单或商品，单批最多 500 条、编码后最多 2 MiB。batch_id 与 content_sha256 固定绑定；content_sha256 是 RFC 8785 规范化 records 数组的 SHA-256。校验失败整批不提交；receipt 的 accepted_count 必须等于 inserted+updated+unchanged。金额字符串、ID 字符串、UTC 与来源时区要求见 [数据规范](../04-domain-and-data.md)。

按 [ADR-0006](../adr/0006-product-normalization.md) 对齐当前未发布草案：商品必须携带 source_updated_at / source_updated_at_raw；订单必须携带 source_created_at / source_created_at_raw / source_updated_at / source_updated_at_raw。UTC 时间使用 Z 且小数秒不超过六位，原始来源文本单独保留；observed_at 是采集时间，不得代替源更新时间参与版本比较。金额字符串最多 16 位整数和 4 位小数，不允许负数或 float；具体字段以 OpenAPI 为准。

纯领域 CanonicalOrder/CanonicalProduct.to_dict() 是内部映射，不能直接作为 HTTP DTO 上传：租户/账号来自认证 attempt，不接受请求体自选；observed_at 从可信 scope 映射到记录顶层，原始 source 时间映射到对应 raw 字段，provenance 只保留允许的来源信息。此段是合同要求，S1 纯数据实现不表示 HTTP 映射/认证/服务已实现。

上传对象应先通过 `/api/v1/agents/attempts/{attempt_id}/artifacts/uploads` 获取绑定租户、当前 attempt、类型和大小的短期授权，再 PUT 到返回的 HTTPS 地址，最后调用 `/api/v1/agents/artifacts/{artifact_id}/confirm` 校验实际大小和摘要；只有已确认 artifact_id 可进入事件或结果。签名地址视为秘密，不进入日志；默认禁止上传未脱敏的登录页、二维码、Cookie 与账号凭据。对象存储成功但确认失败的孤儿对象由受控清理任务处理。

complete(succeeded) 的 receipt_ids 集合必须精确等于该 attempt 全部已确认 persist receipt 集合，final_event_sequence 必须等于服务端已确认序号，所有必需步骤已成功且最终核对通过。所有 outcome 的 receipt_ids 仍必填、最多 1000 项且禁止重复；无 persist 或已核对的零行 persist 可提交 []，不生成虚假 receipt，不能仅因 [] 通过 Schema 就认定成功。零行 persist 不调用最少一条记录的 records API，输出 receipt_ids=[]、accepted_count=0；异常空页不算真实零行。failed/cancelled/uncertain 可引用已确认 receipt 子集，但不得引用未知/跨 attempt 资源，服务端保留展示全部实际已确认数据。failed 需要已知错误代码；uncertain 始终需要符合上述长度/空白规则的原因，artifact 不能替代原因；没有可用制品可缺省或提交空列表，已有可用且已确认的相关证据须引用。证据真实性、归属、receipt 全集和 verify 链由后续服务端校验，Schema 不证明这些事实。服务端状态机不接受单凭 Agent outcome 字段跳过适用的步骤、执行租约或限权确认资格及结果检查。

S3.3a 当时仅修正信封与证据结构；后续 ADR-0012 已裁决 attempt.failed/uncertain 先终结、complete 必需同结局确认。事件到 job/attempt/step/账号锁的原子映射、取消被 Agent 观察的可信证据、取消清扫与普通步骤顺序的区别，以及检查点字段/事务组仍须按 ADR-0010 §4 单独 Ready。records 已提交事务与后续步骤事件不是同一 HTTP 提交单元；检查点不授予 v1 跨步骤自动续跑权限。

[ADR-0011](../adr/0011-step-event-projection.md) 的 S3.3b 只做七种步骤事件的单事件纯计划，使用绑定 event_id/sequence/摘要的可信 facts，不直接使用 HTTP data/occurred_at。取消时新 started、waiting_human、resumed 均拒绝；有可信核对的在途成功/失败/未知可记录但不清 job 取消命令，pending 取消清扫仍须发布流程归属和取消授权。人工等待须先探针恢复，不能直接成功；未知计划要求停止及隔离。该入口不实现整批事务、三种 attempt 事件、job/attempt/账号锁更新或 complete，不能直接接入 events 服务或把计划当执行许可。完整外层联动仍未 Ready。

业务决策人已选择 [ADR-0012](../adr/0012-execution-lifecycle-decisions.md) D1a–D9 的方案 A：权威事务收敛 attempt/job、取消后成功需可信观察材料、未知立即 fail-closed、重试有安全证据、planner 严格 step-only。内部目标分别见 ADR-0019 的 attempt 终结/重试矩阵、ADR-0023–0025 的步骤联动与停止/拒绝恢复，以及 ADR-0021 的独立安全 incident 接收。它们不构成传输与可信事实验证的完整合同；incident 接收/查询 wire、恢复权限和真实事务仍须单独 Ready/TDD。本协议也不表示完整事件 reducer 或服务接入已就绪。

## 7. 错误与恢复表

S3.3c 的内部批次计划按 [ADR-0014](../adr/0014-step-batch-projection.md) 接收 S3.2 已过滤的新增后缀和可信逐事件证据；完整步骤顺序由私有试算状态推导，停止后在途终态与清扫分别授权。纯层独立 Green/Review 已通过，见[执行记录](../test-reports/s3-step-batch-2026-12-04.md)。它不接受原始 HTTP DTO，不鉴权或保存任何资源，空计划拒绝也不等于持久 incident 已登记；该计划器不会使本协议的服务事务、取消观察或恢复合同自动 Ready。

| 情况 | Agent 行为 | 控制面行为 |
| --- | --- | --- |
| 401/403 | 停止领取/执行，提示重新绑定或权限修复，不循环尝试密码 | 拒绝访问，按策略吊销；已有未知执行进入调和路径 |
| 409 LEASE_EXPIRED / STALE_FENCE | 停止新动作与提交；不能自行换 token | 拒绝旧持有者；隔离未知结果 |
| 409 EVENT_SEQUENCE_GAP | 查询最后确认序号并重传缺失事件；不创建另一执行尝试 | 返回 last_accepted_sequence，不接受跳过事件 |
| 409 IDEMPOTENCY_CONFLICT / DATA_VERSION_CONFLICT | 停止该请求，报告一致性错误 | 不覆盖原请求/新数据，记录审计 |
| 422 | 修复流程/数据或报告已知失败，不按瞬态故障无限重试 | 返回结构化字段错误，不部分写入批次 |
| claim `no_candidate`（204） | reservation 保留为非终结观察；可沿 ADR-0060 允许的等待/随机退避节奏，以同 key、同 ClaimRequest 重新评估 | 204 不表示回滚、永久拒绝或允许换 key 重做 |
| claim 网络失败/响应丢失 | 保留原 key 与原 ClaimRequest；不得把失败推断为未提交或换 key 重做同一逻辑领取 | 若提交状态未知，沿原 operation identity 核对；不能推断预算/token/锁未变化，也不能据未知启动浏览器副作用 |
| 429/503（适用请求） | 按对应服务响应及既有退避策略处理；若对应 claim operation 已建立，仍保留其 key/请求 | 具体 claim commit-unknown 的状态码与等待/恢复结果留给服务合同 |
| claim 响应丢失/Agent 重启/重复投递 | 同一逻辑 claim 使用原 `Idempotency-Key` 与原 ClaimRequest 重传；新逻辑领取才用新 key。已提交响应是历史快照，不授权过期 lease 下继续动作 | 同 key 已提交返回原不可变 ClaimResponse；不得二次创建 attempt、扣预算、推进 token 或延长 lease。撤销凭据不得读取历史响应；具体未知/墓碑 HTTP 映射留给服务合同 |
| claim 同 key、异请求内容 | 停止该冲突请求，不生成新身份来覆盖原 operation | 保留原裁决；具体 HTTP 错误编码在服务合同冻结，不泄漏无权主体的 operation 存在性 |
| 完成响应丢失 | 同 Idempotency-Key 同内容重传；可查询自己的 attempt | 已完成同内容返回原结果，不重新执行网页操作 |
| 取消观察响应丢失 | 同 Idempotency-Key 同内容重传，或只读查询自己的 attempt.cancel_command | 返回同一命令/回执，不重新采样水位、续租或授予执行资格 |
| 进程崩溃或本地缓存丢失 | 重启后先查 attempt，不根据缓存自行续跑 | 过期扫描按证据判定安全重排或 uncertain |

`GET /api/v1/agents/attempts/{attempt_id}` 只允许所属 Agent 查询已分配尝试，返回状态、最后事件序号与租约，用于回传恢复，不授予重新执行权限。按 ADR-0017，AttemptStatus 可省略 cancel_command；有命令时为 `CancelCommandStatus`，必含 cancel_command_id/fencing_token/state。state=awaiting_observation 禁止 observation；state=observed 必含完整不可变 observation。新增对象均拒绝未知字段和显式 null。嵌套命令/回执与当前 tenant/job/attempt/Agent/fencing 的相等绑定须服务校验，Schema 不证明。查询不创建命令、不采样水位、不续租、不解除隔离。uncertain 仅通过用户侧调和接口处理，Agent 无此权限。

## 8. 兼容与验收

路径主版本 v1；破坏性字段或语义变化升级主版本。可选响应字段只能按明确兼容规则增加；请求未知字段拒绝。新 DSL/适配器能力必须注册并经服务端匹配，不得“尽力解释”不认识的步骤。

2026-12-03 ADR-0006 的记录字段对齐发生在未发布、未批准的 v1 草案内，无既有已发布客户兼容承诺；这不是已发布合同破坏性变更可不升版本的例外。

2026-12-04 ADR-0009 同样仅细化当前未发布草案内的事件批次冲突、序号与确认规则；S3.2 的纯计划实现不表示 Agent HTTPS 接口已经实现或发布。

2026-12-04 ADR-0010 修订同一未发布草案的 step.uncertain、事件 step_id/错误/原因以及完成请求空 receipt 和原因约束。合同实例校验不表示状态联动、HTTP、租约、MySQL 事务或完整恢复已经实现；这些约束不能用于绕过既有鉴权和有效租约。

M1 必测：双 Agent 同账号竞争、租约边界与服务器时钟、过期续租拒绝、旧 token 回传拒绝、事件/批次重复和冲突、取消竞争、人工等待保活、完成响应丢失、uncertain 不自动重排。M2 再加入队列重复投递、Redis 丢失、控制面多副本竞争。Mac/Windows/Linux 的声明支持必须分别取得执行记录，不能由一套 mock 测试推断。

2026-12-04 生命周期补记（2026-12-07 对齐）：D7–D9 已选 A。step.uncertain 接受时须同事务使 attempt/job uncertain、账号 quarantined；之后只允许授权且按序的 pending 取消清扫，不可改写结局。取消后成功须有服务端取消命令 ID 的认证 attempt/fencing 绑定有序观察确认，成功事件先于该确认；客户端时间不作证据。命令/观察 DTO 与恢复形状由 [ADR-0017](../adr/0017-cancel-command-observation-contract.md) 单独推进，incident 恢复 HTTP DTO 仍未冻结。局部 Schema Green 不证明认证/租约、单次水位、MySQL 事务或生产接收；新服务行为仍须真实验证对应事务，完整 AC/trace 保持 planned/not_run。

## attempt 事件与安全重试目标矩阵（2026-12-08）

[ADR-0019](../adr/0019-attempt-event-and-retry-matrix.md) 细化M0服务目标，不新增HTTP字段或Agent自报facts。新key先核验当前租约/fencing、活动源态、归属和版本，失效/终态/隔离不因全历史重放而放行；已提交同key同内容只读原响应不授权动作。新 attempt.started 仅未取消/停止的 leased/leased 且权威水位0，必须是首事件；取消先登记拒绝，客户端时间不补授权。普通拒绝不证明未执行，可信风险需要后续独立incident屏障。

可信 attempt.failed 保留failed结局；安全结清/已停止/无活动操作任一未证明，job变uncertain并隔离账号。安全证据齐备才可释放；仅 leased/running 且安全重试、策略/时限与预算全过才重排，leased另须未开始且无副作用，waiting_human或取消态不可直接queued。max_attempts包含首次，次数在新claim创建提交时+1，事件started/失败/重排均不计第二次。claim 的操作身份与内部响应丢失状态目标见 [ADR-0060](../adr/0060-claim-operation-identity-and-response-recovery.md)；本节前述旧日期段保留当时历史，当前 claim header 与重试边界按第2节/ADR-0060 解释。HTTP 对处理中、commit_unknown、稳定拒绝和墓碑的精确映射及服务实现仍另行 Ready。

单新接受事件水位+1，实际改变的job/attempt/account_lock聚合各version+1；所有step行不变。attempt.failed/job.uncertain组合不授权complete改写job或解隔离。同结局确认的M0目标见下节；实际接收权限、step服务联动、退避、incident/检查点和receipt预算仍待服务Ready；完整AC/trace保持planned/not_run。

## 13. S3.5b 历史终结确认（M0 目标）

[ADR-0020](../adr/0020-terminal-attempt-confirmation.md) 只细化已关闭 failed/uncertain attempt 的 complete。原 tenant/Agent 必须以当前有效凭据认证，并匹配该 attempt 的历史 fencing、关闭代次和原终结证据；凭据轮换不改变主体，吊销凭据不能读取幂等缓存。新 key 还要求服务端有限确认窗口有效、资格未撤销，服务端数据库 now 必须位于 closed_at（含）与 expires_at（不含）之间。旧执行租约过期、当前账号更高 token 或新 attempt 不因此被复活。窗口未配置/非法不得阻止原失败关闭或未知隔离，但应禁用新确认，不能默认无限期限。具体配置值、持久字段和验证机制仍须服务切片冻结。

首次确认必须核验原 attempt 结局与已知失败/未知证据、最新连续水位、receipt 和已有制品归属；不能把 Agent 的 error、reason 或布尔字段当作可信签发。failed attempt 即使对应 uncertain job 也只能 complete(failed)。全部步骤终态、安全停止和结果结清不作为该元数据确认的隐含结论；未清扫步骤保留真实历史。首确认同事务保存规范化请求摘要与不可变响应、写确认元数据、封闭普通事件账本并使旧 attempt version 恰 +1；job/账号锁/步骤/预算/新 attempt/事件水位不变。

确认响应的 attempt_state 为原结局，job_state 与 account_lock_state 均为该 attempt 原终结事务的历史处置快照；final_event_sequence 为首次确认核对的最新水位。这些字段不报告当前 job 或全局账号锁，不授权领取。确认后，在有效资格内的新 key 同内容仅返回首次确认响应；不同内容返回 COMPLETION_CONFLICT。同一已提交 key 的同内容请求仍按既有认证/归属和幂等保留规则只读返回原响应，不因确认窗口到期重建资格；同 key 异内容为 IDEMPOTENCY_CONFLICT。不新增 DTO、HTTP 路由或 Schema 字段，也不承诺未冻结的请求规范化算法能识别跨表示等价。

本节确认资格不授权终结后清扫接收。专用清扫资格的后续内部目标见 [ADR-0022](../adr/0022-terminal-attempt-cleanup.md)，只能在首次确认之前使用；确认后禁止新普通事件及 records，迟到在途结果/新风险必须进入独立 incident/授权恢复，不能由确认封账屏蔽风险通道。leased 在第一次 started 之前终结时，不得伪造 attempt_started 来复用旧 planner。实际 incident、可信事实、并发确认/崩溃恢复及 MySQL 仍 planned/not_run，本节不表示服务 Ready 或完整 AC 通过。

## 14. S3.5d 终结后受限步骤清扫（M0 目标）

原 failed/uncertain attempt 的独立有限清扫资格只允许首确认前、完整步骤快照无 active 时，按固定流程顺序将最早 pending 的连续前缀分批记录为 cancelled；不处理在途终态，不要求先有 started。当前有效认证、原主体/历史 token/关闭停止代次绑定及未封账门禁仍必需；确认资格或自报事实不替代清扫资格。当前账号换持有者、旧租约到期或隔离不扩展该元数据权限。

已提交同 key 同内容先通过当前认证/历史绑定再只读原响应；新 key 即使全为历史事件也先核验有效清扫资格及未封账。合法重放前缀不再次要求步骤 pending；只对新增后缀逐项核对最早 pending，每项使对应 step version +1、旧账本水位 +1。旧 attempt 结局/version、确认、job、账号锁、新持有者、receipt 与预算不变。清扫先提交则 complete 核验最新水位，首确认先提交则新 key 清扫拒绝。响应丢失或查询未见记录不授权动作或延长窗口。

这只是 ADR-0022 的内部语义，不新增 HTTP 路由/DTO 或修改现有 OpenAPI。屏障下的清扫、incident 报告及查询须各验限权资格，任何结果均不证明浏览器已停、未知结清或可解除隔离；实际接缝、可信签发、保留/规范化、并发与服务实现继续另行 Ready/TDD。

## 15. S3.6 步骤事件服务联动（M0 目标）

[ADR-0023](../adr/0023-step-service-state-linkage.md) 冻结成功活动 step-only 批次的内部联动，不新增 wire 字段或改变原始请求白名单。attempt.started 仍须先独立确认；人工等待和探针恢复同步 job/attempt，取消态不回 running。step.failed/cancelled 仅建立停止屏障，保留原公开状态和 held 锁，后续独立 attempt.failed/uncertain 终结不得被停止门禁吞掉；step.uncertain 同事务立即关闭并使 job/账号未知隔离。成功步骤不替代 complete 的完整终结核验。

活动停止后的独立清扫须重新通过当前租约/held/无 incident 屏障及逐事件可信授权；同批未知关闭后的清扫仅使用当前完整请求内不可转移的事务资格；已关闭 attempt 的下一请求按 ADR-0022 的有限资格。三者不互相授予执行权，新的 started/waiting_human/resumed 不得越过 stop。每新事件逐项推进步骤、水位和实际改变的聚合版本，重放不再次投影，缓存响应保留原水位。

后项非法使普通批次全回滚，可信风险按 ADR-0021 独立登记；首个语义非法项前已有合格已知停止前缀时，ADR-0025 定义原事务持久交接和拒绝恢复目标。其他无合格前缀的拒绝仍不因此获得 stop/handoff 保证。HTTP 接收、可信事实、完整完成证据、真实 MySQL、Agent/浏览器及业务验收仍须独立 Ready/TDD。

## 16. S3.7 拒绝后的限权停止与报告恢复（M0 目标）

[ADR-0024](../adr/0024-rejected-batch-stop-and-recovery.md) 仅细化第15节保留的合格停止前缀，不新增 wire 路径/字段。原完整 step-only 请求必须通过结构、当前认证/归属/活动租约/held 等准入及全部账本检查，且首个语义非法项前已有合法 step.failed 或 active step.cancelled。独立可信结果/操作启动绑定仍必需，本批新 started 的回滚 scratch 不能充当持久启动证据；结构/冲突/缺口先失败、首项非法或非法后项材料不授本资格。

原普通事务全部回滚并释放 key/锁后，独立 stop scope 重新当前认证/历史归属与证据核验。原租约到期只允许本限权接收，不放宽普通 events、records、heartbeat、complete、清扫或独立 attempt 终结。原活动配对与同一 holder/token 绑定仍一致时，首次保存 stop 只使原 attempt metadata/version +1，公开来源/步骤/账本/账号不变；已有 stop 为0。已有 incident 隔离而同绑定保留时不删除风险/屏障；原 attempt 已关闭时只记录 already_closed，不影响新 holder；原仍活动但已换 holder 属矛盾快照，不能擅自修复或隔离新主体。

接收结果、事实去重、原 scope/key/摘要/拒因恢复关联及 stop 同事务保存，普通拒绝缓存另写。提交前失败/未知不作持久停止承诺；提交后先查关联，不重跑普通业务、按新 stop/租约重算拒因或覆盖原缓存。同事实另一个合格请求可追加恢复关联但不重复接收或增版本。同 key 异摘要已有恢复索引或缓存时，本次候选快照仍同停止事务保存；候选关联新增不授原缓存恢复权，原索引与缓存保持。接收快照、当前事实与普通响应分别限权查询，均不授继续执行。可信新风险/同结果矛盾仍走 ADR-0021。

独立 stop scope 同 key 异内容与原 events scope 摘要竞争分开：旧 stop 传输缓存及冲突保持，只有已有合格 T1 context 的事实与候选可独立保存、另行限权查询；冲突本身不产生资格。T2 的 quarantine 例外须核实既有 incident 屏障及其依据，仅有隔离标签时拒绝并授权核对。

单 stop 不使已拒步骤变 terminal，不证明 SAFE。ADR-0019 独立终结仍核验当前有效租约/held 和独立 KNOWN/UNKNOWN 等证据；active cancelled 不伪造成 attempt 已知失败。complete(succeeded/cancelled) 的全步骤终态及 ADR-0022 无 active 门禁保持；ADR-0020 已终结同结局确认不要求全步骤 terminal，也不修复步骤。跨回滚空窗持久 handoff、活动步骤修复/过期后终结、可信签发/保留、精确恢复 wire、真实 MySQL 与业务验收仍须后续 Ready/TDD。

## 17. S3.8 持久拒收交接与限权维护（M0 目标）

[ADR-0025](../adr/0025-durable-rejection-handoff.md) 为后续服务增加 plan-first 路线，不新增 wire 路径/字段或将第16节历史两事务描述为原子。完整 step-only 请求先过结构、当前身份/活动准入、全账本核验，再私有试算；首个语义非法项前的合法 failed/active cancelled 及独立可信真实启动/结果绑定才可交接。提交决策点仍核验当前权限、有效执行租约、held/token 与风险门禁；失效须放弃本分支，之后另按第16节当前有限资格核验，不能借早期通过保存交接。

交接分支同事务保存原 scope/key/digest marker、不可变拒因、合格事实/候选关联、首次 stop 与 audit/outbox，普通事件/步骤/公开状态/水位均零写入。首次 stop 仅原 attempt version +1，已有 stop 为0；已 stop 时仍须符合 ADR-0023 原本允许的唯一在途终态资格，不能借交接开放普通新动作。marker 不是普通成功或完整 HTTP 拒绝响应；同摘要只恢复原交接、异摘要保持冲突，不从冲突或缓存生成候选。已有原 key 响应/标记不覆盖，跨 key 同事实仍须独立合格且不重复停止。

交接提交后，当前受权内部服务可在租户/操作范围内物化停止接收、原请求关联与 finalized；普通拒绝缓存另事务从原裁决生成。finalized 仅表示接收阶段完成，不能代表缓存或普通业务成功。首次物化接收保留交接提交快照；已有 ADR-0024 同事实接收则沿用原接收并另存本次交接历史，不能覆盖任一快照。后来关闭/新 holder/隔离仅在独立当前状态查询展示，不重算原接收或拒因、不再次停止或增版本。worker 失去处理代次、维护权限失效或证据信任失效时不得写入；已提交交接/stop/原裁决保留并授权核对。原 Agent 撤销不删除先前合法义务，但该 Agent 的标记/缓存/查询读取仍被拒绝，内部维护不能冒充 Agent。

交接提交前崩溃无持久保证；提交未知先按原 key 核对，查询未见记录不证明安全。交接提交后通知丢失不撤销 stop，恢复不重跑普通计划或外部动作。可信新风险仍走 ADR-0021；停止不证明 SAFE、不修复被拒 active 步骤或放宽 ADR-0019 的有效租约终结条件。精确 HTTP 恢复/错误优先级、身份/规范化/保留、维护权限/处理代次、MySQL 竞争/崩溃与完整完成验收仍须后续 Ready/TDD。

## 18. S3.9 attempt 级 receipt 预算与摄取恢复（M0 目标）

[ADR-0026](../adr/0026-attempt-receipt-budget.md) 以服务权威已提交唯一 receipt 集 R 为准，每 tenant/attempt 的 order/product、全部 persist 步骤及 key 共享 |R|≤1000。新 batch 包括全 unchanged 或同内容新 batch_id，提交后消费1份；同 batch/entity/实际核验内容复用原 receipt 与原计数，不重复业务观测或预算。batch_id 不可跨 entity 重绑，content_sha256 仅为 records 内容摘要，不能替代完整请求身份。

所有缓存/receipt 读取先核验当前 Agent 认证、tenant 可见性和历史归属。原 key 已提交同内容确定响应可在原 lease 到期、attempt 关闭、新 holder 或满额后只读恢复；新 key 同 batch 仍须当前普通 lease/held/fencing/风险准入，通过后先判批次复用/冲突，再对新 batch 判预算。本轮新冻结 effective_stop=attempt.stop_required 或 job.cancel_requested，生效后所有 new-key records 拒绝，包括同 batch 复用；不能借 ADR-0023 在途终态 events、历史确认或 stop-only 维护放行。

新 batch 的业务行/观测、receipt、权威成员/预算代次、原 key 响应及 audit/outbox 同事务。U=999 两新 batch 竞争最多一份提交；U=1000 只拒绝本次新摄取，不部分入库、不自动 stop/失败/隔离或释放锁，保留全部已确认数据。预算独立于生命周期 version 和事件水位；records 与 complete 共用 attempt/成员门禁，前者先提交则后者核对扩大的精确全集，后者先合法关闭则新 key records 拒绝。相同数量或 final_event_sequence 不证明成员相同。

成功 complete 不截断、分页或拆分 receipt 全集；失败/取消/未知可引用合法子集而保留全部 R，不退还预算。真实零输入不调用 records 或制造空 receipt。提交未知保留原 key/batch/entity/内容授权核对，超时或一次 not_found 不授权轮换标识重做。成员/计数不可核验时阻断新摄取并授权核对，不删历史或归零；已保存确定响应仍可合法只读恢复。精确规范化、存储/锁/CAS、HTTP错误/查询/保留、可信 step 绑定、完整 complete/检查点和真实故障验收仍须 Ready，完整42条 AC/trace 保持 planned/not_run。

## 19. S3.10 receipt 与 persist 可信来源（M0 目标）

S3.11 的来源登记、签发和共享授权组细节见后续第20节；本节保留 S3.10 范围，现有 wire 能力不因此改变。

[ADR-0027](../adr/0027-receipt-persist-provenance.md) 要求服务核验 receipt 的固定发布定义、原 attempt、persist 步骤/顺序、entity、source 及同源运行输入身份。当前 records wire 没有 step_id 等来源字段，本项不添加字段或查询端点；客户端声明或当前唯一 running 步骤不建立可信来源，实际无歧义传递/签发协议仍须 Ready。

同 batch 的原来源不可变；新 key 异来源即冲突，即使记录、source 和数量相同。合法同来源复用不要求原 persist 仍 running，但须 ADR-0026 当前普通准入；原 key 已保存同请求响应只在当前认证/历史归属成立后只读恢复，不按当前步骤重绑。新的批次还需当前该 persist 执行资格及可信输入，不能拿历史上下文授权新摄取。

各 persist 的唯一成员 R_p 互斥并完整分割 R，逐步 accepted_count 只累计其原 receipt 计数；同源两步不互借成员，数量相等不证明内容覆盖。成功同时核验全 R、各步同源成员/计数和适用 verify；真实零行不造 receipt，仍须该来源零行证据。新 receipt/来源/预算成员/业务/原响应/audit/outbox 同事务，随后 step 事件另提交。来源缺失或信任撤销不删除历史或自动补猜；阻断新摄取及成功，原 key 恢复和独立安全元数据确认仍按原权限处理。真实来源、完整 verify/complete/检查点、迁移和事务验收继续后续门禁，完整42条 AC/trace 仍 planned/not_run。

## 20. S3.11 来源输入登记与上下文授权（M0 目标）

[ADR-0028](../adr/0028-origin-context-grant.md) 冻结内部逻辑协议，主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。受权控制面验证者须独立核验完整标准成员及执行来源，或验证明确受信且覆盖这些事实的执行验证根；Agent 自报 hash/count、签名或重算内容摘要均不足以建立可信输入。登记绑定固定发布定义、原 attempt、normalize 输出槽、entity 和实际执行身份；同槽不可换内容，已撤销信任不能靠新 key 重登记恢复。它证明受控链结构与来源绑定，不代替平台真实性、分页完整性或业务 UAT。

CanonicalOrigin 包含不可变 registration_id/revision，当前 trust_epoch 是独立门禁。所有同源 context 别名共享唯一 OriginGrantGroup 的状态、generation 与 authorization_revision；context_id 非 bearer，不能绕过当前认证、tenant、原 Agent/attempt/fencing 绑定。完整请求身份仍包含确切 handle，同 key 换同源别名保持冲突；新 key 同源复用则按不可变 Origin 核验。

persist 永久失去新写资格才使组 closed，仍可在当前普通准入下复用原同源 batch；waiting_human、临时暂停或暂时租约失效只拒绝当前操作，不单独永久关闭组。组撤销递增共享授权代次并阻断全部 new-key 使用，不自动推翻已提交 receipt；输入信任撤销递增 trust_epoch，另阻断依赖该来源的新写与新成功。两种撤销均保留历史，不能通过重签、换别名或自动新修订绕过。

当前认证/归属成立后，原 key 同完整请求优先恢复历史确定响应，不按当前步骤重绑。新 key 先通过 ADR-0026 普通准入及当前 handle/group/trust 门禁，再核对旧 batch 实际内容和 Origin；新 batch 另需该 persist 当前执行资格。提交点重新核验适用门禁、authorization_revision、generation 和 trust_epoch，早期 issued 快照不冻结权限。登记/授权变更与各自操作响应、audit/outbox 同提交；records 仍按 ADR-0027 原子提交，全部操作共用稳定账号至来源元数据的锁序。

提交未知保留原 key/batch/内容/Origin/context 身份并有界核对，不换标识试写；历史响应中的 trusted/issued 不表示当前许可。日志仅保留允许的脱敏引用与摘要。现有 RecordsRequest 无 context 字段，本项不改变 wire 或发送额外字段；编码防伪、可信验证器、HTTP/查询映射、真实存储/锁/CAS、complete/检查点及迁移仍须独立 Ready/TDD。静态核对不证明这些行为已实现，完整42条 AC/trace 保持 planned/not_run。

## 21. S3.13 成功完成证据（M0 目标）

[ADR-0030](../adr/0030-successful-completion-evidence.md) 冻结成功候选的内部证据快照：固定发布全部步骤 succeeded、精确最新水位、权威 receipt 全集与逐步 occurrence 覆盖、每个 verify 的可信不可变见证及当前输入信任，均须在提交门禁内成立。见证绑定其实际局部依赖及唯一成功事件关联，不能只信任事件 data、passed、截图或相同计数。正常后续步骤推进不自动否定前置见证；相关依赖变化且无匹配见证则拒绝候选并授权核对，本项不授权改写历史事件或自动补证重跑。

取消先登记仍保留 ADR-0012/0017 的可信观察前完成例外，不能仅按到达顺序或 occurred_at 裁决；独立 stop/incident/隔离不能被该例外覆盖。组写授权撤销本身不撤销输入信任，输入信任撤销阻断依赖它的新成功。合法成功的终结、原 held 锁释放、首次确认、原响应和 audit/outbox 同事务；拒绝不回滚既有数据或自动改 outcome。已提交原 key 在当前认证与归属核验后只读恢复；提交未知保留原身份有界核对，不换 key 重做动作。

本项不新增 CompleteRequest 字段、verify 见证上传接口或成功后的新 key 恢复资格；现有 wire/Schema 保持原值。真实验证根、见证签发/防伪/补证、精确 HTTP/错误/查询/保留、完整取消完成、检查点及 MySQL 并发/崩溃均须后续 Ready/TDD，完整 AC/trace 仍 planned/not_run。

## 22. S3.14 验证权限、来源接纳与见证绑定（M0 目标）

[ADR-0031](../adr/0031-verification-authority-and-witness-binding.md) 将来源证据接纳、受限控制面内容重算与唯一成功事件绑定分开。来源根须覆盖服务规则要求的执行归属、平台来源及适用分页结束断言；Agent 签名、完整列表或数学检查通过不独立证明这些断言。来源接纳不依赖未来 persist；标准输入登记须匹配同一输出事实。真实根缺失时对应路径禁用，不以文档或自报 trusted 授信。

verify 见证候选只在完整事件请求的私有试算内存在，客户端不能通过开放 data 指定根、authority 或见证令其生效。首次合格成功事件与唯一见证、普通全批联动、原响应及 audit/outbox 同事务提交；候选无独立持久 prepared 状态，整批拒绝时不留绑定，独立 stop/incident/handoff 也不补造该绑定。取消后在途成功事件的准入不代替成功 complete 的观察前证据检查。终态 verify 不补签、不换事件改绑或自动重跑。

新 key 新建或同槽复用 SourceAdmission 仍须当前普通租约/held/fencing、活动归属及无 stop/取消/风险门禁，不能在终态后按本路径补来源。早期见证生成时尚无标准 InputRegistration 不构成撤销豁免：绑定及新成功裁决沿不可变输出槽查验后来登记的当前信任，不改写旧见证读集；关联缺失或矛盾则拒绝核对。

写授权撤销阻未提交候选绑定，已绑定证据另核对来源/输入、根/规则、重算实现及见证自身的当前证据信任；仅停用签发者不等同撤销证据。原已提交同 key 同完整请求在当前认证与归属核验后只读恢复，不重算或重新绑定；历史响应不授当前资格。提交未知保持原身份有界核对。本项不新增 wire 字段或见证传递端点，精确可信根/内容规则/API、规范化、物理锁/CAS 与真实事务须后续 Ready/TDD，完整 AC/trace 保持 planned/not_run。
