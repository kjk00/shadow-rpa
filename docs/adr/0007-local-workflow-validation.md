# ADR-0007：S2.1 本地 DSL 结构与语义校验

状态：实现输入草案；2026-12-03 独立规格审查、DSL validator Ready、行为 Red/Green、wheel 资源检查与独立代码 Review 已完成。追踪：REQ-WF-001 → AC-WF-001-01 → T-WF-001-01；REQ-SEC-001 / AC-SEC-001-01 仅拒绝 DSL 任意代码及外部引用配置的静态子范围。仍不表示业务批准。

## 范围与合同对齐

本切片校验已解析 JSON 的流程定义，不执行步骤，不解析运行输入，不访问适配器、账号、数据库、网络或凭据。返回有效仅表示下列本地规则成立，不能作为发布、授权或实际执行资格。适配器清单/安装包完整性、profile 与实体匹配、运行输入/区间、路径身份与版本递增、租约/取消/累计实际预算均留后续切片，完整 AC 追踪保持 planned/not_run。

先修正未发布草案中的冲突：步骤字段统一 step_id；计数核对 source 引用标准 rows，persisted 引用前序 persist 的 accepted_count；示例 required_fields 使用当前领域规范字段。所有机器模式的普通结束锚点改为绝对末尾 `(?![\s\S])`，避免搜索匹配接受尾随换行；不引入任意 URL、代码或额外步骤。

## 依赖和 Ready

选用 jsonschema==4.26.0 与 referencing==0.37.0 候选，在现有 Python 3.12.15 / Poetry 2.5.1 中实际解析、安装并锁定后再记录兼容结论。此依赖用于当前 DSL 校验，不为未来基础设施安装依赖。使用显式 Draft202012Validator 和启用 uuid 的 FormatChecker；项目 Schema 无远程 $ref，不根据输入自选 $schema 或加载网络 Schema。使用 referencing.Registry 作为显式直接依赖，空 registry 的 retrieve 必须失败且不访问网络。

Ready 必须实际运行 check_schema(仓库 workflow.schema.json)、示例实例验证、非法 UUID/未知指令/尾随换行探针，并断言 OpenAPI WorkflowSnapshot.definition 仍引用同一文件。记录版本、命令和结果；JSON 解析不替代这些检查。Ready 后才允许目标业务测试 Red 和实现。

包内携带 src/shadow_rpa/workflow/workflow.schema.json 固定副本供安装后的 importlib.resources 读取，docs/contracts/workflow.schema.json 仍是权威来源；规格测试断言副本解析内容一致，验证 wheel 确实包含该资源。副本在实现阶段建立，不能把源码相对路径作为安装运行依赖。

## 纯函数 API 与错误

入口 shadow_rpa.workflow.validation.validate_workflow(definition) → WorkflowValidationResult。WorkflowIssue 为不可变 path/code 对；result 为不可变 issues tuple，valid 等价于 issues 为空。无效时只返回第一项，成功时 issues=()；不回显值、未知字段名、库异常消息或完整 DSL。path 是以下固定路径的 JSON Pointer，根为为空字符串；navigate 动态参数键在路径中统一为 *，不会把输入名写入诊断。

输入仅接受无环的原生 dict（字符串键）、list、str、int、有限 float、bool、None，精确类型而非其自定义子类；其他 Python 对象、非字符串键、循环与非有限数返回根 INVALID_JSON_VALUE。共享但无环的容器允许，环按当前祖先路径识别，不因共享别名误拒绝。不转换 tuple/Decimal，不修改输入。此处为 Python JSON 值边界，不是原始 JSON 文本解析、HTTP 请求大小或运行沙箱验收。

先完成 JSON 值边界，再按固定可信 Schema 校验；结构不符返回根 SCHEMA_INVALID，不继续语义访问。结构校验符合 JSON Schema 类型规则（例如布尔值不是 integer）；此切片不重定义 JSON Schema 的数学整数语义。随后按下表阶段和数组顺序返回首错，同阶段按文字列序；完整向量见商品之后独立的 S2 fixture。

