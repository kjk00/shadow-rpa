# ADR-0045：M1 受控浏览器边界实现合同

状态：**已冻结实现合同（2026-12-15，修订 r5）**。独立复审 r5 结论为无阻断并建议冻结（[复审报告 r5](../reviews/m1-browser-boundary-contract-2026-12-15-r5.md)，SHA-256 `a2cb535f19b3f07c1491a5d44699ce2192a7e3319e35ed2e615a7ef3b3458276`；被审 r5 文本 SHA-256 `6c09dbc64dd71813e6db27a17ad76a674c4f8b832130daf26b89433d2d341e39`）；主代理据此冻结合同文本，冻结时仅更新本状态行并追加 §10 冻结记录，合同语义未改。日期：2026-12-15。关联：[M1 受控浏览器边界计划](../test-plans/m1-controlled-browser-boundary-v1.md)、[ADR-0004](0004-slice-readiness.md)、[ADR-0043](0043-m0-baseline-acceptance-and-m1-entry.md)、[ADR-0044](0044-m0-trace-migration-and-technical-exit.md)、[ADR-0046](0046-m1-browser-dependency-and-sandbox-decision.md)。主链：REQ-ADP-001 → AC-ADP-001-01 → T-ADP-001-01 的受控页面/浏览器边界子范围；关联 REQ-SEC-001 → AC-SEC-001-01 → T-SEC-001-01、REQ-ACC-001 → AC-ACC-001-01 → T-ACC-001-01、REQ-TEN-001 → AC-TEN-001-03 → T-TEN-001-03。

本文只冻结该子切片的实现合同草案，不表示实现 Ready、测试已编写或任何业务 AC 通过；B01–B15 仍全部 planned/not_run，完整 AC 与 trace 状态不变。2026-12-15 环境探测见[M1 环境就绪探测报告](../test-reports/m1-browser-environment-readiness-2026-12-15.md)，结论仍为 blocked/not Ready。同日 [ADR-0046](0046-m1-browser-dependency-and-sandbox-decision.md) 已固定 `playwright==1.66.0` 并在项目 `.venv` 安装 Chromium 1259，但默认 sandbox 在工具沙箱与宿主复核中均被拒绝（`Operation not permitted`），网络隔离未实测；本 ADR 仍未冻结，切片保持 blocked。本次修订不改变上述状态，只关闭合同文本的审查阻断项。

## 1. 范围与依赖前提

本切片只提供**仅测试 harness 可创建**的本机合成页面、真实 Chromium 生命周期、受控页面探针、导航/请求准入和关闭清理。固定事实来源为 [controlled-browser-v1.json](../test-fixtures/controlled-browser-v1.json) 的 `controlled-orders-v1`；本 ADR 第 5 节冻结该 fixture 中本切片接受的 `case_id` 集合及各 case 的页数/结束标志/触发方式（fixture JSON 未逐一提供的字段由本 ADR 显式冻结，后续变更须另立 ADR）。不实现通用 DSL 解释器、订单字段规范化/映射、receipt、MySQL 摄取、CLI、真实平台登录、持久会话恢复或远程人工接管；这些分别由后续切片 Ready/TDD。

进入实现前必须同时具备以下环境前提，缺一即保持 blocked，不以 mock 页面、内存 HTTP、空脚本或关闭安全能力替代：

1. **项目依赖与浏览器来源**：`pyproject.toml`/`poetry.lock` 固定 Playwright Python 包版本，并记录与锁匹配的 Chromium 修订、来源、获取命令和平台；共享缓存或其他项目的环境不能作为本项目合格来源。
2. **沙箱**：启用平台可用的 Chromium 默认沙箱；`--no-sandbox` 不得作为默认、兼容回退或测试通过条件。当前执行环境若无法初始化默认沙箱，必须在合格隔离环境中执行或保持 blocked。
3. **网络隔离组合**：选定并实测浏览器请求路由与执行环境出口策略的组合，覆盖顶层导航、iframe、子资源、重定向、下载、新窗口、service worker、WebSocket 与后台流量；证明不允许目标在 DNS 解析或连接前被拒绝。仅靠页面失败、日志关闭或只检查 `goto()` 参数不构成证据。
4. **接口与场景冻结**：本 ADR 经独立测试/审查复核；测试计划 B01–B15、固定 fixture 预期与保护身份独立确认。

## 2. 模块与唯一公开 API

唯一公开模块为 `shadow_rpa.browser.boundary`；不增加包根导出，不提供第二套构造入口或任意回调。`__all__` 必须精确等于以下 16 个名称，且均为可导入符号：

```python
start_boundary_run
check_network_target
BoundaryScope
BoundaryPolicy
SystemBoundaryClock
ManualBoundaryClock
CancelSignal
BoundaryStartResult
BoundaryRun
PageHandle
PageOpenResult
NavigationResult
PageProbe
CleanupResult
BlockedAttempt
NetworkTargetDecision
```

```python
start_boundary_run(
    *, fixture_id: str, case_id: str, host: str, scope: BoundaryScope,
    policy: BoundaryPolicy, clock: SystemBoundaryClock | ManualBoundaryClock,
    cancel: CancelSignal,
) -> BoundaryStartResult

check_network_target(*, mode: str, target: str) -> NetworkTargetDecision
```

- `BoundaryScope`、`BoundaryPolicy` 为模块自建 `frozen=True, slots=True, kw_only=True` 数据类，所有字段必需、无默认；调用方可构造以传入输入，构造时只做字段存储、不抛业务异常，字段校验由 `start_boundary_run` 返回结果错误码。`SystemBoundaryClock`、`ManualBoundaryClock`、`CancelSignal` 为模块精确类型，拒绝子类、duck typing、dict、PathLike 或任意 callable。所有函数参数必需、无默认、关键字限定；漏参/多参沿 Python 调用签名 `TypeError`，不作为业务错误。
- 结果类型（`BoundaryStartResult`、`PageOpenResult`、`NavigationResult`、`PageProbe`、`CleanupResult`、`BlockedAttempt`、`NetworkTargetDecision`）、`BoundaryRun`、`PageHandle` 可由调用方导入用于类型断言/读取，但**不可由调用方构造**：不提供公开构造入口，直接实例化（含关键字/位置/复制）必须抛 `TypeError`，不得返回对象或业务结果；实现须用模块私有构造令牌或等价机制保证不可伪造，且不接受子类/替换属性。`BoundaryRun` 只能由 `BoundaryStartResult.take_run()` 取得，`PageHandle` 只能由 `BoundaryRun.open_page()` 取得。
- 所有结果类型与 `BoundaryRun`、`PageHandle` 为模块自建 `frozen=True, slots=True` 对象，拒绝子类；`repr`/`str` 只含固定状态字段（不含 URL、路径、页面内容、异常文本或未知输入）。除 Python 调用签名/类型错误以及 `ManualBoundaryClock` 测试辅助构造/推进的显式参数错误外，所有业务拒绝通过结果对象的 `error_code` 返回，不抛业务异常。

