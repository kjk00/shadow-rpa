# ADR-0010：事件信封与完成证据合同对齐

状态：拟定；日期：2026-12-04，尚未获业务批准。S3.3a 仅修订当前未发布的 v1 草案，不实现 HTTP 服务或状态投影器。主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；未知结果及取消边界同时关联 REQ-EXEC-004/005、AC-EXEC-004-01/02/03、AC-EXEC-005-01；检查点后续门禁关联 REQ-DATA-002 / AC-DATA-002-01。全部完整 AC/trace 保持 `planned/not_run`。

## 背景与范围

[DSL 规范](../05-workflow-spec.md) 允许不含 persist 的流程成功，但 CompleteRequest 为所有成功请求强制至少一个 receipt；步骤状态含 uncertain，ExecutionEvent 却没有 step.uncertain；协议要求未知结果说明原因，Schema 的 anyOf 却允许仅提供 artifact 而没有原因。所有 step 事件的 step_id 目前也可缺省，失败事件无需提供已知错误。先消除这些结构冲突，避免把不一致合同带入后续业务实现。

S3.3a 的交付范围是：事件信封的结构约束、完成证据字段约束、合成向量及真实 JSON Schema 校验。复用仓库 Python 3.12 / Poetry 和已固定的 jsonschema 4.26.0、referencing 0.37.0，不新增依赖或基础设施。本轮不增加 src/ API，不改 S3.1/S3.2 的行为或历史证据。

OpenAPI 仍是字段和路径契约（尚未发布）；本 ADR 是先行变更依据。开发只能在独立 Ready 评审和已观察到旧 Schema 错误接受/拒绝的 Red 之后修改 OpenAPI。Schema 的 Red/Green 是合同修复证据，不是事件服务、状态机或持久化的业务 TDD。

## 1. 事件类型与信封

保留现有类型并新增 `step.uncertain`，不新增任务状态、路径、序号字段或客户端 payload_sha256。事件基类的 event_id、sequence、occurred_at、type 继续必填；未知顶层字段拒绝。

| type | step_id | data 的最低结构要求 |
| --- | --- | --- |
| attempt.started | 禁止出现 | 现有可选 object 规则 |
| step.started / step.succeeded / step.waiting_human / step.resumed / step.cancelled | 必填，沿用已有 step_id 模式 | 现有可选 object 规则 |
| step.failed | 必填 | data 必填且 error 必填，复用 FailureDetail |
| step.uncertain | 必填 | data 必填且 uncertain_reason 必填，见 §2 |
| attempt.failed | 禁止出现 | data 必填且 error 必填，复用 FailureDetail |
| attempt.uncertain | 禁止出现 | data 必填且 uncertain_reason 必填，见 §2 |

data 沿用 object、maxProperties=32、additionalProperties=true；data.error 的 FailureDetail 类型约束只在 failed 事件生效，data.uncertain_reason 的原因约束只在 uncertain 事件生效。其他类型保留开放 data，包括同名成员；本轮不声称所有 data 字段已经安全校验、脱敏或获得执行许可。FailureDetail 的 code/message/retryable 规则不顺带修改；code 是否为当前受控错误目录中的已知分类是后续语义校验。

step_id 的结构合法不证明它存在于固定发布流程、是当前步骤或顺序正确。原 step_id 模式使用 $，其末尾换行边界与 DSL 的绝对末尾模式不同；本轮沿用不声称已统一，必须在完整原始事件校验 Ready 前另行对齐并测试。event.occurred_at 仍为非权威来源时间，不授予租约、恢复或取消竞争裁决权。新增 step.uncertain 只表达步骤未知结果，不能直接推导 job/attempt/账号锁如何同时更新。完整类型到状态映射仍未 Ready。

## 2. 未知结果的原因与证据

step.uncertain、attempt.uncertain 的 data.uncertain_reason，以及 CompleteRequest(outcome=uncertain) 的 uncertain_reason 必须是长度 1..2048 的字符串，并至少含一个不属于以下固定空白集合的字符：U+0009–000D、U+0020、U+0085、U+00A0、U+1680、U+2000–200A、U+2028–2029、U+202F、U+205F、U+3000、U+FEFF。用显式否定字符类表达，不使用不同正则引擎可能解释不同的 `\S`，不 trim 或自动改写。长度按 Schema 字符串长度语义计算。

