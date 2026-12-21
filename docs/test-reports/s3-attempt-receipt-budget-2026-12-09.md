# S3.9 attempt 级 receipt 预算规格静态核对报告

日期：2026-12-09。依据 [ADR-0026](../adr/0026-attempt-receipt-budget.md)、[计划](../test-plans/s3-attempt-receipt-budget-v1.md)及[固定矩阵](../test-fixtures/s3-attempt-receipt-budget-v1.json)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-EXEC-002/001/003/004、REQ-TEN-001、REQ-AGT-001、REQ-WF-001。完整42条 AC/trace 和18项真实运行上下文继续 planned/not_run。

本轮85个合成固定案例、1004项显式 receipt registry、10份快照、8组串行目标历史，目标19/19及最终完整规格674/674已通过，退出码0。完整规格首轮674项出现2项静态失败，原因是本报告尚未落盘，主文档及计划中的两条引用不存在，并导致 M0 包装检查失败；原始失败保留，未改旧测试或保护输入消除失败。报告落盘后的 full-spec02 按当时输入复验通过；随后计划作用域文字澄清与最终 target02 的身份差异见执行段落，未把修正结果覆盖到早期日志。

本轮只核对 M0 拟定规格、固定数据和文件身份，不是业务 TDD/Red/Green、真实 MySQL 事务/并发/崩溃、HTTP/Agent/浏览器验证、服务 Ready、业务批准或生产验收。测试未导入业务实现、执行工作流或访问数据库/broker。认证、租约、实际内容、可信零行等均是服务已核验的规格符号，不是 Agent 可自报 wire 字段；测试 outcome 标签不是新错误码。

预算由服务权威成员集决定，所有 entity/persist/key 共享1000份表示上限。新 batch（包括同内容新 batch_id 或全 unchanged/updated）提交消费1份；同 batch/entity/核验内容合法复用原 receipt 和计数，不重复投影。1001个边界 registry 成员外有3份新/其他/跨域对照；r0001/r0002 同 entity 同摘要、不同 batch，明确仍是2份 receipt，其他成员覆盖 order/product 和两种 persist 来源。各 case 为独立规格宇宙，不将各 case 的 r-new 提案合并为同一真实持久记录；串行历史仅使用其具体 registry 新成员。

原 key 已保存确定响应先核验当前 auth/tenant/历史归属，可在原 lease 到期、关闭、新 holder、stop/取消或预算成员异常后只读恢复。新 key 即使复用旧 batch，早期及提交点都须核验当前普通门禁；取消/stop 后全部拒绝，不能借 events 在途终态、历史确认或内部维护权限放行。首次实际运行前，独审指出草稿 batch_replay 分支先返回而绕过提交点核验，测试已增加同 batch 的 lease/cancel 失效负例，并把提交门禁放在 new-key 普通受理分支中；这项预执行静态修订不是业务 Red。

提交点另含 tenant、ownership、attempt 当前态、auth、lease/held/fencing/stop/取消/风险。预算满只拒新摄取，不直接 stop/失败/隔离或释放锁，不撤销已确认数据。真实原子提交要求业务行/观测、receipt、成员/代次、原 key 响应及 audit/outbox；静态 deltas 以业务提交组、receipt、预算及普通生命周期零变化编码，不证明数据库原子性。回滚不预占槽位，提交未知保留未知；receipt计数等式与全集/子集关系独立核对。

串行目标历史含最后槽位不同 batch 两顺序、同 batch 两 key、首请求回滚、取消与 records 两顺序，以及 records/complete 两顺序。records先提交会使旧完成成员集失效，新全集仅通过 receipt 子门禁；complete先经其他全部独立条件合法关闭会拒绝新 key records。相同成员数量或事件水位不能代替精确集合；数组重排只证明成员语义，不声明完整请求摘要相同。failed/cancelled/uncertain 合法子集保留全部实际 receipt，真实零行不制造空 receipt。

