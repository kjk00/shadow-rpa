# S1 规范数据行为测试计划 v1

状态：S1.1 订单 + RecordScope 已有局部实现，2026-12-03 ADR-0005 边界修复经独立复验通过，见 [本轮执行记录](../test-reports/s1-order-boundaries-2026-12-03.md)；追踪基线：REQ-DATA-001 → AC-DATA-001-01 → T-DATA-001-01（M1，planned/not_run）。本地子范围测试不代表业务批准；完整需求/AC 及追踪项仍为 planned/not_run。租户需求的范围限于 REQ-TEN-001 / AC-TEN-001-03 中纯归属值和复合键子范围，不覆盖运行时授权或隔离。

## 目的与样本来源

本计划将 docs/test-fixtures/controlled-browser-v1.json 中现有的 identity、baseline.orders 和三个数据输入异常作为可复现的 S1 样本。测试直接消费这些值，不复制或更改 fixture，也不把浏览器行为当作规范化测试前置。所有订单字段期望以 fixture 中每行的 expected 对象为逐字段基准。

原基准只有三条订单记录，不含商品记录；AC-DATA-001-01 明确覆盖商品和订单。fixture 的 acceptance_scope 也明确排除 product_record。因此，本计划限定为 **S1.1 订单 + RecordScope 子范围**，仅覆盖订单向量，不宣称覆盖完整 AC-DATA-001-01。T-DATA-001-01 及对应追踪记录仍为 planned/not_run，完整 AC 和 trace 均未完成。2026-12-03 新增独立 [订单边界 fixture](../test-fixtures/s1-order-boundaries-v1.json)，补充 float 拒绝、缺少/未知状态、缺失时区/无 UTC offset、未知 IANA 时区、负金额及 ADR-0005 的边界向量；不修改原受控浏览器 fixture，也不扩大浏览器验收。S1.2 的独立商品样本和验证另见 [商品计划](s1-product-data-v1.md)，不追溯扩大本计划原样本范围。

**拟议切片分解：**本计划采用 ADR-0004 中拟议的 S1.1 订单 + RecordScope 范围，商品规范化单列 S1.2；该分解仍为草案，不表示业务批准。局部样本不构成完整 AC 的 Ready/验收证据。Python 3.12 与 Poetry 锁文件已按本轮运行证据验证。

## S1 输入和输出边界

每个规范化调用接收平台映射后的 source 字段，以及单独传入的可信 RecordScope。scope 取自 fixture identity，包含 tenant_id、account_id、platform、shop_external_id、job_id、attempt_id、batch_id 和 observed_at。订单 source 不提供租户身份；输出归属只能从可信 scope 取值，不能从订单字段推断。此处只比较纯值及键构造，不测试 API 授权、数据库约束、租户隔离中间件或并发行为。

按 S1 拟议规则，外部 ID 保留字符串；金额在领域值中为 Decimal，不能经过二进制 float，序列化为非负十进制字符串并补齐四位小数；来源时间保留原始文本并规范成 UTC，保留 IANA source_timezone；状态作为必填的原样字符串传递。S1 不定义任何平台状态词典、状态迁移或“正常”状态。错误结果只报告稳定的字段/错误类别，不输出被拒绝字段原文、整条 source、完整输入对象或敏感信息。

## 拟议测试 API

测试目标模块为 `shadow_rpa.domain.orders`，调用约定如下；这是 S1.1 内部领域接口，不形成公共 HTTP/API 合同：

```python
normalize_order(source: Mapping[str, object], *, scope: RecordScope) -> CanonicalOrder | InvalidInput
precheck_duplicate_order_ids(sources: Sequence[Mapping[str, object]]) -> InvalidInput | None
```

