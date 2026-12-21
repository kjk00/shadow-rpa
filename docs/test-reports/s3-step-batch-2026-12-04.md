# S3.3c 全批步骤纯投影执行记录

日期：2026-12-04。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；REQ-EXEC-003/004/005 仅本地序号、取消和未知计划子范围。依据 [ADR-0014](../adr/0014-step-batch-projection.md)、[测试计划](../test-plans/s3-step-batch-v1.md) 与 [固定向量](../test-fixtures/s3-step-batch-v1.json)。

## 已执行范围和门禁

250 个固定案例由测试独立给出预期，静态复算及独立审查均 250/250 一致（38 接受、212 拒绝），49 项状态矩阵完整；主代理确认本纯子范围 Ready 后才授权新增测试。fixture 历史生成状态不改写，Ready 不构成业务批准。

新增 275 个目标行为方法：250 固定案例、25 运行补充方法，另有 4 个静态规格方法。每个行为方法先检查目标 API 是否存在，之后才进入摘要 adapter、表驱动探针或具体业务断言。运行补充覆盖精确容器/值/摘要类型、缺成员 EventSummary、动态对象无回调、生成器不消费、字段/语法/长度边界、合法完整布局、逐源态 facts、全阶段优先级、深不可变输出与输入分离。Red 时这些方法内尚未进入的子用例不另计失败数或覆盖通过数。

## 环境、身份与真实 Red

现有 `/Users/jj/.local/bin/poetry` 工具链；完整版本、解释器、平台、Git HEAD、命令与旧文件 SHA-256 保存在原始元数据 `docs/test-reports/evidence/s3-step-batch-red-metadata-2026-12-04.txt`。PATH 中直接使用 `poetry` 不存在，执行证据使用已核实绝对路径，不安装任何依赖。

实际命令：`/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit -p test_step_batch_projection.py -v`。UTC 开始 2026-12-04 08:01:59.954262，结束 08:02:00.345942（上海 16:01:59.954262–16:02:00.345942）。运行 275 方法，275 failures、0 errors、退出 1；275 段均为 `REQ-EXEC-001 missing ADR-0014 step-batch projection API` 的断言失败。没有把环境、依赖、语法或意外导入错误算作 Red。目标模块在前后均不存在。

原始输出：`docs/test-reports/evidence/s3-step-batch-red-2026-12-04.txt`；SHA-256 `1c6c806283e84fc07f2e9a742f23d46dacf9eeb0eb4a0adf297eb17ba104f9d1`。Red 元数据 SHA-256 `06a3ce8dcb6bc5573be678cec89d87285f269f8bbe1bb1f8cfa61fda882510de`。原始日志此时未纳入镜像，故以仓库路径记录，不用 Markdown 链接暗示镜像内可访问。

冻结身份如下；后续实现不能为迁就实现改变 oracle，Green 须核验同一身份：

| 文件 | Red SHA-256 |
| --- | --- |
| tests/unit/test_step_batch_projection.py | 71a44d02374bce680fbd6b067f51dec33f504764920e8d26a375dc2634f3e311 |
| tests/spec/test_step_batch_spec.py | 919cc69539c2ded6606d1a380b403ebb1313a320f8fd5d418c010a84c5c6f690 |
| docs/test-fixtures/s3-step-batch-v1.json | 77ab03c38b0d2012b8d7d48ba437216d29820890672b315a19f72bb437d2ddbc |

旧 state_machine.py、event_sequence.py、step_event.py 和 15 个旧 unit/spec 文件合计 18 项哈希在 Red 前后完全一致。execution 包导出允许由开发在核验 Red 后变更，故不把该包文件计入三个旧模块不变承诺。计划与报告状态补记不属于冻结测试身份。

## 历史静态失败及修复

新增静态 spec 首次执行 3/4 通过，发现 ADR-0004 缺少本切片交叉链接；测试在本轮实现前独立复验全量规格仍为 143/144，该失败不充当业务 Red。主代理随后在其 docs 范围补齐本切片门禁矩阵行。主代理直接核验冻结身份及原始 Red，并独立重跑确认目标缺失导致 275 failures 后，授权开发仅写 `step_batch.py` 及 execution 包导出。

## 独立 Green 与回归

测试角色于 UTC 2026-12-04 08:39:31.358506–08:39:33.833920（上海 16:39:31.358506–16:39:33.833920）独立执行检查；开发自测不计作此独立证据。现有 Poetry 2.5.1 与仓库 Python 3.12.15，macOS 15.7.7 arm64；Git HEAD 为 `4344ecfc2311d8dae8288cbef3d1435dfdab8938`，工作树已有未提交改动，本轮没有提交、安装依赖或创建服务。

以下命令均退出 0；`poetry` 均使用 `/Users/jj/.local/bin/poetry` 绝对路径：

| 检查 | 实际命令 | 结果 |
| --- | --- | --- |
| 目标行为 | `poetry run python -m unittest discover -s tests/unit -p test_step_batch_projection.py -v` | 275/275，通过；250 固定案例和 25 补充方法，内部表驱动子用例不另计方法数 |
| 全量单元 | `poetry run python -m unittest discover -s tests/unit -v` | 744/744，通过；含原 469 项回归 |
| 全量规格 | `poetry run python -m unittest discover -s tests/spec -v` | 144/144，通过；含新增 4 项 |
| M0 静态 | `poetry run python tools/check_m0.py` | 29 OK、1 条预期 warning、0 失败；39 个未来测试路径尚不存在，OK 包含虚拟环境 JSON 解析 |
| 锁文件 | `poetry check --lock` | All set |
| 差异 | `git diff --check` | 通过 |
| 独立布局探针 | `poetry run python docs/test-reports/evidence/s3-step-batch-layout-probe-2026-12-04.py` | 156,856 次组合与 ADR 文法完全一致，650 接受、156,206 拒绝；不是 unittest 方法数量 |

