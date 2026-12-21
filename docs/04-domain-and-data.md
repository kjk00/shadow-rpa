# 领域、状态机与数据规范

状态：拟定；M0 静态规范一致性复核于 2026-12-02 完成，草案尚未获业务批准。2026-12-03 S1.1 订单边界及 S1.2 商品纯领域实现已完成局部独立复验，单元 146/146、规格 23/23，见 [商品执行记录](test-reports/s1-products-2026-12-03.md)；其余实体和约束仍为逻辑设计，不代表已创建数据库或完成迁移。对应 REQ-TEN-001、REQ-IAM-001、REQ-AUD-001、REQ-ACC-001、REQ-WF-002、REQ-EXEC-001 至 REQ-EXEC-005、REQ-DATA-001、REQ-DATA-002。

## 1. 统一数据规则

S3.21 在 [ADR-0038](adr/0038-local-synthetic-content-source.md) 定义 synthetic 包、manifest 和独立 catalog 的精确身份/修订及 JSON/JSONL 字节规则。登记事实、清单内容与实际文件三方核对；固定顺序的 occurrence 闭包全部成立后才形成完整本地读取，只有已登记空 manifest 与存在的空 shards 目录可表示真零。SHA-256 只校验字节，不替代发布权威；这不创建生产实体/表或完成 REQ-DATA-002 的事务验收。

- 资源 ID、平台外部 ID、订单号、商品号一律为字符串；内部资源采用 UUID，API 格式为小写带连字符 UUID，数据库可采用 BINARY(16)，不得经浮点数转换。tenant_id 仅来自认证上下文，不接受调用方通过业务请求体指定。
- 金额 API 为十进制字符串，数据库为 DECIMAL(20,4)，与三位大写 currency 一起存储。禁止 float；标准订单总额与商品价格为非负数，退款用独立业务语义表示。例：`"123.4500"`。超过精度不截断，返回字段错误。
- 所有权威时间存 UTC，MySQL 使用 DATETIME(6)，连接时区固定 UTC；API 使用带 Z 的 RFC3339。来自平台的时间另保存 source_timezone（IANA 名称，如 Asia/Shanghai）及必要的原始字符串；未知来源时区不得猜测，记录质量错误。
- 字符串使用 utf8mb4；外部标识和幂等键采用明确的区分大小写比较规则。用户展示名称与系统主键分离。
- 数据记录必须带来源平台、账号、采集 job_id/attempt_id 和采集时间。缺失字段不能用空串或 0 冒充真实值；规范必填字段缺失时拒绝该批次并保留脱敏质量错误。

### 1.1 S1 纯数据规范化切片（拟议 Ready 契约）

对应 `REQ-DATA-001`、`AC-DATA-001-01` 的订单子范围，以及 `AC-TEN-001-03` 的纯归属值/复合键子范围。S1.1 的受控浏览器 fixture 只含订单；商品采用 §1.2 的独立向量，不能据订单样本推断商品覆盖。该切片只处理合成输入和可信调用上下文，不访问数据库、队列、浏览器或外部平台。S1.1 已有局部实现；此处为实现输入，仍不表示规范已获业务批准。

- 输入由平台字段映射后的订单字段，加可信 `RecordScope` 上下文构成。上下文含 `tenant_id`、`account_id`、`platform`、`shop_external_id`、`job_id`、`attempt_id`、`batch_id` 和 UTC `observed_at`；租户归属不从不可信订单字段推导。
- 规范值保留字符串 `external_id`；金额输入为十进制字符串，拒绝 `float` 类型输入，金额在领域值中以 `Decimal` 表示且不经过二进制浮点；对外序列化为最多 16 位整数、最多 4 位小数的非负十进制字符串，并补齐 4 位小数。超精度、非法金额或缺必填金额产生字段质量错误，不舍入、不以 0 补齐。
- 来源创建/更新时间必须是包含明确 UTC offset 的 RFC3339 值；保存原始文本和 IANA `source_timezone`，并将同一时间点规范化为 UTC。无效或未知来源时区、缺少 offset 的时间不得按机器本地时区猜测，应产生字段质量错误。
- S1 不维护平台状态词典；必填状态原样保留为字符串，不能把缺失或未识别值默认成任何“正常”状态。按平台解释/映射状态属于后续适配器切片。
- 纯值层定义店铺键 `(tenant_id, platform, shop_external_id)` 与订单键 `(tenant_id, account_id, external_id)`；键比较按字段精确值进行，不执行大小写折叠。该规则不实现查询授权、租户隔离中间件、数据库唯一约束或并发保护。
- S1.1 的纯批次预校验拒绝同一输入批次内重复的订单 `external_id`，不生成可被误认为有效的规范批次值；这只是内存中的值校验，不包含事务、回滚、receipt、持久化计数或数据库唯一性语义。
- 规范化失败只证明输入值未能生成 S1 规范值；整批回滚、receipt、拒绝/持久化计数和运行时租户隔离仍需对应集成验收，不由本切片推断。

#### S1.1 内部 Python 调用合同（拟议）

- `RecordScope` 是不可变可信上下文；`normalize_order(source, *, scope)` 是纯函数，返回 `CanonicalOrder` 或结构化 `InvalidInput`。`source` 与 `scope` 分开传递，所有租户/账号/任务归属只从 `scope` 取值；同名 source 字段不能覆盖这些值。
- `CanonicalOrder.to_dict()` 产生字段名固定的领域映射；`total_amount` 在对象中为 `Decimal`，映射/序列化中为补齐四位小数的字符串。source 原始时间文本和 UTC 时间分别保留。纯值对象提供 `shop_key` 与 `order_key` tuple 属性，分别精确表达 `(tenant_id, platform, shop_external_id)` 和 `(tenant_id, account_id, external_id)`；两者均不做大小写折叠。
- `precheck_duplicate_order_ids(sources)` 的调用前提是 `sources` 恰好代表一个逻辑批次中的订单集合；该函数签名不含 `RecordScope`，因此不负责识别或验证批次归属。它只读字符串 `external_id` 并按精确字符串比较；发现重复时返回 `InvalidInput`，上层不得产出规范批次结果。该纯函数不读取或持久化数据。逐条规范化以展示纯订单键相等，不等于生成或接受一个批次结果。
- 输入质量问题通过 InvalidInput.issues 返回；每项只含稳定字段路径和错误码，不含原值、完整输入、repr 或自由文本。原 fixture 使用 REQUIRED_FIELD_MISSING、MONEY_SCALE_EXCEEDED 和 DUPLICATE_EXTERNAL_ID；重复 ID 错误的字段路径为 external_id。ADR-0005 与边界 fixture 将 INVALID_INPUT 冻结用于其中列明的非法类型、空值/超长值、非法/负数/整数溢出金额、来源时间和时区错误；未列出的输入仍不构成验收覆盖。
- RecordScope.observed_at 必须是带明确 UTC offset 的 aware 时间且为 UTC；实现拒绝 naive 或非 UTC 的可信上下文，避免按进程本地时区解释。订单来源时间按当前固定向量要求使用带 offset 的 RFC3339 形式；未覆盖语法变体仍不构成验收证据。货币在实现中要求三位 ASCII 大写字母，当前固定向量为 CNY。
- 本合同不冻结未覆盖输入的语法规则。特别是 RFC3339 offset 与合法 IANA `source_timezone` 在同一时点不一致时如何处理，仍待规格负责人裁定；在决定前不得新增该情形的行为断言。

