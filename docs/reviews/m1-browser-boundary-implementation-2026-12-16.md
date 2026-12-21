# M1 首切片受控浏览器边界实现独立审查报告（2026-12-16）

- 审查角色：独立审查角色（与开发/主代理分离）。未修改实现、测试、依赖或历史证据；未创建 commit；未读取/执行 `.legacy/pre-rebuild`。本报告为唯一写入文件。
- 审查依据：ADR-0045 r5 冻结合同（`docs/adr/0045-m1-browser-boundary-contract.md`）、ADR-0048 v2 修订（`docs/adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md`）、ADR-0047 隔离环境、实现与证据报告（`docs/test-reports/m1-browser-boundary-implementation-2026-12-15.md`）。
- 审查结论摘要：**存在 1 项阻断、5 项需修订、5 项非阻断问题；不建议在当前状态下接受实现 Green。** 详细见第 3、4 节。不宣布完整 M1、B11 完整注入路径、业务批准或生产验收。

## 1. 审查对象与文件 SHA-256

| 文件 | SHA-256 |
| --- | --- |
| `src/shadow_rpa/browser/boundary.py` | `8fa0d64b2ceaa2bec94bd4c3eee11253e3fdfb500017d4ee3bcdaeb287d05cfc` |
| `src/shadow_rpa/browser/_network.py` | `2b9aa90e3d91cc50c1d0eea02e33938aae8bc30a20bca1cc0e8dd7d4a7ecd05f` |
| `src/shadow_rpa/browser/_fixture.py` | `670444b306d767bc378a479d570beece2e211cbabda93e19d9e3df3aec4b51f1` |
| `src/shadow_rpa/browser/_faults.py` | `68f5dc95de41f936e50f28956046487df6042646deb51e385a9743c5b8349edb` |
| `src/shadow_rpa/browser/__init__.py` | `fc329f355248f15d566d7bf0099a9f885ebd811f9faa98200d9fe38558b6aea2` |
| `tests/browser/test_controlled_store_adapter.py` | `14b6bc6281f2e5053b032484824b5b4b7358ed9fecf87fa1320a2ee057058f38` |
| `tests/security/test_restricted_execution.py` | `ce669d40b39000e7f872bfcd54ddcf142705bc126b33f0c33d6c8d1c1badf6ad` |
| `docs/adr/0045-m1-browser-boundary-contract.md` | `651072a4b2546ef1320f2a5baea5678dae4290643d87640a3c44381db51d048f` |
| `docs/adr/0047-m1-browser-isolated-environment.md` | `5ff75245f64f432993328687798e03b7c5838cf6e79ba773a1f9efb940bfb760` |
| `docs/adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md` | `2d841f930cad30f4c7a41283596888bac9a6f7ac56294ac5a0776f62d3323674` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `docs/test-fixtures/controlled-browser-v2.json` | `9ecf9994ef36cc0e8d31df785c357ff263d1ba5ec481b855f210521379ef6651` |
| `docs/test-reports/m1-browser-boundary-implementation-2026-12-15.md` | `fe05c28cda6001dea30d4b105a5d3628c29932f7cbd8650b7a2f1fd253424c6c` |

证据文件哈希（独立复算均与报告/元数据一致）：容器 Green 输出 `d113711d7c3707613ee5b06435c63ecbbd3003aaaef0faea2a2a7c7b91691a02`；容器元数据 `f300f909e631882b33588a1075f7bad0d90512e76a07746c92a58dc261a3a568`；主机 unit `6166fe6328e29331d8b0a34e2341c6d24823063b30ea731d2e1e519de92fcf9c`；spec `85b0e456a7419f27ae4c85cbe53e4ea57615a5b361d50d37793125df9f96c783`；M0 `5e57ba883de0ed3061fb94cae6b9b2af7c675bc0cce6be95419c588886494f6c`；poetry-lock `a2428ed4ae02d9dbfff2895449321f5a297182c3fd189cddfe630c6e0fa76747`；diff-check `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`；v4 budget `9802a4f2597260401ae66662abb3e0298e1e40e0bd66258c2056a482200ba106`；v4 handoff `8b71afeb3d0bd86cb9ab1b034cb911d511e8856d9d7c6ec7aafc0180ac6dcbc6`。

