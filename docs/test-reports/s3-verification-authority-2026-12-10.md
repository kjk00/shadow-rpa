# S3.14 验证权限、来源接纳与绑定独立规格核对

日期：2026-12-10。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。结论：86个有限合成案例、目标12/12、完整规格724/724通过，均exit0。本轮为 M0 内部逻辑规格核对，不称业务 Red/Green、服务 Ready、可信根已配置或生产验收。

## 目标与固定计划

依据 [ADR-0031](../adr/0031-verification-authority-and-witness-binding.md) 和 [计划](../test-plans/s3-verification-authority-v1.md)，区分重算 authority 的当前写权限、独立来源接纳与实际内容计算。候选仅私有 scratch，见证/唯一成功事件/步骤/水位/响应/audit/outbox在普通完整批次同提交。独立stop/handoff不保存候选；写授权撤销、来源/根/实现证据信任撤销和bound见证信任撤销分别裁决。

[矩阵](../test-fixtures/s3-verification-authority-v1.json) 使用一份具体基础snapshot、独立服务authority/root注册表与精确单边patch：52个内容/权限/来源案例、8组私有候选历史、5个双向唯一绑定、7个三类撤销、4个原key恢复、5个后登记当前信任关联、5个接纳操作，共86例。每次JSON深复制后修改路径，避免共享别名。

测试实际读取rows、成员及receipt，重算non_empty、原计数分解、逐persist occurrence并集/不重复/精确覆盖、source_count与输出等式。权限由具体注册表与请求主体、tenant/account/job/attempt/fence、固定D/adapter/check/config/operation/实现版本关联核对。独立来源接纳还核对root主体/scope、固定受控断言集合、前序已提交producer事件、完整实际值/成员、分页祖先lineage与无截断异常；不使用Agent自报签名/count/hash建立权限或源信任。

required_fields仅使用明确标记 synthetic_policy_not_real_entity_acceptance 的合成字段策略，实际逐行检查版本/键/类型/值/nullable及额外字段缺策略拒绝。示例product只含external_id/title，不能声称覆盖真实product全部必填字段、金额/时间政策或完整实体验证；它证明政策分发和逐值机制的逻辑。实际实体标准rows规则/API仍未冻结。

前置fields可在无persist/receipt/registration时读取独立已接纳输出；未来登记适用后沿固定slot反查当前trust，旧见证不改读集。首次producer成功与fields成功同批但producer未有已提交记录时来源拒绝；Schema结构接受不等于该服务语义允许。接纳操作模型预设当前认证和原归属，认证优先由replay_cases联合核对。bound见证撤销的新bind拒绝只针对原已绑定执行槽禁止重签，不泛指其他槽。

## 实际执行及测试维护

首次目标自测10方法，9通过、1失败：跨section案例ID重名，65项仅63个唯一名称；添加section前缀后保留全部原语义。该失败是测试数据身份维护，不是缺失业务行为Red。预审后补齐当前producer显式committed标志/root验证主体、前序来源/分页lineage/后登记信任和接纳复用门禁；最终86例、12方法自测通过后冻结，不扩大至新业务API。

正式执行从UTC 2026-12-10T09:07:19开始。命令使用项目`.venv/bin/python -B`及PYTHONDONTWRITEBYTECODE=1。四核心SHA、完整命令/退出码与原始输出SHA见 `docs/test-reports/evidence/s3-verification-authority-test-2026-12-10-metadata.json`，执行前后输入一致。

| 已执行检查 | 结果 | 原始记录 |
| --- | --- | --- |
| 目标 unittest discover test_verification_authority_spec.py | 12/12，exit0 | `docs/test-reports/evidence/s3-verification-authority-test-2026-12-10-target.txt` |
| unittest discover tests/spec 全套 | 724/724，exit0 | `docs/test-reports/evidence/s3-verification-authority-test-2026-12-10-full-spec.txt` |
| git diff --check | exit0 | 本地只读检查；整合最终检查由主代理另记 |

冻结ADR SHA-256为a8ba453ee0f8fe090396563515dc86274c044faec4e049a15f64b0166e3fe77f；plan为7b4351dbdcb847207cce2f8cdbbd2b3a78868e773b04253d46996e9ad415798b；fixture为a599736e62743c1acf483882bb6ead30e67fd51aff2f30f52e094d0aacf42c2f；test为c001e399bc21c48b2c4124dcc8480dd3373b59167e3bf1707534c2065536e4b8。独立审查由review角色另记，主代理整合回归另记。

