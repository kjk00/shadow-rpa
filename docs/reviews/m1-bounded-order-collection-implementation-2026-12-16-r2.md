# 第二轮独立实现复核（re-review）：M1 有界订单采集与标准映射（ADR-0049 r3，2026-12-16）

状态：**第二轮独立实现复核完成；上一轮阻断 1 项（B-01）与需修订 1 项（N-01）均已关闭；本轮阻断 0 项、需修订 0 项；同意接受“有界订单采集与标准映射本地合成子集实现 Green”。** 本报告仅针对 [ADR-0049 r3](../adr/0049-m1-bounded-order-collection-contract.md) 与[测试计划 r3](../test-plans/m1-bounded-order-collection-v1.md)（含修复补录）的本地合成子集，不表示 M1 完整通过、B11 完整注入路径、CLI/MySQL/receipt 闭环、业务批准或生产验收。

审查角色：独立实现审查角色（非实现者）。本轮只读复核并独立执行命令；未修改任何实现、测试、证据、清单、规格或状态文档，唯一写入为本报告；未创建 commit、未发布、未修改 Git 身份、未安装依赖，未读取或执行 `.legacy/pre-rebuild/`。

上一轮复核报告：[独立实现复核：M1 有界订单采集与标准映射（2026-12-16）](./m1-bounded-order-collection-implementation-2026-12-16.md)，SHA-256 `e232e202e4b14a26a22ab891ed941434b664be3e57aba48d91ef6cd992a9c86c`，结论为阻断 1（B-01）、需修订 1（N-01）、非阻断 5、不同意接受实现 Green。

## 1. 被审查对象与哈希核对

以下 SHA-256 均由本轮独立以只读 `shasum -a 256` 复算，与给定值一致：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0049-m1-bounded-order-collection-contract.md` | `61a4eb13805aa79e2a6b7bf1e358d1b1b8c7d0c47c06bcba761cb99db6aab55e` |
| `docs/test-plans/m1-bounded-order-collection-v1.md` | `0107c51ea670e84482a347b0bad3b257804371758cb0858abefb10545c2707b4` |
| `src/shadow_rpa/collection/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/shadow_rpa/collection/bounded.py` | `062f55d4a9bb0b6d133fb489763f30df4f3d7aaa6f716a0d3a4ba8e00bc4bcb9` |
| `tests/collection/test_bounded_order_collection.py` | `1a9295b757b2d669c33b4b8f2235e5c668a788527ca3cc0ae3abde866e016b45` |
| `docs/test-reports/m1-bounded-order-collection-review-fixes-2026-12-16.md` | `6e2c32171679bbcfcd6ef41b0c7c16f1598fed18af51115801974e0effa42f1a` |
| `docs/test-reports/m1-bounded-order-collection-implementation-2026-12-16.md` | `b82be29ee7986a8339e4ba2609531f7347a91c62f20f1ef746a7343719ae652e` |
| `docs/test-reports/m1-browser-environment-readiness-2026-12-15.md` | `b2b99bb0c82fd8b7fc3dc0935e204068fbea469ab70f7cde0201c320ded744e0` |
| `src/shadow_rpa/browser/boundary.py` | `bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe` |
| `src/shadow_rpa/domain/orders.py` | `4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13` |
| `src/shadow_rpa/domain/common.py` | `5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |

说明：修复前 `src/shadow_rpa/collection/bounded.py` 为 `6e9c58fe163c065775098f31bb6175937252868de173e50e9a28689a38fe54c3`（上一轮哈希），修复后为 `062f55d4…`；`boundary.py`、`orders.py`、`common.py`、fixture、ADR 与 `collection/__init__.py` 未变。

第二轮证据与 v7 清单哈希复算结果：

