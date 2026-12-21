# 实施路线与阶段门禁

版本：v0.1。历史基线状态（2026-12-02，保留）：计划；当时仍在 M0 基线对齐，2026-12-02 静态复核已完成，草案尚未获业务批准。S1.1/S1.2、S2.1、S3.2 及 S3.3a–d 已有局部独立证据；S3.1 的历史 Red 未核验，不能标为 TDD 或 Done。2026-12-05，S3.3e 已完成 step_id 尾 LF 实际合同 Red、限定 OpenAPI 修订及独立 Green/Review，日期 checker 仅补充本地测试覆盖、不补称历史 TDD。该次单元744/744、规格351/351，原 S3.3d 保留检查的单字段兼容维护及首轮回归失败均保留证据，见[执行记录](test-reports/s3-event-envelope-edge-2026-12-05.md)。2026-12-07，S3.4a 取消命令与观察回执合同完成独立 Ready、有效合同 Red、限定 OpenAPI 修订及独立 Green/Review，目标174/174、单元744/744、规格525/525，见[记录](test-reports/s3-cancel-observation-2026-12-07.md)。同日 S3.4b 共享 token 格式完成旧合同 Red 和唯一 pattern 修复，目标29/29、单元744/744、规格554/554，见[记录](test-reports/s3-fencing-token-2026-12-07.md)。这不表示 M1 整体 Ready 或生产放行。

2026-12-21 当前状态：仓库指令指定活动里程碑为 M0，M0 三项静态 AC 已有技术签核。S3.25 synthetic reader/publish/recover 本地合成技术链按 ADR-0054–0058 完成并经最终整合复核，ADR-0059 输入身份守卫也完成复核；对应路线清单已同步为完成。该进展不关闭 ADR-0037 的真实来源 D1–D8 责任决策，也不升级完整业务验收。追踪表仍为 3 项 M0 passed、39 项业务 planned/not_run；M1 的 14 项 AC 全部 planned/not_run，完整 M1 验收准入缺口见[报告](test-reports/m1-full-acceptance-entry-gap-2026-12-21.md)及[独立核验](reviews/m1-full-acceptance-entry-gap-2026-12-21.md)。

2026-12-17 补充：CLI 组合根按 [ADR-0053](adr/0053-cli-defensive-result-boundaries.md) 完成限定范围防御性合同修订（结果对象精确类型、清理一次/失败优先、配置/源行深 JSON 局部递归分类），D01–D16 独立测试先观察真实 Red（14 项断言失败/0 errors），实现后目标 16/16、unit 1031、spec 764、Docker checks（Unit 1031 / Spec 764 / M0 `ok=207`）全绿，独立审查 R1/R2 关闭、无阻断；见[测试报告](test-reports/continuation-testing-2026-12-16.md)、[独审](reviews/continuation-quality-2026-12-16.md)与[Docker 记录](test-reports/continuation-docker-2026-12-17.md)。此项为既有 CLI 合同修复，不改变阶段配置与完整 AC/trace 状态。

2026-12-16 当前状态：M1 本地合成闭环的四个依赖子切片已完成并取得独立复核确认——[浏览器边界 v1+v2](test-reports/m1-browser-boundary-review-fixes-2026-12-16.md)、[有界采集与标准映射](test-reports/m1-bounded-order-collection-implementation-2026-12-16.md)（[复核 r2](reviews/m1-bounded-order-collection-implementation-2026-12-16-r2.md)）、[控制面 MySQL 摄取](test-reports/m1-control-plane-order-ingestion-implementation-2026-12-16.md)、[无界面 CLI 组合根](test-reports/m1-cli-composition-implementation-2026-12-16.md)。最后一项按 [ADR-0052](adr/0052-m1-cli-composition-and-ingestion-entry-contract.md) r2 冻结合同实现，C01–C16 主机 32/32、E01–E16 隔离容器 16/16、Docker checks Unit 1015 / Spec 764 / M0 `ok=195 warnings=1 failures=0` 全绿；独立复核原始 B=1/R=2/N=2 经处置后为 B=0/R=0/N=1。仅接受这些本地合成子集实现 Green；完整 AC-CLI-001-01、AC-DATA-001-01、AC-ADP-001-01、B11、完整 M1 与生产验收仍 planned/not_run，trace 仍 3 passed + 39 planned，未创建 commit。2026-12-15 状态段保留为历史快照：

