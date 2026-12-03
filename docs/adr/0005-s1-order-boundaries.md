# ADR-0005：S1.1 订单边界与无损规范化

状态：实现输入草案；2026-12-03 已完成独立规格审查、修复 Red/Green 与最终代码审查，详见 [执行记录](../test-reports/s1-order-boundaries-2026-12-03.md)。仅细化本地 S1.1，不代表业务批准或 M0 整体放行。关联：REQ-DATA-001 → AC-DATA-001-01 → T-DATA-001-01；REQ-TEN-001 / AC-TEN-001-03 仍只涉及可信归属值。

## 背景

本轮独立复验发现，原计划的 9 项测试通过，但当前已有的全部 14 项测试存在 6 处断言失败。新增边界断言的原始编写顺序没有可核验证据，不能补称为原 S1.1 的 TDD 记录。空必填字符串、负零、超过微秒精度和嵌套来源信息的处理需要先明确；只读探针另发现 UTC 换算越界与进程 Decimal context 可令规范化抛异常。

## 决策

1. 订单 external_id 为 1..256 字符、status 为 1..64 字符，与现有 OpenAPI OrderRecord 的长度约束对齐。不 trim、不改变大小写，不维护平台状态词典；非空的未知状态原样保留。空串、超长或类型错误返回字段 INVALID_INPUT；缺少字段仍为 REQUIRED_FIELD_MISSING。重复 ID 预检也按相同 external_id 规则拒绝非法值。
2. 金额为有限、非负、最多 16 位整数和 4 位小数的十进制字符串，领域值使用 Decimal，序列化补齐四位。数学上等于零的负零输入统一输出 0.0000；负的非零值拒绝。大于四位小数返回 MONEY_SCALE_EXCEEDED，不舍入。规范化不得依赖或修改调用方 Decimal context 的 precision、rounding、traps 或 flags，固定合法金额在低 precision / 启用 Inexact、Rounded trap 的调用上下文中仍给出相同精确值。
3. 来源时间使用现有带 T 和显式 offset 的形式，小数秒最多六位，与 DATETIME(6) 和 Python datetime 的无损精度一致；超过六位返回字段 INVALID_INPUT，不截断。非法日历值、offset、无法表示的 UTC 换算结果也返回同类结构化字段错误，不向外抛 OverflowError。offset 使用 Z 或正负号加 HH:MM，小时 00..23、分钟 00..59；不得依赖解析器将越界分钟归一化为合法 offset。微秒范围内保留原文与精确 UTC 时点；零微秒输出秒精度，非零输出六位小数及 Z。
4. provenance 是调用时的独立不可变快照：对本切片支持的 JSON 对象和数组递归复制并冻结；to_dict() 返回可独立修改的 JSON 容器副本。修改原 source 或序列化结果不能改变规范值。page 在此仅作为非权威来源元数据传递，支持嵌套合成 JSON 不表示已经实现或验证分页、HTTP provenance 或浏览器行为。可信 scope 字段始终优先于同名 source 字段。
5. CanonicalOrder.to_dict() 是内部领域映射，含 tenant/account、原始时间与嵌套 provenance；它不是 OpenAPI OrderRecord 上传 DTO。HTTP 映射、授权、持久化、批次事务与租约仍由后续切片验收。本轮不修改公共 HTTP 或 Agent 协议。

offset 与合法 IANA 时区不一致时的业务处理保持未决。本轮 UTC 越界向量只验证换算不可表示时的错误路径，不裁定二者一致性。商品字段、HTTP 来源时间必填性及完整 AC 覆盖不在本次变更中。

## 验证与影响

固定数据为 [S1.1 边界向量](../test-fixtures/s1-order-boundaries-v1.json)，继承原受控 fixture 的合成订单和可信 identity，不修改原 fixture。先由测试角色编写/绑定边界断言并运行，记录规格明确后的实际失败；开发角色随后修改 src/；测试与审查角色独立验证。已有的行为只记录刻画/回归，不伪称先失败。

本轮属于未发布纯领域逻辑的边界修正，不涉及数据库迁移、新依赖、外部副作用或基础设施。更严格的 ID/时间校验可能拒绝此前被错误接受的输入；这些输入应进入脱敏质量错误，不能以默认值掩盖。全 AC 追踪维持 planned/not_run，局部证据单独保存于 [S1 测试计划](../test-plans/s1-canonical-data-v1.md)。
