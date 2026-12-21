# ADR-0045 独立审查报告：M1 受控浏览器边界实现合同草案

日期：2026-12-15

审查角色与独立性声明：本人以独立审查角色对 M1 首切片“受控浏览器边界”的 ADR-0045 合同文本进行复核，未参与该 ADR 的起草或实现。审查过程仅执行只读核对（读取指定文件、计算 SHA-256、检查相对链接、查看工作区状态），未读取 `.legacy/pre-rebuild/` 下任何内容，未修改任何既有文件，未运行安装、升级、删除、提交或发布命令，未编写或执行 B01–B15 行为测试，未实现代码。本报告不构成环境 Ready、网络隔离实测、行为 Red/Green、完整 AC 通过或业务批准。

## 被审查文件与关键输入 SHA-256

以下摘要均于 2026-12-15 以只读 `shasum -a 256` 计算：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0045-m1-browser-boundary-contract.md`（被审查草案） | `3b0f93e6de049a74c189fba1d7adff68e9dacd3e71050ea2774b9f83f8759995` |
| `docs/test-plans/m1-controlled-browser-boundary-v1.md` | `7a9af50291d3580d3a447b282190f34e37556238845e1c9e187c34a394e3a694` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `docs/adr/0046-m1-browser-dependency-and-sandbox-decision.md` | `ffd610976da72701c930a1ca2bd532f9d3191a20e7c132a3b63ecd98607ff0c8` |
| `docs/06-security.md` | `d580076d7f67e66018aaaa80d35efde109eb35ca68361f9fe7ef9fdeb03e8e18` |
| `docs/07-test-and-acceptance.md` | `d8e4a1da43a4c18ced44f80d818e780dfd3ac6435742ca837de83522f8fc9a13` |
| `docs/01-requirements.md` | `9d71add029dbc10a28020bf51bd4a5aac5f268db15123431d13ef1705016c2dc` |
| `docs/adr/0004-slice-readiness.md` | `c43e1ce1274b327da3f680733758407528a196150f2b455a1a5a77bfd11dad7d` |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `33cfedc621b301ad42e63965a195ef38aa9c7f805551f4924f95d196c397cfe0` |
| `docs/adr/0044-m0-trace-migration-and-technical-exit.md` | `af33629d397db19826593eaa1cdca95988eb7485550fecc9d715acc745e26cd3` |
| `docs/test-reports/m1-browser-environment-readiness-2026-12-15.md`（状态参照） | `4b1ae2058c40b6a940be4006ecd289e44a5270e73f32d7f9f5b3f775ccebc1a2` |
| `docs/project-status-and-estimates-2026-12-13.md`（状态参照） | `402cfba30d5f5ebdd7e22dc253fd917d9055c1d6ef148a40f338df7ab561e5d3` |

ADR-0045 的 8 个相对链接经只读解析均指向存在的文件。

## 逐项审查结果

### 1. 公开 API、数据类型、错误码/类别、首错、预算/时钟/取消接缝与所有权

**结论：未达到可冻结质量。** 总体结构（唯一模块、严格原生类型、无业务异常、固定错误码/类别、显式时钟与取消、run/handle 所有权）方向正确，但存在会直接影响实现和黑盒断言的矛盾与未定义行为：

- 公开符号范围自相矛盾：`docs/adr/0045-m1-browser-boundary-contract.md:20` 写“仅从模块 `shadow_rpa.browser.boundary` 导入以下公开符号”，随后代码块（`:22-30`）只列 `start_boundary_run` 与 `check_network_target`，但 `:32-54` 又定义了调用方必须构造/断言的 `BoundaryScope`、`BoundaryPolicy`、`SystemBoundaryClock`、`ManualBoundaryClock`、`CancelSignal`、`PageHandle` 及各结果类型，未明确这些类型的可导入性。
- 时钟错误返回机制冲突：`:39` 规定 `ManualBoundaryClock` 非法 `initial_ms`/`delta_ms` 或倒退“返回 `BOUNDARY_CLOCK_INVALID`”，但其方法签名为 `monotonic_ms() -> int`、`advance_ms(...) -> None`；`:44` 又规定除 Python 调用签名错误外所有业务拒绝都通过结果对象返回、不抛业务异常。构造或推进时没有结果对象可承载该错误码。
- 首错与关闭状态冲突：`:65` 写 `open_page` “run 已关闭或句柄/参数非法 `INVALID_BROWSER_BOUNDARY_INPUT`”，而 `:99` 写“关闭后所有操作 `BOUNDARY_RUN_CLOSED`”；同一行关于重复/越界页索引的表述也有歧义（“越界 1..`max_pages` 或重复 `BOUNDARY_PAGE_BUDGET_EXCEEDED`/`INVALID_BROWSER_BOUNDARY_INPUT`”），且 `page_index < 1` 未定义。`:65` 的“取消/超时先返回”与“先校验关闭/非法”顺序不清；`:66` 对 `navigate`/`probe` 则明确先校验归属/关闭，再检查取消与时限。
- 错误码映射未闭合：`:56` 列出 `HARNESS_START_FAILED`，但正文未把它映射到任何条件；`:62` 绑定临时端口、准备临时根/profile 失败没有明确错误码；`BROWSER_PROFILE_ISOLATION_FAILED` 仅出现在 `:62` 的失败列举中，隔离判定条件未定义；`:62` 的“环境隔离与项目浏览器资格自检（不满足 `NETWORK_ISOLATION_UNAVAILABLE`）”未区分项目浏览器/版本不合格与网络隔离不合格；`:82` 对非 2xx 响应、超时/取消时 `NavigationResult.status` 及错误码未定义；`:99` 的 `max_cleanup_ms` 超时结果与 `CLEANUP_INCOMPLETE`/`BOUNDARY_TIME_BUDGET_EXCEEDED` 的关系未定义。
- 结果字段状态矩阵不完整：`:48` 的 `BoundaryStartResult.cleanup` 在启动成功时取何值、失败时 `run_id` 取何值未定义；`:51` 与 `:86-94` 未完整规定 `PageProbe` 各分支的 `session_state`、`shop_matches`、`load_complete`、`structure_valid`、`end_of_pages`、`is_true_zero`、`reason_code` 输出值（例如 `waiting_human` 分支是否输出 `session_state="expired"`，`rows` 分支的 `end_of_pages`，`rejected` 分支的 `is_true_zero`/`end_of_pages`），也未定义在 `open_page` 后未 `navigate` 即 `probe`、或导航失败后 `probe` 的行为；`:54` 的 `NetworkTargetDecision` 在 `allowed=True` 时 `error_code`/`category` 未明确。
- 所有权依赖未声明的唯一性：`:98` 规定 `PageHandle` 绑定 `run_id` 与 `page_index`，跨 run 复用返回 `INVALID_BROWSER_BOUNDARY_INPUT`；`:36` 仅说 `run_id` 由测试运行器生成，未要求活跃 run 间 `run_id` 唯一，也未说明句柄绑定 run 实例身份而非仅公开字段。若两个 run 使用相同 `run_id`，按公开字段无法区分跨 run 句柄。`:42` 也未明确伪造 `PageHandle` 的构造拒绝方式。
- 预算边界与资源上限语义不清：`:67` 规定 `elapsed >= max_total_ms`（或对应单项预算）即超限；计划 `docs/test-plans/m1-controlled-browser-boundary-v1.md:47` 要求“边界值通过、超限拒绝”，等于预算上限时两边结论冲突。`:37`/`:65` 的 `max_browser_processes` 未说明按 OS 进程数还是浏览器实例/进程组计数、在何时检查以及由哪个调用返回 `BOUNDARY_RESOURCE_BUDGET_EXCEEDED`；Chromium 多进程树下 1..8 的口径需要明确。`:41`/`:65`/`:76` 的 `max_pages` 与 fixture `page_count` 的关系也未定义。

### 2. 是否完整覆盖 B01–B15 与四个关联 AC 的边界子范围

**结论：未完整覆盖；存在 fixture 触发用例与范围映射缺口，但未发现把完整 AC 误标通过。**

- 正面：`:3` 明确主链为 `AC-ADP-001-01` 的受控页面/浏览器边界子范围，并关联 `AC-SEC-001-01`、`AC-ACC-001-01`、`AC-TEN-001-03`；`:114` 明确本切片通过不代表四个完整 AC 通过，完整验收留给后续切片与授权业务 UAT。`:5`、`:110-112` 保持 B01–B15 planned/not_run、未写测试/未新增 `src` 的口径，与 `docs/07-test-and-acceptance.md:15`、`docs/adr/0044-m0-trace-migration-and-technical-exit.md:40`、`docs/test-reports/m1-browser-environment-readiness-2026-12-15.md:72-79` 一致。
- 缺口一（fixture 字段不符）：`:41`、`:76` 依赖 fixture 的 `page_count`，但 `docs/test-fixtures/controlled-browser-v1.json` 只有 `empty_page` 提供 `page_count: 1`（`:167`）；`baseline` 使用 `page_partition`（`:24-27`），`iframe_rows`（`:168`）、`delayed_load`（`:169`）、`session_invalid`（`:170`）、`selector_drift`（`:171`）、`blocked_external_egress`（`:175`）均无 `page_count` 字段。各 case 的页数、`page_url` 范围与结束标志没有可核对定义。
- 缺口二（fixture case 范围未冻结）：`:62` 以“`fixture_id`/`case_id` 是否属于固定 fixture”判断 `FIXTURE_CASE_UNKNOWN`，但 fixture 还包含 `missing_required_field`（`:172`）、`duplicate_external_id`（`:173`）、`invalid_money_precision`（`:174`）、`loopback_denied_by_standard_and_production_policy`（`:176-182`）、`loopback_allowance_cannot_be_enabled_by_input`（`:183-191`）等超出本切片页面边界的 case；ADR 未定义这些 case 被传入 `start_boundary_run` 时是拒绝（用何错误码）还是提供何种 harness。`baseline` 位于 fixture 顶层而非 `cases` 数组（`:23-27`），是否属于“case_id”也需明确。
- 缺口三（B08/B10 缺少确定性触发）：计划 B08（`docs/test-plans/m1-controlled-browser-boundary-v1.md:42`）要求顶层、iframe、子资源及后台通道对保留域名/地址的请求在 DNS/连接前被阻断并有独立计数/隔离证据；B10（`:44`）要求同源和外源重定向、下载、新窗口。ADR 固定 fixture 页面只定义 `blocked_external_egress` “触发外联重定向尝试”（`docs/adr/0045-m1-browser-boundary-contract.md:76`，对应 fixture `:175` 的外源 `https://example.invalid/` 重定向），未定义 iframe/子资源/WebSocket/service worker/后台流量、同源重定向、下载、弹窗的固定触发页面或可观测方式。仅靠合同文字无法由黑盒测试稳定构造 B08/B10 全部断言。
- 缺口四（B11 范围缩小）：计划 B11（`:45`）要求 DSL、适配器配置、发行配置注入 `network.allow_loopback` 均执行前拒绝；ADR `:64` 将这三条路径的完整拒绝留给对应切片，本切片只验证“不存在旁路”。这不构成安全放宽，但与 B11 的文字范围不一致，需在 ADR 或计划中明确 B11 在本切片为部分覆盖，不能宣称完整覆盖 B11。
- 缺口五（B14 故障注入不可观测）：计划 B14（`:48`）要求 bind 失败、浏览器启动失败、首次导航失败、超时、取消和清理异常各留结果，且清理只触及本 run 登记资源；ADR 公开 API 未提供故障注入接缝，也没有暴露临时根路径或可注入的失败点（`:20`、`:32` 禁止任意回调/第二构造入口，`:52`/`:105` 又禁止回显原始路径）。如何由黑盒测试确定性触发并观察这些失败未定义。
- 关联 AC 覆盖核对：`AC-ADP-001-01`（`docs/07-test-and-acceptance.md:189`）的边界子范围有对应（页面遍历、iframe、延迟加载、空页、会话失效、选择器漂移），但完整字段对账/映射不在本切片；`AC-SEC-001-01`（`:141`）覆盖本地网络边界/脱敏子集，未覆盖真实登录跨域与审计；`AC-ACC-001-01`（`:138`）仅覆盖本地合成会话/店铺探针，未覆盖持久会话恢复/撤销；`AC-TEN-001-03`（`:131`）仅覆盖可信 scope 与店铺身份核对，未覆盖规范模型/唯一键/持久化隔离。ADR `:114` 对此有明确限制，未发现越界宣称。

