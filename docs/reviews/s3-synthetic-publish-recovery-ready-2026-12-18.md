# S3.25 后继 publish/recover 最小切片独立规格 Ready 审查（2026-12-18）

## 1. 角色与边界

角色：独立规格审查（SDD/TDD 门禁）。范围：REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。按 AGENTS.md 保持 M0 规格优先约束。

本报告只审查 ADR-0055 与 `s3-synthetic-publish-recovery-v1.md` 的技术规格、状态语义与行为矩阵，并与上游合同逐项核对。**不修改** ADR、测试计划、源码、测试或任何证据；**不代表业务批准，不构成完整 42 条 AC/trace 通过、真实平台就绪、事务验收、商家 UAT 或生产验收**。全文所有"Ready"仅指"限定技术规格 Ready"。

## 2. 审查输入与初稿哈希

| 输入 | 路径 | 初稿 SHA-256（已独立复核一致） |
| --- | --- | --- |
| ADR-0055 初稿 | `docs/adr/0055-synthetic-publish-recovery-minimal-slice.md` | `b7b9f14ad553189bc5962c91a805abbc021b887a883e0ff38bc1973e24abf582` |
| 测试计划初稿 | `docs/test-plans/s3-synthetic-publish-recovery-v1.md` | `2e726c419722ff72125cbddc648aa90c44b44210b6c23b3ddfbcb886f879dd2c` |

逐读并核对的上游合同：ADR-0040（§1–§8，重点 §2/§4/§6/§7/§8）、ADR-0038（§3.1/§3.2/§4/§5，发布/复用/冲突/恢复语义）、ADR-0039、ADR-0041、ADR-0042、ADR-0054；`s3-synthetic-source-runtime-v1.md` 的 RT-23–RT-28（第 39–44 行）；既有先例 `docs/reviews/s3-synthetic-reader-minimal-ready-2026-12-18.md`；当前 `src/shadow_rpa/execution/synthetic_source.py`（1465 行）的公开接口、`_PROBE_STAGES`、`_OperationDecision`/`_ReadDecision` 与 disabled `publish`/`recover_original`。

实现边界只读核对结论（用于判断规格相容性，不构成实现审查）：工厂 `create_synthetic_runtime(*, catalog_root, package_root, control, clock, probe, policy, **kwargs)`、runtime 方法 `read/publish/recover_original/close` 与 ADR-0055 §1 描述一致；`_OperationDecision` 为 frozen/slots/身份 eq-hash、repr/str 仅 state/passed/error_code、`can_retry_original` 恒 False、无 `copy_rows`；probe stage 已含全部 20 个冻结 stage（含 package/catalog before/after publish、before_response、recovery_before_lookup、cleanup_before_remove）；disabled `publish()` = `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`，disabled `recover_original()` = `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`（源码 1023–1029 行，与 ADR-0054 先例 B1 修订一致）。`synthetic_source.py` 当前 SHA-256 `73d0bc7c...ec618` 与 v13 两份 successor 保护清单登记值一致。规格未要求超出该边界之外的公开面，相容。

## 3. 逐项核对结论（审查目标 1–6）

