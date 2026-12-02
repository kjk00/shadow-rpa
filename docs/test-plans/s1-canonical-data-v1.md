# S1 规范数据行为测试计划 v1

状态：计划中，未实施、未运行。追踪：REQ-DATA-001 → AC-DATA-001-01 → T-DATA-001-01（M1，planned/not_run）。S1 仅覆盖纯领域值与规范化；租户需求的范围限于 REQ-TEN-001 / AC-TEN-001-03 中纯归属值和复合键子范围，不覆盖运行时授权或隔离。

## 目的与样本来源

本计划将 docs/test-fixtures/controlled-browser-v1.json 中现有的 identity、baseline.orders 和三个数据输入异常作为可复现的 S1 样本。测试直接消费这些值，不复制或更改 fixture，也不把浏览器行为当作规范化测试前置。所有订单字段期望以 fixture 中每行的 expected 对象为逐字段基准。

现有基准只有三条订单记录，不含商品记录；AC-DATA-001-01 明确覆盖商品和订单。fixture 的 acceptance_scope 也明确排除 product_record。因此，本计划限定为 **S1.1 订单 + RecordScope 子范围**，仅覆盖订单向量，不宣称覆盖完整 AC-DATA-001-01。T-DATA-001-01 及对应追踪记录仍为 planned/not_run，完整 AC 和 trace 均未完成。要覆盖完整 AC，需后续单独评审并新增版本化 canonical-data 合成 fixture 或为现有 fixture 增补经确认的商品、float 拒绝、缺少/未知状态、缺失时区/无 UTC offset、未知 IANA 时区和负金额等向量。本计划不自行冻结这些缺失输入值；在补齐并审查对应样本前，相关断言标记为未覆盖。

**拟议切片分解：**本计划采用 ADR-0004 中拟议的 S1.1 订单 + RecordScope 范围，商品规范化单列 S1.2；该分解仍为草案，不表示业务批准。局部样本不构成完整 AC 的 Ready/验收证据，且 ADR-0004 要求的工具链与锁文件门槛仍须满足后才能运行有效 Red 或开始实现。

## S1 输入和输出边界

每个规范化调用接收平台映射后的 source 字段，以及单独传入的可信 RecordScope。scope 取自 fixture identity，包含 tenant_id、account_id、platform、shop_external_id、job_id、attempt_id、batch_id 和 observed_at。订单 source 不提供租户身份；输出归属只能从可信 scope 取值，不能从订单字段推断。此处只比较纯值及键构造，不测试 API 授权、数据库约束、租户隔离中间件或并发行为。

按 S1 拟议规则，外部 ID 保留字符串；金额在领域值中为 Decimal，不能经过二进制 float，序列化为非负十进制字符串并补齐四位小数；来源时间保留原始文本并规范成 UTC，保留 IANA source_timezone；状态作为必填的原样字符串传递。S1 不定义任何平台状态词典、状态迁移或“正常”状态。错误结果只报告稳定的字段/错误类别，不输出被拒绝字段原文、整条 source、完整输入对象或敏感信息。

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

每条输出还应逐字段保留 scope 中的 platform、shop_external_id、job_id、attempt_id、observed_at 和 batch_id，并从 fixture 填入 fixture_id=controlled-orders-v1、case_id=baseline 及对应 page。不得将 observed_at 误用为来源更新时间，也不得丢掉两条来源时间的原始文本。

纯归属键按领域规范精确构造，不做大小写折叠：店铺键为 (tenant_id, platform, shop_external_id)，其当前 fixture 值为 (11111111-1111-4111-8111-111111111111, demo-commerce, SYN-SHOP-001)；订单键为 (tenant_id, account_id, external_id)，分别以共享 tenant_id/account_id 加各记录的 external_id 构造。相同输入值应得到相同键；本 fixture 不提供大小写对照向量，故不能以此计划声称大小写差异已被测试。

## 当前 fixture 覆盖的无效输入断言

以下只断言纯输入校验/规范化结果。fixture 中的 terminal state、accepted/persisted count、batch commit、receipt 和存储结果不属于本 S1 计划，不得用作此测试通过证据。

