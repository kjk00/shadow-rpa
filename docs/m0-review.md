# M0 一致性审查记录

版本：v0.1<br>
初审日期：2026-12-01；最新补记日期：2026-12-21<br>
审查阶段：M0 规范基线
审查结论：**2026-12-02 静态规格一致性复核通过；规范仍为草案基线，不构成业务批准、M1 Ready 或生产放行**。

2026-12-21 当前口径：仓库活动里程碑仍为 M0，三项 M0 静态 AC 已完成限定范围工程技术签核。M1 本地合成依赖子切片与 synthetic source 技术链已有局部实现和独立复核证据；M1 的14项完整业务 AC 仍全部为 `planned/not_run`，完整 M1 验收准入条件尚未满足。缺口盘点见[准入报告](test-reports/m1-full-acceptance-entry-gap-2026-12-21.md)，独立核验见[复核报告](reviews/m1-full-acceptance-entry-gap-2026-12-21.md)。下文早期状态保留各自时点，不代表当前完整 M1 验收状态。

2026-12-15 历史口径：主代理已于 2026-12-15 在[退出整合报告](test-reports/m0-technical-exit-2026-12-13.md)末节完成本轮限定范围的 M0 工程技术签核，M0 技术收口完成并进入 M1 首个切片准备；仓库当前阶段配置仍为 M0，下一候选仅做切片准备且仍未 Ready。M1 首切片环境探测见[报告](test-reports/m1-browser-environment-readiness-2026-12-15.md)，结论 blocked/not Ready。下文各节保留各自日期快照，2026-12-14 的迁移后口径与三行迁移说明保留为时点记录。

时间口径：各节保留各自日期的历史检查；当时“未实现/工具不可用/测试路径不存在”不代表后续状态。当前 S1.1/S1.2、S2.1、S3.2、S3.3a–d 的局部独立证据见对应章节；S3.1 历史 Red 未核验。2026-12-05 S3.3e 的尾换行合同修复、日期 checker 覆盖与旧保留检查兼容维护见 §7.15，该次单元744/744、规格351/351；2026-12-07 的 S3.4a 合同执行与门禁维护见 §7.16，该轮单元744/744、规格525/525；S3.4b 共享 token 格式修复见 §7.17，该轮单元744/744、规格554/554。2026-12-08 S3.5a attempt事件/安全重试矩阵及静态核对见 §7.18，单元744/744、规格559/559。局部执行记录不把草案标为业务批准。

## 1. 审查范围

本次审查针对新系统的准备文件和规范基线，不包含业务代码实现、依赖安装、真实浏览器执行、真实商家平台验收或生产部署。检查目标是确认需求、验收、架构、领域数据、工作流、Agent 协议、安全、运维、路线、ADR 和追踪矩阵之间是否形成可实施的闭环。

已检查文件：

- README.md、AGENTS.md、CONTRIBUTING.md
- docs/00-project-charter.md 至 docs/09-operations.md
- docs/adr/0001-control-agent-boundaries.md
- docs/adr/0002-storage-and-delivery.md
- docs/adr/0003-python-and-dependencies.md
- docs/contracts/agent-protocol.md
- docs/traceability.csv

同时检查了文档相对链接、需求与追踪矩阵映射、验收场景与 CSV 映射、计划测试路径存在性、任务状态枚举和准备清单。

## 2. 历史检查通过项（2026-12-01/02）

以下项目在本次只读检查中通过，或已达到可继续细化的规范准备状态：

1. docs/01-requirements.md 中的 23 个需求 ID 均出现在 docs/traceability.csv，没有发现需求缺失或额外的追踪 ID。
2. 测试验收规范中的 42 个 AC 场景与追踪矩阵中的 42 个 acceptance_id 一一对应。
3. 追踪矩阵的所有记录均明确标记为 status=planned、evidence=not_run，没有把计划测试伪装成已执行证据。
4. 任务状态在架构、领域数据、验收和运维文件中基本统一为 queued、leased、running、waiting_human、cancel_requested、succeeded、failed、cancelled、uncertain；uncertain 的禁止盲目重排和授权调和语义已被多处明确。
5. 租户边界、Agent 与控制面的职责边界、租约和 fencing、幂等、outbox、敏感数据处理、人工验证和未知外部结果等安全原则已在规范中明确提出。
6. README、路线和验收规范均明确说明当前没有新系统业务实现、测试结果、真实平台验收或生产批准。

这些结果构成 M0 规范基线的静态一致性证据；它们不证明 API、Schema 验证器、DSL 解释器、租约、数据库、Agent、浏览器适配器或生产运维能力已经实现，也不代表业务方批准了草案。

## 3. 契约和引用问题记录

### 3.1 初稿发现（已在第 7 节补充复核关闭）

文档引用了以下当前不存在的文件，导致链接和契约校验无法完整执行：

- docs/contracts/openapi.json
- docs/contracts/workflow.schema.json
- docs/contracts/examples/collection.workflow.json

受影响引用包括 README、架构规范、工作流规范和测试验收规范，共发现 6 个缺失目标引用（同一示例在工作流规范中被引用多次）。M0 退出条件要求 Schema、示例和可校验契约，因此这些缺失项属于 M0 阻断问题。

### 3.2 初稿发现（已在第 7 节补充复核统一）

Agent 协议说明统一使用 /api/v1 前缀，但时序示例使用了相对路径 /agents/claim、/agent/attempts/{attempt_id}/events、/heartbeat、/records、/complete，并同时出现 agents 与 agent 两种命名。由于 OpenAPI 文件尚不存在，尚不能完成路径、字段和错误响应的交叉核对。后续应以一个正式 OpenAPI 契约为权威，统一完整路径、资源命名、鉴权上下文和错误码。

本节保留初稿发现；当前状态和实际修复证据以第 7 节补充复核为准。

## 4. 开放决策

