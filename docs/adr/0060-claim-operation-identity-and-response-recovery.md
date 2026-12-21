# ADR-0060：claim 操作身份与响应丢失恢复

状态：M0 内部协议目标 Ready；摘要/解析边界扩展已由开发/测试/审查独立复核。日期：2026-12-21。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，并关联 REQ-EXEC-003/004、REQ-AGT-001、REQ-DATA-002。此 Ready 冻结内部身份、恢复及摘要规范与向量边界；不表示跨语言 parser/JCS 运行实现已验证、服务/Agent 已实现或任何业务 AC 已验收。

## 1. 背景与决策

当前 `POST /api/v1/agents/claim` 没有操作身份。若 claim 事务已提交而 HTTP 响应丢失，Agent 不知道新 attempt_id；相同能力请求不能证明是同一次领取。再次以新操作领取可能创建另一个 attempt、再消费预算并推进账号 fencing token。ADR-0019 已明确该恢复协议未冻结，不能套用 events/complete 的幂等响应规则。

**决定：每次逻辑领取使用由 Agent 生成并持久化的 `Idempotency-Key` 作为 claim operation identity。** 同一逻辑操作的网络重试、进程重启恢复和同一队列投递的重复处理必须复用原 key 与原 ClaimRequest；Agent 要开始一个独立的新领取操作时生成新 key。仅相同 ClaimRequest 不复用身份，也不能用能力集合推断身份。

每个操作身份作用域为 `(tenant_id, authenticated_agent_id, operation_scope="agent_claim", Idempotency-Key)`。tenant/Agent 只取自当前认证上下文，不接受请求体影子值。身份与 ClaimRequest 的规范化摘要绑定：同 key、同规范化请求表示同一操作；同 key、异摘要为冲突，不得覆盖首次记录或创建另一 attempt。不同 key 是独立操作，仍须通过全部当前 claim 门禁。

摘要必须覆盖 ClaimRequest 的全部已定义字段，并按 RFC 8785 JSON Canonicalization Scheme (JCS) 生成 canonical bytes，再对 UTF-8 bytes 计算 SHA-256；摘要身份使用固定 32-byte digest 的等值比较。HTTP Idempotency-Key 不纳入 body digest，而与认证作用域、operation scope 和该 digest 一起确定 operation identity。

原始 JSON 文档解析阶段在任何对象层级、所有字符串属性名和值中，必须拒绝重复对象键（包括 JSON 转义后解码为同名的键）、非法 UTF-8 与无法无损表示的孤立高/低 surrogate；不能让解析器静默覆盖重复键或替换非法码点。合法 surrogate pair 对应的非 BMP Unicode scalar 允许正常处理。其后按 ClaimRequest Schema 验证，未知字段、缺失字段、null/错误类型、枚举或长度错误必须在摘要前拒绝。JCS 对对象属性使用 RFC 8785 规定的 UTF-16 code unit 排序；只移除 JSON insignificant whitespace 并作规范 JSON 字符串转义。字符串值不得 trim、改大小写或做 Unicode 归一化；解码后码点序列不同即摘要不同，等值 JSON 字符转义在解析后摘要相同。`dsl_versions` 与 `adapters` 数组按输入顺序编码，保留重复项，不排序或去重。

当前 ClaimRequest 只含字符串、枚举、对象与数组，没有 JSON number 字段；数字规范化不作用于当前请求。未来若增加数字属性，须先审查 JCS binary64 number model 是否可无损表达 schema 域，否则新增协议决策和向量后方可扩展，不能静默转成浮点或沿用语言默认 encoder。