## 未完成运行验收

注册表/根/当前主体仅是合成模型，真实来源验证根、平台真实性/分页、策略配置与分发、实体实际规则、签发防伪、物理索引/唯一约束/锁/CAS/MySQL原子性与真实并发/撤销时效、HTTP/规范化/错误/查询/保留、提交未知/崩溃/outbox、完整verify/complete、Agent/浏览器/商家UAT、Docker新构建及生产验收均未由本轮运行。测试不证明真实数据库原子性或根的独立性。未修改src、unit、旧guard/历史证据、wire、依赖或基础设施；完整42条AC/trace仍planned/not_run。

## 2026-12-11 后继：静态模型绑定缺口修正

本节补充而不改写上述2026-12-10历史身份/结果。后继保留原86项case ID及其expected，新增35项successor_cases，总121项唯一ID，目标15方法；旧证据未覆盖。修正模型遗漏：来源lineage的source_kind/entity同时绑定固定request、lineage_rule、controlled_source_rule与admission.lineage，分页祖先标志一致；producer即使两份副本相等，也须精确绑定本attempt/definition、受控producer步骤/输出槽和request.slot；create及同槽reuse须当前SourceRootPolicy写授权、精确scope/主体/修订合格，原已提交key维持只读恢复。旧的root写授权关闭但保留历史admission案例继续通过。

其中5项使用既有fixture的[occurrence, object-row]合成编码，拒绝duplicate member、重复row occurrence、member/row异集、畸形pair、非object row；input及admission同时被改为同一坏值仍拒绝。数学non_empty可以pass，不能据此建立SourceAdmission。本项不冻结canonical raw/标准rows的生产shape、不可变编码或资源预算，不新增业务API。

先加目标断言、保留旧模型并实际运行：UTC 03:24:14初轮15方法，24条assertion failures、0 errors、exit1；UTC 03:25:58扩大范围后15方法，32条assertion failures、0 errors、exit1。二者是**静态测试模型缺检查的失败证据，不是业务TDD Red**，没有缺失业务src实现。初轮24项由lineage4、producer4及root授权16组成；扩大后另有受控规则2、分页祖先1及合成occurrence5项。最小模型修正后首次15/15通过；最终又增加显式121-ID守恒及数学pass/来源deny断言后执行下表。

| 执行 | 命令 | 结果 | 原始证据前缀后的文件 |
| --- | --- | --- | --- |
| 初轮模型失败 | .venv/bin/python -B -m unittest discover -s tests/spec -p test_verification_authority_spec.py -v | 15方法，failures=24/errors=0，exit1 | red.txt / red.metadata.json |
| 扩大模型失败 | 同上 | 15方法，failures=32/errors=0，exit1 | red-expanded.txt / red-expanded.metadata.json |
| 最终目标 | 同上 | 15/15，exit0 | final-target.txt |
| 最终全规格 | .venv/bin/python -B -m unittest discover -s tests/spec -q | 727/727，exit0 | final-full-spec.txt |
| 差异 | git diff --check | 无输出，exit0 | final-diff.txt |

证据共同前缀为docs/test-reports/evidence/s3-verification-authority-successor-2026-12-11-；最终完整命令、UTC、输入前后身份和原始输出摘要见该前缀final.metadata.json。最终执行窗口UTC 2026-12-11T03:30:56.780218+00:00至03:30:58.284586+00:00，四项输入前后一致。初轮red输出SHA为8f5c190b52f64feac98808a3a15940df40672415419adaa8fb2ac60608db7d91，扩大red输出为0550dc30ef1d87522ea5553de94f5e54386425085f9432f8dd9a80fff41c2e9f，最终目标输出为24cbcb9445b833f91ac8f55cc640a49e79aa05d0732dc5c4ff186a6301ea52b6，全规格输出为4d05f70e319d8b0bc1aef79299f9c93ee18ef9c181a19dbe3978e46445a962d3。

