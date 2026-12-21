# S3.14 内容重算权限与见证绑定规格核对计划

日期：2026-12-10。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-WF-001/002、REQ-EXEC-001/003/004、REQ-TEN-001、REQ-AGT-001。依据 `docs/adr/0031-verification-authority-and-witness-binding.md`，本轮仅为 M0 内部逻辑规格，不新增业务实现、wire、依赖或生产资源。

## 新决策与核对范围

独立拆分三个问题：服务是否拥有重算权限、输入是否有独立来源接纳、实际内容是否满足 check。数学计算正确、Agent 签名、自报 trusted 或重算本身都不能建立来源真实性/分页完整性。SourceAdmission 是独立已提交的来源接纳记录；RecomputeAuthority 的可写权限不等于来源验证根。候选只有请求内 scratch，不持久；见证只有与 verify 唯一成功事件及普通事件批同事务提交后才能生效。

固定合成输入使用实际 rows、occurrence、receipt 原计数和映射集合。测试实际重算 non_empty 与 count/覆盖关系；required_fields 使用明确标记 synthetic_policy_not_real_entity_acceptance 的受控合成字段策略逐个实际值核对，仅证明政策版本分发/逐值核验机制，不证明真实 product 必填集合、金额/时间等实体规则通过，不凭通用非 null 规则引入新政策。额外字段没有受控政策时不猜规则。权限通过独立服务注册表与主体/租户/发布/适配器/check/实现版本/源槽及当前修订关联，不能由客户端传入某个 trusted 位获得许可。

覆盖来源与权限错绑、撤销/修订、实际内容和自报摘要不同、双向唯一绑定、候选未提交或拒批后不生效、两事务不可伪装原子、整批回滚、原 key 当前认证优先历史恢复。区分重算 authority 写授权撤销、来源输入信任撤销及见证证据信任撤销：前者阻新生成/绑定但保留既有事实，后两者阻依赖证据的新成功。仅关闭授权不能声称已处置不可信根/实现影响。

## 数据和实际执行

`docs/test-fixtures/s3-verification-authority-v1.json` 保存实际基础快照、显式单边变异及 expected；每例从 JSON 深复制基础数据再应用精确路径，不共享可变对象。来源生产者必须已有前序已提交成功记录；首次 normalize.succeeded 与 fields.succeeded 同批但无前序独立 SourceAdmission 不可绑定，现有 Schema 结构接受不等于此服务语义可接受。前置字段核对不依赖未来 persist/receipt/registration；登记适用后，旧见证沿固定槽反查当前登记信任，不能改写旧读集。`tests/spec/test_verification_authority_spec.py` 独立使用标准库做注册表关联、内容计算、读集比对和串行私有/提交状态推演，不导入新服务实现，不调用网络或执行工作流。符号 authority/source 根只供模型核对，不能把此类静态通过作为实际验证根已存在的证据。

当前86个有限案例：内容/权限/来源52、私有候选历史8、唯一绑定5、三类撤销7、重放4、后登记关联5、接纳操作5。接纳操作分支模型预设当前认证/原归属，完整认证优先由 replay_cases 另核对。bound_witness_evidence_revoked 只描述同一已绑定执行槽不得撤销后重签，不阻断无关槽。稳定合同后运行目标 unittest，再完整 tests/spec；记录少量 test 前缀原始证据、四核心 SHA、命令/时刻/退出码。仅静态规格，不编造业务 Red/Green，不把测试维护失败算缺失行为 Red。未授权不写 unit/src/旧 guard/历史证据；完整42条 AC/trace 保持 planned/not_run。

## 运行验收边界

来源根的实际独立性和平台真实性、完整分页、实体运行时完整验证器、见证签发防伪、认证/权限存储、真实事务/唯一索引/CAS/锁/并发/撤销时效、HTTP/幂等规范化/错误/查询/保留、提交未知/outbox/崩溃、Agent/浏览器/商家 UAT、Docker 新构建和生产验收均待后续 Ready/TDD，未由本轮静态核对完成。

## 2026-12-11 后继静态模型修正

保留上述2026-12-10的86项历史case ID及语义；新增独立successor_cases共35项，总计121个唯一case ID，目标方法由12增至15。新增范围：lineage_rule、controlled_source_rule、admission.lineage的source_kind/entity与固定request精确一致，分页祖先标志一致；producer两份相同副本仍须分别落在本attempt/definition与固定规则指定producer_step/producer_output_slot，不能仅互相比相等；新key接纳create/reuse须当前SourceRootPolicy写授权及scope/主体/修订合格，原已提交key仍只读历史响应。基线合成规则补充entity及明确producer步骤/输出槽映射，仅供该模型使用，不冻结wire/数据库/新API。

其中5项负向变异仅校验本fixture既有的[occurrence, object-row]编码：duplicate member、重复行occurrence、member与row不对应、畸形pair、非object row；输入与admission同时被改为同一坏值也拒绝来源接纳。数学non_empty仍可pass，不能据此授信。canonical raw/标准rows精确shape、不可变编码、值策略和资源预算仍依ADR-0031 §7未冻结，不将本fixture形状升级为生产合同。