`RecordScope` 为不可变上下文，单独构造并作为 keyword-only 参数传入；测试会向 source 注入与 scope 同名的伪造值，确认租户、账号、平台、店铺、job、attempt、batch 与 observed_at 均由 scope 提供。`CanonicalOrder` 保存 Decimal 金额、原始时间文本、UTC 时间、来源时区和规范归属值；`to_dict()` 的金额值是补齐四位小数的字符串，并提供 `shop_key` 与 `order_key` tuple 属性。`InvalidInput.issues` 只含稳定的字段路径和错误码，不保留原值、完整 source、对象 `repr` 或秘密。重复 ID 预检按 exact string 比较，不具副作用；其输入调用前提是恰好一个逻辑批次的订单集合，函数本身不验证批次归属。预检失败时不得生成批次规范输出。

该接口草案冻结原 fixture 及 ADR-0005 边界 fixture 直接支持的输入和行为。INVALID_INPUT 仅对边界 fixture 列出的非法类型/长度、非法金额和来源时间/时区错误冻结；未列出的输入不据此宣称覆盖。RecordScope 要求 observed_at 为 UTC aware 时间；CanonicalOrder.provenance 对支持的嵌套 JSON 容器递归快照且对外不可变。币种按全局数据规则接受三位 ASCII 大写字母，当前基准值为 CNY。来源时间解析要求 T 分隔符、显式 offset 和最多六位小数秒。offset 与 IANA 时区合法但互相不一致时的处理仍待规格负责人决定；本测试计划不新增这类一致性断言。

除固定 fixture 用例外，现有测试还带有局部防护回归：拒绝小写币种、naive/非 UTC observed_at、非 RFC3339 时间分隔形式。这些是对现有规范约束的实现检查，不扩大完整 AC 验收范围。to_dict() 是内部领域映射，不可直接作为 HTTP OrderRecord 上传。

## 固定样本与逐字段期望

共享 scope 期望如下，全部来自 fixture identity：

| 输出字段 | 精确期望 |
| --- | --- |
| tenant_id | 11111111-1111-4111-8111-111111111111 |
| account_id | 22222222-2222-4222-8222-222222222222 |
| platform | demo-commerce |
| shop_external_id | SYN-SHOP-001 |
| job_id | 33333333-3333-4333-8333-333333333333 |
| attempt_id | 44444444-4444-4444-8444-444444444444 |
| batch_id | SYN-BATCH-001 |
| observed_at | 2026-12-02T00:00:00Z |

订单逐记录期望（金额列同时列出输入文本、领域值精确十进制值和 API 字符串）：

| 字段 | SYN-O-001 | SYN-O-002 | SYN-O-003 |
| --- | --- | --- | --- |
| external_id | 字符串 SYN-O-001 | 字符串 SYN-O-002 | 字符串 SYN-O-003 |
| status | 原样字符串 paid；不解释其业务含义 | 原样字符串 pending；不解释其业务含义 | 原样字符串 shipped；不解释其业务含义 |
| total_amount 输入 | 字符串 12.30 | 字符串 0.00 | 字符串 45.67 |
| total_amount 领域值 | Decimal 精确等于 12.3000 | Decimal 精确等于 0.0000 | Decimal 精确等于 45.6700 |
| total_amount 序列化 | 字符串 12.3000 | 字符串 0.0000 | 字符串 45.6700 |
| currency | CNY | CNY | CNY |
| source_created_at_raw | 2026-11-30T09:15:00+08:00 | 2026-11-30T10:00:00+08:00 | 2026-12-01T08:00:00+08:00 |
| source_created_at | 2026-11-30T01:15:00Z | 2026-11-30T02:00:00Z | 2026-12-01T00:00:00Z |
| source_updated_at_raw | 2026-11-30T09:20:00+08:00 | 2026-11-30T10:05:00+08:00 | 2026-12-01T08:10:00+08:00 |
| source_updated_at | 2026-11-30T01:20:00Z | 2026-11-30T02:05:00Z | 2026-12-01T00:10:00Z |
| source_timezone | Asia/Shanghai | Asia/Shanghai | Asia/Shanghai |
| provenance.page | 1 | 1 | 2 |

