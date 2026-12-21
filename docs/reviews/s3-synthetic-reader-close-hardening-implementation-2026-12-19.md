# S3.25 synthetic reader 关闭隔离最小切片（ADR-0058）独立实现复核报告

## 1. 头部、角色与边界

- **切片**：ADR-0058"synthetic reader 读取路径关闭隔离最小切片（关闭 ADR-0057 复核 N3）"，O-A reader close 隔离 / C01–C09、E01–E02。
- **角色**：独立实现复核者（SDD/TDD 门禁），**不是实现者、不是测试作者**。本报告只独立验证实现、测试与证据是否满足已冻结的规格与测试计划，不实现、不写测试、不生成/修改 Red/Green 证据。
- **日期**：2026-12-19。
- **复核范围**：重算全部冻结输入与证据哈希并核对真实性；核对 9 处 `_read` close 是否全部独立 `try/except OSError` 隔离、不捕获其它异常/BaseException、成功路径与首错码 SNAPSHOT/PACKAGE 不被掩盖、公开 API/状态/8 码/预算/trace/reader 正常语义不变；核对 C00–C09/E01/E02 测试注入接缝、命中次数、完整 4 元组、蓝图行结果、E01/E02 变异机制与既有 89 项原字节；核对 v18 70/57 项、v17 原字节保留、仅三个授权条目更新及 `modified_sha256` 前后值、`.dockerignore` 与 `test_docker_contract` 白名单、四个内联 `PROTECTED_INPUTS` spec 与两个动态引用 spec 同步；独立复跑目标/全量 unit/全量 spec/`check_m0.py`/`git diff --check` 并做针对性探测。
- **修改约束**：除本报告外，**未修改**任何源码、测试、文档、证据、metadata、清单或配置。所有探测脚本以 `.venv/bin/python -B` 在临时目录（`mktemp -d`）运行并已删除；探测前后源码哈希恒为 `9c31ac24…`。
- **边界声明**：本报告只覆盖本地 synthetic reader 的 ADR-0058 私有防御纵深加固最小切片的实现复核，**不代表业务批准**，不构成完整 42 条 AC/trace 通过、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 或生产验收；这些仍为 `planned/not_run`。Docker 无缓存重建证据仅核对哈希与内容一致性，未由本角色再次执行镜像重建。

## 2. 重算 SHA-256 表

以下均由本角色在 `/Users/jj/ai-project/lunwenxiugai/shadow-rpa` 用 `shasum -a 256`（探测脚本用 `hashlib.sha256`）重新计算。