测试运行没有失败、错误或跳过。布局探针从 ADR 独立定义 `succeeded* + active? + pending*` 及两种停止清扫布局，不读取实现私有 helper 求预期，穷举长度 1..5 的七态排列与 stop/quarantine/cancel 全组合，仅验证空批快照文法和屏障输出，不冒充多事件或真实事务验收。既有目标方法已实际进入此前 Red 中未进入的运行补充断言，覆盖不可变、动态回调、精确类型、guard、优先级及输入分离。

冻结 unit/spec/fixture 三项与上表 Red 身份完全一致，旧三个执行模块与 15 个旧 unit/spec 文件共 18 项仍与 Red 一致。全部上述文件及两个获准源文件在 Green 检查前后身份相同。Green 时实现身份：

| 文件 | Green SHA-256 |
| --- | --- |
| src/shadow_rpa/execution/step_batch.py | f945b69fe64e9b405cd6c9f9758363a87d1c0075610f4f489ee34c4a87a758a5 |
| src/shadow_rpa/execution/__init__.py | 27ed8f8d11d27f482746aa64ac632943e05b3e544d19edcea9bc337cb820dd11 |

原始 Green 输出：`docs/test-reports/evidence/s3-step-batch-green-2026-12-04.txt`，SHA-256 `34be7eacb7f0fa6a46c70ae7ea154a2b820591e2ef8d87418b5ca160741796ea`。逐命令 UTC、退出码、环境和全部哈希：`docs/test-reports/evidence/s3-step-batch-green-metadata-2026-12-04.txt`，SHA-256 `b8cae7505b1e56d60a1aca1aff1f5ae905a71f699f6520c3da8abb84d52e835f`。独立布局探针源码：`docs/test-reports/evidence/s3-step-batch-layout-probe-2026-12-04.py`，SHA-256 `c038dfc06d955ae950f0fe387f26ec53547fa30c94e68ac3153bd39ce562c964`。这些新增证据未纳入 Docker 镜像，以仓库路径记录，不使用暗示镜像内存在的 Markdown 链接。

上述为检查时点的本地纯计划器 Green，测试通过不能替代业务批准或生产验收。主文档后续状态整合不改写本节实际检查时点。

## 独立 Review

审查角色只读独立核验合同、实现、冻结身份及 250 个固定预期，目标行为另外复验 275/275 通过，结论无剩余阻断。其独立三事件批次 oracle 370,440 组合、guard facts 3,072 组合的完整六字段结果全部一致；另有恶意 metaclass 与值级动态对象等 90 个多层输入探针，0 callbacks、0 errors。这些探针不计入 unittest 方法数量，也不计为服务、事务或生产验收。

审查临时探针只通过命令标准输出执行，没有持久化探针源码或原始日志；以上为审查角色向主代理及测试角色提供的独立结果记录，不冒充 Green 日志中包含这些命令。测试角色持久化的布局探针及 156,856 次结果与审查探针分别报告。

## 主文档整合后的最终静态复验

主代理同步 ADR-0014/ADR-0004、README、需求、领域、Agent 协议、验收、路线及 M0 审查 §7.12 后，测试角色于 UTC 2026-12-04 08:43:43.847759–08:43:45.152074（上海 16:43:43.847759–16:43:45.152074）独立复验全量规格、M0 工具与差异，命令与前表对应项完全相同。规格 144/144、M0 29 OK/1 预期 warning/0 失败（39 个未来路径）、`git diff --check` 均退出 0。相对链接检查通过；当前统计、纯层范围及外层 planned/not_run 与本记录一致，历史 not Ready/未实现记录保留在各自日期。

冻结测试/fixture、旧 18 项文件、两个实现文件及布局探针均与独立 Green 身份一致，全部受检文件在最终检查前后不变；既有 Green 日志与元数据也保持不变，因此未重复运行未变化的单元测试。原始最终输出：`docs/test-reports/evidence/s3-step-batch-final-static-2026-12-04.txt`，SHA-256 `abc27ca296947fa7a0807a8168a400e04927a2e8af85450c2401d1b809251ee6`；逐命令时间、退出码和文件身份：`docs/test-reports/evidence/s3-step-batch-final-static-metadata-2026-12-04.txt`，SHA-256 `184778db72a765cc03c6ecf9463e32630317bced0b5f2575d30818e783529e8f`。本段是检查后追加的结果补记，不属于冻结 oracle，也不改写先前原始证据。

## 未验收范围

7 项 fixture context_only_cases 全部 planned/not_run；完整 42 条 AC/trace 保持 planned/not_run。纯层不证明鉴权、租约/fencing、tenant/attempt 绑定、facts/摘要真实性、真实 MySQL CAS/原子提交、拒绝批 unknown 的独立 incident 屏障、job/attempt/账号锁联动、取消/complete 竞争或崩溃恢复。Docker 实测仍受 ADR-0013 已记录外部源超时阻塞，不称容器 Green。真实平台、受控浏览器闭环、业务 UAT 与生产验收未执行，业务 UAT 仍需授权业务方。
