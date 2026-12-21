# S3.6 活动步骤批次联动规格独立审查

日期：2026-12-08。审查角色仅写本记录，其余文件只读；不读取旧归档、不安装依赖、不新增业务实现。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-HUM-001、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整42条 AC/trace 保持 planned/not_run。

## 当前范围与状态

依据 [ADR-0023](../adr/0023-step-service-state-linkage.md)，审查只针对成功活动步骤批次的七类 step 事件联动矩阵及普通全回滚边界。已交叉核对 ADR-0011/0012/0014/0019/0020/0021/0022、最终111项合成案例、9个完整历史上下文与14项静态检查，限定矩阵无剩余规格阻断。拒绝后无新风险停止的持久化仍是明确的完整服务 Ready 阻断，不因本结论消失。本轮不构成业务批准、真实事务或生产验收。

## 前置选择与兼容性

审查提出 step.failed 终结权若改为立即关闭，会与刚冻结的 step.failed 后由 attempt.failed 关闭的既有正向历史冲突。主代理明确采用 stop-only：仅记录步骤已知失败及旧 attempt 停止屏障，后续独立 attempt.failed/uncertain 按 ADR-0019 终结，保留 waiting_human 与 cancel_requested 来源，不伪回 running 获得重试。step.cancelled 同样不直接终结整体；step.uncertain 仍依 D3 在接受事务立即关闭 attempt、使 job uncertain 并隔离账号。

活动 step.cancelled 没有用户取消时不补造命令，不新增 job running/waiting_human→cancelled 边。最后一步 succeeded 不提前终结 job，也不证明观察取消前全任务已完成。独立 complete 的全部步骤、receipt/verify、取消观察、安全停止和无活动操作门禁仍保留。

## 同批后缀与跨请求权限

审查分别核对三种清扫来源：

- 活动 attempt 已停止后的独立批次，重新核验普通活动归属、当前 held/有效租约/当前 fencing/无 incident 屏障，并为每个清扫事件核验新的可信授权；不能继承上批资格，也不能使用只适用于已关闭 attempt 的 ADR-0022。
- 同一活动入批请求在 scratch 中接受 step.uncertain 后，只能用该事务局部资格清扫原请求的剩余 pending 前缀。资格绑定原请求/key/摘要、原主体、attempt/fencing、刚建立的停止/关闭代次和逐项清扫事实；不跨事务、不接收另一在途终态、不因窗口禁用而妨碍本次 unknown 关闭。
- 关闭已经提交之后的独立新请求，回到 ADR-0022 有限窗口及封账条件；事务局部资格不能被重传或新 key 带出原事务。已提交同 key 相同内容只读原响应，当前认证仍先于缓存。

等待与恢复事件在 scratch 内同步推进 job/attempt；取消下新 started/waiting_human/resumed 拒绝。普通在途结果不清取消命令；step.uncertain 的 cancel_requested→uncertain 以及独立安全终结是粘滞原则的明确终结例外。只有取消命令构成停止时，受限在途上下文使用服务端命令的原绑定，不从客户端代次取得权限，也不为成功凭空增加 attempt 版本。

## 回滚与保留的阻断

审查指出：仅 known failed/cancelled 且安全已证明的停止，若后项非法而全批回滚，不一定满足 ADR-0021 的可信新风险条件。因此不能声称 incident 自动覆盖所有停止请求。主代理已将这种拒绝后的独立持久停止屏障/恢复合同保留为明确服务 Ready 阻断；本 ADR 仅冻结成功活动批次矩阵，不隐瞒该缺口，也不伪造新安全事务。Agent 应停止不证明控制面已持久停止。

含可信 unknown 的失败批次同样全部回滚普通事件、水位、步骤及 scratch 生命周期联动。随后 ADR-0021 以独立事务处理已核实风险，不能保留已回滚的 job/attempt uncertain 或把风险屏障冒充原批次部分接受。原普通 key 和资源锁须先释放，安全范围重新核验归属及当前持有者。

## 版本、固定矩阵与独立执行

每项新增事件使其步骤版本与普通连续水位各+1；job/attempt/account_lock 只在该事件实际改变其权威字段时各+1，同事件多字段只计一次，跨事件累计。等待→恢复→成功时 job/attempt 各+2，不因批末状态相同而抵销；unknown 后 pending 清扫只增对应步骤与水位，不能再次增加关闭/隔离版本。旧停止已存在时 failed/cancelled 不重分配代次或再增 stop 元数据版本。

