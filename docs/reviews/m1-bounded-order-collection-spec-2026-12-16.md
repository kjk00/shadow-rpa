# 独立规格审查：M1 有界订单采集与标准映射合同与测试计划（2026-12-16）

审查角色：独立规格审查角色（与开发/主代理分离）。本报告只做只读规格审查，未编写或执行任何实现/测试代码，未读取 `.legacy/pre-rebuild/`，未安装依赖、创建基础设施、提交、发布或发送消息；仅写入本报告文件。

## 1. 审查对象与关键输入哈希

以下 SHA-256 于 2026-12-16 以只读 `shasum -a 256` 计算：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0049-m1-bounded-order-collection-contract.md`（审查对象） | `bddca74577bb4eae73ef7261edcf2427b3db13bf9a0d21d2759292b864967c04` |
| `docs/test-plans/m1-bounded-order-collection-v1.md`（审查对象） | `8e1cdc67b3b5d59055ceabca8caa6fa1f85f7e266814b291e7ff1d28484470fe` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `docs/adr/0045-m1-browser-boundary-contract.md`（r5 冻结） | `651072a4b2546ef1320f2a5baea5678dae4290643d87640a3c44381db51d048f` |
| `docs/adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md` | `2d841f930cad30f4c7a41283596888bac9a6f7ac56294ac5a0776f62d3323674` |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `33cfedc621b301ad42e63965a195ef38aa9c7f805551f4924f95d196c397cfe0` |
| `src/shadow_rpa/domain/orders.py` | `4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13` |
| `src/shadow_rpa/domain/common.py` | `5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de` |
| `src/shadow_rpa/browser/boundary.py` | `bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe` |

两份审查对象的相对链接经只读解析均指向存在的文件；`src/shadow_rpa/collection` 尚不存在，符合 Red 前状态。

## 2. 复核要点

1. **需求与范围口径**：ADR-0049 正确限定为本地合成子集，明确不覆盖真实平台 DOM 抽取、DSL/适配器/发行配置注入、MySQL 事务/receipt、CLI 退出码、后台对账、业务批准与生产验收；未把完整 AC-ADP-001-01/AC-DATA-001-01/AC-CLI-001-01 说成通过。fixture `acceptance_scope` 与 ADR-0043 §5 第 2 项的“复用已验证订单规范化、保持字符串 ID/Decimal/UTC 与原始时间/可信 scope/provenance、固定页数/总时限/错误优先级、异常空页不得成功零条”一致。未发现任意回调/任意 Python、DSL/DB/CLI 越界、未授权基础设施或过度承诺。
2. **冻结合同接口**：核对 `PageProbe` 字段 `passed/status/error_code/reason_code/run_id/page_index/session_state/shop_matches/load_complete/structure_valid/end_of_pages/is_true_zero/rows`、`BoundaryRun.open_page/navigate/probe/page_url/close/run_id` 及 `ManualBoundaryClock`/`CancelSignal` 精确类型，方法与字段名本身与 ADR-0045 一致；`CollectionBudget` 的 `max_pages 1..100`、`max_records 1..10000`、`max_total_ms 1..300000` 分别与 `workflow.schema.json` 的 `max_pages`/`max_records` 及 ADR-0045 的 `max_total_ms` 上限对齐。但错误码透传、时钟/取消优先级与部分结果字段存在冲突或缺口，见问题清单。
3. **fixture 与领域层**：`baseline` 三单的 `source`→`expected` 字段经核对可由 `normalize_order` 产生：`12.30→12.3000`、`0.00→0.0000`、`45.67→45.6700`，UTC 与 raw/时区并存，`provenance` 中 `fixture_id`/`case_id` 由采集层追加、`page` 来自源行、其余归属字段来自可信 `RecordScope`；`missing_required_field` 的 `REQUIRED_FIELD_MISSING`、`invalid_money_precision` 的 `MONEY_SCALE_EXCEEDED` 与 `normalize_order` 实际返回一致；`SourceRows` 将源行归属字段声明为不可信且映射只从 `request.scope` 取值，信任边界方向正确。但 `DUPLICATE_EXTERNAL_ID` 的承载字段与负例 `case_id` 可执行性有阻断问题。
4. **可执行性与可测性**：状态矩阵、`pages_observed` 语义、`start_page` 校验、空页负例、跨页重复、检查点优先级与时钟非法触发方式存在缺口；部分错误分支在冻结合同下无法通过真实边界观察。
5. **测试计划 C01–C12**：覆盖了主路径、作用域、空页、iframe/延迟加载、会话失效、结构漂移/外联、字段错误、源行不一致、预算/取消、优先级、API 形状与静态范围；未使用假浏览器或跳过失败，Red 设计以目标模块缺失为有效 Red 合理；但 C04 预期、C07 负例构造、C09 非单调时钟、C11 覆盖范围及 successor 守卫数量需修订。
6. **禁止内容**：未发现任意回调/任意 Python 开关、DSL 解释器、数据库/队列/CLI 访问、未授权基础设施、敏感值回显设计或生产验收过度承诺；结果脱敏约束总体方向正确，但“外部标识”表述与规范订单中的合法 provenance 字段需澄清。

## 3. 问题清单

### 阻断（冻结前必须修订）

| 编号 | 问题 | 证据与影响 |
| --- | --- | --- |
| B-01 | **`CollectionRequest.case_id` 允许集合与已冻结边界接受集合冲突，C07 负例无法按合同启动真实边界 run** | ADR-0049 §2.2 `:28` 允许 `missing_required_field`、`duplicate_external_id`、`invalid_money_precision`；但 ADR-0045 §5.3 `:209` 与 ADR-0048 §1 `:10` 明确规定这些 `case_id` 传入 `start_boundary_run` 返回 `FIXTURE_CASE_UNKNOWN`，`src/shadow_rpa/browser/_fixture.py:16-25` 的 `V1_CASES` 不含它们，`tests/browser/test_controlled_store_adapter.py:665-672` 已断言拒绝；fixture JSON 对这些 case 也未提供 `page_count`、页面事实或完整 `source`/`expected`。若用 `baseline` run 配负例 `request.case_id`，`provenance.case_id` 会写成非 `baseline`，与实际浏览器 run 不一致；若用负例 `case_id` 启动边界则必失败。测试计划 C07 `:22` 未说明如何取得合法 `BoundaryRun`。必须把允许集合限定为边界实际接受值，或显式定义负例由 `baseline` 源行变异构造且 `request.case_id` 的真实含义，并同步 fixture/测试预期。 |
| B-02 | **`DUPLICATE_EXTERNAL_ID` 的承载字段自相矛盾** | ADR-0049 §2.4 `:40` 的“固定 `error_code`”列表不含 `DUPLICATE_EXTERNAL_ID`，且明确“领域 `InvalidInput` 的 `FieldIssue.code` 原样进入 `field_issues`，不混入 `error_code`”；但 §3.6 `:67` 写“批内重复 ID 返回 `failed/DUPLICATE_EXTERNAL_ID`”。领域 `precheck_duplicate_order_ids` 实际返回 `InvalidInput(FieldIssue("external_id", "DUPLICATE_EXTERNAL_ID"))`（`orders.py:130-133`、`common.py:154-167`）。测试计划 C07 `:22` 把 `DUPLICATE_EXTERNAL_ID` 放在 `field_issues`，C08 `:23` 又将其与 `error_code` 类代码并列。必须冻结它是 `error_code` 还是 `field_issues`、由何处检测（匹配前/后）、与 `SOURCE_ROW_MISMATCH` 的优先级，以及是否加入固定错误码列表。另：若先做源行/浏览器行精确匹配，真实 `baseline` 探针行 `("SYN-O-001","SYN-O-002")` 无法产生“匹配且重复”的输入，C07/C08 的触发构造也需说明。 |
| B-03 | **边界错误码透传与采集层错误优先级/固定码集合冲突** | ADR-0049 §2.4 `:40` 一方面称固定 `error_code` 仅为 10 个采集码，另一方面允许任何符合 ASCII 大写/下划线/数字且 ≤64 的边界码原样透传，并举例 `BOUNDARY_CANCELLED`；§3.2 `:63` 又规定“取消 > 时钟非法 > 总预算”且取消返回 `canceled/COLLECTION_CANCELLED`。若同一 `CancelSignal` 在调用期间置位，按优先级应返回 `COLLECTION_CANCELLED`，而不是透传 `BOUNDARY_CANCELLED`；若边界 run 使用另一 `CancelSignal` 或边界自身策略更紧而返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`/`BOUNDARY_PAGE_BUDGET_EXCEEDED`/`BOUNDARY_CLOCK_INVALID`，透传会产生与采集层同名语义不同的码，且未定义与 `COLLECTION_TIME_BUDGET_EXCEEDED`/`PAGE_LIMIT_EXCEEDED`/`COLLECTION_CLOCK_INVALID` 的映射关系。必须冻结两层错误码集合、允许透传的精确白名单及采集层检查先于边界结果解释的规则。 |
| B-04 | **时钟非法与取消的初始优先级冲突；`COLLECTION_CLOCK_INVALID` 无法通过公开精确类型触发** | ADR-0049 §3.1 `:62` 先“采样 `clock.monotonic_ms()` 得 `t0`”，§3.2 `:63` 才声明“取消 > 时钟非法”。若调用前已置取消且时钟非法，按步骤会先返回 `COLLECTION_CLOCK_INVALID`，与声明的优先级相反。更关键的是，§2.5 `:58` 只接受精确 `SystemBoundaryClock`/`ManualBoundaryClock`；`SystemBoundaryClock` 为真实单调时钟，`ManualBoundaryClock.advance_ms` 只接受非负增量且拒绝子类（`boundary.py:159-192`），公开 API 无法让时钟回退、抛异常或返回非 `int`。测试计划 C09 `:24` 却要求测试“非单调时钟”得到 `failed/COLLECTION_CLOCK_INVALID`；不修改私有状态就无法构造该输入，违反黑盒与“不接受 duck type”约束。必须调整初始检查顺序，并定义可测接缝或如实将该分支标为不可观察/not_run。 |
| B-05 | **`CollectionResult` 状态矩阵、`pages_observed` 语义与 `start_page` 校验未冻结** | ADR-0049 §2.4 `:38` 只列字段名，未给字段类型/默认值/各状态取值：`run_id` 是否总等于 `run.run_id`；`succeeded/failed/canceled/waiting_human` 下 `reason_code`、`orders`、`accepted_count`、`field_issues`、`pages_observed` 的精确值；`to_dict()` 的精确键集合；`repr`/`str` 的脱敏规则（C07 却要求断言 `repr`）。§3.5/§3.8 `:66,69` 只说“记入/保留已观察页序号”，未定义页何时算“已观察”（`open_page` 后、导航后、探针成功后还是行处理后）；C05/C06/C09 对失败/等待/取消路径的 `pages_observed` 断言因此不确定。`start_page` `:54` 无原生类型、范围、是否受 `max_pages` 约束及越界错误码定义。§3.4 `:65` 未要求 `is_true_zero` 为原生 `bool`、`rows` 为 `tuple[str, ...]`，也未要求 `status="true_zero"` 与空行/`is_true_zero=True`/`end_of_pages=True` 一致；`status="rows"` 配空行或 `status="true_zero"` 配非空行可能被接受。`waiting_human` 分支 `:64` 未要求 `passed=False`。这些均影响公开 API 可实现性与测试唯一性，必须在冻结前补齐。 |