固定向量与待执行的行为断言见 [S1 规范数据测试计划](test-plans/s1-canonical-data-v1.md)，统一使用 [受控浏览器合成样本](test-fixtures/controlled-browser-v1.json) 的数据；完整 TDD Red 只能在 ADR-0004 所要求的 Python 3.12/Poetry 环境与锁文件就绪后执行。

#### 2026-12-03 S1.1 边界修订

[ADR-0005](adr/0005-s1-order-boundaries.md) 先行细化边界，并以 [独立订单边界 fixture](test-fixtures/s1-order-boundaries-v1.json) 固定向量：external_id 长度 1..256、status 长度 1..64，不 trim；非空未知状态原样保留；重复预检复用相同 ID 校验。负零统一序列化为 0.0000，金额精确结果不受调用方 Decimal context 影响且不改变该 context。来源小数秒最多六位，不截断；无法表示的 UTC 换算返回字段 INVALID_INPUT。provenance 对支持的嵌套 JSON 对象/数组作不可变快照，to_dict() 返回独立可修改副本；page 在此仅是非权威来源元数据。

以上领域映射并非 OpenAPI OrderRecord 上传 DTO，HTTP 映射尚未实现；S1.1 边界修订没有改变 HTTP/Agent 合同，随后 S1.2 的草案合同对齐见 §1.2。offset 与 IANA 时区不一致仍为未决；UTC 越界断言不裁定该一致性规则。数据库摄取/批次事务、运行时授权及完整 AC 仍须独立完成。

### 1.2 S1.2 商品纯数据规范化合同（实现输入草案）

关联 REQ-DATA-001 / AC-DATA-001-01 / T-DATA-001-01，可信归属值只涉及 AC-TEN-001-03 的纯值子范围。依据 [ADR-0006](adr/0006-product-normalization.md)、[商品测试计划](test-plans/s1-product-data-v1.md) 与 [独立商品 fixture](test-fixtures/s1-products-v1.json) 先审查规格和样本，再编写行为测试、确认 Red 后实施。原受控浏览器 fixture 仍不覆盖商品，S1.1 历史样本和证据不改写。

- normalize_product(source, *, scope) 返回 CanonicalProduct 或 InvalidInput；precheck_duplicate_product_ids(sources) 只校验一个逻辑商品批次中的 ID。公开入口为 shadow_rpa.domain.products，RecordScope/错误类型与订单共享且原订单导入兼容。
- source 必填顺序为 external_id、title、price、currency、updated_at_raw、source_timezone。external_id 长度 1..256、title 长度 1..2048，均为字符串且不 trim；缺字段为 REQUIRED_FIELD_MISSING，存在但非法为 INVALID_INPUT。价格沿用 S1.1 16+4、Decimal/局部 context、不舍入、scale 超限 MONEY_SCALE_EXCEEDED 与负零规则。currency 为三位 ASCII 大写字母。
- 只规范来源更新时间，保留 source_updated_at_raw 与微秒精确 UTC source_updated_at、IANA source_timezone；沿用 S1.1 对无 offset、非法 offset/日历、UTC 越界、超六位精度的拒绝规则。不增加商品 status/创建时间/库存/SKU 语义；offset/IANA 不一致的处理仍未决。
- 输出仅含 tenant_id、account_id、external_id、title、price、currency、source_updated_at、source_updated_at_raw、source_timezone、provenance。scope 决定全部归属及采集时间；page 仅从 source 取非权威元数据（缺少则 null）。来源对象和序列化副本不能改变递归快照。shop_key=(tenant_id, platform, shop_external_id)，product_key=(tenant_id, account_id, external_id)，均 exact 比较。
- 商品预检对缺失 ID 返回 REQUIRED_FIELD_MISSING，非法 ID 返回 INVALID_INPUT，同串重复返回 DUPLICATE_EXTERNAL_ID，空批次通过；它不实现批次事务、归属识别或存储。原订单预检语义不扩大。所有错误只含稳定字段路径和码，不保留原值或整条输入。
- 公共 HTTP 草案同步原始时间必填、金额 16+4 和记录 UTC Z/≤6 位小数秒。商品必须上传 source_updated_at/raw；订单按现有领域规则必须上传 source_created_at/raw 和 source_updated_at/raw。observed_at 不作源版本。内部 to_dict() 并非直接上传 DTO，HTTP 映射及运行校验仍待相应切片。

该子范围不实现采集、HTTP、数据库、队列、浏览器、运行时授权或生产能力；完整 AC 与追踪仍为 planned/not_run。

## 2. 核心实体

所有租户实体除特殊标明外均含 tenant_id、id、created_at、updated_at；关联使用 `(tenant_id, foreign_id)` 复合外键或等价数据库约束，防止应用代码漏过滤造成跨租户关联。数据库约束不能代替 API 授权。

