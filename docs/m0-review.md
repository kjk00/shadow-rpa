# M0 一致性审查记录

版本：v0.1<br>
审查日期：2026-12-01<br>
审查阶段：M0 规范基线
审查结论：**未通过 M0 放行；当前仅为规范草案基线**。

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

## 2. 当前通过项

以下项目在本次只读检查中通过，或已达到可继续细化的规范准备状态：

1. docs/01-requirements.md 中的 23 个需求 ID 均出现在 docs/traceability.csv，没有发现需求缺失或额外的追踪 ID。
2. 测试验收规范中的 42 个 AC 场景与追踪矩阵中的 42 个 acceptance_id 一一对应。
3. 追踪矩阵的所有记录均明确标记为 status=planned、evidence=not_run，没有把计划测试伪装成已执行证据。
4. 任务状态在架构、领域数据、验收和运维文件中基本统一为 queued、leased、running、waiting_human、cancel_requested、succeeded、failed、cancelled、uncertain；uncertain 的禁止盲目重排和授权调和语义已被多处明确。
5. 租户边界、Agent 与控制面的职责边界、租约和 fencing、幂等、outbox、敏感数据处理、人工验证和未知外部结果等安全原则已在规范中明确提出。
6. README、路线和验收规范均明确说明当前没有新系统业务实现、测试结果、真实平台验收或生产批准。

这些通过项仅证明文档结构和声明边界具备一定完整性，不代表 M0 已完成，也不代表任何运行能力已经实现。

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

以下决策仍保持章程中的开放状态，不能用默认值或开发环境事实替代：

| 决策 | 当前状态 | 对阶段的影响 |
|---|---|---|
| DEC-001 | 首个真实平台、授权商家店铺和选择器尚未提供 | 阻断该平台的 M1 真实验收；不阻断核心模型和受控站点设计 |
| DEC-002 | 租户、店铺、任务量、并发、数据量和网络条件未知 | 阻断 M2 容量承诺和目标冻结；M0 只能定义测量口径 |
| DEC-003 | 服务端按 Linux 设计，当前开发环境为 macOS | 生产部署前需确认主机、云、区域和网络策略 |
| DEC-004 | Agent 目标包含 macOS、Windows、Linux，但 OS/芯片支持矩阵未冻结 | 阻断 M3 构建范围和 M4 安装验收声明 |
| DEC-005 | 当前采用共享数据库上的逻辑租户隔离 | M2 数据部署方案冻结前需确认是否需要强隔离或专有部署 |
| DEC-006 | 首批范围为授权商家只读采集，未授权业务写操作 | 新增外部写操作前必须补充需求、授权、幂等和安全验收 |
| DEC-007 | 数据地区、个人信息保留期、企业 SSO、生产 SLO/RPO/RTO 未确定 | 阻断生产门禁和容量/恢复承诺；不得以开发默认值替代 |

## 5. 未执行测试和证据边界

本次没有运行新系统业务测试、契约测试、数据库测试、浏览器测试、故障注入、性能测试、安装测试、真实平台 UAT 或恢复演练。追踪矩阵中的 42 个计划测试路径当前均不存在，全部保持 not_run。

可支持的结论仅限于本次文档静态检查：需求与追踪映射完整、部分状态语义和安全边界在文字层面一致，以及缺失引用和开放决策已被识别。静态检查不能证明 API、Schema、DSL 解释器、租约、数据库、Agent、浏览器适配器或生产运维能力已经存在。

旧归档中的历史测试不属于新系统验收证据，也未被用于本审查结论。

## 6. M0 放行边界和后续动作

复核后按 `docs/07-test-and-acceptance.md`、`docs/08-delivery-roadmap.md` 和 ADR-0003 统一阶段边界：M0 完成规范与契约的一致性及静态检查，不要求创建测试站点、安装依赖、取得 Red 证据、生成锁文件或实现业务行为。上述 Red、运行时/依赖兼容验证及锁文件属于 M1 首个实现切片的 Ready 门禁，必须先有行为测试并观察到由缺失行为导致的失败，再开始实现。

M0 放行前仍需完成并留存以下证据：