### 3. 安全边界

**结论：总体安全立场未放宽，且与 `docs/06-security.md` 方向一致；但地址/路径准入、类别判定和若干通道证据合同仍不完整。**

- 正面：`:14` 禁止 `--no-sandbox` 作为默认/回退/测试通过条件，与 `docs/06-security.md:105` 和 ADR-0046 `:17` 一致；`:15`、`:81` 要求选定并实测覆盖顶层/iframe/子资源/重定向/下载/新窗口/service worker/WebSocket/后台流量的网络隔离组合，无法证明 DNS/连接前拒绝即启动失败 `NETWORK_ISOLATION_UNAVAILABLE`，与安全规范 `:99-100`、计划 `:27` 一致；`:64` 禁止通过 `network.allow_loopback`、环境变量、DSL/适配器/发行配置或额外关键字开启 loopback 例外，公开 API 不设该开关，与安全规范 `:103` 一致；`:73-74` 对普通/生产策略拒绝 loopback/私网/链路本地/保留地址/IPv6 映射和 production 明文 HTTP，`:76` 要求仅绑定选定 loopback 临时端口、不监听 `0.0.0.0`/`::`、页面只含合成数据，`:105-106` 要求不回显 URL/路径/页面内容/异常文本、网络负例使用保留域名和本地计数，均与安全规范 `:98-103`、`:116`、`:119` 一致。
- 缺口一（路径准入）：`:80` 的 `navigate` 准入只检查 scheme、host、port，未限制路径/查询/片段，也未要求目标与 fixture 固定路径 `/orders?page=N`（`:76`）或 `PageHandle.page_index` 对应关系一致。精确 origin 内任意路径（或把 handle page_index=1 导航到第 2 页）是否允许、如何拒绝、是否产生 `BlockedAttempt` 均未定义。审查重点要求的“精确 origin/路径准入”未闭合。
- 缺口二（类别与首错）：`:73-74` 未定义 `check_network_target` 的 `allowed=True` 情形（如规范化后的公开 HTTPS/普通 HTTP 主机），也未定义重叠条件的固定类别优先级（例如 production 下 `http://localhost/` 是 `localhost_hostname`、`loopback_forbidden` 还是 `plain_http_forbidden`；`http://127.0.0.1/` 是 `loopback_forbidden` 还是 `plain_http_forbidden`）；`wrong_scheme`、`missing_host`、`localhost_hostname`、`non_loopback_host`、`wrong_port`、`non_selected_loopback` 等固定类别仅在 `:58` 列出，未逐项映射；`target` 非原生 str、长度 0/超过 2048、控制字符/空白/反斜杠等输入应返回 `INVALID_BROWSER_BOUNDARY_INPUT` 还是 `NETWORK_TARGET_BLOCKED` 及何种类别未定义。
- 缺口三（错误码二义）：`:82` 写“重定向/下载/弹窗/外联/未覆盖通道 `NETWORK_TARGET_BLOCKED` 或 `NETWORK_CHANNEL_UNSUPPORTED`”，未逐类绑定；fixture `blocked_external_egress`（`docs/test-fixtures/controlled-browser-v1.json:175`）明确期望 `NETWORK_TARGET_BLOCKED`，按现文可能被实现为 `NETWORK_CHANNEL_UNSUPPORTED`，需要精确映射。
- 缺口四（通道触发）：如第 2 节所述，安全规范要求的各通道阻断虽在合同原则中覆盖，但固定 fixture 未提供对应触发页面，B08/B10 的 DNS/连接前证据与通道观测合同缺少可执行载体。
- 未发现放宽性表述：未发现允许关闭沙箱、允许一般/生产策略访问 loopback、允许重定向跟随、允许下载落盘或允许由 DSL/发行配置启用测试例外的文字。`:64` 的“本切片只验证不存在旁路”是对范围的分担，不是放宽安全要求，但需与计划 B11 对齐。

