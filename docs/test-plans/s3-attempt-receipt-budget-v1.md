# S3.9 attempt 级 receipt 预算规格静态计划

日期：2026-12-09。依据 [ADR-0026](../adr/0026-attempt-receipt-budget.md)，主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-EXEC-002/001/003/004、REQ-TEN-001、REQ-AGT-001、REQ-WF-001。完整42条 AC/trace 保持 planned/not_run。

本轮为 M0 合成规格核对，不调用业务实现、HTTP、数据库、broker、Agent 或浏览器，不证明业务 TDD、真实并发/崩溃、服务 Ready、业务批准或生产验收。认证、租约、实际内容核验、可信零行和完整完成条件均为服务已核验的规格符号，不能转为 Agent 自报布尔字段；outcome 标签也不是新 wire 错误码。

固定85例、1004项显式 receipt registry（1001份边界成员加3份新/其他/跨域对照）、10份显式快照、4组槽位/重复/回滚串行历史、2组取消顺序和2组 records/complete 顺序。各 standalone case 为独立规格宇宙：registry 定义 snapshot/schedule 的持久成员；proposed_receipt 是该 case 的局部新提案，不能把不同 case 中的 r-new 合并为同一真实 receipt。18项真实运行上下文全为 planned/not_run。1000来自既有 complete.receipt_ids 表示上限，不是生产容量；order/product 和全部 persist 共享预算，r0001/r0002 同实体同摘要不同 batch 对照仍有2成员，其余交错成员覆盖多 entity/persist。

检查0/1/998/999/1000边界与1001拒绝、服务成员/计数不一致、重复成员、500条/2 MiB及越界、记录校验/摘要失败；全 inserted/updated/unchanged 新 batch 均消费1份。批次身份绑定 entity 与核验内容，完整 key 请求摘要另行约束；同 batch 复用原 receipt/计数为0消费，不重放业务观测。原 key 确定响应先经当前认证/tenant/历史归属，可跨原 lease 过期、关闭、新 holder、stop/取消及预算异常只读恢复；new-key 复用仍须当前普通准入，effective_stop 后拒绝。

包括 new-key 同 batch 复用在内的普通受理在提交点重新核验当前 auth/tenant/ownership、attempt running、lease/held/fencing/stop/取消/风险。预算满或回滚不新增 receipt/局部业务，提交未知不得猜测+0/+1。结果描述只编码业务提交组与receipt预算增量，ADR另要求业务行/观测、receipt、成员/代次、原响应和 audit/outbox 同事务；静态组计数不证明真实事务原子性。全部普通生命周期、步骤/事件水位、账号、租约、fencing 和重试次数增量为0。

四组显式槽位历史分别为两不同 batch 的两种顺序、同 batch 两 key 复用、首请求回滚后第二请求提交。取消先提交拒新 records，records 先提交保留已确认 receipt。records 先提交后 complete 旧成员集拒绝，新全集仅通过 receipt 子门禁；complete 先经全部独立条件合法关闭后新 key records 拒绝。后两组为串行目标推导，不使用“并发测试已通过”表述。成功 complete 精确成员相等，不只比数量/水位；数组重排只证明集合语义，不声明相同请求摘要。failed/cancelled/uncertain 合法子集不减少实际成员，零 persist 不制造空 receipt。

测试角色独占新 fixture、计划、静态测试、报告及专属 evidence/s3-attempt-receipt-budget-test-*。原 testing_s39 建立草稿后执行能力中断，testing_s39_final 接续并在首次实际执行前完善上述边界。开发独占 ADR26，审查独立复核，主代理整合。50项保护输入和13项精确非pycache源码文件集以只读 manifest 为准：`docs/test-reports/evidence/s3-attempt-receipt-budget-test-protected-inputs-2026-12-09.json`。不读取恢复归档、不新增依赖。744/744单元为历史证据，源码不变不重复执行。

拟执行目标：`.venv/bin/python -m unittest discover -s tests/spec -p test_attempt_receipt_budget_spec.py -v`；完整规格：`.venv/bin/python -m unittest discover -s tests/spec -v`。逐轮保留命令、UTC起止、退出码、前后输入SHA、50项保护和精确源码集合、raw摘要。所有失败留存并如实分类，固定fixture摘要；独立审查不导入本测试oracle。实际结果见[报告](../test-reports/s3-attempt-receipt-budget-2026-12-09.md)，新增原始证据只用代码路径引用。

后续仍须精确完整请求/批次规范化、真实授权提交协议、预算存储/CAS/唯一约束/锁序、MySQL死锁/回滚/崩溃/提交未知/outbox演练、HTTP错误/只读查询/保留、receipt-step可信绑定、完整complete/检查点、Agent/浏览器、商家UAT、Docker新构建和生产验收。未来业务实现须独立 Ready、实际观察缺失行为失败，再实现并独立回归。
