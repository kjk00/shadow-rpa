# S3 claim 响应丢失恢复纯规格测试计划

日期：2026-12-21。状态：M0 内部协议状态/版本矩阵与摘要规范输入 Ready；本计划作为独立矩阵输入与证据边界通过复核。向量只冻结协议预期关系，未验证任何跨语言运行 parser/JCS/hash 实现。此状态不表示服务行为已实现或业务 AC 已验收。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004、REQ-AGT-001、REQ-DATA-002。依据 [ADR-0060](../adr/0060-claim-operation-identity-and-response-recovery.md)、[ADR-0017](../adr/0017-cancel-command-observation-contract.md)、[ADR-0019](../adr/0019-attempt-event-and-retry-matrix.md)、[领域与数据](../04-domain-and-data.md)及[Agent 协议](../contracts/agent-protocol.md)。本计划只核对内部状态目标、摘要规范输入和资源不变量，不新增服务或数据库行为。

## 1. 证据范围

本计划的夹具和检查若建立，只能证明规格字段、状态分类、场景覆盖和版本/副作用断言与 ADR-0060 一致。它们不能证明真实 HTTP 认证、Agent 行为、reservation 并发、MySQL 原子性、锁/CAS、commit unknown 恢复或生产保留策略。静态检查不得称为行为 Red/Green、服务 Ready 或完整 AC 通过。

测试数据必须为合成标识，不含真实租户、Agent 凭据、商家数据、Cookie、页面内容或个人信息。期望结果只使用 ADR-0060 的内部结论与不变量，并遵守已冻结的 HTTP 200 committed snapshot 与 HTTP 204 `no_candidate`；不得自行指定其他 HTTP 状态码、响应 envelope、错误码、key 格式、重试/退避/期限或容量数值。

## 2. 操作身份及不变量

一个 claim 操作身份按 ADR-0060 绑定 `(tenant_id, authenticated_agent_id, operation_scope, Idempotency-Key)` 与 ClaimRequest 规范化摘要。tenant/Agent 来自当前认证上下文。相同请求体或能力集合本身不能证明是同一操作。相同 key 的异摘要不得覆盖原身份记录或造成创建副作用；不同 key 是独立操作，仍须满足当前门禁。

对已识别的同一操作，最多有一个成功创建结果。成功提交时 attempt、job→leased、账号 held/token、lease、`attempts_started` 与适用 audit/outbox 处于一个逻辑原子边界。成功创建只使实际改变的 job、account_lock、attempt 聚合各增加一次 version，`attempts_started` 增加一次且 fencing token 严格递增一次。回滚、拒绝、观察、冲突、重放、墓碑读取及其他不创建分支不得重复改变这些资源。`commit_unknown` 下不得推断上述资源是否变化。

历史 ClaimResponse 是创建时快照，不是当前执行授权。当前 wire 规定同 key、同 ClaimRequest 的已提交重放返回 HTTP 200 原 ClaimResponse；无候选返回 HTTP 204，并保留同一 reservation 为非终结 `no_candidate`，后续同 key 可重新评估。历史重放或墓碑读取不得续租、推进 token、创建 attempt、清除 quarantine/stop、替换当前 holder 或授予浏览器动作。每个历史结果读取分支均先核验当前认证、tenant 可见性、稳定 Agent 主体及历史绑定；吊销主体和无权主体不得读取缓存或获知其他主体记录是否存在。commit-unknown、稳定拒绝和墓碑的其他 HTTP 映射仍待服务合同。

## 3. 纯规格状态矩阵