### 4. 清理、隔离、资源预算、失败路径、幂等关闭与只清理自有资源

**结论：原则正确但不够精确，且部分失败路径与清理对象身份校验无法由黑盒测试验证。**

- 正面：`:98` 要求每 run 独占 fixture 监听、临时 profile/根、浏览器进程组和 context，不同 run 不共享 context/profile/cookie/storage，关闭 A 不影响 B；`:99` 要求首次关闭页面/context/浏览器及自有子进程→关闭监听→删除自建临时 profile/根，只清理本 run 登记对象、不递归删除未知/被替换对象、不跟随 symlink、不触碰用户 profile 或其他 run 资源，成功与失败 `CleanupResult` 形状明确，后续调用返回同一结果；`:100-101` 要求失败/超时/取消走清理路径、清理异常不吞原始错误码，并声明不承诺外部副作用恰好一次；与计划 `:23`、`:48` 及安全规范 `:105` 方向一致。
- 缺口一（关闭后操作范围）：`:99` “关闭后所有操作 `BOUNDARY_RUN_CLOSED`”与 `close()` 自身幂等返回同一 `CleanupResult`（`:99`）、`page_url` 返回 `str | None` 且无 `error_code`（`:41`）、`take_run()` 等接口存在表述冲突；需要列明关闭后的精确返回规则和例外。
- 缺口二（失败/取消是否自动关闭）：`:100` 说启动失败、超时、取消、导航失败和探针拒绝“均须走清理路径并保留结果”，`:101` 说取消“只表示本 run 已停止后续动作并清理”，但 `:99` 又把 `close()` 作为显式方法；未说明这些失败/取消是自动关闭 run 还是等待调用方 `close()`，以及随后调用返回 `BOUNDARY_RUN_CLOSED` 还是 `BOUNDARY_CANCELLED`。这会直接影响 B14 的断言与资源生命周期。
- 缺口三（自有对象身份校验）：`:99` 只写“不递归删除未知/被替换对象、不跟随 symlink”，未规定如何证明对象仍是本 run 登记对象（例如记录并核对 uid/device/inode、以受控目录句柄操作等）及检测到替换时的停止/遗留报告规则；计划 `:23` 要求“未知/替换对象停止递归并报告遗留”，需要可实现的判定标准。
- 缺口四（故障注入与清理异常可测试性）：如第 2 节所述，B14 要求的 bind 失败、启动失败、清理异常没有公开故障注入接缝或确定性环境触发方式；`:99` 的 `max_cleanup_ms` 超时后 `remaining` 如何填写、错误码是 `CLEANUP_INCOMPLETE` 还是 `BOUNDARY_TIME_BUDGET_EXCEEDED` 也未定义。
- 缺口五（资源预算）：`:37` 只有 `max_browser_processes` 作为资源上限，未定义计数口径/检查时机；安全规范 `:105` 提到的内存、磁盘等资源额度在本切片是否需要/如何声明未说明，计划 B13（`:47`）的“资源上限”与 `:37` 的对应关系需要明确。

