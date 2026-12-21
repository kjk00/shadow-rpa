# M1 首切片受控浏览器边界独立审查问题修复复核报告（2026-12-16）

- 审查角色：独立审查角色（与开发/主代理分离）。本次为只读复核：未修改实现、测试、既有报告、证据、清单或配置；未创建 commit；未执行发布/发送消息/修改 Git 身份；未读取或执行 `.legacy/pre-rebuild/`。本报告为唯一新增文件。
- 复核依据：ADR-0045 r5 冻结合同（`docs/adr/0045-m1-browser-boundary-contract.md`）、ADR-0048 v2 修订（`docs/adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md`）、ADR-0047 隔离环境（`docs/adr/0047-m1-browser-isolated-environment.md`）、上一轮独立审查报告（`docs/reviews/m1-browser-boundary-implementation-2026-12-16.md`）与开发修复记录（`docs/test-reports/m1-browser-boundary-review-fixes-2026-12-16.md`）。
- 复核结论摘要：**0 阻断、0 需修订、5 项非阻断观察；同意接受“受控浏览器边界 v1+v2 覆盖子集实现 Green”。** 该结论不等于 M1 首切片完整通过、B11 完整注入路径验收、M1 完整闭环或生产验收。详见第 4、5 节。

## 1. 审查对象与文件 SHA-256

以下 SHA-256 均由独立审查角色在 2026-12-16 复算，与修复记录/元数据/前次审查所载一致：

| 文件 | SHA-256 |
| --- | --- |
| `docs/reviews/m1-browser-boundary-implementation-2026-12-16.md` | `f725e63c9cb6d024e2aae791af634b0d02097409842457123620f37486591df4` |
| `docs/test-reports/m1-browser-boundary-review-fixes-2026-12-16.md` | `c82bcb925cd76e8f011306122a789abe8c11a32eca7cb545d03f12adfd925051` |
| `src/shadow_rpa/browser/boundary.py` | `bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe` |
| `src/shadow_rpa/browser/_network.py` | `195145f8b967df34dde9d23f5e5c517bb41824a420189b0b860e9a78278a60e2` |
| `src/shadow_rpa/browser/_fixture.py` | `670444b306d767bc378a479d570beece2e211cbabda93e19d9e3df3aec4b51f1` |
| `src/shadow_rpa/browser/_faults.py` | `68f5dc95de41f936e50f28956046487df6042646deb51e385a9743c5b8349edb` |
| `src/shadow_rpa/browser/__init__.py` | `fc329f355248f15d566d7bf0099a9f885ebd811f9faa98200d9fe38558b6aea2` |
| `tests/browser/test_controlled_store_adapter.py` | `1a5b067df85e33051875e85be12a485ba5ada6fa2dcc377a1ca80c3aaeac34b5` |
| `tests/security/test_restricted_execution.py` | `2b879531487d9ffdcc2a72854e80f4a4dbb269954bcb5f96447ec4457d387dff` |
| `docs/adr/0045-m1-browser-boundary-contract.md` | `651072a4b2546ef1320f2a5baea5678dae4290643d87640a3c44381db51d048f` |
| `docs/adr/0047-m1-browser-isolated-environment.md` | `5ff75245f64f432993328687798e03b7c5838cf6e79ba773a1f9efb940bfb760` |
| `docs/adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md` | `2d841f930cad30f4c7a41283596888bac9a6f7ac56294ac5a0776f62d3323674` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `docs/test-fixtures/controlled-browser-v2.json` | `9ecf9994ef36cc0e8d31df785c357ff263d1ba5ec481b855f210521379ef6651` |
| `docs/test-plans/m1-controlled-browser-boundary-v1.md` | `d24af4a10462677bb2c4575aefb05ffb596dbcf02e87186c19bc5fcc67cbac58` |
| `docs/test-reports/m1-browser-environment-readiness-2026-12-15.md` | `e523b6583dc4a20448805b3ae355719bd6b49bf68f5799ae175dc9c85d353685` |
| `.workbuddy-ai/memory/2026-12-16.md` | `a436d8639a49c057a43a49b3a1dea5d2bae42dc2f504d217737409a769efee9b` |

证据与受保护输入清单（独立复算均与元数据/记录一致）：