| 证据/清单 | SHA-256 |
| --- | --- |
| `m1-bounded-order-collection-review-fix-red-2026-12-16.txt` | `ce249b0b4fb5916e2a5ed41cbc303ca03638c01b88f012ff03d67113483c0f29` |
| `m1-bounded-order-collection-review-fix-red-2026-12-16.metadata.json` | `7e7397d6289cc23f2a203f3ae6592a066633e09b87f523349b65afb1b1814f65` |
| `m1-bounded-order-collection-review-fix-green-container-direct-2026-12-16.txt` | `c6d5791378d06c5492b7fef42c145b33a43ed3511d03136c76e1af596a867cd7` |
| `m1-bounded-order-collection-review-fix-green-container-wrapper-2026-12-16.txt` | `9ea1569f53181ae84cdeff6514f9d24c9d7c9689ce05b9e91860eb62da86e34a` |
| `m1-bounded-order-collection-review-fix-green-container-direct-browser-2026-12-16.txt` | `4c90a506fd4b81528228878e23070bd04f45a350542990dd0d67c49acfc169bb` |
| `m1-bounded-order-collection-review-fix-green-container-direct-security-2026-12-16.txt` | `1a9ddc6cdec9abe7a4f9f6c6573a6fbb0756f94ec379edcfd631a55b340b424b` |
| `m1-bounded-order-collection-review-fix-green-container-2026-12-16.metadata.json` | `57c121ef8a52786c0497d9408686dda558ef52d1de931e1a3517a7b58ad5e0f4` |
| `m1-bounded-order-collection-review-fix-green-unit-2026-12-16.txt` | `e4080bb0533822dd4767e8331ef0e3b9d47591a102f910ad7158c727c205ed61` |
| `m1-bounded-order-collection-review-fix-green-spec-2026-12-16.txt` | `ff1e703316bb1ac655f10d15670299b5ce20be5efa54abb7ae39008953a92f19` |
| `m1-bounded-order-collection-review-fix-green-m0-2026-12-16.txt` | `6dc68bd23f8d89ccc6f2dffbc21e9eb428d209734759f4f609b7e48344f492bd` |
| `m1-bounded-order-collection-review-fix-green-poetry-lock-2026-12-16.txt` | `a2428ed4ae02d9dbfff2895449321f5a297182c3fd189cddfe630c6e0fa76747` |
| `m1-bounded-order-collection-review-fix-green-diff-check-2026-12-16.txt` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `m1-bounded-order-collection-review-fix-green-host-2026-12-16.metadata.json` | `8ff0c3a0468d8094ce37c9b0fd8e85eace3e84a9978f74f6713afbb6b804083f` |
| `s3-synthetic-row-shared-budget-successor-protected-inputs-v7-2026-12-16.json` | `e9909e79c0bd66a5462faed8d5e3f9dd307ec48d7b9cd26c4a4aa7a563893a72` |
| `s3-synthetic-row-shared-handoff-successor-protected-inputs-v7-2026-12-16.json` | `b9ab27db4a095b8b920d2a6f25d30de8ee3e9ba08815c8002dd0de1aad15a6dc` |
| `s3-synthetic-row-shared-budget-successor-protected-inputs-v6-2026-12-16.json` | `7a4b4110c23efe02551753e42316f5d7ce5dc0634f3c8555a6b042cc7092182f` |
| `s3-synthetic-row-shared-handoff-successor-protected-inputs-v6-2026-12-16.json` | `b235bff025ada47fb048cfbdfc8a5d5e58270ff87410965be068809eda0c7c1d` |

## 2. 独立执行记录（UTC）

本轮总体时间窗：`2026-12-16T03:54:29Z` 至 `2026-12-16T03:57:10Z`（报告写入在本窗口之后）。以下命令均由本轮独立执行；容器测试使用 ADR-0047 参数直接以 `python` 为入口，仓库只读挂载，未写入仓库。