### 5. 与 ADR-0046、M1 计划、安全规范、测试验收规范及当前 blocked/not Ready 口径的一致性

**结论：状态口径总体一致，未发现错误暗示环境 Ready、行为 Red 已发生或业务批准；局部错误码/资格表述需与 ADR-0046 对齐。**

- ADR-0045 `:5` 明确 ADR-0046 已固定 `playwright==1.66.0` 并安装 Chromium 1259，但默认 sandbox 在工具沙箱与宿主复核均失败（`Operation not permitted`）、网络隔离未实测、本 ADR 未冻结、切片保持 blocked；与 ADR-0046 `:56-59`、环境报告 `:72-79`、项目状态 `:13` 完全一致。
- ADR-0045 `:14`、`:62` 的 sandbox 失败处理与 ADR-0046 `:17` 的“不得静默降级，失败为 `BROWSER_LAUNCH_FAILED` 或 `NETWORK_ISOLATION_UNAVAILABLE`”方向一致；但 `:62` 把“项目浏览器资格自检”和“环境隔离”合并表述为 `NETWORK_ISOLATION_UNAVAILABLE`，需要明确依赖/版本/浏览器来源不合格应使用哪个错误码，避免把环境阻塞误分类为网络隔离问题。
- ADR-0045 `:110-112` 明确冻结前不编写行为测试、不新增 `src`，Ready 后先观察缺失模块/API/行为导致的有效 Red，工具/依赖/权限/导入错误不冒充业务 Red；与计划 `:57-59`、验收规范 `:15`、`:69-79`、ADR-0044 `:40` 一致。
- ADR-0045 未声称 B01–B15 已执行、未声称完整 AC 通过、未声称业务批准；`:114` 明确完整 AC 仍需后续切片与授权业务 UAT。未发现越界状态声明。

