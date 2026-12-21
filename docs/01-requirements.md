# 需求与验收规范

版本：v0.1。状态：拟定规范，完整业务需求尚未验收；仓库当前活动里程碑为 M0。S1.1/S1.2 纯领域规范化、S2.1 本地 DSL 校验、S3.1/S3.2 执行纯逻辑，以及 M1 本地合成子切片和 synthetic source 技术链已有不同范围的局部实现/复核证据，限制见第 4 节及[当前状态记录](project-status-and-estimates-2026-12-13.md)。追踪表为 3 项 M0 静态 AC `passed`、39 项业务 AC `planned/not_run`；M1 14 项完整业务 AC 均未验收，完整 M1 准入缺口见[报告](test-reports/m1-full-acceptance-entry-gap-2026-12-21.md)。真实平台与容量见[章程](00-project-charter.md)。P0 表示对应里程碑不可缺失的正确性/安全能力，P1 表示计划功能，不表示允许违反既定安全边界。

2026-12-16 CLI 防御性修订：沿 REQ-CLI-001 → AC-CLI-001-01 → T-CLI-001-01，按 [ADR-0053](adr/0053-cli-defensive-result-boundaries.md) 补齐已有合同的精确结果类型校验、清理失败优先与配置/源行递归解析失败分类；局部场景及证据见[独立计划](test-plans/cli-result-boundary-v1.md)。本修订不增加业务能力、生产目标或完整 AC 通过声明。

## 1. 领域与角色

租户表示组织的数据与权限边界；店铺归属一个租户，绑定平台及授权账号。流程草稿可编辑，发布版本不可变；任务绑定一个版本及配置快照，执行尝试归属于任务。Agent 为已认证执行设备，不拥有跨租户的隐式权限。

租户管理员管理组织资源与授权；流程开发者编辑/发布授权范围内流程；操作员执行与处理授权任务；审计员只读授权审计资料；平台运维员管理基础设施，不自动获得店铺凭据和订单内容权限。最终权限以服务端角色/资源策略判定。

## 2. 功能需求目录

下表每个 AC 编号都是验收条件；具体场景及未来测试路径见[验收规范](07-test-and-acceptance.md)和[追踪矩阵](traceability.csv)。

