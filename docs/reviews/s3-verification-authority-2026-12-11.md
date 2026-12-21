# S3.14 验证权限与见证绑定独立审查

日期：2026-12-11。当前状态：**168案例后继有限静态规格独立审查通过**，最终身份、执行和边界见末节。以下141案例及其审查暂停状态保留为历史；不将历史通过冒称为新输入通过。本文不表示业务批准、完整AC通过、服务Ready或生产验收。

## 141案例历史轮（当前未复核执行来源）

下表及409项断言数字保留自既有文件。本轮仅确认对应六份raw存在，audit输出记载409项、全规格输出记载728项；未找到该历史轮final metadata，未重新执行其旧四核心身份门禁，不能据此新增命令/UTC/退出码来源真实性声明。当前168案例的独立执行与完整metadata另见末节。

主链为 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。审查输入为 [ADR-0031](../adr/0031-verification-authority-and-witness-binding.md)、[S3.14 计划](../test-plans/s3-verification-authority-v1.md)、[合成 fixture](../test-fixtures/s3-verification-authority-v1.json)、[规格测试](../../tests/spec/test_verification_authority_spec.py)、[原测试报告](../test-reports/s3-verification-authority-2026-12-10.md)及[最终测试报告](../test-reports/s3-verification-authority-final-2026-12-11.md)。未修改这些输入或业务源码；另对照 workflow、来源登记、persist 覆盖和 complete 约束。

初轮 86 个案例及中间 121 个案例的检查属于历史记录，不能单独作为本次最终通过依据。初轮审查暂停后，测试协作者补入 35 个绑定/成员案例和 20 个恢复案例，最终共 141 个唯一案例；旧输出保持原样。相关失败属于规格测试及模型维护证据，不是缺失业务行为的 TDD Red。

我独立核对来源类型和实体沿 request、controlled rule、lineage rule、admission lineage 一致，分页祖先一致；producer 的 attempt、definition 绑定请求，step 绑定固定规则和 config，source slot 绑定固定输出槽和请求接纳槽。新建或复用接纳要求当前 SourceRootPolicy 写状态及 ordinary gate；关闭根写权限不追溯撤销历史接纳，原 key 读取仍依赖当前身份和原归属。独立正向检查包括 create/reuse/conflict、根关闭后的旧 key 读取，以及成员/行顺序改变和相同行内容的不同 occurrence。

合成 `[occurrence, object-row]` 数据要求成员与行身份一一对应，拒绝重复成员、重复行 occurrence、成员缺失/错配、畸形 pair 和非对象行。该形状只是有限合成投影，生产 raw/标准 rows 的规范形状及不可变编码仍未定案。内容通过不能代替授权、来源资格或分页完整性；required_fields 仍使用明确标注的合成政策。候选、成功见证、唯一成功事件与步骤联动的完整批次边界，以及撤销和旧响应恢复的不同效果继续保留。

恢复审查覆盖 20 个有限符号案例：`unknown` 或单次 `not_found` 无独立证明时保持 indeterminate、不得启动新动作；先检查当前身份和原归属，并保持原 key、event 和 digest。权威 committed 只返回原响应；权威 uncommitted 仅在原请求及七项严格布尔 ordinary gates 全部成立时允许 retry_original。租约失效、stop 或缺 gate 拒绝 ordinary admission；请求变化冲突；矛盾证据保持不确定。未推定任何重试次数、时间预算或新 API 字段，也未实现真实数据库的未提交证明。

| 已执行检查 | 结果 |
| --- | --- |
| 独立模型审计，不导入测试 oracle 或业务实现 | 141 个唯一案例；235 项既有断言 + 118 项绑定/正向断言 + 56 项终轮断言 = 409，0 失败；50 项保护基线匹配 |
| S3.14 目标规格测试 | 16/16，通过 |
| 全部 tests/spec | 728/728，通过 |
| M0 静态合同扫描 | 0 失败、1 条预期 warning；最终 OK 数及原始输出见 metadata |
| Poetry lock 检查 | All set! |
| git diff --check | 通过，无输出；另检查新增审查文件格式 |

409 是有限模型比较、身份/绑定、案例库存和保护文件检查的断言数量，不能解释为 409 个业务测试。复核重算测试协作者最终 metadata 中全部五份输出 SHA-256，及其检查前后四项输入身份，均一致。该历史轮final metadata本轮未找到；以下raw只作已有历史输出保存，其命令/UTC/退出码来源未由当前复核。原始输出见[独立审计](../test-reports/evidence/s3-verification-authority-review-final-audit-2026-12-11.txt)、[目标测试](../test-reports/evidence/s3-verification-authority-review-final-target-2026-12-11.txt)、[全部规格](../test-reports/evidence/s3-verification-authority-review-final-full-spec-2026-12-11.txt)、[M0 历史轮](../test-reports/evidence/s3-verification-authority-review-final-m0-2026-12-11.txt)、[Poetry](../test-reports/evidence/s3-verification-authority-review-final-poetry-2026-12-11.txt)及[diff](../test-reports/evidence/s3-verification-authority-review-final-diff-2026-12-11.txt)。独立审计[脚本](../test-reports/evidence/s3-verification-authority-review-final-audit-2026-12-11.py)可重跑。

最终核心输入 SHA-256：

| 输入 | SHA-256 |
| --- | --- |
| ADR-0031 | a8ba453ee0f8fe090396563515dc86274c044faec4e049a15f64b0166e3fe77f |
| fixture | 29b02c1ffe42e576abcad262fbe295db8329123d8acef07135b5285f96124f20 |
| 计划 | 7688b62d1d523d12bfda249740fc2781f46765493fbdc9c485e3c73815c8b771 |
| 规格测试 | dbd33204944ff28890bdf724a609807bf2362260d4f8957172ff3fa282e5966c |