### 6. 文档内部引用、链接与行文事实

**结论：相对链接均有效；状态与版本事实准确；但 fixture 字段引用和 case 范围存在事实性缺口。**

- 8 个相对链接均指向存在的文件（`docs/test-plans/m1-controlled-browser-boundary-v1.md`、`docs/adr/0004-slice-readiness.md`、`docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md`、`docs/adr/0044-m0-trace-migration-and-technical-exit.md`、`docs/test-reports/m1-browser-environment-readiness-2026-12-15.md`、`docs/adr/0046-m1-browser-dependency-and-sandbox-decision.md`、`docs/test-fixtures/controlled-browser-v1.json`）。
- 需求/AC/T 标识与 `docs/traceability.csv` 中 `T-ADP-001-01`、`T-SEC-001-01`、`T-ACC-001-01`、`T-TEN-001-03` 对应一致；状态数字（3 项 M0 passed、39 项业务 planned/not_run）与当前文档口径一致。
- fixture 事实核对：baseline 两页及 `SYN-O-001`/`SYN-O-002`、`SYN-O-003` 分布与 fixture `:24-27` 一致；`empty_page`、`iframe_rows`、`delayed_load` 250ms、`session_invalid`/`login`、`selector_drift`/`ADAPTER_STRUCTURE_ERROR`、`blocked_external_egress` 的 `redirect_target` 与 fixture `:167-175` 一致。但 `page_count` 引用与 fixture 字段不符（见第 2 节缺口一），且 fixture 中未被 ADR 覆盖的 case 未定义处理（缺口二）；`blocked_external_egress` 的预期错误码与 ADR `:82` 的二义表述存在冲突风险。
- 行文小项：`:44`/`:105` 的“不回显目标 URL/路径”与 `BoundaryRun.origin`、`page_url` 按设计返回精确 fixture URL（`:41`）之间的边界需要说明；`:88-94` 的 `reason_code` 仅定义 `login`，其余分支取值未说明。

