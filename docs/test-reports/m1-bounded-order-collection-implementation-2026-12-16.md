# M1 有界订单采集与标准映射实现与 Red/Green 记录（2026-12-16）

状态：**按冻结的 ADR-0049 r3 与测试计划 r3 完成行为测试（初版 27 项，经独立复核修复 B-01 后 29 项）、观察到目标缺失 Red、完成 `shadow_rpa.collection.bounded` 实现并在 ADR-0047 隔离容器与主机回归中通过；受保护输入已按 v6（修复后 v7）successor 维护；首轮独立实现复核发现 B-01 阻断与 N-01 需修订，已修复/更正并通过第二轮独立复核（0 阻断、0 需修订、7 项非阻断观察，同意接受本地合成子集实现 Green）**。本记录接续[受控浏览器边界修复与复测记录](m1-browser-boundary-review-fixes-2026-12-16.md)及其独立复核，对应 [ADR-0043](../adr/0043-m0-baseline-acceptance-and-m1-entry.md) §5 第 2 项候选切片“有界采集与标准映射”。

完整业务 AC/trace 保持 3 项 M0 静态 passed、39 项业务 planned/not_run；本记录不构成 M1 完整通过、B11 完整注入路径验收、CLI/MySQL/receipt 闭环、业务批准或生产放行。

## 1. 规格冻结过程（独立规格审查三轮）

| 轮次 | 审查报告 | SHA-256 | 结论 |
| --- | --- | --- | --- |
| r1 | [规格审查](../reviews/m1-bounded-order-collection-spec-2026-12-16.md) | `fe0a1c0aea674af96f207a56321d7961e0c908b528b4e81363b85c3bd4dece51` | 5 阻断（B-01–B-05）、7 需修订（N-01–N-07），不同意冻结 |
| r2 | [复审 r2](../reviews/m1-bounded-order-collection-spec-2026-12-16-r2.md) | `777695cc9711fa8c7b1d38daa0db5f5aac46687c685b255b189cf5c5e3999b75` | B-01–B-05 全部关闭；新阻断 1（§3.5 `open_page` 映射括号冲突）、需修订 3 |
| r3 | [复审 r3](../reviews/m1-bounded-order-collection-spec-2026-12-16-r3.md) | `8685924bdbc9521099740a3384592f6fe6e6ca8dd1d4b4a7694e2f5a4c58444a` | 0 阻断、0 需修订，同意冻结 ADR-0049 r3 并允许先写行为测试观察 Red |

冻结后按 r3 的 3 项非阻断建议完成冻结编辑（版本标记残留 r2、C09/C10 极窄时序竞争注释、§1 终态句拆分）。冻结文件哈希：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0049-m1-bounded-order-collection-contract.md` | `61a4eb13805aa79e2a6b7bf1e358d1b1b8c7d0c47c06bcba761cb99db6aab55e` |
| `docs/test-plans/m1-bounded-order-collection-v1.md` | `0f95381139ccf0f7b142098b60ac1044a715e239bd3ede3eff74647936074e32` |

## 2. 实现摘要

新增模块（包根保持为空，不导出任何名称）：

| 文件 | SHA-256 | 说明 |
| --- | --- | --- |
| `src/shadow_rpa/collection/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 空包根 |
| `src/shadow_rpa/collection/bounded.py` | `062f55d4a9bb0b6d133fb489763f30df4f3d7aaa6f716a0d3a4ba8e00bc4bcb9`（初版 `6e9c58fe…`；经独立复核 B-01 补齐 `page_url` 返回后复核） | `shadow_rpa.collection.bounded` 公开 5 符号：`CollectionBudget`、`CollectionRequest`、`SourceRows`、`CollectionResult`、`collect_bounded_orders` |

实现要点：

