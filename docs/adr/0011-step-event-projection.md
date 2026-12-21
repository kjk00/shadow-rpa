# ADR-0011：步骤事件的单事件纯裁决计划

状态：拟定；日期：2026-12-04，未获业务批准。切片 S3.3b；主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；取消和未知结果只涉及 REQ-EXEC-004/005、AC-EXEC-004-01/02/03、AC-EXEC-005-01 的本地计划子范围。所有完整 AC/trace 保持 planned/not_run。

## 1. 范围与职责

[ADR-0010](0010-execution-evidence-contract.md) 已对齐事件信封，但没有定义 attempt 状态机、完整事件投影、批次提交或 complete 终结权。本切片先实现七种 step.* 的单事件裁决：绑定具体事件的可信事实、选择 [ADR-0008](0008-execution-state-transition-core.md) 既有步骤边、检查版本与取消门禁，返回不可变状态/版本和停止/隔离意图。复用现有 Python 3.12 / Poetry，不新增依赖、服务或数据库。

此入口不是完整 reducer，不输入/改变 job、attempt、账号锁、事件水位或历史。三个 attempt.* 事件明确拒绝，不能吞成 no-op。流程顺序和主体/步骤归属由外层核实为 facts，本函数不根据一个步骤快照推断全流程，也不验证租约或证据真实性。单事件接受不是提交或执行许可。

外层未来只能对 ADR-0009 已确认的 new_events 准备一一绑定的投影输入，不能将重放事件再次送入本入口并视作接受；本层没有历史，无法自行识别重放。严禁把本函数循环调用并逐条写库当成整批原子实现。后续完整批次计划必须先试算全批、后项失败返回原快照/空计划，配合真实 MySQL 事务与初始版本 CAS 验收；这些不在本轮实现。

## 2. 内部 Python API 与规范输入

模块 `shadow_rpa.execution.step_event`：`project_step_event(current_step, event, evidence, expected_version, *, cancel_requested)`，经 execution 包公开导出该函数与 `StepEventDecision`。输入不是 HTTP DTO，不能将原始 ExecutionEvent（含 data/occurred_at）直接上传给本入口，也不向 OpenAPI 新增字段。

三个映射只接受原生 dict，键恰为下表列出的原生字符串，不消费自定义 Mapping、子类或迭代器。字符串不 trim、不转换类型：

| 输入 | 精确字段及约束 |
| --- | --- |
| current_step | step_id：原生字符串，ASCII 字母开头，余为字母/数字/下划线/连字符，总长 1..128；state：ADR-0008 步骤枚举原生字符串；version：非负原生 int |
| event | event_id：小写带连字符 UUID，沿用 ADR-0009 不限制版本/variant；sequence：正原生 int；payload_sha256：64 位小写 ASCII hex 原生字符串；type：本 ADR 七种 step 事件之一；step_id：同上述内部模式 |
| evidence | event_id、sequence、payload_sha256：同上摘要语法；facts：原生 dict，全部键为原生字符串、值为原生 bool；允许无关布尔 facts，但不允许原始 data 或动态对象冒充事实 |
| expected_version | 非负原生 int，与 current_step.version 精确相等 |
| cancel_requested | 必传原生 bool，代表可信上层快照中的取消命令，不取自 Agent 时间或 data |

bool、int/str/dict 子类不作对应原生值接受。内部 step_id 使用完整匹配，拒绝末尾换行；这仅固定本入口，ADR-0010 登记的 HTTP step_id 模式边界仍须在完整原始事件校验切片修复，不能因此声称 OpenAPI 已修改。

facts 允许任意原生字符串键（包括空串或无关名称）对应原生 bool，不另设白名单或长度限制；只列明的必需事实参与裁决。动态/非法值不作 truthy 转换。

evidence 的三元组必须与 event 完全相同；event.step_id 必须等于 current_step.step_id。绑定只防止错配，不使不可信数据变可信，也不证明摘要对应完整事件内容。可信服务后续须将核验结果绑定到选定 attempt 的该事件类型、step_id、原始内容及摘要；不能把客户端自报的同三元组 facts 当作授权。

## 3. 可信 facts 和允许转换

全部接受均要求 `attempt_accepts_step_events=True`、`step_belongs_to_attempt=True`。前者必须由外层确认当前 attempt 已 started、处于 running/waiting_human、未终结/隔离/停止，job 可接收步骤证据，且请求通过主体、有效租约/fencing 等相关门禁；本层只检查给定布尔值，不提供那些保证。后者确认步骤属于当前 attempt 的固定发布流程。

除 pending→cancelled 清扫外，全部接受还要求 `step_is_current=True`。active 步骤的成功、失败、未知和停止不能用另一合法步骤的证据替代。事实名称和来源的约束：success/probe/known_failure/unknown_result 必须来自受控适配器、核对器或已验证证据；reason、artifact UUID、event.data 中的 true 及 occurred_at 本身都不能置事实为 True。