| 需求 ID | 优先级/阶段 | 行为及验收条件 |
|---|---|---|
| REQ-TEN-001 | P0/M1→M2 | 租户边界贯穿数据、任务、日志、产物与会话。AC-TEN-001：使用其他租户资源 ID 读取、修改、执行、取消或下载均被拒绝且不泄露内容；租户不能通过请求参数自行切换。 |
| REQ-IAM-001 | P0/M2 | 实施默认拒绝的角色与资源权限。AC-IAM-001：已认证但无对应动作或店铺授权的主体不能操作；权限撤销和节点吊销在规定有效期内生效，期限须写入部署策略。 |
| REQ-AUD-001 | P0/M2 | 审计登录、权限、流程发布、任务操作、人工接管、敏感访问及导出。AC-AUD-001：记录主体、租户、资源、动作、时间、结果、关联 ID；普通操作者不能改写历史审计，日志不含凭据。 |
| REQ-ACC-001 | P0/M1 | 会话按租户/平台/店铺隔离，验证登录及店铺身份，支持失效和清除。AC-ACC-001：恢复会话后仍核对身份；会话失效进入人工等待或明确失败，不能串店或仅凭点击继续标记已验证。 |
| REQ-WF-001 | P0/M1 | 执行前校验版本化 JSON DSL、动作、参数、边界和凭据引用。AC-WF-001：未知动作、额外危险参数、无界分页、任意代码及不允许的 URL 在副作用前被拒绝。 |
| REQ-WF-002 | P0/M2 | 发布版本不可原地修改，运行固定流程/适配器/引擎/配置版本。AC-WF-002：编辑草稿或发布新版本不改变既有及运行中任务；秘密只保留引用。 |
| REQ-EXEC-001 | P0/M1 | 持久化任务、步骤和执行尝试，按约定状态机转换。AC-EXEC-001：非法转换被拒绝；进程退出后记录可解释，业务失败或未知不能误标成功。 |
| REQ-EXEC-002 | P0/M1 | 商品/订单按租户、平台、店铺及业务 ID 去重更新。AC-EXEC-002：重复采集或消息重复不新增重复实体；更新后的字段及唯一约束与固定样本一致。 |
| REQ-EXEC-003 | P0/M2 | 任务采用尝试级租约、心跳、fencing token 与店铺冲突互斥。AC-EXEC-003：双节点竞争只产生一个有效授权；过期尝试不能续租或提交普通内部执行状态/结果。ADR-0020 的历史同结局确认及 ADR-0022 的终结后步骤清扫分别核验独立有限资格，分别记录受限确认元数据，或与原 attempt 绑定的步骤/事件账本元数据。ADR-0024 对原有效租约下已核验的合格拒绝前缀允许租约后来过期后的单向停止元数据与接收/恢复关联；ADR-0025 的交接提交点仍须当前普通有效租约，后续内部维护只物化已提交义务。这些有限路径均不恢复执行资格、放宽普通结果或独立终结提交门禁，或覆盖当前执行结果。 |
| REQ-EXEC-004 | P0/M1→M2 | 分类恢复；可能已产生外部副作用时进入 uncertain 并核对。AC-EXEC-004：平台生效后响应丢失不触发盲目重放；无可靠核对能力时转人工并保留证据。只读首版测试通过故障模拟验证语义。 |
| REQ-EXEC-005 | P0/M2 | 取消可追踪并有安全停止点。AC-EXEC-005：运行任务先进入 cancel_requested；不能将取消请求当作操作未发生，已提交数据保留，停止及未知结果可区分。 |
| REQ-HUM-001 | P0/M1 | 扫码、验证码、额外身份验证进入有时限的人工处理。AC-HUM-001：等待期间无盲目点击/重试；人工完成后验证身份/后置条件再恢复；过期和取消释放资源且留审计。 |
| REQ-DATA-001 | P0/M1 | 商品/订单统一模型、字段映射、时间和金额规则。AC-DATA-001：ID 保持字符串，金额不经二进制浮点中转，时间可追溯；缺失/未知状态不默认为正常，固定数据逐字段一致。 |
| REQ-DATA-002 | P0/M2 | 任务创建与 outbox 事务一致，分段入库与检查点边界明确。AC-DATA-002：在提交前后强退及重复投递时，不丢已接收任务、不重复创建业务操作，补偿扫描可恢复待投递事件。 |
| REQ-SCH-001 | P0/M2 | 定时规则带时区、互斥与错过执行策略，调度游标持久化。AC-SCH-001：重启、多调度实例、时区及长任务场景不重复生成同一计划实例；按策略记录补跑/跳过。 |
| REQ-AGT-001 | P0/M2 | 节点注册、认证、范围授权、能力上报、心跳及吊销。AC-AGT-001：无效/过期/吊销凭据不能领取或提交；断线节点不接新任务，恢复需重新核对有效尝试。 |
| REQ-OBS-001 | P0/M2 | 结构化日志、运行指标、告警与关联 ID。AC-OBS-001：从任务定位步骤与尝试；应执行任务均可归类，等待/跳过/平台故障不能从统计中消失，秘密与个人信息脱敏。 |
| REQ-OPS-001 | P0/M4 | 可重复部署、迁移、备份恢复和兼容升级/回滚。AC-OPS-001：异机恢复数据、配置、对象和必要密钥引用，按确定的 RPO/RTO 验证；升级失败可按运行手册处置。 |
| REQ-REL-001 | P1/M4 | 按支持矩阵构建、签名/校验、安装与升级。AC-REL-001：干净目标系统无开发环境时可运行授权闭环；中文路径、普通权限、浏览器组件、配置保留与卸载经过验证。 |
| REQ-CLI-001 | P0/M1 | 无界面入口运行受控流程并输出结构化结果。AC-CLI-001：合法样本可完成采集入库；非法输入副作用前退出；任务 ID、退出结果及失败原因可追踪，不需要 GUI。 |
| REQ-UI-001 | P1/M3 | PySide6 编辑流程、操作任务、展示日志与人工入口。AC-UI-001：画布→JSON→画布不丢语义；使用同一执行契约，任务运行不阻塞 UI，关闭/取消行为符合生命周期规范。 |
| REQ-ADP-001 | P0/M1→M4 | 平台适配负责定位、分页与字段映射，优先评估官方接口/导出。AC-ADP-001：授权店铺单页/多页/空页/失效会话与后台样本对账；每个平台单独留版本与验收记录。 |
| REQ-SEC-001 | P0/M1→M2 | 受限执行、出站访问、文件路径与凭据保护。AC-SEC-001：越界 URL/重定向/内网目标、路径穿越和秘密输出被阻断；会话、截图和导出按归属与期限受控。 |

## 3. 跨需求业务规则