| 目标 | 核对结论 |
| --- | --- |
| 1 冻结范围与不越界 | ADR-0055 头部与 §1 明确只冻结 RT-23–RT-28；显式声明不修改上游语义、不代表业务批准，完整 42 条 AC/trace、真实来源 D1–D8、服务事务、商家 UAT、生产验收保持 planned/not_run。测试计划头部同口径。无越界升级。符合。 |
| 2 状态语义与 RT-29 保护 | §3/§4/§5 对 `published/reused/conflict/rejected/unknown/not_committed/committed_same` 的 passed/error_code/can_retry_original 与 ADR-0040 §6/§7 逐字一致（含 `not_committed` = passed False / SOURCE_UNAVAILABLE / 条件性 can_retry True；`committed_same` = True/None/False 且不返回 rows、不授 read scope）。§1/§2.1 与计划 §1 明确 reader 既有 fixture 仍由独立发布器发布，被测 publish 不得替代或污染；RT-29 保持回归。未见偷改。符合。 |
| 3 首错/八码/类型/hook/t0/计费/恢复自洽 | §2.2–§2.5、§3、§4 与 ADR-0040 §4/§3/§7 一致：固定 8 wire code 不造第九码、控制输入固定 `ValueError("INVALID_SYNTHETIC_CONTROL_INPUT")`、精确原生类型与未知对象不触发 hook、write_bytes 与 max_io_bytes 分离不互抵、恢复次数/累计时限/原 publish t0 自洽（见 N1 澄清建议）。符合。 |
| 4 双生效点/no-replace/同活门/防 ABA/复用冲突/orphan/响应丢失 | §2.1、§2.4、§3 与 ADR-0038 §3.2、ADR-0040 §7/§8 一致：package orphan → catalog 可见两生效点、两种 no-replace 原子原语、同活 runtime/同 control 门、防 ABA（撤销再恢复 SNAPSHOT_CHANGED）、目标已存在只读核对复用/冲突、orphan 不修补、效果未知/响应丢失一律 unknown 不自动判未提交。符合。 |
| 5 测试矩阵/oracle/Red/保护与证据 | P01–P28 与 RT-23–RT-28 一一覆盖并附独立 oracle；§1 明确不从被测 decision/目录状态/reader 输出反推 oracle；§3.1 明确 Red 须为缺失的 publish/recover 行为/ledger/状态语义，非 import、装配或依赖故障；§3.2 证据规则与 §2.6/§3.3 的 successor v14 保护清单明确。符合（见 N2/N3/N4 澄清建议）。 |
| 6 B/R/N 发现 | 无阻断（B=0）、无需修订（R=0）；4 项观察（N1–N4），均为澄清/强化性质，不改变任何状态语义或行为矩阵。详见第 4 节。 |

## 4. 逐项发现表（ID / 级别 / 问题 / 处置）

| ID | 级别 | 问题 | 处置 |
| --- | --- | --- | --- |
| N1 | 观察 | ADR-0055 §2.2 首错次序写"入口先取 t0"，但 §4 明确 recover 沿用**原 publish t0** 而非新取 t0。两段并列时，实现者可能误把 §2.2 的 t0 也套到 recover 入口。 | 非阻断：§4 已权威覆盖 recover，无语义冲突。主代理已按 §5 建议 1 在 §2.2 加括注澄清。 |
| N2 | 观察 | §1"RT-29 全部行为保持"与计划 §9"reader 38 项保持"技术上自洽，但依赖两个隐含前提：`test_synthetic_source_reader.py:507` 的 R29 publish 用非法 `bundle={}`（新实现按 §2 类型/shape 校验仍返回 rejected/False/SOURCE_UNAVAILABLE），recover 用由独立 fixture 发布、无原 ledger 的 handle（按 §4 返回 unknown/False/SOURCE_UNAVAILABLE）。未显式说明，易被后续实现者误判为与新行为冲突而删改该断言。 | 非阻断，但直接关系"RT-29 不得被偷改"。主代理已按 §5 建议 2 在 §1 增补显式说明。 |
| N3 | 观察 | 测试计划 P01–P28 未显式列出 ADR-0055 §2.3 已冻结的"控制输入非法固定 `ValueError("INVALID_SYNTHETIC_CONTROL_INPUT")`"与"不造第九 wire code"，目前隐含依赖 reader R04 回归与 ADR 约束继承。 | 非阻断。主代理已按 §5 建议 3 在计划 §1 增补全局 oracle 约束。 |
| N4 | 观察 | 计划 P01 的"closed/busy 固定拒绝"把 publish/recover 合并表述；按 ADR-0040 §6 与 §4，recover 的 closed/disabled 结果是 `unknown/False/SOURCE_UNAVAILABLE` 而非 `rejected`（该精确语义已在 P18 单列覆盖）。P01 概括语可能被误读。 | 非阻断。主代理已按 §5 建议 4 将 P01 精确区分 publish 与 recover。 |

