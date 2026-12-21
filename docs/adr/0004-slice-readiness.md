# ADR-0004：按切片依赖定义 Ready 与兼容验证

状态：拟议，尚未获业务批准。2026-12-03 已复验 S1.1/S1.2 本地工具链与锁文件；S2.1 validator Ready、局部行为 Green、wheel 资源检查与独立代码 Review 均通过。详见 [S1.2 记录](../test-reports/s1-products-2026-12-03.md) 与 [S2.1 记录](../test-reports/s2-workflow-2026-12-03.md)。这不代表 M1 整体 Ready 或生产放行。关联：REQ-TEN-001、REQ-DATA-001、REQ-WF-001、AC-TEN-001-03、AC-DATA-001-01、AC-WF-001-00、AC-WF-001-01；实现及工具链约束见 [ADR-0003](0003-python-and-dependencies.md)。

## 背景

现有候选工具链以 Python 3.12 和 Poetry 为基线，但工作站当前可用 Python、各业务切片的依赖并不相同。若要求在任何业务代码之前先完成 Linux 控制面、MySQL、Redis/Celery 和 macOS/Windows/Linux 浏览器矩阵，会把后续阶段的依赖变成首个纯数据切片的前置条件，且可能在获得必要证据之前促使团队安装或搭建无关服务。另一方面，按切片推进不能削弱 DSL、持久化、调度、浏览器及生产发布各自的真实验收。

## 决策

1. Ready 与兼容冒烟按一个可追踪切片的实际依赖定义。Ready 前列明需求、AC、输入/输出契约、数据影响、测试方案、所需运行时/依赖和外部边界；只为该切片验证并固定其必要工具。依赖其他组件的切片在开始该组件实现前完成对应真实依赖冒烟。跨阶段集成和完整发布矩阵仍须在路线规定的阶段门禁完成。
2. **S1 纯领域数据值与规范化准备不依赖数据库、队列或浏览器。** S1 对应 REQ-TEN-001/REQ-DATA-001、AC-TEN-001-03/AC-DATA-001-01：使用固定合成样本和逐字段基准，先编写测试并观察目标行为缺失导致的 Red，再实现规范 ID、带租户/平台/店铺归属的领域值、Decimal 金额、时间/时区可追溯及缺失/未知值规则。S1 不得借机实现持久化、平台采集、工作流解释或外部副作用。

   **拟议切片分解：** 先以 S1.1 覆盖合成订单规范化与可信 `RecordScope` 归属值/复合键；商品规范化作为 S1.2，在其合成向量和字段预期另行评审后进行。两项纯值切片的部分覆盖不得将 `AC-DATA-001-01` 标为完成；该 AC 与追踪记录在商品/订单采集、映射及完整链路验收前保持 `planned/not_run`。本分解仍是拟议草案，不表示业务批准。
3. S1 仍须采用 ADR-0003 的候选 Python 3.12/Poetry 工具链；在实现前实测可用性、确定精确版本、创建并检查项目依赖锁，再执行 S1 的 Red/Green。若工具不可用或锁定失败，S1 保持未开始并报告阻断；不得临时以未经验证的全局 Python 版本替代基线，也不得把无关服务安装作为规避方式。
4. DSL 是独立的 Ready 切片：在相关 Red/实现之前固定 JSON Schema Draft 2020-12 validator，实测 Schema 元模式、示例实例和 OpenAPI 中流程定义的一致性，并记录工具、版本、命令和结果；对应 REQ-WF-001、AC-WF-001-01。Draft 2020-12 JSON Schema 校验属于 DSL Ready，不属于 S1 Ready。M0 静态检查、S1 规范化测试或 JSON 解析均不能代替。
5. 依赖边界和真实验收按本 ADR 的切片矩阵执行。Mock 只能用于适合隔离的单元逻辑，不能替代要求真实外部语义的验收。生产和支持范围只按 M4 已确认的部署、支持矩阵、质量目标及运行证据判定。

## 切片依赖与门禁

