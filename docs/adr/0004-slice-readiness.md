# ADR-0004：按切片依赖定义 Ready 与兼容验证

状态：拟议；2026-12-02 静态规范审查完成，尚未获业务批准，切片级验证与工具链锁定待完成；不代表环境已就绪。关联：REQ-TEN-001、REQ-DATA-001、REQ-WF-001、AC-TEN-001-03、AC-DATA-001-01、AC-WF-001-00、AC-WF-001-01；实现及工具链约束见 [ADR-0003](0003-python-and-dependencies.md)。

## 背景

现有候选工具链以 Python 3.12 和 Poetry 为基线，但工作站当前可用 Python、各业务切片的依赖并不相同。若要求在任何业务代码之前先完成 Linux 控制面、MySQL、Redis/Celery 和 macOS/Windows/Linux 浏览器矩阵，会把后续阶段的依赖变成首个纯数据切片的前置条件，且可能在获得必要证据之前促使团队安装或搭建无关服务。另一方面，按切片推进不能削弱 DSL、持久化、调度、浏览器及生产发布各自的真实验收。

## 决策

1. Ready 与兼容冒烟按一个可追踪切片的实际依赖定义。Ready 前列明需求、AC、输入/输出契约、数据影响、测试方案、所需运行时/依赖和外部边界；只为该切片验证并固定其必要工具。依赖其他组件的切片在开始该组件实现前完成对应真实依赖冒烟。跨阶段集成和完整发布矩阵仍须在路线规定的阶段门禁完成。
2. **S1 纯领域数据值与规范化准备不依赖数据库、队列或浏览器。** S1 对应 REQ-TEN-001/REQ-DATA-001、AC-TEN-001-03/AC-DATA-001-01：使用固定合成样本和逐字段基准，先编写测试并观察目标行为缺失导致的 Red，再实现规范 ID、带租户/平台/店铺归属的领域值、Decimal 金额、时间/时区可追溯及缺失/未知值规则。S1 不得借机实现持久化、平台采集、工作流解释或外部副作用。
3. S1 仍须采用 ADR-0003 的候选 Python 3.12/Poetry 工具链；在实现前实测可用性、确定精确版本、创建并检查项目依赖锁，再执行 S1 的 Red/Green。若工具不可用或锁定失败，S1 保持未开始并报告阻断；不得临时以未经验证的全局 Python 版本替代基线，也不得把无关服务安装作为规避方式。
4. DSL 是独立的 Ready 切片：在相关 Red/实现之前固定 JSON Schema Draft 2020-12 validator，实测 Schema 元模式、示例实例和 OpenAPI 中流程定义的一致性，并记录工具、版本、命令和结果；对应 REQ-WF-001、AC-WF-001-01。Draft 2020-12 JSON Schema 校验属于 DSL Ready，不属于 S1 Ready。M0 静态检查、S1 规范化测试或 JSON 解析均不能代替。
5. 依赖边界和真实验收按本 ADR 的切片矩阵执行。Mock 只能用于适合隔离的单元逻辑，不能替代要求真实外部语义的验收。生产和支持范围只按 M4 已确认的部署、支持矩阵、质量目标及运行证据判定。

## 切片依赖与门禁

