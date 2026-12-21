# ADR-0045 r2 独立复审报告：M1 受控浏览器边界实现合同

日期：2026-12-15

审查角色与独立性声明：本人以独立审查角色对修订后的 ADR-0045 r2 进行复审，未参与该 ADR 的起草或实现。审查仅执行只读核对（读取当前文件全文、计算 SHA-256、检查相对链接），未读取 `.legacy/pre-rebuild/` 下任何内容，未修改任何既有文件（上一轮报告保持原字节），未运行安装、升级、删除、提交、发布或测试套件命令，未编写或执行 B01–B15 行为测试，未实现代码。本报告不构成环境 Ready、网络隔离实测、行为 Red/Green、完整 AC 通过或业务批准。

## 被审查修订文件与关键输入 SHA-256

以下摘要均于 2026-12-15 以只读 `shasum -a 256` 计算：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0045-m1-browser-boundary-contract.md`（r2 被审查文件） | `b3f9fe090bd8dbe3a05bdc2f090eae917eb4244fc11dcd649aeb14a450ee6423` |
| `docs/test-plans/m1-controlled-browser-boundary-v1.md`（已同步 2026-12-15 关联草案说明） | `bdc4276a93897bcceafaabfc88f985a94afaba017cc99c8a77337be8153e3f74` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `docs/adr/0046-m1-browser-dependency-and-sandbox-decision.md` | `ffd610976da72701c930a1ca2bd532f9d3191a20e7c132a3b63ecd98607ff0c8` |
| `docs/06-security.md` | `d580076d7f67e66018aaaa80d35efde109eb35ca68361f9fe7ef9fdeb03e8e18` |
| `docs/07-test-and-acceptance.md` | `d8e4a1da43a4c18ced44f80d818e780dfd3ac6435742ca837de83522f8fc9a13` |
| `docs/01-requirements.md` | `9d71add029dbc10a28020bf51bd4a5aac5f268db15123431d13ef1705016c2dc` |
| `docs/adr/0004-slice-readiness.md` | `c43e1ce1274b327da3f680733758407528a196150f2b455a1a5a77bfd11dad7d` |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `33cfedc621b301ad42e63965a195ef38aa9c7f805551f4924f95d196c397cfe0` |
| `docs/adr/0044-m0-trace-migration-and-technical-exit.md` | `af33629d397db19826593eaa1cdca95988eb7485550fecc9d715acc745e26cd3` |
| `docs/reviews/m1-browser-boundary-contract-2026-12-15.md`（上一轮报告，保持原字节） | `41441501c0eb02b807262076c4c899fa6e566fa4420b47ce4d53a4a8a67c2a17` |
| `docs/test-reports/m1-browser-environment-readiness-2026-12-15.md`（状态参照） | `4b1ae2058c40b6a940be4006ecd289e44a5270e73f32d7f9f5b3f775ccebc1a2` |
| `docs/project-status-and-estimates-2026-12-13.md`（状态参照） | `402cfba30d5f5ebdd7e22dc253fd917d9055c1d6ef148a40f338df7ab561e5d3` |

ADR-0045 r2 与测试计划的相对链接经只读解析均指向存在的文件。

## R-01–R-12 逐项复核

| 编号 | 复核结论 | 证据与说明 |
| --- | --- | --- |
| R-01 | 已关闭 | r2 `:20-39` 明确唯一公开模块、`__all__` 精确 16 个名称及完整列表；`:51-53` 区分可构造的 `BoundaryScope`/`BoundaryPolicy` 与不可由调用方构造的结果类型、`BoundaryRun`、`PageHandle`，并规定伪造/复制构造抛 `TypeError`；`:55-63` 列出各类型字段/方法。原公开导出矛盾已消除。 |
| R-02 | 已关闭 | r2 `:53` 将 `ManualBoundaryClock` 测试辅助构造/推进的显式参数错误排除在业务异常规则外；`:59` 规定 `SystemBoundaryClock` 每次采样校验非法/倒退由该次操作返回 `BOUNDARY_CLOCK_INVALID`；`:60` 规定 `ManualBoundaryClock` 非原生 int/bool 抛 `TypeError`、负值抛 `ValueError`；`:136`、`:165` 与之一致。原返回签名冲突已消除。 |
| R-03 | 已关闭 | r2 `:144-157` 给出 `open_page`/`navigate`/`probe` 统一首错顺序（参数类型/句柄归属→关闭→时钟→取消→总/操作时限→方法特定校验），`:159` 明确 `page_index < 1`、超过本 case `page_count`、重复打开均为 `INVALID_BROWSER_BOUNDARY_INPUT`，索引在 fixture 范围内但超 `max_pages` 为 `BOUNDARY_PAGE_BUDGET_EXCEEDED`；`:157` 规定 `page_url` 与 `close()` 例外；`:240` 给出关闭状态矩阵。原 `open_page` 关闭态冲突与重复/越界歧义已消除。 |
| R-04 | 已关闭 | r2 `:67` 保留 21 个固定错误码；`:96-97` 映射非 2xx/浏览器错误为 `NAVIGATION_FAILED`、取消/时限/时钟/关闭/输入/上下文错误为对应错误码；`:120`、`:241` 规定清理超时为 `CLEANUP_INCOMPLETE` 而非 `BOUNDARY_TIME_BUDGET_EXCEEDED`；`:138` 将项目浏览器资格/默认 sandbox 能力失败映射为 `BROWSER_LAUNCH_FAILED`、网络隔离不可覆盖映射为 `NETWORK_ISOLATION_UNAVAILABLE`；`:139` 映射 bind/临时根失败为 `HARNESS_START_FAILED`、profile 隔离失败为 `BROWSER_PROFILE_ISOLATION_FAILED`；`:140` 映射启动/context 失败；`:141` 映射启动超时。原未闭合错误码均已落位。 |
| R-05 | 部分关闭 | r2 `:73-80` 新增 `BoundaryStartResult` 表、`:90-99` 新增 `NavigationResult` 表、`:103-116` 新增 `PageProbe` 表、`:120-122` 明确 `CleanupResult`/`BlockedAttempt`/`NetworkTargetDecision`，并新增 `:161`、`:228` 未导航页面的 `probe` 行为。但 `BoundaryStartResult` 表 `:78` 与 `§4.1` 步骤 7/8（`:136-137`）在时钟/取消失败时的 `run_id`/`cleanup.run_id` 仍直接冲突；`PageProbe` 错误行 `:114` 的 `load_complete=False` 与 `§6` `:234`“已观察字段保留”存在冲突，且 `probe` 期间浏览器/context 失败的错误码未在 `PageProbe` 表明确。见 X-01、X-05。 |
| R-06 | 已关闭 | r2 `:9`、`:201-215` 冻结接受的 `case_id` 集合、`baseline` 顶层对象归属、其余 fixture case 的 `FIXTURE_CASE_UNKNOWN` 拒绝规则、各 case 的 `page_count`/行/结束标志/触发事实；与 fixture `:23-27`、`:167-175` 核对一致。`baseline` 两页、`empty_page` 空页、`iframe_rows`/`delayed_load` 三行、`session_invalid`、`selector_drift`、`blocked_external_egress` 均与 fixture 对应。 |
| R-07 | 部分关闭 | r2 `:265-267` 将 B08/B10 明确标为部分覆盖并列出 `not_run` 子项，计划 `:5` 同步说明不得宣称完整覆盖 B08/B10；原“未定义/虚假覆盖”问题已消除。但固定 fixture 仍无 iframe/子资源/WebSocket/service worker/后台流量、同源重定向/下载/新窗口的触发页面，本切片无法完成这些核心安全通道的黑盒证据；见 X-04。 |
| R-08 | 部分关闭 | r2 `:166` 将预算包含规则统一为严格 `>`，与计划 B13 `:47` 一致；`:167-170` 定义总/单项预算起点、`max_pages` 与 `page_count` 独立检查、`max_browser_processes` 为同一 run 的 Playwright 浏览器实例（进程组）数而非 OS 子进程数；`:270` 明确 `max_browser_processes` 拒绝子项 not_run。但 `:167` 声明 `max_total_ms` 适用于启动，而 `§4.1` 步骤 12 `:141` 只检查 `max_startup_ms`；`:139` 的 `run_start_ms` 采样“步骤 7 同一有效采样或紧邻有效采样”存在二义；`:60`/`:62`/`:165` 对运行中时间推进/取消的黑盒测试接缝仍不明确。见 X-02、X-07。 |
| R-09 | 已关闭 | r2 `:57` 要求 `run_id` 在同一进程活跃 run 间唯一；`:133` 活跃 run_id 冲突返回 `INVALID_BROWSER_BOUNDARY_INPUT`，已关闭 run 的 run_id 可复用但旧句柄因 run 实例绑定无效；`:63`、`:238` 规定 `PageHandle` 绑定内部 run 实例身份而非仅公开字段、跨 run 复用即使 run_id 相同或旧 run 已关闭也返回 `INVALID_BROWSER_BOUNDARY_INPUT`；`:52` 禁止调用方构造/伪造 `PageHandle`。原所有权缺口已关闭。 |
| R-10 | 已关闭 | r2 `:178-184` 给出 `check_network_target` 输入校验→语法/类别→host 分类→方案策略→允许/拒绝的固定顺序与 `allowed=True/False` 字段；`:188-197` 给出 `navigate` scheme/host/port/path/query/fragment/page_index 的逐项准入与 `wrong_path`/`wrong_page` 类别；`:95`、`:221` 明确重定向/下载/弹窗/未支持通道及 `blocked_external_egress` 唯一映射为 `NETWORK_TARGET_BLOCKED`/`redirect`。原 R-10 所列路径、类别与错误码二义已关闭；host 规范化/IPv6 映射分类的新安全缺口见 X-03。 |
| R-11 | 部分关闭 | r2 `:239-242` 明确运行期失败/取消不自动关闭、显式 `close()`、关闭状态矩阵、`lstat` device/inode/uid/mode 登记与清理前复核、不匹配/替换/symlink 不删除并记 `remaining`、监听/进程组条件、清理超时返回 `CLEANUP_INCOMPLETE` 且不重试；`:271` 明确 B14 的 bind/启动/清理异常确定性触发 not_run。原关闭态、自动清理、路径身份校验与清理超时语义已补齐。但清理期间时钟非法、浏览器进程“仍匹配”的判定标准及 `:242` 与 `:239` 的“走清理路径/不自动关闭”措辞仍需精确化；见 X-06。 |
| R-12 | 已关闭 | r2 `:254-274` 给出 B01–B15 逐项覆盖状态、固定触发/输入、关键断言与未运行子项；计划 `:5` 同步列出 B07/B08/B09/B10/B11/B13/B14 部分覆盖并禁止宣称完整覆盖；`:274` 明确四个完整 AC 仍由后续切片/UAT 完成。覆盖映射层面的 R-12 已关闭；部分覆盖对冻结/Ready 门禁的影响见 X-04。 |

## 新发现问题清单

### 阻断（冻结前必须修订）

| 编号 | 位置与证据 | 问题 | 修订要求 |
| --- | --- | --- | --- |
| X-01 | `docs/adr/0045-m1-browser-boundary-contract.md:78`、`:79`、`:136-137` | `BoundaryStartResult` 表 `:78` 将“时钟/取消”列入“在 scope 校验通过前失败”，并规定 `run_id=None`、`cleanup.run_id=None`；但 `§4.1` 步骤 7/8 明确时钟非法/取消返回 `run_id=scope.run_id`（无资源），`:79` 的“scope 校验通过后、资源分配前失败”又使用 `run_id=scope.run_id`。同一失败情形给出互相矛盾的 `run_id`/`cleanup.run_id`；同时 `:78` 把策略、活跃 run_id 冲突、fixture、host 也归为“scope 校验通过前”，与 `§4.1` 步骤 2–9 的分类不一致 | 将 `BoundaryStartResult` 表按 `§4.1` 实际阶段重写：步骤 2–6（参数/scope 格式/策略/活跃 run_id 冲突/fixture/host）与步骤 7–9（时钟/取消/环境自检）分列，逐项固定 `run_id`、`cleanup.run_id` 与 `cleanup` 形状，确保与 `:130-142` 完全一致 |
| X-02 | `docs/adr/0045-m1-browser-boundary-contract.md:139`、`:141`、`:167`、`:153` | `:167` 规定 `max_total_ms` 适用于启动与全部 run 操作，但 `§4.1` 步骤 12 `:141` 只检查 `max_startup_ms`，未规定启动时同时检查 `max_total_ms`；当 `max_total_ms < max_startup_ms` 且启动耗时介于两者之间时，应返回何种错误及首错顺序未定义。另外 `:139` 的 `run_start_ms` 采样允许“步骤 7 同一有效采样或紧邻有效采样”，不同采样点会改变 `max_startup_ms`/`max_total_ms` 计算结果 | 固定 `run_start_ms` 为步骤 7 的同一次有效采样；在 `§4.1` 步骤 12 明确同时检查 `max_startup_ms` 与 `max_total_ms`，规定两者同时超限时的唯一错误码/首错顺序，并与 `§4.3` `:166-168` 对齐 |
| X-03 | `docs/adr/0045-m1-browser-boundary-contract.md:182`、`:191`、`:221`；`docs/06-security.md:98-99` | host 规范化与 IPv6 映射分类仍不完整：`:182`/`:191` 只按字面 `localhost`/`.localhost` 后缀与“IPv6 映射到 loopback”分类，未明确要求 host 小写化、尾点（如 `localhost.`）处理、IDNA/punycode 规范化；`LOCALHOST` 或 `localhost.` 可能被当作“合法公网域名”通过，直接违反普通/生产策略拒绝 localhost 的要求。此外 `:182` 仅明确“IPv6 映射到 loopback”，对 IPv4-mapped/compatible IPv6 的私网、链路本地、云元数据等非公网地址（如 `::ffff:10.0.0.1`、`::ffff:169.254.169.254`）未明确按内嵌 IPv4 分类或全部拒绝，安全规范 `:98` 要求规范化主机名/IP/编码后再校验并拒绝 IPv6 对应地址 | 在 `§5.1`/`§5.2` 明确规定 host 小写规范化、尾点/IDNA/punycode 处理与拒绝规则；明确 IPv4-mapped/compatible IPv6 地址按内嵌 IPv4 执行 loopback/私网/链路本地/保留/元数据分类（或直接全部拒绝），并补充对应固定向量与类别优先级 |

### 需修订（冻结前应修订）

| 编号 | 位置与证据 | 问题 | 修订要求 |
| --- | --- | --- | --- |
| X-04 | `docs/adr/0045-m1-browser-boundary-contract.md:252`、`:265-271`、`:274`；`docs/test-plans/m1-controlled-browser-boundary-v1.md:5`、`:42-48`、`:57-59` | B08/B10/B11/B14 等被标为部分覆盖并明确 not_run，计划已同步且不再虚假宣称完整覆盖；但固定 fixture 仍无 iframe/子资源/WebSocket/service worker/后台流量、同源重定向/下载/新窗口触发页面，公开 API 也无 B14 故障注入接缝。计划 `:57` 的 Ready 门禁要求网络隔离各通道与 DNS/连接前拒绝可观测证据，`:59` 要求所有必要检查通过；若本切片仍以这些场景为验收范围，当前合同无法产生相应黑盒证据，冻结后也难以达到 Ready/切片通过条件。`§1.3` `:15` 又要求在进入实现前具备全通道隔离组合，形成范围/门禁张力 | 明确本切片“部分覆盖”是否构成范围缩减：若保持 B08/B10/B11/B14 原范围，应在冻结前补充固定触发页面/观测合同与故障注入接缝；若正式缩减范围，应同步修订计划门禁与切片通过定义，明确这些 not_run 子项阻止 Ready/切片通过，并经独立测试/审查确认。不得在部分覆盖下宣称本切片通过或 Ready |
| X-05 | `docs/adr/0045-m1-browser-boundary-contract.md:114`、`:234`、`:97`、`:159` | `PageProbe` 错误行 `:114` 固定 `load_complete=False`，而 `§6` `:234` 规定取消/时钟/总时限/关闭/句柄非法时“已观察字段保留”；若探针在已观察到 `load_complete=True` 后因取消/总时限返回错误，两处对 `load_complete` 的取值冲突。另 `:114` 只列参数/句柄/关闭/时钟/取消/总时限错误，未明确 `probe` 期间浏览器崩溃或 context 失败应返回何 `error_code`/`status`（`navigate` 有 `BROWSER_CONTEXT_FAILED` 映射，`probe` 无对应行） | 统一 `PageProbe` 错误分支的 `load_complete` 规则（保留已观察值或明确强制 False，并与 `§6` 同步）；补充 `probe` 期间浏览器/context 失败的 `status`/`error_code`/字段矩阵 |
| X-06 | `docs/adr/0045-m1-browser-boundary-contract.md:157`、`:165`、`:239-242` | 清理边界仍有三处未精确：1）`close()` 受 `max_cleanup_ms` 限制并使用时钟采样，但时钟在清理期间非法/倒退时，`CleanupResult.error_code` 只能取 `CLEANUP_INCOMPLETE`/None（`:120`），是否仍继续清理、返回何值未定义；2）`:241` 对浏览器只要求“仍匹配的进程组/实例”，未定义匹配身份依据（如登记 pid/进程组/启动时间/可执行路径），无法确认时记 `browser_process` 的判定标准不完整；3）`:239` 明确运行期失败/取消不自动关闭、由调用方显式 `close()`，`:242` 又写“启动失败、超时、取消、导航失败和探针拒绝均走清理路径”，容易被读作自动清理，需统一措辞 | 规定清理期间时钟异常的处理与返回；定义浏览器进程组/实例的匹配身份字段与无法确认时的 `remaining` 规则；将 `:242` 改为“启动失败自动清理；运行期失败/取消在调用方显式 `close()` 时走清理路径”，与 `:239` 一致 |
| X-07 | `docs/adr/0045-m1-browser-boundary-contract.md:60`、`:61`、`:62`、`:165`、`:171-172`；`docs/test-plans/m1-controlled-browser-boundary-v1.md:47` | 运行中（等待循环/导航等待）超时与取消的黑盒触发接缝不明确：`ManualBoundaryClock` 被声明非线程安全（`:60`），`BoundaryRun` 调用须串行（`:62`），`CancelSignal` 未声明线程安全/可并发调用（`:61`），且计时源只能是 `clock.monotonic_ms()`（`:165`）。测试若用 `ManualBoundaryClock` 无法在同步 `navigate`/`probe` 等待期间推进时钟；若从另一线程调用 `cancel()`/`advance_ms()`，合同未授权线程安全，影响 B13“真实时间/取消可中断”的确定性黑盒验证 | 明确运行中取消与超时的测试机制：例如声明 `CancelSignal` 可被其他线程并发调用（或提供允许的测试调用方式），明确使用 `SystemBoundaryClock` 配合 fixture 延迟（如 `delayed_load` 250ms 与较小 `max_load_wait_ms`）验证等待超时，或定义不破坏“无任意回调”约束的测试接缝；在 B13 映射中说明可验证的操作范围 |
| X-08 | `docs/adr/0045-m1-browser-boundary-contract.md:58`、`:170`；`docs/06-security.md:105` | 安全规范 `:105` 要求资源额度限制包括并发浏览器、内存、磁盘、下载量和单步/任务时长；r2 只定义了 `max_browser_processes`、`max_pages`、时间预算与禁止下载，未说明内存/磁盘额度是否由本切片声明、由执行环境限制，或留待后续切片。计划 B13 的“资源上限”对应关系也不完整 | 明确内存/磁盘等资源额度的责任边界：若属于本切片，增加显式预算/拒绝错误码与测试；若由执行环境或后续切片承担，在 `§1`/`§4.3`/`§9` 明确声明 out of scope 及不构成生产安全证明 |

### 非阻断建议

| 编号 | 位置与证据 | 建议 |
| --- | --- | --- |
| X-09 | `docs/adr/0045-m1-browser-boundary-contract.md:201`、`:240`、`:241`、`:59` | 措辞澄清：`:201` 将 `loopback_denied_by_standard_and_production_policy` 等 fixture case 说成由“后续纯策略测试切片”处理，但 `check_network_target` 的 ordinary/production 拒绝已在本切片 B11 覆盖，建议改为“不通过 `start_boundary_run` 接受，由本切片纯策略测试或后续切片直接使用其输入”；`:241`“`max_cleanup_ms` 到达（严格 `>`）”建议改为“超过（严格 `>`）”；`:240` 关闭状态矩阵建议注明以参数/句柄类型合法为前提（否则按 `§4.2` 先返回 `INVALID_BROWSER_BOUNDARY_INPUT`）；`:59` 的 `SystemBoundaryClock` 建议显式写出无参构造 `SystemBoundaryClock()` |
| X-10 | `docs/adr/0045-m1-browser-boundary-contract.md:62`、`:161`、`:120` | 边界细化建议：明确 `page_url` 的 `bool` 索引返回 `None`（非原生 int）；明确页面曾成功导航后又发生一次失败/被拒导航时，`probe` 是按“最后一次成功导航”还是“最后一次导航尝试”判断 `NAVIGATION_FAILED`；明确 `CleanupResult(closed=False, error_code="CLEANUP_INCOMPLETE")` 时 `remaining` 是否可能为空及对应条件 |
| X-11 | `docs/adr/0045-m1-browser-boundary-contract.md:220` | “运行期仍发现未覆盖通道…并停止后续动作”建议明确该停止是仅停止当前导航的后续动作，还是使 run 进入粘性停止状态及后续调用返回码；与 `§4.3` 粘性状态、`§7` 不自动关闭的规则对齐 |

## 最终结论

**不建议冻结 ADR-0045 r2。** r2 已实质关闭 R-01、R-02、R-03、R-04、R-06、R-09、R-10、R-12，并显著改进 R-05、R-07、R-08、R-11；安全立场未放宽，状态口径保持 blocked/not Ready，未发现错误宣称环境 Ready、行为 Red 已发生或业务批准的文字。

但仍存在 **3 项阻断项**（X-01 至 X-03）：

1. `BoundaryStartResult` 结果矩阵与 `§4.1` 在时钟/取消失败的 `run_id`/`cleanup.run_id` 上直接矛盾，且失败阶段归类与步骤顺序不一致；
2. `max_total_ms` 声明适用于启动，但启动顺序只检查 `max_startup_ms`，且 `run_start_ms` 采样点存在二义；
3. host 规范化（大小写/尾点/IDNA）及 IPv4-mapped/compatible IPv6 非公网地址分类未闭合，可能使 `LOCALHOST`/`localhost.` 或映射私网/元数据地址绕过普通/生产策略。

此外 X-04 至 X-08 需在冻结前修订或明确范围（特别是 B08/B10/B11/B14 部分覆盖与 Ready 门禁的关系、`PageProbe` 字段冲突、清理时钟/进程身份/措辞、运行中取消/超时测试接缝、内存/磁盘资源额度责任）。完成上述修订后可再行复审；冻结后仍须满足环境前提（默认 Chromium sandbox 与全通道网络隔离实测）才可能进入 Ready 与行为 Red。

## 本审查不覆盖的范围

- 不判断环境 Ready、Chromium 默认 sandbox 是否可在其他宿主/隔离环境启用，不验证 ADR-0046 的依赖安装或浏览器摘要；
- 不实测网络隔离、DNS/连接前拒绝、service worker/WebSocket/后台流量或任何浏览器通道行为；
- 不编写、不运行 B01–B15 行为测试，不判断行为 Red/Green，不运行现有测试套件；
- 不实现或修改 `src/`、`tests/`、`pyproject.toml`、`poetry.lock`、fixture、计划、安全规范、验收规范或任何既有 ADR；不修改上一轮审查报告；
- 不构成业务批准、真实平台/商家 UAT、生产放行或完整 AC-ADP-001-01、AC-SEC-001-01、AC-ACC-001-01、AC-TEN-001-03 的验收结论。
