# S3.25 synthetic reader 关闭隔离最小切片（ADR-0058）独立规格 Ready 审查报告

## 1. 头部、角色与边界

- **切片**：ADR-0058“synthetic reader 读取路径关闭隔离最小切片（关闭 ADR-0057 复核 N3）”，对应 O-A reader close 隔离 / C01–C09、E01–E02。
- **角色**：独立规格审查者（SDD/TDD 门禁），不是实现者或测试作者。本报告只审查规格与测试计划的 Ready 性，不实现、不写测试、不生成 Red/Green 证据。
- **日期**：2026-12-19。
- **审查范围**：重算全部冻结输入哈希；核对 ADR-0057 实现复核 N3 的范围与 9 个源码点是否完整、是否越界；逐项核对 C01–C09/E01–E02 的 oracle、close 序号映射、注入接缝、命中次数断言、完整 4 元组、成功路径蓝图行结果与错误路径首错码；核对不越界约束（公开 API/状态/错误码/预算/trace/reader 正常语义）、既有 89 项原字节、v18 successor 70/57 项与守卫/白名单维护计划；在当前未加固源码上做只读探测，确认 11 次 close 顺序、注入点可命中、E01/E02 旧实现为 UNAVAILABLE 与新预期为 SNAPSHOT/PACKAGE。
- **修改约束**：除本报告外，**未修改**任何源码、测试、文档、证据、metadata、清单或配置。探测脚本以 `.venv/bin/python -B` 在临时目录运行并已删除。源码哈希探测前后均为 `f5beb7de…`，保持不变。
- **边界声明**：本报告只覆盖本地 synthetic reader 的 ADR-0058 私有防御纵深加固最小切片的规格 Ready 性，**不代表业务批准**，不构成完整 42 条 AC/trace 通过、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 或生产验收；这些仍为 `planned/not_run`。

## 2. 重算 SHA-256

以下均由本角色在 `/Users/jj/ai-project/lunwenxiugai/shadow-rpa` 用 `shasum -a 256` 重新计算。

| 产物 | 给定冻结哈希 | 重算 SHA-256 | 核对结论 |
| --- | --- | --- | --- |
| `docs/adr/0058-synthetic-reader-close-isolation.md` | `cbcdb5de35fa079db931ea760b9d589496759829290c0c4cd6243ffdd93bf7fe` | `cbcdb5de35fa079db931ea760b9d589496759829290c0c4cd6243ffdd93bf7fe` | 一致 |
| `docs/test-plans/s3-synthetic-reader-close-hardening-v1.md` | `024146a42ce450907f874de16309e3b0874d629ca30b41893cbca38c78347a49` | `024146a42ce450907f874de16309e3b0874d629ca30b41893cbca38c78347a49` | 一致 |
| `docs/reviews/s3-synthetic-runtime-observation-hardening-implementation-2026-12-19.md` | （复审引用 `82ad8e10…`） | `82ad8e1076165ec1dc620dada5347d7e29835d3c9b77caca1e250eab5aa42388` | 与复审 §1 引用一致 |
| `docs/reviews/s3-synthetic-runtime-observation-hardening-implementation-rereview-2026-12-19.md` | `e004fd6e…` | `e004fd6efbcaa9a9769a92fa3972f0a01c528393aa7b057dbf99619d6c2c4dde` | 前缀一致 |
| `docs/adr/0040-synthetic-source-runtime-contract.md` | （必读，无给定哈希） | `bc4fbbd6d5dc7c9a1d5dc731c586b72717fd3b5196c7ae302c4bedd39404c388` | 与 ADR-0057 复核记录一致 |
| `docs/adr/0054-synthetic-reader-minimal-slice.md` | （必读，无给定哈希） | `5176d670f0446368ddf73ecad8c1e618215bb11f64c5926e817232a009cbe416` | 记录备查 |
| `docs/adr/0057-synthetic-runtime-observation-hardening.md` | （必读，无给定哈希） | `7ebc827ee2d95b888723455e20db88b1c986b3fabaf06ad8eb54537d4d8bb68c` | 见发现 N1 |
| `src/shadow_rpa/execution/synthetic_source.py` | `f5beb7de…` | `f5beb7ded3a9635717929b8c52f67a3a90ad36cf8345f06ff53cef7a3018957e` | 一致；探测前后未变 |
| `tests/unit/test_synthetic_source_reader.py` | `d5240275…` | `d52402756c49b2cd51dd388511ca7fbd265314b5809bc9c0a65a5201e9a4204c` | 一致 |
| `docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json` | `3b884e8d…` | `3b884e8dcc5ff8a42068413acb351fd26d4b974dde23093d74240972c8b7fb68` | 一致 |

