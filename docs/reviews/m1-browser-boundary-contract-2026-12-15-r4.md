# ADR-0045 r4 独立复审报告：M1 受控浏览器边界实现合同

日期：2026-12-15

审查角色与独立性声明：本人以独立审查角色对修订后的 ADR-0045 r4 进行复审，未参与该 ADR 的起草或实现。审查仅执行只读核对（读取当前文件全文、计算 SHA-256、检查相对链接与追踪行），未读取 `.legacy/pre-rebuild/` 下任何内容，未修改任何既有文件（r1、r2、r3 审查报告保持原字节），未运行安装、升级、删除、提交、发布或测试套件命令，未编写或执行 B01–B15 行为测试，未实现代码。本报告不构成环境 Ready、网络隔离实测、行为 Red/Green、完整 AC 通过或业务批准。

## 被审查修订文件与关键输入 SHA-256

以下摘要均于 2026-12-15 以只读 `shasum -a 256` 计算：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0045-m1-browser-boundary-contract.md`（r4 被审查文件） | `6eea7ce90793606b64db49d5632b0703b0851551a143f704e1281ed0e73b014a` |
| `docs/test-plans/m1-controlled-browser-boundary-v1.md`（已同步 2026-12-15 说明） | `062f69d25c23aaee1bc7b39124d4925c71047dc0353ef7c6c69d3618c5112971` |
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
| `docs/test-reports/m1-browser-environment-readiness-2026-12-15.md`（状态参照） | `4b1ae2058c40b6a940be4006ecd289e44a5270e73f32d7f9f5b3f775ccebc1a2` |
| `docs/project-status-and-estimates-2026-12-13.md`（状态参照） | `402cfba30d5f5ebdd7e22dc253fd917d9055c1d6ef148a40f338df7ab561e5d3` |

ADR-0045 r4 与测试计划的相对链接经只读解析均指向存在的文件；`docs/traceability.csv` 中 `T-TEN-001-03`、`T-ACC-001-01`、`T-SEC-001-01`、`T-ADP-001-01` 仍为 `planned,not_run`。

## Y-01–Y-07 逐项复核

| 编号 | 复核结论 | 证据与说明 |
| --- | --- | --- |
| Y-01 | 已关闭 | r4 `:187` 明确 host 规范化规则仅适用于域名与 IPv4 主机；方括号 IPv6 字面量豁免 LDH/标签/长度/尾点/IDNA 规则，须以 `[` 开头、`]` 结尾，内部为合法 IPv6 字面量（无 zone id/percent/空白/多余字符），并解析规范化为压缩小写形式（如 `[::1]`→`::1`）用于分类与比较；不带方括号的 IPv6、方括号内非 IPv6（含方括号 IPv4）或无法严格解析均返回 `ambiguous_host`。`:188` 按规范化形式分类 IPv4-mapped/compatible/6to4/Teredo/NAT64 等地址；`:198` 的 `navigate` 按同一规则解析，`:199` 明确 IPv6 比较使用规范化形式；`:192` 补充了 `http://[::1]/`、`[::ffff:127.0.0.1]`、`[::ffff:10.0.0.1]`、`[fe80::1]`、`[2002:0a00:0001::]`、公网 IPv6 等固定向量。原冲突已消除。 |
| Y-02 | 已关闭 | r4 `:117` 统一为“`end_of_pages` 在 `rows`/`true_zero`、加载超时或任一错误分支失败前已观察到时可为布尔，否则为 None”，明确覆盖错误分支；与 `:114-115` 的“已观察值或 None”、`:249` 的“失败前已观察的字段保留，未观察字段按 §3.4 缺省值”一致。原矛盾已消除。 |
| Y-03 | 部分关闭 | r4 `:155` 在 §4.2 增加步骤 7 粘性 `NETWORK_CHANNEL_UNSUPPORTED` 检查，并明确其优先级低于关闭/时钟/取消/总时限；`:178` 固定优先级为取消 > 总时限 > 隔离通道不支持；`:159` 明确 `open_page`/`navigate`/`probe` 的完整结果映射、不追加新 `BlockedAttempt`、首次运行期发现仍记录一条 `BlockedAttempt(phase="request_admission", category="unsupported_channel")`，并说明 `page_url`/`close()` 不受影响；`:161` 明确该状态使页面变为未成功导航。但 `§3.3` `:99` 仍规定“`status="blocked"` 必须同时追加一条对应 `BlockedAttempt`”，`:95` 仍写“仅运行期发现未覆盖通道时 `NETWORK_CHANNEL_UNSUPPORTED`”，与 `:159` 后续粘性 `navigate` 返回 `status="blocked"` 且不追加新 `BlockedAttempt` 相矛盾，见 Z-01。 |
| Y-04 | 已关闭 | r4 `:230-236` 为 §5.4 请求准入单列 category 判定表，明确与 §5.1 普通/生产公网允许规则、§5.2 顶层路径规则相互独立，不再使用“或”式类别引用；精确 origin 允许条件为 scheme 精确 `http`、host 规范化后精确等于当次选定 loopback、port 精确等于当次 harness 端口；拒绝顺序为 scheme → host 语法 → host 分类 → port，固定示例 `https://example.com/`→`wrong_scheme`、`http://example.com/`→`non_loopback_host`、`http://10.0.0.1/`→`non_loopback_host`、`http://127.0.0.1:<other-port>/`→`wrong_port`、选定 `127.0.0.1` 时 `http://[::1]:<port>/`→`non_selected_loopback`；`:228-229` 的重定向/下载/弹窗及运行期通道规则与之一致。原类别二义已消除。 |
| Y-05 | 已关闭 | r4 `:161` 明确只有 `navigate` 成功才标记该页已成功导航；仅当通过 §4.2 步骤 1–6、目标输入校验及 §5.2 预准入并实际发起浏览器导航执行后，该次尝试结果（成功、请求准入拒绝、运行期通道不支持、非 2xx/浏览器错误、执行期间取消/超时/context 失败）才更新“最后一次导航尝试”状态；在发起浏览器导航前返回（非法参数/句柄、run 已关闭、时钟非法、取消、总/操作时限、target 输入非法、预准入 `NETWORK_TARGET_BLOCKED`）不改变此前页面状态；`:165` 与 `:243` 的 `probe` 前置规则一致。原范围不清已消除；括号清单未显式列出粘性通道不支持，见非阻断 Z-02。 |
| Y-06 | 已关闭 | r4 `:121` 明确 `closed=False` 且 `error_code="CLEANUP_INCOMPLETE"` 时 `remaining` **始终非空**，删除原“若清理截止时仍有资源”的括号条件；`:256` 清理超时及清理期间时钟失效均返回 `remaining` 非空，`:80` 启动失败清理失败亦要求 `remaining` 非空，三处一致。 |
| Y-07 | 已关闭 | r4 `:178` 显式固定多粘性状态优先级为“取消 > 总时限 > 隔离通道不支持”，并说明后续非 `close()` 操作在通过关闭/时钟检查后依次检查并返回首个命中的错误码；`:155` 的 §4.2 步骤顺序与之一致。 |

