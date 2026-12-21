# 企业电商自动化平台架构规范

状态：拟定；M0 静态规范一致性复核于 2026-12-02 完成，草案尚未获业务批准；本文不代表系统已经实现、测试通过或可用于生产。

## 1. 目标与边界

S3.21 的本地合成内容源采用 [ADR-0038](adr/0038-local-synthetic-content-source.md)：测试运行器固定且分离 catalog/package 根，由测试控制面发布器登记；读取器从固定 D 和成功 producer record 定位，不接受 Agent 路径或自报权威。此为 REQ-DATA-002/REQ-SEC-001 的开发测试来源设计；最小接口、授权/trust 夹具和故障注入仍须独立 Ready，未新增运行组件、API 或生产信任根。

以多租户、多店铺、可追踪执行和跨系统 Agent 为总体设计，先交付一个真实商家平台的只读采集纵向切片，再扩展接入范围。首次只接一个平台是验收执行链路的方法，不是将产品降格为单平台脚本。浏览器只能操作获得授权的商家账号；公共登录入口、配置模板或模拟测试通过都不算完成平台适配。

v1 只编排只读采集和控制面数据入库，不提供下单、支付、发货、改价等业务写操作。扫码、短信、验证码、风控提示必须保留人工处理路径，不承诺自动绕过或全自动登录。对应 REQ-TEN-001、REQ-ACC-001、REQ-WF-001、REQ-EXEC-001、REQ-AGT-001、REQ-ADP-001。

## 2. 逻辑组件与职责

| 组件 | 运行位置 | 权威与职责 | 不得承担 |
| --- | --- | --- | --- |
| FastAPI 控制面 | Linux 服务端 | 身份与权限校验、流程发布、任务命令、Agent 协议、结果接收、审计查询 | 打开用户桌面浏览器、信任调用方传入的租户 |
| MySQL | 服务端 | 业务数据、流程版本、任务/步骤/尝试状态、账号锁、幂等记录、事务 outbox 的唯一权威 | 存放浏览器明文凭据或大截图 |
| Redis/Celery | Linux 服务端 | outbox 投递后的后台编排、定时触发、通知、清理等可重建工作 | 成为任务完成与账号互斥的唯一依据 |
| Python Agent | macOS / Windows / Linux | 经 HTTPS 领取租约、运行 Playwright、续租、人工接管、结果与事件回传 | 直接连接 MySQL、Redis、Celery，或自行签发租约 |
| 平台适配器 | Agent，按版本安装 | 受限页面入口、探针、字段映射、分页动作、标准化配置 | 更改控制面权限、无限翻页、注入任意流程代码 |
| 对象存储 | 服务端受控存储 | 受限证据、脱敏日志包、导出文件；由数据库元数据管理访问和保留 | 替代数据库任务状态，公开暴露登录页证据 |
| SQLite | Agent 本地 | 非敏感设备配置、可丢弃缓存、待回传事件缓冲 | 保存权威任务状态、明文 Cookie/Token/密码或组织业务主数据 |
| PySide6（M3） | 桌面端 | 设备绑定、扫码提示、人工接管、任务状态、诊断 | 复制另一套业务调度和租约逻辑 |

控制面先采用模块化单体；Agent 是独立部署单元。控制面内部按 IAM、账号、流程、任务、结果、审计、制品组织模块，经公开接口交互，不因模块边界立即引入微服务。后台任务只能通过同一领域服务执行状态变更。

### 2.1 计划代码布局与依赖方向

下列只是实施布局约定，本阶段不建立空包或生成业务代码：

```text
src/commerce/domain/             # 实体、状态机、金额与标识值对象
src/commerce/application/        # 用例、权限上下文、事务边界
src/commerce/ports/              # 存储、租约、摄取、制品等端口
src/commerce/adapters/mysql/     # 控制面数据库与outbox
src/commerce/adapters/queue/     # Linux Redis/Celery
src/commerce/interfaces/api/     # FastAPI用户及Agent接口
src/commerce/interfaces/cli/     # M1受控本地入口
src/commerce/agent/              # HTTPS客户端、执行循环、会话管理
src/commerce/platforms/          # 经版本发布的平台适配器
src/commerce/contracts/          # 契约模型与DSL结构/语义校验
src/commerce/desktop/            # M3 PySide6；本阶段不创建
tests/unit/  tests/contracts/  tests/integration/  tests/e2e/
```