所有给定冻结哈希均逐项匹配；ADR-0057 未给定冻结哈希，其重算值与实现复核记录不同，见 §6 N1。

## 3. N3 范围与 9 个源码点核对

- **N3 原文**：实现复核报告 §6 N3 记录 `src/shadow_rpa/execution/synthetic_source.py:1903,1936,1938,2027,2029,2046,2050,2055,2061` 的 `_read` 9 处 `os.close` 未做 O-B 式隔离；复审 §5 确认 N3 仍为非阻断说明。
- **ADR-0058 §1 范围**：逐一点名 catalog_fd `1903`、manifest_fd `1936`、package_fd `1938`、shard_fd `2027`、shards_fd `2029`、final_fd `2046`、最终 package_fd `2050`、最终 shards_fd `2055`、最终分片 fd `2061`，与 N3 的 9 个行号**完全一致**。
- **完整性核对**：本角色 `grep -n "os.close"` 全量列出 `_read`（`:1868–2074`）内所有 `os.close` 调用点，恰为上述 9 处；下一个 `os.close` 为 `:2125`（`create_synthetic_runtime` 工厂），已超出 `_read` 边界。故 9 点**完整、无遗漏**。
- **越界核对**：保护基线核对显示 `:1222/1232/1251/1419/1437/1442/1467/1474`（ADR-0057 O-B 已隔离的写/发布/核对路径）与 `:1574/1590/1638/1711`（其它路径）不在本切片点名内，ADR-0058 §1/§2.1 亦明确“不修改…reader 正常语义、既有 89 项原字节”，故**未越界**到已隔离路径或公开面。
- **9 点→11 次 close 映射**：`2027`（shard_fd）与 `2061`（最终分片 fd）在 2 分片 nonzero bundle 上各命中 2 次，其余 7 点各 1 次，合计 11 次。详见 §5 探测。

## 4. 行为合同 C01–C09 / E01–E02 逐项核对

### 4.1 通用接缝与 oracle（计划 §1、ADR §2.3）

- **注入接缝**：规格要求 patch 模块 `os.close`（捕获原函数；仅对武装后第 N 次 close 先调用原 close 再抛一次 `OSError` 并立即停用，其余委托原函数），patch 模块 `_open_at` 仅记录 `(fd, root_fd, components, directory, initial)` 并原样转发。本角色只读探测按此接缝实现并全部命中，证明接缝**精确且可独立观测**（见 §5）。
- **oracle 来源**：冻结蓝图 `catalog_text`/`manifest_text`/`shards raw_text` 与预期行，加手算决策元组，不从被测实现反推。探测确认成功路径 `copy_rows()` 与蓝图 `expected.rows` 逐字一致（`rows_match_blueprint=True`）。
- **命中次数断言**：C01–C09 每个注入用例均要求“命中恰 1 次”，E01/E02 同样要求命中恰 1 次；探测中每次 `fired=1`，可独立断言。
- **完整 4 元组**：所有决策断言使用 `(state, passed, error_code, can_retry_original)`，含 `can_retry_original=False`；ADR §3 与计划 §1 均已明确，探测输出亦为完整 4 元组。

### 4.2 close 序号映射（以 2 分片 nonzero bundle 正常 11 次 close 为基准）