| 文件 | SHA-256 |
| --- | --- |
| `m1-browser-boundary-direct-red-2026-12-16.txt` | `8cf8997cc7861f29218f3fd2e31ebcba609fcd8c25dc7543d92d1b65bbaf3669` |
| `m1-browser-boundary-direct-red-2026-12-16.metadata.json` | `2a1a81cc8ff54dc8982d5e7cf9565a7a2910ed20d5d0b141330e77f89be9396a` |
| `m1-browser-boundary-r1-r5-red-browser-2026-12-16.txt` | `0f6908911443402e5d98478a906a9a21dcaf166fce99c0cff9cf3bd335bad94b` |
| `m1-browser-boundary-r1-r5-red-security-2026-12-16.txt` | `e778305f73df088db94342afe0f58f51910f76f7518c72d4bfe3694b6c93e232` |
| `m1-browser-boundary-r1-r5-red-2026-12-16.metadata.json` | `9b7c5b6969cedf00b3191ca21f35772b161623615e0b9bebd2358c825bc36111` |
| `m1-browser-boundary-green-container-direct-2026-12-16.txt` | `031d9870a0df60fef53e6943c3be1360b4e9fffe0fbc6f7488371146c8bf2df2` |
| `m1-browser-boundary-green-container-wrapper-2026-12-16.txt` | `c6e6d1b44a4abbeb58400c2bb781b0af96da145d4cd65a5f3335617e5ab699f9` |
| `m1-browser-boundary-green-container-direct-security-2026-12-16.txt` | `a8c1c614d64d51d06b86e2d60d8a14693b4e0e77b81efd68f7ad2d151c4e15bb` |
| `m1-browser-boundary-green-container-2026-12-16.metadata.json` | `8168b5e7a21827907341db9eef215ea29e8977945a8a8eaaf12c3cec70fb2bd7` |
| `m1-browser-boundary-review-green-unit-2026-12-16.txt` | `a69800a30c32b0a7f9eefb454d6a1f839c44061ee94e11a68cdefc53b768460e` |
| `m1-browser-boundary-review-green-spec-2026-12-16.txt` | `59d9f7a83abca9756c7e7b4a7c417a53bb42a8a3b62938db2baecf51e5a5a6d7` |
| `m1-browser-boundary-review-green-m0-2026-12-16.txt` | `71ea1e543829497d37e1bdf1904cbf1e2957abf3487edd195065afd2d43177a7` |
| `m1-browser-boundary-review-green-poetry-lock-2026-12-16.txt` | `a2428ed4ae02d9dbfff2895449321f5a297182c3fd189cddfe630c6e0fa76747` |
| `m1-browser-boundary-review-green-diff-check-2026-12-16.txt` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `m1-browser-boundary-review-green-host-2026-12-16.metadata.json` | `f472a3b27bdd83e419941e4e30836ec65ff0f35189b70ff7a5560d03e5575f16` |
| `s3-synthetic-row-shared-budget-successor-protected-inputs-v5-2026-12-16.json` | `c1e0385d2ef5499b7afcb725737638134cb2390e6ff030753e6c3b265491f916` |
| `s3-synthetic-row-shared-handoff-successor-protected-inputs-v5-2026-12-16.json` | `11680e34de820a5ce9017e7c70b63e7b669b518882aee056ab1f75ade04545ed` |
| `s3-synthetic-row-shared-budget-successor-protected-inputs-v4-2026-12-15.json` | `9802a4f2597260401ae66662abb3e0298e1e40e0bd66258c2056a482200ba106` |
| `s3-synthetic-row-shared-handoff-successor-protected-inputs-v4-2026-12-15.json` | `8b71afeb3d0bd86cb9ab1b034cb911d511e8856d9d7c6ec7aafc0180ac6dcbc6` |

历史证据与报告哈希未变：`m1-browser-boundary-green-container-2026-12-15.txt` `d113711d…`、对应 metadata `f300f909…`；`m1-browser-boundary-implementation-2026-12-15.md` `fe05c28c…`；上一轮审查报告 `f725e63c…`；v3 清单 budget `17c7ccd3…`、handoff `26845f24…`（与 v4 所记 `previous_manifest_sha256` 一致）。

## 2. 复核要点与发现

### 2.1 B1 修复（僵尸进程与清理收敛）