依赖只向内：interfaces → application → domain/ports；基础设施 adapters 实现 ports，经组合根注入。domain 不导入 FastAPI、SQLAlchemy、Celery、Playwright 或 UI。Agent 仅依赖共享契约、执行端口和平台适配器，不导入控制面数据库实现；共享契约不导入任一启动模块。测试负责检查跨边界导入。

M1 可由 CLI 在同一进程组合控制面领域服务与执行器，以同一 ingestion 端口完成 MySQL 入库；数据库凭据仅由控制面存储适配器持有，执行器不得跨端口直接调用数据库。M2 将端口换成 HTTPS Agent 客户端时保持同一摄取语义和测试，不以 M1 简化为理由下发数据库凭据。

## 3. 信任边界与身份

用户 API 和 Agent API 使用独立的认证 audience 与 scope。用户 tenant_id 从认证上下文解析；Agent 的 tenant_id、agent_id、允许的平台和账号池从设备身份与注册记录解析。请求体、查询串和任务输入不得覆盖这些身份。所有数据库读写、对象存储授权与审计归属都必须再次带租户范围。跨租户对象返回统一不可访问响应，不泄露是否存在。详细要求见 [安全规范](06-security.md) 和 [Agent 协议](contracts/agent-protocol.md)。

同一租户可有多个角色：组织管理员负责设备和成员；流程作者负责草稿与提交；流程发布者批准发布版本；执行者创建与取消授权范围内任务；审计员只读审计；调和者处理 uncertain。权限可组合，但发布、执行、调和必须分别具备对应授权。具体权限矩阵以安全规范为准。

## 4. 任务与结果主链路

S3.14 的 [ADR-0031](adr/0031-verification-authority-and-witness-binding.md) 在控制面分开来源接纳、实际内容重算及见证成功事件绑定。来源接纳须覆盖受限平台/账号/发布/输入与完整性证据；重算只能证明所读内容满足检查。未绑定候选不能进入成功证据链，绑定与普通事件全批接受同事务，不由后台恢复补造已拒事件。真实来源根和验证器尚未提供，不能从本逻辑分层推断部署已有可信服务。

S3.13 的 [ADR-0030](adr/0030-successful-completion-evidence.md) 将完成候选的权威快照与各 verify 的实际依赖读集分开：前置核对不因正常后续步骤推进自动失效，但其来源、成员或计数依赖变化须重新核验。控制面在成功提交点重验当前权限、租约、账号安全屏障、水位、完整 R 与输入信任，不能将纯覆盖摘要或 Agent 输出直接升级为成功凭据。可信验证根、精确 DTO、存储/CAS 与真实故障测试仍须单独 Ready/TDD。

S3.12 按 [ADR-0029](adr/0029-persist-member-coverage.md) 提供 REQ-DATA-002 的本地纯层覆盖子门禁。调用方须先独立建立来源、当前信任、固定 persist 全集及完整 receipt 快照；覆盖函数只核对逐步 occurrence 与计数关系，返回不可变摘要。该模块不连接存储、不授予步骤或 attempt 成功资格，尚未接入下述服务链路；完整 verify/complete 与事务仍须单独 Ready/TDD。

S3.9 按 [ADR-0026](adr/0026-attempt-receipt-budget.md) 将摄取预算绑定服务权威 receipt 成员集 R，每 tenant/attempt 的所有 entity/persist 共享 |R|≤1000。新唯一 batch 的业务行、观测来源、receipt、成员/预算代次、原 key 响应及 audit/outbox 同事务；重复 batch 不重复投影或消费。预算成员代次独立于生命周期 version 和事件水位，records 与 complete 共用 attempt/成员保护，不能只比较数量或 final_event_sequence。最后槽位竞争最多提交一份；真实锁/CAS/索引与 MySQL 原子性仍须独立 Ready 和故障验收。