- **密封类型**：`_SealedMeta`/`_Sealed` 拒绝直接构造、子类化、`copy`/`deepcopy`/`replace`/`pickle`（均抛 `TypeError`），属性写入/删除抛 `AttributeError`；`CollectionResult` 为 8 槽密封类型，`to_dict()` 精确 8 键，`repr`/`str` 脱敏。
- **输入校验**：`CollectionBudget`/`CollectionRequest` 为冻结 dataclass，`__post_init__` 仅接受原生精确类型（非原生/错误类型抛 `TypeError`，越界抛 `ValueError`）；`SourceRows` 仅可经 `from_pages` 构造，拒绝生成器/callable/非原生映射与序列，冻结为只读深快照，`rows_for_page` 对非原生/`<1`/缺失页码返回 `()`，`repr` 仅显示排序页码。
- **优先级与时钟复核**：参数校验 > 取消 > 时钟非法 > 总预算（严格 `>`）> 边界/操作结果 > 页内源行与规范化问题；每个外部调用（`page_url`/`open_page`/`navigate`/`probe`）返回后、每页处理完成、结果冻结前均重新采样时钟并复核取消/非法/超预算；`finish()` 在冻结前再次复核并覆盖终态。（初版遗漏 `page_url` 返回后复核，经独立复核 B-01 指出后已补齐，见[修复与复测记录](m1-bounded-order-collection-review-fixes-2026-12-16.md)。）
- **边界错误码映射**：`BOUNDARY_CANCELLED` → `canceled/COLLECTION_CANCELLED`；`BOUNDARY_CLOCK_INVALID` → `failed/COLLECTION_CLOCK_INVALID`；`BOUNDARY_TIME_BUDGET_EXCEEDED` → `failed/COLLECTION_TIME_BUDGET_EXCEEDED`；`BOUNDARY_PAGE_BUDGET_EXCEEDED` → `failed/PAGE_LIMIT_EXCEEDED`；7 个白名单边界码原样透传；其余归一 `failed/BOUNDARY_OPERATION_FAILED`。
- **探针与页内处理**：`waiting_human` 精确形状校验（`passed is False`、`status="waiting_human"`、`error_code=None`、`reason_code="login"`、`run_id`/`page_index`、`session_state="expired"`、`shop_matches is None`、`load_complete=False`、`structure_valid=False`、`rows=()`、`is_true_zero=False`、`end_of_pages=None`）→ `waiting_human/login`；成功探针校验 `true_zero`/`rows` 一致性；页内按 `SOURCE_PAGE_MISMATCH` → 重复 ID（页内与跨页 `DUPLICATE_EXTERNAL_ID`，先于行对应）→ 行对应（`SOURCE_ROW_MISMATCH`）→ 记录上限（`RECORD_LIMIT_EXCEEDED`）→ 逐行 `normalize_order`（`InvalidInput` 汇总全部 `FieldIssue` 为 `ROW_VALIDATION_FAILED`）→ 追加 `fixture_id`/`case_id` provenance 并接受 → `end_of_pages` 判定。
- **`pages_observed`**：仅在 `run.probe` 被调用并返回后追加，严格递增；`run_id` 类型非法时为 `None`，否则等于 `run.run_id`；失败/取消/等待人工时 `orders=()`、`accepted_count=0`。
- **依赖范围**：仅标准库、`shadow_rpa.browser.boundary`、`shadow_rpa.domain.common`、`shadow_rpa.domain.orders`；不含数据库/队列/CLI/DSL/子进程/网络访问，不含 `allow_loopback` 或任意回调；采集不关闭 `BoundaryRun`。

实现过程中修复的两处开发期问题（不影响冻结合同）：密封基类初版误将 `_Sealed._sealed_type = True` 导致 `CollectionResult` 定义时被拒绝子类化，已移除基类标记并保留 `CollectionResult._sealed_type = True`；测试辅助 `make_boundary_scope` 初版固定 `run_id` 导致同测试多次启动被边界活跃 run 唯一性拒绝，已改为 `uuid.uuid4()`。

## 3. 行为测试