| 实体 | 关键字段与约束 |
| --- | --- |
| tenant | id、名称、状态；组织根实体 |
| principal / membership / role_binding | 用户身份与组织成员关系、角色及资源范围；认证主体与租户成员关系分离 |
| shop_account | platform、shop_external_id、显示名、credential_refs、会话策略、状态；唯一 `(tenant_id, platform, shop_external_id)` |
| agent | 注册设备身份、授权账号池、系统类型、受控能力清单、最后在线时间、禁用状态；凭据仅存哈希/公钥等验证材料 |
| workflow | 名称、平台、可变草稿及 draft_revision；草稿不是可执行发布版本 |
| workflow_version | workflow_id、正整数 version、definition、definition_sha256、DSL 版本、适配器精确版本、发布者；唯一 `(tenant_id, workflow_id, version)`，发布后不可改写或删除被引用内容 |
| job | workflow_version_id、account_id、输入快照、状态、next_eligible_at、deadline_at、max_attempts、attempts_started、retry_budget（仅表达 max_attempts−attempts_started 的派生剩余量）、cancel_requested_at、终结时间；引用固定发布版本。max_attempts 创建时冻结并包含首次 attempt；attempts_started 只随新 attempt 成功 claim 并提交时原子递增 |
| job_attempt | job_id、agent_id、attempt_no、fencing_token、lease_expires_at、状态、开始/结束时间、错误分类；唯一 `(tenant_id, job_id, attempt_no)` |
| account_execution_lock | PK `(tenant_id, account_id)`；递增 token、当前 attempt_id、held/quarantined 状态；claim、续租和释放均锁定该行 |
| step_run | attempt_id、step_id、顺序、状态、开始/结束时间、输出摘要和 receipt 引用；唯一 `(tenant_id, attempt_id, step_id)` |
| execution_event | attempt_id、event_id、sequence、类型、step_id、脱敏数据、payload_sha256；event_id 唯一，`(tenant_id, attempt_id, sequence)` 唯一 |
| ingestion_receipt | attempt_id、batch_id、entity、content_sha256、计数、确认时间；唯一 `(tenant_id, attempt_id, batch_id)` |
| order_record | account_id、external_id、status、total_amount、currency、source_created_at、source_updated_at、source_timezone、provenance；唯一 `(tenant_id, account_id, external_id)` |
| product_record | account_id、external_id、title、price、currency、source_updated_at、source_timezone、provenance；唯一 `(tenant_id, account_id, external_id)` |
| artifact | 对象存储 key、类型、大小、sha256、owner job/attempt、有效期、脱敏状态；禁止把可猜测公开 URL 作为授权 |
| idempotency_record | tenant_id、认证主体、操作范围、Idempotency-Key、request_sha256、状态码及响应摘要；唯一组合键 |
| outbox_event | 事件 ID、聚合 ID、事件类型/版本、payload、投递次数、下次投递时间、published_at；与业务状态同事务写入 |
| audit_event | 主体、租户、动作、目标、结果、请求 ID、时间、原因和受限证据引用；追加写入，普通业务接口不可修改 |
| reconciliation | job_id、调和者、决议、原因、证据 artifact_ids、原状态与目标状态；只调和 uncertain，不执行网页操作 |

原始页面响应不默认持久化。确需保留的原始证据先脱敏、经过允许的采集策略再写对象存储；数据库只保留受控索引。具体保留期限与访问规则见 [安全规范](06-security.md)。

## 3. 任务状态机

S3.1 的首个实现只裁决本节允许边及显式 guard，不涉及数据库、事件账本、租约事务或恢复；其版本输入、拒绝码和验证边界见 [ADR-0008](adr/0008-execution-state-transition-core.md)。本节的完整 job/attempt/step 持久化联动仍需后续真实依赖切片。

2026-12-04 已独立复验现有纯转换实现及补充边界回归，19/19 通过；历史 Red 未核验，不将本轮 Green 视作完整 TDD 或切片 Done。执行范围与证据见 [S3.1 记录](test-reports/s3-state-machine-2026-12-04.md)。

| 当前状态 | 允许目标 | 必须满足的条件 |
| --- | --- | --- |
| queued | leased | 有授权且能力匹配的 Agent；账号空闲；到达 next_eligible_at；事务创建 attempt 和租约 |
| queued | cancelled | 用户具备取消权限；尚无有效执行尝试 |
| leased | running | 当前有效租约上报 attempt.started |
| leased | queued | 已证明未开始且无副作用；旧尝试结束；有剩余安全重试预算 |
| leased | cancel_requested / failed / uncertain | 取消请求、已知不可执行错误、或无法确定执行是否开始 |
| running | waiting_human | 当前步骤进入受控人工等待，存在截止时间和成功探针 |
| running | queued | 仅在安全结清、停止及无活动操作均已证明，且安全重试、策略/时限和剩余预算允许时；旧尝试同事务关闭，重排不消费次数，后续新 claim 创建提交 attempt 时才计数（ADR-0019） |
| running | cancel_requested / succeeded / failed / uncertain | 分别对应取消、全部验证通过、结果已知失败、结果未知 |
| waiting_human | running | 人工处理后成功探针通过且租约有效 |
| waiting_human | cancel_requested / failed / uncertain | 用户取消或可信已知失败；attempt.failed 只有 SAFE = SETTLED∧STOPPED∧IDLE 全部证明时才使 job failed 并安全释放旧活动绑定，SAFE 任一项未证明则使 job uncertain、账号 quarantined；该源态没有直接 queued 边，人工等待/超时本身不构成安全重试（ADR-0019） |
| cancel_requested | cancelled | Agent 确认已在安全边界停止，且没有无法判断的操作结果 |
| cancel_requested | succeeded | 取消被执行端观察前已完成，服务端收到完整可核对成功证据；记录取消竞争，不伪称已取消 |
| cancel_requested | failed / uncertain | 可信已知失败时，只有 SAFE = 结果已结清、执行已安全停止且无活动操作均有证明，才在同一权威事务关闭旧 attempt、使 job failed 并安全释放旧活动绑定；SAFE 任一项未证明则 job uncertain、账号 quarantined。取消命令/审计保留；无论哪种结果都没有直接 queued 边（ADR-0019） |
| uncertain | succeeded / failed / cancelled | 具有 REQ-EXEC-005 调和权限的人提交证据和原因，经审计事务确认 |
| succeeded / failed / cancelled | 无 | 终态不可改写；如需再执行，创建关联的新任务 |

uncertain 是停止调度的安全挂起态，不是“可自动重试失败”。账号锁保持 quarantined；禁止 uncertain → queued/leased/running。调和不能凭空补造采集数据，决议 succeeded 必须能关联完整的结果和核对证据。新任务也不能绕过未解决的账号隔离。