1. 发布不可变流程版本：校验 DSL、适配器精确版本、受限字段、步骤引用和执行预算，计算规范化 JSON 摘要，写版本与审计。
2. 用户带 Idempotency-Key 创建任务。控制面校验账号归属、流程发布状态和输入声明，在一个 MySQL 事务内写 queued 任务、幂等响应及 outbox。
3. outbox 分发器通过行锁领取记录，投递 Celery，再记录投递结果。允许重复投递；消费者必须按事件 ID 幂等，Redis 丢失不能导致已提交任务丢失。调度器也必须定期从 MySQL 扫描到期 queued 任务。
4. 已授权 Agent 调用 claim。控制面以非锁候选定位后，在一个事务内先锁账号锁、再锁候选任务并重新核验归属、状态及 Agent 能力，创建 attempt_id，递增该账号 fencing_token，设置 leased 和租约截止时间。每次领取最多返回一个任务；统一锁序见领域规范及 ADR-0017。
5. Agent 校验流程与适配器版本后上报 attempt.started，再进入 running。每个账号使用独立浏览器上下文；持久化会话须满足本地保护策略，并由账号互斥锁保证单执行者。
6. Agent 执行白名单步骤并上报有序事件。遇到扫码或验证进入 waiting_human，继续心跳；人工点击继续后仍须运行成功探针，不能把人工声明当作登录验证。
7. persist 步骤经 HTTPS 上传带内容摘要的幂等数据批次，控制面校验租约、规范字段与去重键后事务入库并返回 receipt。业务数据不经 Redis 作为权威提交。
8. 最终 verify 核对采集数量、必填字段和入库 receipt。相应权威事件事务按 ADR-0012 关闭失败/未知 attempt 并收敛 job、释放安全锁或隔离未知；complete 对 succeeded/cancelled 通过全部核验后首次终结，对 failed/uncertain 仅确认该 attempt 原结局，不覆盖重试/调和决议。事务须同时写审计、outbox 及幂等响应。

对不确定的浏览器外部结果不提供 exactly-once 承诺。平台缺少幂等接口时，控制面 fencing 只能阻止旧 Agent 继续提交控制面数据，不能撤销已经发出的网页请求。

## 5. 状态、租约与故障恢复

S3.8 的 [ADR-0025](adr/0025-durable-rejection-handoff.md) 为新接收路径增加持久拒收分支：完整准入、全账本检查及私有试算先于任何普通持久写入；首个语义失败前有合格已知停止候选时，在当前身份/租约/held/fencing 仍有效且原 key 可绑定的决策提交点，将 handoff、不可变原拒因、首次 stop 和 audit/outbox 原子保存，普通步骤/job/账本/水位保持零变更。这不是先写普通前缀再部分提交，也不声称 ADR-0024 的两个事务已变成原子。已提交 handoff 由当前获授权的内部维护主体补齐停止接收及拒绝关联，普通拒绝缓存另写；不得重跑原批次、重新停止或用后来状态改写原快照。原 key 标记、异摘要冲突、恢复 worker 条件更新及失败重试均须按该 ADR 限权；提交前仍无持久保证，真实存储结构/CAS/崩溃仍待 Ready/TDD。

S3.7 的 [ADR-0024](adr/0024-rejected-batch-stop-and-recovery.md) 仅补齐合格停止前缀在普通回滚后的单向停止接缝：原事务先释放 key 与全部资源锁，独立停止事务重新认证、验证历史绑定/可信材料并重读当前原 attempt。停止接收、事实去重、原 scope/key/请求摘要/拒绝裁决关联及 audit/outbox 一起提交；原拒绝缓存随后另写，不能描述为两事务原子。停止提交后先恢复不可变关联，不重跑原普通业务或按新 stop/租约改写拒因。同 key 异摘要已占恢复索引或缓存时，本次合格候选快照仍同停止事务保存；候选关联新增不授原缓存恢复权，单 key 索引与旧缓存均不得覆盖。旧租约到期只允许该限权停止，普通事件及独立 attempt 终结的当前租约门禁保持。可信新风险仍走 ADR-0021，已有隔离不清除；未持久交接、活动步骤修复和真实存储事务继续后续 Ready。

