# 独立规格复审：M1 有界订单采集与标准映射合同与测试计划（r2，2026-12-16）

审查角色：独立规格审查角色（与开发/主代理分离）。本轮只读复审，未编写或执行任何实现/测试代码，未读取 `.legacy/pre-rebuild/`，未安装依赖、创建基础设施、提交、发布或发送消息；仅写入本报告文件。

## 1. 审查对象与关键输入哈希

以下 SHA-256 于 2026-12-16 以只读 `shasum -a 256` 计算：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0049-m1-bounded-order-collection-contract.md`（r2） | `deeee3e7834a60043247fddf256cd41606326bfeba9ca150ad0cd0b08fb3e115` |
| `docs/test-plans/m1-bounded-order-collection-v1.md`（r2） | `c98d0485997daf05b290e9a743178e3b503f811d6d7c24d1871047ea32a18fb7` |
| `docs/reviews/m1-bounded-order-collection-spec-2026-12-16.md`（上一轮审查） | `fe0a1c0aea674af96f207a56321d7961e0c908b528b4e81363b85c3bd4dece51` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `docs/adr/0045-m1-browser-boundary-contract.md`（r5） | `651072a4b2546ef1320f2a5baea5678dae4290643d87640a3c44381db51d048f` |
| `docs/adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md` | `2d841f930cad30f4c7a41283596888bac9a6f7ac56294ac5a0776f62d3323674` |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `33cfedc621b301ad42e63965a195ef38aa9c7f805551f4924f95d196c397cfe0` |
| `src/shadow_rpa/domain/orders.py` | `4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13` |
| `src/shadow_rpa/domain/common.py` | `5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de` |
| `src/shadow_rpa/browser/boundary.py` | `bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe` |
| `src/shadow_rpa/browser/_fixture.py` | `670444b306d767bc378a479d570beece2e211cbabda93e19d9e3df3aec4b51f1` |

两份审查对象的相对 Markdown 链接经只读解析均指向存在的文件；`src/shadow_rpa/collection` 尚不存在，符合 Red 前状态。

## 2. 上一轮问题关闭情况

### 阻断项 B-01–B-05

| 编号 | 状态 | 核对结果 |
| --- | --- | --- |
| B-01 | 已关闭 | ADR-0049 §2.2 `:29` 将允许集合限定为边界实际接受 7 个 `case_id`，与 ADR-0045 §5.3、`_fixture.V1_CASES`、`ACCEPTED_CASES` 一致；`:31` 与测试计划 `:10` 明确映射负例使用 `baseline` run + 变异 `SourceRows`、`request.case_id="baseline"`，`provenance.case_id` 保持 `baseline`，字段问题由 `field_issues`/`error_code` 报告。C07/C08 构造可达。 |
| B-02 | 已关闭 | ADR-0049 §2.4 `:63,65` 明确 `DUPLICATE_EXTERNAL_ID` 为 `error_code` 并列入固定码，`field_issues` 仅来自 `normalize_order`；§3.10 `:104-106` 规定检测顺序为页检查 > 重复检查 > 行对应，页内与跨页重复同码。C07 重复负例（page 1 源行重复 `SYN-O-001`）与 C08 跨页重复（page 2 源行 `external_id=SYN-O-001,page=2`）均在行对应前判定，与 fixture 探针行事实自洽。 |
| B-03 | 已关闭（有新增残留，见新 B-01） | ADR-0049 §2.4 `:63-64` 冻结采集层码与边界码映射（`BOUNDARY_CANCELLED`→`canceled/COLLECTION_CANCELLED`、时钟/总预算/页预算分别映射、7 项白名单透传、其余归一 `BOUNDARY_OPERATION_FAILED`），覆盖 `open_page/navigate/probe` 可能返回的错误码；§3 `:89,93` 固定取消 > 时钟非法 > 总预算 > 边界/操作结果 > 页内问题，每次外部调用返回后先复核再解释结果。但 §3.5 括号与映射表冲突，见新 B-01。 |
| B-04 | 已关闭 | ADR-0049 §3.1 `:91` 先检查取消再采样时钟，§3.2 `:92` 定义非法时钟，§3.12 `:112` 明确 `COLLECTION_CLOCK_INVALID` 在公开精确时钟类型下不可触发、保留防御校验并标 `not_run`；测试计划 `:12,26,42` 同步标 `not_run`，未通过私有状态或 duck type 伪造。 |
| B-05 | 已关闭 | ADR-0049 §2.4 `:48-59` 冻结四态矩阵、`run_id`、`pages_observed` 定义、`to_dict()` 键集合与 `repr/str` 脱敏；§2.5 `:84` 冻结 `start_page` 原生类型/1..100 及错误码；§3.8 `:99-101` 校验 `waiting_human` 的 `passed is False`、探针字段类型/一致性（`true_zero` 当且仅当空行/`is_true_zero=True`/`end_of_pages=True`，`rows` 非空且 `is_true_zero=False`）。C03/C05/C06/C09 预期与定义一致。 |

### 需修订项 N-01–N-07

| 编号 | 状态 | 核对结果 |
| --- | --- | --- |
| N-01 | 已关闭 | ADR-0049 `:116` 与测试计划 `:9` 明确 `iframe_rows`/`delayed_load` 仅 1 页：从 baseline 派生源行把三行 `page` 调整为 1，预期沿用金额/时间/归属字段，但 `provenance.case_id` 为对应 case、`provenance.page=1`；与 fixture `page_count=1`、`expected_external_ids` 一致。C04 预期已修正。 |
| N-02 | 部分关闭 | 跨页重复已在 C08 `:25` 明确构造且由 §3.10.b 在行对应前判 `DUPLICATE_EXTERNAL_ID`；错页码构造明确为“page 1 行 `page=2`”触发 `SOURCE_PAGE_MISMATCH`；`UNEXPECTED_EMPTY_PAGE` 已从固定码移除，§3.8 `:101` 说明其他空页由边界拒绝或等待人工，不可能成功零条。但 ADR §5 `:124` 仍把“异常空页拒绝”列为通过项，测试计划未给出 v1 可观察用例或 `not_run` 说明（见新 N-03）。 |
| N-03 | 部分关闭 | 检查点/优先级（§3 `:89-97,112`）、字段问题跨行聚合与不去重（`:108`）、`page_url` 返回 `None`（`:95`）、已关闭/边界预算映射（`:64`）、探针一致性与 `waiting_human` 的 `passed is False`（`:99-101`）已冻结；但 §3.5 括号产生新的映射冲突（新 B-01），且 `waiting_human` 的“精确形状”未校验 `run_id`/`page_index`（及 `shop_matches`/`load_complete`/`structure_valid`），属轻微缺口。 |
| N-04 | 已关闭 | ADR-0049 §2.3 `:35-42` 完整冻结 `SourceRows.from_pages` 的精确原生容器/标量类型、`TypeError`/`ValueError` 区分、深快照冻结、`rows_for_page` 对非原生/负数/缺失页返回 `()`、`repr` 仅页码元组，以及源行不可信字段不覆盖 `RecordScope`/`request` 来源；§2.1/§2.2 `:23,27` 冻结预算/请求构造的精确类型与异常。 |
| N-05 | 部分关闭 | C11 `:28` 已补 `CollectionBudget`/`CollectionRequest`/`start_page` 校验、`SourceRows` 深快照与 `repr`、`CollectionResult` 形状/四态矩阵；C12 `:29` 已补 `BoundaryRun` 未关闭与随后 `close()` 断言；时序设计在 `:11` 说明。但 50ms 定时器只对 `delayed_load` 的 250ms 加载等待留出余量，未覆盖探针前的浏览器导航耗时，且 C10 合并两个场景的断言不成立（见新 N-01/N-02）。 |
| N-06 | 已关闭 | 只读检索确认恰有 7 个含受保护输入/精确 `src` 集合断言的规格测试，名称与测试计划 §3.4 `:36` 完全一致：前 6 个在新增 `src/shadow_rpa/collection/` 文件后会触发精确 `src` 集合断言（`test_attempt_receipt_budget_spec.py`、`test_durable_rejection_handoff_spec.py` 经 successor 清单 `exact_src_files`；`test_rejected_batch_stop_spec.py` 检查全部 `src` 文件；`test_safety_incident_spec.py`、`test_step_service_linkage_spec.py`、`test_terminal_attempt_cleanup_spec.py` 检查 `src/**/*.py`）；第 7 个 `test_terminal_attempt_confirmation_spec.py` 仅哈希 17 个既有路径且无精确 `src` 集合断言，计划对其“不无谓扩表”的说明准确。 |
| N-07 | 已关闭 | ADR-0049 §1 `:14-15` 明确规范订单按定义包含合法 `external_id`/`tenant_id`/`account_id` 及 `provenance` 归属字段，脱敏仅针对未进入规范订单的原始源值/浏览器行标识/URL/路径/异常文本；明确不可 `copy`/`deepcopy`/pickle，`to_dict()` 为唯一显式导出，`repr`/`str` 字段与脱敏规则见 §2.4 `:59`。 |

## 3. 新发现问题

### 阻断（冻结前必须修订）

| 编号 | 问题 | 证据与影响 |
| --- | --- | --- |
| B-01（新） | **§3.5 `open_page` 未通过的映射括号与 §2.4/§2.5 固定映射冲突** | ADR-0049 §3.5 `:95` 写“调用 `run.open_page(page_index=N)` 并按第 3 步复核；未通过则映射 `opened.error_code`（`opened.page` 为 `None` 时归一 `BOUNDARY_OPERATION_FAILED`）”。`boundary.py:413-415,1125-1176` 中 `open_page` 任何失败结果均为 `passed=False, page=None`，按括号字面会将 `BOUNDARY_PAGE_BUDGET_EXCEEDED`、`BOUNDARY_CANCELLED`、`BOUNDARY_TIME_BUDGET_EXCEEDED`、`BOUNDARY_CLOCK_INVALID`、`BROWSER_CONTEXT_FAILED` 等全部归一为 `BOUNDARY_OPERATION_FAILED`，直接违反 §2.4 `:64` 映射表及 §2.5 `:84`“边界绝对页上限更紧时 `BOUNDARY_PAGE_BUDGET_EXCEEDED` → `PAGE_LIMIT_EXCEEDED`”。必须改写为明确条件（例如仅当 `passed is True` 但 `opened.page` 非 `PageHandle` 时归一时，或删除该括号），并与 §2.4/§2.5 保持一致。 |

### 需修订（冻结前应修订）

| 编号 | 问题 | 证据与影响 |
| --- | --- | --- |
| N-01（新） | **C10 合并两个场景且预期 `pages_observed=(1,)` 不自洽；“越界时钟起点”按合同不可构造** | 测试计划 C10 `:27` 同时列“`delayed_load` 期间定时器推进时钟超预算并置取消”和“调用前同时存在取消与越界时钟起点”，却只给单一预期“探针已返回故 `pages_observed=(1,)`”。对调用前置取消场景，ADR §3.1 `:91` 在采样时钟前即返回 `canceled/COLLECTION_CANCELLED`，`pages_observed` 必为 `()`（与 C09 一致）；且 §3.2 `:92` 以调用时 `t0` 为起点，`now - t0` 恒为 0，`ManualBoundaryClock` 又拒绝负初值（`boundary.py:174-180`），不存在“调用前越界时钟起点”可触发采集层预算超限。应拆分场景并分别给出 `pages_observed` 与构造方式。 |
| N-02（新） | **C09/C10 的 50ms 定时器未覆盖探针前导航耗时，存在未说明的时序竞争** | 测试计划 `:11,26,27` 依赖 `delayed_load`（`rows_visible_after_ms=250`）与 `threading.Timer(0.05, ...)` 推进时钟/置取消，并称“保留 200ms 余量”。该余量只覆盖探针开始后的 250ms 加载等待；`open_page`/`navigate` 在真实容器中的耗时无上界。若定时器在导航完成前触发，采集层按 ADR §3 `:93` 在 `navigate` 返回后复核即命中取消/预算并返回，`pages_observed=()`，与 C09 期望 `(1,)`、C10 期望 `(1,)` 矛盾。需给出不依赖导航耗时的同步设计，或明确重试/允许的观察结果并记录原因。 |
| N-03（新） | **“异常空页拒绝”仍列为通过项但 v1 下无直接可观察用例/未标 `not_run`** | ADR §5 `:124` 将通过定义包含“异常空页拒绝”；但 v1 接受 case 中只有 `empty_page` 的 `true_zero`（C03）与 `session_invalid` 等待人工、`selector_drift` 结构漂移（C06），不存在空行且结束标志为假的 v1 case；采集层一致性校验在密封 `BoundaryRun` 正常返回下不可触发。应将该子项明确为“由边界拒绝/探针一致性校验保证，公开 v1 下 `not_run`”，或调整 §5 措辞，避免把未测分支列入通过标准。 |

### 非阻断建议

1. **`waiting_human` 形状校验**：ADR §3.8 `:99` 称“仅接受精确形状”，但未要求 `run_id == run.run_id`、`page_index == N`（以及 `shop_matches`/`load_complete`/`structure_valid`）；建议补全或在文中说明其余字段由边界密封类型保证。
2. **边界码归一确认**：`SHOP_IDENTITY_MISMATCH`、`BOUNDARY_RESOURCE_BUDGET_EXCEEDED` 目前落入“其余归一 `BOUNDARY_OPERATION_FAILED`”；如属有意隐藏/统一化，建议在 §2.4 明示，避免后续实现误判为遗漏白名单。
3. **C11 措辞**：“`CollectionResult` 不可构造/复制/序列化/子类化”中的“序列化”建议明确为不可 `copy`/`deepcopy`/pickle/JSON 序列化，`to_dict()` 为唯一显式导出，与 ADR §1 `:15` 对齐。
4. **已验证一致项**：`baseline` 三单 `source`→`expected` 与 `normalize_order`/`CanonicalOrder.to_dict()` 字段形状、四位小数金额、UTC/原始时间/时区、`provenance` 归属与 `fixture_id/case_id/page` 一致；`missing_required_field`/`invalid_money_precision`/`duplicate_external_id` 的领域码与 fixture 一致；`CollectionBudget` 范围与 `workflow.schema.json`/ADR-0045 对齐；两份文档仍限定本地合成子集，未宣称完整 AC/M1/生产验收；未发现任意回调/任意 Python、DSL/DB/CLI 越界、未授权基础设施或敏感值回显设计。

## 4. 实际执行的只读命令

- `shasum -a 256` 核对两份审查对象、上一轮审查报告、`controlled-browser-v1.json`、ADR-0043/0045/0048、`domain/orders.py`、`domain/common.py`、`browser/boundary.py`、`browser/_fixture.py`。
- 使用 `Read` 读取 AGENTS/CONTRIBUTING、ADR-0043/0045/0048/0049、测试计划、上一轮审查报告、fixture JSON、`domain/orders.py`、`domain/common.py`、`browser/boundary.py` 关键段、`browser/_fixture.py`。
- 使用只读 `grep`/`sed` 核对边界错误码、探针/导航/时钟实现、`workflow.schema.json` 预算上限、7 个规格守卫测试断言与文件清单。
- 使用只读 `python3` 脚本解析两份文档的相对 Markdown 链接存在性。
- `git status --short` 核对工作区状态；未运行测试套件、未安装依赖、未创建基础设施、未读取 `.legacy/pre-rebuild/`、未修改除本报告外的任何文件。

## 5. 结论

- **上一轮 5 项阻断（B-01–B-05）与 7 项需修订（N-01–N-07）总体已大幅关闭**：B-01–B-05 全部关闭，N-01/N-04/N-06/N-07 关闭，N-02/N-03/N-05 部分关闭。
- **新发现：阻断 1（新 B-01，§3.5 `open_page` 映射括号与 §2.4/§2.5 冲突）；需修订 3（新 N-01 C10 场景/预期不自洽、新 N-02 定时器与导航耗时竞争、新 N-03 异常空页通过项未标 `not_run`）；非阻断建议 3。**
- **是否 0 阻断：否。**
- **是否同意冻结 ADR-0049 r2 并允许按计划先编写行为测试观察 Red 后进入有限实现：当前不同意。** 需先修正新 B-01 及新 N-01–N-03，再次由独立审查角色只读复核达到 0 阻断后，方可冻结 ADR-0049 r2 并按计划进入行为测试 Red 与有限实现。本结论不表示环境 Ready、行为 Red/Green、完整 AC-ADP-001-01/AC-DATA-001-01/AC-CLI-001-01 通过或生产放行。