- 实现：`src/shadow_rpa/browser/boundary.py:706-724` 定义 `_DEAD_PROCESS_STATES = {"Z","X","x"}` 并解析 `/proc/<pid>/stat`（`rfind(")")` 后取 `state`、`pgid`、`starttime`，字段索引正确）；`_pgid_alive`（785-807）、`_group_member_pids`（831-846）、`_identity_matches`（810-828）、`_member_verified`（849-864）、`_find_browser_identity`（727-766）均排除死亡态。`_cleanup_browser`（2152-2222）先 `context.close()`，再按 `_pgid_alive` 判断；仅剩僵尸时视为已终止并清除 `browser_pending`，不再依赖 shell 回收孤儿进程。
- 独立实测：ADR-0047 隔离容器 `m1-pw-probe:local`（镜像 ID `sha256:dcd8fb15…` 与 ADR-0047 一致）直接以 `python` 为入口分别运行 `tests/browser` 与 `tests/security`，结果 36/36、13/13 全部 `ok`，无 skip、退出码 0（详见第 3 节）。
- 独立容器探针：构造进程组仅含两个 `Z` 僵尸（leader 与孙进程 `/proc/<pid>/stat` 状态均为 `Z`，pgid 相同），实测 `_read_proc_stat` 返回 `('Z', 7, 4904148)`、`_pgid_alive(pgid)=False`、`_group_member_pids(pgid)=[]`、`_member_verified(...)=False`；`/proc/<pid>/exe` 对僵尸不可读。僵尸组被正确判定为已终止，且不会遗漏仍存活成员（存活成员 `state not in {"Z","X","x"}` 时仍计入）。
- 证据一致性：`m1-browser-boundary-green-container-2026-12-16.metadata.json` 的 9 项输入哈希与当前文件一致；三个输出文件 SHA-256 与 metadata 一致；输出内容为直接 `python`（36 OK）、`sh -c` 包装（36 OK + 13 OK）、直接 `python` security（13 OK）。容器参数与 ADR-0047/metadata 一致（`--network none --read-only --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges:true --security-opt seccomp=unconfined --tmpfs /tmp --tmpfs /run --shm-size=512m`，只读挂载 `src`/`tests`/`docs/test-fixtures`）。
- 非阻断观察：`_pgid_alive` 在 `/proc` 不可用时回退 `os.killpg(pgid, 0)` 仍会把僵尸计为存活，且身份校验本身依赖 `/proc`；该实现限定 Linux/ADR-0047 环境，当前不构成问题。

### 2.2 R1–R5 与 N2/N5 修复

- **R1（密封类型复制/序列化）**：`boundary.py:77-113` 中 `_SealedMeta.__call__` 拒绝构造，`_Sealed` 拦截 `__new__`/`__copy__`/`__deepcopy__`/`__replace__`/`__reduce__`/`__reduce_ex__` 并抛 `TypeError`；内部经 `_new_sealed` 使用 `object.__new__`/`object.__setattr__` 构造。新增 `tests/browser/test_controlled_store_adapter.py:721-756` 对 9 个密封类型（`NetworkTargetDecision`、`BoundaryStartResult`、`BoundaryRun`、`PageHandle`、`PageOpenResult`、`NavigationResult`、`PageProbe`、`CleanupResult`、`BlockedAttempt`）执行 copy/deepcopy/pickle 断言 `TypeError`。主机探针与容器测试均通过；修复前 Red 中 27 个子测试 `ERROR`（`AttributeError`）与修复后 30 个子测试全过，证据真实有效。
  - **诚实说明**：`object.__new__(cls)` 仍可绕过 `_Sealed.__new__` 得到未初始化实例，并可用 `object.__setattr__` 伪造字段（主机实测 `object.__new__(B.NetworkTargetDecision)` 成功，伪造出 `NetworkTargetDecision(allowed=True, error_code=None, category=None)`；直接 `repr` 未初始化对象抛 `AttributeError`）。`cls(...)`、`cls.__new__(cls)`、子类化均抛 `TypeError`。该旁路与上一轮 N1 一致，不影响边界执行行为（无法伪造通过 `navigate` 校验的句柄/运行实例），继续列为**非阻断**（N1 未修改），但修复记录“统一拦截 `__new__`”应理解为类级 `__new__`，不能据此认为 `object.__new__` 旁路已关闭。
