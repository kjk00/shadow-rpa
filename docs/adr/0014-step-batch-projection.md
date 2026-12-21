# ADR-0014：完整步骤快照上的全批纯投影

状态：2026-12-04 纯计划器子范围已完成独立 Ready、实际 Red、实现与独立 Green/Review，无剩余审查阻断。测试与审查分别独立复算250个固定案例（38接受、212拒绝）一致；新增275项行为方法在目标模块不存在时全部因缺失 API 断言失败（0 errors）。本轮主代理、测试和审查分别读回原始日志并核验冻结身份；主代理独立复跑仍275项缺失 API失败后，授权开发仅新增计划器及包导出。独立目标275/275、全量单元744/744、规格144/144，证据见[执行记录](../test-reports/s3-step-batch-2026-12-04.md)。这不代表服务或业务批准。切片 S3.3c，关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；REQ-EXEC-003/004/005 的序号、取消和未知仅覆盖本地计划子范围。完整 42 条 AC/trace 保持 planned/not_run。

## 1. 范围与信任边界

承接 [ADR-0009](0009-event-sequence-planning.md)、[ADR-0011](0011-step-event-projection.md) 和 [ADR-0012](0012-execution-lifecycle-decisions.md) §4。新增严格 step-only 的完整批次纯计划器，按固定发布流程全量步骤快照推演，全部通过后才返回不可变变更；不增加依赖、服务、UI 或持久化，不修改旧三个执行模块。

输入来自可信上层：已认证并通过租约/fencing、绑定同一 tenant/attempt/固定发布流程的快照、已过滤重放的新增摘要，以及一一匹配的完整内部事件与可信证据。该函数不计算摘要、不核验事实来源、不接收原始 data/occurred_at。上层必须将证据绑定到该 attempt/fencing、步骤启动记录与停止代次；本 API 不携带/鉴别这些资源身份，不能自行证明跨 attempt 隔离，不能直接暴露给 Agent。只匹配事件三元组不构成真实性证明。

普通步骤计划不包含 job/attempt/账号锁版本或终态，unknown 的 stop/quarantine 只是联动意图。整批拒绝也不会自动保存 incident；拒绝包含可信 unknown 的服务请求仍须 ADR-0012 的独立持久安全屏障。完整服务合同、取消观察命令、complete、失败重试、incident恢复和 MySQL 原子性继续非 Ready，不因纯计划器通过而放行。

## 2. 精确内部 API

模块 `shadow_rpa.execution.step_batch`，函数 `plan_step_event_batch(snapshot, new_events, events, evidences, *, cancel_requested)`；execution 包导出该函数、`StepBatchDecision` 和 `StepChange`。所有容器、键和标量先验证精确类型，不接受子类、自定义 Mapping/迭代器，不转换、trim 或调用动态对象。

| 输入 | 精确形状 |
| --- | --- |
| snapshot | 原生 dict，恰有 steps、last_sequence、attempt_started、stop_required、quarantine_required 五个原生字符串键 |
| snapshot.steps | 原生 list 或 tuple，1..100 项完整发布顺序；每项是恰有 step_id/state/version 的原生 dict，语法沿用 ADR-0011；ID 唯一，版本为非负原生 int |
| last_sequence | 正原生 int，是可信已确认事件水位；attempt.started 已在同一连续账本中确认，因此不允许0；不由本函数重新查询历史 |
| attempt_started | 原生 bool 且必须 True；表示已有已确认 attempt.started。已停止 attempt 可凭独立证据上报在途结果或清扫，不表示可以执行新动作 |
| stop_required / quarantine_required | 原生 bool，表示已有权威屏障；quarantine=True 必须 stop=True；任何 uncertain 步骤必须 quarantine=True |
| new_events | 精确原生 tuple，0..100 项；元素精确为 ADR-0009 `EventSummary`（不接受其子类），三个成员分别验证其既有 UUID/正 int/64 位小写摘要语法；不接受 dict 适配器 |
| events | 原生 list 或 tuple，0..100 项；每项恰为 ADR-0011 event 五字段，type 仅七种 step.*。attempt.* 或其他 type 都是 INVALID_STEP_EVENT |
| evidences | 原生 list 或 tuple，0..100 项；每项恰为 ADR-0011 evidence 四字段，facts 全部键为原生 str，值为原生 bool，可有无关键 |
| cancel_requested | 必传原生 bool，来自可信取消快照，不取自客户端时间或 data |

new_events 只来自成功的 S3.2 new_events；该前置来源无法由本函数证明。仍检查新摘要ID/sequence不得批内重复、序号从 last_sequence+1 连续，不排序、不去重、不把历史事件再次投影。三数组必须长度相等且逐项三元组完全相同。原始事件 type/step_id 的摘要真实性仍由上层绑定。

