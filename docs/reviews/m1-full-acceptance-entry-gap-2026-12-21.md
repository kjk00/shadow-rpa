# 独立核验报告：M1 完整验收准入缺口报告（2026-12-21）

日期：2026-12-21。角色：独立核验（review），不参与主报告撰写与状态同步。
性质：只读核验。本报告是本次核验唯一新建文件；未修改任何其他文件，未创建 commit，未发布，未触碰 `.legacy/pre-rebuild/`。

被核验对象：`docs/test-reports/m1-full-acceptance-entry-gap-2026-12-21.md`（主报告，下称"主报告"）。

## 1. 核验范围与方法

- Git 根确认：`/Users/jj/ai-project/lunwenxiugai/shadow-rpa`（父目录 `lunwenxiugai` 非 Git 根）。
- 逐一读回并重算哈希：AGENTS.md、主报告、章程、01 需求、07 验收、traceability.csv、ADR-0043、ADR-0004。
- 只读命令：Python 标准库（`hashlib`/`csv`/`os`/`re`）读取与统计、`shasum` 等价重算、`git rev-parse`/`git status`。未运行任何改写工作树的命令（未重建镜像、未重写证据、未修改文件）。
- 核验维度：哈希一致性、M1 范围与路径存在性、缺口真实性、不越界、表述边界、断链。

## 2. 必读输入哈希表

重算值均由 `hashlib.sha256(文件字节)` 得出。

| 文件 | 本次重算 SHA-256 | 主报告 §1 记录 | 用户给定 | 结论 |
| --- | --- | --- | --- | --- |
| `docs/test-reports/m1-full-acceptance-entry-gap-2026-12-21.md` | `e5f6fb78a89e8c2a9341c0eecf628f1be1b8b60fa3846f63526a620106756e20` | 未自列（用户给定） | `e5f6fb78…` | 一致 |
| `docs/00-project-charter.md` | `8e8ea309ab00a9c307fe85e96a7561b7538e5c7c91f4ff40089e955ae9d47a0e` | `8e8ea309…` | `8e8ea309…` | 一致 |
| `docs/01-requirements.md` | `fa7bc500e453c7bf1699be797673ccd7f862f12da6ce3bdae02e66aad9230645` | `fa7bc500…` | `fa7bc500…` | 一致 |
| `docs/07-test-and-acceptance.md` | `1fdfa6ca017ab57f1de89127d7c913393b2d24a501f76d0a30189c5d62955af2` | `1fdfa6ca…` | `1fdfa6ca…` | 一致 |
| `docs/traceability.csv` | `b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629` | `b249df0c…` | `b249df0c…` | 一致 |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `33cfedc621b301ad42e63965a195ef38aa9c7f805551f4924f95d196c397cfe0` | `33cfedc6…` | `33cfedc6…` | 一致 |
| `docs/adr/0004-slice-readiness.md` | `c43e1ce1274b327da3f680733758407528a196150f2b455a1a5a77bfd11dad7d` | 未引用（核验必读） | 未给定 | 仅作核验输入 |
| `AGENTS.md` | 已读回（角色与边界约定） | 未引用（核验必读） | 未给定 | 仅作核验输入 |

**结论**：主报告 §1 表格的 5 项哈希全部与本次重算一致；主报告自述哈希 `e5f6fb78…` 亦一致。表格如实记录，无错配、无遗漏关键依据。

## 3. 逐项核验结论

### 3.1 traceability.csv 统计重算

| 项 | 期望 | 实测 | 结论 |
| --- | --- | --- | --- |
| 数据行 | 42 | 42（不含表头） | 一致 |
| status=passed | 3 | 3（AC-WF-001-00、AC-EXEC-001-00、AC-OPS-001-00，均为 M0） | 一致 |
| status=planned / evidence=not_run | 39 | 39 | 一致 |
| milestone=M1 行 | 14 | 14 | 一致 |

主报告 §1"42 行追踪：3 passed + 39 planned/not_run"与 §3/§7"仍 3 passed + 39 planned/not_run"均为真。

### 3.2 M1 范围核对（14 项 AC 与路径存在性）

以 `milestone=M1` 的 14 行逐一比对主报告 §3 表格；路径存在性由本次独立 `os.path.exists` 实测（EXISTS/MISSING）。

