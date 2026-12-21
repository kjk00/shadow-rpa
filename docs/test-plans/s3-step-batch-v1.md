# S3.3c 完整步骤快照全批纯投影测试计划

状态：2026-12-04 本纯子范围已获独立 Ready，随后新增测试并观察实际缺 API Red（275 failures、0 errors）；主代理核验后授权实现，测试独立 Green：目标 275/275、全量单元 744/744、规格 144/144，审查角色独立 Review 无阻断。草案不等于业务批准。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；REQ-EXEC-003/004/005 的序号、取消和未知仅覆盖本地计划子范围。依据 [ADR-0014](../adr/0014-step-batch-projection.md) 和 [固定向量](../test-fixtures/s3-step-batch-v1.json)。完整 42 条 AC/trace 保持 planned/not_run。

## 输入、范围与职责

目标为 `shadow_rpa.execution.step_batch.plan_step_event_batch(snapshot, new_events, events, evidences, *, cancel_requested)`，及 execution 包导出的函数、StepBatchDecision、StepChange。输入是可信完整发布流程快照、已过滤重放的新增摘要及绑定的内部事件与证据；输出只是整批不可变变更计划，不调用服务或持久化。拒绝不是隔离事务，接受不是执行许可；本 API 无 tenant/attempt/fencing 身份参数，不能自行证明跨 attempt 隔离或可信证据来源。

主代理维护 ADR 与主规格。测试角色独占本计划、fixture、`tests/unit/test_step_batch_projection.py`、`tests/spec/test_step_batch_spec.py`、本轮报告及 `evidence/s3-step-batch-*`；开发仅在独立 Ready 和实际目标 API 缺失 Red 后写新 `step_batch.py` 及包导出；审查只读。不得改旧三个执行模块、旧测试或依赖，不读恢复归档，不创建基础设施。

fixture 有 250 个完整案例，38 接受、212 拒绝，每项含独立给出的 input、完整六字段 expected 和 contract_rule。49 项为七事件乘七源态矩阵。另有 7 项 context_only_cases 全部 planned/not_run，不计通过。摘要均为合成绑定标记，不声称对应真实事件内容。

JSON 无 tuple/dataclass：测试 adapter 只对 `new_events` 的原生 JSON list 编码构造 `tuple(EventSummary(**row) for row in raw_new_events)`，原生 null 等非 list 值保持原值；不将其他输入归一化，不 trim、排序、去重或转换标量。每个案例先深复制，adapter 保留每个摘要字段原值，包括非法 bool/大写值供 API 拒绝；使用既有 EventSummary 值类型仅为构造精确 API 输入，不能从旧投影或目标实现生成 expected。runtime 补充直接构造原生 tuple/list、子类、缺成员 EventSummary 等 JSON 无法表达的输入。

## 固定行为矩阵

