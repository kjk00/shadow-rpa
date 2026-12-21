# S3.25 后继：synthetic reader 最小切片独立测试计划 v1

状态：Ready；reader 最小切片 Red→Green 与回归已完成；日期：2026-12-18。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001。依据 [ADR-0054](../adr/0054-synthetic-reader-minimal-slice.md) 与 [ADR-0040](../adr/0040-synthetic-source-runtime-contract.md) §8；复用 [ADR-0042](../adr/0042-independent-synthetic-fixture-publication.md) 冻结蓝图 `docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json`。本计划只覆盖 reader 最小切片，不将任何完整业务 AC 标为通过，不代表业务批准。

## 1. 接缝与独立 oracle

仅通过公开 `shadow_rpa.execution.synthetic_source` 的 `create_synthetic_runtime`、`SyntheticControlFixture`、`SyntheticClock`、`SyntheticProbe` 与成功 runtime 的 `read`/`close` 观察；不启动浏览器、网络、数据库或真实凭据。蓝图 raw 字节、catalog/manifest/shard 文本、原生值/键序/行序/闭包、payload 计费与 SHA-256 由测试独立手写并从冻结蓝图读取，不以被测 API、读取结果或目录枚举反推预期。标准库 JSON 仅用于审阅人工有限文本，不是业务 metadata reader。

fixture 顺序严格沿 ADR-0040 §8：runner 建临时父目录 → 工厂建当次原先不存在的两空根并对**当次根**重测能力 → 建 SyntheticControlFixture（publisher 主体精确等于固定 output.publisher_id 并持有该 output_handle 的当前 publish scope、reader 独立 read scope、三 epoch/当前 revision）→ 独立 fixture 发布器在**同活 runtime、同 control 门、当次根能力已核验**下按 ADR-0038 §3.2 / ADR-0040 §7 发布蓝图：package 先 orphan → catalog 完整可见为登记点，记双生效点 → 再执行 reader。发布主体须为该 output 的固定 publisher 既有主体，只持有另一主体 publish_handles 不构成代理发布。禁止被测 `runtime.publish`、自报 trusted/complete/hash、copytree、直写最终 catalog、hardlink 最终 catalog。

## 2. 行为矩阵

| ID | 验收 oracle |
| --- | --- |
| R01 | 唯一 factory 与必需关键字、漏/多参 TypeError；creation frozen/slots/身份 eq-hash/脱敏 repr；take_runtime 重复返回同对象 |
| R02 | policy 精确 14 键、恶意子类/键不触发 hook；非法 policy→INVALID_SYNTHETIC_READ_POLICY 且零根 I/O；合法 time0→BUDGET_EXCEEDED |
| R03 | 拒既有/相对/NUL/PathLike/symlink/嵌套根；安全父链身份；只回收拥有对象；close 幂等 None 不删根，closed/disabled 固定结果 |
| R04 | fixture 精确三 tuple/dict/唯一键/引用/成功 producer；深复制；管理方法完整校验后改变；固定 ValueError；退休 revision/epoch 禁 ABA |
| R05 | scope 先 trust，未知/越权统一 SOURCE_UNAVAILABLE；read 用独立 read scope；发布/recover 主体须=output.publisher_id 且持有该 output 当前 publish scope，另一主体 publish_handles 不构成代理发布；当前 revision 与历史 publish revision 分离 |
| R06 | 只由 output_handle 定位，固定 tenant/account/D/attempt/token/step/output 绑定；不得接收 path/trusted/预算覆盖 |
| R07 | 初始 trust 任一 False 拒绝；末次 revision/epoch 变化含撤销再恢复均 SNAPSHOT_CHANGED |
| R08 | dirfd 逐级 nofollow；stat/open/fstat 身份、regular/nlink1；symlink/FIFO 替换/socket/device 拒绝，trace 证拒绝后零内容 I/O；新根能力失败即 disabled |
| R09 | catalog/manifest 严格 UTF8/精确 schema/解码重键/整数词法；完整 schema 后未知正版本 FORMAT_UNSUPPORTED，0/负/非整数先 PACKAGE_INVALID |
| R10 | catalog/manifest/固定控制记录三方身份与 hash 匹配；初始缺陷 PACKAGE_INVALID，有效事实建立后变化 SNAPSHOT_CHANGED |
| R11 | shards/occurrences 全集、唯一、顺序、实际行一致；缺/额外/空片/hash/混版/截断整组失败，无 partial rows |
| R12 | 已登记空 manifest + 空 shards 目录 + 完整复核才真零；not_found/无权/预算不足不得降零 |
| R13 | 4096 块上限、requested≤remaining、returned 即时计费；catalog 最终重读再收费；恰 2C+M+S 成功，少 1 失败且不额外 read(1) |
| R14 | 目录项/文件按目标唯一相对项计，额外项先计再拒；逐项枚举含耗尽；无关祖先 mtime 不单独失败 |
| R15 | metadata 构造前有界、未知值不构造、无完整 json.loads；revision 词法不依赖 4300digit 默认上限 |
| R16 | payload nodes/text/occurrences 跨行跨片累计；depth 每根 0、bits 每整数；不能树后计费；共享 `_RowLedger` |
| R17 | parse 微步覆盖字符/码点/digit/容器/冻结，UTF8/float 前后 checkpoint；长 token 内部 manual 时钟恰截止失败 |
| R18 | t0 含定位/等待/解析/末次门；elapsed≥ms×1e6 失败；0 不打开根；有界原子 OS/float 不声称硬抢占 |
| R19 | probe 精确 script/唯一 stage-ordinal/标签/合法 action；无 callback；copy_trace 独立脱敏；wait/release/close 与 5 秒 wall guard |
| R20 | final 核路径仍指原句柄、完整元数据/目录集合/catalog 原字节；同控制门检查资格/deadline 并冻结 |
| R21 | state/passed/code/can_retry 表精确；仅 read_complete 有独立 copy_rows，保留类型/顺序/码点/signed zero；其余无行 |
| R22 | runtime 操作重叠拒绝不新预算；控制线程仅受控屏障改事实，不宣称跨 runtime/跨进程互斥 |
| R29 | 成功 runtime 上禁用态 publish 固定 rejected/False/SOURCE_UNAVAILABLE；禁用态 recover_original 因无原 operation ledger 属不可核对，固定 unknown/False/SOURCE_UNAVAILABLE（can_retry_original=False）；两者零 I/O、零 ledger、不抛 NotImplementedError、不静默 None |
| R30 | ADR-0039 公开 API/38 项行为保持；私有 core 新跨行/时间先实际 Red；脱敏 trace、拥有目录 finally 清理 |

## 3. 执行与证据

1. 独立 Ready 后新增 reader 行为测试，先在原实现（模块缺失）上观察真实 Red：缺失模块/行为断言失败，不以 import/environment error 作为业务 Red。
2. 保存 UTC 起止、精确命令、退出码、完整 stdout/stderr、源码/ADR/计划/测试/蓝图 SHA-256；新证据使用 `s3-synthetic-reader-minimal-*` 名称，历史证据不覆盖。
3. 主代理核验 Red 后限定授权实现；源码稳定后执行目标、全量 unit/spec、check_m0、diff 检查与 Docker checks；保护清单按 successor 模式维护 v11，保存首次守卫失败和维护后复验。
4. 报告明确区分已有前置（S3.23/S3.25 平台与蓝图）、目标 Red/Green、当前未执行项（RT-23–28、真实来源/事务/UAT）与完整 AC/生产验收。

RT-23–RT-28 全部 planned/not_run，本计划不授权实现 publish/recover。
