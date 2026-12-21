# M1 有界订单采集与标准映射测试计划 v1（2026-12-16，r3）

状态：按独立规格审查 [2026-12-16](../reviews/m1-bounded-order-collection-spec-2026-12-16.md)、[复审 r2](../reviews/m1-bounded-order-collection-spec-2026-12-16-r2.md) 修订并经[复审 r3](../reviews/m1-bounded-order-collection-spec-2026-12-16-r3.md) 0 阻断同意冻结的测试计划 r3；实现输入见 [ADR-0049](../adr/0049-m1-bounded-order-collection-contract.md) r3，依赖 [ADR-0045](../adr/0045-m1-browser-boundary-contract.md) r5、[ADR-0048](../adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md)、[ADR-0047](../adr/0047-m1-browser-isolated-environment.md)。本计划只定义本地合成子集的行为测试与证据门禁，不表示业务批准、完整 M1 或生产验收。

## 1. 固定事实与测试输入

- 浏览器页面、会话、行标识、结束标志与网络拒绝仍由真实 Chromium + `shadow_rpa.browser.boundary` 在隔离容器产生；本切片不替换边界测试，也不新增假浏览器。
- `SourceRows` 由测试辅助函数从 [controlled-browser-v1.json](../test-fixtures/controlled-browser-v1.json) 的 `baseline.orders[].source` 按 `page` 分组构造；测试**禁止**调用被测采集实现生成期望。预期值来自同一 fixture 的 `expected`，包括四位小数金额、UTC 时间、原始时间文本、来源时区与完整 provenance。
- `iframe_rows`/`delayed_load` 只有 1 页，测试辅助函数把从 baseline 派生的三行 `page` 调整为 1；预期沿用 baseline 的金额/时间/归属字段，但 `provenance.case_id` 为对应 case、`provenance.page=1`。
- 映射负例（缺字段、超精度金额、重复 ID）**不**作为 `CollectionRequest.case_id`：边界只接受 `baseline`、`empty_page`、`iframe_rows`、`delayed_load`、`session_invalid`、`selector_drift`、`blocked_external_egress`。负例使用真实 `baseline` 边界 run 配变异 `SourceRows`，`request.case_id="baseline"`，`provenance.case_id` 为 `baseline`；字段问题由 `field_issues` 报告，重复 ID 由 `error_code=DUPLICATE_EXTERNAL_ID` 报告。
- 时间/取消使用 `ManualBoundaryClock` 与 `CancelSignal`；真实浏览器启动/导航仍使用 `SystemBoundaryClock`，两者都必须是 ADR-0045 精确类型。预算/优先级时序测试使用 `delayed_load`（固定 `rows_visible_after_ms=250`）与 `threading.Timer(0.05, ...)` 推进时钟/置取消。导航耗时在容器内不受合同上界约束，因此定时器可能在导航返回前触发：该场景不强制 `pages_observed=(1,)`。预算场景（C09）终态仅断言 `failed/COLLECTION_TIME_BUDGET_EXCEEDED`；优先级场景（C10）终态仅断言 `canceled/COLLECTION_CANCELLED`；两者均断言 `orders=()`、`accepted_count=0`，且 `pages_observed` 只允许 `()`（导航后复核命中）或 `(1,)`（探针返回后复核命中）；当观察到 `(1,)` 时额外断言探针成功结果被取消/预算覆盖。C10 定时器回调先置取消再推进时钟，并在注释中记录“定时器须在探针返回前生效”的时序假设；每种场景独立重复 3 轮并记录观察结果，不通过重试掩盖失败。
- `COLLECTION_CLOCK_INVALID` 在冻结的 `SystemBoundaryClock`/`ManualBoundaryClock` 公开精确类型下不可触发，标为 `not_run`，不通过修改私有状态或 duck type 伪造测试。探针字段一致性校验中公开密封边界不可触发的防御分支（如 `true_zero` 形状不一致）同标 `not_run`；异常空页在 v1 下由 `selector_drift`（结构拒绝）与 `session_invalid`（等待人工）覆盖，不由 `empty_page` 成功零条替代。

## 2. 覆盖映射

