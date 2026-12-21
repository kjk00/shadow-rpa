# S3.6 成功活动步骤批次联动与回滚边界规格计划

日期：2026-12-08。依据 [ADR-0023](../adr/0023-step-service-state-linkage.md) 及[固定矩阵](../test-fixtures/s3-step-service-linkage-v1.json)。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-HUM-001、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整42条 AC/trace 继续 planned/not_run。

本轮仅做 M0 合成规格静态核对，不调用业务 reducer、HTTP、数据库或既有纯 planner，不称业务 Red/Green。111个固定案例使用9个权威历史上下文；28个运行上下文单列 planned/not_run。服务认证、当前租约、可信事实、完整请求/事件/停止代次绑定均为规格前提，不能直接映射为客户端提交的布尔字段。错误标签不是新增 wire 错误码。

独立测试从原始事实推导七类步骤事件的 scratch 状态、累计版本和完整批次结果，核对显式 oracle。覆盖 waiting/resumed 的 job/attempt 同步、回到初始公开态仍累计+2；step.failed/cancelled只首次写attempt.stop，保留公开源态/held锁；step.uncertain立即关闭和传播/quarantine，确认/清扫窗口禁用仍关闭且同批合法pending后缀仍受理；跨请求受活动或ADR-0022独立资格；取消粘滞、waiting不能直接成功、可信在途结果与停止代次；首中末非法全普通回滚、摘要冲突优先缺口、历史前缀过滤、缓存原响应水位与当前持久水位区分、100/101边界。

step.failed/cancelled后项非法且无可信风险时，普通stop也回滚。独立拒绝后持久停止/恢复仍为明确服务Ready阻断，不能伪造incident或宣称控制面已屏障。unknown/可信新风险的独立交接只输出必要性，不把ADR-0021安全事务伪称已经执行，也不保留普通scratch uncertain结局。

测试保护src、OpenAPI、两份workflow Schema、示例、trace和历史ADR-0011/0012/0014/0019/0020/0021/0022字节；主代理同步主规格，开发仅维护新ADR，测试仅写本计划、fixture、tests/spec/test_step_service_linkage_spec.py、对应报告与evidence/s3-step-service-linkage-*，审查独立检查源态与风险。证据使用每次运行唯一文件名，记录命令、UTC起止、退出码、输入前后SHA-256及输出摘要；报告引用新evidence使用代码路径，避免改变Docker构建上下文。

只读基线已复跑单元744/744、规格595/595通过。新增目标14/14、全规格609/609通过，执行详情见[报告](../test-reports/s3-step-service-linkage-2026-12-08.md)。真实IAM/资格签发、拒绝后持久屏障、独立attempt终结/complete、HTTP/查询/规范化/保留、MySQL锁/CAS/原子性/竞争/崩溃/outbox、浏览器、商家UAT、Docker及生产验收仍未执行。未来实现须精确Ready、缺失行为实际Red、实现和独立Green/Review。
