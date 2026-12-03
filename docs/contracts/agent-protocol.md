# Agent HTTPS 协议 v1

状态：拟定；M0 静态规范一致性复核于 2026-12-02 完成，草案尚未获业务批准。OpenAPI 是字段和路径契约，本协议补充顺序、事务与故障语义；二者冲突时必须修订基线，不得自行选一份实现。对应 REQ-AGT-001、REQ-ACC-001、REQ-EXEC-001 至 REQ-EXEC-005、REQ-HUM-001、REQ-OBS-001。

## 1. 连接与身份

Agent 在 macOS、Windows、Linux 主动通过 HTTPS 连接 `/api/v1`，不直连数据库、Redis 或 Celery。设备凭据按 tenant/agent 签发与撤销；用户 Token 不能调用 Agent 接口，Agent Token 不能调用用户工作流/任务管理接口。tenant_id 与 agent_id 由认证上下文取得，请求体不接受租户覆盖字段。设备注册与凭据轮换的完整管理接口留在后续 IAM 切片，本协议以已完成安全注册为前提，不提供“自报 agent_id 即可信”的捷径。安全细节见 [安全规范](../06-security.md)。

## 2. 正常时序

1. `POST /api/v1/agents/claim` 携带本机系统与已安装适配器/DSL 能力；服务端仅将其与注册授权取交集。无任务返回 204，可等待 0–25 秒；Agent 随机退避后再领，不忙轮询。
2. 200 响应返回 job、account_context、不可变流程定义与摘要、attempt_id、fencing_token、lease_expires_at、server_time。Agent 检查兼容性、摘要、账号上下文和本地隔离目录。
3. `POST /api/v1/agents/attempts/{attempt_id}/events` 上报 attempt.started；只有当前有效租约可从 leased 变 running。之后依次报告步骤事件。
4. 独立心跳通道每约 20 秒调用 `/api/v1/agents/attempts/{attempt_id}/heartbeat`。不能让浏览器阻塞、人工等待或大文件上传阻止续租。
5. persist 通过 `/api/v1/agents/attempts/{attempt_id}/records` 提交结构化批次，使用 receipt 核对；事件只携带脱敏摘要，不塞入整批订单。
6. `/api/v1/agents/attempts/{attempt_id}/complete` 提交最终结果和已确认的事件序号/receipt，服务端验证后原子收敛状态。Agent 确认响应后清理临时材料，保留政策允许的诊断摘要。

## 3. 租约与账号锁

初始拟定租约 120 秒、心跳 20 秒；响应给出实际截止时间与下一心跳建议，参数以服务端为准。服务端以数据库 UTC 时钟计算过期，条件为 now < lease_expires_at；Agent 用响应 server_time、单调时钟和往返时延估计剩余租期，在到期前至少 5 秒停止新动作。

每次领取产生新 attempt_id 和按账号严格递增的 fencing_token。token 在 JSON 中是正十进制字符串，不是浮点数。所有续租、事件、数据和完成请求带 token，服务端同时校验当前 Agent、账号锁、attempt、租约与任务状态。过期请求返回 409 LEASE_EXPIRED，旧 token 返回 409 STALE_FENCE，禁止续租复活。

Agent 遇到这两个错误立即停止执行和新提交，关闭或冻结受控浏览器，报告本地诊断并等待服务端指派。无法中止的在途网页请求结果不能被推定为未发生。控制面将未知执行结果置 uncertain，账号锁 quarantined，不能让另一 Agent 接力盲跑。

## 4. 事件顺序与幂等

事件带 UUID event_id、单调递增 sequence（从 1 起）、UTC occurred_at、type、可选 step_id 与受限 data。sequence 在同一 attempt 连续递增；服务端在事务内校验并追加，批次内也必须连续。attempt.started 必须先于第一条 step.started；步骤完成必须匹配当前步骤。

每次 events 最多 100 条；重复 event_id/sequence 且内容摘要一致返回原确认，内容不同返回 409 IDEMPOTENCY_CONFLICT，出现缺口返回 409 EVENT_SEQUENCE_GAP。允许批次含已确认前缀，但新增后缀必须紧接服务端序号，不能修改前缀。事件实际到达时间另由服务端记录，不能信任本地 occurred_at 作租约裁决。

events、records、complete、用户创建任务及取消/调和操作均要求 Idempotency-Key；key 在 tenant+认证主体+操作范围内唯一。相同 key 不同规范化请求返回 409。已完成请求的同内容重放只返回已保存结果，不再次延长租约或产生副作用，因此在租约过期后仍可返回先前已提交的确定响应；未成功提交的新请求仍必须检查有效租约。

Agent 可以在 SQLite 缓冲非敏感事件与 receipt 摘要以便网络恢复重传，但缓冲不是授权，租约失效不能继续排空成新业务写入。缓存丢失可重建，不能作为权威执行恢复依据。

## 5. 心跳、人工处理和取消

heartbeat 返回已确认的任务状态、租约截止时间、server_time、command=continue/cancel 与 next_heartbeat_seconds。状态上报不能越过 events 状态机直接使任务成功。leased 状态应先尽快发送 attempt.started；等待人工时继续发送心跳并遵守步骤及任务总时限。

人工处理在本地 CLI/PySide6 完成；进入时发送 step.waiting_human，控制面显示 waiting_human。人工继续后执行适配器 success_probe，成功才发送 step.resumed，并回到 running；点击继续本身不是登录成功证据。

