# ADR-0058：synthetic reader 读取路径关闭隔离最小切片（关闭 ADR-0057 复核 N3）

状态：技术规格 Ready；最小切片局部技术实现完成并通过复核（Ready 审查 B=0/R=0/N=1；实现复核 B=0/R=0/N=1，N1 为 M0 计数时点差异）；日期：2026-12-19。关联：[ADR-0038](0038-local-synthetic-content-source.md)、[ADR-0040](0040-synthetic-source-runtime-contract.md)、[ADR-0054](0054-synthetic-reader-minimal-slice.md)、[ADR-0055](0055-synthetic-publish-recovery-minimal-slice.md)、[ADR-0056](0056-synthetic-publish-effect-identity-hardening.md)、[ADR-0057](0057-synthetic-runtime-observation-hardening.md)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。本文只关闭 ADR-0057 独立实现复核与复审留下的非阻断观察 N3，不修改公开 API、状态表、错误码集合、预算、trace 字段或 reader 成功语义，不代表业务批准；完整 42 条 AC/trace、真实来源、服务事务、商家 UAT 与生产验收仍 planned/not_run。

## 1. 背景与最小切片边界

ADR-0057 实现复核（`docs/reviews/s3-synthetic-runtime-observation-hardening-implementation-2026-12-19.md`）与复审（`...-rereview-2026-12-19.md`）结论 B=0/R=0，留下非阻断观察 N3：`SyntheticRuntime._read` 中仍有 9 处 `os.close` 未做 O-B 式隔离。ADR-0057 §1 O-B 明确把这些点排除出该切片，作为后续观察保留。当前实现源码身份为 `f5beb7ded3a9635717929b8c52f67a3a90ad36cf8345f06ff53cef7a3018957e`。

这 9 处源码点为（按当前行号）：catalog_fd `1903`、manifest_fd `1936`、package_fd `1938`、shard_fd `2027`、shards_fd `2029`、final_fd `2046`、最终 package_fd `2050`、最终 shards_fd `2055`、最终分片 fd `2061`。正常 reader 路径共 11 次 close（两个分片各被读写/核对两次），同一源码点可能重复命中。

缺陷机制：若 `os.close` 自身抛 `OSError`，① 成功路径会被 `_read` 外层 `except (OSError, ValueError, TypeError)` 转为 `rejected/SYNTHETIC_SOURCE_UNAVAILABLE`，掩盖本应成功的 `read_complete`；② 若 close 发生在 `finally` 且此时正在传播 `_ReaderStop(code)`（如 final 快照差异 `_SNAPSHOT`、分片 digest 不一致 `_PACKAGE`），close 的 `OSError` 会替换原异常，导致首错码被错误映射为 `UNAVAILABLE`。ADR-0057 已在写/发布/核对路径证明该隔离模式可行，reader 路径尚未覆盖。

本切片只做以下一件事：

- **O-A reader close 隔离（N3）**：对 `_read` 上述 9 个源码点的每个 `os.close(...)` 以独立 `try/except OSError: pass` 包裹。close 失败时先由测试注入确保 fd 已真正关闭，随后吞掉 close 自身异常，原控制流继续：成功路径继续到 readback/下一阶段并返回 `read_complete`；异常路径保留正在传播的 `_ReaderStop` 及其 code，不被改写为 `UNAVAILABLE`。不捕获 `BaseException`，不吞掉 `os.read`/`os.open`/`_open_at`/`_read_fd`/`_enumerate`/行解码/资格检查的异常，不改变 fd 关闭次数与顺序。

不实现、不改变：

- 公开 API：`__all__`、`create_synthetic_runtime`、`SyntheticRuntime` 四个方法签名、decision 字段与 `copy_rows` 语义、控制/时钟/probe 夹具全部不变。
- 状态与错误码：8 个 wire code 集合、`read_complete/rejected` 的 passed/`can_retry_original` 表不变；不造第九码。
- 预算、时间、trace：写量/读量分离、`2C+M+S`、`max_read_ms`、probe stage 与 trace 字段、脱敏规则全部不变；不声明硬实时抢占。
- 门持有、reader 正常读取语义、发布/恢复语义、ADR-0039 公开 API、私有 row core、既有 89 项测试（`test_synthetic_source_publish_hardening.py` 14 项、`test_synthetic_source_observation_hardening.py` 9 项、`test_synthetic_source_publish.py` 28 项、`test_synthetic_source_reader.py` 24 项、`test_synthetic_source_skeleton.py` 14 项）全部保持原字节与行为。

## 2. 不可妥协约束