| 命令 | 时间窗（UTC） | 退出码 | 结果 |
| --- | --- | --- | --- |
| 只读哈希/metadata/清单核对（`shasum -a 256`、只读 Python 校验） | `03:54:29Z`–`03:55:14Z` | 0 | 全部输入/证据哈希与 metadata 一致；v7/v6/v5 清单链校验通过（详见 §3） |
| `.venv/bin/python -B -m unittest discover -s tests/unit -v` | `03:55:14.857263`–`03:55:15.586320` | 0 | `Ran 974 tests`，`OK`，无 skip |
| `.venv/bin/python -B -m unittest discover -s tests/spec -v` | `03:55:16.020505`–`03:55:20.888393` | 0 | `Ran 764 tests`，`OK`，无 skip |
| `.venv/bin/python -B tools/check_m0.py` | `03:55:21.299384`–`03:55:22.168535` | 0 | `SUMMARY ok=329 warnings=1 failures=0`（与记录 328 的差异见 §3.4） |
| `/Users/jj/.local/bin/poetry check --lock` | `03:55:23.165540`–`03:55:23.805392` | 0 | `All set!` |
| `git diff --check` | `03:55:23.867614`–`03:55:23.966171` | 0 | 空输出 |
| 隔离容器直接 `python -m unittest discover -s tests/collection -v`（第一次） | `03:55:27.574883`–`03:55:40.419729` | 0 | `Ran 29 tests`，`OK`，无 skip；含两项新增 `page_url` 后复核测试通过 |
| 隔离容器直接 `python -m unittest discover -s tests/collection -v`（第二次，复核新增测试稳定性） | `03:55:45.023904`–`03:55:58.810738` | 0 | `Ran 29 tests`，`OK`，无 skip；结果一致 |
| 隔离容器直接 `python -m unittest discover -s tests/browser -v` | `03:56:03.146834`–`03:56:16.813522` | 0 | `Ran 36 tests`，`OK`，无 skip |
| 隔离容器直接 `python -m unittest discover -s tests/security -v` | `03:56:17.273823`–`03:56:22.119119` | 0 | `Ran 13 tests`，`OK`，无 skip |

## 3. 逐项核查结论

### 3.1 B-01 修复核查

- **修复位置与内容**：`src/shadow_rpa/collection/bounded.py:439` 调用 `run.page_url(page_index=page_index)` 后，`:440-442` 新增 `check = check_priority()` 及 `if check is not None: return finish(check[0], check[1], None)`；`:443` 才解释 `type(target) is not str`，`:445` 才调用 `run.open_page(...)`。后续行号整体后移 3 行（如 `pages_observed.append` 位于 `:463`、不可达 `FieldIssue` 分支位于 `:508`、`page_index += 1` 位于 `:527`）。修复精确位于 `page_url` 返回后、解释其结果与调用 `open_page` 之前。
- **检查顺序**：`check_priority()` 顺序仍为取消 > 时钟非法 > 总预算（严格 `>`，`budget_exceeded` 语义），与 ADR-0049 r3 §3.3 一致；命中任一条件即通过 `finish(check[0], check[1], None)` 返回对应终态并停止，不再解释 `page_url` 返回值、不再调用 `open_page`。
- **边界与优先级交互**：`page_url` 返回 `None`（关闭/非原生/越界）时，新复核先于类型解释执行；若同时命中取消/时钟非法/超预算，终态优先于 `BOUNDARY_OPERATION_FAILED`，符合“输入校验 > 取消 > 时钟非法 > 总预算 > 操作结果”的全局优先级。未命中时仍按原逻辑返回 `failed/BOUNDARY_OPERATION_FAILED`。
- **`finish()` 二次复核**：结果冻结前的取消/时钟/预算二次复核未改动，仍与 `page_url` 后复核构成双保险；`pages_observed` 仍仅在 `probe` 返回后追加，新增检查点不会提前写入页码。
- **新增两项测试**：
  - `tests/collection/test_bounded_order_collection.py:641` `test_c09_budget_checked_after_page_url_before_open_page`：用 `sys.settrace` 在 `BoundaryRun.page_url` 的 `return` 事件推进 `clock.advance_ms(delta_ms=200)`（超过采集预算 `max_total_ms=100`，低于 run policy `max_total_ms=5000`），在 `BoundaryRun.open_page` 的 `call` 事件记录调用；断言 `fired`、`failed/COLLECTION_TIME_BUDGET_EXCEEDED`、`orders=()`、`accepted_count=0`、`pages_observed=()`、`open_page_calls == []`，并确认 `run.open_page(page_index=1).passed` 仍为真（说明拦截来自采集层复核而非边界拒绝）。
  - `tests/collection/test_bounded_order_collection.py:753` `test_c10_cancel_checked_after_page_url_before_open_page`：同样以 `page_url` 返回事件触发 `cancel.cancel()`，断言 `fired`、`canceled/COLLECTION_CANCELLED`、`orders=()`、`accepted_count=0`、`pages_observed=()`、`open_page_calls == []`。
  - 两项测试均在 `finally: sys.settrace(None)` 清理；未修改私有状态、未使用 `sleep` 或依赖时序的定时器、无 skip、无删除既有断言；仅针对 `self is run` 且 `co_name` 匹配的记录，触发条件确定。本轮两次独立容器复跑均通过且结果一致，未见不稳定。
  - 测试文件仅新增 `import sys` 与上述两项测试，其余 27 项未改（本轮逐项运行与上一轮 27 项对应关系不变）。