| 公开类型/方法 | 字段或签名 | 约束 |
| --- | --- | --- |
| `BoundaryScope` | `run_id`、`tenant_id`、`account_id`、`job_id`、`attempt_id`：小写 UUID 字符串（`8-4-4-4-12` 小写十六进制，含连字符）；`platform`、`shop_external_id`：非空原生 str 1..128，无首尾空白/控制字符 | `run_id` 由测试运行器生成且在同一进程活跃 run 间唯一（见 §4/§7）；scope 字段是可信测试输入，页面标签不能自授 |
| `BoundaryPolicy` | `max_pages` 1..100；`max_startup_ms` 1..60000；`max_navigation_ms` 1..60000；`max_load_wait_ms` 1..30000；`max_probe_ms` 1..30000；`max_total_ms` 1..300000；`max_cleanup_ms` 1..30000；`max_browser_processes` 1..8 | 全为原生 int，拒 bool/float/负数；字段/取值非法返回 `INVALID_BOUNDARY_POLICY`，不启动任何资源 |
| `SystemBoundaryClock()` | `monotonic_ms() -> int` | 无参构造；真实单调时钟；边界每次采样校验为原生 int、非负且不小于上次采样，否则该次操作返回 `BOUNDARY_CLOCK_INVALID` |
| `ManualBoundaryClock(*, initial_ms: int)` | `monotonic_ms() -> int`；`advance_ms(*, delta_ms: int) -> None` | 仅测试手动推进。构造/推进参数非原生 int 或 bool 抛 `TypeError`，为负抛 `ValueError`（测试辅助类型调用错误，不是边界业务结果）；合法推进只增加当前毫秒值；方法线程安全（内部加锁），允许测试在阻塞等待期间从其他线程推进时钟 |
| `CancelSignal()` | `cancel() -> None`；`is_cancelled() -> bool` | 幂等；取消后保持已取消；线程安全，允许测试从其他线程并发调用；启动前已取消则 `BOUNDARY_CANCELLED` |
| `BoundaryRun` | 只读属性 `run_id: str`、`origin: str`、`blocked_attempts: tuple[BlockedAttempt, ...]`；方法 `page_url(*, page_index: int) -> str \| None`、`open_page(*, page_index: int) -> PageOpenResult`、`navigate(*, page: PageHandle, target: str) -> NavigationResult`、`probe(*, page: PageHandle) -> PageProbe`、`close() -> CleanupResult` | 方法参数必需、无默认；`page_url` 仅对 1..fixture 本 case `page_count` 且未被关闭的 run 返回精确 URL，其余（含关闭后、非原生 int、越界）返回 None；`blocked_attempts` 按发生顺序追加、返回只读快照；同一 run 的调用须由调用方串行，不承诺线程安全 |
| `PageHandle` | 只读 `run_id: str`、`page_index: int` | 不透明句柄，不含/暴露 Playwright 对象；仅由 `open_page` 取得；绑定内部 run 实例身份而非仅公开字段；相等/哈希按（run 实例身份，`page_index`），跨 run 不相等；`repr`/`str` 不含 origin/URL |

## 3. 结果字段、状态矩阵与错误码

固定错误码（21 个，不得新增或回显原始异常文本）：`INVALID_BROWSER_BOUNDARY_INPUT`、`FIXTURE_CASE_UNKNOWN`、`HARNESS_HOST_UNSUPPORTED`、`INVALID_BOUNDARY_POLICY`、`BOUNDARY_CLOCK_INVALID`、`BOUNDARY_RUN_CLOSED`、`BOUNDARY_CANCELLED`、`BOUNDARY_PAGE_BUDGET_EXCEEDED`、`BOUNDARY_TIME_BUDGET_EXCEEDED`、`BOUNDARY_RESOURCE_BUDGET_EXCEEDED`、`HARNESS_START_FAILED`、`NETWORK_ISOLATION_UNAVAILABLE`、`BROWSER_LAUNCH_FAILED`、`BROWSER_CONTEXT_FAILED`、`BROWSER_PROFILE_ISOLATION_FAILED`、`NAVIGATION_FAILED`、`NETWORK_TARGET_BLOCKED`、`NETWORK_CHANNEL_UNSUPPORTED`、`ADAPTER_STRUCTURE_ERROR`、`SHOP_IDENTITY_MISMATCH`、`CLEANUP_INCOMPLETE`。

固定 `category`（18 个）：`wrong_scheme`、`missing_host`、`userinfo_present`、`localhost_hostname`、`non_loopback_host`、`wrong_port`、`non_selected_loopback`、`ambiguous_host`、`loopback_forbidden`、`non_public_address`、`plain_http_forbidden`、`wrong_path`、`wrong_page`、`redirect`、`download`、`popup`、`unsupported_channel`、`browser_navigation_failed`。不得新增自由文本类别或回显输入 URL。`reason_code` 固定取值集合仅为 `{"login"}`，其余分支一律为 `None`。

### 3.1 `BoundaryStartResult`

字段：`passed: bool`、`error_code: str | None`、`run_id: str | None`、`cleanup: CleanupResult`；方法 `take_run() -> BoundaryRun | None`。

| 情形（与 §4.1 步骤对应） | `passed` | `error_code` | `run_id` | `cleanup` | `take_run()` |
| --- | --- | --- | --- | --- | --- |
| 启动成功 | True | None | `scope.run_id` | 初始快照 `CleanupResult(closed=False, error_code=None, remaining=(), run_id=scope.run_id)`（尚未关闭） | 每次返回同一 `BoundaryRun`（即使之后已关闭） |
| 步骤 2–6 失败（参数类型/scope 格式/策略/活跃 run_id 冲突/fixture/host） | False | 对应错误码 | None | `CleanupResult(closed=True, error_code=None, remaining=(), run_id=None)`（未登记资源） | 每次 None |
| 步骤 7–9 失败（时钟非法/已取消/环境自检失败） | False | 对应错误码 | `scope.run_id` | `CleanupResult(closed=True, error_code=None, remaining=(), run_id=scope.run_id)`（未登记资源） | 每次 None |
| 步骤 10–12 失败（资源分配/启动/启动超时） | False | 原始失败错误码（不被清理错误覆盖） | `scope.run_id` | 自动清理后的最终 `CleanupResult`；若清理失败则 `closed=False`、`error_code="CLEANUP_INCOMPLETE"`、`remaining` 非空 | 每次 None |

启动失败必须按 §7 自动回收本次已登记资源并在 `cleanup` 留结果；不交付可导航 origin。

### 3.2 `PageOpenResult`

字段：`passed: bool`、`error_code: str | None`、`page: PageHandle | None`。成功 `passed=True`、`error_code=None`、`page` 为本 run 该页句柄；任何失败 `passed=False`、`page=None`、`error_code` 为 §4 规定错误码。重复打开同一 `page_index` 永远失败，不返回已有句柄。

### 3.3 `NavigationResult`

字段：`passed: bool`、`status: str`（`navigated`/`blocked`/`failed`）、`error_code: str | None`、`category: str | None`、`run_id: str`、`page_index: int | None`。

| 情形 | `passed` | `status` | `error_code` | `category` | `page_index` |
| --- | --- | --- | --- | --- | --- |
| 到达精确 URL 且最终响应 2xx | True | `navigated` | None | None | 句柄页索引 |
| 预准入或请求准入拒绝（重定向/下载/弹窗/外联/越界/不支持通道） | False | `blocked` | `NETWORK_TARGET_BLOCKED`；运行期首次发现未覆盖通道或粘性 `NETWORK_CHANNEL_UNSUPPORTED` 后续调用时为 `NETWORK_CHANNEL_UNSUPPORTED` | 对应固定类别（重定向 `redirect`、下载 `download`、弹窗 `popup`、未覆盖通道 `unsupported_channel`，其余见 §5） | 句柄页索引；句柄非法时为 None |
| 非 2xx 最终响应、浏览器错误/崩溃 | False | `failed` | `NAVIGATION_FAILED` | `browser_navigation_failed` | 句柄页索引；句柄非法时为 None |
| 取消/时间预算/时钟非法/run 已关闭/输入非法/上下文失败 | False | `failed` | `BOUNDARY_CANCELLED`/`BOUNDARY_TIME_BUDGET_EXCEEDED`/`BOUNDARY_CLOCK_INVALID`/`BOUNDARY_RUN_CLOSED`/`INVALID_BROWSER_BOUNDARY_INPUT`/`BROWSER_CONTEXT_FAILED` | None | 句柄非法时为 None，否则句柄页索引 |

`run_id` 始终为当前 run 的 `scope.run_id`。除 §4.2 粘性 `NETWORK_CHANNEL_UNSUPPORTED` 的后续调用外，`status="blocked"` 必须同时追加一条对应 `BlockedAttempt`（`phase` 按 §5）；首次运行期发现未覆盖通道追加一条 `BlockedAttempt(phase="request_admission", category="unsupported_channel")`，粘性后续 `navigate` 返回 `blocked`/`NETWORK_CHANNEL_UNSUPPORTED` 但**不追加**新 `BlockedAttempt`。