## 2. 复核要点

### 2.1 ADR-0045 §2–§8 冻结合同

- **§2 唯一公开 API 与精确类型**：`boundary.__all__` 精确为 16 个名称；包根 `__init__.py` 不导出名称；`BoundaryScope`/`BoundaryPolicy` 为 `frozen=True, slots=True, kw_only=True` 数据类、字段无默认、构造不抛业务异常；`start_boundary_run`/`check_network_target`/run 方法均为关键字限定必需参数；`SystemBoundaryClock`/`ManualBoundaryClock`/`CancelSignal` 拒绝子类、duck type、dict、callable。结果类型、`BoundaryRun`、`PageHandle` 直接 `cls()`/关键字实例化与子类化均抛 `TypeError`，`PageHandle` 按内部 run 身份与页索引相等/哈希。**偏离**：`copy.copy`/`copy.deepcopy`/pickle 复制路径抛 `AttributeError` 而非合同要求的 `TypeError`（见 R1）。
- **§3 结果字段与状态矩阵**：字段集合、状态枚举、错误码 21 项、category 18 项、`reason_code` 仅 `"login"`、`CleanupResult.remaining` 固定顺序、`BlockedAttempt` 结构、`NetworkTargetDecision` 三元关系均符合；错误分支 `rows=()`、`is_true_zero=False`、已观察字段保留基本符合。**未覆盖矩阵组合**：结构/结束标志存在但 `end_of_pages=false` 且空行时返回 `ADAPTER_STRUCTURE_ERROR` 同时 `structure_valid=True/load_complete=True/end_of_pages=False`（见 N3）。
- **§4 创建/首错/预算**：步骤 1–9 顺序（签名→原生类型/精确对象→策略范围→活跃 run_id→fixture/case→host→时钟首采样→取消→环境资格）与结果 `run_id`/`cleanup` 快照符合；`_POLICY_RANGES` 与 scope UUID/文本规则符合；`strict >` 总/启动/操作/加载/清理预算与 sticky 优先级 `取消 > 总时限 > 通道不支持` 在方法入口顺序正确；`SystemBoundaryClock`/`ManualBoundaryClock`/`CancelSignal` 线程安全；启动失败自动清理并保留原始失败码。**偏离**：`open_page` 在 `context.new_page()` 后、`navigate` 在触发标记等待成功返回前未再次采样时钟/取消/总预算（见 R5）；`_execute_navigation` 超时分支与请求准入拒绝的优先级偏差（见 R3）。
- **§5 目标/准入**：`_network.parse_target`/`_normalize_host` 对大小写、尾点、IDNA/punycode、非 ASCII、空白/反斜杠/percent/zone id、非规范 IPv4（八进制/十六进制/整数/前导零/非四段）、方括号 IPv6 严格解析与压缩、IPv4-mapped/compatible、6to4/Teredo/NAT64、scheme/port/userinfo 混淆、固定向量均通过（含 `production` 明文 http）。`navigate` 预准入精确 `/orders?page=N`、端口/主机/页号/片段/重复参数检查与 `BlockedAttempt(phase="pre_navigation")` 符合；请求准入 category 顺序与顶层/iframe/子资源/WS/后台/3xx/下载/弹窗映射经 v1+v2 用例验证符合；`accept_downloads=False`、`service_workers="block"`、`route_web_socket`、`chromium_sandbox=True` 且无 `--no-sandbox` 参数。**偏离**：最终 URL 与原始 `target` 字符串比较导致规范化合法的非规范 IPv6/前导零端口目标被误判 `NAVIGATION_FAILED`（见 R2）；`check_network_target` 对部分 IANA 特殊用途非公网地址放行（见 R4）。
- **§6 探针**：会话→店铺身份→结构/结束→加载完成→行的固定顺序；`session_invalid` 先于身份/结构返回 `waiting_human/login`；`selector_drift`/`missing_end_flag` 返回 `ADAPTER_STRUCTURE_ERROR`；`delayed_load` 超时返回 `BOUNDARY_TIME_BUDGET_EXCEEDED` 且非真零；`iframe_rows` 从同源 iframe 读取；仅 `empty_page` 全条件满足才 `true_zero`；`rows` 取 `data-order-id` 文档顺序。基本符合。
- **§7 生命周期与清理**：`run_id` 进程内活跃唯一、关闭后可复用但旧句柄因 run 实例绑定失效；跨 run 句柄拒绝；关闭后方法矩阵与幂等缓存符合；临时根/profile `0700` 与 euid 校验、创建时记录 `lstat` dev/ino/uid/mode、清理前重新核对目录/非 symlink/dev/ino/uid 并限制在根内；监听 socket inode 校验；浏览器进程身份记录 pid/pgid/exe/starttime 并在终止前核对，不匹配不终止；启动失败清理保留原错误码；`close()` 不返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`，时钟非法返回 `CLEANUP_INCOMPLETE`。**阻断偏离**：进程组存活判定把僵尸进程当作仍存活，`_member_verified` 对僵尸 `/proc/pid/exe` 读取失败，导致 `close()` 在容器直接以 Python 为 PID 1 运行时返回 `CLEANUP_INCOMPLETE`/`remaining=("browser_process",)`，8 项行为测试失败（见 B1）。另见 `_remove_tree` 的 symlink TOCTOU 风险（N5）。
- **§8 脱敏**：模块不写日志；结果/run/PageHandle `repr`/`str` 仅含固定字段，不含 URL、origin、路径、页面内容、异常文本或未知输入；B15 验证通过。**非阻断暴露面**：`BoundaryRun._impl` 私有槽可直接取得 `_RunState` 及 Playwright `pw`/`context`/页面对象（见 N1）。

### 2.2 ADR-0048 v2 行为与故障注入接缝

- v1 接受集合与固定事实保持不变；v2 新增 10 个 case 及 `fixture_id="controlled-orders-v2"` 接受集合符合；`missing_required_field` 等仍 `FIXTURE_CASE_UNKNOWN`。
- v2 触发页面与固定事实（`missing_end_flag`、`egress_iframe`、`egress_subresource` 3 条外源、`egress_websocket`、`egress_service_worker`、`egress_background`、`redirect_same_origin`、`redirect_ambiguous_target`、`download_attempt`、`popup_attempt`）与 fixture JSON 及 ADR-0048 一致；触发完成标记轮询 ≤50ms、遵守时钟/取消/预算；重定向优先于目标判定且不解析 Location；`egress_service_worker` 无 `BlockedAttempt`、无泄漏行 `SYN-EGRESS-LEAK`；下载无落盘文件；弹窗不逃逸并关闭 popup 页面；`blocked_attempts` 按发生顺序追加、结果 category 取首条 request_admission 类别。
- `_faults.py` 为私有模块，不从包根或 `boundary.__all__` 导出；`arm_fault(name, *, count=1)`/`clear_faults()` 校验（非原生 str、未知名称、bool/float/负 count）与一次性/线程安全符合；5 个允许名称的注入结果与 ADR-0048 表一致（`live_browser_instances`、`harness_bind_failure`、`browser_launch_failure`、`cleanup_partial_temp_profile`、`cleanup_clock_invalid`）。**非阻断偏离**：`cleanup_*` 故障在启动失败自动清理中也会被消费，不完全限定于“下一次 `close()`”；`cleanup_partial_temp_profile` 通过跳过删除而非实际尝试删除失败实现（见 N2）。
- 运行期未覆盖通道的粘性 `NETWORK_CHANNEL_UNSUPPORTED` 分支代码存在但当前 v2 固定触发均被覆盖，无公开触发入口可命中该分支；未发现绕过。

### 2.3 证据真实性与保护输入维护

- 独立复算：容器/主机 Green 输出文件哈希与元数据一致；主机元数据 19 项输入、容器元数据 4 项输入与当前文件哈希一致；容器元数据实际命令为 `sh -c "python -m unittest discover -s tests/browser -v; a=$?; python -m unittest discover -s tests/security -v; b=$?; exit $((a||b))"`，输出 33+13 OK 且无 skip；报告第 2 节表格写为裸 `python -m unittest ...`，与元数据的 `sh -c` 包装不一致（该差异与 B1 直接相关）。
- v4 successor 清单：budget/handoff v4 均在 v3 基础上仅新增 5 个 `src/shadow_rpa/browser/` 条目并更新必要 transitive guard 哈希（budget 更新 `test_rejected_batch_stop_spec.py` 与 `test_durable_rejection_handoff_spec.py`；handoff 更新 `test_rejected_batch_stop_spec.py`），`exact_src_files` 增加 5 项且与当前 `src` 文件集合一致；`previous_manifest_sha256` 与现存 v3 文件实际哈希一致（budget `17c7ccd3...`、handoff `26845f24...`），v3 及更早清单原字节未被改写；清单中 `docs/traceability.csv` 哈希经 `protected_input_bytes` 归一化后匹配（spec 测试通过）。
- 6 个守卫测试：2 个清单型测试改指 v4，budget 条目数断言 56→61；4 个内嵌 `PROTECTED_INPUTS` 追加 5 个 browser 源路径与哈希，`safety_incident` 条目数 22→27；未发现删除断言、跳过测试或改写历史清单/证据；仅 `tests/browser/test_controlled_store_adapter.py:163` 保留环境缺 IPv6 时 `skipTest`（本次容器未跳过，33 项全部执行）。
- 报告第 5 节如实列出独立实现审查未完成、B11 完整注入路径、M1 完整闭环、宿主直接运行与提交状态；未将 v1+v2 覆盖子集宣称为完整 M1 或生产验收。但报告未披露直接裸命令容器运行失败（B1）及证据对 `sh` 包装的依赖，证据稳健性不足。

## 3. 实际执行的命令、时间窗与结果

以下均为 2026-12-16 UTC 独立执行（未修改仓库文件）：

| 命令 | 时间窗（UTC） | 退出码 | 结果 |
| --- | --- | --- | --- |
| `~/.local/bin/poetry run python -B -m unittest discover -s tests/spec` | 02:28:03.270–02:28:08.952 | 0 | Ran 764 tests, OK |
| `~/.local/bin/poetry run python -B -m unittest discover -s tests/unit` | 02:28:09.161–02:28:10.347 | 0 | Ran 974 tests, OK |
| `~/.local/bin/poetry run python -B tools/check_m0.py`；`~/.local/bin/poetry check --lock`；`git diff --check` | 02:31:44.640–02:31:46.771 | 0 / 0 / 0 | `SUMMARY ok=312 warnings=1 failures=0`；`All set!`；无空白错误输出 |
| 容器（`m1-pw-probe:local`，参数按 ADR-0047/metadata）：`sh -c "python -m unittest discover -s tests/browser -v; ... tests/security -v; ..."` | 02:28:16.753–02:28:36.982 | 0 | browser Ran 33 tests OK；security Ran 13 tests OK（33+13 通过，无 skip） |
| 容器同参数直接运行：`python -m unittest discover -s tests/browser` | 02:31:46.998–02:32:01.510 | 1 | Ran 33 tests, **FAILED (failures=8)**：B01、B02、B12 两项、B13 `max_browser_processes_policy_range`、B14 `cleanup_partial_temp_profile`（`remaining=('browser_process','temp_profile')` 期望 `('temp_profile',)`）、B14 `closed_run_state_matrix`、B15；均为 `close()` 返回 `closed=False/CLEANUP_INCOMPLETE/remaining=('browser_process',)` 相关 |
| 容器同参数直接运行：`python -m unittest discover -s tests/security` | 同审查窗口（约 02:30 UTC） | 0 | Ran 13 tests, OK |
| 容器/宿主只读探测：`copy.copy`/`deepcopy`/`pickle`、非规范 IPv6 目标导航、`check_network_target("http://192.88.99.1/")`、`check_network_target("http://[2001:20::1]/")` | 02:29–02:33 | — | 复制抛 `AttributeError`；非规范 IPv6 目标预准入通过但导航返回 `NAVIGATION_FAILED/browser_navigation_failed`；两个特殊地址返回 `allowed=True` |

## 4. 发现的问题

### 阻断（1）

**B1. 清理把进程组中的僵尸子进程判为仍存活，导致 `close()` 返回 `CLEANUP_INCOMPLETE`，直接容器命令下 8/33 行为测试失败。**
- 位置：`src/shadow_rpa/browser/boundary.py:751-762`（`_pgid_alive` 以 `os.killpg(pgid, 0)` 判断，僵尸进程仍返回成功）、`boundary.py:801-814`（`_member_verified` 对僵尸进程读取 `/proc/<pid>/exe` 失败返回 False）、`boundary.py:2028-2098`（`_cleanup_browser` 在 `context.close()` 后主进程退出、同进程组渲染子进程被 PID 1 收养成为僵尸；`_identity_matches` 为 False，`_member_verified` 为 False，不发送 SIGKILL 且无法清除 `browser_pending`）。
- 场景：在 ADR-0047 隔离容器中直接以 `python -m unittest discover -s tests/browser` 运行（Python 为 PID 1，不回收被收养的孤儿僵尸），B01/B02/B12/B13/B14/B15 共 8 项失败；`cleanup_partial_temp_profile` 还得到 `remaining=('browser_process','temp_profile')` 而非 ADR-0048 要求的 `('temp_profile',)`。改用 `sh -c "python -m unittest ..."` 时 PID 1 为 `sh`，其回收孤儿进程使测试通过，说明现有 Green 证据依赖 shell 包装且未覆盖直接运行路径。
- 合同：ADR-0045 §7（`boundary.py` 合同第 256–257 行）要求清理自有子进程后成功返回 `closed=True, error_code=None, remaining=()`；`remaining` 仅用于“仍存活/仍有登记子进程”，僵尸是已终止进程，不应作为存活进程。需按 `/proc/<pid>/stat` 状态识别 `Z`/`X` 僵尸（或等价回收/子进程收割），并确保 `_pgid_alive`/身份校验/清理等待正确收敛。

### 需修订（5）

**R1. 密封结果类型的复制/序列化路径抛 `AttributeError` 而非合同要求的 `TypeError`。**
- 位置：`src/shadow_rpa/browser/boundary.py:77-110`（`_SealedMeta.__call__` 仅拦截 `cls(...)`；`copy.copy`/`deepcopy`/`pickle` 经 `__reduce_ex__` 调用 `cls.__new__` 后由 `_Sealed.__setattr__` 抛 `AttributeError: ... is immutable`）。
- 场景：`copy.copy(check_network_target(mode="ordinary", target="https://example.com/"))`、`copy.deepcopy(...)`、`pickle.loads(pickle.dumps(...))` 均抛 `AttributeError`；合同 §2（第 52 行）明确“直接实例化（含关键字/位置/复制）必须抛 `TypeError`”。另 `object.__new__(NetworkTargetDecision)` 可得到未初始化对象，建议一并封堵复制/序列化/默认 `__new__` 入口。

**R2. `navigate` 最终 URL 与原始 `target` 比较，拒绝规范化后合法的目标。**
- 位置：`src/shadow_rpa/browser/boundary.py:1527-1538`（第 1530 行 `final_url != target`）。
- 场景：容器内 `host="::1"`、`baseline`，`target=f"http://[0:0:0:0:0:0:0:1]:{port}/orders?page=1"` 通过 §5.2 预准入（host 规范化为 `::1`），浏览器加载成功但 `page.url` 为规范形式 `http://[::1]:<port>/orders?page=1`，与原始 target 不等，返回 `failed/NAVIGATION_FAILED/browser_navigation_failed`；前导零端口 `http://127.0.0.1:0<port>/orders?page=1` 同样失败。合同 §5.2 第 8 步要求最终 URL 等于 `origin + "/orders?page=" + N`，应比较规范化后的期望 URL 而非原始输入字符串。