| ID | 源码点 | 武装序号 | 期望决策（新实现） | 序号核对 |
| --- | --- | --- | --- | --- |
| C01 | catalog_fd `:1903` | 第 1 次 | `read_complete/True/None/False`，行结果逐字等于蓝图 | ✓ |
| C02 | manifest_fd `:1936` | 第 2 次 | 同 C01 | ✓ |
| C03 | package_fd `:1938` | 第 3 次 | 同 C01 | ✓ |
| C04 | shard_fd `:2027` | 第 4 次（分片1）；子例第 5 次（分片2） | 同 C01 | ✓ |
| C05 | shards_fd `:2029` | 第 6 次 | 同 C01 | ✓ |
| C06 | final_fd `:2046` | 第 7 次 | 同 C01 | ✓ |
| C07 | 最终 package_fd `:2050` | 第 8 次 | 同 C01 | ✓ |
| C08 | 最终 shards_fd `:2055` | 第 9 次 | 同 C01 | ✓ |
| C09 | 最终分片 fd `:2061` | 第 10 次（分片1）；子例第 11 次（分片2） | 同 C01 | ✓ |

映射与源码 `try/finally` 嵌套一致：`catalog_fd`(1903) → `manifest_fd`(1936 内层) → `package_fd`(1938 外层) → 两分片 `shard_fd`(2027) → `shards_fd`(2029) → `final_fd`(2046) → 最终 package_fd(2050) → 最终 shards_fd(2055) → 两最终分片 fd(2061)。计划 §1 要求“先以未武装探测运行确认序号与 fd 记录，再按序号武装，避免硬编码错配”，本角色已独立执行该探测并确认（§5），序号可复现、非硬编码臆测。

### 4.3 错误路径首错码 E01/E02

- **E01（SNAPSHOT）**：正常发布后篡改 catalog 使末次快照与首次读取不同，武装 final_fd close（第 7 次）。源码 `:2043-2044` 在 `try` 内以 `_fail(_SNAPSHOT)` 抛出 `_ReaderStop(SNAPSHOT)`，`:2046` 的 `finally: os.close(final_fd)` 在未加固实现下若抛 `OSError` 会替换原异常，被外层 `except (OSError, ValueError, TypeError)` → `UNAVAILABLE`。规格新预期 `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED/False`。探测已复现旧 `UNAVAILABLE`、隔离模拟后 `SNAPSHOT_CHANGED`、无注入基线亦 `SNAPSHOT_CHANGED`。
- **E02（PACKAGE）**：正常发布后篡改第 1 分片使 digest 与清单不符，武装该分片 fd close（第 4 次）。源码 `:1988-1989` 以 `_fail(_PACKAGE)` 抛出，`:2027` 的 `finally` close 在未加固实现下抛 `OSError` 会替换原异常 → `UNAVAILABLE`。规格新预期 `rejected/False/SYNTHETIC_PACKAGE_INVALID/False`。探测已复现旧 `UNAVAILABLE`、隔离模拟后 `PACKAGE_INVALID`、无注入基线亦 `PACKAGE_INVALID`。
- 两用例首错码精确、可独立观测，且属于既有 8 wire code 中的 `SYNTHETIC_SNAPSHOT_CHANGED`/`SYNTHETIC_PACKAGE_INVALID`，未造第九码。

## 5. 只读探测结果（当前未加固源码）

探测脚本在临时目录以 `.venv/bin/python -B` 运行，只在内存 patch 模块 `os.close` 与 `_open_at`，不写源码；临时目录已删除。源码哈希探测前后均为 `f5beb7de…`。

- **P1 正常读取 11 次 close 顺序**：`read_complete/True/None/False`；`rows_match_blueprint=True`；`opens=11, closes=11`。close 顺序（序号/角色）：
  1 catalog、2 manifest、3 package-dir、4 shard(分片1)、5 shard(分片2)、6 shards-dir、7 final-catalog、8 final-package-dir、9 final-shards-dir、10 final-shard(分片1)、11 final-shard(分片2)。与 §4.2 映射逐项一致。
