# S2.1 本地工作流校验测试计划 v1

状态：实现输入草案；独立规格审查、validator Ready、行为 Red/Green、wheel 资源检查与独立代码 Review 已完成。追踪：REQ-WF-001 → AC-WF-001-01 → T-WF-001-01；安全仅 AC-SEC-001-01 的非法 DSL 配置静态子范围。完整 AC 与 trace 保持 planned/not_run。

依据 [ADR-0007](../adr/0007-local-workflow-validation.md)、[DSL 文字](../05-workflow-spec.md)、[权威 Schema](../contracts/workflow.schema.json) 和 [独立向量](../test-fixtures/s2-workflow-v1.json)。所有输入均为本地合成定义；五项有效完整定义覆盖订单、商品、标准/原始 rows 的无持久化流程，以及多次 persist；58 项无效向量以只含 set/remove 的数据补丁固定预期首错 path/code，包含八项混合优先级/同源与先后 guard 补充，不执行补丁中的任何代码。辅助 base 仅供其明确无效用例使用，不计有效样本。

## Ready 与行为测试的分界

先安装/锁定当前必要的 jsonschema/referencing，实测 Draft202012Validator.check_schema、示例验证、UUID/非法动作/末尾换行探针，并检查 OpenAPI WorkflowSnapshot.definition 对同一 Schema 的引用。Ready 使用第三方 validator 及权威文档，不生成业务实现；记录实际版本和结果后，测试角色才编写缺失业务 API 的 Red。

测试入口 tests/unit/test_dsl_validation_and_semantics.py，API shadow_rpa.workflow.validation.validate_workflow。缺失目标模块时使用明确行为缺失断言，先确认既有 shadow_rpa 可导入；模块存在时严格导入，不将实现内部异常隐藏。必须在开发写源码前执行 Red，保留原 S1 146 项测试。结构拒绝返回根 SCHEMA_INVALID；原生 JSON 边界返回根 INVALID_JSON_VALUE；语义顺序及精确首错遵循 ADR。每项输入前后深拷贝比较，不以实现生成 expected。

## 必须实际执行的断言

- 五个有效定义返回 valid=True/空 issues；示例各步 timeout 和大于全局时限仍有效，证明只做单步静态预算比较；实体字段集用固定 oracle。
- 58 项无效向量逐一核对完整首错；未知动作/字段/URL/代码/loopback 例外、UUID、版本、Schema 上界、普通模式尾随换行由真实 Draft 2020-12 实例校验拒绝。
- 输入声明重名/选项/范围，步骤重名/最终 verify，预算、输入及步骤引用存在性/先后/类型，字段 guard 与 count guard；每次 persist 单独核对，同源绑定不能借其他 persist 或 normalize 绕过。
- 原生 JSON 的非字符串键、tuple/Decimal、NaN/Infinity、环，返回 INVALID_JSON_VALUE；共享但无环的容器允许，不把 Python alias 误认为环。结果及 issue 不可变；无回显值/未知字段/动态 params 键/库消息。使用唯一合成隐私标记断言脱敏，不读取真实凭据。
- 测试期间替换网络入口令其抛错，合法/非法定义仍给预期结果；输入自带 $schema/$ref 不能触发下载。此项只证明校验函数无网络，不代表执行器网络沙箱。
- tests/spec/test_dsl_schema_ready.py 对真实 validator、修正示例及 OpenAPI 引用做一致性回归；包内 Schema 与 docs 解析内容相等；poetry build 的 wheel 必须带该资源。基于安装 wheel 的隔离导入验证资源路径不依赖仓库当前目录。

## 独立 Green 与范围

开发仅写 src/，测试仅写 tests/，主代理管理 docs/合同/依赖，审查只读。独立回归包括 unit/spec、check_m0、Poetry lock/diff、wheel 资源及隔离导入；保留实际命令、Red 原因、最终数量、警告和未执行门禁。无需数据库、Redis、浏览器或桌面 UI。

不覆盖运行 inputs 值、适配器 manifest/授权/profile 实体匹配、发布路径/递增版本、步骤执行/分页、租约/取消或实际副作用前拒绝。局部 valid 不能作为执行资格；完整 AC 不由纯校验自动通过。
