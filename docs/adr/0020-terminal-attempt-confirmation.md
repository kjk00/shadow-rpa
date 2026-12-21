# ADR-0020：已终结 attempt 的同结局确认

状态：拟定；日期：2026-12-08。S3.5b 仅为 M0 规格切片，待独立规格核对；未获业务批准，不实现服务、数据库或纯 reducer。主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002。完整42条 AC/trace 保持 planned/not_run。

## 1. 背景与范围

[ADR-0012](0012-execution-lifecycle-decisions.md) D1a/D1b/D1c/D7 已裁定：failed/uncertain 的权威事件事务先关闭 attempt、收敛 job、释放已证明安全的锁或 quarantine；complete 仍必需，但只能确认该 attempt 原结局。[ADR-0019](0019-attempt-event-and-retry-matrix.md) 细化了活动源态、安全重排和计数，留下终结后确认权限。

普通新请求要求当前有效执行租约；关闭后旧锁可能释放、隔离或由新 attempt 持有，无法直接沿普通租约准入完成必需的历史确认。本 ADR 单独冻结一种内部受限确认资格，只允许已终结 failed/uncertain 的同结局 complete。它不是执行租约、外部操作授权或客户端可提交的布尔字段。

本轮不修改 docs/contracts/openapi.json 的字节、路径、字段、Schema、错误响应或认证 scheme；CompleteRequest/CompleteResponse 的既有 shape 不变。Agent 协议补充相应历史确认语义。清扫、可信事实签发、incident、调和、完整服务 reducer、表迁移及真实事务仍需独立 Ready。

## 2. 关闭时建立有限确认资格

### 2.1 绑定与原终结快照

failed/uncertain 关闭事务同时保存原结局证据和确认资格状态，绑定服务权威的 tenant、Agent、job、account、attempt、历史 fencing token、关闭/停止代次以及原终结证据。它不能转移给另一个 Agent、另一个 attempt 或新 token。内部存储字段和具体凭证方案仍待服务 Ready，不新增 wire 字段。

关闭事务还保存不可变的原 job_state 和账号锁处置快照。ADR-0019 的四种组合为：

| attempt 原结局 | job 关闭快照 | 锁处置快照 |
| --- | --- | --- |
| failed | queued | released |
| failed | failed | released |
| failed | uncertain | quarantined |
| uncertain | uncertain | quarantined |

CompleteResponse.job_state 和 account_lock_state 仅表达该原 attempt 终结事务快照；attempt_state 为该 attempt 原结局。它们不是查询时当前 job/账号全局锁状态，不表示当前账号可领取。若安全重排已创建新 attempt，或授权调和已改变 job 决议，旧确认不覆盖新状态、不释放新锁，也不撤销 quarantine。

### 2.2 有界窗口与配置失败

服务须在对应实现 Ready 前冻结有限、正值的确认窗口参数及其合法类型/范围。由数据库 UTC 时钟记录 closed_at 和 expires_at，新 key 确认严格要求 closed_at <= now < expires_at；到期相等或数据库时间倒退至 closed_at 之前即拒绝。资格只能单向撤销，不续期、不因重试或查询重置，不提供默认秒数或无限窗口。

窗口未配置、非法或无法可靠计算时，关闭事务仍须正常终结 failed/uncertain 并按安全矩阵处理 job/账号锁，同时保存资格禁用/不可受理状态和原证据。不能为了生成确认资格而回滚、推迟或抹去 unknown/quarantine；所有新 key 确认 fail closed。确认所需证据在有效窗口内须可核验，不能提前清除；此要求不替代 DEC-007b 业务保留/删除决策，也不决定生产默认值。

### 2.3 当前认证仍必需

所有请求包括已提交同 key 重放，均先核验当前凭证有效、租户可见性、资源归属及原 Agent 绑定。已吊销凭证必须在缓存返回之前拒绝；凭证轮换后同一个 Agent 的有效新凭证可用于原身份绑定的确认。用户 Token、其他租户/Agent、自报身份或本地缓存不能获得资格。

