# S3.5c 安全 incident 接收与恢复静态规格计划

日期：2026-12-08。状态：M0 规格草案，待独立审查。主链 REQ-EXEC-004 → AC-EXEC-004-02 → T-EXEC-004-02；关联 REQ-EXEC-001/003/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。依据 [ADR-0021](../adr/0021-safety-incident-admission-and-recovery.md) 和[固定合成矩阵](../test-fixtures/s3-safety-incident-v1.json)。完整42条AC/trace继续planned/not_run。

本轮仅冻结安全风险接收与恢复观察的规格：可信新风险即使来源attempt已过期、封账、确认或原批次被拒绝，仍须进入独立安全登记，不能借此恢复执行或清扫。测试不调用现有业务planner、不实现incident reducer、不增加HTTP DTO/错误码/服务。分类标签和数值均是合成规格符号；认证、风险来源、绑定及状态由服务权威验证，不能由Agent自报布尔值成为可信事实。

## 输入、预期与独立核对

fixture冻结71个独立合成案例：13身份、7可信来源、10接收、8原批拒绝、6当前持有者、2 claim 顺序、10幂等/恢复关联、6报告恢复、6持久化、3保留边界；另18项上下文保持planned/not_run。fixture使用固定baseline与overlay，字段均为精确规格字段，不是wire contract。每例列出来源绑定、当前状态、风险/幂等/提交条件与预期资源增量及继续动作禁令。独立测试核对固定分类、前置条件和后置不变量：先验证授权/原绑定/可信风险；新风险安全事务原子提交incident、账号隔离与当前活动attempt屏障；普通事件/步骤/来源attempt及job历史快照、fencing、预算与普通水位不变。固定oracle的语义先经审查，hash仅保护身份，不能证明正确性。

覆盖当前有效身份、tenant/account/job/attempt/Agent/历史fence绑定，撤销先于缓存；旧租约、过期complete窗口、封账、原attempt确认及原job已调和不吞新风险；未核实客户端风险/错绑数据不能隔离他店。拒绝原批保留原HTTP拒绝语义，普通事件零部分提交；可信安全事实独立持久成功才可声明已登记，失败不谎称账号已隔离。已有leased/running等当前attempt必须同事务设置粘滞屏障，不能把屏障写成浏览器已停止的证明；claim先/incident先两种串行结果分列。

同key同内容读取与同key异内容冲突、新key同风险跨key去重、新风险独立登记分别检查。安全事务保存原普通拒绝裁决快照与scope/key/规范化请求摘要，且不保存为完整HTTP响应；原业务缓存单独写入。原缓存已存在时不得覆盖。若安全提交后、拒绝缓存前崩溃，按原key核对后可用冻结裁决快照重建，不重跑业务或根据隔离后的状态重算拒绝；相同risk identity只追加必要关联、不新增incident或版本。旧已处理风险重放不重新隔离，但新的可信风险可再次设置安全屏障。查询仅可观察已登记/处理中/未找到/不可见，不得清除屏障、解除隔离或授予动作权限；未找到不等于未发生。响应丢失使用同key恢复/重试；未成功持久化不允许执行继续。

## 证据与保护范围

测试角色仅写本计划、fixture、tests/spec/test_safety_incident_spec.py、本轮报告与evidence/s3-safety-incident-*。开发维护ADR-0021，主代理维护主规范，审查角色只读核对。新前缀runner保存命令、UTC起止、环境、退出码、方法数、输入前后SHA-256及原始日志，首次静态失败如发生照实保留，不称业务Red。

本轮独立基线：unit744/744、spec567/567、M0 67 OK/1预期warning/0失败、Poetry锁一致性通过；计数包含本轮新增证据JSON。OpenAPI、双方workflow Schema、trace及全部src Python共16份输入基线保存在代码路径`docs/test-reports/evidence/s3-safety-incident-protected-inputs-2026-12-08.json`；正式测试内固定摘要，不依赖Docker排除的evidence文件。目标测试核对上述字节及README、需求、架构、领域、workflow、安全、验收、路线、运维、Agent协议和m0-review同步引用。主代理负责最终全量规格/M0/锁/差异检查，源码守恒时复用已执行单元证据，不无理由重跑。

## 尚未执行与实现Ready门禁

真实认证/权限撤销及可信证据签发、服务核验与规范化算法、稳定事实唯一键与冲突保留策略、请求/制品/风险预算、存储失败恢复与retention、终结后清扫和安全解除隔离、完整step→job/attempt联动、HTTP/Agent协议映射必须先分别冻结。随后细化真实MySQL事务/CAS/锁序/outbox及claim竞争、原批拒绝与独立登记接缝、同/异key并发、响应丢失、提交前后崩溃及恢复场景，独立Ready后先观察缺失行为Red，再实施并独立Green/Review。

fixture的context_only_cases均planned/not_run：包括提交前崩溃零提交、提交后响应丢失同key恢复、事务任一写入失败全部回滚、claim双序、认证撤销竞争、跨key唯一约束、原批拒绝安全登记故障、查询不可见及未找到、保留配置失败、受控浏览器屏障、授权人工调和。静态检查通过不证明上述运行时能力；真实浏览器/商家UAT、Docker新构建和生产验收继续未完成。
