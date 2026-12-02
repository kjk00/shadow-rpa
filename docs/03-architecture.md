# 企业电商自动化平台架构规范

状态：拟定；M0 静态规范一致性复核于 2026-12-02 完成，草案尚未获业务批准；本文不代表系统已经实现、测试通过或可用于生产。

## 1. 目标与边界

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

1. 发布不可变流程版本：校验 DSL、适配器精确版本、受限字段、步骤引用和执行预算，计算规范化 JSON 摘要，写版本与审计。
2. 用户带 Idempotency-Key 创建任务。控制面校验账号归属、流程发布状态和输入声明，在一个 MySQL 事务内写 queued 任务、幂等响应及 outbox。
3. outbox 分发器通过行锁领取记录，投递 Celery，再记录投递结果。允许重复投递；消费者必须按事件 ID 幂等，Redis 丢失不能导致已提交任务丢失。调度器也必须定期从 MySQL 扫描到期 queued 任务。
4. 已授权 Agent 调用 claim。控制面在一个事务内锁定候选任务和账号锁，检查 Agent 能力，创建 attempt_id，递增该账号 fencing_token，设置 leased 和租约截止时间。每次领取最多返回一个任务。
5. Agent 校验流程与适配器版本后上报 attempt.started，再进入 running。每个账号使用独立浏览器上下文；持久化会话须满足本地保护策略，并由账号互斥锁保证单执行者。
6. Agent 执行白名单步骤并上报有序事件。遇到扫码或验证进入 waiting_human，继续心跳；人工点击继续后仍须运行成功探针，不能把人工声明当作登录验证。
7. persist 步骤经 HTTPS 上传带内容摘要的幂等数据批次，控制面校验租约、规范字段与去重键后事务入库并返回 receipt。业务数据不经 Redis 作为权威提交。
8. 最终 verify 核对采集数量、必填字段和入库 receipt。complete 在同一 MySQL 事务内校验租约及状态、终结 attempt/job、释放或隔离账号锁、写审计与 outbox。

对不确定的浏览器外部结果不提供 exactly-once 承诺。平台缺少幂等接口时，控制面 fencing 只能阻止旧 Agent 继续提交控制面数据，不能撤销已经发出的网页请求。

## 5. 状态、租约与故障恢复

任务状态仅允许 queued、leased、running、waiting_human、cancel_requested、succeeded、failed、cancelled、uncertain；步骤状态仅允许 pending、running、waiting_human、succeeded、failed、cancelled、uncertain。权威状态转换见 [领域与数据](04-domain-and-data.md)。

拟定租约 120 秒、正常心跳 20 秒，Agent 在估计到期前至少 5 秒停止发起新步骤；这些是 M1 故障实验需验证的初始值，不是已测 SLO。服务端以数据库 UTC 时间裁决过期，旧 attempt 或旧 fencing_token 不能续租，也不能提交新事件、数据或完成请求。网络恢复不能复活过期租约。已提交请求的同内容幂等重放可以返回原结果，但不得产生新副作用。

账号锁与租约在同一数据库事务管理。已知尚未开始且没有副作用的尝试，可在有界重试策略内重新排队；执行中失联、结果无法证明或人工处理状态不明时进入 uncertain 并隔离账号。uncertain 禁止盲重跑；调和者提交证据后才能结束为 succeeded、failed 或 cancelled。后续重试是显式的新任务，仍须检查幂等和账号锁。

取消是协作过程：queued 可直接 cancelled；已领取的任务进入 cancel_requested，Agent 在安全边界停止并确认。无法判断是否已完成时进入 uncertain，不能用 cancelled 掩盖不确定副作用。

## 6. 扩展与部署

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

- [ADR-0001 控制面与 Agent 边界](adr/0001-control-agent-boundaries.md)
- [ADR-0002 存储与投递](adr/0002-storage-and-delivery.md)
- [ADR-0003 Python 与依赖](adr/0003-python-and-dependencies.md)
- [OpenAPI 契约](contracts/openapi.json)、[流程规范](05-workflow-spec.md)
