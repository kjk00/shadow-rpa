# S3.5d 终结后受限步骤清扫规格计划

日期：2026-12-08。状态：M0 内部规格，待独立静态核对。依据 [ADR-0022](../adr/0022-terminal-attempt-cleanup.md) 与[固定矩阵](../test-fixtures/s3-terminal-attempt-cleanup-v1.json)。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整42条 AC/trace 继续 planned/not_run。

本轮不运行 reducer、HTTP 或数据库，不增加服务或依赖，不称业务 Red/Green。fixture 中资格、当前认证、历史绑定、数据库逻辑时间和错误标签均为合成规格符号，不能直接成为客户端自报事实、生产默认窗口或 wire 错误码。

85个固定案例覆盖四种关闭快照；all-pending never-started；部分及完整前缀、100项边界；旧租约、新 holder/token、incident 和调和；当前认证、全部历史绑定、凭据轮换/吊销；独立窗口、起止边界及配置失败；active/矛盾布局；完整批次结构、摘要冲突先于缺口、新后缀顺序及后项失败全回滚；同 key 缓存、新 key 历史前缀过滤及封账；complete 两个提交顺序。每新增事件只使一个 pending 步骤版本与账本水位各+1；旧 attempt、当前及历史 job/账号、新 holder、确认、receipt、预算、token、租约及隔离均零变化。

测试从固定原始事实独立推导必要拒绝偏序、重放过滤、布局与顺序，再逐例核对显式 oracle；hash 仅冻结文件身份，不证明 oracle 正确。18项上下文单列 planned/not_run，包括真实 IAM/资格签发、MySQL 并发/CAS/原子性、claim/incident/complete 竞争、提交未知与崩溃、保留、浏览器、商家 UAT 及生产验收。静态矩阵中的竞争后快照只验证规则相容，不证明实际锁实现。

测试角色独占本计划、fixture、tests/spec/test_terminal_attempt_cleanup_spec.py、同名本轮报告及 evidence/s3-terminal-attempt-cleanup-*。开发维护 ADR-0022，主代理同步主规范，审查只写独立审查记录。正式运行前固定 OpenAPI、两份 workflow Schema、示例、trace 与全部 src Python 的 SHA-256；保护历史 ADR-0012/0014/0019/0020/0021。每次运行使用唯一日志名，记录命令、UTC起止、退出码、输入前后摘要与输出摘要，保留实际失败。

基线已只读复跑：S3.5c目标14/14、全规格581/581、单元744/744通过；这些只证明当时本地范围。S3.5d实际执行结果见[报告](../test-reports/s3-terminal-attempt-cleanup-2026-12-08.md)：最终目标14/14、全规格595/595通过；源码未改时不无理由重复单元。未来服务实现仍须精确合同 Ready、实际缺失行为 Red、实现及独立 Green/Review。