1. 商品/订单采集默认至少一次处理，通过数据库唯一约束和幂等更新取得重复处理安全；不宣称外部平台操作恰好一次。
2. 页面无记录必须区分真实空列表、权限不足、加载未完成、会话失效和适配器失效。不能把异常空页面写成成功零条。
3. 可恢复网络故障可有限退避；认证失败、配置错误和平台挑战按类别处理。重试次数、总时限、分页和资源预算必须有界。
4. 同一店铺的冲突浏览器会话需互斥；租约失效不能撤销已经发往平台的请求，旧节点必须停止新动作，外部结果按风险核对。
5. 任务运行绑定发布版本；配置快照包含引用与非敏感参数，不包含明文凭据。
6. 新增外部写操作必须扩充该动作的授权、审批、后置条件、重试安全和 uncertain 处置规范，首版 DSL 不自动开放业务写动作。

## 4. 当前验证状态

S3.22依据 [ADR-0039](adr/0039-bounded-synthetic-row-decoding.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 细化单条给定 synthetic JSONL 的受限解码，关联 REQ-SEC-001、REQ-WF-001。只裁决给定字节、固定 occurrence 和显式资源预算；不证明实际读取、来源、完整包、事务或见证。精确合同先经独立 Ready，再以[计划](test-plans/s3-synthetic-row-v1.md)执行真实缺失行为 Red 和有限实现；完整42条 AC/trace 保持 planned/not_run。

S3.21（2026-12-12）依据 [ADR-0038](adr/0038-local-synthetic-content-source.md) 将 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 的本地合成来源准备细化为独立 catalog 登记与不可变内容包，关联 REQ-TEN-001、REQ-SEC-001、REQ-EXEC-001。精确格式、文件/occurrence 闭包、真零、授权/信任、预算和恢复只约束 synthetic 测试范围；[计划](test-plans/s3-local-synthetic-content-source-v1.md) 分列未来行为验收和实现 Ready 缺项。它不替真实来源关闭 ADR-0037 决策，也不完成 MySQL/outbox 事务验收；完整42条 AC/trace 保持 planned/not_run。

S3.20（2026-12-12）按 [ADR-0037](adr/0037-authoritative-manifest-publication-and-closure.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 登记权威清单发布主体/范围、动作授权、格式与修订身份、完整枚举/结束边界、真实零、冲突恢复、当前信任及资源/隐私责任的决策证据门禁。该主链仅用于需求追踪；AC-DATA-002-01 对应的 MySQL/outbox 事务集成验收仍 planned/not_run。各项须由相应业务/平台/安全/数据治理角色裁定；未有可核验决定与证据时，相关真实来源读取/验证路径保持 disabled/planned_not_run。ADR-0037 只记录决策依赖，不选择平台/凭据/格式/存储方案，不新增行为测试、API或业务实现；D5仅影响零成员路径，其他门禁按适用范围判定。完整 AC/trace、服务 Ready、商家 UAT 与生产验收均不升级。

S3.16（2026-12-11）按 [ADR-0033](adr/0033-persist-count-content-assessment.md) 细化 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 的单一 persist_count_equals_source 给定值纯层：完整源行与payload、固定source/persisted引用、原始receipt计数分解及逐步occurrence覆盖必须共同核对。合法零行可满足计数相等，仍不替代独立non_empty或required_fields。显式资源预算不设生产默认；独立Ready、实际38项缺模块Red及限定实现后目标38/38、单元836/836、规格733/733的局部证据见[测试报告](test-reports/s3-persist-count-content-2026-12-11.md)，完整AC/trace保持planned/not_run。

S3.15（2026-12-11）按 [ADR-0032](adr/0032-non-empty-content-assessment.md) 单独细化 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 的 non_empty 内容子范围：给定完整内存行、occurrence和固定来源引用，完整验证局部形状与有界payload后才判断非空。预算由调用方显式提供，无生产默认；passed仅为给定内容结论。该纯函数不建立来源接纳、见证、授权或成功完成资格，不替代 required_fields/count，完整AC/trace仍planned/not_run；独立Ready后取得30项缺模块实际Red，限定实现后目标30/30、单元798/798及独立审查通过，局部执行见[报告](test-reports/s3-non-empty-content-2026-12-11.md)。

S3.14（2026-12-10）按 [ADR-0031](adr/0031-verification-authority-and-witness-binding.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 细化来源证据接纳、控制面内容重算与 verify 见证绑定。受权验证者和来源根由服务策略限定范围，客户端签名/摘要或重算通过不能独立证明平台来源与分页完整。未绑定候选不授予步骤成功；见证与唯一成功事件及其普通批次联动同事务提交。缺少可复核来源根时禁止签发可用见证。本项仍为 M0 逻辑合同，验证器实现、wire 与完整 AC/trace 不因此完成。

S3.13（2026-12-10）按 [ADR-0030](adr/0030-successful-completion-evidence.md) 细化 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-EXEC-001/003/004/005、REQ-WF-001/002：成功完成必须同时核验固定发布步骤、最新事件水位、权威 receipt 全集与逐步覆盖、全部适用 verify 及当前来源信任。步骤 succeeded、Agent 布尔结果、相同计数或旧水位均不能单独证明成功。当前写授权撤销与输入信任撤销分开裁决；提交点重新核验依赖和取消观察等适用门禁。本项为 M0 内部规格，不新增 wire、业务服务或完整 AC 验收。

S3.11（2026-12-09）按 [ADR-0028](adr/0028-origin-context-grant.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 收敛来源输入登记、上下文签发与提交核验的内部合同。服务独立核验标准输入及绑定后才能登记；Agent 自报摘要或身份签名本身不是可信来源。不可变输入修订与 Origin 分离于可变信任/授权代次；同 Origin 的句柄共享授权状态，不可换句柄绕撤销。撤销写权限不自动否定历史 receipt，撤销输入证据信任则阻断依赖它的成功；原 key 只读恢复仍先核验当前身份与归属。本项不新增 wire 或服务实现，完整 AC/trace 仍 planned/not_run。

S3.12（2026-12-10）按 [ADR-0029](adr/0029-persist-member-coverage.md) 沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01 冻结 persist 实际 occurrence 成员覆盖纯层子门禁：给定固定 persist 全集、attempt 完整 receipt、逐步输出与调用方成员引用预算，按七阶段顺序核对来源绑定、登记修订/信任代次、receipt 计数、逐步 occurrence 精确覆盖及输出全集。该局部实现不执行来源验证、鉴权、租约、数据库、verify/complete 或外部副作用；完整 AC/trace 仍 planned/not_run。2026-12-10 测试在修正 oracle 后以 25/25 缺失 API Red，随后仅实现标准库纯函数；收窄为 ADR 指定模块 API 后独立目标24/24、单元768/768、规格700/700及代码审查通过。

S3.10（2026-12-09）按 [ADR-0027](adr/0027-receipt-persist-provenance.md) 细化 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-WF-001/002、REQ-EXEC-001/002/003、REQ-TEN-001 和 REQ-AGT-001。每份 receipt 须绑定服务核验的原发布定义、attempt 与唯一 persist 来源；同源同数量不能跨步骤复用。成功除核对全 attempt 集合，还须逐 persist 核对不相交成员、原始计数和同源 verify；数量相等不证明数据覆盖。原 key 历史恢复不重绑来源，新 key 仍核验当前普通准入及原来源。此为 M0 内部目标，无新增 wire 或业务实现，完整 AC/trace 仍 planned/not_run。

S3.9（2026-12-09）按 [ADR-0026](adr/0026-attempt-receipt-budget.md) 细化 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01：每个 tenant/attempt 的全部 entity、persist 步骤和 key 共享最多1000份已提交唯一 receipt。新 batch 即使全为 unchanged 也消费1份，合法同 batch 复用为0；满额只拒绝新摄取，保留全部已确认数据，不直接迁移生命周期。业务行、receipt、预算成员、原响应和 audit/outbox 同事务；原 key 只读恢复与新 key 当前准入分开，取消/stop 后拒绝新 key。1000是既有完成证据的表示边界，不是生产容量承诺；真实事务及完整 AC/trace 仍 planned/not_run。

S3.8（2026-12-09）按 [ADR-0025](adr/0025-durable-rejection-handoff.md) 继续 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01 主链，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。新增目标路径先私有试算完整普通批次；合格停止前缀后的语义拒绝仅提交持久 handoff、原 key/摘要绑定、不可变拒因、首次 stop 及 audit/outbox，普通步骤、账本和公开状态零写入。交接提交点仍须当前普通身份/租约/held/fencing 有效；提交前崩溃或门禁失效不承诺持久停止。提交后内部限权维护仅物化既有决定，不依赖原 Agent 仍在线、不重算拒因或二次增 stop 版本；Agent 查询仍核验当前身份。ADR-0024 独立停止路径保留，真实存储/竞争/崩溃、精确 wire 和完整 AC/trace 仍 planned/not_run。

S3.7（2026-12-08）按 [ADR-0024](adr/0024-rejected-batch-stop-and-recovery.md) 细化 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。普通活动批次已通过完整结构、身份/租约及账本核验，且首个语义非法项前存在合法已知失败或活动安全取消时，可在全回滚后独立核验并保存原 attempt 的停止要求与原拒绝裁决关联。此为停止要求，不证明 SAFE、浏览器已停止或步骤事件已接受；当前账号、新持有者及普通账本不变。最小前缀以外的触发、未持久交接空窗、活动步骤修复及过期终结不能据此宣称闭合，完整 AC/trace 仍 planned/not_run。

S3.6（2026-12-08）按 [ADR-0023](adr/0023-step-service-state-linkage.md) 细化 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-HUM-001、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。七类步骤事件的成功活动批次同步步骤与 job/attempt/账号锁：waiting_human/resumed 同步等待/恢复，step.failed/cancelled 仅持久停止，step.uncertain 立即传播未知并隔离；成功步骤不自行终结任务。普通回滚不等于已保存停止屏障，无新风险的已知停止拒绝恢复仍须单独冻结，不能用 incident 或 Agent 停动作替代。本项是 M0 内部矩阵，完整 AC/trace 保持 planned/not_run。

S3.5d（2026-12-08）按 [ADR-0022](adr/0022-terminal-attempt-cleanup.md) 细化 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。已终结 failed/uncertain attempt 仅可在独立有限清扫资格有效、首确认前且无活动步骤时，按固定发布顺序分批将最早 pending 前缀记为 cancelled；新增事件逐条推进旧账本水位及对应步骤版本。历史结局、旧 attempt 元数据版本、当前 job/账号锁、新持有者及重试预算不变；清扫不证明安全停止或未知已结清。此为 M0 内部规格，完整 AC/trace 仍 planned/not_run。

S3.5c（2026-12-08）按 [ADR-0021](adr/0021-safety-incident-admission-and-recovery.md) 细化 REQ-EXEC-004 → AC-EXEC-004-02 → T-EXEC-004-02，关联 REQ-EXEC-001/003/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。普通事件拒绝、租约过期或账本封闭不能抹去可信新风险；独立 incident 只登记原归属风险及账号安全屏障，不恢复旧执行资格、不改历史结局或普通事件水位。当前认证和原历史绑定仍须核验，客户端原因或布尔字段不是可信证据；响应丢失、查询未见记录或重复请求均不授权继续动作。此为 M0 规格切片，具体静态证据另记，完整 AC/trace 仍 planned/not_run。

S3.5b（2026-12-08）按 [ADR-0020](adr/0020-terminal-attempt-confirmation.md) 补充 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01 的终结确认规格，关联 REQ-EXEC-003/004、REQ-AGT-001、REQ-DATA-002。原 failed/uncertain attempt 的认证 Agent 仅可在有限、未撤销的服务端确认资格内补交同结局 complete；旧执行租约过期或账号新 token 不授予执行权限，也不阻断这一受限确认。首次确认核对最新水位和原终结证据、封闭普通事件账本，只写确认元数据；响应中的 job_state/account_lock_state 是原终结事务快照，不是当前 job/账号锁。未知风险和未清扫步骤保持原记录，完整 AC/trace 仍 planned/not_run。实际静态核对结果另见本轮执行记录，不称业务 Red/Green。

S3.5a（2026-12-08）按 [ADR-0019](adr/0019-attempt-event-and-retry-matrix.md) 细化 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01 的 attempt 事件与安全重试规格，并关联 REQ-EXEC-003/004/005、REQ-DATA-002。新 started 只允许未取消/停止的 leased 配对；失败先关闭 attempt，安全证据不足时保留 attempt.failed 而 job uncertain/账号隔离，waiting_human 与取消态不得直接重排。max_attempts 包含首次，attempts_started 只在新 claim 创建成功时增加，重排不再扣减。该项只冻结目标矩阵及计划验收，不增加服务、DTO或业务实现，完整 AC/trace 保持 planned/not_run。

S3.4b 关联 REQ-EXEC-003 → AC-EXEC-003-01 → T-EXEC-003-01，并关联 REQ-AGT-001：共享 FencingToken 传输值必须是完整 ASCII 正十进制字符串，不允许前导零、任何前后空白、尾换行或 Unicode 数字，不先 trim/数值转换再接受。2026-12-07 已按 [ADR-0018](adr/0018-fencing-token-wire-format.md) 完成独立 Ready、旧合同23处尾 LF 误接受 Red、共享 pattern 单字段修复及独立 Green/Review；目标29/29、1127次实例检查、单元744/744、规格554/554，详见[执行记录](test-reports/s3-fencing-token-2026-12-07.md)。本机 Node 旧/新正则各49向量均符合预期，旧正则在该引擎未复现 Python 缺口。格式不裁定业务长度/数据库数值上限，不证明当前 token、整数比较、租约或认证执行，完整 AC/trace 仍 planned/not_run。

S3.4a 按 [ADR-0017](adr/0017-cancel-command-observation-contract.md) 推进 REQ-EXEC-005 → AC-EXEC-005-01 → T-EXEC-005-01 的取消命令与观察回执合同，附属合同测试 ID 为 T-EXEC-005-02。范围为用户取消、heartbeat 命令、Agent 观察请求/回执、complete 引用及 AttemptStatus 恢复形状；不新增完整 AC 或修改 CSV 的 planned/not_run。2026-12-07 已完成独立 Ready、有效合同 Red（174方法、146目标失败、0 errors）、限定修订及独立 Green/Review；目标174/174、单元744/744、规格525/525，见[执行记录](test-reports/s3-cancel-observation-2026-12-07.md)。身份/租约、单次水位、真实取消竞争、未知隔离和 MySQL 恢复仍需后续服务验收。

S3.3d 的 attempt/step 请求接缝已按 [ADR-0015](adr/0015-event-batch-request-boundary.md) 完成结构合同修订：完整原始请求只能是单条 attempt 事件或 1..100 条 step 事件，含重放前缀也不能混批；结构错误沿用422，身份冲突/序号缺口仍由后续服务语义校验。该子范围已完成独立 Ready、实际合同 Red、OpenAPI 修订、独立 Green 与 Review；不新增HTTP服务或改变完整AC/trace的planned/not_run状态。日期格式与 step_id 末尾边界的本地补充证据见下方 S3.3e；生产格式执行和服务语义仍按后续门禁验收。

S3.3c 按 [ADR-0014](adr/0014-step-batch-projection.md) 冻结完整步骤快照与全批纯试算。2026-12-04 独立 Ready 后观察275项缺失 API 实际 Red（0 errors），实现后独立目标275/275、全量单元744/744、规格144/144及代码Review通过，见[执行记录](test-reports/s3-step-batch-2026-12-04.md)。仅返回不可变步骤变更；拒绝不产生部分计划，停止和隔离保持粘滞。该子范围不验证证据来源或实际提交，7项外层上下文及完整AC/trace继续planned/not_run。

S3.3b 按 [ADR-0011](adr/0011-step-event-projection.md) 冻结七种步骤事件的单事件纯裁决：事件/步骤/证据绑定、可信事实、取消门禁和停止/隔离意图。2026-12-04 独立 Ready 后实际观察 168 项缺失 API 断言失败（0 errors），再实现并独立 Green 168/168；全量单元 469/469、规格 128/128，见 [执行记录](test-reports/s3-step-event-2026-12-04.md)。该局部计划不改变 job/attempt/账号锁，不实现 complete 或整批接收，完整 AC/trace 仍 planned/not_run。

业务决策人已于 2026-12-04 选择 [ADR-0012](adr/0012-execution-lifecycle-decisions.md) D1a–D9 的方案 A。内部目标由 ADR-0019、ADR-0021 和 ADR-0023–0025 分别细化 attempt 终结/重试、独立安全 incident、步骤服务联动及拒绝/停止恢复；它们不等于完整服务合同或服务接入 Ready。具体可信事实验证、incident wire、物理事务/并发与故障恢复仍须独立 Ready/TDD。完整业务 AC/trace 继续 planned/not_run；纯内存 planner 不证明数据库原子性、并发或故障恢复。

S3.3a 继续按 M0 规格先行推进 [ADR-0010](adr/0010-execution-evidence-contract.md)：对齐事件 step_id、失败/未知原因和完成请求空 receipt 的结构合同；完整事件映射、取消观察凭证与检查点事务组单列后续 Ready 门禁。2026-12-04 独立 Ready 后观察到 91 方法中 140 个旧 Schema 误判断言失败、0 errors，修复后独立目标 91/91、全量单元 301/301、规格 124/124，通过范围见 [执行记录](test-reports/s3-execution-evidence-2026-12-04.md)。该子范围是 Schema 合同修复，不增加 src 业务实现，也不完成 REQ-EXEC-001/004/005 或 REQ-DATA-002 的完整验收，AC/trace 仍 planned/not_run。

S3.3e 已按 [ADR-0016](adr/0016-execution-event-wire-edge-contract.md)、[冻结测试计划](test-plans/s3-event-envelope-edge-v1.md) 和[合成向量](test-fixtures/s3-event-envelope-edge-v1.json)完成本地合同 Ready、step_id 实际 Red、限定 pattern 修订与独立 Green/Review，见[执行记录](test-reports/s3-event-envelope-edge-2026-12-05.md)。七类步骤事件的尾 LF 误接受已修复；29 个 date-time 向量验证完整事件及嵌套请求，日期 checker 属于现有测试能力补充，不补称历史 Red 或业务 TDD。旧 S3.3d 保留检查只为该精确新 pattern 增加归一化，原历史哈希和其余对象保护保留。目标 5/5、全量单元 744/744、规格 351/351；checker 仅供测试使用，不表示生产/runtime 已验证时间格式，完整 AC/trace 仍 planned/not_run。

2026-12-04，S3.2 进一步覆盖同一需求链的事件批次序号/重放纯子范围，按 [ADR-0009](adr/0009-event-sequence-planning.md) 先完成规格与 32 项向量 Ready，再实际观察 52 项目标 API 缺失断言失败（0 errors），随后实现并独立通过 52/52；全量单元 301/301、规格 33/33，见 [执行记录](test-reports/s3-event-sequence-2026-12-04.md)。纯追加计划不计算摘要，不实现 HTTP 幂等缓存、租约/权限、全局 ID 唯一、并发事务或事件状态联动；完整 AC/trace 继续 planned/not_run。

2026-12-04，REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01 的 S3.1 纯转换子范围完成当前规格核对与独立回归：24 条任务边、11 条步骤边、版本/guard 拒绝、终态保护及结果不可变性；局部 19/19，全量单元 249/249、规格 28/28，见 [S3.1 执行记录](test-reports/s3-state-machine-2026-12-04.md)。本轮从已有实现起步，补充测试首次即通过；没有可核验的历史 Red，不宣称完成 S3.1 TDD 或 Done。事件映射、并发事务、持久化及进程退出后的恢复仍待后续验收，完整 AC 与 trace 继续 planned/not_run。

追踪表记录 3 项 M0 静态 AC 为 `passed`，其余 39 项完整业务 AC 为 `planned/not_run`；这些状态表示完整业务场景验收未完成，不表示所有局部子范围均无代码或测试。2026-12-03 已完成 REQ-DATA-001 的 S1.1 订单/可信 RecordScope 与 S1.2 商品纯值实现，独立单元 146/146、规格 23/23；分别见 [订单边界记录](test-reports/s1-order-boundaries-2026-12-03.md) 与 [商品记录](test-reports/s1-products-2026-12-03.md)。S2.1 的 REQ-WF-001 本地 validator 子范围已完成规格对齐、Draft 2020-12 Ready、缺失行为 Red/Green 与 wheel 资源检查，84 项单元独立 Green 通过；独立 Review 无阻断，证据见 [S2.1 记录](test-reports/s2-workflow-2026-12-03.md)。纯值结果尚未接入采集/平台字段映射、HTTP 摄取和数据库版本更新；S2.1 不覆盖运行 inputs、适配器授权、解释器或执行前门禁。运行时租户授权/隔离及对应真实平台签收继续按后续切片验收。局部测试和静态合同检查不据此将完整需求标为已验收。

### 4.1 Docker 配置子范围

2026-12-04 用户明确要求采用 Docker。[ADR-0013](adr/0013-docker-development-checks.md) 关联 REQ-REL-001/REQ-OPS-001/REQ-SEC-001；本轮仅为已有包提供隔离的一次性 checks 镜像与 Compose 入口，核对构建上下文排除恢复归档/秘密、锁文件依赖安装、非 root/只读/禁联网运行及失败退出。配置测试、本机检查、真实容器构建/运行分别记录；不增加业务实现，不宣称完整 AC-REL-001-01、生产部署或 Agent 跨平台支持通过。

## S3.17 required_fields 给定标准内容纯层（2026-12-11）

按 [ADR-0034](adr/0034-required-fields-content-assessment.md) 推进。沿REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，完整source扫描后核验声明集合和订单9/商品7个业务字段。UTC/Z、固定四位金额是本地适配能力；未知额外政策拒绝可用结论，合法空集仍核验政策，不替代non_empty。完整42条AC/trace、服务/真实事务、商家UAT和生产验收继续planned/not_run，草案不标业务批准。

S3.17后继执行：独立续核59项冻结输入及37项实际缺模块Red后，主代理授权仅新增 required_fields.py；冻结ADR/计划/行为测试保持原字节。独立目标37/37、全单元873/873及214组风险探针通过。首次完整规格6项精确源码库存失败原样保留，主代理仅维护6处库存guard并追加两份successor及必要传递摘要，旧清单、原16项非缓存源码、终结确认guard与trace不改。独立最终规格733/733通过，实现审查见[测试报告](test-reports/s3-required-fields-content-2026-12-11.md)和[审查](reviews/s3-required-fields-content-2026-12-11.md)。冻结ADR保留其就绪前历史状态，本段及后继证据说明实际推进；不扩大UTC/Z业务字段纯层范围，完整AC/trace、真实来源/归属权限/事务、商家UAT和生产验收仍planned/not_run。

## S3.18 权威内容读取与受限适配边界（2026-12-11）

依据 [ADR-0035](adr/0035-authoritative-content-read-boundary.md)。沿REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01补齐内容重算之前的读取责任：从固定D解析原输出，独立核验权威清单、全部原件/occurrence与同修订闭包，逐值无损适配；count另核验完整R_p及原receipt/输出。完整零输入须有目录、清单及适用结束证明，不由空查询或给定值通过推导。 完整42条AC/trace保持planned/not_run，业务UAT/生产验收另列，草案不表示业务批准。

独立冻结后实际完成144个合成案例、22组串行顺序的目标8/8与完整规格741/741，独立风险探针58组通过。旧业务源码、已有测试、wire/Schema/示例、依赖与42条trace均保持原字节；本轮为有限M0逻辑核对，不称业务TDD。执行身份与范围见[测试报告](test-reports/s3-content-read-boundary-2026-12-11.md)及[独立审查](reviews/s3-content-read-boundary-2026-12-11.md)。下一实际读取切片仍须先明确存储/原件格式、清单发布验证依据、受权读取/映射实现及精确预算/恢复API，再独立Ready/TDD；真实来源、服务事务、业务UAT和生产验收不升级。


## S3.19 给定原生快照无损对应纯层（2026-12-11）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，依据 [ADR-0036](adr/0036-native-content-correspondence.md) 收敛 ADR-0035 §4 中可独立实现的给定值对应检查。输入为两个 ADR-0032 原生快照及固定 source 和五项显式预算；分别完整验证后，核对 occurrence 清单和行序、完整 payload 类型/值、dict 插入顺序及有限 float 的 signed zero。封装键顺序不影响对应，合法空集可对应通过；拒绝只返回脱敏代码，不保留输入。

本轮先冻结精确 API、阶段/首错及预算合同，经独立测试与审查 Ready 后才写测试并实际观察缺失行为 Red，再授权唯一新模块实现。该纯层不读取原件、不证明来源/清单权威或实际全集，不取代必要元数据映射、权限/信任、真实存储与事务。开发、测试、审查写域分离；执行证据后续另记，完整42条AC/trace及服务、业务UAT、生产验收仍planned/not_run，草案不表示业务批准。


S3.19执行记录：冻结ADR SHA-256 64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5、计划7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048及28项行为测试后，独立实际缺模块Red为28 failures/0 errors，才授权唯一新模块。独立目标28/28、全单元901/901通过；首次规格回归6项精确库存失败已保留。主代理维护六处库存及两份新successor，首次最终回归另暴露遗漏的safety库存长度20→21，已单独补录该维护遗漏及失败，未改业务源码或冻结测试；最终规格与审查结果后续另记。见[测试报告](test-reports/s3-native-correspondence-2026-12-11.md)和[独立审查](reviews/s3-native-correspondence-2026-12-11.md)。完整42条AC/trace、实际原件读取/来源与受权适配、服务事务、业务UAT和生产验收状态不升级。


S3.23沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001，按 [ADR-0040](adr/0040-synthetic-source-runtime-contract.md) 明确本地synthetic来源运行合同；精确接口不等于读取/发布已实现。当前授权/trust、完整闭包、资源构造前计费与撤销竞争分别留门禁，完整42条AC/trace仍planned/not_run。

S3.24沿同一需求主链，按 [ADR-0041](adr/0041-shared-synthetic-row-core.md) 单独推进给定行解析的私有共享预算和可中断微步核心。跨行累计payload节点/文本，逐行重置深度基点，逐整数核验幅值；保持ADR-0039公开API和原生映射。确定性步数截止仅验证解析可中断，不证明运行器真实时间限制；当前根能力、合格独立发布夹具、文件闭包与实际时钟门禁保持独立。完整AC/trace、业务UAT及生产验收不升级。

S3.25沿同一需求主链，按 [ADR-0042](adr/0042-independent-synthetic-fixture-publication.md) 准备独立人工字节蓝图、预期行序/原生类型与当次临时根的有限平台证据。包名及catalog名可见不建立当前授权、信任或同runtime/control门的合格发布；不得据此开放reader Ready。完整AC/trace与生产验收不升级。
