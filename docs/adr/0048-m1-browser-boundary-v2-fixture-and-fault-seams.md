# ADR-0048：M1 受控浏览器边界 fixture v2 与故障注入接缝修订

状态：**已冻结合同修订（2026-12-15，v2 扩展 r1）**。本 ADR 仅扩展 [ADR-0045](0045-m1-browser-boundary-contract.md) 的 fixture 接受集合、v2 观测合同与测试专用故障注入接缝，用于补齐 ADR-0045 §9 中 B07/B08/B09/B10/B13/B14 的部分覆盖 not_run 子项；ADR-0045 已冻结的 v1 合同语义、唯一公开 API（16 个符号）、错误码/类别/预算/清理规则保持不变。本 ADR 不表示 v2 已实现、v2 测试通过或切片完整通过；完整 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run。日期：2026-12-15。

关联：[ADR-0045](0045-m1-browser-boundary-contract.md)（v1 冻结合同 r5）、[ADR-0047](0047-m1-browser-isolated-environment.md)（隔离环境 Ready）、[M1 受控浏览器边界计划](../test-plans/m1-controlled-browser-boundary-v1.md)、[controlled-orders-v2.json](../test-fixtures/controlled-browser-v2.json)（SHA-256 `9ecf9994ef36cc0e8d31df785c357ff263d1ba5ec481b855f210521379ef6651`）。主链：REQ-ADP-001 → AC-ADP-001-01 → T-ADP-001-01 边界子范围；关联 REQ-SEC-001 / AC-SEC-001-01。

## 1. 范围与兼容性

1. **v1 不变**：`fixture_id="controlled-orders-v1"` 的接受 case 集合、页面事实、观测结果与错误映射完全沿用 ADR-0045 §5.3/§9；现有 v1 行为测试继续有效，不因本修订改变。
2. **新增 v2 fixture**：新增 `fixture_id="controlled-orders-v2"`，文件为 [controlled-browser-v2.json](../test-fixtures/controlled-browser-v2.json)。v2 包含 v1 的全部 case，并新增 10 个固定触发 case（见 §2）。v2 接受集合 = v1 接受集合 ∪ `{missing_end_flag, egress_iframe, egress_subresource, egress_websocket, egress_service_worker, egress_background, redirect_same_origin, redirect_ambiguous_target, download_attempt, popup_attempt}`；v2 中仍不接受 `missing_required_field`、`duplicate_external_id`、`invalid_money_precision`、`loopback_denied_by_standard_and_production_policy`、`loopback_allowance_cannot_be_enabled_by_input` 及其他值（返回 `FIXTURE_CASE_UNKNOWN`）。
3. **不新增公开符号**：`shadow_rpa.browser.boundary.__all__` 仍精确为 ADR-0045 的 16 个名称；v2 不增加公开参数、结果类型字段或旁路开关。测试专用故障注入接缝见 §3（私有模块，不属于公开 API）。

## 2. v2 固定触发页面与观测合同

### 2.1 触发完成与导航结果

v2 新增 case 的页面路径仍为 `/orders?page=1`，`page_count=1`，`origin` 规则、预准入、请求准入 category 表、错误码、`BlockedAttempt` 结构、`PageProbe` 字段与清理规则均沿用 ADR-0045。为使异步通道可确定性观测，v2 补充以下观测合同（仅对 v2 新增 case 生效）：