| 顺序 | 规则 | 失败 path / code |
| --- | --- | --- |
| 1 | inputs.name 唯一；string 不接受 minimum/maximum，integer 不接受 format/max_length，boolean 不接受以上四项；integer 同时声明 min/max 时 min≤max | /inputs/i/name DUPLICATE_INPUT_NAME；/inputs/i INPUT_OPTIONS_INVALID；/inputs/i INPUT_RANGE_INVALID |
| 2 | step_id 唯一 | /steps/i/step_id DUPLICATE_STEP_ID |
| 3 | 最后一步必须 verify | /steps FINAL_VERIFY_REQUIRED |
| 4 | 按步骤先 timeout≤execution.max_duration_seconds，再 extract/paginate.max_records≤execution.max_records | /steps/i/timeout_seconds STEP_BUDGET_EXCEEDED；/steps/i/config/max_records RECORD_BUDGET_EXCEEDED |
| 5 | navigate.params 只能引用已声明 input；source/persisted 仅引用严格前序步骤和存在的输出，类型按下节 | /steps/i/config/params/*/ref UNKNOWN_INPUT_REFERENCE；对应 source/ref 或 persisted/ref INVALID_STEP_REFERENCE / REFERENCE_TYPE_MISMATCH |
| 6 | 每个 persist 前已有相同 source 的 required_fields verify，并覆盖实体标准必填集合；每个 count verify 的 persisted 指向 persist 且与其 source 相同；每个 persist 后均有对应的 count verify | /steps/i/config/source FIELD_VERIFICATION_REQUIRED；/steps/i/config/persisted/ref PERSIST_SOURCE_MISMATCH；/steps/i COUNT_VERIFICATION_REQUIRED |

阶段 1 按 inputs 数组逐项检查，每项先重名、再选项、再范围。阶段 5 处理每步 source 后 persisted；navigate 参数按键排序，仅固定通配路径。阶段 6 先按步骤检查前置字段与 count 绑定，再按 persist 顺序检查后置计数。字段核对必须在该 normalize 之后、persist 之前。每个 persist 都单独受保护；后置 count 必须引用该 persist 的输出且 source 与该 persist 的规范 rows 精确一致。

## 引用、字段核对及预算

- extract/paginate 产 raw rows，normalize 产标准 rows，persist 产 accepted_count。normalize.source 仅 raw rows；persist.source、required_fields.source、count.source 仅标准 rows；non_empty.source 可以 raw 或标准 rows。count.persisted 仅 persist.accepted_count。引用自身、未来或不存在步骤为 INVALID_STEP_REFERENCE；已存在但无该输出/类型不符为 REFERENCE_TYPE_MISMATCH。
- 订单核对字段集合：external_id、status、total_amount、currency、source_created_at、source_created_at_raw、source_updated_at、source_updated_at_raw、source_timezone。商品集合：external_id、title、price、currency、source_updated_at、source_updated_at_raw、source_timezone。归属来自可信上下文，不允许用业务字段核对代替运行时鉴权；observed_at 的可信构造在对应映射/执行切片验收。可核对额外合法字段，必填集合不得缺失。
- 只做每步上限与全局上限的静态比较，不要求各步骤 timeout 之和≤全局时限；实际累计预算由未来执行器检查。示例 timeout 合计大于全局时限不因此无效。非 persist 流程仍必须最终 verify，是否最终结果与业务目标一致由后续适配器/执行验收。

## 证据与保留门禁

先完成本地 validator Ready，再由测试角色写行为测试并记录缺失 API 的实际 Red，开发仅写 src/，测试仅写 tests/，主代理维护 docs/依赖与合同，审查只读。保留 S1 的 146 项单元和 23 项规格测试，新增结构/语义/脱敏/不变性/无网络探针；wheel 资源检查只验证打包所需资源，不视为跨 OS 发行验收。