- **R2（规范化最终 URL 比较）**：`boundary.py:1622-1623` 改为比较 `state.origin + "/orders?page=" + str(page_index)`，不再比较原始 `target` 字符串。B02 测试（`tests/browser/test_controlled_store_adapter.py:174-177`）以 `http://[0:0:0:0:0:0:0:1]:<port>/orders?page=1` 验证规范化 IPv6 目标成功；B09 测试（`tests/security/test_restricted_execution.py:263-269`）以 `http://127.0.0.1:0<port>/orders?page=1` 验证前导零端口规范化成功。修复前 Red 两项均真实失败（`NAVIGATION_FAILED`），修复后通过，测试有效。
- **R3（导航时间预算优先级）**：`boundary.py:1502-1532` 在 `page.goto` 返回后先复核时钟非法/取消/总预算与导航预算，再处理 `goto_error`/请求准入 attempt（1533-1562）；因此时钟超限时直接返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`。B13 测试（`tests/browser/test_controlled_store_adapter.py:559-583`）在 `blocked_external_egress` 的 `goto` 期间由辅助线程推进 `ManualBoundaryClock` 2000ms（`max_navigation_ms=1000`），断言返回 `failed`/`BOUNDARY_TIME_BUDGET_EXCEEDED` 且已记录 1 条 `redirect` 尝试；修复前 Red 实际得到 `blocked`（`'blocked' != 'failed'`），修复后通过，确认命中目标分支。说明：`goto` 自身 `Timeout` 到 `BOUNDARY_TIME_BUDGET_EXCEEDED` 的映射仍在 attempts 汇总之后，但此时（手动时钟未推进）并不存在时钟预算超限，attempts 优先符合 ADR-0048 §2.1 汇总规则，不构成 R3 残留偏离。
- **R4（特殊用途地址拒绝表与 `2000::/3` 限定）**：`_network.py:21-35` 新增 IPv4 5 个前缀（`192.0.0.0/24`、`192.31.196.0/24`、`192.52.193.0/24`、`192.88.99.0/24`、`192.175.48.0/24`）与 IPv6 5 个前缀（`2001::/23`、`2001:db8::/32`、`2002::/16`、`2620:4f:8000::/48`、`3fff::/20`），并在 `_ipv6_public_category`（232-258）先拒绝 IPv4-mapped/compatible、过渡前缀与非 `2000::/3` 地址，再套特殊用途表与 `ipaddress` 属性检查。主机实测：`192.88.99.1`、`192.0.0.9`、`2001:20::1`、`2001:1::1`、`2620:4f:8000::1` 均 `non_public_address`；`2001:4860:4860::8888`、`2606:4700:4700::1111`、`2a00:1450:4001::200e`、`8.8.8.8`、`1.1.1.1`、`example.com` 均放行，未误伤普通公网单播地址。固定向量新增 5 组在修复前 Red 全部失败（`True is not False`），修复后通过。对 `192.0.0.0/24` 等特殊用途任播块的整段拒绝较 IANA“Globally Reachable”标注更保守，但符合合同“仅公网可聚合单播地址通过”，不视为误伤普通公网单播。非阻断观察：`3ffe::/16`（已退役 6bone，当前 IANA IPv6 特殊用途注册表未列，Python 3.12 `is_global=True`）及 `2000::/3` 内未分配段（如 `3000::/4`）仍会被放行；如后续要求“仅当前已分配公网单播”，可再补充拒绝项，当前不影响 `navigate`/请求准入（其只允许选定 loopback）。
- **R5（操作后时钟/取消/总预算复核）**：`open_page` 在 `context.new_page()` 后（1163-1176）复核时钟/取消/总预算，失败时关闭页面且不登记句柄；`_execute_navigation` 在触发完成标记等待返回后（1563-1604）及最终成功冻结前（1632-1662）复核时钟/取消/总预算与导航时限，并在标记等待循环（1402-1426）每轮检查。B13 两项新测试（`585-598`、`559-583`）修复前 Red 分别失败于 `opened.passed=True` 与 `status='blocked'`，修复后通过，确认命中新增后置检查。非阻断观察：两项测试用 2ms/5ms `threading.Timer` 与浏览器调用竞速，极端调度抖动下存在低概率不稳定；本次开发证据及本次独立运行均通过。
- **N2（故障接缝仅显式 `close()` 消费）**：`boundary.py:2277-2282`、`2309-2310` 仅在 `run is not None` 时消费 `cleanup_clock_invalid`/`cleanup_partial_temp_profile`，启动失败自动清理（`run=None`）不消费。容器探针同时 arm `cleanup_clock_invalid` 与 `harness_bind_failure`：启动返回 `HARNESS_START_FAILED`、`cleanup.closed=True/remaining=()`；随后正常启动并显式 `close()` 返回 `CLEANUP_INCOMPLETE` 且 `remaining=('browser_process','fixture_listener','temp_profile')`，证明故障未被启动清理误消费、仍按一次性语义作用于显式 `close()`。
- **N5（`_remove_tree` symlink TOCTOU）**：`boundary.py:663-684` 改为目录 fd 递归，`os.open(..., O_RDONLY|O_DIRECTORY|O_NOFOLLOW, dir_fd=...)`，symlink/非目录项仅 `unlink`，根目录同样以 `O_NOFOLLOW` 打开。容器探针实测：含目录、普通文件、指向外部目录与外部文件的 symlink 的树被清空，外部目录及 `keep.txt` 保留；对根为 symlink 的路径 `_remove_tree` 抛 `NotADirectoryError` 且未跟随、外部内容保留。无 symlink 跟随路径。

### 2.3 Red/Green 证据真实性

- 全部证据输出与 metadata 的 SHA-256 独立复算一致；metadata 中输出路径哈希、容器/主机输入哈希均一致。
- B1 既有 Red（`m1-browser-boundary-direct-red-2026-12-16.*`）：时间为 `02:33:35.417–02:33:50.665 UTC`，退出码 1，`Ran 33 tests`、`FAILED (failures=8)`，失败项为 B01、B02、B12 两项、B13 `max_browser_processes_policy_range`、B14 `cleanup_partial_temp_profile`、B14 `closed_run_state_matrix`、B15；输入哈希对应修复前 `boundary.py` `8fa0d64b…`、`_network.py` `2b9aa90e…`、旧测试 `14b6bc62…`，与修复记录及上一轮审查一致，均为清理失败（`cleanup.closed` 为 False）而非环境错误。
- R1–R5 修复前 Red：metadata 如实标注临时源码副本 `boundary.py` `41a2e24f437710c63792e905087c3f1c9d79b1cc6655ccdb0c4e5a0006910acb`、`_network.py` `2b9aa90e…`，说明为“已含 B1 修复、R1–R5 修复回退”的临时副本且不进入仓库；该哈希不等于审查时原始 `8fa0d64b…`，记录已如实披露，未冒充原始源码。输出显示 browser `Ran 36 tests`、`FAILED (failures=3, errors=27)`（失败为 B02、B13 两项；27 errors 为密封类型复制/序列化子测试，均为 `AttributeError`），security `Ran 13 tests`、`FAILED (failures=6)`（5 组特殊地址向量 + 前导零端口导航断言），时间窗与 metadata 一致（`02:39:47.420–02:40:00.378`、`02:40:00.389–02:40:05.238 UTC`），失败原因均为目标行为缺失，非依赖/权限/导入错误。
- 主机 Green metadata `inputs_stable=true`，`inputs_before`/`inputs_after` 19 项哈希均与当前文件实际哈希一致；输出文件哈希与 metadata 一致，结果为 unit 974 OK、spec 764 OK、M0 `ok=318 warnings=1 failures=0`、poetry `All set!`、diff-check 空输出。M0 `ok` 由 312 增至 318 的来源可精确对应为 6 个新 JSON（4 个新 metadata + 2 个 v5 清单）。

### 2.4 v5 successor 受保护输入清单

- supersede 关系：budget v5 `supersedes` 链通过 `m1_browser_boundary_review_fix_successor.previous_manifest` 指向 budget v4，其 `previous_manifest_sha256` 为 `9802a4f2…`，与现存 budget v4 实际哈希一致；handoff v5 同理指向 handoff v4，`previous_manifest_sha256` 为 `8b71afeb…`，与实际一致。v4 的 `m1_browser_boundary_successor.previous_manifest_sha256` 亦与现存 v3 实际哈希一致（budget `17c7ccd3…`、handoff `26845f24…`）。v4 及更早清单保留原字节（哈希与上一轮审查记录一致）。
- 变更范围：budget v5 共 61 条 `sha256` 条目、handoff v5 共 47 条，均与 v4 条目集合相同，无增删；仅变更 `src/shadow_rpa/browser/boundary.py`、`src/shadow_rpa/browser/_network.py` 以及必要传递守卫测试（budget 变更 `tests/spec/test_durable_rejection_handoff_spec.py`、`tests/spec/test_rejected_batch_stop_spec.py`；handoff 变更 `tests/spec/test_rejected_batch_stop_spec.py`），并新增 `m1_browser_boundary_review_fix_successor` 块，其余继承字段与 v4 相同。`exact_src_files` 24 项与当前 `src` 文件集合完全一致。`docs/traceability.csv` 原始哈希与清单条目不同属既有 `protected_input_bytes` 归一化约定，spec 测试已验证归一化后匹配。
- 6 个规格守卫：2 个清单型测试（`test_attempt_receipt_budget_spec.py`、`test_durable_rejection_handoff_spec.py`）改指 v5，budget 条目数断言保持 61；4 个内嵌 `PROTECTED_INPUTS` 测试（`test_rejected_batch_stop_spec.py`、`test_safety_incident_spec.py`、`test_step_service_linkage_spec.py`、`test_terminal_attempt_cleanup_spec.py`）将 browser 源哈希更新为当前值，`safety_incident` 条目数断言保持 27，源文件集合断言保持。未发现删除断言、跳过测试或改写历史清单/证据；`tests/browser` 中仅保留环境缺 IPv6 时的 `skipTest`（本次容器未跳过）。spec 764/764 通过。

### 2.5 报告与状态表述

- 修复记录第 1–5 节的源码/测试/清单哈希、命令、时间窗、退出码与结果均与元数据/输出一致；未夸大覆盖范围。
- 修复记录状态行、§6，测试计划补录（第 65 行）、就绪报告 §8 与记忆文件均明确“独立复核尚未完成、切片未宣布通过、B11 完整注入路径与完整 M1 闭环/生产验收未完成”，并保留 N1/N3/N4 为未修改的非阻断项；未误称完整覆盖或业务验收。
- 轻微表述观察：修复记录 §1 R1 写“覆盖 9 类结果的 3 种复制/序列化操作”，实际测试包含 `BoundaryRun`/`PageHandle` 两个非结果类型（9 个密封类型总计）；R3 写“超时分支直接返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`”，精确路径为 `goto` 后置时钟/预算复核先于 `goto_error`/attempt 汇总。均不影响结论。