任务重试不复活旧 attempt：旧 attempt 结束为 failed（已知安全失败）或取消；新领取产生新 UUID 和更大的 fencing_token。任务 queued 时可带未来 next_eligible_at，不另造 retry_wait 状态。

## 4. 步骤与执行尝试

S3.8 的 [ADR-0025](adr/0025-durable-rejection-handoff.md) 将 handoff 作为内部持久恢复记录，与任务/步骤状态、业务数据 receipt 和普通响应缓存分开。其保存原可信作用域/key/摘要、合格候选及证据身份、不可变拒绝裁决和 stop 提交快照；原 key 标记仅占用该请求身份，不代表普通事件已接受。首次 stop false→true 仅使原 attempt version +1，已有 stop 为0；handoff 后物化接收/关联及缓存不得再次改变生命周期版本、普通步骤/水位、账号或新持有者。后来关闭、隔离或新 claim 不能覆盖旧提交快照；新可信矛盾另走 ADR-0021。此为目标内部契约，不新增数据库表、wire 字段或已实现能力。

S3.7 的 [ADR-0024](adr/0024-rejected-batch-stop-and-recovery.md) 将原普通事务的合格停止前缀与独立停止事务的当前快照分开：前者必须经过完整结构/活动准入/全账本核验，并早于首个语义非法项；后者重新核验当前身份、历史归属、独立可信结果与启动绑定。回滚 scratch 的 started 不成为持久启动记录，也不凭它证明真实操作来源。独立接收不追加任何普通步骤事件或水位，不改变公开状态、账号、租约、token、receipt/artifact 或重试预算。

| 独立停止时原 attempt 的当前情境 | 停止元数据与版本 | 其他资源 |
| --- | --- | --- |
| running/waiting_human，公开配对和原所有权/token仍一致 | 首次 stop_required false→true 及停止代次使原 attempt version +1；已有 stop 为0 | 保留公开来源；账号/新持有者/普通步骤与账本均0变化 |
| 同绑定已有 incident 隔离及屏障依据已核实，原公开活动配对仍合法 | 可按上一行保存已核实的旧停止要求；缺少既存 incident 依据则矛盾核对 | 已有隔离、风险及动作屏障保持，不降级或释放 |
| 原 attempt 已关闭/退出，账号可已有新持有者 | 只保存 already_closed 的不可变停止接收快照，旧 attempt version0 | 不改旧终结/确认，不影响新持有者 |
| 原 attempt 仍活动但所有权已释放/换人或配对矛盾 | 拒绝并保持停止、授权核对 | 不猜测修复，不自动隔离新持有者 |

同事实重传不重复接收/增版本；同事实对应另一个合格原拒绝请求只可追加不可变候选恢复关联。同 scope/key 异摘要已占索引或缓存时，本次候选的 scope/key/digest/原拒绝裁决快照仍原子保存于停止接收下：新候选关联+1，原单 key 恢复索引与旧缓存0变化，也不授覆盖或原缓存恢复权。独立停止接收记录不是业务数据 receipt，不授清扫、续租或终结例外；已核验的新风险/同结果矛盾仍须 ADR-0021。

S3.6 的 [ADR-0023](adr/0023-step-service-state-linkage.md) 将七类步骤事件映射到成功活动批次中的服务聚合，沿用既有步骤边和固定发布顺序：

| 步骤事件 | job / attempt 联动 | 账号处理 |
| --- | --- | --- |
| step.started / step.succeeded | 正常保持 running；取消后禁止新 started，仅有权在途 succeeded 可记录且 job 保持 cancel_requested；成功步骤不直接终结任务 | 保留 held，不释放 |
| step.waiting_human | 非取消且未停止时 running/running → waiting_human/waiting_human | 保留 held |
| step.resumed | 非取消且未停止、可信探针通过后 waiting_human/waiting_human → running/running | 保留 held |
| step.failed / 活动 step.cancelled | 只建立 attempt 停止屏障，保留原公开状态；waiting_human 来源不伪造 resumed，后续终结另验 | 保留 held，不推导可重试或已安全释放 |
| step.uncertain | 步骤、attempt、job 同事务 uncertain，关闭原 attempt 并保留原证据/终结快照 | 同事务 quarantined |
| pending 的 step.cancelled 清扫 | 按当前最早 pending 顺序记账，不改变既有结局、隔离或确认 | 不变 |

每个新增事件使对应步骤版本及连续水位各 +1；该事件实际改变的 job/attempt/账号聚合各 version +1，无变化则不增加。同一批 wait→resume 即使末态回到 running 也累计两次版本变化，不能按批末差异合并成零或一次。未知关闭后的同批清扫仅增加步骤/水位；已提交重放零投影，缓存响应水位与当前持久水位分开。任一后项非法则普通步骤/状态/版本/账本整体回滚；可信风险由 ADR-0021 独立处理，无风险停止的拒绝后持久屏障/恢复仍是实现 Ready 门禁。

S3.5d 的 [ADR-0022](adr/0022-terminal-attempt-cleanup.md) 限定 failed/uncertain 终结后的清扫：当前身份与历史绑定有效，独立清扫窗口内、未 confirmed/sealed、完整步骤快照无 running/waiting_human，才允许最早 pending 的连续前缀逐一 cancelled。N 条新增事件使旧账本连续水位 +N、N 个步骤各 version +1；旧 attempt 状态/确认/资格/version、job、账号锁及新持有者均不变。水位独立锁/CAS，不以旧 attempt version 零增量省略并发核验；后项失败整批回滚。未 started 就终结也不补造 started；清扫不改隔离或原结局，不增加 receipt、token 或次数预算。真实持久化仍未实现。

步骤状态集：pending、running、waiting_human、succeeded、failed、cancelled、uncertain。正常转换为 pending → running → succeeded；running 可进入 waiting_human，探针通过后回 running；running/waiting_human 可因已知失败、确定取消或未知结果进入对应状态。尚未执行的 pending 步骤可标记 cancelled，成功步骤不可回退。一个 attempt 内不隐式重跑成功步骤。

attempt 状态使用 leased、running、waiting_human、succeeded、failed、cancelled、uncertain 子集；cancel_requested 是 job 命令状态，心跳返回 cancel 指令，避免将请求误作执行结果。所有步骤事件必须与已发布流程中的 step_id、顺序及允许转换一致，拒绝跳步、回退和伪造流程外步骤。