## 发现清单

### 阻断/需修订项（冻结前必须关闭或修订）

| 编号 | 级别 | 位置与证据 | 问题 | 修订要求 |
| --- | --- | --- | --- | --- |
| R-01 | 阻断 | `docs/adr/0045-m1-browser-boundary-contract.md:20-54` | 仅声明两个函数为公开导入符号，但 API 需要调用方导入并构造多个类型/结果类，公开导出范围矛盾 | 明确列出所有公开可导入类型、构造函数/方法及其所属模块，说明不增加包根导出；区分结果类型的可导入性与不可伪造构造 |
| R-02 | 阻断 | `docs/adr/0045-m1-browser-boundary-contract.md:39`、`:44` | `ManualBoundaryClock` 非法/倒退“返回 `BOUNDARY_CLOCK_INVALID`”与其 `int`/`None` 返回签名及“不抛业务异常、只通过结果对象返回”冲突 | 规定构造/推进非法时的确切行为（输入错误异常类型或粘性非法状态由哪个结果对象返回），并与 `SystemBoundaryClock` 倒退的观测方式统一 |
| R-03 | 阻断 | `docs/adr/0045-m1-browser-boundary-contract.md:65`、`:66`、`:99` | `open_page` 关闭态返回 `INVALID_BROWSER_BOUNDARY_INPUT` 与“关闭后所有操作 `BOUNDARY_RUN_CLOSED`”矛盾；重复/越界/取消/超时的首错优先级和 `<1` 页索引未定义 | 为 `open_page` 给出与 `navigate`/`probe` 一致的首错顺序表，消除关闭态冲突，明确非法索引、重复索引、超 `max_pages`、取消/超时的唯一错误码 |
| R-04 | 阻断 | `docs/adr/0045-m1-browser-boundary-contract.md:56`、`:62`、`:82`、`:99`；`docs/adr/0046-m1-browser-dependency-and-sandbox-decision.md:17-18` | 错误码映射未闭合：`HARNESS_START_FAILED` 未被使用；bind/临时根/profile 准备失败无码；`BROWSER_PROFILE_ISOLATION_FAILED` 条件不明；项目浏览器资格与网络隔离资格混为 `NETWORK_ISOLATION_UNAVAILABLE`；非 2xx、超时/取消的导航状态与错误码、清理超时码未定义 | 为启动每个阶段、bind/profile 隔离、资格自检、导航非 2xx、超时/取消、清理超时给出唯一错误码与 `status` 映射；与 ADR-0046 的 sandbox/网络隔离分类对齐 |
| R-05 | 阻断 | `docs/adr/0045-m1-browser-boundary-contract.md:48-54`、`:86-94` | 结果字段在各结果分支的取值矩阵缺失；成功启动的 `cleanup`、失败 `run_id`、`PageProbe` 各字段、`probe` 在未导航/导航失败页面上的行为未定义；`NetworkTargetDecision.allowed=True` 字段未定义 | 为 `BoundaryStartResult`、`NavigationResult`、`PageProbe`、`CleanupResult`、`NetworkTargetDecision` 增加完整字段—状态不变式表，并定义未导航/导航失败后的 `probe` 行为 |
| R-06 | 阻断 | `docs/adr/0045-m1-browser-boundary-contract.md:41`、`:62`、`:76`；`docs/test-fixtures/controlled-browser-v1.json:23-27`、`:167-191` | 依赖 fixture 的 `page_count` 但多数 case 无该字段；`baseline` 在顶层而非 `cases`；fixture 中超出本切片范围的 case 传入 `start_boundary_run` 时未定义拒绝或行为 | 明确每个 case 的页数/`page_url` 范围/结束标志来源；冻结本切片接受的 `case_id` 集合，并规定其余 fixture case 的拒绝错误码与 `baseline` 的归属 |
| R-07 | 阻断 | `docs/test-plans/m1-controlled-browser-boundary-v1.md:42`、`:44`；`docs/adr/0045-m1-browser-boundary-contract.md:76`、`:81-82`；`docs/test-fixtures/controlled-browser-v1.json:175` | B08 的 iframe/子资源/WebSocket/service worker/后台流量与 B10 的同源重定向/下载/弹窗缺少固定 fixture 触发页面和观测定义；现有 fixture 只有外源重定向 `blocked_external_egress` | 在固定 fixture 合同内定义各通道/行为的确定性触发与 `BlockedAttempt`/结果观测，或明确哪些 B08/B10 场景在本切片 not_run 并调整覆盖声明 |
| R-08 | 阻断 | `docs/adr/0045-m1-browser-boundary-contract.md:37`、`:41`、`:65`、`:67`；`docs/test-plans/m1-controlled-browser-boundary-v1.md:47` | `elapsed >= 预算` 与计划 B13“边界值通过、超限拒绝”冲突；`max_browser_processes` 计数口径/检查时机/返回调用不明；`max_pages` 与 fixture `page_count` 关系不明；`max_cleanup_ms` 超时语义不明 | 冻结各预算的包含/排除边界（统一 `>` 或 `>=` 并与计划一致）、计时起点与归属、进程计数口径与检查点、`max_pages` 与 `page_count` 关系、清理超时结果 |
| R-09 | 阻断 | `docs/adr/0045-m1-browser-boundary-contract.md:36`、`:42`、`:98` | 跨 run 句柄校验仅绑定公开 `run_id`/`page_index`，未要求活跃 `run_id` 唯一或绑定 run 实例身份；相同 `run_id` 下跨 run 句柄不可区分；伪造 `PageHandle` 的拒绝方式未定义 | 要求活跃 run 间 `run_id` 唯一，或规定句柄绑定内部 run 实例不可伪造令牌；明确伪造/复制句柄的拒绝错误码与测试断言 |
| R-10 | 阻断 | `docs/adr/0045-m1-browser-boundary-contract.md:73-74`、`:80`、`:82`；`docs/test-fixtures/controlled-browser-v1.json:175` | 路径准入缺失（仅校验 scheme/host/port，未限制 `/orders?page=N` 或 handle 页索引关系）；`check_network_target` 的允许情形、类别优先级、输入非法/长度/控制字符错误码未定义；`:82` 的错误码二义与 fixture 期望 `NETWORK_TARGET_BLOCKED` 冲突 | 增加精确路径/查询/页索引准入与拒绝规则；为 `check_network_target` 给出“输入校验→类别判定→首错”决策表；逐类绑定重定向/下载/弹窗/未覆盖通道的错误码与 `category`，确保 `blocked_external_egress` 唯一返回 `NETWORK_TARGET_BLOCKED` |
| R-11 | 阻断 | `docs/adr/0045-m1-browser-boundary-contract.md:99-101`、`:41`、`:52`、`:105`；`docs/test-plans/m1-controlled-browser-boundary-v1.md:23`、`:48` | 关闭后“所有操作 `BOUNDARY_RUN_CLOSED`”与 `close()` 幂等返回、`page_url` 无错误码冲突；失败/取消自动清理与显式 `close()` 生命周期不明；自有对象替换的身份校验标准缺失；B14 的 bind/启动/清理异常缺少确定性黑盒触发与观测方式 | 明确关闭后各方法返回矩阵；规定失败/取消是否自动关闭及后续调用优先级；规定自有对象身份核对（如 uid/device/inode 或目录句柄）与替换遗留报告；为 B14 定义故障注入接缝或明确可触发的环境条件与 not_run 条件 |
| R-12 | 需修订 | `docs/adr/0045-m1-browser-boundary-contract.md:64`、`:112`；`docs/test-plans/m1-controlled-browser-boundary-v1.md:45`、`:48-49` | `:64` 将 DSL/适配器/发行配置拒绝留给对应切片，与计划 B11 文字范围不一致；`:112` 为概括性“最少覆盖”清单，未形成 B01–B15 逐项映射（如 B06 店铺错绑、B08 全通道/DNS 前证据、B09 直接/重定向分别覆盖、B14 清理异常） | 增加 B01–B15 对照表，逐项标明本切片覆盖/部分覆盖/不覆盖及对应断言；明确 B11 三条配置路径在本切片不执行并避免宣称完整覆盖 B11 |