2026-12-15 历史状态（保留）：依据 [ADR-0043](adr/0043-m0-baseline-acceptance-and-m1-entry.md) 与 [ADR-0044 第5节](adr/0044-m0-trace-migration-and-technical-exit.md#5-2026-12-14-最终整合复核规则)，REQ-WF-001 / AC-WF-001-00、REQ-EXEC-001 / AC-EXEC-001-00、REQ-OPS-001 / AC-OPS-001-00 三项 M0 静态验收在追踪表中为 `passed`，其余39项业务验收仍为 `planned/not_run`。主代理已于 2026-12-15 在[技术退出整合报告](test-reports/m0-technical-exit-2026-12-13.md)末节完成本轮限定范围的 M0 工程技术签核，M0 技术收口完成并进入 M1 首个切片准备；仓库当前 M0 配置保留，M1 候选仍未 Ready，需求草案尚未获业务批准。M1 首切片环境就绪探测见[环境报告](test-reports/m1-browser-environment-readiness-2026-12-15.md)，结论为 blocked/not Ready；同日按 [ADR-0046](adr/0046-m1-browser-dependency-and-sandbox-decision.md) 固定 `playwright==1.66.0` 并安装项目本地 Chromium 1259，但默认 sandbox 在工具沙箱与宿主复核中均被拒绝，按决策不以 `--no-sandbox` 绕过，切片保持 blocked/not Ready；实现合同 [ADR-0045](adr/0045-m1-browser-boundary-contract.md) 经独立审查 r1–r4 修订、r5 复审无阻断后冻结（仅合同文本）。随后 [ADR-0047](adr/0047-m1-browser-isolated-environment.md) 在隔离容器中完成默认 Chromium sandbox 与全通道网络隔离实测并经独立复核（0 阻断），环境进入 Ready（仅允许行为测试与 Red 观察）；B01–B15 行为测试 46 项已编写并观察有效 Red，[ADR-0048](adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md)/[fixture v2](test-fixtures/controlled-browser-v2.json) 已补充部分覆盖子项；实现尚未开始，M1 首切片未通过。本文历史切片中“42项全部 planned/not_run”、trace 原字节未变及检查数字等陈述，均保留为各自记录时点、三行迁移前的历史快照，不表示当前追踪状态。

## 1. 原则

先建立企业整体规范及契约，再按可验收切片实现。每个切片都执行“需求/验收 → 失败测试 → 实现 → 重构 → 独立验证”，不等所有业务功能写完才补测试。界面仅在 M3 开发。

完整时间估算在真实平台、人员投入、部署规模和支持矩阵确定后给出；当前不虚构工期或并发承诺。阶段完成以退出标准和证据为准。

## 2. 里程碑

| 阶段 | 输入与主要工作 | 交付物 | 退出条件 |
|---|---|---|---|
| M0 规范基线 | 用户目标、现状与待决项；需求、架构、数据、状态机、契约、安全和验收设计 | docs 全套、ADR、追踪矩阵、Schema 与示例、首个本地受控 fixture 规格、静态审查记录 | 相关规范、API 路径和错误语义一致且静态校验通过；关键需求全有 AC/计划测试；首个切片的本地 fixture、合成样本和网络边界已定义；各待决项有责任角色与冻结门禁。M0 的 JSON 解析/引用/静态边界检查不等于完整 Draft 2020-12 校验；不要求建 fixture、安装依赖、写行为测试或实现；不得声称已获业务批准 |
| M1 无 UI 核心 | 规范就绪的领域模型、受控 DSL、数据清洗/幂等、CLI、会话、平台适配；本地 fixture 与兼容验证 | 新 Python 项目及经兼容验证的依赖锁、先失败后实现的单元/真实依赖/Chromium 测试、授权平台采集结果（如授权已提供） | S2.1 DSL validator Ready 已完成：固定 JSON Schema Draft 2020-12 validator 并实测 Schema 元模式、示例实例与 OpenAPI Schema 关联；局部行为 Green、wheel 资源检查与独立代码 Review 已通过。完整阶段还需固定 fixture 的隔离和数据规则、单/多/空页与失效会话、真实依赖及 Chromium 验收。真实数据对账单独验收；缺少授权账号时平台适配项保留未验收，不阻断本地核心切片实现 |
| M2 集中控制 | M1 能力；API、权限、版本、outbox、调度、Agent 协议、租约、取消与恢复 | 控制服务、调度分发、认证 Agent、多节点运行与观测 | 越权、重复投递、重启、多调度竞争、旧租约、离线、故障恢复均验证；冻结首轮容量测试模型并实测容量基线，不作为生产承诺 |
| M3 可视化 | 稳定接口和 Agent 生命周期；Qt 画布、参数、任务、日志及人工接管 | PySide6 客户端、流程往返测试、客户端生命周期与安装预验证 | JSON/画布语义一致，UI 响应正常，权限在服务端生效，关闭/升级不破坏任务记录 |
| M4 企业发布 | 授权真实平台、支持矩阵、部署与质量目标已定 | 第二个平台接入报告、压力与稳定性/UAT、恢复演练、签名安装包、运维手册 | 关键需求有实测证据、无阻断缺陷、生产容量/SLO/RPO/RTO 目标已按确认的业务规模和部署条件冻结且实测达标、业务签收、运维就绪、升级回滚与干净安装通过 |

## 3. 推荐实现切片

1. S1.1：订单领域类型、可信归属、金额/时间/外部 ID 规则；S1.2：商品规范化与同批 ID 预检。两项纯值实现已有固定样本和局部证据，REQ-DATA-001 的采集/映射/持久化完整链路仍独立验收。
2. S2：DSL 结构及语义校验、受控动作、发布定义与配置引用。
3. S3：任务/步骤状态机、幂等数据写入、检查点与错误分类；ADR-0008 定义的 S3.1 现有纯转换核心已完成当前规格核对与独立回归，局部 19/19，但历史 Red 未核验。[ADR-0009](adr/0009-event-sequence-planning.md) 定义的 S3.2 事件批次序号/重放纯计划已按独立 Ready→实际 Red→独立 Green/Review 推进，局部 52/52。S3.3a 按 [ADR-0010](adr/0010-execution-evidence-contract.md) 修复事件信封与完成证据结构合同，不新增业务实现。S3.3b 按 [ADR-0011](adr/0011-step-event-projection.md) 实现七类步骤事件的单事件纯裁决，局部 168/168 并独立 Review 通过。业务决策人已选择 [ADR-0012](adr/0012-execution-lifecycle-decisions.md) D1a–D9 的方案 A；S3.3c 已按 [ADR-0014](adr/0014-step-batch-projection.md) 完成全批步骤纯计划的独立 Ready、275 项实际 Red、实现与独立 Green/Review；S3.3d 已按 [ADR-0015](adr/0015-event-batch-request-boundary.md) 完成原始请求接缝的独立 Ready、实际合同 Red、OpenAPI 修订及独立 Green/Review。完整服务状态矩阵、可信取消观察、失败重试和批次拒绝恢复仍须独立 Ready。纯计划和 Schema 合同不替代真实 MySQL 事务/CAS/隔离/恢复切片。
4. S4：独立 Playwright 执行、会话隔离、人工等待、受控站点分页。
5. S5：真实商家只读适配、CLI、后台导出对账。
6. S6：控制 API、用户/节点鉴权、RBAC、不可变版本及审计。
7. S7：事务 outbox、调度游标、Agent 租约/fencing、心跳与冲突互斥。
8. S8：取消、超时、断线、旧节点拒绝、uncertain 核对和恢复观测。
9. S9：可视化编辑与人工接管客户端。
10. S10：扩展适配、容量、持续运行、灾备、构建签名及业务交付。

切片允许依据依赖细分，但不得为了赶阶段跳过相关安全和恢复测试。M1 使用本地授权执行场景验证领域边界；M2 正式多主体 API 前必须完成服务端鉴权，不允许对外暴露无鉴权接口。

## 4. 每个切片的门禁

- Ready：需求、AC、契约、数据影响和测试方案已一致；明确适用范围及外部依赖。
- Red：观察到预期缺失行为导致的测试失败；环境故障不算。
- Green：实现通过目标测试；未通过场景不隐藏、不跳过。
- Review：独立检查权限、事务、幂等、恢复、安全和规范符合性。
- Done：相关回归通过，追踪记录包含真实证据，运行说明及迁移同步更新。

CI、测试套件和报告在相应实现阶段建立，当前不能因为文档中出现这些名称就视为已存在。

## 5. 责任与交接

主代理维护基线和依赖；开发代理实现并提供自测；测试代理先定义验收再独立核验；审查代理检查边界和风险。业务负责人提供授权数据并签收真实 UAT；运维责任人验证生产部署、监控与恢复。

审查反馈应具体到文件、规范和失败场景。普通一致性修正直接处理；需业务决策的范围/目标变更在章程登记，不将未答复视为批准。

## 6. 当前清单

- [x] 按用户授权将旧实现移出主目录并保留校验归档。
- [x] 起草需求、架构方向、质量口径与阶段门禁。
- [x] 完成规范、契约和示例的静态一致性审查（2026-12-02：`tools/check_m0.py` 为 11 项 OK、1 条预期警告、0 项失败；`tests/spec` 的 11 项检查通过，详见 `docs/m0-review.md` §7.1）。此项完成 M0 静态规格复核，不代表草案获业务批准，也不代表 M1 Ready 或生产放行。
- [ ] 在真实平台 UAT 前确定首个授权平台、数据样本和业务负责人；该事项不阻断使用合成 fixture 的本地核心切片准备。
- [x] 复验 S1.1 本地 Python 3.12.15 / Poetry 2.5.1 与已有项目锁；其余切片兼容与支持矩阵仍待验证，不能扩大解释为完整环境就绪。
- [x] 识别已有 S1.1 订单/RecordScope 局部实现及测试；原 Red 顺序仅见历史计划，未在本轮独立核验。
- [x] 完成 ADR-0005 的 S1.1 边界规格审查 → 实际修复 Red → 实现 → 独立 Green/Review；最终单元 64/64、规格 17/17，无剩余审查阻断，见 [执行记录](test-reports/s1-order-boundaries-2026-12-03.md)。局部通过不等于完整 AC 通过。
- [x] 完成 S1.2 商品向量与时间/raw 必填草案合同评审 → 商品实际 Red → 实现 → 独立 Green/Review；保留原 64 项订单测试，新增商品 82 项，最终单元 146/146、规格 23/23，见 [商品执行记录](test-reports/s1-products-2026-12-03.md)。HTTP 映射/执行不在此项完成范围。
- [x] 修正公共模式静态证据：先将 fullmatch 改为搜索并观察 3 处静态失败，再增加绝对末尾约束；通过搜索匹配和原生 ECMAScript 探针复核，不宣称完整 Schema 验证。
- [x] 完成 S2.1 DSL validator Ready、行为 Green 与独立 Review：固定 Draft 2020-12 validator、实测元模式/示例/OpenAPI 关联及结构向量，按 ADR-0007 修正示例字段与计数语义；84 项局部行为单元通过，wheel 资源检查通过，独立代码 Review 无阻断。
- [x] 完成 S3.1 现有纯转换实现的当前规格核对、独立回归及边界测试补强：任务 24 条边、步骤 11 条边，局部 19/19、全量单元 249/249、规格 28/28，见 [S3.1 执行记录](test-reports/s3-state-machine-2026-12-04.md)。本轮未改业务实现；补充测试首次即 Green，历史 Red 未核验，不将此项标作 S3.1 TDD/Done。
- [x] 完成 S3.2 纯序号/重放计划的规格对齐与独立 Ready、52 项目标缺失实际 Red、实现及独立 Green/Review；目标 52/52、全量单元 301/301、规格 33/33，静态 26 OK/1 预期 warning/0 失败，见 [执行记录](test-reports/s3-event-sequence-2026-12-04.md)。本项不完成摘要生成、HTTP 事件接收、鉴权/租约、全局 ID 唯一、数据库事务或状态联动。
- [x] 完成 S3.3a 事件信封/完成证据结构合同修复：独立 Ready → 91 方法中 140 目标误判断言失败、0 errors → 仅修 OpenAPI → 独立目标 91/91；全量单元 301/301、规格 124/124，静态 27 OK/1 预期 warning/0 失败，见 [执行记录](test-reports/s3-execution-evidence-2026-12-04.md)。本项为 Schema 合同修复，不增加 src 业务实现，不声明完整状态/取消/检查点 Ready。
- [x] S3 内部事件/状态目标规格已按 ADR-0010/0011/0014/0017/0019/0020/0021/0022/0023–0025 分片定义并形成局部检查记录，涵盖事件信封、步骤投影、attempt 终结/重试、取消观察、incident、清扫及拒绝恢复。各切片的范围与证据见下方对应节点；不得据局部 Green 宣称完整 reducer、服务事务或 AC-EXEC-001-01 通过。
- [ ] S3 服务级验收仍待 Ready：ADR-0017、ADR-0019–0025 及 ADR-0060 已冻结相应内部目标合同，并经各自局部规格核对；这些结果不构成服务 Ready。ADR-0060 的 claim operation identity、状态迁移/版本矩阵及 JCS/SHA-256 摘要规范输入已通过内部协议 Ready，向量见[固定夹具](test-fixtures/s3-claim-response-recovery-vectors-v1.json)；跨语言 parser/hash 运行实现仍未验证。claim 的 Idempotency-Key 与 HTTP 200 committed snapshot / HTTP 204 no_candidate 已同步到 OpenAPI/Agent wire；进入服务实现前仍须完成其余 HTTP 冲突/未知/墓碑映射与可见性优先级、恢复查询/重传边界、verify/complete 与检查点/receipt 事务组、可信证据签发/验证、incident HTTP 接缝、物理表/索引/锁/CAS、幂等保留/墓碑及故障恢复合同；经独立服务 Ready 后再针对真实依赖执行行为 Red/Green/Review。AC-EXEC-001-01 继续 planned/not_run。

本路线图是当前状态索引。ADR-0019 §5 中“claim 没有 Idempotency-Key/恢复协议尚未冻结”的句子保留为该 ADR 冻结时的历史合同，不应解释为当前 wire；现行 claim wire 与内部协议状态以 ADR-0060、OpenAPI 和 Agent 协议为准。历史测试计划、评审报告和执行记录同样保留其生成时的基线口径。
- [x] S3.3b 单步骤事件纯裁决：按 [ADR-0011](adr/0011-step-event-projection.md) 完成独立 Ready、168 项缺失 API 实际 Red、实现及独立 Green/Review；目标 168/168、全量单元 469/469、规格 128/128，见 [执行记录](test-reports/s3-step-event-2026-12-04.md)。仅返回步骤状态/版本与停止/隔离意图，不替代上一项的完整外层门禁；8 项上下文与 42 条完整 AC/trace 保持 planned/not_run。
- [x] 按 [ADR-0014](adr/0014-step-batch-projection.md) 完成 S3.3c 纯 step-only 全批 planner 的独立Ready、275项缺失 API实际Red、实现与独立Green/Review。250固定向量及冻结测试身份守恒，目标275/275、全量单元744/744、规格144/144，详见[执行记录](test-reports/s3-step-batch-2026-12-04.md)。仅输出内存变更，7项外层上下文及完整AC/trace仍planned/not_run，不能绕过服务门禁。
- [x] S3.3d 按 [ADR-0015](adr/0015-event-batch-request-boundary.md) 完成 attempt-only 与 step-only 原始请求接缝的独立Ready、实际合同Red、限定OpenAPI修订及独立Green/Review；目标201/201、全量单元744/744、规格345/345，M0静态30 OK/1预期warning/0失败。共享账本和认证/租约/缓存等服务门禁继续单列planned/not_run，不提前新增服务实现。
- [x] S3.3e：按 [ADR-0016](adr/0016-execution-event-wire-edge-contract.md) 完成独立 Ready、七类 step_id 尾 LF 实际合同 Red、单一 pattern 修订及独立 Green/Review。目标5/5、单元744/744、规格351/351；日期29向量与裸checker对照、ECMAScript18向量及旧保留检查精确归一化/负向变异均单列证据。测试checker不代表生产运行时格式校验，日期部分不补称历史TDD，完整AC/trace保持planned/not_run。
- [x] ADR-0012 方案 A 的 M0 内部目标规格已分片冻结：取消命令/观察结构见 ADR-0017，attempt 终结与安全重试见 ADR-0019，终结确认/清扫见 ADR-0020/0022，incident 接收见 ADR-0021，step 服务联动与拒绝停止/持久交接见 ADR-0023–0025；对应需求、领域和协议已有局部同步记录。
- [ ] 服务切片准入仍未完成：内部 claim 恢复协议已按 ADR-0060 通过规格 Ready，但真实服务实现合同仍须形成可执行的完整矩阵。为该协议完成 HTTP 路由/头部/响应与错误映射、同 key 等待行为、稳定 Agent 主体与吊销接缝、canonicalization 向量、墓碑/保留及提交未知恢复合同；为 ADR-0021 incident 目标定义 HTTP 路由/DTO、拒绝与接收组合响应、查询结果区分、当前授权和可信证据签发/验证接缝；为 ADR-0023–0025 事务目标冻结物理表/索引/锁/CAS、提交未知与崩溃恢复方案，并补齐 verify/complete、检查点/receipt 事务组。完成独立服务 Ready 后再开展真实依赖行为 Red/实现/复核。内部协议 Ready 不代表服务 Ready、真实 MySQL 验收或 AC-EXEC-001-01 通过。
- [ ] 完成完整新系统业务测试、真实浏览器与商家验收。
- [ ] 由适用业务/平台/安全与数据治理责任人完成 S3.20 的 D1–D8 决策及证据；在每项适用来源范围的身份、完整性、授权、信任、预算和拒绝路径核验前，不开放相应真实读取/验证实现 Ready。
- [x] S3.21 按 ADR-0038 完成本地合成内容源技术规格与38组计划场景的独立复核，五类初审问题已在规格层收口；场景仍 planned/not_run，未开放实现 Ready。
- [x] S3.22 按 ADR-0039 完成单条给定 synthetic JSONL 的独立 Ready、38项实际缺模块Red、有限实现和独立Green/Review；最终源码目标38/38、单元939/939、规格741/741，独审42项关键探针通过；完整读取器/发布器与生产验收不升级。
- [x] S3.23 按 ADR-0040 补齐运行器精确接口、当前授权/trust 控制形状、故障点、关闭/清理责任和原操作恢复预算；技术规格与平台实测分别独立复核，不计业务 Red/Green。
- [x] S3.24 按 ADR-0041 完成私有共享node/text账本与可中断解析微步，保持0039公开行为；实际35项缺失API Red后有限实现与独立Green/Review，新35/35、兼容38/38、单元974/974、规格741/741通过，见[执行记录](test-reports/s3-synthetic-row-shared-2026-12-12.md)。真实时间与完整reader仍独立门禁。
- [x] S3.25 按 ADR-0042 完成独立人工非零/真零夹具、当次两根18项有限原语、字节/闭包/行序核对及临时材料清理，见[执行记录](test-reports/s3-independent-synthetic-fixture-2026-12-12.md)。未实现runtime/control或合格发布，根能力不得移用，完整reader未Ready。
- [x] S3.25 后继 synthetic reader/publish/recover 技术链：按 ADR-0054–0058 完成 reader、publish/recover 与运行观察/关闭隔离加固；2026-12-19 最终整合报告记录主机 unit 1124/1124、spec 764/764、M0 `ok=419 warnings=1 failures=0`，无缓存重建 Docker checks 中 unit 1124/1124、spec 764/764、M0 `ok=221 warnings=1 failures=0`，输入身份稳定；独立复核 B=0/R=0/N=5。按 ADR-0059 补强三向输入身份守卫并独立复核 B=0/R=0/N=3。均为本地合成技术证据，不关闭 ADR-0037 的真实来源 D1–D8 决策，不升级完整业务 AC/trace、真实来源/事务、商家 UAT 或生产验收；证据见[最终整合报告](test-reports/s3-synthetic-source-final-integration-2026-12-19.md)、[最终整合复核](reviews/s3-synthetic-source-final-integration-2026-12-19.md)、[输入身份守卫报告](test-reports/input-identity-three-way-guard-2026-12-19.md)及[独立复核](reviews/input-identity-three-way-guard-implementation-2026-12-19.md)。
- [x] M0 静态文件补齐：按 [ADR-0043](adr/0043-m0-baseline-acceptance-and-m1-entry.md) 补齐三个原计划规格测试，独立目标18/18、单元974/974、规格759/759通过，人工语义及四类内存状态变异已独立核验，见[报告](test-reports/m0-baseline-acceptance-2026-12-13.md)与[独审](reviews/m0-baseline-acceptance-2026-12-13.md)。trace 和旧保护项保持原字节，实际静态证据单列。
- [x] M0 工程技术签核（2026-12-15）：按 [ADR-0044](adr/0044-m0-trace-migration-and-technical-exit.md) 第5节，主代理在[退出整合报告](test-reports/m0-technical-exit-2026-12-13.md)末节签署本轮限定范围的工程整合决定；独立审查无剩余阻断，收尾检查与证据见报告末节。仅覆盖三项 M0 静态 AC 与精确三行迁移，不构成业务批准、M1 Ready 或生产放行。
- [ ] M1 完整验收准入仍未满足。M0 三项静态 AC 已受控迁移为 passed，追踪表其余 39 项业务 AC 仍为 `planned/not_run`。本地合成环境已按 ADR-0047 进入 Ready，M1 的四个本地合成依赖子切片及后续 synthetic source 技术链已完成局部实现和独立复核，详见上列节点。M1 的 14 项完整业务 AC 仍全部为 `planned/not_run`；责任人任命、真实平台授权与样本、完整验收口径和 B11 注入范围、数据地域与个人信息规则仍缺。按[准入缺口报告](test-reports/m1-full-acceptance-entry-gap-2026-12-21.md)，待责任角色提供适用输入后逐 AC 继续 Ready/验收；本地合成 Green 不升级完整 AC、UAT 或生产状态。

- [x] M1 本地合成闭环四个依赖子切片（2026-12-16）：受控浏览器边界 v1+v2、有界订单采集与标准映射、控制面 MySQL 摄取、无界面 CLI 组合根均完成规格冻结、行为 Red、实现 Green 与独立复核；CLI 子切片复核处置后 B=0/R=0/N=1，Docker checks 与主机回归全绿。仅接受本地合成子集实现 Green；完整业务 AC、B11、真实平台授权、业务 UAT、完整 M1 与生产验收仍 planned/not_run，trace 保持 3 passed + 39 planned；见[CLI 实现报告](test-reports/m1-cli-composition-implementation-2026-12-16.md)与就绪报告 §11。

S3.4a 已按 [ADR-0017](adr/0017-cancel-command-observation-contract.md) 完成取消命令与观察回执的局部合同 Ready、有效 Red（174方法、146目标失败、0 errors）、限定 OpenAPI 修订及独立 Green/Review；目标174/174、全量单元744/744、规格525/525，见[执行记录](test-reports/s3-cancel-observation-2026-12-07.md)。四个 DTO、用户取消/Agent 观察路由及 heartbeat/complete/status 扩展已具离线结构证据；claim 的账号锁优先顺序已同步。首轮测试权限误断言、首次全回归两处旧门禁不兼容及维护时遗漏路径参数的失败均保留。原历史摘要不改，精确撤回获准增量后继续守恒。

S3.4b 已按 [ADR-0018](adr/0018-fencing-token-wire-format.md) 完成共享 FencingToken 的独立 Ready、23处尾 LF 误接受实际合同 Red、唯一 pattern 修复及独立 Green/Review：目标29/29、1127次完整标量/对象检查、单元744/744、规格554/554，见[执行记录](test-reports/s3-fencing-token-2026-12-07.md)。首轮全量规格的1处旧摘要门禁失败已保留；精确断言新 pattern 并仅撤回该字段后，仍核验 S3.4a 增量及原历史摘要。下一最小 M0 工作为服务状态/事件矩阵、重试预算、incident/检查点与 receipt 预算的规格冻结。已明确的取消观察传输结构不等于可信观察已运行；身份/租约、不可变水位、同 key/新 key 竞争、unknown/quarantine、真实 MySQL 和完整 AC/trace 仍 planned/not_run。

S3.5a（2026-12-08）按 [ADR-0019](adr/0019-attempt-event-and-retry-matrix.md) 细化三个 attempt 事件的活动源态、已知失败与 job uncertain 的分层、安全重排及次数预算。主链为 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-DATA-002；[测试计划](test-plans/s3-attempt-event-matrix-v1.md) 和固定合成矩阵只供静态规格核对，不定义 reducer/DTO 或服务实现。max_attempts 包含首次，attempts_started 只在新 claim 创建并提交 attempt 时增加；关闭失败 attempt 或安排 queued 不重复扣减。waiting_human/取消态不得直接重排，安全停止或结果结清证据不足时必须保留 job uncertain/账号隔离。

本轮目标为完成该矩阵的独立规格审查、主文档同步及静态检查；这些检查不称业务 Red/Green。后续仍先冻结可信事实、终结后 complete/清扫权限、step→job/attempt 联动、incident 接收与恢复、退避/deadline/检查点和 receipt 预算，再为相应实现另行 Ready→实际行为 Red→独立 Green/Review。claim 响应丢失关联和 MySQL 事务/崩溃恢复未冻结或未执行；完整42条 AC/trace、浏览器/商家 UAT 和生产验收保持 planned/not_run。

该目标已完成独立规格核对和静态验证：目标5/5、完整单元744/744、完整规格559/559，M0为62项OK、1条预期warning、0失败；锁与差异格式检查通过，见[执行记录](test-reports/s3-attempt-event-matrix-2026-12-08.md)。ADR/fixture的原草拟标记作为冻结输入保留，本次规格核对结果以执行记录及[独立审查](reviews/s3-attempt-event-matrix-2026-12-08.md)为准；不表示业务批准、完整服务Ready或生产验收。

源材料及标准参考将在依赖与接口冻结时记录版本；不以无法核实的外部链接或空模板充当规范依据。

### S3.5b 历史终结同结局确认（2026-12-08）

按 [ADR-0020](adr/0020-terminal-attempt-confirmation.md) 继续 M0，关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。本轮目标是补齐 failed/uncertain 事件已关闭 attempt 后仍需 complete 的权限接缝：原认证主体、历史 fencing/关闭代次、有限确认窗口、原终结证据和最新水位核对；响应 job/锁字段保留原终结快照，不覆盖后续重试或调和。首确认只增加确认元数据及旧 attempt version，封普通事件账本，其余资源不变。具体静态检查及独立审查另行记录，不称业务 Red/Green。

终结后清扫仍须独立冻结；未来授权只能在首次确认前使用，未 started 就终结的 attempt 不伪造旧 planner 前提。确认后的在途结果/新风险走独立 incident/授权恢复，不能因封账丢弃。下一步先冻结 incident 接收/拒绝/响应丢失与恢复，以及终结后清扫的专用权限，再对完整 step→job/attempt 联动、退避/deadline/检查点/receipt预算和真实 MySQL 分切片 Ready/TDD。窗口实际配置、幂等规范化/保留、可信证据和业务 UAT 继续单列，完整42条 AC/trace 保持 planned/not_run。

### S3.5c 独立安全 incident 接收与恢复（2026-12-08）

按 [ADR-0021](adr/0021-safety-incident-admission-and-recovery.md) 推进 M0，主链 REQ-EXEC-004 → AC-EXEC-004-02 → T-EXEC-004-02。开发负责内部准入/事务语义，测试独立维护[合成矩阵](test-fixtures/s3-safety-incident-v1.json)、[计划](test-plans/s3-safety-incident-v1.md)和静态检查，审查独立核对可信来源、跨租户与账号新持有者风险，主代理整合主规范。原事件批次拒绝、执行租约或确认窗口过期、普通账本封闭，均不能屏蔽经认证及原归属核验的可信新风险；风险独立登记和同账号安全屏障不消费普通序号、不改历史结局，也不声称浏览器已停止。

本轮仅冻结内部目标语义并执行静态核对，结果见[执行记录](test-reports/s3-safety-incident-2026-12-08.md)和[独立审查](reviews/s3-safety-incident-2026-12-08.md)，不称业务 Red/Green。HTTP DTO、可信证据验证、持久化索引/锁实现及真实 MySQL 故障测试须另行 Ready；授权调和、终结后清扫、完整 step→job/attempt 联动、deadline/检查点/receipt 和报告预算继续后续切片。完整42条 AC/trace、草案业务批准和生产验收状态不变。

### S3.5d 终结后受限步骤清扫（2026-12-08）

按 [ADR-0022](adr/0022-terminal-attempt-cleanup.md) 继续 M0，主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。只冻结已终结 failed/uncertain attempt 首确认前、无 active 时的独立有限清扫资格，允许按固定发布顺序分批清扫最早 pending 前缀。清扫新增事件推进旧步骤/水位，其他历史及当前资源不变；它既不是恢复执行，也不是解除隔离或安全停止证明。

本项细化 S3.5b/c 留下的清扫权限子范围；在途终态接收、完整 step→job/attempt 服务联动仍未冻结。开发仅写新 ADR，测试独立维护合成矩阵/静态测试/执行记录，审查独立核对，主代理同步规范。具体目标检查和独立审查结论另记，不称业务 Red/Green，不将内部规格核对升级为服务 Ready。后续先冻结真实服务所需可信资格、窗口、幂等规范化/保留和恢复 wire 接缝，再 Ready/TDD；claim 响应丢失关联、检查点/receipt预算、授权调和、MySQL并发/崩溃、Agent/浏览器/商家UAT与生产验收保持未完成，完整42条AC/trace仍planned/not_run。

本轮85个合成案例及18项未执行上下文已完成独立核对，目标静态检查14/14、完整规格595/595通过，[独立审查](reviews/s3-terminal-attempt-cleanup-2026-12-08.md)无剩余规格阻断。源码、wire、示例、trace及历史ADR守恒，保留单元基线744/744；未重复业务实现或运行真实事务。历史水位、never-started多批与缓存响应旧水位的规格修订，以及新证据路径兼容Docker上下文的维护均见[执行记录](test-reports/s3-terminal-attempt-cleanup-2026-12-08.md)。未构建或运行新Docker镜像。

### S3.6 成功活动步骤批次的联动与回滚边界（2026-12-08）

按 [ADR-0023](adr/0023-step-service-state-linkage.md) 继续 M0，主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-HUM-001、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。冻结七类步骤事件在成功活动批次内到 job/attempt/账号锁的目标联动：waiting/resumed 同步人工等待，failed/活动 cancelled 只保存停止屏障并保留公开源态，uncertain 同事务关闭 attempt、传播 job uncertain 和隔离账号。最后步骤成功不替代 complete，取消后不允许新 started/waiting/resumed。

活动停止后的清扫需重新核验当前租约/held 绑定及逐项授权；本批 uncertain 关闭后的 pending 后缀使用绑定原完整请求的事务内资格，不依赖未来独立窗口；关闭已提交后的下一请求只能按 ADR-0022 的独立有限资格。每新增事件累计步骤/水位及实际改变的聚合版本，wait→resume 不能抵销版本；后项非法使普通批次全部回滚。没有可信新风险的已知安全停止不能伪造 incident，拒绝后的独立持久停止屏障/恢复仍阻断服务 Ready。

开发、测试、审查继续分离写范围，主代理同步主规范；本轮固定合成矩阵、静态检查和独立审查结果另记，不称业务 Red/Green。服务可信事实/资格、拒绝恢复、完整 complete、规范化/保留、claim 响应丢失、deadline/检查点/receipt 预算及真实 MySQL 并发/崩溃须后续独立 Ready/TDD；完整42条 AC/trace、Agent/浏览器/商家 UAT、Docker 新构建和生产验收仍未完成。

最终111个合成案例、9份完整历史上下文和28项未执行运行上下文已核对，目标14/14、全规格609/609通过。审查另从35个正向案例独立推导源历史与逐事件联动，无差异。首轮108例通过及后续事实矛盾补强的静态失败均保留，最终身份和执行边界见[测试报告](test-reports/s3-step-service-linkage-2026-12-08.md)及[独立审查](reviews/s3-step-service-linkage-2026-12-08.md)。源码和旧合同不变，沿用本轮已复跑的单元基线744/744；此项不关闭上述服务 Ready 阻断。

### S3.7 已拒批次的独立停止与拒绝恢复（2026-12-08）

按 [ADR-0024](adr/0024-rejected-batch-stop-and-recovery.md) 继续 M0，主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。本项只细化 S3.6 当时保留的合格已知停止前缀：完整普通结构/活动准入/全账本检查均通过，首个语义非法项前已有合法 failed/active cancelled，并有独立可信执行/启动绑定。普通全回滚释放 key/锁后，独立事务重新核验，只置原活动 attempt 的 stop 或记录原 attempt 已关闭；不补步骤、不隔离或改账号新持有者。

本轮目标为停止事实去重、首次 metadata/version、不可变拒绝裁决与恢复关联、独立 key 范围、缓存竞争和崩溃窗口的静态核对。既有隔离保持，可信新风险仍 ADR-0021；旧租约到期仅允许限权 stop，不授终结例外。开发起草新 ADR，测试独立维护固定矩阵/计划/测试/证据，审查独立复核，主代理整合规范并落盘已裁定的小修。测试与最终审查执行因原协作者工具不可用由新的独立协作者接续；原预审及执行历史保留。

最终105个合成向量及24项未执行运行上下文见[计划](test-plans/s3-rejected-batch-stop-v1.md)、[固定矩阵](test-fixtures/s3-rejected-batch-stop-v1.json)、[测试报告](test-reports/s3-rejected-batch-stop-2026-12-08.md)和[独立审查](reviews/s3-rejected-batch-stop-2026-12-08.md)。目标06为18/18、全规格02为627/627通过；审查独立目标18/18，并对全部105例作2694项不变量断言，无差异。早期通过不代表最终身份，计数、历史与停止类型一致性的三轮静态失败均保留。T1/T2历史现显式核对等待、已关闭消费原序号、终态步骤、账号锁及新holder，不以零增量掩盖非法源态。源码未变，沿用744/744单元基线。

两事务之间尚未持久交接的空窗、未提交 active 步骤修复/过期后终结、完整 complete、精确 wire/规范化/保留及真实 MySQL 并发/崩溃仍须后续 Ready；本项不声称关闭所有拒绝恢复。以上为静态规格核对，不称业务 Red/Green，完整42条 AC/trace、草案批准和生产验收状态不变。

### S3.8 拒收批次的持久交接（2026-12-09）

按 [ADR-0025](adr/0025-durable-rejection-handoff.md) 继续 M0，主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整结构、当前准入、全账本及私有试算先于普通写入；合格已知停止前缀后的语义拒绝在当前提交门禁仍有效时，仅原子保存 handoff、原 key marker、不可变拒因、首次 stop 及 audit/outbox，普通批次全不接受。原租约或身份在提交前失效时不得借早期资格提交；ADR-0024 另行限权路径及其提交前间隙保留。

handoff 提交后由当前受权服务维护物化原停止快照与恢复关联，不重跑业务、不二次增加 stop/version；原 Agent 撤销不使已提交义务消失，但阻止该 Agent 读取。worker 代次、证据信任、同/异摘要 key、跨 key 同事实、后来关闭/incident/newholder，以及 finalized 与缓存分离均须独立核对。开发只写新 ADR，测试维护新固定矩阵/计划/静态检查与执行记录，审查独立检查边界，主代理整合规范。

本轮固定向量和静态核对结果另记，不称业务 Red/Green。数据库身份/索引/CAS、当前授权与提交竞争、可信来源/规范化/保留、精确 HTTP 恢复、真实 MySQL 并发/崩溃、active 修复、在途结果、过期终结、完整 complete、Agent/浏览器/商家 UAT、Docker 新构建与生产验收仍须后续门禁；完整42条 AC/trace 保持 planned/not_run。

最终94个合成向量、20个planned/not_run运行上下文见[计划](test-plans/s3-durable-rejection-handoff-v1.md)、[矩阵](test-fixtures/s3-durable-rejection-handoff-v1.json)、[测试报告](test-reports/s3-durable-rejection-handoff-2026-12-09.md)与[独立审查](reviews/s3-durable-rejection-handoff-2026-12-09.md)。目标28/28、完整规格655/655通过；审查另以不导入测试oracle的脚本核对94例、2531项不变量，无差异。提交门禁、marker历史恢复、未提交/持久快照与finalized/cache读路径的两轮静态失败保留，早期通过不代替最终身份。36项保护输入及13项源码精确集合未变，沿用744/744单元历史基线，未重新运行单元。

### S3.9 attempt 级 receipt 预算与摄取恢复（2026-12-09）

主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；[ADR-0026](adr/0026-attempt-receipt-budget.md) 先冻结每 tenant/attempt 共享1000份 receipt、双层身份、新 key 当前准入与旧 key 只读恢复、预算拒绝/原子提交、最后槽位和 complete 成员竞争。该值来自既有完成请求的证据表示上限，不是生产容量或业务规模。取消/stop 后拒绝新 key records，不借在途 events 或历史确认授权摄取。

本轮仅推进 M0 内部规格及独立合成检查；无新 src、wire、Schema、示例、依赖或基础设施。85个固定案例及8组串行目标历史完成目标19/19；独立审查5777项断言0失败，详见[测试报告](test-reports/s3-attempt-receipt-budget-2026-12-09.md)和[独立审查](reviews/s3-attempt-receipt-budget-2026-12-09.md)。静态失败不称业务 Red，主代理最终整合回归另记。后续先冻结 receipt-step 可信绑定、完整 complete/检查点、精确规范化与授权、预算存储/CAS/锁序、错误/恢复查询及保留，再独立 Ready、观察真实缺失行为 Red、实现与 Green/Review；真实 MySQL、Agent/浏览器/商家 UAT、Docker 新构建、生产验收及完整42条 AC/trace 仍 planned/not_run。

### S3.10 receipt 与 persist 可信来源（2026-12-09）

按 [ADR-0027](adr/0027-receipt-persist-provenance.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 细化不可变来源和每步成员分区。服务核验固定发布定义、原 attempt、persist/entity/source 与同源运行输入；同 source、相同内容和数量都不能跨步骤互借 receipt。同 batch 异来源冲突；原 key 恢复保留原来源，新 key 仍满足当前普通门禁。新摄取的来源与业务/receipt/预算/响应/audit/outbox 同事务，步骤事件独立提交。

开发独占 ADR，测试独占新固定案例/静态检查/计划与报告，审查独立核对，主代理同步主规范。67个合成案例、目标13/13及完整规格687/687通过；独立审查338项断言0失败，另核对3组符号串行历史，见[测试报告](test-reports/s3-receipt-persist-provenance-2026-12-09.md)和[审查](reviews/s3-receipt-persist-provenance-2026-12-09.md)。这是静态核对，不称业务 Red/Green或真实并发；11项运行上下文未执行。当前 wire 无来源字段，本项不新增；无歧义传递/签发、标准输入权威身份、完整 verify/覆盖与 complete、检查点、实际存储/锁/CAS/故障恢复和迁移仍待 Ready/TDD。真实 Agent/浏览器/商家 UAT、Docker 新构建、生产验收及完整42条 AC/trace 保持 planned/not_run。

### S3.11 来源输入登记与上下文授权（2026-12-09）

按 [ADR-0028](adr/0028-origin-context-grant.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 冻结内部逻辑协议：受权控制面独立核验完整标准成员与执行来源，登记不可变输入身份；同源句柄共享授权组及代次。永久关闭、临时等待、组授权撤销和输入信任撤销分别裁决，原 key 历史恢复与 new-key 当前准入分开，提交点重验授权/信任代次。

开发只写 ADR，测试只写新[固定矩阵](test-fixtures/s3-origin-context-grant-v1.json)、[计划](test-plans/s3-origin-context-grant-v1.md)、静态检查与[报告](test-reports/s3-origin-context-grant-2026-12-09.md)，审查独立复核，主代理同步主规范和最终回归。76个合成案例及两类撤销的四组符号顺序不等于真实并发；执行结果与输入身份在报告及独立审查中分别记录，不称业务 Red/Green。

最终目标13/13、完整规格700/700通过；[独立审查](reviews/s3-origin-context-grant-2026-12-09.md)270项断言0失败，另独立复验目标13/13及完整规格700/700。旧审查会话触及工具轮次上限后由接续审查完成，不将预审提前计为通过；49项审查保护身份与13项源码集合匹配。

当前 wire 不新增 context 字段。可信执行验证根/成员验证器、精确编码防伪与身份规范化、HTTP/查询映射、真实 MySQL/锁/CAS/撤销竞争、完整 verify/complete/检查点和迁移仍须后续 Ready/TDD；9项运行上下文及完整42条 AC/trace 保持 planned/not_run。真实 Agent/浏览器、商家 UAT、Docker 新构建和生产验收未执行。

### S3.12 persist 实际输入成员覆盖（2026-12-10）

按 [ADR-0029](adr/0029-persist-member-coverage.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 收敛一个受限纯层：输入方先独立核验固定 persist、完整 receipt、实际 occurrence、来源登记和预算，再由 `assess_persist_coverage` 按固定七阶段顺序裁决逐步覆盖。测试修正后先取得 25/25 缺失 API Red，开发只实现标准库模块；收窄为24项原Red行为子集后，独立目标24/24、单元768/768、规格700/700及代码审查通过。局部通过不升级完整持久化、来源验证、HTTP/数据库或业务验收，完整 AC/trace 继续 planned/not_run。

### S3.13 成功完成的权威证据快照（2026-12-10）

按 [ADR-0030](adr/0030-successful-completion-evidence.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 细化完整成功证据的内部组合合同。每个 verify 的不可变见证只绑定实际局部读集；完成候选另核对固定全部步骤、最新水位、精确 R/逐步覆盖、当前信任及适用取消/安全门禁。缺匹配证据只拒绝候选并核对，不修改旧步骤或授权补证重跑。

开发独占新 ADR，测试独占新计划/合成案例/规格检查/报告，审查独立复核，主代理同步主规范。此项只做 M0 逻辑规格核对，不称业务 Red/Green，不新增 src、wire、依赖或基础设施；完整42条 AC/trace 保持 planned/not_run。下一门禁须为可信执行验证根及输入/分页/verify 验证器、证据签发绑定与 HTTP 映射确定可实现的 Ready 范围，再观察缺失行为 Red；真实 MySQL、完整 cancelled/检查点、商家 UAT 和生产验收继续单列。

最终109个合成案例、目标12/12、完整规格712/712通过；独立审查另核对241项断言无差异，详见[测试报告](test-reports/s3-successful-completion-evidence-2026-12-10.md)和[审查](reviews/s3-successful-completion-evidence-2026-12-10.md)。预审数据共享引用修正与首跑CSV字段错误如实记录为测试维护，不称业务 Red。八组串行符号历史仅核对所选偏序，不证明完整执行历史或真实并发。

### S3.14 受限验证权限、来源接纳与见证绑定（2026-12-10）

按 [ADR-0031](adr/0031-verification-authority-and-witness-binding.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，新增来源根/重算权限的精确作用域、独立接纳槽、非持久私有候选和唯一见证成功事件原子绑定。写授权撤销与根/实现/输入/见证信任分别裁决；缺真实根时相应路径禁用，不以内容自洽代替平台/分页来源。早期见证沿输出槽核对后来登记的当前信任，不开终态补证或自动重跑。

开发只写新 ADR，测试维护新计划/合成快照与静态检查，审查独立核对，主代理同步主规范。本轮不冻结新业务 API，不新增 src/wire/依赖/基础设施。三类 check 的实际标准快照形状、实体额外字段值规则、资源预算及来源映射尚未就绪；下一切片先选择一个精确内容验证 API 或真实来源适配根，独立 Ready 与实际缺失行为 Red 后再实现。签发防伪、HTTP/错误/查询/保留、物理锁/唯一约束/CAS/MySQL故障、完整 verify/complete/检查点、商家 UAT 与生产验收继续单列，完整42条 AC/trace 保持 planned/not_run。

2026-12-11 后继检查发现并修正来源规则/lineage类型与实体、producer原attempt/定义/固定步骤/输出槽，以及新接纳/同槽复用当前来源根授权的静态模型缺口。保留86项历史案例，增加35项后继案例，目标15/15、完整规格727/727通过；24及32处误接受失败均为静态模型修正证据，不称业务TDD。五项occurrence负例只约束fixture的合成pair编码，不冻结生产rows形状。详见[后继测试报告](test-reports/s3-verification-authority-2026-12-10.md)和[独立审查](reviews/s3-verification-authority-2026-12-11.md)。

已补齐ADR-0031 §7的有限提交未知合成恢复检查：未知或一次not_found不证明未提交，不授权换key/新动作；仅证明未提交且当前普通门禁仍有效时，才可对原请求作 retry_original 裁决。20个符号场景与库存/冲突边界见[后继报告](test-reports/s3-verification-authority-2026-12-10.md)，目标16/16、完整规格728/728、M0 142项OK/1条预期warning。该结果仍是静态模型检查，不证明权威未提交证明来源、自动重试预算或真实存储/恢复。实际来源根、精确快照编码与资源预算、完整verify/complete和生产验收仍按各自Ready门禁推进；42条完整AC/trace及7项运行上下文仍planned/not_run。

2026-12-11 最终独立复核另发现字段政策实体错配与固定内容来源错绑两处静态模型漏检。沿 ADR-0031 §3 既有规则补27个案例，先保存13处误接受失败，再限定修正内容模型；保留141个旧案例及来源、权限、内容三门职责，累计168个唯一案例。新目标5/5、原目标16/16、完整规格733/733通过，过程见[独立测试报告](test-reports/s3-verification-authority-final-2026-12-11.md)，最终风险结论见[独立审查](reviews/s3-verification-authority-2026-12-11.md)。这些静态纠错不构成业务 TDD 或服务 Ready。下一实现切片仍先冻结单一纯内容函数的精确输入、不可变输出、错误及资源合同，独立 Ready 后再观察缺失行为 Red；本轮不据合成 rows 或来源事实自行冻结生产 API。

### S3.15 non_empty 给定内容纯层（2026-12-11）

按 [ADR-0032](adr/0032-non-empty-content-assessment.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 切出单一纯函数，先固定原生快照适配合同、显式五预算、完整输入阶段顺序及不可变脱敏结论。开发独占新ADR与有效Red后的新模块，测试独占新计划/行为测试/报告，审查独占独立复核，主代理整合规范与受控保护基线维护。Ready只覆盖本地标准库纯层，真实来源根、其他verify、服务绑定/完成、HTTP/MySQL和生产门禁仍独立。

Ready冻结身份为72fdd80952f4fddbc10cdc0e6df54d741bb0409e9944c62bbbe4a6bf21a550aa，Python3.12.15与Poetry锁实测通过。随后实际取得30项缺模块断言Red、0 errors，才新增唯一纯模块；冻结测试未改，独立目标30/30、单元798/798及审查56项断言通过。首次完整规格6项精确源码集合失败保留，维护只追加新模块及受控guard传递摘要，旧证据与旧manifest不改；独立最终规格733/733通过，回归见[执行记录](test-reports/s3-non-empty-content-2026-12-11.md)及[审查](reviews/s3-non-empty-content-2026-12-11.md)。下一候选先细化required_fields/count或可信来源适配的精确合同，独立Ready后再TDD，不把纯函数自动接为服务资格。完整42条AC/trace仍planned/not_run，草案未标用户批准。

### S3.16 persist_count_equals_source 给定内容纯层（2026-12-11）

按 [ADR-0033](adr/0033-persist-count-content-assessment.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 冻结单个固定persist的计数内容裁决。内部重算完整source及原始receipt/输出，先有界适配再复用成员覆盖，固定source/p/成员均须一致；合法零通过不替代non_empty或实体字段检查。无新增wire、Schema、服务、见证签发或部署默认。

开发独占新ADR与有效Red后的新模块，测试独占计划/行为测试/报告，审查独占复核证据，主代理整合规范与必要源码清单维护。ADR冻结SHA为46e812a208f3359b08df15c087bf7d451232c38a7b26e0e3a1d195ee7eceb8ba；独立测试及审查均Ready，目标模块当时不存在，Python3.12.15与Poetry锁实测通过。随后取得38项实际缺模块Red，限定新增persist_count.py；独立目标38/38、单元836/836及86组审查探针通过。首次6项源码集合失败原样保留，主代理最小维护6guard及两份新successor后独立规格733/733通过，见[测试报告](test-reports/s3-persist-count-content-2026-12-11.md)及[审查](reviews/s3-persist-count-content-2026-12-11.md)。旧源码、冻结合同/测试、旧清单与trace不改；完整42条AC/trace保持planned/not_run，草案不标业务批准。下一候选先收敛required_fields的实体字段/额外值及精确预算合同，或真实来源适配根，再独立Ready/TDD；本轮不自动接入服务。

### Docker 递进切片（2026-12-04）

按用户要求加入 [ADR-0013](adr/0013-docker-development-checks.md)：本轮先检查镜像/Compose checks 的配置合同与真实构建运行；M1 在真实 MySQL 事务切片加入依赖容器，M2 再引入 Redis/Celery 与控制面进程，M4 完成镜像来源、目标架构、网络/持久化、备份恢复与生产发布验收。桌面 Agent 默认本机运行；无需为开发检查安装浏览器、UI 或创建后台服务。完整 AC/trace 不因配置完成而关闭。

## S3.17 required_fields 给定标准内容纯层（2026-12-11）

按 [ADR-0034](adr/0034-required-fields-content-assessment.md) 推进。开发独占新ADR及有效Red后唯一模块，测试独占新计划/行为测试/报告，审查独占独立复核，主代理同步规范和整合。先冻结版本字段政策、UTC/Z受限能力、完整快照及预算/首错，再TDD。完整42条AC/trace、服务/真实事务、商家UAT和生产验收继续planned/not_run，草案不标业务批准。

主代理已核对独立测试与审查Ready，冻结ADR SHA-256 fda168ced820b0ee519981d3a5f3100dd6b2bd2d7b3d9e4fc29de126f8c58d76、计划SHA-256 5c46c786b7cf697d96e15954a370b37e6dbf6ceb139440aa4a5a65b0dfe4a0c7；现有Python3.12/Poetry锁实测可用，冻结时目标模块/行为测试尚不存在。Ready见代码路径 docs/test-reports/evidence/s3-required-fields-content-ready-2026-12-11.json。现仅授权独立测试先写并运行实际缺失行为Red，未授权实现或完整服务；后继结果另记。

S3.17后继执行：独立续核59项冻结输入及37项实际缺模块Red后，主代理授权仅新增 required_fields.py；冻结ADR/计划/行为测试保持原字节。独立目标37/37、全单元873/873及214组风险探针通过。首次完整规格6项精确源码库存失败原样保留，主代理仅维护6处库存guard并追加两份successor及必要传递摘要，旧清单、原16项非缓存源码、终结确认guard与trace不改。独立最终规格733/733通过，实现审查见[测试报告](test-reports/s3-required-fields-content-2026-12-11.md)和[审查](reviews/s3-required-fields-content-2026-12-11.md)。冻结ADR保留其就绪前历史状态，本段及后继证据说明实际推进；不扩大UTC/Z业务字段纯层范围，完整AC/trace、真实来源/归属权限/事务、商家UAT和生产验收仍planned/not_run。

最终整合（2026-12-11）：独立实现审查无剩余局部阻断；M0静态195项OK、1条预期warning、0失败，现有Poetry锁检查All set!，git diff --check无输出，均exit0。warning为39条未来计划测试路径缺失。整合输入前后稳定，Red、首次Green（含库存失败）与最终Green共7份原始输出摘要读回匹配，最终60项测试输入身份一致；见[整合metadata](test-reports/evidence/s3-required-fields-content-integration-final-2026-12-11.metadata.json)与[采集器](test-reports/evidence/s3-required-fields-content-integration-2026-12-11.py)。195为该metadata生成前的扫描快照。只追加本段结果，不改变冻结合同/行为/测试；未安装依赖、运行Docker新构建、创建提交、发布、改用户配置或触及恢复归档。完整AC、服务、商家UAT和生产验收状态不升级。下一候选须先冻结实际原件取得与受权适配、可信来源根或见证绑定的精确合同，独立Ready后再TDD。

## S3.18 权威内容读取与受限适配边界（2026-12-11）

依据 [ADR-0035](adr/0035-authoritative-content-read-boundary.md)。本轮选择M0权威读取与受限适配逻辑合同。开发独占ADR，测试独占计划/合成fixture/新规格检查/报告，审查独占风险复核，主代理整合并冻结输入。先完成独立合同与oracle审查，冻结精确身份后再实际运行合成规格；不新增业务src、API或基础设施。 完整42条AC/trace保持planned/not_run，业务UAT/生产验收另列，草案不表示业务批准。

独立冻结后实际完成144个合成案例、22组串行顺序的目标8/8与完整规格741/741，独立风险探针58组通过。旧业务源码、已有测试、wire/Schema/示例、依赖与42条trace均保持原字节；本轮为有限M0逻辑核对，不称业务TDD。执行身份与范围见[测试报告](test-reports/s3-content-read-boundary-2026-12-11.md)及[独立审查](reviews/s3-content-read-boundary-2026-12-11.md)。下一实际读取切片仍须先明确存储/原件格式、清单发布验证依据、受权读取/映射实现及精确预算/恢复API，再独立Ready/TDD；真实来源、服务事务、业务UAT和生产验收不升级。

最终整合（2026-12-11）：M0静态扫描206项OK、1条预期warning、0失败；warning为39条未来计划测试路径缺失。现有Poetry锁检查All set!，git diff --check无输出，三项均exit0。整合输入前后稳定，四份冻结输入、独立测试原始输出与审查探针摘要已核对，见[整合metadata](test-reports/evidence/s3-content-read-boundary-integration-final-2026-12-11.metadata.json)。206为该metadata生成前的扫描快照；本段仅补录结果，冻结合同及检查保持原字节。本轮未新增业务源码，完整AC/trace、真实读取与服务事务、业务UAT及生产验收状态不升级。


## S3.19 给定原生快照无损对应纯层（2026-12-11）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，依据 [ADR-0036](adr/0036-native-content-correspondence.md) 收敛 ADR-0035 §4 中可独立实现的给定值对应检查。输入为两个 ADR-0032 原生快照及固定 source 和五项显式预算；分别完整验证后，核对 occurrence 清单和行序、完整 payload 类型/值、dict 插入顺序及有限 float 的 signed zero。封装键顺序不影响对应，合法空集可对应通过；拒绝只返回脱敏代码，不保留输入。

本轮先冻结精确 API、阶段/首错及预算合同，经独立测试与审查 Ready 后才写测试并实际观察缺失行为 Red，再授权唯一新模块实现。该纯层不读取原件、不证明来源/清单权威或实际全集，不取代必要元数据映射、权限/信任、真实存储与事务。开发、测试、审查写域分离；执行证据后续另记，完整42条AC/trace及服务、业务UAT、生产验收仍planned/not_run，草案不表示业务批准。


S3.19执行记录：冻结ADR SHA-256 64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5、计划7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048及28项行为测试后，独立实际缺模块Red为28 failures/0 errors，才授权唯一新模块。独立目标28/28、全单元901/901通过；首次规格回归6项精确库存失败已保留。主代理维护六处库存及两份新successor，首次最终回归另暴露遗漏的safety库存长度20→21，已单独补录该维护遗漏及失败，未改业务源码或冻结测试；最终规格与审查结果后续另记。见[测试报告](test-reports/s3-native-correspondence-2026-12-11.md)和[独立审查](reviews/s3-native-correspondence-2026-12-11.md)。完整42条AC/trace、实际原件读取/来源与受权适配、服务事务、业务UAT和生产验收状态不升级。


S3.19局部最终验证：独立最终完整规格741/741通过，目标28/28、全单元901/901与24组独立真实API风险探针通过。独立审查逆构六处库存维护均恢复原SHA，旧源码、旧manifest、wire/Schema/示例、依赖、trace及冻结ADR/计划/行为测试保持对应原字节；仅新增一个纯模块与受控库存变更。深6000及宽20k/200k实测仅为本机风险探针，不作生产容量或全局复杂度证明。给定值无损对应只完成ADR-0035的局部内容核对；实际原件/全部分片读取、权威发布/来源根、完整元数据映射和服务事务仍待独立Ready/TDD，完整AC/trace、业务UAT与生产验收不升级。

## S3.20 权威内容清单发布与完整枚举决策门禁（2026-12-12）

按 [ADR-0037](adr/0037-authoritative-manifest-publication-and-closure.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 登记 D1–D8 的责任角色、证据要求、未决拒绝路径和依赖/能力阻塞范围。决策覆盖权威发布来源与 scope、发布/读取授权、清单及输出修订身份、分片/occurrence 全集和结束证明、真实零、冲突与原 key 恢复、当前信任以及受控资源/隐私/证据保留。

本节点只建立可审计决策门禁，不冻结新协议，不预选平台、格式、凭据、存储或生产目标；不新增 fixture/行为测试、src、wire、Schema 或基础设施。D5未决只阻塞适用来源的零成员候选；D1–D4、D6–D8按 ADR-0037 的依赖映射阻塞其所需的真实读取/候选能力，给定值纯层不因此停用。REQ/AC/T链路仅表示追踪关联，AC-DATA-002-01 对应的真实 MySQL/outbox 事务测试仍 planned/not_run。下一阶段待适用责任人提供决定与可核验证据后，先同步规范并确定单一实现切片，再独立 Ready→实际缺失行为 Red→授权实现和独立 Green/Review。完整42条 AC/trace、真实服务/事务、业务 UAT 与生产验收仍 planned/not_run。


## S3.21 本地合成原件与受控清单内容源（2026-12-12）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，依据 [ADR-0038](adr/0038-local-synthetic-content-source.md) 将 ADR-0037 的 D1–D8 细化为一个明确受限的本地 synthetic 来源：独立受控 catalog、不可变包 revision、精确 manifest/JSONL、完整文件与 occurrence 闭包、唯一真零，以及分别核验的当前授权/证据信任和显式有限预算。SHA-256 只核对字节；本地闭包不代表商家全集或生产权威。

开发独占 ADR，测试独占[计划](test-plans/s3-local-synthetic-content-source-v1.md)与[报告](test-reports/s3-local-synthetic-content-source-2026-12-12.md)，审查独占[独立风险记录](reviews/s3-local-synthetic-content-source-2026-12-12.md)，主代理同步主文档。38组未来验收场景为 planned/not_run；本轮现有回归与文档检查不称发布器/读取器业务 Green。下一实现节点仍需冻结精确最小接口、授权/trust 夹具、POSIX 能力边界、故障注入与访问/清理策略，再独立 Ready → 实际缺失行为 Red → 有限实现 → 独立 Green/Review。真实来源决策、完整42条 AC/trace、服务事务、商家 UAT 与生产验收均不升级。


S3.21最终整合：独立技术规格审查通过，R1–R5已在规格层收口，发布器/读取器实现Ready仍未开放。测试角色实际执行现有单元901/901、规格741/741；它们不含新读取行为，38组未来场景仍planned/not_run。主代理在UTC 2026-12-12T05:13:37.179610+00:00至05:13:37.399769+00:00执行M0静态228项OK、1条预期warning、0失败及git diff --check退出0；warning仍为39条未来计划测试路径缺失。12份整合文档在该窗口内身份稳定，69份既有源码/测试/契约/锁/trace及检查配置与本轮保护基线一致，新四文档无行尾空白/tab问题。原始输出与输入身份见[整合证据](test-reports/evidence/s3-local-synthetic-content-source-integration-2026-12-12.json)；228为该metadata生成前扫描快照。此后仅补录本段，不改变ADR/计划/报告/审查或业务行为；未安装依赖、创建基础设施或提交，完整AC/生产验收状态不升级。


## S3.22 给定 synthetic JSONL 单行有界解码（2026-12-12）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，以 [ADR-0039](adr/0039-bounded-synthetic-row-decoding.md) 收敛 ADR-0038 有界解析的一个前置纯层：给定原生 bytes、固定 occurrence 与五项显式预算，解析单条 JSONL 并返回脱敏深冻结结果；copy_row 按需交付独立原生副本。只实现单行解码，不涉及文件、catalog、清单闭包、来源/权限/trust、恢复或服务事务。

开发独占 ADR/后续唯一模块，测试独占[计划](test-plans/s3-synthetic-row-v1.md)/新行为测试/[报告](test-reports/s3-synthetic-row-2026-12-12.md)，审查独占[风险审查](reviews/s3-synthetic-row-2026-12-12.md)，主代理整合。ADR SHA-256 6208613ab1f2d56794448695e729b03ea8d12db887e852330d90dea0c54fd112、计划86ccc1dda25300b549cb7d9b38b1dc29b6dc0eb5468fddf0959f579c61c7863e已在独立有限Ready后核对冻结。独立38项行为测试（SHA-256 52dddc4cdb162f273f7279a4e940cc114461c04fa1ab863e78664f914c67e566）已在UTC05:53:11.228708至05:53:11.301527观察真实Red：38 tests/38明确缺模块assertion failures/0 errors，exit1；[原始输出](test-reports/evidence/s3-synthetic-row-red-2026-12-12.txt) SHA-256 da0a0f2e6094e1fa6f41ddeefe80748fe9f7f7e6d9eac38dd7aae0742b44bc94，64输入身份前后一致。主代理与独审核验后仅授权新增synthetic_row.py；实现/Green结果另记。本层不开放ADR-0038完整读取器/发布器Ready，完整42条AC/trace、真实来源/事务、业务UAT和生产验收不升级。


S3.22 实现与独立回归已完成：38项测试先观察真实缺模块Red，唯一新增纯模块按冻结合同实现。初版 c52f 已通过目标38/38、单元939/939；规格首次6项源码库存失败在最小清单维护后741/741通过。开发与独审随后发现整数累积先加ASCII偏移再减48不满足临时最多+4bit的精确资源义务，主代理仅授权先计算digit再乘加的两行微修；源码最终SHA-256 bb53df3f13a8bb617b342378d5709ba035913100071e3cfa56ed9efdc96effbe。冻结ADR/计划/38项测试未变，修后再次独立目标38/38、单元939/939通过；6项旧hash失败亦完整保留，经只更新源身份/必要传递摘要与另存v2 successor后，最终规格741/741通过。最终[Green2](test-reports/evidence/s3-synthetic-row-green2-2026-12-12.json)和[规格复验](test-reports/evidence/s3-synthetic-row-final2-2026-12-12.json)分别留存原始输出、精确命令/UTC/exit和前后输入身份；没有覆盖原失败或初版通过证据。


最终独立实现审查无当前阻断：原审查角色因会话轮数上限中断后，由接替审查角色重新逐读最终源码、冻结ADR/计划/测试，独立实际重跑42项关键公开API探针并绑定bb53最终身份；深6000、6001位整数、surrogate/首错及number delimiter通过。探针原始输出与精确命令/UTC/身份见[独审证据](test-reports/evidence/s3-synthetic-row-review-probes-2026-12-12.json)，风险结论见[审查报告](reviews/s3-synthetic-row-2026-12-12.md)。6份旧guard仅库存/计数/路径维护，可逐字逆构原保护基线；109项保护中其余103项原字节未变，v2 successor仅当前源与必要传递摘要/修订记录，历史manifest和两轮失败均保留。前审查角色另报500组合与宽树内存检查，仅作为历史补充观察，不冒称最终角色持久执行证据。

下一节点仍是ADR-0038发布器/读取器的精确最小接口、当前授权/trust夹具、故障注入及本地访问/清理策略的独立Ready；本纯层成功不能证明文件取得前I/O预算、整包共享预算、catalog不可覆盖原子可见、清单闭包、真零、来源或事务。完整42条AC/trace保持planned/not_run。


S3.22最终整合：UTC2026-12-12T06:39:00.372796+00:00至06:39:00.671064+00:00，主代理实际执行M0静态239项OK、1条预期warning、0失败，git diff --check退出0。warning仍为39条未来计划测试路径缺失；239为创建本次整合metadata前的扫描快照。133项输入在该窗口身份稳定；109项原保护中103项逐字不变，6项仅获授权库存维护且逆构逐字匹配原基线；ADR/计划/38项测试和最终源码身份均核验相符。原始输出、命令、UTC和完整身份见[整合证据](test-reports/evidence/s3-synthetic-row-integration-2026-12-12.json)（metadata SHA-256 04ec8e6c21eac4a9c5c0fdef6d5fab05c9f13cc9311f29eefa48398013de46b4）。此后只补录本段，未更改冻结合同、测试或源码，未新增依赖、基础设施、提交或发布；本地纯层目标与生产验收分别记录。


## S3.23 本地 synthetic 来源运行接口与能力门禁（2026-12-12）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，按 [ADR-0040](adr/0040-synthetic-source-runtime-contract.md) 将ADR-0038发布器/读取器的下一Ready输入落实为精确运行合同：固定输出定位、独立当前操作授权与证据信任、受保护发布生效点、文件安全定位、共享I/O与payload预算、时间检查、稳定性核验及原key只读恢复。开发独占ADR，测试独占[计划](test-plans/s3-synthetic-source-runtime-v1.md)/[测试记录](test-reports/s3-synthetic-source-runtime-2026-12-12.md)/受限探针，审查独占[风险审查](reviews/s3-synthetic-source-runtime-2026-12-12.md)，主代理同步主文档与112项原输入保护审计。

本节点先完成技术合同和本机能力实测，不提前写src、改0038/0039或冻结行为测试。新业务场景仍planned/not_run；既有回归和平台原语探针不得冒称完整读取/发布Red/Green。共享node/text与逐解析步时间需要ADR-0039的未来内部接缝，不以逐行独立policy或完整树后计数替代；任何涉及既有纯层的后续改动仍须另行限定Ready与测试。技术规格通过、具体平台支持、局部实现Ready和完整42条AC/生产验收分别记录。

S3.23技术合同与独立计划已收口：开发、测试和独审读回一致，30组未来行为场景仍planned/not_run。平台仅保留13项本机原语观察；shell包装失败、socket PermissionError和补充项未执行均单列。单元939/939通过；首轮规格2项缺链失败已保留，计划/报告落盘后复验741/741。112项保护输入未变。下一节点为合格独立发布夹具、当次目标根能力绑定及共享ledger/逐步时间oracle，完成局部Ready后再实际Red与实现。完整AC、业务UAT和生产验收不升级。

S3.23最终整合：UTC2026-12-12T07:48:07.631322+00:00至07:48:09.913995+00:00，规格741/741、M0静态243 OK/1预期warning/0失败、git diff --check均exit0；warning仍为39条未来测试路径缺失。119项整合输入在执行窗口稳定，112项保护输入逐字未变；既有单元939/939结果独立保留。原始输出与精确命令/身份见[整合证据](test-reports/evidence/s3-synthetic-source-runtime-integration-final-2026-12-12.json)。243为该metadata创建前扫描快照，此后仅补录结果及报告中断操作者措辞，不更改合同、计划或业务行为。


## S3.24 私有共享行预算与可中断微步（2026-12-12）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，以 [ADR-0041](adr/0041-shared-synthetic-row-core.md) 收敛私有跨行node/text账本与可中断解析微步前置层。保持ADR-0039公开API、原生映射和既有38项测试；只授权改造synthetic_row.py，不新增runtime、callback或时钟。step-only截止不能替代ADR-0040 RT-17/18真实时间验收，完整reader Ready仍待合格独立发布夹具、当次目标根能力和实际clock接缝。

开发、测试与审查分别独占ADR/唯一源码、新行为测试与[计划](test-plans/s3-synthetic-row-shared-v1.md)/[报告](test-reports/s3-synthetic-row-shared-2026-12-12.md)、[独审](reviews/s3-synthetic-row-shared-2026-12-12.md)，主代理整合。原审查角色达到会话轮数上限后由接替角色重新读回冻结输入，未重开接口或削减门禁。局部Ready绑定ADR a3d483047568818ebfcd6b53c81be9689525fd73146ca26eb550ef09e28291d5、计划61f2e92bcd8c3aa85b87947a9ffa514e0f62759cd6d87d3c474f43cd00d16716；Ready不是业务批准。

独立35项新测试SHA-256 6ef274f0202734ee9fa0a57343a8f1ef5abe164992f3b18f9d188bf8553b3ebe，在UTC2026-12-12T08:37:46.918843+00:00至08:37:47.008389+00:00观察实际Red：35 tests/35明确缺_RowLedger私有API断言失败/0 errors，原模块正常导入。原始输出与精确命令、前后9项身份见[Red证据](test-reports/evidence/s3-synthetic-row-shared-testing-red-01-2026-12-12.json)。主代理与接替独审分别核验，106项原保护输入未变后才授权唯一源码实现，见[实现授权记录](test-reports/evidence/s3-synthetic-row-shared-integration-implementation-authorization-2026-12-12.json)。实现/Green和保护清单维护结果后续另记，完整42条AC/trace、真实来源、业务UAT与生产验收不升级。


S3.24局部收口（2026-12-12）：宽容器冻结的无中断重复扫描已在源码dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae消除；冻结ADR/计划/35项新测试与38项旧测试保持原字节。独立续测新35/35、兼容38/38、全单元974/974通过；微修后首次规格6项旧摘要失败完整保留，仅维护六处guard并新建两份v2 successor后，独立规格741/741通过。106项原保护中99项未变，变更仅唯一源码及六处guard；独审逐字逆构六处guard回原基线、核验旧manifest及最终probe02，并补查宽1000子容器定点中断，未发现剩余局部阻断。详见[测试报告](test-reports/s3-synthetic-row-shared-2026-12-12.md)、[开发续核](test-reports/s3-synthetic-row-shared-development-continuation-2026-12-12.md)及[独审](reviews/s3-synthetic-row-shared-2026-12-12.md)。

下一候选按ADR-0040先收敛合格独立发布夹具、当次目标根能力绑定和真实clock/整包预算oracle，再核定单次reader的独立Ready；本轮不开放reader实现，不把确定性step中断计为RT-17/18时间验收。完整42条AC/trace、真实来源与事务、商家UAT和生产验收仍planned/not_run；草案不表示业务批准。

最终整合：UTC2026-12-12T09:24:47.138036+00:00至09:24:47.402327+00:00，M0静态276项OK、1条预期warning、0失败，git diff --check退出0；177项整合输入窗口内稳定，四组独立续测raw/metadata摘要及最终源码身份已读回匹配。warning为39条未来测试路径缺失，276为生成本次metadata前的快照。首次整合静态已通过，diff发现本轮追加文档的两处EOF空行，已仅移除多余空行并保留首失败输出，再使用新runner/metadata复验。命令、UTC、退出码、原输出及输入身份见[最终整合证据](test-reports/evidence/s3-synthetic-row-shared-continuation-integration-final-2026-12-12.json)。此后仅补录本段，不修改冻结合同、源码或测试；未安装依赖、创建基础设施、提交或发布。

## S3.25 独立人工夹具与当次根能力准备（2026-12-12）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，按 [ADR-0042](adr/0042-independent-synthetic-fixture-publication.md) 准备固定两分片三occurrence及真零包，独立手写字节与预期闭包/类型/行序，在runner自有当次临时根实测必要安全定位、不可覆盖原语及受限清理。开发独占新ADR，测试独占[计划](test-plans/s3-independent-synthetic-fixture-v1.md)/蓝图/探针/[报告](test-reports/s3-independent-synthetic-fixture-2026-12-12.md)，审查独占[风险记录](reviews/s3-independent-synthetic-fixture-2026-12-12.md)，主代理维护114项原输入保护与整合。

本轮不改src或既有测试/合同，不引入runtime/control替身。材料可见仅称package_name_visible/catalog_name_visible，qualified_publication/runtime_present/control_present均为false；准备证据不能当同活runtime同control门发布、reader Ready或业务Red/Green。当次根销毁后能力不能转授下一运行器。实际结果随后留证，完整42条AC/trace、真实来源/事务、业务UAT与生产验收不升级。

S3.25实际执行与独审已完成：冻结ADR 702cb4c1、计划e745c681、蓝图3b884e8及脚本5821e5后，UTC10:48:56.180616至10:48:56.204881一次准备执行exit0。两根各9项共18项有限原语通过；非零/真零两包字节、hash、三方闭包与有序原生值相符，四事件严格包先catalog后；finally清理removed、0登记遗留、父根不存在。随后现有规格741/741通过，未重复unit，未产生业务Red/Green。独审核对68项与主代理114项原保护输入全部逐字不变，未维护guard；[报告](test-reports/s3-independent-synthetic-fixture-2026-12-12.md)与[独审](reviews/s3-independent-synthetic-fixture-2026-12-12.md)保存原输出、实际身份和局部结论。

下一候选为真实runtime/control生命周期和受保护发布接缝的精确独立Ready：未来工厂新建两空根、重测当次能力，独立fixture发布器在同活runtime同control门核当前主体/scope/revision/三trust后完成发布；真实clock、共享预算及故障oracle仍须冻结。当前prepared根已销毁，不能移用能力证据；完整42条AC/trace、真实来源/事务、商家UAT和生产验收均不升级。

## S3.25 后继 reader 最小切片（2026-12-18）

按 [ADR-0054](adr/0054-synthetic-reader-minimal-slice.md) 与[测试计划](test-plans/s3-synthetic-reader-minimal-v1.md) 完成单次 reader 最小切片：工厂/控制面/时钟/probe 骨架与 RT-01–22、RT-29、RT-30 的目标行为 38/38 Green；独立 Red、目标 Green、unit 1069/1069、spec 764/764、M0 372 OK 与 Docker 207 OK 均有证据。受保护输入经 v11→v12→v13 successor 维护，历史清单保留。RT-23–RT-28、真实来源/事务、完整业务 AC/trace、UAT 与生产验收保持 planned/not_run；见[实现复核](reviews/s3-synthetic-reader-minimal-implementation-2026-12-18.md)。

## S3.25 后继 publish/recover 最小切片（2026-12-18）

按 [ADR-0055](adr/0055-synthetic-publish-recovery-minimal-slice.md) 与[测试计划](test-plans/s3-synthetic-publish-recovery-v1.md) 完成 RT-23–RT-28：publish 双生效点与 no-replace、同 key 同事实复用/异事实冲突、每 output 单一原 operation ledger、recover 当前资格/次数时限/共享原 t0、`committed_same`/`conflict`/`not_committed`/`unknown` 与 `can_retry_original`。最终冻结测试在禁用态源码变体上真实 Red 27 failures/0 errors，B1 针对性 Red 复现旧实现 `_EvilKey.__eq__` 失败；修复后 publish 目标 28/28、合成源目标 66/66、unit 1097/1097、spec 764/764、M0 `ok=385 warnings=1 failures=0`、diff-check 0；无缓存重建镜像后 Docker checks 容器内 unit 1097、spec 764、M0 `ok=215 warnings=1 failures=0`。受保护输入经 v14→v15 successor 维护，历史 v14 清单保留。首轮复核 B1/R1/R2/N1/N2 已关闭；复审发现 R3（旧 Docker 镜像仅 1031 unit）经无缓存重建镜像关闭；N2 父目录/路径身份复核与 N3 外层异常防御边界为非阻断观察。完整业务 AC/trace、真实来源/事务、商家 UAT 与生产验收保持 planned/not_run；见[首轮复核](reviews/s3-synthetic-publish-recovery-implementation-2026-12-18.md)、[复审](reviews/s3-synthetic-publish-recovery-implementation-rereview-2026-12-18.md)与[补充](reviews/s3-synthetic-publish-recovery-implementation-rereview-r3-2026-12-18.md)。

按 [ADR-0056](adr/0056-synthetic-publish-effect-identity-hardening.md) 与[测试计划](test-plans/s3-synthetic-publish-effect-hardening-v1.md) 完成 H01–H14 生效点加固：publish 生效原语改用父目录 fd 相对 no-replace，生效前复核父目录身份（`_root_ok` → `_parent_ok` → `_publish_gate`），以 `package_visible` 分类故障窗口并按冻结优先级映射 error_code，`finally` 以父目录 fd 完整清理嵌套暂存，`_published_exists` 区分确定缺失与无法安全核对。未加固源码 `cb28c948…` 上真实 Red 14 tests/20 failures/0 errors；修复后目标 80/80（14 新增 + 66 既有）、unit 1111/1111、spec 764/764、M0 `ok=397 warnings=1 failures=0`、diff-check 0；无缓存重建镜像后 Docker checks 容器内 unit 1111、spec 764、M0 `ok=217 warnings=1 failures=0`。受保护输入经 v15→v16 successor 维护，历史清单保留。实现复核 B=0/R=2/N=7，R1（H01 静态守卫空转与公开签名覆盖）与 R2（H04/H07 trace 断言）及 N1 经复审关闭，复审 B=0/R=0。完整业务 AC/trace、真实来源/事务、商家 UAT 与生产验收保持 planned/not_run；见[实现复核](reviews/s3-synthetic-publish-effect-hardening-implementation-2026-12-19.md)与[复审](reviews/s3-synthetic-publish-effect-hardening-implementation-rereview-2026-12-19.md)。

按 [ADR-0057](adr/0057-synthetic-runtime-observation-hardening.md) 与[测试计划](test-plans/s3-synthetic-runtime-observation-hardening-v1.md) 完成 O01–O09 观察项加固：`_root_ok` 根 fd `fstat` 失败映射 `SNAPSHOT_CHANGED`、三处 close 隔离、`_cleanup_stage` 深度 8 有界 fd 相对清理且不跟随 symlink、既有 ledger 重试同步账本且 `retryable` 仅 `pending` 翻转、`_recover` 捕获任意 `Exception`（不含 `BaseException`）。未加固源码 `27051cde…` 上真实 Red 9 tests/11 failures/0 errors；修复后目标 89/89（9 新增 + 14 生效点加固 + 66 既有）、unit 1120/1120、spec 764/764、M0 `ok=409 warnings=1 failures=0`、diff-check 0；无缓存重建镜像后 Docker checks 容器内 unit 1120、spec 764、M0 `ok=219 warnings=1 failures=0`。受保护输入经 v16→v17 successor 维护，历史清单保留。实现复核 B=0/R=2/N=5，R1（M0 metadata 与证据不符）与 R2（O06 注入创建断言缺失）及 N1/N2 经复审关闭，复审 B=0/R=0。完整业务 AC/trace、真实来源/事务、商家 UAT 与生产验收保持 planned/not_run；见[实现复核](reviews/s3-synthetic-runtime-observation-hardening-implementation-2026-12-19.md)与[复审](reviews/s3-synthetic-runtime-observation-hardening-implementation-rereview-2026-12-19.md)。

按 [ADR-0058](adr/0058-synthetic-reader-close-isolation.md) 与[测试计划](test-plans/s3-synthetic-reader-close-hardening-v1.md) 完成 reader close 隔离：`_read` 9 处 `os.close` 独立隔离 `OSError`，成功路径保持 `read_complete`，正在传播的 `SNAPSHOT_CHANGED`/`PACKAGE_INVALID` 首错码不被改写。未加固源码 `f5beb7de…` 上真实 Red 4 tests/13 failures/0 errors；修复后目标 93/93（4 新增 + 89 既有）、unit 1124/1124、spec 764/764、M0 `ok=415 warnings=1 failures=0`、diff-check 0；无缓存重建镜像后 Docker checks 容器内 unit 1124、spec 764、M0 `ok=221 warnings=1 failures=0`。受保护输入经 v17→v18 successor 维护，历史清单保留。Ready B=0/R=0/N=1，实现复核 B=0/R=0/N=1（N1 为 M0 计数时点差异）。完整业务 AC/trace、真实来源/事务、商家 UAT 与生产验收保持 planned/not_run；见[实现复核](reviews/s3-synthetic-reader-close-hardening-implementation-2026-12-19.md)。

S3.25 后继最终整合按[报告](test-reports/s3-synthetic-source-final-integration-2026-12-19.md)验证 ADR-0054–0058 技术链：27 项基线输入稳定，主机目标 93/93、unit 1124/1124、spec 764/764、M0 `ok=419 warnings=1 failures=0`、diff-check 0；无缓存重建 Docker checks unit 1124、spec 764、M0 `ok=221 warnings=1 failures=0`。独立复核 B=0/R=0/N=5（R1/R2 已修订）。该节点只固化本地技术整合证据，不升级业务 AC/trace、B11 完整注入、真实平台授权、商家 UAT 或生产门禁；见[独立复核](reviews/s3-synthetic-source-final-integration-2026-12-19.md)。

ADR-0059 后继按[报告](test-reports/input-identity-three-way-guard-2026-12-19.md)新增纯标准库输入身份三向比对守卫，闭合最终整合复核 N1。旧两向实现上真实 Red 10 tests/6 failures/0 errors（含 G02），修复后目标 10/10、spec 774/774、unit 1124/1124、M0 `ok=424 warnings=1 failures=0`、diff-check 0；无缓存重建 Docker checks unit 1124、spec 774、M0 `ok=221 warnings=1 failures=0`。守卫不接入 runner、不改产品源码/冻结证据，v18 清单原字节保留、无需 successor。Ready B=0/R=0/N=2（R1 修订），实现复核 B=0/R=0/N=3（B1 断链修订闭环）。仅为工程/证据门禁加固，不升级业务 AC/trace、B11、真实平台授权、商家 UAT 或生产门禁；见[实现复核](reviews/input-identity-three-way-guard-implementation-2026-12-19.md)。

2026-12-21 按[准入缺口报告](test-reports/m1-full-acceptance-entry-gap-2026-12-21.md)核查 M1 完整验收准入：责任人尚未任命、真实平台授权与商家样本未提供、14 项 M1 AC 完整口径未冻结、数据地域/个人信息约束待定，**M1 完整验收当前不具备启动条件**。M1 共 14 项 AC 全部 planned/not_run（7 项有本地合成子集测试路径、7 项路径未建立）。报告只盘点缺口并给出责任人最小提供清单，不升级任何 AC/trace、不伪造授权、不代签 UAT；独审原始结论 B=0/R=0/N=2，后续补记关闭 N-1。当前代码回归实测 unit 1124/1124、spec 774/774、M0 静态 `ok=424 warnings=1 failures=0`；历史子切片专项数字未逐项重跑，见[核验报告](reviews/m1-full-acceptance-entry-gap-2026-12-21.md)。本地合成 Green 不代签完整 M1；待责任人按清单提供输入后，按 ADR-0004 逐项 Ready→Red→实现→Green→复核。
