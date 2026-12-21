# ADR-0049：M1 有界订单采集与标准映射合同

状态：**已冻结 r3**（2026-12-16 经独立规格复审 [r3](../reviews/m1-bounded-order-collection-spec-2026-12-16-r3.md) 0 阻断同意冻结；冻结编辑仅统一版本标记，合同语义与审查对象一致，审查对象哈希 `833550292a8ad53c637a94a95b126064b803f23dcd8bb5ce94af613a7736f10b`）；日期：2026-12-16。关联：REQ-ADP-001 → AC-ADP-001-01（本地合成子集）、REQ-DATA-001 → AC-DATA-001-01（订单子集）、REQ-SEC-001、REQ-EXEC-002；承接 [ADR-0043](0043-m0-baseline-acceptance-and-m1-entry.md) §5 第 2 项与已冻结的 [ADR-0045](0045-m1-browser-boundary-contract.md) r5、[ADR-0048](0048-m1-browser-boundary-v2-fixture-and-fault-seams.md)。本 ADR 不表示业务批准、完整 M1、CLI 闭环、数据库摄取或生产放行。

## 1. 问题与决定

受控浏览器边界已提供真实 Chromium 下的页面生命周期、精确 origin 导航、请求/通道拒绝、页面探针与清理。纯领域层已提供 `normalize_order(source, *, scope)`、字符串 ID、Decimal 金额、UTC/来源时间、可信 scope 与 `InvalidInput`。两者之间缺少一个**有界、可审计、可逐字段对账**的只读采集层：它必须把浏览器观察到的行标识与已映射的平台源字段对应，应用标准映射，限制页数/记录数/总时间，并区分真空页与异常空页。

本切片只冻结该中间层。决定：

- 新增公开模块 `shadow_rpa.collection.bounded`，`__all__` 精确包含 5 个名称：`CollectionBudget`、`CollectionRequest`、`SourceRows`、`CollectionResult`、`collect_bounded_orders`。包根 `shadow_rpa.collection.__init__.py` 不导出任何名称。
- 本层**不**读取配置文件、不解析 DSL、不访问数据库/队列、不启动浏览器、不提供 CLI、不接受任意回调或任意 Python；`BoundaryRun` 由调用方按 ADR-0045/0048 先行启动并在结束时由调用方显式 `close()`，本层从不关闭该 run。
- 平台行详情以不可变 `SourceRows` 数据提供（本切片测试 SourceRows 从 `controlled-orders-v1.json` 的固定 `source` 字段构造）；浏览器 `PageProbe.rows` 的行标识是选择依据。若浏览器行与源行不一致、重复或跨页，不静默丢弃或猜测。
- 结果只含规范订单、页序号、计数、字段问题码与固定错误码；不回显 URL、文件路径、未进入规范订单的原始源值/浏览器行标识或异常文本。规范订单按定义包含合法 `external_id`、`tenant_id`、`account_id` 及 `provenance` 中的 `shop_external_id`/`job_id`/`attempt_id`/`batch_id` 等字段，这是逐字段对账要求的一部分。
- `CollectionResult` 不可 `copy`/`deepcopy`/pickle，`to_dict()` 是唯一显式导出（脱敏映射）；`repr`/`str` 不含原始源值、URL、路径、异常文本或订单内容。

本切片不能证明真实商家平台、真实 DOM 字段抽取、DSL/适配器配置注入、MySQL 事务、receipt 计数或 CLI 退出码；这些分别由后续切片验收。

## 2. 冻结的公开 API

### 2.1 `CollectionBudget`

`frozen=True, slots=True, kw_only=True` 数据类，字段无默认值：`max_pages: int`（1..100）、`max_records: int`（1..10000）、`max_total_ms: int`（1..300000）。构造使用精确原生类型：任一字段非原生 `int`（含 `bool`）抛 `TypeError`，越界抛 `ValueError`，不抛业务错误码。`max_pages` 表示本次调用最多访问的页数（计数），不是绝对页码上限；范围与 `workflow.schema.json` 的 `max_pages`/`max_records` 及 ADR-0045 的 `max_total_ms` 上限对齐。

### 2.2 `CollectionRequest`

`frozen=True, slots=True, kw_only=True` 数据类，字段无默认值：`fixture_id: str`、`case_id: str`、`scope: RecordScope`、`budget: CollectionBudget`。`RecordScope` 直接复用 `shadow_rpa.domain.orders` 已冻结的可信上下文。构造只做精确类型检查：`fixture_id`/`case_id` 非原生 `str`、`scope` 非精确 `RecordScope`、`budget` 非精确 `CollectionBudget` 均抛 `TypeError`；不推导租户信息。