**R3. 导航执行后时间预算超限与请求准入拒绝的优先级与合同不一致。**
- 位置：`src/shadow_rpa/browser/boundary.py:1457-1471`（超总/操作预算时若有本次 request_admission attempt 先返回 `_blocked_result`）及 `1472-1484`（`goto` 超时/错误且存在 attempt 时先返回 blocked）；对比 `boundary.py:1347-1351` 触发标记等待超时直接返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`。
- 场景：ManualBoundaryClock 在 `page.goto` 期间被辅助线程推进超过 `max_total_ms`/`max_navigation_ms`，同时本次导航已记录 egress `BlockedAttempt`；合同 §4.2 第 6 步与 §4.3 固定优先级要求时间预算错误（`BOUNDARY_TIME_BUDGET_EXCEEDED`）优先于后续执行/准入结果，但当前返回 `NETWORK_TARGET_BLOCKED`。建议统一为时间预算优先（与标记等待路径一致）或明确并记录合同优先级。

**R4. `check_network_target` 放行部分 IANA 特殊用途/非公网地址。**
- 位置：`src/shadow_rpa/browser/_network.py:190-203`（IPv4 仅依赖 `is_global/is_private/is_reserved/is_multicast/...`）、`_network.py:215-236`（IPv6 同理）。
- 场景：容器/宿主实测 `check_network_target(mode="ordinary", target="http://192.88.99.1/")` 与 `http://[2001:20::1]/` 均返回 `allowed=True, error_code=None, category=None`；`192.88.99.0/24`（已弃用 6to4 relay anycast）与 `2001:20::/28`（ORCHIDv2）在 Python 3.12 `ipaddress` 中 `is_global=True`，但不属于公网可聚合单播。合同 §5.1 第 3 步要求“仅公网可聚合单播地址通过”，其他非公网/保留地址应返回 `non_public_address`；建议补充显式 IANA special-purpose 前缀拒绝表。