S3.2 先按 [ADR-0009](adr/0009-event-sequence-planning.md) 定义事件序号/重放纯追加计划：输入是可信上层提供的同 attempt 完整连续摘要历史与 1..100 条新摘要；三元组 event_id/sequence/payload_sha256 全同才重放，冲突优先于缺口、整批拒绝不留新增计划。纯层只检查给定历史/批次，不能证明 execution_event 的跨 attempt 全局 ID 唯一、原始事件语义、数据库原子性、租约或状态联动；真实 MySQL 约束与事务仍是后续验收。

2026-12-04 该纯计划已观察实现前目标 API 缺失 Red，并独立 Green 52/52；全量单元 301/301、规格 33/33，见 [S3.2 记录](test-reports/s3-event-sequence-2026-12-04.md)。该结果不改变上述后续验收边界。

S3.3a 按 [ADR-0010](adr/0010-execution-evidence-contract.md) 先对齐事件信封和完成证据：step.* 必带 step_id，attempt.* 禁带；step.uncertain 显式表达步骤未知，失败事件需 data.error，未知事件需 data.uncertain_reason。该历史 Schema 切片不实现状态映射；后续 ADR-0012 已明确 step.uncertain 同事务传播到 attempt/job uncertain 和账号隔离、complete 仅同结局确认。取消观察协议、版本及隔离原子事务仍是服务 Ready 条件，不由 Schema 通过推断。

S3.3b 的 [ADR-0011](adr/0011-step-event-projection.md) 先定义七种 step.* 的单事件纯裁决：输入一个步骤快照、事件摘要、绑定该三元组的可信 facts、期望版本及取消命令；接受返回步骤版本 +1 与停止/隔离意图。取消时禁止新 started/waiting_human/resumed，允许记录有核对证据的在途结果，pending 清扫需要取消授权且不要求当前步骤。waiting_human 必须先探针恢复才可成功。失败、取消、未知或取消中的接受结果要求停止，未知额外要求隔离；它们只是计划，不证明整体状态或账号锁已更新。原始事件 data/时间不能授予 facts。

该入口不改变 job/attempt，不裁决三个 attempt 事件，也不能直接循环写库充当整批接收；全批试算/拒绝、重放过滤、全流程当前步骤的核验、job 取消粘滞落库及 complete 终结/unknown 传播继续按 ADR-0011 §5 独立 Ready。单步骤纯层通过不代表这些门禁通过。

2026-12-04，本单事件子范围在独立 Ready 与 168 项缺失 API 实际 Red 后实现，独立目标 168/168、全量单元 469/469、规格 128/128；见 [执行记录](test-reports/s3-step-event-2026-12-04.md)。没有修改既有 S3.1/S3.2 源码，未接入事件服务、数据库或真实执行，完整 AC/trace 继续 planned/not_run。

业务决策人已选择 [ADR-0012](adr/0012-execution-lifecycle-decisions.md) D1a–D9 的方案 A。ADR-0019 仅细化三个 attempt 事件、重试次数及本事件范围的版本增量；完整执行域和协议仍需补齐可信取消/重试事实、完整终态联动、停止后事件白名单及 fail-closed 恢复。在完整状态/事件矩阵及内部合同 Ready 前不实现完整 reducer，也不将局部版本规则推导为全局算法。

## 5. 账号互斥与 fencing 事务

S3.5c 的 [ADR-0021](adr/0021-safety-incident-admission-and-recovery.md) 将可信风险的独立登记与普通事件提交分开：拒绝原批次不产生部分步骤投影或消费事件序号，风险登记与同账号安全屏障必须原子持久化。已终结旧 attempt、原终结/确认快照、receipt、步骤、水位、token 和次数预算不因 incident 被改写；每个新增未解决风险使账号安全聚合 version +1，当前活动 attempt 首次设置粘滞动作屏障时仅内部 metadata/version +1，已有屏障不重复增加。账号已有新 attempt 时，隔离当前账号并阻断继续执行，不伪报当前浏览器已停止；job/attempt/step 公开状态不由本接收事务迁移。风险接收、幂等响应及 audit/outbox 沿统一账号锁序串行化，原子性和并发仍须真实 MySQL 验收；具体资源增量与重复规则以 ADR 为准。

S3.5a 的 [ADR-0019](adr/0019-attempt-event-and-retry-matrix.md) 细化三个 attempt 事件：新 started 仅 leased/leased、权威水位0且无已确认开始或步骤、无取消/stop/quarantine；取消先登记则拒绝新 started，已有同事件只读重放不重新投影。failed/uncertain 仅从一致的活动配对进入；可信 known failure 使 attempt.failed，若 SETTLED/STOPPED/IDLE 任一未证明，则 job.uncertain、账号 quarantined。安全证明齐备时，只有 leased/running、策略/时限/预算与安全重试证据全部允许才 job→queued，leased 另需未开始和无副作用证据；waiting_human/cancel_requested 不直达 queued。attempt 事件不改 step 行状态/版本，不制造清扫。

每 job 创建时冻结正整数 max_attempts（包含首次）及 attempts_started=0；活动 attempt 要求1≤attempts_started≤max_attempts。budget_remaining=max_attempts-attempts_started，retry_budget仅为该派生量，不双写权威计数。失败关闭/重排不创建 attempt、不增加次数；后续 claim 原子创建新 UUID、严格更高账号 token 和次数+1。按 M0 Ready 的 [ADR-0060](adr/0060-claim-operation-identity-and-response-recovery.md)，当前未发布 v1 的 claim 使用必需 Idempotency-Key 区分逻辑操作，相同 ClaimRequest 本身不代表同一操作；响应丢失沿原 key/请求恢复。OpenAPI 已同步该 header 形状，但服务事务与实际恢复尚未实现或验收。

本事件子范围只规定接受新事件连续水位+1，job/attempt/account_lock各自实际聚合变化时version+1，同资源多字段只增一次，无变化资源不增；已提交同事件重放或普通拒绝不投影、不改水位/计数，可信风险的独立incident不能冒充普通事件已接受。具体版本字段/迁移、完整step联动和真实MySQL验收继续后续门禁。

S3.3d 的原始事件请求边界见 [ADR-0015](adr/0015-event-batch-request-boundary.md)：在重放过滤前只允许单条 attempt 事件或1..100条 step 事件，禁止混批、多 attempt 和拆分重排。两类共享同一 attempt 连续账本；attempt.started 先单独确认，之后 step/attempt 仍沿同一水位推进。Schema 不验证账本、状态、租约或摘要；结构合法的纯 step 重复仍留待409冲突校验，不以uniqueItems代替。已提交同key原响应返回与新key请求的租约门禁分别验收。