正式冻结前另修正了两项固定输入问题：共用正向 facts 原先同时将同一结果的 known_failure/unknown_result 置 True，现按事件类型提供适用事实，另设矛盾拒绝与独立风险交接案例；首项语义非法案例原先重复 sequence，会先触发摘要冲突，现将后项改为独立连续序号。它们是规格/oracle修订，不是业务 Red。缓存原响应水位低于当前持久水位的案例也明确只读恢复旧值。

首轮108项中，审查角色用独立只读脚本核对全部34项正向案例的完整历史，从 pending/version0 投影步骤状态与版本，均与源态一致；再对新增接受案例单独推演 job/attempt/账号状态、停止与关闭以及逐事件版本增量，均与显式结果一致。特别核对 waiting_human 上 failed/cancelled 保留等待来源、窗口缺省/非法不妨碍同批 unknown 关闭及后缀、含 unknown 拒绝后不保留 scratch 公开终态、无风险已知停止拒绝不伪造 incident。

首轮独立命令 `.venv/bin/python -m unittest discover -s tests/spec -p test_step_service_linkage_spec.py -v` 为14/14通过，退出码0，无错误或跳过。目标检查同时保护24份源码、wire/Schema/示例/trace及历史 ADR 输入，28项运行时上下文保持 planned/not_run。首轮108项历史身份保留如下，不冒充最终扩展输入的证据：

- fixture：`a3dc7db5da9d74019fe315ebe819f3657cab91d784c7d26d8c3fb1f666eda4ec`。
- 静态测试：`33dc91679c4c917a546f17a1898debddd6defbbd46294604b4da93b14102fd2e`。
- ADR-0023：`5618a070a7c0dc12f61a8e64776cd8c156c6940f8735649ff729a0dace357072`。

首轮后主代理要求补核同结果事实一致性。审查确认初版只拒绝 known_failure 与 unknown_result 同真，仍可能接受 step_success_verified 与 unknown_result 同真的成功，或 result_known 与 unknown_result 同真的活动取消。开发据此收窄 ADR 的同事件结果规则，测试增加两项负例及一项 safe_stop_confirmed 与 unknown_result 同真的合法 uncertain 对照；safe_stop 只证明已停止，不能证明结果已知，也不能把前项 unknown 错带到另一 pending 清扫结果上。三项矛盾负例均要求普通变更为零，只标明已独立核实的新风险应交接，不声称风险事务已提交。

扩展检查后，审查另发现两项历史 unknown/缓存示例残留 step_success_verified=True。测试角色的 target-02 同时由新增一致性断言真实失败1项，唯一日志保留；随后将这两项历史 facts 收敛为 unknown 的适用事实。此修订保持原历史与缓存请求可解释，不能以缓存不重投影为由示意矛盾结果曾成功提交。此处是规格数据/oracle 修订与静态失败记录，不是业务 Red。

最终111项输入下，审查再次独立执行同一目标命令，14/14通过，退出码0、无错误或跳过，运行前后三份输入 SHA-256 一致。另用不导入测试 oracle 的独立只读脚本重核全部35项正向源历史及接受后的 job/attempt/账号、stop/关闭/资格和逐事件版本，并核对三项同结果矛盾负例零普通变更/风险交接，均无差异。最终身份：

- fixture：`f3bc951b2a6c7e7cd9a5533779e853bfd454e99072c70cb2ed8434d6af107598`。
- 静态测试：`e56eb9f9cd6e26aa9c2596b385741247122ef567fcec87d8c9620efc9b01c50a`。
- ADR-0023：`60babbed4904c896546c92bba59a4411123e786546f41a6b0e8107f859a145ef`。

测试角色独立完整规格609/609及其各轮唯一原始日志由[执行报告](../test-reports/s3-step-service-linkage-2026-12-08.md)记录，本审查不将该回归称为自身执行。主规范中的架构条款明确独立 attempt.failed/uncertain 新 key 仍需 ADR-0019 当前有效租约及 held 等活动门禁，不继承历史确认/清扫例外；领域、流程、安全、验收、路线、运维与 Agent 协议未见本轮语义冲突。

真实资格签发/撤销、精确服务/存储/恢复合同、上述停止拒绝缺口、MySQL 并发/CAS/崩溃/outbox、Agent/浏览器/商家 UAT、Docker 新构建与生产验收仍未由本记录执行或放行。未来业务实现必须独立精确 Ready、观察目标缺失行为 Red，再实现并独立 Green/Review。
