# S3.2 事件批次序号与重放纯裁决执行记录

日期：2026-12-04。当前状态：规格 Ready 独立审查、行为 Red/独立 Green 已完成；最终代码审查结论另行记录。需求链：REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；仅覆盖 [ADR-0009](../adr/0009-event-sequence-planning.md)、[测试计划](../test-plans/s3-event-sequence-v1.md) 和 [固定向量](../test-fixtures/s3-event-sequence-v1.json) 的无 I/O 摘要比较子范围，完整 AC/trace 继续 planned/not_run，草案尚未获业务批准。

## 拟议目标与验收输入

目标 API 是 `shadow_rpa.execution.event_sequence.assess_event_batch(confirmed_events, incoming_events)`。调用方提供同一可信 attempt 的完整连续历史及 1..100 条摘要；函数只裁决重放、冲突、连续序号及不可变新增计划，不生成摘要或验证身份/租约。输出为 `EventBatchDecision`，新增项为 `EventSummary`，均 frozen/slots。

32 项已审向量包含 10 项接受、22 项拒绝，目录有 14 项合成摘要。测试从固定目录深复制每项输入，按案例 edits 删除字段，直接使用已审 expected 值，不读取实现的私有常量作为 oracle。覆盖首次事件、新后缀、全/中段/末项重放、重放加新增、同摘要不同 ID、UUID 无额外 version/variant 限制；拒绝包括历史错误、批次错误、各种 ID/序号/摘要冲突、缺口、倒序、后部错误整批拒绝及混合错误优先级。

其余 20 个测试方法显式构造原生 list/tuple、100/101 条边界、历史超过 100 条、非原生容器/字典/字段键值、生成器及迭代器不消费、缺字段/额外字段、UUID/摘要尾换行与大小写/长度/ASCII 边界、正原生整数、巨大正整数缺口、后部冲突优先于前部缺口、结果及摘要 frozen/slots、输入快照、循环无效值安全拒绝，以及新旧包 API 导出。表驱动子用例不单独计为测试方法。

静态 5 项测试仅检查需求追踪、目录及引用/edits、结果基本不变量、关键混合优先级向量、协议/领域/OpenAPI 关联；不导入业务模块，不充当行为 Red。

## 分工、环境与被测身份

主代理先写 ADR、计划、向量及协议/OpenAPI 描述，审查与测试角色独立核对 Ready；测试只写两个新测试文件及本报告，开发随后仅写新源码模块和 execution 包导出，审查只读。未安装依赖、创建服务、提交 Git 或触及旧归档。

- 环境：Python 3.12.15、Poetry 2.5.1，复用现有仓库 Poetry 环境。
- Git 基点：`4344ecfc2311d8dae8288cbef3d1435dfdab8938`；工作树含既有未提交成果，此基点不是新增文件已提交版本。
- Red 时 `tests/unit/test_event_sequence.py` SHA-256：`24a434607f143bd23d7bf2ef3ba248d3e0e8a78cecc8ec2a5f53be0573a72ef7`。
- `tests/spec/test_event_sequence_spec.py` SHA-256：`d307b52d32feaa749c3de7ec9523c659d455c430b67c61ad08ae8f99344320ef`。
- Ready 的 ADR-0009 SHA-256：`d23c1e0d924f544f95a0b848d12b4126022841154c5784a335a5e096c66f1748`；固定向量 SHA-256：`ee03bdcd2a4a3a53b7429af7d6521f4762be0c61c618cbf5cdc001e12aa81b8d`。
- ADR 在 Ready 后追加了实际执行补记，因此该历史 SHA 不表示 ADR 当前内容；测试文件与固定向量的身份不受该补记影响。
- 独立 Green 的 `src/shadow_rpa/execution/event_sequence.py` SHA-256：`581d5e1ca081c9c27d65602877193ee4004e35be54839d7cbf78d372ce0a4091`；`src/shadow_rpa/execution/__init__.py` SHA-256：`4896a0a4465f86686ef98a9bcc8b49629658f8e6787cf713462cbb0ef075b25e`。

## 已执行的 Ready、Red 与保留性检查

先执行：

    /Users/jj/.local/bin/poetry run python -m unittest discover -s tests/spec -p test_event_sequence_spec.py -v

