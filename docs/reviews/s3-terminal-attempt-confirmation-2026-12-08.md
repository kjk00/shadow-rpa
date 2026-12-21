# S3.5b 独立规格审查：已终结 attempt 的同结局确认

审查日期：2026-12-08  
审查角色：独立审查  
审查对象：[ADR-0020](../adr/0020-terminal-attempt-confirmation.md) 及其同步的主规范、Agent 协议和验收文本

## 结论

**规格审查通过，无当前阻断。** ADR-0020 将终结后的 complete 限定为已关闭 failed/uncertain attempt 的同结局历史确认，解决了普通执行租约已经释放、账号 token 已推进时的权限接缝；它没有恢复旧执行资格，也没有把确认响应解释为当前 job 或账号锁状态。

本结论是 M0 规格层结论，不代表业务批准、服务 Ready、行为 Red/Green、MySQL 事务验证或完整 AC 验收。首次审查时固定 fixture、计划及静态目标尚未落盘；后续已核对修订后的66项 fixture 与测试计划，核对过程见下节。静态测试的执行结果由测试报告单列，不能用本报告代替尚未执行的服务验收。

## 已核对的闭环

1. 权限边界：普通 heartbeat/events/records/artifacts 和会改变执行结果的 complete 仍要求当前执行租约、当前 fencing 与活动资源绑定。ADR-0020 仅对原认证 Agent 提供历史确认资格，并要求历史 fencing、关闭代次、原结局证据和有限确认窗口；资格不能转移给其他 Agent、attempt 或新 token。
2. 失败与未知分层：failed 只能确认原 failed，uncertain 只能确认原 unknown；相反结局返回 COMPLETION_CONFLICT。确认不改写 attempt 原结局，也不解除 quarantined 或覆盖后续重试、调和结果。
3. 租约过期与当前状态分离：旧执行租约过期或账号产生更高 token 后，仅在受限资格内允许历史确认，不允许事件、records、artifact、heartbeat、claim 或外部动作。响应中的 job_state、account_lock_state 明确是原终结事务快照，不是查询时的当前值。
4. 证据与水位：首次确认须重新核对服务端最新连续水位、原失败/unknown 证据、receipt/artifact 归属；客户端文本、occurred_at、retryable 和自报 guard 不能替代可信事实。未要求全部步骤 terminal、SAFE 或清扫完成，避免把元数据确认误报为风险已结清。
5. 幂等与并发边界：同 key 同内容沿既有认证后只读重放；同 key 异内容为 IDEMPOTENCY_CONFLICT；新 key 在资格有效期内只能返回不可变的首次确认快照，异内容为 COMPLETION_CONFLICT。首次确认只写确认元数据并使旧 attempt version 增加一次，job、账号锁、step、预算、token、事件水位和 receipt 均不变；失败回滚不得留下局部确认。
6. 封账与风险通道：首次确认后封闭普通事件账本，禁止用该资格继续清扫或提交迟到普通事件。新的可信 unknown、副作用或证据矛盾仍须走独立 incident/调和路径，不能因封账被丢弃或解除隔离。未 started 的 attempt 不得伪造 attempt_started 以复用既有 planner 前提。
7. 跨文档一致性：需求、架构、领域、工作流、安全、运维、Agent 协议和验收文本均将例外限定为历史同结局确认，并保留完整服务、可信事实、incident、清扫、MySQL 并发/崩溃和业务 UAT 的未完成边界。此前发现的广义活动租约表述已收窄为普通执行请求或适用的 ADR-0020 资格。

## 非阻断观察项

- 首次确认要求最新已确认连续水位，同时封闭普通事件账本。实现 Ready 时应明确：关闭后的普通新事件仍禁止，未来专用清扫只能在首确认前独立授权；incident 不消费普通水位。不能因本 ADR 授予普通新增事件资格。
- 确认 metadata version +1 与 event ledger/watermark 不变应在表/聚合设计中明确归属：账本封闭标记可由 attempt/确认元数据承载，不能出现账本版本暗增而违反零变化矩阵。
- 规范化摘要、确认资格持久字段、撤销存储、窗口具体正值范围、幂等响应保留和凭证撤销机制保留为后续 Ready 决策；实现前需各自冻结，不使用虚构默认秒数、默认保留期或未经确认的语义等价规则。

