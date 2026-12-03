# S1.2 商品规范数据测试计划 v1

状态：实现输入草案；2026-12-03 已完成独立规格审查、实际 Red、实现、独立 Green 与代码复核，详见 [执行记录](../test-reports/s1-products-2026-12-03.md)。追踪：REQ-DATA-001 → AC-DATA-001-01 → T-DATA-001-01；AC-TEN-001-03 仅可信归属纯值子范围。完整 AC 与 traceability.csv 保持 planned/not_run。本计划补充 [订单测试计划](s1-canonical-data-v1.md)，不改变原受控浏览器 fixture 的 product_record 排除范围。

## 合同、固定数据与逐字段期望

公共金额与 UtcTimestamp 模式按 JSON Schema 的搜索匹配语义核对，起始与绝对末尾均受限，末尾换行必须拒绝；静态测试使用 search，不能用 fullmatch 代替合同自身的结束边界。完整 ECMA/Schema validator 验证仍留给对应 Ready/HTTP 切片。

实现输入为 [ADR-0006](../adr/0006-product-normalization.md) 与领域 §1.2；固定数据为 [s1-products-v1.json](../test-fixtures/s1-products-v1.json)。fixture 带独立合成 identity、三条商品 source / 完整 expected、可信归属伪造输入、单字段边界变体、同批预检、Decimal context 与嵌套快照向量。基准商品价格分别为 12.30 → 12.3000、0 → 0.0000、9999999999999999.9999 → 同值；来源时间分别覆盖 Asia/Shanghai、UTC 和微秒。金额必须在对象中为 Decimal，to_dict() 为字符串；整个映射逐字段与 expected 相等，不额外加入 status 或创建时间。

API 为 products.normalize_product(source, *, scope)、products.precheck_duplicate_product_ids(sources)；RecordScope 沿用既有可信不可变语义。CanonicalProduct 提供 shop_key / product_key 与 to_dict()。两类键分别为 (tenant_id, platform, shop_external_id)、(tenant_id, account_id, external_id)。scope 对比覆盖不同租户、账号和店铺的键差异，仅证明纯值构造，不证明运行时认证/隔离。

商品只保留 mapped source 的 page 来源元数据，provenance 归属均取 scope；伪造的顶层归属/整段 provenance/observed_at 不得覆盖。修改 source 的嵌套容器、规范值、两份 to_dict() 副本分别验证快照与独立性。缺省 page 对应 null，source 与测试 fixture 均不得被规范化过程修改。

## 先行行为测试

- valid_cases：直接合并 fixture set 到基准 source，比对完整基准输出加 expected_fields；验证字符串 ID、名称不 trim、负零、金额和字符上界、微秒保真。
- invalid_cases：应用单字段 set 或 remove，返回精确 FieldIssue(field, code)；缺少全部必填字段时 issues 按合同固定顺序返回，不输出规范值。字段错误只含字段名和码，不回显原值、source、repr 或自由文本。
- duplicate_precheck_cases：同串重复拒绝，大小写差异保留，非法/缺失 ID 拒绝、空/不重复集合通过；不推断持久化或批次事务行为。
- decimal_context_cases：低 precision、不同 rounding、开启/关闭 traps 及预置 flags 的合法/非法金额路径，规范结果精确且调用方 prec/rounding/Emin/Emax/capitals/clamp/traps/flags 均不变。
- 原订单 64 项完整回归；若抽共享 helpers，原导入和行为保持兼容。测试不使用 normalize_order 构造商品 oracle，商品 expected 直接来自已审 fixture。

商品模块不存在时，测试先确认已有领域包/运行环境有效，再以明确业务断言报告目标商品 API 缺失；无关导入错误不算有效 Red。出现正确行为的测试仅作回归/刻画，不将最终 Green 倒推成先失败。测试代理独占 tests/，开发仅在 Red 后写 src/，审查保持只读，主代理整合 docs/ 与机器合同。

## 公共草案静态检查

独立检查 OrderRecord/ProductRecord 的时间/raw 必填、金额整数位上限、UtcTimestamp 引用、ID/title 字符边界、fixture HTTP 字段投影与允许字段一致；检查本地引用与 Agent 说明对齐。仅做 JSON/结构、模式与固定向量的明确断言，不声称完整 JSON Schema Draft 2020-12 验证或 HTTP 请求执行。领域 to_dict() 不是直接上传 DTO；认证、attempt/lease、HTTP 映射和响应错误仍未实现。

## 命令、证据与未覆盖

    /Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit -v
    /Users/jj/.local/bin/poetry run python -m unittest discover -s tests/spec -v
    /Users/jj/.local/bin/poetry run python tools/check_m0.py
    /Users/jj/.local/bin/poetry check --lock
    git diff --check

执行后记录实际 Red 原因/次数、实现后 Green、版本、独立测试及审查结论；目前本计划没有声称上述新增测试已执行。S1.2 不访问数据库、队列、浏览器或平台，不生成 receipt、不判定整批事务，不实现状态映射/采集/HTTP。offset/IANA 冲突仍未决；商品/订单纯值 Green 不等于完整 AC 或生产验收。