| 产物 | 给定/基线哈希 | 重算 SHA-256 | 核对 |
| --- | --- | --- | --- |
| `docs/adr/0058-synthetic-reader-close-isolation.md` | `182188df…90a581` | `182188df013be490ddb49d29d127c315181c7fe69de0a0be589ab6be6e90a581` | 一致 |
| `docs/test-plans/s3-synthetic-reader-close-hardening-v1.md` | `5eff9787…f11f3e1` | `5eff9787e851571534616df6bca90c390a58de13ba6b5050089dbf8e8f11f3e1` | 一致 |
| `docs/reviews/s3-synthetic-reader-close-hardening-ready-2026-12-19.md` | （未给定；Ready B=0/R=0/N=1） | `4a37f7e3014199dbbc624676e78d2e3a308a28d94a378d4529c826c97ff77c50` | 与 Red/Green metadata 引用一致 |
| `docs/adr/0040-synthetic-source-runtime-contract.md` | （必读，无给定哈希） | `bc4fbbd6d5dc7c9a1d5dc731c586b72717fd3b5196c7ae302c4bedd39404c388` | 与 Ready 审查记录一致 |
| `docs/adr/0054-synthetic-reader-minimal-slice.md` | （必读，无给定哈希） | `5176d670f0446368ddf73ecad8c1e618215bb11f64c5926e817232a009cbe416` | 与 Ready 审查记录一致 |
| `docs/adr/0057-synthetic-runtime-observation-hardening.md` | （必读，无给定哈希） | `7ebc827ee2d95b888723455e20db88b1c986b3fabaf06ad8eb54537d4d8bb68c` | 与 Ready 审查 N1 一致 |
| `src/shadow_rpa/execution/synthetic_source.py`（当前） | `9c31ac24…c8a493c5` | `9c31ac24a589cc95fdb7ed1e1a5b70bcd4b8036562e25954e18fa860c8a493c5` | 一致；探测前后未变 |
| `src/.../synthetic_source.py`（旧基线） | `f5beb7de…3018957e` | 由当前源码剥离 9 处包装后重算 `f5beb7ded3a9635717929b8c52f67a3a90ad36cf8345f06ff53cef7a3018957e` | 一致（见 §3.1） |
| `tests/unit/test_synthetic_source_reader_close_hardening.py` | `59a58236…f060e8` | `59a5823673aa39647b5d61c207a34d55f0cbdd3ccfa696d631a4071129f060e8` | 一致 |
| `docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json` | `3b884e8d…c8b7fb68` | `3b884e8dcc5ff8a42068413acb351fd26d4b974dde23093d74240972c8b7fb68` | 一致（oracle 来源） |
| v18 budget 清单 | `95b9b353…6b65ca` | `95b9b35324c73e7eaeb693c273faa01e11063e1f7f974c90e73dc5141d6b65ca` | 一致 |
| v18 handoff 清单 | `453ab77e…b07bd` | `453ab77e7abf353294688d13311835ede529716fb02f00b2616597df5b6b07bd` | 一致 |
| v17 budget / handoff 清单 | （历史，原字节保留） | `f43d8b6574a84f4732e664adc3977f082090bc44c2e03b7e65cd83f44bdf37c8` / `a708dddf112d32302457e7f7fe2169440eeb2ff215bc356c4152df9e170fd583` | 与 v18 `supersedes_manifest_sha256` 一致 |
| `.dockerignore` / `tests/spec/test_docker_contract.py` | （无给定哈希） | `18b97af4…12dca` / `18bb6f5b…414456` | 与 docker-checks metadata 引用一致 |

### 2.1 证据 txt / metadata 真实性

七份证据 `.txt` 的重算哈希与对应 `.metadata.json` 中 `evidence_sha256` / `sha256.<path>` **逐项一致**：

| 证据 | 重算 SHA-256 | metadata 声明结果 |
| --- | --- | --- |
| red | `31d8e20ea1d0c371dea738b0adca1b2daae92c683a30671b5ad64f6e9a8345fa` | `4 tests, 13 failures, 0 errors`，`red_is_behavioral=true`，源码 `f5beb7de…` |
| targets | `e4516797075df2735d58a465db3f92d5dcb18176ddef8bb82f76d72a1484f34f` | 93 tests OK（4 reader close + 89 既有） |
| full-unit-green | `e0a655296b7155b7ccec19ac6d902047a6d63f15689c92c80cb718ab231576c5` | 1124 tests OK |
| full-spec-green | `6a30287c6456c5cc77f59ca3927640272438c476bbe2d48c5cdb382fce13e2d2` | 764 tests OK，v18 清单引用 |
| m0-green | `dfb701cf98556a1b5a040d928d76f7b3376a4e32c8692e90e16d47fe9a7f433c` | `SUMMARY ok=415 warnings=1 failures=0` |
| diff-check | `eecc86368787cb2e914a456182116ccc6c0242b996d2bb300003d1a9cfbc6d13` | `exit 0` |
| docker-checks | `e8a7e4792d3606f06f9ced73f2390fb7114747c0abb6bcdea05ca0742b86a3c4` | `SUMMARY ok=221 warnings=1 failures=0`；unit 1124/spec 764；镜像 `c733ad775acc` |

**Red 行为性核验**：Red 证据内容为 `test_c00_close_ordinal_probe ... ok`；C01–C09 的 11 个 ordinal 子例全部 `FAIL`，E01/E02 各 `FAIL`，合计 `13 failures`，断言均为 `(state, passed, error_code, can_retry_original)` 元组差异——实际 `('rejected', False, 'SYNTHETIC_SOURCE_UNAVAILABLE', False)` 与期望 `read_complete/...` 或 `SYNTHETIC_SNAPSHOT_CHANGED` / `SYNTHETIC_PACKAGE_INVALID` 不符。属**行为失败**，非导入/装配错误；`red_is_behavioral=true` 与源码哈希 `f5beb7de…` 及 `post_red_hardened_source_sha256=9c31ac24…` 自洽。

