# M1 首切片受控浏览器边界实现与 Green 记录（2026-12-15）

状态：**受控浏览器边界 v1+v2 覆盖子集实现 Green（本地回归与隔离容器行为测试通过）；独立实现审查未完成，切片未宣布通过**。本报告记录 [ADR-0045](../adr/0045-m1-browser-boundary-contract.md) r5 冻结公开 API 与 [ADR-0048](../adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md) v2 fixture/故障注入接缝的实现、行为测试 Green、受保护输入 successor 维护与回归结果。此前在目标模块缺失时已观察到 46 项有效 Red，见[环境报告](m1-browser-environment-readiness-2026-12-15.md)第 6 节及 [Red 输出](evidence/m1-browser-boundary-red-container-2026-12-15.txt)。

完整业务 AC/trace 保持 3 项 M0 静态 passed、39 项业务 planned/not_run；本报告不构成 M1 首切片完整通过、B11 完整注入路径验收、业务批准或生产放行。

## 1. 实现范围

新增源码（均位于 `src/shadow_rpa/browser/`，包根 `__init__.py` 不导出任何名称）：

| 文件 | SHA-256 | 职责 |
| --- | --- | --- |
| `boundary.py` | `8fa0d64b2ceaa2bec94bd4c3eee11253e3fdfb500017d4ee3bcdaeb287d05cfc` | 精确导出 ADR-0045 的 16 个公开符号；结果类型/`BoundaryRun`/`PageHandle` 密封不可构造；策略/预算校验；真实 Chromium 启动与资格校验；精确 origin 导航与请求/通道准入；`PageProbe` 状态矩阵；清理与取消/时间接缝 |
| `_network.py` | `2b9aa90e3d91cc50c1d0eea02e33938aae8bc30a20bca1cc0e8dd7d4a7ecd05f` | 私有 URL 解析与目标/请求类别判定纯函数（host 规范化、IPv6、IPv4-mapped/compatible、导航预准入、请求准入类别表） |
| `_fixture.py` | `670444b306d767bc378a479d570beece2e211cbabda93e19d9e3df3aec4b51f1` | 私有 fixture harness（v1/v2 固定页面、临时 loopback 监听、实际端口回写、origin 构造） |
| `_faults.py` | `68f5dc95de41f936e50f28956046487df6042646deb51e385a9743c5b8349edb` | ADR-0048 私有测试故障注入接缝（一次性、线程安全，不从包根导出） |
| `__init__.py` | `fc329f355248f15d566d7bf0099a9f885ebd811f9faa98200d9fe38558b6aea2` | 空包根，不导出任何符号 |

实现要点：

- 精确导出 16 个符号；`BoundaryScope`/`BoundaryPolicy` 为 keyword-only 冻结数据类；严格 `>` 时间预算与 sticky 状态优先级（cancel > total time > unsupported channel）。
- 通过进程内共享 Playwright sync 驱动引用计数池启动真实 Chromium；浏览器可执行文件必须位于项目 browsers root 且版本匹配预期；启动参数含 `chromium_sandbox=True`，不添加 `--no-sandbox`。
- 请求层通过 `context.route("**/*")` 精确 origin 检查、3xx 重定向拒绝、`Content-Disposition: attachment` 下载拒绝、外源/越界/弹窗请求拒绝；`route_web_socket` 拦截 WebSocket；`accept_downloads=False`、`service_workers="block"`；异步触发 case 等待固定完成标记并汇总 `BlockedAttempt`。
- 清理先关闭 context，再按 `/proc` 进程身份（cmdline/profile/pgid/starttime/exe）匹配并终止本 run 浏览器进程；校验监听 socket inode 与临时目录 lstat 身份后删除自有材料；失败或部分清理按固定类别报告 `remaining`，关闭结果幂等缓存。
- `_fixture.py` 修复绑定端口 0 时回写 OS 分配的实际端口，保证 `origin`、页面 URL、重定向 `Location` 与子资源端口一致。

## 2. 行为测试 Green（ADR-0047 隔离容器）

在 ADR-0047 隔离容器（镜像 `m1-pw-probe:local`，参数 `--network none --read-only --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges:true --security-opt seccomp=unconfined --tmpfs /tmp --tmpfs /run --shm-size=512m`，只读挂载 `src`、`tests`、`docs/test-fixtures`）中运行：

| 命令 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| `python -m unittest discover -s tests/browser -v` | 2026-12-15T11:36:28.996332+00:00 至 11:36:45.301910+00:00 | 0 | 33/33 OK | [容器 Green 输出](evidence/m1-browser-boundary-green-container-2026-12-15.txt)，SHA-256 `d113711d7c3707613ee5b06435c63ecbbd3003aaaef0faea2a2a7c7b91691a02`；[元数据](evidence/m1-browser-boundary-green-container-2026-12-15.metadata.json) |
| `python -m unittest discover -s tests/security -v` | 同上 | 0 | 13/13 OK | 同上 |

