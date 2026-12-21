# M0 最终工程整合独立审查

日期：2026-12-14。**结论：独立审查通过，无剩余审查阻断；建议主代理完成本轮限定范围的 M0 工程技术签核。** 本报告不代替主代理最终决定；签核后仍须执行并记录收尾静态、链接及差异检查。仓库当前 M0 保留，M1 仅为下一切片准备且未 Ready，业务规格仍为草案。

关联 REQ-WF-001 → AC-WF-001-00 → T-WF-001-00；REQ-EXEC-001 → AC-EXEC-001-00 → T-EXEC-001-00；REQ-OPS-001 → AC-OPS-001-00 → T-OPS-001-00。依据 [ADR-0043](../adr/0043-m0-baseline-acceptance-and-m1-entry.md)、[ADR-0044](../adr/0044-m0-trace-migration-and-technical-exit.md)及[验收规范](../07-test-and-acceptance.md)。本角色仅新增本报告及授权 evidence 前缀下的材料，未改业务源码、测试、规格或旧保护清单。

## 退出门禁与语义

已逐读 ADR-0043 第4节、ADR-0044 第5节，核对 [README](../../README.md)、[M0审查入口](../m0-review.md)、[当前进度](../project-status-and-estimates-2026-12-13.md)、[验收规范](../07-test-and-acceptance.md)、[路线](../08-delivery-roadmap.md)和[退出整合报告](../test-reports/m0-technical-exit-2026-12-13.md)。现时三项 M0 静态 passed 与39项业务 planned/not_run 口径一致；历史全42项 planned 和旧计数有时点说明。退出报告仍把最终决定留给主代理，没有提前宣告签核。

三个 AC 的人工语义与既有基线/迁移独审一致：需求、验收、追踪及受控 DSL 边界闭合；取消不证明外部副作用已停止；uncertain 不得盲目重排，完成终态不被迟到普通结果改写；历史响应恢复、确认、清扫不恢复普通执行资格；容量、长稳、恢复目标与角色任命仍 proposed 或未决。静态核验不证明真实租约、来源信任、浏览器、事务或外部恰好一次。

[M1浏览器边界计划](../test-plans/m1-controlled-browser-boundary-v1.md)明确 fixture、网络/会话/分页、故障与清理边界及 Ready 门禁。真实 Chromium 启动/导航、DNS/连接前拒绝和网络通道隔离尚未实测，故 M1 首切片继续未 Ready；不由 M0 静态验收推定实现能力。

## 迁移与保护

本日[独立审计脚本](../test-reports/evidence/m0-final-review-2026-12-14-audit.py)及[审计记录](../test-reports/evidence/m0-final-review-2026-12-14-initial-audit.json)记载 UTC、输入身份和结果；未重复测试角色全量回归。

- 固定基线 SHA-256 `de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c`；当前 trace SHA-256 `b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629`。仅三行六个状态/证据单元格变化，其余39行逐字相同；helper 可逐字恢复基线，378个单元格越界变异均被拒绝。
- 23份旧规格测试仅逆向撤销迁移 helper 导入、trace 读取包装及必要 successor 路径维护后，逐份精确恢复迁移前 metadata 摘要。旧断言仍保留，39项业务验收门禁未放宽。
- budget/handoff 两份 successor 的前序摘要有效；56/42项受保护输入和19份源码库存匹配。仅维护必要的两份/一份传递 guard 摘要，其他顶层内容与前序一致。三组既有 metadata 引用的17份输出/元数据摘要均匹配。
- initial/final 测试身份清单把本轮维护与既有改动区分；final 采样的106项保护文件与当前字节匹配。历史证据仅代表对应时点，未冒称旧身份覆盖新文档。

## 历史注释纠正

详见新增[本日纠正记录](../test-reports/evidence/m0-final-review-2026-12-14-manifest-correction.md)；旧 manifest 保持原字节。budget v3 第189行 `after=feea44c1f3a233f9a1d2d01265c9a9ec45c6c7dd823ea994c72b0536d05fc003` 是错误的审计注释；第43行保护表和实际源码均为 `e56c7c20ec8949e61a1d2d01265c9a9ec45c6c7dd823ea994c72b0536d05fc003`。更正记录列出并核验了完整值；此处为摘要，以其为准。清单整体摘要与旧独审绑定身份相同。

这是注释错误，不是保护失效：guard 读取正确的 `sha256` 保护表，实际保护输入匹配；durable_rejection_handoff 测试逆构后逐字恢复前序及 `before` 摘要。会话中曾误称旧独审绑定的整体摘要不匹配，随后已更正；该事实及更正均保留。更正记录、当前审查与退出报告透明引用后，不构成签核阻断。

## 最终测试证据

已读回[测试角色最终报告](../test-reports/m0-final-verification-2026-12-14.md)及 final metadata（SHA-256 `3df93032cf059d773e50149f328df05339980b410f259925378e5a5e9da80f16`），独立核对其命令输出摘要。结果：迁移5/5、三个原 M0 专项合计18/18、规格764/764、静态297 OK / 1预期warning / 0失败；初轮单元974/974。final 轮未重跑单元，因106项保护身份比较显示代码、测试、契约、锁、trace和既有保护文件未变。warning为36个未来测试路径缺失，不是测试失败。测试报告注明 final 文档复核已完成；这里不宣称报告落盘后的主代理收尾 runner 已通过。

## 决定与剩余边界

ADR-0044 与章程 DEC-008 给主代理细化技术合同和完成工程整合的技术授权；本轮 limited technical sign-off 可由主代理在退出报告签署，无需把它扩成业务批准。**建议主代理完成 M0 工程技术签核**，并引用本审查和纠正记录。签核后的静态、链接、diff 由主代理按新执行时点记录；当前并未替其宣称通过。

该签核不修改 AGENTS 指定的当前 M0，不授权 M1 实现或宣称其 Ready；不批准需求草案，不代替未任命业务/运维负责人，不代表真实平台授权、商家 UAT、生产目标达成或生产放行。本轮未执行真实 Chromium/网络隔离、MySQL/Redis、真实来源、商家 UAT、容量/长稳/灾备或生产验收，也未补称新业务 TDD。
