# S3.3d attempt-only / step-only 请求接缝合同测试计划

状态：2026-12-04 本合同子范围已独立 Ready；主代理授权后新增201方法，实际合同 Red 为78个目标实例误判及1个静态分支失败（0 errors、退出1），核验后授权修订，再由测试独立 Green（目标201/201、单元744/744、规格345/345）及审查独立 Review 通过。未获业务批准，不称业务TDD。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；REQ-EXEC-003/004/005 的序号、取消和未知仅列相关后续边界，REQ-AGT-001 关联 Agent 合同。完整 42 条 AC/trace 保持 planned/not_run。

依据 [ADR-0012](../adr/0012-execution-lifecycle-decisions.md) §3 第7项、[ADR-0015](../adr/0015-event-batch-request-boundary.md) 及 [固定向量](../test-fixtures/s3-event-batch-contract-v1.json)。仅修复未发布 OpenAPI 的 `EventBatchRequest` 形状接缝与 events 操作 description，不改变其他对象，不增加 src、HTTP 处理器、attempt reducer、依赖、服务或数据库。Schema 合同 Red/Green 不称业务 TDD 或事件服务验收。

## 范围和职责

主代理维护 ADR/主规格/协议及最终范围决定；测试角色独占本计划、fixture、`tests/spec/test_event_batch_contract.py`、对应报告及 `evidence/s3-event-batch-contract-*`；开发只在独立 Ready 及已观察实际合同 Red 后修改获准 OpenAPI 范围；审查只读独立核验合同、oracle、风险和 Green。全部旧代码/测试/fixture 保持原身份，不安装依赖或创建基础设施。

使用既有 Python 3.12.15/Poetry 2.5.1、jsonschema 4.26.0/referencing 0.37.0；真实 Draft 2020-12 validator、FormatChecker、本地 components 引用与显式拒绝远程 retrieval。FormatChecker 的配置不等于全部 format 已有实现：本机实际只注册 date、email、idn-email、ipv4、ipv6、regex、time、uuid，缺少 date-time；本轮 occurred_at 仅验证既有 string 类型，不声称日期格式或完整原始事件信封已验证。保留 DateTime 组件及依赖，日期格式能力须在未来完整原始校验 Ready 前单独修复。不得用字符串搜索、手写类型分类器或只看 Schema 键来代替完整实例验证。

按 ADR-0015 对齐规则：完整 wire 请求在重放后缀过滤前分类；三种 attempt 类型只允许恰好一条的 attempt-only 请求；七种 step 类型允许 1..100 条的 step-only 请求。任意 step/attempt 混批和多 attempt 请求整批结构拒绝，不拆分、重排、部分接受。新请求形状拒绝沿用 422 ValidationError；同请求幂等响应重放、409 身份/序号冲突、可信鉴权/租约及共享账本是后续服务语义，不能由 Schema 证明。公共 type/1..100/items 引用保持，数组追加两个互斥 oneOf 分支，分支排列不受约束。

## 固定向量及独立预期

fixture 有 195 个完整 JSON 实例，73 项结构合法、122 项非法。每项包含唯一 case_id、`schema=EventBatchRequest`、完整 input、独立布尔 expected_valid 和 contract_rule；不经 adapter 排序、去重、删字段或改变实例。另有 13 项 context_only_cases 全为 planned/not_run，不计通过。所有 ID、失败信息及未知原因均为合成数据。

1. 十种合法单事件分别接受。全部 10×10 有序双项类型矩阵覆盖每种组合：49 项 step-step 合法、42 项跨类型混批非法、9 项 attempt-attempt 非法，不能只检查首项。
2. 每种 attempt 放入三项首/中/末，以及 100 项首/中/末，均拒绝；每种 attempt 同类三项、100项及完全相同双项也拒绝。混合100项中的其他元素包含全部七类 step。结构合法不判断事件的实际执行顺序。
3. step-only 99/100 接受、101 拒绝；单步与空数组、null/对象/字符串/数字数组字段、缺字段、额外顶层字段、fencing 格式回归分开验证。
4. 所有 step 仍需 step_id、attempt 禁止 step_id；失败/未知仍需对应 data；原始事件核心字段、UUID、occurred_at 的 string 类型及正序号、禁用内部 facts/payload_sha256、既有十种类型等合同保持。complete、attempt.succeeded 及未知类型仍不是事件。既有 step_id 模式及其他未解决的字符串末尾边界不在本切片扩展修复，日期格式实现缺口亦不冒充已覆盖。
5. 重复 event_id、重复 sequence、完全相同的两个 step 事件、正数缺口/倒序仍结构合法，由服务再给409或状态拒绝；不得误加 uniqueItems 或声称 Schema 证明账本连续。三种 attempt 的 sequence=2/99、attempt.started 的123均结构合法，不把单事件形状误作 attempt 状态/初始序号验证。

