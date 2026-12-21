# ADR-0008：执行状态转换纯逻辑核心

状态：拟定；日期：2026-12-03。关联：REQ-EXEC-001、AC-EXEC-001-01、T-EXEC-001-01。本文只冻结 S3.1 的纯逻辑边界，尚未获业务批准。

2026-12-04 执行补记：本轮已对现有实现进行独立规格核对及边界回归，19/19 通过，见 [S3.1 执行记录](../test-reports/s3-state-machine-2026-12-04.md)。本轮开始时实现与 16 项测试均已存在，新增/补强测试首次即 Green；历史 Red 未能核验，不据此宣称完成 TDD 或切片 Done。此补记不增加业务合同，也不解除持久化、事件、租约与恢复的后续门禁。

## 背景

任务状态表已经定义了允许的目标状态，但持久化版本、事件映射、租约事务、检查点和崩溃恢复仍需在后续 MySQL/Agent 切片中验证。直接实现服务端状态更新会把未决的数据库与协议语义误写成既定事实。

## 决策

S3.1 只提供无 I/O 的状态转换裁决函数：调用方传入当前状态、目标状态、当前版本、期望版本和一组已由上层核实的 guard facts；函数返回不可变的接受结果（目标状态、版本加一）或稳定拒绝结果（安全化后的当前状态/版本、错误码）。本层不读取时钟、数据库、队列、租约、凭据或网络，也不宣称并发线性化、事件账本、持久化恢复或外部副作用安全。guard facts 是上层证据的输入，不是本层鉴权。

版本是本切片的乐观并发输入契约：`expected_version` 必须等于 `current_version`，且接受后严格增加 1；版本字段是否落到哪个 MySQL 表以及事务如何原子更新，留待后续 ADR 和真实依赖测试。拒绝不改变状态或版本。

任务状态枚举固定为 `queued`、`leased`、`running`、`waiting_human`、`cancel_requested`、`succeeded`、`failed`、`cancelled`、`uncertain`。步骤状态枚举固定为 `pending`、`running`、`waiting_human`、`succeeded`、`failed`、`cancelled`、`uncertain`。`succeeded`、`failed`、`cancelled` 没有出边；任务 `uncertain` 只能在带授权核对证据的输入下收敛到三个终态，步骤 `uncertain` 在此切片为无出边挂起态。attempt 状态和 job/attempt/step 联动不在本切片实现。

任务允许边及 guard：

| 当前 | 目标 | guard facts |
| --- | --- | --- |
| queued | leased | `authorized_agent`、`capability_match`、`account_available`、`next_eligible`、`attempt_created` |
| queued | cancelled | `cancel_authorized`、`no_valid_attempt` |
| leased | running | `valid_lease`、`attempt_started` |
| leased | queued | `attempt_proven_not_started`、`no_side_effects`、`safe_to_retry`、`retry_budget_remaining`、`attempt_closed` |
| leased | cancel_requested | `cancel_authorized` |
| leased | failed | `known_failure` |
| leased | uncertain | `unknown_result` |
| running | waiting_human | `human_wait_defined` |
| running | queued | `no_unresolved_side_effects`、`safe_to_retry`、`retry_budget_remaining`、`attempt_closed` |
| running | cancel_requested | `cancel_authorized` |
| running | succeeded | `all_required_steps_succeeded`、`final_verification_passed` |
| running | failed | `known_failure` |
| running | uncertain | `unknown_result` |
| waiting_human | running | `valid_lease`、`human_probe_passed` |
| waiting_human | cancel_requested | `cancel_authorized` |
| waiting_human | failed | `known_failure` |
| waiting_human | uncertain | `unknown_result` |
| cancel_requested | cancelled | `safe_stop_confirmed`、`result_known` |
| cancel_requested | succeeded | `success_evidence_complete` |
| cancel_requested | failed | `known_failure` |
| cancel_requested | uncertain | `unknown_result` |
| uncertain | succeeded | `reconciliation_authorized`、`reconciliation_evidence`、`success_evidence_complete` |
| uncertain | failed | `reconciliation_authorized`、`reconciliation_evidence`、`known_failure` |
| uncertain | cancelled | `reconciliation_authorized`、`reconciliation_evidence`、`safe_stop_confirmed` |

步骤允许边及 guard：`pending→running` 需要 `step_is_current`、`sequence_is_next` 和 `step_start_allowed`；`pending→cancelled` 需要 `cancel_authorized`；`running→succeeded` 需要 `step_success_verified`；`running→waiting_human` 需要 `human_wait_defined`；`waiting_human→running` 需要 `human_probe_passed`；运行或人工等待到 `failed`/`uncertain` 需要相应已知失败/未知结果；运行或人工等待到 `cancelled` 需要 `safe_stop_confirmed` 与 `result_known`。步骤 `uncertain` 在本切片视为挂起态，不定义其后续调和边；授权调和只对任务状态定义，步骤级状态如何随任务调和留待后续决策。成功、失败、取消及挂起步骤均没有出边。

拒绝码固定为 `INVALID_STATE`、`INVALID_VERSION`、`STALE_VERSION`、`NOOP_TRANSITION` 和 `TRANSITION_GUARD_FAILED`。结果只携带标量状态/版本：若当前状态属于已知枚举则保留它，否则为 `None`；若当前版本是非负原生整数则保留它，否则为 `None`。拒绝结果不回显目标状态、guard 内容或无效/未知动态值，从而使浅不可变结果也不引用调用方可变对象。事件类型到状态的完整映射、`step.uncertain` 的表达、取消竞争的事件顺序、成功流程的空 receipt、重试预算计数、检查点原子性和持久化恢复列入后续决策，不由本 ADR 推断。

## 验证边界

S3.1 的测试只证明枚举、表中纯转换、guard 拒绝、版本拒绝、终态不可改写和输入不变性。它不能证明 AC-EXEC-001 的持久化、进程退出后的可解释记录、并发竞争、租约/fencing、事件幂等或真实外部结果；完整追踪仍保持 `planned/not_run`。