测试角色只写本轮 fixture/计划/测试/报告及专属 evidence，开发写 ADR26，主代理整合主文档，审查独立复核。初始 testing_s39 草稿后执行能力中断，由 testing_s39_final 接续并确认真实执行能力。沿用已有虚拟环境，没有安装依赖、创建基础设施或读取旧归档。50项保护输入及13项精确非pycache源码文件集合均未变化；744/744单元为历史执行，本轮未重跑。

目标命令为 .venv/bin/python -m unittest discover -s tests/spec -p test_attempt_receipt_budget_spec.py -v，target01 UTC 2026-12-09T05:01:14.827447+00:00 至05:01:14.900454+00:00，19/19，退出码0。首完整命令为 .venv/bin/python -m unittest discover -s tests/spec -v，full-spec01 UTC 2026-12-09T05:01:49.074956+00:00 至05:01:50.656476+00:00，674项中2失败，退出码1。四轮均73项输入前后相同、50项保护匹配和13项源码精确集合匹配。最终完整规格 full-spec02 UTC 2026-12-09T05:03:04.574714+00:00 至05:03:05.953298+00:00，674/674、退出码0，无失败/错误/跳过。full-spec02 的计划身份为 b0df91af0c098a630233a277c3b9128a78af1b19b6f35d798f8f38438a75299f；其后仅在计划补充独立 case/registry 作用域说明，fixture、测试、ADR 未变化。target02-final 按最终计划身份于 UTC 2026-12-09T05:04:17.856083+00:00 至05:04:17.949712+00:00 复验19/19、退出码0。主代理最终整合检查另记。

首次生成运行 wrapper 时，换行字符串写入错误使 wrapper 自身 SyntaxError，unittest尚未启动。修正为 chr(10) 后运行上述目标，不改变 fixture/测试/ADR；该准备错误的原工具输出单列留存，未捕获其精确UTC，不归为静态规格失败或业务 Red。

最终四核心身份为：

- ADR26：d6903eda4eddafb07b82c4d7a9ff57eb6d8316fb97ddcc42da72a1504bd79f42。
- fixture：6e1390df403b902db1ecc1d28d7a0d49774d65b29b3ffab01121a96d897acb1c。
- 静态测试：0277e629240f43bc16dc37fd15aa50e7896fc969e938e0f7976a7928e732a0aa。
- 计划：61edecd3c58074005e6e57f8b3c2c3515dfe9182896678864b5fef116c50792e。

原始证据均使用代码路径，不扩大 Docker 构建上下文：

- `docs/test-reports/evidence/s3-attempt-receipt-budget-test-harness-preflight-error-2026-12-09.txt`，wrapper 准备失败。
- `docs/test-reports/evidence/s3-attempt-receipt-budget-test-target-01-20261209T050114827447Z.txt`，及同前缀 .metadata.json。
- `docs/test-reports/evidence/s3-attempt-receipt-budget-test-full-spec-01-20261209T050149074956Z.txt`，及同前缀 .metadata.json，保留2项失败。
- `docs/test-reports/evidence/s3-attempt-receipt-budget-test-full-spec-02-final-20261209T050304574714Z.txt`，及同前缀 .metadata.json，最终674/674。
- `docs/test-reports/evidence/s3-attempt-receipt-budget-test-target-02-final-20261209T050417856083Z.txt`，及同前缀 .metadata.json，最终计划身份19/19。
- `docs/test-reports/evidence/s3-attempt-receipt-budget-test-final-identities-2026-12-09.json`，四核心/报告/原始输出与metadata身份核对。
- `docs/test-reports/evidence/s3-attempt-receipt-budget-test-protected-inputs-2026-12-09.json`，50项只读保护清单及13项精确源码集合。

后续仍须独立 Ready 与实际缺失行为 Red：完整请求/批次规范化、可信 receipt-step 绑定、真实授权提交协议、预算权威存储/CAS/索引/锁序、MySQL死锁/回滚/崩溃/提交未知/outbox演练、HTTP错误/授权查询/保留、完整complete/检查点、Agent/浏览器、商家UAT、Docker新构建与生产验收。此报告不替代主代理集成检查或独立审查结论。
