# S3.3a 事件信封与完成证据合同修复执行记录

日期：2026-12-04。当前状态：规格 Ready 独立审查、旧 Schema 合同 Red、修复后独立 Green、回归检查及独立代码 Review 已完成；本轮 Schema 修复无阻断发现。依据 [ADR-0010](../adr/0010-execution-evidence-contract.md)、[测试计划](../test-plans/s3-execution-evidence-v1.md) 与 [合成向量](../test-fixtures/s3-execution-evidence-v1.json)。主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，完整 AC/trace 保留 planned/not_run，草案尚未获业务批准。

## 目标、输入与证据边界

本轮只修复未发布 OpenAPI 中 ExecutionEvent 与 CompleteRequest 的 JSON Schema：新增 step.uncertain、step/attempt 事件的 step_id 边界、失败事件的共享 FailureDetail、未知结果的非空白原因、完成 receipt 空集及全 outcome 唯一性。data 的其余开放成员、FailureDetail 自身规则与 step_id 原模式保持既有合同。

固定向量共 74 个完整实例，27 项结构合法、47 项结构非法；另外九项上下文案例全部仍为 planned/not_run，不计作业务通过。新增 `tests/spec/test_execution_evidence_contract.py` 为 91 个 unittest 方法：74 个固定实例方法、17 个附加边界/环境/元数据/守恒方法。表驱动子用例单列失败计数，不把其数量冒充方法数量。

附加覆盖包括三处原因路径的 26 个明确空白码点分别纯空白拒绝及混中文接受、组合空白、原因非字符串；四种完成 outcome 的 receipt 缺失/类型、1000/1001 上限、非相邻重复；非 uncertain 完成仍允许空串/空白原因并保留类型/最大长度；data 对象类型、共享 FailureDetail 类型/长度、事件核心必填字段及实例不变性。没有新增要求本轮修复 step_id 末尾换行的断言。

测试使用真实 Draft 2020-12 validator、FormatChecker、同一 components 文档中的本地引用，以及明确拒绝 retrieval 的 Registry；不执行 DSL/适配器/示例代码，不依赖网络或新增服务。Schema Red/Green 仅为合同修复证据，不是事件服务、状态机、事务或恢复的业务 TDD。

## Ready、分工与身份

主代理先写 ADR 及相关规范，测试角色先独占写 fixture/plan，独立审查确认 74 项 oracle、九项上下文及固定空白集合一致后，主代理才授权写测试并实际观察旧 Schema。开发须在主代理读回有效 Red 后才获授权修改 OpenAPI。测试不修改 OpenAPI、src、依赖或其他角色文件。

- 工具环境：仓库现有 Python 3.12.15、Poetry 2.5.1、jsonschema 4.26.0、referencing 0.37.0；未安装依赖或创建基础设施。
- Git 基点：`4344ecfc2311d8dae8288cbef3d1435dfdab8938`，工作树已有未提交成果，不能将该基点当作所有被测文件的已提交身份。
- Ready/Red 的 fixture SHA-256：`298dd2de0f38b6d0d71d28a6f83c0f578e38744b4c417d60ac25c2f1b90ad455`。
- Ready/Red 的计划 SHA-256：`8fca3d0817be1a2fe92b63578b3aa1c8fb0da60c2d0a9725f49683cb629b9d12`。
- Red 时 ADR-0010 SHA-256：`d9079829ecd5e58a6c6db207c9e5c06f8bf6b42d109cb49f3f415057299065e8`；此为当时历史身份，后续执行补记可使当前文档 SHA 改变，不改写此历史值。
- Red 的测试文件 SHA-256：`2eb2b380eaad832a14e7d1a6241121de22e5b4cad7d4559fd06f6b3cdd1a2b65`。

## 实际合同 Red

Poetry 启动 Python 包装脚本，先核验旧 Schema SHA，再用同一解释器调用实际 unittest 目标，并完整捕获其 stdout/stderr。等价命令为：

    /Users/jj/.local/bin/poetry run python -m unittest discover -s tests/spec -p test_execution_evidence_contract.py -v

开始时间 `2026-12-04T03:29:12.113675Z`，结束时间 `2026-12-04T03:29:12.330431Z`。旧 `docs/contracts/openapi.json` 运行前后 SHA-256 均为 `d5b8da82687d9d77f7e4fca368064ce7418a5c70c291bb0dbd7736cef76e8cd7`，未在测试期间变化。

实际 91 个方法、140 个断言失败、0 errors，子进程退出 1。其中 110 个为错误接受非法实例，30 个为错误拒绝合法实例。ExecutionEvent/CompleteRequest/FailureDetail 及其 wrapper 的元模式检查、本地 FailureDetail/Uuid/FencingToken 引用验证、禁远程检索及 fixture/追踪元数据检查均通过；失败均为旧 Schema 目标有效性不匹配，不是导入/解析/引用或环境故障。此元模式检查不等于逐项验证全部 OpenAPI Schema。测试只报告 case ID、Schema 名及失败关键词，不打印输入或 ValidationError.message 中的长原因文本。