新增 [tests/collection/test_bounded_order_collection.py](../../tests/collection/test_bounded_order_collection.py)（初版 27 项，SHA-256 `87bb201d52da0e03e47031f4e3ce5ee3d8fd874b0017b1be60aa4670fddb6a5d`；经独立复核 B-01 修复后 29 项，SHA-256 `1a9295b757b2d669c33b4b8f2235e5c668a788527ca3cc0ae3abde866e016b45`），按测试计划 r3 覆盖 C01–C12：

- C01 baseline 两页三单逐字段对账与调用方 `close()`；C02 新作用域与不可信源字段不能覆盖归属；C03 `empty_page` true-zero；C04 `iframe_rows`/`delayed_load` 单页变体；C05 `session_invalid` 等待人工；C06 `selector_drift`/`blocked_external_egress` 边界码映射。
- C07 映射负例（缺字段、超精度金额、页内重复 ID）；C08 源行/浏览器行不一致（缺行/多行/乱序、错页码、跨页重复）；C09 预算（页数、边界页预算映射 `test_c09_boundary_page_budget_maps_to_page_limit`、记录数、时间预算、调用前置取消、修复后新增 `page_url` 返回后时间预算复核）；C10 取消优先于预算与探针结果（定时器先置取消再推进时钟，独立 3 轮；修复后新增 `page_url` 返回后取消复核）；C11 公开 API、输入校验与密封类型；C12 静态导入白名单与 run 所有权。
- 测试不调用被测实现生成期望；期望来自 `controlled-browser-v1.json` 的 `expected`；负例使用 `baseline` run 配变异 `SourceRows`；`COLLECTION_CLOCK_INVALID` 与探针一致性防御分支标 `not_run`。

## 4. 目标缺失 Red 观察（ADR-0047 隔离容器）

行为测试先于实现编写；在目标模块 `shadow_rpa.collection.bounded` 不存在时于隔离容器直接运行 `python -m unittest discover -s tests/collection -v`：

| 观察 | 命令与源码状态 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| 初始测试版本 Red | 隔离容器（ADR-0047 参数）直接运行 `tests/collection`，源码无 `shadow_rpa/collection/`，测试文件 `2e2c55ecf5bc5837ff62924e65604d272b7b641ec4ec28922a80374a28ace08a` | 03:36:39.457–03:36:40.237 | 1 | `Ran 27 tests`，`FAILED (failures=27)`，0 errors，均为缺失目标模块 Red | [输出](evidence/m1-bounded-order-collection-red-2026-12-16.txt)（SHA-256 `ce269eb199ba3c2268f1fe89e9681524ea3e5475cdff781fa8a6c2a5b353db38`），[元数据](evidence/m1-bounded-order-collection-red-2026-12-16.metadata.json)（SHA-256 `c62920eac31f11e824b04c7a3b7e7b797c1ba1487580dd38b8228028359cf5bf`） |
| 最终测试版本 Red | 隔离容器直接运行 `tests/collection`，只读源码快照 `/tmp/m1_collection_red_src` 不含 `shadow_rpa/collection/`，最终测试文件 `87bb201d…` | 03:38:58.205–03:38:58.969 | 1 | `Ran 27 tests`，`FAILED (failures=27)`，0 errors，均为缺失目标模块 Red | [输出](evidence/m1-bounded-order-collection-red-final-2026-12-16.txt)（SHA-256 `3f8a7b53d88e7f33c2fe2db7f01e2682b1fc046f0aa51e4f0bbbcdb44097653f`），[元数据](evidence/m1-bounded-order-collection-red-final-2026-12-16.metadata.json)（SHA-256 `0910d8b210e87056dbb7fe3ca069b30b3a4f2127fd14e17ad387dcc91f1961b9`） |

说明：最终测试文件版本 Red 使用不含 `collection` 的临时源码快照复现缺失目标 Red，该快照不进入仓库，元数据已如实标注；两次 Red 均非依赖缺失、权限错误或导入环境错误（测试模块以 `ModuleNotFoundError` 捕获缺失并显式 `fail`）。

## 5. 实现后行为测试 Green（ADR-0047 隔离容器）

