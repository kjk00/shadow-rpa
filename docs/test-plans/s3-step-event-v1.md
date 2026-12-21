# S3.3b 步骤事件单事件纯裁决测试计划

状态：2026-12-04 独立 Ready、实际 Red、独立 Green 与最终独立审查已完成，无剩余阻断；目标 168/168、全量单元 469/469、规格 128/128。草案未获业务批准。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；取消/未知只覆盖 REQ-EXEC-004/005 的本地计划子范围。依据 [ADR-0011](../adr/0011-step-event-projection.md) 与 [合成向量](../test-fixtures/s3-step-event-v1.json)。完整 AC/trace 仍为 planned/not_run。

## 范围、输入与分工

目标 API 为 `shadow_rpa.execution.step_event.project_step_event(current_step, event, evidence, expected_version, *, cancel_requested)`，以及 execution 包公开函数和 StepEventDecision。这里只裁决一个步骤的一条新事件；不接收历史/批次，不修改 job/attempt、事件水位或账号锁，不证明鉴权、租约、证据真实性、真实停止或隔离。不能把循环调用该函数并逐条写库当作批次原子性。

测试角色独占本计划、fixture、tests/unit/test_step_event_projection.py、tests/spec/test_step_event_spec.py、本轮报告及对应原始证据；开发在 Ready/实际 Red 后仅写新模块及包导出，审查只读，主代理维护 ADR 和主规范。复用现有 Python 3.12/Poetry，不安装依赖或创建服务。

fixture 含 149 个完整单事件案例，其中 22 个接受、127 个拒绝；另有 8 个上下文案例全部 planned/not_run。每个案例提供完整 input、六字段 expected 和 contract_rule，无运行实现产生的预期。输入先深复制；摘要仅为合成绑定标记，不声称对应真实事件内容。

## 最小行为矩阵

1. 七事件乘七源态共 49 项覆盖全部允许边、不允许边及目标相同的 NOOP。pending cancelled 的合法矩阵行须 cancel_requested=True；running/waiting_human cancelled 在无用户取消时也可凭安全停止事实记录。waiting_human 不能直接 succeeded，须另行 resumed。终态及 uncertain 不能通过普通事件重跑或调和。
2. 公共 attempt_accepts_step_events、step_belongs_to_attempt 以及各边事实逐项缺失拒绝；行为补充测试逐边逐源态再覆盖每个必需 fact=False。facts 只允许原生 str 键和 bool 值；未知布尔项可接受，未知非布尔项也须形状拒绝。data、自报 probe/guard、occurred_at 不能替代可信事实；原始事件 DTO 多字段直接拒绝。
3. 取消时 started/waiting_human/resumed 拒绝；在途 succeeded/failed/uncertain/cancelled 可记录且 stop=True。pending 清扫须取消命令和 cancel_authorized，允许没有 current/sequence 事实；仍须公共事实、版本和归属。active cancelled 仍须 current、安全停止及结果已知。
4. event/evidence 三元组逐字段精确绑定；step_id 必须匹配当前快照；不计算摘要、不靠相同三元组授予信任。所有接受 state 为固定目标且 version+1；failed/cancelled 为 stop、uncertain 为 stop+quarantine，其余由取消标志决定 stop。拒绝统一 stop=True/quarantine=False，不表示清除已有隔离。
5. 精确阶段优先级逐项组合：snapshot → event → cancel 类型 → expected 版本/冲突 → evidence 形状/绑定 → step 绑定 → NOOP/源态 → 公共 facts → cancel 门禁 → 边 facts。特别版本先于 NOOP，不改 S3.1 的历史优先级。snapshot.version 非法是 INVALID_STEP_SNAPSHOT，expected_version 非法是 INVALID_VERSION。字典插入顺序不应改变结论。
6. 行为补充覆盖三个映射及 facts 的原生类型/子类/自定义 Mapping 拒绝，精确键集和原生键、全部字段缺省/多余、step_id 长度 1/128/129 及 ASCII 完整匹配、UUID/摘要大小写/尾换行、sequence 正整数与 bool/float/int 子类、两个版本及 cancel 原生值；输入无副作用，生成器/动态 Mapping 不被消费。
7. 结果必须是恰六字段的 frozen/slots StepEventDecision；无 `__dict__`、无动态输入引用，原输入后续修改不能改变结果。拒绝仅净化保留合法原生 state/version，非法私有值/ID/摘要/facts/异常文本不回显；即使快照的其他字段坏，合法 state/version 仍保留。非法 Mapping/dict 子类不能读取其动态 get/items/keys，净化输出为 None/None。

## Ready、Red 与回归证据

独立审查先核对全部 fixture oracle、优先级、上下文界限与 ADR 一致；主代理授权后才写测试。行为测试在模块缺失时须产生明确的目标 API 缺失断言失败，不用依赖/语法/导入意外错误充当 Red。静态规格测试只核对 ADR、fixture、计划、追踪与范围，不充当行为 Red。观察并留存真实失败后才允许开发；冻结 oracle 不得为实现更改。

Green 后独立运行目标行为、全量 unit、全量 spec、tools/check_m0.py、poetry check --lock、git diff --check，记录实际命令/时间/计数/环境与 Red/Green 文件身份；当前回归基线 unit 301、spec 124。方法数与表驱动子用例数分开记录，实际日志不打印原始私有值。无需新增包、HTTP 或真实执行依赖。

实际新增 168 个目标方法：149 个固定向量方法和 19 个补充方法；后者含逐边事实、原生类型和全字段子类、碰撞动态键/值无回调、顺序无关及冻结/净化等表驱动子用例，子用例不另计方法数。4 个新增静态方法先通过。Red 于 2026-12-04 04:14:44.729467–04:14:45.249775 UTC 实际运行，168 failures、0 errors，全部为缺失目标 API 的断言，退出码 1；目标模块当时不存在。主代理读回原始输出并核验哈希后才授权开发。详见 [执行记录](../test-reports/s3-step-event-2026-12-04.md) 和其中原始日志/身份文件；测试及 fixture oracle 在 Red 后冻结。

独立 Green 于 2026-12-04 04:16:54.718170–04:16:55.240174 UTC 完成，目标 168/168；全量 unit 469/469、spec 128/128，无跳过。静态工具 28 OK/1 预期 warning/0 失败，锁与差异检查通过；静态计数含现有虚拟环境 JSON 解析，不能视为业务能力数量。Green 身份确认两测试与 fixture 和 Red 完全相同，S3.1/S3.2 源码未改。完整 AC/trace 和八项外层上下文仍未验收。

## 继续保留的验收门禁

八个 context_only_cases 不由本函数验收：attempt 三事件/complete 终结权，job 取消粘滞，新增后缀绑定/重放零变化，全批后项拒绝，隔离原子传播，可信证据鉴权，完成 receipt/verify 及取消观察竞争，真实 MySQL CAS/恢复。它们不计通过。完整流程顺序由可信 facts 输入，不假装一个 step 快照已独立证明全流程；单事件 version+1 也不是持久化 CAS。浏览器/商家平台、业务 UAT、生产验收与 S3.1 历史 Red 缺口继续未完成。