1. OpenAPI、工作流 JSON Schema、示例及 Agent 协议的路径、字段、错误与状态语义一致；外部平台引用和未验证内容明确标注。
2. 运行文档链接、JSON/契约基本结构、Schema 示例边界、状态与需求/验收追踪静态检查，保存结果及未覆盖项；静态检查不等于完整 JSON Schema 验证或运行行为证明。
3. 定义首个本地受控 fixture、固定合成样本、预期结果和禁止外联边界；M0 只需规格，不创建站点或基础设施。真实商家平台、账号授权和后台 UAT 单独处理。
4. 记录所有开放决策影响的里程碑和责任；DEC-001 阻断对应真实商家验收，但不阻断本地核心切片设计与实现。容量、部署、OS 支持和生产目标仍在其规定阶段冻结，不得猜定。

本记录不代表业务负责人批准需求、独立审查通过、真实 UAT 签收或生产放行。M0 静态规格放行也不表示 M1 行为已实现或通过。

## 7. 补充复核

在本记录初稿后，已补齐并校验以下 M0 机器契约：

- `docs/contracts/openapi.json`：OpenAPI 3.1 JSON，服务基路径为 `/api/v1`，Agent 资源统一使用 `/agents/...`；已通过 JSON 解析和组件 `$ref` 完整性检查。
- `docs/contracts/workflow.schema.json`：JSON Schema Draft 2020-12，固定 DSL `1.0`、有界执行和只读白名单动作。
- `docs/contracts/examples/collection.workflow.json`：虚构 `demo-commerce` 订单采集示例；已通过 JSON 解析及自定义结构/边界/引用校验。
- 已将 Agent 协议中的示例路径统一为 `/api/v1/agents/...`，并消除 `agent`/`agents` 混用。
- 文档相对链接复核结果：未发现缺失目标。

上述补充复核只关闭了契约文件和引用缺失问题；42 个计划测试仍为 `planned/not_run`，无业务实现、依赖锁、真实平台授权或运行证据。因此 M0 仍未放行。

### 7.1 2026-12-02 静态复核补记

静态断言也检查 workflow DSL 根、步骤和动作配置对象拒绝未声明字段，以约束 loopback 开关不能从 DSL 注入；这不是完整 JSON Schema 验证。

适配器与发行配置目前没有独立机器可读 schema/validator；其拒绝行为仍是 M1 的待实现、待运行负向验收项。

针对 loopback 安全边界复核项，fixture 现明确普通及生产策略须在 DNS/连接前拒绝 IPv4 127.0.0.1 和 IPv6 ::1，并规定 DSL、适配器配置、发行配置尝试启用例外时在执行前拒绝。静态测试绑定这两个负向用例及 DSL Schema 中不存在 allow_loopback 字段；这仅验证规格一致性，M1 仍须提供运行时网络隔离证据。

为闭合本记录提出的后续规范项，补充明确了 M0 与 M1 的阶段边界：M0 做规范、契约与静态检查；受控站点实现、行为测试 Red、运行时/依赖兼容验证、锁文件和业务实现均属于 M1。M1 本地受控浏览器场景现定义为仅测试 harness 可用的 loopback fixture，安全规范明确禁止将该测试例外带入 DSL、发行包和生产策略。固定订单、来源字段/UTC 规范值、两页分布、首次写入与新批次重复采集计数、错误案例、网络边界及覆盖范围保存在 `docs/test-fixtures/controlled-browser-v1.json`；该文件是测试规格，不是已实现站点或测试数据运行证据。Agent 协议中的制品授权与确认端点已与 OpenAPI 相对 `/api/v1` 的路径一致。

本次执行的静态检查：

- `python3 tools/check_m0.py`：11 项 OK、1 条预期警告、0 项失败。警告为 42 个未来业务测试路径尚不存在。
- `python3 -m unittest discover -s tests/spec -v`：8 项规格静态测试通过，覆盖 Markdown 相对链接、JSON 解析、OpenAPI 158 个本地/相对引用、Agent 路径交叉检查、示例边界、追踪映射和受控 fixture 的固定值/字段/计数一致性。
- 使用 Python JSON 解析器检查 OpenAPI、工作流 Schema、工作流示例和本地 fixture：均可解析。

这些结果是文档和规格自检证据，不能证明 JSON Schema Draft 2020-12 元模式有效或示例已由完整 JSON Schema 验证。本次环境没有可用的 JSON Schema 验证器，未安装依赖；补充该验证时应记录实际工具与版本。也未运行任何业务、浏览器、数据库、网络隔离、故障、性能、安装或真实 UAT 测试。42 条业务验收追踪仍全部 `planned/not_run`。因此，本次修复关闭了阶段分界、Agent 路径和本地 fixture 规格一致性问题，但不代表 M0 用户/业务批准、M1 就绪、行为验收或生产放行。