跨语言固定输入、预期 canonical UTF-8 bytes、digest 以及等价/不等价关系见[测试向量](../test-fixtures/s3-claim-response-recovery-vectors-v1.json)。该夹具固定协议向量与预期关系，不证明任一 Agent 或服务已实现 JCS。CR-CANON-09 是独立 JCS 排序原语探针：当前 ClaimRequest 只允许 ASCII schema 属性名，因此该 probe 不属于有效 claim body，也不产生 claim body digest；它锁定 JCS 的 UTF-16 code unit 排序，并提供 canonical UTF-8 hex 与原语输出 SHA-256 供跨语言复算。其余重复键与 surrogate rejection 使用 raw JSON 文本向量，避免夹具解析时已丢失重复成员。服务 Ready 仍需用独立 checker/运行测试验证 raw parser rejection、JCS canonicalization 和 SHA-256 实现对全部向量一致。RFC 8785 为该内部 wire identity 算法输入规范，不要求项目增加依赖包；实现语言选择必须经向量一致性验证。

## 2. 重放与恢复

候选恢复接缝为 claim POST 同 key 重传；本 ADR 不排除经 Ready 比较后增加只读查询。Agent 收到响应前断线、连接重置或进程重启后，必须保留原操作身份与原 ClaimRequest，不得把网络错误当作创建失败。任何重传或查询先核验当前认证、tenant/Agent 作用域、凭据吊销与请求摘要；key 本身不是 bearer capability，不能越过认证、吊销或资源可见性。下表规定内部裁决目标，不规定 HTTP 状态码或 envelope。

| 权威操作记录 | 同 key、同摘要重传的目标结果 | 创建副作用 |
| --- | --- | --- |
| `unreserved`：权威证明该 identity 从未取得 reservation，且不存在相关 reservation、claim attempt、job→leased、账号 token/held 变化、预算增量、待裁决事务或非终态墓碑 | 当前请求可取得唯一 reservation；候选选择只能在 reservation 后开始 | 尚无创建 |
| `reserved`：候选选择前已取得唯一 reservation | 同 key 同摘要请求归并到此 reservation；不得新建第二个 reservation | 尚无创建 |
| `processing`：reservation 下正在选择候选或核验准入 | 同 key 请求只观察/等待同一 reservation，不并行选择候选 | 尚无已提交创建 |
| `no_candidate`：reservation 下当前无候选或候选暂不可领 | 保留同一 reservation 为非终态；同 key 后续请求可串行重评 | 本次不创建 attempt、不增加预算/token/resource version |
| `rejected_without_creation`：operation 已权威终结且有稳定终结理由 | 返回该操作终结裁决；不得用同 key 改选 job | 不创建 attempt，不增加预算或 token |
| `rolled_back_without_creation`：权威事务结果证明创建未提交且无残留副作用 | 返回回滚终结裁决；新一轮领取须新 key | 不创建 attempt，不增加预算或 token |
| 已提交成功且当前主体仍有权读取历史结果 | 返回首次提交的不可变 ClaimResponse 快照 | 不创建 attempt，不增加预算/token，不延长原 lease |
| 已提交快照清理、墓碑保留 | 表达历史 claim 已提交但完整快照不可恢复；不能重新构造或重跑 claim | 不创建 attempt，不增加预算/token |
| 同 key、不同摘要且当前主体有权完成冲突裁决 | 幂等冲突，不覆盖原裁决；无权/不可见时先执行当前可见性拒绝 | 不产生创建副作用；不得泄漏原记录存在性 |
| `commit_unknown`：reservation 已存在或有提交边界证据，但无法证明 committed 或无创建终结 | 只允许沿原 identity 继续权威核对；结果不得当作成功/回滚。核对来源与谁可推进状态由受限服务恢复流程负责，不由客户端查询次数改变 | 不把未知折算为回滚，不创建第二个 attempt，不推断预算/token/账号锁为零变化 |
| 查询未找到、操作记录不可见或依赖不可用 | 均不构成“尚未预约”或“已回滚”的证明；保持保守结果，不能暴露其他主体记录存在性 | 不因此允许新 key 重做同一领取 |
| 记录/响应已清理但墓碑仍在 | 同摘要返回墓碑定义的保守结果；异摘要仍冲突；不得重建创建 | 不创建 attempt、不增加预算/token |