最终四核心SHA-256：ADR31保持a8ba453ee0f8fe090396563515dc86274c044faec4e049a15f64b0166e3fe77f；fixture为081c46943cc5c13d9ea919badfa99b7382a8abd4d241d99c52bd5701a101589d；test为a10f75991bb09dede2539d03a96ca198482848677f0dc8440ad0e7d72820f564；plan为dee6caf086964ff5486acaa8f5dcb52b508b233a5236c3ac6ed0a33a41068015。报告追加本节发生在该执行之后，未改这四项输入。

ADR-0031 §7的提交未知**合成恢复覆盖仍未完成**：本fixture未建unknown/not_found/proven-uncommitted历史，目标绿不表示已检查未知提交恢复，不能只将其表述成缺真实运行。后续须专门补齐不换key/不新动作、未知或一次not_found不放行、仅证明未提交及完整普通门禁有效才可原请求重试的合成核对，再另做有限预算/真实HTTP/MySQL/崩溃验收。完整42条AC/trace和7项运行上下文继续planned/not_run；本后继未改ADR31/src/unit/wire/依赖或旧证据。

### 2026-12-11 后继：§6/§7 提交未知恢复符号核对

上段是本后继执行前的状态；现新增20个独立 submission_unknown_cases，保留此前121个case ID及既有成功/失败原始输出，当前共141个唯一fixture案例。15个初版恢复案例后增加3个 committed 状态下的key/event/digest冲突及1个互相矛盾的committed/uncommitted证据案例，故最终恢复案例为20。

符号结果覆盖：unknown和单次not_found、即使普通门禁当前也不能据此开展新动作/换key；同key/event/digest的authoritative committed只在current auth及original owner下恢复saved response；current auth/owner缺失或请求身份变化拒绝；authoritative uncommitted证明加原请求身份及全部七个明确当前普通门禁才可对原请求作一次retry_original裁决；租约过期、stop/cancel/risk、缺普通门禁、不同key/event/digest以及互相矛盾状态均拒绝或保持indeterminate。unknown/not_found观察可以被另行独立权威的未提交证明收敛，但单独not_found永远不充当该证明。Fixture不含retry次数、循环、总时限或API字段，不推导恢复预算。

测试使用 submission_unknown_outcome 纯投影，仅证明有限合成裁决表内部关系，不证明谁能提供权威未提交证明或真实提交状态。case section落盘后、helper尚未添加时，目标运行中15个subtest因helper缺失出现NameError；这是静态模型装配过程记录，不是业务Red。随后扩写的目标断言先期因固定总数断言期望15而实际19失败1项；该事件刻意重现并单独保存为库存断言维护证据，归类为测试数据计数维护，不是行为Red。更新到20例后当前模型通过。

| 最终检查 | 命令 | 结果 | 原始输出 |
| --- | --- | --- | --- |
| S3.14 successor目标 | .venv/bin/python -B -m unittest discover -s tests/spec -p test_verification_authority_spec.py -v | 16/16，exit0 | evidence/s3-verification-authority-unknown-recovery-2026-12-11-final-target.txt |
| 全规格 | .venv/bin/python -B -m unittest discover -s tests/spec -q | 728/728，exit0 | evidence/s3-verification-authority-unknown-recovery-2026-12-11-final-full-spec.txt |
| M0静态 | .venv/bin/python -B tools/check_m0.py | 142 OK，1预期warning，0失败 | evidence/s3-verification-authority-unknown-recovery-2026-12-11-final-m0.txt |
| 依赖锁 | /Users/jj/.local/bin/poetry check --lock | All set!，exit0 | evidence/s3-verification-authority-unknown-recovery-2026-12-11-final-poetry.txt |
| 差异空白 | git diff --check | 无输出，exit0 | evidence/s3-verification-authority-unknown-recovery-2026-12-11-final-diff.txt |

完整UTC、命令、退出码、原始输出SHA及输入前后身份见 evidence/s3-verification-authority-unknown-recovery-2026-12-11-final.metadata.json。五项输入前后一致，最终SHA-256：ADR31 a8ba453ee0f8fe090396563515dc86274c044faec4e049a15f64b0166e3fe77f；fixture 29b02c1ffe42e576abcad262fbe295db8329123d8acef07135b5285f96124f20；test dbd33204944ff28890bdf724a609807bf2362260d4f8957172ff3fa282e5966c；plan 7688b62d1d523d12bfda249740fc2781f46765493fbdc9c485e3c73815c8b771。