## 未覆盖与放行边界

本审查未执行业务行为测试、数据库并发/崩溃测试、响应丢失恢复、可信事实签发、IAM/凭证撤销、incident/调和、终结后清扫、完整 step→job/attempt 联动、Agent/浏览器、商家平台 UAT 或生产验收。S3.5b 仅作为后续服务合同 Ready 的输入；实际实现前仍须按 Ready → 实际缺失行为 Red → 实现 → 独立 Green/Review 执行。

审查状态：**通过（无阻断，保留上述实现前置项）**。

## 固定向量独立复核补记

本次复核身份：ADR-0020 SHA-256 为 `8efa7a49d8ba224e8e5c5181a5b1cf78f07f6db7021a8d1b09085803d3a3697b`；fixture SHA-256 为 `bb4075cdadcd52aa9d0559c1661d4c0d35b265ede65d3950f4b82dd44cf19490`。

独立逐项核对全部66项 fixed expected：17项首次确认、1项新 key 同内容只读、4项已提交同 key 只读、44项拒绝；另11项服务上下文全部维持 planned/not_run。审查先按 ADR 手工列出允许首次确认和只读返回的案例身份，再用原生 JSON 读取和等式检查核对全部资源增量、版本、响应快照及不变性；没有引入业务 reducer 或把静态等式检查称为行为执行。

- 17项首次确认均仅 attempt_version 与 confirmation_writes 增加1；job、账号锁、步骤、预算、token、事件水位、租约和隔离释放增量均为0。5项读取与44项拒绝的全部资源增量为0。所有案例都不授予新执行资格，不改原 attempt 结局。
- 接受/读取响应均使用原 terminal_job_state、terminal_account_lock_state、original_outcome，水位取本次固定快照的最新值；新 attempt running、更高 token、其他 job 持有账号和已授权调和的案例均未读取当前状态来覆盖历史响应。
- 窗口覆盖 closed_at 相等允许、expires_at 相等拒绝、之前/之后、缺省/非法及客户端时间不可延长。凭证撤销优先缓存；确认资格过期/撤销不阻既有同 key 只读返回，但阻断新 key。
- 水位较小/较大、原证据缺失/错绑、未知/跨资源 receipt/artifact、现 token 替代历史 token 均拒绝；receipt 已确认子集可为空，已有相关证据不得随意遗漏。leased 未 started 的案例保留该历史前提，不伪造步骤。
- 封账后新普通事件、records 和迟到在途结果均未获得许可；风险案例显式保留独立 incident 要求，11项上下文没有被静态矩阵伪装成已执行。

初稿65项 fixture 审查发现 uncertain_first_confirmation 继承基线 queued/released 的不合法当前源快照。测试角色在冻结前将其修正为 uncertain/quarantined，同步两个 unknown 错结局拒绝案例的快照及调和案例的 unknown 证据，并新增缺省窗口下保留 unknown/quarantine 的拒绝案例；修订后共66项。新增案例仅拒绝新确认，原终结和隔离零变化。该修正是规格输入纠错，不是业务 Red/Green，既有 expected 裁决未因此掩盖业务失败。

计划正确区分合成 overlay 中的 null 省略标记与 wire null，且不把五分钟示例窗口当默认策略。审查另指出计划不应将被 Docker 上下文排除的新 evidence 文件作 Markdown 链接；测试角色已将其改为代码路径，规格测试内嵌16项保护输入摘要，不读取该 evidence 文件。此项按既有文档构建约定修正，不扩大 Docker 运行通过声明。

新增规格测试8个方法已只读复核：仅依赖 Python 标准库读取固定 fixture/追踪矩阵并比较手工预期、资源增量、快照和保护摘要，没有导入生产执行模块、实现业务 reducer、定义新 API、增加依赖或依赖被 Docker 排除的 evidence。它们属于静态规格检查；检查通过也不会证明确认权限、真实租约/状态/事务或 incident 已运行。最终执行结果由测试角色的本轮报告提供，审查未将未执行的上下文计为通过。