S3.3c 全批纯步骤投影的内部合同见 [ADR-0014](adr/0014-step-batch-projection.md)：输入完整发布顺序的步骤快照和 S3.2 新摘要后缀，先全量校验绑定，再在私有状态逐事件推进；后项拒绝返回空变更和原水位。顺序由当前试算状态派生，停止后的唯一在途结果和按序清扫分别需要可信独立授权，不伪造普通执行许可。每事件仅给步骤版本 +1 的计划，不包括 job/attempt/锁的终态、版本或事务。其独立 Ready/Red/Green/Review 已通过，见[执行记录](test-reports/s3-step-batch-2026-12-04.md)，服务联动仍需 ADR-0012 门禁。

claim 可先以非锁定候选查询定位 job/account，但不能据此授予执行资格。在短事务内先锁 account_lock，再锁 job 并重新核验候选、归属、状态、能力和账号可用性；冲突时回滚并选择其他候选，不能先锁 job 再等待账号锁，也不能长时间持锁等待浏览器。若账号无活动/隔离锁，则增加该账号 token，创建新 attempt，并原子更新 job、锁和租约。token 不要求连续，但必须按账号严格递增，API 以正十进制字符串传输，禁止客户端算术或自行生成。

取消命令及观察记录按 [ADR-0017](adr/0017-cancel-command-observation-contract.md) 冻结逻辑合同：服务端 command 绑定 tenant/job/agent/attempt/fencing；观察回执只采样一次同事务权威连续事件水位。统一锁序为需要时先预约幂等 key，再按 account_lock → job → attempt → cancel_command → event_watermark → 发布顺序 step 行 → UUID 稳定顺序 receipt 行锁定实际存在的资源；最后同事务写幂等响应、audit/outbox。取消、claim、续租、事件、观察、complete 和过期扫描均遵守相同顺序并在锁内重核。首次账号锁行建立、精确索引及真实 MySQL 竞争/崩溃性质仍需服务切片验证。

回执的 observation_id、command/attempt/fencing、observed_at 与 observed_event_sequence 不可变；历史事件重放不增加水位，同命令新 key 确认须重新通过当前租约门禁且只返既有回执，已提交同 key 同请求只读重放沿用原响应。取消后的 succeeded 还须核验当前命令、归属、租约、完整成功证据及其事件均位于观察水位内；水位本身不证明真实外部动作时间。缺乏可信结果且可能有副作用时保持 uncertain/quarantine；查询不续租、不解隔离。具体表迁移、运行鉴权、状态/版本与真实事务尚未实现。

普通 heartbeat、events、records 以及改变执行结果的 complete 都必须同时校验认证 agent_id、tenant_id、attempt_id、当前 token、数据库 now < lease_expires_at、job/attempt 状态和账号锁。续租只能延长尚未过期的当前租约，不能将历史租约复活。fencing 不允许客户端时间覆盖服务端时间。已关闭 failed/uncertain attempt 的限权同结局确认按 ADR-0020 检查历史绑定及独立有限资格；该例外不允许任何新执行结果写入。

FencingToken 的本地格式切片见 [ADR-0018](adr/0018-fencing-token-wire-format.md)：完整值只含 ASCII 数字、首位1..9；拒绝前导零、空白、换行及非字符串，不先 trim 或转整数来掩盖非法输入。共享 Schema 全部直接及嵌套引用使用同一规则；本轮仅修正绝对末尾，不新增业务长度或数据库数值范围，也不实现比较、递增或租约校验。后续存储预算及整数语义须另行 Ready/实测。

普通终结 complete 的状态更新、释放/隔离锁、审计和 outbox 在同一事务提交；已关闭 failed/uncertain 的同结局确认仅按 ADR-0020 写确认元数据，不再处置 job/账号锁。取消与完成竞争采用相同行锁顺序决定，不接受最后写入者覆盖已确认终态。过期扫描器按同一规则锁行：确认尚未开始才安全排队，其他情况 uncertain。

## 6. 数据摄取与幂等

S3.11 的 [ADR-0028](adr/0028-origin-context-grant.md) 区分不可变 InputRegistration 修订、canonical Origin 和共享授权组。登记须服务独立核验标准输入成员及归属，客户端摘要/计数或纯格式检查不够；这也不单独证明商家页面或分页真实性。信任 epoch 不属于不可变 Origin 身份，撤销不能重绑原 receipt。多个 context_id 只作为同 Origin 同授权组的别名，不能更换输入或获得新额度。授权关闭/撤销与输入信任撤销分别处理，历史摄取、计数和确定响应保留；真实表结构/规范化/迁移未实现。

S3.10 的 [ADR-0027](adr/0027-receipt-persist-provenance.md) 细化 receipt 的不可变可信来源：tenant/account/job/attempt、固定发布版本/定义、persist 步骤及顺序、entity、规范 source 引用及该 attempt 的同源运行输入均由服务核验。客户端声明与纯值 RecordScope 不证明运行来源。各 persist 的唯一 receipt 集 R_p 互斥且合并为完整 R，accepted_count 只累加对应唯一 receipt 的原计数；一个 receipt 不得迁到另一来源或重复累计。相同 batch 异来源冲突，合法同来源多批仍共享 ADR-0026 的预算。旧数据缺来源时保留事实并授权核对，不按同名步骤猜补；精确内部来源协议与迁移尚未 Ready。

S3.12 的 [ADR-0029](adr/0029-persist-member-coverage.md) 在上述来源前提已由调用方独立核验后，增加逐 persist 的 occurrence 覆盖子门禁：每一步输入成员与其 receipt 实际摄取成员必须集合精确相等，重复、遗漏、异成员同数量均拒绝；同登记被多个步骤引用时各步分别覆盖，不跨步去重。标准库纯层只返回不可变覆盖摘要或阶段错误，不保留输入引用，也不将通过结果解释为来源真实性、完整 verify/complete、数据库原子性或业务成功。该局部子范围按 Ready → Red → 实现 → 独立复验推进，完整持久化和 AC/trace 仍未完成。

