# S3.1 纯状态转换核心独立复验记录

日期：2026-12-04。需求链：REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；仅覆盖 [ADR-0008](../adr/0008-execution-state-transition-core.md) 和 [S3.1 测试计划](../test-plans/s3-state-machine-v1.md) 定义的无 I/O 裁决子范围。规范仍为草案，完整 AC 与 `docs/traceability.csv` 继续 `planned/not_run`。

## 目标、输入与分工

目标是独立复验现有任务/步骤纯转换核心，补足已定义输入边界的回归覆盖。测试使用文件内独立固定的 24 条任务允许边、11 条步骤允许边及对应 guard；遍历任务 9×9、步骤 7×7 状态矩阵，覆盖允许边、同态拒绝、非法出边和终态保护。测试不读取实现私有转换表作为预期值。

主代理维护规范和集成；开发角色仅检查/维护 `src/shadow_rpa/execution/`；测试角色仅写 `tests/unit/test_execution_state_machine.py` 和本报告；审查角色只读复核。此轮未修改业务实现，未安装依赖、创建基础设施或触及旧归档。未定义的状态字符串子类处理不作为新增验收断言。

## 环境与证据身份

- 仓库：`/Users/jj/ai-project/lunwenxiugai/shadow-rpa`。
- 工具：Python 3.12.15、Poetry 2.5.1；复用现有仓库 Poetry 环境。
- Git 基点：`4344ecfc2311d8dae8288cbef3d1435dfdab8938`，工作树已有未提交修改，本报告不把该基点当作全部被测文件的提交版本。
- 初次基线结果汇总时间：2026-12-04T02:03:00Z；最终测试文件回归完成时间：2026-12-04T02:05:19Z。这是观察到的命令结束时间，不补造更早开始时间。
- `src/shadow_rpa/execution/state_machine.py` SHA-256：`6873fbeb7d1fe92ebf4a0b7915ad0aa50a9e13d8e980893ff672a8b0e40e7f18`。
- `src/shadow_rpa/execution/__init__.py` SHA-256：`d1ab66163d50ebb3eb7536b3440018a92fbb892cf5635877992cfe64de24b4c8`。
- 最终 `tests/unit/test_execution_state_machine.py` SHA-256：`5636813734d5f7314d816cba49d03f3561881c23f95927cdd3448d5eb3f89c97`。

## 基线、覆盖补强与 TDD 边界

独立测试开始时，S3.1 源码与测试文件均已存在。首次执行 S3.1 16/16、全量单元 246/246、规格 28/28 均通过。没有可独立核验的原始 S3.1 Red 顺序；此轮没有删除/隐藏实现来制造 Red，也没有用环境错误充当行为失败。

现有测试把一个实际接受的结果命名为 `rejected` 并检查不可变属性，未真正覆盖拒绝对象；本轮将其改为缺少必需事实的真实拒绝结果，检查 `accepted/state/version/error_code` 四个字段均不可改写，且输入及私有标记不被回显。

新增三个测试方法：非 Mapping guard 输入明确拒绝且不回显；所有允许边接受零版本并返回版本 1；携带可变属性的 `int` 子类作为当前或期望版本被拒绝，结果不保留该输入。另将 truthy 非布尔 guard 检查扩展到所有允许边的每个必需 guard。原矩阵、缺失/False guard、未知状态/非法版本、步骤顺序、不同重试证据、uncertain 挂起及不可变性覆盖均保留。

补强后的首次运行即为 Green，最终仍全部通过。因此本轮证据是既有行为的独立复验与回归补强，不是新的业务修复 Red/Green，不足以证明 S3.1 历史开发完整遵循 TDD；不据此关闭未经核实的 Red 门禁或宣布完整切片 Done。

## 实际执行与结果

以下命令均在仓库根目录执行。测试数量为 unittest 测试方法数；表驱动子用例不单独累加。

| 命令 | 基线 | 最终结果 |
| --- | --- | --- |
| `/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit -p test_execution_state_machine.py -v` | 16/16，通过 | 19/19，通过；新增 3 个方法 |
| `/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit` | 246/246，通过 | 249/249，通过，无跳过 |
| `/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/spec` | 28/28，通过 | 28/28，通过，无跳过 |
| `/Users/jj/.local/bin/poetry run python tools/check_m0.py` | 25 OK、1 warning、0 failure | 25 OK、1 warning、0 failure |
| `/Users/jj/.local/bin/poetry check --lock` | `All set!`，退出 0 | `All set!`，退出 0 |
| `git diff --check` | 通过，退出 0 | 通过，退出 0 |

静态检查的唯一 warning 是 39 个未来计划测试路径尚不存在；42 条完整验收追踪仍为 `planned/not_run`。静态工具当前还扫描了现有 `.venv` 中的 JSON，25 个 OK 的计数包含这些本地依赖文件；不把该计数解释为 25 项独立业务能力。本报告未声明构建新 wheel、发行包或部署产物。

## 未执行与验收边界

本轮实际测试失败 0，环境阻塞 0；没有将未运行场景计入通过数。数据库状态事务/并发线性化、attempt/job/step 联动、鉴权/租约/fencing、事件顺序/幂等/追踪、检查点与恢复、实际重试预算及外部结果核对均未执行。guard facts 是调用方提供的事实，本层没有验证其身份、时效或真实性。

未执行真实浏览器、商家平台、性能、安装、灾备、业务 UAT 或生产验收。纯状态机的局部 Green 不等于 AC-EXEC-001-01 的并发事件与可追踪结果验收，也不意味着 M0 业务批准、M1 整体放行或生产就绪。独立审查及主代理最终集成结论由其实际检查记录另行给出。