| 切片/阶段 | 关联需求与验收 | 开始实现前的必要验证 | 保留的后续验收门禁 |
| --- | --- | --- | --- |
| S1 规范数据值与规范化准备 | REQ-TEN-001、REQ-DATA-001；AC-TEN-001-03、AC-DATA-001-01 | Python 3.12 与 Poetry 精确版本实测并固定；可复现依赖锁；固定合成样本的 Red/Green 测试方案。无需 Linux 服务、数据库、队列、浏览器或多 OS 矩阵。 | S1 仅测试纯数据的租户/平台/店铺归属值及复合键规则，不声明已实现或通过运行时租户隔离；AC-TEN-001-03 的本地授权场景/查询集成仍须独立验收，持久化切片另做真实 MySQL 验收。 |
| DSL 校验 | REQ-WF-001、AC-WF-001-00/01 | 固定 Draft 2020-12 validator；真实验证 Schema 元模式、示例实例及 OpenAPI Schema 关联；将非法输入副作用前拒绝纳入先失败测试。 | 覆盖所有定义的边界输入、解释语义和发布/运行契约；该门禁不等于真实浏览器执行。 |
| 数据库持久化/事务 | 相关数据、执行和调度需求；例如 AC-DATA-002-01 | 在确需数据库的切片开始前，准备与候选版本相符的 MySQL 环境并验证连接、迁移和该切片使用的事务/唯一性语义。 | M1 对实际核心 MySQL 契约做真实集成测试；不得以 SQLite 或内存数据库替代。M4 按批准生产部署验证配置、升级、备份恢复与运行目标。 |
| 浏览器适配与采集 | REQ-ADP-001、REQ-CLI-001；AC-ADP-001-01、AC-CLI-001-01 | 浏览器切片开始前验证受控 fixture 隔离、固定数据与真实 Chromium 启动/导航；该验证不前置于 S1。 | M1 真实 Chromium＋本地受控站点完成端到端验收；真实平台授权及业务 UAT 单独验收。M4 按支持矩阵验证目标部署与安装行为。 |
| 调度与队列（M2） | REQ-SCH-001、REQ-EXEC-002/005 等 | 进入相关调度实现前验证实际 Linux 目标环境上的 Redis/Celery 连接与该切片基本投递；不得前置于 S1 或不依赖队列的切片。 | M2 以真实 Redis/Celery 验收重复投递、重启、故障恢复、租约和多分发器竞争；M4 在已确认生产拓扑上验证运维和恢复目标。 |
| 桌面与发行矩阵（M3/M4） | REQ-REL-001、REQ-UI-001；AC-REL-001-01 等 | 在桌面/发行切片开始前确定对应候选 OS、芯片和构建工具并实测；不要求 M1 S1 前完成全矩阵。 | 按已确认的支持矩阵完成干净安装、升级/回滚和浏览器组件验收；M4 生产候选及运维门禁仍须独立通过。 |

REQ-DATA-001 的纯数据测试不自动完成 AC-CLI-001-01 端到端闭环，也不完成数据库相关 AC；各场景仍按追踪矩阵分别记录状态和证据。

## 当前环境证据与状态

2026-12-02 对当前工作站做只读盘点：python3 指向 /opt/homebrew/opt/python@3.15/bin/python3.15，版本为 Python 3.15.0；系统为 macOS 15.7.7 arm64；当前 PATH 未找到 python3.12，poetry --version 返回 command not found。当前 Python 中 jsonschema 与 fastjsonschema 均不可导入，也未发现相应已安装 distribution。盘点命令为：

    python3 -c 'import sys, platform, importlib.util; print(sys.executable); print(sys.version); print(platform.platform()); print(platform.machine()); print({n: importlib.util.find_spec(n) is not None for n in ("jsonschema", "fastjsonschema")})'
    command -v python3.12 poetry
    poetry --version

这只是本机环境盘点，不证明候选 Linux、浏览器、MySQL、Redis 或其他 OS 环境的状态。由于此环境缺少候选 Python 3.12/Poetry 工具链，S1 的可复现锁定前置条件尚未满足，S1 实现未开始；也没有运行 Draft 2020-12 验证器，因此 DSL Ready 未满足。没有据此安装依赖、创建服务、修改系统配置或宣称任何用户批准。

## 影响与未决事项

- 本决策允许先推进不依赖后端基础设施的纯数据 S1；它不改变后续 MySQL、Redis/Celery、真实 Chromium、业务授权、跨 OS 发布或 M4 生产验收责任。
- Python 3.12、Poetry、validator 和各组件精确版本仍须实际验证后固定；支持 OS/芯片、部署主机及生产目标按章程和相应阶段门禁决定，不在本 ADR 中推定。
- 本 ADR 为拟议规范，不能解释为业务负责人已任命、平台已授权、生产目标已确定或用户批准；需求、AC 和追踪状态仍按现有基线维护。