原始摘要：

    Ran 91 tests in 0.131s
    FAILED (failures=140)

[Red 原始证据](evidence/s3-execution-evidence-red-2026-12-04.txt) 为 189,163 字节，SHA-256：`12d29b7137a20831b4faefd673487a9fde81977bdb378d55d93847e54eacfbec`。日志保存原始完整输出，写后读回核对；没有重写失败输出或为隐藏错误改变 oracle。该证据仍未 Git 提交。主代理已独立读回断言计数和文件身份，之后才授权开发修改 Schema。

## Green 与最终核验

主代理核验 Red 后授权开发仅修复 OpenAPI，测试角色随后在相同 Poetry 环境独立执行。全轮开始于 `2026-12-04T03:33:51.034595Z`，结束于 `2026-12-04T03:33:52.408150Z`；目标合同 Green 自 `03:33:51.036366Z` 至 `03:33:51.245040Z`。实际命令及结果如下，均为退出 0：

| 检查 | 实际结果 |
| --- | --- |
| `poetry run python -m unittest discover -s tests/spec -p test_execution_evidence_contract.py -v` | 91 个方法通过，0 failures / 0 errors |
| `poetry run python -m unittest discover -s tests/unit -v` | 301 个方法通过 |
| `poetry run python -m unittest discover -s tests/spec -v` | 124 个方法通过，含原 33 项与本轮 91 项 |
| `poetry run python tools/check_m0.py` | 27 OK / 1 warning / 0 failures；39 个 planned 测试路径尚不存在 |
| `poetry check --lock` | `All set!` |
| `git diff --check` | 通过，无输出 |
| 额外 `Draft202012Validator.check_schema(UncertainReason)` 探针 | 新增共享组件元模式检查通过 |

上述 Python 命令由 Poetry 启动的包装脚本使用同一 `sys.executable` 执行，原始 argv 均保存在日志中。额外探针独立执行，不改写已观察 Red 的 91 项测试。静态检查的 27 个 OK 是工具报告项数量（JSON 解析包含环境中的文件），不代表 27 项产品能力；188 个 Markdown 相对链接检查通过也只证明当时目标路径存在。

[Green 与回归原始证据](evidence/s3-execution-evidence-green-2026-12-04.txt) 为 96,591 字节，SHA-256：`a7f595711e53e7bbce2155ce29d12ca9efae726d325ccc192219172d43c13af3`，写后已读回核对。最终 OpenAPI SHA-256 为 `4fc4c6fe3d230f93a36d62ac5d79bc878421bea1dbe84bcbf8991e4c824cc7aa`，此轮所有命令前后一致。fixture、计划、测试文件的 SHA-256 也均与上文 Red 身份相同，未为适配实现修改 oracle。原始 Red 日志未改动。

独立审查角色另行回报：91 个目标方法及 UncertainReason 元模式检查通过；Python `re` 与原生 ECMAScript `RegExp` 各遍历 1,112,064 个 Unicode 标量值，字符类均精确符合指定 26 空白集合；59 项额外真实 Schema 探针覆盖 astral 字符串的 2048/2049 长度边界、原因首尾位置、step/attempt 的空/null/类型边界及 EventBatchRequest 对新增 type 的引用，均通过。审查还验证只逆转三个被修改的 Schema 对象即可精确恢复旧 OpenAPI 身份，确认 paths 与其余 Schema 守恒。上述为审查角色独立结果，不并入本轮 91 个 unittest 方法数量；ECMAScript 检查只验证原生正则字符类，不是完整 JavaScript JSON Schema 验证。本轮修复无阻断发现。

审查角色已读回本报告的 Green 日志身份、计数与证据边界并确认一致；其额外探针证据保留在本次会话工具记录及消息回报中，未另存本地原始日志。主代理后续文档整合与链接/差异收尾检查另行归属，不将其冒充本轮测试时间点已完成。

## 未执行与后续门禁

fixture 的九项上下文计划不由 Schema 执行：succeeded 的 receipt 精确全集，其他 outcome 的已确认子集，所有 outcome 的归属/未知 ID 检查，零行 persist 不造 receipt，计数/步骤绑定/最终 verify 链，以及已有确认证据的引用完备性仍须独立语义与真实依赖验收。

原始事件到 job/attempt/step 状态投影、取消竞争及可信观察证据、uncertain 传播与账号隔离、receipt 预算、检查点字段/事务边界、MySQL 并发/崩溃恢复、租约/fencing/鉴权、摘要生成、浏览器、商家平台、性能、安装、业务 UAT 和生产验收均未完成。原因和 data 的结构合法也不证明脱敏、真实性或执行授权。S3.1 的历史 Red 缺口不因本合同修复关闭，完整 AC/trace 不改为 passed。