**Green 内容核验**：targets 93 OK、full-unit 1124 OK、full-spec 764 OK、diff-check 空输出（exit 0）、docker 容器内 `Ran 1124 tests`/`Ran 764 tests`/`SUMMARY ok=221`、镜像摘要 `sha256:c733ad775acc…` 与 metadata 一致。M0 的 415 与本次独立复跑的 418 差异见 §6 N1，属证据采集时点差异，非缺陷。

## 3. 逐项核对

### 3.1 九处 `_read` close 隔离与不越界

- **9 点全隔离**：当前源码 `_read`（`:1868–2101`）内 9 处 `os.close` 全部以独立 `try/except OSError: pass` 包裹：catalog_fd `:1903-1906`、manifest_fd `:1939-1942`、package_fd `:1944-1947`、shard_fd `:2035-2039`、shards_fd `:2040-2044`、final_fd `:2060-2064`、最终 package_fd `:2068-2071`、最终 shards_fd `:2076-2079`、最终分片 fd `:2085-2088`。每处为独立块，一个 close 失败不跳过后续 close/readback/核对。
- **不捕获其它异常/BaseException**：9 处均为 `except OSError: pass`，无裸 `except`、无 `except BaseException`、无 `except (OSError, ValueError, ...)`。外层 `_read` 仍为 `except _ReaderStop as stop:` → `rejected/False/stop.code`（`:2098-2099`）与 `except (OSError, ValueError, TypeError):` → `rejected/False/_UNAVAILABLE`（`:2100-2101`），仅吞 close 自身 `OSError`，其余异常按原路径传播。
- **成功路径与首错码不被掩盖**：成功路径 close 抛 `OSError` 被吞后继续到 readback/下一阶段并返回 `read_complete`；`_ReaderStop` 正在传播时 finally 内 close 的 `OSError` 被吞，原异常继续传播到 `except _ReaderStop` 保留 code。独立探测（§5）确认 E01→SNAPSHOT、E02→PACKAGE。
- **精确改动范围（强证据）**：本角色将当前源码中**仅这 9 处** `try/except OSError: pass` 包装还原为单行 `os.close(...)` 后重算 SHA-256，恰为旧基线 `f5beb7ded3a9635717929b8c52f67a3a90ad36cf8345f06ff53cef7a3018957e`。行号偏移序列 +1,+4,+7,…,+25 与 9 个包装各 +3 行完全吻合。由此**证明实现仅改动这 9 处 close 点**，未触碰公开 API、状态表、8 码、预算、trace、reader 正常语义或其它路径。
- **公开面/状态/8 码/预算/trace 备份核对**：`__all__`、`SyntheticRuntime` 四方法签名、`_ReadDecision` 四字段、`copy_rows`、8 个 wire code 常量（`:34-42`）、预算与 trace 逻辑均随上述"仅 9 处改动"结论保持不变；未造第九码。

### 3.2 C00–C09 / E01–E02 测试接缝

