# S3.12 persist 成员覆盖纯层测试计划

日期：2026-12-10。依据 [ADR-0029](../adr/0029-persist-member-coverage.md)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-EXEC-001/002/003、REQ-WF-001/002。此项只核对 persist 实际 occurrence 成员覆盖子门禁。

## 目标和边界

测试冻结候选 API shadow_rpa.execution.persist_coverage.assess_persist_coverage 的纯层输入/输出契约：完整且顺序固定的 persist 声明、attempt 全集 receipts、逐 persist outputs、服务已独立核验的 occurrence 身份，以及调用方显式提供的引用预算。Origin/trust/成员事实在这里仅作为调用方前提；测试不把字段或通过结果当作鉴权、来源真实性、当前信任、分页完整、完整 verify、步骤/attempt 成功或外部 exactly-once 证据。

测试采用标准库 unittest 与显式合成夹具，不改 wire/schema、规格、trace、依赖或生产代码，不访问 DB、broker、HTTP、浏览器或真实商家平台。行为 Red 必须由实际测试命令与解释器确认；API 缺失断言可作为目标缺失 Red，但应确认 unittest/JSON/Python 环境正常，且输出不能被误报为业务行为已执行。

## 固定案例和覆盖

[fixture](../test-fixtures/s3-persist-member-coverage-v1.json) 给出稳定 UUID 符号、两个 persist 共享同 registration/revision/trust epoch 的基线：两步各自收到完整的相同 occurrence 集，不能跨步去重。成员 UUID 代表 occurrence 身份，内容相同仍以两个不同 occurrence 覆盖。所有输入数组和 output 顺序可变化；通过输出保持固定 persist 顺序及 receipt 输入顺序。

测试要求真实函数调用覆盖：

- 有效多步骤、多 receipt、输入/receipt/output 顺序置换；每步按自身 Origin 和 registration 精确分区。相同 source 或 registration 不合并不同 persist；全 unchanged 仍按 receipt 的原 accepted 累加。
- 输入 occurrence 与已摄取 occurrence 精确集合相等；重复、缺失、额外 occurrence，即使条数/计数相同也拒绝。双 persist 各自都须覆盖共享 registration 的全部实际输入，不能把一份 receipt 横跨两步计入。
- accepted_count == len(member_ids) == inserted+updated+unchanged 且 accepted≥1；输出 receipt 集、每步和 attempt persist 全集精确相等。错误 binding、同 registration 修订/信任/成员集冲突、重复身份、空 receipt、错计数和局部缺失/多余输出拒绝且不产生部分覆盖。
- 阶段错误优先级：先核容器/字段/格式/数量与成员引用预算；预算超额先于重复身份/关系错误；然后重复 identity、registration 冲突、来源绑定、receipt 计数、成员覆盖、outputs。每个拒绝返回空 coverage。
- 合法真实零输入只在 persist 有明确空成员且无该步 receipt 并有匹配零 output 时通过；有非空输入而无 receipt 不等于零。无 persist 仅允许 receipts/outputs 同空，且不声称最终 verify 已通过。
- 严格原生类型、精确字段、UUID/step 完整格式和列表边界；bool/float/int 子类、list/dict 子类、tuple/Mapping、未知字段/非字符串键拒绝。拒绝不回显隐私值且没有部分结果。
- 成功结果只能由精确 frozen/slots dataclass 与 tuple、原生不可变标量组成；字段顺序固定，输入不被修改，输入之后变更不能改结果。

成员预算是调用方本次有界内存策略，不是生产上限或业务 records 容量。格式/大小测试只验证 ADR-0029 的纯 API 形状。并发修改输入、业务事实真假和数据库原子性不在此纯函数测试范围内。

## 执行与证据

先确认 ADR/fixture/计划/测试由主代理与独立 review Ready 并冻结 SHA，再以项目 .venv/bin/python -B -m unittest tests.unit.test_persist_member_coverage -v 执行目标。命令以 PYTHONDONTWRITEBYTECODE=1 运行，记录 UTC 起止、退出码和原始 stdout/stderr；Red 前核验解释器版本、JSON fixture 可读、unittest discovery 可用以及目标模块未创建。只有实际 Red 证据交主代理后开发才实现。

实现后独立复跑目标、全 tests/unit、全 tests/spec，逐个记录真实结果与失败，不将纯层 Green 合并成完整42条 AC/trace 通过。独立 review 核对固定输入、缺陷风险、报告与保护路径前后哈希；完整 AC/trace、来源验证、HTTP/DB/并发、Agent/浏览器、业务 UAT、Docker 和生产验收继续 planned/not_run。
