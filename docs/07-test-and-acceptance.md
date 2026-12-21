# 测试与验收规范

版本：0.1（SDD 草案）<br>
日期：2026-12-01<br>
阶段：M0 规格制定；本文件规定未来实施与验收，不代表测试已经执行。

2026-12-16 续轮范围：按 [ADR-0053](adr/0053-cli-defensive-result-boundaries.md) 对既有 CLI 合同增加 D01–D16 独立防御测试，覆盖结果类型、清理一次/失败优先、深 JSON 局部拒绝、无凭据读取和无数据库调用。计划、实际 Red/Green、回归与未运行项分别见[计划](test-plans/cli-result-boundary-v1.md)、[测试报告](test-reports/continuation-testing-2026-12-16.md)及[独审](reviews/continuation-quality-2026-12-16.md)；人工 DTO 与端口替身不计真实浏览器/MySQL 验收，完整 trace 状态不升级。

2026-12-21 当前状态：仓库活动里程碑为 M0。M0 三项静态 AC 已有工程技术签核；追踪表另有39项业务 AC 为 `planned/not_run`，其中14项 M1 AC 全部未验收。M1 本地合成子切片和 synthetic source 技术链的局部 Green 不构成完整 AC 验收。完整 M1 验收准入缺口包括责任人任命、真实平台授权与样本、完整验收口径及 B11 注入范围、数据地域和个人信息规则；详见[准入缺口报告](test-reports/m1-full-acceptance-entry-gap-2026-12-21.md)及[独立核验](reviews/m1-full-acceptance-entry-gap-2026-12-21.md)。追踪状态和完整 AC 通过判据未因本状态说明改变。

## 1. 范围与事实边界

本规范适用于企业级电商自动化重建项目，覆盖需求、执行内核、控制与调度、Qt 客户端、平台适配和生产发行。需求以 `01-requirements.md` 为准，追踪表为 [`traceability.csv`](traceability.csv)。每个需求、验收场景和测试分别使用稳定的 `REQ-*`、`AC-*`、`T-*` 标识。

M0 交付范围是规格与只读文档/契约静态检查，不以安装依赖或业务实现作为 M0 放行证明。2026-12-03 仓库已有 S1.1 订单与 S1.2 商品局部实现和行为测试；实际证据分别在 [订单计划](test-plans/s1-canonical-data-v1.md) 与 [商品执行记录](test-reports/s1-products-2026-12-03.md) 单列，不等于整个 M1 Ready/完成或业务批准。追踪表中的 `planned_test_path` 是计划位置，不表示所有文件已经存在；当前其余39项业务 AC 仍为 `status=planned`、`evidence=not_run`。M0 可执行文档与追踪检查，以及 JSON 解析、引用解析和明确列出的静态结构/边界检查；这些检查不执行完整 JSON Schema Draft 2020-12 元模式或实例验证。

旧实现位于 `.legacy/pre-rebuild/`，作为只读参考。历史 51 项测试反映旧版本配置、扫码控制与模拟任务行为，不能证明新系统实现、真实 Chromium、真实商家适配、企业隔离或生产可靠性，也不能证明新开发遵循了 TDD。新项目不得通过运行归档测试来获得新里程碑的放行资格。

2026-12-16 当前状态：M1 本地合成闭环的四个依赖子切片已按各自冻结规格完成行为 Red、实现 Green 与独立复核：浏览器边界 v1+v2、有界采集与标准映射、控制面 MySQL 摄取、无界面 CLI 组合根。最后一项按 [ADR-0052](adr/0052-m1-cli-composition-and-ingestion-entry-contract.md) r2 冻结合同实现，C01–C16 主机 32/32、E01–E16 隔离容器 16/16、Docker checks Unit 1015 / Spec 764 / M0 `ok=195 warnings=1 failures=0` 全绿，独立复核原始 B=1/R=2/N=2 处置后为 B=0/R=0/N=1；见[实现与 Green 报告](test-reports/m1-cli-composition-implementation-2026-12-16.md)。这些仅接受局部合成子集实现 Green；完整 AC-CLI-001-01、AC-DATA-001-01、AC-ADP-001-01、B11、完整 M1 与生产验收仍 `planned/not_run`，trace 仍 3 passed + 39 planned，宿主 `poetry check --lock` 记 `not_run`（容器 builder 等价步骤随 build 成功）。未创建 commit。下文 2026-12-15 段保留为历史快照：