**R5. `open_page` 及导航触发标记等待成功后缺少“操作后”时钟/取消/总预算复核。**
- 位置：`src/shadow_rpa/browser/boundary.py:1104-1123`（`context.new_page()` 返回后直接登记并返回成功，未再采样时钟/取消/总预算）；`boundary.py:1338-1362` 与 `1502-1542`（标记等待返回 None 后仅检查 attempts/status/final_url，未在结果冻结前再次检查取消/时钟/总预算）。
- 场景：辅助线程在 `new_page()` 或标记等待期间设置 `CancelSignal` 或将 `ManualBoundaryClock` 推进超过 `max_total_ms`/`max_navigation_ms`，操作仍可能返回 `passed=True`。合同 §4.3 第 177 行要求每次外部调用/浏览器操作/等待循环和结果冻结前后检查时钟与取消。

### 非阻断（5）

**N1. `BoundaryRun._impl` 私有槽可取得内部 `_RunState`（含 Playwright `pw`/`context`/页面对象）；`object.__new__` 可绕过常规构造检查。**
- 位置：`boundary.py:1047-1049`、`boundary.py:861-868`。公开合同要求 `PageHandle` 不透明且不暴露 Playwright 对象、模块不提供第二套入口或任意回调；虽然 `_impl` 为私有命名且非公开 API，但直接访问 `run._impl.context` 可绕过边界封装。建议加固（如不把 Playwright 对象挂在可从 `BoundaryRun` 触达的槽中或使用不可访问闭包状态），并考虑阻止 `object.__new__` 伪造未初始化结果对象。

