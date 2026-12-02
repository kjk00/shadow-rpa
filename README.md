# 企业电商自动化平台

本仓库已按用户要求启动全新重建。当前交付为 **SDD 规范草案基线 v0.1**，尚未进入业务代码实现，也未达到生产验收状态。后续使用 TDD 按需求切片开发。

## 重建状态

- 原有脚本、界面、配置、测试及虚拟环境已移动到本机 `.legacy/pre-rebuild/`。原有 25 个源文件/配置/测试文件的 SHA-256 校验记录保存在归档的 `MANIFEST.json` 中。
- `.legacy/` 不纳入 Git；归档可能含敏感材料，恢复和迁移前必须人工检查。不要将归档复制到新业务实现中。
- 原有 Git 仓库当时没有提交历史；本次未创建提交，也未修改 Git 配置。
- 旧版 51 项测试不计入新系统质量证据。当前没有新的业务实现、测试套件、依赖锁文件或构建产物。
- 文档中的接口、状态机、安全与运维要求均为目标规范；通过实现、测试及业务验收后，才能标记为已完成。

## 文档入口

| 文档 | 解决的问题 |
|---|---|
| [项目章程](docs/00-project-charter.md) | 建设目标、范围、假设、决策权限 |
| [需求与验收条件](docs/01-requirements.md) | 需求编号、业务规则、优先级 |
| [质量属性](docs/02-quality-attributes.md) | 容量、性能、可用性、恢复目标的定义 |
| [架构](docs/03-architecture.md) | 控制面、执行面、依赖与部署边界 |
| [领域与数据](docs/04-domain-and-data.md) | 领域模型、约束、事务、数据正确性 |
| [流程规范](docs/05-workflow-spec.md) | DSL、状态机、版本与恢复规则 |
| [安全规范](docs/06-security.md) | 租户、凭据、受限执行及审计 |
| [测试与验收](docs/07-test-and-acceptance.md) | TDD、测试分层与放行门禁 |
| [实施路线](docs/08-delivery-roadmap.md) | 里程碑、依赖、进出条件 |
| [运行维护](docs/09-operations.md) | 部署、告警、备份、恢复和升级 |
| [切片就绪与分阶段验证（ADR-0004）](docs/adr/0004-slice-readiness.md) | S1/DSL Ready 门禁及按实际依赖安排兼容验证 |
| [追踪矩阵](docs/traceability.csv) | 需求到测试及证据的追踪 |
| [API 契约](docs/contracts/openapi.json) | 控制服务与 Agent 接口 |
| [Agent 协议](docs/contracts/agent-protocol.md) | 租约、心跳、事件与结果提交 |
| [DSL Schema](docs/contracts/workflow.schema.json) | 流程文档的结构约束 |
| [开发约定](CONTRIBUTING.md) | 规范变更、TDD 和审查方法 |

## 技术方向

模块化控制服务与独立执行 Agent：FastAPI、MySQL、Redis/服务端 Celery、对象存储、Python/Playwright Agent；SQLite 仅用于 Agent 本地非权威配置及缓存。macOS/Windows/Linux Agent 通过 HTTPS 与控制面通信。PySide6 在 M3 引入。所有选择均以 [ADR](docs/adr/0001-control-agent-boundaries.md) 及兼容验证为依据，不能视为环境已安装或依赖已锁定。

## 实施顺序

M0 规范及契约 → M1 无界面核心与真实采集闭环 → M2 集中控制、调度与多节点 → M3 可视化客户端 → M4 生产验收。

每个业务切片：关联需求和验收条件 → 编写并确认预期失败测试 → 实现 → 重构 → 独立验证。规范变更先于行为变更。

当前尚未提供真实商家平台、授权店铺与业务容量。已在章程中记录；这些信息会阻断对应真实平台验收或容量承诺，不阻断核心契约与隔离测试设计。