S3.6 的 [ADR-0023](adr/0023-step-service-state-linkage.md) 冻结普通活动 step-only 批次成功提交时的联动目标：先校验完整请求、当前身份/归属、租约/账号门禁、账本与步骤，再在私有状态逐事件推演并原子提交。step.failed/cancelled 先写 attempt 停止元数据，公开 job/attempt 状态和锁不随之终结；独立 attempt.failed/uncertain 仍须可报告，但新 key 必须通过 ADR-0019 的当前有效租约、held 绑定等活动门禁，不继承历史终结确认/清扫的租约例外。step.uncertain 当批传播并关闭；同批后缀清扫受限于该完整请求和事务。合格已知停止前缀在普通批次拒绝后的持久交接由 ADR-0025 冻结；不满足该准入条件的拒绝没有此交接保证。上述均为内部目标规格，不构成完整服务 Ready、wire 合同或真实事务证据。

S3.5d 的 [ADR-0022](adr/0022-terminal-attempt-cleanup.md) 将终结后 pending 步骤清扫与执行租约、历史确认、安全报告分开授权：独立有限资格仅在首确认前允许无 active 的旧 attempt 按序记账，不能续租、上传业务结果或改变当前持有者。清扫与 complete 共享账号门禁、旧 attempt 及水位锁；清扫先提交则确认核验新水位，首确认先提交则新 key 清扫拒绝。incident 屏障下仍须分别保留限权清扫、报告及查询接缝，不把它们当继续执行权限。HTTP、可信资格与真实事务仍须另行 Ready/TDD。

S3.5c 按 [ADR-0021](adr/0021-safety-incident-admission-and-recovery.md) 定义独立 safety incident 的目标接缝：在当前认证及历史归属核验后，可信新风险即使不能进入普通账本，仍须与账号隔离/动作屏障同事务保存。普通批次保持拒绝、不部分接受；同账号 claim、扫描器与风险登记共用锁序。原历史终结或确认不被覆盖，账号后来已有新执行者时也不能忽略风险，更不能把屏障提交说成浏览器已停止。传输 DTO、可信核验器、真实事务和授权调和仍须各自 Ready/TDD。

任务状态仅允许 queued、leased、running、waiting_human、cancel_requested、succeeded、failed、cancelled、uncertain；步骤状态仅允许 pending、running、waiting_human、succeeded、failed、cancelled、uncertain。权威状态转换见 [领域与数据](04-domain-and-data.md)。

拟定租约 120 秒、正常心跳 20 秒，Agent 在估计到期前至少 5 秒停止发起新步骤；这些是 M1 故障实验需验证的初始值，不是已测 SLO。服务端以数据库 UTC 时间裁决过期，旧 attempt 或旧 fencing_token 不能续租，也不能提交新执行事件、数据或改变执行结果的完成请求。网络恢复不能复活过期租约。已提交请求的同内容幂等重放可以返回原结果，但不得产生新副作用。已关闭 failed/uncertain attempt 的限权同结局确认由 ADR-0020 单独约束；ADR-0022 的独立清扫资格仅允许原步骤元数据及对应账本追加，不属于恢复执行。

账号锁与租约在同一数据库事务管理。已知尚未开始且没有副作用的尝试，可在有界重试策略内重新排队；执行中失联、结果无法证明或人工处理状态不明时进入 uncertain 并隔离账号。uncertain 禁止盲重跑；调和者提交证据后才能结束为 succeeded、failed 或 cancelled。后续重试是显式的新任务，仍须检查幂等和账号锁。

取消是协作过程：queued 可直接 cancelled；已领取的任务进入 cancel_requested，Agent 在安全边界停止并确认。无法判断是否已完成时进入 uncertain，不能用 cancelled 掩盖不确定副作用。

S3.4a 按 [ADR-0017](adr/0017-cancel-command-observation-contract.md) 定义用户取消路由、服务端粘滞命令、认证 Agent 观察回执、成功完成引用和只读恢复。观察与事件在统一账号锁优先顺序中串行化，回执仅证明已提交事件水位；实际外部完成仍须可信结果链。用户与 Agent 使用各自认证上下文，回执 ID 不授予资源权限。该切片只验证离线传输结构，不实现控制服务、事件归约或数据库事务。

## 6. 扩展与部署