对未提交新 key，只有有效确认资格可替代本次历史确认的当前执行租约门禁；允许旧执行租约已过期、账号当前 token 已推进，但请求 fencing_token 必须与原历史 attempt 完全匹配。此例外不扩展到 heartbeat、events、records、artifacts、cancel-observed、claim 或外部动作。

## 3. 首次同结局确认

| 原 attempt 状态 | complete.outcome | 裁决 |
| --- | --- | --- |
| failed | failed | 核对全部确认前提后，仅确认原结局 |
| uncertain | uncertain | 核对全部确认前提后，仅确认原 unknown |
| failed/uncertain | 其他 outcome | 409 COMPLETION_CONFLICT，零变更 |
| leased/running/waiting_human/succeeded/cancelled | 任意 | 不适用本资格，回原有普通 complete 门禁；不因本 ADR 放宽 |

首次确认须在统一锁序内重验当前认证/归属、有限资格未过期且未撤销、历史 attempt/fencing/关闭代次、原结局及证据。failed 的 error 或 uncertain 的原因须与原权威失败/unknown 证据充分核对；客户端文本、occurred_at、retryable 或自报 guard 不能独自证明事实。可信签发/核验机制仍须在实际服务 Ready 冻结，不能把本规格当成已完成。

final_event_sequence 必须等于确认事务内服务端最新已确认连续水位，不是关闭时旧水位、任意较小前缀或客户端本地水位。receipt_ids 必须是该 attempt 已确认 receipt 的归属子集；未知、跨 tenant/attempt receipt 拒绝。既有 artifact 引用仍须归属且已确认，不因确认资格获得新上传或确认权限。该切片不要求失败/未知 attempt 的全部步骤 terminal，也不把安全停止/无活动操作作为确认成立的新增前提；这些风险未证明时继续保留原 uncertain/quarantine，不能伪报已停止。

首确认同事务保存请求的规范化摘要及不可变 CompleteResponse，标记内部 confirmation metadata 为 confirmed，并封闭该 attempt 的普通事件账本。CompleteResponse.final_event_sequence 为本次核对的最新水位，job_state/account_lock_state 使用第2节原终结快照。confirmed 是内部 metadata，不是新增公开 attempt/job 状态。

请求规范化算法尚未冻结，本轮不承诺 receipt 数组重排、可选字段跨表示或任意语义等价；固定输入同内容才有本规格的确认重放预期。原结局证据不得被首确认重新定义，确认也不能吞掉新增可信风险。

## 4. key、重复和错误边界

| 请求情境 | 裁决 | 权限与变化 |
| --- | --- | --- |
| 已提交同 key 同内容 | 仍核验当前认证/归属，只读返回该 key 原保存响应 | 沿既有幂等保留规则；不受旧租约/确认窗口到期影响，不续期、不重新投影 |
| 同 key 异内容 | 409 IDEMPOTENCY_CONFLICT | 零业务变化，不作为更新确认 |
| 新 key，尚未首确认，同结局且所有前提通过 | 首次确认并保存摘要/响应 | 仅 attempt 确认 metadata/version 变化 |
| 新 key，已确认，相同规范化请求，资格仍有效 | 返回首次不可变确认快照 | 不重新采样水位，不更新确认，不再次增版本 |
| 新 key，已确认，不同规范化请求 | 409 COMPLETION_CONFLICT | 不覆盖首确认；receipt/证据/水位等内容改变也不作为更新 |
| 新 key，资格过期/撤销/禁用，或绑定/证据不足 | 拒绝，沿既有409语义 | 零变化；不能改用新 key 或换 token 规避 |
| 当前凭证已吊销/主体不可见 | 先按既有认证/可见性拒绝 | 不因原 key 有缓存而绕过认证 |

本表冻结必要偏序：当前认证/可见性先于缓存；同 key 异内容按幂等冲突处理；新 key 仍须确认资格，不能靠全历史重放绕过。完整 HTTP 错误优先级、规范化算法和幂等保留期限在服务 Ready 冻结；本轮不新增错误码或修改 OpenAPI 组件。