在 ADR-0047 隔离容器（镜像 `m1-pw-probe:local`，参数 `--network none --read-only --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges:true --security-opt seccomp=unconfined --tmpfs /tmp --tmpfs /run --shm-size=512m`，只读挂载 `src`、`tests`、`docs/test-fixtures`）中分别以直接 `python` 与 `sh -c` 包装运行：

| 方式 | 命令 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| 直接运行 collection | `python -m unittest discover -s tests/collection -v` | 03:39:04.539–03:39:16.632 | 0 | 27/27 OK，无 skip | [输出](evidence/m1-bounded-order-collection-green-container-direct-2026-12-16.txt)（SHA-256 `cea42b448f941f9463a6b7c41e3ad4ca9b5d83c82f8fd99d3a1da5c2aa455d43`） |
| `sh -c` 包装 collection+browser+security | `sh -c "python -m unittest discover -s tests/collection -v; a=$?; python -m unittest discover -s tests/browser -v; b=$?; python -m unittest discover -s tests/security -v; c=$?; exit $((a||b||c))"` | 03:39:16.641–03:39:44.627 | 0 | 27/27 + 36/36 + 13/13 OK | [输出](evidence/m1-bounded-order-collection-green-container-wrapper-2026-12-16.txt)（SHA-256 `af391d8611926e0f1e6a89c1e713000309db94021fabadb63ce074eed43c5956`） |
| 直接运行 browser | `python -m unittest discover -s tests/browser -v` | 03:39:44.634–03:39:57.690 | 0 | 36/36 OK | [输出](evidence/m1-bounded-order-collection-green-container-direct-browser-2026-12-16.txt)（SHA-256 `9f35bf60a0a65d653b2165a42daaa4a17d668e32c7ab3717b722dc75d5964df3`） |
| 直接运行 security | `python -m unittest discover -s tests/security -v` | 03:39:57.701–03:40:02.794 | 0 | 13/13 OK | [输出](evidence/m1-bounded-order-collection-green-container-direct-security-2026-12-16.txt)（SHA-256 `d9d077bc83c54b78055791c9e7cd915abc0311c775e716f293e9fb1b60f907cc`） |

合计 76 项行为测试（collection 27 + browser 36 + security 13）通过；两种运行方式结果一致，无 skip。完整命令、12 项输入哈希与时间窗见[容器 Green 元数据](evidence/m1-bounded-order-collection-green-container-2026-12-16.metadata.json)（SHA-256 `0cab73146e67d3355d382cc29c637d7a64a86ebe151da1e594038045d9ddb95c`）。宿主默认 Chromium sandbox 仍被拒绝，行为测试只在隔离容器内执行。

## 6. 主机回归

| 检查 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/unit -v` | 03:40:53.253–03:40:53.928 | 0 | 974/974 OK | [unit 输出](evidence/m1-bounded-order-collection-green-unit-2026-12-16.txt)（SHA-256 `728a47ea7dc961ec744428fe7c8fd190e41529c6c94bcb2da08765e8850c9c08`） |
| `.venv/bin/python -B -m unittest discover -s tests/spec -v` | 03:40:53.934–03:40:58.831 | 0 | 764/764 OK | [spec 输出](evidence/m1-bounded-order-collection-green-spec-2026-12-16.txt)（SHA-256 `a61e551ab7c64c4629c8eb5a407277c36c925376a0f3aaa8e550c80a85c7e70f`） |
| `.venv/bin/python -B tools/check_m0.py` | 03:40:58.836–03:40:59.646 | 0 | `SUMMARY ok=323 warnings=1 failures=0` | [M0 输出](evidence/m1-bounded-order-collection-green-m0-2026-12-16.txt)（SHA-256 `c74467d7f9f146fc06d451e88c3da6cd7a6f95aac7b63ad6639d1cb4262c7510`） |
| `poetry check --lock` | 03:40:59.651–03:41:00.264 | 0 | `All set!` | [锁检查输出](evidence/m1-bounded-order-collection-green-poetry-lock-2026-12-16.txt)（SHA-256 `a2428ed4ae02d9dbfff2895449321f5a297182c3fd189cddfe630c6e0fa76747`） |
| `git diff --check` | 03:41:00.270–03:41:00.296 | 0 | 无空白错误输出 | [diff 检查输出](evidence/m1-bounded-order-collection-green-diff-check-2026-12-16.txt)（SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`） |