2026-12-15 历史状态（保留）：依据 [ADR-0043](adr/0043-m0-baseline-acceptance-and-m1-entry.md) 与 [ADR-0044 第5节](adr/0044-m0-trace-migration-and-technical-exit.md#5-2026-12-14-最终整合复核规则)，REQ-WF-001 / AC-WF-001-00、REQ-EXEC-001 / AC-EXEC-001-00、REQ-OPS-001 / AC-OPS-001-00 三项 M0 静态验收在追踪表中为 `passed`，证据均指向[技术退出整合报告](test-reports/m0-technical-exit-2026-12-13.md)；其余39项业务验收仍为 `planned/not_run`。主代理已于 2026-12-15 在该报告末节完成本轮限定范围的 M0 工程技术签核，M0 技术收口完成并进入 M1 首个切片准备；仓库当前 M0 配置保留，M1 候选仍未 Ready，需求草案尚未获业务批准。M1 首切片环境就绪探测见[环境报告](test-reports/m1-browser-environment-readiness-2026-12-15.md)，结论为 blocked/not Ready；同日按 [ADR-0046](adr/0046-m1-browser-dependency-and-sandbox-decision.md) 在可选 `agent` 组固定 `playwright==1.66.0` 并安装项目本地 Chromium 1259，但默认 Chromium sandbox 在工具沙箱与宿主复核中均被拒绝，按决策不以 `--no-sandbox` 绕过，切片保持 blocked/not Ready。实现合同 [ADR-0045](adr/0045-m1-browser-boundary-contract.md) 经 r1–r4 独立审查修订、r5 独立复审无阻断后于 2026-12-15 冻结（仅冻结合同文本）。随后 [ADR-0047](adr/0047-m1-browser-isolated-environment.md) 在 Docker Desktop Linux 隔离容器中完成默认 Chromium sandbox 与全通道网络隔离实测（探针 14 项全通过、DNS 0 包、禁止 loopback 端口 0 请求），独立复核 0 阻断后环境进入 Ready（仅允许行为测试与 Red 观察）；已按 ADR-0045 §9 编写 B01–B15 行为测试 46 项并观察到缺失目标模块的有效 Red（[证据](test-reports/evidence/m1-browser-boundary-red-2026-12-15.txt)），[ADR-0048](adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md) 与 [fixture v2](test-fixtures/controlled-browser-v2.json) 已补充部分覆盖子项的固定触发页面、观测合同与故障注入接缝。实现尚未开始，M1 首切片未通过，B01–B15 不宣称通过，完整业务 AC/trace 仍 3 passed / 39 planned/not_run。下文各历史切片中“完整42条 AC/trace 仍 planned/not_run”等陈述及检查数字，均保留为各自记录时点、三行迁移前的历史快照，不表示当前追踪状态。

## 2. 测试设计与追踪规则

S3.21 按 [ADR-0038](adr/0038-local-synthetic-content-source.md) 与[独立测试计划](test-plans/s3-local-synthetic-content-source-v1.md) 核对本地合成源规格。后续行为验收须使用受控发布器及独立 catalog、真实本地文件和逐项显式预算，覆盖格式/数值无损、完整文件与 occurrence 闭包、真零/假零、授权与信任撤销、路径/特殊文件、稳定性、冲突及原 key 恢复。本轮仅执行现有回归与文档检查，计划案例不计已运行；实现须另经最小接口/夹具/故障注入 Ready 和实际缺失行为 Red，完整42条 AC/trace 仍 planned/not_run。

S3.16 按 [ADR-0033](adr/0033-persist-count-content-assessment.md) 独立冻结单p计数纯层后，先写有效缺失API Red再实现。必须核对实际全行payload而非自报count、零行与非空检查分离、固定引用/成员错绑、receipt分解/重复/遗漏/等量异成员、输出原和、严格类型/no-hook、显式预算边界及多错优先级；完整服务/事务/UAT与42条完整AC/trace继续planned/not_run。

S3.15 按 [ADR-0032](adr/0032-non-empty-content-assessment.md) 单独验证给定rows的non_empty纯函数。测试先核对严格形状、完整尾部、五预算精确计费与优先级、别名/环、occurrence与固定引用，再断言非空；还须覆盖恶意子类/键无hook执行、输入不变和不可变脱敏结果。合同独立Ready之后观察缺失模块/API实际Red，再实现及独立Green；该局部行为证据不升级完整AC/trace或真实来源验证资格。

S3.14 按 [ADR-0031](adr/0031-verification-authority-and-witness-binding.md) 和[计划](test-plans/s3-verification-authority-v1.md) 核对验证权限、来源接纳、实际内容关系与候选/唯一成功事件绑定。测试必须区分内容检查通过和来源证据合格，检查未绑定候选、整批拒绝/回滚、撤销及原 key 恢复；字段政策实体须匹配固定检查上下文，内容读取槽须匹配固定 verify 引用，即使空行集也不能绕过政策资格。缺接纳或权限撤销与给定值内容结论分别裁决。合成角色登记与串行模型不证明实际来源验证根、防伪或数据库并发。本轮为 M0 静态规格核对，不称业务 Red/Green，完整42条 AC/trace 与生产验收状态不变。

S3.13 按 [ADR-0030](adr/0030-successful-completion-evidence.md) 与[测试计划](test-plans/s3-successful-completion-evidence-v1.md) 独立核对成功证据读集、固定步骤/verify 全集、receipt 与 occurrence 精确集合、真实零/无 persist、两类撤销、取消观察、提交先后和原 key 恢复。合成符号仅表达服务已独立验证事实的目标约束，静态检查不称业务 Red/Green，也不证明来源验证器或真实并发；完整42条 AC/trace、HTTP/MySQL、Agent/商家 UAT 与生产验收保持 planned/not_run。

S3.11 按 [ADR-0028](adr/0028-origin-context-grant.md) 独立核对输入登记证据、不可变来源与可变信任/授权代次、签发幂等、共享别名关闭/撤销、非 bearer 绑定、新批当前执行门禁与旧批复用、原 key 历史响应、提交时撤销及回滚/未知恢复。核对撤销前后两种符号顺序，保留已提交 receipt，区分写权限失效与证据信任失效。静态案例不证明来源验证器、平台真实性、真实并发、HTTP 或数据库事务；完整42条 AC/trace 仍 planned/not_run，不称业务 Red/Green。

S3.12 按 [ADR-0029](adr/0029-persist-member-coverage.md)、[测试计划](test-plans/s3-persist-member-coverage-v1.md) 和[固定夹具](test-fixtures/s3-persist-member-coverage-v1.json) 独立核对 `assess_persist_coverage` 的严格输入形状、预算优先级、身份去重、登记/来源绑定、计数分解、occurrence 精确覆盖和逐步输出全集。2026-12-10 修正测试 oracle 后观察 25 项真实缺失 API Red；实现后的 Green/Review 只证明该纯层子范围，不证明来源验证、鉴权、租约、HTTP、MySQL、完整 verify/complete、外部 exactly-once 或完整 AC/trace。

S3.10 按 [ADR-0027](adr/0027-receipt-persist-provenance.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 独立核对可信来源与错绑、同源跨 persist 不可互换、同 batch 异来源冲突、旧 key 历史恢复与新 key 当前准入、每步唯一成员/计数/全 attempt 并集、真实零与伪零、相同数量但覆盖未证、原子提交/未知恢复及旧来源缺口。合成事实不构成来源签发或数据真实性验证；目标检查和真实 MySQL/HTTP/浏览器验收分别记录，完整42条 AC/trace 仍 planned/not_run，不称业务 Red/Green。

S3.9 按 [ADR-0026](adr/0026-attempt-receipt-budget.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 检查每 attempt 共享1000份 receipt 的目标：0/1/999/1000边界、新 batch 与同 batch 双身份、全 unchanged、多 entity/persist、当前鉴权与历史只读恢复、取消/stop 新 key 拒绝、原子预算消费、最后槽位竞争、commit unknown 和丢响应、成功精确全集而非仅同数量，以及失败保留实际全集。合成向量和静态断言仅检查规格一致性；真实 MySQL 唯一约束、并发/回滚/崩溃、HTTP/Agent 及业务 UAT 均须另行执行，不称业务 Red/Green，完整42条 AC/trace 仍 planned/not_run。

S3.8 按 [ADR-0025](adr/0025-durable-rejection-handoff.md) 独立核对 plan-first、合格前缀、提交点当前门禁、handoff/stop/marker/fact/audit/outbox 原子意图及全部普通资源零写入；区分首次停止、既有停止、跨 key 同事实及已有接收。固定上下文须明确 H1 提交快照与 H2 当前快照，后来关闭/newholder 不改原接收；覆盖 marker 同/异摘要、worker 代次/CAS、服务维护与 Agent 撤销分离、证据信任失效、finalized 与普通缓存分开，以及提交前/未知/提交后故障点。静态向量及脚本不称业务 Red/Green；真实 MySQL、鉴权提交竞争、HTTP、崩溃、active 修复、过期终结和完整42条 AC/trace 继续 planned/not_run。

S3.7 按 [ADR-0024](adr/0024-rejected-batch-stop-and-recovery.md) 核对原准入/合法停止前缀与独立停止当前快照、真实启动绑定、首个语义非法及结构/冲突/缺口排除、known/risk分流、原 attempt 首次stop及重复版本、已关闭/newholder零变化、已有隔离保持、两事务释放/重取锁、事实去重与恢复关联、不可变原拒因/cache冲突和崩溃窗口。停止提交前不承诺已持久停止；提交后恢复不能重跑原普通业务。元数据stop不证明SAFE，不授终结租约例外、不修复被回滚的active步骤。固定向量与静态检查不称业务Red/Green，真实MySQL、未持久handoff、活动修复、过期终结及完整42条AC/trace继续单列planned/not_run。

S3.6 按 [ADR-0023](adr/0023-step-service-state-linkage.md) 独立核对七类步骤事件的成功活动批次矩阵：等待/恢复与取消粘滞、失败/取消仅停止、未知立即关闭隔离、每事件聚合版本累计、三种清扫准入、重放与原响应水位、后项非法普通全回滚。同一事件结果的 unknown_result 与 known_failure、step_success_verified、result_known 任一同时成立必须拒绝；仅 safe_stop_confirmed 成立不证明结果已知，应覆盖已停止但结果仍未知的合法 uncertain 对照。完整历史须能解释源态及步骤版本；停止后不能伪造 resumed 或借等待源态获得重排。独立风险处理与普通变更分列，无新风险的停止拒绝持久化、真实锁序/CAS/事务与服务恢复均保持计划验证；静态矩阵检查不称业务 Red/Green，完整42条 AC/trace 不因此关闭。

S3.5d 按 [ADR-0022](adr/0022-terminal-attempt-cleanup.md) 独立核对终结后清扫的内部规格：四种原终结快照、独立窗口与历史主体、无 active 的合法停止布局、从未 started 的全 pending、分批前缀与后项拒绝、同/新 key 重放、每新事件步骤/水位增量及历史/当前其他资源零变化。complete 封账与清扫两种顺序、incident/claim 竞争、响应丢失/回滚/提交未知及只读恢复属于合成规格预期，真实事务与 Agent 行为仍 planned/not_run。本轮静态检查不称业务 Red/Green，不改变完整42条 AC/trace。

S3.5b 按 [ADR-0020](adr/0020-terminal-attempt-confirmation.md)、[固定向量](test-fixtures/s3-terminal-attempt-confirmation-v1.json)与[测试计划](test-plans/s3-terminal-attempt-confirmation-v1.md)独立核对历史终结同结局确认：原主体/历史 fencing 绑定、窗口及撤销、过期执行租约与新 attempt 分离、原证据/最新水位/receipt、同 key 与不同 key 重放、历史响应快照、首确认唯一版本增量和封账后风险通道。只做 M0 规格静态检查；并发/响应丢失/真实 MySQL 是计划验收，不声称已执行。完整42条 AC/trace 保持 planned/not_run，未来行为仍须 Ready → 实际缺失行为 Red → 实现与独立 Green/Review。

S3.5a 的 attempt 事件与安全重试目标矩阵按 [ADR-0019](adr/0019-attempt-event-and-retry-matrix.md)、[固定向量](test-fixtures/s3-attempt-event-matrix-v1.json)和[测试计划](test-plans/s3-attempt-event-matrix-v1.md)做独立规格审查。检查 started 唯一准入/取消拒绝、已知失败与job未知分层、SAFE缺失优先隔离、leased专用证据、waiting_human禁直queued、次数仅claim消费、状态/版本/水位及步骤不变。特别是 `cancel_requested` 下可信 `attempt.failed` 只有 SAFE = SETTLED∧STOPPED∧IDLE 完整证明时才以 `failed` 收敛并安全释放旧绑定；SAFE 任一项未证明时必须进入 `uncertain` 并 quarantine，保留取消命令审计且不得直接重排。静态文件/向量自检不算业务Red/Green，未来实现仍须真实缺失行为Red后开发；incident、终结后确认、真实事务与完整42条AC/trace继续planned/not_run。

每个验收场景必须包含：需求 ID、场景 ID、风险优先级、适用里程碑、Given/When/Then、测试数据、前置权限、可观察结果、清理要求和证据要求。P0 为越权、数据完整性、不可控副作用、核心任务恢复等阻断风险；P1 为关键功能及可恢复运行风险。优先级不是允许忽略安全缺陷的依据。

追踪链为：需求 → 验收场景 → 测试 → 实现变更 → 结果证据。需求目录中的 `AC-TEN-001` 等是验收组，本文件的 `AC-TEN-001-01` 等是该组的可测试场景；共同前缀与 `REQ-TEN-001` 对应，CSV 逐场景记录。一个需求可有多种测试层；跨里程碑需求允许多行。需求变更必须同时评估对应契约、测试、迁移和历史运行兼容性，不允许先改实现再把规格改成实现的描述。

`traceability.csv` 字段含义如下：

| 字段 | 规则 |
| --- | --- |
| requirement_id | 指向需求规格中的稳定 ID；不使用行号作为需求 ID。 |
| acceptance_id | 本文件中可定位的验收场景 ID。 |
| test_id | 唯一测试标识；实现后在测试元数据或名称中保留。 |
| priority | `P0` 或 `P1`；新增等级须先更新本规范。 |
| milestone | `M0`、`M1`、`M2`、`M3`、`M4` 之一。 |
| spec_path | 已规划的需求文档路径；当前统一使用 `docs/01-requirements.md`，以需求 ID 定位。 |
| planned_test_path | 未来测试或规格检查文件路径；M0 阶段不得据此宣称测试已实现。 |
| status | 初始为 `planned`；实施时可变为 `implemented`、`passed`、`failed`、`blocked`。`passed` 必须附有效证据。 |
| evidence | 初始为 `not_run`；执行后填写可访问的运行记录，至少关联提交、环境、时间、命令、结果和脱敏产物。 |

`blocked` 和未执行不能计为通过。集成、真实浏览器或 UAT 环境缺失时，报告必须清楚显示未覆盖范围。每条新需求在进入开发前均须有验收映射；任何 P0 需求无可验证映射时不得放行。

## 3. TDD 实施协议

每个可验证行为按以下顺序推进，验收场景可先于实现细化，但不得以测试迁就错误行为：

1. **规格准备**：选定需求与场景，确定输入输出、权限、异常和外部副作用边界，准备固定样本。
2. **红**：先写预期失败的测试并运行，确认失败由目标能力缺失或行为不符合规格导致。断言未执行、无关导入错误、依赖/网络不可用、语法错误不是有效的红阶段证据。
3. **绿**：以满足该行为的最小实现通过测试，同时执行受影响的契约和既有回归。不得通过删断言、任意延长超时、吞异常或跳过测试制造通过。
4. **重构**：保持外部行为和契约，改善实现与测试结构，重跑相关测试。
5. **交接**：提交中关联需求与测试 ID，保留红因、绿阶段结果及重构后结果的可追踪记录；可使用提交记录和 CI 产物，无需制造形式化空提交。

最终全绿只证明该次测试结果，不单独证明开发顺序。新能力的 TDD 证据须能够说明实现前测试为何失败、实现后为何通过。已有行为可先写刻画测试，但应标明其用途，不得伪装成实现前失败测试。

## 4. 分层测试与环境

| 层级 | 主要对象 | 环境与替身边界 | 运行时机 |
| --- | --- | --- | --- |
| L0 规格校验 | 需求 ID、状态枚举、追踪关系、文档链接和里程碑一致性 | 只读文档检查、JSON 解析/引用及列明的静态边界检查；完整 JSON Schema Draft 2020-12 验证另按 M1 DSL Ready 门禁执行；均不能替代业务测试 | M0 交付及每次规格变更 |
| L1 单元 | 状态转换、权限策略、DSL 校验、清洗、幂等键、重试分类 | 固定时钟与随机源；外部服务可使用明确的替身 | 每次提交 |
| L2 契约与集成 | MySQL 事务/唯一约束/outbox/权威租约与 fencing、Redis 唤醒/分发、节点鉴权、适配器协议 | 使用与目标版本匹配的真实 MySQL 和 Redis；不得用 SQLite/内存队列代替其语义验收 | 合并前及依赖升级 |
| L3 浏览器端到端 | 登录状态、iframe、动态加载、分页、提取与人工接管 | 真实 Chromium＋受控站点；站点可注入异常并提供正确数据基准 | 核心变更合并前；完整矩阵发布前 |
| L4 故障与安全 | 重复投递、进程退出、租约失效、未知结果、取消、隔离与受限执行 | 在隔离环境按确定的故障点注入，禁止对真实商家进行破坏性注入 | 里程碑与发布前 |
| L5 性能与长稳 | 排队/调度延迟、吞吐、资源趋势、恢复时间 | 冻结参考硬件、数据量、浏览器上限和外部限速；记录完整负载模型 | 容量目标冻结后与重大架构变更 |
| L6 真实性 UAT | 真实商家权限、实际页面、数据对账与人工流程 | 经授权的账号和约定范围；各平台分别验收，不绕过验证码和平台限制 | 适配器交付及影响其行为的升级 |
| L7 发行安装 | 干净系统安装、运行、升级、回滚、卸载 | 原生 macOS/Windows 目标环境；无开发 Python 和预装 Chromium | 每个候选发行版本 |

L2 使用隔离数据库、命名空间和测试凭据，执行前后验证清理。控制端与 Agent 的 HTTP 契约统一以 `/api/v1` 为前缀，对照 `docs/contracts/openapi.json` 验证请求、响应及错误；Agent/客户端不得直接访问数据库或 Redis。MySQL 保存权威任务状态、尝试级租约和 fencing token，Redis 只负责唤醒/分发，不能授权执行或取代服务端结果校验。M1 验证其实际依赖的 MySQL 核心契约，M2 引入控制/队列后补齐真实 Redis 契约。L3 固定站点版本和数据集，至少覆盖空列表、多页、缺字段、金额/时区、延迟加载、页面改版及会话失效。截图、trace、HAR 和日志可能含敏感内容，须脱敏、限制访问并按保留策略清理；默认不得采集真实账号密钥、会话或完整订单隐私。

### 4.1 首个受控浏览器 fixture

受控 fixture 还列出普通及生产策略分别拒绝 IPv4/IPv6 loopback 地址的负向案例，并检查通过 DSL、适配器配置或发行配置设置 loopback 例外时在执行前拒绝。该规格要求不是运行时网络隔离证据。

M1 的受控站点使用本机合成 fixture：服务仅绑定 `127.0.0.1` 或 `::1` 的临时端口；浏览器请求路由和测试环境出口策略拒绝所有非 loopback 流量、公共 DNS 与重定向，并能验证拒绝发生在 DNS 解析或连接前。fixture 不包含真实平台页面、凭据、会话或个人信息。该测试专用 loopback 例外不得由 DSL、适配器配置、发行包或生产网络策略启用，详见[安全规范](06-security.md)。此定义用于本地实现与回归测试，不要求在 M0 建站或创建基础设施。

固定订单、源字段到规范字段的映射、页分布、冻结时间、确定性 receipt 计数和各异常变体见[机器可读 fixture 规格](test-fixtures/controlled-browser-v1.json)。基准订单包含字符串外部 ID、带币种的金额、source_created_at/source_updated_at 原始时值及 UTC 值、IANA source_timezone 和采集 provenance；源金额按四位小数规则规范化，例如 `12.30` 对应 API 字符串 `12.3000`。首次采集与重复运行分别要求精确的 inserted/updated/unchanged/accepted 计数和总行数。

fixture 定义多页、空页、同源 iframe、延迟加载、会话失效、选择器漂移、必填字段缺失、批次内重复键、非法金额精度和外联重定向等确定案例及其预期状态/错误。它覆盖 **AC-ADP-001-01**、**AC-DATA-001-01**、本地闭环中的 **AC-CLI-001-01** 与本地网络边界子集；没有声明这些案例已执行或覆盖对应 AC 的全部情形。合成数据不能替代 **AC-ADP-001-02/03** 的授权商家真实 UAT、后台对账或业务签收，也不覆盖商品记录或第二平台验收。

首个涉及工作流 DSL 的 M1 切片进入 Ready 前，须使用实际选定并固定版本的 JSON Schema Draft 2020-12 validator 验证 Schema 元模式及示例实例，并确认 OpenAPI 中的流程定义使用同一 Schema。2026-12-03，S2.1 已完成该 validator Ready 实测，结构向量也通过；工具版本、命令与结果见 [S2.1 执行记录](test-reports/s2-workflow-2026-12-03.md)。打包资源属于实现阶段检查，不计入 validator Ready。该 Ready 仅覆盖本地 validator 子范围；后续解释器、运行输入、适配器授权、发布与执行切片仍需各自 Ready、行为测试及真实依赖验收。M0 的 JSON 解析、引用完整性和静态边界检查不能替代 Draft 2020-12 实测。

## 5. 统一任务状态与断言边界

所有契约、界面、日志与测试统一使用：`queued`、`leased`、`running`、`waiting_human`、`cancel_requested`、`succeeded`、`failed`、`cancelled`、`uncertain`。步骤可有独立检查点，但不得冒充任务状态或引入未定义任务状态。

状态迁移须由明确事件和当前版本校验驱动，终态不得被重复消息或迟到结果无条件覆盖。恢复时重新取得有效执行资格；新执行结果写入须验证当前尝试、有效租约及 `fencing_token`；历史同结局确认仅按 ADR-0020 核验限权资格。token 在契约中使用正十进制字符串，按账号单调递增，比较必须按整数语义，不能按字符串字典序。具体合法迁移以架构状态表为准，本文件不另造第二套迁移图。

`cancel_requested` 仅表示取消请求被接收，不证明外部操作没有发生。`cancelled` 表示任务在已界定的边界停止，也不撤销已发生的外部副作用。外部平台可能已生效而本地尚不能确认时，使用 `uncertain`。它是禁止自动重排队的安全挂起态，不是普通重试入口；仅凭授权核对和审计证据调和为 `succeeded`、`failed` 或 `cancelled`。人工核对本身不能把任务转回可执行状态。对不具备平台幂等能力的操作，不承诺外部“恰好一次”。

## 6. 关键 Given/When/Then 验收场景

以下场景均为待实施规范。除另有说明，测试使用合成租户 A/B、独立会话、固定业务样本和隔离存储；执行后清理测试记录及浏览器资源。证据至少包括带测试 ID 的断言结果、脱敏状态/事件序列及相关数据库不变量。

### 6.1 规格、隔离、权限与审计

2026-12-13 M0 收口范围：为以下三个 M0 AC 补齐原计划路径的专用静态检查，覆盖需求/AC/T 映射、DSL 规格边界、跨文档状态枚举/迁移，以及 proposed 目标和阶段冻结责任。精确检查范围、人工语义审查及 M1 入口条件见 [ADR-0043](adr/0043-m0-baseline-acceptance-and-m1-entry.md)。这些检查是已有规范的刻画与一致性验证，不是业务实现 TDD，不以首次通过补称历史 Red。独立测试报告和独审分别记录执行结果与语义风险；机器检查通过不能自动完成全部 AC 签核。

本轮保留追踪矩阵及历史保护检查原字节，42 行完整 AC 状态不升级；新增静态检查的实际执行状态单列于本轮报告，不应从矩阵的计划状态推断专用测试未运行。追踪状态升级需另行明确验收签核、当前/历史记录边界和旧保护检查的最小兼容迁移，不能静默覆盖历史证据。未来业务、真实来源、完整读取器、平台授权和生产目标按适用切片门禁推进，不作为补齐三个 M0 测试文件的前置条件。

- **AC-WF-001-00**：Given 需求与 DSL 规格；When 执行 M0 文档审查；Then 所有需求有验收映射，DSL 输入、版本、错误及禁止能力有定义，未实现测试明确标为计划；静态检查仅扫描仓库项目文件，并在递归遍历时剪枝 `.git`、`.legacy` 和 `.venv`，避免把本地归档或构建环境纳入证据。
- **AC-EXEC-001-00**：Given 各文档的任务状态描述；When 对照状态表和异常场景审查；Then 仅出现统一状态枚举，取消、未知结果、恢复及终态语义无冲突。
- **AC-OPS-001-00**：Given SLO、RPO、RTO 与容量草案；When 审查发布条件；Then 所有未冻结数值标记为 proposed，并规定测量口径、角色级责任与冻结步骤；M2 的首轮负载模型和容量实测基线与 M4 的生产容量/SLO/RPO/RTO 目标分别记录，不把基线当作生产承诺或验证通过。
- **AC-TEN-001-01**：Given 租户 A 的操作员及租户 B 的任务、流程、会话、日志和导出；When A 以路径、请求体、查询参数、对象存储键和关联 ID 访问 B 的对象；Then 读取与写入均拒绝，响应不泄露对象存在或内容，B 的数据不变，授权拒绝有审计证据。
- **AC-TEN-001-02**：Given A/B 同时运行并使用相同业务键；When 查询缓存、队列结果和浏览器会话；Then 各自只获得本租户数据，去重与会话不会跨租户合并。
- **AC-TEN-001-03**：Given M1 本地授权执行场景中属于不同租户/店铺的数据和会话；When 使用相同平台业务 ID 采集或通过领域接口查询；Then 规范模型和唯一键包含租户/平台/店铺归属，不能串店覆盖；此项不替代 M2 多主体 API 隔离测试。
- **AC-IAM-001-01**：Given 管理员、流程开发者、操作员、审计员与未授权身份；When 逐项执行权限矩阵中的读写、发布、执行、取消、导出和授权操作；Then 仅获授权的操作可执行，默认拒绝，权限撤销按冻结策略生效。
- **AC-IAM-001-02**：Given `/api/v1` 下的控制端和 Agent 接口契约；When 提交合法与非法请求、无效认证和越权资源引用；Then 请求/响应/错误符合 OpenAPI，身份决定租户，不以外部 `tenant_id` 自选租户，客户端和 Agent 不获得数据库/Redis 连接权限。
- **AC-AUD-001-01**：Given 一次授权变更、流程发布、执行/取消和数据导出；When 行为完成或被拒绝；Then 记录租户、主体、动作、对象、时间、结果和关联 ID，普通业务角色不能更改记录，记录不含密钥或会话原文。

### 6.2 会话、DSL 与受限执行

- **AC-ACC-001-01**：Given 不同租户/账号的持久会话；When 重启节点后加载或使用失效/撤销会话；Then 仅对应授权账号能恢复，恢复后先验证登录状态与店铺身份，失效时进入人工流程或按策略明确失败而不是报告已登录；撤销按约定策略生效。
- **AC-WF-001-01**：Given 合法 DSL、未知指令、非法参数、循环/资源超限与不支持版本样本；When 校验和解释；Then 合法输入具有确定语义，非法输入在执行副作用前明确拒绝，不执行任意 Python、shell 或动态导入。S2.1 的本地结构/语义子范围见 [测试计划](test-plans/s2-workflow-v1.md)；其 valid 不能替代运行输入、适配器授权、解释器及真正执行前门禁，完整 AC/trace 仍按全场景验收。
- **AC-WF-002-01**：Given 已发布 v1 及其运行实例；When 发布 v2、修改草稿并重启工作进程；Then 旧实例继续绑定 v1、适配器/解释器版本和配置快照，新实例按指定版本执行，发布物不可原地覆盖。
- **AC-SEC-001-01**：Given 非白名单指令、未授权网络目标、内部/本地敏感地址与受限文件路径；When 用户通过 DSL、重定向或配置请求访问；Then 普通及生产策略在沙箱边界拒绝，授权的真实登录跨域仅依赖明确的适配器策略，审计不泄露凭据。M1 隔离测试 harness 可按 §4.1 访问 loopback fixture，但须验证该例外不能通过 DSL/发行配置启用，且非 loopback/重定向流量在 DNS 或连接前被拒绝。
- **AC-SEC-001-02**：Given 超过时间、内存、浏览器数量或步骤配额的任务；When 达到限制；Then 按策略停止或隔离，清理资源并给出明确状态，不影响其他租户任务。

### 6.3 执行、幂等、租约与外部结果

- **AC-EXEC-001-01**：Given 合法事件、非法迁移、重复事件和迟到事件；When 并发提交状态变更；Then 状态表与版本校验生效，无非法终态覆盖，事件与结果可追踪。

  S3.1 仅覆盖 [ADR-0008](adr/0008-execution-state-transition-core.md) 与 [纯转换测试计划](test-plans/s3-state-machine-v1.md) 定义的无 I/O 状态/版本/guard 裁决。2026-12-04 当前实现独立复验及补充既有行为回归 19/19 通过，见 [执行记录](test-reports/s3-state-machine-2026-12-04.md)；历史 Red 未核验，不宣称 TDD 或 Done。事件接收与去重、并发原子更新、尝试联动和持久化恢复未执行，整个 AC 与 trace 仍保持 planned/not_run。

  S3.2 的序号/事件重放纯子范围见 [ADR-0009](adr/0009-event-sequence-planning.md)、[计划](test-plans/s3-event-sequence-v1.md) 和 [固定向量](test-fixtures/s3-event-sequence-v1.json)，行为测试为 `tests/unit/test_event_sequence.py`；静态关联检查为 `tests/spec/test_event_sequence_spec.py`。2026-12-04 已观察 52 项目标 API 缺失 Red（0 errors），实现后独立 Green 52/52，全量单元 301/301、规格 33/33；命令与证据见 [执行记录](test-reports/s3-event-sequence-2026-12-04.md)。不得将该子范围通过等同于事件服务、数据库并发或完整 AC 验收，也不替代已有主计划路径与 trace 状态。

  S3.3a 的事件信封与完成证据结构合同关联 AC-EXEC-001-01，并为 AC-EXEC-004-01/02/03、AC-EXEC-005-01 和 AC-DATA-002-01 提供后续门禁清单，见 [ADR-0010](adr/0010-execution-evidence-contract.md) 与 [合同校验计划](test-plans/s3-execution-evidence-v1.md)。2026-12-04 合同 Red 后独立目标 91/91、全量单元 301/301、规格 124/124，详见 [执行记录](test-reports/s3-execution-evidence-2026-12-04.md)。本地真实 Schema 校验仅检查给定请求形状，不证明 receipt 全集/归属、错误证据真实性、状态投影、取消竞争或事务；这些场景必须继续 planned/not_run，不能用合同 Red/Green 冒充业务 TDD。

  S3.3b 的七步骤事件单事件计划见 [ADR-0011](adr/0011-step-event-projection.md)、[计划](test-plans/s3-step-event-v1.md) 和 [固定向量](test-fixtures/s3-step-event-v1.json)，关联 AC-EXEC-001-01 的纯事件/状态/版本子范围。测试必须覆盖已绑定的外层 facts、取消后禁止新动作计划、清扫例外、拒绝安全输出及停止/隔离意图；本层通过不计为整批原子接收、job/attempt 终结、租约、实际停止/隔离或完整 AC，追踪继续 planned/not_run。

  2026-12-04 已按独立 Ready → 168 项缺失 API 实际 Red（0 errors）→ 实现 → 独立 Green 推进：行为 `tests/unit/test_step_event_projection.py` 168/168、静态 `tests/spec/test_step_event_spec.py` 4/4，全量单元 469/469、规格 128/128。149 固定向量和两份测试在 Red/Green 间身份未变，8 项上下文案例不计通过；命令、原始证据及完整范围见 [执行记录](test-reports/s3-step-event-2026-12-04.md)。

  业务决策人已选择 [ADR-0012](adr/0012-execution-lifecycle-decisions.md) D1a–D9 的方案 A。S3.3c 的 step-only 全批纯合同已由 [ADR-0014](adr/0014-step-batch-projection.md) 单独冻结并完成独立 Ready；其行为 Red、实现、Green/Review 证据单列。服务目标语义已分别在 ADR-0017、0019、0021–0025 冻结内部范围，包括取消观察、attempt 终结/重试、incident 和拒绝停止恢复。完整服务准入仍需跨文档合同核对、可信事实/wire 与授权接缝、物理事务/故障方案及独立 Ready，不能用纯 planner 或静态规格检查替代。本完整 AC 和数据库/服务验收继续 planned/not_run。

  S3.3d 请求结构子范围见 [ADR-0015](adr/0015-event-batch-request-boundary.md)：完整wire只允许单条attempt或1..100条step，混批和多个attempt在过滤重放前拒绝。该子范围已用真实离线Draft 2020-12验证全部十类型有序二元组合、单项和长度边界、既有信封及重复step的结构守恒，并完成独立Ready、旧Schema实际Red、OpenAPI修订、独立Green与Review。共享账本、真实409优先级、key缓存/租约、unknown拒绝隔离、状态联动和事务恢复单列planned/not_run，不以Schema通过完成此AC或服务Ready；日期格式与step_id末尾边界的本地补充证据见下方S3.3e；生产格式执行和服务语义仍待后续门禁。

  S3.3e 已按 [ADR-0016](adr/0016-execution-event-wire-edge-contract.md)、[冻结测试计划](test-plans/s3-event-envelope-edge-v1.md) 与[固定向量](test-fixtures/s3-event-envelope-edge-v1.json)完成局部 Ready、实际合同 Red、修订及独立 Green/Review，见[执行记录](test-reports/s3-event-envelope-edge-2026-12-05.md)。原 Red 为七类步骤事件的尾 LF 子断言失败，日期 checker 在该次 Red 前已存在；本轮裸 checker 的 19 个非法时间、38 次完整事件/嵌套请求对照单独存证，不倒称日期格式历史 TDD。目标 5/5、单元 744/744、规格 351/351，新正则的原生 ECMAScript 18 个向量全部符合预期。旧 S3.3d 非目标检查经精确 pattern 归一化后仍使用原哈希，负向变异证明其它字段漂移被拒绝；该旧测试文件的身份变更单列。测试 checker 不表示生产/runtime 入口或日期格式已实测，完整 AC 和 trace 继续 planned/not_run。
- **AC-EXEC-002-01**：Given 同租户同业务键的重复投递；When 多次或并发完成数据写入；Then MySQL 业务唯一约束和幂等逻辑共同保证一份规范业务结果，不依赖“先查询再插入”的竞态假设。
- **AC-EXEC-002-02**：Given 业务写入已提交但队列确认未发送；When 工作进程强退并重新投递；Then 恢复不会重复入库，检查点与业务结果一致，重试轨迹可查。
- **AC-EXEC-003-01**：Given 同账号节点 A 的租约过期、节点 B 获得更高 `fencing_token`；When A 迟到提交成功、失败、心跳或检查点，并测试 token 从字符串 `9` 增至 `10`；Then 服务端按当前尝试和整数语义拒绝旧 token 的执行写入，A 不覆盖 B 的有效结果，不发生字典序误判。ADR-0020 的受限历史同结局确认须单独核验有限资格，最多记录旧 attempt 确认元数据；不得改变 B、当前 job/账号锁或恢复 A 租约。

  S3.4b 按 [ADR-0018](adr/0018-fencing-token-wire-format.md) 单独验收共享传输格式子范围：标量、全部直接引用及可达嵌套完整对象均验证 ASCII 正十进制、前导零/空白/尾LF/Unicode数字/类型拒绝与长合法字符串。2026-12-07 已完成独立 Ready、旧 Schema 23处尾 LF 误接受实际 Red、仅修 pattern 及目标29/29与1127次实例 Green，独立 Review 无阻断；全量单元744/744、规格554/554，首轮旧保留门禁失败与精确兼容维护见[执行记录](test-reports/s3-fencing-token-2026-12-07.md)。原生 ECMAScript 结果与 Python 分列，不把未复现的引擎列作旧失败。测试路径为 tests/spec/test_fencing_token_contract.py，离线结构通过不完成当前租约/认证/整数比较、MySQL 或完整 AC，42条 trace 保持 planned/not_run。
- **AC-EXEC-003-02**：Given 节点与控制端失联；When 租约过期；Then 节点按策略停止发起新的外部动作，重新获得有效资格前不得继续；已在途动作不能因本地失联而假定未发生。
- **AC-EXEC-004-01**：Given 模拟平台已产生外部副作用、但本地确认前工作进程崩溃；When 任务恢复；Then 标记或保留 `uncertain`，先按业务关联键查询核对；已生效时记录证据而不盲目重放。
- **AC-EXEC-004-02**：Given 平台没有幂等键且无法可靠查询；When 无法判断一次外部写入是否生效；Then 保持 `uncertain` 并要求人工核对，不自动重试，不伪报成功或未执行。

  S3.5c 按 [ADR-0021](adr/0021-safety-incident-admission-and-recovery.md)、[独立测试计划](test-plans/s3-safety-incident-v1.md)和[合成矩阵](test-fixtures/s3-safety-incident-v1.json)核对独立 incident 的权限、可信证据、普通批次拒绝与风险原子登记、旧租约/封账/新 attempt、幂等和响应丢失恢复。静态测试为 tests/spec/test_safety_incident_spec.py，不执行 HTTP、真实鉴权、MySQL 并发/崩溃、Agent 停止或调和；完整 AC/trace 保持 planned/not_run。查询未见记录不得被解释为无风险或可继续；原请求拒绝不得冒充部分事件接受。
- **AC-EXEC-004-03**：Given 一个 `uncertain` 任务和有/无证据的核对请求；When 重试、取消、迟到结果或授权调和发生；Then 禁止转回 `queued`/`leased`/`running`/`waiting_human`，仅在授权且具审计证据时调和为 `succeeded`/`failed`/`cancelled`；普通取消或迟到上报不能绕过核对。
- **AC-EXEC-005-01**：Given 排队中、运行中、人工等待及外部动作在途的任务；When 发出取消及重复取消请求；Then 接收状态、停止边界和最终结果符合策略，取消请求不被解释为平台未执行，未知副作用进入核对路径。

  S3.4a 的附属合同测试 T-EXEC-005-02 按 [ADR-0017](adr/0017-cancel-command-observation-contract.md) 验证取消响应分支、heartbeat 字段条件、观察请求/回执、仅 succeeded 可引用凭证、恢复 pending/observed 形状，以及路由、认证声明、Idempotency-Key 和本地引用；测试路径为 tests/spec/test_cancel_observation_contract.py。2026-12-07 已完成有效合同 Red、限定修订及独立目标174/174、全量单元744/744、规格525/525和Review，详见[执行记录](test-reports/s3-cancel-observation-2026-12-07.md)。它从属 CSV 中 T-EXEC-005-01 的完整取消验收，不增加完整 AC 行，也不改变 planned/not_run。测试必须真实运行 Schema 并拒绝身份影子字段/客户端水位，日期校验明确使用既有 UTC checker。Schema Green 不能证明认证执行、绑定相等、租约、单次采样、同 key 重放、观察先后或事务；真实竞争、响应丢失、未知结果隔离与 MySQL 故障仍单列未验收。
- **AC-HUM-001-01**：Given 验证码或额外身份验证；When 自动流程无法继续；Then 进入 `waiting_human`，授权人员在期限内接管，后置身份/店铺条件验证后才可恢复，超时和取消路径有定义，不绕过验证、不把手动点击继续视为已验证登录；`uncertain` 的人工核对适用独立的安全挂起规则。

### 6.4 数据、调度、节点与观测

- **AC-DATA-001-01**：Given 固定商品/订单样本，含金额、时区、缺失值、重复键及非法数据；When 采集和规范化；Then 与基准数据逐字段对账，金额与时间规则准确，错误数据不静默丢弃或被误当成功。

  纯领域子范围的执行输入分别见 [S1.1 订单计划](test-plans/s1-canonical-data-v1.md) 与 [S1.2 商品计划](test-plans/s1-product-data-v1.md)。商品字段、来源时间/raw 与公共草案的对齐见 ADR-0006；这些局部测试与合同静态检查不完成采集/HTTP/持久化集成的整个 AC，追踪仍为 planned/not_run。
- **AC-DATA-002-01**：Given 任务创建/业务变更和待发送事件；When 在 MySQL 事务提交前后、outbox 投递前后分别注入退出；Then 权威记录与 outbox 原子提交，提交前均不可见，提交后事件可恢复投递，重复消费幂等，分段入库与检查点符合已定义边界。
- **AC-SCH-001-01**：Given 固定时钟、时区、错过触发和长运行任务；When 触发、重启或并发调度；Then 按定义执行 misfire/重叠策略，不静默丢失应执行任务，重复触发可去重，每次决策可查。
- **AC-AGT-001-01**：Given 有效、过期、撤销及他租户节点凭据；When 领取任务、续租、上报和重连；Then 仅有效授权节点可操作指定范围，禁止任意节点指定其他租户或覆盖别人的租约。
- **AC-OBS-001-01**：Given 成功、失败、等待人工、未知结果与租约过期任务；When 查询监控并触发告警条件；Then 指标和日志按同一关联 ID 定位，不丢失失败分类，无敏感原文，告警在冻结的窗口内到达并可验证恢复。
- **AC-CLI-001-01**：Given 无 Qt/桌面环境的运行节点及有效配置；When 通过 CLI 执行受控站点的登录、分页采集、规范化和入库；Then 完成端到端闭环，退出码/结构化结果正确，重复运行不重复写业务数据，浏览器资源释放。
- **AC-ADP-001-01**：Given 真实 Chromium 与版本固定的受控站点；When 遍历 iframe、延迟加载、分页、空页、会话失效及选择器漂移；Then 正确数据完全对账，异常明确失败或等待人工，不能把选择器失效当成零条数据成功。

### 6.5 客户端、真实性、性能、灾备与发行

- **AC-UI-001-01**：Given 一个已校验流程；When 在 Qt 画布拖入、排序、修改、保存、关闭、重开并导出/导入；Then DSL 语义不丢失，版本与校验结果一致，受限能力不会因 UI 绕过。
- **AC-UI-001-02**：Given 长任务、快速日志、断线和人工等待；When 浏览、取消、重连和关闭窗口；Then 主线程保持响应，日志增长受控，界面按服务端权威状态展示，关闭客户端不被误当作已取消任务。
- **AC-ADP-001-02**：Given 授权商家测试账号、实际权限及冻结样本；When 完成真实登录、商品/订单采集与必要人工验证；Then 每个平台分别与后台导出/人工样本对账，记录入口、适配器版本、时间和权限，公共账号登录成功不能冒充商家采集成功。
- **AC-OBS-001-02**：Given 冻结的参考环境、容量与负载模型；When 在正常峰值和约定超载条件运行；Then 报告吞吐、排队/调度延迟、耗时分位数、CPU/内存和连接/进程趋势，超载排队或拒绝，不静默丢任务。
- **AC-OPS-001-01**：Given 可验证备份、恢复目标及故障场景；When 在隔离异机环境执行恢复演练；Then 验证数据完整性、凭据可用性和任务恢复，实测 RPO/RTO 达到已冻结目标，记录未恢复数据及结果不确定的任务。
- **AC-OPS-001-02**：Given 旧版数据、进行中任务及候选版本；When 升级、迁移失败和回滚；Then 不覆盖历史工作流版本，不丢业务数据，明确不可逆迁移的恢复方案，旧任务继续执行或按有证据的策略迁移。
- **AC-OPS-001-03**：Given 受控站点和约定负载；When 连续运行建议的 72 小时并注入可恢复故障；Then 应执行任务全部可对账，资源不无界增长、无失控重复、恢复路径有效；该时长是 proposed 门槛，尚未执行。
- **AC-ADP-001-03**：Given 授权商家环境及冻结业务规则；When 按约定频率进行建议的至少 7 天真实 UAT；Then 对全部应执行任务分类对账，业务方确认字段准确性、重复/漏采、人工接管和异常处置；该时长是 proposed 门槛，尚未执行。
- **AC-ADP-001-04**：Given M1 已验收的平台适配边界与第二个授权商家平台；When 接入第二平台并运行同类单/多/空页与失效会话场景；Then 数据可对账，共性逻辑不依赖首个平台选择器，必要的引擎变更有契约和回归，不宣称其他平台已支持。
- **AC-REL-001-01**：Given 无开发 Python、无预装浏览器的干净 macOS/Windows 目标系统；When 原生安装、首次启动、获取浏览器组件、登录采集并重启；Then 在目标芯片架构、普通用户、中文/空格路径及冻结的联网/代理条件下可用，产物与版本可追溯。
- **AC-REL-001-02**：Given 已安装旧版及用户配置；When 安装升级、验证失败回滚并卸载；Then 按策略保留或清除配置/会话，签名校验有效，资源和权限无残留风险，DMG/EXE 生成不能单独视为安装验收通过。

## 7. 性能、长稳与生产目标的冻结

容量、SLO、RPO、RTO 当前均为 **proposed，待业务规模冻结**。不得将候选数值用于销售、合同或上线承诺。M2 在容量测试前，由业务负责人提供业务负载输入，开发/技术、测试和运维角色共同冻结首轮负载模型、参考环境和测量口径，记录实测容量基线及限制；这不是生产容量承诺。M4 生产候选发布前，业务、技术、测试和运维负责人再基于已确认的业务规模与部署条件共同冻结生产容量、SLO、RPO 和 RTO：

- 租户/账号/节点数量、活跃任务、并发浏览器、任务频率、数据规模、限速、参考硬件与平台约束。
- 控制服务可用性、到期任务启动延迟、业务成功率的分母、观察窗口、数据源和告警阈值。
- 备份频率与范围、可接受数据丢失、恢复时间、演练环境、不可恢复外部副作用的核对方式。

真实商家成功、系统失败、平台失败、人工等待、取消和未知结果必须分别统计，仍可回溯到全部应执行任务；不得只以成功任务作分母。模拟站点与真实平台结果分开，不用受控站点成功率替代真实平台表现。

72 小时模拟长稳、至少 7 天真实 UAT 是当前建议门槛，具体负载、采样与业务对账方式还需冻结。执行时必须记录环境、运行时长、中断和数据，而不是仅记录“运行过”。若目标未达成，应修复或下调经过验证的支持容量，不得改动统计口径制造通过。

## 8. 里程碑门禁与证据

| 里程碑 | 放行要求 | 明确不能作为替代证据 |
| --- | --- | --- |
| M0 规格 | 需求、架构、DSL、状态、错误与副作用边界、路线和本规范一致；所有需求有计划验收映射；开放问题、proposed 目标、责任角色及冻结门禁明确；归档未改 | 历史测试通过、尚不存在的新测试路径、把静态结构检查称为完整 Schema 验证 |
| M1 无 UI 核心闭环 | 首个 DSL 切片 Ready 前完成并记录 Draft 2020-12 Schema 元模式及示例实例验证；CLI＋真实 Chromium 受控站点＋真实 MySQL 核心契约；租户归属、规范数据、幂等、状态、会话/店铺身份、人工及未知结果模型有证据；一个真实授权平台对账；有效的 TDD 记录；缺账号则真实验收仍未完成 | 只用假浏览器、内存数据库或手动截图声称闭环 |
| M2 控制与调度 | `/api/v1` 与 Agent 契约、租户/权限/节点负向矩阵通过；不可变版本、真实 MySQL/Redis、事务 outbox、调度重启、重复投递、租约/fencing、取消与未知结果核对故障测试通过；监控可定位 | 仅正常路径演示、没有权限矩阵的单用户测试 |
| M3 Qt 客户端 | DSL 往返、权限与校验、日志与状态、取消/重连/关闭行为通过；客户端复用权威执行服务 | 画布可拖动但无法生成已验证 DSL，或另建不受控执行器 |
| M4 生产候选 | 真商家 UAT、长稳、容量、灾备与升级、原生安装矩阵均有证据；目标已冻结且实测达标，业务和运维共同验收 | 打包成功、只测开发机、未执行的 SLO/RPO/RTO 草案 |

越权、跨租户泄露、数据损坏、不可控重复外部操作、可执行任意代码以及关键恢复路径失效均为阻断项。其他缺陷如需延期，须明确需求影响、补偿措施、责任人和到期日；不能把已知失败标为通过。

覆盖率用于发现遗漏，重点检查权限、恢复、事务和异常分支；不设置脱离风险的单一覆盖率放行线，也不以覆盖率替代真实服务、故障注入和 UAT。适当使用状态迁移组合、边界值、性质测试和关键断言变异验证测试有效性，不为数字机械增加重复测试。

每次正式结果至少包含：需求/测试 ID、代码提交与产物版本、依赖和平台版本、环境、数据集、开始/结束时间、命令或步骤、期望/实际、退出结果、失败分类、清理结果及脱敏证据位置。报告分别列出通过、失败、阻塞、未执行，禁止把缺环境测试静默跳过后展示全绿。

## 9. 职责与交接产物

- **需求/业务负责人**：冻结场景、权限、业务对账、真实账号范围、容量和生产目标；签收真实性 UAT。
- **开发**：实现前补行为测试，提交红因—绿—重构证据、契约与迁移说明；实现不反向覆盖未批准规格。
- **测试**：维护验收与追踪表、固定样本、真实服务/浏览器矩阵、故障方案和报告；独立核验关键不变量及未覆盖范围。
- **审查**：检查规格一致性、权限/副作用/恢复边界、测试断言质量及证据真实性；阻断风险须关闭后放行。
- **运维/发行**：提供隔离环境、观测、密钥与备份恢复、原生构建安装及回滚证据。

每个切片的交接包包含：需求与 ADR 链接、验收/测试 ID、变更范围、测试数据及运行方法、红绿重构记录、结果报告、已知限制和恢复/回滚说明。M0 的交付包只有规格与计划，不得伪造业务测试报告。

### 6.6 Docker 开发检查子范围

依据 [ADR-0013](adr/0013-docker-development-checks.md)，关联 REQ-REL-001 → AC-REL-001-01 → T-REL-001-01，同时检查 REQ-OPS-001/REQ-SEC-001 边界。本轮预期：未知根文件、恢复归档、秘密和宿主虚拟环境不进入上下文；仅当前锁依赖安装；最终非 root；Compose 无宿主挂载/端口/网络、只读并移除能力；默认 unit→spec→M0 任一步失败均非零退出。配置合同检查不冒充业务 TDD；真实 Docker 构建、容器执行与本机回归分别记录，完整 42 条 AC/trace 保持 planned/not_run。

### 6.7 全批步骤纯投影子范围

S3.3c 的独立纯层验收合同见 [ADR-0014](adr/0014-step-batch-projection.md)：已完成独立 Ready、275项缺失 API实际Red（0 errors）、实现与独立Green/Review。目标275/275、全量单元744/744、规格144/144，冻结测试/fixture与旧18项文件身份守恒，见[执行记录](test-reports/s3-step-batch-2026-12-04.md)。覆盖完整快照布局、三路逐项绑定、scratch 顺序、每事件版本、空后缀零变更、停止/隔离粘滞、独立在途与清扫授权、后项失败空计划和非法动态对象不回调；7项外层上下文仍planned/not_run，不以此完成真实租约、取消竞争、incident/MySQL 或完整 AC 验收。

## S3.17 required_fields 给定标准内容纯层（2026-12-11）

按 [ADR-0034](adr/0034-required-fields-content-assessment.md) 推进。先独立Ready、实际缺失行为Red，再限定实现与独立Green/Review。计划覆盖实体/版本/全部字段、空集/未知extra、UTC日历与时间对、全payload/尾行/预算/严格原生no-hook和首错；实际检查单独保存证据。完整42条AC/trace、服务/真实事务、商家UAT和生产验收继续planned/not_run，草案不标业务批准。

S3.17后继执行：独立续核59项冻结输入及37项实际缺模块Red后，主代理授权仅新增 required_fields.py；冻结ADR/计划/行为测试保持原字节。独立目标37/37、全单元873/873及214组风险探针通过。首次完整规格6项精确源码库存失败原样保留，主代理仅维护6处库存guard并追加两份successor及必要传递摘要，旧清单、原16项非缓存源码、终结确认guard与trace不改。独立最终规格733/733通过，实现审查见[测试报告](test-reports/s3-required-fields-content-2026-12-11.md)和[审查](reviews/s3-required-fields-content-2026-12-11.md)。冻结ADR保留其就绪前历史状态，本段及后继证据说明实际推进；不扩大UTC/Z业务字段纯层范围，完整AC/trace、真实来源/归属权限/事务、商家UAT和生产验收仍planned/not_run。

## S3.18 权威内容读取与受限适配边界（2026-12-11）

依据 [ADR-0035](adr/0035-authoritative-content-read-boundary.md)。本轮计划用独立合成目录、清单、分片、实际值、映射及R_p原对象核对闭包/错绑/真零/无损和相关读集竞争；分别报告来源、读取、内容与提交门。可复用既有纯函数核对给定值，但合成目录/发布者不是真实权威根，不称业务Red/Green或TDD。执行检查及独立审查结果后续单列。 完整42条AC/trace保持planned/not_run，业务UAT/生产验收另列，草案不表示业务批准。

独立冻结后实际完成144个合成案例、22组串行顺序的目标8/8与完整规格741/741，独立风险探针58组通过。旧业务源码、已有测试、wire/Schema/示例、依赖与42条trace均保持原字节；本轮为有限M0逻辑核对，不称业务TDD。执行身份与范围见[测试报告](test-reports/s3-content-read-boundary-2026-12-11.md)及[独立审查](reviews/s3-content-read-boundary-2026-12-11.md)。下一实际读取切片仍须先明确存储/原件格式、清单发布验证依据、受权读取/映射实现及精确预算/恢复API，再独立Ready/TDD；真实来源、服务事务、业务UAT和生产验收不升级。


## S3.19 给定原生快照无损对应纯层（2026-12-11）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，依据 [ADR-0036](adr/0036-native-content-correspondence.md) 收敛 ADR-0035 §4 中可独立实现的给定值对应检查。输入为两个 ADR-0032 原生快照及固定 source 和五项显式预算；分别完整验证后，核对 occurrence 清单和行序、完整 payload 类型/值、dict 插入顺序及有限 float 的 signed zero。封装键顺序不影响对应，合法空集可对应通过；拒绝只返回脱敏代码，不保留输入。

本轮先冻结精确 API、阶段/首错及预算合同，经独立测试与审查 Ready 后才写测试并实际观察缺失行为 Red，再授权唯一新模块实现。该纯层不读取原件、不证明来源/清单权威或实际全集，不取代必要元数据映射、权限/信任、真实存储与事务。开发、测试、审查写域分离；执行证据后续另记，完整42条AC/trace及服务、业务UAT、生产验收仍planned/not_run，草案不表示业务批准。


S3.19执行记录：冻结ADR SHA-256 64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5、计划7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048及28项行为测试后，独立实际缺模块Red为28 failures/0 errors，才授权唯一新模块。独立目标28/28、全单元901/901通过；首次规格回归6项精确库存失败已保留。主代理维护六处库存及两份新successor，首次最终回归另暴露遗漏的safety库存长度20→21，已单独补录该维护遗漏及失败，未改业务源码或冻结测试；最终规格与审查结果后续另记。见[测试报告](test-reports/s3-native-correspondence-2026-12-11.md)和[独立审查](reviews/s3-native-correspondence-2026-12-11.md)。完整42条AC/trace、实际原件读取/来源与受权适配、服务事务、业务UAT和生产验收状态不升级。


S3.19局部最终验证：独立最终完整规格741/741通过，目标28/28、全单元901/901与24组独立真实API风险探针通过。独立审查逆构六处库存维护均恢复原SHA，旧源码、旧manifest、wire/Schema/示例、依赖、trace及冻结ADR/计划/行为测试保持对应原字节；仅新增一个纯模块与受控库存变更。深6000及宽20k/200k实测仅为本机风险探针，不作生产容量或全局复杂度证明。给定值无损对应只完成ADR-0035的局部内容核对；实际原件/全部分片读取、权威发布/来源根、完整元数据映射和服务事务仍待独立Ready/TDD，完整AC/trace、业务UAT与生产验收不升级。


## S3.22 给定 synthetic JSONL 单行有界解码（2026-12-12）

S3.22按 [ADR-0039](adr/0039-bounded-synthetic-row-decoding.md) 与[独立计划](test-plans/s3-synthetic-row-v1.md) 验证单行有界解码。独立 Ready 后先观察缺模块/API 的真实失败，再仅实现新模块并进行独立 Green/Review；覆盖精确类型/Unicode/数字/顺序、五项预算/首错、深树/长整数、不可变脱敏与副本隔离。现有回归、该纯层行为和完整生产验收分别记录，完整42条 AC/trace 不升级。


S3.23按 [ADR-0040](adr/0040-synthetic-source-runtime-contract.md) 与[独立计划](test-plans/s3-synthetic-source-runtime-v1.md) 区分技术规格核对、实际平台能力探针、既有代码回归以及未来缺失行为Red/实现Green。平台探针不调用未实现业务API，不能证明catalog闭包/授权竞争或发布恢复。精确记录支持范围、未执行场景和剩余Ready门禁；完整42条AC/trace与生产验收不升级。

S3.24按 [ADR-0041](adr/0041-shared-synthetic-row-core.md) 与[独立计划](test-plans/s3-synthetic-row-shared-v1.md) 验证跨行node/text累计、预算首错、不可复用的失败账本，以及长token/空白/转义/容器冻结内的确定性中断。须先独立Ready及实际缺失行为Red，再改私有核心；既有38项仅作公开行为回归。步数截止不是实际deadline验证，ADR-0040完整RT-17/18及读取/发布、完整AC和生产验收仍待独立执行。

S3.24执行结果：35项实际缺API Red已核验；首实现后补正宽容器冻结的无中断重复扫描，最终源码dd990404的独立续测为新35/35、公开兼容38/38、全单元974/974。规格首轮及微修后六项源码身份失败均保留；仅维护六处guard与两份新v2 successor后，独立规格741/741通过，见[测试记录](test-reports/s3-synthetic-row-shared-2026-12-12.md)。这些结果不覆盖真实时间、文件安全/发布、来源/权限/trust、整包闭包或事务；42条完整AC/trace保持planned/not_run。

S3.25按 [ADR-0042](adr/0042-independent-synthetic-fixture-publication.md) 与[计划](test-plans/s3-independent-synthetic-fixture-v1.md) 独立核对人工两分片三occurrence及真零蓝图、原始字节/摘要、原生类型/顺序/负零、当次根安全定位与不可覆盖原语、身份约束清理。准备探针只证明明确记录的本机材料与原语，不称业务Red/Green；当前授权/trust、同runtime同control合格发布及真实时间/预算行为仍planned/not_run。

S3.25 后继按 [ADR-0054](adr/0054-synthetic-reader-minimal-slice.md) 与[计划](test-plans/s3-synthetic-reader-minimal-v1.md) 完成 reader 最小切片的真实 Red→Green：RT-01–22、RT-29、RT-30 共 38 项目标测试通过，覆盖同活 runtime/同 control 门夹具、当次根能力、严格 metadata、闭包/真零、逐行共享预算、时间/probe、末次资格与 disabled 操作；unit 1069/1069、spec 764/764、M0 372 OK、Docker 207 OK。受保护输入 v11/v12/v13 保留历史清单；RT-23–RT-28 与完整业务 AC/trace、真实平台/UAT/生产验收不升级，见[实现复核](reviews/s3-synthetic-reader-minimal-implementation-2026-12-18.md)。

S3.25 后继按 [ADR-0055](adr/0055-synthetic-publish-recovery-minimal-slice.md) 与[计划](test-plans/s3-synthetic-publish-recovery-v1.md) 完成 publish/recover 最小切片的真实 Red→Green：RT-23–RT-28 共 28 项目标测试通过，覆盖 publish 输入/预算/双生效点/no-replace、同 key 同事实复用与异事实冲突、每 output 单一原 operation ledger、recover 当前资格/次数时限/原 t0、`committed_same`/`conflict`/`not_committed`/`unknown` 与 `can_retry_original`；最终冻结测试在禁用态源码变体上 Red 27 failures/0 errors，修复后合成源目标 66/66（含 reader 38 项回归）、unit 1097/1097、spec 764/764、M0 `ok=385 warnings=1 failures=0`、diff-check 0；无缓存重建镜像后 Docker checks 容器内 unit 1097、spec 764、M0 `ok=215 warnings=1 failures=0`。受保护输入 v14→v15 successor 保留历史清单；首轮复核 B1/R1/R2/N1/N2 与复审 R3 已关闭，N2/N3 为非阻断观察。完整业务 AC/trace、真实平台/UAT/生产验收不升级，见[首轮复核](reviews/s3-synthetic-publish-recovery-implementation-2026-12-18.md)、[复审](reviews/s3-synthetic-publish-recovery-implementation-rereview-2026-12-18.md)与[补充](reviews/s3-synthetic-publish-recovery-implementation-rereview-r3-2026-12-18.md)。

S3.25 后继按 [ADR-0056](adr/0056-synthetic-publish-effect-identity-hardening.md) 与[计划](test-plans/s3-synthetic-publish-effect-hardening-v1.md) 完成 H01–H14 生效点加固的真实 Red→Green：父目录 fd 相对 no-replace、生效前父目录身份复核、`package_visible` 故障窗口与冻结 error_code 优先级、父目录 fd 完整暂存清理、`_published_exists` 确定缺失/无法核对区分；未加固源码 `cb28c948…` 上 Red 14 tests/20 failures/0 errors，修复后目标 80/80（14 新增 + 66 既有）、unit 1111/1111、spec 764/764、M0 `ok=397 warnings=1 failures=0`、diff-check 0；无缓存重建镜像后 Docker checks 容器内 unit 1111、spec 764、M0 `ok=217 warnings=1 failures=0`。受保护输入 v15→v16 successor 保留历史清单；实现复核 B=0/R=2/N=7，R1/R2 与 N1 经复审关闭，复审 B=0/R=0。完整业务 AC/trace、真实平台/UAT/生产验收不升级，见[实现复核](reviews/s3-synthetic-publish-effect-hardening-implementation-2026-12-19.md)与[复审](reviews/s3-synthetic-publish-effect-hardening-implementation-rereview-2026-12-19.md)。

S3.25 后继按 [ADR-0057](adr/0057-synthetic-runtime-observation-hardening.md) 与[计划](test-plans/s3-synthetic-runtime-observation-hardening-v1.md) 完成 O01–O09 观察项加固的真实 Red→Green：根 fd `fstat` 失败映射 `SNAPSHOT_CHANGED`、三处 close 隔离、深度 8 有界 fd 相对清理与 symlink 安全、重试账本同步、`_recover` 任意 `Exception` 捕获；未加固源码 `27051cde…` 上 Red 9 tests/11 failures/0 errors，修复后目标 89/89（9 新增 + 14 生效点加固 + 66 既有）、unit 1120/1120、spec 764/764、M0 `ok=409 warnings=1 failures=0`、diff-check 0；无缓存重建镜像后 Docker checks 容器内 unit 1120、spec 764、M0 `ok=219 warnings=1 failures=0`。受保护输入 v16→v17 successor 保留历史清单；实现复核 B=0/R=2/N=5，R1/R2 与 N1/N2 经复审关闭，复审 B=0/R=0。完整业务 AC/trace、真实平台/UAT/生产验收不升级，见[实现复核](reviews/s3-synthetic-runtime-observation-hardening-implementation-2026-12-19.md)与[复审](reviews/s3-synthetic-runtime-observation-hardening-implementation-rereview-2026-12-19.md)。

S3.25 后继按 [ADR-0058](adr/0058-synthetic-reader-close-isolation.md) 与[计划](test-plans/s3-synthetic-reader-close-hardening-v1.md) 完成 reader close 隔离的真实 Red→Green：`_read` 9 处 close 独立吞 `OSError`，成功路径保持 `read_complete`，SNAPSHOT/PACKAGE 首错码不被掩盖；未加固源码 `f5beb7de…` 上 Red 4 tests/13 failures/0 errors，修复后目标 93/93（4 新增 + 89 既有）、unit 1124/1124、spec 764/764、M0 `ok=415 warnings=1 failures=0`、diff-check 0；无缓存重建镜像后 Docker checks 容器内 unit 1124、spec 764、M0 `ok=221 warnings=1 failures=0`。受保护输入 v17→v18 successor 保留历史清单；Ready B=0/R=0/N=1，实现复核 B=0/R=0/N=1（N1 为 M0 计数时点差异）。完整业务 AC/trace、真实平台/UAT/生产验收不升级，见[实现复核](reviews/s3-synthetic-reader-close-hardening-implementation-2026-12-19.md)。

S3.25 后继最终整合按[报告](test-reports/s3-synthetic-source-final-integration-2026-12-19.md)对 ADR-0054–0058 技术链做纯验证与证据固化，不新增行为、不产生新 Red。27 项基线输入执行前后身份稳定；主机目标 93/93、unit 1124/1124、spec 764/764、M0 `ok=419 warnings=1 failures=0`、diff-check 0；无缓存重建镜像后 Docker checks 容器内 unit 1124、spec 764、M0 `ok=221 warnings=1 failures=0`。独立复核 B=0/R=0/N=5，R1/R2 已修订闭环。M0 计数为证据时点快照，不视为固定目标；业务 AC/trace、真实平台/UAT/生产验收不升级，见[独立复核](reviews/s3-synthetic-source-final-integration-2026-12-19.md)。

ADR-0059 后继按[报告](test-reports/input-identity-three-way-guard-2026-12-19.md)新增纯标准库守卫 `tools/input_identity_guard.py`，三向比对 baseline 声明/执行前/执行后输入身份，闭合最终整合复核 N1（既有 runner 仅两向比对）。旧两向实现上真实 Red 10 tests/6 failures/0 errors（含 G02 N1 核心），修复后目标 10/10、spec 774/774（764+10）、unit 1124/1124、M0 `ok=424 warnings=1 failures=0`、diff-check 0；无缓存重建 Docker checks unit 1124、spec 774、M0 `ok=221 warnings=1 failures=0`。守卫不接入 runner、不改产品源码/冻结证据，v18 清单原字节保留。Ready B=0/R=0/N=2（R1 修订），实现复核 B=0/R=0/N=3（B1 断链修订闭环）。M0 计数为时点快照；业务 AC/trace、真实平台/UAT/生产验收不升级，见[实现复核](reviews/input-identity-three-way-guard-implementation-2026-12-19.md)。

2026-12-21 按[准入缺口报告](test-reports/m1-full-acceptance-entry-gap-2026-12-21.md)核查 M1 完整验收准入：责任人（业务负责人/部署运维责任人）尚未指定、真实平台授权与商家样本尚未提供、14 项 M1 AC 完整口径未冻结、数据地域/个人信息约束待定，故 M1 完整验收当前不具备启动条件。M1 共 14 项 AC 全部 planned/not_run（7 项有本地合成子集测试路径、7 项路径未建立）。报告只盘点缺口并给出责任人最小提供清单，不升级任何 AC/trace、不伪造授权、不代签 UAT；独审原始 B=0/R=0/N=2，后续补记关闭 N-1。当前代码回归已复跑 unit 1124/1124、spec 774/774、M0 `ok=424 warnings=1 failures=0`；历史子切片专项数字未逐项重跑。本地合成 Green 不代签完整 M1；待责任人提供输入后按 ADR-0004 逐项 Ready→Red→实现→Green→复核。
