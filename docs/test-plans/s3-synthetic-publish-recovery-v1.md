# S3.25 后继：synthetic publish/recover 最小切片独立测试计划 v1

状态：Ready；日期：2026-12-18。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。依据 [ADR-0055](../adr/0055-synthetic-publish-recovery-minimal-slice.md) 与 [ADR-0040](../adr/0040-synthetic-source-runtime-contract.md) §7；回归复用 [ADR-0054](../adr/0054-synthetic-reader-minimal-slice.md) 的 38 项 reader 行为和 [冻结蓝图](../test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json)。本计划只覆盖 RT-23–RT-28 的局部技术行为，不将任何完整业务 AC 标为通过，不代表业务批准。

## 1. 接缝与独立 oracle

仅通过公开 `shadow_rpa.execution.synthetic_source` 工厂、控制面、时钟、probe、runtime 的 `publish`/`recover_original`/`read`/`close` 观察。不启动浏览器、网络、数据库、真实凭据或 HTTP 服务。测试从冻结蓝图读取 catalog/manifest/shard raw 字节、hash、原生值和行序，自行构造 bundle 与预期；不从被测 decision、目录状态或 reader 输出反推 oracle。标准库 JSON 只用于审阅人工有限文本，不作为业务 parser。

reader 回归仍用独立测试侧发布器在同活 runtime、同 control 门、当次新根能力已核验时发布蓝图；本切片新增的 publish 用例可以在另一个 fresh runtime 上调用被测 `runtime.publish`，但预期字节、闭包、行序、计费、decision 与 trace 必须独立给定。两个 fixture 空间不得互相覆盖或复用未提交证明。

控制面必须包含：发布主体精确等于目标 output.publisher_id 且持有该 output 当前 publish scope；reader 单独持有 read scope；另一个主体仅持有其他 publish_handles 用于代理发布拒绝；三 trust epoch 与当前 authorization_revision 可独立替换；撤销后再恢复必须触发 SNAPSHOT_CHANGED。时钟为 manual，仅 `advance()` 推进；probe 用唯一 (stage, ordinal) 法案与唯一 barrier 标签，不接收 callback 或用户异常对象。控制面/时钟/probe 的非法实参仍按 ADR-0040 §2 固定抛 `ValueError("INVALID_SYNTHETIC_CONTROL_INPUT")`（由 reader R04 行为回归覆盖）；全部 decision 的错误码一律沿用 ADR-0040 §6 的八个固定常量后缀，不引入第九码。

## 2. 行为矩阵