即使 exact EventSummary 被绕过正常构造而缺少成员，也应返回 INVALID_NEW_EVENTS，不抛 AttributeError；成员值仍逐一精确验证，不调用动态对象。

没有另一个 expected_version 参数：输入为一个可信全量版本快照，输出每次变更携带原版本，未来事务须对初始版本 CAS；本函数不能伪称已做数据库 CAS。

## 3. 合法完整快照

所有正常步骤仅有 succeeded 前缀，随后至多一个 running/waiting_human，再后全部 pending；也允许无活动步骤的 succeeded* + pending*、全 pending 或全 succeeded。

stop_required=True 时，允许以下两种额外布局：succeeded* + (failed 或 uncertain) + cancelled* + pending*；succeeded* + cancelled+ + pending*。既有活动步骤后仍须全 pending，不能在活动步骤未收敛时已有清扫。任意布局中都不可出现多个 active、pending 中间夹已执行步骤、failed/uncertain 多个屏障、屏障后 succeeded 或活跃态。failed/cancelled/uncertain 任一个存在都必须 snapshot.stop_required=True，不以调用参数 cancel_requested 替代快照已有屏障。

quarantine=True 可来自独立 incident，因此不要求快照必有 uncertain；但必须 stop=True，且只有清扫/在途证据通道可继续记结果，不能解除隔离。快照全 succeeded 且已有 stop/quarantine 也合法，空批只保留屏障。

## 4. scratch 推演与事实

开始有效 stop = snapshot.stop_required OR cancel_requested；quarantine 从 snapshot.quarantine_required 起单调 OR。全部形状及绑定检查结束后，在私有快照逐项处理；每项都重新定位当前活动步骤或最早 pending，绝不复用初始 current。

始终要求逐事件 `step_belongs_to_attempt=True`。未停止时普通事件还须 `attempt_accepts_step_events=True`；它保持 ADR-0011 未停止、可接收普通步骤证据的含义。已停止时的活动终态改须 `inflight_result_authorized=True`，表示上层已核验该唯一活动操作与启动记录/attempt/fencing/停止代次绑定；不再要求 attempt_accepts_step_events。清扫改须 `cleanup_authorized=True`，上层核验清扫权限与当前停止代次；不伪造用户取消或 attempt 可执行事实。

`step_is_current`、`sequence_is_next` 不参与授权，既有同名布尔 facts 可存在但即使为 False 也不影响结果：顺序完全由 scratch 和连续摘要推导。其余无关布尔 facts 同样不参与。

| 事件 | 允许源态 → 目标 | 除上列公共要求外的必需 True facts |
| --- | --- | --- |
| step.started | 无 active 时当前最早 pending → running，之前必须全部 succeeded | step_start_allowed |
| step.waiting_human | 当前 running → waiting_human | human_wait_defined |
| step.resumed | 当前 waiting_human → running | human_probe_passed |
| step.succeeded | 当前 running → succeeded | step_success_verified |
| step.failed | 当前 running/waiting_human → failed | known_failure |
| step.uncertain | 当前 running/waiting_human → uncertain | unknown_result |
| step.cancelled | 当前 running/waiting_human → cancelled | safe_stop_confirmed、result_known |
| step.cancelled 清扫 | 无 active，当前最早 pending → cancelled，且有效 stop=True | cleanup_authorized（不要求普通 attempt guard 或 cancel_authorized） |

未停止时正常成功推进到下一步；同一步 started→waiting_human→resumed→succeeded 可在一批完成，每项分别 version+1。waiting_human 不能直接 succeeded。failed/cancelled/uncertain 立即令 stop=True，uncertain 再令 quarantine=True；状态机普通终态不能重写或 no-op。

有效 stop=True 后禁止任何 started/waiting_human/resumed；最多允许当前唯一 active 的一条终态（succeeded/failed/uncertain/cancelled，仍遵守源态与证据）。它终结后只接受按发布顺序清扫最早 pending。初始已停止时不能先 started 制造在途；批内首次 stop 由某个 active 终态产生时，该步骤已经结束，不能再记录第二条在途结果。清扫不得跳过 active、跳步、复活终态或清除隔离。没有用户取消时，已知失败/unknown/安全停止后的授权清扫同样允许。

step 在取消下 succeeded 仅记录步骤结果，不判断整个 job 取消竞争或 complete 成功。拒绝不是隔离事务，接受也不是执行许可。

## 5. 不可变输出与拒绝

两个结果类型均为 frozen、slots dataclass，仅包含原生不可变标量和 tuple：

- StepChange 字段恰为 step_id、from_state、from_version、state、version；每个接受事件一个变更，按事件顺序（同一步可多次），version=from_version+1。step_id 仅在接受结果中输出可信快照中已验证的值。
- StepBatchDecision 字段恰为 accepted、changes、last_planned_sequence、stop_required、quarantine_required、error_code。