artifact 不能代替原因。允许完全没有 artifact 或提供空 artifact 列表；没有可用制品时不能伪造证据。所有已有、可用且已确认的相关证据应按各请求已有字段引用。证据归属、确认状态、内容真实性、脱敏和读取授权由后续服务端校验；本次 Schema 不能证明这些事实。原因同样须脱敏，不能包含凭据、会话或整条业务记录。

## 3. receipt 集合与空结果

CompleteRequest.receipt_ids 对全部 outcome 仍必填、最多 1000 项，新增 uniqueItems=true；缺字段不是空集合。取消对 succeeded 的 minItems=1 限制，使空列表在结构上合法。

- succeeded 的运行时前提仍是全部必需步骤 succeeded、最终核对通过、final_event_sequence 等于服务端确认水位，以及提交的 receipt ID 集合精确等于该 attempt 全部已确认 persist receipt 集合。集合顺序不作成功条件；不得少报、多报、混入另一 tenant/attempt 的 receipt。
- failed/cancelled/uncertain 可引用当前 attempt 已确认 receipt 的子集；确认响应丢失时不能因 Agent 尚不知道某 receipt ID 而阻止未知结果进入安全处理。服务端始终保留并展示实际全部已确认数据及 receipt，不因未引用或最终失败而回滚。所有 outcome 的未知/跨归属 receipt 仍须拒绝，不能借子集规则绕过授权。
- 无 persist 的流程必须仍有其声明结果的最终核对，receipt_ids=[] 不能单独证明成功。
- persist 输入确为零条且经过上游提取/规范化及 verify 核对时，不调用要求 records 至少一条的 records API，不生成空批次或虚假 receipt；该步输出 receipt_ids=[]、accepted_count=0。空白页、会话失效或加载失败不能当作真实零条。
- 有 persist 但确认为零行与没有 persist 是不同上下文；Schema 只能允许 []，不能判断以上情形。逐步 receipt 绑定、数量等式 accepted=inserted+updated+unchanged、最终 verify 链和集合完备性需在后续上下文/事务切片验证。

receipt 总量与 1000 项完成请求上限的预算约束尚须在持久化/执行 Ready 前冻结；不得靠截断、伪造或拆分完成请求规避。这里不发明生产规模或已实现的容量限制。

## 4. 状态联动、取消与检查点的后续门禁

下列是后续切片的 Ready 清单，不是本轮实现或验收证据；不得从本 ADR 推断一份完整 reducer 或恢复接口。业务决策人已选择 [ADR-0012](0012-execution-lifecycle-decisions.md) D1a–D9 的方案 A；终结组合、取消凭证、重试证据及批次失败恢复的技术方向已由主代理按用户授权选择，精确 DTO/服务语义仍需同步冻结：

2. 按 ADR-0012 已选择的立即终结方向冻结 attempt.failed/uncertain、step.uncertain 的逐事件状态/版本/锁映射与 complete 同 attempt 结局确认，不再把 complete 首次终结失败/未知作为候选分支。
2. 状态投影只应用 ADR-0009 的 new_events 后缀；历史重放不能重复加版本、应用步骤、计数或产生副作用。若后缀某事件语义不合法，事件、确认水位、投影及相关版本应整体不提交。真正原子性由 MySQL 实测，不由内存计划证明。
3. cancel_requested 是 job 命令状态，不能被迟到 step 成功或人工恢复无条件改回 running。明列取消之后允许记录的在途结果、禁止的新步骤、尚未执行步骤的取消清扫规则，以及“Agent 观察取消前已成功”的可信证据；不使用 Agent 时间戳代替。取消、完成和扫描器采用相同锁顺序，不接受最后写入者覆盖终态。
4. 冻结步骤/attempt/job 的 uncertain 传播与账号 quarantined 的同事务边界；普通事件、取消或迟到 complete 不能绕过授权调和。步骤 uncertain 的后续调和不能从任务已有转换边自行推断。
5. 定义检查点的精确字段、版本、事件水位、attempt/fencing 和 receipt/step 归属；区分 records 提交与后续 step.succeeded 事件的事务。先入库的业务行、receipt、审计和 outbox 为一个提交单元，事件投影不能声称与此前另一 HTTP 请求天然原子。设计提交前后退出、响应丢失、并发旧租约及恢复后的可见性断言，再准备真实 MySQL 环境。
6. v1 仍不支持跨步骤自动断点续跑。检查点仅为权威已确认进度的恢复/核对证据；Agent SQLite 缓冲和旧 attempt 检查点不授予新动作、续租或复用旧执行资格。未冻结前不新增 checkpoint DTO、端点、数据库表或恢复动作。