### 非阻断建议

| 编号 | 位置与证据 | 建议 |
| --- | --- | --- |
| N-01 | `docs/adr/0045-m1-browser-boundary-contract.md:41`、`:44`、`:105` | 澄清“不回显目标 URL/路径”与 `BoundaryRun.origin`、`page_url` 按设计返回精确 fixture URL 的关系，并说明 `BoundaryRun` 的 `repr`/`str` 是否可含 `origin` |
| N-02 | `docs/adr/0045-m1-browser-boundary-contract.md:51`、`:53`、`:88-94` | 列出 `reason_code` 的完整固定取值集合（非 `login` 分支明确为 `None` 或固定值）；说明 `BlockedAttempt` 的记录顺序、`request_admission` 各场景的 `category` 映射，以及 `page_url` 对非法类型输入的行为 |
| N-03 | `docs/adr/0045-m1-browser-boundary-contract.md:41-42`、`:48` | 明确 `take_run()` 在关闭后的行为、`BoundaryRun` 只读属性快照语义，以及 `PageHandle` 的相等/哈希和只读性在测试中的断言方式 |
| N-04 | `docs/test-fixtures/controlled-browser-v1.json:193-196`；`docs/test-plans/m1-controlled-browser-boundary-v1.md:9` | 说明 fixture `acceptance_scope.covers_local_subset_of` 未列 `AC-ACC-001-01`/`AC-TEN-001-03`，但计划与 ADR 将二者列为关联需求；补充关系说明，避免读者误以为 fixture 覆盖范围与关联范围不一致 |

