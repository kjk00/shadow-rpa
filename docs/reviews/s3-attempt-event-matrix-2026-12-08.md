# S3.5a attempt 事件与安全重试矩阵独立审查

日期：2026-12-08。关联 `REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01`，并关联 `REQ-EXEC-003/004/005`、`REQ-DATA-002`。本审查只覆盖 M0 规格矩阵，不代表业务批准、服务实现或完整 AC 验收。

## 规格 Ready 复核

ADR-0019 的范围、边界和安全优先级无阻断。三类 attempt 事件仍受既有连续账本、认证/租户/资源绑定、当前 fencing、租约、版本和账号锁门禁约束；本轮不新增 HTTP DTO、OpenAPI 字段、纯 reducer、表迁移或服务行为。`attempt.started` 只允许未取消/停止/隔离的 `leased/leased` 源态，且权威历史没有已确认 started/step 事件、水位为 0，事件序号为 1；取消先登记时拒绝新 started，客户端 `occurred_at` 不能补授权。

`attempt.failed` 保留 attempt 的已知失败结局；当 `SETTLED ∧ STOPPED ∧ IDLE` 任一事实未被可信证明时，job 进入 `uncertain` 并保持账号 quarantine，不能把 failed attempt 改写成 uncertain。`attempt.uncertain` 才关闭为 uncertain，预算耗尽或取消请求不能降级其 unknown 语义。安全重排只适用于 `leased`/`running`，其中 leased 另需 `NOT_STARTED ∧ NO_EFFECTS`；`waiting_human` 和 `cancel_requested` 不得直接 queued。

`CLOSED` 已明确为接受事务的后置条件，不是外部输入事实，也不参与在安全重排与终态失败之间选择；无法在同一事务关闭旧 attempt 时整体回滚。事件水位对每个新接受事件恰增 1；job、attempt、account_lock 仅在聚合实际改变时各增 1；步骤状态/版本不变。重放不重新投影、不重复关闭、不推进水位、预算或 fencing。

重试预算定义一致：`max_attempts` 包含首次 attempt，`attempts_started` 只在新 claim 成功创建并提交 attempt 时加 1；失败排队、事件、拒绝和回滚不重复消费。现有 `/agents/claim` 没有 `Idempotency-Key`，相同 ClaimRequest 不等于同一创建操作；响应丢失关联、重领及恢复协议明确保持 `planned/not_run`。

## 固定矩阵独立核对

固定 fixture `docs/test-fixtures/s3-attempt-event-matrix-v1.json` 当前 SHA-256 为 `66bde82d741588c15bc0d4cca9fb3a1a553bb8885cab792e3b5f680e5b4981b8`，含 138 个事件案例（61 接受、77 拒绝）、6 个重放案例、14 个预算场景和 11 个 planned/not_run 上下文。18 个有效活动配对覆盖三类事件与 leased/running/waiting_human/cancel_requested 组合；拒绝案例覆盖非活动源态、取消/停止、终态、账本/绑定/租约/版本失败、矛盾 KNOWN/UNKNOWN、非法预算类型和已隔离账号。

逐项检查确认：

- 唯一 accepted `attempt.started` 是 `leased/leased`、sequence=1、历史水位=0；
- `attempt.failed`/`attempt.uncertain` 的 job、attempt、账号锁结果按 SAFE、unknown 优先级和取消粘滞矩阵变化；
- waiting_human/cancel_requested 没有直接 queued 行；
- 所有 accepted event 的 ledger 水位为输入值加 1，attempts_started/new_attempts/new_fencing_tokens/step_version_changes 保持 0；
- 拒绝与重放案例快照及所有 delta 保持不变；
- 预算场景只在 committed claim 创建时计数，`max_attempts=1` 边界及未开始/崩溃不退款均有覆盖；
- fixture 的 synthetic_only、trusted facts 非 wire booleans、CLOSED 后置条件和静态规格范围声明与 ADR 一致。

## 测试与主文档状态

本节保留初审背景：初审时静态测试 5 个方法中 4 个通过，缺口是 `docs/08-delivery-roadmap.md` 的 ADR-0019 交叉引用。独立测试角色本轮首次实际运行时该引用已补齐，另有 `docs/m0-review.md` 引用未完成，因此仍为 4 通过、1 失败；具体首次日志以[执行记录](../test-reports/s3-attempt-event-matrix-2026-12-08.md)为准。这两处均为主文档同步缺口，不是缺失业务行为 Red，目标测试和 fixture 未因此改写。

最终主文档已同步 ADR-0019 子范围，审查确认领域状态表不再将 running→queued 写为立即扣减预算；ADR-0012 保留原 D4 选项摘要，同时明确计数只在后续独立 claim 创建提交时递增。旧 attempt 的 stop 粘滞与新 claim 的准入分开；完整服务矩阵、终结后权限和真实事务仍未 Ready，没有把子矩阵规格核对推广成服务验收。

审查独立运行目标静态测试为 **5/5、退出0**，并逐项核对接受行的 SAFE/重试资格/预算/取消条件、attempt 与 job 结局分层、未知隔离以及资源实际聚合变化与 version delta。另核验[检查汇总](../test-reports/evidence/s3-attempt-event-matrix-checks-2026-12-08.json)中审查时已记录的前7次运行的原始日志 SHA-256 和各次关键输入前后身份一致；首次失败保留，最终目标5/5、单元744/744、规格559/559、M0快照62项OK/1条预期warning/0失败，锁和差异检查通过。warning是39个未来计划测试路径尚不存在。全量结果由独立测试角色执行，审查未将其表述为自行重跑。主代理随后执行的 integrated-m0 与 integrated-diff 均退出0，作为最终整合检查另行记录，不包含在上述审查核验的前7次运行中。

最终固定 fixture SHA-256 仍为上述 `66bde82d741588c15bc0d4cca9fb3a1a553bb8885cab792e3b5f680e5b4981b8`；目标测试为 `02666c3f6c30d05d689bc0c9d83973440ea0fdba784a7744edfaf70ad5ced36d`，ADR-0019 为 `ab0fc1843a0e7318e54fa6ac26dab9d9c2c9d330a93de37645d5aefea0bee182`。ADR 的拟定/待 Ready 和 fixture 的 `oracle_draft_pending_independent_ready` 保留为冻结输入的历史状态；本记录确认的仅为该静态规格子范围独立核对通过，不改变草案业务批准状态，也不授予 reducer/服务实现 Ready。

本轮静态检查不得被表述为业务 Red/Green。未来实现仍须另行冻结 reducer/服务合同，先观察真实缺失行为 Red，再实现、独立 Green 和 Review。可信事实签发、HTTP 接收与租约/fencing、终结后 complete/清扫权限、unknown incident 及响应丢失恢复、step→job/attempt 联动、退避/deadline/checkpoint/receipt 预算、MySQL 并发/崩溃/outbox/claim 响应丢失、调和解隔离、Agent/浏览器/商家平台、Docker、UAT 和生产验收均保持 `planned/not_run`。

审查结论：**S3.5a 静态规格子范围独立核对通过，无未关闭的规格阻断；主文档同步与最终目标检查已完成。** 后续实现仍须另行冻结精确合同并独立 Ready，按真实行为 Red→实现→独立 Green/Review 推进。