| ID | RT | 验收 oracle |
| --- | --- | --- |
| P01 | 23 | publish/recover 必需关键字、漏/多参 TypeError；decision frozen/slots、身份 eq/hash、repr/str 仅 state/passed/error_code；closed/busy 固定拒绝（publish→rejected/False/SOURCE_UNAVAILABLE；recover→unknown/False/SOURCE_UNAVAILABLE，精确语义见 P18） |
| P02 | 23 | bundle 精确 dict 三键、bytes/tuple/UUID 两元素项与顺序；bool/int/str/dict 子类和未知对象不触发 hook；非法输入 rejected/False/SOURCE_UNAVAILABLE 且零文件效果 |
| P03 | 23 | 发布主体须=output.publisher_id 且为当前 subjects 既有主体、持该 output 当前 publish scope；reader-only 与另一主体均拒绝；当前 revision 与历史 publish revision 分离 |
| P04 | 23 | 初始 trust 任一 False/missing 为 rejected/False/TRUST_UNAVAILABLE；trust 不作为 payload 自报字段 |
| P05 | 23 | catalog/manifest 严格 schema/格式版本/三方绑定/原始 hash/闭包/行序/shard ordinal；非法为 PACKAGE_INVALID 或 FORMAT_UNSUPPORTED，且零文件效果 |
| P06 | 23 | 共享 row ledger 跨行累计 nodes/text/bytes；恰限成功、超 1 拒绝；publish 不新建第二套 parser，不树后补计费 |
| P07 | 23 | 写量单列 write_bytes；catalog 受 min(catalog/file)，manifest/shard 受 file，package 受 package，重读/核验受 io；任一预算不足 rejected/False/BUDGET_EXCEEDED，无部分最终可见 |
| P08 | 23 | 临时目录 0700、文件 0600、每个目标只写一次；关闭后独立重读完整字节与 hash；catalog 无 EOF 额外读；无路径逃逸 |
| P09 | 23 | package 目录 no-replace 先成为不可读 orphan，catalog 完整记录 file no-replace 后才是 published 生效点；trace 精确两个生效点与门内资格核验 |
| P10 | 23 | cap 前目录/文件 no-replace 能力缺失或当次根身份变化时 publisher disabled，零效果、不降级普通 rename/hardlink |
| P11 | 24 | 同 key 同完整事实重放：reused/True、沿用原 registration 与历史 publish revision、不重写文件、只做有界只读核对 |
| P12 | 24 | 同 key 异事实任一字段/字节/hash/闭包不同：conflict/False/REGISTRATION_CONFLICT，原目录/catalog/bytes 逐字不变，不换 key、不 last-write-wins |
| P13 | 24 | 只有目录无 catalog 的 orphan 不能被 publish 修补为成功；保留 orphan，结果 unknown 或 conflict，不产生新 revision |
| P14 | 25 | 每 runtime 每 output_handle 唯一原 operation ledger；不同 output 独立；首次合法效果前登记原 t0、事实、预算与主体 |
| P15 | 25 | pending/unknown 期间同 output 再 publish 恒 rejected/False/SOURCE_UNAVAILABLE；不覆盖 ledger、不重置期限/I/O |
| P16 | 25 | 完成后同事实重放只用原 ledger 剩余 deadline/I/O；耗尽按 BUDGET_EXCEEDED 拒绝，不新建 operation 或抹去历史失败 |
| P17 | 25 | close 后 publish/recover 不能取得原 ledger 证明；重建 runtime 同样 unknown/zero lookup |
| P18 | 26 | 无原 ledger、closed/disabled 的 recover 固定 unknown/False/SOURCE_UNAVAILABLE，零 lookup I/O |
| P19 | 26 | recover 仍核当前 publisher publish scope、当前 authorization_revision、三 trust；read scope 或历史授权不授权恢复 |
| P20 | 26 | 入口先查原 deadline、剩余恢复次数与累计时限；0/耗尽零 lookup，unknown/False/BUDGET_EXCEEDED；lookup 前次数加 1 |
| P21 | 26 | 外层仍用原 publish t0；每次恢复累计完整 elapsed（含等待/解析/末次核验），重读计原 I/O；advance_time 可触发预算拒绝 |
| P22 | 27 | committed_same 需原 key、完整登记/闭包/原事实、当前资格全部可核；passed True/error None/can_retry False/copy_rows 不存在或 None，不授 read scope |
| P23 | 27 | 同 key 已提交异事实：conflict/False/REGISTRATION_CONFLICT，不修改文件、不换 revision |
| P24 | 27 | not_committed 仅由同活 runtime 原 ledger 在门内证明 catalog 发布原语从未调用、无最终包/catalog/orphan、无同 key 进行中发布；否则 unknown |
| P25 | 28 | package_before_publish/package_after_publish/catalog_before_publish/catalog_after_publish 的 raise_before/raise_after 与 before_response drop_response 分别得到正确 rejected/unknown；效果可能发生时 can_retry False |
| P26 | 28 | not_found、重启、原语异常、响应丢失均 unknown/False/SOURCE_UNAVAILABLE；不自动发布、不把一次未发现当未提交证明 |
| P27 | 28 | not_committed 且当前普通 publish 门禁与资源仍有效才 can_retry_original True；任一资格或资源失效即 False；retry 沿原 ledger 累计，不生成第二 operation |
| P28 | 23–28 | publish/recover 与 read、彼此重叠拒绝且不新预算；trace 脱敏字段完整、无路径/正文/字段/digest/exception repr；拥有目录 finally 清理；reader 38 项与全量回归保持 |

## 3. 执行与证据

1. 独立 Ready 后新增行为测试，先在 ADR-0054 已 Green 的实现上观察真实 Red：失败须来自缺失的 publish/recover 行为、ledger 或状态语义，不得是 import、fixture 装配或依赖故障。
2. 保存 UTC 起止、精确命令、退出码、完整 stdout/stderr，以及 ADR/计划/测试/源码/蓝图 SHA-256；新证据使用 `s3-synthetic-publish-recovery-*` 名称，历史证据不覆盖。
3. 主代理核验 Red 后限定授权实现 `synthetic_source.py`；源码稳定后执行目标测试、全量 unit/spec、check_m0、git diff --check 与 Docker checks。保护清单按 successor 模式维护 v14，保存首次守卫失败与维护后复验。
4. 报告明确区分已有前置（reader 38/38 与回归）、本切片目标 Red/Green、当前未执行项（真实来源/事务、业务 AC/trace、UAT、生产验收）与任何 not_run 平台子项。

RT-01–RT-22、RT-29、RT-30 仅作回归；本计划不授权真实平台发布或业务批准。