## 5. 原子性、锁序和版本

沿 [ADR-0017](0017-cancel-command-observation-contract.md) 的逻辑锁序：预约 Idempotency-Key 后，按实际存在资源 account_lock → job → attempt → cancel_command → event_watermark → step rows（发布顺序）→ receipt rows（UUID稳定顺序），并在锁内核对内部确认资格及首次确认记录。最后同事务提交 metadata、请求摘要、不可变响应、audit/outbox。资格/确认内部行的准确索引、锁位置和 MySQL CAS/并发实现仍待服务 Ready；不能反向持 attempt 等 account_lock。

| 资源 | 首确认 | 同 key/新 key 相同内容重复或普通拒绝 |
| --- | --- | --- |
| attempt | 仅确认 metadata 首写，version 恰 +1 | 0 |
| job / account_lock | 状态、绑定、stop/隔离及 version 均不变 | 0 |
| step rows | 状态/version不变，不制造清扫或 terminal | 0 |
| event ledger/watermark | 不追加、水位不变；确认后封闭普通新增 | 0 |
| receipt/artifact | 不创建、不增加；只引用已确认资源 | 0 |
| attempts_started / budget / token | 不变，不创建新 attempt 或 token | 0 |

同一事务若无法保存全部确认结果必须回滚，不留下局部 confirmed 或未保存的成功响应。首确认后 receipt 集合不再增加；确认资格本身从未授权新 receipt 写入。新 key 不能再次推进 attempt version，同 key 原响应不能授权任何后续动作。

## 6. 清扫、账本封闭与新风险

本轮不授权终结后清扫服务。未来如允许专用受限清扫，必须在首次确认之前完成授权和最新水位核对；首确认之后禁止任何新普通事件（包括 pending→cancelled 清扫），普通事件接口仅保留已提交 key 的只读响应及授权查询；complete 的新 key 同内容只读确认仍按第4节，不准新增账本。终结后在途结果、新 failed/uncertain/started 事件也不由此资格放行。

leased 上 first-event failed/uncertain 合法，不代表曾有 attempt.started。不能伪造 attempt_started=True 来使用 ADR-0014 的既有 planner，不能为确认批量生成步骤终态。本规格保留历史 pending/active step 事实，不把确认等同于步骤清扫、安全停止或未知结果已结清。

封闭普通账本不能屏蔽新发现的可信 unknown/副作用或证据矛盾；这些必须沿独立 incident/调和路径持久处理，禁止忽略风险、改写原结局或解除 quarantine。incident 的接收权限、幂等、事务、拒绝/响应丢失恢复仍 planned/not_run；未冻结和实现该路径之前不能宣称完整恢复 Ready。

## 7. 计划验证与剩余门禁

独立测试/审查须核对固定合成矩阵：四种原终结快照；同结局首确认；错结局/身份/历史 token/关闭代次/证据/receipt/水位拒绝；有效、等于到期、过期、撤销、缺省及非法窗口；缺省窗口不阻塞风险关闭；租约过期/新 token 已推进；原凭证吊销先于缓存与同 Agent 轮换；同 key/新 key 四类重放冲突；首写 attempt version+1、其他聚合/事件/预算零变化；关闭快照不改调和或新 attempt；confirmed 后封普通账本但不抹 incident；leased 未started不伪造 planner 前提。

本轮执行仅为静态规格一致性检查，不称业务 Red/Green。未来业务实现须另行冻结精确服务/存储合同、窗口参数、规范化和错误顺序，先观察目标行为缺失的实际 Red，再实现并独立 Green/Review。

可信事实签发、确认窗口实际配置/持久化、凭证撤销/IAM、普通步骤与全部 job/attempt联动、清扫服务、incident/调和、检查点/receipt预算、真实 MySQL并发/崩溃/幂等/outbox恢复、claim响应丢失、Agent/浏览器/真实平台/UAT和生产验收均保持 planned/not_run。完整42条 AC/trace 不因本子范围核对关闭，DEC-007b及其他待决事项按原门禁处理。