`collect_bounded_orders` 在运行时只接受与边界 `ACCEPTED_CASES` 一致的 `fixture_id`/`case_id` 组合：`fixture_id` 仅 `controlled-orders-v1`；`case_id` 仅 `baseline`、`empty_page`、`iframe_rows`、`delayed_load`、`session_invalid`、`selector_drift`、`blocked_external_egress`。未知组合返回 `failed/INVALID_COLLECTION_INPUT`，不进入浏览器操作。

`missing_required_field`、`duplicate_external_id`、`invalid_money_precision` 等映射负例**不是**边界接受的 `case_id`（ADR-0045 §5.3 与 `_fixture.V1_CASES`），不得传入 `start_boundary_run`，也不得作为 `CollectionRequest.case_id`。本切片中这些负例由 `baseline` 边界 run 配经变异的 `SourceRows` 构造，`request.case_id` 仍为 `baseline`，`provenance.case_id` 反映实际浏览器 run 的 `baseline`；字段问题由 `field_issues` 报告，不伪造 run 的 `case_id`。

### 2.3 `SourceRows`

不可变源行集合，通过类方法 `SourceRows.from_pages(pages)` 构造：

- `pages` 必须精确为原生 `dict`，键必须为原生 `int`（`bool` 拒绝）且 ≥1（非 `int` 抛 `TypeError`，`<1` 抛 `ValueError`）；值必须精确为原生 `list` 或 `tuple`（生成器、集合、自定义序列拒绝并抛 `TypeError`）。
- 每个行项必须精确为原生 `dict`，键必须为原生 `str`（否则 `TypeError`）；值只允许 `None`、`bool`、`int`、`float`、`str` 以及递归的原生 `dict`/`list`/`tuple`（键为原生 `str`）；`Decimal`、`bytes`、callable、自定义对象、`MappingProxyType` 等一律抛 `TypeError`。
- 构造时对全部输入做深快照并冻结（映射为只读映射、序列为 `tuple`）；构造后修改原 `pages` 或嵌套对象不影响 `SourceRows`。`repr` 只显示排好序的页码元组，不显示任何行值。
- 只读方法 `rows_for_page(page_index)`：`page_index` 非原生 `int`、`<1` 或不存在时返回 `()`；存在时返回该页源行的 `tuple`（每项为只读映射）。

源行中的 `tenant_id`、`account_id`、`platform`、`shop_external_id`、`job_id`、`attempt_id`、`batch_id`、`observed_at`、`fixture_id`、`case_id` 均非可信值：标准映射只从 `request.scope` 取值，`provenance.fixture_id`/`case_id` 只从 `request` 取值，源行同名键不得覆盖。源行 `page` 必须为原生 `int` 且精确等于当前浏览器页序号，否则判 `SOURCE_PAGE_MISMATCH`。

### 2.4 `CollectionResult`

不可构造、不可 `copy`/`deepcopy`/pickle、不可子类化的密封结果类型；字段固定为：`status: str`、`error_code: str | None`、`reason_code: str | None`、`run_id: str | None`、`orders: tuple[CanonicalOrder, ...]`（`repr=False`）、`pages_observed: tuple[int, ...]`、`accepted_count: int`、`field_issues: tuple[FieldIssue, ...]`。

**状态矩阵**：

| status | error_code | reason_code | orders | accepted_count | field_issues | pages_observed |
| --- | --- | --- | --- | --- | --- | --- |
| `succeeded` | `None` | `None` | 全部已接受规范订单（可为 0 条，仅真空页） | `len(orders)` | `()` | 已调用探针且返回的全部页序号 |
| `failed` | 固定码（见下） | `None` | `()` | `0` | 仅 `ROW_VALIDATION_FAILED` 时为本页全部 `FieldIssue`，其余 `()` | 已调用探针且返回的页序号（开页/导航失败页不计） |
| `canceled` | `COLLECTION_CANCELLED` | `None` | `()` | `0` | `()` | 同上 |
| `waiting_human` | `None` | `"login"` | `()` | `0` | `()` | 含当前探针页 |