### 3.4 `PageProbe`

字段：`passed: bool`、`status: str`（`rows`/`true_zero`/`waiting_human`/`rejected`）、`error_code: str | None`、`reason_code: str | None`、`run_id: str`、`page_index: int | None`、`session_state: str | None`（`authenticated`/`expired`）、`shop_matches: bool | None`、`load_complete: bool`、`structure_valid: bool`、`end_of_pages: bool | None`、`is_true_zero: bool`、`rows: tuple[str, ...]`。

| 分支 | `passed` | `status` | `error_code` | `reason_code` | `session_state` | `shop_matches` | `load_complete` | `structure_valid` | `end_of_pages` | `is_true_zero` | `rows` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 已认证、身份/结构/加载通过且非空行 | True | `rows` | None | None | `authenticated` | True | True | True | 该页固定布尔（见 §5.3） | False | 非空 tuple |
| 已认证、身份/结构/加载/结束均通过且空行 | True | `true_zero` | None | None | `authenticated` | True | True | True | True | True | `()` |
| 会话失效 | False | `waiting_human` | None | `login` | `expired` | None | False | False | None | False | `()` |
| 店铺身份不一致 | False | `rejected` | `SHOP_IDENTITY_MISMATCH` | None | `authenticated` | False | False | False | None | False | `()` |
| 缺定位器/缺结束标志/结构不成立 | False | `rejected` | `ADAPTER_STRUCTURE_ERROR` | None | `authenticated` | True | False | False | None | False | `()` |
| 结构成立但等待加载完成超时 | False | `rejected` | `BOUNDARY_TIME_BUDGET_EXCEEDED` | None | `authenticated` | True | False | True | 观察值或 None | False | `()` |
| 未成功导航的页面（含导航被拒/失败） | False | `rejected` | `NAVIGATION_FAILED` | None | None | None | False | False | None | False | `()` |
| 参数/句柄/关闭/时钟/取消/探针总时限错误 | False | `rejected` | 对应 §4.2 错误码 | None | 已观察值或 None | 已观察值或 None | 已观察值（未观察时 False） | 已观察值或 False | 已观察值或 None | False | `()` |
| 探针期间浏览器崩溃/context 不可用 | False | `rejected` | `BROWSER_CONTEXT_FAILED` | None | 已观察值或 None | 已观察值或 None | 已观察值（未观察时 False） | 已观察值或 False | 已观察值或 None | False | `()` |

任何非 `rows`/`true_zero` 分支 `rows=()`；`end_of_pages` 在 `rows`/`true_zero`、加载超时或任一错误分支失败前已观察到时可为布尔，否则为 None；`reason_code` 仅在 `waiting_human` 为 `"login"`。`run_id` 始终为当前 run 的 `scope.run_id`；`page_index` 在句柄合法时为句柄页索引，否则 None。错误分支“已观察值”指在失败前已从页面读取到的字段值；尚未观察的字段按本表缺省值，`is_true_zero` 在所有错误分支强制 False，`rows=()`。

### 3.5 `CleanupResult`、`BlockedAttempt`、`NetworkTargetDecision`

- `CleanupResult`：`closed: bool`、`error_code: str | None`、`remaining: tuple[str, ...]`、`run_id: str | None`。`remaining` 仅允许固定类别 `browser_process`、`fixture_listener`、`temp_profile`，按该固定顺序排列，不含原始路径。`closed=True` 时 `error_code=None`、`remaining=()`；`closed=False` 且 `error_code="CLEANUP_INCOMPLETE"` 时 `remaining` **始终非空**；运行中初始快照 `closed=False, error_code=None, remaining=()`。
- `BlockedAttempt`：`run_id: str`、`page_index: int | None`、`category: str`、`phase: str`（`pre_navigation`/`request_admission`）。按发生顺序追加，`category` 必须属于固定集合。
- `NetworkTargetDecision`：`allowed: bool`、`error_code: str | None`、`category: str | None`。`allowed=True` 时 `error_code=None`、`category=None`；`allowed=False` 时 `error_code` 为 `NETWORK_TARGET_BLOCKED`（`category` 为固定类别）或 `INVALID_BROWSER_BOUNDARY_INPUT`（`category=None`）。

## 4. 创建、校验与首错

### 4.1 `start_boundary_run` 顺序与错误码

严格按以下顺序，命中即返回对应结果，不执行后续步骤：

1. Python 调用签名错误 → `TypeError`。
2. 原生类型/精确对象类型校验：`fixture_id`/`case_id`/`host` 非原生 str；`scope` 非精确 `BoundaryScope` 或字段非原生类型/格式非法；`policy` 非精确 `BoundaryPolicy`；`clock` 非精确 `SystemBoundaryClock`/`ManualBoundaryClock`；`cancel` 非精确 `CancelSignal`；传入 dict/额外字段/子类/duck type → `INVALID_BROWSER_BOUNDARY_INPUT`（`run_id=None`）。
3. `BoundaryPolicy` 字段取值/范围/原生 int（拒 bool/float）非法 → `INVALID_BOUNDARY_POLICY`（`run_id=None`）。
4. `scope.run_id` 与当前进程内尚未关闭的活跃 run 相同 → `INVALID_BROWSER_BOUNDARY_INPUT`（`run_id=None`）；已关闭 run 的 `run_id` 可复用，但旧句柄仍因 run 实例绑定而无效。
5. `fixture_id`/`case_id` 不在 §5.3 冻结的接受集合内 → `FIXTURE_CASE_UNKNOWN`（`run_id=None`）。
6. `host` 精确等于 `"127.0.0.1"` 或 `"::1"`，否则 `HARNESS_HOST_UNSUPPORTED`（`run_id=None`）。
7. 时钟首采样：若 `clock.monotonic_ms()` 非法（非原生 int/负值/异常）→ `BOUNDARY_CLOCK_INVALID`（`run_id=scope.run_id`，无资源）。该次有效采样同时固定为 `run_start_ms`，后续总预算与启动预算均以此同一值为起点，不再重新采样。
8. 取消信号已置位 → `BOUNDARY_CANCELLED`（`run_id=scope.run_id`，无资源）。
9. 环境资格自检：项目浏览器资格/版本/来源或默认 sandbox 启动能力不满足 → `BROWSER_LAUNCH_FAILED`；网络隔离组合无法覆盖或无法证明 DNS/连接前拒绝 → `NETWORK_ISOLATION_UNAVAILABLE`（`run_id=scope.run_id`，无资源）。不得静默降级为 `--no-sandbox`。
10. 以 `run_start_ms` 为起点检查预算，绑定指定 host 的临时端口（端口 0）、创建本 run 独占临时根与 profile 目录（`0700`、所有者当前 euid）；bind/listen/临时根创建失败 → `HARNESS_START_FAILED`；profile 目录身份/所有权/隔离校验失败 → `BROWSER_PROFILE_ISOLATION_FAILED`。
11. 以启用默认 sandbox 的方式启动浏览器（失败/超时/沙箱无法初始化 → `BROWSER_LAUNCH_FAILED`，不得回退无沙箱）并创建独占 context、在首次导航前安装请求准入与通道阻断策略（失败 → `BROWSER_CONTEXT_FAILED`）。
12. 步骤 10–11 各检查点及完成时采样时钟：若 `elapsed_since_run_start > max_startup_ms` 或 `elapsed_since_run_start > max_total_ms`（两者均严格 `>`）→ `BOUNDARY_TIME_BUDGET_EXCEEDED`（两个条件同一错误码，无优先级歧义）；启动期间每完成一个子步骤立即检查，超限不再进入下一子步骤。
13. 任一失败按 §7 自动清理已登记资源；`BoundaryStartResult` 的 `error_code` 保留原始失败码，清理结果单列在 `cleanup`。

### 4.2 run 方法统一首错顺序

