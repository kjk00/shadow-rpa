# S3.12 persist member coverage 独立审查

日期：2026-12-10。当前状态：S3.12 纯层实现与最终回归独立审查通过；目标24/24、全单元768/768、全规格700/700通过。最终 API 仅为 ADR-0029 指定模块，execution 包级导出已撤回。完整 AC/trace 继续 planned/not_run；下文早期审查与中间复核均为历史记录，最终裁定见文末。

审查范围：ADR-0029、冻结测试计划及 fixture；纯层目标为 `shadow_rpa.execution.persist_coverage.assess_persist_coverage`。ADR29 SHA-256：`b297b8c8cd3c30609ff5caecf3551a73ac05c4b2118f4681aea549a16b27c31f`；计划 SHA-256：`cb84f460cbd91893503bddfd05874c4672471d16423eb9fcaa9d84eecc20786c`；fixture SHA-256：`81ede1fc46404b7991832c68dcbfb2e7666e6926c852422d0651b62a23e9a197`。

## 历史：初审结论与 Ready 暂停

规格与计划的局部边界可行：caller 必须先建立同一权威快照、固定 persist 全集、完整 R 及实际 occurrence；纯函数只比较符号关系，不证明认证、租户、来源真实性、当前 trust、分页完整、完整 verify/complete、数据库原子性、外部 exactly-once 或业务正确。member_budget 是调用方本次有界快照引用策略，不是生产容量；其不保护调用方已分配内存的限制已在计划中明确，可接受。

此前发现的测试 oracle 阻断已修复：`fixture_case()` 现将 `member_budget_priority` 映射到双 persist 基线，并以 fixture 的 `member_budget=0` 调用 API。修正后测试 SHA-256 为 `3310fed3d315986f45820bf07745bff99a9296d2f845b1b6b65eb940c2379232`；`python3 -m py_compile tests/unit/test_persist_member_coverage.py` 已退出 0。测试现可在目标模块缺失时执行真实 API presence/behavior Red。

开发随后独立复核发现五处测试 oracle 与 ADR 冲突：两个输入与两个 receipt 引用须预算4；反转 persist 数组后输出应按反转后的 persist 顺序；缺第二步 receipt 应先在阶段6拒绝；非空伪零在预算足够时应为 COVERAGE_MISMATCH；全数字 UUID 的 upper() 不改变格式。初审未完整核算这些关系，是本次审查遗漏。测试方已修正五项，本审查已暂停先前 Ready，正在重新逐例核对；旧 Red 原始记录保留，不将当时未正确冻结的 oracle 当成有效业务验收。

package 导出测试超出 ADR 目标模块范围，须删除以保护旧 __init__；当前测试文件仍保留该测试，因此尚未重新 Ready。计划已有的有效1000 receipt边界、恶意键、阶段优先级和输入 occurrence 重复现已由测试表达，但删除越界测试后必须重新冻结 SHA，并重跑 Red。修正冻结后再裁定 Ready，不修改 ADR 迎合错误测试。42 条完整 AC/trace 继续 `planned/not_run`。

## 历史：初审证据

本审查未代替测试方执行 Red；授权命令为 `.venv/bin/python -B -m unittest tests.unit.test_persist_member_coverage -v`（按计划设置 `PYTHONDONTWRITEBYTECODE=1`），应保存原始 stdout/stderr、UTC、退出码与目标/保护路径哈希。既有路径保护基线见 `docs/test-reports/evidence/s3-persist-member-coverage-review-baseline.json`，其 SHA-256 为 `39b6a109df856159f41d5d3bce7621ea5b248ae17b0ebe6f79aa6685c1dcb627`。

## 历史：实现复核追加

日期：2026-12-10。状态：S3.12 纯层实现复核通过；完整规格回归的源码保护基线仍在集成中。

先前 Ready 记录所依据的旧测试版本存在五个 oracle 缺陷，因此其“旧测试已充分表达”结论不成立。本追加以修正后的测试身份作为实现前门禁：输入和 receipt 成员引用均计入预算；置换输入后的结果顺序跟随 persist 顺序；缺失某步全部 receipt 在成员阶段报覆盖不符；伪零预算足够时报告覆盖不符；UUID 大小写测试使用含字母的标识。修正测试亦补足恶意键/成员预扫描、完整形状阶段先于关系阶段、重复身份范围、上限边界、环拒绝和合法共享容器案例。保留前文作为历史记录，不把其旧 Ready 依据冒充为本轮冻结身份。

实现前冻结身份复核：ADR SHA-256 b297b8c8cd3c30609ff5caecf3551a73ac05c4b2118f4681aea549a16b27c31f；计划 SHA-256 cb84f460cbd91893503bddfd05874c4672471d16423eb9fcaa9d84eecc20786c；fixture SHA-256 81ede1fc46404b7991832c68dcbfb2e7666e6926c852422d0651b62a23e9a197；修正测试 SHA-256 d250725e12b0e4124328040ce030d9de6c9d8e14c73b4a5fbde0455cfcca3833。正式 Red 证据为 docs/test-reports/evidence/s3-persist-member-coverage-test-red-2026-12-10.txt 与同名 .metadata.json；metadata 标记 fixture 可读、unittest 可用、目标模块缺失，退出码 1。原始输出的25项失败均停在 API 缺失断言，构成真实目标缺失 Red，而非环境或业务断言错误。Red 的测试 SHA 与上述修正测试身份一致。

