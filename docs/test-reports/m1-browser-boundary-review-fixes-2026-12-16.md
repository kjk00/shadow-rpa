# M1 受控浏览器边界独立审查问题修复与复测记录（2026-12-16）

状态：**独立审查发现的阻断项 B1、需修订项 R1–R5 及非阻断项 N2、N5 已修复；隔离容器行为测试（直接 `python` 与 `sh -c` 包装两种方式）与主机回归均通过；独立复核尚未完成，切片未宣布通过**。本记录接续[实现与 Green 记录（2026-12-15）](m1-browser-boundary-implementation-2026-12-15.md)，对应[独立实现审查报告](../reviews/m1-browser-boundary-implementation-2026-12-16.md)（SHA-256 `f725e63c9cb6d024e2aae791af634b0d02097409842457123620f37486591df4`）中的 1 项阻断、5 项需修订与 5 项非阻断问题。

完整业务 AC/trace 保持 3 项 M0 静态 passed、39 项业务 planned/not_run；本记录不构成 M1 首切片完整通过、B11 完整注入路径验收、业务批准或生产放行。

## 1. 独立审查问题与处置

| 编号 | 级别 | 问题摘要 | 处置 |
| --- | --- | --- | --- |
| B1 | 阻断 | 清理把进程组中的僵尸子进程判为存活，直接以 `python` 为 PID 1 运行时 `close()` 返回 `CLEANUP_INCOMPLETE`，8/33 行为测试失败 | 已修复：解析 `/proc/<pid>/stat` 状态字段，识别 `Z`/`X`/`x` 死亡态；进程组存活判定、成员校验、身份匹配与浏览器身份查找均排除死亡态 |
| R1 | 需修订 | 密封类型经 `copy.copy`/`deepcopy`/pickle 抛 `AttributeError` 而非合同要求的 `TypeError` | 已修复：密封基类统一拦截 `__new__`/`__copy__`/`__deepcopy__`/`__replace__`/`__reduce__`/`__reduce_ex__` 并抛 `TypeError`；新增行为测试覆盖 9 类结果的 3 种复制/序列化操作 |
| R2 | 需修订 | `navigate` 最终 URL 与原始 `target` 字符串比较，规范化合法的非规范 IPv6/前导零端口目标被误判 `NAVIGATION_FAILED` | 已修复：改为与 `origin + "/orders?page=" + N` 比较；新增 B02 非规范 IPv6 与 B09 前导零端口导航成功断言 |
| R3 | 需修订 | 导航执行后超时且存在请求准入 attempt 时返回 `NETWORK_TARGET_BLOCKED`，与合同时间预算优先不一致 | 已修复：超时分支直接返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`；新增 B13 测试在导航期间推进时钟确认优先级 |
| R4 | 需修订 | `check_network_target` 放行部分 IANA 特殊用途/非公网地址（如 `192.88.99.1`、`[2001:20::1]`） | 已修复：新增 IPv4/IPv6 特殊用途前缀拒绝表并将 IPv6 限定在 `2000::/3` 全局单播；新增 5 组固定向量断言 `non_public_address` |
| R5 | 需修订 | `open_page` 与导航触发标记等待成功后缺少操作后时钟/取消/总预算复核 | 已修复：`open_page` 创建 page 后复核并在失败时关闭 page；`_execute_navigation` 在标记等待后与最终成功返回前复核时钟/取消/总预算与导航时限；新增 B13 两项测试 |
| N2 | 非阻断 | `cleanup_*` 故障在启动失败自动清理时也被消费，未限定于显式 `close()` | 已修复：仅 `run is not None`（显式 `close()`）时消费 |
| N5 | 非阻断 | `_remove_tree` 存在 stat 到递归之间的 symlink TOCTOU 窗口 | 已修复：改为基于目录 fd 与 `O_NOFOLLOW` 的递归删除 |
| N1/N3/N4 | 非阻断 | 私有槽暴露内部对象/`object.__new__` 旁路；探针特定字段组合未在矩阵明确；环境自检未覆盖全部通道证明 | 本轮未修改，保留为后续合同/实现改进项，不阻断本次修复复核 |

修复后源码哈希：

| 文件 | SHA-256 |
| --- | --- |
| `src/shadow_rpa/browser/boundary.py` | `bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe`（修复前 `8fa0d64b…`） |
| `src/shadow_rpa/browser/_network.py` | `195145f8b967df34dde9d23f5e5c517bb41824a420189b0b860e9a78278a60e2`（修复前 `2b9aa90e…`） |
| `src/shadow_rpa/browser/_fixture.py` | `670444b306d767bc378a479d570beece2e211cbabda93e19d9e3df3aec4b51f1`（未变） |
| `src/shadow_rpa/browser/_faults.py` | `68f5dc95de41f936e50f28956046487df6042646deb51e385a9743c5b8349edb`（未变） |
| `src/shadow_rpa/browser/__init__.py` | `fc329f355248f15d566d7bf0099a9f885ebd811f9faa98200d9fe38558b6aea2`（未变） |

测试文件哈希：`tests/browser/test_controlled_store_adapter.py` `1a5b067df85e33051875e85be12a485ba5ada6fa2dcc377a1ca80c3aaeac34b5`（33→36 项）；`tests/security/test_restricted_execution.py` `2b879531487d9ffdcc2a72854e80f4a4dbb269954bcb5f96447ec4457d387dff`（13 项，固定向量与导航断言扩充）。

## 2. 修复前 Red 观察

修复前先补充覆盖 R1–R5 的行为测试，并在隔离容器中观察 Red；两项 Red 均为目标行为失败，非依赖/权限/导入错误：

| 观察 | 命令与源码状态 | 时间窗（UTC） | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| B1 既有 Red（直接容器运行） | 隔离容器直接 `python -m unittest discover -s tests/browser -v`，修复前源码 `boundary.py` `8fa0d64b…`、`_network.py` `2b9aa90e…`、旧测试 `14b6bc62…` | 02:33:35.417–02:33:50.665 | 退出码 1，Ran 33，`FAILED (failures=8)`（B01、B02、B12 两项、B13 `max_browser_processes_policy_range`、B14 `cleanup_partial_temp_profile`、B14 `closed_run_state_matrix`、B15） | [输出](evidence/m1-browser-boundary-direct-red-2026-12-16.txt)（SHA-256 `8cf8997c…`），[元数据](evidence/m1-browser-boundary-direct-red-2026-12-16.metadata.json)（SHA-256 `2a1a81cc…`） |
| R1–R5 修复前 Red（browser） | 隔离容器直接运行 `tests/browser`，临时还原源码副本（已含 B1 修复、R1–R5 修复回退：`boundary.py` `41a2e24f…`、`_network.py` `2b9aa90e…`） | 02:39:47.420–02:40:00.378 | 退出码 1，Ran 36，`FAILED (failures=3, errors=27)`：B02、B13 两项失败；密封类型复制/序列化 27 个子测试 error（`AttributeError`） | [输出](evidence/m1-browser-boundary-r1-r5-red-browser-2026-12-16.txt)（SHA-256 `0f690891…`），[元数据](evidence/m1-browser-boundary-r1-r5-red-2026-12-16.metadata.json)（SHA-256 `9b7c5b69…`） |
| R1–R5 修复前 Red（security） | 同上，直接运行 `tests/security` | 02:40:00.389–02:40:05.238 | 退出码 1，Ran 13，`FAILED (failures=6)`：5 组特殊用途地址向量 + 前导零端口导航断言 | [输出](evidence/m1-browser-boundary-r1-r5-red-security-2026-12-16.txt)（SHA-256 `e778305f…`），同上元数据 |

说明：R1–R5 Red 使用的临时源码副本用于在修复前单独观察新测试失败，其 `boundary.py` 哈希 `41a2e24f…` 不等于审查时原始哈希 `8fa0d64b…`（已含 B1 僵尸进程修复），元数据中已如实标注；临时副本不进入仓库。B1 既有 Red 使用的是审查时原始源码与旧测试。

## 3. 修复后行为测试 Green（ADR-0047 隔离容器）

在 ADR-0047 隔离容器（镜像 `m1-pw-probe:local`，参数 `--network none --read-only --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges:true --security-opt seccomp=unconfined --tmpfs /tmp --tmpfs /run --shm-size=512m`，只读挂载 `src`、`tests`、`docs/test-fixtures`）中分别以直接 `python` 与 `sh -c` 包装两种方式运行：

| 方式 | 命令 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| 直接运行 browser | `python -m unittest discover -s tests/browser -v` | 02:38:26.340–02:38:39.970 | 0 | 36/36 OK | [输出](evidence/m1-browser-boundary-green-container-direct-2026-12-16.txt)（SHA-256 `031d9870…`） |
| `sh -c` 包装 browser+security | `sh -c "python -m unittest discover -s tests/browser -v; a=$?; python -m unittest discover -s tests/security -v; b=$?; exit $((a||b))"` | 02:38:39.980–02:38:56.972 | 0 | 36/36 + 13/13 OK | [输出](evidence/m1-browser-boundary-green-container-wrapper-2026-12-16.txt)（SHA-256 `c6e6d1b4…`） |
| 直接运行 security | `python -m unittest discover -s tests/security -v` | 02:38:56.983–02:39:01.689 | 0 | 13/13 OK | [输出](evidence/m1-browser-boundary-green-container-direct-security-2026-12-16.txt)（SHA-256 `a8c1c614…`） |

合计 49 项行为测试（`tests/browser` 36 + `tests/security` 13）通过；两种运行方式结果一致，无 skip。完整命令、输入哈希与时间窗见[容器 Green 元数据](evidence/m1-browser-boundary-green-container-2026-12-16.metadata.json)（SHA-256 `8168b5e7…`）。宿主环境仍拒绝默认 Chromium sandbox，故行为测试只在隔离容器内执行。

## 4. 主机回归

| 检查 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/unit -v` | 02:40:11.363–02:40:12.152 | 0 | 974/974 OK | [unit 输出](evidence/m1-browser-boundary-review-green-unit-2026-12-16.txt)（SHA-256 `a69800a3…`） |
| `.venv/bin/python -B -m unittest discover -s tests/spec -v` | 02:40:12.157–02:40:16.846 | 0 | 764/764 OK | [spec 输出](evidence/m1-browser-boundary-review-green-spec-2026-12-16.txt)（SHA-256 `59d9f7a8…`） |
| `.venv/bin/python -B tools/check_m0.py` | 02:40:16.853–02:40:17.673 | 0 | `SUMMARY ok=318 warnings=1 failures=0` | [M0 输出](evidence/m1-browser-boundary-review-green-m0-2026-12-16.txt)（SHA-256 `71ea1e54…`） |
| `poetry check --lock` | 02:40:17.677–02:40:18.247 | 0 | `All set!` | [锁检查输出](evidence/m1-browser-boundary-review-green-poetry-lock-2026-12-16.txt)（SHA-256 `a2428ed4…`） |
| `git diff --check` | 02:40:18.251–02:40:18.279 | 0 | 无空白错误输出 | [diff 检查输出](evidence/m1-browser-boundary-review-green-diff-check-2026-12-16.txt)（SHA-256 `e3b0c442…`） |