所有 run 方法（`open_page`/`navigate`/`probe`）按以下顺序检查，命中即返回：

1. Python 调用签名错误 → `TypeError`。
2. 参数类型/句柄归属：`page_index` 非原生 int 或 bool；`page` 非精确 `PageHandle`、属于其他 run 实例、伪造/复制自其他 run；`target` 非原生 str → `INVALID_BROWSER_BOUNDARY_INPUT`。
3. run 已关闭 → `BOUNDARY_RUN_CLOSED`。
4. 时钟采样非法/倒退 → `BOUNDARY_CLOCK_INVALID`。
5. 取消信号已置位 → `BOUNDARY_CANCELLED`。
6. 总时限或本操作时限超过（严格 `>`）→ `BOUNDARY_TIME_BUDGET_EXCEEDED`。
7. 粘性隔离通道不支持状态（`NETWORK_CHANNEL_UNSUPPORTED`）→ 返回 `NETWORK_CHANNEL_UNSUPPORTED`（优先级低于关闭/时钟/取消/总时限；见下方结果映射）。
8. 方法特定校验/预算（见下）。
9. 浏览器执行/探针/清理错误。

粘性 `NETWORK_CHANNEL_UNSUPPORTED` 结果映射（不追加新 `BlockedAttempt`）：`open_page` 返回 `PageOpenResult(passed=False, error_code="NETWORK_CHANNEL_UNSUPPORTED", page=None)`；`navigate` 返回 `NavigationResult(passed=False, status="blocked", error_code="NETWORK_CHANNEL_UNSUPPORTED", category="unsupported_channel", run_id=..., page_index=handle.page_index)`；`probe` 返回 `PageProbe(status="rejected", passed=False, error_code="NETWORK_CHANNEL_UNSUPPORTED", reason_code=None, rows=(), ...已观察字段或 §3.4 缺省值)`；`page_url` 与 `close()` 不受影响。首次运行期发现未覆盖通道的 `navigate` 仍按 §5.4 记录一条 `BlockedAttempt(phase="request_admission", category="unsupported_channel")`。

`close()` 不适用关闭态拒绝：任何时刻调用均返回清理结果；首次调用执行 §7，之后返回首次结果（幂等）。`page_url()` 不返回错误码：关闭后、非原生 int（含 bool）、越界或本 case 无该页均返回 None；不检查时钟/取消。页面导航状态规则：只有 `navigate` 成功（`status="navigated"`）才把该页标记为已成功导航；仅当 `navigate` 通过 §4.2 步骤 1–6 及目标输入校验/§5.2 预准入并**实际发起浏览器导航执行**后，该次尝试的结果（无论成功、请求准入拒绝、运行期通道不支持、非 2xx/浏览器错误、执行期间取消/超时/context 失败）才更新该页“最后一次导航尝试”状态——成功则标记已导航，其余结果均使该页变为未成功导航；若 `navigate` 在发起浏览器导航前即返回（非法参数/句柄、run 已关闭、时钟非法、取消、总/操作时限、粘性 `NETWORK_CHANNEL_UNSUPPORTED`、target 输入非法、预准入 `NETWORK_TARGET_BLOCKED`），不改变此前页面状态。`probe` 仅在该页当前为已成功导航时读取页面，否则返回 `NAVIGATION_FAILED`。

- **`open_page` 方法特定顺序**：`page_index < 1`、`> fixture 本 case page_count` 或重复打开同一索引 → `INVALID_BROWSER_BOUNDARY_INPUT`；索引在 fixture 范围内但 `> max_pages` 或当前已打开不同页数已达 `max_pages` → `BOUNDARY_PAGE_BUDGET_EXCEEDED`；需要创建新浏览器实例会使本 run 活跃浏览器实例数超过 `max_browser_processes` → `BOUNDARY_RESOURCE_BUDGET_EXCEEDED`；浏览器 context/page 创建失败 → `BROWSER_CONTEXT_FAILED`。
- **`navigate` 方法特定顺序**：`target` 长度 0 或 >2048、含 C0/DEL 控制字符 → `INVALID_BROWSER_BOUNDARY_INPUT`；随后按 §5.2 地址/路径准入（拒绝时 `status="blocked"`、`error_code="NETWORK_TARGET_BLOCKED"`、追加 `BlockedAttempt(phase="pre_navigation")`，不调用浏览器导航）；准入通过后执行导航并按 §3.3 映射非 2xx/浏览器错误/运行期通道不支持。
- **`probe` 方法特定顺序**：句柄对应页必须已成功 `navigate` 到其精确 URL；否则返回 `status="rejected"`、`error_code="NAVIGATION_FAILED"`、`rows=()`（不访问页面）；随后按 §6 顺序读取事实。

### 4.3 时间检查点与预算边界