## 5. 可执行修订文字建议（仅建议，未自行修改 ADR 或计划）

1. 针对 N1——ADR-0055 §2.2 首句改为：
   > 入口先取 t0（publish 从 API 入口新取；recover 沿用 §4 的原 publish t0，不在入口新取），再按精确原生类型校验参数；未知对象不得触发 `__hash__`、`__eq__`、`__len__`、`__iter__`、`__bool__`、`__repr__`、`__str__`。

2. 针对 N2——ADR-0055 §1"保持回归"条目末尾追加：
   > RT-29 在新增 publish/recover 实现后继续成立：其 `publish` 用例使用非法 `bundle={}`，按 §2 精确 shape 校验仍为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`；其 `recover_original` 用例使用由独立 fixture 发布器登记、无原 operation ledger 的 output_handle，按 §4 仍为 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`。该断言不得因本切片实现而删改或改写为成功语义；本切片的成功行为必须由独立新增用例在 fresh runtime 上用有效 bundle 与自建 ledger 证明。

3. 针对 N3——测试计划 §1 末尾追加：
   > 控制面/时钟/probe 的非法实参仍按 ADR-0040 §2 固定抛 `ValueError("INVALID_SYNTHETIC_CONTROL_INPUT")`（由 reader R04 行为回归覆盖）；全部 decision 的错误码一律沿用 ADR-0040 §6 的八个固定常量后缀，不引入第九码。

4. 针对 N4——测试计划 P01 oracle 改为：
   > publish/recover 必需关键字、漏/多参 TypeError；decision frozen/slots、身份 eq/hash、repr/str 仅 state/passed/error_code；closed/busy 固定拒绝（publish→rejected/False/SOURCE_UNAVAILABLE；recover→unknown/False/SOURCE_UNAVAILABLE，精确语义见 P18）。

## 6. 修订后结论

逐项核对表明：ADR-0055 准确、完整地冻结 RT-23–RT-28，状态语义与 ADR-0040 §6/§7 完全一致，未越界升级完整业务 AC/trace、真实平台、事务、UAT 或生产验收；RT-29（disabled 首 reader）保持保护、未被偷改；首错、八码、控制输入 ValueError、精确类型与未知对象不触发 hook、t0 与共享预算、write/read 分离、恢复次数/累计时限/原 t0 均自洽；双生效点、no-replace、同活门/防 ABA、复用/冲突、orphan 不可修补与响应丢失不判未提交均有冻结；P01–P28 覆盖 RT-23–RT-28 且 oracle 独立于被测实现，Red 定义与 v14 保护/证据规则明确。

发现项计数：**B=0，R=0，N=4**。四项均为澄清/强化性观察，不改变任何状态语义或行为矩阵；主代理已按 §5 的四条建议逐字修订 ADR 与测试计划，不阻断进入"写行为测试并观察真实 Red"阶段。

**结论：限定技术规格 Ready。** 该 Ready 不等于实现 Ready：当次新根能力绑定、合格独立 fixture 发布事实、冻结 oracle + 真实缺失行为 Red 三项实现前提仍须在授权实现 `synthetic_source.py` 前逐一满足。真实来源、服务事务、浏览器/商家 UAT、完整 42 条 AC/trace 与生产验收保持 planned/not_run；本报告不声称业务批准或完整验收。

## 7. 修订后哈希

本次审查未直接修改 ADR-0055 与测试计划；初稿复核哈希为上表所列值。审查后主代理按 §5 建议 1–4 完成四项澄清修订，最终哈希如下：

- 修订后 ADR-0055 SHA-256：`4ea44966eda9093d84732317ce6b138368a7bbd802f4a59f746524540a2eca74`
- 修订后测试计划 SHA-256：`63da419e7b879f516392698f2fb277ba364a0478c7678758dac6ffaa29012926`