42 条完整 AC/trace 和 7 个运行上下文仍为 planned/not_run。authority、root、主体和证据信任均是本次模型的输入事实；没有验证真实控制面如何独立产生这些事实。真实来源根、实体字段规则、生产 canonical shape/编码、受限输入和资源合同、服务提交/恢复与有界重试合同仍需单独定案及 Ready 证据。完整 verify/complete、MySQL 原子提交/并发/崩溃恢复、认证和租户/资源归属、撤销时效、HTTP 映射/查询/保留、Agent/浏览器、商家 UAT、Docker 新构建及生产验收仍未完成。本文未将草案标为用户批准。

## 2026-12-11 内容上下文阻断及后继最终审查

最终收口前，开发只读复核提出两项模型缺口，审查代理独立复现：required_fields保持request/authority/source为product，仅把field_policy.entity改为order，仍得到eligible/admitted/pass；non_empty仅把verify.source从n.rows改为other.rows，也仍得到eligible/admitted/pass。前者违反ADR-0031 §3对应实体逐字段规则，后者未将固定verify引用绑定实际所读槽，均属于当前有限模型缺口。

两项probe均退出1，输入前后相同；见[原始输出](../test-reports/evidence/s3-verification-authority-final-review-2026-12-11-binding-probe.txt)、[probe脚本](../test-reports/evidence/s3-verification-authority-final-review-2026-12-11-binding-probe.py)及[命令/时间/身份](../test-reports/evidence/s3-verification-authority-final-review-2026-12-11-binding-probe.metadata.json)。probe导入被审查的测试模型是为了观察其现状，**不是独立oracle**；规范裁决依据为ADR。本时点最终审查曾暂停，未把141例历史通过扩称新输入通过；该失败不称业务Red。

测试协作者随后先补22项上下文反例/正例，实际运行旧helper得到13项assertion failures、0errors，再由开发限定修正；后5项正交保护在helper已修后加入，最终新增27例、累计168个唯一case ID。完整时序和保留失败见[测试报告](../test-reports/s3-verification-authority-final-2026-12-11.md)。ADR-0031保持原身份，无新增API、业务源码或生产政策。

修正把verify固定source与实际所读input.slot核对，count还核对persist.source；required_fields先核对field_policy.entity与声明实体，空行也不能跳过政策资格。仅改request.slot时，给定值的内容结论仍可pass，但权限和来源独立拒绝；同时自选request和verify槽时，实际读槽仍使内容核验拒绝。缺admission、authority写撤销或root信任撤销保留内容数学结论，由各自门禁阻断可用见证。合法None、空集及零receipt count正例保留，未将fixture pair形状升级为生产合同。

独立审计不导入目标测试oracle或业务实现，复用只读原86例及35例独审模型，独立重建20例提交未知和27例内容上下文裁决；另核对恢复门禁逐个缺失/false/非bool、12组proof/state组合、原身份优先与原请求不变，以及三check的内容/权限/来源正交关系。权威已提交原响应不要求恢复新执行普通门禁；未提交原请求重试须全部当前门禁，unknown或单次not_found本身不能证明未提交。

| 本轮独立执行 | 结果 |
| --- | --- |
| 168个fixture案例及审查专用组合 | 534项断言，0失败（原235、来源后继118、本轮181） |
| 新旧目标规格 | 21/21，通过（原16、新5） |
| 原保护基线 | 50项匹配；Agent协议按既有规则剥离已授权S3.14追加段再比较 |
| 五核心及复用审计输入 | 执行前后相同，与测试冻结身份一致 |

结果见[独立审计](../test-reports/evidence/s3-verification-authority-final-review-2026-12-11-audit.txt)、[目标测试](../test-reports/evidence/s3-verification-authority-final-review-2026-12-11-target.txt)、[审计脚本](../test-reports/evidence/s3-verification-authority-final-review-2026-12-11-audit.py)及[命令/UTC/退出码/输入输出SHA](../test-reports/evidence/s3-verification-authority-final-review-2026-12-11-metadata.json)。旧final审计脚本的四核心硬编码属于历史版本，本轮未修改或执行该过时身份门禁；改为复用仍适用的原独审/来源后继逻辑，并在新metadata记录其脚本和当前五核心身份，不覆盖旧证据。

最终五核心SHA-256：ADR `a8ba453ee0f8fe090396563515dc86274c044faec4e049a15f64b0166e3fe77f`；计划 `fed15fbfafa1d0655fa97bed27c19603229da8f1b78dfc643d3e1daa60920225`；fixture `1fbd0a21f326c0503b5024ab8ea5d7adf2523035fa91b1da71201f127fcedcfc`；原测试 `7d265dc8ac76f7e2ed3fc98d3ec23d1cfb49911276dc888ca786cd44c2021c30`；新测试 `305c4a358f1db0eb5edb5b885343b4199430d6f8c2acbd856113fab0efb0211c`。

结论仅为S3.14本轮有限静态规格收口，两项已发现局部阻断关闭。534项断言不是534项业务验收，符号证据/authority/根由输入提供，不能证明真实控制面已核验。精确内容API、不可变快照编码、真实实体/额外字段规则和资源预算、来源根与证据复核、唯一约束/锁/CAS/撤销竞争、HTTP/MySQL提交未知及有限自动恢复预算、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建和生产验收仍须后续Ready及真实执行；42条AC/trace与7项运行上下文保持planned/not_run，ADR拟定状态和业务批准状态不变。