合计 46/46 通过（B01–B15 及 v2 新增触发/故障注入子项）。宿主环境仍拒绝默认 Chromium sandbox，故行为测试只在隔离容器内执行，未在宿主直接运行。

## 3. 主机回归

| 检查 | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/unit -v` | 0 | 974/974 OK | [unit 输出](evidence/m1-browser-boundary-green-unit-2026-12-15.txt)，SHA-256 `6166fe6328e29331d8b0a34e2341c6d24823063b30ea731d2e1e519de92fcf9c` |
| `.venv/bin/python -B -m unittest discover -s tests/spec -v` | 0 | 764/764 OK | [spec 输出](evidence/m1-browser-boundary-green-spec-2026-12-15.txt)，SHA-256 `85b0e456a7419f27ae4c85cbe53e4ea57615a5b361d50d37793125df9f96c783` |
| `.venv/bin/python -B tools/check_m0.py` | 0 | `SUMMARY ok=312 warnings=1 failures=0` | [M0 输出](evidence/m1-browser-boundary-green-m0-2026-12-15.txt)，SHA-256 `5e57ba883de0ed3061fb94cae6b9b2af7c675bc0cce6be95419c588886494f6c` |
| `poetry check --lock` | 0 | `All set!` | [锁检查输出](evidence/m1-browser-boundary-green-poetry-lock-2026-12-15.txt)，SHA-256 `a2428ed4ae02d9dbfff2895449321f5a297182c3fd189cddfe630c6e0fa76747` |
| `git diff --check` | 0 | 无空白错误输出 | [diff 检查输出](evidence/m1-browser-boundary-green-diff-check-2026-12-15.txt)，SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

完整命令、时间窗、输出摘要与执行前后输入哈希见[主机回归元数据](evidence/m1-browser-boundary-green-host-2026-12-15.metadata.json)（执行前后输入哈希一致）。

## 4. 受保护输入 successor 维护

新增 5 个 `src/shadow_rpa/browser/` 文件后，6 个历史规格守卫（`attempt_receipt_budget`、`durable_rejection_handoff`、`rejected_batch_stop`、`safety_incident`、`step_service_linkage`、`terminal_attempt_cleanup`）因“当前 `src` 精确文件集合/受保护输入哈希”断言失败。按项目既有 successor 模式处理，未删除任何断言、未跳过测试、未改写历史清单或历史证据：

- 新增 [budget v4 successor 清单](evidence/s3-synthetic-row-shared-budget-successor-protected-inputs-v4-2026-12-15.json)（SHA-256 `9802a4f2597260401ae66662abb3e0298e1e40e0bd66258c2056a482200ba106`）与 [handoff v4 successor 清单](evidence/s3-synthetic-row-shared-handoff-successor-protected-inputs-v4-2026-12-15.json)（SHA-256 `8b71afeb3d0bd86cb9ab1b034cb911d511e8856d9d7c6ec7aafc0180ac6dcbc6`），保留 v3 及更早清单原字节；v4 清单记录 `previous_manifest_sha256`、新增源码清单与必要 transitive guard 哈希变更。
- 两个读取清单的测试改指 v4，并将 `sha256` 条目数断言由 56 更新为 61（新增 5 个源码条目）。
- 四个内嵌 `PROTECTED_INPUTS` 的测试追加 5 个 browser 源码路径及哈希；`safety_incident` 的条目数断言由 22 更新为 27。
- 除上述 5 个新增源码条目与 2 个守卫测试文件的哈希更新外，历史清单中其他输入哈希均保持匹配；历史 Red/Green 证据未改动。

## 5. 未完成与未运行项

- **独立实现审查**：尚未由独立评审角色审查 `boundary.py` 及实现证据；不得据本报告宣称切片通过。
- **B11 完整注入路径**：DSL、适配器配置、发行配置的 `network.allow_loopback` 执行前拒绝仍由后续对应切片验收；本切片仅覆盖边界 API 无旁路开关与固定向量。
- **M1 完整闭环**：采集映射、MySQL/控制面摄取、CLI、会话/租户边界、真实商家与生产验收未实现或未执行。
- **宿主直接运行**：宿主默认 Chromium sandbox 仍被拒绝，行为测试只在 ADR-0047 隔离容器运行；主机残留空 `__dirlock` 清理仍需不受限宿主环境处理，不影响本轮容器测试。
- **提交**：本轮未创建 commit；未执行发布、发送消息或修改 Git 身份。