M0 的 [ADR-0020](adr/0020-terminal-attempt-confirmation.md) 为 failed/uncertain 终结事务建立历史证据与有限确认资格：原认证主体可在独立确认窗口内确认原结局，不依赖旧活动锁仍被持有。首确认保存不可变响应并封闭普通账本，只增加旧 attempt 的确认元数据版本；当前 job、账号锁、新 attempt、步骤、预算和事件水位不变。不同 key 同内容只能返回原确认快照；旧同 key 已提交响应沿既有认证规则只读重放。具体持久化、可信事实、窗口配置及 incident 接收仍需服务 Ready 和真实事务验收。

M0 的 attempt 事件及安全重试目标矩阵见 [ADR-0019](adr/0019-attempt-event-and-retry-matrix.md)：新事件锁内核验当前身份/租约/版本后，只追加新后缀；attempt、job、账号锁的实际聚合变化与水位、audit/outbox/幂等响应同事务提交。已知失败结局与结果安全性分层，attempt.failed 可对应 job.uncertain 与 quarantined；不能据失败码释放锁。失败重排与后续独立 claim 分为两个事务，不复活旧 attempt。此为目标规格，真实事务、incident 与终结后确认接收仍未 Ready。

控制面 API 可扩容为多个无状态副本，账号互斥和领取正确性由 MySQL 事务保证；Redis 锁只能作性能优化。调度器允许多副本扫描，依靠数据库唯一键、幂等和行锁去重。Agent 按平台能力、允许账号池、操作系统、DSL/适配器版本匹配；任务不能只因某 Agent 抢先请求就越过授权或能力约束。

不同账号可在资源上限内并行；同账号任意时刻最多一个有效执行租约。每个浏览器上下文、下载目录、临时目录和会话命名空间包含租户及账号标识，临时执行目录再包含 attempt_id。不得并发共享浏览器 profile。能力不匹配应留在队列并暴露可诊断原因，不得默默降级到其他版本。

网络入口只暴露 HTTPS API；数据库与 Redis 在私网。Agent 采用主动出站连接，企业桌面无需开放入站端口。对象上传由控制面签发绑定租户、对象 ID、类型、大小和短时有效期的授权，最终数据库确认后才可引用。详细限制由安全规范定义。

本地 Agent 默认在所属设备的官方浏览器窗口进行人工处理，用户在这台设备完成扫码和验证，不把 profile 复制给其他机器。若未来 Linux 云执行节点需要人工接管，必须提供经身份、租户归属、短时授权和审计保护的远程会话入口；该入口仅绑定当前账号/attempt，禁止公开 CDP、调试端口或通用远程桌面。云接管机制未设计并验证前，该类任务只能路由到可本地人工处理的授权设备，不以截图流假装已支持交互接管。

## 7. 交付与验证边界

| 阶段 | 架构交付 | 退出证据 |
| --- | --- | --- |
| M0 规范基线 | 需求、架构、协议、DSL、数据、安全、测试与追踪关系闭合 | 评审记录；JSON/示例一致性校验；待决事项列明 |
| M1 无 UI 核心真实闭环 | 最小控制面、MySQL、Agent、CLI；一个真实授权商家平台只读采集 | 真实后台数量/字段核对、租约和隔离测试；无需依赖完整调度器 |
| M2 控制调度 | outbox、Redis/Celery、定时调度、多设备、故障恢复 | 重复投递、队列中断、竞争领取、旧 Agent 回传实验 |
| M3 PySide6 | 桌面设备管理和人工接管；复用 Agent 服务 | Mac/Windows 桌面链路与安装升级验证 |
| M4 生产验证 | 容量、安全、恢复、监控和运营准备 | 事先约定的容量/SLO/恢复目标与真实环境验证记录 |

所有阶段采用规范驱动和逐切片 TDD：先明确 AC、契约及状态转换，再写失败测试，再实现，最后重构与集成验收。现阶段只有拟定规范；不得将计划内能力表述为已交付。

## 8. 关联决策

S3.16 按 [ADR-0033](adr/0033-persist-count-content-assessment.md) 将单个固定persist的给定内容计数裁决与既有payload检查/成员覆盖纯层衔接；调用内部重新计算，不接收外部passed摘要。来源接纳、完整R_p的取得、原始存储事实及当前信任仍由受权服务独立核验，纯层不签发见证或接入服务执行。

