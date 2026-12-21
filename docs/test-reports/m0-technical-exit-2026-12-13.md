# M0 技术退出整合报告（2026-12-13）

状态：整合候选，独立迁移后复跑/最终评审完成前不作最终退出签核。关联 ADR-0043、ADR-0044；REQ-WF-001 / AC-WF-001-00 / T-WF-001-00，REQ-EXEC-001 / AC-EXEC-001-00 / T-EXEC-001-00，REQ-OPS-001 / AC-OPS-001-00 / T-OPS-001-00。

2026-12-14 续核：本报告保留2026-12-13的迁移过程和候选记录；本日整合复核按 ADR-0044 第5节执行。最终工程决定记录于末节，业务规格仍为草案。

2026-12-15 最终状态：主代理已完成本轮限定范围的 M0 工程技术签核，决定与收尾检查见末节“2026-12-15 主代理最终工程签核”；此前“整合候选”及待签核表述保留为 2026-12-13/14 过程记录。

## 范围与结论边界

本报告只覆盖 M0 的三个静态技术验收项、精确追踪迁移与 M0 技术阶段门禁。M0 规格仍是业务确认前的草案。报告不代表业务批准、责任人已任命、真实平台授权、M1 整体 Ready、商家 UAT、生产容量或生产放行。

三个 AC 的专用静态测试及上一轮人工语义复核支持以下有限技术结论：追踪关系闭合并明确未执行的后续测试；任务、步骤与 attempt 状态及取消/未知结果/恢复语义在规定文档中一致；容量、长稳与恢复数值保留 proposed 状态及责任人/冻结阶段，不被描述成生产达标。静态关键词检查不替代自然语言语义评审，也不证明浏览器、数据库、权限或业务行为已实现。

## 追踪迁移

迁移前 CSV 基线 SHA-256 为 de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c。完整字节只改变前三个 M0 数据行的 status/evidence：planned,not_run 更新为 passed,docs/test-reports/m0-technical-exit-2026-12-13.md。其余七列、行序、表头、换行以及另外39行均保持基线字节。受限 helper 只接受固定基线与唯一迁移结果，任意其他内容均拒绝；旧规格保护按精确 helper 反向恢复原始视图后继续核验历史摘要和全表 planned 断言。

迁移测试先于 helper/迁移执行。原始 Red 输出记录唯一当前字节不匹配：三行仍为 planned/not_run；不存在导入、依赖或解析错误。[迁移前输出](evidence/m0-trace-migration-test-red-2026-12-13.txt)及[命令/输入摘要](evidence/m0-trace-migration-test-red-2026-12-13.json)保留。补充的退出报告存在性测试也先观察到预期 Red，原因是追踪表引用路径但报告尚未创建；此报告现已创建，迁移后检查须验证存在并逐行绑定。

## 实际检查

项目虚拟环境 Python 为 3.12.15；系统 Python 为 3.15.0。无需安装依赖，迁移后整合与独立复跑记录在[迁移测试报告](m0-trace-migration-2026-12-13.md)、[独立评审](../reviews/m0-technical-exit-2026-12-13.md)和本报告链接的证据文件中。

预期执行范围包含：迁移专测、三项原 M0 专用测试、完整规格与单元回归、M0 静态扫描、旧身份反向归一化、39 行与原基线逐字核对、whitespace 和相对链接检查。每项须分别记录真实命令、UTC、exit code 和输入身份；没有完成的项目保留未执行状态。业务 TDD 不适用，本轮没有新增业务行为。

## 剩余门禁与下一阶段

M1 首个受控浏览器边界计划见[计划文件](../test-plans/m1-controlled-browser-boundary-v1.md)，固定测试 fixture 为 controlled-orders-v1。目前真实 Chromium 版本/来源、启动导航、出口隔离及 worker/socket 等通道的网络阻断还未实测，因此首个 M1 切片未 Ready。只有按计划冻结接口与故障合同并完成环境实测后，才能编写并执行行为 Red/Green；不以 mock 代替。