### 需修订（冻结前应修订）

| 编号 | 问题 | 证据与建议 |
| --- | --- | --- |
| N-01 | **C04 的 iframe/delayed_load 预期与 fixture 不一致** | fixture `baseline` 中 `SYN-O-003` 的 `source.page=2`、`expected.provenance.page=2`、`case_id=baseline`；而 `iframe_rows`/`delayed_load` 的 `page_count=1`，三行都在第 1 页，且 provenance 的 `case_id` 应为对应 case。测试计划 `:19` 写“与 C01 同样的三单逐字段对账”不成立。应明确：从 baseline 派生的源行需把三行 `page` 调整为 1，预期订单字段沿用 baseline 的金额/时间/归属字段，但 `provenance.case_id` 改为对应 case、`provenance.page` 全为 1，或由 fixture 补充独立预期。 |
| N-02 | **`UNEXPECTED_EMPTY_PAGE` 与跨页重复缺少可执行覆盖；C08 触发构造不明确** | 冻结合同下，真实 `probe` 对空行仅在 `end_of_pages=True` 时返回 `true_zero`，否则返回 `rejected/ADAPTER_STRUCTURE_ERROR`（`boundary.py:1949-1995`）；因此 §3.5 的“空行但 `is_true_zero` 或 `end_of_pages` 不成立 → `UNEXPECTED_EMPTY_PAGE`”在真实边界下不可观察，C03 只测 `empty_page` 成功真零，测试计划无该负例。§1 `:13` 提及“重复或跨页”，但 §3.6 `:67` 只规定批内重复，未规定跨页重复的错误码/检测时机，C08 也未覆盖跨页重复。另 C08 的“错页码”需明确构造方式：若按源行 `page` 分组，`rows_for_page(N)` 会直接缺行而得到 `SOURCE_ROW_MISMATCH`；只有把 `page!=N` 的行放入键 `N` 才触发 `SOURCE_PAGE_MISMATCH`。建议补充固定 seam/测试或如实列为 not_run，并明确跨页与错页码构造。 |
| N-03 | **检查点、优先级与探针/边界前置条件仍有歧义** | §3.2 `:63` “每次外部调用（开页、导航、探针）、每个等待循环轮次及结果冻结前依次检查”未明确检查是在调用前、调用后还是两者；C10 要求“探针期间推进总时限”覆盖探针结果，需明确“每次外部调用返回后、解释其结果前”必须重采样并按取消 > 时钟 > 预算判定，且冻结前再次判定。§3.6/§3.7/§3.8 未规定 `SOURCE_ROW_MISMATCH`/`SOURCE_PAGE_MISMATCH`/`DUPLICATE_EXTERNAL_ID`、`normalize_order` 字段问题、`RECORD_LIMIT_EXCEEDED`、`PAGE_LIMIT_EXCEEDED` 同时成立时的优先级；未说明字段问题是否跨行聚合、是否去重及失败时 `field_issues` 是否保留。`run.page_url()` 返回 `None`（越界/已关闭）时如何处理、`BoundaryRun` 已关闭或边界自身预算/时钟错误如何映射、`waiting_human` 是否必须 `passed=False`、探针 `status`/`rows`/`is_true_zero`/`end_of_pages` 一致性校验均需冻结。 |
| N-04 | **`SourceRows`/输入构造的校验细节与异常契约不完整** | §2.3 `:32` 同时写“映射值必须可迭代”和“不接受生成器”，两者需统一为精确允许的容器类型（如原生 `dict`/`list`/`tuple` 等）；“原生 Mapping”与 `MappingProxyType`、自定义 `Mapping` 是否接受需明确；原生标量集合（`str/int/float/bool/None`？是否允许 `bytes`/`Decimal`）、`from_pages` 对非法 `pages`/页码/键/值的异常类型、`rows_for_page` 对非原生 `int`/负数/不存在页的行为、深冻结是否复制输入快照（防止构造后外部修改）均未冻结。§2.1 `:22` 仅称 `TypeError/ValueError`，未区分非原生 `int` 与越界；§2.2 `:26` “只做原生类型检查”未说明 `scope`/`budget` 精确类型及异常。建议补齐类型/异常/快照语义。 |
| N-05 | **测试计划 C09/C10 的可确定性、C11 覆盖与 C12 断言不足** | C09 `:24` 除非单调时钟不可触发外，“推进时钟/设置取消”在真实边界阻塞调用期间如何确定性地在指定检查点生效未说明；C10 `:25` “探针期间推进总时限”“结果冻结前复核不被绕过”依赖辅助线程与 `delayed_load` 的时序竞争，缺少可重复接缝或明确的最小等待/同步设计。C11 `:26` 未覆盖 `CollectionBudget`/`CollectionRequest`/`start_page` 校验与异常、`CollectionResult` 状态矩阵/`to_dict` 键、`SourceRows` 不存在页与非原生页码/深冻结快照；C12 `:27` 建议增加“调用后 `BoundaryRun` 仍可 `close()` 且 `blocked_attempts`/`run_id` 未被关闭”的可观察断言。 |
| N-06 | **历史规格守卫数量写错** | 测试计划 §3.4 `:34` 称“6 个历史规格守卫”的精确 `src` 文件集合/哈希断言会失败；实际只读检索到 7 个规格测试文件包含精确 `src` 集合或受保护哈希断言：`test_attempt_receipt_budget_spec.py`、`test_durable_rejection_handoff_spec.py`、`test_rejected_batch_stop_spec.py`、`test_terminal_attempt_cleanup_spec.py`、`test_safety_incident_spec.py`、`test_terminal_attempt_confirmation_spec.py`、`test_step_service_linkage_spec.py`（其中部分检查 `*.py`，部分检查全部 `src` 文件）。应按实际 7 个守卫逐一列明 successor 清单，避免漏改；同时保持“不删除断言、不跳过失败、不改写历史清单/证据”的约束。 |
| N-07 | **脱敏措辞与“不可序列化”表述需澄清** | ADR-0049 §1 `:14` 称结果不回显“外部标识（规范订单中的合法 `external_id` 除外）”，但规范订单本身必然包含 `tenant_id`/`account_id` 及 `provenance` 中 `shop_external_id`/`job_id`/`attempt_id`/`batch_id` 等标识，且 C01 要求逐字段对账；应明确“外部标识”指原始源值/浏览器行标识及未进入规范订单的标识，避免与 C01 预期冲突。§2.4 `:38` 称 `CollectionResult` “不可复制/序列化”又提供 `to_dict()`，建议明确为不可 `copy`/`pickle`/JSON 序列化，`to_dict()` 是唯一显式脱敏导出；并明确结果 `repr`/`str` 不含原始源值、URL、路径、异常文本。 |