S3.15 按 [ADR-0032](adr/0032-non-empty-content-assessment.md) 将单一 non_empty 给定内容裁决收敛为标准库纯模块；只在内存中完整核对固定引用、occurrence和有界对象树。它不读取存储、不调用来源验证者、不生成候选/见证，不接入工作流运行路径；服务集成仍须独立 Ready。

- [ADR-0028 来源上下文登记与签发](adr/0028-origin-context-grant.md)：InputRegistration 保存不可变标准输入身份/修订，Origin 引用该修订；信任 epoch 与共享 GrantGroup 授权代次分别控制可信证据和当前提交权限。context_id 只是定位句柄，不能替代当前认证、普通租约或原来源核验。登记/签发及撤销与 records 提交遵循统一资源顺序和提交点重核；实际来源验证器、wire、存储及事务验收仍待 Ready。

- [ADR-0027 receipt 与 persist 可信来源](adr/0027-receipt-persist-provenance.md)：来源由服务核验固定发布定义及 attempt 运行上下文，与新 receipt、业务行、预算成员、原响应和 audit/outbox 一起原子提交；records 与后续步骤事件仍分开提交。来源建立/撤销协议、实际存储和并发门禁须另行 Ready，现有纯 planner 不提供这些保证。

- [ADR-0001 控制面与 Agent 边界](adr/0001-control-agent-boundaries.md)
- [ADR-0002 存储与投递](adr/0002-storage-and-delivery.md)
- [ADR-0003 Python 与依赖](adr/0003-python-and-dependencies.md)
- [OpenAPI 契约](contracts/openapi.json)、[流程规范](05-workflow-spec.md)

## 8. Docker 技术基线（2026-12-04）

用户要求采用 Docker，决策见 [ADR-0013](adr/0013-docker-development-checks.md)。当前先容器化已有包的单元/规格/M0 检查，Compose 仅 checks 一次性服务；Python 与依赖从当前锁定环境复用，运行非 root、只读、无网络/宿主挂载。后续 Linux 控制面 API、scheduler/dispatcher 与所需 MySQL/Redis 在各自真实依赖切片加入 Compose；数据权威、租约、fencing 及 outbox 不因容器化改变。桌面 Agent 仍本机运行浏览器与人工接管；Linux 无头 Agent 容器另行验证，不以检查镜像代替。生产镜像、持久卷、备份/恢复、资源/网络与发布方式在 M4 单独验收。

## S3.17 required_fields 给定标准内容纯层（2026-12-11）

按 [ADR-0034](adr/0034-required-fields-content-assessment.md) 推进。给定标准字段纯层复用完整payload预算扫描，不调用normalize/时区库/I/O；实际原件取得、来源/权限与政策版本固定由调用层另验，不从passed签发见证。完整42条AC/trace、服务/真实事务、商家UAT和生产验收继续planned/not_run，草案不标业务批准。

S3.17后继执行：独立续核59项冻结输入及37项实际缺模块Red后，主代理授权仅新增 required_fields.py；冻结ADR/计划/行为测试保持原字节。独立目标37/37、全单元873/873及214组风险探针通过。首次完整规格6项精确源码库存失败原样保留，主代理仅维护6处库存guard并追加两份successor及必要传递摘要，旧清单、原16项非缓存源码、终结确认guard与trace不改。独立最终规格733/733通过，实现审查见[测试报告](test-reports/s3-required-fields-content-2026-12-11.md)和[审查](reviews/s3-required-fields-content-2026-12-11.md)。冻结ADR保留其就绪前历史状态，本段及后继证据说明实际推进；不扩大UTC/Z业务字段纯层范围，完整AC/trace、真实来源/归属权限/事务、商家UAT和生产验收仍planned/not_run。

## S3.18 权威内容读取与受限适配边界（2026-12-11）

依据 [ADR-0035](adr/0035-authoritative-content-read-boundary.md)。权威读取、来源接纳和给定值内容检查分别核验。读取器从控制面受控目录与固定D定位完整原件；分片闭包和无损映射成立后才调用现有纯层。实际存储格式、读取器、清单发布及完整枚举协议仍未Ready，客户端/Agent不获得数据库或任意原件读取能力。 完整42条AC/trace保持planned/not_run，业务UAT/生产验收另列，草案不表示业务批准。