### 3.2 N-01 关闭与文档一致性

- **实现记录更正**：`docs/test-reports/m1-bounded-order-collection-implementation-2026-12-16.md:35` 的复核点表述已与修复后代码一致，并加注“初版遗漏 `page_url` 返回后复核，经独立复核 B-01 指出后已补齐”；`:48` 的 C09 摘要已补入 `test_c09_boundary_page_budget_maps_to_page_limit` 及新增的 `page_url` 返回后时间预算复核，C10 摘要补入新增的取消复核；`:29`、`:45` 更新 `bounded.py`（`062f55d4…`，注明初版 `6e9c58fe…`）与测试（29 项，`1a9295b7…`）哈希；`:3` 状态行与 `:97` 仍明确“重新复核尚未完成，切片未宣布通过”。N-01 关闭。
- **修复记录**：`docs/test-reports/m1-bounded-order-collection-review-fixes-2026-12-16.md` 的 B-01/N-01 处置、修复前 Red 时间窗（`03:50:47.374`–`03:51:00.211`）、修复后 Green 时间窗、主机回归、v7 清单说明及状态行均与本轮复算的证据、metadata 一致；状态行明确“独立复核尚未完成，切片未宣布通过”，未提前宣称通过。
- **测试计划**：`docs/test-plans/m1-bounded-order-collection-v1.md` 追加修复补录（r3 + 补录），未改变冻结合同内容；哈希与给定值一致。
- **就绪报告**：`docs/test-reports/m1-browser-environment-readiness-2026-12-15.md` §9 原有记录保留，新增 §9.1（`:128-133`）：独立复核报告哈希、Red、修复与 Green 引用一致，`:133` 明确“B-01 与 N-01 已处置，重新独立复核尚未完成，切片仍未宣布通过”。文档表述未夸大覆盖或提前宣布通过。

### 3.3 回归与合同偏离核查

- 除 §3.1 新增的 `page_url` 后复核外，`bounded.py` 相对修复前无其他逻辑变更；`check_priority()` 顺序、错误码映射、密封结果、`waiting_human` 精确形状、页内处理顺序、`normalize_order` 汇总与 provenance 追加、`end_of_pages` 判定均未变，未发现新的合同偏离。
- `page_url` 返回 `None` 的既有处理路径保持 `BOUNDARY_OPERATION_FAILED`；新增复核只在其之前增加终态短路，不改变未命中时的返回值。
- 主机 unit 974、spec 764、容器 browser 36、security 13、collection 29 全部通过，无 skip；既有 C09/C10 时序测试与新增测试共同通过，未观察到回归。

### 3.4 证据真实性

