# ADR-0018：共享 fencing token 的绝对末尾格式合同

状态：拟定；2026-12-07。本地合同 Ready、实际 Red 与单字段修复后的 Green 已执行，见[测试报告](../test-reports/s3-fencing-token-2026-12-07.md)及[独立审查](../reviews/s3-fencing-token-2026-12-07.md)；这不构成业务批准或运行时实现。S3.4b 关联 REQ-EXEC-003 → AC-EXEC-003-01 → T-EXEC-003-01，并关联 REQ-AGT-001；属于既有完整场景下的本地传输格式合同子范围，不新增 CSV 完整验收行，完整 AC/trace 继续 planned/not_run。草案尚未获业务批准。

## 背景与范围

[ADR-0017](0017-cancel-command-observation-contract.md) 的独立审查发现：既有 `FencingToken.pattern=^[1-9][0-9]*$` 在 Python re 的搜索语义下可接受以单个 LF 结尾的 `1\n`，JSON Schema 实例校验因此与原目标“正十进制字符串”存在差距。S3.4a 明确保留该共享对象，将其作为后续独立格式切片处理；本 ADR 现在只推进这一格式债务。

本切片修订当前未发布 v1 草案中的一项共享 Schema 约束，不增加服务/Agent 行为、转换器、数据库字段、租约期限、执行权限、HTTP 路由或错误码。不是对已发布客户端的兼容承诺，也不把原 S3.4a 合同证据改写为已覆盖严格 token 末尾。Python 缺口应由本地旧合同上的实际失败测试证明；若 ECMAScript 对旧表达式本就拒绝该输入，只记录其实际结果，不声称它复现了 Python 的同类错误。

## 决策

1. fencing_token 在 JSON 中必须是非空字符串，由 ASCII `1` 至 `9` 开头，后续仅允许零个或多个 ASCII `0` 至 `9`。`1`、`9`、`10` 和超出 IEEE-754 整数精度范围的正十进制字符串均可作为形状合法值；Schema 不按数字转换、比较或截断。
2. 拒绝 `0`、前导零、正负号、小数点、指数记法、空字符串、任意前后或中间空白、尾 LF/CR/CRLF/Unicode 行分隔符、非 ASCII 数字、其他字符，以及 JSON number/bool/null/array/object。不能 trim、清洗或强制类型转换后再放行。
3. 只将共享 `FencingToken.pattern` 从 `^[1-9][0-9]*$` 改为 `^[1-9][0-9]*(?![\s\S])`。字符类显式限制 ASCII；末尾负向前瞻要求剩余位置无任何字符，而不依赖 `$` 的行尾行为。保留 `type:string`，不新增或改写 description、format、minLength/maxLength、数字上下限或任何其他共享对象/引用/字段。
4. 本切片不凭空添加业务长度上限。固定长字符串用来检查字符边界及不发生精度转换，不构成无限容量、抗资源耗尽或数据库宽度保证；真实请求体限制、持久化宽度、服务解析与性能门禁须在对应切片明确。
5. 传输格式合法不等于 token 有效或获得执行资格。当前 tenant/Agent/account/attempt 归属、fencing 单调性、权威最新值、有效租约、认证、资源锁和未知副作用隔离仍由运行时核验；不得因字符串匹配就通过这些门禁。

## 共享引用与嵌套传播

当前 OpenAPI 有且仅有12处直接引用 `#/components/schemas/FencingToken`；不为各字段叠加局部 pattern，统一由共享对象约束：

| Schema | 直接字段与传输用途 |
| --- | --- |
| `ClaimResponse` | fencing_token；claim 200 响应。 |
| `HeartbeatRequest` | fencing_token；heartbeat 请求。 |
| `HeartbeatResponse` | fencing_token；heartbeat 200 响应。 |
| `EventBatchRequest` | fencing_token；events 请求，两事件分支共享外层字段。 |
| `RecordsRequest` | fencing_token；订单/商品 records 请求。 |
| `CompleteRequest` | fencing_token；所有 outcome 的 complete 请求。 |
| `AttemptStatus` | fencing_token；只读 attempt 恢复响应的外层字段。 |
| `ArtifactUploadRequest` | fencing_token；获取 artifact 上传授权。 |
| `ArtifactConfirmRequest` | fencing_token；确认 artifact 上传。 |
| `CancelObservedRequest` | fencing_token；观察取消命令请求。 |
| `CancelObservation` | fencing_token；观察回执直接响应及嵌套回执。 |
| `CancelCommandStatus` | fencing_token；pending/observed 命令快照。 |

须用完整合法对象分别替换各直接字段，实际验证新规则传播；同时覆盖 `CancelCommandStatus.observation.fencing_token`、`AttemptStatus.cancel_command.fencing_token` 和 `AttemptStatus.cancel_command.observation.fencing_token`。嵌套时保持其余外层/内层 ID、命令状态、回执和字段合法，不把其他结构错误冒充目标拒绝。本表及本地引用扫描不证明所有未来调用方已实现正确接收。

## 验证门禁与历史守恒

先完成独立规格 Ready；测试角色根据本 ADR 冻结合成向量/测试，再在旧 OpenAPI 上实际观察 Python 目标误判造成的 Red，记录命令、环境、退出码、failures/errors 与合同/测试/fixture SHA-256；主代理核验 Red 后才修改唯一 pattern。Green 前后固定 oracle 身份守恒，目标可检验真实 Draft 2020-12 实例、12个完整直接调用对象和三个嵌套路径，非字符串拒绝与合法大整数文本均须实测。

ECMAScript 结果独立记录其本地引擎版本、旧/新 pattern 和探针结果，遵守实际差异，不把 Python Red 推广为全引擎缺陷。字符串值可直接探测 RegExp；非字符串须先作 JSON string 类型门禁，不能让 JavaScript RegExp.test 的隐式转型冒充 Schema 类型验证。离线本地 regex/Schema 检查不证明生产 HTTP 验证器已接入，跨语言或不同引擎支持也不能由单一引擎推断。

旧非目标对象守恒门禁可能因这一个授权字段改变而失败；必须保留首次失败。在私有比较副本中先精确断言新 pattern，再仅将该单字段恢复为旧 `^[1-9][0-9]*$`，之后照原门禁处理 ADR-0017 的精确增量并验证其固定对象摘要和原历史摘要。不得删除整个 FencingToken、替换原历史摘要、跳过 S3.4a 增量核对或放行其他格式变更。新增的 S3.4b 保留检查也须证明撤回唯一 pattern 后其余完整 OpenAPI 不变。

局部合同 Red/Green、全量单元/规格、M0 静态检查及 Review 分别记录。真实租约/fencing 并发、MySQL 持久化、Agent/服务接收、Docker 新构建、商家平台、业务 UAT 与生产验收仍 planned/not_run，不因格式修复关闭完整 REQ/AC。
