# ADR-0009：事件批次序号与重放纯裁决

状态：拟定；日期：2026-12-04，尚未获业务批准。需求链：REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。本 ADR 仅定义 S3.2 的本地纯序号子范围，不宣称完整事件协议或持久化 Ready。

## 背景与范围

[Agent 协议](../contracts/agent-protocol.md) §4 要求同一 attempt 内事件从 1 连续递增、每批 1..100 条、允许重放已确认前缀、冲突或缺口整批拒绝。OpenAPI 的 `ExecutionEvent`、`EventBatchRequest`、`EventBatchResponse` 规定线上的字段；领域 `execution_event` 保留 `payload_sha256`。原基线没有明确同序号换 ID、批内完全重复、重放水位和混合错误优先级。先冻结这些规则，再按测试先行实现纯追加计划。

S3.2 只比较调用方传入的同一可信 attempt 事件摘要，返回待追加事件，不读取时钟、网络、数据库、文件、租约或随机数，不写状态、不执行事件。调用方须从认证上下文选定 tenant/agent/attempt 并提供一致历史快照；这些是外层职责，不是本函数提供的保证。本切片不依赖新增包或基础设施，复用现有 Python 3.12/Poetry 环境。

## 内部输入与公开 Python API

模块为 `shadow_rpa.execution.event_sequence`，提供 `assess_event_batch(confirmed_events, incoming_events)`；经 `shadow_rpa.execution` 重导出该函数及 `EventSummary`、`EventBatchDecision`。这不是 HTTP DTO，不向 `ExecutionEvent` 增加 `payload_sha256` 请求字段。

两项输入只接受原生 `list` 或 `tuple`；不消费生成器、迭代器、容器子类或自定义 Mapping。每条摘要是原生 `dict`，键必须恰好为原生字符串 `event_id`、`sequence`、`payload_sha256`，无额外字段：

| 字段 | 内部输入规则 |
| --- | --- |
| event_id | 原生字符串，小写十六进制、带连字符的 UUID 文本，形式 `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`，不额外限制 UUID 版本或 variant；不 trim、不自动改大小写，不接受尾换行。 |
| sequence | 原生 `int` 且 >= 1；拒绝 bool、float、int 子类。 |
| payload_sha256 | 原生字符串，恰好 64 个小写 ASCII 十六进制字符；不 trim、不自动改大小写，不接受尾换行。 |

这些是可信内部摘要的规范形式，不将 OpenAPI 的通用 UUID/Sha256 字段整体收紧。调用方负责完整 `ExecutionEvent` 的字段校验、摘要计算和真实性；摘要必须绑定完整事件内容（所有允许字段的存在性和值），不能只比较 `data`。摘要具体规范化算法、原始事件转摘要及验证仍须在后续 HTTP/事务切片中冻结并测试。本切片仅比较不透明摘要；固定向量中的摘要是合成标记，不宣称对应任何真实事件的哈希。

`confirmed_events` 必须是该 attempt 从 1 到 N 的完整、有序、连续、event_id 唯一的已确认前缀；空历史 N=0。历史不完整、倒序、重复或字段不合规均为历史错误，不以稀疏索引替代。`incoming_events` 的长度必须为 1..100，不静默排序、去重或截断。算法允许扫描完整历史，O(N+M) 时间/空间；本地批次上限不是生产历史容量承诺，后续持久化切片另定索引/读取策略。

## 重放、冲突与新增

1. 历史位置 `sequence <= N` 只有 event_id、sequence、payload_sha256 三者全部相同才算重放。相同内容摘要不能容许更换 ID 或序号。
2. 同 event_id 换 sequence、同 sequence 换 event_id、同 ID/sequence 换摘要，均为 `IDEMPOTENCY_CONFLICT`。批内任何重复 event_id 或 sequence，即使三者完全相同，也为该冲突；不靠去重修复批次。
3. 在全批无冲突后检查输入相邻事件序号严格加一；首条不得大于 N+1。跳号或无冲突的倒序为 `EVENT_SEQUENCE_GAP`。
4. 纯重放可以是历史中任意连续子区间，不要求从 1 开始或覆盖到 N；成功返回当前水位 N，不回退到该子区间末尾。
5. 新批可以只包含从 N+1 开始的新增事件，也可以包含重放前缀和紧接 N+1 的新增后缀。先完成整批验证，再返回新增计划，任何后部错误都不能留下部分接受。

## 不可变结果及拒绝优先级

`EventSummary` 为冻结、带 slots 的值类型，字段依次为 `event_id`、`sequence`、`payload_sha256`；只作为成功追加计划中的规范标量快照。`EventBatchDecision` 同样冻结、带 slots，字段依次为：