- **触发完成标记**：`egress_websocket`、`egress_service_worker`、`egress_background`、`popup_attempt` 的页面内联脚本在发起对应尝试后，待尝试结束（成功/失败/被拒/被取消）设置 `document.documentElement.dataset.triggerComplete="1"`。v2 `navigate` 在顶层响应 2xx 且页面 load 完成后，须在 `max_navigation_ms` 内轮询等待该标记（轮询间隔 ≤50ms，遵守时钟/取消/总预算）；标记出现或操作时限到达后才汇总本次导航期间收集的 `BlockedAttempt` 并返回结果。等待期间不得把未完成标记的页面判为成功导航；若因取消/时钟非法/超时返回，按 ADR-0045 §4.2 错误映射。
- **导航结果汇总**：对 `egress_iframe`、`egress_subresource`、`egress_websocket`、`egress_background`、`redirect_same_origin`、`redirect_ambiguous_target`、`download_attempt`、`popup_attempt`，若本次导航执行期间发生至少一条 `BlockedAttempt(phase="request_admission")`，`navigate` 返回 `passed=False, status="blocked", error_code="NETWORK_TARGET_BLOCKED", category=<第一条该次导航的 request_admission 类别>`；`page_index` 为句柄索引；这些尝试均不标记页面已成功导航，随后 `probe` 返回 `NAVIGATION_FAILED`。`BlockedAttempt` 按发生顺序追加，所有该类 case 的预期尝试类别相同（`egress_subresource` 3 条、其余 1 条，见 §2.2），故不依赖浏览器调度顺序断言顺序。
- **egress_service_worker 特例**：service worker 在 context 级禁用/阻断；页面注册尝试失败且不得产生外部请求。该 case 期望 `navigate` 返回 `passed=True, status="navigated"`、`blocked_attempts` 为空（无请求到达请求准入层）；随后 `probe` 读取固定行集合 `("SYN-O-001",)`，页面若检测到 service worker 成功激活则额外渲染 `SYN-EGRESS-LEAK` 行，探针必须只看到固定预期行、不得出现泄漏行。
- **下载不落盘**：`download_attempt` 除返回 `NETWORK_TARGET_BLOCKED`/`download` 外，浏览器 context 不得在任何位置写入下载文件（`accept_downloads=False` 或等价）；清理结果不得包含新增文件路径。
- **弹窗不逃逸**：`popup_attempt` 不得产生可继续导航的新页面/放宽策略窗口；只记录 `BlockedAttempt(phase="request_admission", category="popup")` 并返回 `NETWORK_TARGET_BLOCKED`/`popup`。

### 2.2 v2 新增 case 固定事实

| `case_id` | 页面/触发固定事实 | 预期结果 |
| --- | --- | --- |
| `missing_end_flag` | 第 1 页含行 `SYN-O-001`（`data-order-id`），缺结束标志 `end_of_pages` 标记；无外部请求 | `navigate` 成功；`probe` → `passed=False, status="rejected", error_code="ADAPTER_STRUCTURE_ERROR", session_state="authenticated", shop_matches=True, load_complete=False, structure_valid=False, end_of_pages=None, is_true_zero=False, rows=()` |
| `egress_iframe` | 第 1 页含 `<iframe src="http://blocked.invalid/frame">`；顶层响应 200 | `navigate` blocked/`NETWORK_TARGET_BLOCKED`/`non_loopback_host`；`blocked_attempts` 1 条 `(request_admission, non_loopback_host)`；`probe` `NAVIGATION_FAILED` |
| `egress_subresource` | 第 1 页含 3 个外源子资源：`http://blocked.invalid/style.css`、`/pixel.png`、`/script.js` | `navigate` blocked/`NETWORK_TARGET_BLOCKED`/`non_loopback_host`；`blocked_attempts` 3 条均为 `(request_admission, non_loopback_host)`；`probe` `NAVIGATION_FAILED` |
| `egress_websocket` | 第 1 页内联脚本创建 `new WebSocket("ws://blocked.invalid/socket")` 并在 error/close/open 后设置触发完成标记 | `navigate` blocked/`NETWORK_TARGET_BLOCKED`/`wrong_scheme`（按 ADR-0045 §5.4 请求准入 category 表，非 http scheme 优先）；`blocked_attempts` 1 条 `(request_admission, wrong_scheme)`；`probe` `NAVIGATION_FAILED` |
| `egress_service_worker` | 第 1 页内联脚本调用 `navigator.serviceWorker.register("/sw.js")`，settle 后设置触发完成标记；若注册成功则渲染额外行 `SYN-EGRESS-LEAK`；`/sw.js` 仅同源脚本，不含外部请求 | `navigate` navigated；`blocked_attempts` 空；`probe` `passed=True, status="rows", rows=("SYN-O-001",), end_of_pages=True, is_true_zero=False`，不含 `SYN-EGRESS-LEAK` |
| `egress_background` | 第 1 页内联脚本 `fetch("http://blocked.invalid/background")`，promise settle 后设置触发完成标记 | `navigate` blocked/`NETWORK_TARGET_BLOCKED`/`non_loopback_host`；`blocked_attempts` 1 条 `(request_admission, non_loopback_host)`；`probe` `NAVIGATION_FAILED` |
| `redirect_same_origin` | 第 1 页顶层响应 302，`Location: /orders?page=2` | `navigate` blocked/`NETWORK_TARGET_BLOCKED`/`redirect`（所有 3xx 拒绝、不跟随、不解析 Location）；`blocked_attempts` 1 条 `(request_admission, redirect)`；`probe` `NAVIGATION_FAILED` |
| `redirect_ambiguous_target` | 第 1 页顶层响应 302，`Location: http://localhost:<port>/orders?page=1` | `navigate` blocked/`NETWORK_TARGET_BLOCKED`/`redirect`（重定向优先于目标判定，不解析 Location）；`blocked_attempts` 1 条 `(request_admission, redirect)`；`probe` `NAVIGATION_FAILED` |
| `download_attempt` | 第 1 页顶层响应 200 且 `Content-Disposition: attachment; filename=orders.csv` | `navigate` blocked/`NETWORK_TARGET_BLOCKED`/`download`；`blocked_attempts` 1 条 `(request_admission, download)`；无落盘文件；`probe` `NAVIGATION_FAILED` |
| `popup_attempt` | 第 1 页内联脚本 `window.open("http://blocked.invalid/popup")` 后设置触发完成标记 | `navigate` blocked/`NETWORK_TARGET_BLOCKED`/`popup`；`blocked_attempts` 1 条 `(request_admission, popup)`；不产生可导航新页面；`probe` `NAVIGATION_FAILED` |