| 内部状态/观察 | 前置事实 | 同 key、同摘要目标 | 同 key、异摘要目标 | 创建及资源不变量 |
| --- | --- | --- | --- | --- |
| `unreserved` | 服务权威证明该 identity 从未取得 reservation，且不存在相关 reservation、attempt、job/账号副作用、待裁决事务或非终态墓碑 | 可首次进入 reservation 和正常 claim 门禁 | 依当前授权/可见性规则裁决，不得泄漏记录存在性 | 尚无操作副作用；仅成功提交后创建一次 |
| `no_candidate` | 已取得唯一 reservation，但本次没有候选、候选暂被占用或时间/依赖门禁暂不满足 | 当前 wire 返回 HTTP 204 非终结观察；后续同 key 串行重评同一 reservation | 同 key 异摘要不改变 reservation | 不创建 attempt、不增预算/token/job/account/attempt version；reservation version 不变 |
| `reserved` | 已取得唯一 reservation，尚无完成结果 | 只能关联到该 reservation | 不改变 reservation 或候选 | 不能另建 reservation、重选候选或产生第二个创建 |
| `processing` | 同一 reservation 的裁决仍处理中 | 观察/等待该 reservation，或依冻结合同继续核对 | 不改变原摘要和 reservation | 不产生第二个创建；资源变化只能由权威提交结果确定 |
| `committed` | 成功创建已权威提交 | 当前主体仍有读取权限时，按当前 wire 返回 HTTP 200 原不可变 ClaimResponse 快照 | 冲突，不覆盖结果 | attempt、job、account_lock/held、lease、预算、token 和适用 audit/outbox 不重复变化；不续租 |
| `rejected_without_creation` | 操作以稳定终结理由权威结束且无创建 | 返回该操作终结裁决；不得同 key 改选候选 | 冲突，不覆盖原裁决 | attempt/预算/token/job/account_lock/attempt version 零增量 |
| `rolled_back_without_creation` | 权威事务证据证明创建未提交且无残留副作用，操作已终结 | 返回回滚终结裁决 | 冲突，不覆盖原裁决 | attempt/预算/token/job/account_lock/attempt version 零增量 |
| `commit_unknown` | reservation 或提交边界证据存在，无法证明 committed 或无创建终结 | 只沿原 identity 权威核对；客户端观察不推进状态 | 不得改写 unknown 或另建创建 | 不推断 attempt/预算/token/锁/version 为零变化，不创建第二个 attempt |
| `tombstoned`（存储形态） | 完整响应或记录已清理，墓碑保留原终态、身份绑定及历史结论 | 按墓碑对应的原终态返回其定义的保守历史结果，不重建响应或重跑 claim | 保持原摘要绑定和冲突语义，不泄漏记录存在性 | tombstoned 不改变 committed/rejected/rolled_back/commit_unknown 原终态；不创建 attempt、不增预算/token，不改变当前资源；墓碑不可见/清除后不得宣称从未提交 |

`not_found`、`invisible` 和 `unavailable` 是观察结果，不是操作结论。它们不能单独把状态转换为 `unreserved` 或 `rolled_back_without_creation`。reservation 一旦存在，不得因暂时读不到而回到 `unreserved`。`no_candidate` 始终是 reservation 下的非终结观察；它不表示 reservation 未取得。

## 4. 最小场景与不变量探针

### 4.1 状态与转换

- 权威 `unreserved` 首次请求：先取得唯一 reservation，再分别构造成功候选、无候选和依赖暂不可用；验证只有成功提交创建 attempt，其余保留 reservation 且无资源副作用。
- `processing → no_candidate` 首次无候选迁移使 operation version 恰 +1；连续 `no_candidate` 观察/仍不可领取不再增加 operation version、预算、token 或资源 version。候选变为可领取后同 key 后续求值仍可成功；第一次观察不留下永久拒绝。
- 同 key 与 reservation 竞争：验证候选选择前已建立 reservation；并发请求只能观察同一 reservation，不能扫描并预约另一个 job；`no_candidate → processing` 是一次 operation 状态迁移，连续 `no_candidate` 观察为零增量。
- `reserved → processing` 首次进入候选选择/准入核验使 operation version 恰 +1；job/account_lock/attempt version、预算和 token 均零增量。
- `reserved` / `processing`：同 key 同摘要并发观察不创建第二个 reservation；异摘要不能改变原摘要、状态或候选。
- `committed`：响应丢失后同 key、同请求重放返回 HTTP 200 历史创建快照；分别在 lease 有效、lease 过期、token 已推进、新 holder、quarantine 存在时验证历史读与当前授权分离。
- `rejected_without_creation`：稳定终结裁决同 key 重放不改选 job；与瞬时占用、时间门禁、无候选和依赖暂不可用区分。
- `rolled_back_without_creation`：只有权威无残留回滚证据才能得到该终态；客户端网络异常、超时、重启、队列状态和 not-found 均不得代替证据。
- `commit_unknown`：模拟提交边界证据存在但结果未决；同 key 只能核对，客户端查询次数不改变结论；不把未知当作无副作用，也不允许新 key 重做同一逻辑领取。
- `tombstoned` 存储形态：分别覆盖已提交快照清理、无创建权威终结、unknown/证据不全、墓碑不可见及墓碑清理；不得将清理转成回滚或授权新 key 重做，原 operation 终态保持不变。

### 4.2 身份、认证与可见性