每条输出还应逐字段保留 scope 中的 platform、shop_external_id、job_id、attempt_id、observed_at 和 batch_id，并保留 source 中的 page。`fixture_id` 与 `case_id` 仅供测试夹具识别，不属于规范领域输出。不得将 observed_at 误用为来源更新时间，也不得丢掉两条来源时间的原始文本。

纯归属键按领域规范精确构造，不做大小写折叠：`shop_key` 为 `(tenant_id, platform, shop_external_id)`，其当前 fixture 值为 (11111111-1111-4111-8111-111111111111, demo-commerce, SYN-SHOP-001)；`order_key` 为 `(tenant_id, account_id, external_id)`，分别以共享 tenant_id/account_id 加各记录的 external_id 构造。相同输入值应得到相同键；本 fixture 不提供大小写对照向量，故不能以此计划声称大小写差异已被测试。重复 ID 用例对两条记录分别构造纯领域值只用于比较键，不构成批次规范输出；独立的预检断言仍要求同一输入集合因重复键而拒绝。

## 当前 fixture 覆盖的无效输入断言

以下只断言纯输入校验/规范化结果。fixture 中的 terminal state、accepted/persisted count、batch commit、receipt 和存储结果不属于本 S1 计划，不得用作此测试通过证据。

| fixture case_id | 输入 | 期望 S1 断言 | 错误报告约束 |
| --- | --- | --- | --- |
| missing_required_field | external_id=SYN-O-MISSING，total_amount 缺失 | 返回字段质量错误，字段为 total_amount，错误类别为 REQUIRED_FIELD_MISSING；不生成规范订单值，不以空串或 0 替代金额。 | 不输出整条 source 或完整输入对象。 |
| duplicate_external_id | 两条输入的 external_id 均为 SYN-O-DUP，逐条使用同一 scope 构造纯值，并将两条输入作为同一逻辑批次交给预检 | 两条纯值的 `order_key` 相同；随后 S1.1 纯内存批次预校验按 fixture 错误类别 DUPLICATE_EXTERNAL_ID、字段路径 `external_id` 拒绝该输入集合，不生成可被误认为有效的规范批次值。 | 不在诊断中回显原始订单字段或整条记录。此断言不涵盖事务回滚或数据库唯一约束。 |
| invalid_money_precision | total_amount 字符串为 12.34567 | 返回字段 total_amount 的 MONEY_SCALE_EXCEEDED；不舍入、不截断、不补齐为看似合法金额，不生成该记录的规范值。 | 诊断不能包含原文 12.34567、完整 source 或序列化的完整输入对象。 |

## 2026-12-03 补充边界向量与测试方案

边界 fixture 继承原 identity 和 SYN-O-001，使用纯数据 set/remove 描述单字段变体，不含执行代码。测试必须直接消费 fixture，先核对规格，再记录当前实现的实际失败。已有断言的最初来源和顺序无法核验，本轮只声称规格明确后的缺陷修复 Red/Green，不补造原始 TDD 顺序：

- 将 fixture 基准字段单独变为缺少明确 UTC offset 的来源时间：拒绝该字段，不按机器本地时区推测。
- 将来源时区单独变为无效/未知 IANA 名称或缺失：产生字段质量错误，不猜测时区。
- 将必填 status 从基准记录移除：产生字段质量错误，不写入任何默认/正常状态。现有 paid、pending、shipped 仅按原字符串传递，不对这些值定义平台语义。
- 将 external_id 类型变为非字符串，以及将金额输入类型变为 float：拒绝而不强制字符串化/float 往返；不泄露被拒绝的原值。
- 将基准非零金额变为负值：依非负订单金额规则拒绝；退款或其状态语义不在本测试计划内。
- 补充 external_id/status 长度上下界、负零输出、金额整数上界/溢出、非有限/非法金额、来源微秒保真/超精度拒绝与 UTC 换算越界。
- 在 precision=3、不同 rounding 且启用 Inexact/Rounded/InvalidOperation trap 的上下文中，金额结果仍精确，调用方 context 的属性与 flags 不变。
- 修改 source.page 的嵌套数组、尝试修改规范 provenance、修改 to_dict() 的嵌套副本，规范快照保持不变；这不是分页校验或 HTTP provenance 验收。
- 预检拒绝空/超长 ID，同串重复报 DUPLICATE_EXTERNAL_ID，大小写不同的 ID 不合并。