| # | AC | 计划测试路径 | 报告 §3 | 实测 | 一致 |
| --- | --- | --- | --- | --- | --- |
| 1 | AC-TEN-001-03 | tests/integration/test_tenant_shop_data_boundaries.py | 否 | MISSING | 是 |
| 2 | AC-ACC-001-01 | tests/browser/test_session_lifecycle.py | 否 | MISSING | 是 |
| 3 | AC-WF-001-01 | tests/unit/test_dsl_validation_and_semantics.py | 是 | EXISTS | 是 |
| 4 | AC-SEC-001-01 | tests/security/test_restricted_execution.py | 是 | EXISTS | 是 |
| 5 | AC-EXEC-001-01 | tests/unit/test_execution_state_machine.py | 是 | EXISTS | 是 |
| 6 | AC-EXEC-002-01 | tests/integration/test_mysql_business_idempotency.py | 是 | EXISTS | 是 |
| 7 | AC-EXEC-002-02 | tests/faults/test_commit_before_ack_crash.py | 否 | MISSING | 是 |
| 8 | AC-EXEC-004-01 | tests/faults/test_external_effect_before_crash.py | 否 | MISSING | 是 |
| 9 | AC-EXEC-004-02 | tests/integration/test_uncertain_result_reconciliation.py | 否 | MISSING | 是 |
| 10 | AC-HUM-001-01 | tests/browser/test_human_intervention.py | 否 | MISSING | 是 |
| 11 | AC-DATA-001-01 | tests/unit/test_canonical_data_contract.py | 是 | EXISTS | 是 |
| 12 | AC-CLI-001-01 | tests/e2e/test_headless_core_pipeline.py | 是 | EXISTS | 是 |
| 13 | AC-ADP-001-01 | tests/browser/test_controlled_store_adapter.py | 是 | EXISTS | 是 |
| 14 | AC-ADP-001-02 | tests/uat/test_authorized_merchant_adapter.py | 否 | MISSING | 是 |

**结论**：14 项 AC 编号、计划路径、文件存在性（7 EXISTS / 7 MISSING）与主报告 §3 逐项一致，无一处错报。报告 §3"7 项有文件的测试路径只覆盖本地合成子集"与 07 §1/§4.1、ADR-0043 §3 一致（"不能仅因新测试文件存在或静态测试通过就宣称完整 AC passed"）。

### 3.3 缺口真实性（§4 声称 vs 章程/07 原文）

| 报告声称 | 依据原文 | 结论 |
| --- | --- | --- |
| 业务负责人"尚未指定" | 章程 §4 角色表："业务负责人（尚未指定）"；DEC-001–008 责任列均"角色尚未指定" | 一致 |
| 部署运维责任人"尚未指定" | 章程 §4 角色表："部署运维责任人（尚未指定）" | 一致 |
| "代理审查不能替代业务授权、真实 UAT 或生产运维责任" | 章程 §4 原句 | 一致（逐字） |
| DEC-001 平台授权"尚未提供；不猜测选择器" | 章程 §5 DEC-001 原句 | 一致（逐字） |
| DEC-007a 数据驻留/地域"待定" | 章程 §5 DEC-007a："数据驻留/地理区域要求待定" | 一致 |
| DEC-007b 个人信息规则"待定"、"测试 fixture 不含个人信息" | 章程 §5 DEC-007b 原句；07 §4.1 "fixture 不包含真实平台页面、凭据、会话或个人信息" | 一致 |
| 容量/SLO/RPO/RTO"proposed，待业务规模冻结" | 07 §7 原句；ADR-0043 §2 "候选容量/长稳数值有 proposed 或明确候选/建议上下文" | 一致 |
| M4 生产门禁不在 M1 范围、不得表述为"生产可用/业务批准" | 章程 §5 DEC-002/003/007d 冻结门禁在 M2/M4；ADR-0043 §4 "M0 收口或单个切片 Ready 均不能表述为 M1 整体完成" | 一致 |

**结论**：四项核心缺口声称（角色未指定、DEC-001 未提供、DEC-007a/b 待定、容量/SLO proposed）均与章程/07 原文逐字或语义一致。未发现把已冻结/已任命的东西误报为缺失，也未发现把缺失的东西误报为已具备。方向总体偏保守（多报缺口而非少报），不构成越界。

### 3.4 不越界核验

