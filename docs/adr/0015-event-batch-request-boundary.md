# ADR-0015：attempt 与 step 事件请求的结构接缝

状态：2026-12-04 请求结构子范围已通过独立 Ready、实际合同 Red、限定 OpenAPI 修订、独立 Green 与 Review。测试与审查核对195个固定实例（73合法、122非法）一致，100项类型对完整，13项上下文保持planned/not_run。旧Schema实际误接受的78项混批/多attempt实例和1项静态分支断言失败已由原始证据核验；修订后目标201/201、全量单元744/744、规格345/345通过，M0静态30 OK/1预期warning/0失败，锁与差异检查通过。切片 S3.3d；主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，同时涉及 REQ-AGT-001 的 Agent 合同。全部 42 条完整 AC/trace 保持 planned/not_run。本 ADR 不表示服务、业务 UAT 或生产批准。

## 1. 问题与范围

[ADR-0012](0012-execution-lifecycle-decisions.md) §3.7 已选择 attempt 类型单事件请求、step/attempt 混批整批拒绝、不拆分重排、共享连续账本；修订前的未发布 OpenAPI `EventBatchRequest.events` 仍允许十种事件任意组合，S3.3d 已完成该结构合同修订。已实现的 [S3.3c](0014-step-batch-projection.md) 严格 step-only，不能因此将整个 HTTP events 接口改成只接受 step，或偷偷过滤 attempt 后调用步骤计划器。

本切片只修复完整原始请求数组的 JSON Schema 合同，并同步请求顺序、重放及错误优先级的文字边界。不新增 src 入口、HTTP 服务、attempt reducer、摘要计算、鉴权、租约、数据库或依赖。复用已固定的 Python 3.12 / Poetry、jsonschema 4.26.0 与 referencing 0.37.0。合同实例的 Red/Green 只证明 Schema 修复，不冒充服务业务 TDD。

## 2. 请求分支与保留合同

请求路径仍为 `POST /api/v1/agents/attempts/{attempt_id}/events`；OpenAPI 使用既有 server `/api/v1` 和相对 path，不增加路径或版本。请求继续恰含必填 fencing_token、events，未知顶层字段拒绝；不增加 tenant_id、agent_id、payload_sha256、facts 或 new_events。

| 原始 events 数组 | 结构结果 |
| --- | --- |
| 恰一条 attempt.started / attempt.failed / attempt.uncertain | 允许；仍必须通过既有 ExecutionEvent 全部信封、错误及原因规则 |
| 1..100 条七种 step.*，可同类或跨类型 | 允许；仍必须通过既有 ExecutionEvent 全部信封规则 |
| 任意 step 与 attempt 混合，包括已确认前缀与新增后缀跨类型 | 拒绝，422 |
| 两条或更多 attempt，即使类型相同或内容完全相同 | 拒绝，422 |
| 空数组、101 条以上、未知类型或非法信封 | 拒绝，422 |

七种 step 类型固定为 step.started、step.waiting_human、step.resumed、step.succeeded、step.failed、step.uncertain、step.cancelled；不增加 attempt.succeeded/cancelled 或 complete 事件。succeeded/cancelled 仍通过独立 complete 核验终结；失败/未知的终结和确认政策继续见 ADR-0012。

保留 `events` 公共 type=array、minItems=1、maxItems=100、items=$ref ExecutionEvent，在同一数组追加两个互斥的 oneOf 分支：attempt 分支 maxItems=1 且每项 type 限定三种 attempt；step 分支每项 type 限定七种 step。不以实现私有 helper 生成测试预期，不强制 Schema 的具体分支排列顺序。

ExecutionEvent、CompleteRequest、EventBatchResponse、FencingToken、Uuid、DateTime、FailureDetail 等既有组件对象保持相同；不顺带修复已登记的 step_id 尾换行边界，不缩紧 data 开放字段。既有所有 paths、responses 及错误结构保持不变，只有 events 操作可追加语义 description。

Ready 环境复核发现：现有 jsonschema 4.26.0 的 FormatChecker 未注册 date-time（实际仅有 date、email、idn-email、ipv4、ipv6、regex、time、uuid）。因此本切片对 occurred_at 只以非字符串检验既有类型，不能用实例 Green 证明 RFC 3339 日期格式已校验；不把环境缺少格式能力算成请求分支 Red，也不以放宽 DateTime 或安装依赖掩盖。日期格式能力须在完整原始事件校验 Ready 前单独修复并实测；格式配置、元模式通过和实例分支通过分别报告。

不添加 uniqueItems。合法 step 请求即使有重复 ID/sequence，在结构层仍合法，后续冲突检查返回 409 IDEMPOTENCY_CONFLICT；Schema 不证明连续性、历史重放、步骤顺序、状态/版本或证据真实性。单条 attempt.started 的 sequence 不在结构层限定为 1，能否首次开始取决于可信历史和状态；单条重放的合法性不能被结构层误禁。

## 3. 原始请求、共享账本与重放

分支约束针对整个原始 wire events 数组，在过滤已确认事件之前应用。不排序、去重、拆批或把混合请求的 step 后缀单独提交；这使完整原始请求与其 Idempotency-Key 身份保持一致。原始 `[已确认 attempt.started, 新 step.started]` 仍为非法混批，不能借过滤前缀放行。

