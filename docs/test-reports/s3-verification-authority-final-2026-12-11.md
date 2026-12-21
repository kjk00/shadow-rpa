# S3.14 修正后独立测试记录

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。当前结论：**内容上下文静态模型缺口已修正，最终168个案例、新目标5/5、原目标16/16、全规格733/733通过；独立风险结论见[审查报告](../reviews/s3-verification-authority-2026-12-11.md)。**下文最初16/16、728/728、768/768是缺口修正前固定输入的历史快照，最终过程及身份见文末。

本报告由测试职责独立执行。最初运行未改输入；后继经主代理扩大写范围，测试职责先修改计划、增加fixture section与独立测试，保留原141例；开发职责限定修改原helper，业务源码不变。本报告不等于独立风险审查、业务批准、服务 Ready、业务 TDD 或生产验收。

修正前执行时检查 [ADR-0031](../adr/0031-verification-authority-and-witness-binding.md)、[计划](../test-plans/s3-verification-authority-v1.md)、[fixture](../test-fixtures/s3-verification-authority-v1.json)及[规格模型](../../tests/spec/test_verification_authority_spec.py)的当时身份。当时141个案例ID互异：历史86例、来源规则/producer/接纳授权修正35例、提交未知符号恢复20例。提交未知模型仅区分权威结论、原请求身份及当前门禁，不配置恢复循环、次数或总时限。

## 实际执行

执行窗口为 UTC 2026-12-11T04:08:48.132825+00:00 至 2026-12-11T04:08:50.059810+00:00。命令由仓库现有 `.venv/bin/python -B` 执行，无安装、网络请求或运行服务。

| 检查 | 命令 | 结果 | 原始输出 |
| --- | --- | --- | --- |
| S3.14目标 | `.venv/bin/python -B -m unittest discover -s tests/spec -p test_verification_authority_spec.py -v` | 16/16，exit 0 | [目标](evidence/s3-verification-authority-final-test-2026-12-11-target.txt) |
| 完整规格 | `.venv/bin/python -B -m unittest discover -s tests/spec -q` | 728/728，exit 0 | [全规格](evidence/s3-verification-authority-final-test-2026-12-11-full-spec.txt) |
| 既有单元 | `.venv/bin/python -B -m unittest discover -s tests/unit -q` | 768/768，exit 0 | [单元](evidence/s3-verification-authority-final-test-2026-12-11-unit.txt) |

本轮首次执行以上三项均通过，无失败或跳过；没有新增缺失业务行为测试，因此不称业务 Red/Green。单元通过证明当前已有纯层回归，不扩称 S3.14 可信来源、见证或真实事务的实现证据。

命令、每项UTC/退出码、原始输出SHA-256以及核心、全部src/tests Python文件和traceability输入前后身份见[执行metadata](evidence/s3-verification-authority-final-test-2026-12-11-metadata.json)；这些输入前后一致。捕获脚本见[runner](evidence/s3-verification-authority-final-test-2026-12-11-runner.py)。本报告在检查后落盘，不把报告文字追认为被测业务输入。

## 身份与状态核验

修正前执行时四核心SHA-256分别为：ADR `a8ba453ee0f8fe090396563515dc86274c044faec4e049a15f64b0166e3fe77f`；fixture `29b02c1ffe42e576abcad262fbe295db8329123d8acef07135b5285f96124f20`；测试 `dbd33204944ff28890bdf724a609807bf2362260d4f8957172ff3fa282e5966c`；计划 `7688b62d1d523d12bfda249740fc2781f46765493fbdc9c485e3c73815c8b771`。

修正前执行时读取并重算[此前提交未知修正final metadata](evidence/s3-verification-authority-unknown-recovery-2026-12-11-final.metadata.json)：四核心均与当时输入一致，其inputs/inputs_after稳定，目标、全规格、M0、Poetry及diff五份历史原始输出SHA全部匹配。该核验确认旧证据身份，没有把旧M0/Poetry/diff执行当成本轮重新运行；主代理可在文档最终整合后独立复验。

[追踪矩阵](../traceability.csv)42行仍全部 `status=planned`、`evidence=not_run`；fixture七个运行上下文仍全部 `planned/not_run`，包括真实来源根、实际字段策略、权限存储/撤销、wire、MySQL原子/唯一/并发、崩溃/提交未知及浏览器/商家UAT/生产。修正前执行时的合成141例与目标16个方法不替代这42条完整AC，也不将有限case数当作业务验收数量。

## 后续门禁