全部接受：changes 为所有 StepChange 的 tuple，last_planned_sequence 为末新序号；空批为初始水位和空 tuple，不增步骤版本。stop/quarantine 为推演后粘滞值，error_code=None。空批仍校验全部输入和上下文。

任一拒绝：changes=()，不返回 scratch 或失败下标/事件/摘要/facts；stop_required=True；仅在整个 snapshot 有效时返回其原始 last_sequence 和原有 quarantine_required，否则 last_planned_sequence=None、quarantine_required=False。绝不保留失败批内新增的 quarantine 意图冒充已应用隔离，也不能用 False 清除外部已有隔离。输入不修改；结果与输入/随后修改完全分离。不含可变引用、动态异常文本，不调用非法键值的比较、哈希、truthiness、repr 或其他回调。

## 6. 完整错误优先级

按以下全阶段顺序；阶段4/5的后项形状错误优先于阶段7的前项 scratch 语义错误。摘要冲突/连续性属于阶段3，仍优先阶段4/5；阶段内按输入序号找首错：

1. INVALID_BATCH_SNAPSHOT：snapshot 任意形状、值、长度、唯一ID或完整布局非法（含未started、stop/quarantine矛盾）。无效快照不保留任意字段。
2. INVALID_CANCEL_CONTEXT：cancel_requested 非原生 bool。
3. INVALID_NEW_EVENTS：摘要 tuple、元素类型/字段、0..100 限额非法；全部语法合法后，批内重复 ID 或 sequence 为 IDEMPOTENCY_CONFLICT；之后与原水位不连续为 EVENT_SEQUENCE_GAP。
4. INVALID_STEP_EVENT：events 容器/长度/任意事件形状非法，包含所有 attempt.* 和未知类型；不回显该类型。
5. INVALID_EVENT_EVIDENCE：evidences 容器/长度/任意 evidence/facts 非法。
6. BATCH_BINDING_MISMATCH：三个合法数组长度不同，或任一逐项 event/evidence 三元组与摘要不同。
7. 按批序执行如下语义优先级：
   a. EVENT_STEP_MISMATCH：该 event.step_id 不属于发布快照。
   b. NOOP_TRANSITION：目标等于该步骤当前态；否则源态不允许为 INVALID_STATE。此处仅判断表中源态，pending cancelled 的授权/stop 后置。
   c. EVENT_OUT_OF_ORDER：活动步骤事件未指向当前唯一 active；started 在仍有 active、未指向最早 pending、或之前未全部 succeeded 时拒绝；pending cancelled 在仍有 active 或不是最早 pending 时拒绝。即使 caller step_is_current=True 也拒绝。
   d. EVENT_BLOCKED_BY_STOP：有效 stop 时 started/waiting_human/resumed，或未停止时 pending cancelled。
   e. TRANSITION_GUARD_FAILED：按第4节所选分支，缺少或为False的公共/逐边 facts。

语义错误不改变已通过阶段的原始快照或水位。新函数可复用旧常量或调用部分纯逻辑，但不得改旧入口语义、伪造 cancel/attempt guard，或漏掉任一全批检查。

## 7. Ready、TDD 与后续服务门禁

主代理维护本 ADR 与主规格；测试独占固定向量、计划、新 unit/spec 与报告；开发仅在 Ready 和实际缺失 API Red 后写 step_batch.py 及 execution 包导出；审查只读。先独立求出完整 oracle，复核初态布局/序号绑定/错误顺序/停止清扫及不可变拒绝，再冻结测试身份并观察实际 Red。

Ready 资料：[固定向量](../test-fixtures/s3-step-batch-v1.json) SHA-256 77ab03c38b0d2012b8d7d48ba437216d29820890672b315a19f72bb437d2ddbc；[测试计划](../test-plans/s3-step-batch-v1.md) Ready时 SHA-256 9ff391e4cce59596d139fa3c464ff50c9823abfb287f603fed97ef4d35550786。独立审查逐项复算250/250，49项状态矩阵完整，7项外层上下文未执行。后续计划/报告的执行状态补记不改写该时点身份；新测试和fixture Red→Green须守恒。

固定向量至少覆盖正常跨步、人等恢复、全重放空后缀、100/101新增边界、快照1/100/101步、唯一ID、顺序/版本逐事件推进、首中末失败空计划、三路错绑/重复/缺口/attempt范围外、取消前在途、等待中停止、known/unknown后多批按序清扫、所有必需facts缺失/False、初始隔离粘滞和动态类型不触发回调。

业务测试 Red 必须是此 API 缺失，不把环境/依赖错误算行为证据。Green 后独立完整回归并核验旧三个执行模块和旧测试身份守恒。Docker 实测仍受 ADR-0013 所记外部源超时阻塞，不能称容器 Green；新报告不使用指向未纳入镜像的新原始日志的 Markdown 链接。计划器 Ready 仅覆盖此 ADR，不冻结或完成后续服务/数据库合同。