实现文件为 src/shadow_rpa/execution/persist_coverage.py，并由 src/shadow_rpa/execution/__init__.py 导出。独立逐项对照 ADR-0029：预算和顶层原生容器检查顺序正确；预算预扫描只遍历原生 dict 的 items()，只读取精确原生字符串 member_ids 键对应的原生 list 长度；完整 shape 校验先于身份和关系检查。身份重复按声明范围处理：persist step/origin、receipt 全局 ID、output step，以及每个 output 内 receipt_ids；跨 output 的错配由阶段7逐 persist 完整 R 比对拒绝。之后依次核对登记修订/信任代次/成员集合、receipt 来源绑定、分解计数、逐步 occurrence 并集及 outputs 集合/计数。成功结果是 frozen slots dataclass 与新建 tuple，不保留调用方容器；拒绝结果不附带部分覆盖或输入值。未发现实现超出子门禁成功语义或违反 ADR。

独立复跑 .venv/bin/python -B -m unittest tests.unit.test_persist_member_coverage -v：25/25 通过。通用 unittest discovery 未收集项目测试；当前环境未安装 pytest，因此本次独立复核只确认冻结目标套件。主代理报告全量单元 769/769；全 spec 初次运行 700 项中9项失败，源码保护 SHA 和精确源码集合需要接纳本轮新增纯层模块；测试角色正在精准更新相应基线。尚未获得基线更新后的全 spec 绿灯，不报告全量规格回归通过。真实来源/信任验证、鉴权与租户隔离、DB 事务和竞争、完整 verify/complete、Agent/浏览器、商家 UAT 和生产验收均不在本切片验收内，REQ-DATA-002、AC-DATA-002-01 及 trace 仍为 planned/not_run。

## 最终裁定

最终独立测试报告为 [S3.12 测试报告](../test-reports/s3-persist-member-coverage-2026-12-10.md)，SHA-256 ad1822345f3823e0bd191c456961f42a34f1c421460a01421cb7c59a1898cdfc。最终 spec/M0 元数据为 docs/test-reports/evidence/s3-persist-member-coverage-evidence-final-2026-12-10.metadata.json，SHA-256 ba8b1797a4eda5bd8a7b8d66472ba9859e833370917a03972cd0167855cd783d；逐项重算其 final_sha256 全部一致，05:13:51Z 后的 spec700/M0 均 exit0。七个 guard 原始身份与精确变动另见同主题 guard-original-proof JSON 和 guard-diff 文本：原始 SHA 均匹配预先基线，仅新增模块保护条目、successor 路径和必需计数，不删除测试方法或行为断言。

最终实现范围收窄为 ADR-0029 指定的模块 API，撤销超出该冻结 API 的 package 级导出要求。src/shadow_rpa/execution/__init__.py 已恢复实施前 SHA-256 27ed8f8d11d27f482746aa64ac632943e05b3e544d19edcea9bc337cb820dd11，唯一新增业务源码 src/shadow_rpa/execution/persist_coverage.py 的 SHA-256 为 51605bcf59e4cf96723f250217c237e875d4f29eebb3b5621e58af985cfba370。此前实现复核中的包导出表述与全规格待集成状态至此均为历史。

最终测试 SHA-256 为 fb44b92ac3d7a78d650af90b8f196cf41d6749f2e0ea3954423cca506918c3c9。独立核验保留的 frozen-red-test-source 文件 SHA-256 仍为 d250725e12b0e4124328040ce030d9de6c9d8e14c73b4a5fbde0455cfcca3833；从该25方法版本仅移除 test_public_package_exports_are_identical 后，其整个剩余 AST（包括 helpers、fixture 映射与所有断言）与最终文件完全相同。原始25项缺失 API Red 中的其余24方法因此为最终套件的真实实施前 Red 子集，未在实现后伪装目标缺失或重造 Red。具体证明见 docs/test-reports/evidence/s3-persist-member-coverage-red-subset-proof-2026-12-10.json 与 s3-persist-member-coverage-frozen-red-test-source-2026-12-10.py。

旧保护证据精确恢复：attempt receipt budget 历史 manifest SHA-256 为 4657638857d75341439dab39c2eb7a7ea4a159e8c3d7f0cf7c7f1f460a050a7b，与历史 s3-attempt-receipt-budget-review-audit03-metadata.txt 中身份一致；durable handoff 历史 manifest SHA-256 为 aadf49f15a4f6c05792610a1b12a7c1ee4b0a1d01f8466ddf8ea440358880ff5，与历史 s3-durable-rejection-handoff-test-final-identities-2026-12-09.json 一致。历史 manifest 不因本轮源码变化重写。

本轮 successor manifests（s3-persist-member-coverage-budget-successor-protected-inputs-2026-12-10.json、s3-persist-member-coverage-handoff-successor-protected-inputs-2026-12-10.json）与各自旧 manifest 的独立语义差异为：只新增 persist_coverage.py 的保护 SHA 和精确 src 清单成员，无删除；budget 清单仅另更新 rejected_batch_stop 与 durable_rejection_handoff 两个源码保护测试文件的 SHA，handoff 清单仅另更新 rejected_batch_stop 测试 SHA。这些测试变化用于保护新增模块和选用新 successor manifest，不修改旧 wire、fixture、生命周期及事务语义断言。其余严格保护与固定数量断言保留。

独立最终执行 .venv/bin/python -B -m unittest tests.unit.test_persist_member_coverage -v：24/24；unittest discover -s tests/unit -q：768/768；unittest discover -s tests/spec -q：700/700，均退出0。最终代码遵循七阶段、成员预算优先、严格原生值、逐 persist 精确 occurrence 集、空覆盖拒绝输出与不可变结果契约。未发现本纯层范围内尚待修复的问题。该裁定只授予局部实现通过；真实输入登记/来源与当前信任验证、认证/租户、数据库竞争和原子提交、HTTP/Agent、完整 verify/complete/检查点、UAT 与生产验收继续 planned/not_run，不宣称完整 AC-DATA-002-01 或其他42条 AC/trace 已通过。