- **注入接缝**：`_run_injected`（`:89-117`）patch 模块 `os.close`（捕获原函数；命中第 N 次时先 `original_close(fd)` 真关再抛一次 `OSError` 并因 `fired==1` 立即停用，其余委托原函数）与模块 `_open_at`（记录 `(fd, root_fd, components, directory, initial)` 五元组并原样转发）。patch 上下文仅包裹 `self._read(context)`，不覆盖测试自身清理。与 ADR §2.3、计划 §1 一致。
- **命中次数**：`_run_injected` 末尾 `assertEqual(state["fired"], 0 if ordinal==0 else 1)`，C01–C09、E01、E02 均断言命中恰 1 次；C00 探测（ordinal=0）断言 fired=0。
- **完整 4 元组**：`_assert_complete`（`:71-80`）与 `_assert_rejected`（`:82-87`）均断言 `(state, passed, error_code, can_retry_original)`，含 `can_retry_original=False`；`_assert_complete` 还断言 `copy_rows()` 与蓝图逐字一致且返回新对象。
- **蓝图行结果 oracle**：`BUNDLES` 直接取自冻结蓝图 `BLUEPRINT["bundles"]`（`test_synthetic_source_reader.py:27-29`，该文件字节未变），新测试从其导入，不从被测实现反推；`_publish` 按蓝图 `catalog_text/manifest_text/shards raw_text` 独立发布。
- **C00 序号探测**：`test_c00_close_ordinal_probe` 断言 `state["count"]==11`、`fired==0`、`opens>=11`，为未加固时亦通过的回归守卫（Red 证据中 `ok`）。
- **C01–C09**：`CLOSE_SITES` 覆盖 11 个序号（含 shard_fd/final-shard_fd 的第 5/11 次子例），逐 subTest 断言 `read_complete` + 蓝图行 + count=11 + fired=1。
- **E01**：`on_final_catalog` 判据 `not initial and len(components)==2 and components[1].endswith(".json")` 精确命中**末次 catalog 打开**，`fake_open_at` 在 `original_open_at` 之前调用 `mutate()`（追加换行改写 catalog），触发末次快照差异 → `SYNTHETIC_SNAPSHOT_CHANGED`；武装第 7 次 close，fired=1。
- **E02**：`mutate()` 在 patch 上下文内、`_read` 之前追加换行改写第 1 分片文件，使其 digest 与清单不符 → `SYNTHETIC_PACKAGE_INVALID`；武装第 4 次 close，fired=1。
- **既有 89 项原字节**：5 份既有测试文件重算哈希与 Ready 审查/基线逐项一致（§2，合计 14+9+28+24+14=89），未修改。

### 3.3 清单、白名单与 spec 同步

- **v18 70/57 项**：v18 budget `sha256` 70 条、handoff `sha256` 57 条，与 v17 条目数相同；`supersedes_manifest` 指向 v17，`supersedes_manifest_sha256` 与 v17 文件实际哈希一致。
- **仅三个授权条目更新**：v17→v18 两份清单均**仅** 3 条变化，无增删：`src/shadow_rpa/execution/synthetic_source.py`（`f5beb7de…`→`9c31ac24…`）、`tests/spec/test_rejected_batch_stop_spec.py`（`03d5dd7e…`→`8337e41e…`）、`tests/spec/test_durable_rejection_handoff_spec.py`（`97fd3b92…`→`ace0bdab…`）。
- **`modified_sha256` 前后值**：两份清单的 `synthetic_reader_close_isolation_successor.modified_sha256` 三条 `before` 均等于 v17 对应值、`after` 均等于 v18 对应值**且等于磁盘实际文件哈希**（含两个守卫文件实际哈希 `8337e41e…`/`ace0bdab…`）。`reason` 明确为 ADR-0058 reader close 隔离实现。
- **v17 原字节保留**：v17 两份清单文件哈希与 v18 `supersedes_manifest_sha256` 一致，未被改写。
- **白名单**：`.dockerignore:462-463`、`tests/spec/test_docker_contract.py:267-268` 各含 v18 budget/handoff 两行；v17 两行在两份文件中均保留（各 2 行）。
- **四个内联 `PROTECTED_INPUTS` spec**：`test_rejected_batch_stop_spec.py`、`test_terminal_attempt_cleanup_spec.py`、`test_safety_incident_spec.py`、`test_step_service_linkage_spec.py` 中 `src/shadow_rpa/execution/synthetic_source.py` 均为 `9c31ac24…`（共 4 处），无残留 `f5beb7de…`。
- **两个动态引用 spec**：`test_attempt_receipt_budget_spec.py:237` 指向 v18 budget 清单、`test_durable_rejection_handoff_spec.py:234` 指向 v18 handoff 清单。
- **ADR-0056/0057 新增测试文件**：属既有 89 项中的 `test_synthetic_source_publish_hardening.py`/`test_synthetic_source_observation_hardening.py`，哈希一致、原字节保留。

## 4. 独立复跑结果