合法状态迁移为：`unreserved → reserved → processing → {no_candidate, rejected_without_creation, committed, rolled_back_without_creation, commit_unknown}`；`no_candidate → processing` 可由同一 reservation 的后续同 key 请求触发；候选仍不可领时 `processing → no_candidate`，状态未变不增加 operation version。`processing → commit_unknown` 表示创建提交边界无法判定。唯一权威恢复流程只能依据 reservation、attempt/资源绑定与事务证据推进 `commit_unknown → committed` 或 `commit_unknown → rolled_back_without_creation`；只有尚未产生且不可能产生创建副作用的 processing 可进入 `rejected_without_creation`。客户端重传、查询次数和 `not_found` 均不得推进状态。`committed`、`rejected_without_creation`、`rolled_back_without_creation` 是互斥终态，不能互相转换。快照清理只把可恢复载荷折叠为携带原终态的 `tombstoned`，不改变原终态。`not_found`、`invisible`、`unavailable` 是观察结果，不是操作结论；已取得 reservation 后不能回到 `unreserved`。

Reservation 固定在候选选择前建立。因此 `no_candidate` 始终表示 reservation 已存在、尚无创建，后续同 key 请求在该 reservation 内串行重评。账号暂时占用、`next_eligible_at` 未到或依赖暂时不可用只能形成 `no_candidate`，不得缓存为永久拒绝。取消/quarantine、认证/可见性失败和能力不匹配须按当前权威门禁重新核验；仅稳定终结理由且权威证明零创建时可进入 `rejected_without_creation`。终结拒绝后同 key 不得改选 job。

不同 key 是不同 operation，必须重新核验所有当前门禁。HTTP 层只映射内部状态，不得改变 reservation 与候选选择的逻辑顺序。

已提交结果为历史创建快照，不是当前执行授权。其 lease 可能已过期，账号可能已 quarantine，fencing token 可能已推进或已有新 holder。Agent 只有通过后续普通请求的当前租约/fencing/账号门禁，才能继续执行；响应重放不能续租、清除隔离或覆盖当前资源。若 Agent 已不能安全使用过期快照，必须停止并按后续恢复/人工处理流程核对，不得把旧 ClaimResponse 变为新 attempt。

“尚未预约”仅指服务权威状态证明该 identity 从未进入 reservation，且不存在可能已提交的创建事务；它不等同查询 not-found。明确回滚须由权威事务结果证明且该操作已终结。客户端网络异常、查询未找到、操作不可见、进程重启或队列消息状态不能证明未预约或回滚。该证明须覆盖 identity reservation、相关 attempt、job/账号 held/token/预算变化、未裁决事务与墓碑；普通地查不到 operation record 不足以证明未预约。只有上述权威终结结果允许后续独立领取使用新 key；操作处于处理中/未知、墓碑仅证明历史记录清理、或无法确认时，均不得由客户端据此重做同一逻辑领取。

Agent 在提交未知期间不得以新 key 重做该逻辑领取，且不得把未知结果用于任何浏览器副作用。该限制不自动禁止 Agent 为不同账号的独立 claim 工作；同账号/同 job 的新操作是否可发起须服从当前锁、活动 attempt、隔离和预算门禁，服务不得由客户端自行推断旧创建已失败。

所有已提交结果、终结裁决与墓碑读取都先按 ADR-0020/既有 Agent 身份边界核验当前凭据、tenant 可见性、稳定 Agent 主体与历史绑定。已撤销凭据不能读取历史 ClaimResponse；凭据轮换是否仍属于同一稳定 Agent 主体按 IAM 既有合同判定，不以 key 自行恢复身份。跨 Agent、跨 tenant 或不可见墓碑不得泄漏记录存在性。通过认证只允许读历史事实，不恢复已过期 lease、不替换 token、不授权浏览器动作。

## 3. 原子性与预算

claim operation reservation 的逻辑顺序为：当前认证/可见性核验 → 在 `(tenant, authenticated Agent, scope, key)` 上取得唯一 reservation → 按 ADR-0017 的 `account_lock → job → existing attempt` 顺序锁内重新核验候选与全部 claim 门禁 → 原子发布 reservation 结论及 claim 副作用。reservation 在候选选择前建立；同 key 同摘要并发请求只能观察/等待同一 reservation。同 key 异摘要不能改变其状态或重新挑选候选。无候选或暂时不可用转为 reservation 下的 `no_candidate` 非终态，不删除 reservation，也不终结为永久拒绝；同 key 后续请求可重新评估。所有依赖资源的授权判断须在账号门禁内重核验。物理 reservation 锁如何与账号锁避免反向等待、死锁和提交未知，留给服务 Ready 验证，但不得改变上述可观察顺序。