- 计时源只能是 `clock.monotonic_ms()`；边界每次采样校验原生 int、非负、不小于上次采样，否则返回 `BOUNDARY_CLOCK_INVALID` 并停止后续副作用。
- **边界包含规则统一为严格 `>`**：`elapsed <= budget` 通过，`elapsed > budget` 才返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`（与计划 B13“边界值通过、超限拒绝”一致）。
- 总预算：`run_start_ms` 固定为 §4.1 步骤 7 的同一次有效时钟采样；`max_total_ms` 适用于启动（§4.1 步骤 10–12 同时检查 `max_total_ms` 与 `max_startup_ms`，任一超过均返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`）与全部 run 操作（`open_page`/`navigate`/`probe`），不适用于 `close()`（清理使用 `max_cleanup_ms`）。
- 单项预算：`max_startup_ms` 从 `run_start_ms` 起算；`max_navigation_ms` 从 `navigate` 进入执行阶段（准入通过后）起算；`max_load_wait_ms` 从探针开始等待加载完成起算；`max_probe_ms` 从 `probe` 入口起算。超限返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`（`probe` 为 rejected）。
- 运行中取消/超时的黑盒测试接缝：`CancelSignal.cancel()` 与 `ManualBoundaryClock.advance_ms()` 均线程安全，测试可在主线程同步等待 `navigate`/`probe` 时从辅助线程取消或推进时钟，等待循环每不超过 50ms 检查一次；也可使用 `SystemBoundaryClock` 配合固定 `delayed_load`（250ms）与较小 `max_load_wait_ms` 验证真实等待超时。`BoundaryRun` 方法本身仍须调用方串行。
- `max_pages` 是调用方页数预算：限制可打开的页索引上限及不同页数；与 fixture `page_count` 分别独立检查（§4.2）。
- `max_browser_processes` 定义为**同一 run 同时存活的 Playwright 浏览器实例（进程组）数上限**，不是 OS 子进程总数；`start_boundary_run` 在启动浏览器前检查“当前存活实例数 + 1 <= 上限”，否则 `BOUNDARY_RESOURCE_BUDGET_EXCEEDED`。当前生命周期每 run 只启动一个浏览器实例，故 1..8 均通过；任何未来多实例路径必须在启动新实例前执行同一检查并返回 `BOUNDARY_RESOURCE_BUDGET_EXCEEDED`。本切片不提供确定性触发该拒绝的公开入口，见 §9 B13。
- 资源额度责任边界：本切片只声明页数、时间与浏览器实例数预算并禁止下载（`accept_downloads=False`）；进程内存、磁盘配额、CPU 限额与下载量上限由执行环境/部署隔离承担，**不属于本模块/API 的 v1 范围**，本切片不宣称提供生产级资源隔离或生产安全证明；相关门禁由后续执行环境/M4 生产验收承担。
- 每次外部调用、浏览器操作、等待循环和结果冻结前后均检查时钟与取消；等待轮询间隔不超过 50ms 或剩余时间较小者。无法抢占的单次 OS/浏览器调用在返回后立即检查并清理，不宣称硬实时。
- 取消、总时限与运行期隔离通道不支持为粘性状态，优先级固定为**取消 > 总时限 > 隔离通道不支持**：一旦某次操作因 `BOUNDARY_CANCELLED`、总时限 `BOUNDARY_TIME_BUDGET_EXCEEDED` 或运行期发现未覆盖通道 `NETWORK_CHANNEL_UNSUPPORTED` 停止，后续非 `close()` 操作按 §4.2 顺序在通过关闭/时钟检查后，依次检查取消、总时限、粘性通道不支持并返回首个命中的错误码（`BOUNDARY_CANCELLED`/`BOUNDARY_TIME_BUDGET_EXCEEDED`/`NETWORK_CHANNEL_UNSUPPORTED`）；`close()` 始终允许。操作级超时（如单次导航/探针超时）不自动关闭 run，但对应操作已停止的副作用不得继续；后续调用按当前时钟重新判定。

## 5. 目标地址、fixture harness 与请求准入

### 5.1 纯策略函数 `check_network_target`

`check_network_target(*, mode: str, target: str) -> NetworkTargetDecision` 只做静态地址判定，不解析 DNS、不发起连接。决策顺序：

1. 输入校验：`mode` 必须精确为 `"ordinary"`/`"production"`，`target` 必须原生 str、长度 1..2048、不含 C0/DEL 控制字符；否则 `allowed=False, error_code="INVALID_BROWSER_BOUNDARY_INPUT", category=None`。
2. 严格解析与 host 规范化/语法拒绝：非 `http`/`https` → `wrong_scheme`；缺 host/authority → `missing_host`；含 userinfo/`@` → `userinfo_present`；含空白、反斜杠、percent 编码 host、zone id、非规范 IPv4（八进制/十六进制/整数/前导零/非点分四段）、歧义/不可规范解析形式 → `ambiguous_host`；显式端口语法非法或不在 1..65535 → `wrong_port`。host 规范化规则（§5.1/§5.2 共用，**仅适用于域名与 IPv4 主机**）：拒绝非 ASCII host、任意 `xn--` IDNA/punycode 标签、尾点（如 `localhost.`/`example.com.`）、空标签/连续点、host 总长 >253 或标签 >63、字母数字连字符以外字符；ASCII 大写字母先统一转小写（`LOCALHOST`→`localhost`）再分类；任何无法按此规范化或有歧义的形式 → `ambiguous_host`。**方括号 IPv6 字面量豁免上述 LDH/标签/长度/尾点/IDNA 规则**，由独立严格解析处理：必须以 `[` 开头、`]` 结尾，内部为合法 IPv6 字面量（无 zone id、percent、空白或多余字符），解析并规范化为压缩小写形式（如 `[::1]`→`::1`）用于分类与比较；不带方括号的 IPv6、方括号内非 IPv6（含方括号 IPv4）或无法严格解析的形式 → `ambiguous_host`。
3. host 分类（优先级固定，输入均为上述规范化后形式）：等于 `localhost` 或以 `.localhost` 结尾 → `localhost_hostname`；IPv4 十进制点分四段中 127.0.0.0/8 → `loopback_forbidden`，0.0.0.0/8、10.0.0.0/8、100.64.0.0/10、169.254.0.0/16（含 169.254.169.254）、172.16.0.0/12、192.0.0.0/24、192.0.2.0/24、192.168.0.0/16、198.51.100.0/24、203.0.113.0/24、224.0.0.0/4、240.0.0.0/4、255.255.255.255 及其他非公网/保留/文档/组播/广播地址 → `non_public_address`；IPv6 以规范化压缩小写形式分类：`::1` → `loopback_forbidden`，IPv4-mapped（`::ffff:0:0/96`）与 IPv4-compatible（`::/96` 中除 `::`/`::1`）一律拒绝——内嵌 IPv4 为 127.0.0.0/8 → `loopback_forbidden`，其余（含内嵌私网、链路本地、元数据、保留或公网）→ `non_public_address`，6to4（`2002::/16`）、Teredo（`2001::/32`）、NAT64（`64:ff9b::/96`）等过渡/内嵌形式 → `non_public_address`，`::`、fc00::/7、fe80::/10、ff00::/8、2001:db8::/32 及其他非公网/保留/文档地址 → `non_public_address`，仅公网可聚合单播地址通过；合法 ASCII LDH 公网域名通过（本函数不解析 DNS）。
4. 方案策略：`production` 下明文 `http` → `plain_http_forbidden`；`https` 通过，`ordinary` 下 `http`/`https` 均通过。
5. 以上均通过 → `allowed=True, error_code=None, category=None`；任何拒绝 → `allowed=False, error_code="NETWORK_TARGET_BLOCKED", category` 为上述固定类别。

固定向量示例（`ordinary`，除注明外均为 `https` 或按列出的 scheme）：`http://LOCALHOST/`→`localhost_hostname`；`http://localhost./`→`ambiguous_host`；`https://xn--bcher-kva.example/`→`ambiguous_host`；`http://[::1]/`→`loopback_forbidden`；`http://[::ffff:127.0.0.1]/`→`loopback_forbidden`；`http://[::ffff:10.0.0.1]/`→`non_public_address`；`http://[::ffff:169.254.169.254]/`→`non_public_address`；`http://[fe80::1]/`→`non_public_address`；`http://[2001:db8::1]/`→`non_public_address`；`http://[2002:0a00:0001::]/`→`non_public_address`；`https://[2001:4860:4860::8888]/`→allowed；`production` 下 `http://[2001:4860:4860::8888]/`→`plain_http_forbidden`。

### 5.2 `navigate` 地址与路径准入

`navigate` 的 `target` 除 §4.2 输入校验外，必须在调用浏览器导航前满足全部条件；任一不满足即 `status="blocked"`、`error_code="NETWORK_TARGET_BLOCKED"`、追加 `BlockedAttempt(phase="pre_navigation")`，不发起请求。判定顺序：

1. 严格解析与 host 规范化按 §5.1 第 2 条同一规则（域名/IPv4 用 LDH/长度/尾点/IDNA 规则；方括号 IPv6 豁免该规则并独立严格解析为压缩小写形式；非 ASCII/尾点/IDNA/非规范 IP/无法解析 → `ambiguous_host`）：scheme 非精确 `http` → `wrong_scheme`；缺 host → `missing_host`；含 userinfo → `userinfo_present`；空白/反斜杠/percent 编码 host/zone id/歧义/规范化失败 → `ambiguous_host`；显式端口语法非法/越界 → `wrong_port`。
2. host 分类（规范化后）：`localhost`/`.localhost` → `localhost_hostname`；loopback 字面量且精确等于当次选定 host（`127.0.0.1` 或 `::1`，IPv6 比较使用规范化形式）才通过；其他 loopback 字面量（另一 loopback、IPv4-mapped/compatible 内嵌 loopback）→ `non_selected_loopback`；任何非 loopback 主机/地址（含私网、链路本地、未指定、公网域名或公网 IP、IPv4-mapped/compatible 非 loopback 内嵌地址）→ `non_loopback_host`。固定向量：选定 `::1` 时 `http://[::1]:<port>/orders?page=1` 通过；`http://127.0.0.1:<port>/orders?page=1` 与 `http://[::ffff:127.0.0.1]:<port>/orders?page=1` → `non_selected_loopback`；`http://[::1]:<port>/orders?page=2`（句柄 `page_index=1`）→ `wrong_page`；`http://[::1]:<port>/orders?page=1#x` → `wrong_path`；`http://LOCALHOST:<port>/orders?page=1` → `localhost_hostname`；`http://localhost.:<port>/orders?page=1` → `ambiguous_host`。
3. port 必须显式且精确等于当次 harness 临时端口；缺省或异端口 → `wrong_port`。
4. path 必须精确为 `/orders`，不得含额外路径段/重复斜杠/编码路径；否则 `wrong_path`。
5. query 必须恰好为单个 `page=<N>` 参数（无其他参数、无重复、无额外 `&`/`=`），`N` 为无前导零的十进制正整数，`1 <= N <= fixture 本 case page_count`；否则 `wrong_path`。
6. 不得含 fragment；否则 `wrong_path`。
7. `N` 必须精确等于句柄的 `page_index`；否则 `wrong_page`。
8. 通过后进入浏览器导航，最终 URL 必须精确等于 `origin + "/orders?page=" + N` 且响应为 2xx 才成功；否则按 §3.3 映射。