完整命令、输出摘要与执行前后 19 项输入哈希见[主机回归元数据](evidence/m1-browser-boundary-review-green-host-2026-12-16.metadata.json)（SHA-256 `f472a3b2…`，`inputs_stable=true`）。M0 `ok` 计数由 312 增至 318 源于本轮新增的 Red/Green 证据文件与元数据。

## 5. 受保护输入 successor 维护

`boundary.py` 与 `_network.py` 哈希变化后，6 个历史规格守卫再次触发受保护输入断言。按既有 successor 模式处理，未删除断言、未跳过测试、未改写历史清单或历史证据：

- 新增 [budget v5 successor 清单](evidence/s3-synthetic-row-shared-budget-successor-protected-inputs-v5-2026-12-16.json)（SHA-256 `c1e0385d…`）与 [handoff v5 successor 清单](evidence/s3-synthetic-row-shared-handoff-successor-protected-inputs-v5-2026-12-16.json)（SHA-256 `11680e34…`），分别 supersede v4 清单（SHA-256 `9802a4f2…`、`8b71afeb…`）；v4 及更早清单保留原字节。v5 清单记录 `m1_browser_boundary_review_fix_successor` 块，列出变更文件与最终哈希，budget 61 条、handoff 47 条哈希条目，`exact_src_files` 24 项。
- 两个清单型守卫测试改指 v5；四个内嵌 `PROTECTED_INPUTS` 的测试更新 browser 源码哈希；条目数断言不变。
- 历史 v4 及更早清单、历史 Red/Green 证据未改动。

## 6. 未完成与未运行项

- **独立复核**：修复后的实现、测试、证据与 v5 清单尚未由独立审查角色复核；在取得 0 阻断复核结论前不宣称实现 Green 或切片通过。
- **非阻断遗留**：审查报告 N1（私有槽暴露内部对象/`object.__new__` 旁路）、N3（探针特定字段组合未在矩阵明确）、N4（环境资格自检未显式证明全部通道能力）本轮未修改，保留为后续合同/实现改进项。
- **B11 完整注入路径**：DSL、适配器配置、发行配置的 `network.allow_loopback` 执行前拒绝仍由后续对应切片验收。
- **M1 完整闭环**：采集映射、MySQL/控制面摄取、CLI、会话/租户边界、真实商家与生产验收未实现或未执行。
- **宿主直接运行**：宿主默认 Chromium sandbox 仍被拒绝，行为测试只在 ADR-0047 隔离容器运行。
- **提交**：本轮未创建 commit；未执行发布、发送消息或修改 Git 身份。
