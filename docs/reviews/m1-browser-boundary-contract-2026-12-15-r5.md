# ADR-0045 r5 独立复审报告：M1 受控浏览器边界实现合同

日期：2026-12-15

审查角色与独立性声明：本人以独立审查角色对修订后的 ADR-0045 r5 进行复审，未参与该 ADR 的起草或实现。审查仅执行只读核对（读取当前文件全文、计算 SHA-256、检查相对链接与追踪行），未读取 `.legacy/pre-rebuild/` 下任何内容，未修改任何既有文件（r1–r4 审查报告保持原字节），未运行安装、升级、删除、提交、发布或测试套件命令，未编写或执行 B01–B15 行为测试，未实现代码。本报告不构成环境 Ready、网络隔离实测、行为 Red/Green、完整 AC 通过或业务批准；建议冻结仅针对合同文本，不改变后续环境前提。

## 被审查修订文件与关键输入 SHA-256

以下摘要均于 2026-12-15 以只读 `shasum -a 256` 计算：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0045-m1-browser-boundary-contract.md`（r5 被审查文件） | `6c09dbc64dd71813e6db27a17ad76a674c4f8b832130daf26b89433d2d341e39` |
| `docs/test-plans/m1-controlled-browser-boundary-v1.md`（已同步 2026-12-15 说明） | `334d549a5e043cf3272508cca2f0549bea290111249c21bea3610ddac7f63914` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `docs/adr/0046-m1-browser-dependency-and-sandbox-decision.md` | `ffd610976da72701c930a1ca2bd532f9d3191a20e7c132a3b63ecd98607ff0c8` |
| `docs/06-security.md` | `d580076d7f67e66018aaaa80d35efde109eb35ca68361f9fe7ef9fdeb03e8e18` |
| `docs/07-test-and-acceptance.md` | `d8e4a1da43a4c18ced44f80d818e780dfd3ac6435742ca837de83522f8fc9a13` |
| `docs/01-requirements.md` | `9d71add029dbc10a28020bf51bd4a5aac5f268db15123431d13ef1705016c2dc` |
| `docs/adr/0004-slice-readiness.md` | `c43e1ce1274b327da3f680733758407528a196150f2b455a1a5a77bfd11dad7d` |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `33cfedc621b301ad42e63965a195ef38aa9c7f805551f4924f95d196c397cfe0` |
| `docs/adr/0044-m0-trace-migration-and-technical-exit.md` | `af33629d397db19826593eaa1cdca95988eb7485550fecc9d715acc745e26cd3` |
| `docs/reviews/m1-browser-boundary-contract-2026-12-15.md`（r1 报告，保持原字节） | `41441501c0eb02b807262076c4c899fa6e566fa4420b47ce4d53a4a8a67c2a17` |
| `docs/reviews/m1-browser-boundary-contract-2026-12-15-r2.md`（r2 报告，保持原字节） | `d23e3bb405db9af831a7140ed15fc333368fe443fcf37a3ce0befb8d57fff351` |
| `docs/reviews/m1-browser-boundary-contract-2026-12-15-r3.md`（r3 报告，保持原字节） | `152e7eac3e081ef71a9248ef3a15ff33f39b03d965e3d3bea70691b96ad03c8b` |
| `docs/reviews/m1-browser-boundary-contract-2026-12-15-r4.md`（r4 报告，保持原字节） | `fe23d66ad0bfd14e03ae64903d2ea9f3dce31f6d29ed8d5739e4c039ecd7dd52` |
| `docs/test-reports/m1-browser-environment-readiness-2026-12-15.md`（状态参照） | `4b1ae2058c40b6a940be4006ecd289e44a5270e73f32d7f9f5b3f775ccebc1a2` |
| `docs/project-status-and-estimates-2026-12-13.md`（状态参照） | `402cfba30d5f5ebdd7e22dc253fd917d9055c1d6ef148a40f338df7ab561e5d3` |

ADR-0045 r5 与测试计划的相对链接经只读解析均指向存在的文件（含新增的 r4 报告链接）；`docs/traceability.csv` 中 `T-TEN-001-03`、`T-ACC-001-01`、`T-SEC-001-01`、`T-ADP-001-01` 仍为 `planned,not_run`。

## Z-01、Z-02 逐项复核

| 编号 | 复核结论 | 证据与说明 |
| --- | --- | --- |
| Z-01 | 已关闭 | r5 `:99` 已在通用规则前加入例外：“除 §4.2 粘性 `NETWORK_CHANNEL_UNSUPPORTED` 的后续调用外，`status="blocked"` 必须同时追加一条对应 `BlockedAttempt`（`phase` 按 §5）”，并进一步明确“首次运行期发现未覆盖通道追加一条 `BlockedAttempt(phase="request_admission", category="unsupported_channel")`，粘性后续 `navigate` 返回 `blocked`/`NETWORK_CHANNEL_UNSUPPORTED` 但**不追加**新 `BlockedAttempt`”；`:95` 表也已更新为“运行期首次发现未覆盖通道或粘性 `NETWORK_CHANNEL_UNSUPPORTED` 后续调用时为 `NETWORK_CHANNEL_UNSUPPORTED`”。三处与 `:159` 的粘性结果映射、首次发现记录一条 `BlockedAttempt` 的规则完全一致，`BoundaryRun.blocked_attempts` 的精确断言不再有歧义。原阻断已消除。 |
| Z-02 | 已关闭 | r5 `:161` 的“在发起浏览器导航前即返回”括号清单已补入“粘性 `NETWORK_CHANNEL_UNSUPPORTED`”，明确该粘性返回不改变此前页面状态；与同句前半段“通过 §4.2 步骤 1–6 及目标输入校验/§5.2 预准入并实际发起浏览器导航执行后才更新页面状态”、`:159` 粘性映射及 `:165` 的 `probe` 前置规则一致。原建议已落实。 |

## 已关闭项回归核对

| 编号 | 回归结论 | 证据 |
| --- | --- | --- |
| R-01 | 未回退 | `:20-39` 仍精确列出 16 个 `__all__` 公开符号；`:51-53` 仍区分可构造的 `BoundaryScope`/`BoundaryPolicy` 与不可由调用方构造的结果类型/`BoundaryRun`/`PageHandle`。 |
| R-02 | 未回退 | `:53` 保留 `ManualBoundaryClock` 测试辅助参数错误例外；`:59` 保留 `SystemBoundaryClock` 采样校验与 `BOUNDARY_CLOCK_INVALID`；`:60` 保留 `ManualBoundaryClock` 的 `TypeError`/`ValueError` 规则及线程安全声明；`:137` 保留启动首采样错误映射。 |
| R-03 | 未回退 | `:145-165` 保留统一首错顺序、`open_page` 方法特定顺序与 `probe` 前置条件；`:161` 保留 `close()`/`page_url()` 例外及页面导航状态规则；`:255` 保留关闭状态矩阵及参数/句柄前提。 |
| R-04 | 未回退 | `:67` 保留 21 个固定错误码；`:95-97` 保留导航错误/状态映射（`:95` 已按 Z-01 同步粘性返回）；`:121`、`:256` 保留清理超时与清理期间时钟异常的 `CLEANUP_INCOMPLETE` 映射；`:137-143` 保留启动各阶段错误码；`:228` 保留运行期通道不支持错误映射。 |
| R-06 | 未回退 | `:209-223` 保留接受的 `case_id` 集合、`baseline` 顶层归属、其余 fixture case 的 `FIXTURE_CASE_UNKNOWN` 拒绝及所有 case 的页数/行/结束标志/触发事实，与 fixture `:23-27`、`:167-175` 一致；fixture 哈希未变。 |
| R-09 | 未回退 | `:57`、`:134` 保留活跃 run 间 `run_id` 唯一及冲突拒绝；`:63`、`:253` 保留 `PageHandle` 绑定内部 run 实例身份、跨 run 复用无效；`:52` 保留不可伪造构造。 |
| R-10 | 未回退 | `:184-205` 保留 `check_network_target` 决策顺序、`navigate` scheme/host/port/path/query/fragment/page_index 准入及 `wrong_path`/`wrong_page` 类别；`:230-236` 保留独立的请求准入 category 判定表；`:95`、`:229` 保留重定向/下载/弹窗/未支持通道及 `blocked_external_egress` 唯一映射。安全立场未放宽。 |
| R-12 | 未回退 | `:269-291` 保留 B01–B15 逐项覆盖映射、部分覆盖 not_run 子项与 v1 通过定义；计划 `:5` 已同步为 r5 草案说明并链接 r4 报告、`:61` 保留同一通过定义；`:291` 保留四个完整 AC 后续验收限制。 |
| X-01 | 未回退 | `:75-80` 的 `BoundaryStartResult` 分阶段 `run_id`/`cleanup` 表与 `:137-143` 一致；步骤 2–6 失败 `run_id=None`，步骤 7–9 失败 `run_id=scope.run_id`，步骤 10–12 失败保留原始错误码并附自动清理最终结果。 |
| X-02 | 未回退 | `:137` 固定步骤 7 的有效采样为 `run_start_ms`；`:142` 同时检查 `max_startup_ms` 与 `max_total_ms`（均严格 `>`）并统一返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`；`:171` 总预算说明一致。 |
| X-04 | 未回退 | `:289` 仍明确 v1 仅对“覆盖”项报告通过，部分覆盖 not_run 子项阻止宣称完整覆盖对应 B 编号或本切片完整通过，须后续 fixture/ADR 修订并单独 Ready/验收；安全环境前提不因覆盖缩减而降低。 |
| X-05 | 未回退 | `:114` 错误分支 `load_complete` 为“已观察值（未观察时 False）”；`:115` 保留探针期间浏览器崩溃/context 不可用行；`:117` 规定错误分支未观察字段取缺省值；`:249` 同步 `load_complete` 规则。 |
| X-06 | 未回退 | `:256` 保留清理期间时钟非法/倒退停止新关闭/删除/终止尝试并返回 `CLEANUP_INCOMPLETE`、浏览器进程身份登记与核对字段、仅终止已核对进程组、无法确认/被替换/仍存活记 `browser_process` 且不得终止其他进程，以及启动失败自动清理/运行期仅显式 `close()` 清理规则；`:257` 一致。 |
| X-07 | 未回退 | `:60` 保留 `ManualBoundaryClock` 线程安全；`:61` 保留 `CancelSignal` 线程安全及并发调用；`:173` 保留主线程阻塞等待时辅助线程取消/推进时钟、等待循环每不超过 50ms 检查，以及 `SystemBoundaryClock` 配合 `delayed_load`（250ms）与较小 `max_load_wait_ms` 的真实等待超时接缝。 |
| X-08 | 未回退 | `:176` 保留资源额度责任边界：本切片只声明页数、时间与浏览器实例数预算并禁止下载，进程内存/磁盘配额/CPU 限额/下载量上限由执行环境/部署隔离承担，不属于模块/API v1 范围，不宣称生产级资源隔离或生产安全证明。 |
| X-11 | 未回退 | `:155`、`:159`、`:228` 保留运行期未覆盖通道的粘性状态、不自动关闭、`close()` 仍可清理及结果映射；`:175` 的 `max_browser_processes` 说明未变。 |
| Y-01 | 未回退 | `:187` 保留域名/IPv4 与方括号 IPv6 字面量的分离规则及压缩小写规范化；`:188` 保留 IPv4-mapped/compatible/6to4/Teredo/NAT64 分类；`:198-199` 的 `navigate` 规则与固定向量未变。 |
| Y-02 | 未回退 | `:117` 保留“`end_of_pages` 在 `rows`/`true_zero`、加载超时或任一错误分支失败前已观察到时可为布尔，否则为 None”；`:114-115`、`:249` 一致。 |
| Y-04 | 未回退 | `:230-236` 保留独立请求准入 category 判定表、判定顺序与固定示例，不再引用“或”式类别。 |
| Y-05 | 未回退 | `:161` 保留页面导航状态更新规则（仅实际发起浏览器导航执行后更新），`:165`、`:243` 的 `probe` 前置规则一致；`Z-02` 补充后括号清单完整。 |
| Y-06 | 未回退 | `:121` 保留 `closed=False` 且 `error_code="CLEANUP_INCOMPLETE"` 时 `remaining` 始终非空；`:256`、`:80` 一致。 |
| Y-07 | 未回退 | `:178` 保留“取消 > 总时限 > 隔离通道不支持”优先级；`:155` 的 §4.2 步骤顺序一致。 |