| type | 允许源态 → 目标 | 额外必需 facts（均精确 True） | cancel_requested=True |
| --- | --- | --- | --- |
| step.started | pending → running | step_is_current、sequence_is_next、step_start_allowed | 拒绝 |
| step.succeeded | running → succeeded | step_is_current、step_success_verified | 可记录在途已知结果，返回停止意图 |
| step.waiting_human | running → waiting_human | step_is_current、human_wait_defined | 拒绝新增等待 |
| step.resumed | waiting_human → running | step_is_current、human_probe_passed | 拒绝恢复新动作 |
| step.failed | running/waiting_human → failed | step_is_current、known_failure | 可记录，返回停止意图 |
| step.uncertain | running/waiting_human → uncertain | step_is_current、unknown_result | 可记录，返回停止及隔离意图 |
| step.cancelled | pending → cancelled | cancel_authorized，并且 cancel_requested 必须 True | 清扫例外：不要求 step_is_current/sequence_is_next |
| step.cancelled | running/waiting_human → cancelled | step_is_current、safe_stop_confirmed、result_known | 可记录；无用户取消时也可因已证实安全停止而记录 |

pending 清扫只跳过普通当前/顺序 gate，不跳过发布流程归属、已启动 attempt、版本及取消授权。全流程清扫按何种顺序提交留后续批次裁决；单事件不能据此证明全体剩余步骤已取消。

waiting_human 不接受直接 step.succeeded，须先以探针通过的 step.resumed 回到 running；取消后不允许恢复，因此等待期间不能借成功事件绕过停止边界。成功、失败、取消和 uncertain 步骤没有普通出边，也不授权重跑或调和。新 event_id 不使相同语义变为合法重放。

## 4. 输出与错误优先级

`StepEventDecision` 是 frozen、slots dataclass，字段恰为 accepted、state、version、stop_required、quarantine_required、error_code。

- 接受：state 为表中目标，version 为输入版本 +1；error_code=None。step.failed、step.cancelled、step.uncertain 或 cancel_requested=True 均令 stop_required=True；其余接受为 False。仅接受 step.uncertain 时 quarantine_required=True。
- 拒绝：accepted=False；state 只保留属于步骤枚举的原生当前 state，否则 None；version 只保留非负原生当前 version，否则 None。stop_required=True、quarantine_required=False、错误码固定；没有可应用的状态变更，不回显 step_id、event、摘要、facts、无效对象或私有输入。即使快照因其他字段非法，合法的当前 state/version 仍可净化保留。

stop_required=False 只表示本次裁决未新增停止意图，绝不是允许浏览器动作或续租。拒绝的 quarantine_required=False 只表示没有接受的隔离计划，不能用来清除既有隔离。接受的停止/隔离也只是计划，不证明节点真的停止或数据库账号锁已更新；下游未消费这些意图之前，不能接入真实执行。

拒绝净化只在 type(current_step) is dict 时读原生映射内容；dict 子类/自定义 Mapping 一律 state=None、version=None，不调用其 get、keys 或 __getitem__。原生 dict 也只能通过原生字符串键识别 state/version，不对动态键/值执行比较、哈希、字符串化、truthiness 或回调。即使其 step_id/额外字段非法，仍可保留符合原生标量规则的 state/version。

错误按以下完整阶段优先级返回，不因字典输入顺序改变：

1. `INVALID_STEP_SNAPSHOT`：current_step 类型、字段或任一值非法。
2. `INVALID_STEP_EVENT`：event 类型、字段或任一值非法（包括全部 attempt.*、未知类型）。
3. `INVALID_CANCEL_CONTEXT`：cancel_requested 不是原生 bool。
4. `INVALID_VERSION`：expected_version 非法；`STALE_VERSION`：与有效 snapshot version 不等。
5. `INVALID_EVENT_EVIDENCE`：evidence/facts 形状或字段值非法；`EVENT_EVIDENCE_MISMATCH`：合法三元组与 event 不同。
6. `EVENT_STEP_MISMATCH`：合法 event.step_id 与 snapshot.step_id 不同。
7. `NOOP_TRANSITION`：目标等于当前状态；否则不在允许源态时 `INVALID_STATE`。本入口先检查版本再判 no-op，与既有通用转换入口的历史校验顺序区别是有意且互不修改。
8. `TRANSITION_GUARD_FAILED`：缺少/为 False 的公共 attempt/归属 facts。
9. `EVENT_BLOCKED_BY_CANCEL`：取消时 started/waiting_human/resumed，或未取消时 pending→cancelled。此处优先于余下逐边 facts。
10. `TRANSITION_GUARD_FAILED`：缺少/为 False 的逐边 facts（包括要求当前步骤），不使用 truthy 替代 True。

current_step 的非法 version 属 INVALID_STEP_SNAPSHOT，expected_version 非法属于 INVALID_VERSION，两者不能混淆。本入口允许的状态边和 guard 与 S3.1 一致，但新增上下文/绑定/取消 gate；可以复用 transition_step 最后裁决，不能修改既有函数错误顺序或历史行为。