| 切片/阶段 | 关联需求与验收 | 开始实现前的必要验证 | 保留的后续验收门禁 |
| --- | --- | --- | --- |
| S1.1 订单纯数据值与规范化准备 | REQ-TEN-001、REQ-DATA-001；AC-TEN-001-03、AC-DATA-001-01 的订单子范围 | Python 3.12 与 Poetry 精确版本实测并固定；可复现依赖锁；固定合成订单样本的 Red/Green 测试方案。无需 Linux 服务、数据库、队列、浏览器或多 OS 矩阵。 | 只测试订单纯值及租户/平台/店铺归属值与复合键规则，不声明完整 AC-DATA 覆盖，也不声明已实现或通过运行时租户隔离；AC-TEN-001-03 的本地授权场景/查询集成仍须独立验收，持久化切片另做真实 MySQL 验收。 |
| S1.2 商品规范数据值与规范化 | REQ-DATA-001；AC-DATA-001-01 的商品子范围 | 先评审固定合成商品向量、逐字段预期、适用金额/时间规则及错误断言，再按 Python 3.12/Poetry 锁执行测试先行。 | 纯值证据不替代采集/映射及完整链路验收，AC-DATA-001-01 及对应追踪保持 planned/not_run；商品字段映射与平台语义仍由后续适配器验收。 |
| DSL 校验 | REQ-WF-001、AC-WF-001-00/01 | S2.1 Ready：固定 Draft 2020-12 validator，实测 Schema 元模式、示例实例及 OpenAPI Schema 关联；随后记录本地结构/语义拒绝的实际 Red。 | S2.1 仅验证已解析 DSL 的本地结构、引用、静态预算与核对链；运行输入、适配器授权、解释器、发布/运行契约、真实浏览器和完整 AC 仍待验收。 |
| S3.1 任务/步骤纯转换 | REQ-EXEC-001、AC-EXEC-001-01 的纯裁决子范围 | 依 [ADR-0008](0008-execution-state-transition-core.md) 核对状态枚举、允许边、显式 guard、版本输入、拒绝结果与测试计划；复用已有 Python 3.12/Poetry 工具链，无需数据库、队列或浏览器。新增业务行为仍须先观察有效 Red。 | 2026-12-04 已对现有实现独立回归并补强既有行为测试；历史 Red 未核验，不标作完整 TDD/Done。并发原子性、事件/尝试联动、持久化恢复及完整 AC 仍待后续切片，见 [执行记录](../test-reports/s3-state-machine-2026-12-04.md)。 |
| S3.2 事件序号/重放纯计划 | REQ-EXEC-001、AC-EXEC-001-01 的序号子范围 | 先独立核对 [ADR-0009](0009-event-sequence-planning.md)、协议/OpenAPI 描述、固定摘要向量与测试计划；复用现有 Python/Poetry，不新增数据库、队列或浏览器依赖；目标行为须先观察真实 Red。 | 纯层只比较给定 attempt 的完整可信历史，返回不可变新增计划；摘要生成、HTTP 幂等缓存、租约/权限、全局 ID 唯一、并发事务、状态联动和恢复必须后续单独 Ready/实测，完整 AC/trace 仍 planned/not_run。 |
| 数据库持久化/事务 | 相关数据、执行和调度需求；例如 AC-DATA-002-01 | 在确需数据库的切片开始前，准备与候选版本相符的 MySQL 环境并验证连接、迁移和该切片使用的事务/唯一性语义。 | M1 对实际核心 MySQL 契约做真实集成测试；不得以 SQLite 或内存数据库替代。M4 按批准生产部署验证配置、升级、备份恢复与运行目标。 |
| S3.3a 事件信封/完成证据合同修复 | REQ-EXEC-001；AC-EXEC-001-01 的字段结构子范围，相关未知/取消/检查点 AC 仅列后续门禁 | 按 [ADR-0010](0010-execution-evidence-contract.md) 独立核对未发布合同与向量，用现有固定 Draft 2020-12 validator 观察旧 Schema 目标误判 Red，再修 OpenAPI；不新增 src 行为或服务依赖。 | 合同实例 Green 不代表原始事件完整校验、receipt 全集/归属、类型到状态映射、取消可信证据或检查点事务 Ready；完整 AC/trace 继续 planned/not_run，业务实现须另有行为 Red。 |
| 浏览器适配与采集 | REQ-ADP-001、REQ-CLI-001；AC-ADP-001-01、AC-CLI-001-01 | 浏览器切片开始前验证受控 fixture 隔离、固定数据与真实 Chromium 启动/导航；该验证不前置于 S1。 | M1 真实 Chromium＋本地受控站点完成端到端验收；真实平台授权及业务 UAT 单独验收。M4 按支持矩阵验证目标部署与安装行为。 |
| S3.3b 单步骤事件纯计划 | REQ-EXEC-001；AC-EXEC-001-01 的步骤事件子范围 | 按 [ADR-0011](0011-step-event-projection.md) 核对七事件源态/事实、绑定、版本/错误优先级及取消/停止/隔离意图，独立审向量后观察缺失行为 Red；复用现有运行时，不新增服务。 | 单事件不实现或放行整批原子、重放过滤、job/attempt/账号锁传播、complete 终结或实际执行。下游接入需 ADR-0011 §5 完整外层 Ready/真实依赖实测；完整 AC/trace 保持 planned/not_run。 |
| S3.3c 完整步骤快照全批纯计划 | REQ-EXEC-001；AC-EXEC-001-01 的 step-only 批次子范围 | 按 [ADR-0014](0014-step-batch-projection.md) 独立审查完整快照、逐项绑定、顺序试算、停止后在途/清扫授权、错误优先级与安全拒绝；250 个固定案例预期独立一致后，已观察 275 项缺失 API 实际 Red，核验冻结身份后再实现。复用现有 Python/Poetry，无新依赖。 | 仅返回不可变内存计划，不证明证据来源、tenant/attempt/fencing 隔离、数据库 CAS/原子性、incident 屏障或 job/attempt/账号锁联动；服务合同另行 Ready，7 项外层上下文及完整 AC/trace 保持 planned/not_run。 |
| S3.3d attempt/step 请求结构接缝 | REQ-EXEC-001；AC-EXEC-001-01 的请求分支合同子范围 | 按 [ADR-0015](0015-event-batch-request-boundary.md) 独立审原始请求分类、重放边界、结构与冲突/缺口偏序、固定完整实例；Ready后以既有离线Draft 2020-12观察旧Schema误判Red，之后仅修OpenAPI获准对象。 | 不新增服务或纯reducer；Schema不能证明共享账本、真实409、缓存/租约/归属、unknown独立incident或MySQL事务；完整AC/trace继续planned/not_run。 |
| S3.4a 取消命令与观察回执合同 | REQ-EXEC-005；AC-EXEC-005-01 下的附属合同测试 T-EXEC-005-02 | 按 [ADR-0017](0017-cancel-command-observation-contract.md) 独立审 DTO/路由/认证声明、锁序、观察顺序、恢复及固定向量，实际旧合同 Red 后仅修获准 OpenAPI 增量；复用现有离线 validator。 | 只验证传输结构；身份/归属执行、当前租约、不可变水位、幂等缓存、取消竞争和真实 MySQL 仍须服务切片验收；完整42条AC/trace保持planned/not_run，共享FencingToken绝对末尾旧债另行修复。 |
| S3.4b 共享 fencing token 格式 | REQ-EXEC-003；AC-EXEC-003-01 下的 T-EXEC-003-01 格式子范围，关联 REQ-AGT-001 | 按 [ADR-0018](0018-fencing-token-wire-format.md) 独立核对49个固定向量、12处直接引用和22个完整模板；使用原始相对引用与离线 registry，真实旧合同 Red 后仅修共享 pattern。历史保留门禁须精确撤回该字段，继续验证原摘要与 S3.4a 增量。 | 格式合法不证明当前 token、单调性、整数比较、认证归属、租约或并发锁；请求与数据库宽度、HTTP/Agent 接收、真实 MySQL 和完整42条AC/trace继续planned/not_run。 |
| S3.5a attempt 事件与安全重试矩阵 | REQ-EXEC-001；AC-EXEC-001-01/T-EXEC-001-01 子范围，关联 REQ-EXEC-003/004/005、REQ-DATA-002 | 按 [ADR-0019](0019-attempt-event-and-retry-matrix.md) 独立核对源态、可信事实、安全失败分层、计数/版本/锁与固定向量；本轮只做规格静态自检，无业务实现/Red。 | 终结后确认权限、incident/step服务联动、退避/时限、检查点/receipt预算、claim响应丢失恢复和真实MySQL仍未Ready；完整AC/trace保持planned/not_run。 |
| 调度与队列（M2） | REQ-SCH-001、REQ-EXEC-002/005 等 | 进入相关调度实现前验证实际 Linux 目标环境上的 Redis/Celery 连接与该切片基本投递；不得前置于 S1 或不依赖队列的切片。 | M2 以真实 Redis/Celery 验收重复投递、重启、故障恢复、租约和多分发器竞争；M4 在已确认生产拓扑上验证运维和恢复目标。 |
| S3.5b 历史终结同结局确认 | REQ-EXEC-001；AC-EXEC-001-01/T-EXEC-001-01 子范围，关联 REQ-EXEC-003/004、REQ-AGT-001、REQ-DATA-002 | 按 [ADR-0020](0020-terminal-attempt-confirmation.md) 独立核对原绑定、有限资格、证据、水位、历史响应、确认版本和幂等边界；仅执行静态规格自检，不新增业务代码或宣称行为 Red。 | 清扫/incident、请求规范化/保留、有限期限实际配置、可信事实、服务认证/接收和 MySQL 并发/崩溃仍需各自 Ready 与真实行为验证；完整 AC/trace 保持 planned/not_run。 |
| 桌面与发行矩阵（M3/M4） | REQ-REL-001、REQ-UI-001；AC-REL-001-01 等 | 在桌面/发行切片开始前确定对应候选 OS、芯片和构建工具并实测；不要求 M1 S1 前完成全矩阵。 | 按已确认的支持矩阵完成干净安装、升级/回滚和浏览器组件验收；M4 生产候选及运维门禁仍须独立通过。 |

