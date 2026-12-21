# M1 有界订单采集与标准映射独立实现复核问题修复与复测记录（2026-12-16）

状态：**独立实现复核发现的阻断项 B-01 已修复、需修订项 N-01 已更正；补充两项确定性回归测试并观察到修复前 Red（2 failures / 0 errors）；修复后在 ADR-0047 隔离容器与主机回归中通过；受保护输入已按 v7 successor 维护；第二轮独立复核结论为 0 阻断、0 需修订、7 项非阻断观察，同意接受“有界订单采集与标准映射本地合成子集实现 Green”（[复核报告 r2](../reviews/m1-bounded-order-collection-implementation-2026-12-16-r2.md)，SHA-256 `c24846a6d62ce85825328f00e95cccb57aee371aee28353eb1b06ddc6259e3f4`）**。本记录接续[实现与 Red/Green 记录](m1-bounded-order-collection-implementation-2026-12-16.md)，对应[独立实现复核报告](../reviews/m1-bounded-order-collection-implementation-2026-12-16.md)（SHA-256 `e232e202e4b14a26a22ab891ed941434b664be3e57aba48d91ef6cd992a9c86c`）中的 1 项阻断与 1 项需修订。

完整业务 AC/trace 保持 3 项 M0 静态 passed、39 项业务 planned/not_run；本记录不构成 M1 完整通过、B11 完整注入路径验收、CLI/MySQL/receipt 闭环、业务批准或生产放行。

## 1. 独立复核问题与处置

| 编号 | 级别 | 问题摘要 | 处置 |
| --- | --- | --- | --- |
| B-01 | 阻断 | `run.page_url(...)` 返回后缺少取消/时钟非法/总预算复核，直接解释返回值并调用 `run.open_page(...)`，违反 ADR-0049 r3 §3.3 检查点顺序与“命中即停止”要求 | 已修复：在 `page_url` 返回后、类型解释与 `open_page` 调用前插入 `check_priority()`，命中即返回对应终态并停止；新增 2 项确定性回归测试覆盖预算与取消两种命中 |
| N-01 | 需修订 | 实现记录声称四个外部调用（含 `page_url`）返回后均复核，与修复前实现不符；C09 摘要遗漏 `test_c09_boundary_page_budget_maps_to_page_limit` | 已更正：本记录记录修复事实；[实现与 Red/Green 记录](m1-bounded-order-collection-implementation-2026-12-16.md) 已加注修正表述并补齐 C09 测试摘要 |

修复后源码与测试哈希：