## 已关闭项回归核对

| 编号 | 回归结论 | 证据 |
| --- | --- | --- |
| R-01 | 未回退 | `:20-39` 仍精确列出 16 个 `__all__` 公开符号；`:51-53` 仍区分可构造的 `BoundaryScope`/`BoundaryPolicy` 与不可由调用方构造的结果类型/`BoundaryRun`/`PageHandle`。 |
| R-02 | 未回退 | `:53` 保留 `ManualBoundaryClock` 测试辅助参数错误例外；`:59` 保留 `SystemBoundaryClock` 采样校验与 `BOUNDARY_CLOCK_INVALID`；`:60` 保留 `ManualBoundaryClock` 的 `TypeError`/`ValueError` 规则及线程安全声明；`:137` 保留启动首采样错误映射。 |
| R-03 | 未回退 | `:145-165` 保留统一首错顺序、`open_page` 方法特定顺序与 `probe` 前置条件；`:161` 保留 `close()`/`page_url()` 例外；`:255` 保留关闭状态矩阵及参数/句柄前提。 |
| R-04 | 未回退 | `:67` 保留 21 个固定错误码；`:95-97` 保留导航错误/状态映射；`:121`、`:256` 保留清理超时与清理期间时钟异常的 `CLEANUP_INCOMPLETE` 映射；`:137-143` 保留启动各阶段错误码；`:228` 保留运行期通道不支持错误映射。 |
| R-06 | 未回退 | `:209-223` 保留接受的 `case_id` 集合、`baseline` 顶层归属、其余 fixture case 的 `FIXTURE_CASE_UNKNOWN` 拒绝及所有 case 的页数/行/结束标志/触发事实，与 fixture `:23-27`、`:167-175` 一致；fixture 哈希未变。 |
| R-09 | 未回退 | `:57`、`:134` 保留活跃 run 间 `run_id` 唯一及冲突拒绝；`:63`、`:253` 保留 `PageHandle` 绑定内部 run 实例身份、跨 run 复用无效；`:52` 保留不可伪造构造。 |
| R-10 | 未回退 | `:184-205` 保留 `check_network_target` 决策顺序、`navigate` scheme/host/port/path/query/fragment/page_index 准入及 `wrong_path`/`wrong_page` 类别；`:230-236` 在消除类别二义的同时保留非精确 origin 全通道拒绝与精确 origin 限制；`:95`、`:229` 保留重定向/下载/弹窗/未支持通道及 `blocked_external_egress` 唯一映射。安全立场未放宽。 |
| R-12 | 未回退 | `:269-291` 保留 B01–B15 逐项覆盖映射、部分覆盖 not_run 子项与 v1 通过定义；计划 `:5` 更新为 r4 草案说明、`:61` 保留同一通过定义；`:291` 保留四个完整 AC 后续验收限制。 |
| X-01 | 未回退 | `:75-80` 的 `BoundaryStartResult` 分阶段 `run_id`/`cleanup` 表与 `:137-143` 一致；步骤 2–6 失败 `run_id=None`，步骤 7–9 失败 `run_id=scope.run_id`，步骤 10–12 失败保留原始错误码并附自动清理最终结果。 |
| X-02 | 未回退 | `:137` 固定步骤 7 的有效采样为 `run_start_ms`；`:142` 同时检查 `max_startup_ms` 与 `max_total_ms`（均严格 `>`）并统一返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`；`:171` 总预算说明一致。 |
| X-04 | 未回退 | `:289` 仍明确 v1 仅对“覆盖”项报告通过，部分覆盖 not_run 子项阻止宣称完整覆盖对应 B 编号或本切片完整通过，须后续 fixture/ADR 修订并单独 Ready/验收；安全环境前提不因覆盖缩减而降低。 |
| X-05 | 未回退 | `:114` 错误分支 `load_complete` 为“已观察值（未观察时 False）”；`:115` 保留探针期间浏览器崩溃/context 不可用行；`:117` 规定错误分支未观察字段取缺省值；`:249` 同步 `load_complete` 规则。 |
| X-06 | 未回退 | `:256` 保留清理期间时钟非法/倒退停止新关闭/删除/终止尝试并返回 `CLEANUP_INCOMPLETE`、浏览器进程身份登记与核对字段、仅终止已核对进程组、无法确认/被替换/仍存活记 `browser_process` 且不得终止其他进程，以及启动失败自动清理/运行期仅显式 `close()` 清理规则；`:257` 一致。 |
| X-07 | 未回退 | `:60` 保留 `ManualBoundaryClock` 线程安全；`:61` 保留 `CancelSignal` 线程安全及并发调用；`:173` 保留主线程阻塞等待时辅助线程取消/推进时钟、等待循环每不超过 50ms 检查，以及 `SystemBoundaryClock` 配合 `delayed_load`（250ms）与较小 `max_load_wait_ms` 的真实等待超时接缝。 |
| X-08 | 未回退 | `:176` 保留资源额度责任边界：本切片只声明页数、时间与浏览器实例数预算并禁止下载，进程内存/磁盘配额/CPU 限额/下载量上限由执行环境/部署隔离承担，不属于模块/API v1 范围，不宣称生产级资源隔离或生产安全证明。 |
| X-11 | 未回退 | `:155`、`:159`、`:228` 保留运行期未覆盖通道的粘性状态、不自动关闭、`close()` 仍可清理及结果映射；`:175` 的 `max_browser_processes` 说明未变。 |

## 新发现问题清单

### 阻断（冻结前必须修订）

| 编号 | 位置与证据 | 问题 | 修订要求 |
| --- | --- | --- | --- |
| Z-01 | `docs/adr/0045-m1-browser-boundary-contract.md:95`、`:99`、`:159` | 粘性 `NETWORK_CHANNEL_UNSUPPORTED` 的 `navigate` 返回 `status="blocked"`，但 `BlockedAttempt` 追加规则存在直接矛盾：`:99` 规定“`status="blocked"` 必须同时追加一条对应 `BlockedAttempt`”，未设例外；`:159` 却规定粘性结果映射“不追加新 `BlockedAttempt`”，仅首次运行期发现未覆盖通道时记录一条 `BlockedAttempt(phase="request_admission", category="unsupported_channel")`。`:95` 表中“仅运行期发现未覆盖通道时 `NETWORK_CHANNEL_UNSUPPORTED`”也未涵盖后续粘性调用同样返回该码的情形。`BoundaryRun.blocked_attempts` 是公开只读快照，测试可观察每次 `navigate` 后条目数量，因此该矛盾会导致不同的精确断言（例如后续粘性 `navigate` 后是否应新增 `BlockedAttempt`），影响 B08/B15 与合同确定性 | 在 `:99` 为粘性 `NETWORK_CHANNEL_UNSUPPORTED` 的 `navigate` 明确例外（或改写为“除 §4.2 粘性 `NETWORK_CHANNEL_UNSUPPORTED` 返回外，`status="blocked"` 同时追加一条对应 `BlockedAttempt`”），同步明确只有首次运行期发现未覆盖通道追加 `BlockedAttempt`、后续粘性返回不追加；更新 `:95` 表述以覆盖粘性返回；并核对 `:159`、`:161` 与 B08/B15 预期一致 |

### 需修订（冻结前应修订）

无新增需修订项。

### 非阻断建议

| 编号 | 位置与证据 | 建议 |
| --- | --- | --- |
| Z-02 | `docs/adr/0045-m1-browser-boundary-contract.md:161` | `:161` 已以“通过 §4.2 步骤 1–6 及目标输入校验/§5.2 预准入并实际发起浏览器导航执行”排除了粘性通道不支持返回，逻辑上不改变页面状态；但随后的“在发起浏览器导航前即返回”括号清单未显式列出粘性 `NETWORK_CHANNEL_UNSUPPORTED`。建议在清单中补充该项，便于测试与实现逐项对照 |

## 最终结论

**不建议冻结 ADR-0045 r4。** r4 已关闭 Y-01、Y-02、Y-04、Y-05、Y-06、Y-07；Y-03 部分关闭（`§4.2` 的粘性检查步骤、优先级、结果字段映射与首次 `BlockedAttempt` 规则已明确，但 `§3.3` 的 `BlockedAttempt` 通用规则未同步）；上一轮已关闭的 R-01–R-04、R-06、R-09、R-10、R-12 与 X-01、X-02、X-04–X-09、X-11 均未回退。安全立场未放宽，状态口径仍为 blocked/not Ready，未发现错误宣称环境 Ready、行为 Red 已发生或业务批准的文字；v1 覆盖子集通过定义保持 partial/not_run 子项阻止完整覆盖/完整切片通过，且未降低环境安全前提。

但 r4 仍存在 **1 项阻断项**：

1. **Z-01**：`§3.3` `:99`（及 `:95` 表述）要求 `status="blocked"` 必须追加 `BlockedAttempt`，与 `:159` 粘性 `NETWORK_CHANNEL_UNSUPPORTED` 的 `navigate` 返回 `status="blocked"` 且不追加新 `BlockedAttempt` 相矛盾，影响公开 `blocked_attempts` 的精确断言。

此外无新增需修订项，Z-02 为非阻断建议。修正 Z-01 后可再行复审；冻结后仍须满足环境前提（默认 Chromium sandbox 与全通道网络隔离实测）才可能进入 Ready 与行为 Red，当前切片保持 blocked/not Ready。

## 本审查不覆盖的范围

- 不判断环境 Ready、Chromium 默认 sandbox 是否可在其他宿主/隔离环境启用，不验证 ADR-0046 的依赖安装或浏览器摘要；
- 不实测网络隔离、DNS/连接前拒绝、service worker/WebSocket/后台流量或任何浏览器通道行为；
- 不编写、不运行 B01–B15 行为测试，不判断行为 Red/Green，不运行现有测试套件；
- 不实现或修改 `src/`、`tests/`、`pyproject.toml`、`poetry.lock`、fixture、计划、安全规范、验收规范或任何既有 ADR；不修改 r1、r2、r3 审查报告；
- 不构成业务批准、真实平台/商家 UAT、生产放行或完整 AC-ADP-001-01、AC-SEC-001-01、AC-ACC-001-01、AC-TEN-001-03 的验收结论。