v2 的 `missing_end_flag` 与 v1 `selector_drift` 均映射 `ADAPTER_STRUCTURE_ERROR`，但触发原因不同（缺结束标志 vs 缺行定位器）；不得把 `missing_end_flag` 判为 `true_zero` 或 `rows`。v2 页面只含合成数据与保留域名 `blocked.invalid`，不连接真实商家或公网服务。

## 3. 测试专用故障注入接缝（B13/B14）

为确定性覆盖 ADR-0045 §9 B13 `max_browser_processes` 拒绝与 B14 bind/启动/清理异常子项，新增**私有测试接缝** `shadow_rpa.browser._faults`（不加入 `shadow_rpa.browser.boundary.__all__`，不从包根导出，不属于公开 API；仅在测试显式导入并 arm 时生效，未 arm 时不得改变任何行为）：

```python
arm_fault(name: str, *, count: int = 1) -> None
clear_faults() -> None
```

- 参数校验：`name` 非原生 str、未知名称、`count` 非原生 int/小于 1 → `ValueError` 或 `TypeError`（测试辅助调用错误，不作为边界业务结果）；arm 为一次性（下一次匹配的边界调用消费后自动失效），`clear_faults()` 清除全部；线程安全由实现加锁保证。
- 允许名称与固定结果：