结果：5/5 通过。随后在目标 `src/shadow_rpa/execution/event_sequence.py` 尚不存在时，通过同一 Poetry Python 环境实际执行：

    /Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit -p test_event_sequence.py -v

Red 使用 Poetry 启动的 Python 包装脚本调用同一解释器的上述 unittest 参数，捕获并完整保存 stdout/stderr。开始于 `2026-12-04T02:32:40.679638Z`，结束于 `2026-12-04T02:32:40.728680Z`；运行前后目标源码均不存在。实际结果为 52 个方法、52 个断言失败、0 errors，子进程退出 1。所有失败均为明确断言 `REQ-EXEC-001 missing ADR-0009 event summary assessment API`，不是裸导入异常、缺依赖或环境错误。摘要原文：

    Ran 52 tests in 0.007s
    FAILED (failures=52)

原始完整本地日志最初保存在 `/private/tmp/shadow-rpa-s3-event-sequence-red-2026-12-04.log`，现已逐字节归档为仓库内 [Red 原始证据](evidence/s3-event-sequence-red-2026-12-04.txt)，大小 55,034 字节；两个副本的 SHA-256 均为 `346a9870126addff5d71bb81c045655ee4d76b3335e2a3a5885797f35bb35b8f`。仓库证据仍未 Git 提交。本报告同时保留命令、时间、身份和确切失败分类。测试把 Red 实测报告给主代理，开发须在该证据后才获准实现。

`2026-12-04T02:35:19Z` 的保留性检查时目标源码仍不存在：标准 unittest 发现原单元套件后仅排除新增 `test_event_sequence` 模块，原 249/249 通过；完整规格套件 33/33（原 28 + 新 5）通过。该过滤只用于证明 Red 未破坏旧回归，不能作为新增行为已通过。

## Green、最终检查与未执行范围

开发在主代理收到实际 Red 并授权后写入新模块和包级导出，测试角色随后独立执行以下命令，结果汇总完成于 `2026-12-04T02:37:00Z`：

| 实际命令 | 结果 |
| --- | --- |
| `/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit -p test_event_sequence.py -v` | 52/52，通过，无跳过 |
| `/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit` | 301/301，通过（原 249 + 新 52），无跳过 |
| `/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/spec` | 33/33，通过（原 28 + 新 5），无跳过 |
| `/Users/jj/.local/bin/poetry run python tools/check_m0.py` | 26 OK、1 warning、0 failure |
| `/Users/jj/.local/bin/poetry check --lock` | `All set!`，退出 0 |
| `git diff --check` | 通过，退出 0 |

最终两个新增测试文件和固定向量的 SHA 与 Red/Ready 时一致；没有为适配实现改 oracle。只读核对实现的完整阶段优先级、三元身份、输出快照及包导出后，测试角色未发现需再修复的已定义合同违规。本轮实际经历 52 项目标缺失断言失败到同一套目标 52 项通过，构成此纯子范围的 Red/Green；不把方法数或固定子用例数量扩大解释为完整事件服务验收。独立代码 Review 由审查角色另行给出，此记录不代替其结论。

审查角色随后反馈代码与本报告复审无阻断，独立复跑目标 52/52、全单元 301/301、规格 33/33，并核对源码/包/测试身份与 Red 日志 SHA 一致。此句记录审查角色交接结果，不将其检查冒称为测试角色执行。

静态检查唯一 warning 为 39 个未来计划测试路径尚不存在；42 条完整 AC 追踪保持 `planned/not_run`。26 个 OK 包含现有 `.venv` 的 JSON 文件解析项，不表示 26 项独立业务能力。最终测试失败 0、环境阻塞 0；未运行的场景没有计入通过数。本轮未构建或发布 wheel/部署产物，没有需清理的数据库、服务或业务写入。

本切片不验收原始 ExecutionEvent 到摘要映射、完整事件的规范化/哈希生成或真实性、HTTP 请求/响应及 Idempotency-Key 原响应缓存、跨 attempt 全局 event_id 唯一、租约/fencing/鉴权、数据库并发/事务、状态联动、检查点与崩溃恢复。也未执行浏览器、商家、性能、安装、业务 UAT 或生产验收。S3.2 的实际 Red 不补造或关闭 S3.1 未核验的历史 Red；纯比较通过也不构成完整 AC、M1 整体放行、业务批准或生产就绪。