reservation 创建后必须与同一 key 的摘要唯一绑定；后续同 key 并发请求不得在等待/观察时再次扫描并预约另一个 job。`no_candidate` 始终保留该 reservation 并允许同 key 串行重新评估；终结拒绝则返回既有终结裁决，同 key 不再改选 job。该区别须映射为确定 HTTP 行为。

成功创建与 key 结果绑定为一个原子逻辑提交：唯一 claim operation 结果、job→leased、attempt 创建、新 fencing token/账号 held 绑定、lease、`attempts_started +1` 及适用 audit/outbox 不得产生可见的部分成功。事务回滚时这些创建效果全部不存在；提交未知时保留待核对状态，不退预算、不推断 token 未变。audit/outbox 与权威创建结果同一原子可见边界，写入失败不得遗留孤立记录。

同一已识别操作只计数一次。`attempts_started` 仍按 ADR-0019 在新 attempt 创建事务提交时增加；attempt 一旦提交，即使未收到 `attempt.started`、Agent 崩溃或租约到期也不退款。失败重排本身不计数。claim 首次成功改变 job、account_lock/held binding 与新 attempt 时，各实际改变的聚合各增加一次 version；预算在 job version 中体现，不双写第二套权威计数；fencing token 严格递增一次并绑定新 attempt。reservation 自身首次从 absent 取得后版本单调增加，状态实际迁移各最多增加一次；在同一 `no_candidate` 状态内重评不增加 version。version 是逻辑并发不变量，不要求新增显式字段；服务合同须映射到唯一物理控制方案。

同 key 同摘要并发请求只能产生一个 reservation；reservation 建立后，其他请求必须观察/等待同一状态，不能再选择 job。不同 key 为独立操作，但都重新检查账号锁、job 和 existing attempt 的当前版本及门禁。异摘要冲突、同 key 重放、未决观察、拒绝与墓碑读取对 job/account/attempt version、fencing token 和 attempts_started 均为零增量。commit_unknown 不得凭客户端观察推断任何这些值是否改变。真实 CAS/唯一索引和崩溃性质仍待服务 Ready。

| claim operation 分支 | operation 结论/version | job / account_lock / attempt version | `attempts_started` / fencing token |
| --- | --- | --- | --- |
| 权威 `unreserved` 请求首次取得 reservation | operation version 建立一次 | 0 / 0 / 无 attempt | 0 / 不变 |
| `reserved → processing` 首次进入候选选择/准入核验 | operation version +1 | 0 / 0 / 0 | 0 / 不变 |
| `processing → no_candidate` 首次记录本轮无候选 | operation version +1 | 0 / 0 / 0 | 0 / 不变 |
| reservation 下 `no_candidate` 连续观察/重评仍不可领 | 状态未变、version 不变 | 0 / 0 / 0 | 0 / 不变 |
| reservation 下 `no_candidate → processing` 重评 | operation version +1 | 0 / 0 / 0 | 0 / 不变 |
| 成功创建并提交 | operation 进入 committed，一次合法迁移 | 实际改变的 job、account_lock、attempt 各 +1 | +1 / 严格递增一次 |
| `processing → rejected_without_creation` | operation version +1；不表示数据库回滚 | 0 / 0 / 0 | 0 / 不变 |
| 权威证据确认回滚 → `rolled_back_without_creation` | operation version +1 | 0 / 0 / 0 | 0 / 不变 |
| `processing → commit_unknown` | operation version +1 | 不可推断 | 不可推断 |
| `commit_unknown → committed` 经权威核对 | operation version +1 | 按已提交创建事实核对；不得重写或重复增加 | 不重复增加 |
| `commit_unknown → rolled_back_without_creation` 经权威核对 | operation version +1 | 0 / 0 / 0 | 0 / 不变 |
| 历史快照/墓碑读取、同 key 重放或异摘要冲突 | 纯读取/冲突 operation version 0 | 0 / 0 / 0 | 0 / 不变 |