## 新发现问题清单

### 阻断（冻结前必须修订）

无。

### 需修订（冻结前应修订）

无。

### 非阻断建议

无新增非阻断项。

## 最终结论

**建议冻结 ADR-0045 r5 合同文本。**

依据：r5 已关闭 Z-01（`§3.3` `:95`/`:99` 与 `§4.2` `:159` 的粘性 `NETWORK_CHANNEL_UNSUPPORTED` `BlockedAttempt` 规则已统一）与 Z-02（`:161` 已在发起导航前返回清单中显式列入粘性 `NETWORK_CHANNEL_UNSUPPORTED`）；此前已关闭的 R-01–R-04、R-06、R-09、R-10、R-12、X-01、X-02、X-04–X-09、X-11、Y-01、Y-02、Y-04–Y-07 均未回退；未发现新的矛盾、歧义、安全放宽或状态口径错误。ADR-0045 r5 与测试计划的相对链接均有效，追踪行保持 `planned,not_run`；状态口径仍为合同草案待冻结/环境 blocked/not Ready，未宣称环境 Ready、行为 Red/Green 或业务批准，v1 覆盖子集通过定义保持 partial/not_run 子项阻止完整覆盖与完整切片通过。当前无剩余阻断项、无剩余需修订项。

冻结仅冻结该子切片的实现合同文本，不改变以下后续前提与限制：