先新增目标断言运行旧模型，保存初轮24条及扩大范围后32条assertion failures，均15方法、0 errors；之后只修静态模型检查，不称业务TDD。随后使用.venv/bin/python -B运行目标及完整规格。历史原始证据及2026-12-10四核心身份不覆盖；后继证据另存successor-2026-12-11前缀。

ADR-0031 §7要求的“提交未知”合成恢复检查本后继仍未完成，并非仅缺真实运行验收：当前fixture没有unknown/not_found/proven-uncommitted历史，不能据本目标通过声称覆盖未知提交恢复。原key已提交只读、当前认证、普通门禁的有限符号案例不填补该缺口；未知提交及其不换key/不新动作/仅有证明未提交和有效普通门禁才可原请求重试，须后续专门补齐合成检查，再做真实数据库/HTTP/有限恢复预算验收。

## 2026-12-11 §6/§7 提交未知符号恢复 successor

新增独立 submission_unknown_cases 20项，保留之前121个case ID与所有既有执行输出为历史记录，当前总计141个唯一案例。有限模型仅表达裁决结果，不含retry count、总时限、循环或服务API。覆盖 unknown 与单次 not_found 在没有权威结论时即使普通门禁当前也只能 indeterminate/no action；另有权威uncommitted proof、原key/event/digest一致且完整当前普通门禁全通过，才允许对原请求执行一次 retry_original；任一租约/stop/缺普通门禁失败即拒绝。authoritative committed 的同key精确请求仅在current auth和original owner下返回saved response；auth/owner不当前拒绝；换key/event/digest均冲突拒绝。unknown/not_found可由另行权威未提交证明和完整门禁收敛到同请求重试，单独 not_found 从不构成该证明。

先在fixture已增加新section而测试仍引用尚未实现的projection时实际执行目标，15个subtest均因缺少 submission_unknown_outcome helper 报NameError；这是开发中的静态模型接口未完成，不是业务Red/Green。其后模型实现并运行，发现旧case数断言预期15、实际19的维护性assertion failure，进一步增4例及期望20；专门复现并保留了“19 vs 15”原始输出，归类为静态case库存断言维护，不是业务TDD。最终完整目标16方法、全规格、M0、Poetry锁及差异检查均另在执行报告和metadata记数。

此有限核对未配置或推导恢复次数/总时限，也不等于HTTP/MySQL的提交未知运行验收；真实请求身份/响应原子持久化、权威not-found证明、CAS/锁/崩溃、有限自动恢复预算和超预算人工交接仍须Ready及真实验证。没有新增runtime_context，也不改变42条AC/trace planned/not_run。

## 2026-12-11 内容上下文 successor（待修正模型）

独立复核发现现有 content_outcome 未关联 required_fields 的实体政策与固定 verify.source。按 ADR-0031 §3 已有的“对应实体逐字段规则”和“固定D配置/前序引用”要求补充有限合成检查，不新增业务政策或生产API。保留原141个案例、原静态模型测试及其历史执行身份；新增 content_context_successor_cases，仍用独立patches/expected数据。新测试文件仅导入现有规格helper作为被测静态模型，不导入业务实现，新增负例须先实际运行并保留误接受FAIL，再由开发单独修helper。装配/import失败不计为有效失败。

覆盖实体政策为其他entity、空值、None或缺失entity时拒绝可用内容结论，即使实际rows为空也不能用空循环绕过政策资格；这些缺政策案例采用既有 policy_unavailable 结论。覆盖 non_empty/required_fields 的固定 verify.source 与已核验request/input/admission槽不一致，count中verify和persist同时指向同一个错误槽及仅一方错误，内容结论均 fail。来源/authority断言分别核验，来源通过不能替代内容上下文。新案例中错绑仅修改verify/persist引用，保留来源接纳槽及其证据一致，避免把来源拒绝冒充内容缺口。

内容的局部引用门只核验 verify.source == input.slot，count再核验persist.source；request/admission与input槽归属继续由既有source_outcome独立核验。仅request.slot错绑不强制content失败，缺admission但实际内容正确也可content pass/source_denied；不能将三门合并成通用trusted。另加request与verify引用共同自选错槽而实际input不变的负例，内容和来源分别拒绝，避免自选request掩盖实际读错槽。

正向保护包括三check原正确引用、正确entity的空rows required_fields、空rows count、明确合成nullable字段接受None及非nullable字段拒绝None，以及缺admission、仅request.slot错绑、authority写授权或root信任撤销时内容结论仍独立。字段政策仍是 synthetic_policy_not_real_entity_acceptance；不把fixture的[occurrence, object-row]结构、None规则或错误枚举升级为生产内容API。错误来源引用先作为内容fail；实体政策缺失/错配作为policy_unavailable，仅修静态模型可用候选资格，不授SourceAdmission、见证或执行权限。完整42条AC与7个运行上下文仍planned/not_run。新增section最终27例，与旧141例合计168个唯一ID。