| 文件 | SHA-256 | 变化 |
| --- | --- | --- |
| `src/shadow_rpa/collection/bounded.py` | `062f55d4a9bb0b6d133fb489763f30df4f3d7aaa6f716a0d3a4ba8e00bc4bcb9` | 修复前 `6e9c58fe…`；新增 `page_url` 返回后复核 |
| `src/shadow_rpa/collection/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 未变 |
| `tests/collection/test_bounded_order_collection.py` | `1a9295b757b2d669c33b4b8f2235e5c668a788527ca3cc0ae3abde866e016b45` | 27→29 项，新增 `page_url` 后复核回归测试 |

## 2. 修复前 Red 观察（ADR-0047 隔离容器）

先补充覆盖 B-01 的两项确定性回归测试，在修复前实现（`bounded.py` `6e9c58fe…`）上于隔离容器直接运行 `python -m unittest discover -s tests/collection -v`：

| 观察 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| B-01 修复前 Red | 03:50:47.374–03:51:00.211 | 1 | `Ran 29 tests`，`FAILED (failures=2)`，0 errors：`test_c09_budget_checked_after_page_url_before_open_page` 与 `test_c10_cancel_checked_after_page_url_before_open_page` 均在 `self.assertEqual(open_page_calls, [])` 失败（实际 `[1]`），证明命中后仍调用了 `open_page` | [输出](evidence/m1-bounded-order-collection-review-fix-red-2026-12-16.txt)（SHA-256 `ce249b0b4fb5916e2a5ed41cbc303ca03638c01b88f012ff03d67113483c0f29`），[元数据](evidence/m1-bounded-order-collection-review-fix-red-2026-12-16.metadata.json)（SHA-256 `7e7397d6289cc23f2a203f3ae6592a066633e09b87f523349b65afb1b1814f65`） |

回归测试使用标准库 `sys.settrace` 在 `BoundaryRun.page_url` 返回事件处确定性地推进时钟或置取消，并记录同一 run 的 `open_page` 调用；不修改实现或私有状态、不使用 sleep 竞态。预算用例额外以公开 `run.open_page(page_index=1)` 成功证明被停止的采集未占用页 1。

## 3. 修复后行为测试 Green（ADR-0047 隔离容器）

| 方式 | 命令 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| 直接运行 collection | `python -m unittest discover -s tests/collection -v` | 03:52:13.763–03:52:26.912 | 0 | 29/29 OK，无 skip | [输出](evidence/m1-bounded-order-collection-review-fix-green-container-direct-2026-12-16.txt)（SHA-256 `c6d5791378d06c5492b7fef42c145b33a43ed3511d03136c76e1af596a867cd7`） |
| `sh -c` 包装 collection+browser+security | 同前一轮包装命令（依次运行三类测试） | 03:52:26.919–03:52:55.467 | 0 | 29/29 + 36/36 + 13/13 OK | [输出](evidence/m1-bounded-order-collection-review-fix-green-container-wrapper-2026-12-16.txt)（SHA-256 `9ea1569f53181ae84cdeff6514f9d24c9d7c9689ce05b9e91860eb62da86e34a`） |
| 直接运行 browser | `python -m unittest discover -s tests/browser -v` | 03:52:55.479–03:53:08.361 | 0 | 36/36 OK | [输出](evidence/m1-bounded-order-collection-review-fix-green-container-direct-browser-2026-12-16.txt)（SHA-256 `4c90a506fd4b81528228878e23070bd04f45a350542990dd0d67c49acfc169bb`） |
| 直接运行 security | `python -m unittest discover -s tests/security -v` | 03:53:08.373–03:53:13.052 | 0 | 13/13 OK | [输出](evidence/m1-bounded-order-collection-review-fix-green-container-direct-security-2026-12-16.txt)（SHA-256 `1a9ddc6cdec9abe7a4f9f6c6573a6fbb0756f94ec379edcfd631a55b340b424b`） |

合计 78 项行为测试（collection 29 + browser 36 + security 13）通过；完整命令、12 项输入哈希、前后稳定标记与时间窗见[容器 Green 元数据](evidence/m1-bounded-order-collection-review-fix-green-container-2026-12-16.metadata.json)（SHA-256 `57c121ef8a52786c0497d9408686dda558ef52d1de931e1a3517a7b58ad5e0f4`）。

## 4. 主机回归

| 检查 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/unit -v` | 03:53:13.122–03:53:13.802 | 0 | 974/974 OK | [unit 输出](evidence/m1-bounded-order-collection-review-fix-green-unit-2026-12-16.txt)（SHA-256 `e4080bb0533822dd4767e8331ef0e3b9d47591a102f910ad7158c727c205ed61`） |
| `.venv/bin/python -B -m unittest discover -s tests/spec -v` | 03:53:13.807–03:53:18.513 | 0 | 764/764 OK | [spec 输出](evidence/m1-bounded-order-collection-review-fix-green-spec-2026-12-16.txt)（SHA-256 `ff1e703316bb1ac655f10d15670299b5ce20be5efa54abb7ae39008953a92f19`） |
| `.venv/bin/python -B tools/check_m0.py` | 03:53:18.519–03:53:19.322 | 0 | `SUMMARY ok=328 warnings=1 failures=0` | [M0 输出](evidence/m1-bounded-order-collection-review-fix-green-m0-2026-12-16.txt)（SHA-256 `6dc68bd23f8d89ccc6f2dffbc21e9eb428d209734759f4f609b7e48344f492bd`） |
| `poetry check --lock` | 03:53:19.327–03:53:19.890 | 0 | `All set!` | [锁检查输出](evidence/m1-bounded-order-collection-review-fix-green-poetry-lock-2026-12-16.txt)（SHA-256 `a2428ed4ae02d9dbfff2895449321f5a297182c3fd189cddfe630c6e0fa76747`） |
| `git diff --check` | 03:53:19.895–03:53:19.925 | 0 | 无空白错误输出 | [diff 检查输出](evidence/m1-bounded-order-collection-review-fix-green-diff-check-2026-12-16.txt)（SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`） |

完整命令、输出摘要与执行前后 21 项输入哈希见[主机回归元数据](evidence/m1-bounded-order-collection-review-fix-green-host-2026-12-16.metadata.json)（SHA-256 `8ff0c3a0468d8094ce37c9b0fd8e85eace3e84a9978f74f6713afbb6b804083f`，`inputs_stable=true`）。说明：M0 证据采集于本记录/测试计划/就绪报告补录与主机 metadata 落盘之前，记录值为 `ok=328`；补录后直接复跑因新增/更新的 JSON 与相对链接计数为 `ok=329 warnings=1 failures=0`，属文档与 metadata 落盘时序差异，非缺陷。

## 5. 受保护输入 v7 successor 维护

`bounded.py` 与测试文件哈希变化后，按既有 successor 模式处理，未删除断言、未跳过测试、未改写历史清单或历史证据：

- 新增 [budget v7 successor 清单](evidence/s3-synthetic-row-shared-budget-successor-protected-inputs-v7-2026-12-16.json)（SHA-256 `e9909e79c0bd66a5462faed8d5e3f9dd307ec48d7b9cd26c4a4aa7a563893a72`，63 条 `sha256`、26 项 `exact_src_files`）与 [handoff v7 successor 清单](evidence/s3-synthetic-row-shared-handoff-successor-protected-inputs-v7-2026-12-16.json)（SHA-256 `b9ab27db4a095b8b920d2a6f25d30de8ee3e9ba08815c8002dd0de1aad15a6dc`，49 条 `sha256`、26 项 `exact_src_files`），分别 supersede v6 清单（SHA-256 `7a4b4110…`、`b235bff0…`）；v6 及更早清单保留原字节。v7 清单记录 `m1_bounded_order_collection_review_fix_successor` 块，更新 `bounded.py` 与必要传递守卫哈希，并记录 6 个守卫修改前后哈希。
- 两个清单型守卫测试改指 v7（budget 条目数断言保持 63）；四个内嵌 `PROTECTED_INPUTS` 的测试将 `bounded.py` 哈希更新为 `062f55d4…`，条目数与源码集合断言不变；第 7 个 `test_terminal_attempt_confirmation_spec.py` 未修改。

## 6. 非阻断观察与未运行项

- **保留的非阻断观察（来自独立实现复核，本轮未修改）**：`SourceRows` 未重写 `__delattr__`（`del rows._pages` 可删除内部槽）；`_probe_matches` 额外要求 `error_code is None`/`reason_code is None`（比合同文字更严格）；`passed` 判定使用真值而非 `is False`/`is True`；`normalize_order` 返回异常类型的不可达合成 `FieldIssue` 分支；测试细节缺口（C09/C10 条件性额外断言、C08 部分场景 `repr`/脱敏、C11 精确 `repr` 格式）。均不影响本次阻断修复与合同主路径，留待后续合同/实现与测试稳健性改进。
- **独立复核**：第二轮独立复核（[报告 r2](../reviews/m1-bounded-order-collection-implementation-2026-12-16-r2.md)，SHA-256 `c24846a6…`）结论为 0 阻断、0 需修订、7 项非阻断观察，同意接受“有界订单采集与标准映射本地合成子集实现 Green”；该结论仅针对 ADR-0049 r3 合同本地合成子集，不宣称 M1 完整通过、B11 完整注入路径、CLI/MySQL/receipt 闭环或切片整体通过。
- **`not_run` 子项**：`COLLECTION_CLOCK_INVALID` 与探针字段一致性防御分支在公开精确类型/密封边界下不可触发，按测试计划标 `not_run`。
- **未覆盖范围**：真实商家/DOM/DSL/MySQL/receipt/CLI/控制面摄取/生产验收未实现或未执行；宿主默认 Chromium sandbox 仍被拒绝，行为测试只在 ADR-0047 隔离容器运行。
- **提交**：本轮未创建 commit；未执行发布、发送消息或修改 Git 身份。