独立冻结后实际完成144个合成案例、22组串行顺序的目标8/8与完整规格741/741，独立风险探针58组通过。旧业务源码、已有测试、wire/Schema/示例、依赖与42条trace均保持原字节；本轮为有限M0逻辑核对，不称业务TDD。执行身份与范围见[测试报告](test-reports/s3-content-read-boundary-2026-12-11.md)及[独立审查](reviews/s3-content-read-boundary-2026-12-11.md)。下一实际读取切片仍须先明确存储/原件格式、清单发布验证依据、受权读取/映射实现及精确预算/恢复API，再独立Ready/TDD；真实来源、服务事务、业务UAT和生产验收不升级。


## S3.19 给定原生快照无损对应纯层（2026-12-11）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，依据 [ADR-0036](adr/0036-native-content-correspondence.md) 收敛 ADR-0035 §4 中可独立实现的给定值对应检查。输入为两个 ADR-0032 原生快照及固定 source 和五项显式预算；分别完整验证后，核对 occurrence 清单和行序、完整 payload 类型/值、dict 插入顺序及有限 float 的 signed zero。封装键顺序不影响对应，合法空集可对应通过；拒绝只返回脱敏代码，不保留输入。

本轮先冻结精确 API、阶段/首错及预算合同，经独立测试与审查 Ready 后才写测试并实际观察缺失行为 Red，再授权唯一新模块实现。该纯层不读取原件、不证明来源/清单权威或实际全集，不取代必要元数据映射、权限/信任、真实存储与事务。开发、测试、审查写域分离；执行证据后续另记，完整42条AC/trace及服务、业务UAT、生产验收仍planned/not_run，草案不表示业务批准。


S3.19执行记录：冻结ADR SHA-256 64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5、计划7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048及28项行为测试后，独立实际缺模块Red为28 failures/0 errors，才授权唯一新模块。独立目标28/28、全单元901/901通过；首次规格回归6项精确库存失败已保留。主代理维护六处库存及两份新successor，首次最终回归另暴露遗漏的safety库存长度20→21，已单独补录该维护遗漏及失败，未改业务源码或冻结测试；最终规格与审查结果后续另记。见[测试报告](test-reports/s3-native-correspondence-2026-12-11.md)和[独立审查](reviews/s3-native-correspondence-2026-12-11.md)。完整42条AC/trace、实际原件读取/来源与受权适配、服务事务、业务UAT和生产验收状态不升级。


## S3.22 给定 synthetic JSONL 单行有界解码（2026-12-12）

S3.22按 [ADR-0039](adr/0039-bounded-synthetic-row-decoding.md) 定义单条给定 bytes 的纯解码模块，不依赖文件系统、网络、catalog、时钟或用户回调。调用方仍须在取得行前约束 I/O，并在多行间独立核验共享预算与完整闭包；该模块的有限 Ready 不开放完整来源读取器。


S3.23按 [ADR-0040](adr/0040-synthetic-source-runtime-contract.md) 收敛受控运行器、独立当前资格、文件系统能力、读取/发布/恢复操作和可观察故障点。单行ADR-0039的局部成功不自动满足跨行共享预算或逐解析步时间；其内部接缝须先规格化后独立测试再改实现。平台能力、技术规格与实现Ready分别判定。

S3.24按 [ADR-0041](adr/0041-shared-synthetic-row-core.md) 提取单行解析模块内部共享ledger和可中断checkpoint，公开wrapper仍每次建立独立预算。该接缝不接收用户callback，不增加包根导出；合成步数截止不替代未来runtime的单调时钟、等待或OS调用时间检查。读取器、发布器及来源资格仍需各自Ready。

S3.25按 [ADR-0042](adr/0042-independent-synthetic-fixture-publication.md) 建立独立人工fixture预备材料；测试脚本不导入业务源码，不实现runtime/control或第二套业务reader。蓝图预期、原始清单和当次实际文件分别核对，平台能力只绑定该次已拥有根；销毁后不转授未来运行器。未来合格发布仍须在同活runtime和同control门核验资格与生效。
