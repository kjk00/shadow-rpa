# ADR-0006：S1.2 商品规范化与记录时间合同

状态：实现输入草案；2026-12-03 独立规格审查、实际 Red、实现、独立 Green 与代码复核完成，无待关闭阻断；见 [执行记录](../test-reports/s1-products-2026-12-03.md)。需求链：REQ-DATA-001 → AC-DATA-001-01 → T-DATA-001-01；可信归属值另涉及 REQ-TEN-001 / AC-TEN-001-03 的纯值子范围。当前仍为 M0 基线对齐，不表示业务批准或整体里程碑放行。

## 背景与决策

S1.1 已实现订单纯值，商品尚无实现和固定样本。公共记录草案将来源更新时间列为可选、没有原始时间字段，并允许超出 DECIMAL(20,4) 的金额，无法与领域版本比较/可追溯约束一致。本次先修订规格与合同，再进入商品行为的测试先行过程。

1. 新增纯函数 `shadow_rpa.domain.products.normalize_product(source, *, scope)`，返回 `CanonicalProduct | InvalidInput`；新增 `precheck_duplicate_product_ids(sources)`，返回 `InvalidInput | None`。共同的 RecordScope / FieldIssue / InvalidInput 语义不变，订单已有公开导入保持兼容。可将共同金额、时间、归属和快照逻辑抽到领域共享模块，禁止依赖 HTTP、数据库、队列或浏览器。
2. 商品映射后必填 source 字段按固定顺序为 external_id、title、price、currency、updated_at_raw、source_timezone。ID 为字符串 1..256，title 为字符串 1..2048，均不 trim/改大小写；商品无需 status 或创建时间，不虚构库存、SKU 或平台业务语义。缺少字段返回对应 REQUIRED_FIELD_MISSING；存在但类型/值不合法返回 INVALID_INPUT。字段校验按上述顺序，单字段非法向量返回单项 issue。
3. price 输入为十进制字符串，禁止 float / bool / Decimal 等非字符串类型；有限非负、最多 16 位整数和 4 位小数，领域值为 Decimal，输出补齐四位。scale 超限为 MONEY_SCALE_EXCEEDED；负零在 scale 校验后归一化为 0.0000。复用 ADR-0005 的金额 context 隔离、原值不回显、不舍入规则。currency 为三位 ASCII 大写字母。
4. updated_at_raw 必须包含 T、显式合法 offset 与最多六位小数秒，保留原文为 source_updated_at_raw 并转 source_updated_at UTC；非法日历/offset、UTC 越界、无 offset、未知/空 IANA source_timezone 均报对应字段 INVALID_INPUT。货币/时间不猜默认值。offset 与合法 IANA 名称不一致的处理继续未决，不新增该业务断言。
5. 输出字段固定为 tenant_id、account_id、external_id、title、price、currency、source_updated_at、source_updated_at_raw、source_timezone、provenance。provenance 仅由可信 scope 的 platform、shop_external_id、job_id、attempt_id、observed_at、batch_id 与 source 的 page 构成；缺少 page 时为 null。source 同名归属字段及嵌套伪造 provenance 均不能覆盖 scope。支持的嵌套 JSON 元数据递归快照，to_dict() 返回独立可修改容器；只作来源信息传递，不是分页/HTTP 元数据验证。shop_key=(tenant_id, platform, shop_external_id)，product_key=(tenant_id, account_id, external_id)。
6. 商品重复预检只对单个逻辑商品批次按相同 ID 合法性和 exact string 比较；缺少 external_id 报 REQUIRED_FIELD_MISSING，类型/长度不合法报 INVALID_INPUT，相同 ID 报 DUPLICATE_EXTERNAL_ID。空集合返回 None。订单预检原语义不改变。此函数不判断批次归属或访问存储；失败时调用方不得将该集合当成规范批次。

## 公共草案合同对齐

- ProductRecord 必填 source_updated_at 和 source_updated_at_raw。OrderRecord 也按既有订单领域要求必填 source_created_at/source_created_at_raw/source_updated_at/source_updated_at_raw。记录保留来源时间与采集 observed_at 的区别；后者不得替代 source_updated_at 参与版本比较。
- 记录的 source 时间和 observed_at 引用专用 UtcTimestamp（date-time，加 Z 和至多六位小数秒的结构约束）；不改变其他接口 DateTime 的既有定义。两类金额模式限制 16 位整数与至多 4 位小数，非负无二进制浮点输入。原始时间字段为非空字符串，语义校验按对应来源时间规则；完整 HTTP 校验仍由未来 API 切片执行。
- JSON Schema pattern 按搜索语义匹配，不能依赖 Python fullmatch 额外收紧边界。金额及专用 UtcTimestamp 模式须匹配整个字符串，末尾换行同样拒绝；使用 ECMA 支持的负向前瞻 `(?![\s\S])` 约束绝对末尾，静态向量用 search 验证。此项仅修正草案模式和证据，不宣称完整 Schema 或 HTTP 运行验收。
- Agent 协议同步原始字段与版本时间规则。内部 to_dict() 含可信归属和嵌套 observed_at，并非直接上传 DTO；未来 HTTP 映射从认证 attempt 推导归属，把 observed_at 放顶层，显式映射允许字段。S1.2 不实现该映射或 API。
- 当前 v1 只有未发布、未批准的草案，没有已实现/已发布客户兼容承诺；此次是草案修订，无数据迁移。将来已发布合同的破坏性变更仍按 Agent 协议升级主版本；不将本次视为可随意破坏已发布 v1 的例外。

## 验证与保留门禁

固定商品样本、边界与错误码见 [商品 fixture](../test-fixtures/s1-products-v1.json) 和 [测试计划](../test-plans/s1-product-data-v1.md)。在 Python 3.12.15 / Poetry 2.5.1 及已有锁环境中，先写商品行为测试，断言目标业务 API 缺失或结果不符并记录实际 Red，再实施；环境或无关导入故障不算 Red。原 64 项订单测试全部保留，新增公共合同只作明确范围的静态检查，不能冒称完整 Draft 2020-12 或 HTTP 运行验收。

订单和商品纯值均通过也不完成整个 AC-DATA-001-01：采集/映射集成、持久化/版本冲突、运行时授权及完整逐字段链路仍须独立验收，trace 保持 planned/not_run，局部证据由测试报告记录。真实商家/业务签收与生产门禁分别保留。

独立预审另发现既有订单 DSL 示例 verify_fields 与计数核对字段未与 DSL 文字对齐；登记为 DSL Ready 待修项。本次不新增商品 DSL 或扩大解释器实现，不能将现有静态示例检查描述为完整语义验证。