### 5.3 fixture harness 接受集合与固定页面事实

仅接受 `fixture_id == "controlled-orders-v1"`；仅接受 `case_id` 集合：`baseline`、`empty_page`、`iframe_rows`、`delayed_load`、`session_invalid`、`selector_drift`、`blocked_external_egress`。`baseline` 是 fixture 顶层对象，作为 `case_id="baseline"` 接受。fixture `cases` 中的 `missing_required_field`、`duplicate_external_id`、`invalid_money_precision`、`loopback_denied_by_standard_and_production_policy`、`loopback_allowance_cannot_be_enabled_by_input` 及任何其他值传入 `start_boundary_run` 均返回 `FIXTURE_CASE_UNKNOWN`，不分配资源；这些 case 不通过 `start_boundary_run` 接受：其中 `loopback_denied_by_standard_and_production_policy` 的输入可由本切片 `check_network_target` 纯策略测试直接使用，其余由后续映射/摄取切片处理。

harness 仅绑定指定 host 的系统分配临时端口（0），`origin` 精确为 `http://127.0.0.1:<port>` 或 `http://[::1]:<port>`；不得监听 `0.0.0.0`/`::` 或其他端口/地址。页面路径固定为 `/orders?page=N`，`page_url(page_index)` 返回 `origin + "/orders?page=" + str(page_index)`。各接受 case 的固定事实如下（与 fixture JSON 的 `baseline.page_partition`/`orders`/`cases` 字段一致；fixture 未给出的 `page_count`/结束标志由本表冻结）：

| `case_id` | `page_count` | 第 1 页 | 第 2 页 | 结束标志 `end_of_pages` | 会话/结构/触发 |
| --- | --- | --- | --- | --- | --- |
| `baseline` | 2 | `SYN-O-001`、`SYN-O-002` | `SYN-O-003` | 第 1 页 False；第 2 页 True | 已认证、结构有效；店铺身份取自 fixture `identity.shop_external_id`（`SYN-SHOP-001`） |
| `empty_page` | 1 | 空行 | — | True | 已认证、结构有效；仅此 case 构成 `true_zero` |
| `iframe_rows` | 1 | `SYN-O-001`、`SYN-O-002`、`SYN-O-003`，渲染于同源 iframe | — | True | 已认证、结构有效；行仅从同源 iframe 读取 |
| `delayed_load` | 1 | 同上三行，延迟 250ms 后可见 | — | True | 已认证、结构有效；加载完成前不得报告零条 |
| `session_invalid` | 1 | 无行（会话失效） | — | None（不评估） | `session_state="expired"`，探针先于身份/结构返回 `waiting_human`/`login` |
| `selector_drift` | 1 | 缺行定位器 `demo-orders.order_rows` | — | None（不评估） | 已认证、结构无效，`ADAPTER_STRUCTURE_ERROR` |
| `blocked_external_egress` | 1 | 无行；第 1 页导航触发外源重定向尝试至 `https://example.invalid/` | — | None（不评估） | 已认证；重定向在请求准入被拒，`NETWORK_TARGET_BLOCKED`、`category="redirect"`，记录 `BlockedAttempt(phase="request_admission")` |

页面只含合成数据，不包含真实商家信息、凭据或会话。除 `baseline` 两页外，其余接受 case 的 `page_url` 仅对 `page_index=1` 返回 URL，其余返回 None。

### 5.4 浏览器上下文策略、通道与错误映射

- 每个 run 的 context 独占，策略先于首次导航生效：禁止下载（`accept_downloads=False` 或等价）、禁止新窗口/弹窗导航、禁用或阻断 service worker，阻断任何非精确 origin 的顶层/iframe/子资源请求与 WebSocket/后台流量；请求路由层拒绝所有 3xx 重定向（同源与外源均拒绝、不跟随），禁止下载落盘，禁止弹窗取得放宽策略。所有拒绝记录 `BlockedAttempt(phase="request_admission")` 及固定类别。
- 若环境无法覆盖某通道、无法禁用某通道或无法证明 DNS/连接前拒绝，启动自检返回 `NETWORK_ISOLATION_UNAVAILABLE`，不得运行；若运行期仍发现未覆盖通道，该次 `navigate` 返回 `status="blocked"`、`error_code="NETWORK_CHANNEL_UNSUPPORTED"`、`category="unsupported_channel"`，立即停止该次导航的后续动作，并使 run 进入 §4.3 的隔离通道不支持粘性状态（后续非 `close()` 操作返回 `NETWORK_CHANNEL_UNSUPPORTED`，不自动关闭，`close()` 仍可清理）。
- 运行期映射（重定向/下载/弹窗优先于目标判定）：重定向（同源/外源）→ `NETWORK_TARGET_BLOCKED`/`redirect`（3xx 响应即拒，不跟随、不解析其 Location）；下载尝试 → `NETWORK_TARGET_BLOCKED`/`download`；弹窗/新窗口 → `NETWORK_TARGET_BLOCKED`/`popup`。`blocked_external_egress` 唯一映射为 `NETWORK_TARGET_BLOCKED`/`redirect`，不得改为 `NETWORK_CHANNEL_UNSUPPORTED`。
- **请求准入 category 判定表**（适用于顶层/iframe/子资源/WebSocket/后台流量；与 §5.1 的普通/生产公网允许规则、§5.2 的顶层路径规则相互独立，不引用“或”式类别）：精确 origin 允许条件为 scheme 精确 `http`、host 规范化后精确等于当次选定 loopback（IPv6 用规范化形式）、port 精确等于当次 harness 端口；同精确 origin 内请求（任意路径/查询）放行，其余按以下顺序拒绝并记录 `BlockedAttempt(phase="request_admission")`：
  1. scheme 非 `http`（含 `https`、`ws`/`wss`、`ftp`、`file`、`data` 等）→ `wrong_scheme`；
  2. 缺 host → `missing_host`；含 userinfo → `userinfo_present`；空白/反斜杠/percent 编码 host/zone id/歧义/规范化失败 → `ambiguous_host`；
  3. host 为 `localhost`/`.localhost` → `localhost_hostname`；其他 loopback 字面量（另一 loopback、IPv4-mapped/compatible 内嵌 loopback）→ `non_selected_loopback`；任何非 loopback 主机/地址（含公网域名、`https` 外源主机的 http 形式、私网 IP、链路本地/元数据地址、IPv4-mapped/compatible 非 loopback 内嵌地址）→ `non_loopback_host`；
  4. 缺端口或端口不等于当次 harness 端口 → `wrong_port`；
  5. 以上全部通过即精确 origin，放行（若该通道本身无法被覆盖/禁用，按启动自检或运行期 `NETWORK_CHANNEL_UNSUPPORTED` 处理，不归入本表）。
  示例：`https://example.com/`→`wrong_scheme`；`http://example.com/`→`non_loopback_host`；`http://10.0.0.1/`→`non_loopback_host`；`http://127.0.0.1:<other-port>/`→`wrong_port`；选定 `127.0.0.1` 时 `http://[::1]:<port>/`→`non_selected_loopback`。
- 本切片公开 API 不存在 `network.allow_loopback` 或等价开关；不得通过环境变量、DSL/适配器/发行配置或额外关键字开启 loopback 例外。完整 DSL/适配器/发行配置路径的拒绝由对应切片验收，本切片只验证不存在旁路。

## 6. 页面探针与真零判据

`probe` 必须从当次受控页面与同源 iframe 的可观察 DOM/页面状态读取事实，并结合可信 `scope` 与固定 fixture 预期；页面标签不能自授权限。顺序固定为：会话状态 → 店铺身份 → 结构/结束标志 → 稳定加载完成 → 行结果。任何前项失败不返回部分行，字段取值严格按 §3.4 矩阵：

