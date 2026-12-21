# S3.3e 执行事件原始格式边界测试计划

状态：草案，待 checker 方案与 oracle 独立复核后 Ready；尚未执行 Red。日期：2026-12-05。主链：REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；Agent 事件协议关联 REQ-AGT-001。完整 AC/trace 保持 planned/not_run，草案与候选实现均不代表业务批准。

依据 [ADR-0016](../adr/0016-execution-event-wire-edge-contract.md)、[ADR-0010](../adr/0010-execution-evidence-contract.md)、[ADR-0015](../adr/0015-event-batch-request-boundary.md) 与[固定边界向量](../test-fixtures/s3-event-envelope-edge-v1.json)。该补充仅覆盖完整 ExecutionEvent 的 occurred_at/date-time 与 step_id 绝对末尾边界，并在一个 EventBatchRequest 中验证嵌套引用；不增加生产服务、DSL 行为、事件投影、HTTP、租约、持久化或状态归约。

## 测试和审查边界

测试角色维护本计划、固定合成向量、tests/spec/test_execution_event_edge_contract.py 及后续执行报告/原始证据；开发角色仅在 Ready 且观察到真实合同 Red 后修改获准的 OpenAPI ExecutionEvent.properties.step_id.pattern；主代理维护 ADR、需求/协议/验收文本与整合；审查角色独立复核固定预期、checker 能力、测试范围及变更风险。测试代码和向量冻结后，Red/Green 之间不得改写 oracle。既有 S3.3a / S3.3d 文件和身份保持不变。

使用项目 Python 3.12.15、jsonschema 4.26.0、referencing 0.37.0 与离线 Draft 2020-12 validator。已观察到裸 FormatChecker() 注册 date、email、idn-email、ipv4、ipv6、regex、time、uuid，未注册 date-time；锁文件未固定 rfc3339-validator，本阶段不安装依赖、不访问网络，也不将构造 FormatChecker 当作格式覆盖。

冻结的 checker 方案为测试专用标准库解析器：ASCII grammar 使用 re.fullmatch 捕获年/月/日/时/分/秒/fraction/offset，再以 calendar.monthrange 作 proleptic Gregorian 日期校验，并显式核验 clock 与 offset 范围；不将任意长度 fraction 交给 datetime（其解析会截断精度）。在单个专用 FormatChecker 实例上调用 checks("date-time") 注册，不修改 jsonschema 基类的全局 checker 注册表；测试明确断言裸 FormatChecker() 仍不含 date-time，避免污染其他 spec。实际能力由该实例的 FormatChecker.conforms 与完整 Schema 实例两层验证。grammar 接受四位年份 0000–9999、大写或小写 T/Z、必需的 Z 或 ±HH:MM offset、任意正数位的 fractional seconds；接受 -00:00（UTC 瞬时已知、当地偏移未知），拒绝秒 60、无时区、无效日历/clock/offset、空 fractional 部分及任何尾随字符。offset 的 hour 和 minute 都覆盖上下界（含 +23:59、拒绝 +23:60）。只接受 ASCII 数字，绝对结束由 fullmatch 保障，并由尾 LF/CR/CRLF/U+2028/U+2029 向量验证。该 checker 只为离线合同测试提供格式能力，不创建生产共享模块、不新增依赖或修改锁。测试和审查须核对 grammar 与 ADR/fixture 一致。

## Oracle 与覆盖

固定向量 s3-event-envelope-edge-v1.json 为合成数据，按 ADR-0016 逐条标记 expected_valid 和独立理由。测试从 fixture 的完整事件模板生成输入，只替换受测 occurred_at 或 step_id 字段；每个断言验证 ExecutionEvent，并以同一完整 step 事件构造有 fencing token 的单事件 EventBatchRequest，验证嵌套 events/items/$ref 路径。不得基于当前 OpenAPI 生成预期、删改实例、只检查字符串类型或仅静态检查正则。

日期时间覆盖至少包括：Z、正/负 HH:MM、+00:00 与 -00:00、闰日、年份 0000、九位及三十位小数、绝对尾端；额外覆盖小写 t/z、+23:59 与 +23:60；拒绝乱格式、date-only、空格分隔、无 offset、无效闰日/月/日/时/分/秒/offset、空 fractional 部分、:60、尾 LF/CR/CRLF/U+2028/U+2029。完整格式 checker 对每个 vector 实际返回固定预期；对应完整事件和嵌套请求也须按相同预期通过/拒绝。测试不采用 UtcTimestamp 的六位精度上限，也不把非权威 occurred_at 解释成租约或业务时序证据。

step_id 覆盖 1 与 128 字符合法边界、129 字符、ASCII 字符集与首字符限制、空值/空格/非 ASCII，以及尾 LF、CR、CRLF、U+2028、U+2029。每项都套用七种 step 事件模板验证完整信封；嵌套 EventBatchRequest 至少用一个固定合法、一个固定非法 step_id 实例覆盖同一 items 引用。Schema 通过不证明 ID 属于工作流、当前步骤或合法执行顺序。Python Schema 实例验证之外，应以原生 ECMAScript 正则探针检查绝对末尾锚点语义；Python 正则不能代替其他 Schema 消费端探针。

还须验证：真实 Draft 2020-12 元模式与本地引用；明确拒绝远程 retrieval；checker 对坏值确实执行而非仅存在且不污染基类；固定实例输入不被验证器修改；所有错误诊断只包含合成 case_id、schema 名和失败 validator keyword，不输出实例或动态错误消息。EventBatchRequest 仅使用一条 step 事件以覆盖嵌套路径，不把此切片扩展为批次分类或服务语义验收。

## Ready、Red 与 Green 门禁

Ready 前补齐 checker 方案、必要向量及 fixture-driven 测试，测试与审查分别复核 oracle、完整事件模板、嵌套路径、checker 可执行性及变更白名单；主代理明确授权后才运行目标 Red。OpenAPI 当前预期缺少 date-time checker 且 step_id 使用 $ 末尾锚点，非法时间与尾 LF 边界可能被错误接受；只有固定完整实例确实观察到合同误接受才记为 Red。格式检查器导入/配置、JSON 解析、本地引用、运行环境或元模式错误均为环境/工具失败，不得计入 Red。运行前记录 fixture、计划、测试及 OpenAPI 的 SHA-256；保存完整命令、UTC 起止、环境版本、目标方法/子例数量、失败断言数、0 errors 状态和原始输出。

仅在 Red 经主代理核验后，开发方可按 ADR-0016 只将 ExecutionEvent.properties.step_id.pattern 末尾锚点替换为绝对末尾表达式；日期格式只由测试 harness checker 提供，不修改 DateTime Schema、其他 OpenAPI 对象、依赖或生产代码。Green 独立复验目标规格、全部单元与规格回归、tools/check_m0.py、poetry check --lock、git diff --check，并检查原有 S3.3a / S3.3d tests/fixtures/ADRs/trace 状态未改变以及 OpenAPI 白名单差异。原生 ECMAScript 的绝对末尾正则探针单列命令和结果；未执行须标 planned/not_run。报告分别列出已计划测试、实际运行检查与未执行生产验收；不得声称业务 TDD、完整 AC、服务、容器、浏览器、UAT 或生产已通过。

日期语义边界（小写 t/z、-00:00、年 0000、最大数值 offset、秒 60）由 ADR owner 明确并已记录到 fixture；审查需确认语义与 RFC3339 子集声明一致。上下文包含租户/attempt 归属、事件顺序、步骤映射、attempt 状态、认证/fencing、来源真实性、事件事务与事故屏障均不属于本 Schema 子范围，继续保持后续门禁。