- `run_id`：`run` 参数类型非法时为 `None`；否则精确等于 `run.run_id`。
- `pages_observed`：严格递增的原生 `int` 页序号元组；某页仅在 `run.probe` 被调用并返回结果后计入（无论探针成功、等待人工或拒绝），开页/导航失败页不计；同一页至多一次。
- `to_dict()` 精确键集合：`status`、`error_code`、`reason_code`、`run_id`、`orders`（每项 `CanonicalOrder.to_dict()` 的列表）、`pages_observed`（列表）、`accepted_count`、`field_issues`（`{"field": ..., "code": ...}` 列表）。`repr`/`str` 为 `CollectionResult(status=..., error_code=..., reason_code=..., run_id=..., accepted_count=..., pages_observed=...)`，不含 `orders`、字段问题、URL、路径、原始源值或异常文本。

**固定 `error_code` 与映射**：

- 采集层自有码：`INVALID_COLLECTION_INPUT`、`COLLECTION_CLOCK_INVALID`（防御分支，当前公开精确时钟类型下不可触发，见 §3）、`COLLECTION_CANCELLED`、`COLLECTION_TIME_BUDGET_EXCEEDED`、`PAGE_LIMIT_EXCEEDED`、`RECORD_LIMIT_EXCEEDED`、`SOURCE_PAGE_MISMATCH`、`SOURCE_ROW_MISMATCH`、`DUPLICATE_EXTERNAL_ID`、`ROW_VALIDATION_FAILED`、`BOUNDARY_OPERATION_FAILED`。
- 边界结果错误码按固定映射转换：`BOUNDARY_CANCELLED` → `canceled/COLLECTION_CANCELLED`；`BOUNDARY_CLOCK_INVALID` → `failed/COLLECTION_CLOCK_INVALID`；`BOUNDARY_TIME_BUDGET_EXCEEDED` → `failed/COLLECTION_TIME_BUDGET_EXCEEDED`；`BOUNDARY_PAGE_BUDGET_EXCEEDED` → `failed/PAGE_LIMIT_EXCEEDED`；白名单 `ADAPTER_STRUCTURE_ERROR`、`NETWORK_TARGET_BLOCKED`、`NAVIGATION_FAILED`、`NETWORK_CHANNEL_UNSUPPORTED`、`BOUNDARY_RUN_CLOSED`、`INVALID_BROWSER_BOUNDARY_INPUT`、`BROWSER_CONTEXT_FAILED` 原样透传为 `failed/<同一码>`；其余（含 `None`，以及未列入白名单的 `SHOP_IDENTITY_MISMATCH`、`BOUNDARY_RESOURCE_BUDGET_EXCEEDED` 等）有意归一为 `failed/BOUNDARY_OPERATION_FAILED`。
- `DUPLICATE_EXTERNAL_ID` 是 `error_code`，不是 `field_issues`；`field_issues` 只来自 `normalize_order` 的 `InvalidInput`，其 `FieldIssue.code` 原样保留（如 `REQUIRED_FIELD_MISSING`、`MONEY_SCALE_EXCEEDED`、`INVALID_INPUT`）。`ROW_VALIDATION_FAILED` 仅表示本页至少一行规范化失败。

### 2.5 `collect_bounded_orders`

签名（关键字限定）：

```python
def collect_bounded_orders(
    *,
    run: BoundaryRun,
    request: CollectionRequest,
    source_rows: SourceRows,
    clock: SystemBoundaryClock | ManualBoundaryClock,
    cancel: CancelSignal,
    start_page: int = 1,
) -> CollectionResult: ...
```

- `run`/`request`/`source_rows`/`clock`/`cancel` 必须精确为上述类型，不接受 duck type、dict 或 callable；类型不符返回 `failed/INVALID_COLLECTION_INPUT`（`run` 类型合法时保留 `run.run_id`）。
- `start_page` 必须为原生 `int` 且 1..100；非原生 `int`（含 `bool`）或越界返回 `failed/INVALID_COLLECTION_INPUT`。访问页序号从 `start_page` 连续递增，最多访问 `budget.max_pages` 页；若边界策略的绝对页上限更紧，按 §2.4 映射 `BOUNDARY_PAGE_BUDGET_EXCEEDED` → `PAGE_LIMIT_EXCEEDED`。
- 同一 `run` 不得被并发调用；本层不加锁、不保证线程安全，也从不调用 `run.close()`。

## 3. 执行步骤、预算与优先级

输入校验先于一切：类型/`start_page`/`fixture_id`+`case_id` 允许集合不合法时直接返回 `failed/INVALID_COLLECTION_INPUT`，不采样时钟、不检查取消。之后检查顺序固定为：**取消 > 时钟非法 > 总预算 > 边界/操作结果 > 页内源行与规范化问题**。

