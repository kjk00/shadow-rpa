# M1 完整验收准入缺口报告

日期：2026-12-21（UTC 02:30:02Z）。性质：**准入输入盘点**，不是验收执行，不是授权请求被满足的记录。本文只把"启动 M1 完整验收所需、当前仓库尚不具备的输入"逐项固化，供责任角色逐项提供；不升级任何 AC/trace 状态、不伪造授权、不代签真实 UAT、不创建 commit、不发布、不触碰 `.legacy/pre-rebuild/`。

## 1. 触发与边界

用户在 2026-12-21 选择"开启 M1 完整验收"方向。该方向的前提（见选择项本身）是"真实平台授权、完整 AC 验收口径与生产门禁"。本报告核查这些前提在仓库中的实际状态，结论是：**均不存在，且章程明确标注为"尚未指定/尚未提供"**。因此 M1 完整验收当前不具备启动条件；本报告不越过该门禁。

核查依据（本次重算 SHA-256）：

| 文件 | SHA-256 | 用途 |
| --- | --- | --- |
| `docs/00-project-charter.md` | `8e8ea309ab00a9c307fe85e96a7561b7538e5c7c91f4ff40089e955ae9d47a0e` | 角色任命、DEC-001–008 决策门禁 |
| `docs/01-requirements.md` | `fa7bc500e453c7bf1699be797673ccd7f862f12da6ce3bdae02e66aad9230645` | 完整需求仍为拟定草案 |
| `docs/07-test-and-acceptance.md` | `1fdfa6ca017ab57f1de89127d7c913393b2d24a501f76d0a30189c5d62955af2` | M1 各 AC 的 Given/When/Then 验收定义 |
| `docs/traceability.csv` | `b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629` | 42 行追踪：3 passed + 39 planned/not_run |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `33cfedc621b301ad42e63965a195ef38aa9c7f805551f4924f95d196c397cfe0` | M1 准入与切片顺序 |

## 2. 已具备的能力与证据（不构成完整 M1）

- M0 三项静态 AC 已 passed；本地合成技术链 ADR-0054–0058 全链收口，最终整合复核 B=0/R=0/N=5；ADR-0059 输入身份三向守卫实现复核 B=0/R=0/N=3。
- M1 四个本地依赖子切片已完成 Red→Green 与独立复核：浏览器边界 v1+v2、有界采集与标准映射、控制面 MySQL 摄取、无界面 CLI 组合根。
- 当前门禁：spec 774/774、unit 1124/1124、M0 `ok=424 warnings=1 failures=0`、`git diff --check` exit 0；最终整合 27 项冻结基线零漂移。
- 上述均为**本地合成子集局部 Green**。按 ADR-0043 §4、章程 §4 与项目状态文档，它们不升级完整业务 AC、B11 完整注入、真实平台授权、商家 UAT 或生产门禁。

## 3. M1 范围（14 项业务 AC，全部 planned/not_run）

来源 `docs/traceability.csv` 中 `milestone=M1` 的 14 行。测试路径存在性为本次实测：

| # | AC | 计划测试路径 | 文件存在 | 本地子集证据 |
| --- | --- | --- | --- | --- |
| 1 | AC-TEN-001-03 | `tests/integration/test_tenant_shop_data_boundaries.py` | 否 | 无完整路径 |
| 2 | AC-ACC-001-01 | `tests/browser/test_session_lifecycle.py` | 否 | 浏览器边界仅覆盖受控会话子集 |
| 3 | AC-WF-001-01 | `tests/unit/test_dsl_validation_and_semantics.py` | 是 | S2.1 本地 DSL 校验子集 |
| 4 | AC-SEC-001-01 | `tests/security/test_restricted_execution.py` | 是 | 受限执行静态子集 |
| 5 | AC-EXEC-001-01 | `tests/unit/test_execution_state_machine.py` | 是 | S3.1 纯状态转换子集 |
| 6 | AC-EXEC-002-01 | `tests/integration/test_mysql_business_idempotency.py` | 是 | 本地 MySQL 8.4 幂等子集 |
| 7 | AC-EXEC-002-02 | `tests/faults/test_commit_before_ack_crash.py` | 否 | 无（故障注入路径） |
| 8 | AC-EXEC-004-01 | `tests/faults/test_external_effect_before_crash.py` | 否 | 无（故障注入路径） |
| 9 | AC-EXEC-004-02 | `tests/integration/test_uncertain_result_reconciliation.py` | 否 | 无（结果调和路径） |
| 10 | AC-HUM-001-01 | `tests/browser/test_human_intervention.py` | 否 | 无（人工接管路径） |
| 11 | AC-DATA-001-01 | `tests/unit/test_canonical_data_contract.py` | 是 | S1.1/S1.2 纯规范化子集 |
| 12 | AC-CLI-001-01 | `tests/e2e/test_headless_core_pipeline.py` | 是 | 无界面 CLI 合成闭环子集 |
| 13 | AC-ADP-001-01 | `tests/browser/test_controlled_store_adapter.py` | 是 | 受控站点浏览器边界子集 |
| 14 | AC-ADP-001-02 | `tests/uat/test_authorized_merchant_adapter.py` | 否 | 无（真实商家 UAT） |