以下决策仍保持章程中的开放状态，不能用默认值或开发环境事实替代。逐项责任角色、角色任命状态和冻结门禁以[章程待决事项表](00-project-charter.md#5-假设与待决事项)为准；业务负责人及部署运维责任人均尚未指定，不能将角色名称当作已任命个人：

| 决策 | 当前状态 | 责任角色（任命状态） | 冻结门禁与影响 |
|---|---|---|---|
| DEC-001 | 第一真实平台及授权商家店铺尚未提供；不猜测选择器。 | 业务负责人（角色尚未指定）提供平台/店铺授权和业务样本；开发与测试角色准备适配及核对方案。 | M1 真实平台 UAT 前冻结；缺失只阻断对应平台真实验收，不阻断本地核心模型与合成 fixture。 |
| DEC-002 | 租户、店铺、日任务量、并发、数据量及网络条件未知。 | 业务负责人（角色尚未指定）提供负载输入并批准生产承诺；开发、测试及部署运维角色共同设计和测量。 | M2 冻结首轮负载模型、参考环境和测量口径，形成实测容量基线及限制；M4 再按已确认规模/部署条件冻结生产容量与 SLO/RPO/RTO 承诺。M0 仅规定测量口径。 |
| DEC-003 | 服务端按 Linux 部署设计；开发环境为 macOS；生产云/主机和部署区域尚未确认。 | 部署运维责任人（角色尚未指定）负责部署位置/网络决策；开发角色提供兼容性输入。 | M4 生产部署方案冻结及投产前确认主机/云、实际运行区域和网络策略；不以 macOS 开发环境代替。 |
| DEC-004 | Agent 目标为 macOS/Windows/Linux；正式 OS/芯片支持范围待定。 | 业务负责人（角色尚未指定）确认目标范围；开发、测试和部署运维角色验证矩阵。 | M3 构建范围冻结前确定目标 OS/芯片；M4 按同一矩阵完成安装验收。 |
| DEC-005 | 多组织逻辑隔离为当前设计基线；是否要求强隔离/专有部署未确定，也未视为批准。 | 业务负责人（角色尚未指定）确认隔离需求；开发与部署运维角色提出并验证设计。 | M2 数据部署方案冻结前决定；未答复不得把共享逻辑隔离描述成用户批准的强隔离结论。 |
| DEC-006 | 本基线仅描述授权商家只读采集；没有授权任何业务写操作。 | 业务负责人（角色尚未指定）对范围扩展及外部副作用授权负责；开发/测试角色更新规范与验收。 | 任何新增外部写操作进入需求、DSL 或实现前，须有明确授权及对应需求、审批、幂等/未知结果和安全验收；未决定时保持只读边界。 |
| DEC-007a | 数据驻留/地理区域要求待定；属于业务数据规则，与 DEC-003 的部署选址区分。 | 业务负责人（角色尚未指定）决定数据地域约束；部署运维责任人（角色尚未指定）确认部署方案能满足。 | 任何使用真实商家数据的 M1 UAT，在数据首次存入、传出或跨区域处理前确定适用约束；M4 生产部署时再与 DEC-003 的主机/区域选择核对。 |
| DEC-007b | 个人信息保留、删除及备份到期规则待定；测试 fixture 不含个人信息。 | 业务负责人（角色尚未指定）确定目的/期限；部署运维责任人（角色尚未指定）落实删除与恢复保护，审查角色核验风险。 | 涉及真实个人信息的 M1 UAT 前确定允许字段与临时处理/清理条件；M2 冻结分类保留/删除政策；M4 以实际配置和删除演练验证。 |
| DEC-007c | 是否要求企业 SSO/外部身份提供商待定；不预设必须或不需要，也不声明已支持。 | 业务负责人（角色尚未指定）决定组织身份需求；开发与部署运维角色评估 M2 IAM/API 契约影响。 | 在 M2 IAM/API 身份契约和实现范围冻结前决定；未答复时保持 SSO 范围未决，不推断为已包含或已排除。 |
| DEC-007d | 生产 SLO、RPO、RTO 目标值待定。 | 业务负责人（角色尚未指定）确定业务目标；开发、测试和部署运维角色提供测量/恢复证据。 | M4 生产候选前，基于已批准负载、部署和备份条件冻结并验证；M2 容量基线不构成生产承诺。 |
| DEC-008 | 2026-12-04 业务决策人已选择 ADR-0012 D1a–D9 全部方案 A，并授权主代理决定其余技术细节；合同及实际验收待完成。 | 主代理细化技术合同，测试/审查独立复核，业务负责人签收真实 UAT。 | 先同步状态/事件、取消观察、重试及 incident 恢复合同，再 Ready/Red/Green；未完成合同不得实现服务联动 |

## 5. 未执行测试和证据边界

本次没有运行新系统业务测试、契约测试、数据库测试、浏览器测试、故障注入、性能测试、安装测试、真实平台 UAT 或恢复演练。追踪矩阵中的 42 个计划测试路径当前均不存在，全部保持 not_run。

可支持的结论仅限于本次文档静态检查：需求与追踪映射完整、部分状态语义和安全边界在文字层面一致；初稿发现的缺失引用已关闭，开放决策仍按章程跟踪。静态检查不能证明 API、Schema、DSL 解释器、租约、数据库、Agent、浏览器适配器或生产运维能力已经存在。

旧归档中的历史测试不属于新系统验收证据，也未被用于本审查结论。

## 6. M0 放行边界和后续动作

复核后按 `docs/07-test-and-acceptance.md`、`docs/08-delivery-roadmap.md` 和 ADR-0003 统一阶段边界：M0 完成规范与契约的一致性及静态检查，不要求创建测试站点、安装依赖、取得 Red 证据、生成锁文件或实现业务行为。M0 只做 JSON 解析、引用解析和文档列明的静态结构/边界检查，不声称完成 Draft 2020-12 完整验证。首个涉及 DSL 的 M1 切片须在 Red/实现前的 Ready 门禁中选定并固定 validator，验证 Schema 元模式及示例实例，记录工具、版本、命令和结果；此后再按 TDD 先观察由目标行为缺失导致的 Red，才开始实现。运行时/依赖兼容验证及锁文件也属于 M1 Ready。

2026-12-02 静态复核已完成并留存以下 M0 规范证据：

1. OpenAPI、工作流 JSON Schema、示例及 Agent 协议的路径、字段、错误与状态语义一致；外部平台引用和未验证内容明确标注。
2. 运行文档链接、JSON 解析与引用、契约基本结构/明确的静态边界、状态与需求/验收追踪检查，保存结果及未覆盖项；不把这些静态检查表述为完整 JSON Schema Draft 2020-12 元模式或实例验证，也不作为运行行为证明。
3. 定义首个本地受控 fixture、固定合成样本、预期结果和禁止外联边界；M0 只需规格，不创建站点或基础设施。真实商家平台、账号授权和后台 UAT 单独处理。
4. 按章程为 DEC-001..006 及 DEC-007a..d 记录责任角色、角色任命状态和冻结门禁；不得虚构个人或默认业务结论。DEC-001 阻断对应真实商家验收，但不阻断本地核心切片；DEC-002 明确 M2 容量基线与 M4 生产承诺的区别；数据驻留、PII 保留删除、SSO 和生产 SLO/RPO/RTO 按各自门禁处理。

因此，截至 2026-12-02，M0 静态规格一致性复核已完成；当时首个 DSL 切片的 M1 Ready 门禁尚未完成。2026-12-03 后续状态见 §7.5。本文不代表业务负责人批准需求、真实 UAT 签收或生产放行。

## 7. 补充复核

在本记录初稿后，已补齐并校验以下 M0 机器契约：

- `docs/contracts/openapi.json`：OpenAPI 3.1 JSON，服务基路径为 `/api/v1`，Agent 资源统一使用 `/agents/...`；已通过 JSON 解析和组件 `$ref` 完整性检查。
- `docs/contracts/workflow.schema.json`：JSON Schema Draft 2020-12，固定 DSL `1.0`、有界执行和只读白名单动作。
- `docs/contracts/examples/collection.workflow.json`：虚构 `demo-commerce` 订单采集示例；已通过 JSON 解析及自定义结构/边界/引用校验。
- 已将 Agent 协议中的示例路径统一为 `/api/v1/agents/...`，并消除 `agent`/`agents` 混用。
- 文档相对链接复核结果：未发现缺失目标。

上述补充复核关闭了契约文件和引用缺失问题；当时 42 个计划测试仍为 `planned/not_run`，且无业务实现、依赖锁、真实平台授权或运行证据。后续静态复核及当前证据边界见 §7.1。

### 7.1 2026-12-02 静态复核补记

静态断言也检查 workflow DSL 根、步骤和动作配置对象拒绝未声明字段，以约束 loopback 开关不能从 DSL 注入；这不是完整 JSON Schema 验证。

适配器与发行配置目前没有独立机器可读 schema/validator；其拒绝行为仍是 M1 的待实现、待运行负向验收项。

针对 loopback 安全边界复核项，fixture 现明确普通及生产策略须在 DNS/连接前拒绝 IPv4 127.0.0.1 和 IPv6 ::1，并规定 DSL、适配器配置、发行配置尝试启用例外时在执行前拒绝。静态测试绑定这两个负向用例及 DSL Schema 中不存在 allow_loopback 字段；这仅验证规格一致性，M1 仍须提供运行时网络隔离证据。

为闭合本记录提出的后续规范项，补充明确了 M0 与 M1 的阶段边界：M0 做规范、契约与静态检查；受控站点实现、行为测试 Red、运行时/依赖兼容验证、锁文件和业务实现均属于 M1。M1 本地受控浏览器场景现定义为仅测试 harness 可用的 loopback fixture，安全规范明确禁止将该测试例外带入 DSL、发行包和生产策略。固定订单、来源字段/UTC 规范值、两页分布、首次写入与新批次重复采集计数、错误案例、网络边界及覆盖范围保存在 `docs/test-fixtures/controlled-browser-v1.json`；该文件是测试规格，不是已实现站点或测试数据运行证据。Agent 协议中的制品授权与确认端点已与 OpenAPI 相对 `/api/v1` 的路径一致。

本次执行的静态检查：

- `python3 tools/check_m0.py`：11 项 OK、1 条预期警告、0 项失败。警告为 42 个未来业务测试路径尚不存在。
- `python3 -m unittest discover -s tests/spec -v`：11 项规格静态测试通过，覆盖 Markdown 相对链接、JSON 解析、OpenAPI 158 个本地/相对引用、Agent 路径交叉检查、示例边界、决策角色/门禁及跨文档一致性、M0 追踪状态守恒和受控 fixture 的固定值/字段/计数一致性。
- 使用 Python JSON 解析器检查 OpenAPI、工作流 Schema、工作流示例和本地 fixture：均可解析。

这些结果是文档和规格自检证据，不能证明 JSON Schema Draft 2020-12 元模式有效或示例已由完整 JSON Schema 验证。本次环境没有可用的 JSON Schema 验证器，未安装依赖；完整验证已明确列为首个 DSL 相关 M1 切片的 Ready 前置，执行后须记录实际工具与版本。M0 放行不据此声称完整验证已通过。也未运行任何业务、浏览器、数据库、网络隔离、故障、性能、安装或真实 UAT 测试。42 条业务验收追踪仍全部 `planned/not_run`。因此，本次复核记录不代表 M0 用户/业务批准、M1 就绪、行为验收或生产放行。

### 7.2 2026-12-02 切片门禁补记

复核发现 ADR-0003 原先把 Linux/MySQL/队列及多操作系统浏览器冒烟写成任何业务代码开始前的总门禁，与路线图按依赖拆分切片、验收规范按阶段验证实际依赖的边界冲突。现由拟议 ADR-0004 明确：Ready 与兼容冒烟按实际切片依赖执行；S1 限于固定合成样本上的纯领域数据值与规范化规则（含租户/平台/店铺归属值及复合键），不含数据库、队列或浏览器行为；关联 `AC-TEN-001-03` 的完整本地授权隔离/查询验收仍未执行，不能因纯数据子范围而标为通过。Draft 2020-12 Schema 元模式与示例验证属于独立 DSL Ready 门禁。该 ADR 仍是拟议规范，不代表业务批准。

2026-12-02 环境只读盘点记录：本机默认 `python3` 为 Python 3.15.0，当前 PATH 没有 Python 3.12 或 Poetry，故 ADR-0004 要求的 S1 可复现工具链与依赖锁尚未就绪，S1 业务实现没有开始；当前也没有可用的 Draft 2020-12 validator，DSL Ready 未满足。未安装依赖、未创建基础设施，没有观察 S1 行为测试 Red。新增 `tests/spec/test_s1_readiness_spec.py` 仅静态核对 ADR/追踪/既有合成 fixture 一致性，不是业务行为测试或 TDD Red。

本次完整规格检查为 `python3 -m unittest discover -s tests/spec -v`：16 项通过；`python3 tools/check_m0.py`：11 项 OK、1 条预期警告、0 项失败；追踪矩阵 42 条仍为 `planned/not_run`。这些结果只证明文档、规格与固定 fixture 的静态自洽，不证明 S1 Ready、运行时兼容、业务行为、MySQL/Redis/Chromium、真实平台或生产验收。

### 7.3 2026-12-03 当前状态与 S1.1 边界修订

只读核对确认仓库已有 src/shadow_rpa/domain/orders.py、tests/unit/test_canonical_data_contract.py、pyproject.toml 与 poetry.lock；本轮没有安装依赖或创建基础设施。测试角色独立复验 Poetry 2.5.1、仓库 Python 3.12.15、poetry check --lock 通过；原计划 9 项单元仍通过，但全部 14 项测试出现 6 处边界断言失败。tests/spec 为 17/17、tools/check_m0.py 为 13 项 OK、1 条预期 warning、0 失败。历史核心 Red 顺序仅见计划记载，本轮不补造该顺序。

本轮先补 [ADR-0005](adr/0005-s1-order-boundaries.md)、[订单边界向量](test-fixtures/s1-order-boundaries-v1.json)、领域合同与 S1 测试计划，再由审查角色独立检查一致性；通过后由测试角色补行为测试并观察修复 Red，开发角色仅写 src/，测试仅写 tests/，主代理整合 docs/，审查保持只读。修复结果另行记录，不改写历史检查。

当前独立复验最终结果为单元 64/64、规格 17/17、check_m0 14 OK/1 预期警告/0 失败、Poetry 锁与 diff 空白检查通过；包括首轮修复及独立审查发现的非法 offset 漏洞的第二轮 Red/Green。详细顺序、环境、命令与覆盖限制见 [执行记录](test-reports/s1-order-boundaries-2026-12-03.md)。该结果仅为 S1.1 子范围证据。

完整需求/AC 仍为 planned/not_run；商品向量、offset/IANA 矛盾处理、HTTP DTO 映射及来源更新时间必填性、DSL Ready、持久化/浏览器/运行时授权、真实平台 UAT 与生产验收仍未完成。待决项继续按各自门禁处理，不能用局部通过替代。

### 7.4 2026-12-03 S1.2 商品纯值切片

本轮接续 §7.3：主代理先补 [ADR-0006](adr/0006-product-normalization.md)、[商品计划](test-plans/s1-product-data-v1.md)、[独立商品向量](test-fixtures/s1-products-v1.json) 及领域/公共草案合同，独立规格审查通过后，测试角色新增 82 项商品测试并观察实际 Red（146 tests、84 failures、0 errors；全部失败为商品目标 API 缺失，原订单 64 项通过）。随后开发仅写 src/，新增商品模块与共享 helper，保持订单公开类型导入及原有预检行为。

公共未发布草案已将订单/商品对应源时间与 raw 字段设为必填，对齐 16+4 金额和六位 UTC 精度；HTTP DTO 映射与运行校验仍未实现。审查另发现 fullmatch 静态证据比 Schema 搜索语义严格，先用 search 观察三处末尾换行失败，再修模式绝对末尾并复验；不是完整 Draft 2020-12 或 HTTP 验收。

最终独立复验：单元 146/146（原订单 64 + 商品 82）、规格 23/23，无跳过；check_m0 15 OK/1 预期警告/0 失败，Poetry 锁与 diff 空白检查通过。独立代码/测试/合同审查无剩余阻断，含严格 Decimal context、深快照和原生 ECMAScript 模式探针。完整顺序、命令与证据见 [商品执行记录](test-reports/s1-products-2026-12-03.md)。

当前完成的是订单与商品纯值规范化及明示静态合同检查；§7.3 中“商品向量待评审/来源更新时间必填性待对齐”的状态已由本轮更新。采集/字段映射、HTTP 摄取、数据库版本更新、运行时授权及完整逐字段链路仍按后续切片推进，完整 AC/trace 保持 planned/not_run；offset/IANA 冲突规则继续未决。下一步为 DSL Ready：固定 Draft 2020-12 validator，验证元模式/实例/OpenAPI 关联，并修正 ADR-0006 登记的示例字段与计数语义差异。草案尚未获业务批准。

### 7.5 2026-12-03 S2.1 Ready、Red 与当前实现状态

本节更新 §6、§7.3、§7.4 中“DSL Ready 未完成/下一步为 DSL Ready”的状态；这些段落保留为当时的历史记录。当前工作继续按 M0 的规格先行要求，草案仍未获业务批准。S2.1 的相关需求链为 REQ-WF-001 → AC-WF-001-01 → T-WF-001-01；REQ-SEC-001 / AC-SEC-001-01 只覆盖禁止任意 DSL 代码和外部引用配置的本地静态子范围。完整 AC 与 `docs/traceability.csv` 继续 `planned/not_run`。

ADR-0007、测试计划、Schema、示例、fixture 与验收子范围已完成交叉对齐和独立规格审查。validator Ready 使用仓库 Poetry Python 3.12.15 环境，固定 jsonschema 4.26.0 / referencing 0.37.0。首次在实现前执行 `/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/spec -p test_dsl_schema_ready.py -v` 时，4 项 Ready 检查通过（Draft 2020-12 元模式、修正示例实例、OpenAPI 同源 Schema、真实结构向量/禁网络检查）；第 5 项包内资源检查因实现包尚未提供 Schema 资源而失败，按计划属于实现/打包门禁。实现补齐资源后，最终全量规格为 28/28，DSL Ready 文件 5/5；包资源另通过 wheel 安装后的仓库外导入检查。

测试角色在开发写入前实际运行 `/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit -p test_dsl_validation_and_semantics.py -v`，84 个测试、88 个断言失败，均因目标 `shadow_rpa.workflow.validation` API 缺失，构成预期 Red。开发随后新增 `src/shadow_rpa/workflow/` 校验 API 和 Schema 资源。测试角色独立 Green：局部单元 84/84、全量单元 230/230、全量规格 28/28；wheel 构建和资源检查通过。独立审查未发现阻断，范围及边界见 S2.1 执行记录。

本轮独立复验：全量单元 230/230、全量规格 28/28；`tools/check_m0.py` 为 25 项 OK、1 条计划测试路径 warning、0 失败，`poetry check --lock` 与 `git diff --check` 通过。Wheel 构建成功并包含 Schema。将 wheel 安装到临时目标 `/private/tmp/s2-wheel-check` 后，从仓库外导入，验证 `importlib.resources` 资源路径位于临时安装目录、内容与权威文档一致，且示例可通过校验。check_m0 的唯一 warning 为尚未实现的 40 个未来测试路径。所有这些局部证据均不构成完整 AC、真实浏览器/商家验收、M1 放行、业务批准或生产验收。

### 7.6 2026-12-04 S3.1 现有纯状态转换独立复验

本轮按开发、测试、审查三个角色推进：开发只核对 `src/shadow_rpa/execution/`，未发现须修复的源码缺口；测试只补强状态机测试并维护 [执行记录](test-reports/s3-state-machine-2026-12-04.md)；审查只读复核允许边、guard、OpenAPI 任务枚举和测试证据，主代理整合规范及状态记录。需求链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，纯层合同见 [ADR-0008](adr/0008-execution-state-transition-core.md)。

开始时源码及 16 项目标测试均已存在；基线为局部 16/16、全量单元 246/246、规格 28/28。现有测试中名为 rejected 的结果实际走接受路径，本轮改为真实 guard 拒绝对象，验证全部结果字段不可改写、输入不被修改及私有标记不回显。另新增非 Mapping guard 拒绝、零版本和原生整数子类边界测试，将 truthy 非布尔 guard 拒绝扩展到所有允许边。补强测试首次即 Green，无业务源码修改；没有可核验的历史 Red，不关闭该门禁，也不宣布 S3.1 完成 TDD 或 Done。

最终独立回归为 S3.1 19/19、全量单元 249/249、规格 28/28，无跳过；`tools/check_m0.py` 为 25 项 OK、1 条预期 warning、0 失败，`poetry check --lock` 与 `git diff --check` 通过。唯一 warning 为 39 个未来测试路径尚不存在。25 OK 包含静态工具扫描现有 `.venv` JSON 的结果，不是 25 项业务能力通过。审查独立复核 24 条任务边、11 条步骤边、9 个任务状态及最终测试，未发现代码/规格阻断；环境、命令、工作树基点和被测文件哈希见执行记录。

这些证据只证明传入事实下的无 I/O 状态/版本/guard 裁决。事件接收及幂等、并发原子更新、job/attempt/step 持久化联动、权威租约/fencing、检查点和恢复均未执行；真实浏览器、商家、业务 UAT 与生产验收同样未执行。42 条完整 AC 追踪继续 planned/not_run。下一步先细化执行事件、取消竞争、步骤 uncertain、receipt 空集及检查点契约，为后续切片建立 Ready 与新的实际 Red；没有用纯转换 Green 放行持久化或外部执行。

### 7.7 2026-12-04 S3.2 事件序号/重放纯计划

接续 §7.6，先选取不依赖服务的序号/重放裁决子范围，主代理写 [ADR-0009](adr/0009-event-sequence-planning.md)、[计划](test-plans/s3-event-sequence-v1.md) 与 [固定向量](test-fixtures/s3-event-sequence-v1.json)，同步 Agent 协议、OpenAPI 描述、领域、验收及切片门禁。明确只有 ID/sequence/摘要三者全同才重放，批内完全重复为冲突，错误完整阶段优先级为历史→批次形状→冲突→缺口；新请求中的事件重放与同 Idempotency-Key 返回原响应分别定义。上述是当前未发布草案的细化，不表示业务批准。需求链仍为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。

测试与审查分别核对 32 项向量及 14 项目录，审查独立复算 32/32 预期一致并确认 Ready。测试随后仅写两个新测试文件：5 项静态规格先通过；52 项行为（32 向量+20 边界）在目标模块不存在时实际失败 52 次，0 errors，均为目标 API 缺失断言。主代理及审查读回原始日志后才授权开发写 `event_sequence.py` 和 execution 包导出；原 249 项单元保持通过，未修改既有状态机。

开发实现后测试独立 Green：目标 52/52、全量单元 301/301、规格 33/33，无跳过，且两个新测试文件和向量未为实现改变预期。审查独立复跑目标/全量，并以独立 oracle 核对 18,720 项合成组合输入，与实现一致；代码/测试/合同无剩余阻断。其探针仅作为本地纯函数审查证据，不计入 unittest 方法数或生产验收。静态检查 26 OK、1 条预期 warning（39 个未来路径）、0 失败，锁文件和差异检查通过；26 OK 含已有 `.venv` JSON 解析项，不能解释为业务能力数量。

实际 Ready/Red/Green 时间、命令、Red 原始日志位置及哈希、dirty Git 基点、源码/测试/fixture 身份见 [执行记录](test-reports/s3-event-sequence-2026-12-04.md)。主代理已将原始 Red 输出逐字节归档为 [仓库证据](test-reports/evidence/s3-event-sequence-red-2026-12-04.txt)，55,034 字节，写后复读与原日志 SHA-256 一致；该文件仍未提交 Git。本轮没有安装依赖、创建服务、构建发布产物、提交或发布，没有触及恢复归档。S3.2 的实际 TDD 证据只属于新纯序号子范围，不补造或关闭 S3.1 的历史 Red。

仍未执行：原始事件摘要生成与真实性、HTTP 幂等响应持久化、租户/Agent/attempt 鉴权、权威租约/fencing、跨 attempt 全局 event_id 唯一、数据库并发事务、事件类型到状态的映射、检查点及恢复。真实浏览器/商家/业务 UAT 和生产验收也未执行。42 条完整 AC/trace 继续 planned/not_run；下一步先完成原始事件语义、取消竞争、步骤 uncertain、空 receipt 及检查点契约，再为相应切片准备真实依赖与先失败测试。

### 7.8 2026-12-04 S3.3a 事件信封与完成证据合同修复

接续 §7.7 的后续契约准备，三个角色独立发现无 persist 流程成功与 receipt minItems=1 的冲突、步骤 uncertain 缺事件类型，以及未知完成可仅交 artifact 不交原因的差异。主代理先写 [ADR-0010](adr/0010-execution-evidence-contract.md) 并同步需求、领域、DSL、Agent 协议、验收和切片路线；测试独占计划/fixture/tests/report，开发只改 OpenAPI，审查只读。所有变化限于当前未发布草案，没有把规范标为业务批准。主需求链仍为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。

独立 Ready 审查核对 74 个固定实例（27 合法、47 非法）、26 个明确空白码点和 9 项上下文计划；测试随后新增 91 个合同方法（74 实例 + 17 附加/环境/守恒方法），在旧 Schema 上实测 140 个目标误判断言失败、0 errors。主代理读回 [原始日志](test-reports/evidence/s3-execution-evidence-red-2026-12-04.txt)，核验全部 140 条目标断言与旧 Schema 身份后才授权开发。这是 Schema 合同 Red，不是事件服务、状态机或数据库的业务 TDD。

开发只修 ExecutionEvent/CompleteRequest 并新增 UncertainReason：step.* 必带 step_id、attempt.* 禁带，failed 必填 error，uncertain 必填非空白原因；receipt 全 outcome 必填且唯一，允许空集合，语义验证另行约束。其他开放 data、非 uncertain 完成原因的既有规则、FailureDetail 和 step_id 原有模式保持不变。src/ 下 11 个非缓存文件前后 SHA-256 相同；没有新增依赖、基础设施、UI、提交或发布，没有触及恢复归档。

测试独立 Green：目标 91/91、全量单元 301/301、规格 124/124，无跳过；静态 27 OK/1 预期 warning/0 失败，warning 为 39 个未来测试路径，锁文件和差异检查通过。27 OK 含 `.venv` JSON 解析等静态项，不能解释为业务能力数量。审查独立目标 91/91 通过，新增原因元模式与 59 个额外真实 Schema 探针通过；Python 和原生 ECMAScript 正则分别遍历 1,112,064 个 Unicode 标量值，符合固定 26 空白集合。正则探针不代表完整 JavaScript Schema 验证，额外探针不计为 unittest 方法。审查通过逆转三个相关对象精确恢复 Red 时旧 Schema 哈希，核验路径和其余组件守恒，无阻断。

完整时间、命令、Git dirty 基点、前后 Schema 身份、测试/向量身份及 Red/Green 原始日志见 [执行记录](test-reports/s3-execution-evidence-2026-12-04.md)。9 项上下文案例和 42 条完整 AC/trace 均继续 planned/not_run；S3.1 历史 Red 缺口不关闭。完整原始事件状态投影、取消可信观察、uncertain 传播与账号隔离、receipt 预算、step_id 末尾换行边界、检查点字段/事务组、HTTP/鉴权/租约、真实 MySQL 故障恢复、业务 UAT 和生产验收仍须独立 Ready/实测。

### 7.9 2026-12-04 S3.3b 单步骤事件纯裁决

接续 §7.8，选取已起草的 [ADR-0011](adr/0011-step-event-projection.md)、[计划](test-plans/s3-step-event-v1.md) 及 [149 个固定案例](test-fixtures/s3-step-event-v1.json)，继续按开发、测试、审查三个子代理推进。主代理维护 ADR/主规格和整合，开发只写新模块及 execution 包导出，测试独占新测试、计划、fixture、报告及证据，审查只读。主链仍为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，取消/未知只覆盖 REQ-EXEC-004/005 的本地计划子范围；所有完整 AC/trace 继续 planned/not_run。

测试与审查各自独立复算 149/149 预期一致（22 接受、127 拒绝），确认七事件乘七源态矩阵及绑定/版本/取消/安全输出规则后 Ready。测试先新增 168 个方法（149 固定案例、19 补充方法），在目标模块不存在时实际观察 168 个 API 缺失断言失败、0 errors；主代理及审查核验 [原始 Red](test-reports/evidence/s3-step-event-red-2026-12-04.txt) 与元数据后才授权开发。静态新增 4 项通过不充当行为 Red，缺失 API 后尚未执行的表驱动子用例不另计 Red 数量。

实现仅新增 `shadow_rpa.execution.step_event.project_step_event`、六字段不可变结果及包导出：七类步骤事件、可信 facts 与事件摘要绑定、版本/精确类型/分阶段拒绝、取消清扫和停止/隔离意图。它不计算摘要或验证事实来源；不修改 job/attempt/账号锁/历史，不接入事件 HTTP。安全净化不对动态键值执行回调，原始 data/occurred_at 不作为可信事实。

测试独立 Green：目标 168/168、全量单元 469/469、规格 128/128，无跳过；静态 28 OK/1 预期 warning/0 失败、锁和差异检查通过。warning 仍为 39 个未来测试路径，OK 含虚拟环境 JSON 解析等静态项。审查独立通过目标及新增静态规格，以独立 oracle 核对 802,816 个事实组合、149 固定案例、56 个动态输入探针，无剩余阻断；探针例数不计入 unittest 方法数。两份测试及 fixture 的 Red/Green 哈希一致，旧状态机和序号实现身份守恒。实际时间、命令、工作树基点和 [Green 原始证据](test-reports/evidence/s3-step-event-green-2026-12-04.txt) 见 [执行记录](test-reports/s3-step-event-2026-12-04.md)。

8 项外层上下文仍 planned/not_run：attempt 事件与 complete 终结权、job 取消粘滞、仅新增后缀/重放零变化、全批后项拒绝、隔离原子传播、可信证据鉴权、receipt/verify 与取消观察竞争、MySQL CAS/恢复。下一步先对齐这些外层契约和全批纯试算的输入/回滚边界，再独立确定后续切片 Ready；不得把单事件循环写库当成批次原子性。真实浏览器、商家 UAT、生产验收与 S3.1 历史 Red 缺口保持未完成；本轮未新增依赖、服务、UI、提交或发布，没有触及恢复归档。

### 7.10 2026-12-04 后续全批投影前置决策登记

依据上一节保留的外层门禁，以及开发、测试、审查角色对下一切片的独立只读评估，主代理新增 [ADR-0012](adr/0012-execution-lifecycle-decisions.md)。业务决策人于 2026-12-04 逐项选择 D1a–D6 的方案 A：attempt/job 权威收敛、未知立即隔离、可信取消观察下可接受成功、安全重试和 step-only planner。

本轮初始发现章程已新增 DEC-008，但本记录 §4 决策表未同步。测试角色先运行决策交叉检查，观察到因缺项而失败；开发角色随后仅在 §4 补入 DEC-008 行，审查确认其与当时仍未裁决的章程语义一致。其后，业务决策人于 2026-12-04 选择 ADR-0012 D1a–D6 的方案 A。文档更新后，测试角色复核全量规格 128/128、`tools/check_m0.py` 28 项 OK/0 失败/1 条预期 warning（39 个未来测试路径尚不存在）、`poetry check --lock` 与 `git diff --check` 通过。

选项 A 已完成政策方向裁决，但终结组合/Job 映射、步骤 uncertain 后 attempt 终态、可信凭证协议、安全重试预算、停止后事件矩阵及整批拒绝/响应丢失的持久 fail-closed 路径仍未形成确定 oracle。开发、测试、审查独立评估确认这些细节会影响纯 planner 或后续服务测试。相关状态矩阵与 Agent/OpenAPI 契约尚待同步，S3.3c 保持 not Ready；完整 AC/trace 42 条仍为 planned/not_run。在业务细节与技术接口规范冻结并经 Ready 审查前，不新增 aggregate 行为测试或实现。

## 7.11 2026-12-04 后续授权与 Docker 切片

业务决策人继续选择 ADR-0012 D7–D9 的 A，并授权主代理判断剩余技术选择；主代理已将该裁决补入 ADR-0012，明确 D3 同事务传播 uncertain、同结局 complete 确认、停止后唯一在途终态/按序清扫，以及拒绝批次独立持久 safety incident 的服务方向。上述是规格决策；精确 DTO、版本/锁序、取消确认接口、incident 查询与恢复合同尚未全冻结，S3.3c 仍非 Ready。本节更新 §7.10 当时的待决状态，不改写历史检查结果。

用户进一步要求采用 Docker。主代理先写 ADR-0013 并同步需求、架构、运维、验收和路线，开发独占 Dockerfile/.dockerignore/compose.yaml；测试独占配置合同测试、计划和报告；审查只读独立核验。只实现当前包 checks 镜像配置，不创建常驻控制面、数据库、队列或 UI。完整 42 条 AC/trace 仍 planned/not_run。

独立本机配置 12/12、单元 469/469、规格 140/140、M0、锁文件与差异检查通过，Compose config 解析通过。配置测试曾实际出现缺文件失败；后续发现并纠正测试过约束，最终测试与最初 Red 身份不同，不冒充业务 TDD。两次实际构建均在 Docker Hub 基础镜像认证阶段超时，未进入 COPY/依赖安装，未获得镜像 ID；容器检查、安装包导入与运行隔离探针均 not_run。配置合同、本机检查和未完成的容器/生产验收分开记录，完整时间/身份/失败信息见 [Docker 检查记录](test-reports/docker-checks-2026-12-04.md)。

### 7.12 2026-12-04 S3.3c 全批步骤纯计划器

本节补充§7.10/7.11当时尚未Ready的后续状态，不改写历史结果。主代理按ADR-0012已有授权将纯step-only范围独立冻结为[ADR-0014](adr/0014-step-batch-projection.md)，同步需求、领域、协议、验收和依赖门禁；主链为REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。开发仅写`step_batch.py`及execution包导出，测试独占新测试/fixture/计划/报告/证据，审查只读；完整服务生命周期继续非Ready。

测试和审查各自独立复算250个固定案例（38接受、212拒绝），49项七事件×七源态矩阵完整。Ready后新增275个行为方法（250固定、25补充），目标模块不存在时实际观察275项明确缺失API断言失败、0 errors。主代理本轮读回原始日志并重算哈希，核验冻结unit/spec/fixture三项与旧三个执行模块及15份旧测试共18项身份均守恒；独立复跑仍275项缺API失败后才授权开发。静态检查曾因ADR-0004缺少交叉链接失败，已由主代理修复，首次静态失败不作为业务Red。

实现新增`plan_step_event_batch`、`StepBatchDecision`和`StepChange`：先完成全阶段精确输入、摘要冲突/连续性及三路绑定校验，再用完整发布步骤快照逐项试算状态/版本。停止与隔离意图粘滞，停止后只允许独立授权的在途终态或按序pending清扫，后项拒绝返回空变更与原始有效水位/隔离。结果不可变，拒绝不回显事件/证据/动态异常；不新增HTTP、事实来源核验或持久化。

测试独立Green：目标275/275、全量单元744/744、规格144/144，无跳过；M0静态29 OK/1预期warning/0失败（39个未来计划测试路径）、锁与差异检查通过。另有156,856组长度1..5的快照布局/屏障/取消组合探针，650接受、156,206拒绝，0偏差。审查独立通过目标测试，以独立oracle核对370,440组三事件批次和3,072组facts，六字段结果全部一致；90项恶意元类/值级动态探针0回调、0 errors，无剩余阻断。探针数不计入unittest方法数。原始Red/Green、身份、时间及范围见[执行记录](test-reports/s3-step-batch-2026-12-04.md)；审查临时探针仅有本轮输出，未保存原始日志，不虚构证据文件。

7项外层上下文和42条完整AC/trace保持planned/not_run；纯计划器不证明tenant/attempt/fencing隔离、可信证据来源、MySQL CAS/原子提交、拒绝批unknown的独立incident、job/attempt/账号锁联动、取消/complete竞争或崩溃恢复。下一步先冻结attempt-only与step-only请求接缝的合同及独立oracle，再执行合同Red/Green；服务、真实浏览器/商家、业务UAT、生产验收仍未完成。Docker外部镜像源超时和S3.1历史Red缺口保留；本轮未新增依赖、基础设施、UI、提交或发布，未读取恢复归档。

### 7.13 2026-12-04 S3.3d 原始事件请求接缝合同

承接ADR-0012 §3.7，主代理新增[ADR-0015](adr/0015-event-batch-request-boundary.md)并同步需求、领域、协议、验收、切片依赖和路线。主链REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联REQ-AGT-001。仅修改完整原始请求的分支合同：单条attempt或1..100条step，混批/多attempt先结构拒绝，含历史重放前缀也不得过滤后放行；不新增HTTP错误码，不改既有错误结构，服务仍未Ready。开发写范围仅OpenAPI的EventBatchRequest及events操作description，测试独占新fixture/计划/spec/报告/证据，审查只读。

Ready期间独立审查发现原候选日期非法用例依赖缺失的date-time格式能力。主代理直接检查现有jsonschema 4.26.0的FormatChecker，实际注册date、email、idn-email、ipv4、ipv6、regex、time、uuid，未注册date-time。测试将本切片的occurred_at守恒用例改为非string以验证既有type，并明确不证明日期格式；这是Ready前纠正，不能算实际目标Red。DateTime/ExecutionEvent保持原对象，不新增依赖，完整原始事件校验Ready前必须另行修复格式能力和既有step_id绝对末尾缺口。历史使用FormatChecker或Schema实例通过的记录不能扩大解释为日期格式已验证。

测试/审查分别独立复核最终195项实例（73结构合法、122非法），包括全部100项类型对（49合法、51非法）；13项上下文保持planned/not_run。fixture Ready身份为733fe42e8f33ea81dde0f35ba965701126e20d1f491544a33c7631147c446134，计划当时为727855dcea04e068f23e20cc7b0611c1fd20375cc549f30bcdbb40cb8b335a7a。主代理重算身份并确认目标测试不存在、OpenAPI仍为4fc4c6fe3d230f93a36d62ac5d79bc878421bea1dbe84bcbf8991e4c824cc7aa后，确认结构子范围Ready，仅授权新增合同测试与实际Red。合同修订/Green和服务验收分别记录，不预先宣称通过。

独立 Green：开发仅修改获准的 `EventBatchRequest` 及 events 操作 description 后，测试独立复跑目标合同201/201、全量单元744/744、全量规格345/345，无失败、错误或跳过；M0静态30 OK/1预期warning/0失败，锁与差异检查通过。审查独立复核目标201/201、非目标 OpenAPI 规范化 hash 与固定文件身份，无剩余阻断。Green/Review 原始证据及 SHA-256 见 [执行记录](test-reports/s3-event-batch-contract-2026-12-04.md)。

本节仍不关闭完整 AC/trace 或服务门禁：共享账本、started 先确认、真实409冲突/缺口、同 key 响应缓存、新 key 租约、认证/归属/fencing、拒绝 unknown 的独立 incident、状态/锁/取消/complete 联动、日期格式能力、`step_id` 绝对末尾边界、MySQL 原子提交/崩溃恢复、Docker、浏览器、商家 UAT 和生产验收继续 planned/not_run。

### 7.14 2026-12-05 M0 静态扫描边界复核

按 AC-WF-001-00 / REQ-WF-001 复核 `tools/check_m0.py`：扫描器先前把 `.venv` 内 10 个 JSON 文件计入项目检查结果。新增独立规格先观察到1项失败、0 errors；原始 Red 输出未存档，不报告其哈希。实现改为 `os.walk(topdown=True)` 并在递归前剪枝 `.git`、`.legacy`、`.venv`。独立 Green 与复核为目标1/1、全量单元744/744、全量规格346/346、M0静态20 OK/1预期warning/0失败，锁与差异检查通过；JSON输出不含排除目录，SUMMARY与OK行数一致。执行身份和边界见[记录](test-reports/m0-json-scan-boundary-2026-12-05.md)。

这是对静态检查工具边界的局部修复，不改变完整42条AC/trace的planned/not_run，也不构成业务、Docker、UAT或生产验收。

### 7.15 2026-12-05 S3.3e 原始事件格式与末尾边界

关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，并关联 REQ-AGT-001。开发、测试及审查分别核对 [ADR-0016](adr/0016-execution-event-wire-edge-contract.md)、冻结计划/向量/测试与原始 Red 身份；主代理确认本地合同 Ready。接续 Red 实际运行5个方法、7个失败子断言、0 errors，均为七类步骤事件的尾 LF 被旧 step_id pattern 误接受。开发仅将该字段末尾改为绝对末尾约束；反向单字段替换可恢复 Red 时 OpenAPI 的完整字节哈希，其余对象未改。

日期 checker 在原 Red 前已存在，29个时间向量首次记录即通过，不能补称历史 TDD；裸 checker 对19个非法时间的完整事件/嵌套请求共38次误接受、专用 checker 全部按format拒绝的对照单独存证。Node原生ECMAScript对新pattern的18向量符合预期；该环境旧pattern也无误判，不宣称它复现Python旧LF缺口。

首次全量规格351项有1项失败：S3.3d历史非目标哈希包含本轮授权字段。先补ADR后仅维护该旧测试的方法：精确断言新pattern，再在私有副本还原旧pattern，原历史哈希不变；不扩大整个ExecutionEvent的豁免。该旧测试身份变更单列，旧fixture/ADR及当前切片冻结输入保持守恒，首次失败原文保留。负向变异证明旧/任意错误pattern及其它事件/DateTime字段漂移仍被拒绝。

独立目标5/5、受影响旧规格201/201、全量单元744/744、最终规格351/351；M0静态35 OK/1预期warning/0失败（39个未来测试路径），锁与差异检查通过。审查独立目标、旧规格、全量规格、单字段差异及负向变异均通过，无实现阻断。原始命令、时间、哈希及未验收范围见[执行记录](test-reports/s3-event-envelope-edge-2026-12-05.md)。这只完成本地Schema子范围；42条完整AC/trace仍planned/not_run，生产格式执行、身份/租约、状态联动、事务恢复、取消凭证、容器/浏览器、商家UAT及生产目标另行验收。


### 7.16 2026-12-07 S3.4a 取消命令与观察回执合同

关联 REQ-EXEC-005 → AC-EXEC-005-01 → T-EXEC-005-01，附属合同测试 T-EXEC-005-02，不增加完整 CSV 场景。开发、测试、审查分离写范围，先细化 [ADR-0017](adr/0017-cancel-command-observation-contract.md)，同步用户/Agent 认证声明、不可变观察水位、同 key 已提交回放与新 key 当前租约的区别、及时观察与历史重放、只读恢复和锁序。审查发现原 claim 先 job 后账号锁的冲突，已改为非锁候选定位、account_lock 优先和锁内重核。上述是逻辑合同，不证明真实 MySQL 并发。

独立 Ready 的167例固定 oracle（23合法、144非法）及12项未执行上下文先于修订。首次174方法147失败含1项测试自身权限预期误写，另有潜伏的旧相对引用遍历问题；保留首次日志后修正测试、重新独立 Ready。有效 Red 为174方法146目标失败、0 errors；其中136缺新 DTO、7既有实例误判、2缺路由、1缺目标 Schema 集合。主代理核验输入前后身份和输出摘要后放行开发，仅新增4 DTO、2路由、JobId/userBearerAuth，以及三个已有 Schema 的字段/条件增量，无 src、依赖或基础设施变更。

开发最后仅细化新增用户路由403/404的用户语义，独立最终检查使用 OpenAPI 4da1afcf8defe23e4900f524c815712a2133a4cc626b440d4213ce62c0afc631。首次全量525规格有2失败：旧全局非目标摘要门禁及旧仅 Agent 路径假设。先补 ADR 再维护：逐获准增量固定摘要、精确撤回后继续核验原历史摘要；M0只新增精确用户取消路径/POST/认证/JobId例外。主代理初次维护遗漏 path-level parameters 又引起1失败，已保留输出并修正；最终525/525通过。不得把这些维护失败伪作新业务 Red，也未删除历史保护。

独立最终目标174/174、全量单元744/744、规格525/525；审查另核对精确13处 JSON 增量、75个非fixture形状探针、10个保留门禁变异和4个M0路由变异，均符合预期，无合同实现阻断。M0静态、锁和差异最终结果由[执行记录](test-reports/s3-cancel-observation-2026-12-07.md)单列，独立结论见[审查记录](reviews/s3-cancel-observation-2026-12-07.md)。固定fixture和修正版目标测试Red→Green身份不变，计划保留冻结字节。

本轮仅完成离线传输合同。共享FencingToken尾LF格式旧债另设后续规格切片；完整42条AC/trace、真实鉴权/租约、可信结果来源、不可变水位、幂等/取消竞争、状态与隔离联动、MySQL事务/崩溃、容器、浏览器、商家UAT及生产验收保持未完成，不据此批准草案或服务实现。

### 7.17 2026-12-07 S3.4b 共享 fencing token 绝对末尾格式

关联 REQ-EXEC-003 → AC-EXEC-003-01 → T-EXEC-003-01，并关联 REQ-AGT-001。接续 S3.4a 留存的格式债务，开发、测试、审查分别负责唯一 OpenAPI 字段、独立测试/证据和独立 Review；主代理负责历史门禁及文档整合。先按 [ADR-0018](adr/0018-fencing-token-wire-format.md) 冻结49向量、22完整模板、12处直接引用和三个嵌套路径，独立核对 ASCII oracle 和原始 workflow 相对引用的离线解析，统一 Ready 后才新增正式测试。fixture 与计划保持冻结字节，不将草案改为业务批准。

旧合同实际 Red 为29方法、23个尾 LF 误接受失败 subTest、0 errors；标量与22完整模板均复现，其余1104次矩阵检查及模板基线通过。主代理核验原始日志、元数据、输入前后摘要后才授权开发。唯一修订是共享 FencingToken.pattern，保留 type:string 和所有其他 OpenAPI 字节；新 OpenAPI SHA-256 为 1a8e0ae70183d4c75be7746965750407b660238ec30bc80c3913479287b05e6f。没有新增 src、服务、依赖或基础设施。

独立目标29/29、1127次标量/完整对象检查通过；首次完整规格554方法出现1处旧非目标摘要门禁失败，原日志保留。主代理维护该门禁时先断言精确新 pattern，只在私有副本回退这一字段，再沿用 S3.4a 所有精确增量检查及原历史摘要；未删除共享对象或更新历史 hash。维护后及文档整合后规格554/554、单元744/744，锁与差异检查通过；整合后的M0静态快照59项OK、1条预期warning、0失败，扫描不含该次检查结束后自身metadata，计数随证据JSON增加，详见执行记录。正式目标测试、fixture、计划在 Red→Green 身份不变，旧门禁的显式文件修改单列记录。

原生 Node v26.13.1 的旧/新 pattern 各49向量均与预期一致，非字符串先作 string 类型门禁；旧 Node 正则本就拒绝单尾 LF，不把 Python 的缺口推广为 ECMAScript 缺陷。该探针只检查正则及类型门禁，不替代完整 JavaScript JSON Schema 或生产接收器。独立 Review 无阻断，另以7种私有单字段变异确认历史门禁拒绝旧/错误 pattern、token.type/额外字段、S3.4a 对象及既有共享字段漂移。执行时间、命令、输入摘要、首次失败及最终检查见[测试报告](test-reports/s3-fencing-token-2026-12-07.md)，独立风险与守恒检查见[审查记录](reviews/s3-fencing-token-2026-12-07.md)。

六项运行时上下文、42条完整 AC/trace 仍 planned/not_run。格式不证明当前 token、单调性、整数比较、认证归属、有效租约、账号互斥或未知副作用隔离；请求/数据库宽度及资源限制、真实 HTTP/Agent、MySQL、Docker 新构建、浏览器、商家 UAT 和生产验收继续后续门禁。下一步先冻结服务状态/事件矩阵、重试安全与预算、incident/检查点和 receipt 预算合同，再独立 Ready，不能直接拼接纯 planner 作为服务实现。

### 7.18 2026-12-08 S3.5a attempt 事件与安全重试规格

主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-DATA-002。[ADR-0019](adr/0019-attempt-event-and-retry-matrix.md) 细化三个 attempt 事件的源态、失败安全性分层、重排预算及目标事务不变量；[固定矩阵](test-fixtures/s3-attempt-event-matrix-v1.json) 含138个事件案例、6个重放案例、14个预算场景和11个尚未执行的上下文。它们是合成规格编码，不是 HTTP DTO、函数签名或 Agent 可自报的可信布尔字段。

新 started 仅在未取消/停止/隔离的 leased/leased、权威水位0且无已确认开始/步骤历史时接受。已知失败关闭为 attempt.failed；结果结清、安全停止、无活动操作任一未证明时，job uncertain 并隔离账号。只有安全证据齐备的 leased/running 才可在策略/时限/预算允许时重排，leased 另需未开始及无副作用证据；waiting_human/取消态不直接 queued。CLOSED 是同事务必需后置条件；无法关闭则回滚，不是另一条失败分支。次数仅在新 claim 创建并提交 attempt 时消费，失败排队不重复扣减，claim 响应丢失关联与恢复仍未冻结。

本轮先补齐主文档引用并由开发、测试、审查分别核对语义、固定向量与风险；最终检查结果记录在[执行记录](test-reports/s3-attempt-event-matrix-2026-12-08.md)及[独立审查](reviews/s3-attempt-event-matrix-2026-12-08.md)。文档/向量静态检查的失败与通过不称业务 Red/Green。未来业务实现须另行冻结内部合同、独立 Ready 并先观察真实缺失行为 Red。可信事实来源、终结后 complete/清扫权限、incident/step 全联动、退避/deadline/检查点/receipt 预算、真实 MySQL/崩溃恢复、Agent/浏览器、商家 UAT、Docker 新构建与生产验收保持 planned/not_run；完整42条 AC/trace及草案业务批准状态不变。

独立测试最终为目标5/5、单元744/744、规格559/559；M0静态62项OK、1条预期warning、0失败，锁与差异格式检查通过。首次目标静态检查4过1失败的实际原因是本文件缺少ADR-0019引用，路线引用在该次运行前已补齐；未改测试/fixture消除该失败。开发重新推导矩阵无冲突；整合同时修正领域表旧“重排时预算递减”的表述，并限定ADR-0012 D4原摘要的实际计数时点。ADR/fixture保留原冻结输入身份，其“待Ready/草拟”文字不改写为业务批准；本次独立静态核对结论以执行记录及审查为准。

### 7.19 2026-12-08 S3.5b 历史终结同结局确认

主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004、REQ-AGT-001、REQ-DATA-002。开发角色维护 [ADR-0020](adr/0020-terminal-attempt-confirmation.md)，测试角色独立维护[固定向量](test-fixtures/s3-terminal-attempt-confirmation-v1.json)、[测试计划](test-plans/s3-terminal-attempt-confirmation-v1.md)及静态测试，审查角色独立核对风险，主代理同步主规范；写范围互不重叠。

本轮补齐 failed/uncertain 在事件事务关闭 attempt 后的必需 complete 接缝：原认证主体/历史 fencing/关闭代次、有限确认窗口、不可变终结证据和原 job/锁处置快照。旧执行租约过期或账号已有新 token 不放宽任何执行权限，只允许受限同结局确认。首次确认核对最新水位及已确认 receipt/制品归属，仅增加旧 attempt 确认元数据版本一次并封普通事件账本；job/账号锁/步骤/预算/水位不变。确认不推断未知已结清或步骤已清扫，后续风险仍须独立 incident/授权恢复。

范围保护：OpenAPI、工作流 Schema、示例、src 和完整42条 trace 保持本轮输入；原 ADR-0012/0019 只追加后续细化说明，先前执行报告的摘要是当时快照，不冒充这些追加后的身份。首次整合中缺失新文档导致的静态失败如实保留，不称业务 Red。执行结果与未覆盖项见[测试报告](test-reports/s3-terminal-attempt-confirmation-2026-12-08.md)和[独立审查](reviews/s3-terminal-attempt-confirmation-2026-12-08.md)。

本项是 M0 目标规格和静态核对，不新增业务实现、HTTP 字段、依赖或服务。具体窗口配置、可信证据验证、幂等规范化/保留、终结后清扫、incident/恢复、完整 step→job/attempt 联动、真实 MySQL 并发/崩溃以及 Agent/浏览器/商家 UAT 和生产验收仍未完成；完整42条 AC/trace 保持 planned/not_run。

### 7.20 2026-12-08 S3.5c 独立安全 incident 接收与报告恢复

主链为 REQ-EXEC-004 → AC-EXEC-004-02 → T-EXEC-004-02，关联 REQ-EXEC-001/003/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。开发角色维护 [ADR-0021](adr/0021-safety-incident-admission-and-recovery.md)，测试角色独立维护[固定矩阵](test-fixtures/s3-safety-incident-v1.json)、[测试计划](test-plans/s3-safety-incident-v1.md)和静态检查，审查角色维护[独立审查](reviews/s3-safety-incident-2026-12-08.md)，主代理同步主规范；写范围互不重叠。

本轮目标是使普通批次拒绝、旧租约失效、确认窗口到期及封账之后的可信新风险仍可经当前认证及历史归属核验，独立持久登记并原子建立同账号隔离与当前活动 attempt 的内部动作屏障。原 job/attempt/step 公开状态、历史终结/确认响应、账本水位、receipt、token 和预算保持；屏障不证明浏览器停止。风险身份与传输 key 分开，同 key 冲突或旧响应缓存不得吞掉独立新风险；查询未找到和响应丢失不允许继续动作，解除隔离仍须独立授权调和。

独立测试最终目标14/14、完整规格581/581通过；初次完整规格581项中有2项因报告链接目标尚未落盘而失败，报告落盘后同命令复跑全绿，原始失败保留，不作为业务 Red。主代理在整合后复跑 M0 静态检查为68项OK、1条预期warning、0失败，`poetry check --lock` 为 `All set!`，`git diff --check` 无输出。该静态计数随扫描到的证据JSON增加。

静态文件/矩阵核对不称业务 Red/Green；HTTP DTO、可信核验、精确存储/索引、真实 MySQL 并发与崩溃、清扫、完整联动及 Agent/浏览器/商家 UAT 和生产验收仍需后续门禁，完整42条 AC/trace 保持 planned/not_run。

### 7.21 2026-12-08 S3.5d 终结后受限步骤清扫

主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。开发角色独占 [ADR-0022](adr/0022-terminal-attempt-cleanup.md)，测试角色独立维护固定合成矩阵、计划、静态测试和报告，审查角色独立复核，主代理整合主文档；无业务代码变更。S3.5c 最终 fixture/测试身份与早期审查不同，本轮审查重新核验最终身份并复跑14/14；补记保留早期历史哈希，详见其审查记录。

本轮目标为 failed/uncertain 关闭后的独立有限清扫资格、首确认前无 active 的按序 pending 前缀、精确步骤/水位增量，以及 complete 封账、incident/claim 竞争与丢响应恢复。旧 attempt 元数据/version、历史结局/确认、当前 job/账号锁、新持有者、receipt/token/预算均不变；水位独立锁/CAS，缺少 account_lock 行时仍须持久账号门禁串行。先前 ADR 中“清扫待冻结”保留为历史切片边界，本 ADR 仅细化该受限子范围，不授权在途终态接收、普通事件或外部执行。

独立固定矩阵最终85例、18项运行时上下文保持 planned/not_run；目标静态检查14/14、完整规格595/595通过，[独立审查](reviews/s3-terminal-attempt-cleanup-2026-12-08.md)无剩余规格阻断，详见[测试报告](test-reports/s3-terminal-attempt-cleanup-2026-12-08.md)。审查另从全部25个正向源态的完整历史独立投影步骤状态/版本、started标记和最终结局，一致。准备阶段修复初稿水位不足、never-started多批误拒和缓存响应水位混用；它们是规格/oracle修订，不是业务Red。新报告原始证据的Markdown链接改为代码路径以兼容Docker排除规则，修后完整规格再次595/595；没有扩大构建上下文，也未执行新镜像构建或容器。

每次正式运行26项输入前后摘要不变，其中17项源码/wire/Schema/示例/trace和5份历史ADR守恒；单元基线744/744，业务代码不变未重复单元。最终 fixture `69f32f9ce04847b44807935a8fcc1cdf08d331f210fd767ca937376e9bfadc29`、测试 `6b0d91651ec9bedf961ada115ff8f353a200c4a8f7a07659d630524ecb30d3cb`、ADR-0022 `4b8438b18ed6abcd8b19463b930bd38877c4f5039d88dc7e00e134a19e58ccd8`，独立审查核验的是这些最终身份。ADR的拟定状态保留，不改写成业务批准。

主代理完成主文档及审查记录整合后复验：`.venv/bin/python -m unittest discover -s tests/spec` 为595/595通过；`.venv/bin/python tools/check_m0.py` 为73项OK、1条预期warning、0失败，检查514处Markdown相对链接。warning仍为39个未来计划测试路径不存在，未将其计为已执行。`/Users/jj/.local/bin/poetry check --lock` 返回 `All set!`，`git diff --check` 无输出，四项退出码均0。M0数字为该次本地扫描快照，不是Docker或生产检查结果；完整42条AC追踪未改。

M0 静态检查不称业务 Red/Green，完整42条 AC/trace仍 planned/not_run。真实资格签发/撤销、窗口配置、规范化/保留、HTTP清扫/恢复、完整服务联动、MySQL并发/原子性/崩溃、Agent/浏览器/商家UAT、Docker新构建和生产验收继续后续门禁。

### 7.22 2026-12-08 S3.6 成功活动步骤批次联动与回滚

主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-HUM-001、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。开发角色仅维护 [ADR-0023](adr/0023-step-service-state-linkage.md)，测试角色独立维护合成矩阵、计划、静态测试与报告，审查角色独立复核规范及风险，主代理整合主文档；本轮不修改业务实现、wire、Schema、示例、历史 ADR 或完整 trace。

目标为七类步骤事件到 job/attempt/账号锁的成功活动批次联动，以及逐事件版本累计与全批普通回滚。step.failed/活动 cancelled 只建立 attempt 停止屏障，保留 waiting_human 等原公开源态，不抢占后续 attempt 事件的终结权；step.uncertain 立即同事务关闭与隔离。取消后在途成功不清除取消、不伪增停止元数据版本。活动停止后清扫、本批 unknown 关闭后的事务内后缀、已关闭后的下一独立清扫请求分开核验；事务内后缀不依赖 ADR-0022 未来窗口，不能跨事务继承。

独立审查指出：known failed/cancelled 后若有非法后项，普通回滚也撤销该批停止元数据；没有可信新风险时不能伪造 ADR-0021 incident 或声称控制面已持久阻止动作。因此本轮范围明确为成功矩阵及回滚边界，拒绝后的独立持久停止/恢复继续阻断完整服务 Ready。Agent 保持停止不代替服务屏障证据。固定样本及静态执行见[测试计划](test-plans/s3-step-service-linkage-v1.md)、[固定矩阵](test-fixtures/s3-step-service-linkage-v1.json)、[测试报告](test-reports/s3-step-service-linkage-2026-12-08.md)与[独立审查](reviews/s3-step-service-linkage-2026-12-08.md)，最终身份与整合检查另记。

最终111个固定案例、9份完整历史上下文及28项 planned/not_run 运行上下文完成独立核对，目标14/14、全规格609/609通过。首轮108例也通过；整合时将同结果known/unknown矛盾扩展到known_failure、step_success_verified、result_known三类，并增加safe_stop单独可与unknown并存的合法对照。补强后的目标02一致性断言实际失败1项，审查独立确认两处历史unknown事件仍残留成功事实，修正后目标03与全规格02通过，失败及首轮身份均保留；这些是静态规格修订，不是缺失业务行为Red。审查在最终身份独立目标14/14，并以不导入测试oracle的脚本推导全部35个正向源历史/接受状态/逐事件版本与3个矛盾负例，无差异。

正式运行28份输入前后摘要一致，含17项src/wire/Schema/示例/trace、7份历史ADR及4份新切片输入。最终fixture `f3bc951b2a6c7e7cd9a5533779e853bfd454e99072c70cb2ed8434d6af107598`、测试 `e56eb9f9cd6e26aa9c2596b385741247122ef567fcec87d8c9620efc9b01c50a`、ADR-0023 `60babbed4904c896546c92bba59a4411123e786546f41a6b0e8107f859a145ef`；单元基线744/744，源码不变未再次运行单元。新证据使用代码路径兼容既有Docker排除边界，未扩大上下文或构建新镜像。

主代理完成报告及主文档整合后独立复验：`.venv/bin/python -m unittest discover -s tests/spec` 为609/609通过；`.venv/bin/python tools/check_m0.py` 为79项OK、1条预期warning、0失败，检查548处Markdown相对链接。warning仍为39个未来计划测试路径不存在，不计已执行。`/Users/jj/.local/bin/poetry check --lock` 返回 `All set!`，`git diff --check` 无输出，四项退出码均0；本次只新增检查结果文字，无新链接或受保护输入变更。此为本地静态快照，不是完整Schema运行、Docker或生产结果。

M0 静态规格检查不称业务 Red/Green，草案不改写为业务批准，完整42条 AC/trace 保持 planned/not_run。可信事实/资格、完整 complete、幂等规范化/保留、HTTP恢复、claim 响应丢失、deadline/检查点/receipt预算、真实 MySQL 事务/并发/崩溃、Agent/浏览器/商家 UAT、Docker 新构建与生产验收仍须后续门禁。

### 7.23 2026-12-08 S3.7 已拒批次的独立停止与拒绝恢复

主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。开发起草 [ADR-0024](adr/0024-rejected-batch-stop-and-recovery.md)，测试独立维护新合成矩阵、计划、静态测试和执行记录，审查独立检查风险；主代理同步主文档，并在开发后续工具不可用时落盘已裁定的小修。原测试及最终审查协作者工具不可用后，由新的独立协作者接续；原预审与早期执行保留且不替代最终执行，历史744/609不当作本轮新执行。

本项只冻结原普通批次已过完整结构/活动准入/账本核验且首个语义非法项前的合法 failed/active cancelled 前缀。全批回滚后独立重验当前身份、历史归属、实际执行/启动来源和原拒绝关联，原租约后来到期只授限权停止；回滚 scratch started 不冒充持久事实。原活动绑定一致仅首次stop使旧attempt版本+1；已有stop或已关闭为0，账号/新holder/公开状态/步骤/账本/水位/预算不变。并发incident既有隔离保持，新风险不降级成停止。

停止接收、事实去重和原拒绝裁决恢复关联须与stop同事务；原普通key/锁先释放，拒绝缓存另写，不能假称两事务原子。stop提交后恢复先读关联、不按T2新状态重算T1拒因、不覆写已有同key异摘要缓存。提交前崩溃没有持久stop或原裁决承诺，持久handoff仍是服务门禁。stop不修复active步骤、不证明SAFE、不放宽独立attempt终结的有效租约；active取消也不伪造成KNOWN失败，完整终结/修复及过期收敛仍未Ready。

固定向量与实际执行见[计划](test-plans/s3-rejected-batch-stop-v1.md)、[矩阵](test-fixtures/s3-rejected-batch-stop-v1.json)、[测试报告](test-reports/s3-rejected-batch-stop-2026-12-08.md)及[独立审查](reviews/s3-rejected-batch-stop-2026-12-08.md)。最终105个合成向量、24项planned/not_run运行上下文，目标06为18/18、全规格02为627/627通过，77项运行输入前后不变、25项受保护输入与S3.6基线一致；业务源码未变，沿用744/744单元基线，本轮没有重新运行单元。

三轮静态失败均保留：目标01为分类计数断言错误；目标03新增历史一致性检查检出11处等待/终结水位/终态步骤/新holder来源矛盾；目标05补查activecancelled的显式scratch与停止类型不一致。目标02和目标04的早期通过只是其当时身份结果，不能代替最终矩阵。修订后单步固定流程的T1/T2连续历史、源态和账号锁可解释；可信known失败与同结果成功矛盾转ADR-0021，不能作为普通already_closed接收。上述均为规格数据/静态测试修订，不是缺失业务行为Red。

最终fixture `3b172aaa351327506751b570da484c38c781c857048b630134816452e1089ee7`、测试 `d5152cb0538e31b30467d3274f3227d8db552bd3e78d0e8bc3dd632b435a6f01`、计划 `98ab32e644c285abd8191354953bac3c00d7496a237933456d08726fbb8d0236`、ADR-0024 `6bbc061dc5b57bf1e1fbf90aaa9164cdc72ff0504b67c2d0cd37163a0d5e793d`。

替补审查在此最终身份独立复跑目标18/18；另以不导入测试derive的脚本核对全部105例，2694项不变量断言无差异，分类63个合法T1 context、35个无效请求及7个只读请求（含1个凭据已撤销被拒）。独立核对已提交历史前缀、scratch停止类型、终结来源/水位、源态/账号锁、版本、候选关联与原key索引分离；24运行上下文和42条trace仍planned/not_run。此为合成规格一致性审查，不是服务准入或真实事务执行。

主代理逐文件重算8份测试及2份审查原始输出摘要，均与metadata一致，各轮输入前后相同、25项保护基线匹配，当前4份切片核心身份与最终运行一致；验证见代码路径 `docs/test-reports/evidence/s3-rejected-batch-stop-integration-evidence-verification-2026-12-08.txt` 与 `docs/test-reports/evidence/s3-rejected-batch-stop-integration-review-verification-2026-12-08.txt`。最终测试报告SHA-256为 `097fe7e290c7eb175bcbb870e5fb69c3b17fa3c0c4e4b93e8786a548c0be25d7`；审查target之后、audit之前报告完成收尾，audit已使用该最终报告，不能把target时的报告摘要误报为当前身份。

主代理完成主文档和报告整合后独立复验：全规格627/627通过；M0检查91项OK、1条预期warning、0失败，检查580处Markdown相对链接。warning为39个未来计划测试路径不存在，不计为执行完成。Poetry锁检查返回 `All set!`，`git diff --check` 无输出，四项退出码均0；UTC执行窗口为2026-12-08T11:18:52.586Z至11:18:54.073Z，原始输出及记录见代码路径前缀 `docs/test-reports/evidence/s3-rejected-batch-stop-integration-20261208T111852586Z-`（full-spec/m0/poetry-lock/diff及metadata，均为txt）。独立审查最终文件SHA-256为 `5cc5cba0034a58492ba07819b8c2ac5ac80ac40f101022f8f929c02d7058d9c1`。此后仅追加本检查文字，无新相对链接、JSON或核心输入变更，不将本地静态快照当作Docker新构建、真实事务或生产结果。

本轮不新增业务实现、wire字段、Schema、示例、历史ADR或完整trace。完整42条AC/trace、可信签发/保留/规范化、精确HTTP恢复、真实MySQL事务/竞争/崩溃、Agent/浏览器/商家UAT、Docker新构建与生产验收仍 planned/not_run。

### 7.24 2026-12-09 S3.8 拒收批次的持久交接

主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。开发独占 [ADR-0025](adr/0025-durable-rejection-handoff.md)，测试独占新 fixture/计划/静态检查/执行证据，审查独立核对风险和固定向量，主代理整合11份主文档。保留 S3.7 历史 ADR、fixture、测试和报告身份，不以本轮新路线重写旧两事务边界。

目标路线先完成结构/活动准入/全账本与私有试算；合格拒收在提交点仍满足当前普通身份/租约/held/token/风险门禁时，同事务保存 handoff、原 key marker、不可变拒因、合格事实/关联、首次 stop 与 audit/outbox，普通步骤/账本/公开状态零写入。交接提交前不承诺持久；提交前门禁失效只能回滚后另核验 ADR-0024 有限路径，其间隙仍保留。

提交后以当前内部服务维护权限补齐接收/关联和 finalized，普通拒收缓存另事务生成。原停止快照与当前 closed/incident/newholder 分列，后者不重算原接收或拒因；不再次增加 stop/version。原 Agent 撤销不删除既有合法交接，但其读取仍拒绝；服务权限/证据信任/worker 代次失效不能继续推进。规范化、可信签发/保留、鉴权提交竞争、CAS/精确存储、HTTP 恢复、真实 MySQL 并发/崩溃、active 修复、过期终结及完整 complete 仍须后续 Ready/TDD。

最终94个合成向量与20项planned/not_run运行上下文见[计划](test-plans/s3-durable-rejection-handoff-v1.md)、[固定矩阵](test-fixtures/s3-durable-rejection-handoff-v1.json)、[测试报告](test-reports/s3-durable-rejection-handoff-2026-12-09.md)及[独立审查](reviews/s3-durable-rejection-handoff-2026-12-09.md)。最终目标06为28/28，全规格02为655/655，91项执行输入各轮前后稳定，36项保护身份匹配，13项非pycache源码精确集合不变；本轮未重新执行744/744历史单元基线。

target01/02早期通过保留；target03先加边界断言后出现4项静态失败，补齐marker恢复不重跑普通准入、H1当前范围/风险/配对、无资格不授ADR24 fallback与worker租户/历史绑定；target05补查时出现3项静态失败，再区分未提交计划和持久H1快照、原ADR24与已有H2接收来源、finalized但cache未生成的读路径。修订后target06和完整规格02在最终身份通过；这些均是规格/静态检查修正，不是业务Red。

独立审查最终目标28/28，并以不导入测试oracle/derive或业务实现的脚本检查全部94例、2531项不变量，0失败。首轮审查脚本误把故意stop丢失负例也要求已有stop，出现1处审查断言失败；修正为保持输入现状、不补写、不伪造durable stop后通过，原失败证据保留，核心输入未改。

最终四核心SHA-256：ADR25 `7f58288bddc106cc93c3687f05445fb811c05987fdd442d18c1ed4816ce97866`；fixture `b6b3498d90d575bc6937f28b1326f632f3cbb00bcf933ba29e316d89b64c8f50`；测试 `89717156e6dd0207131b36bdae8257807e92d5c11905732be2dd430251ade41e`；计划 `c2ac6845dc29b07daf903e5da18e5d514b5d822540d2af856d79e0386f90d664`。

主代理逐文件重算8份测试和3份审查raw摘要，均与metadata一致；各轮输入前后一致，最终目标/完整规格及独审使用的四核心身份与当前一致。测试最终manifest中的24份文件及36项保护身份全部匹配，核验记录见代码路径 `docs/test-reports/evidence/s3-durable-rejection-handoff-integration-evidence-verification-2026-12-09.txt`。最终测试报告SHA-256为 `b7e07d5ef6d66616011799e1ff0c14d07e20268cf47acb82b750045de2e4c526`，独立审查为 `a8add364d3fefd882e45ca5936370dd734904cf933daac16ce8ccb6338c2bc0f`。摘要仅证明这些执行的输入与产物身份，不代替业务验收。

主文档及报告整合后，主代理实际并行复验全规格655/655、M0检查105项OK/1条预期warning/0失败、Poetry锁检查 `All set!` 与 `git diff --check` 无输出，四项退出码均0。M0检查611处Markdown相对链接，warning仍为39个未来计划测试路径不存在。UTC执行窗口2026-12-09T02:43:12.992702+00:00至02:43:14.447987+00:00；各轮160份非证据输入前后相同、36项保护身份及13项源码精确集合匹配。原始输出与metadata见代码路径前缀 `docs/test-reports/evidence/s3-durable-rejection-handoff-integration-20261209-final-`（full-spec/m0/poetry-lock/diff及各自metadata，均为txt），重算核验见 `docs/test-reports/evidence/s3-durable-rejection-handoff-integration-final-verification-2026-12-09.txt`。此后仅追加本检查文字，无新链接/JSON/核心输入变更，不将静态检查扩称Docker新构建、真实事务或生产结果。

本轮静态规格核对不称业务 Red/Green；完整42条 AC/trace、草案批准、Agent/浏览器/商家 UAT、Docker 新构建和生产验收状态不变。

### 7.25 2026-12-09 S3.9 attempt 级 receipt 预算与摄取恢复

主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；开发独占 [ADR-0026](adr/0026-attempt-receipt-budget.md)，测试独占新 fixture/计划/静态测试/证据，审查独立核对身份、成员和风险，主代理整合主文档。此前 ADR 和合同/Schema/示例、完整 trace 与 src 保护不变。

目标为每 tenant/attempt 共享1000份已提交唯一 receipt，新 batch 全 unchanged 仍消费1份，同 batch/entity/核验内容复用0份；原 key 确定响应只读恢复与新 key 当前准入分开。effective_stop 后拒绝所有新 key records 是本轮新技术边界，不能从 events 在途例外推导 records 权限。原子摄取保护成员与业务/receipt/原响应/audit/outbox，满额只拒绝新摄取，不自动迁移生命周期或撤销旧数据；complete 比较精确全集，不能只比数量/事件水位。

本轮固定矩阵、执行与独立审查记录在[计划](test-plans/s3-attempt-receipt-budget-v1.md)、[固定矩阵](test-fixtures/s3-attempt-receipt-budget-v1.json)、[测试报告](test-reports/s3-attempt-receipt-budget-2026-12-09.md)及[审查](reviews/s3-attempt-receipt-budget-2026-12-09.md)。静态规格失败不是业务 Red；真实 MySQL/HTTP/Agent、完整 complete/检查点、可信 step 绑定、商家 UAT、Docker 新构建及生产验收仍须后续 Ready/TDD，草案不变为业务批准，完整42条 AC/trace 仍 planned/not_run。

最终85个合成案例、1004项显式 receipt registry（1001份边界成员加3份对照）、10份快照、8组串行目标历史和18项 planned/not_run 运行上下文已完成静态核对。测试目标01/02均19/19，全规格02为674/674；随后计划仅补充独立case作用域，最终目标02使用当前计划身份通过，主代理最终全规格整合另记。独立审查最终目标02为19/19，audit03以不导入测试oracle/业务实现的脚本重建85例及8历史，5777项不变量断言0失败。测试4轮73项输入、最终独审2轮56项输入前后稳定，50项保护身份及13项源码精确集合匹配；本轮未重跑744/744历史单元证据。

首次完整规格674项有2项静态失败，原因是测试报告尚未落盘导致相对链接及M0包装检查失败，原输出保留，未改旧测试或保护输入。测试/审查准备wrapper各曾出现换行转义SyntaxError，实际检查尚未启动，均未计为业务Red。独审在首次执行前补查发现new-key同batch复用也必须提交点重核，已补lease/cancel失效例；计划和报告还明确standalone proposed_receipt按case独立，registry定义snapshot/schedule成员，不能跨case重绑真实历史receipt。

最终四核心SHA-256：ADR26 `d6903eda4eddafb07b82c4d7a9ff57eb6d8316fb97ddcc42da72a1504bd79f42`；fixture `6e1390df403b902db1ecc1d28d7a0d49774d65b29b3ffab01121a96d897acb1c`；静态测试 `0277e629240f43bc16dc37fd15aa50e7896fc969e938e0f7976a7928e732a0aa`；计划 `61edecd3c58074005e6e57f8b3c2c3515dfe9182896678864b5fef116c50792e`。测试最终报告SHA为 `03ad897deda73ac95d050331a36b4909381db342a5f36ddbb9f415eca3e96b0f`，最终审查为 `a65ee34f87686a5d1a529c9a2135238e9105d73ad89e7b3e2b1ca9c5330c4e99`。主代理重算4份测试和5份审查raw/meta，输入前后一致，最终目标/独审四核心身份与当前匹配；早期计划与fixture身份作为历史保留。原始证据核验见代码路径 `docs/test-reports/evidence/s3-attempt-receipt-budget-integration-evidence-verification-2026-12-09.txt`，新增证据不扩大Docker上下文。

主文档与报告整合后，主代理并行执行最终全规格674/674、M0一致性112项OK/1条预期warning/0失败、Poetry锁检查 All set!、git diff --check无输出，四项退出码均0。M0核对642处Markdown相对链接；warning仍为39个未来planned测试路径不存在，不计为执行完成。UTC窗口2026-12-09T05:07:59.503318+00:00至05:08:00.957468+00:00，166份非证据输入前后相同，50项保护身份和13项源码精确集合匹配。原始输出及metadata见代码路径前缀 `docs/test-reports/evidence/s3-attempt-receipt-budget-integration-20261209-final-`（full-spec/m0/poetry-lock/diff及各自metadata，均为txt）。主代理同时重算测试final manifest的14份文件及全部13轮测试/审查/集成raw摘要，核验无差异；完整结果见代码路径 `docs/test-reports/evidence/s3-attempt-receipt-budget-integration-evidence-verification-2026-12-09.txt`。此后仅追加本检查文字，无新链接/JSON/核心输入变更，不把静态检查扩称真实事务、Docker新构建或生产验收。

下一项先细化receipt与persist步骤的可信绑定、完整complete及检查点合同，再分别审查Ready并准备实际缺失行为Red；不直接用现有纯planner或合成矩阵替代持久服务实现。完整42条AC/trace、18项真实运行上下文及业务批准状态保持未完成。

### 7.26 2026-12-09 S3.10 receipt 与 persist 可信来源

主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；开发独占 [ADR-0027](adr/0027-receipt-persist-provenance.md)，测试独占[固定案例](test-fixtures/s3-receipt-persist-provenance-v1.json)、[计划](test-plans/s3-receipt-persist-provenance-v1.md)、新静态检查及[报告](test-reports/s3-receipt-persist-provenance-2026-12-09.md)，审查独占[独立审查](reviews/s3-receipt-persist-provenance-2026-12-09.md)，主代理同步需求、架构、领域、流程、安全、验收、路线、运维和 Agent 协议。原 ADR、业务源码、wire/Schema/示例、依赖及完整 trace 保持不变。

本项补齐内部来源不变量：原固定发布定义/attempt/persist/entity/source 与同源运行输入由服务核验；每份 receipt 只属于一个不可变来源。相同 source、内容和数量都不能跨 persist 复用，同 batch 异来源冲突。R_p 互斥分割 R，每步只累加其唯一 receipt 原计数；全 R 正确也不能代替逐步核验，计数相等不证明输入覆盖或完整 verify。原 key 历史只读恢复不按当前步骤重绑，新 key 仍核验当前普通门禁及原来源。

新 receipt/来源/业务/预算成员/原响应/audit/outbox 同事务是目标要求，后续步骤事件仍独立提交。来源缺失或信任撤销保留历史并授权核对，阻断新摄取与依赖来源完整性的成功，不自动删除、归零或猜补；既有原 key 恢复和限权安全元数据确认按原权限处理。当前 wire 无来源字段，本项不新增；来源无歧义传递/签发、完整运行输入/verify/覆盖、complete/检查点、真实存储/竞争/故障及兼容迁移仍需独立 Ready/TDD。

执行结果与最终输入身份由测试、审查及下方主代理整合记录分别给出；静态核对不称业务 Red/Green，完整42条 AC/trace、11项计划运行上下文、真实 Agent/浏览器/商家 UAT、Docker 新构建及生产验收保持未完成。

固定67例完成目标13/13及全规格687/687，首次实际测试均通过、无跳过；测试执行时报告仍为明确待执行的准备文本，结果随后补记。独审 audit02 重建67例和3组审查专用符号串行历史，共338项断言0失败，另独立目标13/13。audit01因审查脚本预设证据词汇 valid 与最终 service_verified 不同而失败，保留输出后修正；这是审查脚本错误，不是业务 Red或fixture误判。完成集合检查限于案例提供的输出分区，不证明全部必需 persist/verify；符号历史不证明真实并发。

四核心 SHA-256：ADR27 `c6b38c97a539596c235386206dea3915d9147ee799bcf5bb79c651aa751203d2`；fixture `710c09f723b3e2d0f191ef829ec26ea3a878027ea96e758b8019d336d01110f5`；计划 `2596b1603506d9148f3a59f5cee4481f2a40fd7fafc6ee73cf193d7058196bb8`；静态测试 `4ee594d5fe92d8711ea816d5a36d302ea28f50614e02e91663bade6e11107a7a`。测试54项与独审6项直接输入前后稳定，原50/45项保护身份及13项源码集合匹配。单元744/744已在此前进展盘点独立复验，本切片无业务实现，不再次当作新来源行为证据。

主代理在全部主文档及最终报告/审查整合后，并行执行全规格687/687、M0一致性113项OK/1条预期warning/0失败、Poetry锁检查 All set! 及 git diff --check 无输出，四项退出码均0。UTC 2026-12-09T05:24:21.688588+00:00 至05:24:24.107844+00:00，174份非证据输入前后相同，76项既有保护文件未变；M0核对672处相对链接，warning仍为39个未来计划测试路径不存在。原始输出/命令/身份在代码路径 `docs/test-reports/evidence/s3-receipt-persist-provenance-integration-final-checks.txt`，主代理读回核验2份测试、3份独审raw/meta及最终整合结果见同目录 `s3-receipt-persist-provenance-integration-verification.txt`。历史audit01失败保留；最终核心及保护输入一致。此后仅追加本检查文字，无新链接或JSON/核心变更，不扩大为真实事务、Docker构建或生产通过。

下一门禁为精确来源传递/签发及可信输入、完整 verify/complete 与检查点，按可审查切片冻结后再观察缺失行为 Red并实现。当前局部来源规格已独立核对，不代表这些执行协议 Ready；完整42条AC/trace及11项运行上下文保持 planned/not_run。

### 7.27 2026-12-09 S3.11 来源输入登记与上下文授权

主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；开发独占 [ADR-0028](adr/0028-origin-context-grant.md)，测试独占新[固定案例](test-fixtures/s3-origin-context-grant-v1.json)、[计划](test-plans/s3-origin-context-grant-v1.md)、静态检查及[报告](test-reports/s3-origin-context-grant-2026-12-09.md)，审查独立核对，主代理整合需求、架构、领域、流程、安全、验收、路线、运维和 Agent 协议第20节。原 ADR、源码、wire/Schema/示例、完整 trace 与依赖保持不变。

InputRegistration 绑定不可变 registration revision、标准成员及实际执行来源，要求受权控制面独立核验；Agent 自报摘要/签名或仅重算成员摘要不足以建立信任。CanonicalOrigin 不含可变 trust_epoch。同源别名共享唯一 OriginGrantGroup 状态与授权代次，context_id 非 bearer；同 key 换别名仍是异请求。永久离开新写资格才 closed，waiting_human/临时暂停只影响当前准入；组授权撤销阻断新使用，输入信任撤销另阻依赖来源的新成功，不改写历史 receipt。

原 key 已提交同完整请求在当前认证/归属成立后限权恢复；新 key 核对当前普通门禁及 handle/group/trust，新 batch 另需当前 persist。提交点重核权限、授权修订/代次和信任代次；来源操作及 records 各自事实、响应、audit/outbox 同事务是目标要求。撤销竞争两种先后、原子回滚/未知恢复仅作符号静态核对，不表示服务已实现或业务 TDD。

当前冻结76例，执行和独立审查结果补记于下；9项运行上下文及完整42条 AC/trace 仍 planned/not_run。可信验证器/执行根、来源 wire、防伪编码、精确规范化/错误/查询、真实存储与撤销竞争、完整 verify/complete/检查点及迁移仍需独立 Ready 与缺失行为 Red。草案仍未获业务批准，真实 HTTP/MySQL/Agent/浏览器、商家 UAT、Docker 新构建及生产验收未执行。

测试目标13/13、完整规格700/700通过，无失败/错误/跳过。首次会话执行未持久保存精确UTC，未补造时间；随后在UTC 2026-12-09T12:19:55.362191+00:00至12:19:56.855724+00:00按同一冻结核心重跑并落盘两份raw/meta。两次各58项输入前后稳定、54项保护匹配及13项非缓存源码集合匹配；主代理读回重算输入摘要无差异。准备包装的解析/引号错误未启动测试，不称业务Red。本切片无业务源码变更，744/744单元是此前进展复验的历史基线。

四核心SHA-256：ADR28 `534214719b852a54db9367d196994b115178fbf306c338d36a2e306a682a7606`；fixture `17a2318c71acb5ae38c8c2897f27f2b2a3ec6e32bd27cf79e865e22e0e3b4eb1`；计划 `34162421f28cb97c5e913c5dd8b0658f297a205ca7a5c78cd41a4952ba828fe4`；静态测试 `c24f42827581b10fd3daa9f0e33254629775b5f0bd386e59d4bcb8314dbeeca9`。

最终[独立审查](reviews/s3-origin-context-grant-2026-12-09.md)覆盖76例、共享别名代次、两类撤销各2序列及2条审查专用授权撤销符号历史，270项断言0失败；独立目标13/13、完整规格700/700，退出码均0。原审查会话触及工具轮次上限，接续审查核对原脚本和最终四核心后执行，不把预审或会话错误当通过/业务Red。49项保护SHA和13项源码精确集合匹配，四核心稳定；未发现未解决的局部静态阻断。

主代理最终整合核验使用代码路径前缀 docs/test-reports/evidence/s3-origin-context-grant-integration-，其中final-checks.txt保存命令/UTC/原始输出/输入前后身份及保护比对；verification.txt为两份测试证据的读回核验。全规格700/700、M0一致性114项OK/1条预期warning/0失败、Poetry锁检查All set!与git diff --check均退出0。warning仍为39条未来计划测试路径不存在，不计为已实现。77项保护文件未改，42条完整AC/trace保持planned/not_run。

下一门禁为来源wire与可信验证器、完整verify/complete/检查点的可审查Ready切片；随后观察真实缺失行为Red再实现。当前S3.11仅完成M0内部规格的独立静态核对，不等于这些执行协议或整体M1 Ready。

### 7.28 2026-12-10 S3.12 persist 实际输入成员覆盖

本轮按 [ADR-0029](adr/0029-persist-member-coverage.md) 推进 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 的受限纯层子门禁。独立审查先纠正测试 oracle 的五处边界冲突（成员引用预算、数组反转归属、覆盖阶段优先级、伪零预算优先及纯数字 UUID 大小写向量未改变格式），并确认阶段2 的 `receipt_ids` 重复检查作用域为每条 output 自身列表；跨步骤借用权威 receipt 由阶段7 返回 `OUTPUT_MISMATCH`。修正测试 SHA-256 为 `d250725e12b0e4124328040ce030d9de6c9d8e14c73b4a5fbde0455cfcca3833`。

修正后的目标测试以 `.venv/bin/python -B -m unittest tests.unit.test_persist_member_coverage -v` 执行，25/25 均因目标 API 缺失失败，退出码1；正式原始证据为 `docs/test-reports/evidence/s3-persist-member-coverage-test-red-2026-12-10.txt` 及对应 metadata，target_missing=true，解释器/JSON/unittest 预检正常。该 Red 通过后才授权开发实现 `shadow_rpa.execution.persist_coverage`，其 API 仅从 ADR 指定模块导入。局部通过不关闭 42 条完整 AC/trace，也不证明来源验证、鉴权、数据库事务、HTTP、Agent、完整 verify/complete、外部 exactly-once 或生产/UAT；草案仍未获业务批准。

最终按 ADR 收窄为模块 API，撤回非必需包根导出并删除对应单项测试；剩余24项测试及辅助逻辑经独立 AST 比对与原25项 Red 完全一致，没有伪造新 Red。独立目标24/24、单元768/768、规格700/700及代码审查通过。旧规格保护清单仅接纳新模块与必要测试基线；两份历史证据清单精确恢复，当前基线另存 S3.12 successor manifests。首次规格9项失败和中间基线失败均保留，详见[测试报告](test-reports/s3-persist-member-coverage-2026-12-10.md)与[独立审查](reviews/s3-persist-member-coverage-2026-12-10.md)。

主代理在主文档和最终报告/审查整合后执行最终检查：单元768/768、规格700/700、M0静态128项OK/1条预期warning/0失败、git diff --check退出0。UTC窗口2026-12-10T05:20:21.751658+00:00至05:20:23.241681+00:00，178份输入在检查期间稳定；本轮开始前保护基线除7份经审查的规格保护清单维护外全部匹配，原有业务源码保持不变。39条未来计划测试路径尚不存在仍为warning，不计实现。原始输出、命令、输出摘要与文件身份存于代码路径 docs/test-reports/evidence/s3-persist-member-coverage-integration-2026-12-10- 的 unit/spec/m0/diff.txt 及 metadata.txt；前置核验一次期望hash前缀笔误在启动检查前被拒，随后按历史完整SHA核验后执行。此后仅追加本段检查记录，未改变源码或测试；下一门禁仍为可信来源验证/服务接入及完整verify/complete，不由本纯层结果自动授权。

### 7.29 2026-12-10 S3.13 成功完成的权威证据快照

按 [ADR-0030](adr/0030-successful-completion-evidence.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 推进 M0 内部逻辑合同；开发、测试、审查分离写范围。完成候选组合固定发布全部步骤、最新事件水位、权威 receipt 全集/逐步覆盖、每个 verify 的不可变局部依赖见证及当前信任，提交点重核权限/租约/账号安全和取消观察例外。前置见证不需预知自身成功事件或后继水位，相关依赖失配则拒绝核对，不授权修改旧事件或补证重跑。组写权限撤销与输入信任撤销分别裁决。

审查纠正初稿来源元数据与 receipt 的逻辑锁顺序，最终逐字沿 ADR-0028；required_fields 沿实体逐字段政策，允许规范合法的 None，不引入统一非空规则。冻结 ADR SHA-256 为 a6fcc16b5eb7aaafce903897587f668bcddaf2753623b894919164dc442fb989。新增内部证据对象不是 wire 字段；旧 Schema/示例/源码/依赖/trace 均不因此变更。真实验证根、签发防伪/补证、精确 HTTP/恢复/保留、完整 cancelled/检查点、MySQL 并发/崩溃、商家 UAT、Docker 新构建及生产验收仍待 Ready/TDD 或对应验收，完整42条 AC/trace 保持 planned/not_run。

最终109例、12/12目标静态检查及712/712完整规格回归通过；[测试报告](test-reports/s3-successful-completion-evidence-2026-12-10.md)保留执行前共享引用数据修正与首次目标CSV字段错误（11项中1 error），均未冒充业务 Red。独立审查未导入测试 oracle，另作241项断言核对，目标12/12与完整规格712/712通过，详见[审查](reviews/s3-successful-completion-evidence-2026-12-10.md)。8组串行模型仅抽取成员、信任、租约与水位偏序，不是完整可执行历史。旧保护输入仅 Agent 协议追加§21，其原文前缀身份守恒；主代理108项既有源码/JSON合同/夹具/旧ADR/测试/依赖/trace/Docker SHA均保持原值。本轮不重复构建Docker、不安装依赖、不创建提交或资源。

主代理最终整合检查窗口为 UTC 2026-12-10T08:55:10.502439+00:00 至 08:55:12.126752+00:00：规格712/712、M0静态132项OK/1条预期warning/0失败、git diff --check均退出0；warning仍为39条未来计划测试路径未建立，不计实现。124份输入在检查期间稳定，108份既有保护文件全匹配，并读回核验测试原始输出摘要。命令、UTC、前后身份与原始输出见代码路径 docs/test-reports/evidence/s3-successful-completion-integration-2026-12-10- 的 spec/m0/diff.txt 与 metadata.json；M0计数是该metadata写入前的快照。本轮开始时已独立复跑单元768/768，之后业务源码未变，未将静态规格检查称业务TDD。此后仅追加本段执行记录；完整42条AC/trace及业务/生产验收状态不变。

### 7.30 2026-12-11 S3.14 验证权限与内容上下文独立复核

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 接续 [ADR-0031](adr/0031-verification-authority-and-witness-binding.md)。本轮先独立核对已修正的来源规则、producer原执行槽、当前接纳授权及提交未知恢复；原86例加35例来源后继和20例恢复，合计141例。开发只读检查与独立审查随后发现两处仍在当前模型内的漏检：required_fields采用另一实体政策仍pass；verify/persist可共同指向错误槽，而内容模型仍读取原槽并pass。

先在[计划](test-plans/s3-verification-authority-v1.md)澄清ADR既有对应实体和固定来源规则，再由测试独占fixture/新规格文件，22例对旧helper实际取得13项误接受失败、0 errors；开发随后仅修原content_outcome的实际槽绑定及循环前实体政策门禁。来源接纳、当前权限与给定内容结论保持分开，原141例预期不改。后增5例保护正交职责，最终27例加原141例共168个唯一ID；后5例未冒称逐例经历纠错前失败。一次Green证据初始路径误命名为red-expanded，重命名及实际exit0/时刻/字节均在[测试报告](test-reports/s3-verification-authority-final-2026-12-11.md)如实记录。

最终测试新目标5/5、原目标16/16、完整规格733/733通过；本轮先前已独立执行单元768/768，此后src未改。独立审查不导入被审测试oracle重建有限模型，168例、534项断言0失败，另独立目标21/21；原阻断及修正前通过历史均保留，见[独立审查](reviews/s3-verification-authority-2026-12-11.md)。五核心与执行输出身份在各自metadata中固定，主代理最终整合核验另记。

本轮只收口该有限M0逻辑规格核对，不称业务TDD、服务Ready或完整AC验收；ADR、业务src、wire/Schema/示例、依赖、Docker配置和完整trace均不变。42条完整AC/trace及7个实际运行上下文仍planned/not_run。下一实现切片先冻结一个受限纯内容函数的精确输入、不可变输出、错误与资源合同，再独立Ready、观察实际缺失行为Red后实现；实际来源验证根、真实字段政策、物理锁/CAS/MySQL并发/崩溃、HTTP恢复预算、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建及生产验收继续单列，草案未获业务批准。

主代理整合后并行实际执行完整规格733/733、M0静态149项OK/1条预期warning/0失败、Poetry锁All set!及git diff --check无输出，四项退出码0。UTC窗口2026-12-11T04:26:45.583618+00:00至04:26:47.004722+00:00，133份输入前后稳定；相对本轮保存的114项保护输入，仅本次授权fixture及规格helper变更，业务源码未变。warning仍为39条未来计划测试路径缺失，不能计为实现。读回核对6份测试/审查metadata及其原始输出摘要；当前最终五核心与测试及独审身份一致。原始命令、时刻、输出与前后身份见代码路径 docs/test-reports/evidence/s3-verification-authority-integration-2026-12-11- 的 spec/m0/poetry/diff.txt 与 metadata.json。149项计数是该metadata写入前的扫描快照；此后仅追加本段执行记录，无新链接或核心输入变更。独立测试报告SHA为982d51b890998e83faa87a32adf170c3056301332891c60eafa4d8891ffb5dfd，独审报告为f713b814ee2676ea0df08247e9b0e2adb1be4dc427f64370b1002da6b22c8e3e。未创建提交、安装依赖、运行Docker新构建或发布资源。

### 7.31 2026-12-11 S3.15 non_empty 给定内容纯层

本轮沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 将ADR-0031许可的后继内容裁决拆成单一non_empty纯函数，合同见 [ADR-0032](adr/0032-non-empty-content-assessment.md)。开发只写新ADR、有效Red后才写新模块；测试独占新计划/行为测试/报告；审查独占独立复核；主代理同步规范并维护获准的新源码保护基线。

测试与审查均确认精确原生输入、五个显式预算、payload出现次数计费、活动祖先环与普通别名、完整六阶段错误优先以及不可变脱敏结果可实现且可独立测试。主代理于UTC 2026-12-11T04:34:35.124700+00:00记录Ready，ADR SHA为72fdd80952f4fddbc10cdc0e6df54d741bb0409e9944c62bbbe4a6bf21a550aa；Python3.12.15及Poetry锁实测通过，目标模块当时不存在，见[Ready记录](test-reports/evidence/s3-non-empty-content-ready-2026-12-11.json)。Ready不表示已取得Red或服务就绪，后续执行另记。

该局部合同只适配给定Python值，不冻结生产wire/来源编码；passed不证明输入取得完整、平台来源/分页、当前信任、来源接纳、见证或任务成功。required_fields/count、真实来源根与受权适配、HTTP/MySQL事务/并发/崩溃、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建与生产验收保持后续门禁，完整42条AC/trace仍planned/not_run。

实际Red在UTC 2026-12-11T04:39:47.434320+00:00启动，30项测试因缺目标模块断言失败、0 errors；当时解释器/AST/JSON预检正常，14个既有src非缓存文件及冻结ADR/计划/测试前后稳定。主代理亲核后才授权开发新增唯一模块，其SHA为0ec0fd9129012d040f164230def4d2930bc4c440aae6f6f10499cd5ef39bf04e。独立目标30/30、单元798/798通过，测试源码及计划与Red身份一致；独立探针56项断言0失败并通过代码审查，详见[测试报告](test-reports/s3-non-empty-content-2026-12-11.md)和[独立审查](reviews/s3-non-empty-content-2026-12-11.md)。

首次完整规格733项中6项因新增源码精确集合失败；该库存失败不作为业务Red。主代理仅维护实际6处guard（终结确认guard未改），新successor清单追加模块SHA与精确路径，并更新已维护rejected/handoff guard的必要传递摘要；所有历史manifest、原始输出和其余旧摘要不改。独立审查逐字重建差分确认一致，维护证据见代码路径 docs/test-reports/evidence/s3-non-empty-content-inventory-maintenance-2026-12-11.json。相对本轮126份保护基线，仅上述6guard变化；既有业务src、旧ADR、协议/Schema/示例、依赖、Docker配置和trace均一致。

库存维护后独立最终完整规格733/733通过，UTC窗口2026-12-11T04:46:25.537418+00:00至04:46:27.069171+00:00；24项历史/冻结/guard/successor身份核验全部通过，执行输入前后稳定，见代码路径 docs/test-reports/evidence/s3-non-empty-content-test-final-2026-12-11.metadata.json。最终整合M0/锁/diff及证据核验另记；没有重复执行无新源码变化的已通过完整单元。

主代理最终整合检查窗口为UTC 2026-12-11T04:48:19.278386+00:00至2026-12-11T04:48:19.800191+00:00：M0静态160项OK/1条预期warning/0失败、Poetry锁All set!、git diff --check无输出，均exit0。warning仍为39条未来计划测试路径缺失，不计实现。191份输入前后稳定，重读4份测试/审查metadata并核验全部7份raw摘要；当前源/ADR/计划/目标测试与独立Green身份匹配。原始命令/UTC/输出/前后身份见代码路径 docs/test-reports/evidence/s3-non-empty-content-integration-2026-12-11- 的 m0/poetry/diff.txt 与 metadata.json；160项是该整合metadata生成前的扫描快照。测试报告SHA c42e669cefd7f5b81b91dc58efa003ac9a67ff93374244f7adc6301fae4508aa，独审SHA d97d51398b04de0dbac3ece41710122ad6ab973ffbf746180902b2d16cf07a25。此后仅追加本段执行记录，未改变行为或新增文档链接。

本切片按SDD→独立Ready→实际缺失行为Red→限定实现→独立Green/Review收口，只完成non_empty给定内容纯层；完整42条AC/trace、真实来源验证/服务/事务、业务UAT和生产验收未升级。未创建提交、安装依赖、运行Docker新构建、发布资源或触及恢复归档。

### 7.32 2026-12-11 S3.16 固定persist计数的给定内容纯层

本轮沿REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，将ADR-0031允许的内容重算继续拆为单p的persist_count_equals_source纯函数，精确合同见 [ADR-0033](adr/0033-persist-count-content-assessment.md)。源完整payload及双射先核对，新增适配先执行有界原生形状/原始整数限制，再内部重算原计数分解、逐步receipt覆盖及原输出，最后固定p/source/成员绑定；拒绝均不输出部分count或原始身份。合法零仍需完整原件和正revision/epoch，不借零行跳过门禁。

独立测试和审查均确认精确API/阶段oracle可表达且与ADR-0029/0031/0032及DSL一致，主代理在记录目标模块缺失及Python3.12.15/Poetry锁有效后冻结Ready，ADR SHA为46e812a208f3359b08df15c087bf7d451232c38a7b26e0e3a1d195ee7eceb8ba，见代码路径 docs/test-reports/evidence/s3-persist-count-content-ready-2026-12-11.json。Ready只允许测试先写并取得真实缺失行为Red，不表示业务批准或实现通过；后续执行另记。

该纯层只核对给定值，实际存储原件、R_p取得完整性、标准字段政策、来源接纳/当前信任、认证归属、原子见证/事件、HTTP/MySQL及并发/崩溃、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建和生产验收均仍后续门禁，42条完整AC/trace保持planned/not_run。

接续核验冻结ADR/计划/测试及原始38项缺模块Red身份一致后，开发仅新增persist_count.py（SHA-256为1ccb924010934464839103a448e61a58e55812c429d017484fdd825f743a912e）。独立目标38/38、单元836/836及86组独立审查断言通过；首次规格733项中6项新增源码集合失败原样保留。主代理仅维护6处guard，追加两份successor及必要传递摘要；旧清单、原15项非缓存源码、终结确认guard及trace保持原字节。维护脚本首次误假定handoff有计数断言而中断，修正并逐字校验后完成，过程记录为维护问题而非业务Red。独立最终规格733/733通过，执行与范围见[测试报告](test-reports/s3-persist-count-content-2026-12-11.md)及[独立审查](reviews/s3-persist-count-content-2026-12-11.md)。冻结ADR正文保留其Ready前历史状态，以本节和执行证据说明后继结果，不静默修改冻结输入。

最终独立审查无剩余局部阻断；主代理于UTC 2026-12-11T06:19:52.157082+00:00至06:19:52.852525+00:00完成整合：M0静态176项OK/1条预期warning/0失败、现有Poetry锁检查All set!、git diff --check无输出，全部exit0。warning仍为39条未来计划测试路径缺失。214份整合输入前后稳定，6份Red/Green/首次失败/最终规格及独立probe原始输出摘要读回匹配，最终测试冻结输入及新增模块身份匹配；见[整合metadata](test-reports/evidence/s3-persist-count-content-integration-final-2026-12-11.metadata.json)及[采集器](test-reports/evidence/s3-persist-count-content-integration-2026-12-11.py)。176为该metadata生成前的扫描快照。首次整合在M0通过后因PATH无poetry中断，改用已存在的绝对路径后完成；原M0输出保留，未把环境装配错误当行为Red。此后仅追加本段记录，不改变行为/合同/测试。完整AC、服务、业务UAT和生产验收状态不升级；未创建提交、安装依赖、运行Docker新构建、发布或触及恢复归档。

## S3.17 required_fields 给定标准内容纯层（2026-12-11）

按 [ADR-0034](adr/0034-required-fields-content-assessment.md) 推进。沿REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01规范先行；单数entity与固定D对齐，UTC/Z受限政策不裁决offset/IANA一致性，额外声明无规则拒绝，元数据完整扫描不替代鉴权。Ready/Red/Green/Review分别留证。完整42条AC/trace、服务/真实事务、商家UAT和生产验收继续planned/not_run，草案不标业务批准。

主代理已核对独立测试与审查Ready，冻结ADR SHA-256 fda168ced820b0ee519981d3a5f3100dd6b2bd2d7b3d9e4fc29de126f8c58d76、计划SHA-256 5c46c786b7cf697d96e15954a370b37e6dbf6ceb139440aa4a5a65b0dfe4a0c7；现有Python3.12/Poetry锁实测可用，冻结时目标模块/行为测试尚不存在。Ready见代码路径 docs/test-reports/evidence/s3-required-fields-content-ready-2026-12-11.json。现仅授权独立测试先写并运行实际缺失行为Red，未授权实现或完整服务；后继结果另记。

S3.17后继执行：独立续核59项冻结输入及37项实际缺模块Red后，主代理授权仅新增 required_fields.py；冻结ADR/计划/行为测试保持原字节。独立目标37/37、全单元873/873及214组风险探针通过。首次完整规格6项精确源码库存失败原样保留，主代理仅维护6处库存guard并追加两份successor及必要传递摘要，旧清单、原16项非缓存源码、终结确认guard与trace不改。独立最终规格733/733通过，实现审查见[测试报告](test-reports/s3-required-fields-content-2026-12-11.md)和[审查](reviews/s3-required-fields-content-2026-12-11.md)。冻结ADR保留其就绪前历史状态，本段及后继证据说明实际推进；不扩大UTC/Z业务字段纯层范围，完整AC/trace、真实来源/归属权限/事务、商家UAT和生产验收仍planned/not_run。

最终整合（2026-12-11）：独立实现审查无剩余局部阻断；M0静态195项OK、1条预期warning、0失败，现有Poetry锁检查All set!，git diff --check无输出，均exit0。warning为39条未来计划测试路径缺失。整合输入前后稳定，Red、首次Green（含库存失败）与最终Green共7份原始输出摘要读回匹配，最终60项测试输入身份一致；见[整合metadata](test-reports/evidence/s3-required-fields-content-integration-final-2026-12-11.metadata.json)与[采集器](test-reports/evidence/s3-required-fields-content-integration-2026-12-11.py)。195为该metadata生成前的扫描快照。只追加本段结果，不改变冻结合同/行为/测试；未安装依赖、运行Docker新构建、创建提交、发布、改用户配置或触及恢复归档。完整AC、服务、商家UAT和生产验收状态不升级。下一候选须先冻结实际原件取得与受权适配、可信来源根或见证绑定的精确合同，独立Ready后再TDD。

## S3.18 权威内容读取与受限适配边界（2026-12-11）

依据 [ADR-0035](adr/0035-authoritative-content-read-boundary.md)。继三类给定值纯层后，本轮先补实际原件取得的逻辑合同，明确固定D/目录/权威清单、分片及occurrence闭包、真零、无损类型与顺序、完整R_p及提交局部读集重核。独立审查与测试计划先行，冻结后才执行静态核对；真实读取器/格式/清单根与事务尚不Ready。 完整42条AC/trace保持planned/not_run，业务UAT/生产验收另列，草案不表示业务批准。

独立冻结后实际完成144个合成案例、22组串行顺序的目标8/8与完整规格741/741，独立风险探针58组通过。旧业务源码、已有测试、wire/Schema/示例、依赖与42条trace均保持原字节；本轮为有限M0逻辑核对，不称业务TDD。执行身份与范围见[测试报告](test-reports/s3-content-read-boundary-2026-12-11.md)及[独立审查](reviews/s3-content-read-boundary-2026-12-11.md)。下一实际读取切片仍须先明确存储/原件格式、清单发布验证依据、受权读取/映射实现及精确预算/恢复API，再独立Ready/TDD；真实来源、服务事务、业务UAT和生产验收不升级。

最终整合（2026-12-11）：M0静态扫描206项OK、1条预期warning、0失败；warning为39条未来计划测试路径缺失。现有Poetry锁检查All set!，git diff --check无输出，三项均exit0。整合输入前后稳定，四份冻结输入、独立测试原始输出与审查探针摘要已核对，见[整合metadata](test-reports/evidence/s3-content-read-boundary-integration-final-2026-12-11.metadata.json)。206为该metadata生成前的扫描快照；本段仅补录结果，冻结合同及检查保持原字节。本轮未新增业务源码，完整AC/trace、真实读取与服务事务、业务UAT及生产验收状态不升级。


## S3.19 给定原生快照无损对应纯层（2026-12-11）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，依据 [ADR-0036](adr/0036-native-content-correspondence.md) 收敛 ADR-0035 §4 中可独立实现的给定值对应检查。输入为两个 ADR-0032 原生快照及固定 source 和五项显式预算；分别完整验证后，核对 occurrence 清单和行序、完整 payload 类型/值、dict 插入顺序及有限 float 的 signed zero。封装键顺序不影响对应，合法空集可对应通过；拒绝只返回脱敏代码，不保留输入。

本轮先冻结精确 API、阶段/首错及预算合同，经独立测试与审查 Ready 后才写测试并实际观察缺失行为 Red，再授权唯一新模块实现。该纯层不读取原件、不证明来源/清单权威或实际全集，不取代必要元数据映射、权限/信任、真实存储与事务。开发、测试、审查写域分离；执行证据后续另记，完整42条AC/trace及服务、业务UAT、生产验收仍planned/not_run，草案不表示业务批准。


S3.19执行记录：冻结ADR SHA-256 64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5、计划7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048及28项行为测试后，独立实际缺模块Red为28 failures/0 errors，才授权唯一新模块。独立目标28/28、全单元901/901通过；首次规格回归6项精确库存失败已保留。主代理维护六处库存及两份新successor，首次最终回归另暴露遗漏的safety库存长度20→21，已单独补录该维护遗漏及失败，未改业务源码或冻结测试；最终规格与审查结果后续另记。见[测试报告](test-reports/s3-native-correspondence-2026-12-11.md)和[独立审查](reviews/s3-native-correspondence-2026-12-11.md)。完整42条AC/trace、实际原件读取/来源与受权适配、服务事务、业务UAT和生产验收状态不升级。


S3.19局部最终验证：独立最终完整规格741/741通过，目标28/28、全单元901/901与24组独立真实API风险探针通过。独立审查逆构六处库存维护均恢复原SHA，旧源码、旧manifest、wire/Schema/示例、依赖、trace及冻结ADR/计划/行为测试保持对应原字节；仅新增一个纯模块与受控库存变更。深6000及宽20k/200k实测仅为本机风险探针，不作生产容量或全局复杂度证明。给定值无损对应只完成ADR-0035的局部内容核对；实际原件/全部分片读取、权威发布/来源根、完整元数据映射和服务事务仍待独立Ready/TDD，完整AC/trace、业务UAT与生产验收不升级。

### 7.33 2026-12-12 S3.20 权威清单发布与完整枚举决策门禁

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，依据 [ADR-0037](adr/0037-authoritative-manifest-publication-and-closure.md) 将 ADR-0035 尚需平台/业务事实支撑的前置条件登记为 D1–D8。每项列明责任角色、裁定证据、依赖和下游阻塞能力，并在未裁定或证据不足时 fail closed；D6 保留 ADR-0031/0035 已冻结的幂等/冲突安全基线及原 key 有界只读恢复边界，D5 限于零成员路径。

本轮完成 ADR 门禁登记与独立规格/风险审查，不生成合成行为 oracle，不称业务 Red/Green 或服务 Ready。独立复核建议已整合：D6 的既有约束与未决持久化/授权事实分离，D8 明列数据保护/隐私治理角色，并增加 D 项依赖与具体阻塞范围。ADR-0037 未选择具体平台、凭据、格式、存储、资源默认或生产目标；不新增 src、wire、Schema、依赖或基础设施。REQ/AC/T 链路仅表示追踪关联，AC-DATA-002-01 对应的真实 MySQL/outbox 事务测试仍 planned/not_run。现有完整42条 AC/trace、真实来源读取/事务、Agent/浏览器、商家 UAT 和生产验收状态不升级。后续需相应责任角色提供决定和可核验证据，再更新精确规格并独立 Ready 后进入行为开发。


### 7.34 2026-12-12 S3.21 本地合成原件与受控清单内容源

主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-TEN-001、REQ-SEC-001、REQ-EXEC-001。按 [ADR-0038](adr/0038-local-synthetic-content-source.md) 细化本地 synthetic 内容包与独立 catalog 的技术决策；开发、测试、审查写范围分离，主代理同步需求、架构、领域、安全、验收与路线入口。后续验收范围见[计划](test-plans/s3-local-synthetic-content-source-v1.md)，现有回归与独立技术风险结论分别见[报告](test-reports/s3-local-synthetic-content-source-2026-12-12.md)及[审查](reviews/s3-local-synthetic-content-source-2026-12-12.md)。

本轮只收敛 M0 技术规格和未来验收设计，不创建包/目录、发布器/读取器、业务测试或 oracle；计划场景均 planned/not_run，不称业务 Red/Green。实现仍须冻结最小接口、外置当前授权/trust 夹具、故障注入、平台支持与访问/清理策略后独立 Ready。真实来源 D1–D8、MySQL/outbox 事务、SourceAdmission/见证、Agent/浏览器、商家 UAT 和生产验收继续单列；完整42条 AC/trace 不变，草案不表示业务批准。


S3.21最终整合：独立技术规格审查通过，R1–R5已在规格层收口，发布器/读取器实现Ready仍未开放。测试角色实际执行现有单元901/901、规格741/741；它们不含新读取行为，38组未来场景仍planned/not_run。主代理在UTC 2026-12-12T05:13:37.179610+00:00至05:13:37.399769+00:00执行M0静态228项OK、1条预期warning、0失败及git diff --check退出0；warning仍为39条未来计划测试路径缺失。12份整合文档在该窗口内身份稳定，69份既有源码/测试/契约/锁/trace及检查配置与本轮保护基线一致，新四文档无行尾空白/tab问题。原始输出与输入身份见[整合证据](test-reports/evidence/s3-local-synthetic-content-source-integration-2026-12-12.json)；228为该metadata生成前扫描快照。此后仅补录本段，不改变ADR/计划/报告/审查或业务行为；未安装依赖、创建基础设施或提交，完整AC/生产验收状态不升级。


### 7.35 S3.22 给定 synthetic JSONL 单行有界解码（2026-12-12）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，以 [ADR-0039](adr/0039-bounded-synthetic-row-decoding.md) 收敛 ADR-0038 有界解析的一个前置纯层：给定原生 bytes、固定 occurrence 与五项显式预算，解析单条 JSONL 并返回脱敏深冻结结果；copy_row 按需交付独立原生副本。只实现单行解码，不涉及文件、catalog、清单闭包、来源/权限/trust、恢复或服务事务。

开发独占 ADR/后续唯一模块，测试独占[计划](test-plans/s3-synthetic-row-v1.md)/新行为测试/[报告](test-reports/s3-synthetic-row-2026-12-12.md)，审查独占[风险审查](reviews/s3-synthetic-row-2026-12-12.md)，主代理整合。ADR SHA-256 6208613ab1f2d56794448695e729b03ea8d12db887e852330d90dea0c54fd112、计划86ccc1dda25300b549cb7d9b38b1dc29b6dc0eb5468fddf0959f579c61c7863e已在独立有限Ready后核对冻结。独立38项行为测试（SHA-256 52dddc4cdb162f273f7279a4e940cc114461c04fa1ab863e78664f914c67e566）已在UTC05:53:11.228708至05:53:11.301527观察真实Red：38 tests/38明确缺模块assertion failures/0 errors，exit1；[原始输出](test-reports/evidence/s3-synthetic-row-red-2026-12-12.txt) SHA-256 da0a0f2e6094e1fa6f41ddeefe80748fe9f7f7e6d9eac38dd7aae0742b44bc94，64输入身份前后一致。主代理与独审核验后仅授权新增synthetic_row.py；实现/Green结果另记。本层不开放ADR-0038完整读取器/发布器Ready，完整42条AC/trace、真实来源/事务、业务UAT和生产验收不升级。


S3.22 实现与独立回归已完成：38项测试先观察真实缺模块Red，唯一新增纯模块按冻结合同实现。初版 c52f 已通过目标38/38、单元939/939；规格首次6项源码库存失败在最小清单维护后741/741通过。开发与独审随后发现整数累积先加ASCII偏移再减48不满足临时最多+4bit的精确资源义务，主代理仅授权先计算digit再乘加的两行微修；源码最终SHA-256 bb53df3f13a8bb617b342378d5709ba035913100071e3cfa56ed9efdc96effbe。冻结ADR/计划/38项测试未变，修后再次独立目标38/38、单元939/939通过；6项旧hash失败亦完整保留，经只更新源身份/必要传递摘要与另存v2 successor后，最终规格741/741通过。最终[Green2](test-reports/evidence/s3-synthetic-row-green2-2026-12-12.json)和[规格复验](test-reports/evidence/s3-synthetic-row-final2-2026-12-12.json)分别留存原始输出、精确命令/UTC/exit和前后输入身份；没有覆盖原失败或初版通过证据。


最终独立实现审查无当前阻断：原审查角色因会话轮数上限中断后，由接替审查角色重新逐读最终源码、冻结ADR/计划/测试，独立实际重跑42项关键公开API探针并绑定bb53最终身份；深6000、6001位整数、surrogate/首错及number delimiter通过。探针原始输出与精确命令/UTC/身份见[独审证据](test-reports/evidence/s3-synthetic-row-review-probes-2026-12-12.json)，风险结论见[审查报告](reviews/s3-synthetic-row-2026-12-12.md)。6份旧guard仅库存/计数/路径维护，可逐字逆构原保护基线；109项保护中其余103项原字节未变，v2 successor仅当前源与必要传递摘要/修订记录，历史manifest和两轮失败均保留。前审查角色另报500组合与宽树内存检查，仅作为历史补充观察，不冒称最终角色持久执行证据。

下一节点仍是ADR-0038发布器/读取器的精确最小接口、当前授权/trust夹具、故障注入及本地访问/清理策略的独立Ready；本纯层成功不能证明文件取得前I/O预算、整包共享预算、catalog不可覆盖原子可见、清单闭包、真零、来源或事务。完整42条AC/trace保持planned/not_run。


S3.22最终整合：UTC2026-12-12T06:39:00.372796+00:00至06:39:00.671064+00:00，主代理实际执行M0静态239项OK、1条预期warning、0失败，git diff --check退出0。warning仍为39条未来计划测试路径缺失；239为创建本次整合metadata前的扫描快照。133项输入在该窗口身份稳定；109项原保护中103项逐字不变，6项仅获授权库存维护且逆构逐字匹配原基线；ADR/计划/38项测试和最终源码身份均核验相符。原始输出、命令、UTC和完整身份见[整合证据](test-reports/evidence/s3-synthetic-row-integration-2026-12-12.json)（metadata SHA-256 04ec8e6c21eac4a9c5c0fdef6d5fab05c9f13cc9311f29eefa48398013de46b4）。此后只补录本段，未更改冻结合同、测试或源码，未新增依赖、基础设施、提交或发布；本地纯层目标与生产验收分别记录。


### 7.36 S3.23 本地 synthetic 来源运行接口与能力门禁（2026-12-12）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，按 [ADR-0040](adr/0040-synthetic-source-runtime-contract.md) 将ADR-0038发布器/读取器的下一Ready输入落实为精确运行合同：固定输出定位、独立当前操作授权与证据信任、受保护发布生效点、文件安全定位、共享I/O与payload预算、时间检查、稳定性核验及原key只读恢复。开发独占ADR，测试独占[计划](test-plans/s3-synthetic-source-runtime-v1.md)/[测试记录](test-reports/s3-synthetic-source-runtime-2026-12-12.md)/受限探针，审查独占[风险审查](reviews/s3-synthetic-source-runtime-2026-12-12.md)，主代理同步主文档与112项原输入保护审计。

本节点先完成技术合同和本机能力实测，不提前写src、改0038/0039或冻结行为测试。新业务场景仍planned/not_run；既有回归和平台原语探针不得冒称完整读取/发布Red/Green。共享node/text与逐解析步时间需要ADR-0039的未来内部接缝，不以逐行独立policy或完整树后计数替代；任何涉及既有纯层的后续改动仍须另行限定Ready与测试。技术规格通过、具体平台支持、局部实现Ready和完整42条AC/生产验收分别记录。

S3.23技术合同与独立计划已收口：开发、测试和独审读回一致，30组未来行为场景仍planned/not_run。平台仅保留13项本机原语观察；shell包装失败、socket PermissionError和补充项未执行均单列。单元939/939通过；首轮规格2项缺链失败已保留，计划/报告落盘后复验741/741。112项保护输入未变。下一节点为合格独立发布夹具、当次目标根能力绑定及共享ledger/逐步时间oracle，完成局部Ready后再实际Red与实现。完整AC、业务UAT和生产验收不升级。

S3.23最终整合：UTC2026-12-12T07:48:07.631322+00:00至07:48:09.913995+00:00，规格741/741、M0静态243 OK/1预期warning/0失败、git diff --check均exit0；warning仍为39条未来测试路径缺失。119项整合输入在执行窗口稳定，112项保护输入逐字未变；既有单元939/939结果独立保留。原始输出与精确命令/身份见[整合证据](test-reports/evidence/s3-synthetic-source-runtime-integration-final-2026-12-12.json)。243为该metadata创建前扫描快照，此后仅补录结果及报告中断操作者措辞，不更改合同、计划或业务行为。


### 7.37 S3.24 私有共享行预算与可中断微步（2026-12-12）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，以 [ADR-0041](adr/0041-shared-synthetic-row-core.md) 收敛私有跨行node/text账本与可中断解析微步前置层。保持ADR-0039公开API、原生映射和既有38项测试；只授权改造synthetic_row.py，不新增runtime、callback或时钟。step-only截止不能替代ADR-0040 RT-17/18真实时间验收，完整reader Ready仍待合格独立发布夹具、当次目标根能力和实际clock接缝。

开发、测试与审查分别独占ADR/唯一源码、新行为测试与[计划](test-plans/s3-synthetic-row-shared-v1.md)/[报告](test-reports/s3-synthetic-row-shared-2026-12-12.md)、[独审](reviews/s3-synthetic-row-shared-2026-12-12.md)，主代理整合。原审查角色达到会话轮数上限后由接替角色重新读回冻结输入，未重开接口或削减门禁。局部Ready绑定ADR a3d483047568818ebfcd6b53c81be9689525fd73146ca26eb550ef09e28291d5、计划61f2e92bcd8c3aa85b87947a9ffa514e0f62759cd6d87d3c474f43cd00d16716；Ready不是业务批准。

独立35项新测试SHA-256 6ef274f0202734ee9fa0a57343a8f1ef5abe164992f3b18f9d188bf8553b3ebe，在UTC2026-12-12T08:37:46.918843+00:00至08:37:47.008389+00:00观察实际Red：35 tests/35明确缺_RowLedger私有API断言失败/0 errors，原模块正常导入。原始输出与精确命令、前后9项身份见[Red证据](test-reports/evidence/s3-synthetic-row-shared-testing-red-01-2026-12-12.json)。主代理与接替独审分别核验，106项原保护输入未变后才授权唯一源码实现，见[实现授权记录](test-reports/evidence/s3-synthetic-row-shared-integration-implementation-authorization-2026-12-12.json)。实现/Green和保护清单维护结果后续另记，完整42条AC/trace、真实来源、业务UAT与生产验收不升级。


S3.24局部收口（2026-12-12）：宽容器冻结的无中断重复扫描已在源码dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae消除；冻结ADR/计划/35项新测试与38项旧测试保持原字节。独立续测新35/35、兼容38/38、全单元974/974通过；微修后首次规格6项旧摘要失败完整保留，仅维护六处guard并新建两份v2 successor后，独立规格741/741通过。106项原保护中99项未变，变更仅唯一源码及六处guard；独审逐字逆构六处guard回原基线、核验旧manifest及最终probe02，并补查宽1000子容器定点中断，未发现剩余局部阻断。详见[测试报告](test-reports/s3-synthetic-row-shared-2026-12-12.md)、[开发续核](test-reports/s3-synthetic-row-shared-development-continuation-2026-12-12.md)及[独审](reviews/s3-synthetic-row-shared-2026-12-12.md)。

下一候选按ADR-0040先收敛合格独立发布夹具、当次目标根能力绑定和真实clock/整包预算oracle，再核定单次reader的独立Ready；本轮不开放reader实现，不把确定性step中断计为RT-17/18时间验收。完整42条AC/trace、真实来源与事务、商家UAT和生产验收仍planned/not_run；草案不表示业务批准。

最终整合：UTC2026-12-12T09:24:47.138036+00:00至09:24:47.402327+00:00，M0静态276项OK、1条预期warning、0失败，git diff --check退出0；177项整合输入窗口内稳定，四组独立续测raw/metadata摘要及最终源码身份已读回匹配。warning为39条未来测试路径缺失，276为生成本次metadata前的快照。首次整合静态已通过，diff发现本轮追加文档的两处EOF空行，已仅移除多余空行并保留首失败输出，再使用新runner/metadata复验。命令、UTC、退出码、原输出及输入身份见[最终整合证据](test-reports/evidence/s3-synthetic-row-shared-continuation-integration-final-2026-12-12.json)。此后仅补录本段，不修改冻结合同、源码或测试；未安装依赖、创建基础设施、提交或发布。

### 7.38 S3.25 独立人工夹具与当次根能力准备（2026-12-12）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，按 [ADR-0042](adr/0042-independent-synthetic-fixture-publication.md) 与[计划](test-plans/s3-independent-synthetic-fixture-v1.md) 准备独立人工字节、有限原语和当次拥有根证据。开发/测试/审查写域分离，主代理保护114项原源码、测试、ADR、契约、依赖锁与trace。新[报告](test-reports/s3-independent-synthetic-fixture-2026-12-12.md)及[独审](reviews/s3-independent-synthetic-fixture-2026-12-12.md)分列准备检查与未执行业务能力；同runtime/control资格门、真实时间与reader Ready仍未满足，完整AC与生产验收不升级。

S3.25实际执行与独审已完成：冻结ADR 702cb4c1、计划e745c681、蓝图3b884e8及脚本5821e5后，UTC10:48:56.180616至10:48:56.204881一次准备执行exit0。两根各9项共18项有限原语通过；非零/真零两包字节、hash、三方闭包与有序原生值相符，四事件严格包先catalog后；finally清理removed、0登记遗留、父根不存在。随后现有规格741/741通过，未重复unit，未产生业务Red/Green。独审核对68项与主代理114项原保护输入全部逐字不变，未维护guard；[报告](test-reports/s3-independent-synthetic-fixture-2026-12-12.md)与[独审](reviews/s3-independent-synthetic-fixture-2026-12-12.md)保存原输出、实际身份和局部结论。

下一候选为真实runtime/control生命周期和受保护发布接缝的精确独立Ready：未来工厂新建两空根、重测当次能力，独立fixture发布器在同活runtime同control门核当前主体/scope/revision/三trust后完成发布；真实clock、共享预算及故障oracle仍须冻结。当前prepared根已销毁，不能移用能力证据；完整42条AC/trace、真实来源/事务、商家UAT和生产验收均不升级。

### 7.39 M0 三项专用静态检查补齐（2026-12-13）

沿 REQ-WF-001/REQ-EXEC-001/REQ-OPS-001 各自的 M0 AC/T，按 [ADR-0043](adr/0043-m0-baseline-acceptance-and-m1-entry.md) 和[冻结计划](test-plans/m0-baseline-acceptance-v1.md) 补齐三个原计划规格测试。开发独占 ADR，测试独占新测试/计划/报告，独审独占语义和风险评审，主代理同步质量/验收/进度入口。质量文档明确候选容量、72 小时长稳和至少 7 天 UAT 窗口为 proposed，资源安全上限及正确性不变量仍为硬约束。

独立静态目标18/18、单元974/974、规格759/759通过；M0 检查288项OK、1条预期warning、0失败，warning对应36条未来计划测试路径缺失（此前39条）。新测试是既有规范刻画，不新增业务实现，不制造或补称业务 Red。独审逐项核对需求/DSL、取消、未知、终态、恢复与生产目标；内存中同时变异两份迁移表的未知源态、未知目标态、uncertain重排和终态回到执行态四类错误均被真实断言拒绝，未修改仓库材料。执行命令、UTC、输出与身份见[测试报告](test-reports/m0-baseline-acceptance-2026-12-13.md)和[独审](reviews/m0-baseline-acceptance-2026-12-13.md)。

本轮保留追踪矩阵、全部业务源码、旧测试、工具、契约和依赖原字节；42行planned/not_run不表示本轮静态检查未执行，实际结果单列。三个 M0 AC 的最终签核及受控追踪迁移仍待下一限定变更，M0 不据此自动退出。后续 M1 候选按受控页面隔离、有界订单采集/映射、真实 MySQL 摄取与 CLI 整合拆片；首片先冻结精确接口、网络/会话/分页判据、故障预期及实际工具兼容和清理策略，再独立 Ready/TDD。完整 synthetic reader、真实来源 D1–D8 和未来生产决策按适用切片门禁推进，不能扩成所有 M0 收口的前置；商家 UAT 与生产验收状态不升级。

最终整合补记：独立测试补齐首轮漏记的八份直接读取规范后，以新 final-01 证据保留复验，84项输入前后稳定，目标18/18、单元974/974、规格759/759，静态289 OK/1预期warning/0失败；独审读回全部84项当前身份及六份新输出摘要一致，69项原保护未变，限定范围无剩余阻断。主代理在入口同步及报告落盘后执行 `.venv/bin/python -B tools/check_m0.py`：290 OK、1预期warning、0失败，1366个相对链接存在；`git diff --check`退出0，七份新ADR/计划/报告/独审/测试文件无行尾空白。静态计数随证据JSON新增变化，不是新增业务覆盖或阶段完成百分比；原288与289快照均保留。此后仅补录本段，不修改冻结规范、测试或业务行为。
