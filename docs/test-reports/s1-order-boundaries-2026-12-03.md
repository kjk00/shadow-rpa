# S1.1 订单边界修复执行记录

日期：2026-12-03。范围：REQ-DATA-001 → AC-DATA-001-01 → T-DATA-001-01 的订单纯领域子范围；REQ-TEN-001 / AC-TEN-001-03 仅可信归属值。完整 AC 与 traceability.csv 仍为 planned/not_run，不是业务 UAT 或生产验收。

## 实现输入与顺序

本轮开始前仓库已有订单代码与 14 项单元测试，原计划的 9 项仍通过，但全部测试有 6 处断言失败。原新增测试的编写历史无法核验，不追认其 TDD 顺序。主代理先细化 [ADR-0005](../adr/0005-s1-order-boundaries.md)、[领域合同](../04-domain-and-data.md)、[测试计划](../test-plans/s1-canonical-data-v1.md) 和 [固定边界向量](../test-fixtures/s1-order-boundaries-v1.json)，审查角色独立检查一致性后，测试角色新增 48 项 fixture 驱动测试并执行 Red；开发角色随后才获准修改 src/。

写入范围分离：主代理维护 docs/ 与状态说明；测试角色维护 tests/；开发角色仅维护 src/；审查角色全仓只读。无新依赖、基础设施、提交或发布；遗留归档未用于本轮证据。

## 环境与计划目标

本地 macOS；Poetry 2.5.1、仓库 .venv Python 3.12.15。已存在的 pyproject.toml / poetry.lock 无业务运行依赖，构建后端固定 poetry-core 2.5.0。本轮没有重新安装工具或依赖，不将本机通过解释为跨 OS 兼容验证。

计划目标是消除已冻结边界缺陷，并保留原基准与脱敏错误语义：ID/status 长度、负零、金额精度/上下文隔离、时间微秒/UTC 越界、来源快照与独立序列化。商品、HTTP 映射、数据库、浏览器和真实授权不在计划执行范围。

## 已执行 Red

测试角色在开发修改 src/ 前执行：

    /Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit -v

结果：62 项测试（原 14 + 新 48），failures=28、errors=4。unittest 的 failure 数包含 subtest，不能当作失败测试方法数简单相减。4 个异常是两项合法金额在低 Decimal precision 下抛 InvalidOperation，以及两项来源时间转 UTC 的 OverflowError。断言失败包括 ID/status 边界、非法 ID 预检、负零、深快照和 Decimal context 的 flags 污染；原 14 项中的 6 处失败也仍在。它们是目标行为缺陷，不是导入、依赖、网络或权限故障。

原始终端日志暂存在本机 /tmp/shadow-rpa-s1-boundaries-red.log；本记录保存可复现命令与结论，临时日志不是长期托管产物。此前已正确的固定向量只计刻画/回归，不计为实现前缺失能力。

## Green 与独立复验

开发角色仅修改 src/shadow_rpa/domain/orders.py，自测全部单元 62/62 通过；测试角色在收到开发完成通知后，使用同一环境独立复验：

| 实际命令 | 结果 |
| --- | --- |
| /Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit -v | 62/62 通过，无跳过；包含原 14 项及新增 48 项 |
| /Users/jj/.local/bin/poetry run python -m unittest discover -s tests/spec -v | 17/17 通过 |
| /Users/jj/.local/bin/poetry run python tools/check_m0.py | 14 OK、1 条预期警告、0 失败 |
| /Users/jj/.local/bin/poetry check --lock | All set，通过 |
| git diff --check | 退出码 0，无空白错误 |

check_m0 警告为 41 个计划验收测试路径仍不存在；不是测试失败，也不代表这些计划已执行。14 项 OK 比初始 13 项多出新增边界 JSON 的解析检查，该数量含本地环境中的 JSON，不能解释为 14 项业务验收。Green 原始日志暂存 /tmp/shadow-rpa-s1-boundaries-green.log。

修复包括 ID/status 校验与预检一致、负零在 scale 校验后归一化、显式局部 Decimal Context 隔离完整金额路径、六位小数秒与 UTC 越界结构化拒绝，以及 provenance 递归快照/序列化容器副本。新增测试没有通过删减原断言或跳过测试获得 Green。

本轮可确认的顺序为：规格修订 → 独立规格审查 → 新增测试及实际修复 Red → src/ 实现 → 开发自测 → 独立 Green；不据此倒推原 S1.1 的最初实现顺序。

## 独立代码审查发现与第二轮 Red

审查角色在首轮 62/62 Green 后发现一项阻断：解析器会将 +08:60 / -01:99 的非法 offset 分钟自动归一化，仍输出规范订单。这违反 ADR-0005 已定义的非法 offset 拒绝规则，原 62 项测试没有覆盖。

主代理先在原版本边界 fixture 中补充两条确定的非法 offset 向量，并在 ADR 明确 HH 为 00..23、MM 为 00..59；测试角色随后在开发修改前再次运行相同单元命令，结果为 64 tests、failures=2、errors=0，仅新增两项失败，其余 62 项仍通过。第二轮日志暂存 /tmp/shadow-rpa-s1-offset-red.log。该补充只细化纯时间语法，不裁定 offset/IANA 一致性。

开发角色随后仅收紧 offset 正则范围，自测 64/64；测试角色独立复验单元 64/64、规格 17/17、check_m0 14 OK/1 预期警告/0 失败、Poetry 锁与 diff 空白检查均通过。最终 Green 日志暂存 /tmp/shadow-rpa-s1-offset-green.log，最终用例数为原 14 加新增 50。前节 62 项是首轮阶段性结果，此处 64 项为最后一次业务回归结果。

审查角色最终只读复核确认 offset 阻断关闭，无剩余阻断项；另以 18 项内存探针核对双时间字段的非法/合法 offset 边界、微秒保持、ID 不 trim 及未知状态保留。整体金额 context 隔离、scale 后负零处理、结构错误脱敏、可信 scope 优先与递归快照符合冻结合同；测试未削弱原断言。探针是补充审查证据，不增加业务验收用例数。本轮结论为 S1.1 边界修复完成，不等于完整 AC、业务批准或生产放行。

## 尚未验收

AC-DATA-001-01 的商品及采集/整体逐字段验收、AC-TEN-001-03 的运行时授权隔离/查询、HTTP DTO 映射和来源更新时间必填性、offset 与 IANA 不一致时的处理、DSL Ready、MySQL/队列/真实 Chromium、真实商家 UAT、容量与生产验收均未由本轮完成。未指定的业务/部署/规模决策仍按章程对应门禁处理。