## 5. 验证与证据边界

先由测试角色编写 [测试计划](../test-plans/s3-execution-evidence-v1.md) 与 [合成向量](../test-fixtures/s3-execution-evidence-v1.json)，独立审查规格后，以已固定的 Draft 2020-12 validator 实际验证 OpenAPI 中相关 Schema、内部 $ref 和实例。禁止检索网络、执行示例代码或使用正则/字段存在性检查替代实例验证。旧 Schema 必须在目标实例上错误接受或错误拒绝，环境或解析错误不算 Red。

测试同时覆盖保留的合法事件、complete 四种 outcome、字段遗漏/类型、receipt 重复、原因空白与长度边界。需要上下文的归属、状态转换、receipt 全集、取消竞争和事务案例必须单列为 planned，不能用一条 Schema 通过来计为业务验收。执行后另行记录实际命令、时间、输入/目标 Schema 哈希、原始 Red/Green 输出和独立 Review。追踪矩阵原记录和 S3.1 历史 Red 缺口不改变。

## 6. 2026-12-04 执行补记

独立 Ready 审查逐项核对 74 个固定实例（27 合法、47 非法）、26 个空白码点和 9 项上下文计划，结论仅放行合同测试阶段。Ready 时本文 SHA-256 为 d9079829ecd5e58a6c6db207c9e5c06f8bf6b42d109cb49f3f415057299065e8；这是加入本节之前的历史身份，不能当作当前文件哈希。

测试角色随后仅新增合同测试，在旧 OpenAPI 保持 SHA-256 d5b8da82687d9d77f7e4fca368064ce7418a5c70c291bb0dbd7736cef76e8cd7 时实际执行 91 个方法（74 固定实例 + 17 附加/环境/守恒方法），观察到 140 个目标误判断言失败、0 errors。元模式、本地引用及禁止远程 retrieval 检查通过；没有将环境故障计为 Red。主代理读回 [原始日志](../test-reports/evidence/s3-execution-evidence-red-2026-12-04.txt) 并核验全部 140 条断言及文件身份，才授权开发仅修 OpenAPI。

开发目标自测 91/91 通过，仅更新 ExecutionEvent、CompleteRequest 并新增共享 UncertainReason。src/ 下 11 个非缓存文件经主代理前后 SHA-256 比较未变。测试独立 Green：目标 91/91、全量单元 301/301、规格 124/124；静态 27 OK/1 预期 warning/0 失败，锁文件与差异检查通过，新增共享原因 Schema 的额外元模式探针通过。测试与 fixture 未改变，实际命令、日志与最终 Review 见 [执行报告](../test-reports/s3-execution-evidence-2026-12-04.md)。本节的 Schema Red 不属于业务 TDD，不补造历史证据，也不放行 §4 后续门禁。

独立 Review 无阻断：目标 91/91 及 59 项额外真实 Schema 探针通过；Python/原生 ECMAScript 正则分别遍历全部 1,112,064 个 Unicode 标量值，符合固定 26 个空白码点。该探针仅验证正则，不是完整 JavaScript Schema 验证，也不增加 unittest 方法数。通过逆转三个相关 Schema 对象精确恢复旧文件哈希，核验其他组件及路径未变；Green 原始日志也已独立读回。
