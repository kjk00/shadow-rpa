# S3.25 后继 reader 最小切片独立规格 Ready 审查（2026-12-18）

角色：独立规格审查；范围：REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001。按 AGENTS.md 保持 M0 规格优先约束。本报告只审查 ADR-0054 最小切片的技术规格与行为矩阵，不表示业务批准、完整 AC、UAT 或生产验收。

## 1. 审查输入与边界确认

已独立逐读 ADR-0054（初稿 SHA-256 `0ee7085aa6d01955b17f5266baa30aa34921ee344c29d6199274dd576f8842b5`）与测试计划 `s3-synthetic-reader-minimal-v1.md`（初稿 SHA-256 `a900841bf3d54ba03f12d06b7b85426e718f7c5b8e176af3851a61257998eaea`），并与 ADR-0038/0039/0040/0041/0042、RT-01–RT-30 计划、两份既有审查（S3.23/S3.25）逐项核对。

边界确认：ADR-0054 准确冻结 ADR-0040 §8 所述最小切片 = RT-01–22 + RT-29 + RT-30；RT-23–28（publish/reuse/conflict/operation ledger、recover 三态与 retry_original）明确 disabled/not_run。六条不可妥协约束（fixture 同活 runtime/同 control 门两点 no-replace、单进程序列化门+防 ABA、新根能力重测、首错与固定八码、独立 oracle 先 Red+0039 行为保持、保护基线 successor）与 ADR-0040 §7/§8、ADR-0042 §4–6 及两份既有审查一致，无越界宣称。

## 2. 初稿发现

| ID | 级别 | 问题 | 处置 |
| --- | --- | --- | --- |
| B1 | 阻断 | 初稿第 10 行与计划 R29 把禁用态 `publish()`/`recover_original()` 一律写成 `rejected/False/SOURCE_UNAVAILABLE`；但 ADR-0040 §6 规定 recover 无原 ledger/不可核对为 `unknown/False/SOURCE_UNAVAILABLE`。改写继承合同语义并使 R29 断言错误。 | 已修订：publish 固定 rejected/False/SOURCE_UNAVAILABLE；recover 因无原 operation ledger 属不可核对，固定 unknown/False/SOURCE_UNAVAILABLE（can_retry_original=False）。 |
| R1 | 需修订 | R05/R07 丢失“publish/recover 主体须=output.publisher_id 且持有该 output 当前 publish scope，另一主体 publish_handles 不构成代理发布”；独立 fixture 发布器仍受该约束。 | 已修订：ADR 约束 2 与计划 §1、R05 补入该主体关系断言。 |
| R2 | 需修订 | trace 字段枚举漏 ADR-0040 §4 必需的 run_id/file_role/shard_ordinal。 | 已修订：改为“至少含 run_id、stage、ordinal、file_role、shard_ordinal、requested/returned bytes、累计计数、error_code、生效点序号”。 |
| N1 | 观察 | 首错顺序摘要漏 type/time0。 | 已修订：补入 policy/精确类型/time0（ADR 约束 4、计划 R02/R18 已覆盖）。 |
| N2 | 观察 | “112/114”口径含混。 | 已修订：统一为当前已登记 114 项保护输入。 |

## 3. 修订后结论

修订后 ADR-0054 SHA-256 `1bb65475165f9958c138b356badf6d9ea4b73a23357421644798ef0155c095d8`，测试计划 SHA-256 `2450406917259aea6d6bbf05f7d4584e2e221a70a467a72610579982cd865f7c`。B1、R1、R2 及两项观察已逐字核对关闭；矩阵 R01–R22/R29/R30 与 RT-01–22/RT-29/RT-30 一一对应，RT-23–28 保持 not_run，R29 仅为禁用态断言、未偷跑覆盖。

**结论：限定技术规格 Ready，可进入“写行为测试并观察真实 Red”阶段。** 该 Ready 不等于实现 Ready：当次新根能力绑定、合格独立 fixture 发布事实、冻结 oracle + 真 Red 三项实现前提仍须在实现授权前逐一满足。真实来源、服务事务、浏览器/商家 UAT、完整 42 条 AC/trace 与生产验收保持 planned/not_run。