## 3. 本次独立实际执行的命令、时间窗与结果

以下均为 2026-12-16 UTC 独立执行（未修改仓库文件；容器内未用 `sh -c` 包装直接以 `python` 为入口）：

| 命令 | 时间窗（UTC） | 退出码 | 结果 |
| --- | --- | --- | --- |
| 容器 `m1-pw-probe:local`（ADR-0047 参数，只读挂载 `src`/`tests`/`docs/test-fixtures`）直接运行：`python -m unittest discover -s tests/browser -v` | `02:44:30.552616–02:44:44.269315` | 0 | `Ran 36 tests`，`OK`，36 项 ok，无 skip |
| 容器同参数直接运行：`python -m unittest discover -s tests/security -v` | `02:44:48.916857–02:44:53.543727` | 0 | `Ran 13 tests`，`OK`，13 项 ok，无 skip |
| 容器独立探针（B1 僵尸组、N5 symlink 树、N2 故障消费范围） | 约 `02:45 UTC` | 0 | 见 2.1/2.2：僵尸组判定已终止；symlink 不跟随且外部内容保留；启动失败清理不消费 cleanup 故障、显式 `close()` 才消费 |
| `.venv/bin/python -B -m unittest discover -s tests/unit -v` | `02:44:58.084801–02:44:58.795124` | 0 | `Ran 974 tests`，`OK` |
| `.venv/bin/python -B -m unittest discover -s tests/spec -v` | `02:44:58.869528–02:45:03.571914` | 0 | `Ran 764 tests`，`OK` |
| `.venv/bin/python -B tools/check_m0.py` | `02:45:03.861258–02:45:04.720378` | 0 | `SUMMARY ok=318 warnings=1 failures=0` |
| `~/.local/bin/poetry check --lock` | `02:45:04.808378–02:45:05.440393` | 0 | `All set!` |
| `git diff --check` | `02:45:05.442349–02:45:05.470412` | 0 | 无输出（无空白错误） |
| 主机只读探针：密封类型 copy/deepcopy/pickle、`object.__new__`、`check_network_target` 特殊/公网地址 | 约 `02:45 UTC` | — | copy/deepcopy/pickle 均抛 `TypeError`；`cls.__new__`/子类化抛 `TypeError`；`object.__new__` 旁路仍可伪造字段；R4 特殊地址拒绝、普通公网地址放行（详见 2.2） |

