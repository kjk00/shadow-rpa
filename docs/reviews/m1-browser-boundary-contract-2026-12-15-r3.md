# ADR-0045 r3 独立复审报告：M1 受控浏览器边界实现合同

日期：2026-12-15

审查角色与独立性声明：本人以独立审查角色对修订后的 ADR-0045 r3 进行复审，未参与该 ADR 的起草或实现。审查仅执行只读核对（读取当前文件全文、计算 SHA-256、检查相对链接），未读取 `.legacy/pre-rebuild/` 下任何内容，未修改任何既有文件（r1、r2 审查报告保持原字节），未运行安装、升级、删除、提交、发布或测试套件命令，未编写或执行 B01–B15 行为测试，未实现代码。本报告不构成环境 Ready、网络隔离实测、行为 Red/Green、完整 AC 通过或业务批准。

## 被审查修订文件与关键输入 SHA-256

以下摘要均于 2026-12-15 以只读 `shasum -a 256` 计算：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0045-m1-browser-boundary-contract.md`（r3 被审查文件） | `a99b77a7961894d8d7537f798651cabaed4303b7d5ed6b396ae4d12f29a08dbd` |
| `docs/test-plans/m1-controlled-browser-boundary-v1.md`（已同步 2026-12-15 说明与 §4 通过定义） | `73a9f36a245c3713e973d4a7af154d1540f187b897ed208a85314334ee5d78a7` |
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
| `docs/test-reports/m1-browser-environment-readiness-2026-12-15.md`（状态参照） | `4b1ae2058c40b6a940be4006ecd289e44a5270e73f32d7f9f5b3f775ccebc1a2` |
| `docs/project-status-and-estimates-2026-12-13.md`（状态参照） | `402cfba30d5f5ebdd7e22dc253fd917d9055c1d6ef148a40f338df7ab561e5d3` |

ADR-0045 r3 与测试计划的相对链接经只读解析均指向存在的文件。

## X-01–X-11 逐项复核

| 编号 | 复核结论 | 证据与说明 |
| --- | --- | --- |
| X-01 | 已关闭 | r3 `:75-80` 将 `BoundaryStartResult` 按 `§4.1` 阶段重列：步骤 2–6 失败 `run_id=None`/`cleanup.run_id=None`（`:78`），步骤 7–9 失败 `run_id=scope.run_id`/`cleanup.run_id=scope.run_id`（`:79`），步骤 10–12 失败 `run_id=scope.run_id` 且 `cleanup` 为自动清理后的最终结果（`:80`）；与 `:132-143` 的步骤和 `run_id` 说明逐项一致。原时钟/取消失败的 `run_id` 冲突已消除。 |
| X-02 | 已关闭 | r3 `:137` 固定步骤 7 的有效采样为 `run_start_ms`，后续总预算与启动预算均以此同一值为起点，不再重新采样；`:140`、`:142` 规定步骤 10–12 同时检查 `max_startup_ms` 与 `max_total_ms`（均严格 `>`），两个条件同一错误码 `BOUNDARY_TIME_BUDGET_EXCEEDED` 且无优先级歧义，每完成子步骤立即检查、超限不进入下一子步骤；`:168` 与之一致。原启动预算与采样点二义已消除。 |
| X-03 | 部分关闭 | r3 `:184` 已明确 host 小写归一、尾点/IDNA/punycode/非 ASCII/空标签/长度限制拒绝，`:185` 已明确 IPv4 非公网范围与 IPv4-mapped/compatible/6to4/Teredo/NAT64 IPv6 的分类，`:193-194` 的 `navigate` 规则同步覆盖。原 `LOCALHOST`/`localhost.` 与映射私网/元数据地址缺口已补齐；但新增的 host 规范化规则未排除方括号 IPv6 字面量，与 `:185`/`:193-194` 的 IPv6 接受规则冲突，见 Y-01。 |
| X-04 | 已关闭 | r3 `:277-279` 新增“v1 范围与通过定义”：v1 行为验收范围仅限上表“覆盖”项，B07/B08/B09/B10/B11/B13/B14 的 not_run 子项不属于可宣称通过范围，且阻止宣称完整覆盖对应 B 编号或本切片完整通过；即使覆盖项通过且环境 Ready，也只能报告“受控浏览器边界 v1 覆盖子集通过”并列出 not_run 子项；正式缩减范围须经独立测试/审查确认，安全环境前提不降低。计划 `:5`、`:61` 已同步同一通过定义。该处理已明确限制通过声明、未虚假宣称完整覆盖，原 X-04 的“未定义范围/虚假通过风险”已关闭。 |
| X-05 | 已关闭 | r3 `:114` 将错误分支 `load_complete` 改为“已观察值（未观察时 False）”，`:115` 新增“探针期间浏览器崩溃/context 不可用 → rejected/`BROWSER_CONTEXT_FAILED`”行，`:117` 明确错误分支已观察字段保留、未观察字段取缺省值；`:237` 同步规定 `load_complete` 已观察为 True 则保留。原字段冲突与 `probe` 上下文失败映射缺口已关闭。 |
| X-06 | 已关闭 | r3 `:244` 规定清理期间时钟非法/倒退时立即停止新的关闭/删除/终止尝试，返回 `closed=False, error_code="CLEANUP_INCOMPLETE"` 且 `remaining` 非空（不传播 `BOUNDARY_CLOCK_INVALID`），若失效前已全部清理完成则返回成功；同时定义浏览器进程身份登记与核对字段（pid、进程组 id、可执行文件绝对路径、OS 启动时间或等价字段）、只终止已核对进程组、无法确认/被替换/仍存活记 `browser_process` 且不得终止其他进程；`:245` 已明确启动失败自动清理、运行期失败/取消仅在显式 `close()` 时走清理路径，与 `:242` 一致。原 X-06 三项均已关闭。 |
| X-07 | 已关闭 | r3 `:60` 将 `ManualBoundaryClock` 方法声明为线程安全（内部加锁，允许阻塞等待期间从其他线程推进），`:61` 将 `CancelSignal` 声明为线程安全并允许并发调用；`:170` 明确黑盒测试接缝：主线程同步等待 `navigate`/`probe` 时辅助线程可取消/推进时钟，等待循环每不超过 50ms 检查，也可用 `SystemBoundaryClock` 配合 `delayed_load`（250ms）与较小 `max_load_wait_ms` 验证真实等待超时；`:273` B13 映射同步更新。原运行中取消/超时测试接缝缺口已关闭。 |
| X-08 | 已关闭 | r3 `:173` 明确资源额度责任边界：本切片只声明页数、时间、浏览器实例数预算并禁止下载；进程内存、磁盘配额、CPU 限额与下载量上限由执行环境/部署隔离承担，不属于本模块/API v1 范围，本切片不宣称提供生产级资源隔离或生产安全证明，相关门禁由后续执行环境/M4 承担；`:273` B13 同步说明。原资源额度范围不清已关闭。 |
| X-09 | 已关闭 | r3 `:204` 已修正 fixture case 说明（`loopback_denied_by_standard_and_production_policy` 输入可由本切片 `check_network_target` 纯策略测试直接使用）；`:59` 已写明 `SystemBoundaryClock()` 无参构造；`:243` 已注明关闭状态矩阵以参数/句柄通过 `§4.2` 步骤 2 为前提；`:244` 已改为“超过（严格 `>`）”。原措辞建议均已处理。 |
| X-10 | 部分关闭 | r3 `:158` 已明确 `page_url` 的非原生 int 含 bool、返回 None，并明确 `probe` 以该页最后一次 `navigate` 尝试为准、之后失败/被拒导航使后续 `probe` 返回 `NAVIGATION_FAILED`；但 `:121` 对 `CleanupResult(closed=False, error_code="CLEANUP_INCOMPLETE")` 仍保留“remaining 非空（若清理截止时仍有资源）”的括号条件，未明确 `CLEANUP_INCOMPLETE` 是否可能出现 `remaining=()`，见非阻断 Y-06。另 `:158` 对“任何失败/被拒导航”是否包含参数/输入校验失败或取消/时限失败前未执行导航的情形仍需澄清，见 Y-05。 |
| X-11 | 已关闭 | r3 `:175` 将运行期 `NETWORK_CHANNEL_UNSUPPORTED` 纳入粘性状态，明确后续非 `close()` 操作返回该码且 `close()` 仍允许；`:223` 明确运行期未覆盖通道立即停止该次导航后续动作并进入粘性状态、不自动关闭、`close()` 仍可清理。原“仅当前操作还是粘性停止”的歧义已关闭；粘性状态在三种方法结果对象上的具体字段映射见 Y-03。 |

## 上一轮已关闭项回归核对

| 编号 | 回归结论 | 证据 |
| --- | --- | --- |
| R-01 | 未回退 | r3 `:20-39` 仍精确列出 16 个 `__all__` 公开符号；`:51-53` 仍区分可构造的 `BoundaryScope`/`BoundaryPolicy` 与不可由调用方构造的结果类型/`BoundaryRun`/`PageHandle`。 |
| R-02 | 未回退 | r3 `:53` 保留 `ManualBoundaryClock` 测试辅助参数错误例外；`:59` 保留 `SystemBoundaryClock` 采样校验与 `BOUNDARY_CLOCK_INVALID`；`:60` 保留 `ManualBoundaryClock` 的 `TypeError`/`ValueError` 规则；`:137` 保留启动首采样错误映射。 |
| R-03 | 未回退 | r3 `:147-162` 保留统一首错顺序、`open_page` 方法特定顺序与 `probe` 前置条件；`:158` 保留 `close()`/`page_url()` 例外；`:243` 保留关闭状态矩阵及参数/句柄前提。 |
| R-04 | 未回退 | r3 `:67` 保留 21 个固定错误码；`:96-97` 保留导航错误/状态映射；`:121`、`:244` 保留清理超时与清理期间时钟异常的 `CLEANUP_INCOMPLETE` 映射；`:137-143` 保留启动各阶段错误码；`:223` 保留运行期通道不支持错误映射。 |
| R-06 | 未回退 | r3 `:204-218` 保留接受的 `case_id` 集合、`baseline` 顶层归属、其余 fixture case 的 `FIXTURE_CASE_UNKNOWN` 拒绝及所有 case 的页数/行/结束标志/触发事实，与 fixture `:23-27`、`:167-175` 一致。 |
| R-09 | 未回退 | r3 `:57`、`:134` 保留活跃 run 间 `run_id` 唯一及冲突拒绝；`:63`、`:241` 保留 `PageHandle` 绑定内部 run 实例身份、跨 run 复用无效；`:52` 保留不可伪造构造。 |
| R-10 | 未回退 | r3 `:181-200` 保留 `check_network_target` 决策顺序、`navigate` scheme/host/port/path/query/fragment/page_index 准入及 `wrong_path`/`wrong_page` 类别；`:95`、`:224` 保留重定向/下载/弹窗/未支持通道及 `blocked_external_egress` 唯一映射。新 IPv6 规范化冲突见 Y-01，不属于原 R-10 条目回退。 |
| R-12 | 未回退 | r3 `:257-277` 保留 B01–B15 逐项覆盖映射、部分覆盖 not_run 子项与 v1 通过定义；计划 `:5`、`:61` 同步，`:279` 保留四个完整 AC 后续验收限制。 |

## 新发现问题清单

### 阻断（冻结前必须修订）

| 编号 | 位置与证据 | 问题 | 修订要求 |
| --- | --- | --- | --- |
| Y-01 | `docs/adr/0045-m1-browser-boundary-contract.md:184`、`:185`、`:193`、`:194` | host 规范化规则与 IPv6 方括号字面量规则冲突：`:184` 要求拒绝“字母数字连字符以外字符”、按标签/长度规则校验 host；但 `:185` 规定 IPv6 仅接受方括号字面量（如 `[::1]`/`::1`），`:193` 的 `navigate` 也按 `§5.1` 第 2 条同一规则执行，`:194` 又要求精确等于选定 `::1` 的 loopback 字面量通过。按字面将 `:184` 应用于 IPv6 主机时，方括号/冒号/多冒号会被判 `ambiguous_host`，导致 IPv6 `check_network_target` 与 `navigate` 无法按 `:185`/`:194` 接受 `::1`，与 B02 及安全边界合同矛盾 | 明确 `:184` 的 LDH/标签/长度/尾点/IDNA 规则仅适用于域名与 IPv4 主机，方括号 IPv6 字面量由独立严格解析步骤处理并豁免上述规则；同时明确解析后 host 的规范形式（是否去括号、压缩形式）以支持与选定 host `"::1"` 精确比较，并补充 IPv6 正/负固定向量 |
| Y-02 | `docs/adr/0045-m1-browser-boundary-contract.md:114`、`:115`、`:117`、`:237` | `PageProbe` 错误分支的 `end_of_pages` 取值自相矛盾：`:114`、`:115` 错误行规定 `end_of_pages` 为“已观察值或 None”（即观察后可为布尔），`:117` 又规定“`end_of_pages` 仅在 `rows`/`true_zero`/加载超时已观察到时可为布尔，否则 None”；若探针在结构/结束标志已观察后因取消、总时限或 context 失败返回错误，前两行要求保留已观察布尔值，`:117` 又排除错误分支，`§6` `:237` 的“失败前已观察字段保留”也无法消解该冲突 | 统一 `PageProbe` 错误分支规则：明确 `end_of_pages` 在取消/时钟/总时限/context 失败等错误分支中是否保留已观察布尔值；若保留，将 `:117` 改为“`rows`/`true_zero`/加载超时或错误分支已观察到时可为布尔”，若不保留则明确错误分支强制 None，并同步 `:114-115`、`:117`、`:237` |

### 需修订（冻结前应修订）

| 编号 | 位置与证据 | 问题 | 修订要求 |
| --- | --- | --- | --- |
| Y-03 | `docs/adr/0045-m1-browser-boundary-contract.md:175`、`:86`、`:95-99`、`:114`、`:223` | 运行期 `NETWORK_CHANNEL_UNSUPPORTED` 粘性状态的结果映射未闭合：`:175` 规定后续非 `close()` 操作在通过关闭/时钟检查后返回 `NETWORK_CHANNEL_UNSUPPORTED`，但 `§4.2` `:147-156` 的检查顺序未列出该粘性检查的位置；`PageOpenResult`（`:86`）、`NavigationResult`（`:95-97`，后续调用是 `blocked` 还是 `failed`、是否追加 `BlockedAttempt`、`category` 是否 `unsupported_channel`）、`PageProbe`（`:114` 只写“对应 §4.2 错误码”）均未明确该粘性状态下的 `status`/`category`/`BlockedAttempt` 行为；与取消/总时限同时存在时的优先级也未定义 | 在 `§4.2` 增加粘性状态检查步骤及与取消/总时限的优先级，明确 `open_page`/`navigate`/`probe` 在粘性 `NETWORK_CHANNEL_UNSUPPORTED` 下的完整结果字段、是否追加 `BlockedAttempt`，并与 `§3.2-3.4`、`§7` 不自动关闭规则对齐 |
| Y-04 | `docs/adr/0045-m1-browser-boundary-contract.md:224`、`:181-187`、`:191-200`、`:222` | 请求准入拒绝的 `category` 映射引用“§5.1/§5.2 的 host/port/地址类别”，但两张表对同一目标可能给出不同类别：例如 `http://10.0.0.1/` 按 `§5.1` 为 `non_public_address`，按 `§5.2` 为 `non_loopback_host`；`https://example.com/` 按 `§5.1` 普通/生产策略可能通过（`https` 公网域名），但按 harness 精确 origin 规则必须拒绝并需明确类别。对非精确 origin 的 iframe/子资源/WebSocket/后台流量，请求准入应使用哪一套判定与类别优先级未明确 | 为 `§5.4` 请求准入单独固定判定表（精确 origin：`http` + 选定 loopback + 当次端口 + 路径/查询按需要），明确各类拒绝的 `category` 与 §5.1/§5.2 的对应关系，消除“或”式引用；明确 `https` 外源、私网 IP 等固定类别 |
| Y-05 | `docs/adr/0045-m1-browser-boundary-contract.md:158`、`:150`、`:161` | `probe` 页面状态规则“以该页最后一次 `navigate` 尝试为准；之后任何失败/被拒导航都会使后续 `probe` 返回 `NAVIGATION_FAILED`”未界定“导航尝试”的范围：`navigate` 在 `§4.2` 步骤 2/7 因 `target` 类型、长度、控制字符、地址/路径准入、取消/时限/时钟等尚未实际发起浏览器导航的失败是否也会使此前已成功导航的页面状态失效，未明确；这可能影响 B13/B14 对失败后 `probe` 的预期 | 明确只有实际进入浏览器导航执行的尝试（或明确列出哪些错误码）会改变该页“最后一次导航状态”；参数/输入校验失败、取消/时钟/总时限等前置失败是否保留此前成功导航状态需逐项规定，并同步 `§3.4` 未成功导航页面行与 `§6` `:231` |