1. **精确类型与首错不变**：入口 t0/类型/shape → 资格与根检查 → 三 trust → 输入字节/共享 ledger/闭包/行序 → 最终快照与资格检查 → 对外响应次序不变；O-A 只吞 close 自身的 `OSError`，任何其它异常按原路径传播。
2. **close 隔离语义**：每个 close 独立包裹，一个 close 失败不跳过后续 close、readback 或核对；`_ReaderStop` 正在传播时不得被 close 的 `OSError` 覆盖；成功路径的 trace、预算、行结果与未注入时逐字一致。
3. **测试接缝与 oracle**：新测试只观察公开决策/行结果/文件状态与 fd 计数；故障注入接缝为 patch 模块 `os.close`（捕获原函数；仅对武装后第 N 次 close 先调用原 close 再抛一次 `OSError` 并立即停用，其余一律委托原函数），patch 模块 `_open_at` 仅记录 fd 与 components/root_fd 以核对注入顺序（不依赖返回值形状），测试侧按冻结蓝图字节独立发布。oracle 来自冻结蓝图 `s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json` 的 `catalog_text`/`manifest_text`/`shards raw_text` 与预期行，以及手算决策元组，不从被测实现反推。每个注入测试必须断言注入命中恰 1 次，patch 上下文只包裹被测操作。
4. **保护基线**：当前 v17 的两份 successor 清单逐字保持；实现成功后按 successor 模式新增 v18 清单，仅更新授权源码身份与必要守卫身份/传递摘要，历史清单原字节保留。
5. **既有回归原字节**：ADR-0056 与 ADR-0057 新增测试文件及既有 66 项测试不修改；本切片新测试写入新文件 `tests/unit/test_synthetic_source_reader_close_hardening.py`。

## 3. 行为合同（测试计划 C01–C09、E01–E02 对应）

- **C01 catalog_fd close**：正常已发布 nonzero bundle，武装第 1 次 close → `read` 返回 `read_complete/True/None/False`，行结果与蓝图逐字一致；注入命中 1 次。
- **C02 manifest_fd close**：武装第 2 次 close → 同 C01。
- **C03 package_fd close**：武装第 3 次 close → 同 C01。
- **C04 shard_fd close**：武装第 4 次 close（第 1 个分片读写后的 finally）→ 同 C01；子例第 5 次 close（第 2 个分片）同样通过。
- **C05 shards_fd close**：武装第 6 次 close → 同 C01。
- **C06 final_fd close**：武装第 7 次 close → 同 C01。
- **C07 最终 package_fd close**：武装第 8 次 close → 同 C01。
- **C08 最终 shards_fd close**：武装第 9 次 close → 同 C01。
- **C09 最终分片 fd close**：武装第 10 次 close（第 1 个分片最终核对）→ 同 C01；子例第 11 次 close（第 2 个分片）同样通过。
- **E01 首错码不被掩盖（SNAPSHOT）**：正常发布后篡改 catalog 文件使末次快照与首次读取不同，武装 final_fd close（第 7 次）→ 旧实现 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`，新实现保留 `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED/False`；注入命中 1 次。
- **E02 首错码不被掩盖（PACKAGE）**：正常发布后篡改第 1 个分片文件使 digest 与清单不符，武装该分片 fd close（第 4 次）→ 旧实现 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`，新实现保留 `rejected/False/SYNTHETIC_PACKAGE_INVALID/False`；注入命中 1 次。

上述 close 序号以 nonzero bundle（2 个分片）的正常 11 次 close 为基准；测试须先以未武装的探测运行确认序号与 fd 记录，再武装目标序号，避免硬编码错配。所有决策断言使用完整 4 元组（含 `can_retry_original=False`）。

## 4. 测试、写域与门禁

主代理独占本 ADR、测试计划、入口状态文档与保护清单维护；测试独占新行为测试文件 `tests/unit/test_synthetic_source_reader_close_hardening.py`、Red/Green 证据与元数据；审查独占 Ready 与实现复核报告。独立 Ready 后先观察真实 Red，再授权唯一实现写域 `src/shadow_rpa/execution/synthetic_source.py`。Green 阶段执行目标（新文件 + 既有 89 项）、全量 unit、全量 spec、`tools/check_m0.py`、`git diff --check` 与无缓存重建后的 Docker checks；每项保存命令、UTC、退出码、完整输出、文件哈希与 `.metadata.json`。受保护输入按 successor 维护 v18：历史 v17 两份清单原字节保留；v18 仅更新 `src/shadow_rpa/execution/synthetic_source.py` 与 v17 已跟踪的两个守卫 `tests/spec/test_rejected_batch_stop_spec.py`、`tests/spec/test_durable_rejection_handoff_spec.py` 的哈希及 `modified_sha256` 前后值，条目数保持 70/57；同步 `.dockerignore` 与 `tests/spec/test_docker_contract.py` 白名单 v18 行；四个内联 `PROTECTED_INPUTS` spec 与两个动态引用 spec 同步；ADR-0056/0057 新增测试文件原字节保留。独立实现复核无未关闭阻断后才同步状态文档。

## 5. 验收与后果

局部验收为上述 C01–C09、E01–E02 行为、既有 89 项回归、真实 Red→Green、全量门禁与独立复核无未关闭阻断。本切片只加固本地合成 reader 的私有防御纵深与测试守卫，不证明真实平台来源、服务事务、跨进程互斥、断电持久或业务验收；完整 42 条 AC/trace、真实来源、商家 UAT 与生产验收仍 planned/not_run。