用户取消后控制面置 cancel_requested，后续心跳 command=cancel。Agent 停止新步骤，在安全边界中止，发送剩余步骤 cancelled 事件并 complete(cancelled)。取消响应只证明请求登记；queued 任务例外，可直接终结。若动作结果不确定则 complete(uncertain)，而不是谎称 cancelled。若操作在 Agent 观察取消前已完成且证据完整，可 complete(succeeded)，控制面保留取消竞争审计。

## 6. 数据与证据

`/api/v1/agents/attempts/{attempt_id}/records` 只接受当前有效 attempt 的规范订单或商品，单批最多 500 条、编码后最多 2 MiB。batch_id 与 content_sha256 固定绑定；content_sha256 是 RFC 8785 规范化 records 数组的 SHA-256。校验失败整批不提交；receipt 的 accepted_count 必须等于 inserted+updated+unchanged。金额字符串、ID 字符串、UTC 与来源时区要求见 [数据规范](../04-domain-and-data.md)。

按 [ADR-0006](../adr/0006-product-normalization.md) 对齐当前未发布草案：商品必须携带 source_updated_at / source_updated_at_raw；订单必须携带 source_created_at / source_created_at_raw / source_updated_at / source_updated_at_raw。UTC 时间使用 Z 且小数秒不超过六位，原始来源文本单独保留；observed_at 是采集时间，不得代替源更新时间参与版本比较。金额字符串最多 16 位整数和 4 位小数，不允许负数或 float；具体字段以 OpenAPI 为准。

纯领域 CanonicalOrder/CanonicalProduct.to_dict() 是内部映射，不能直接作为 HTTP DTO 上传：租户/账号来自认证 attempt，不接受请求体自选；observed_at 从可信 scope 映射到记录顶层，原始 source 时间映射到对应 raw 字段，provenance 只保留允许的来源信息。此段是合同要求，S1 纯数据实现不表示 HTTP 映射/认证/服务已实现。

上传对象应先通过 `/api/v1/agents/attempts/{attempt_id}/artifacts/uploads` 获取绑定租户、当前 attempt、类型和大小的短期授权，再 PUT 到返回的 HTTPS 地址，最后调用 `/api/v1/agents/artifacts/{artifact_id}/confirm` 校验实际大小和摘要；只有已确认 artifact_id 可进入事件或结果。签名地址视为秘密，不进入日志；默认禁止上传未脱敏的登录页、二维码、Cookie 与账号凭据。对象存储成功但确认失败的孤儿对象由受控清理任务处理。

complete(succeeded) 必须引用全部 persist receipt，final_event_sequence 必须等于服务端已确认序号，所有必需步骤已成功且最终核对通过。failed 需要已知错误代码；uncertain 需要不确定原因和已有证据。服务端状态机不接受单凭 Agent outcome 字段跳过步骤、租约或结果检查。

## 7. 错误与恢复表

| 情况 | Agent 行为 | 控制面行为 |
| --- | --- | --- |
| 401/403 | 停止领取/执行，提示重新绑定或权限修复，不循环尝试密码 | 拒绝访问，按策略吊销；已有未知执行进入调和路径 |
| 409 LEASE_EXPIRED / STALE_FENCE | 停止新动作与提交；不能自行换 token | 拒绝旧持有者；隔离未知结果 |
| 409 EVENT_SEQUENCE_GAP | 查询最后确认序号并重传缺失事件；不创建另一执行尝试 | 返回 last_accepted_sequence，不接受跳过事件 |
| 409 IDEMPOTENCY_CONFLICT / DATA_VERSION_CONFLICT | 停止该请求，报告一致性错误 | 不覆盖原请求/新数据，记录审计 |
| 422 | 修复流程/数据或报告已知失败，不按瞬态故障无限重试 | 返回结构化字段错误，不部分写入批次 |
| 429/503/网络失败 | 指数退避并加随机抖动、尊重 Retry-After；只在租约仍可保证时继续 | 以 MySQL 已提交事务为准；重复投递幂等 |
| 完成响应丢失 | 同 Idempotency-Key 同内容重传；可查询自己的 attempt | 已完成同内容返回原结果，不重新执行网页操作 |
| 进程崩溃或本地缓存丢失 | 重启后先查 attempt，不根据缓存自行续跑 | 过期扫描按证据判定安全重排或 uncertain |

`GET /api/v1/agents/attempts/{attempt_id}` 只允许所属 Agent 查询已分配尝试，返回状态、最后事件序号与租约，用于回传恢复，不授予重新执行权限。uncertain 仅通过用户侧调和接口处理，Agent 无此权限。

## 8. 兼容与验收

路径主版本 v1；破坏性字段或语义变化升级主版本。可选响应字段只能按明确兼容规则增加；请求未知字段拒绝。新 DSL/适配器能力必须注册并经服务端匹配，不得“尽力解释”不认识的步骤。

2026-12-03 ADR-0006 的记录字段对齐发生在未发布、未批准的 v1 草案内，无既有已发布客户兼容承诺；这不是已发布合同破坏性变更可不升版本的例外。

M1 必测：双 Agent 同账号竞争、租约边界与服务器时钟、过期续租拒绝、旧 token 回传拒绝、事件/批次重复和冲突、取消竞争、人工等待保活、完成响应丢失、uncertain 不自动重排。M2 再加入队列重复投递、Redis 丢失、控制面多副本竞争。Mac/Windows/Linux 的声明支持必须分别取得执行记录，不能由一套 mock 测试推断。