**N2. 故障注入接缝的作用域与语义偏差。**
- 位置：`boundary.py:2153-2158`、`2184-2188`。`cleanup_clock_invalid`/`cleanup_partial_temp_profile` 在启动失败自动清理（`start_boundary_run` 调用 `_perform_cleanup(state, run=None)`）时也会被消费，不完全限定 ADR-0048 所述“下一次 `close()`”；`cleanup_partial_temp_profile` 通过跳过 `_cleanup_temp` 模拟删除失败，而非实际尝试删除失败，会在 `/tmp` 遗留临时目录/根（容器内不可见但非等价语义）。未影响公开 API 或安全属性。

**N3. 探针“结构有效、结束标志为 false 且空行”的分支字段组合不在 §3.4 状态矩阵中。**
- 位置：`boundary.py:1857-1871`。该分支返回 `rejected/ADAPTER_STRUCTURE_ERROR` 且 `structure_valid=True, load_complete=True, end_of_pages=False, rows=()`；合同 §3.4 仅定义 `ADAPTER_STRUCTURE_ERROR` 时 `structure_valid=False, load_complete=False, end_of_pages=None`。当前固定 fixture 无此触发，建议在合同或实现中明确该组合（不可判 `true_zero` 的方向正确）。

**N4. 环境资格自检只检查 `/proc/net/route`、`/proc/net/ipv6_route`、`/proc/net/dev`，未显式验证全部通道能力与 DNS/连接前拒绝证明。**
- 位置：`boundary.py:569-589`、`1879-1890`。当前依赖 ADR-0047 容器 `--network none` 与 Playwright 固定版本能力，运行期 v1/v2 触发用例实际验证了各通道；但若在其他环境运行，`_check_network_namespace` 不能单独证明 service worker/WebSocket/下载/后台流量覆盖。建议补充自检或明确限定仅支持 ADR-0047 环境。