完整命令、输出摘要与执行前后 22 项输入哈希见[主机回归元数据](evidence/m1-bounded-order-collection-green-host-2026-12-16.metadata.json)（SHA-256 `62aecbb867ac4d282b9eb919afe04623ad5c82880cffd3bb740cd84cea042e7a`，`inputs_stable=true`）。M0 `ok` 计数由 318 增至 323（M0 逐 JSON 解析并计 ok；本轮新增 Red/Green 证据元数据与 v6 受保护输入清单 JSON 文件）。

## 7. 受保护输入 successor 维护

新增 `src/shadow_rpa/collection/` 源码文件后，6 个历史规格守卫触发精确集合/哈希断言。按既有 successor 模式处理，未删除断言、未跳过测试、未改写历史清单或历史证据：

- 新增 [budget v6 successor 清单](evidence/s3-synthetic-row-shared-budget-successor-protected-inputs-v6-2026-12-16.json)（SHA-256 `7a4b4110c23efe02551753e42316f5d7ce5dc0634f3c8555a6b042cc7092182f`，63 条 `sha256`、26 项 `exact_src_files`）与 [handoff v6 successor 清单](evidence/s3-synthetic-row-shared-handoff-successor-protected-inputs-v6-2026-12-16.json)（SHA-256 `b235bff025ada47fb048cfbdfc8a5d5e58270ff87410965be068809eda0c7c1d`，49 条 `sha256`、26 项 `exact_src_files`），分别 supersede v5 清单（SHA-256 `c1e0385d…`、`11680e34…`）；v5 及更早清单保留原字节。v6 清单记录 `m1_bounded_order_collection_successor` 块，列出新增源码文件、更新的守卫哈希与最终哈希，budget/handoff 条目数断言更新为 63/49。
- 两个清单型守卫测试改指 v6；四个内嵌 `PROTECTED_INPUTS` 的测试追加 `src/shadow_rpa/collection/__init__.py` 与 `src/shadow_rpa/collection/bounded.py` 哈希，`test_safety_incident_spec.py` 条目数断言 27→29；第 7 个 `test_terminal_attempt_confirmation_spec.py` 仅哈希 17 个既有路径，未修改。
- 历史 v5 及更早清单、历史 Red/Green 证据未改动。

## 8. 未完成与未运行项

- **独立复核**：首轮独立实现复核（[报告](../reviews/m1-bounded-order-collection-implementation-2026-12-16.md)，SHA-256 `e232e202…`）发现 B-01 阻断与 N-01 需修订，已按[修复与复测记录](m1-bounded-order-collection-review-fixes-2026-12-16.md)修复并复测；重新复核尚未完成，在取得 0 阻断复核结论前不宣称实现 Green 或切片通过。
- **`not_run` 子项**：`COLLECTION_CLOCK_INVALID` 与探针字段一致性防御分支在冻结的公开精确类型/密封边界下不可触发，按测试计划标 `not_run`，不通过修改私有状态或 duck type 伪造覆盖。
- **边界与环境**：真实商家授权、真实 DOM 字段抽取、DSL/适配器/发行配置注入（含 B11 完整路径）、MySQL 事务与 receipt、控制面摄取、CLI 退出码、后台对账均未实现或未执行；宿主默认 Chromium sandbox 仍被拒绝，行为测试只在 ADR-0047 隔离容器运行。
- **M1 完整闭环**：本切片仅为 ADR-0043 §5 第 2 项“有界采集与标准映射”的本地合成子集；完整 M1 通过、业务批准与生产验收未完成，完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。
- **提交**：本轮未创建 commit；未执行发布、发送消息或修改 Git 身份。