S3.9 的 [ADR-0026](adr/0026-attempt-receipt-budget.md) 冻结内部目标：R 是同 tenant/attempt 全部已提交唯一 ingestion receipt 集，U=|R|，共享上限1000。新增 batch（包括全 unchanged 或同内容新 batch_id）提交后 U 恰+1；同 batch/entity/核验内容合法复用保持原 receipt 和计数，U不变。batch 绑定还须核验 entity 与实际 records 内容，content_sha256 不能替代完整请求摘要。原 key 同内容已有响应可在当前鉴权/可见性通过后只读恢复；新 key 必须满足当前 lease/held/fencing/风险门禁，取消或 stop 后拒绝。新 receipt、预算成员/代次、业务行/观测、原响应及 audit/outbox 同事务，不增加生命周期版本或事件水位。满额拒绝新摄取，失败/取消/省略引用均不退还预算，不删除已确认数据。计数与权威成员不一致时阻断新摄取并授权核对，禁止归零或截断证据。

S3.5b 的 [ADR-0020](adr/0020-terminal-attempt-confirmation.md) 将原终结证据、job/锁处置快照及确认资格绑定该历史 attempt。有效配置下资格与关闭事务同建；有限窗口缺失或非法时只禁用新确认，不阻止失败终结/未知隔离。首次确认原结局后只写确认元数据、attempt version +1，并封闭普通事件账本；当前 job/账号锁/新 attempt/步骤/预算/水位不变。原 failed attempt 与后来 uncertain/重排/调和 job 必须分别保留，响应 job_state/account_lock_state 取原终结事务快照。重复确认无状态/版本增量。具体表结构、可信证据、有限期限配置、幂等原子性和真实事务仍未 Ready，完整 AC/trace 保持 planned/not_run。

记录批次按最多 500 条、单请求编码后最多 2 MiB（初始合同上限，M1 验证）上传；任一记录校验失败则整批拒绝，不部分提交。订单/商品外部 ID 在单个批次内不能重复；跨批重复使用业务唯一键合并。批次身份为 (tenant_id, attempt_id, batch_id)，固定绑定 entity 与已核验的规范化 records 内容/content_sha256；同身份同 entity 同内容仅在适用授权下复用原 receipt，不同 entity 或内容为冲突，保留既有409合同。完整请求摘要仍独立核验。

新记录插入；已有记录仅在 source_updated_at 更晚时更新业务字段；相同版本同内容计 unchanged；相同 source_updated_at 但内容冲突返回 409 DATA_VERSION_CONFLICT；旧版本计 unchanged 且保留摄取审计，不覆盖新数据。所有记录仍记录最近观测来源，禁止将抓取时间当作源更新时间。

receipt 的 accepted_count = inserted_count + updated_count + unchanged_count，rejected_count 在已接受批次中恒为 0。入库事务同时写业务行、receipt、预算成员、原响应、审计及 outbox；最终任务失败不会偷偷回滚已确认的独立批次，查询应展示“部分数据已接收”及对应 job 来源。最终 verify 必须核对 receipt 身份、精确成员集和预期计数，不能仅比数量或以浏览器点击成功作完成依据。

按 ADR-0010，完成请求的 receipt_ids 必填、唯一；succeeded 须精确覆盖本 attempt 全部已确认 receipt，其他 outcome 可引用已确认子集而不影响服务端保留实际全集。无 persist 或已证实零输入的 persist 可用空集合；零输入不调用 records、不制造空 receipt，不能把异常空页当作成功零条。步骤/receipt 绑定、归属、集合等同性及 verify 证据需后续上下文校验。receipt 总量按 ADR-0026 限于既有完成请求最多1000项的可表示范围；预算权威存储与精确并发协议仍须在执行/持久化 Ready 前冻结，不得截断、分页或拆分成功完成证据。

检查点尚无冻结字段、DTO 或端点。后续应明确事件水位、状态版本、receipt/step 与 attempt/fencing 绑定，并区分 records 提交和随后事件投影的事务组；不能把两个请求视作天然原子。检查点用于恢复后核对已确认进度，不赋予跨步骤自动续跑、旧租约写入或复活旧 attempt 的资格；实际原子性与故障恢复须真实 MySQL 验收。

S3.13 的 [ADR-0030](adr/0030-successful-completion-evidence.md) 将逐项 verify 见证绑定其固定定义及实际来源/成员/计数依赖，成功候选另核对当前完整 R、逐步覆盖和最新事件水位。相同条数不代表相同 receipt/occurrence，records 不推进事件水位也不免除成员竞争核对。输入信任撤销阻断依赖它的新成功，组写授权关闭/撤销本身不推翻历史摄取证据；已提交成功响应与后来风险分别保留。提交点须重读适用安全与授权门禁，拒绝候选不回滚已摄取数据或自动改写 outcome。真实验证器、存储/CAS 和原子终结仍未实现。

S3.14 的 [ADR-0031](adr/0031-verification-authority-and-witness-binding.md) 增加独立来源接纳与见证原子绑定的逻辑身份：接纳固定原执行输出槽、实际成员/内容及可复核证据，不依赖未来 receipt；标准 InputRegistration 与它须指向同一事实。重算候选只存在于完整普通事件请求私有试算中，不持久、不分配有效见证身份。verify 执行槽、见证与成功事件双向唯一，其绑定与全批账本/步骤联动/原响应/audit/outbox 同提交；后项拒绝或必写失败不留下局部绑定。单独接纳不推进生命周期、水位、receipt 或预算；见证绑定本身也不重复计算事件版本增量。实体、索引与事务仍为目标合同。

## 7. 索引、迁移与恢复

S3.15 的 [ADR-0032](adr/0032-non-empty-content-assessment.md) 仅冻结纯函数适配值 `{source_ref, member_ids, rows}` 及行封装，不是来源登记、持久化或 wire 格式。完整局部形状/预算、occurrence双射及固定引用通过后才裁决非空；结果只含 passed、row_count 和内部错误码，不保留行内容、成员或来源串，不构成 SourceAdmission 或 BoundVerificationWitness。

必要索引包括 job `(tenant_id, state, next_eligible_at, created_at)`、attempt `(tenant_id, agent_id, lease_expires_at)`、event `(tenant_id, attempt_id, sequence)`、outbox `(published_at, next_attempt_at)`、业务唯一键和审计 `(tenant_id, created_at, id)`。精确索引与查询计划在实现切片中验证，不提前宣称容量。