1. 环境前提不变：进入实现前仍须满足默认 Chromium sandbox 可启用、全通道网络隔离与 DNS/连接前拒绝可证明、项目 Playwright/Chromium 依赖来源合格等 ADR-0045 §1 与 ADR-0046 要求；当前环境默认 sandbox 未通过、网络隔离未实测，切片保持 blocked/not Ready，不得以 mock、内存 HTTP、空脚本或 `--no-sandbox` 回退替代；
2. B01–B15 仍全部 planned/not_run，尚未编写行为测试，不构成行为 Red/Green 或任何业务 AC 通过；
3. 冻结后仍须按 ADR-0004/测试计划门禁完成环境 Ready、行为测试与独立审查；v1 仅可能报告“受控浏览器边界 v1 覆盖子集通过”，不得宣称完整覆盖部分覆盖的 B 编号、M1 首切片完整通过或 AC-ADP-001-01、AC-SEC-001-01、AC-ACC-001-01、AC-TEN-001-03 完整验收。

## 本审查不覆盖的范围

- 不判断环境 Ready、Chromium 默认 sandbox 是否可在其他宿主/隔离环境启用，不验证 ADR-0046 的依赖安装或浏览器摘要；
- 不实测网络隔离、DNS/连接前拒绝、service worker/WebSocket/后台流量或任何浏览器通道行为；
- 不编写、不运行 B01–B15 行为测试，不判断行为 Red/Green，不运行现有测试套件；
- 不实现或修改 `src/`、`tests/`、`pyproject.toml`、`poetry.lock`、fixture、计划、安全规范、验收规范或任何既有 ADR；不修改 r1–r4 审查报告；
- 不构成业务批准、真实平台/商家 UAT、生产放行或完整 AC-ADP-001-01、AC-SEC-001-01、AC-ACC-001-01、AC-TEN-001-03 的验收结论。