任何 version/token/attempt 增量不能由网络观察推导；commit_unknown 表示相关副作用可能已提交，须由权威恢复核对确定最终结论。

## 4. 保留、资源与未决部署参数

操作结果的保留期限、清理时机、审计留存、备份到期、记录容量、退避/核对预算及运维升级阈值没有已批准输入；本 ADR 不设数值。部署配置与 DEC-007b/适用数据治理要求须在真实数据和生产 Ready 前确定。若清除完整响应，必须保留不含敏感响应载荷的最小操作墓碑，作用域至少绑定 tenant、稳定 Agent 主体、operation scope、key 与请求摘要，并保留结论类别、reservation 曾否存在、原 attempt 或提交结果的稳定引用（若已提交）、快照是否可恢复及单调历史关系。墓碑只允许表达 `committed`、`rejected_without_creation`、`rolled_back_without_creation` 或 `commit_unknown` 的历史结论；“响应已清理”不是独立回滚结论。已提交墓碑不能重建 claim，只能表达历史创建已确认/原快照不可直接恢复；无创建墓碑只能来自权威终结证明。墓碑不可见与不存在对调用方不得形成可枚举差异；墓碑自身清理后只能是无法核实，不能授权新 key 重做。墓碑不得解除 quarantine、stop 或恢复执行。真实业务/数据治理/运维责任人须决定墓碑保留、删除、备份和恢复期限。

ClaimRequest 当前只有 Agent 能力字段。新增 `Idempotency-Key` 请求头会改变未发布 v1 HTTP 合同；其传输格式须复用 OpenAPI 现有 IdempotencyKey schema（字符串 1..255）或经兼容审查后显式修订。本 ADR 不修改 OpenAPI。HTTP 状态码、响应 envelope、精确错误码可留给服务合同，但必须一一映射本节状态，且可区分已提交快照、权威回滚终结、未知/处理中、不可见和依赖不可用而不泄漏存在性。同 key 竞争可以等待或返回处理中，服务 Ready 必须选择固定行为；commit-unknown 的内部持久裁决、墓碑读取、清理与恢复边界不能留空。

## 5. 独立 Ready 与验证范围

测试角色应按[纯规格测试计划](../test-plans/s3-claim-response-recovery-v1.md)覆盖状态与版本矩阵：reservation 前权威 `unreserved`、reservation 后 `no_candidate` 连续观察/重评、`no_candidate → processing`、稳定拒绝、权威回滚、`processing → commit_unknown → committed/rolled_back_without_creation`、同 key 同/异摘要、不同 key 合法操作、Agent 重启、重复投递、同/不同 key 并发、lease 到期/新 holder、预算耗尽、incident/quarantine、凭据吊销/轮换、跨主体可见性、响应清理/墓碑读取与清除、audit/outbox 失败。断言同一 reservation 不重复、每个已识别操作至多一个创建结果、version/预算/token 增量与本节矩阵一致。

纯规格矩阵通过不等于行为 Red/Green。服务实现 Ready 前必须冻结 key/canonicalization 完整规范和向量、HTTP 状态映射、同 key 并发等待行为、reservation 唯一性/CAS物理机制、原始响应保存、权威 commit_unknown 核对、墓碑清理/备份恢复方案。服务合同不得改变本 ADR 的状态迁移、认证可见性、reservation 顺序、version/预算/token 不变量。之后在真实持久化依赖上观察缺失行为 Red，再实现并由独立审查验证 MySQL 并发、进程崩溃、响应丢失、scanner/incident 竞争及 audit/outbox 原子性。

本 ADR 不关闭 AC-EXEC-001-01、AC-EXEC-003-01/02、AC-EXEC-004-01/02/03、AC-AGT-001-01 或 AC-DATA-002-01；trace、商家 UAT 和生产验收保持原状态。