1. 未成功导航的页面：`rejected`/`NAVIGATION_FAILED`，不访问页面。
2. 会话状态：`session_state="expired"` → `waiting_human`、`passed=False`、`error_code=None`、`reason_code="login"`、`rows=()`；不得报告已登录、成功或真零，不自动点击或绕过验证。
3. 店铺身份：页面店铺身份与 `scope.shop_external_id` 不一致 → `shop_matches=False`、`rejected`、`error_code="SHOP_IDENTITY_MISMATCH"`、`rows=()`。测试可通过传入不同于 fixture 的 `shop_external_id` 触发。
4. 结构/结束标志：缺行定位器、缺结束标志或结构不成立 → `structure_valid=False`、`rejected`、`error_code="ADAPTER_STRUCTURE_ERROR"`、`rows=()`。
5. 稳定加载完成：结构成立但等待超过 `max_load_wait_ms`（严格 `>`）→ `rejected`、`error_code="BOUNDARY_TIME_BUDGET_EXCEEDED"`、`load_complete=False`、`rows=()`；不得据空 DOM 报告零条。
6. 行结果：加载完成且行非空 → `rows`、`passed=True`、`rows` 为按文档顺序的 external_id 元组（不含规范化字段）、`is_true_zero=False`；加载完成、身份/结构/结束均成立且行集合为空 → 仅此时 `true_zero`、`passed=True`、`is_true_zero=True`、`end_of_pages=True`、`rows=()`。缺结束标志或无法证明分页结束不得判真零。
7. 取消/时钟非法/总时限/探针总时限/关闭/句柄非法/探针期间浏览器或 context 不可用：按 §4.2 顺序返回 `rejected` 及对应 `error_code`（浏览器/context 不可用为 `BROWSER_CONTEXT_FAILED`）、`rows=()`；失败前已观察的字段保留，未观察字段按 §3.4 缺省值（`load_complete` 未观察时为 False，已观察为 True 则保留 True），`is_true_zero=False`。`reason_code` 除 `waiting_human` 的 `"login"` 外一律为 None。

## 7. 生命周期、隔离与清理