REQ-DATA-001 的纯数据测试不自动完成 AC-CLI-001-01 端到端闭环，也不完成数据库相关 AC；各场景仍按追踪矩阵分别记录状态和证据。

## 当前环境证据与状态

2026-12-02 的历史只读盘点显示 python3 指向 Python 3.15.0，shell PATH 未发现 Python 3.12 或 Poetry；该记录只描述当时状态。2026-12-03 针对 S1.1 的当前验证使用仓库虚拟环境 Python 3.12.15 和 Poetry 2.5.1（Poetry 可执行文件位于 /Users/jj/.local/bin/poetry）。poetry check --lock 返回 All set；单元测试、规格测试和 M0 检查的命令与结果记录在 S1.1 测试计划中。此验证满足当前 S1.1 所需的本机工具链与锁文件检查，不证明其他平台或部署目标兼容。历史盘点命令为：

    python3 -c 'import sys, platform, importlib.util; print(sys.executable); print(sys.version); print(platform.platform()); print(platform.machine()); print({n: importlib.util.find_spec(n) is not None for n in ("jsonschema", "fastjsonschema")})'
    command -v python3.12 poetry
    poetry --version

历史盘点只是本机状态，不证明候选 Linux、浏览器、MySQL、Redis 或其他 OS 环境。S1.1 订单边界与 S1.2 商品规范化均已完成规格审查、实际 Red、实现、独立 Green/Review；最新单元 146/146、规格 23/23、本地工具链和锁检查通过，证据见 [商品执行记录](../test-reports/s1-products-2026-12-03.md)。完整 AC-DATA-001-01 仍待采集/映射/完整链路验收。S2.1 固定 jsonschema 4.26.0 与 referencing 0.37.0；validator Ready 4 项检查、目标单元 84/84、全量单元 230/230、全量规格 28/28 与 wheel 资源检查通过，独立代码 Review 无阻断。命令和范围限定见 [S2.1 执行记录](../test-reports/s2-workflow-2026-12-03.md)。工具链检查和本地测试不代表业务批准。

## 影响与未决事项

- 本决策允许先推进不依赖后端基础设施的纯数据 S1；它不改变后续 MySQL、Redis/Celery、真实 Chromium、业务授权、跨 OS 发布或 M4 生产验收责任。
- Python 3.12.15、Poetry 2.5.1 和 S1.1 的空依赖 Poetry lock 已在 2026-12-03 的本机切片检查中验证；validator 和其他组件版本仍须在各自 Ready 门禁前实际验证。支持 OS/芯片、部署主机及生产目标按章程和相应阶段门禁决定，不在本 ADR 中推定。
- 本 ADR 为拟议规范，不能解释为业务负责人已任命、平台已授权、生产目标已确定或用户批准；需求、AC 和追踪状态仍按现有基线维护。