| 门禁 | 命令 | 退出码 | 结果 |
| --- | --- | --- | --- |
| 目标测试 | `.venv/bin/python -B -m unittest discover -s tests/unit -p "test_synthetic_source_*.py" -v` | 0 | `Ran 93 tests … OK` |
| 全量 unit | `.venv/bin/python -B -m unittest discover -s tests/unit` | 0 | `Ran 1124 tests … OK` |
| 全量 spec | `.venv/bin/python -B -m unittest discover -s tests/spec` | 0 | `Ran 764 tests … OK` |
| M0 | `.venv/bin/python -B tools/check_m0.py` | 0 | `SUMMARY ok=418 warnings=1 failures=0`（证据 415，见 N1） |
| diff | `git diff --check` | 0 | 空输出 |

全部门禁退出码 0、`failures=0`。目标 93 = 4 reader close + 89 既有；unit 1124；spec 764；M0 唯一 warn 为"32 planned test paths are absent; expected before implementation"（预期内）。

## 5. 针对性探测（独立于测试文件）

以 `.venv/bin/python -B` 在临时目录运行并清理，复用未改动的 reader 测试夹具助手：

- **P1 11 次 close 顺序**：未注入读取 `read_complete/True/None/False`，`rows_match_blueprint=True`，`closes=11`、`fired=0`。close→组件映射：1 catalog、2 manifest、3 package-dir、4 shard1、5 shard2、6 shards-dir、7 final-catalog、8 final-package-dir、9 final-shards-dir、10 final-shard1、11 final-shard2，与 ADR §4.2 映射逐项一致。
- **P2 11 个注入序号**：ordinal 1–11 逐一武装，全部 `read_complete/True/None/False`、蓝图行一致、`fired=1`、`count=11`——成功路径全部保留。
- **P3 E01**：末次 catalog 打开时变异 + 武装第 7 次 close → `('rejected', False, 'SYNTHETIC_SNAPSHOT_CHANGED', False)`，`fired=1`。
- **P4 E02**：第 1 分片 digest 变异 + 武装第 4 次 close → `('rejected', False, 'SYNTHETIC_PACKAGE_INVALID', False)`，`fired=1`。
- **P5 改动范围反证**：剥离 9 处包装还原源码哈希 = `f5beb7de…`（§3.1），证明零越界改动。
- 探测前后关键源码/测试文件哈希不变；临时目录已删除。

## 6. 发现（B / R / N）

### B（阻断）：0

未发现阻断缺陷。9 处 close 全部独立 `OSError` 隔离、不越界；成功路径与 SNAPSHOT/PACKAGE 首错码保持；C00–C09/E01/E02 oracle、序号、命中、4 元组、蓝图行与变异机制精确；清单/白名单/spec 同步无遗漏；全部门禁独立复跑通过。

### R（收口前必须修复）：0

无收口前修复项。

### N（非阻断观察/说明）：1

| ID | 位置 | 观察与建议 |
| --- | --- | --- |
| N1 | `m0-green` 证据 `SUMMARY ok=415` vs 本次独立复跑 `ok=418` | `check_m0.py` 的 ok 计数随 evidence 目录内 `.metadata.json` 文件数变化。m0 证据采集于 `05:10:29Z`，其后又生成了 diff-check（`05:10:29.602Z`）、m0-green 自身、docker-checks（`05:10:34Z`）三份 metadata，故本次复跑多出 3 条 `OK JSON parsed` 行（恰为上述三文件）。两版均 `warnings=1 failures=0`，证据为采集时点的真实快照，非缺陷、不影响门禁。建议后续如需逐字复现 ok 数，可在同批 metadata 全部落盘后再采集 m0 证据。 |

## 7. 结论与边界声明

- **结论：实现复核通过（B=0、R=0、N=1）**。ADR-0058 的实现在真实旧基线 Red 上被独立验证为行为缺失（13 failures），在当前源码上实现为 9 处独立 `OSError` 隔离；成功路径与 E01/E02 首错码、公开面/状态/8 码/预算/trace/reader 语义、既有 89 项原字节、v18 successor 70/57 项与三个授权条目、白名单与 6 个 spec 均满足冻结规格，全部门禁独立复跑通过。无未关闭阻断。
- 本复核**不代表业务批准**；完整 42 条 AC/trace、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 与生产验收仍为 `planned/not_run`。Docker 无缓存重建证据仅核对哈希与内容一致性，未由本角色再次构建镜像。
- 本报告为本次唯一新增文件；除本报告外未修改任何源码、测试、文档、证据、metadata、清单或配置。
