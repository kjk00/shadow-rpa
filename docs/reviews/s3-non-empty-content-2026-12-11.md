# S3.15 non_empty 受限纯层独立审查

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-WF-001/AC-WF-001-01、REQ-SEC-001/AC-SEC-001-02。结论：冻结实现符合 [ADR-0032](../adr/0032-non-empty-content-assessment.md) 的给定内容纯裁决合同；代码、独立探针、行为测试及受控库存维护审查未发现阻断。维护后独立规格回归733/733已通过并核验原始证据。本结论不表示业务批准、来源接纳、完整 verify/complete、服务或生产验收。

## Ready、测试 oracle 与身份

独立核对 ADR-0031、ADR-0032、测试计划、30个行为测试及模块代码。原 Ready 审查确认预算、精确输入、结果、首错、无 hook 和来源责任具备本纯层实现所需条件；测试职责另行确认可测性。Ready 之后才写测试、取得实际缺模块 Red，再实现。未以最终 Green 倒推或补称历史 Red。

冻结身份为：

| 输入 | SHA-256 |
| --- | --- |
| ADR-0032 | 72fdd80952f4fddbc10cdc0e6df54d741bb0409e9944c62bbbe4a6bf21a550aa |
| 测试计划 | 5c45b002fa2a940f5dc01667590e55f64a33715085ce121c4332a774a911ddf0 |
| 30方法测试 | d43ac6d11bfc7826fb800c1852ec665bc8163cfbd5561b74520c7bf5049e8852 |
| non_empty.py | 0ec0fd9129012d040f164230def4d2930bc4c440aae6f6f10499cd5ef39bf04e |

测试 oracle 按六阶段合同及手工小树计费直接给出预期，没有调用被测函数生成期望。测试先通过 find_spec 断言模块存在，缺失时为明确定义的行为断言失败。独立检查 [Red metadata](../test-reports/evidence/s3-non-empty-content-test-red-2026-12-11.metadata.json) 和 raw：实际30个 missing-module 失败、0 errors，退出码1，执行前模块不存在；不是依赖或工具装配错误。Red/Green 的 ADR、计划、测试身份相同；Red 的14个非缓存 src 文件在 Green 中字节相同，精确源码差集只有新模块。四份历史 raw 的 SHA、metadata 输入前后相等与现有冻结文件均已独立核验，见 [审查执行身份](../test-reports/evidence/s3-non-empty-content-review-final-2026-12-11.metadata.json)。

## 代码与独立执行

五种预算先以 type is int 检查且显式提供；source/UUID 全串、原生容器和精确键形状先核对。未知键只在确认原生 str 后才进入集合/查找，未知值及恶意 metaclass 使用身份类型判断，不触发用户 len/iter/hash/eq/repr/bool/转换。所有行的元数据先于 payload，所有 payload 先于 occurrence 双射、固定 source 与非空；首行非空不产生提前通过。

payload 使用迭代 continuation，每次只展开一个 list 子项或 dict 键值对；栈随深度增长，不一次展开宽容器。活动祖先 id 检测环，非祖先别名逐次重新计费。根、字典键、文本码点、深度、原生整数幅值位数和有限浮点按合同处理；容器直接子节点下界先于尚未访问子项错误。负整数使用原生 int.bit_length，与 abs(value).bit_length() 的幅值定义一致且无需复制大整数。返回冻结 slots dataclass，只含固定结果/错误码和行数，不修改或保留输入。

独立审查重新执行现有 [review-audit 脚本](../test-reports/evidence/s3-non-empty-content-review-audit-2026-12-11.py)，该脚本不导入测试 oracle：56项断言、0失败，含预算恰边界/超界、深链、环/别名、恶意对象、阶段优先和冻结脱敏结果；另外独立重跑目标30/30。命令、UTC、退出码、raw SHA及执行前后冻结输入一致性保存在审查执行身份中，[探针 raw](../test-reports/evidence/s3-non-empty-content-review-final-2026-12-11-audit.raw.txt) 与 [目标 raw](../test-reports/evidence/s3-non-empty-content-review-final-2026-12-11-target.raw.txt) 分开保留。

测试职责的初次 Green 实际为目标30/30、单元798/798；规格733方法有6个精确源码集合保护失败、0 errors，原始失败证据保留。这6项是合法新增模块后的库存维护，不作为行为 Red，也不把当时规格称为通过。

维护后测试职责独立复跑规格733/733，退出码0、0失败/0 errors，见 [最终测试身份](../test-reports/evidence/s3-non-empty-content-test-final-2026-12-11.metadata.json) 和 [raw](../test-reports/evidence/s3-non-empty-content-test-final-2026-12-11-spec.raw.txt)。审查另行核验raw SHA、733/OK摘要、24项身份检查及执行前后输入相等。复核时冻结实现、测试、ADR及库存输入仍匹配；README、roadmap、m0三份整合状态文案已在规格运行后更新，保留该后续差异供主代理最终整合检查，未冒称该次733覆盖后改文案。结果见 [最终规格证据复核](../test-reports/evidence/s3-non-empty-content-review-final-spec-evidence-2026-12-11.json)。

## 六个 guard 的最小维护

独立根据维护前7个 guard 原文重建允许的完整文件文本，再与当前文件逐字比较，未复用整合者的结论。实际只有6个失败 guard 变化：safety 的 PROTECTED_INPUTS 17→18并追加模块SHA；cleanup、step_service、rejected 只追加模块SHA；handoff 和 budget 仅切换到新 successor，budget 的固定清单数51→52。terminal_attempt_confirmation 字节未改；既有断言、旧路径与其他摘要没有放宽或移除。

新 handoff successor 为37→38项，仅新增模块并更新已核准 rejected guard 摘要；新 budget successor 为51→52项，仅新增模块并更新已核准 rejected、handoff guard 摘要。两份精确 src 清单与旧清单的差集都只有新模块，当前源码集合完全相等。全部受保护文件SHA匹配；原 manifest 及其历史 metadata 保留，新 s315_successor 另记直接前身路径/SHA和传递更新原因。独立结果见 [库存审查证据](../test-reports/evidence/s3-non-empty-content-review-final-inventory-2026-12-11.json)，维护者逐字 diff 另见 [维护记录](../test-reports/evidence/s3-non-empty-content-inventory-maintenance-2026-12-11.json)。

## 验收范围与未完成项

已验证的是受限原生 Python 内存值的纯裁决。内容 passed 只保证给定快照的局部形状、完整遍历、occurrence 关系、固定 source 一致和非空；它不签发来源、执行、候选或见证资格。调用方仍负责独立来源接纳、实际输入取得完整性和不可变读取，并在分配或反序列化前限制请求大小；这些是既定合同责任，不是本 API 新增能力。原生 Python 字符串接受 surrogate 也只表示码点计费通过，不承诺实际 wire 编码。

独立读取 traceability.csv：完整42条 AC/trace 均保持 planned/not_run。真实来源根、平台/账号与分页证据、运行快照取得及受权适配、实体 required_fields、receipt count、原子见证绑定、认证与租户/资源授权、HTTP/MySQL事务、并发/崩溃/撤销、完整 verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建与生产验收继续 planned/not_run；业务UAT仍需受权业务负责人。