### 非阻断建议

1. **已验证一致项**：`baseline` 三单金额四位小数、UTC/raw 时间、来源时区、字符串 ID 与 `normalize_order`/`CanonicalOrder.to_dict()` 字段形状一致；`missing_required_field` 与 `invalid_money_precision` 的领域码与 fixture 一致；`SourceRows` 的不可信源字段与 `RecordScope` 信任边界方向正确；`CollectionBudget` 上限与 `workflow.schema.json`/ADR-0045 对齐；两份文档的本地合成子集限定、not_run/planned 状态和禁止内容约束符合 AGENTS/CONTRIBUTING 与 ADR-0043 §5。测试计划未使用假浏览器或跳过失败，缺失目标模块 Red 设计方向正确，证据与独立复核门禁合理（除 N-06 计数与上述不可观察分支）。
2. **C01 断言措辞**：`orders` 与 fixture `expected` “逐字段相等”建议明确通过 `CanonicalOrder.to_dict()` 比较，并单独断言 `total_amount` 为 `Decimal` 类型，避免 dataclass 对象与 JSON dict 直接比较的歧义。
3. **链接与命令**：ADR-0049/测试计划相对链接均有效；测试计划中的宿主回归命令（`tests/unit`、`tests/spec`、`tools/check_m0.py`、`poetry check --lock`、`git diff --check`）与仓库既有检查方向一致；隔离容器双入口运行 `tests/collection` 的要求合理，但需在 Red/Green 证据中保留输入哈希、时间窗与失败原因，符合计划 §3.2。