追踪矩阵另有39个完整业务 AC 保持 planned/not_run；36个后续计划测试路径文件尚未建立。M1、M2、M3、M4 的建议工期及未计入的外部依赖等待见[项目进度与估时](../project-status-and-estimates-2026-12-13.md)。这些区间是拟议工程估算，不是业务或生产交付承诺。

## 最终签核记录

独立评审与整合检查完成后，由主代理在此补充技术退出最终决定、评审证据、实际命令/退出码和未执行事项。本段未补齐前，状态仍为整合候选。

### 2026-12-14 实际复核

独立测试角色于 UTC 2026-12-14T03:03:57.602965+00:00 至 03:04:00.966499+00:00 使用已有项目虚拟环境执行以下命令，均 exit 0。命令、起止 UTC、输出摘要与输入身份保存在[本日首次复核原始证据](evidence/m0-final-testing-2026-12-14-initial-results.json)；这些计数对应此次执行时点，不是今后固定阈值。

| 检查 | 实际命令 | 结果 |
| --- | --- | --- |
| 唯一三行迁移 | `.venv/bin/python -B -m unittest discover -s tests/spec -p test_m0_trace_migration.py -q` | 5/5 |
| REQ-WF-001 / AC-WF-001-00 | `.venv/bin/python -B -m unittest discover -s tests/spec -p test_traceability_contract.py -q` | 6/6 |
| REQ-EXEC-001 / AC-EXEC-001-00 | `.venv/bin/python -B -m unittest discover -s tests/spec -p test_state_spec_consistency.py -q` | 6/6 |
| REQ-OPS-001 / AC-OPS-001-00 | `.venv/bin/python -B -m unittest discover -s tests/spec -p test_proposed_operating_targets.py -q` | 6/6 |
| 全规格 | `.venv/bin/python -B -m unittest discover -s tests/spec -q` | 764/764 |
| 全单元 | `.venv/bin/python -B -m unittest discover -s tests/unit -q` | 974/974 |
| 文档/契约/追踪静态扫描 | `.venv/bin/python -B tools/check_m0.py` | 295 OK、1条预期warning、0 failure |
| 空白检查 | `git diff --check` | exit 0 |

独立逐字检查确认当前 CSV SHA-256 为 b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629，逆向恢复后与原始基线 de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c 相同。变更仅为三行六个单元格，其余39行不变。warning 为36条未来计划测试路径尚未建立，没有将这些测试计为通过。

三个 AC 的人工语义边界沿用[基线独审](../reviews/m0-baseline-acceptance-2026-12-13.md)与[迁移独审](../reviews/m0-technical-exit-2026-12-13.md)：需求/DSL/追踪闭合，取消与未知结果等状态语义保持限制，运维数值及角色任命仍按 proposed/未决记录。本日由独立审查角色再次核对迁移和最终入口，不以机器关键词检查代签自然语言语义。

### 未执行与最终决定门禁

本日仅维护工程文档和新增复核证据，没有新增业务行为，未执行新的业务 Red/Green，也不补称业务 TDD。真实 Chromium、网络隔离、MySQL事务、真实商家/UAT、容量/长稳/灾备及生产发布验收仍未执行；具体责任与冻结时点沿用章程和下一切片计划。

最终文档复核、独立审查与主代理整合决定待补录；当前仍为整合候选。

### 2026-12-14 文档复核与历史注释纠正

独立测试角色于 UTC 03:10:00.933752 至 03:10:03.606441 再次执行迁移专项5/5、三个 M0 专项各6/6、完整规格764/764，均 exit 0；文档静态扫描297 OK、1条预期warning、0 failure，`git diff --check` exit 0。具体命令、输出和输入身份见[本日独立验证记录](m0-final-verification-2026-12-14.md)及[最终复核 metadata](evidence/m0-final-testing-2026-12-14-final-results.json)。初始到最终的106项保护输入一致，覆盖代码、测试、契约、依赖锁、trace及29项保护证据；单元974/974为本日首次实际执行结果，本次没有重复运行或改记为第二次通过。