| fixture case_id | 输入 | 期望 S1 断言 | 错误报告约束 |
| --- | --- | --- | --- |
| missing_required_field | external_id=SYN-O-MISSING，total_amount 缺失 | 返回字段质量错误，字段为 total_amount，错误类别为 REQUIRED_FIELD_MISSING；不生成规范订单值，不以空串或 0 替代金额。 | 不输出整条 source 或完整输入对象。 |
| duplicate_external_id | 两条输入的 external_id 均为 SYN-O-DUP，使用同一 scope | 两条输入得到相同订单复合键；S1.1 纯内存批次预校验按 fixture 错误类别 DUPLICATE_EXTERNAL_ID 拒绝同一输入批次内重复的订单 external_id，不生成可被误认为有效的规范批次值。 | 不在诊断中回显原始订单字段或整条记录。此断言不涵盖事务回滚或数据库唯一约束。 |
| invalid_money_precision | total_amount 字符串为 12.34567 | 返回字段 total_amount 的 MONEY_SCALE_EXCEEDED；不舍入、不截断、不补齐为看似合法金额，不生成该记录的规范值。 | 诊断不能包含原文 12.34567、完整 source 或序列化的完整输入对象。 |

## 由规范要求但当前 fixture 缺向量的断言

下列行为写在 S1/领域规范中，但没有对应的固定样本或异常向量；列出它们是为了显式保留 AC 覆盖缺口，不表示已可由当前 fixture 执行。应先新增并审查专用 canonical-data fixture 向量，再将其加入 T-DATA-001-01：

- 将 fixture 基准字段单独变为缺少明确 UTC offset 的来源时间：拒绝该字段，不按机器本地时区推测。
- 将来源时区单独变为无效/未知 IANA 名称或缺失：产生字段质量错误，不猜测时区。
- 将必填 status 从基准记录移除：产生字段质量错误，不写入任何默认/正常状态。现有 paid、pending、shipped 仅按原字符串传递，不对这些值定义平台语义。
- 将 external_id 类型变为非字符串，以及将金额输入类型变为 float：拒绝而不强制字符串化/float 往返；不泄露被拒绝的原值。
- 将基准非零金额变为负值：依非负订单金额规则拒绝；退款或其状态语义不在本测试计划内。
- 提供商品规范化向量，至少覆盖其必需字段与适用金额/来源时间字段，使 REQ-DATA-001 的商品范围不再空缺。

这些缺失向量需要随独立合成数据规格一同评审；不应为了通过当前 S1 子集而声称完整 AC 已覆盖。

## 测试边界与排除项

本计划只测试订单纯值、字段规范化、基准逐字段相等、纯复合键构造和上述当前 fixture 所含错误输入。不测试 controlled-browser fixture 中的分页、空页、iframe、延迟加载、会话失效、选择器漂移、网络拦截或浏览器终态；不测试 repeat_run / expected_receipts、入库计数、幂等持久化、事务/整批回滚、数据库唯一约束、运行时租户授权/隔离、CLI 闭环、商品记录、真实平台状态解释、商家 UAT 或生产能力。

## 运行门槛与证据

计划映射为 traceability.csv 中的 T-DATA-001-01，目标行为测试路径为 tests/unit/test_canonical_data_contract.py；当前测试仍为 planned/not_run，测试模块和 S1 业务实现均未作为本计划结果提供。执行前须满足 ADR-0004 的 S1 Ready：Python 3.12 与 Poetry 精确版本实测并固定，pyproject.toml 与 Poetry lock 可复现，测试依赖边界明确；本测试不需要 MySQL、Redis、浏览器或跨 OS 环境。可在该测试模块建立后使用以下命令，实际命令与版本应随证据记录：

    poetry run python -m unittest discover -s tests/unit -p 'test_canonical_data_contract.py' -v

按既定 TDD 流程，先编写本计划覆盖的行为测试，再运行并记录由目标行为缺失导致的 Red；随后实现、复测 Green 并检查相关回归。该文档只定义未来的样本和断言，不构成 Red/Green、业务验收或完整 AC 覆盖证据。运行报告应分开标注通过、失败、阻塞和未覆盖向量，并保存不含原始敏感值的脱敏证据。