| 编号 | 固定场景 | 行为断言（Red 目标） |
| --- | --- | --- |
| C01 | `baseline`，两页三单 | `succeeded`；`error_code=None`、`reason_code=None`、`orders` 经 `to_dict()` 与 fixture `expected` 逐字段相等（含 `provenance.fixture_id/case_id/page`），`total_amount` 为 `Decimal`，`pages_observed=(1,2)`、`accepted_count=3`、`field_issues=()`；调用方 `close()` 后浏览器资源释放 |
| C02 | `baseline` + 新 job/attempt/batch/observed_at 作用域，源行注入同名不可信字段 | 规范订单键、时间和 `provenance` 中归属字段随可信 `RecordScope` 更新；源行 `tenant_id`/`account_id`/`platform`/`shop_external_id`/`job_id`/`attempt_id`/`batch_id`/`observed_at`/`fixture_id`/`case_id` 不能覆盖 |
| C03 | `empty_page` | `succeeded`、0 订单、`pages_observed=(1,)`、`accepted_count=0`、`error_code=None`；只有 `status="true_zero"` 且 `is_true_zero=True`、`end_of_pages=True` 才允许成功零条 |
| C04 | `iframe_rows`、`delayed_load`（各 1 页） | `succeeded`、3 订单；订单字段与 baseline 相同但 `provenance.case_id` 为对应 case、`provenance.page=1`、`pages_observed=(1,)`；采集层不自行轮询 DOM |
| C05 | `session_invalid` | `waiting_human`、`reason_code="login"`、`error_code=None`、`orders=()`、`accepted_count=0`、`pages_observed=(1,)`；不得报成功或空列表 |
| C06 | `selector_drift`、`blocked_external_egress` | `selector_drift`：`failed/ADAPTER_STRUCTURE_ERROR`、`pages_observed=(1,)`；`blocked_external_egress`：`failed/NETWORK_TARGET_BLOCKED`、`pages_observed=()`（导航阶段失败未调用探针）；均无订单 |
| C07 | `baseline` run + 变异 `SourceRows`：缺 `total_amount`、`total_amount="12.34567"`、page 1 源行重复 `SYN-O-001` | 缺字段：`failed/ROW_VALIDATION_FAILED`、`field_issues=((total_amount, REQUIRED_FIELD_MISSING),)`；超精度：`failed/ROW_VALIDATION_FAILED`、`field_issues=((total_amount, MONEY_SCALE_EXCEEDED),)`；重复：`failed/DUPLICATE_EXTERNAL_ID`、`field_issues=()`；均 `orders=()`、`accepted_count=0`、`pages_observed=(1,)`；原始金额不出现在结果 `repr`/`to_dict` |
| C08 | `baseline` run + 源行/浏览器行不一致：page 1 缺行、多行、乱序；page 1 行 `page=2`；跨页重复（page 2 源行 `external_id=SYN-O-001` 且 `page=2`） | 分别 `failed/SOURCE_ROW_MISMATCH`（3 种）、`failed/SOURCE_PAGE_MISMATCH`、`failed/DUPLICATE_EXTERNAL_ID`（跨页重复在行对应前判定）；均不静默丢弃、不返回部分订单；失败结果 `repr`/`to_dict` 不含浏览器行 ID 或源值 |
| C09 | 预算：`baseline` + `max_pages=1`；`baseline` + `max_records=2`；`delayed_load` + `ManualBoundaryClock` + 50ms 定时推进超过 `max_total_ms=100`；调用前置取消 | 分别 `failed/PAGE_LIMIT_EXCEEDED`（`pages_observed=(1,)`）、`failed/RECORD_LIMIT_EXCEEDED`（`pages_observed=(1,2)`）、`failed/COLLECTION_TIME_BUDGET_EXCEEDED`（`pages_observed` 允许 `()` 或 `(1,)`，见 §1 时序说明）、`canceled/COLLECTION_CANCELLED`（`pages_observed=()`、`error_code=COLLECTION_CANCELLED`）；均 `orders=()`、`accepted_count=0`。时钟非法与探针一致性防御分支标 `not_run` |
| C10 | 优先级：`delayed_load` 期间同一 50ms 定时器同时推进时钟超预算并置取消 | 终态为 `canceled/COLLECTION_CANCELLED`（取消优先于预算与探针结果）；`orders=()`、`accepted_count=0`；`pages_observed` 允许 `()`（导航后复核）或 `(1,)`（探针返回后复核），观察到 `(1,)` 时确认探针成功结果被取消覆盖；该场景独立重复 3 轮并记录结果 |
| C11 | 公开 API 与输入校验 | `bounded.__all__` 精确 5 名称、包根不导出；`CollectionBudget`/`CollectionRequest` 非原生/越界异常类型；`SourceRows.from_pages` 拒绝生成器/callable/`Decimal`/自定义映射、深快照不受外部修改、`rows_for_page` 非原生/负数/缺失返回 `()`、`repr` 不显示值；`start_page` 非原生/0/101 返回 `INVALID_COLLECTION_INPUT`；`CollectionResult` 不可构造/子类化、不可 `copy`/`deepcopy`/pickle/JSON 序列化，`to_dict()` 为唯一显式导出且键集合精确，四态字段矩阵正确 |
| C12 | 静态范围与 run 所有权 | 新模块仅依赖标准库、领域层与边界公开模块，不导入数据库/队列/CLI/DSL/子进程，不含 `allow_loopback` 或任意回调；采集返回后 `BoundaryRun` 未被关闭（`page_url(1)` 仍非 `None`、`blocked_attempts` 可读），随后调用方 `close()` 成功 |

## 3. 执行门禁与证据