7 项有文件的测试路径只覆盖本地合成子集，不能据此把对应 AC 标为 passed（章程与 ADR-0043 明确禁止）。7 项无文件的路径集中在真实平台、故障注入与 UAT，正是外部输入门禁所在。

## 4. 准入缺口（按责任角色）

### 4.1 角色任命（阻塞全部 M1 完整验收）

章程 §3 角色表当前状态：

- 业务负责人：**尚未指定**——负责业务范围、授权店铺、数据样本、容量和 UAT 签收。
- 部署运维责任人：**尚未指定**——负责基础设施、密钥、监控、备份及演练。

章程 §4 明确："代理审查不能替代业务授权、真实 UAT 或生产运维责任。" 在角色任命前，任何真实平台授权、UAT 签收或生产门禁冻结均无合法签署主体。

### 4.2 真实商家授权与业务样本（阻塞 AC-ADP-001-02/03、AC-ACC-001-01、AC-TEN-001-03、AC-HUM-001-01；AC-ADP-001-01 的完整受控站点口径另需确认）

- DEC-001：第一真实平台及授权商家店铺**尚未提供**；不猜测选择器。需业务负责人提供平台/店铺授权与业务样本。
- 需冻结：平台名称与版本、授权商家测试账号及权限范围、冻结采集样本（入口 URL、商品/订单固定集、人工对账基准）、登录与人工验证流程边界。
- AC-ADP-001-01 针对真实 Chromium 与版本固定的受控站点，现有文件只提供本地合成子集证据，不代表该 AC 完整通过；其受控站点版本、数据集及完整逐字段对账口径仍须确认。AC-ADP-001-02（`tests/uat/test_authorized_merchant_adapter.py`）及真实商家会话、租户边界和人工接管路径需要授权平台与业务样本后才能执行。

### 4.3 完整 AC 验收口径冻结（阻塞 14 项 M1 AC 的"完整"判定）

07 验收文档已定义各 AC 的 Given/When/Then，但下列口径仍需责任人冻结方可执行完整验收：

- 每个 AC 的通过判据与样本固定方式（避免"本地合成通过"冒充"完整 AC 通过"）。
- 故障注入类（AC-EXEC-002-02、AC-EXEC-004-01）的崩溃点、恢复判据与可观测证据。
- AC-EXEC-004-02 不确定结果调和的权威数据源与人工核对规则。
- B11 DSL/适配器/发行配置完整注入范围——当前只覆盖本地合成子集，完整注入口径未冻结。

### 4.4 数据地域与个人信息约束（阻塞任何真实数据 UAT）

- DEC-007a：数据驻留/地理区域要求**待定**；真实商家数据 UAT 在首次存入/传出/跨区处理前需确定。
- DEC-007b：个人信息保留、删除及备份到期规则**待定**；涉及真实个人信息的 M1 UAT 前需确定允许字段与临时处理/清理条件。
- fixture 当前不含个人信息；这些约束未冻结前，不得引入真实商家数据。

### 4.5 生产门禁（M1 不直接需要，但关联后续阶段）

- 容量、SLO、RPO、RTO 当前均为 proposed，待业务规模冻结（07 §7、ADR-0043 §2）。
- M4 生产发布门禁（DEC-002/003/007d 等）不在 M1 范围，但 M1 完整验收不得被表述为"生产可用"或"业务批准"。

## 5. 可自主推进 vs 必须外部输入

| 类别 | 当前可否自主推进 | 说明 |
| --- | --- | --- |
| 本地合成子切片加固、验证、证据固化 | 可 | 已完成并收口（ADR-0054–0059） |
| 准入缺口盘点、口径草案准备、测试脚手架（不含真实数据） | 可 | 本报告即属此类 |
| 14 项 M1 AC 的完整验收判定 | 不可 | 需 §4.1–4.4 外部输入 |
| 真实平台授权、商家 UAT 签收、生产门禁冻结 | 不可 | 需责任角色签署，代理审查不能替代 |

## 6. 责任人最小提供清单（解锁 M1 完整验收）

按顺序提供，每提供一项即可解锁对应范围，不必一次性齐备：

1. 任命业务负责人与部署运维责任人（解锁 §4.1，是其余项的前提）。
2. 第一真实平台名称/版本 + 授权商家测试账号与权限范围 + 冻结业务样本（解锁 §4.2）。
3. 14 项 M1 AC 的完整验收口径与通过判据 + B11 完整注入范围（解锁 §4.3）。
4. 数据地域约束与个人信息处理/清理规则（解锁 §4.4，真实数据 UAT 前必须）。
5. 故障注入与结果调和的权威数据源、崩溃点、观察证据（解锁 AC-EXEC-002-02/004-01/004-02）。

上述任一未提供时，对应 AC 保持 planned/not_run；本地合成 Green 不代签。

## 7. 边界声明

本报告不升级 traceability.csv 任何状态（仍 3 passed + 39 planned/not_run）、不修改任何 ADR/契约/需求/源码/测试、不创建 commit、不发布、不触碰 `.legacy/pre-rebuild/`。结论仅限"M1 完整验收准入输入盘点"，不表示 M1 整体 Ready、业务批准或生产放行。待责任角色按 §6 提供输入后，再按 ADR-0004 对每项 AC 单独走独立 Ready → Red → 限定实现/验收 → Green → 独立复核流程。