1. 在采样时钟前检查 `cancel.is_cancelled()`：已取消返回 `canceled/COLLECTION_CANCELLED`（`pages_observed=()`）。
2. 采样 `clock.monotonic_ms()` 得 `t0` 与 `last`。调用抛异常、返回值非原生 `int` 或为负数视为时钟非法，返回 `failed/COLLECTION_CLOCK_INVALID`。
3. 每个外部调用（`page_url`/`open_page`/`navigate`/`probe`）返回后、解释其结果之前，以及每页处理完成、结果冻结前，都重新采样时钟：依次检查取消 > 时钟非法（异常/非原生 `int`/负数/比 `last` 小）> 总预算（严格 `now - t0 > max_total_ms`）；命中即返回对应终态并停止，不再解释该操作结果。`last` 更新为本次合法采样值。
4. 从 `N = start_page` 开始循环；进入新一轮前先执行第 3 步检查；若已访问页数（即已计入 `pages_observed` 的页数）等于 `max_pages`，返回 `failed/PAGE_LIMIT_EXCEEDED`，不再开新页。
5. 取 `target = run.page_url(page_index=N)`；为 `None` 返回 `failed/BOUNDARY_OPERATION_FAILED`。调用 `run.open_page(page_index=N)` 并按第 3 步复核；复核通过后若 `opened.passed is False`，按 §2.4 映射 `opened.error_code`（`BOUNDARY_CANCELLED`/`BOUNDARY_CLOCK_INVALID`/`BOUNDARY_TIME_BUDGET_EXCEEDED`/`BOUNDARY_PAGE_BUDGET_EXCEEDED` 按映射表转换，白名单透传，其余归一 `BOUNDARY_OPERATION_FAILED`），当前页不计入 `pages_observed`；若 `opened.passed is True` 但 `opened.page` 非精确 `PageHandle`（密封类型下不应出现），返回 `failed/BOUNDARY_OPERATION_FAILED`。
6. 调用 `run.navigate(page=opened.page, target=target)` 并按第 3 步复核；未通过则映射 `nav.error_code`，当前页不计入 `pages_observed`。
7. 调用 `run.probe(page=opened.page)`；该调用返回后立即把 `N` 追加到 `pages_observed`，再按第 3 步复核（复核优先于探针结果解释）。
8. 解释探针：
   - 等待人工仅接受精确形状：`passed is False`、`status == "waiting_human"`、`error_code is None`、`reason_code == "login"`、`run_id == run.run_id`、`page_index == N`、`session_state == "expired"`、`shop_matches is None`、`load_complete is False`、`structure_valid is False`、`rows == ()`、`is_true_zero is False`、`end_of_pages is None`；命中返回 `waiting_human`，否则若 `status == "waiting_human"` 返回 `failed/BOUNDARY_OPERATION_FAILED`。
   - `passed is False`（非等待人工）按 §2.4 映射 `probe.error_code` 返回 `failed`（如 `ADAPTER_STRUCTURE_ERROR`）。
   - `passed is True` 必须同时满足：`status` 为 `"rows"` 或 `"true_zero"`、`run_id == run.run_id`、`page_index == N`、`session_state == "authenticated"`、`shop_matches is True`、`load_complete is True`、`structure_valid is True`、`end_of_pages` 为原生 `bool`、`is_true_zero` 为原生 `bool`、`rows` 为原生 `str` 组成的 `tuple`。一致性：`status == "true_zero"` 当且仅当 `rows == ()` 且 `is_true_zero is True` 且 `end_of_pages is True`；`status == "rows"` 要求 `rows` 非空且 `is_true_zero is False`。任一不满足返回 `failed/BOUNDARY_OPERATION_FAILED`。因此空行只有在真实空页判据全部成立时才可能成功零条；其他空页由边界拒绝或等待人工，不可能被采集层计为成功零条。