1. 正常跨步推进与同一步 started→waiting_human→resumed→succeeded；每事件重新计算 current/最早 pending，每条 version+1，按事件顺序输出多条同一步变更。验证全 pending、全 succeeded、空新增后缀、水位与版本不变、取消空批停止及已有隔离空批保留。全重放的上层结果仅以空 new_events 表示，不把历史重新投影。
2. 七事件全部允许源态、目标相同 NOOP 与其余 INVALID_STATE；waiting_human 禁止直接 succeeded，终态不能重写。100 个同一步事件逐事件版本推进，100 步按序清扫；1/100/101 步、0/100/101 新增边界。
3. 完整快照拒绝多个 active、pending 后夹执行态、active 后成功、没有停止屏障的 failed/cancelled、unknown 无 quarantine、quarantine 无 stop、多失败屏障、屏障后成功/active、active 未收敛已清扫，以及非唯一 ID、未 started、水位 0/bool/float、版本负数/bool、额外/缺失字段等。无效快照统一不保留水位或隔离。
4. 未停止须 attempt_accepts_step_events，全部须 step_belongs_to_attempt；逐边 facts 每项缺失和 False 拒绝。全部默认 step_is_current=False、sequence_is_next=False、cancel_authorized=False，合法案例仍接受，证明这些旧字段不参与本层授权。
5. 有效 stop 后禁止 started/waiting_human/resumed，只能以 inflight_result_authorized 记录唯一 active 的一条合法终态，且可不提供 attempt_accepts_step_events；随后按发布顺序以 cleanup_authorized 清扫最早 pending。清扫不伪造取消、普通 attempt guard 或旧 cancel_authorized。known failure、unknown 和安全停止后无用户取消也可清扫；不能跳过 active/pending、制造第二条在途结果或复活终态。
6. 取消前在途成功与等待中停止，初始 stop/quarantine、独立 incident 隔离、跨批后续清扫均保留粘滞屏障。unknown 位于首、中、末，接受时仅计划 stop/quarantine；unknown 后的缺 guard 或非法后项整批回滚，新 quarantine 不冒充已持久化隔离，原有 quarantine 则保留。
7. 首、中、末语义失败以及合法前项后的 missing guard 必须 changes=()，返回原始合法水位与隔离，stop=True。任何失败均不得返回失败下标、scratch、事件、摘要、facts 或动态异常文本。
8. 新摘要语法、批内重复 ID/sequence、首/中缺口、倒序及历史序号，三数组长度/逐字段三元组绑定；attempt.*、complete、未知事件、原始事件多字段、facts 非 bool 均拒绝。API 只认新增摘要，不验证摘要真实性或 S3.2 来源。
9. 按完整阶段 snapshot→cancel→摘要全形状→冲突→连续性→事件全形状→证据全形状→绑定→逐事件语义执行；后项坏形状/错绑优先于前项语义。逐事件 step 归属→NOOP/源态→顺序→stop→facts；固定混合错误覆盖各相邻门禁，不以 caller 的 current/sequence 自报值绕过 scratch。

## Ready 后运行补充

以下为 Ready 时冻结的计划，实际执行结果见独立 Green 补记；不得用 JSON 静态自查替代运行，行为测试在 Ready 后才新增：

1. 精确容器与值类型：snapshot、steps、step/event/evidence/facts 原生 dict/list/tuple 的合法组合；拒绝各层容器、dict、str、int、tuple、EventSummary 子类、自定义 Mapping、生成器/迭代器和动态对象。new_events 必须精确 tuple，直接 list/dict 不被 adapter 帮忙接受；精确 EventSummary 绕过构造缺任一成员仍 INVALID_NEW_EVENTS，不能抛 AttributeError。逐字段覆盖缺失、多余、非法键、bool/float/int 子类、UUID/摘要大小写和尾换行、step_id 长度 1/128/129 与 ASCII 完整匹配。
2. 动态回调陷阱覆盖各阶段：带计数/抛错的 __eq__/__hash__/__bool__/__repr__/get/items/keys/__iter__/__getitem__；对象建立所需的前置调用在调用 API 前清零，断言 API 无非法对象回调。碰撞动态键与 dict 插入顺序不影响结果；不把探针对象 repr 或私有哨兵打印到失败日志。
3. 全部合法快照布局组合、零版本与大原生整数、list/tuple 顺序保持，所有允许源态逐边 guard missing/False，未知布尔 facts 包括空键均不参与授权。补充多重优先级、前缺口后冲突、前冲突后坏摘要、后项形状优先前项语义，以及边界 99/100/101。
4. 输出类型恰为 frozen、slots dataclass，字段准确；changes 精确 tuple，成员精确 StepChange 且只含原生不可变标量，不含 __dict__ 或输入引用；对结果/成员赋值失败。所有路径输入无副作用，调用后改变输入容器/步骤/facts 不影响已返回值；拒绝始终空 tuple、无私有值或失败位置回显。
5. 包公开 API 身份一致。Red 前记录三个旧执行模块、旧 unit/spec、fixture 和新测试 SHA-256；Green 核对旧文件未改、测试和 oracle 与 Red 身份相同。不用新测试修补旧历史 Red 缺口。表驱动子用例计数与 unittest 方法数分别记录。