本日独立审查发现 budget v3 successor 清单中 durable_rejection_handoff 的 `modified_sha256[].after` 审计注释写为 feea44c1f3a233f9a1d2d01265c9a9ec45c6c7dd823ea994c72b0536d05fc003，而实际字节与执行保护表 `sha256` 中的正确身份均为 e56c7c20ec8949f527b32f4a894ba31e325ede840fb46dc7f6b17f0105288edf。旧清单不改写；[独立纠正记录](evidence/m0-final-review-2026-12-14-manifest-correction.md)补录旧值、实际值及保护仍有效的理由。前序身份、56/42项保护输入、源码库存及23份旧测试的逐字逆构均核对通过，378个越界单元格变异被拒绝。该说明字段错误如实保留，不代表可任意忽略实际保护表或扩展迁移范围。

### 2026-12-15 主代理最终工程签核

依据 [ADR-0044](../adr/0044-m0-trace-migration-and-technical-exit.md) 第5节，在以下条件均已满足后作出本轮最终整合决定：

- 独立测试角色[2026-12-14 最终验证报告](m0-final-verification-2026-12-14.md)及 initial/final metadata：迁移专项5/5、三个原 M0 专项各6/6、完整规格764/764、单元974/974、静态扫描297 OK/1预期warning/0失败、`git diff --check` exit 0；106项保护输入在两轮采样端点一致；当前 trace SHA-256 为 `b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629`，逆向恢复逐字等于基线 `de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c`，仅三行六个单元格变化。
- 独立审查角色[2026-12-14 最终整合独立审查](../reviews/m0-final-integration-2026-12-14.md)：无剩余审查阻断，建议主代理完成本轮限定范围的 M0 工程技术签核；[历史注释纠正记录](evidence/m0-final-review-2026-12-14-manifest-correction.md)不构成签核阻断。
- 主代理逐项核对 [ADR-0043](../adr/0043-m0-baseline-acceptance-and-m1-entry.md) 第4节、[ADR-0044](../adr/0044-m0-trace-migration-and-technical-exit.md) 第5节、[M0 审查入口](../m0-review.md)、[验收规范](../07-test-and-acceptance.md)、[路线](../08-delivery-roadmap.md)、[进度入口](../project-status-and-estimates-2026-12-13.md) 与[追踪矩阵](../traceability.csv)，并完成文档定稿后的收尾检查（见下节）。

**最终决定：本轮限定范围的 M0 工程技术签核通过（M0 技术退出，进入 M1 首个切片准备）。**

决定范围与限制：

1. 仅覆盖 REQ-WF-001 / AC-WF-001-00 / T-WF-001-00、REQ-EXEC-001 / AC-EXEC-001-00 / T-EXEC-001-00、REQ-OPS-001 / AC-OPS-001-00 / T-OPS-001-00 三个静态验收、精确三行追踪迁移与 M0 技术阶段门禁；三项 evidence 继续指向本报告。
2. 需求规范仍是待业务确认的草案；本签核不构成业务批准、不任命业务/运维/数据治理责任人、不改变 proposed 目标数值，也不代表真实平台授权、商家 UAT、容量/长稳/灾备或生产放行。
3. 仓库当前 M0 配置保留；M1 仅为下一切片准备，不授权 M1 实现、不宣称 M1 Ready 或整体完成。完整业务 AC 仍为39项 planned/not_run，36条未来计划测试路径尚未建立。
4. 本签核未新增业务行为或业务测试，不补称业务 TDD。真实 Chromium/网络隔离、MySQL/Redis、真实来源、商家 UAT 与生产验收均未执行；2026-12-15 的 M1 首切片环境就绪探测见[M1 环境探测报告](m1-browser-environment-readiness-2026-12-15.md)，结论仍为 blocked/not Ready。

### 2026-12-15 签核收尾检查

