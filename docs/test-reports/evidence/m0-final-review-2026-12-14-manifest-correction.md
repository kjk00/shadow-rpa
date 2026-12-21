# budget v3 历史审计注释独立纠正

日期：2026-12-14。结论：这是旧 successor 清单中 `modified_sha256[].after` 的审计注释错误，不是保护表失效或未授权源码变化。旧清单保持原字节；本记录补充事实，不覆盖历史证据，也不推断该中间摘要的成因。

关联 REQ-WF-001 / AC-WF-001-00 / T-WF-001-00 与 ADR-0044 的最小历史保护维护要求。复核脚本、UTC、保护输入身份和逐字逆构结果见[独立审计脚本](m0-final-review-2026-12-14-audit.py)及[实测记录](m0-final-review-2026-12-14-initial-audit.json)。执行命令为 `python3 -B docs/test-reports/evidence/m0-final-review-2026-12-14-audit.py --patch | apply_patch`；脚本只做内存字节核验，输出通过 apply_patch 新建记录，未执行全量业务测试。

## 旧值与实际值

旧文件为 [budget v3 清单](s3-synthetic-row-shared-budget-successor-protected-inputs-v3-2026-12-13.json)，其完整 SHA-256 仍为 `17c7ccd3a2b38f44d6e5df74ad8542bd142c1e874ba86e59b03dc1026b9c120c`，与2026-12-13独审绑定的身份相同。

| 项目 | SHA-256 | 判断 |
| --- | --- | --- |
| 第189行 durable_rejection_handoff 的审计注释 `after` | `feea44c1f3a233f9a1d2d01265c9a9ec45c6c7dd823ea994c72b0536d05fc003` | 旧记录错误，不作为当前源码身份 |
| 第43行 `sha256` 保护表与当前 `tests/spec/test_durable_rejection_handoff_spec.py` 实际字节 | `e56c7c20ec8949f527b32f4a894ba31e325ede840fb46dc7f6b17f0105288edf` | 两者相同，当前正确身份 |
| v2 前序保护表、v3 的 `before` 和逆构后的原测试 | `b62fab3b063bee756926566d37cc8f0e234d850980307b31724507ec206f1ea7` | 三者相同，原保护范围保留 |

## 保护仍有效的独立依据

1. 两份 v3 successor 的前序文件摘要均验证通过；除 `sha256` 表与新增迁移说明外，其余顶层内容与前序逐值一致。budget 表仅变更 rejected_batch_stop、durable_rejection_handoff 两份必要 guard 摘要；handoff 表仅变更 rejected_batch_stop。没有扩展保护豁免。
2. budget 的56项及 handoff 的42项实际保护输入均匹配表中摘要；仅 trace 使用精确三行历史视图，其余输入核对实际原字节。两份清单的19份源码库存也与当前实际集合一致。
3. 当前 durable_rejection_handoff 测试第234—237行读取 handoff v3 的 `sha256` 表，对每项实际字节核对摘要并核验完整源码库存；当前 budget 测试第237—242行以相同方式读取 budget v3。执行保护使用的是正确的 `sha256` 表，不使用错误的审计注释 `after`。
4. 对23份迁移修改的旧规格测试，只反向撤销迁移 helper 导入、trace 读取包装及必要 successor 路径维护，内存逆构后每份均精确恢复2026-12-13迁移前 metadata 记录的 SHA-256；包括上述 durable_rejection_handoff 原摘要。未删除业务断言或批量重置保护。
5. 当前 trace 与固定基线之间仅三行六个状态/证据单元格变化，其余39行逐字不变；378个逐单元格越界变异均被 helper 拒绝。这些检查是本日实际字节审计，不补称业务 TDD。

## 对最终签核的影响

本日透明补录本记录并在最终独审、退出整合报告引用后，该注释错误不构成 M0 工程技术签核的剩余阻断。仍须完成最终文档及独立测试证据核对、主代理工程整合决定和签核后静态/链接/差异检查；本记录本身不宣布退出，不修改当前 M0，不批准 M1 Ready、业务草案、商家 UAT 或生产发布。

初次口头提醒曾误称“旧独审绑定的清单整体摘要也不匹配”，随后已在同一会话更正：整体摘要实际匹配；真实问题仅为清单内部的审计注释与保护表不一致。本记录明确保留该判断更正。