**N5. `_remove_tree` 存在 stat 到递归之间的 symlink TOCTOU 窗口。**
- 位置：`boundary.py:645-656`（先 `entry.stat(follow_symlinks=False)`，随后按 `entry.path` 递归/删除；若目录项在检查后被替换为 symlink，`os.scandir(entry.path)` 会跟随链接）。扫描时已识别 symlink 则安全 unlink，且根/profile 已做 lstat 身份核对；当前本地测试环境风险低，但合同 §7 要求“不跟随 symlink”，建议使用目录 fd / `O_NOFOLLOW` 或再次 lstat 核对。

## 5. 结论

- **不建议在当前状态下接受实现 Green 并进入下一候选切片。** 阻断项 B1 使合同 §7 清理语义在容器直接以 Python 为 PID 1 运行时失效，并导致文档所列行为测试命令（裸 `python -m unittest discover -s tests/browser`）8/33 失败；现有 Green 证据仅在 `sh -c` 包装下成立，且报告/元数据命令表述不一致。需修订项 R1–R5 亦涉及冻结合同的复制异常类型、规范化 URL 比较、时间预算优先级、非公网地址分类和操作前后检查。
- 修复 B1 后建议在隔离容器分别以直接 `python` 与 `sh -c` 两种方式重新运行 `tests/browser`（33 项）与 `tests/security`（13 项），并重新记录可复现命令、时间窗、输出与输入哈希；同时处理 R1–R5（至少明确合同/实现一致性），再由独立审查复核。
- 本审查不宣布 M1 首切片完整通过、B11 完整注入路径通过、完整 M1 闭环完成、业务批准或生产验收；不改变 AC/trace 状态，未创建 commit。