## 历史静态自查与执行证据

2026-12-04 生成时已执行 JSON 解析、唯一 case_id、完整字段和六字段 expected、49 项矩阵、上下文 planned/not_run 检查，并用不导入任何执行模块的独立静态 oracle 复算 250/250 一致（38 接受、212 拒绝）。该脚本按 ADR 从完整快照布局、全阶段校验和 scratch 规则独立核算，未调用目标或旧投影；这只是当时的 fixture 自查，不是独立审查、Ready、行为 Red、Green 或业务验收。生成时 fixture 尚待审查；随后独立 Ready 与 Red 身份见下方补记。

门禁顺序为审查角色独立复核全部 oracle、顺序/停止/清扫与错误优先级，再由主代理确认本子范围 Ready，之后才新增 unit/spec。目标模块不存在时，各行为方法须通过明确的缺失 API 断言失败，0 errors，不将环境/语法/依赖/意外导入错误算 Red。静态 spec 不充当行为 Red。主代理核验原始失败日志与冻结身份后，开发方可实现。

2026-12-04 执行补记：独立审查复算 250/250 后主代理授权 Ready 与行为测试。实际新增 275 个 unit 方法（250 固定案例、25 补充方法）及 4 个静态 spec 方法；实际 Red 于 08:01:59.954262–08:02:00.345942 UTC 运行，275 failures、0 errors、退出 1，全部在缺失目标 API 的明确断言处失败。补充方法内尚未进入的表驱动子用例不另计失败数。fixture 保持审查身份，历史生成状态字段未改写；新测试与 fixture 在 Red 冻结，旧三个模块和 15 个旧 unit/spec 文件共 18 项身份不变。环境、命令、原始日志、哈希及静态检查状态详见 [执行记录](../test-reports/s3-step-batch-2026-12-04.md)。本计划的状态补记不属于冻结测试/oracle 身份。

Green 后测试角色独立执行目标行为、全量 unit、全量 spec、`tools/check_m0.py`、`poetry check --lock`、`git diff --check`，记录实际命令、UTC 时间、环境、退出码、方法数、表驱动覆盖、文件哈希及未通过项；不安装依赖。生产验收、拟议目标、计划测试与实际结果分别报告。Docker 实测受 ADR-0013 已记录外部源超时阻塞，不称容器 Green；报告不得用 Markdown 链接指向未纳入镜像的新原始日志。

2026-12-04 独立 Green 补记：UTC 08:39:31.358506–08:39:33.833920，以既有 Python 3.12.15/Poetry 2.5.1 执行上述全部检查，目标 275/275、全量单元 744/744、规格 144/144，无失败、错误或跳过；M0 为 29 OK/1 条预期 warning/0 失败（39 个未来测试路径），锁及差异检查通过。冻结 unit/spec/fixture 三项与 Red 身份完全一致，旧三个执行模块及 15 个旧测试共 18 项身份不变，两个获准源文件在整次检查前后也一致。另以独立 ADR 文法枚举长度 1..5 的全部状态排列及 stop/quarantine/cancel 组合，156,856 次空批布局探针全部一致（650 接受、156,206 拒绝），不计入 unittest 方法数。审查角色另行完成目标复验、三事件/guard 独立 oracle 与动态输入探针，结论无阻断；审查临时探针没有持久原始日志，详见执行记录。当前仅完成本地纯函数验证，服务与生产门禁继续独立。

## 保留的外层验收

7 个 context_only_cases 是真实 MySQL 初始版本 CAS/原子提交、可信 facts 来源及 attempt/fencing 绑定、拒绝批中的 unknown 独立 incident 安全屏障、取消命令/complete 竞争、job/attempt/账号锁未知传播、响应丢失/重放与崩溃恢复、Docker/Linux 实测。它们全部 planned/not_run，纯计划器的本地通过不使其 Ready。真实认证租约、HTTP/摘要映射、失败重试、恢复调和、受控浏览器/商家平台、业务 UAT 与生产验收继续未完成；业务 UAT 仍需授权业务方。