- 同 tenant、同稳定 Agent 主体、同 key、同规范化摘要：视为同一已识别操作。
- 同请求体但不同 key：视为不同操作候选，各自仍须通过当前预算、账号锁和 claim 门禁。
- 同 key、异摘要：不得覆盖首次身份或产生第二个 attempt；无权主体不能由冲突差异探测记录存在性。
- 当前有效认证与正确历史绑定：按内部状态矩阵处理。
- 已撤销凭据：不得读取 committed 响应、拒绝裁决或墓碑。
- 同主体凭据轮换与重新注册为不同主体：结果服从既有 IAM 对稳定 Agent 主体的裁决，不由 key 单独恢复身份；未有 IAM 依据时标为待决，不填造结果。
- 跨 tenant、跨 Agent、资源归属不符、操作不可见：不得返回可枚举历史事实或授予创建资格。

### 4.3 并发与 version 零增量

- 同 key、同摘要并发：无论竞争在 reservation 前、reservation 后或创建提交边界，至多一个 reservation 和一个成功创建结果；资源预算最多 +1，账号 token 最多严格推进一次。
- 同 key、异摘要并发：获胜的权威身份不被覆盖；另一请求不得创建 attempt，也不得凭冲突响应读取无权记录。
- 不同 key 并发：各自必须在账号门禁与 job 当前版本下重新核验；不能都基于相同旧状态成功占用同一账号/job。若一个成功，其他请求按当时权威状态重新裁决。
- `processing → no_candidate` 首次状态迁移使 operation version +1；其后的 `no_candidate` 连续观察为 operation version 零增量。两者都使 job/account_lock/attempt version、attempts_started 与 fencing token 零增量。拒绝、回滚终结、异摘要冲突、纯观察、历史响应读取和墓碑读取也不得改变这些资源。
- `reserved` 首次建立只改变 operation identity 的内部 version；job/account_lock/attempt、预算和 token 不变。
- `reserved → processing` 首次迁移使 operation version +1；后续 processing 观察不重复增加 version，资源仍零增量。
- 成功提交：只对实际改变的 job/account_lock/attempt 聚合各 +1；`attempts_started` +1、token 严格递增一次。资源未改变则其 version 不增。
- `processing`、`commit_unknown`：operation version 仅随权威状态迁移增加；不得根据观察推断任一资源 version/token/预算是否增减，只能以权威恢复结果确认。
- `processing → commit_unknown`：operation version +1；job/account_lock/attempt version、`attempts_started` 与 fencing token 均不可推断。
- `commit_unknown → committed` 经权威核对：operation version +1；按已提交创建事实核对资源，不重写或重复增加 job/account_lock/attempt version、预算或 token。
- `commit_unknown → rolled_back_without_creation` 经权威核对：operation version +1；job/account_lock/attempt version、`attempts_started` 与 fencing token 均为零增量。
- `audit/outbox` 写失败或任一必需资源写失败：不得有孤立审计/发件记录或部分 claim 副作用；若提交结论未知则保持 unknown，不伪报全回滚。

## 5. 保留的未决项与测试边界

ClaimRequest 摘要的 M0 canonicalization 向量见[固定夹具](../test-fixtures/s3-claim-response-recovery-vectors-v1.json)，覆盖 JCS/SHA-256、对象次序与空白等价、数组次序敏感、字符串转义、Unicode 不归一化、Schema 与 raw JSON parser 拒绝边界。CR-CANON-09 明确为不进入 ClaimRequest 摘要的独立 JCS UTF-16 排序原语探针；重复键和孤立 surrogate 以 raw JSON 文本向量保存，合法 surrogate pair 保持允许。该夹具只固定规范输入和预期关系，不表示 Agent/服务已实现摘要。

除当前 wire 已冻结的 200 committed snapshot 与 204 `no_candidate` 外，本纯规格计划不再选择其他 HTTP 状态码、响应 envelope、错误码或查询路由；也不指定数据库表/索引、保留/墓碑期限、容量、重试/退避/核对次数或运维升级数值。精确拒绝类别到内部终结状态的映射、异摘要冲突及不可见情形的 HTTP 行为、同 key 竞争固定行为、reservation 与资源锁的真实原子实现、commit-unknown 权威核对及清理后墓碑期限仍须由对应责任人/后续服务合同冻结。

真实 MySQL reservation 唯一性、CAS/锁顺序、deadlock、提交前后崩溃、commit unknown、scanner/incident/quarantine 竞争、认证/吊销运行时行为和 audit/outbox 原子性属于服务 Ready 后的行为验收。本计划不得被用作这些能力的 Red/Green 或运行证据。完整业务 AC、trace、真实 Agent 行为、业务 UAT 与生产验收保持原状态。
