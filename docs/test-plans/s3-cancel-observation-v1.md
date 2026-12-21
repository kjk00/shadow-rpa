# S3.4a 取消命令与观察回执合同测试计划

状态：2026-12-07 固定 oracle 草案，待独立 Ready。主链 REQ-EXEC-005 → AC-EXEC-005-01 → T-EXEC-005-01 的附属合同子范围 T-EXEC-005-02，关联 REQ-EXEC-001/AC-EXEC-001-01。不新增完整业务 AC，42 条完整 trace 继续 planned/not_run；草案尚未获业务批准。

依据 [ADR-0017](../adr/0017-cancel-command-observation-contract.md) 和 [固定向量](../test-fixtures/s3-cancel-observation-v1.json)。仅检查未发布 v1 的 HTTP 路由声明与真实 Draft 2020-12 Schema 实例，不实现 HTTP 处理器、控制服务、数据库、Agent、事件归约或状态联动。合同 Red/Green 不称业务 TDD、服务 Ready 或生产验收。

## 固定验收预期

167 个合成完整 JSON 实例，23 合法、144 非法，覆盖四个新增 DTO 与 HeartbeatResponse、CompleteRequest、AttemptStatus 的完整嵌套对象。每例的 expected_valid 由 ADR 给定，不读取修复后的 Schema 生成。另有12个上下文场景全部 planned/not_run，不能计为通过。

- JobCancelResponse：cancelled 仅 job_id/job_state；cancel_requested 必带 attempt_id/cancel_command_id；禁止其他状态、额外属性、缺字段和非法 UUID。
- CancelObservedRequest：仅 cancel_command_id/fencing_token，拒绝自报 tenant/job/agent/attempt、时间、水位、布尔证明、内部 facts 和未知字段。
- CancelObservation：observation_id/cancel_command_id/attempt_id/fencing_token/observed_at/observed_event_sequence 六字段完整；水位非负 integer；observed_at 沿用 UtcTimestamp（UTC Z、至多六位小数、绝对末尾、真实日历和时钟）；覆盖 null/非法 UUID/数字与非法日期等。
- CancelCommandStatus：awaiting_observation 禁 observation；observed 必带完整回执。AttemptStatus 允许不含命令，含命令时完整嵌套校验；不把跨对象 UUID 相等或水位关系当成 Schema 能力。
- HeartbeatResponse：continue 禁 cancel_reason/cancel_command_id，cancel 必带 UUID 命令 ID，原因可选且沿用1024长度限制。
- CompleteRequest：正常 succeeded 可无观察 ID；succeeded 可附 UUID 观察 ID；failed/cancelled/uncertain 即使既有失败/未知证据完整也禁止观察 ID。原 receipt_ids、outcome 等既有要求继续由回归验证。

HTTP 静态声明：POST /jobs/{job_id}/cancel 使用 userBearerAuth 覆盖 Agent 默认身份，JobId 为必填路径 UUID，无请求体，要求 Idempotency-Key，200 返回 JobCancelResponse；POST /agents/attempts/{attempt_id}/cancel-observed 使用 Agent 身份、必填路径 UUID 和幂等 key、必填 CancelObservedRequest 请求体、200 直接返回 CancelObservation。两路错误声明覆盖401/403/404/409/422/503。现有只读 GET 恢复入口维持 AttemptStatus 响应。静态声明不证明实际鉴权、幂等或 HTTP 错误优先级。

## 测试执行门禁

独立审查 fixture 和计划、ADR/协议 Ready 后才新增目标 spec，主代理确认后运行未修复 OpenAPI。新增 Schema 未存在时以明确的缺合同断言失败收敛，不允许 unresolved ref/import/environment error 冒充 Red；现有 heartbeat/complete/status 的实例误判单独统计。Red 记录精确命令、UTC、退出码、failures/errors 和文件 SHA-256。开发只能在主代理核验 Red 后改合同。fixture/测试 Red→Green 身份守恒，不为实现放宽 oracle。

使用已存在的 .venv Python、jsonschema/referencing，不新增依赖。真实 Draft202012Validator、FormatChecker（测试实例独立注册 date-time 日历 checker）、本地 components 引用、显式拒绝 remote retrieval。UUID checker 实际验证格式；时间 checker 的正/负探针必须执行，不能仅声明 FormatChecker 存在。每个向量校验输入无变异，诊断只含合成 case_id/Schema/keyword，不输出原始载荷。

目标命令：.venv/bin/python -m unittest discover -s tests/spec -p test_cancel_observation_contract.py -v。Green 后独立运行全量 unit、全量 spec、tools/check_m0.py；主代理负责旧非目标 OpenAPI 保留门禁的精确维护，首次失败须保留。锁与 diff 检查、最终 Review/主文档整合分别报告。执行记录见 docs/test-reports/s3-cancel-observation-2026-12-07.md，计划值不冒充实测。

## 明确保留的服务门禁

12项上下文单列：用户权限/租户归属、新请求租约及当前 attempt/Agent/fencing、同 key 已提交响应回放、新 key 二次观察重新过门禁、单次服务端连续水位采样、仅新事件推进水位、跨对象 command/observation 绑定、取消成功竞争证据、只读恢复不续租/改水位、未知副作用隔离、真实 MySQL 锁序/竞争/死锁、audit/outbox/幂等/崩溃恢复。所有仍 planned/not_run。浏览器、商家平台、Docker 新镜像、业务 UAT 和生产验收也未在本切片执行。