### 非阻断建议

| 编号 | 位置与证据 | 建议 |
| --- | --- | --- |
| Y-06 | `docs/adr/0045-m1-browser-boundary-contract.md:121`、`:244` | `CleanupResult` 的 `closed=False` 且 `error_code="CLEANUP_INCOMPLETE"` 仍写“`remaining` 非空（若清理截止时仍有资源）”，括号条件使“是否允许 `remaining=()`”不明确；建议明确 `CLEANUP_INCOMPLETE` 是否始终要求 `remaining` 非空（与 `:244` 清理超时/时钟失效规则一致），或列出允许空集的具体失败情形 |
| Y-07 | `docs/adr/0045-m1-browser-boundary-contract.md:175`、`:223` | 多个粘性状态同时成立（例如先运行期未覆盖通道，随后取消或总时限到达）时的优先级建议在 `§4.2`/`§4.3` 中显式列出，避免依赖“分别返回”的文字推断（可与 Y-03 一并处理） |

## 最终结论

**不建议冻结 ADR-0045 r3。** r3 已关闭 X-01、X-02、X-04、X-05、X-06、X-07、X-08、X-09、X-11；X-03、X-10 部分关闭；上一轮已关闭的 R-01–R-04、R-06、R-09、R-10、R-12 均未回退。安全立场未放宽，状态口径仍为 blocked/not Ready，未发现错误宣称环境 Ready、行为 Red 已发生或业务批准的文字；`§9` 的 v1 覆盖子集通过定义已明确 partial/not_run 子项阻止完整覆盖/完整切片通过，且未降低环境安全前提。