| 字段 | 接受 | 拒绝 |
| --- | --- | --- |
| accepted | 原生 True | 原生 False |
| last_accepted_sequence | max(N, 批次末尾 sequence) | 合法历史的 N；历史无效时 None |
| accepted_event_ids | 输入顺序的全部事件 ID tuple，包含重放及新增 | 空 tuple |
| new_events | 仅新增后缀的 EventSummary tuple，不含重放 | 空 tuple |
| error_code | None | 下表的稳定码 |

拒绝不回显事件 ID、摘要、非法动态值、字段内容或异常文本；结果不得保留调用方可变引用。成功后改变输入列表/字典也不能改变已有结果。

多错误按以下完整阶段的顺序裁决，不能先处理部分事件就提前接受或跳过后部坏形状：

1. 校验完整历史容器、每条摘要、连续性及 ID 唯一性；失败为 `INVALID_EVENT_HISTORY`，水位 None。
2. 校验批次容器、1..100 长度及全部条目形状/字段；失败为 `INVALID_EVENT_BATCH`，保留 N。
3. 检查全批身份/序号/摘要冲突（对历史及批内）；失败为 `IDEMPOTENCY_CONFLICT`，保留 N。
4. 检查批内连续性与起始缺口；失败为 `EVENT_SEQUENCE_GAP`，保留 N。
5. 返回完整追加计划。

前两个码只属于内部纯函数诊断，不据此新增 HTTP 状态码或把历史损坏作为客户端 422。线上错误仍由后续服务层结合权限、请求校验和存储故障分类决定。

## 与 HTTP、全局唯一和后续门禁的关系

对一个新受理的合法 events 请求，确认 ID 包含请求中的重放及新增 ID，按输入顺序返回，水位为当前/新增后的确认水位；同 `Idempotency-Key` 同内容重放已提交请求时，外层必须返回已保存的原响应，不能用重新计算的当前水位替代。此纯函数没有 key/响应缓存，不实现这一 HTTP 例外。

任何新请求或新增后缀仍须验证租约及权限。事件三元组相同不能授权过期租约继续提交；只有外层确认先前请求确已提交后才能按协议返回原响应。历史是否属于当前主体/attempt、跨 attempt 的 event_id 全局唯一及竞态原子性，均须由后续鉴权与真实 MySQL 约束/事务验证，本函数只检查给定 attempt 历史与批次。

以下继续未完成：原始事件 type/data/step_id 的语义映射、attempt/job/step 联动、`step.uncertain` 表达、取消竞争、成功空 receipt、检查点原子提交、摘要生成、HTTP 幂等存储、租约/fencing、并发和崩溃恢复。它们不得因本切片通过而视为 Ready。完整 AC/trace 保持 planned/not_run，S3.1 未核验历史 Red 的事实也不由本切片补造或关闭。

## 验证与证据

先独立审查本 ADR、协议、OpenAPI 描述、[固定向量](../test-fixtures/s3-event-sequence-v1.json) 和 [测试计划](../test-plans/s3-event-sequence-v1.md)。Ready 后测试角色先写测试并实际观察目标 API 缺失造成的断言失败，开发随后仅写新模块及包导出。Green 后独立复验新增行为、原 249 项单元及 28 项规格，并记录环境、命令、失败原因及范围；静态自检不充当业务 Red。

2026-12-04 Ready 补记：测试与审查角色分别核对 32 项固定向量（10 项接受、22 项拒绝）及 14 项摘要目录；独立审查逐项复算预期结果，协议、OpenAPI 描述、领域和验收子范围无阻断。原 249 项单元/28 项规格仍通过，静态检查为 26 OK、1 条预期 warning、0 失败。上述仅为本纯子范围的规格 Ready，不是业务 Red、实现完成、业务批准或持久化放行；行为阶段另记实际证据。

2026-12-04 行为 Red 补记：测试角色在目标模块不存在、开发未写实现时先运行新增静态检查 5/5（仅规格证据），再运行 52 项行为测试（32 固定向量 + 20 边界），实测 52 个目标 API 缺失断言失败、0 errors。主代理及审查已读回原始输出，随后才授权开发新模块和包导出。原 249 项单元及全量规格 33/33 保持通过；实际环境、时间、命令、原始日志摘要及最终结果在执行报告中单列，不把 S3.2 的 Red 补作 S3.1 历史证据。

2026-12-04 Green/Review 补记：实现后同一组行为测试独立通过 52/52，原 249 项单元保留，全量 301/301；规格 33/33、静态 26 OK/1 预期 warning/0 失败、锁文件与差异检查通过。审查另行独立执行目标/全量检查及 18,720 项合成组合探针，与合同一致，无剩余阻断。测试 oracle 与固定向量未为迁就实现而改动。完整过程见 [S3.2 执行记录](../test-reports/s3-event-sequence-2026-12-04.md)，集成与审查见 [M0 补记 §7.7](../m0-review.md#77-2026-12-04-s32-事件序号重放纯计划)。仅本纯子范围有实际 Red/Green，不放行未实现的 HTTP/持久化/状态联动或完整 AC。
