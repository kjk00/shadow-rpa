# S3.5a attempt事件与安全重试矩阵测试计划

日期：2026-12-08。状态：M0规格草案，待固定向量独立Ready。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-DATA-002。依据 [ADR-0019](../adr/0019-attempt-event-and-retry-matrix.md) 与 [合成矩阵](../test-fixtures/s3-attempt-event-matrix-v1.json)。完整42条AC/trace及全部服务门禁继续planned/not_run。

## 规格范围与合成编码

本轮只冻结3种attempt事件的源态/结果、安全失败分层、计数与版本不变量，不引入reducer、服务、DTO、表迁移或依赖。fixture的snapshot和trusted_facts仅为可审查的规格编码，不是函数签名或可由Agent提交的布尔字段；所有ID、时间、token、版本和预算数均为合成示例，不构成默认容量/业务策略。CLOSED只作为接受后的必需事务后置条件，不作为可选外部事实。

固定矩阵含138个事件案例（61接受、77拒绝），其中18项是3事件×6有效job/attempt活动配对；另有6项重放/同key情境、14项预算操作示例及11项planned上下文。每个事件案例固定完整input、expected snapshot、资源版本/事件追加/创建计数delta、原attempt complete结局及外部incident标记。拒绝的风险标记不代表已保存incident或隔离；普通拒绝输出和计数完全不变。

事件矩阵逐项覆盖：started唯一leased/leased+水位0准入和取消/stop拒绝；非活动/错配源态；已知失败每项SAFE事实缺失/False后的job uncertain但attempt failed；安全重排与leased专有NOT_STARTED/NO_EFFECTS；waiting_human/cancel_requested禁止直接queued；RETRY_SAFE/POLICY缺失/False；预算耗尽、非法精确类型与未知优先；KNOWN/UNKNOWN矛盾；每类认证/绑定/fence/lease/版本/序号/历史门禁失败。步骤状态与版本、取消事实、既有receipt证据不因该矩阵伪造清扫或复活。

重放表区分已提交同key同内容只读原响应、新key同事件须重验当前租约与源态，以及同key异内容冲突。预算表只保证已识别的同一已提交创建操作不会重复计数；当前claim没有Idempotency-Key，不能从相同ClaimRequest推断同一操作。响应丢失的创建关联与恢复协议单列planned上下文。

## 本轮静态检查

测试角色独占本计划、新增 `tests/spec/test_attempt_event_matrix_spec.py`、报告与 `evidence/s3-attempt-event-matrix-*`；开发角色维护ADR和fixture，主代理维护主规格，审查角色独立逐项复核oracle。独立Ready冻结后，正式执行 `.venv/bin/python -m unittest discover -s tests/spec -p test_attempt_event_matrix_spec.py -v`，记录实际命令/UTC/解释器/退出码/方法数及fixture/test/ADR身份。

静态测试只核对身份、结构、固定覆盖、明确数值不变量和文档范围：138事件完整输出、全部AE/AF行覆盖、18有效配对、接受后资源版本与delta吻合/水位+1/旧attempt关闭停止；拒绝和重放零变更；14预算示例的派生剩余量和只按新创建计数；9个非法计数在事件案例内按拒绝检查；步骤不变、取消粘滞；完整trace和11上下文均未验收；8个主文档交叉引用存在。不得在测试内另写业务reducer、调用现有执行模块生成expected或把静态通过称为业务Green。

草拟阶段的静态断言错误和不完整文档引用按实际记录，不计缺失业务行为Red。最终检查需分别记录完整unit/spec回归、M0 checker、锁一致性和diff；主代理整合文档后再做最终一致性检查。

## 将来真正行为Red/Green与服务验收

未来实现前另行冻结精确内部API/输入输出/错误优先级/类型与绑定合同，独立Ready后先新增行为测试，实际观察因目标行为缺失造成的Red，再授权实现并独立Green/Review。必须验证不可变输出/输入不变性、错误路径、重放与每资源版本CAS以及缺失行为本身；本轮文件检查不能替代这些证据。

真实认证与事实签发、HTTP租约/fencing/账本接收、终结后complete/清扫权限、独立unknown incident与拒绝/超时恢复、step全联动、退避/deadline/检查点/receipt预算、MySQL并发/崩溃/outbox/幂等恢复、授权调和、claim响应丢失、Agent/浏览器/商家平台、Docker与生产验收均planned/not_run。业务UAT仍由授权业务方签收。