数据库迁移应版本化，先兼容扩展、回填、切换，再收缩；发布流程版本和审计不随普通清理删除。M4 必须验证 MySQL 备份恢复、对象索引一致性、outbox 重投递和 Redis 丢失恢复。恢复后先隔离原活动执行账号，再根据证据处理未决 attempt，不能直接恢复运行状态。

2026-12-04 生命周期补记：ADR-0012 D7–D9 已选 A，主代理按授权明确 D3 同事务关闭 attempt 并使 job 安全挂起 uncertain、同结局 complete 必需确认、停止后唯一在途终态与按发布顺序 pending 清扫。已隔离的账号仅可在授权调和证实结果已结清、旧 attempt 已 fencing 且无活动操作的同一事务释放；普通迟到上报/清扫不得解锁。仍待精确 DTO、版本及真实事务证据，完整 AC/trace 保持 planned/not_run。

S3.16 的 [ADR-0033](adr/0033-persist-count-content-assessment.md) 仅定义单个固定persist与实际给定source快照的原生Python适配；计数只在完整内容、逐步receipt覆盖及固定引用同时成立后返回。该本地值形状不是生产wire、CanonicalOrigin编码或实际摄取证明，不接收预计算信任标签。

## S3.17 required_fields 给定标准内容纯层（2026-12-11）

按 [ADR-0034](adr/0034-required-fields-content-assessment.md) 推进。固定order/order_canonical_utc_v1和product/product_canonical_utc_v1，仅校验业务字段本地适配。完整元数据扫描不表示归属已鉴权；其他时区/offset及无规则额外声明返回政策能力不可用，不改变领域normalize规则。完整42条AC/trace、服务/真实事务、商家UAT和生产验收继续planned/not_run，草案不标业务批准。

S3.17后继执行：独立续核59项冻结输入及37项实际缺模块Red后，主代理授权仅新增 required_fields.py；冻结ADR/计划/行为测试保持原字节。独立目标37/37、全单元873/873及214组风险探针通过。首次完整规格6项精确源码库存失败原样保留，主代理仅维护6处库存guard并追加两份successor及必要传递摘要，旧清单、原16项非缓存源码、终结确认guard与trace不改。独立最终规格733/733通过，实现审查见[测试报告](test-reports/s3-required-fields-content-2026-12-11.md)和[审查](reviews/s3-required-fields-content-2026-12-11.md)。冻结ADR保留其就绪前历史状态，本段及后继证据说明实际推进；不扩大UTC/Z业务字段纯层范围，完整AC/trace、真实来源/归属权限/事务、商家UAT和生产验收仍planned/not_run。

## S3.18 权威内容读取与受限适配边界（2026-12-11）

依据 [ADR-0035](adr/0035-authoritative-content-read-boundary.md)。固定输出/清单修订、分片全集、occurrence→原值映射及count的完整R_p构成本次局部读集。清单权威须来自独立受权发布/登记绑定，不能由已读对象反算清单。适配保留精确类型、值、完整payload和既定顺序；Python相等、相同条数或摘要不能单独证明无损或读齐。 完整42条AC/trace保持planned/not_run，业务UAT/生产验收另列，草案不表示业务批准。

独立冻结后实际完成144个合成案例、22组串行顺序的目标8/8与完整规格741/741，独立风险探针58组通过。旧业务源码、已有测试、wire/Schema/示例、依赖与42条trace均保持原字节；本轮为有限M0逻辑核对，不称业务TDD。执行身份与范围见[测试报告](test-reports/s3-content-read-boundary-2026-12-11.md)及[独立审查](reviews/s3-content-read-boundary-2026-12-11.md)。下一实际读取切片仍须先明确存储/原件格式、清单发布验证依据、受权读取/映射实现及精确预算/恢复API，再独立Ready/TDD；真实来源、服务事务、业务UAT和生产验收不升级。


## S3.19 给定原生快照无损对应纯层（2026-12-11）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，依据 [ADR-0036](adr/0036-native-content-correspondence.md) 收敛 ADR-0035 §4 中可独立实现的给定值对应检查。输入为两个 ADR-0032 原生快照及固定 source 和五项显式预算；分别完整验证后，核对 occurrence 清单和行序、完整 payload 类型/值、dict 插入顺序及有限 float 的 signed zero。封装键顺序不影响对应，合法空集可对应通过；拒绝只返回脱敏代码，不保留输入。

本轮先冻结精确 API、阶段/首错及预算合同，经独立测试与审查 Ready 后才写测试并实际观察缺失行为 Red，再授权唯一新模块实现。该纯层不读取原件、不证明来源/清单权威或实际全集，不取代必要元数据映射、权限/信任、真实存储与事务。开发、测试、审查写域分离；执行证据后续另记，完整42条AC/trace及服务、业务UAT、生产验收仍planned/not_run，草案不表示业务批准。


S3.19执行记录：冻结ADR SHA-256 64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5、计划7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048及28项行为测试后，独立实际缺模块Red为28 failures/0 errors，才授权唯一新模块。独立目标28/28、全单元901/901通过；首次规格回归6项精确库存失败已保留。主代理维护六处库存及两份新successor，首次最终回归另暴露遗漏的safety库存长度20→21，已单独补录该维护遗漏及失败，未改业务源码或冻结测试；最终规格与审查结果后续另记。见[测试报告](test-reports/s3-native-correspondence-2026-12-11.md)和[独立审查](reviews/s3-native-correspondence-2026-12-11.md)。完整42条AC/trace、实际原件读取/来源与受权适配、服务事务、业务UAT和生产验收状态不升级。


## S3.22 给定 synthetic JSONL 单行有界解码（2026-12-12）

S3.22按 [ADR-0039](adr/0039-bounded-synthetic-row-decoding.md) 保留 JSON 到原生类型、payload 键/数组顺序、Unicode 码点和有限 float signed zero。解析时在构造前逐 token 计 depth/node/text/integer 预算，结果私有树深冻结，copy_row 每次交付独立原生副本。它只验证给定单行，不能由单行预算推导整包完整性或来源。


S3.23按 [ADR-0040](adr/0040-synthetic-source-runtime-contract.md) 将固定D/已确认producer/output槽、独立catalog、manifest和实际JSONL闭包连接至精确运行接口。不可变发布事实与可撤销当前授权/证据信任分开，历史登记不随当前资格追写；共享node/text资源在构造每行内容前计费，不能逐行各用完整预算冒充整包上限。
