# 独立规格复审：M1 有界订单采集与标准映射合同与测试计划（r3，2026-12-16）

审查角色：独立规格审查角色（与开发/主代理分离）。本轮只读复审，未编写或执行任何实现/测试代码，未读取 `.legacy/pre-rebuild/`，未安装依赖、创建基础设施、提交、发布或发送消息；仅写入本报告文件。

## 1. 审查对象与关键输入哈希

以下 SHA-256 于 2026-12-16 以只读 `shasum -a 256` 计算，与给定审查对象哈希一致：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0049-m1-bounded-order-collection-contract.md`（r3） | `833550292a8ad53c637a94a95b126064b803f23dcd8bb5ce94af613a7736f10b` |
| `docs/test-plans/m1-bounded-order-collection-v1.md`（r3） | `b2a9e2f5aadf59af45ab02c5c4f1ccab5a28ab7bf4b75243236d52b84c598980` |
| `docs/reviews/m1-bounded-order-collection-spec-2026-12-16.md`（首轮） | `fe0a1c0aea674af96f207a56321d7961e0c908b528b4e81363b85c3bd4dece51` |
| `docs/reviews/m1-bounded-order-collection-spec-2026-12-16-r2.md`（复审 r2） | `777695cc9711fa8c7b1d38daa0db5f5aac46687c685b255b189cf5c5e3999b75` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `33cfedc621b301ad42e63965a195ef38aa9c7f805551f4924f95d196c397cfe0` |
| `docs/adr/0045-m1-browser-boundary-contract.md`（r5） | `651072a4b2546ef1320f2a5baea5678dae4290643d87640a3c44381db51d048f` |
| `docs/adr/0047-m1-browser-isolated-environment.md` | `5ff75245f64f432993328687798e03b7c5838cf6e79ba773a1f9efb940bfb760` |
| `docs/adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md` | `2d841f930cad30f4c7a41283596888bac9a6f7ac56294ac5a0776f62d3323674` |
| `src/shadow_rpa/domain/orders.py` | `4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13` |
| `src/shadow_rpa/domain/common.py` | `5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de` |
| `src/shadow_rpa/browser/boundary.py` | `bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe` |
| `src/shadow_rpa/browser/_fixture.py` | `670444b306d767bc378a479d570beece2e211cbabda93e19d9e3df3aec4b51f1` |

两份审查对象的全部相对 Markdown 链接经只读解析均指向存在的文件；`src/shadow_rpa/collection` 尚不存在，符合 Red 前状态。

## 2. r2 问题关闭情况

### r2 新 B-01（§3.5 `open_page` 映射括号冲突）

| 编号 | 状态 | 核对结果 |
| --- | --- | --- |
| B-01 | 已关闭 | ADR-0049 §3.5 `:95` 已改为：`open_page` 按第 3 步复核后，若 `opened.passed is False`，按 §2.4 映射 `opened.error_code`（`BOUNDARY_CANCELLED`/`BOUNDARY_CLOCK_INVALID`/`BOUNDARY_TIME_BUDGET_EXCEEDED`/`BOUNDARY_PAGE_BUDGET_EXCEEDED` 按映射表转换，7 项白名单透传，其余归一 `BOUNDARY_OPERATION_FAILED`），当前页不计入 `pages_observed`；仅当 `passed is True` 但 `opened.page` 非精确 `PageHandle`（密封类型下不应出现）时返回 `BOUNDARY_OPERATION_FAILED`。与 §2.4 `:64` 映射表、§2.5 `:84`“边界绝对页上限更紧时 `BOUNDARY_PAGE_BUDGET_EXCEEDED` → `PAGE_LIMIT_EXCEEDED`”一致。 |

### r2 新 N-01–N-03

| 编号 | 状态 | 核对结果 |
| --- | --- | --- |
| N-01 | 已关闭 | 测试计划 C10 `:27` 已拆为单一优先级场景“`delayed_load` 期间同一 50ms 定时器同时推进时钟超预算并置取消”，预期 `canceled/COLLECTION_CANCELLED`、`pages_observed` 允许 `()` 或 `(1,)`；原“调用前同时取消+越界时钟起点”的不可构造场景已移除，调用前置取消移至 C09 `:26` 并预期 `canceled/COLLECTION_CANCELLED`、`pages_observed=()`、`error_code=COLLECTION_CANCELLED`，与 ADR §3.1 `:91` 一致。 |
| N-02 | 已关闭 | 测试计划 §1 `:11` 已说明导航耗时无合同上界、定时器可能在导航返回前触发；C09 `:26` 与 C10 `:27` 均改为允许 `pages_observed` 为 `()`（导航/开页后复核命中）或 `(1,)`（探针返回后复核命中），观察到 `(1,)` 时额外断言探针成功结果被取消/预算覆盖；明确每种场景独立重复 3 轮并记录观察结果、不通过重试掩盖失败。允许集合与 ADR §3.3/§3.4/§3.7/§3.12 的检查点顺序一致。 |
| N-03 | 已关闭 | ADR §5 `:124` 已改写为“异常空页在 v1 公开边界下由探针拒绝（`selector_drift`）或等待人工（`session_invalid`）体现，不可能被计为成功零条；探针字段一致性校验中公开密封边界不可触发的防御分支标为 `not_run`，不列入直接通过断言”；测试计划 §1 `:12` 同步说明异常空页由 `selector_drift`（结构拒绝）与 `session_invalid`（等待人工）覆盖、不由 `empty_page` 成功零条替代，并与 C03/C05/C06 及 C09 `not_run` 表述一致，未夸大覆盖。 |

### r2 3 项非阻断建议

| 建议 | 状态 | 核对结果 |
| --- | --- | --- |
| 1. `waiting_human` 形状校验 | 已关闭 | ADR §3.8 `:99` 现要求 `passed is False`、`status == "waiting_human"`、`error_code is None`、`reason_code == "login"`、`run_id == run.run_id`、`page_index == N`、`session_state == "expired"`、`shop_matches is None`、`load_complete is False`、`structure_valid is False`、`rows == ()`、`is_true_zero is False`、`end_of_pages is None`。与 `boundary.py:1769-1785` 的 `session == "expired"` 分支实际输出逐字段一致。 |
| 2. 边界码归一确认 | 已关闭 | ADR §2.4 `:64` 明确“其余（含 `None`，以及未列入白名单的 `SHOP_IDENTITY_MISMATCH`、`BOUNDARY_RESOURCE_BUDGET_EXCEEDED` 等）有意归一为 `failed/BOUNDARY_OPERATION_FAILED`”，归一说明清楚。 |
| 3. C11 措辞 | 已关闭 | 测试计划 C11 `:28` 已写明“不可 `copy`/`deepcopy`/pickle/JSON 序列化，`to_dict()` 为唯一显式导出且键集合精确”，与 ADR §1 `:15`、§2.4 `:59` 对齐。 |

## 3. 新发现问题

### 阻断（冻结前必须修订）

无。

### 需修订（冻结前应修订）

无。

### 非阻断建议（不影响 0 阻断结论）

1. **版本标记残留 r2**：ADR-0049 §5 `:123` 写“先由独立审查角色对本合同 r2 与配套测试计划给出 0 阻断结论”；测试计划标题 `:1` 写“（2026-12-16，r2）”，§3.1 `:33` 写“ADR-0049 r2 与本计划经独立复审 0 阻断”。正文状态均为 r3（ADR `:3`、测试计划 `:3`），建议在冻结修订时统一改为 r3，避免门禁文本指向旧版本；不影响合同语义。
2. **C09/C10 残留极窄时序竞争**：C10 使用“同一 50ms 定时器同时推进时钟超预算并置取消”，但未规定定时器回调内“置取消/推进时钟”的先后顺序；且 ADR §3.3 的取消检查与时钟检查是两个独立采样，存在定时器恰好插入两次检查之间的极窄交错窗口，理论上可能返回 `failed/COLLECTION_TIME_BUDGET_EXCEEDED` 而非 C10 要求的 `canceled/COLLECTION_CANCELLED`。C09 预算场景若定时器在 `t0` 采样前触发，则预算基准后移，可能不再超限。二者在 50ms 对微秒级前置步骤/250ms 加载等待下概率极低，且 C10 场景中定时器通常在探针等待期间完成；建议测试辅助函数显式先置取消再推进时钟、并在注释中记录“定时器须在探针返回前生效”的时序假设，或采用保证两者在复核前均已生效的写法。属测试时序细节，不改变合同要求。
3. **测试计划 §1 `:11` 终态表述为跨场景合写**：该段写“断言终态 `canceled/COLLECTION_CANCELLED` 或 `failed/COLLECTION_TIME_BUDGET_EXCEEDED`”，易被误读为单个场景允许两种终态；C09 `:26` 已明确预算场景仅 `failed/COLLECTION_TIME_BUDGET_EXCEEDED`、C10 `:27` 已明确优先级场景仅 `canceled/COLLECTION_CANCELLED`。建议按场景拆分该句，消除歧义。

## 4. 其余重点核对结果

- **§3.5/§2.4/§2.5 映射一致性**：已一致；`open_page` 失败不再无条件归一，`BOUNDARY_PAGE_BUDGET_EXCEEDED` 按表转 `PAGE_LIMIT_EXCEEDED`；白名单 7 码与其余归一范围与 `boundary.py` 实际错误码集合相符。
- **`waiting_human` 形状**：与 `boundary.py` 的 `_probe_result` 输出逐字段一致（含 `run_id`/`page_index`/`shop_matches`/`load_complete`/`structure_valid`/`end_of_pages`/`is_true_zero`/`rows`）。
- **边界码归一**：`SHOP_IDENTITY_MISMATCH`、`BOUNDARY_RESOURCE_BUDGET_EXCEEDED` 等已明示有意归一，非遗漏。
- **C09/C10 可执行性**：C09 的 `max_pages=1` 触发 `PAGE_LIMIT_EXCEEDED`、`pages_observed=(1,)`；`max_records=2` 在页 2 记录上限判定先于规范化，触发 `RECORD_LIMIT_EXCEEDED`、`pages_observed=(1,2)`；前置取消在采样时钟前返回 `canceled/COLLECTION_CANCELLED`、`pages_observed=()`。C10 与 §1 的 `pages_observed` 允许集合、3 轮独立重复与不重试掩盖失败自洽。
- **§5 与测试计划覆盖口径**：异常空页、探针一致性防御分支、`COLLECTION_CLOCK_INVALID` 均明确 `not_run` 或由边界拒绝/等待人工体现，未列入直接通过断言，未夸大覆盖。
- **fixture 与领域层核对**：`baseline` 三单 `source`/`expected`、`provenance.fixture_id/case_id/page`、四位小数金额、UTC/原始时间/时区与 `normalize_order`/`_record_provenance`/`CanonicalOrder.to_dict()` 一致；C01–C08 预期与边界实际行为（`empty_page`→`true_zero`、`iframe_rows`/`delayed_load` 1 页 3 行、`session_invalid`→`waiting_human`、`selector_drift`→`ADAPTER_STRUCTURE_ERROR`、`blocked_external_egress`→导航阶段 `NETWORK_TARGET_BLOCKED`）相符。
- **受保护输入门禁**：测试计划 §3.4 所列 7 个规格测试均存在；前 6 个确含精确 `src` 集合断言，第 7 个 `test_terminal_attempt_confirmation_spec.py` 仅哈希既有 17 个路径，说明准确。
- **禁止内容与安全边界**：两份文档明确不读取配置/DSL/数据库/队列、不启动浏览器、不提供 CLI、不接受任意回调或任意 Python；未发现未授权基础设施、任意回调、敏感值回显设计；`allow_loopback` 仅作为“不覆盖/不得出现在新模块”的边界出现，未启用。

## 5. 实际执行的只读命令

- `shasum -a 256` 核对两份审查对象、首轮与 r2 报告、`controlled-browser-v1.json`、ADR-0043/0045/0047/0048、`domain/orders.py`、`domain/common.py`、`browser/boundary.py`、`browser/_fixture.py`。
- 使用 `Read` 读取 AGENTS/CONTRIBUTING、ADR-0049 r3、测试计划 r3、首轮与 r2 报告、fixture JSON、`domain/orders.py`、`domain/common.py`、`browser/boundary.py`、`browser/_fixture.py`。
- 使用只读 `python3` 脚本解析两份文档的相对 Markdown 链接存在性。
- 使用只读 `grep`/`sed`/`ls` 核对 `start_boundary_run` 参数、`workflow.schema.json` 预算上限、`src/shadow_rpa/collection` 不存在、文档内 r2/r3 版本引用、7 个受保护输入规格测试断言。
- `git status --short`、`git log --oneline -3` 核对工作区状态；未运行测试套件、未安装依赖、未创建基础设施、未读取 `.legacy/pre-rebuild/`、未修改除本报告外的任何文件。

## 6. 结论

- **r2 问题关闭情况**：新 B-01 已关闭；新 N-01、N-02、N-03 全部关闭；3 项非阻断建议全部落实。未发现新的阻断或需修订问题，仅 3 项非阻断编辑/时序说明建议。
- **是否 0 阻断：是（0 阻断、0 需修订）。**
- **是否同意冻结 ADR-0049 r3 并允许按计划先编写行为测试观察 Red 后进入有限实现：同意。** 建议在冻结编辑时顺手修正版本标记 r2→r3 及 C09/C10 时序注释；本结论仅针对该本地合成子集规格与测试计划，不表示环境 Ready、行为 Red/Green、完整 AC-ADP-001-01/AC-DATA-001-01/AC-CLI-001-01 通过或生产放行。
