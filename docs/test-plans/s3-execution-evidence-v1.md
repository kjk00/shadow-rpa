# S3.3a 事件信封与完成证据 Schema 修复测试计划

状态：计划；日期：2026-12-04，未获业务批准。主链：REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；未知结果/取消相关范围见 REQ-EXEC-004/005、AC-EXEC-004-01/02/03、AC-EXEC-005-01，后续检查点门禁见 REQ-DATA-002 / AC-DATA-002-01。完整 AC 与 trace 均保留 planned/not_run。

依据 [ADR-0010](../adr/0010-execution-evidence-contract.md) 与 [固定向量](../test-fixtures/s3-execution-evidence-v1.json)。只修复未发布 OpenAPI 草案中的 ExecutionEvent / CompleteRequest 结构合同，不新增业务 API、事件投影器、数据库、浏览器或恢复能力。

## 范围与分工

测试角色独占本计划、固定向量、`tests/spec/test_execution_evidence_contract.py`、`docs/test-reports/s3-execution-evidence-2026-12-04.md` 及对应原始输出 evidence 文件。主代理维护 ADR/主规范，Schema 修改由其授权开发角色在实际合同 Red 后执行；测试角色不改 OpenAPI。审查角色只读独立检查合同、oracle、范围和风险。

复用现有 Python 3.12 / Poetry、jsonschema 4.26.0、referencing 0.37.0，不安装依赖或建立服务。原 301 项单元与 33 项规格均须保留；新测试属于规格/合同校验，不能写成业务 TDD 或完整事件服务验收。

## 固定输入与预期

fixture 内 74 项完整 JSON 实例为 27 项结构合法、47 项结构非法，不需要执行 DSL、适配器或示例代码。每项明确 `schema`（ExecutionEvent / CompleteRequest）、`input`、布尔 `expected_valid` 和 `contract_rule`；测试直接读取已审 oracle，不从实现推导预期或修改实例绕过失败。

1. 十种合法事件包含新增 step.uncertain，保留另外九种事件；全部七种 step.* 必需 step_id，全部三种 attempt.* 禁止 step_id。step_id 合法不证明流程中存在该步骤。
2. step.failed / attempt.failed 必须有 data.error；error 复用现有 FailureDetail：测试缺 data、缺 error、错误类型、缺 code、缺 message。FailureDetail 自身的 code/message/retryable 规则保持原状。
3. step.uncertain / attempt.uncertain 必须有 data.uncertain_reason；complete(uncertain) 必须有 uncertain_reason，artifact 不能代替原因。测试缺 data/原因、空字符串、ASCII 组合空白、NBSP、全角空格和中文长度 2048/2049。原因有值时，artifact 字段缺省或空列表在结构上可行。
4. CompleteRequest 四种 outcome 的 receipt_ids 仍必填，允许空列表，所有 outcome 拒绝重复 ID；两个不同 ID 结构合法。成功的 [] 合法并不证明没有 persist、真实零行或已有 receipt 全被引用。
5. 合法失败完成仍需 error；原始事件顶层未知字段拒绝、保留 data 的 object/maxProperties=32/额外字段规则，保留既有字段类型和上界。固定向量包含 data 恰好 32/33 字段及顶层未知字段，以及四项非对应 error/reason 成员保持开放的合法例，不把 data 结构合法当作内容安全或执行许可。

测试可在固定向量之外补充已定义的类型/长度边界与基础合同守恒，明确标为附加断言。特别逐项覆盖 ADR 的固定空白集合：U+0009–000D、U+0020、U+0085、U+00A0、U+1680、U+2000–200A、U+2028–2029、U+202F、U+205F、U+3000、U+FEFF，以及混合空白和带中文的非空白文本。使用显式集合的否定字符类，禁止用不同引擎语义不一的 \S 代替；按 Schema 字符长度测量，不 trim。

step_id 沿用当前模式，不在本轮扩展末尾换行锚点修复或新增要求其修复的断言；该遗留边界仍是后续原始事件 Ready 风险。Schema 通过也不证明 step_id 属于当前流程或步骤。

## Ready、合同 Red 与 Green

Ready 之前只完成 ADR/计划/向量与相关规范的独立审查，确认本轮合同修复范围。测试角色收到主代理授权后才编写/执行测试。

目标 Schema 由 `docs/contracts/openapi.json` 读取；使用真实 Draft 2020-12 validator 对完整 OpenAPI components 中的 JSON Schema 检查元模式和实例，并令本地 $ref 如 FailureDetail、Uuid、FencingToken 在同一文档中解析。使用 FormatChecker，所有网络 retrieval 显式拒绝；未知远程引用不得联网。JSON 解析、引用缺失、环境错误不构成 Red，不能用 regex 或字段存在性代替实例验证。

先实际执行目标 `tests/spec/test_execution_evidence_contract.py`，记录旧 Schema 在已审合法实例上的错误拒绝或非法实例上的错误接受。记录命令、开始/结束时间、Schema/fixture/tests 的 SHA、方法/子用例计数、失败原因及原始输出。该 Red 是真实合同修复失败，明确不称业务 TDD。取得有效 Red 后开发方才修改 Schema；同一实例 oracle 不因实现改变。

Green 后独立执行目标规格、全量单元、全量规格、`tools/check_m0.py`、`poetry check --lock` 和 `git diff --check`，核对新旧实例、原 301/33 回归和文件身份，再由审查角色独立 Review。完整日志写入对应 `docs/test-reports/evidence/`，执行报告如实分列通过、失败、阻塞与未执行范围。

## 只计划、不由 Schema 验收的上下文案例

fixture 另有九项 `context_only_cases`，全部明确 `status=planned`、`evidence=not_run`；只作后续可验收条件，不计作本轮测试通过。其关联的 schema_case_id 仅说明请求形状可通过，不能推导上下文合法：

- 无 persist 的声明结果最终核对；真实零行 persist 不调用 records、不造 receipt；这两个场景分开建模。
- succeeded 必须精确覆盖本 attempt 全部已确认 receipt，failed/cancelled/uncertain 可交已确认子集；所有已确认批次始终保留展示，不被最终失败或漏报回滚。
- 全部 outcome 的未知/跨 tenant/attempt receipt 均拒绝；receipt 与步骤绑定、accepted_count 等式和最终 verify 链不能靠 UUID 数组或 Schema 证明。
- uncertain 可以没有可用 artifact，但所有已有、可用且已确认的相关证据须引用；[] 结构合法不能证明没有证据。

逐事件状态投影、成功/取消竞争与可信观察证据、uncertain 传播/锁隔离、receipt 预算、检查点字段及同事务边界、真实 MySQL 崩溃/并发、租约/fencing/鉴权、原始摘要计算、恢复与 UAT 继续按 ADR-0010 的后续 Ready 门禁，不因本轮通过而 Ready 或完成。