- **修复前 Red**：`m1-bounded-order-collection-review-fix-red-2026-12-16.txt` 显示 `Ran 29 tests in 12.098s`、`FAILED (failures=2)`，仅两项新增测试失败于 `self.assertEqual(open_page_calls, [])`（`AssertionError: Lists differ: [1] != []`），其余 27 项 ok、0 errors；失败原因是修复前实现在 `page_url` 返回后继续调用 `open_page`（`open_page_calls` 实际为 `[1]`），属预期实现行为而非环境/导入错误。
- **Red metadata**：`exit_code=1`，`started_utc=03:50:47.374860`、`finished_utc=03:51:00.211671`，输出哈希与 Red 文本一致；输入中测试 `1a9295b7…` 与当前一致，`bounded.py` 记为修复前 `6e9c58fe…`（与当前 `062f55d4…` 不同为预期修复前状态），`boundary.py`/`orders.py`/`common.py`/fixture 与当前一致。
- **容器 Green**：4 个运行输出哈希均与 metadata 一致，`exit_code=0`，结果为 direct `Ran 29 tests`/OK、wrapper 29/36/13 均 OK、browser 36/OK、security 13/OK；metadata 的 12 项 `inputs` 全部与当前文件一致，`inputs == inputs_before` 且 `inputs_stable=true`（容器 metadata 以 `inputs`/`inputs_before` 记录，无 `inputs_after`）。
- **主机 Green**：5 个运行输出哈希均与 metadata 一致，`exit_code=0`；metadata 的 21 项 `inputs_before/after` 全部与当前对应文件一致且前后相等、`inputs_stable=true`。
- **M0 328/329 差异**：主机复跑得 `SUMMARY ok=329 warnings=1 failures=0`，记录为 `ok=328`。逐行 `diff` 显示差异仅为链接计数 `1726`→`1759` 及新增解析的 `m1-bounded-order-collection-review-fix-green-host-2026-12-16.metadata.json` 一项 JSON（`ok=328`→`329`）；相关文档 mtime（review-fixes 11:53:43、implementation 11:54:02、test-plan/readiness 11:54:10）均晚于 M0 证据（11:53:19）及 metadata 写入，差异由文档补录与元数据后续落盘所致，`warnings=1 failures=0` 一致，非证据失实或缺陷。修复记录未逐字说明该后续写入顺序，属非阻断观察。

### 3.5 v7 受保护输入清单与守卫

- **supersede 链**：两份 v7 清单新增 `m1_bounded_order_collection_review_fix_successor`（`created_utc` `2026-12-16T03:51:55+00:00`），`previous_manifest` 指向对应 v6 清单，`previous_manifest_sha256` 分别为 `7a4b4110…` 与 `b235bff0…`，与现存 v6 文件实际 SHA-256 一致；`added_source_files=[]`。v7 内所有嵌套 successor 的 `previous_manifest_sha256` 均与现存前序清单一致。
- **内容集合**：`exact_src_files` 两份均为 26 项，与当前 `src/` 全部文件集合一致，无增删；`sha256` 条目 budget 63 条、handoff 49 条，全部经 `protected_input_bytes` 规范化复算一致（含 `docs/traceability.csv` 规范化口径）。
- **相对 v6 变更范围**：budget v7 仅 `src/shadow_rpa/collection/bounded.py`（`6e9c58fe…`→`062f55d4…`）、`tests/spec/test_durable_rejection_handoff_spec.py`（`11fbb124…`→`74bd95de…`）、`tests/spec/test_rejected_batch_stop_spec.py`（`885ec69a…`→`09455b74…`）三项哈希变更；handoff v7 仅 `bounded.py` 与 `test_rejected_batch_stop_spec.py` 两项变更；无新增/删除条目；v7 修改前哈希与 v6 对应修改后哈希一致，修改后哈希与当前文件一致。
- **6 个守卫修改**：`test_attempt_receipt_budget_spec.py`（`596bb00e…`，`:237` 改指 v7、`:238` 条目数断言 63）、`test_durable_rejection_handoff_spec.py`（`74bd95de…`，`:234` 改指 v7）、`test_rejected_batch_stop_spec.py`（`09455b74…`，内嵌 `PROTECTED_INPUTS` 更新 `bounded.py` 哈希）、`test_safety_incident_spec.py`（`cafba8cf…`，`:258` 条目数断言 29 不变）、`test_step_service_linkage_spec.py`（`3c5952ee…`）、`test_terminal_attempt_cleanup_spec.py`（`c78ad5da…`），mtime 均为 2026-12-16 11:51:35–11:51:43；均为最小必要更新，未删除断言、未 skip；7 个守卫测试全部通过（spec 764/764）。
- **第 7 个守卫**：`tests/spec/test_terminal_attempt_confirmation_spec.py` mtime 仍为 2026-12-13 11:59:30，SHA `7f5e6191f04b71cc11c8729f3113894a7638d348d764358dc03668516019712d`，未改且通过。
- **历史保留**：v6（11:38:43）及更早 v5（10:38:10）等清单 mtime 未变；修复轮时间窗内证据目录仅新增/改动 review-fix 与 v7 相关文件，历史证据未被改写。

