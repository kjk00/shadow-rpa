# S3.12 persist 成员覆盖纯层独立测试报告

日期：2026-12-10。状态：局部纯层 Green；M0 仍未完成，完整42条 AC/trace 继续 planned/not_run。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；依据冻结 ADR-0029、测试计划与 fixture。

## 范围与冻结身份

目标是模块 shadow_rpa.execution.persist_coverage.assess_persist_coverage，仅验证调用方已独立核验快照中的 persist/receipt/occurrence/output 精确关系和成员引用预算。它不授予认证、来源真实性、当前信任、分页完整、完整 verify/complete、生命周期成功或外部 exactly-once 资格。

ADR SHA-256：b297b8c8cd3c30609ff5caecf3551a73ac05c4b2118f4681aea549a16b27c31f；计划：cb84f460cbd91893503bddfd05874c4672471d16423eb9fcaa9d84eecc20786c；fixture：81ede1fc46404b7991832c68dcbfb2e7666e6926c852422d0651b62a23e9a197。本轮未改这三项。

测试独立核对修正五处 oracle：输入与 receipt 两个视图均计预算；反转后结果保持 persist 顺序；缺一步 receipt 先覆盖拒绝；伪零提供足够预算并按覆盖拒绝；大写格式反例改用含字母 UUID。新增 hostile key/member、预算预扫描、完整结构阶段优先、各 identity 重复、1000 receipt/1001 output receipt边界、100 persist零、非法环与合法共享容器。

## 实际 Red 与范围收窄

正式 Red 在 2026-12-10T04:03:42Z、Python 3.12.15，以 PYTHONDONTWRITEBYTECODE=1 和 -B 运行目标 unittest：25测试、25失败、exit1，均是目标模块/API缺失断言；JSON fixture、unittest、模块确实缺失的 preflight 正常。该 Red 不声称业务函数当时已运行。原始输出与元数据为 [Red stdout/stderr](evidence/s3-persist-member-coverage-test-red-2026-12-10.txt)、[Red metadata](evidence/s3-persist-member-coverage-test-red-2026-12-10.metadata.json)。

Red 测试 SHA 为 d250725e12b0e4124328040ce030d9de6c9d8e14c73b4a5fbde0455cfcca3833。审查随后指出 package-level re-export 并非 ADR 模块 API 的要求，因此删除 public_package_exports 一项，主代理精确恢复 execution/__init__.py 原文和 SHA 27ed8f8d11d27f482746aa64ac632943e05b3e544d19edcea9bc337cb820dd11。最终24测试 SHA：fb44b92ac3d7a78d650af90b8f196cf41d6749f2e0ea3954423cca506918c3c9。没有事后重造 Red；[子集证明](evidence/s3-persist-member-coverage-red-subset-proof-2026-12-10.json)将已记录 SHA 匹配的原 Red 测试源码与最终 AST逐方法比较，确认最终24方法严格属于原25且方法 AST完全一致。唯删包导出要求，无新增方法或行为改写。

## 执行结果

全部命令使用项目 .venv/bin/python、-B、PYTHONDONTWRITEBYTECODE=1；目标与 unit 最终运行 05:04Z，successor 元数据澄清后 spec/M0最终运行 05:13Z。精确 UTC、命令、退出码和文件 SHA 见 [最终目标/unit元数据](evidence/s3-persist-member-coverage-final2-2026-12-10.metadata.json)与 [最终spec/M0元数据](evidence/s3-persist-member-coverage-evidence-final-2026-12-10.metadata.json)。

| 执行检查 | 实际结果 | 证据 |
| --- | --- | --- |
| 目标 persist member coverage | 24/24，exit0 | [target](evidence/s3-persist-member-coverage-target_final2-2026-12-10.txt) |
| tests/unit 全套 | 768/768，exit0 | [unit](evidence/s3-persist-member-coverage-unit_final2-2026-12-10.txt) |
| tests/spec 全套 | 700/700，exit0 | [spec](evidence/s3-persist-member-coverage-spec_evidence_final-2026-12-10.txt) |
| tools/check_m0.py | exit0；42条trace仍planned/not_run | [M0](evidence/s3-persist-member-coverage-m0_evidence_final-2026-12-10.txt) |

实现 SHA：51605bcf59e4cf96723f250217c237e875d4f29eebb3b5621e58af985cfba370。独立阅读实现与输入未变/结果不可变断言一致，未发现剩余局部行为阻断。

## 旧 guard 及历史证据

首轮全spec有9失败：新增模块与暂存包导出触发旧固定SHA/源码集合保护；去除包导出后__init__恢复原值，源码集合仍需明确纳入新模块。后续出现两个保护计数16→17的失败，已仅更新精确计数。保留 [首轮9失败](evidence/s3-persist-member-coverage-spec_suite-2026-12-10.txt)及 [计数2失败](evidence/s3-persist-member-coverage-spec_final-2026-12-10.txt)，未把中间失败称为全套通过。

七个相关 spec 测试只更新必要源码/测试保护基线：四个带精确源码集合的 PROTECTED_INPUTS新增persist_coverage路径和固定SHA；terminal confirmation同样新增保护条目；两个读manifest的guard改读本轮 successor（新增module SHA/集合及关联guard测试SHA）；计数guard随明确新增条目递增。业务wire、schema、fixture、AC、历史ADR期望不变。七个guard原始源码经受控逆变换恢复后逐字SHA匹配本轮开始前baseline，全部测试方法数量不变；[原始身份核验](evidence/s3-persist-member-coverage-guard-original-proof-2026-12-10.json)与[精确diff](evidence/s3-persist-member-coverage-guard-diff-2026-12-10.txt)证明只维护保护集合、manifest路径及计数，没有删除行为断言。完整差异清单见 [保护路径delta](evidence/s3-persist-member-coverage-protected-delta-2026-12-10.json)。

曾临时修改的两个旧manifest均精确恢复，最终SHA匹配此前独立证据：budget恢复4657638857d75341439dab39c2eb7a7ea4a159e8c3d7f0cf7c7f1f460a050a7b（匹配 s3-attempt-receipt-budget-test-final-identities-2026-12-09.json）；handoff恢复aadf49f15a4f6c05792610a1b12a7c1ee4b0a1d01f8466ddf8ea440358880ff5（匹配 s3-durable-rejection-handoff-test-final-identities-2026-12-09.json）。本轮使用 [budget successor](evidence/s3-persist-member-coverage-budget-successor-protected-inputs-2026-12-10.json) 和 [handoff successor](evidence/s3-persist-member-coverage-handoff-successor-protected-inputs-2026-12-10.json)，不重写历史证据含义。

## 未完成验收

来源/身份/当前信任验证、HTTP/DB事务与并发、完整verify/complete、Agent/浏览器、真实商家UAT、Docker新构建和生产验收仍 planned/not_run。member_budget仅约束调用时快照引用扫描，不保护调用方已经分配的内存。局部Green不能证明调用前提真实或提升完整AC状态。