## 最终结论

**不建议冻结 ADR-0045。** 该草案在安全立场、状态口径、完整 AC 边界限制和与 ADR-0046 的 blocked/not Ready 口径上总体正确，未发现放宽安全要求或错误宣称 Ready/行为 Red/业务批准的文字；但合同文本仍存在公开符号导出矛盾、时钟错误返回机制冲突、关闭态/首错/错误码映射未闭合、结果字段状态矩阵缺失、fixture `page_count`/case 范围不符、B08/B10 触发用例缺失、预算边界与资源上限语义冲突、跨 run 句柄身份依赖未声明唯一性、路径准入与类别判定未定义，以及清理生命周期/故障注入不可黑盒验证等实质问题。上述 R-01 至 R-11 阻断项以及 R-12 范围映射修订完成前，ADR-0045 不应视为可冻结的实现合同；冻结后仍需满足环境前提（尤其是默认 Chromium sandbox 与全通道网络隔离实测）才可能进入 Ready 与行为 Red。

## 本审查不覆盖的范围

- 不判断环境 Ready、Chromium 默认 sandbox 是否可在其他宿主/隔离环境启用，不验证 ADR-0046 的依赖安装或浏览器摘要；
- 不实测网络隔离、DNS/连接前拒绝、service worker/WebSocket/后台流量或任何浏览器通道行为；
- 不编写、不运行 B01–B15 行为测试，不判断行为 Red/Green，不运行现有测试套件；
- 不实现或修改 `src/`、`tests/`、`pyproject.toml`、`poetry.lock`、fixture、计划、安全规范、验收规范或任何既有 ADR；
- 不构成业务批准、真实平台/商家 UAT、生产放行或完整 AC-ADP-001-01、AC-SEC-001-01、AC-ACC-001-01、AC-TEN-001-03 的验收结论。