9. `status == "true_zero"`：第 3 步复核后，若 `end_of_pages` 为真则成功终态（`succeeded`、0 订单、`pages_observed` 含当前页）；否则（防御分支，当前边界不会产生）返回 `failed/BOUNDARY_OPERATION_FAILED`。
10. `status == "rows"` 页内处理顺序固定：
    a. 取 `srows = source_rows.rows_for_page(N)`。若 `srows` 中任一行 `page` 非原生 `int` 或 `!= N` → `failed/SOURCE_PAGE_MISMATCH`。
    b. 重复检查：按行序检查 `external_id` 为原生非空 `str` 的行；若与本页已见或此前已接受页的 ID 精确相等 → `failed/DUPLICATE_EXTERNAL_ID`（跨页重复同码）。
    c. 行对应：`srows` 的 `external_id` 值按行序组成的序列必须与 `probe.rows` 元组完全相等（长度、顺序、值）；否则 `failed/SOURCE_ROW_MISMATCH`（缺失/非字符串 `external_id` 在此判不匹配，不静默跳过）。
    d. 记录上限：若 `accepted_count + len(srows) > max_records` → `failed/RECORD_LIMIT_EXCEEDED`。
    e. 规范化：按行序对每行调用 `normalize_order(source, *, scope=request.scope)`；收集本页全部 `InvalidInput.issues`（按行序、问题序，不去重）。若任一失败 → `failed/ROW_VALIDATION_FAILED`、`field_issues` 为汇总、`orders=()`、`accepted_count=0`。
    f. 全部成功：对每个 `CanonicalOrder` 以 `dataclasses.replace` 追加不可变 `provenance["fixture_id"]`、`provenance["case_id"]`（值只来自 `request`），保留 `page` 及 scope 来源字段；追加订单、更新 `accepted_count` 与本页已见 ID。
    g. 第 3 步复核后：`end_of_pages is True` 返回成功终态；否则进入下一页循环。
11. 任意非成功终态（`failed`/`canceled`/`waiting_human`）均丢弃已接受订单：`orders=()`、`accepted_count=0`，仅保留 `pages_observed`（及适用时的 `field_issues`）。
12. 所有在 `t0` 之后到达的终态在冻结结果前再次执行第 3 步检查；命中取消/时钟/预算时覆盖原终态。`COLLECTION_CLOCK_INVALID` 依赖异常/非原生/负值/回退时钟；当前冻结的 `SystemBoundaryClock` 与 `ManualBoundaryClock` 均为单调合法精确类型，公开 API 下不可触发，保留为防御性校验并在测试计划中标为 `not_run`，不通过修改私有状态伪造测试。

## 4. 固定对账、错误向量与覆盖边界

测试固定事实来自 [controlled-browser-v1.json](../test-fixtures/controlled-browser-v1.json)：`baseline` 两页三单的 `source`/`expected` 经 `CanonicalOrder.to_dict()` 逐字段对账（含 `provenance.fixture_id/case_id/page`），`expected_receipts` 不属本切片；`empty_page`、`iframe_rows`、`delayed_load`、`session_invalid`、`selector_drift`、`blocked_external_egress` 为边界实际接受的本地触发向量。`iframe_rows`/`delayed_load` 仅 1 页，测试从 baseline 派生的源行把三行 `page` 调整为 1，预期订单字段沿用 baseline 的金额/时间/归属字段，但 `provenance.case_id` 为对应 case、`provenance.page=1`。映射负例使用 `baseline` run 与变异 `SourceRows`，见 §2.2。金额必须为 `Decimal` 且四位小数字符串化；ID 保持字符串；时间同时保留 UTC 与来源原文/时区。

本切片**不**覆盖：真实平台 DOM 字段抽取、DSL/适配器/发行配置注入（`network.allow_loopback` 仍由 B11 后续切片验收）、数据库唯一约束与事务、首次/重复运行的 receipt 计数、CLI 退出码、真实商家后台对账、业务批准与生产验收。完整 AC-ADP-001-01/AC-DATA-001-01/AC-CLI-001-01 仍为 planned/not_run。

## 5. Ready 与通过定义

- 环境沿用 [ADR-0047](0047-m1-browser-isolated-environment.md) 隔离容器与 ADR-0045/0048 的 fixture；不得用假浏览器、内存 HTTP 或跳过失败替代行为测试。
- 先由独立审查角色对本合同 r3 与配套测试计划给出 0 阻断结论，再编写行为测试并观察目标缺失导致的 Red；随后才允许实现。
- 通过仅指本 ADR 覆盖的本地合成子集：逐字段对账、边界/错误优先级、页数/记录数/时限、脱敏结果均通过，主机回归与隔离容器行为测试 Green，并由独立审查复核。异常空页在 v1 公开边界下由探针拒绝（`selector_drift`）或等待人工（`session_invalid`）体现，不可能被计为成功零条；探针字段一致性校验中公开密封边界不可触发的防御分支标为 `not_run`，不列入直接通过断言。历史受保护输入清单按 successor 模式维护，旧清单与历史证据不改。