## 4. 实际执行的只读命令

本轮仅执行只读检查（未运行测试套件、未安装依赖、未修改任何既有文件）：

- `shasum -a 256 docs/adr/0049-m1-bounded-order-collection-contract.md docs/test-plans/m1-bounded-order-collection-v1.md` 及对 fixture、ADR-0043/0045/0048、`domain/orders.py`、`domain/common.py`、`browser/boundary.py` 的同命令哈希核对。
- 使用 `Read` 读取 `AGENTS.md`、`CONTRIBUTING.md`、ADR-0043/0045/0047/0048/0049、测试计划、`controlled-browser-v1.json`、`domain/orders.py`、`domain/common.py`、`browser/boundary.py`、`browser/_fixture.py`、`tests/unit/test_s1_order_boundaries.py`、`tests/browser/test_controlled_store_adapter.py` 及既有审查报告。
- 使用 `ls`/`find`/`grep`/`sed` 只读核对 `docs/reviews`、`tests/spec`、`src/shadow_rpa`、`workflow.schema.json`、fixture 接受集合与受保护输入断言。
- 使用只读 `python3` 脚本解析 ADR-0049 与测试计划的相对 Markdown 链接存在性。
- 未读取 `.legacy/pre-rebuild/` 下任何内容；未创建/修改除本报告外的任何文件；未创建 commit、未发布、未发送消息。

## 5. 结论

- **阻断项：5（B-01–B-05）；需修订项：7（N-01–N-07）；非阻断建议：3。**
- **是否 0 阻断：否。**
- **是否同意冻结 ADR-0049 并允许进入 TDD：当前不同意。** 当前合同存在负例 `case_id` 与冻结边界接受集合冲突、`DUPLICATE_EXTERNAL_ID` 承载字段矛盾、边界错误码透传与优先级冲突、时钟非法不可观察/初始优先级冲突、结果状态矩阵与 `pages_observed`/`start_page` 未冻结等阻断；测试计划也存在 C04 预期、C07/C08 负例构造、C09/C10 可确定性、C11 覆盖和 successor 守卫数量问题。
- **重新审查条件**：修订 ADR-0049 关闭 B-01–B-05，并同步修订测试计划关闭 N-01–N-07 后，由独立审查角色再次只读复核；达到 0 阻断后方可冻结 ADR-0049、按计划先编写行为测试并观察目标缺失导致的 Red，再授权有限实现。本结论不表示环境 Ready、行为 Red/Green、完整 AC-ADP-001-01/AC-DATA-001-01/AC-CLI-001-01 通过或生产放行。