同一 attempt 的 attempt 与 step 事件共享一个从 1 开始的连续账本，不存在每类型独立水位。attempt.started 须先单独获得服务端确认，才能发送后续 step 请求。之后单条 attempt.failed/uncertain 也占同一账本的下一个序号；确切源态、步骤收敛、版本及锁联动仍属后续 reducer/真实事务门禁，Schema 合法不等于允许迁移。

[ADR-0009](0009-event-sequence-planning.md) 的已确认前缀/新增后缀规则继续适用于符合上述分支的请求：step-only 可携带同类结构的重放前缀或全重放连续子区间；attempt 请求最多单条，因此可重放该一条，不能把多条历史 attempt 合并上报。重放不重新投影或增加版本，确认 ID 保持输入顺序，确认水位不回退。

同一已提交 Idempotency-Key 同内容仍只返回已保存原响应，不重新受理或延长租约；认证身份、tenant/主体/operation 范围不得扩大。新 key 下即使全是事件重放，也不继承旧请求的有效租约豁免。既有未发布草案在本修订前没有已发布客户或已部署缓存迁移承诺；不发明历史非法请求兼容例外。

## 4. 错误优先级与安全边界

本切片只冻结结构校验与事件账本检查之间的偏序：完整原始请求的结构错误（包括分支、信封、字段和数组上限）返回现有 422 ValidationError；结构合法后，事件身份/内容冲突 409 IDEMPOTENCY_CONFLICT 优先于 409 EVENT_SEQUENCE_GAP。多个 attempt 即使还重复 ID 或跳号仍先 422；非法混批即使过滤后只剩合法新 step 也先 422。普通 step 批次的重复不是结构错误。

不新增 HTTP error code，不把 ADR-0009 内部纯函数的 INVALID_EVENT_BATCH/INVALID_EVENT_HISTORY 直接映射成线上错误。既有 ErrorResponse 与 ValidationError/EventConflict response 不变；具体服务错误目录、字段错误详情和结构错误内部排序需服务切片另行冻结，本切片不伪称它们已经实现或实测。Schema 错误关键词只用于合同测试诊断。

认证、租户/资源可见性、Idempotency-Key 内容绑定、请求摘要生成、有效租约和 fencing 仍为服务前置门禁；不能据本偏序绕过它们，也不在本切片发明完整 HTTP 错误管线。认证/可见性不得因查缓存而绕过，已提交同 key 原响应返回与新请求有效租约检查分别验收。

任何包含可信 unknown 报告的拒绝批次，仍须执行 ADR-0012 §3.6 的独立持久 safety incident/账号隔离与动作屏障；不能把 422 或空计划当作隔离已经生效。必须先核验主体及 attempt 绑定，不能据任意 raw data 隔离其他账号。Agent 在 unknown、拒绝或响应不确定时停止新动作，不能删除 unknown、自动拆批换 key 或更改顺序继续执行。incident DTO、查询/恢复和真实 MySQL 原子性继续未 Ready，本轮不实现这些服务。

## 5. 验收、职责和证据

测试先独立给出固定合成请求与预期，覆盖十类型全部有序二元组合：49 个纯 step 对结构合法，其余 51 个混合/多 attempt 对拒绝；十种单条均在既有信封合法时结构允许。覆盖 attempt 1/2/100、step 1/100/101、空/非法数组、缺失/错误标量、未知字段和类型、三种 attempt 的既有失败/未知证据、step 同类重复与错误优先级的结构边界。不用 Schema 断言历史、租约或状态事实。

上下文用例必须单列 planned/not_run：共享账本及先确认 attempt.started、按新后缀投影/全重放零变化、真实409冲突/缺口优先级、已提交key重放与新key租约门禁、跨tenant/attempt/fencing与缓存隔离、拒绝unknown的独立incident、状态/锁传播与取消/complete、真实事务/响应丢失恢复。完整42条AC/trace不因合同通过而关闭。

主代理维护本 ADR、需求/领域/协议/验收/路线与集成状态。开发仅在独立 Ready 和实际旧 Schema 误判 Red 核验后修改 `docs/contracts/openapi.json` 的 EventBatchRequest 及 events 操作 description；不改变其他对象。测试独占新 fixture、计划、`tests/spec/test_event_batch_contract.py`、报告与 `evidence/s3-event-batch-contract-*`；审查只读，独立核验预期和安全边界。

Ready 后测试用固定 Draft 2020-12 validator 和离线本地引用真实验证请求实例；禁止远程 retrieval。旧 Schema 应错误接受混批/多 attempt 而产生有效性断言失败，解析/环境/引用错误不算 Red。冻结新测试/fixture，记录 OpenAPI、全部既有 src/unit/spec/fixture 身份、命令、UTC 和原始日志；主代理核验后才授权修订。Green 要求目标与全部旧单元/规格回归、M0、锁与差异检查通过，并独立确认 OpenAPI 只改获准对象。服务、容器、浏览器、UAT 和生产验收另列未执行。

Ready身份：`docs/test-fixtures/s3-event-batch-contract-v1.json` SHA-256为733fe42e8f33ea81dde0f35ba965701126e20d1f491544a33c7631147c446134；`docs/test-plans/s3-event-batch-contract-v1.md` 在Ready时为727855dcea04e068f23e20cc7b0611c1fd20375cc549f30bcdbb40cb8b335a7a。计划后续执行补记不改写该历史身份，fixture与新增测试须在Red/Green间守恒。未修复OpenAPI当前SHA-256为4fc4c6fe3d230f93a36d62ac5d79bc878421bea1dbe84bcbf8991e4c824cc7aa。