## 4. 问题列表

### 阻断（0）

无。

### 需修订（0）

无。上一轮 B1、R1–R5 已按要求修复并通过独立复核；N2、N5 修复有效。

### 非阻断观察（5）

1. **N1 保留：`object.__new__` 旁路仍可伪造密封对象字段。** 位置：`boundary.py:88-128`。`object.__new__(cls)` 不经 `_Sealed.__new__`，配合 `object.__setattr__` 可构造带任意字段的结果对象（主机实测可伪造 `NetworkTargetDecision`）；无法绕过 `BoundaryRun`/`PageHandle` 的运行期归属校验，与上一轮 N1 同级别，保留为后续合同/实现加固项。
2. **R4 残余覆盖边界：`3ffe::/16` 与 `2000::/3` 内未分配段仍被 `check_network_target` 视为允许。** 位置：`_network.py:28-35, 232-258`。这些不属于当前 IANA 特殊用途注册表条目，且不影响 `navigate`/请求准入（仅允许选定 loopback）；若后续要求仅放行当前已分配公网单播，可补充拒绝表。
3. **`_cleanup_browser` 极窄竞态：** `boundary.py:2169-2222` 在初始等待后若主进程身份不匹配且 `_group_member_pids(pgid)` 恰好为空（进程组刚退出），函数直接返回而保留 `browser_pending=True`，可能导致一次 `close()` 失败关闭式返回 `CLEANUP_INCOMPLETE/remaining=("browser_process",)`；属于 fail-closed 且窗口极窄，建议后续在 members 为空时复核 `_pgid_alive` 并清除 pending。
4. **B13 新增测试的时序敏感性：** `tests/browser/test_controlled_store_adapter.py:570,590` 使用 5ms/2ms `Timer` 与浏览器调用竞速，高负载下理论上有低概率抖动；本次及开发记录运行均通过，可后续考虑用更确定性的同步接缝。
5. **文档表述细节：** 修复记录 R1“9 类结果”实际含 `BoundaryRun`/`PageHandle`；R3“超时分支直接返回”精确为 `goto` 后置时钟/预算复核先于 `goto_error`/attempt；M0 `ok` 增加 6 可明确为 4 个新 metadata JSON + 2 个 v5 清单。均为措辞精度，不影响事实与结论。

## 5. 结论

- **阻断项：0。需修订项：0。** B1 僵尸进程修复在直接以 `python` 为入口的 ADR-0047 隔离容器中真实有效（36/36 + 13/13，无 skip），R1–R5 与 N2、N5 修复经实现审查、新增行为测试、Red/Green 证据复核与独立探针确认；证据、元数据、v5 successor 清单及历史证据哈希一致，主机回归可复现（unit 974、spec 764、M0 `ok=318 warnings=1 failures=0`、poetry 锁检查与 `git diff --check` 通过）。
- **同意接受“受控浏览器边界 v1+v2 覆盖子集实现 Green”。** 该结论仅针对 ADR-0045 v1 覆盖项与 ADR-0048 v2 新增覆盖子项的实现与证据；**不等于** M1 首切片完整通过、B11 DSL/适配器/发行配置完整注入路径验收、完整 M1 闭环、业务批准或生产验收，完整 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run。
- 遗留需修订项：无。保留非阻断项为上述 N1/N3/N4（其中 N1 含 `object.__new__` 旁路）及本次新增的非阻断观察 2–5，供后续合同/实现与测试稳健性改进。
- 本报告不修改任何实现、测试、证据或清单，未创建 commit；独立复核完成状态以本报告为准。