预期由合同规则独立给出，Ready 前由测试/审查分别复核，不能读取修复后的 Schema 来生成 expected。新测试/fixture 在实际 Red 前记录 SHA-256，Red→Green 不为迁就实现更改 oracle。fixture 的生成时草案状态字段作为历史元数据保留。

## Ready 后才新增和运行的合同检查

以下为 Ready 时冻结的计划，执行结果另行补记：

1. 逐个固定实例验证有效性；失败诊断仅打印合成 case_id、schema 名和失败 keyword，不输出 ValidationError.message、原始 data 或动态 repr。保证输入未修改。
2. 对 EventBatchRequest、ExecutionEvent 及所需包装器实测元模式及本地引用，配置 FormatChecker 并记录实际已注册能力，不声称缺少实现的 date-time 得到验证；另用 `.invalid` 引用探针确认 retrieval 显式拒绝，联网/环境/导入失败不能算 Red。
3. 检查向量唯一性、10×10 矩阵覆盖、合法/非法数量、13 项 context 的 planned/not_run 和完整42条 trace 状态；通过不能把任何上下文标为验收。
4. 实例层验证请求 envelope 及各事件类型既有约束，保留 ExecutionEvent、EventBatchResponse、旧错误语义和公开路径；静态验证 ADR 冻结的公共 type/上下限/items 引用及两个 oneOf 分支，不限定分支排列，不以静态键检查替代实例结果。
5. 检查新增说明与 ADR/协议一致，区分完整 wire 分类、共享连续账本、先确认 started、无拆分/重排、422 形状错误与409语义冲突，以及 committed key 响应重放与新 key 纯事件重放。文本检查不充当合同 Red。

先冻结合同、fixture 和计划，经审查独立 oracle 复核及主代理 Ready 后才新增实际 spec。对当前未修复 Schema 执行完整实例验证，预期真正缺失规则为多 attempt / 混批被错误接受；记录实际失败方法/断言数量、0 errors、退出码、UTC、环境、命令、完整原始输出、Schema/fixture/测试身份。只有观察到缺失合同导致的失败后，开发才能改 OpenAPI。新增测试/fixture 与全部旧实现/测试身份在 Green 再核验。

Ready 时冻结的独立 Green 检查计划：目标 spec、全量单元（当时基线744项）、全量 spec（当时基线144项）、`tools/check_m0.py`、`poetry check --lock`、`git diff --check`；修复对 ExecutionEvent 等既有Schema和路径的影响另作差异审查。测试和审查各自给出结果，主代理整合主文档后再最终静态复验。Docker/Linux 未实测的状态沿用已有记录，不能因本地合同通过标为容器 Green。新证据以仓库路径记录，不用指向未纳入镜像文件的 Markdown 链接。

2026-12-04 执行补记：主代理确认独立 Ready 后新增201方法（195固定实例、6补充方法），UTC08:59:37.065877–08:59:37.870714用旧Schema实际执行。78项混批/多attempt实例误接受导致有效性断言失败，另1项公共数组缺两个oneOf分支静态失败；共79 failures、0 errors、退出1，不能把静态失败计入实例Red或称业务TDD。其余122方法通过。新测试/fixture及旧38个src/unit/spec/fixture文件在Red前后身份一致，OpenAPI未修改，详情见[执行记录](../test-reports/s3-event-batch-contract-2026-12-04.md)。Ready前date-time能力问题已明确更正并保留未验收，不混入本次Red。

2026-12-04 独立 Green 补记：主代理核验实际Red并授权限定修复后，测试于UTC09:02:57.460856–09:03:00.098566独立运行目标201/201、全量单元744/744、全量规格345/345，无失败/错误/跳过；M0为30 OK/1预期warning/0失败（39个未来测试路径），锁与差异检查通过。旧38文件及新冻结2项Red→Green守恒，仅EventBatchRequest及events操作description被豁免的非目标OpenAPI完整规范化hash不变。审查独立目标201/201与额外Schema探针无偏差、无剩余阻断；其临时stdout探针无持久源码/日志，不计unittest方法数。日期格式能力、13项context和服务验收继续未完成，命令/时间/身份/边界见执行记录。

## 后续上下文门禁

13 项 context 分别保留：started 先持久确认再收步骤、两种请求共享连续账本、ID/sequence冲突、缺口语义、混批拒绝无普通部分提交、含重放前缀仍按完整 wire 分类、已提交 key 响应重放、认证/归属/fencing、被拒unknown的独立incident安全屏障、MySQL原子提交/崩溃恢复、新 key 纯重放仍验租约、仅投影新增后缀/全重放零变化，以及状态/锁/取消/complete联动。Schema 仅给形状合法/非法，不运行这些服务条件。

attempt/job/账号锁归约、可信事实来源与取消确认、complete同结局确认、失败重试预算、incident恢复、真实租约/HTTP/摘要、MySQL竞争/崩溃、受控浏览器、商家平台、业务UAT和生产验收继续未完成。不得以请求分型合同代替这些 Ready 门禁。