- **P2 注入点可命中（未加固源码）**：对第 1–11 次 close 逐一点武装，全部 `fired=1`，决策均为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`。这证明：(a) 每个注入点可命中；(b) 未加固源码上成功路径确实被 close 异常改写为 UNAVAILABLE，即规格意图中的真实 Red（行为缺失，非导入/装配错误）。
- **P3 E01（武装第 7 次 close）**：`throw`（未加固）→ `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`（`fired=1`）；`swallow`（模拟 `try/except OSError: pass`）→ `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED/False`（`fired=1`）；`delegate`（无注入基线）→ `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED/False`。旧实现 UNAVAILABLE、新预期 SNAPSHOT 均被独立复现。
- **P4 E02（武装第 4 次 close）**：`throw`（未加固）→ `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`（`fired=1`）；`swallow` → `rejected/False/SYNTHETIC_PACKAGE_INVALID/False`（`fired=1`）；`delegate` → `rejected/False/SYNTHETIC_PACKAGE_INVALID/False`。旧实现 UNAVAILABLE、新预期 PACKAGE 均被独立复现。

结论：11 次 close 顺序、注入接缝可命中、E01/E02 旧/新结果三项探测全部通过，冻结规格与当前源码事实一致。

## 6. 不越界、原字节与维护计划核对

### 6.1 公开面 / 状态 / 错误码 / 预算 / trace / reader

- `__all__` 仍为 6 项：`RuntimeCreationDecision`、`SyntheticRuntime`、`SyntheticControlFixture`、`SyntheticClock`、`SyntheticProbe`、`create_synthetic_runtime`。`SyntheticRuntime` 公开方法仍为 `read/publish/recover_original/close`（`:1034/1046/1057/1705`），关键字限定签名未变。
- 错误码常量仍为 8 个 wire code：`_UNAVAILABLE`、`_TRUST`、`_FORMAT`、`_BUDGET`、`_PACKAGE`、`_SNAPSHOT`、`_REGISTRATION`（`:36-42`）加 `_INVALID_POLICY`（`:34`）；无第九码，O-A 仅吞 close 自身 `OSError`。
- 预算/时间/trace：`2C+M+S`、`max_read_ms`、probe stage 与 trace 字段、脱敏规则由 ADR §1/§2 明确“不变”；本切片仅把 9 处 `os.close` 包 `try/except OSError: pass`，不改变 trace 事件或计数。reader 正常语义由既有 24 项 reader 测试与 P1 探测（逐字蓝图行）保持。
- 门持有、双生效点顺序、ADR-0039 公开 API、私有 row core 均不在本切片写域，ADR §1/§2 明确不修改。

### 6.2 既有 89 项原字节

重算 5 份既有测试文件哈希，与 ADR-0057 实现复核/复审记录逐项一致，未修改：

| 文件 | 项数 | 重算 SHA-256 | 核对 |
| --- | --- | --- | --- |
| `test_synthetic_source_publish_hardening.py` | 14 | `94856f748b2ef12f03ff3295ea5e3539ec13bc0528c1c74f50bd1952693573d6` | 一致 |
| `test_synthetic_source_observation_hardening.py` | 9 | `99d1d684c13a00e32c01b60d6f003db2b847057be25d89fb93108dd52067c8b9` | 一致 |
| `test_synthetic_source_publish.py` | 28 | `5636bd43548e04a599167ab6c4cddc79e5abda7a0829d99d81eddc3e66fc3592` | 一致 |
| `test_synthetic_source_reader.py` | 24 | `d52402756c49b2cd51dd388511ca7fbd265314b5809bc9c0a65a5201e9a4204c` | 一致（24 项实测） |
| `test_synthetic_source_skeleton.py` | 14 | `0a52542a47e5c2530a862fb67fc91ea214faebdba5887cdfa37b09e67686e962` | 一致 |

合计 14+9+28+24+14 = 89 项，原字节保持。新测试写入新文件 `tests/unit/test_synthetic_source_reader_close_hardening.py`（ADR §2.5、计划 §1）。

### 6.3 v18 successor 70/57 项与守卫/白名单维护计划

- **当前基线**：v17 budget 清单 `sha256` 70 条、handoff 清单 `sha256` 57 条，`supersedes_manifest` 指向 v16；两清单中 `src/shadow_rpa/execution/synthetic_source.py` 记录为 `f5beb7de…`，守卫 `test_rejected_batch_stop_spec.py=03d5dd7e…`、`test_durable_rejection_handoff_spec.py=97fd3b92…`，与 ADR-0057 复审记录一致。
- **v18 计划（ADR §4、计划 §3.4）**：历史 v17 两份清单原字节保留；v18 仅更新 `synthetic_source.py` 与两个已跟踪守卫的哈希及 `modified_sha256` 前后值，条目数保持 70/57；同步 `.dockerignore:460-461` 与 `tests/spec/test_docker_contract.py:265-266` 的 v18 白名单行；四个内联 `PROTECTED_INPUTS` spec（`test_rejected_batch_stop_spec.py`、`test_terminal_attempt_cleanup_spec.py`、`test_safety_incident_spec.py`、`test_step_service_linkage_spec.py`）更新源码哈希，两个动态引用 spec（`test_attempt_receipt_budget_spec.py`、`test_durable_rejection_handoff_spec.py`）指向 v18；ADR-0056/0057 新增测试文件原字节保留。
- **引用文件存在性**：本角色确认上述 `.dockerignore`、`test_docker_contract.py`、四个内联 spec、两个动态引用 spec 全部存在，v17 白名单行位于预期行号。维护计划**目标明确、可执行、范围受限**，符合 successor 模式。

## 7. 发现（B / R / N）

### B（阻断）：0

未发现规格或测试计划的阻断缺陷。9 个源码点完整且不越界；C01–C09/E01–E02 的 oracle、close 序号映射、注入接缝、命中次数断言、完整 4 元组、成功路径蓝图行结果与错误路径首错码均精确且可独立观测；只读探测在真实未加固源码上复现了 11 次 close 顺序、注入命中与 E01/E02 旧/新结果。

### R（收口前必须修复）：0

无需收口前修复项。规格已明确“未武装探测确认序号”以防硬编码错配；注入接缝要求先真关再抛一次并停用，规避了 fd 号复用导致的非确定性误触发；门禁项（真实 Red→Green、全量 unit/spec、check_m0、`git diff --check`、无缓存 Docker checks、v18 清单同步、独立实现复核）在 ADR §4 与计划 §3 中已完整列出。

### N（非阻断观察/说明）：1

| ID | 位置 | 观察与建议 |
| --- | --- | --- |
| N1 | `docs/adr/0057-synthetic-runtime-observation-hardening.md`（重算 `7ebc827e…`） | 本角色重算该 ADR 为 `7ebc827ee2d95b888723455e20db88b1c986b3fabaf06ad8eb54537d4d8bb68c`，而 ADR-0057 实现复核 §2 记录为 `21a1057c78854dd02473ffa36e6d6963301108bc0edb74efe80bc3665d2067d8`。差异源于该 ADR 状态行在复核后被更新为“R1/R2 已按复审关闭，复审 B=0/R=0”；其 §1 O-B 明确“`_read` 未隔离 close 不属 N4 范围、作为后续观察”的合同语义未变，N3 基线仍成立。用户本次未给定该 ADR 冻结哈希，故为说明性观察，不阻断 Ready。 |

## 8. Ready 结论与限制声明

- **结论：Ready（B=0、R=0、N=1）**。ADR-0058 与测试计划 v1 的规格、oracle、注入接缝、序号映射、首错码与不越界约束精确、自洽，并经本角色在当前未加固源码上的只读探测独立复核。可进入“冻结后观察真实 Red，再授权唯一实现写域 `src/shadow_rpa/execution/synthetic_source.py`”的 TDD 流程。
- 本 Ready 审查**不代表业务批准**；完整 42 条 AC/trace、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 与生产验收仍为 `planned/not_run`。Red/Green 证据、全量门禁与 v18 清单同步属后续实现/复核阶段，本报告不声称已执行。

## 9. 冻结哈希与主代理确认（2026-12-19）

- ADR-0058 初稿 SHA-256：`cbcdb5de35fa079db931ea760b9d589496759829290c0c4cd6243ffdd93bf7fe`；测试计划初稿 SHA-256：`024146a42ce450907f874de16309e3b0874d629ca30b41893cbca38c78347a49`（均由本角色重算）。
- 主代理按 Ready 结论将两份文件状态行更新为 Ready 后冻结，最终哈希：ADR-0058 `182188df013be490ddb49d29d127c315181c7fe69de0a0be589ab6be6e90a581`；测试计划 `5eff9787e851571534616df6bca90c390a58de13ba6b5050089dbf8e8f11f3e1`。
- N1 属预期说明：ADR-0057 在上轮实现复核后更新了状态行，其 O-B 排除 `_read` close 的合同语义未变，N3 基线仍成立；无需修订本切片规格。