上述固定数据经独立规格审查后由测试角色写入行为测试；已正确实现的向量记为刻画/回归，缺失行为的实际失败才计修复 Red。商品向量另由 S1.2 计划管理；offset/IANA 冲突规则仍未决；不可声称完整 AC 已覆盖。

## 测试边界与排除项

本计划只测试订单纯值、字段规范化、基准逐字段相等、纯复合键构造和上述当前 fixture 所含错误输入。不测试 controlled-browser fixture 中的分页、空页、iframe、延迟加载、会话失效、选择器漂移、网络拦截或浏览器终态；不测试 repeat_run / expected_receipts、入库计数、幂等持久化、事务/整批回滚、数据库唯一约束、运行时租户授权/隔离、CLI 闭环、商品记录、真实平台状态解释、商家 UAT 或生产能力。

## 运行门槛与证据

计划映射为 traceability.csv 中的 T-DATA-001-01，原测试入口为 tests/unit/test_canonical_data_contract.py，边界补充为 tests/unit/test_s1_order_boundaries.py；测试文件与 S1.1 纯领域实现已建立，完整 AC-DATA-001-01 及追踪状态仍为 planned/not_run。执行前须满足 ADR-0004 的 S1 Ready：Python 3.12 与 Poetry 精确版本实测并固定，pyproject.toml 与 Poetry lock 可复现，测试依赖边界明确；本测试不需要 MySQL、Redis、浏览器或跨 OS 环境。使用以下命令运行该切片的全部测试，实际命令与版本应随证据记录：

    poetry run python -m unittest discover -s tests/unit -v

历史计划记录称核心 fixture 行为测试先于实现，环境为 Poetry 2.5.1、Python 3.12.15，原 9 项单元及 17 项规格测试通过；本轮不能独立核验其原始 Red 顺序。2026-12-03 独立复验时原 9 项仍通过，但全部 14 项单元存在 6 处断言失败；规格 17/17、check_m0 的 13 项检查、poetry check --lock 均通过，check_m0 有 1 条未覆盖验收路径的预期警告。故历史 9/9 不能表述为当前全部回归 Green。本轮 ADR-0005 先明确边界，再观察修复 Red，最后独立验证；实际命令、失败原因、结果与未覆盖项在本轮执行记录中保存。完整 AC-DATA-001-01 和追踪项仍为 planned/not_run，不构成业务验收或完整 AC 覆盖证据。

本轮实际结果：原 14 项加新增 48 项，在开发修复前执行 62 tests，failures=28、errors=4；修复后开发与测试角色分别运行，均为 62/62 通过。独立规格检查 17/17、check_m0 14 OK/1 预期警告/0 失败、Poetry 锁检查及 diff 空白检查均通过。该顺序仅证明本轮已冻结边界的修复过程，不证明完整 AC、原始 TDD 历史或生产验收。

独立代码审查随后发现非法 offset 分钟被解析器归一化的遗漏，先补两条 fixture 再观察第二轮 Red（64 tests、2 failures），最小修复后开发与测试角色独立运行均为最终 64/64；规格及锁/静态检查仍通过。边界 fixture 最终包含 6 条有效、21 条无效、4 条预检、2 条 Decimal context 向量及嵌套快照；context 的组合回归由测试展开。详见本轮执行记录。
