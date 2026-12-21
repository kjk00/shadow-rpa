# S3.17 required_fields 独立测试报告

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；依据 [ADR-0034](../adr/0034-required-fields-content-assessment.md) 与[测试计划](../test-plans/s3-required-fields-content-v1.md)。当前：独立 Ready 与 oracle 核对后取得37项实际缺模块 Red；主代理授权限定新增模块后，独立目标37/37、单元873/873通过。首次完整规格733项中6项源码库存守卫失败，原样保留并交主代理受控维护；库存维护后独立目标37/37、单元873/873、完整规格733/733通过；实现风险审查结论见独立审查记录。仅验收本地给定标准内容，不升级完整42条 AC/trace、服务、商家 UAT 或生产验收。

## Ready、oracle 与冻结输入

主代理冻结 ADR SHA-256 fda168ced820b0ee519981d3a5f3100dd6b2bd2d7b3d9e4fc29de126f8c58d76，计划 SHA-256 5c46c786b7cf697d96e15954a370b37e6dbf6ceb139440aa4a5a65b0dfe4a0c7；[主代理 Ready](evidence/s3-required-fields-content-ready-2026-12-11.json) 记录原模块/行为测试缺失及既有 Python/Poetry 锁实测。测试准备阶段计划曾残留复数实体，已在写测试前修为固定 D 的单数 order/product；前一准备证据保留，由[最终测试 Ready](evidence/s3-required-fields-content-test-ready-final-2026-12-11.json) 替代，不覆盖历史。

Ready 后编写37个行为测试，SHA-256 ac6093619a29f52a13cdcb66be0a0d0ad7a09bb04a11376373c03af299190fe6。独立审查逐读全部方法后才执行 Red。测试自建原生完整快照，按两实体固定业务集合、版本能力、全source与字段/时间阶段直接写期望；不导入旧规格模型、不通过 normalize 产出期望、不 mock 内部决定、不编造 nullable-extra 或 offset 转换能力。

预算期望经独立手算：ADR32仅计每行 value payload 树，9字段订单根1+9个键+9个值=19节点；加 x 键、list、None、int 共4为23节点；两个 alias 引用共享 dict 时，各自 a/b键、dict、n键、None 各4，因此为27节点。snapshot/member_ids/rows/occurrence封装不计入节点预算。文本预算只求原生 payload 键和值字符串长度之和，双行累计加倍；不调用被测函数得出期望。主代理一度提出封装也计费的疑点，按ADR澄清后未修改正确测试。

准备期两次 apply_patch 因换行转义被工具验证拒绝，未创建文件；改用明确 heredoc 写入。准备证据的 shell/JS 引号错误亦未执行测试或产生行为失败，均不称 Red。

## 实际缺失行为 Red

[新采集器](evidence/s3-required-fields-content-test-runner-2026-12-11.py) 先检查 AST、既有依赖、Python3.12及冻结 ADR/计划/测试 SHA，再执行现有环境的目标 unittest。真实结果为37项测试、37个缺模块/API断言失败、0 errors：find_spec 返回 None，全部命中明确 missing ADR34 API 断言，不是 import/依赖/装配错误。目标测试子进程退出1，证据采集器退出0表示失败性质和执行前后身份核对完成。

[Red raw](evidence/s3-required-fields-content-test-red-2026-12-11-target.txt) 原样保存；[Red metadata](evidence/s3-required-fields-content-test-red-2026-12-11.metadata.json) 保存精确UTC、命令、退出码、输出SHA、Ready身份、所有单元/规格测试、静态检查器、trace与非缓存源码执行前后SHA及精确源码集合，全部前后一致，目标模块执行前缺失。证据交主代理与独立审查核验后，再由主代理授权限定实现；本报告不自行跨过实现门禁。

## 验收边界

v1仅支持UTC/Z本地canonical适配；其他非空时区或语法/日历合法offset拒绝为政策不可用，未判其业务非法，未裁决offset/IANA一致性。声明任何额外字段均缺已实现政策，空source也不绕过配置/能力。所有业务字段None非法；未声明元数据None通过JSON扫描不等于已认证或具备语义政策。

真实来源根/分页、标准原件取得与受权适配、IANA/offset及额外字段政策、完整实体/归属元数据、当前信任、候选/见证/事件原子绑定、HTTP/MySQL/并发/崩溃/撤销、完整verify/complete/checkpoint、Agent/浏览器、商家 UAT、Docker新构建和生产验收继续 planned/not_run。业务UAT仍须授权业务负责人。


## 接续核验与限定实现后首次 Green

接续时重新逐读37项oracle，并将原Red metadata中的59项冻结输入逐一与当前文件比对，全一致；原输出SHA、37个明确missing API断言及模块缺失状态均匹配。见[接续Ready证据](evidence/s3-required-fields-content-test-continuation-ready-2026-12-11.json)。一次functions JavaScript引号语法错误未执行shell或测试，不计行为Red。

主代理完成实现授权后，开发仅新增 required_fields.py，SHA-256为 1688e95139e44277fa7df0d7cef75b625ff819ae49a6c730eb4f833a8b935929；独立使用既有 .venv/bin/python 运行冻结采集器 green。目标37/37、全部单元873/873通过；首次完整规格733项中6项失败，均为精确源码集合新增模块的库存守卫，未观察到行为oracle失败。失败涉及attempt-receipt-budget、durable-rejection-handoff、rejected-batch-stop、safety-incident、step-service-linkage、terminal-attempt-cleanup。原始输出完整保留，不修改冻结行为测试或旧历史manifest消除失败。

[目标raw](evidence/s3-required-fields-content-test-green-2026-12-11-target.txt)、[单元raw](evidence/s3-required-fields-content-test-green-2026-12-11-unit.txt)、[首次规格raw](evidence/s3-required-fields-content-test-green-2026-12-11-spec.txt)及[Green metadata](evidence/s3-required-fields-content-test-green-2026-12-11.metadata.json)记录UTC、命令、返回码、摘要及执行前后输入一致。采集器exit0仅表示证据捕获和输入稳定性检查完成，不代表首次规格通过。库存维护属主代理职责，完成后独立final回归另记；完整42条AC/trace、服务与生产验收状态不升级。


## 库存维护后最终独立回归

主代理保存首次6项库存失败后，限定维护6份guard及2份新增successor的传递摘要。独立再次执行原冻结采集器 final：目标37/37、单元873/873、完整规格733/733均通过，3个子进程全部exit0。见[最终目标](evidence/s3-required-fields-content-test-final-2026-12-11-target.txt)、[最终单元](evidence/s3-required-fields-content-test-final-2026-12-11-unit.txt)、[最终规格](evidence/s3-required-fields-content-test-final-2026-12-11-spec.txt)及[最终metadata](evidence/s3-required-fields-content-test-final-2026-12-11.metadata.json)。

独立读回60项最终输入及3份raw摘要，全与metadata一致，执行前后身份相同；冻结ADR、计划、37项行为测试和唯一新增模块SHA均仍匹配。原Red的59项输入到当前仅6份库存guard变化；原16份非缓存源码、trace、其余行为/规格测试及静态检查器均未改变。完整AC/trace不因局部873/733回归通过而升级；本报告不声称服务/来源/事务/Agent/浏览器、商家UAT、Docker新构建或生产验收已执行。
