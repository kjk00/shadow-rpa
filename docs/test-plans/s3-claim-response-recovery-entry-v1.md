# S3 claim 响应丢失恢复协议准入清单

日期：2026-12-21。状态：M0/S3 claim 恢复协议准入盘点已完成；内部协议已按 [ADR-0060](../adr/0060-claim-operation-identity-and-response-recovery.md) 通过独立 Ready。HTTP/Agent wire 已按 ADR-0060 同步，服务实现与业务验收仍未 Ready。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004、REQ-AGT-001、REQ-DATA-002。依据 [ADR-0019](../adr/0019-attempt-event-and-retry-matrix.md)、[领域与数据](../04-domain-and-data.md)、[Agent 协议](../contracts/agent-protocol.md) 与 [Claim OpenAPI](../contracts/openapi.json)。本清单记录内部协议入口及后续服务门禁，不新增数据库结构或业务行为。

## 1. 已冻结的相邻合同边界

- 当前 `POST /agents/claim` 已在 OpenAPI 与 Agent 协议声明必需的 `Idempotency-Key`，并按 ADR-0060 绑定 claim operation identity；相同 `ClaimRequest` 仍不足以证明是同一次创建操作，也不能用能力集合匹配历史 claim。该 wire 同步是规格合同变更，不是服务运行时实现或业务验收证据。
- ADR-0019 与领域文档定义的目标是：成功 claim 创建新 attempt、推进账号 fencing token、将 job 置为 leased、建立租约，并使 `attempts_started` 增加一次；已提交 attempt 即使尚未 started、进程崩溃或租约到期也不退款。这些仍是服务目标合同，不是本地实现或真实事务证据。
- ADR-0019 关于 claim 关联键未定的表述是其冻结时的历史基线；当前状态由 ADR-0060 及已同步的 OpenAPI/Agent 协议规定。claim 使用必需 `Idempotency-Key`，同 key、同请求的已提交重放返回 HTTP 200 原 ClaimResponse，`no_candidate` 返回 HTTP 204 并保留 reservation。不能把其他路由规则泛化为 claim 的其他结果映射。
- claim 的上述两个 wire outcome 已冻结，但不表示恢复运行实现已存在。commit-unknown、稳定拒绝、墓碑、异摘要冲突与不可见情形的其他 HTTP 映射、错误优先级和任何查询路由仍待服务合同决定。
- 真实数据库提交/崩溃性质、认证与租户可见性仍须在服务 Ready 后验证；本清单不构成 MySQL、服务或业务验收证据。

## 2. 后续合同必须裁决的安全性质

以下是准入与测试需显式裁决的目标性质，不声称它们已由现有 claim wire 或实现保证：

- 响应丢失、提交结果未知、依赖不可用或恢复查询未找到，不得被解释成“claim 确定未提交”。提交未知期间不得用新 key 重做同一逻辑领取，也不得据未知结果启动浏览器副作用。未知状态不要求停止不同账号的独立 claim 工作；同账号/同 job 的新操作仍须由服务按当前锁、活动 attempt、隔离和预算门禁裁决。恢复升级预算与 HTTP 呈现仍须服务/部署合同冻结。
- 对可识别的同一已提交 claim 操作，当前 wire 规定同 key、同请求重传返回 HTTP 200 原 ClaimResponse；不得二次创建 attempt、重复增加预算或再次推进 fencing token，也不得延长原 lease。恢复快照与当前账号锁、隔离状态及后续 holder 是不同事实；额外只读查询接缝仍待服务合同。
- 并发的独立新 claim 必须遵守既有账号门禁、租约和 fencing 规则；遇到 incident/quarantine 时不得绕过屏障。不同账号的独立 claim 不因另一个 operation unknown 一概停止；同账号/同 job 的新操作不得由客户端自行判定可执行，须重新通过当前门禁。
- 只有服务权威确认 `rolled_back_without_creation` 且证明不存在残留副作用后，后续独立领取才可使用新操作身份。网络错误、超时、重启或一次未找到都不是该证明；确认回滚所需证据与重试等待策略仍须服务合同决定。

## 3. Ready 前必须由责任方决定

内部合成规格已由主代理在 DEC-008 授权下形成技术选择，并经开发、测试和审查角色独立复核为 Ready；不等待真实平台或商家样本。以下未决项属于 HTTP/Agent 服务合同或部署门禁，不能反向解释为内部协议未 Ready：