文档定稿后实际执行 `.venv/bin/python -B docs/test-reports/evidence/m0-signoff-2026-12-15-runner.py`，exit 0。UTC 时间窗 **2026-12-15T02:59:20.879270+00:00 至 02:59:28.979245+00:00**；工作目录 `/Users/jj/ai-project/lunwenxiugai/shadow-rpa`，项目 Python 3.12.15，macOS 15.7.7 arm64；未安装依赖。

[采集脚本](evidence/m0-signoff-2026-12-15-runner.py)与[结果 metadata](evidence/m0-signoff-2026-12-15-results.json)（SHA-256 `8b075605be73194b4f6bd27178194f41953330d7632768e4cfb6dd94721053e6`）保存精确命令、UTC、退出码、输出摘要与执行前后输入身份。下表每条命令 exit 0：

| 实际命令 | UTC 开始—结束 | 实测结果 | 原始输出 |
| --- | --- | --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_m0_trace_migration.py -q` | 02:59:21.310987—02:59:21.973368 | 5/5，OK | [migration](evidence/m0-signoff-2026-12-15-migration.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_traceability_contract.py -q` | 02:59:21.975836—02:59:22.108189 | 6/6，OK | [WF](evidence/m0-signoff-2026-12-15-wf.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_state_spec_consistency.py -q` | 02:59:22.110568—02:59:22.188486 | 6/6，OK | [EXEC](evidence/m0-signoff-2026-12-15-exec.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_proposed_operating_targets.py -q` | 02:59:22.190605—02:59:22.319958 | 6/6，OK | [OPS](evidence/m0-signoff-2026-12-15-ops.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -q` | 02:59:22.322325—02:59:26.884635 | 764/764，OK | [spec](evidence/m0-signoff-2026-12-15-spec.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/unit -q` | 02:59:26.887298—02:59:27.556243 | 974/974，OK | [unit](evidence/m0-signoff-2026-12-15-unit.txt) |
| `.venv/bin/python -B tools/check_m0.py` | 02:59:27.558784—02:59:28.430365 | 301 OK / 1 warning / 0 failures；1487 个相对链接存在 | [M0](evidence/m0-signoff-2026-12-15-m0.txt) |
| `git diff --check` | 02:59:28.433234—02:59:28.476226 | 无输出，exit 0 | [whitespace](evidence/m0-signoff-2026-12-15-whitespace.txt) |

唯一 warning 仍为36条未来计划测试路径尚未建立，不是测试失败。301 是 results.json 创建前的静态扫描快照；该 JSON 落盘后主代理再次执行 `tools/check_m0.py` 为 302 OK / 1 warning / 0 failures，并复跑完整规格 764/764 通过、`git diff --check` exit 0；本段追加后最终静态扫描仍为 302 OK / 1 warning / 0 failures，1499 个相对链接存在。静态计数随证据文件增加，不是固定目标或业务完成度。

执行前后输入身份一致（`changed_inputs=[]`），77项保护输入（src、tests、tools、docs/contracts、AGENTS.md、pyproject.toml、poetry.lock、trace 及迁移前 fixture）均无变化（`protected_changes=[]`）。独立逐字节核对 trace：当前 SHA-256 仍为 `b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629`，仅三行六个单元格变化，其余39行业务行原字节不变，逆向恢复与固定基线 `de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c` 逐字相同。本段追加前退出报告 SHA-256 为 `f740e97e276d18fbd291a0ceb2b412aba2b09a82d1a46171e31d6183c2fa0c02`。

本轮只维护签核与状态文档并新增证据，没有新增业务行为、业务测试、依赖或基础设施，不补称 TDD。真实 Playwright/Chromium 启动与网络隔离、MySQL/Redis、真实来源、商家 UAT、容量/长稳/灾备与生产发布验收均未执行；M1 首切片环境就绪探测另见[M1 环境探测报告](m1-browser-environment-readiness-2026-12-15.md)，结论 blocked/not Ready。三项 M0 passed 不升级任何业务 AC 或 M1 整体状态。