实际平台验证根和独立证据、完整实际内容/资源合同、真实字段值规则、权限/信任存储、HTTP请求规范化与恢复、物理唯一约束/锁/CAS/MySQL并发/崩溃、有限恢复预算、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建及生产验收仍须单独Ready与运行验证。当前仅能作M0逻辑规格核对收口的测试输入，最终范围和剩余风险由独立审查及主代理整合说明。

## 内容上下文缺口、实际失败与最终修正

开发和审查在上述通过后发现两个具体误接受：required_fields采用其他实体的field_policy仍pass，non_empty/required_fields未比较固定verify.source与实际input.slot；count仅比较verify/persist彼此相等，也可共同错指另一槽。测试先更新计划，再新增独立content_context_successor_cases与[后继规格测试](../../tests/spec/test_verification_content_context_spec.py)，不修改原141例。第一轮22例、4个方法对旧helper实际运行exit1，13个assertion failures、0 errors，均是误pass：8项实体政策wrong/empty/None/missing含空rows，4项non_empty/required_fields错/空引用，1项count双错同引用。两项count单方错引用原已拒绝，7个合法或None值边界保护原已通过。原始[失败输出](evidence/s3-verification-authority-final-test-2026-12-11-content-context-red.txt)及[失败metadata](evidence/s3-verification-authority-final-test-2026-12-11-content-context-red.metadata.json)保留。

随后固定最终27例，后5例补充职责正交保护：request/verify共同自选错槽而input不变、仅request错槽、缺admission、authority写授权撤销及root信任撤销。后5例加入时开发已修helper，未倒改helper制造第二次失败；因此只有前22例经历纠错前实际FAIL，最终27例不能一概称逐例Red。最终库存5方法、27例加旧141例合计168个唯一ID；没有库存断言维护失败。

开发仅修原content_outcome：verify.source与实际input.slot不一致返回fail，count保留与persist.source相等核验；required_fields在逐行循环前核验policy.get('entity')与固定request.entity的实体政策绑定，input本身无entity字段；不匹配为policy_unavailable，空rows也不能跳过。来源BINDING、当前授权及接纳信任仍由独立门核验；缺admission或仅request槽错绑可content pass/source denied，避免把数学内容与来源授信合并。全部既有expected保持不变，未改业务src或引入生产shape/API。

最终27例的首次运行实际为5/5 Green，当时证据路径误取red-expanded，发现开发并发修复先已完成后，将该执行改名为[green-initial输出](evidence/s3-verification-authority-final-test-2026-12-11-content-context-green-initial.txt)及[metadata](evidence/s3-verification-authority-final-test-2026-12-11-content-context-green-initial.metadata.json)，保留实际UTC、exit0、输入SHA及输出字节，没有将通过改写成失败。后续主代理授权独立Green和完整回归，实际执行如下；新目标因消息交错再次运行一次，无继续重复测试。

| 最终检查 | 结果 | 原始输出 |
| --- | --- | --- |
| 新内容上下文目标 | 5/5，exit0 | [目标](evidence/s3-verification-authority-final-test-2026-12-11-content-context-green-target.txt) |
| 原S3.14目标 | 16/16，exit0 | [原目标](evidence/s3-verification-authority-final-test-2026-12-11-content-context-green-prior-target.txt) |
| 完整规格 | 733/733，exit0 | [全规格](evidence/s3-verification-authority-final-test-2026-12-11-content-context-green-full-spec.txt) |

最终UTC窗口为2026-12-11T04:19:26.516448+00:00至04:19:28.055235+00:00，精确命令、退出码、原始输出SHA及五核心前后稳定身份见[最终metadata](evidence/s3-verification-authority-final-test-2026-12-11-content-context-green.metadata.json)。单元768/768为前述同一未改src快照，不重复执行或称本内容helper的业务验收。规格通过后核心已冻结交给独立审查，完整42条AC和7个实际运行上下文仍planned/not_run。

冻结五核心SHA-256：ADR `a8ba453ee0f8fe090396563515dc86274c044faec4e049a15f64b0166e3fe77f`；计划 `fed15fbfafa1d0655fa97bed27c19603229da8f1b78dfc643d3e1daa60920225`；fixture `1fbd0a21f326c0503b5024ab8ea5d7adf2523035fa91b1da71201f127fcedcfc`；原helper测试 `7d265dc8ac76f7e2ed3fc98d3ec23d1cfb49911276dc888ca786cd44c2021c30`；新测试 `305c4a358f1db0eb5edb5b885343b4199430d6f8c2acbd856113fab0efb0211c`。本次FAIL/Green只证明有限静态模型缺口纠正，不称业务TDD，也不由方法数量或case数量推导实际服务已实现。