### 3.6 上一轮非阻断观察与文档状态

- 上一轮 5 项非阻断观察（`SourceRows` 未重写 `__delattr__`、`_probe_matches` 额外要求 `error_code/reason_code is None`、`passed` 真值判断、不可达合成 `FieldIssue` 分支、测试细节缺口）在修复记录 `:64` 被完整保留记录并说明本轮未修改；本轮复核代码未发现相关新增问题，保持非阻断。
- 文档状态一致：实现记录、修复记录、就绪报告均未宣布切片通过，等待本报告复核结论；本轮报告写入后，复核完成状态由后续流程按需更新（本报告不修改其他文档）。

## 4. 问题列表

### 阻断（0）

无。上一轮 B-01 已关闭。

### 需修订（0）

无。上一轮 N-01 已关闭。

### 非阻断观察（保留 5 项 + 本轮 2 项）

1. **（保留）`SourceRows` 未阻止删除内部槽属性**：`bounded.py`（`__setattr__` 已重写，未重写 `__delattr__`）；不影响正常路径，建议后续补充。
2. **（保留）`_probe_matches` 额外要求 `error_code is None`、`reason_code is None`**：比合同 §3.8 文字更严格，当前无差异。
3. **（保留）`passed` 判定使用真值而非恒等**：`bounded.py` 使用 `if not opened.passed` 等，当前边界结果均为 `bool`，无实际差异。
4. **（保留）不可达的合成 `FieldIssue` 分支**：`bounded.py:508` 附近，当前领域函数返回类型封闭，不可达。
5. **（保留）测试细节缺口**：C09/C10 条件性额外断言、C08 部分场景 `repr`/脱敏、C11 精确 `repr` 格式；均不影响已通过的行为断言。
6. **（本轮新增）M0 记录值 `ok=328` 与复跑 `ok=329` 的说明缺失**：差异由 M0 运行后补录文档与写入 host metadata 引起，`warnings=1 failures=0` 一致，非缺陷；建议修复记录对后续文档/metadata 落盘时序加注一句，避免复跑者误判。
7. **（本轮新增）C10 新增测试前多一空行**：`tests/collection/test_bounded_order_collection.py:752` 两个测试方法之间有两个空行（格式风格问题，不影响运行与可读性）。

## 5. 结论

- **阻断 0 项；需修订 0 项；非阻断观察 7 项（保留上一轮 5 项 + 本轮 2 项）。**
- **是否同意接受“有界订单采集与标准映射本地合成子集实现 Green”：同意。** 上一轮 B-01 已按 ADR-0049 r3 §3.3 在 `page_url` 返回后、解释结果与调用 `open_page` 前补齐取消 > 时钟非法 > 总预算复核并命中即返回终态，新增两项确定性回归测试经修复前 Red（`open_page_calls` 实际 `[1]`、仅两项新增测试失败）与修复后两次容器 Green 验证；N-01 已关闭，证据、metadata、v7 清单链与文档状态一致。
- **范围声明**：本结论仅针对 ADR-0049 r3 合同及测试计划 r3（含修复补录）的本地合成子集，不等于 M1 完整通过、B11 完整注入路径、CLI/MySQL/receipt 闭环、业务批准或生产验收。
- 本轮只读复核，未修改任何实现、测试、证据、清单、规格或状态文档；唯一写入为本审查报告；未创建 commit、未发布、未修改 Git 身份、未安装依赖，未读取或执行 `.legacy/pre-rebuild/`。