## 5. 保留的联动和事务门禁

本 ADR/S3.3b 当时不涉及 attempt.failed/uncertain 的终结选择；后续决定见 ADR-0012，仍不声称 complete、job/attempt 版本或账号锁已经联动。外层未满足以下 Ready，不得把本函数接入事件服务：

上述业务终结权、取消观察与失败重试政策方向已由业务决策人按 [ADR-0012](0012-execution-lifecycle-decisions.md) D1a–D9 选择方案 A；主代理已按授权选择后续技术方向，精确 DTO、凭证协议和失败恢复服务合同仍待同步冻结。本 ADR §5 是执行门禁，不构成对这些细节的默认选择。

1. 冻结 attempt 三事件与 complete 的终结权、失败后权威停止记录、unknown 的 job/attempt/quarantined 原子传播、后续 complete 同结局确认及相反结局拒绝、授权调和。不能把停止意图当日志忽略，也不能在等待 complete 期间继续新动作。
2. 冻结全流程有序快照、step 与 job/attempt 的 waiting/resumed 映射及版本增量。job.cancel_requested 保持粘滞，迟到步骤结果不恢复 job.running；本层不修改 job，自然不能证明粘滞已经落库。
3. 取消后的在途成功只证明该步骤结果可记，不证明整任务满足“观察取消前已完成”。成功完成竞争的可信观察凭证、receipt 全集/verify、全体步骤检查必须另行冻结。
4. 摘要与原始事件/可信 evidence 的来源校验、事件与 S3.2 new_events 的一一绑定、历史重放零变更、全批后项拒绝无部分计划、初始资源版本 CAS、事件水位/状态/审计/outbox 同事务，以及真实租约/权限/并发/崩溃恢复均须后续测试。
5. 检查点精确字段/事务组、receipt 预算、逐步 receipt 绑定和 v1 不跨步骤自动续跑的限制继续适用 ADR-0010。本单事件版本 +1 不构成真实持久化 CAS 或恢复凭证。

## 6. 测试与分工

主代理维护本 ADR 和关联主规格；测试先写 [固定向量](../test-fixtures/s3-step-event-v1.json) 与 [计划](../test-plans/s3-step-event-v1.md)，独立 Ready 后才新增 tests/unit/test_step_event_projection.py 与 tests/spec/test_step_event_spec.py 并观察目标模块不存在导致的明确断言失败。环境/导入意外错误不算 Red。开发只在主代理核验 Red 后写新模块和包导出，不改 S3.1/S3.2 源码；审查只读检查 Ready、行为、安全输出及实际证据。

目标行为应覆盖七事件全部允许源态、全部非允许源态、公共/逐边事实逐项拒绝、三元组/步骤错配、取消门禁/清扫例外、优先级、原生类型/子类拒绝、输入不变/冻结结果和私有值不回显。纯层缺省无 I/O，不安装依赖。测试与向量在 Red 后不为实现改变 oracle；全量单元、规格、静态、锁和差异检查独立执行，报告 planned、已执行局部证据与完整生产验收分别记录。

## 7. 本地 Ready 复核记录

2026-12-04，测试与审查角色分别使用独立预期复算全部 149 个固定案例，均为 149/149 一致（22 接受、127 拒绝）；七事件乘七源态矩阵完整，8 项外层上下文继续 planned/not_run。审查交叉核对需求、领域、Agent 协议、验收、切片门禁及既有 11 条步骤边后，未发现本单事件子范围的 Ready 阻断。主代理据此授权先写测试和观察缺失模块的实际 Red，未以 Ready 代替实现、Green、完整 AC 或业务批准。

实现前主代理和测试角色分别复验现有基线：单元 301/301、规格 124/124；主代理另执行静态检查 28 OK/1 预期 warning/0 失败、锁和差异检查通过。warning 为 39 个未来测试路径；静态 OK 含现有虚拟环境 JSON 解析，不是业务能力数量。环境为已有 Python 3.12.15 / Poetry 工具链，无新增依赖或基础设施。

随后新增 168 个行为测试方法（149 固定案例、19 补充方法），在目标模块尚不存在时全部因目标 API 缺失断言失败，0 errors。主代理和审查分别核验原始日志后才授权开发；实现只新增 `step_event.py` 和包导出，既有 S3.1/S3.2 源码不变。测试独立 Green：目标 168/168、全量单元 469/469、规格 128/128；审查独立运行目标及静态规格，并以独立 oracle 核对 802,816 个事实组合、149 固定案例和 56 个动态输入探针，无剩余阻断。审查探针例数不计入 unittest 方法数，也不代表外层验收。测试及 fixture 在 Red/Green 间身份不变；实际时间、命令、日志、哈希及保留门禁见 [执行记录](../test-reports/s3-step-event-2026-12-04.md)。