| 检查项 | 证据 | 结论 |
| --- | --- | --- |
| 未改 AC/trace 状态 | 本次重算 trace 仍 3 passed + 39 planned/not_run；报告 §7 明示"不升级 traceability.csv 任何状态" | 通过 |
| 未伪造授权/责任人 | 报告 §4 明确"尚未指定/尚未提供"，并声明"不伪造授权" | 通过 |
| 未代签真实 UAT | 报告 §1/§3/§7 明示"不代签真实 UAT"、"本地合成 Green 不代签" | 通过 |
| 未把合成 Green 冒充完整 AC 通过/业务批准/生产放行 | 报告 §2 明确"均为本地合成子集局部 Green……不升级完整业务 AC、B11 完整注入、真实平台授权、商家 UAT 或生产门禁"；§5/§7 重申 | 通过 |
| 未声称 M1 整体 Ready | 报告 §7 "不表示 M1 整体 Ready、业务批准或生产放行" | 通过 |
| 边界声明齐全 | 报告 §1/§7 声明"不升级、不伪造、不代签、不创建 commit、不发布、不触碰 .legacy/pre-rebuild/" | 通过 |

### 3.5 表述边界核验

- "验收执行"仅 1 次出现，位于"性质：准入输入盘点，不是验收执行"（否定式），无误称。
- "整体 Ready"仅 1 次出现，位于"不表示 M1 整体 Ready"（否定式），无误称。
- "授权已满足"0 次出现。
- 与 ADR-0004/0043 无冲突：报告 §7 提出"按 ADR-0004 对每项 AC 单独走独立 Ready → Red → 限定实现/验收 → Green → 独立复核"，与 ADR-0043 §4"M1 每个切片仍按 ADR-0004 单独 Ready……不能表述为 M1 整体完成"一致。
- 报告 §2 引用的门禁数字（spec 774/774、unit 1124/1124、M0 `ok=424 warnings=1 failures=0`、27 项冻结基线）均可回溯到 07 §304–§306 记录，非本报告杜撰。

### 3.6 断链核验

- M0 链接检查为 `tests/spec/test_m0_static_checks.py::test_markdown_relative_links_exist`，扫描所有 `*.md` 的 markdown 相对链接 `](...)`（排除 `.legacy`/`.git`/`.venv`）。
- 主报告 markdown 链接 `](...)` 计数 = 0，全部以纯文本反引号路径引用。
- **结论**：主报告未引入任何需解析的相对链接，M0 链接检查不受影响。本核验报告亦采用 0 markdown 链接，不引入新断链。

## 4. 分级问题清单（B / R / N）

**B（阻断）= 0。**
**R（需修订）= 0。**

N（非阻断观察）：

- **N-1**：主报告 §4.2 标题"真实平台授权与业务样本（阻塞 AC-ADP-001-01/02、AC-ACC-001-01、AC-TEN-001-03、AC-HUM-001-01）"将 AC-ADP-001-01 与真实平台授权阻塞并列。按 07 §4.1/§6.4，AC-ADP-001-01 的对象是"真实 Chromium 与版本固定的**受控站点**"，其本地子集已有文件（见 §3 第 13 行，报告自身亦标"受控站点浏览器边界子集"）；真正需要真实授权商家的是 AC-ADP-001-02（及 -03/-04）。该标题分组略有扩大，但方向偏保守（多列阻塞项），报告 §3/§4.3/§5 整体结论不受影响，不影响可信性与状态同步放行。建议（非必须）：下次修订时把 §4.2 标题中的"AC-ADP-001-01"改为仅列真实平台相关项，或在标题注明"完整口径"含义。

- **N-2**：报告 §2 的门禁数字与 §3 的本地子集证据均引自 07 文档既有记录，本次只读核验未重跑测试套件（符合只读门禁约束）。这些数字为受核报告转述而非本次实测，已核对与 07 原文一致；如需"证据新鲜度"保证，应由负责角色在状态同步时另行实跑确认。

## 5. 最终结论

主报告《M1 完整验收准入缺口报告》**可信**：其一，§1 表格 5 项哈希与本次独立重算逐字一致；其二，14 项 M1 AC 编号、计划路径、文件存在性与 `traceability.csv` 逐项一致（7 EXISTS / 7 MISSING 无错报）；其三，§4 四项核心缺口声称与章程/07 原文一致，无把已冻结/已任命误报为缺失、亦无把缺失误报为已具备；其四，未升级任何 AC/trace 状态、未伪造授权或责任人、未以合成 Green 代签完整 AC/业务批准/生产放行、未声称 M1 整体 Ready；其五，边界声明齐全、无断链、与 ADR-0004/0043 无冲突。

分级：**B=0 / R=0 / N=2**。N-1、N-2 均为非阻断观察。

**可进入状态同步**——但状态同步须维持"准入缺口盘点、非验收执行"的性质，不得据此把任何 M1 AC 或 trace 升为 passed，不得表述为授权已满足、M1 整体 Ready、业务批准或生产放行；缺口须由责任角色按报告 §6 逐项提供后再按 ADR-0004 单独走 Ready 流程。