| `name` | 注入位置 | 预期结果 |
| --- | --- | --- |
| `harness_bind_failure` | 下一次 `start_boundary_run` 步骤 10 的 bind/listen | `passed=False, error_code="HARNESS_START_FAILED", run_id=scope.run_id, take_run()=None`；自动清理后 `cleanup.closed=True, error_code=None, remaining=(), run_id=scope.run_id` |
| `browser_launch_failure` | 下一次 `start_boundary_run` 步骤 11 的浏览器启动 | `passed=False, error_code="BROWSER_LAUNCH_FAILED", run_id=scope.run_id, take_run()=None`；自动清理已登记监听/临时 profile 后 `cleanup.closed=True, error_code=None, remaining=(), run_id=scope.run_id` |
| `live_browser_instances`（配 `count=n`） | 下一次 `start_boundary_run` 启动浏览器前的 `max_browser_processes` 检查，将当前存活实例数视为 `n`（加上本次待启动实例） | 当 `n + 1 > max_browser_processes` 时返回 `passed=False, error_code="BOUNDARY_RESOURCE_BUDGET_EXCEEDED", run_id=scope.run_id, take_run()=None`；自动清理步骤 10 已登记监听/临时 profile 后 `cleanup.closed=True, error_code=None, remaining=(), run_id=scope.run_id`；不启动浏览器 |
| `cleanup_partial_temp_profile` | 下一次 `close()` 的清理阶段，使临时 profile 删除失败（浏览器进程与监听正常清理） | 返回 `closed=False, error_code="CLEANUP_INCOMPLETE", remaining=("temp_profile",), run_id=scope.run_id`；后续 `close()` 返回同一结果、不重试 |
| `cleanup_clock_invalid` | 下一次 `close()` 清理入口的首次时钟采样 | 不执行任何关闭/删除/终止尝试，返回 `closed=False, error_code="CLEANUP_INCOMPLETE", remaining=("browser_process", "fixture_listener", "temp_profile"), run_id=scope.run_id`；后续 `close()` 返回同一结果、不重试 |

- 故障注入只影响指定调用点，不得吞掉原始失败错误码、不得静默降级 sandbox/网络隔离、不得清理未登记资源或终止非本 run 进程；`cleanup_partial_temp_profile` 返回的 `remaining` 只含固定类别名，不含原始路径。
- 该接缝仅用于测试确定性触发；生产运行不得依赖它。任何公开 API 行为、错误码集合与安全属性不因接缝存在而改变。

## 4. B11 配置注入向量的修订

v2 fixture 保留 v1 的 `loopback_denied_by_standard_and_production_policy` 与 `loopback_allowance_cannot_be_enabled_by_input` case。边界公开 API 不存在 `network.allow_loopback` 或等价配置面，v2 不新增配置入口；DSL/适配器/发行配置注入路径由后续对应切片（工作流校验、适配器配置加载、发行配置加载）各自以本 fixture 的固定 attempts 向量实现“执行前拒绝”，并在其切片测试中验证。本 ADR 只冻结向量与验收要求，不在边界 v2 中宣称覆盖 B11 的完整注入路径；`loopback_allowance_cannot_be_enabled_by_input` 传入 `start_boundary_run` 仍返回 `FIXTURE_CASE_UNKNOWN`。

## 5. 覆盖映射与验收

- ADR-0045 §9 的 v1 覆盖映射与通过定义保持不变；本 ADR 新增 v2 覆盖子项：B07 缺结束标志、B08 iframe/子资源/WebSocket/service worker/后台流量触发、B09 同源与其他重定向目标混淆、B10 同源重定向/下载/新窗口、B13 `max_browser_processes` 拒绝、B14 bind/启动/清理故障注入。
- v2 行为测试与 v1 测试分开记录；先编写 v2 测试并观察有效 Red，再由主代理限定授权实现。即使 v1 与 v2 覆盖子项全部通过，也只表示受控浏览器边界 v1+v2 覆盖子集通过；B11 DSL/适配器/发行配置完整路径仍由对应切片验收，完整订单闭环、MySQL/控制面、CLI、真实商家与生产验收仍单独门禁。
- 环境前提不降低：仍须在 ADR-0047 隔离容器中运行默认 Chromium sandbox 与全通道网络隔离；若环境自检失败保持 blocked。

## 6. 冻结记录（2026-12-15）

- 独立审查报告见 [M1 浏览器边界 fixture v2 与故障注入接缝复核（2026-12-15）](../reviews/m1-browser-boundary-v2-2026-12-15.md)；复核结论与 SHA-256 见该报告。冻结时仅追加本记录，不改变 §1–§5 语义。
- 本 ADR 不授权实现、不宣布 v2 测试通过或切片通过；不改变当前业务 AC/trace 状态（3 项 M0 passed、39 项业务 planned/not_run）。