1. **操作身份与重放**：内部目标已在 ADR-0060 Ready：每次逻辑 claim 使用稳定 Idempotency-Key，绑定 tenant、认证 Agent、scope 和请求摘要。同 key 重传与异摘要冲突边界已冻结；OpenAPI/Agent wire 已同步，运行时重放行为仍待服务 Ready 验证。
2. **结果恢复接缝**：响应丢失后如何在不知道 `attempt_id` 时恢复原操作；POST 重传与只读查询如何分工；当前认证、tenant/Agent 可见性、凭据吊销、轮换和历史主体绑定如何核验。不能只依赖未知 attempt ID，也不能让 key 成为 bearer capability。
3. **状态机与终结条件**：内部状态迁移、`not_found`/`invisible`/`unavailable` 观察边界、`no_candidate` reservation 保留及 operation version 矩阵已独立核对通过。服务实现仍须定义权威恢复执行者/证据接线及 HTTP 状态映射；稳定拒绝不得与回滚证明混淆。
4. **墓碑与保留**：响应清理后墓碑作用域、原 attempt 引用、摘要冲突、已提交/无创建/未知结论和不可见行为；墓碑清理后必须保持无法核实语义。精确保存期限、备份/删除和恢复目标未提供前不设默认窗口。
5. **队列与 Agent 恢复**：重复投递、Agent 崩溃重启、迟到响应和并发新 claim 如何关联；何时允许启动新 identity；未知提交期间禁止重做原领取，但不把它扩展成对无关账号工作的全局停止。恢复预算、退避与运维升级由适用部署责任人提供输入。
6. **持久化与事务**：operation reservation、claim 副作用、结果快照与 audit/outbox 的原子边界；逻辑状态顺序、唯一操作结果、version/token/budget 零增量及成功增量已由内部协议冻结。reservation 与资源锁的物理协调、真实表/索引/CAS/MySQL 崩溃机制留给服务 Ready 验证。

责任边界：DEC-008 授权主代理裁决内部技术合同；ADR-0060 的 operation identity、状态机、版本、安全边界、JCS/SHA-256 目标和向量输入已通过独立规格 Ready。跨语言 parser/JCS/hash 实现仍须在服务 Ready 验证。后续 HTTP 错误映射、同 key 等待行为、物理表/索引/锁/CAS、commit unknown 持久恢复、墓碑备份清理及真实 MySQL 故障验证属于服务/API Ready。真实平台授权、商家样本及 UAT 不阻断本地规格节点；数据地域、个人信息和生产保留决策不由本清单设值，仍阻断真实数据 UAT/生产放行。

## 4. 独立 Ready 后的最小故障矩阵

测试计划应至少分别检查：

| 故障/竞争点 | 必须保持的不变量 |
| --- | --- |
| 事务开始前或提交前失败并回滚 | 无新 attempt、预算不增、token/锁/job 无部分改变；只有服务证据能确认回滚后才允许按冻结协议重试 |
| 提交结果未知 | 不断言已提交或已回滚；验证冻结协议定义的恢复/升级行为，不把未知当成未提交 |
| 提交成功、响应丢失 | 当前 wire 对同 key、同请求返回 HTTP 200 原 ClaimResponse 历史快照；不二次创建、不再扣预算、不推进 token、不延长 lease |
| 同一操作身份、请求内容冲突 | 按待冻结的冲突语义验证；任何拒绝都不得覆盖已提交结果或创建第二个 attempt |
| 重复队列投递、Agent 重启、并发同操作请求 | 对协议识别为同一操作的并发观察验证至多一个创建结果；新的合法操作仍可在预算/门禁允许时创建后续 attempt。不能凭本地能力或一次未找到推断旧操作未提交 |
| 新操作与旧恢复并发、claim 与 incident/quarantine 竞争 | claim 先按 ADR-0060 取得 operation reservation，再在账号门禁下按 ADR-0017 顺序重核验候选；reservation 与资源锁的物理协调仍待服务 Ready。历史恢复不授权当前执行，quarantine 不被旧响应清除 |
| audit/outbox 或任一 claim 写入失败 | 不留孤立审计/发件记录或部分账号/job/attempt/token/预算变化；提交未知另按专门恢复判定处理 |
| 已提交结果保留期边界、依赖不可用/不可见 | 分别测试真正未找到、不可见和依赖不可用；不得用“未找到”替代“已回滚”，也不得泄漏跨租户/Agent 的存在性。具体状态与错误编码待冻结 |

纯规格阶段可用合成夹具核对结构和矩阵覆盖，但不得称行为 Red/Green。真实服务 Ready 之后，测试角色需在真实事务依赖上逐故障点观察缺失行为 Red；实现后由独立角色复核事务、并发及提交未知场景。

## 5. 本节点退出条件

本清单落盘只记录准入边界，不授权服务实现或运行时行为变更。内部协议矩阵与 wire 同步已完成；本清单不要求回退或重复修改既有合同。新增 wire 字段、HTTP 映射或 Agent 行为仍须先形成对应服务/API Ready、精确测试及独立复核，真实依赖行为须观察 Red 后才能实施。AC-EXEC-001-01、AC-EXEC-003-01/02、AC-EXEC-004-01/02/03、AC-AGT-001-01 与 AC-DATA-002-01 继续 `planned/not_run`，完整业务验收及生产验收不升级。