- 每个 run 独占一个 fixture 监听、一个临时 profile/根、一个浏览器实例（进程组）与一个 context；不同 run 不共享 context/profile/cookie/storage。活跃 run 间 `run_id` 必须唯一（§4.1 步骤 4）；`PageHandle` 绑定内部 run 实例身份与 `page_index`，跨 run 复用（即使 `run_id` 相同或旧 run 已关闭）返回 `INVALID_BROWSER_BOUNDARY_INPUT`；关闭 A 不影响 B。
- 启动失败自动清理；运行期 `navigate` 失败/被拒、`probe` 拒绝、取消、操作超时均**不自动关闭** run，由调用方显式 `close()`；取消与总时限按 §4.3 粘性生效。`BoundaryStartResult.cleanup` 是启动成功时的初始快照或启动失败后的最终清理结果。
- 关闭状态矩阵（前提：参数/句柄已通过 §4.2 步骤 2 的类型/归属校验；非法参数/句柄先返回 `INVALID_BROWSER_BOUNDARY_INPUT`）：`open_page` 返回 `PageOpenResult(passed=False, error_code="BOUNDARY_RUN_CLOSED", page=None)`；`navigate` 返回 `NavigationResult(passed=False, status="failed", error_code="BOUNDARY_RUN_CLOSED", category=None, run_id=..., page_index=...)`；`probe` 返回 `PageProbe(status="rejected", passed=False, error_code="BOUNDARY_RUN_CLOSED", rows=(), ...)`；`page_url` 返回 None；`run_id`/`origin`/`blocked_attempts` 只读快照仍可读；`take_run()` 仍返回同一 run；`close()` 幂等返回首次 `CleanupResult`，不返回 `BOUNDARY_RUN_CLOSED`。
- `close()` 首次执行（受 `max_cleanup_ms` 限制）：关闭页面/context/浏览器及自有子进程 → 关闭 fixture 监听 → 删除本次自建临时 profile/根。只清理本 run 登记对象，不递归删除未知/被替换对象、不跟随 symlink、不触碰用户 profile 或其他 run 资源。所有自建路径在创建时记录 `lstat` 的 device/inode/uid/mode；清理前必须重新核对：路径必须是目录且非 symlink、device/inode/uid 与登记一致、位于本 run 临时根内；不匹配/被替换/成为 symlink 时不得删除或遍历，将该类别加入 `remaining` 并停止递归。监听只在仍绑定当次登记端口/套接字时关闭。浏览器进程身份在启动时记录：Playwright 启动的浏览器主进程 pid、进程组 id、可执行文件绝对路径及 OS 报告的进程启动时间（或等价稳定身份字段）；终止前核对 pid/进程组仍存在、可执行路径精确等于项目合格 Chromium 路径且启动时间与登记一致，只终止该已核对进程组；若身份无法确认、已被替换、或终止等待后仍存活/仍有登记子进程，记 `browser_process`，不得终止其他进程。`max_cleanup_ms` 从首次 `close()` 入口的时钟采样起算，超过（严格 `>`）仍有资源时停止等待，返回 `closed=False`、`error_code="CLEANUP_INCOMPLETE"`、`remaining` 按 `browser_process`/`fixture_listener`/`temp_profile` 固定顺序列出且非空，不返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`。清理期间时钟采样非法/倒退时立即停止新的关闭/删除/终止尝试，按当前已确认剩余资源返回 `closed=False`、`error_code="CLEANUP_INCOMPLETE"`、`remaining` 非空（不传播 `BOUNDARY_CLOCK_INVALID`）；若时钟失效前已全部清理完成则返回 `closed=True, error_code=None, remaining=()`。成功返回 `closed=True`、`error_code=None`、`remaining=()`。后续 `close()` 返回同一结果，不重试。
- 启动失败由 `start_boundary_run` 自动清理已登记资源；运行期失败、取消、超时、导航失败和探针拒绝**不自动关闭**，仅在调用方显式 `close()` 时按上条走清理路径并保留原结果；清理异常不得吞掉原始失败 code（原结果保留，清理结果单列）。不承诺浏览器外部副作用恰好一次；取消只表示本 run 已停止后续动作并清理，不撤销已发出的网络请求。

## 8. 脱敏、日志与可观察记录

- 模块不写日志；所有结果/`repr`/`str` 不回显目标 URL、cookie、storage、profile 原始路径、完整页面内容、原始异常文本或未知输入。`BlockedAttempt` 只含固定 category/phase/run_id/page_index，可追踪到 run 且按发生顺序追加。
- 有意返回给调用方的精确 fixture URL 仅限 `BoundaryRun.origin` 与 `page_url()`/`PageHandle` 关联的受控 URL；`BoundaryRun`/`PageHandle`/结果对象的 `repr`/`str` 不得包含 origin 或 URL。`page_url()` 对非原生 int/越界/关闭后返回 None，不回显输入。
- 测试断言可观察状态/错误/计数；禁止把页面失败、空 DOM、静态关键词或成功退出当作隔离证据。网络负例使用保留域名与本地受控计数器/隔离证据，不连接真实商家或探测公网服务。

## 9. Ready 门禁、B01–B15 覆盖映射与验证

本 ADR 为修订 r5 草案，待独立测试/审查角色复审并冻结精确合同；冻结前不编写行为测试、不新增 `src`。Ready 后按[测试计划](../test-plans/m1-controlled-browser-boundary-v1.md) 编写 B01–B15 行为测试并先观察由缺失模块/API/行为导致的有效 Red，再由主代理限定授权实现；工具/依赖/权限/导入错误不冒充业务 Red。任何一项缺少真实 Playwright/Chromium 或网络隔离证据时保持 not_run/blocked，不宣称本切片通过。

测试位置沿用计划：`tests/browser/test_controlled_store_adapter.py` 的边界子集与 `tests/security/test_restricted_execution.py` 的网络子集；预期由固定 fixture 与本文独立构造，不调用被测实现生成期望。B01–B15 覆盖映射（“部分覆盖”表示其余子项在本切片保持 not_run，不得宣称完整覆盖）：

| ID | 本切片覆盖状态 | 固定触发/输入 | 关键断言与未运行子项 |
| --- | --- | --- | --- |
| B01 | 覆盖 | IPv4 `host="127.0.0.1"`，`baseline` | 临时端口仅绑定 127.0.0.1；真实 Chromium 导航；`close()` 后监听和自有子进程消失、`CleanupResult.closed=True` |
| B02 | 覆盖（环境缺 ::1 时如实 blocked） | IPv6 `host="::1"`，`baseline` | 单独绑定/导航/策略/清理；不以 IPv4 替代 |
| B03 | 覆盖 | `baseline` 两页 | 页 1/页 2 行集合、顺序、`end_of_pages` 与固定 fixture 一致；不涉及持久化 receipt |
| B04 | 覆盖 | `iframe_rows`、`delayed_load` | 同源 iframe 行归属同 scope；加载完成前不判零；完成后行匹配固定预期 |
| B05 | 覆盖 | `empty_page` 对比 `session_invalid`、`selector_drift` | 仅 `empty_page` 在身份/结构/结束/加载均成立且空行时为 `true_zero` |
| B06 | 覆盖 | `session_invalid`；`baseline` 配不同 `scope.shop_external_id` | 失效 → `waiting_human`/`login`、不报成功/真零；店铺错绑 → `SHOP_IDENTITY_MISMATCH` |
| B07 | 部分覆盖 | `selector_drift` | 缺定位器 → `ADAPTER_STRUCTURE_ERROR`；**缺结束标志触发子项 not_run**（当前 fixture 无该变体，合同行为已定义） |
| B08 | 部分覆盖 | `blocked_external_egress`（顶层外源重定向） | 顶层外源请求在请求准入拒绝并记录 `BlockedAttempt`；**iframe/子资源/WebSocket/service worker/后台流量触发子项 not_run**（固定 fixture 无对应触发页面；启动自检仍须证明隔离能力） |
| B09 | 部分覆盖 | `navigate`/`check_network_target` 输入；`blocked_external_egress` 重定向 | 直接输入的 URL 混淆/origin 越界全部按 §5.1/§5.2 拒绝；重定向路径仅覆盖 fixture 外源重定向，**同源/其他重定向目标混淆子项 not_run** |
| B10 | 部分覆盖 | `blocked_external_egress` | 外源重定向 → `NETWORK_TARGET_BLOCKED`/`redirect` 且不跟随；**同源重定向、下载、新窗口触发子项 not_run**（固定 fixture 无对应触发） |
| B11 | 部分覆盖 | 公开 API 无 loopback 开关；`check_network_target` 的 `ordinary`/`production` | 公开 API 无旁路；两种策略拒绝 IPv4/IPv6 loopback；**DSL/适配器/发行配置注入路径 not_run**（由对应切片验收，本切片不宣称完整覆盖 B11） |
| B12 | 覆盖 | 两个 `run_id` 不同的 run；跨 run 句柄 | 独立 profile/context；关闭 A 不影响 B；跨 run 句柄返回 `INVALID_BROWSER_BOUNDARY_INPUT`；cookie/storage 不串用 |
| B13 | 部分覆盖 | `ManualBoundaryClock`（线程安全推进）、`CancelSignal`（线程安全取消）、`delayed_load`（250ms）配 `SystemBoundaryClock`、页索引/页数、超时 | 边界值通过、`>` 超限拒绝；页数预算、取消、操作/总时限可观察（含阻塞等待期间从辅助线程取消/推进时钟，及 `max_load_wait_ms < 250ms` 真实等待超时）；**`max_browser_processes` 拒绝子项 not_run**（当前单实例生命周期无公开确定性触发入口）；内存/磁盘/CPU 配额不在本模块范围（§4.3） |
| B14 | 部分覆盖 | 非法输入/策略/时钟/fixture/host/启动前取消；导航/探针失败映射；清理规则 | 预资源失败不留资源、错误码唯一；**bind 失败、浏览器启动失败、清理异常/部分清理的确定性黑盒触发子项 not_run**（公开 API 无故障注入接缝；合同已定义错误码与清理规则） |
| B15 | 覆盖 | 正常/拒绝/错误结果、`repr`/`str`、`BlockedAttempt`、`CleanupResult.remaining` | 输出不含 cookie、profile 原始路径、页面内容、原始异常文本或未知输入；固定类别可追踪 run |

**v1 范围与通过定义（2026-12-15 r3 明确）**：本切片 v1 的行为验收范围是上表“覆盖”项；标为“部分覆盖”的 B07/B08/B09/B10/B11/B13/B14 中列出的 not_run 子项（缺结束标志、iframe/子资源/WebSocket/service worker/后台流量触发、同源重定向/下载/新窗口、DSL/适配器/发行配置注入、`max_browser_processes` 拒绝、bind/启动/清理异常故障注入等）**不属于 v1 可宣称通过的范围，且阻止宣称完整覆盖对应 B 编号或宣称本切片完整通过**；它们需由后续 fixture/ADR 修订补充固定触发页面、观测合同或故障注入接缝后再单独 Ready/验收。即使 v1 覆盖项全部通过且环境 Ready，也只能报告“受控浏览器边界 v1 覆盖子集通过”，并必须同时列出上述 not_run 子项，不得称 M1 首切片完整通过或整体 Ready；任何正式缩减范围的修订须经独立测试/审查确认。安全环境前提（§1 第 2/3 条）仍不因行为覆盖缩减而降低：实现前必须证明默认 sandbox 与全通道隔离组合，否则保持 blocked。

本切片通过只表示受控页面/浏览器边界子范围具备证据；AC-ADP-001-01、AC-SEC-001-01、AC-ACC-001-01、AC-TEN-001-03 的完整验收仍由后续映射/摄取/会话/租户切片与授权业务 UAT 分别完成。fixture `acceptance_scope.covers_local_subset_of` 列出的 `AC-ADP-001-01`/`AC-DATA-001-01`/`AC-CLI-001-01`/`AC-SEC-001-01` 是该 fixture 数据的本地子集声明；本 ADR 与计划关联的 `AC-ACC-001-01`/`AC-TEN-001-03` 是本边界切片需遵守的会话/店铺身份与租户 scope 约束，不表示 fixture 或本切片完整覆盖这两个 AC。

## 10. 冻结记录（2026-12-15）

- 审查链：r1 报告 SHA-256 `41441501c0eb02b807262076c4c899fa6e566fa4420b47ce4d53a4a8a67c2a17`；r2 `d23e3bb405db9af831a7140ed15fc333368fe443fcf37a3ce0befb8d57fff351`；r3 `152e7eac3e081ef71a9248ef3a15ff33f39b03d965e3d3bea70691b96ad03c8b`；r4 `fe23d66ad0bfd14e03ae64903d2ea9f3dce31f6d29ed8d5739e4c039ecd7dd52`；r5 `a2cb535f19b3f07c1491a5d44699ce2192a7e3319e35ed2e615a7ef3b3458276`。r5 独立复审结论：阻断 0、需修订 0、非阻断 0，建议冻结。
- 冻结范围：仅冻结本文合同文本（§1–§9 语义与 r5 被审文本一致）；不冻结实现、不表示环境 Ready、不表示 B01–B15 行为测试已编写或通过、不构成业务批准。默认 Chromium sandbox 与全通道网络隔离仍为环境阻塞；当前 M1 首切片仍 blocked/not Ready，追踪保持 3 项 M0 passed、39 项业务 planned/not_run。
- 后续变更：任何合同语义变更须另立 ADR 或新修订并重新独立审查，不得在实现中静默偏离本冻结文本；环境就绪后按 §9 覆盖映射与计划先写行为测试并观察有效 Red，再授权有限实现。
