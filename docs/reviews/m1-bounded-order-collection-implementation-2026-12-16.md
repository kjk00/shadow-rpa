# 独立实现复核：M1 有界订单采集与标准映射（ADR-0049 r3，2026-12-16）

状态：**独立实现复核完成；发现阻断 1 项（B-01）、需修订 1 项（N-01）；不同意接受“有界订单采集与标准映射本地合成子集实现 Green”，需修复后重新复核。** 本报告仅针对 [ADR-0049 r3](../adr/0049-m1-bounded-order-collection-contract.md) 与[测试计划 r3](../test-plans/m1-bounded-order-collection-v1.md) 的本地合成子集，不表示 M1 完整通过、B11 完整注入路径、CLI/MySQL/receipt 闭环、业务批准或生产验收。

审查角色：独立实现审查角色（非实现者）。本轮只读检查并独立执行命令；未修改任何实现、测试、证据、清单、规格或状态文档，唯一写入为本报告；未创建 commit、未发布、未修改 Git 身份、未安装依赖，未读取或执行 `.legacy/pre-rebuild/`。

## 1. 被审查对象与哈希核对

以下 SHA-256 均由本轮独立以只读 `shasum -a 256` 复算，与给定值一致：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0049-m1-bounded-order-collection-contract.md` | `61a4eb13805aa79e2a6b7bf1e358d1b1b8c7d0c47c06bcba761cb99db6aab55e` |
| `docs/test-plans/m1-bounded-order-collection-v1.md` | `0f95381139ccf0f7b142098b60ac1044a715e239bd3ede3eff74647936074e32` |
| `docs/reviews/m1-bounded-order-collection-spec-2026-12-16.md` | `fe0a1c0aea674af96f207a56321d7961e0c908b528b4e81363b85c3bd4dece51` |
| `docs/reviews/m1-bounded-order-collection-spec-2026-12-16-r2.md` | `777695cc9711fa8c7b1d38daa0db5f5aac46687c685b255b189cf5c5e3999b75` |
| `docs/reviews/m1-bounded-order-collection-spec-2026-12-16-r3.md` | `8685924bdbc9521099740a3384592f6fe6e6ca8dd1d4b4a7694e2f5a4c58444a` |
| `src/shadow_rpa/collection/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/shadow_rpa/collection/bounded.py` | `6e9c58fe163c065775098f31bb6175937252868de173e50e9a28689a38fe54c3` |
| `tests/collection/test_bounded_order_collection.py` | `87bb201d52da0e03e47031f4e3ce5ee3d8fd874b0017b1be60aa4670fddb6a5d` |
| `docs/test-reports/m1-bounded-order-collection-implementation-2026-12-16.md` | `70c3ed8935c9b688596da31389fff31defd4ff5121c3e53cb507cdb851903ae5` |
| `docs/test-reports/m1-browser-environment-readiness-2026-12-15.md` | `6408452b57abc56573d420b837231bbf2c3f34497ff8e138249f2a5b98685f58` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `src/shadow_rpa/browser/boundary.py` | `bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe` |
| `src/shadow_rpa/domain/orders.py` | `4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13` |
| `src/shadow_rpa/domain/common.py` | `5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de` |

证据与清单哈希复算结果：

| 证据/清单 | SHA-256 |
| --- | --- |
| `m1-bounded-order-collection-red-2026-12-16.txt` | `ce269eb199ba3c2268f1fe89e9681524ea3e5475cdff781fa8a6c2a5b353db38` |
| `m1-bounded-order-collection-red-2026-12-16.metadata.json` | `c62920eac31f11e824b04c7a3b7e7b797c1ba1487580dd38b8228028359cf5bf` |
| `m1-bounded-order-collection-red-final-2026-12-16.txt` | `3f8a7b53d88e7f33c2fe2db7f01e2682b1fc046f0aa51e4f0bbbcdb44097653f` |
| `m1-bounded-order-collection-red-final-2026-12-16.metadata.json` | `0910d8b210e87056dbb7fe3ca069b30b3a4f2127fd14e17ad387dcc91f1961b9` |
| `m1-bounded-order-collection-green-container-direct-2026-12-16.txt` | `cea42b448f941f9463a6b7c41e3ad4ca9b5d83c82f8fd99d3a1da5c2aa455d43` |
| `m1-bounded-order-collection-green-container-wrapper-2026-12-16.txt` | `af391d8611926e0f1e6a89c1e713000309db94021fabadb63ce074eed43c5956` |
| `m1-bounded-order-collection-green-container-direct-browser-2026-12-16.txt` | `9f35bf60a0a65d653b2165a42daaa4a17d668e32c7ab3717b722dc75d5964df3` |
| `m1-bounded-order-collection-green-container-direct-security-2026-12-16.txt` | `d9d077bc83c54b78055791c9e7cd915abc0311c775e716f293e9fb1b60f907cc` |
| `m1-bounded-order-collection-green-container-2026-12-16.metadata.json` | `0cab73146e67d3355d382cc29c637d7a64a86ebe151da1e594038045d9ddb95c` |
| `m1-bounded-order-collection-green-unit-2026-12-16.txt` | `728a47ea7dc961ec744428fe7c8fd190e41529c6c94bcb2da08765e8850c9c08` |
| `m1-bounded-order-collection-green-spec-2026-12-16.txt` | `a61e551ab7c64c4629c8eb5a407277c36c925376a0f3aaa8e550c80a85c7e70f` |
| `m1-bounded-order-collection-green-m0-2026-12-16.txt` | `c74467d7f9f146fc06d451e88c3da6cd7a6f95aac7b63ad6639d1cb4262c7510` |
| `m1-bounded-order-collection-green-poetry-lock-2026-12-16.txt` | `a2428ed4ae02d9dbfff2895449321f5a297182c3fd189cddfe630c6e0fa76747` |
| `m1-bounded-order-collection-green-diff-check-2026-12-16.txt` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `m1-bounded-order-collection-green-host-2026-12-16.metadata.json` | `62aecbb867ac4d282b9eb919afe04623ad5c82880cffd3bb740cd84cea042e7a` |
| `s3-synthetic-row-shared-budget-successor-protected-inputs-v6-2026-12-16.json` | `7a4b4110c23efe02551753e42316f5d7ce5dc0634f3c8555a6b042cc7092182f` |
| `s3-synthetic-row-shared-handoff-successor-protected-inputs-v6-2026-12-16.json` | `b235bff025ada47fb048cfbdfc8a5d5e58270ff87410965be068809eda0c7c1d` |
| `s3-synthetic-row-shared-budget-successor-protected-inputs-v5-2026-12-16.json` | `c1e0385d2ef5499b7afcb725737638134cb2390e6ff030753e6c3b265491f916` |
| `s3-synthetic-row-shared-handoff-successor-protected-inputs-v5-2026-12-16.json` | `11680e34de820a5ce9017e7c70b63e7b669b518882aee056ab1f75ade04545ed` |

## 2. 独立执行记录（UTC）

本轮总体时间窗：`2026-12-16T03:42:38Z` 至 `2026-12-16T03:48:23Z`（报告写入在本窗口之后）。以下命令均由本轮独立执行；容器测试使用 ADR-0047 参数直接以 `python` 为入口，仓库只读挂载，未写入仓库。

| 命令 | 时间窗（UTC） | 退出码 | 结果 |
| --- | --- | --- | --- |
| 只读哈希/metadata/清单核对（`shasum -a 256`、只读 Python 校验） | `03:42:38Z`–`03:43:42Z` | 0 | 全部输入/证据哈希与 metadata 一致；v6/v5 清单校验通过（详见 §3） |
| `docker image inspect m1-pw-probe:local --format '{{.Id}}'` | `03:43:42Z` | 0 | 镜像存在（`sha256:dcd8fb15...`） |
| `.venv/bin/python -B -m unittest discover -s tests/unit -v` | `03:43:42.954951`–`03:43:43.702566` | 0 | `Ran 974 tests`，`OK`，无 skip |
| `.venv/bin/python -B -m unittest discover -s tests/spec -v` | `03:43:44.142885`–`03:43:49.339857` | 0 | `Ran 764 tests`，`OK`，无 skip |
| `.venv/bin/python -B tools/check_m0.py` | `03:43:49.804171`–`03:43:50.734457` | 0 | `SUMMARY ok=324 warnings=1 failures=0`（见 §3.1 对 323/324 的说明） |
| `/Users/jj/.local/bin/poetry check --lock` | `03:43:50.895387`–`03:43:51.625502` | 0 | `All set!` |
| `git diff --check` | `03:43:51.688236`–`03:43:51.777229` | 0 | 空输出 |
| 隔离容器直接 `python -m unittest discover -s tests/collection -v`（第一次） | `03:43:55.542496`–`03:44:08.652188` | 0 | `Ran 27 tests`，`OK`，无 skip |
| 隔离容器直接 `python -m unittest discover -s tests/browser -v` | `03:44:13.125557`–`03:44:26.789867` | 0 | `Ran 36 tests`，`OK`，无 skip |
| 隔离容器直接 `python -m unittest discover -s tests/security -v` | `03:44:27.268482`–`03:44:32.090411` | 0 | `Ran 13 tests`，`OK`，无 skip |
| 隔离容器直接 `python -m unittest discover -s tests/collection -v`（第二次，复核 C09/C10 稳定性） | `03:48:07.311744`–`03:48:20.618621` | 0 | `Ran 27 tests`，`OK`，无 skip；C09/C10 全部通过，未见不稳定 |
| `.venv/bin/python -B -m unittest tests.spec.test_terminal_attempt_confirmation_spec -v` | 本轮只读定向核对 | 0 | `Ran 8 tests`，`OK`；17 条受保护输入断言通过 |

## 3. 逐项核查结论

### 3.1 哈希与证据真实性

- **metadata 输出哈希**：Red 两份与 Green 容器/主机 metadata 中的 `output_path` 均与实际文件 SHA-256 一致（上表逐项复算）。
- **metadata 输入哈希**：
  - Red 初始 metadata 的测试文件哈希 `2e2c55ec...` 对应实现前初始测试版本，与当前最终测试 `87bb201d...` 不同是预期历史事实，报告 `:57` 已如实标注；其余 4 个输入哈希与当前文件一致。
  - Red 最终 metadata 的 5 个输入哈希（含最终测试 `87bb201d...`、`boundary.py`、`orders.py`、`common.py`、fixture）均与当前文件一致；metadata 如实标注临时只读源码快照不含 `collection`。
  - 容器 Green metadata 的 12 项输入哈希与当前文件全部一致；4 个运行输出哈希全部一致。
  - 主机 metadata 的 `inputs_before` 与 `inputs_after` 完全相等，`inputs_stable=true`，且 22 项前后哈希均与当前对应文件一致。
- **Red 输出真实性**：两份 Red 输出均显示 `Ran 27 tests`、`FAILED (failures=27)`，0 errors；27 个 `AssertionError` 均为 `RED: target module shadow_rpa.collection.bounded is not implemented; spec Ready is recorded in ADR-0049 r3`（由测试 `bounded_module()` 显式 `self.fail`），不是依赖缺失、权限错误或导入环境错误。
- **Green 输出摘要**：容器 direct collection 27/27、wrapper 27+36+13、direct browser 36/36、direct security 13/13 全部 `OK`；主机 unit 974/974、spec 764/764、M0 `SUMMARY ok=323 warnings=1 failures=0`、poetry `All set!`、diff-check 空；均无 skip（unit 输出中 `skip` 字样仅出现在测试名，如 `test_empty_source_does_not_skip_bindings_or_original_output`，结果均为 `ok`，无 `skipped=` 摘要）。
- **M0 323/324 说明**：记录证据 `ok=323` 是 M0 运行时尚不存在 `green-host-2026-12-16.metadata.json`（该 metadata 在 M0 运行后写入），当前复跑因该 metadata JSON 已存在而为 `ok=324`，同时实现记录与就绪报告链接编辑后相对链接计数由 1693 增至 1724；当前复跑仍为 `warnings=1 failures=0`，不构成证据矛盾，但说明主机 M0 证据捕获后报告文档有编辑（报告未将自身/就绪报告列入受保护输入）。

### 3.2 合同符合性（逐项核对 ADR-0049 r3 §1–§5）

已核对并符合的项：

- **公开 API 与包根**：`__all__` 精确 5 符号；`src/shadow_rpa/collection/__init__.py` 为空包根；`collect_bounded_orders` 为关键字限定签名，参数名/默认值一致（`bounded.py:27-33,336-344`）。
- **输入类型与深快照**：`CollectionBudget` 冻结 slots kw_only、精确原生 `int`（拒绝 `bool`/非原生）、范围 `TypeError`/`ValueError` 正确；`CollectionRequest` 精确类型校验正确；`SourceRows.from_pages` 仅接受精确原生 `dict`/`int`/`list|tuple`/`dict`/标量，递归冻结为只读映射与 `tuple`，拒绝生成器/callable/`Decimal`/`MappingProxyType`/非字符串键，深快照不受外部修改，`rows_for_page` 对非原生/`<1`/缺失返回 `()`，`repr` 仅显示排序页码（`bounded.py:113-202`）。
- **优先级与复核**：输入校验先于取消/时钟；取消先于时钟非法；时钟非法（异常/非原生/负数/回退）与总预算严格 `>` 判定正确；`open_page`/`navigate`/`probe` 返回后、页处理后、结果冻结前均有复核；`finish()` 在冻结前再次复核并覆盖终态（`bounded.py:345-430,442-524`）。**但 `page_url` 返回后缺少复核，见 B-01。**
- **密封结果与导出**：`CollectionResult` 不可直接构造/子类化/`copy`/`deepcopy`/pickle/`__replace__`，属性写入/删除抛 `AttributeError`；8 槽字段与四态矩阵正确；`run_id` 非法 run 为 `None` 否则等于 `run.run_id`；`pages_observed` 仅在 `probe` 返回后追加、严格递增且每页至多一次；`to_dict()` 精确 8 键；`repr`/`str` 精确格式且不含订单/字段问题/URL/路径/原始值/异常文本（`bounded.py:205-276,398-430,459-463`）。
- **错误码映射**：4 个边界码转换与 7 个白名单透传正确，其余（含 `None`、`SHOP_IDENTITY_MISMATCH`、`BOUNDARY_RESOURCE_BUDGET_EXCEEDED`）归一为 `failed/BOUNDARY_OPERATION_FAILED`；采集层固定码齐全；`DUPLICATE_EXTERNAL_ID` 作为 `error_code` 而非 `field_issues`；`field_issues` 仅来自 `normalize_order` 的 `InvalidInput`（除 `bounded.py:504-505` 的不可达防御分支，见观察 4）（`bounded.py:48-64,269-276,496-512`）。
- **`waiting_human` 与探针形状**：`waiting_human` 逐字段精确形状（含 `passed is False`、`error_code is None`、`reason_code == "login"`、`run_id`、`page_index`、`session_state == "expired"`、`shop_matches is None`、`load_complete/structure_valid/is_true_zero is False`、`rows == ()`、`end_of_pages is None`）与边界实际输出一致；`passed is True` 的 `rows`/`true_zero` 一致性与类型校验正确（`bounded.py:291-333,464-472`）。
- **页内顺序**：`SOURCE_PAGE_MISMATCH` → 重复 ID（页内/跨页先于行对应）→ `SOURCE_ROW_MISMATCH` → `RECORD_LIMIT_EXCEEDED` → 逐行 `normalize_order` 汇总全部 `FieldIssue` → `replace` 追加不可变 `provenance.fixture_id/case_id`（值只来自 `request`，源行同名不可信字段不能覆盖）→ `end_of_pages`（`bounded.py:475-524`）。
- **所有权与依赖边界**：不关闭 `BoundaryRun`；仅导入标准库、`shadow_rpa.browser.boundary`、`shadow_rpa.domain.common`、`shadow_rpa.domain.orders`；无数据库/队列/CLI/DSL/子进程/网络，无 `allow_loopback` 或回调（`bounded.py:9-25`）。

### 3.3 测试质量

- 27 项测试对应 C01–C12：C01(1)、C02(1)、C03(1)、C04(2)、C05(1)、C06(2)、C07(3)、C08(3)、C09(5)、C10(1)、C11(5)、C12(2)，覆盖完整。
- 断言具体：逐字段对账、状态/错误码/订单/计数/`pages_observed`/`field_issues`/`run_id` 均有精确断言；C01/C02/C04 期望来自 fixture `expected`（C02 仅按新可信 scope 更新预期 provenance，C04 按单页 case 调整 `case_id/page`）；未发现调用被测实现生成期望。
- 负例 C07/C08 均使用真实 `baseline` run 配变异 `SourceRows`，`request.case_id="baseline"`；页内/跨页重复、错页码、缺/多/乱序行覆盖正确，且重复先于行对应。
- C09/C10 按计划使用 `delayed_load`/`ManualBoundaryClock`/`threading.Timer(0.05)`；C09 时间预算与 C10 各独立重复 3 轮，C10 定时器先 `cancel()` 再 `advance_ms()` 并注释时序假设；本轮两次独立容器复跑均通过，未见不稳定。
- `COLLECTION_CLOCK_INVALID` 与探针一致性防御分支未伪造测试，测试计划与实现记录均标 `not_run`；无 skip、无限超时或明显删断言。
- 轻微测试缺口见非阻断观察 5（C09/C10 条件性“额外断言”未显式区分、C08 部分场景未查 `repr`/部分负例未查脱敏、C11 未断言精确 `repr` 格式）。

### 3.4 v6 受保护输入清单与守卫

- **supersede 关系**：两份 v6 清单的 `m1_bounded_order_collection_successor.previous_manifest` 均指向对应 v5 清单，`previous_manifest_sha256` 分别为 `c1e0385d...` 与 `11680e34...`，与现存 v5 文件实际 SHA-256 一致；顶层 `supersedes_manifest` 沿用 v5 既有的原始基线引用（successor 嵌套块记录上一版），与既有 v5/v4 约定一致。
- **内容集合**：`exact_src_files` 均为 26 项，与当前 `src/` 下全部文件集合一致（含 `workflow.schema.json` 与两个新增 collection 文件）；相对 v5 仅新增 `src/shadow_rpa/collection/__init__.py`、`src/shadow_rpa/collection/bounded.py`，无删除。`sha256` 条目 budget 63 条、handoff 49 条，全部经 `protected_input_bytes` 规范化复算一致；相对 v5 仅新增两个 collection 源码条目并更新必要传递守卫（budget：`test_durable_rejection_handoff_spec.py`、`test_rejected_batch_stop_spec.py`；handoff：`test_rejected_batch_stop_spec.py`），其余条目未变。
- **6 个守卫修改**：6 个文件 mtime 均为 2026-12-16 11:38；两个清单型守卫改指 v6 且条目数断言 63/49；`test_rejected_batch_stop_spec.py`、`test_safety_incident_spec.py`（29 项）、`test_step_service_linkage_spec.py`、`test_terminal_attempt_cleanup_spec.py` 追加两个 collection 源码哈希；v6 记录的 6 个修改前哈希均与上一轮 `m1-browser-boundary-review-green-host-2026-12-16.metadata.json` 的 `inputs_before/after` 一致，修改后哈希与当前文件一致；未发现删除断言或 skip。7 个守卫测试均通过（spec 764/764）。
- **第 7 个守卫**：`tests/spec/test_terminal_attempt_confirmation_spec.py` mtime 为 2026-12-13 11:59，未被 v6 列为修改项；仍仅保护既有 17 个路径，定向运行 `Ran 8 tests`/`OK`。
- **历史保留**：v5 及更早清单 mtime 分别为 2026-12-16 10:38 及更早，未在本切片时间窗改动；v5/v6 各嵌套 successor 的 `previous_manifest_sha256` 均与现存前一清单实际哈希一致；证据目录中本切片时间窗内新增/改动的仅为本次 Red/Green/v6 文件，历史证据未被改写。

### 3.5 报告与状态表述

- 实现记录中的哈希、时间窗、退出码与结果与证据/metadata 一致（除下述 N-01 表述问题）；状态行 `:3` 与 §8 `:97` 明确“独立实现复核尚未完成，切片未宣布通过”；就绪报告 §9 `:126` 同步；未夸大覆盖，`not_run` 子项与未覆盖范围（真实平台/DOM/DSL/MySQL/receipt/CLI/生产验收、AC/trace 3 passed/39 planned）表述正确。
- 问题：实现记录 `:35` 声称“每个外部调用（`page_url`/`open_page`/`navigate`/`probe`）返回后……均重新采样时钟并复核”，与实际代码不符（缺 `page_url` 后复核）；`:48` 的 C09 摘要未列出边界页预算测试（实际有 5 项测试，包括 `test_c09_boundary_page_budget_maps_to_page_limit`）。

## 4. 问题列表

### 阻断（1）

1. **B-01：`page_url` 返回后缺少合同要求的取消/时钟/预算复核**
   - 位置：`src/shadow_rpa/collection/bounded.py:439-443`（`page_url` 在 `:439`，`:440-441` 直接解释返回值，`:442` 调用 `open_page`，首次复核在 `:443`）；合同依据：`docs/adr/0049-m1-bounded-order-collection-contract.md:93`（§3.3 明确列出 `page_url`/`open_page`/`navigate`/`probe` 每个外部调用返回后、解释其结果之前必须重新采样时钟并依次检查取消 > 时钟非法 > 总预算，命中即返回终态并停止，不再解释该操作结果）；实现记录 `docs/test-reports/m1-bounded-order-collection-implementation-2026-12-16.md:35` 亦声称已覆盖该检查。
   - 问题：代码在 `run.page_url(page_index=page_index)` 返回后没有调用 `check_priority()`，直接检查 `target` 类型并进入 `run.open_page(...)`；如果取消、时钟异常/回退或总预算在 `page_url` 期间/返回时命中，采集层不会按要求立即停止，而是继续调用 `open_page` 后才在 `:443` 复核。这违反了冻结的检查点顺序与“命中即返回对应终态并停止，不再解释该操作结果”。
   - 影响：在时序窗口内可能发生取消/超预算后的额外浏览器边界操作（打开页面试探前的 `open_page`），与合同 §3.3/§3.4/§3.5 及“不进入后续操作”的预算/取消语义不符；现有 C09/C10 测试只覆盖导航/探针阶段，未覆盖 `page_url` 后复核，因此 27/27 Green 不能证明该点。需补充复核逻辑与相应验证后方可接受 Green。

### 需修订（1）

1. **N-01：实现记录对复核点的表述与实现/合同不一致（且 C09 摘要不完整）**
   - 位置：`docs/test-reports/m1-bounded-order-collection-implementation-2026-12-16.md:35`、`:48`。
   - 问题：`:35` 声称四个外部调用（含 `page_url`）返回后均重新采样复核，但实现 `bounded.py:439-443` 未在 `page_url` 后复核；`:48` 对 C09 的摘要仅列页数/记录数/时间预算/前置取消，遗漏实际存在的 `test_c09_boundary_page_budget_maps_to_page_limit`（边界页预算映射）测试。
   - 依据：合同 `:93`、实现 `bounded.py:439-443`、测试 `tests/collection/test_bounded_order_collection.py:572-588`。影响：报告高估合同符合性，需在 B-01 修复后同步修正报告表述与覆盖摘要。

### 非阻断观察（5）

1. **`SourceRows` 未阻止删除内部槽属性**：`src/shadow_rpa/collection/bounded.py:165-194`（仅在 `:171` 重写 `__setattr__`，未重写 `__delattr__`）。只读探针确认 `del rows._pages` 成功，随后 `rows_for_page(1)` 抛 `AttributeError`。依据：合同 §2.3 要求“不可变源行集合”；未显式要求密封删除，且不影响数据泄漏或正常路径。建议补 `__delattr__` 或说明内部属性边界。
2. **`_probe_matches` 额外要求 `error_code is None`、`reason_code is None`**：`bounded.py:313-314`。依据：合同 §3.8 `:101` 的 `passed is True` 必满足条件未列出这两项；当前边界 `_probe_result` 成功路径始终为 `None`，无可观察差异，但实现比合同文字更严格。
3. **`passed` 判定使用真值而非恒等**：`bounded.py:446,456,468` 使用 `if not opened.passed`/`if not navigation.passed`/`if not probe.passed`，而合同 §3.5/§3.6/§3.8 使用 `is False`/`is True` 语义。依据：边界密封结果当前均为 `bool`，无实际差异；建议统一恒等判断以防边界类型演进。
4. **不可达的合成 `FieldIssue` 分支**：`bounded.py:504-505` 在 `normalize_order` 返回既非 `InvalidInput` 也非 `CanonicalOrder` 时追加 `FieldIssue(field="row", code="INVALID_INPUT")`。依据：合同 §2.4 规定 `field_issues` 只来自 `normalize_order` 的 `InvalidInput`；当前领域函数返回类型封闭，该分支不可达，但若触发会制造非领域码。
5. **测试细节缺口**：C09/C10 测试（`tests/collection/test_bounded_order_collection.py:607-638,659-697`）未对 `pages_observed == (1,)` 写显式的条件性“探针成功结果被覆盖”额外断言（仅以无条件终态断言覆盖）；C08（`:484-551`）仅在部分场景检查 `to_dict()` 脱敏，未检查 `repr` 及错页码/跨页重复场景的脱敏；C11（`:858-897`）未断言 `repr`/`str` 的精确格式（仅检查不含敏感片段）。均不影响已通过的行为断言，建议后续补齐。

## 5. 结论

- **阻断 1 项（B-01）；需修订 1 项（N-01）；非阻断观察 5 项。**
- **是否同意接受“有界订单采集与标准映射本地合成子集实现 Green”：不同意。** B-01 是对冻结 ADR-0049 r3 §3.3 检查点顺序与“命中即停止”要求的直接实现偏离，且实现记录 N-01 对其作出了不符合实际的合规声明；需修复 B-01（在 `page_url` 返回后、解释其结果/调用 `open_page` 前执行取消 > 时钟非法 > 总预算复核，并补充相应验证）并修正 N-01 后重新独立复核，达到 0 阻断方可接受。若后续满足 0 阻断，该结论也仅针对 ADR-0049 r3 合同本地合成子集，不等于 M1 完整通过、B11 完整注入路径、CLI/MySQL/receipt 闭环、业务批准或生产验收。
- 本轮只读复核，未修改任何实现、测试、证据、清单、规格或状态文档；唯一写入为本审查报告；未创建 commit、未发布、未修改 Git 身份、未安装依赖，未读取或执行 `.legacy/pre-rebuild/`。