但 r3 仍存在 **2 项阻断项**：

1. **Y-01**：host 规范化规则（LDH/标签/长度/字符限制）与 IPv6 方括号字面量严格解析规则冲突，按字面执行会拒绝 `[::1]`/`::1`，破坏 B02 及 IPv6 地址准入；
2. **Y-02**：`PageProbe` 错误分支的 `end_of_pages` 取值在 `:114-115` 与 `:117`/`:237` 之间自相矛盾，影响取消/超时/context 失败时的精确结果断言。

此外 **Y-03–Y-05** 需在冻结前修订（粘性 `NETWORK_CHANNEL_UNSUPPORTED` 结果映射与优先级、请求准入 category 判定表、`probe` 页面状态失效范围），Y-06–Y-07 为非阻断建议。修正上述阻断项后可再行复审；冻结后仍须满足环境前提（默认 Chromium sandbox 与全通道网络隔离实测）才可能进入 Ready 与行为 Red。

## 本审查不覆盖的范围

- 不判断环境 Ready、Chromium 默认 sandbox 是否可在其他宿主/隔离环境启用，不验证 ADR-0046 的依赖安装或浏览器摘要；
- 不实测网络隔离、DNS/连接前拒绝、service worker/WebSocket/后台流量或任何浏览器通道行为；
- 不编写、不运行 B01–B15 行为测试，不判断行为 Red/Green，不运行现有测试套件；
- 不实现或修改 `src/`、`tests/`、`pyproject.toml`、`poetry.lock`、fixture、计划、安全规范、验收规范或任何既有 ADR；不修改 r1、r2 审查报告；
- 不构成业务批准、真实平台/商家 UAT、生产放行或完整 AC-ADP-001-01、AC-SEC-001-01、AC-ACC-001-01、AC-TEN-001-03 的验收结论。