1. **规格先于实现**：ADR-0049 r3 与本计划经独立复审 0 阻断并冻结；随后先新增 `tests/collection/test_bounded_order_collection.py`。
2. **Red**：目标模块不存在时在隔离容器直接 `python -m unittest discover -s tests/collection -v` 观察到目标模块缺失导致的 Red；不得以依赖缺失、权限错误或环境变量冒充业务 Red。保留输出、时间窗、命令和输入哈希元数据。
3. **Green**：实现后在 ADR-0047 隔离容器内分别以直接 `python` 与 `sh -c` 包装运行 `tests/collection`，并复跑 `tests/browser`、`tests/security`；主机运行 `tests/unit`、`tests/spec`、`tools/check_m0.py`、`poetry check --lock`、`git diff --check`。
4. **受保护输入**：新增 `src/shadow_rpa/collection/` 源码文件后，逐一核对 7 个含受保护输入/精确 `src` 集合断言的规格测试：`test_attempt_receipt_budget_spec.py`、`test_durable_rejection_handoff_spec.py`、`test_rejected_batch_stop_spec.py`、`test_safety_incident_spec.py`、`test_step_service_linkage_spec.py`、`test_terminal_attempt_cleanup_spec.py`、`test_terminal_attempt_confirmation_spec.py`。其中前 6 个在新增源码后会触发精确集合/哈希断言，按既有 successor 模式新增清单并更新必要引用；第 7 个仅保护既有 17 个路径的哈希，若未改动其保护输入则保持通过，不无谓扩表。不得删除断言、跳过失败或改写历史清单/历史证据。
5. **独立复核**：实现 Green 后由独立审查角色复核；0 阻断才接受实现 Green。完整 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run。

## 4. 未运行与不宣称项

- 真实商家授权、真实 DOM 字段抽取、DSL/适配器/发行配置注入、MySQL 事务与 receipt、CLI 退出码、后台对账、业务批准与生产验收均不在本计划覆盖范围。
- `COLLECTION_CLOCK_INVALID` 防御分支在公开精确时钟类型下不可触发，标为 `not_run`；不通过私有状态修改伪造覆盖。
- 本计划不创建基础设施、不安装依赖、不新增 UI、不创建 commit；宿主默认 Chromium sandbox 仍被拒绝，行为测试只在 ADR-0047 隔离容器执行。

2026-12-16 独立复核修复补录：[独立实现复核报告](../reviews/m1-bounded-order-collection-implementation-2026-12-16.md)（SHA-256 `e232e202e4b14a26a22ab891ed941434b664be3e57aba48d91ef6cd992a9c86c`）发现 1 项阻断（B-01：`page_url` 返回后缺少取消/时钟/总预算复核）与 1 项需修订（N-01：实现记录表述与 C09 摘要）。已补充 2 项确定性回归测试（`sys.settrace` 在 `page_url` 返回处推进时钟/置取消并记录 `open_page` 调用，不修改实现或私有状态）并观察修复前 Red（隔离容器直接运行 29 项，`FAILED (failures=2)`、0 errors；[输出](../test-reports/evidence/m1-bounded-order-collection-review-fix-red-2026-12-16.txt) SHA-256 `ce249b0b…`）。修复 `bounded.py` 在 `page_url` 返回后、解释结果与调用 `open_page` 前执行 `check_priority()`；修复后在 ADR-0047 隔离容器内直接 `python` 与 `sh -c` 包装复测 collection 29/29、browser 36/36、security 13/13 全部通过（[容器元数据](../test-reports/evidence/m1-bounded-order-collection-review-fix-green-container-2026-12-16.metadata.json) SHA-256 `57c121ef…`）；主机 `tests/unit` 974/974、`tests/spec` 764/764、`tools/check_m0.py` `ok=328 warnings=1 failures=0`、`poetry check --lock` 与 `git diff --check` 通过（[主机元数据](../test-reports/evidence/m1-bounded-order-collection-review-fix-green-host-2026-12-16.metadata.json) SHA-256 `8ff0c3a0…`）。6 个历史规格守卫按既有 successor 模式新增 v7 受保护输入清单（`e9909e79…`、`b9ab27db…`），v6 及更早清单与历史证据保留。详见[修复与复测记录](../test-reports/m1-bounded-order-collection-review-fixes-2026-12-16.md)。复核非阻断观察保留待后续改进；重新独立复核尚未完成，本切片仍不宣布通过；完整 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。

2026-12-16 第二轮独立复核补录：[独立复核报告 r2](../reviews/m1-bounded-order-collection-implementation-2026-12-16-r2.md)（SHA-256 `c24846a6d62ce85825328f00e95cccb57aee371aee28353eb1b06ddc6259e3f4`）结论为 **0 阻断、0 需修订、7 项非阻断观察**，同意接受“有界订单采集与标准映射本地合成子集实现 Green”。独立复核在 ADR-0047 隔离容器直接以 `python` 为入口复跑 collection 29/29（两次）、browser 36/36、security 13/13 通过无 skip；主机 `tests/unit` 974/974、`tests/spec` 764/764、`tools/check_m0.py` `ok=329 warnings=1 failures=0`、`poetry check --lock` 与 `git diff --check` 通过；证据、metadata、v7 清单链与历史哈希一致。本结论仅针对 ADR-0049 r3 合同及本计划 r3（含修复补录）的本地合成子集；**不等于** M1 完整通过、B11 完整注入路径验收、CLI/MySQL/receipt 闭环、控制面摄取、业务批准或生产验收，完整 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run。
