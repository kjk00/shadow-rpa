# S3.25 synthetic runtime 观察项加固（ADR-0057）独立规格 Ready 审查报告

## 1. 头部、角色与边界

- **切片**：ADR-0057“synthetic runtime 观察项防御纵深加固最小切片（关闭隔离、有界清理、根检查映射、恢复异常范围与重试账本）”（O-A–O-F / O01–O09），关闭 ADR-0056 独立实现复核与复审留下的非阻断观察 N2–N7。
- **角色**：独立规格审查（SDD/TDD gate），不是实现者或测试作者。
- **日期**：2026-12-19。
- **审查范围**：重算冻结输入哈希；核对 ADR-0057 对 N2–N7 的覆盖与边界声明；逐项核对 O-A–O-F 对当前源码行行为、ADR-0040/0055/0056 冻结约束的正确性与精确性；核对 O01–O09 oracle、预期元组、当前未加固实现上的 Red/回归守卫结果、注入接缝与深度/symlink 边界；核对 v17 保护基线维护计划及既有 80 项测试原字节约束。除新建本报告外，**未修改**任何源码、测试、文档、证据、metadata、清单或配置文件；探测脚本均以 `.venv/bin/python -B` 在临时目录运行并清理。
- **边界声明**：本报告只审查本地 synthetic runtime 的 ADR-0057 技术规格切片；**不代表业务批准**，不构成完整 42 条 AC/trace 通过、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 或生产验收；这些仍为 `planned/not_run`。

## 2. 重算 SHA-256

以下均由本角色在 `/Users/jj/ai-project/lunwenxiugai/shadow-rpa` 重新计算（`shasum -a 256`）。

| 产物 | 重算 SHA-256 | 核对结论 |
| --- | --- | --- |
| `docs/adr/0057-synthetic-runtime-observation-hardening.md` | `fac6d38448e2b59f15a75dafd364705cec14e1b0ed41d3af46b98d5d12307733` | 与给定一致 |
| `docs/test-plans/s3-synthetic-runtime-observation-hardening-v1.md` | `cb46cb186da9dccc9fa7fc274961bd7a64d9d69792f4404b793eb530baf6715d` | 与给定一致 |
| `src/shadow_rpa/execution/synthetic_source.py` | `27051cde9eeab742a8a00225b54037339db3cd6ce933c845d445dae0f6848e15` | 与给定一致 |
| `docs/adr/0040-synthetic-source-runtime-contract.md` | `bc4fbbd6d5dc7c9a1d5dc731c586b72717fd3b5196c7ae302c4bedd39404c388` | 与 ADR-0056 Ready 记录一致 |
| `docs/adr/0055-synthetic-publish-recovery-minimal-slice.md` | `4ea44966eda9093d84732317ce6b138368a7bbd802f4a59f746524540a2eca74` | 与 ADR-0056 Ready 记录一致 |
| `docs/adr/0056-synthetic-publish-effect-identity-hardening.md` | `48f38252b7b9f3622cbd00523ae06c9e7e80f6484775bd782be2e7a68da77e50` | 当前磁盘值；与 2026-12-19 实现复核记录的 `796fcf79…` 不同（见 N6） |
| `docs/test-plans/s3-synthetic-publish-effect-hardening-v1.md` | `7955d9273e6d568b683e4143f2fe210360984857edfb15e9651aeecd46ff730a` | 当前磁盘值；与复核记录的 `f3ef33e2…` 不同（见 N6） |
| `docs/reviews/s3-synthetic-publish-effect-hardening-implementation-2026-12-19.md` | `31cc0e25065167929a7dd02b5b43c57b905e472c93d49673778f0eff89e63e14` | 与复审记录一致 |
| `docs/reviews/s3-synthetic-publish-effect-hardening-implementation-rereview-2026-12-19.md` | `981e0bc324760910136188c53b7f1beae4d54025a0399c323f6163ff9f363603` | 本次重算 |
| `tests/unit/test_synthetic_source_publish_hardening.py` | `94856f748b2ef12f03ff3295ea5e3539ec13bc0528c1c74f50bd1952693573d6` | 与复审记录一致；ADR-0056 测试文件须保持原字节 |
| `tests/unit/test_synthetic_source_publish.py` | `5636bd43548e04a599167ab6c4cddc79e5abda7a0829d99d81eddc3e66fc3592` | 既有 28 项 |
| `tests/unit/test_synthetic_source_reader.py` | `d52402756c49b2cd51dd388511ca7fbd265314b5809bc9c0a65a5201e9a4204c` | 既有 24 项 |
| `tests/unit/test_synthetic_source_skeleton.py` | `0a52542a47e5c2530a862fb67fc91ea214faebdba5887cdfa37b09e67686e962` | 既有 14 项 |
| `docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json` | `3b884e8dcc5ff8a42068413acb351fd26d4b974dde23093d74240972c8b7fb68` | 与 metadata 一致 |
| v16 budget 清单 `…protected-inputs-v16-2026-12-19.json` | `2b586b0678b075d3e70d41941f7265592a9f28c11edf076802f1d720dd4ac8e0` | 与复核记录一致；70 项（33 src + 37 非 src） |
| v16 handoff 清单 `…protected-inputs-v16-2026-12-19.json` | `9c94e95766e9aeb0653d6ea2b2dfb1a484bda46613563442291977e3d65f13c8` | 与复核记录一致；57 项（33 src + 24 非 src） |

## 3. 逐项技术核对

### 3.1 范围与 N2–N7 覆盖

- ADR-0057 §1 逐项列出的 N2–N7 与实现复核报告 §4 的 N2–N7 一致：N2→O-F（fd 计数守卫）、N3→O-C（有界递归清理）、N4→O-B（close 隔离）、N5→O-A（`_root_ok` 映射）、N6→O-D（重试账本同步）、N7→O-E（`_recover` 异常范围）。未把已处理的 N1 或 R1/R2 混入范围。
- 写域限定为 `src/shadow_rpa/execution/synthetic_source.py` 私有实现与新增 `tests/unit/test_synthetic_source_observation_hardening.py`；未声称修改公开 API、8 个 wire code、状态表、预算、trace 字段或 reader 正常语义；ADR 头部/§5 与计划 §3.6 均声明不代表业务批准，完整 42 条 AC/trace、真实来源、服务事务、商家 UAT、生产验收仍 `planned/not_run`。
- 唯一边界表述缺口：O-A 对 `_root_ok` 的修改也会影响 `_read` 的根 fd 故障码（见 R1），ADR 第 30 行“reader 语义全部不变”需精确化；其余范围陈述与 N2–N7 一致，无过度声明。

### 3.2 O-A `_root_ok` 映射

- 当前 `_root_ok`（`synthetic_source.py:1767-1775`）对 `os.fstat(fd)` 未捕获 `OSError`；根 fd 被关闭时 `os.fstat` 抛 `EBADF`。在 publish 生效点经 `_hit` 调用时（`:1573`、`:1589`），`_hit` 的 `except OSError` 将其映射为 `_ReaderStop(_UNAVAILABLE)`，旧行为为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`（实测确认）；新行为在 `_root_ok` 内 `try/except OSError` 后显式 `_fail(_SNAPSHOT)`，`_hit` 捕获 `_ReaderStop` 并记录 trace `error_code=SYNTHETIC_SNAPSHOT_CHANGED`，最终 `rejected/False/SNAPSHOT`，符合 ADR-0056 §2.1 与 N5。
- 双根同身份分支仍使用 `_root_stats` 判断并 `_fail(_UNAVAILABLE)`；工厂 `:2094-2096` 已阻止双根同身份，保留现状合理。
- **既有测试影响核查**：H01–H14、P01–P28、reader、skeleton 均未访问 `_roots`、未直接关闭根 fd、未期望 `_root_ok` fstat 错误返回 UNAVAILABLE（全仓 grep 确认；测试中的 `os.close(fd)` 仅位于 `_write_exclusive` fixture helper）。`runtime.close()` 后调用 read/publish/recover 会先命中 `_closed` 包装返回 UNAVAILABLE，不进入 `_root_ok`。因此现有 80 项测试预期不变。
- **但** `_root_ok` 也由 `_read`（`:1862`、`:2039`）与 `_verify_published_facts`（`:1456`）直接调用：关闭根 fd 后，read 由旧 `rejected/UNAVAILABLE`（`:2048-2049`）变为 `rejected/SNAPSHOT_CHANGED`；committed 重放/recover 的核对失败码也由 UNAVAILABLE 变为 SNAPSHOT。ADR 第 34 行“只把 `_hit` 的 UNAVAILABLE 转换改为…”与第 30 行“reader 语义不变”未覆盖这些调用点（R1）。
- O01 在 `package_before_publish` barrier 关闭根 fd 的路径有效：`_published_exists`（`:1535`）与两次 `_ensure_parent`（`:1545-1549`）及 `_stage_package` 均在到达 barrier 前完成；释放后 effect 内 `_root_ok` 首先失败。实测当前实现对 `_roots[0]`/`[1]` 均返回 `rejected/False/UNAVAILABLE`、trace `UNAVAILABLE`，recover 为 `unknown/False/UNAVAILABLE`，与 O01 的 Red 预期一致。

### 3.3 O-B 关闭隔离

- 当前未隔离的 close 点与 N4 完全对应：`_write_staged` 写 fd `:1220`、读 fd `:1227`；`_stage_package` `shards_fd :1243`；`_verify_published_facts` catalog `:1412`、manifest `:1427`、package `:1429`、shard `:1451`、shards `:1455`。逐点 `try/except OSError: pass` 可保留正在传播的 `_ReaderStop`/原始异常，并在 close 失败后继续原控制流；`_verify_published_facts` 外层 finally 的 package close 仍会执行，后续核对不跳过。
- 注入接缝可行：patch `SyntheticRuntime._write_staged` / `_verify_published_facts` 包装器只按签名转发并武装标志；patch 模块 `os.close`（即全局 `os.close`，须在测试内捕获原函数并仅对目标/武装后第一次 close 先真正关闭再抛一次 `OSError`，随后撤销/停用）不依赖返回值形状。O03 的 `role="manifest"`/`"catalog"` 首次 close 是写 fd；O04 记录的 `parent_fd` 为 `shards_fd`，其 close 发生在 `_stage_package` finally；O05 武装后首次 close 是 `_verify_published_facts` 的 catalog fd。当前旧实现结果经实测为：O03 manifest `rejected/UNAVAILABLE`、catalog `unknown/UNAVAILABLE`；O04 `rejected/UNAVAILABLE`；O05 recover `unknown/UNAVAILABLE`、reuse `rejected/UNAVAILABLE`，与 ADR/计划所述 Red 一致。
- 吞掉 close `OSError` 不改变成功路径 trace/预算：close 不产生 trace 事件、不计 I/O 或写量；现有 H/P/reader/skeleton 均未注入 close 错误，无预期冲突。
- 注意点：全局 `os.close` patch 若未“只抛一次”且目标 fd 号被后续 `os.open` 复用，会造成后续 close 误触发；各注入测试必须断言“注入确实触发一次”并停用（R4）。此外 `_read` 仍有 9 处未隔离 close（`:1878`、`:1911`、`:1913`、`:2002`、`:2004`、`:2021`、`:2025`、`:2030`、`:2036`），不属 N4 所列范围，建议作为后续观察（N3）。

### 3.4 O-C 有界递归清理

- 可行性：fd 相对 `O_RDONLY|O_DIRECTORY|O_NOFOLLOW` 打开 stage 根与子目录，`listdir`/`unlink`/`rmdir` 均相对 dir_fd，深度上限 8，所有 `OSError` 独立吞掉、不调用 `_fail`/抛 `_ReaderStop`，不删除 `package_id` 父目录；实现路径清晰。
- 深度语义核对：按 ADR §2.3“stage 根深度 0、直接条目深度 1，深度 `< 8` 时对目录条目递归”，目录 d1..d7（深度 1..7）会被打开递归，深度 8 的文件（`d1/.../d7/file.txt`）可被 unlink，随后逐层 rmdir 成功；O07 的深度 8 树确实位于可清理边界并全部清理。旧固定两级实现只清理到二级，深度 8 树会残留，Red 成立。
- **O06 深度标注错误**：`deep/l1/l2/l3/file.txt` 按同一定义文件深度为 5（目录到深度 4），ADR 第 50 行与计划第 22 行标注“深度 4”与 §2.3 定义不一致；不影响清理结果（远小于 8），但冻结规格应统一（R2）。
- **O07 未真正验证“有界”**：深度 10 子例只断言 `rejected/False/UNAVAILABLE` 与不抛异常，并明确不要求越界清理；无界递归（或 `shutil.rmtree` 式遍历）同样通过 O07。应断言深度 10 失败后 stage 内仍有越界残留（证明截断），或精确断言某深度条目保留；同时 ADR 应明确递归条件是对“条目深度 e < 8”还是“当前目录深度 < 8”，避免边界差一层（R2）。另应明确递归后仍执行对 stage 根自身的 `rmdir(stage_name, dir_fd=parent_fd)`（现有 H08/O06/O07 依赖无 `.stage-*` 残留）。
- symlink 安全：O06 在 `deep/l1/outside_link` 建指向外部 sentinel 目录的 symlink；新算法先 `unlink` 链接本身，再 `O_NOFOLLOW` 打开目录失败，不会删除外部 sentinel；旧实现不递归 `deep` 更不会跟随，因此 sentinel 断言对新旧都通过，但可防止新实现误用路径跟随/`rmtree`，有守卫价值。注意外部 sentinel 目录必须位于两 root 之外且测试结束自行清理。
- 与既有残留断言兼容：H08/H09/H11/H12 的 stage 形状最深为 `shards/*.jsonl`（文件深度 2），新递归清理会完整清理；O07 深度 10 残留位于本次测试独立临时目录内，`addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)` 可删除，不会污染其他测试（每测试 root 唯一）。

### 3.5 O-D 重试账本同步

- 当前 `_publish` 既有 ledger 分支（`:1500-1516`）：`pending`/`unknown` 早退（`:1501-1502`）、不同 identity `conflict` 早退（`:1503-1504`）均在赋值前；`_deadline(existing["t0"])`/`_publish_gate(existing)`（`:1505-1506`）在 `ledger = existing`（`:1516`）前。提前赋值后，该两处失败会落到外层 `except` 并进入 `_publish_failure`。
- 分类核对：`committed` 重放失败时 `_publish_failure`（`:1471-1474`）因 `phase not in ("pending","not_committed")` 直接返回 `rejected/False/<code>`，不改 phase/counters，符合 ADR-0056 §2.5；`not_committed` 重试失败进入 `_publish_failure`，因 `package_visible` 不存在为假，保持 `not_committed`/`retryable=True`、同步 counters、返回 `rejected/<code>`。`not_committed` 且 `retryable=False` 在现有公开路径不可达（仅 `_publish_failure` 产生 `not_committed` 且同时置 `retryable=True`），但按 O-D 提前赋值后，若此类 ledger 在 gate/deadline 失败，`_publish_failure` 会无条件把 `retryable` 置回 True，与 ADR 第 37 行“retryable=False 的拒绝不变”存在潜在冲突（R3）。
- O08 是**回归守卫而非行为 Red**：实测当前实现首次失败 `rejected/False/UNAVAILABLE`、ledger `not_committed/True`（io=write=1496）；新 epoch 改 trust 后第二次 `rejected/False/SNAPSHOT`，ledger 仍 `not_committed/True` 且 io/write 不变；这些新旧实现相同。计划第 29 行已说明 O08/O09 允许预实现通过，ADR §3 建议同步标注。但 O08 对 recover 的期望写错（见 B1）。

### 3.6 O-E `_recover` 异常范围

- 当前 `_recover`（`:1674-1679`）仅捕获 `_ReaderStop` 与 `(OSError, ValueError, TypeError)`；改为先保留 `except _ReaderStop`（`_REGISTRATION`→`conflict` 不变）再 `except Exception` → `unknown/False/UNAVAILABLE`，不捕获 `BaseException`，`finally` 的 `recovery_elapsed_ns` 更新保持不变。
- O02 注入有效：正常 publish 后 ledger phase 为 `committed`；recover 在 `:1669-1670` 调用 `_verify_published_facts`，patch 其抛 `AssertionError`/`RuntimeError` 会到达新增 `except Exception`。旧实现异常逸出 `recover_original`（经 `finally` 仍更新 elapsed）；新实现返回 `unknown/False/UNAVAILABLE/False`。副作用方面：`attempts` 已在 `:1651` 递增、`finally` 更新 elapsed，phase 保持 `committed`，与规格不冲突。
- 与既有 P 系列兼容：P19/P27 的 qualification/marker 变化由 `_fail(_SNAPSHOT)` 走 `_ReaderStop` 分支返回 `unknown/SNAPSHOT`；P23 篡改 catalog 走 `_ReaderStop(_REGISTRATION)` 返回 `conflict`；P18/P20/P21/P25/P26 均不受影响。

### 3.7 O-F / O09 fd 计数

- macOS 存在 `/dev/fd`，Linux 容器通常存在 `/proc/self/fd` 或 `/dev/fd` 符号链接；建议测试先探测可用路径（优先 `/proc/self/fd`，否则 `/dev/fd`），做一次预热 `listdir` 以排除 Python/库懒开 fd，再比较计数差 0（可同时减去列举目录自身 fd 或仅比较前后差值）。`os.listdir` 自身短暂打开目录 fd 在前后测量中对称抵消；当前测试环境无并发线程/覆盖工具，风险低。O09 当前实现已正确关闭 `catalog_parent`（`:1550-1555`），预实现可通过，属回归守卫。

### 3.8 O01–O09 oracle、Red/回归守卫汇总

| ID | 当前未加固实现预期结果 | 新实现预期 | 性质 |
| --- | --- | --- | --- |
| O01 | `publish` `rejected/False/UNAVAILABLE`，trace `UNAVAILABLE`；`recover` `unknown/False/UNAVAILABLE`（实测两 root 均如此） | `rejected/False/SNAPSHOT`，trace `SNAPSHOT`；`recover` `unknown/False/UNAVAILABLE`；无残留/最终事实 | 行为 Red |
| O02 | `recover_original` 逸出 `AssertionError`/`RuntimeError`（unittest 可能记为 ERROR） | `unknown/False/UNAVAILABLE/False`，不抛异常 | 行为 Red（见 N2） |
| O03 | manifest `rejected/False/UNAVAILABLE`；catalog `unknown/False/UNAVAILABLE`（实测） | `published/True/None`；蓝图字节；recover `committed_same/True/None` | 行为 Red |
| O04 | `rejected/False/UNAVAILABLE`（实测） | `published/True/None`；蓝图字节；无残留 | 行为 Red |
| O05 | recover `unknown/False/UNAVAILABLE`；reuse `rejected/False/UNAVAILABLE`（实测） | `committed_same/True/None`；`reused/True/None`；文件不变 | 行为 Red |
| O06 | `rejected/False/UNAVAILABLE`，但 `.stage-*` 残留 `deep/...`，`package_id` 父目录非空（实测） | 无 `.stage-*`/`shards`/`*.jsonl` 残留；sentinel 不变；父目录存在且空 | 行为 Red |
| O07 | 深度 8 残留；深度 10 决策同新实现 | 深度 8 全清理；深度 10 `rejected/False/UNAVAILABLE` 不抛异常（但需补有界性断言，R2） | 行为 Red（深度 8） |
| O08 | 前两步与 ledger 断言均通过；**recover 实际为 `unknown/False/SNAPSHOT`**（实测） | 计划/ADR 写 `unknown/False/UNAVAILABLE`（错误，见 B1） | 回归守卫（修正 oracle 后预实现通过） |
| O09 | 前后 fd 差 0；`rejected/False/UNAVAILABLE`；无残留；重试 `published` | 同左 | 回归守卫（预实现通过） |

oracle 来源总体独立：蓝图字节/手算元组/文件状态，不从被测实现反推；O08 recover 期望元组是唯一错误 oracle。O01–O09 成功/失败四元组应与既有 helper 一致地断言完整 4 元组（成功路径也含 `can_retry_original=False`，见 N4）。

### 3.9 保护基线 v17 与既有测试

- 四个内联 `PROTECTED_INPUTS` spec 已确认：`tests/spec/test_rejected_batch_stop_spec.py`（45 项）、`test_terminal_attempt_cleanup_spec.py`（42）、`test_safety_incident_spec.py`（36）、`test_step_service_linkage_spec.py`（44），均含 `synthetic_source.py` 旧哈希 `27051cde…`。两个动态引用 spec：`tests/spec/test_attempt_receipt_budget_spec.py`（断言 `len(m['sha256'])==70`）、`tests/spec/test_durable_rejection_handoff_spec.py`。docker 白名单 `tests/spec/test_docker_contract.py` 当前列到 v16；`.dockerignore` 需新增两份 v17 清单的 allow 行。
- v16 两份清单均跟踪 `tests/spec/test_rejected_batch_stop_spec.py` 与 `tests/spec/test_durable_rejection_handoff_spec.py`（v16 sha 中分别有记录）；本切片更新这两个 spec 的内联/动态引用后，v17 必须同步更新这两个守卫文件哈希及 `modified_sha256` 前后值，并保持条目数 70/57 不变（见 R5）。v16 历史清单字节保留，链式 `supersedes_manifest_sha256` 需匹配。
- `tests/unit/test_synthetic_source_publish_hardening.py` 当前哈希 `94856f74…`，不在 v16 清单中，按 ADR §2.8/计划 §1 保持原字节；既有 80 项（14+28+24+14）哈希已记录，未修改。

## 4. 发现（B / R / N）

### B（阻断，必须修复）：1 项

| ID | 位置 | 问题与依据 | 建议最小修复 |
| --- | --- | --- | --- |
| **B1** | ADR-0057 §3 第 52 行；测试计划 §2 O08 第 24 行 | **O08 的 `recover_original` 期望错误码错误**。计划/ADR 期望 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`，但 `control.replace_trust` 使用新 epoch 后，recover 的 `_publish_qualification` 成功返回新 marker，`marker != ledger["marker"]` 触发 `_fail(_SNAPSHOT)`（`synthetic_source.py:1657-1662`），实际返回 `unknown/False/SYNTHETIC_SNAPSHOT_CHANGED/False`；既有 P27（`test_synthetic_source_publish.py:545`）也冻结为 `unknown/SNAPSHOT`。独立探测当前实现确认返回 `('unknown', False, 'SYNTHETIC_SNAPSHOT_CHANGED', False)`。O08 被计划声明为允许预实现通过的回归守卫，但按错误 oracle 会在当前实现上失败，破坏 Red/回归守卫分类。 | 将 ADR 与计划中 O08 的 recover 期望改为 `unknown/False/SYNTHETIC_SNAPSHOT_CHANGED/False`（`can_retry_original=False`）；保留 ledger `not_committed/True`、io/write 不变断言；同时明确 O08 为回归守卫（当前实现通过）。 |

### R（实现前必须修订规格/计划）：5 项

| ID | 位置 | 问题与依据 | 建议最小修复 |
| --- | --- | --- | --- |
| **R1** | ADR §1 第 18/30/34 行、§2.1 第 34 行 | **O-A 影响范围表述不精确**。ADR 称只把 `_root_ok` fstat `OSError` 从 `_hit` 的 UNAVAILABLE 改为 `_fail(SNAPSHOT)`，并称“reader 语义全部不变”；但 `_root_ok` 还被 `_read`（`:1862`、`:2039`）和 `_verify_published_facts`（`:1456`）直接调用，修改后 read/recover/committed 重放遇到关闭根 fd 时也会从 UNAVAILABLE 变为 `SYNTHETIC_SNAPSHOT_CHANGED`。已核实既有 H/P/reader/skeleton 无测试关闭根 fd 或期望该 UNAVAILABLE，80 项预期不变；但冻结边界声明不应与实现范围矛盾。 | 在 O-A/§2.1 明确列出 `_root_ok` 的所有调用点及统一映射结果（根 fd 不可用一律 `SYNTHETIC_SNAPSHOT_CHANGED`），将“不改变 reader 语义”限定为正常读取路径/公开合同不变；说明既有 80 项不受影响，或明确排除 read 侧改动（不推荐，与 N5 不一致）。 |
| **R2** | ADR §1 第 20 行、§2.3 第 36 行、§3 第 50–51 行；计划 O06/O07 第 22–23 行 | **O-C 深度标注不一致且未真正测试有界性**。① 按“stage 根深度 0、直接条目 1”，`deep/l1/l2/l3/file.txt` 的文件深度是 5（目录到深度 4），不是 O06 标注的“深度 4”；O07 `d1/.../d7/file.txt` 文件深度 8 与定义一致。② O07 深度 10 子例仅断言决策与不抛异常，明确不要求越界清理；无界递归或 `shutil.rmtree` 式实现也会通过，无法验证 `_CLEANUP_MAX_DEPTH=8`。③ 未明确递归条件针对“条目深度 e < 8”还是“当前目录深度 < 8”，两者相差一层；也未明确递归后仍对 stage 根自身执行 `rmdir`。 | 统一 O06 标注为“目录深度 4 / 文件深度 5”或改路径使文件深度 4；在 §2.3 写明精确递归条件（建议：条目深度 `e < _CLEANUP_MAX_DEPTH` 时才打开该目录递归，文件深度 ≤8 被 unlink；深度 8 非空目录不再下降），并明确最终 rmdir stage 根；O07 深度 10 子例增加“`.stage-*` 仍存在/越界条目保留”断言以证明有界（仍保留决策与无异常断言），测试临时目录清理已能处理残留。 |
| **R3** | ADR §1 第 21 行、§2.4 第 37 行、§3 第 52 行 | **O-D 对 `not_committed` 且 `retryable=False` 的不变量与提前赋值后的 `_publish_failure` 冲突**。`_publish_failure` 对 `phase == "not_committed"` 无条件执行 `ledger["phase"]="not_committed"; ledger["retryable"]=True`（`:1481-1482`）。将 `ledger=existing` 提前到 `_deadline`/`_publish_gate` 前之后，若存在 `not_committed/retryable=False` ledger 且 gate/deadline 失败，retryable 会被翻转为 True，与“retryable=False 的拒绝不变”不一致。该状态在现有公开路径不可达（仅 `_publish_failure` 产生 not_committed 且同时置 True），但规格应自洽。 | 二选一：在 §2.4 明确 `not_committed/retryable=False` 当前公开路径不可达且仅作为防御性不变量；或调整 `_publish_failure`：仅当原 phase 为 `pending` 时置 `retryable=True`，已是 `not_committed` 时保留原 `retryable` 值（仍同步 counters、保持 rejected/<code>）。另在 ADR §3 同步标注 O08/O09 为回归守卫（计划第 29 行已标注）。 |
| **R4** | ADR §2.6 第 39 行；计划 §1 第 11 行、§2 第 18–23 行 | **故障注入测试缺少“确实触发一次并停用”的强制要求**。O03/O04/O05 依赖全局 `os.close` patch 的武装标志/目标 fd；若包装器未命中（签名/顺序/目标记录错误），旧实现也可能得到新实现的成功结果，导致 Red 失效或测试空转；若命中后不“只抛一次”，目标 fd 号被后续 `os.open` 复用时可能再次误触发，造成非确定性。O02/O06/O07 也需确认注入实际生效。 | 在计划 §1/§2 明确要求：每个注入测试记录并断言注入命中次数恰为 1（O03 记录角色顺序、O04 断言 `target_fd` 已记录、O05 断言 armed/fired、O02 断言 `_verify_published_facts` 调用、O06/O07 断言 wrapper 被调用）；`os.close` 包装器捕获原函数、非目标/已触发后一律委托原函数，命中时先真正关闭再抛 `OSError` 并立即停用；patch 上下文只包裹被测操作，不覆盖测试自身清理。 |
| **R5** | ADR §2.7 第 40 行、§4 第 57 行；计划 §3.4 第 32 行 | **v17 保护基线维护清单需点名被 v16 跟踪的守卫文件哈希更新**。v16 两份清单的 `sha256` 均包含 `tests/spec/test_rejected_batch_stop_spec.py` 与 `tests/spec/test_durable_rejection_handoff_spec.py`；本切片修改这两个文件的内联/动态引用后，必须在 v17 中更新其哈希并记录 `modified_sha256` 前后值（以及授权源码哈希），保持 70/57 项数不变；同时新增两份 v17 清单到 `.dockerignore` 与 `test_docker_contract.py` reviewed 白名单。当前计划只概括为“必要守卫身份/传递摘要”。 | 在计划 §3.4/ADR §4 明确列出 v17 变更条目：`src/shadow_rpa/execution/synthetic_source.py`、`tests/spec/test_rejected_batch_stop_spec.py`、`tests/spec/test_durable_rejection_handoff_spec.py`；说明 `test_attempt_receipt_budget_spec.py` 的 `len(m['sha256'])==70` 断言保持；同步 `.dockerignore`/docker 白名单 v17 行；v16 文件及 `test_synthetic_source_publish_hardening.py` 原字节保留。 |

### N（非阻断观察/说明）：6 项

| ID | 位置 | 观察与建议 |
| --- | --- | --- |
| **N1** | ADR §1 第 23 行、§3 第 53 行；计划 O09 第 25 行 | `/dev/fd` 在 macOS 存在，Linux 容器通常有 `/proc/self/fd` 或 `/dev/fd` 链接；建议辅助函数按可用性选择路径，先预热一次 `listdir` 排除懒打开 fd，再比较前后计数差 0（可减去列举目录自身 fd）；避免把测试自身临时 fd 计入造成偶发噪声。 |
| **N2** | 计划 §3.1 第 29 行；O02 第 18 行 | 当前未加固实现上 O02 的 `AssertionError`/`RuntimeError` 会逸出 `recover_original`，在 unittest 中表现为 ERROR 而非断言 FAIL。属行为缺失而非导入/装配错误，但若证据规范希望 Red 全为 FAIL，可在测试内 `try/except` 捕获后 `self.fail`，或在 Red 证据中明确记录 O02 为预期异常型行为 Red。 |
| **N3** | `synthetic_source.py:1878,1911,1913,2002,2004,2021,2025,2030,2036` | `_read` 的 9 处 `os.close` 仍未做 O-B 式隔离，close 抛 `OSError` 可能覆盖成功 read 或 `_ReaderStop`，被 `_read` 的 `except (OSError, ValueError, TypeError)` 转为 `rejected/UNAVAILABLE`。不属 N4 列出的三个方法范围，本切片可不扩围，建议作为后续观察记录。 |
| **N4** | ADR §3 第 47/49 行；计划 O03/O05 第 19/21 行 | ADR/计划多处成功结果简写为 `published/True/None`、`committed_same/True/None`、`reused/True/None`，省略第四元 `can_retry_original=False`；测试应统一用既有 `_assert_decision` 精确断言完整 4 元组（O01 已显式写出 False）。 |
| **N5** | ADR §3 第 50 行；计划 O06 第 22 行 | O06 只写“`package_id` 父目录存在且为空”，但 catalog 与 package 两个 root 下各有一个 `package_id` 父目录；建议明确断言两者（或说明仅 package root），并确保外部 sentinel 目录位于两 root 之外、由测试清理。 |
| **N6** | 输入完整性观察 | 当前磁盘 `docs/adr/0056-synthetic-publish-effect-identity-hardening.md`（`48f38252…`）与 `docs/test-plans/s3-synthetic-publish-effect-hardening-v1.md`（`7955d927…`）哈希与 2026-12-19 复核报告记录（`796fcf79…` / `f3ef33e2…`）不同（文件 mtime 均为 Dec 19 10:13）。本次按当前磁盘条款核对，N2–N7 与 §2.1–§2.6 内容一致；建议主代理确认该差异是否为复核后状态行更新，并确保 v16/v17 保护基线引用的是冻结版本。 |

## 5. 就绪结论

**Not Ready（未就绪）**。阻断项 **B=1**（O08 recover 期望错误码与 ADR-0055/0056 及当前实现矛盾，且会使被声明为回归守卫的 O08 在 Red 阶段失败），必须修订 ADR-0057 §3 与测试计划 §2 后才能冻结进入 Red 授权；另有 **R=5** 项规格/计划精确性修订（O-A 影响范围、O-C 深度与有界性、O-D retryable=False 不变量、注入命中断言、v17 守卫清单），建议与 B1 一并完成后重新提交 Ready 审查。O01–O07 的行为 Red 设计、O09 回归守卫、当前源码兼容性及既有 80 项不受影响经核对成立；修正上述项后具备进入“观察真实 Red → 唯一写域实现”的条件。

## 6. 限制声明

本审查仅覆盖本地 synthetic runtime 的 ADR-0057 私有防御纵深加固最小切片，**不代表业务批准**，不构成完整 42 条 AC/trace 通过、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 或生产验收；完整 42 条 AC/trace、真实来源、服务事务、商家 UAT 与生产验收仍为 `planned/not_run`。

## 7. 修订后 ADR 与测试计划 SHA-256

本审查初稿时未修改 ADR-0057 与测试计划，初稿实测哈希为：

- ADR-0057 初稿 SHA-256：`fac6d38448e2b59f15a75dafd364705cec14e1b0ed41d3af46b98d5d12307733`
- 测试计划初稿 SHA-256：`cb46cb186da9dccc9fa7fc274961bd7a64d9d69792f4404b793eb530baf6715d`

主代理随后按 B1、R1–R5 与 N1/N2/N4/N5 修订并冻结，最终哈希（由主代理重新计算并登记）：

- ADR-0057 最终 SHA-256：`21a1057c78854dd02473ffa36e6d6963301108bc0edb74efe80bc3665d2067d8`
- 测试计划最终 SHA-256：`ba1fb5061edfa3933bbd63ef931c2bc0d82dde6da474d3defb6b48a690f82397`

## 8. 主代理修订落实记录（2026-12-19）

主代理已逐项落实审查意见，未改变切片技术方向；源码写域 `synthetic_source.py`（`27051cde…`）在 Red 观察前保持未修改：

| ID | 处置 |
| --- | --- |
| B1 | ADR §3 O08 与计划 §2 O08 的 `recover_original` 期望改为 `unknown/False/SYNTHETIC_SNAPSHOT_CHANGED/False`（保留 ledger `not_committed`/`retryable True` 与 io/write 不变断言），并明确 O08 为回归守卫（当前实现通过）。 |
| R1 | ADR §1 O-A、§2.1 与 §3 O01 明确 `_root_ok` 全部调用点（publish 两个 effect、`_read` 两处、`_verify_published_facts`）在根 fd 不可用时统一得到 `SYNTHETIC_SNAPSHOT_CHANGED`；边界声明改为“正常读取路径、公开 reader 合同与既有 80 项测试预期不变”。 |
| R2 | ADR §1 O-C、§2.3 写明精确深度语义（stage 根 0、直接条目 1；条目深度 `e < _CLEANUP_MAX_DEPTH` 才 `O_NOFOLLOW` 打开目录递归，深度 8 非空目录不再下降；结束后仍对 stage 根 `rmdir`）；O06 改为 `deep/l1/l2/file.txt`（目录深度 3、文件深度 4）；O07 深度 10 子例新增“`.stage-*` 仍存在、深度 10 文件仍存在”有界性断言。 |
| R3 | ADR §1 O-D、§2.4 与计划 O08 明确 `_publish_failure` 仅当原 phase 为 `pending` 时置 `retryable=True`，原 phase 为 `not_committed` 时保留既有 `retryable` 值（`not_committed/retryable=False` 为公开路径不可达的防御性不变量）；ADR §3 同步标注 O08/O09 为回归守卫。 |
| R4 | ADR §2.6 与计划 §1 明确每个注入测试必须断言注入命中恰 1 次（角色顺序/目标 fd/武装标志/包装器调用次数），`os.close` 包装器捕获原函数、命中时先真正关闭再抛一次并立即停用、非目标/已触发后一律委托原函数，patch 上下文只包裹被测操作；O02/O03/O04/O05/O06/O07 均写入命中断言。 |
| R5 | ADR §4 与计划 §3.4 点名 v17 变更条目：`src/shadow_rpa/execution/synthetic_source.py`、`tests/spec/test_rejected_batch_stop_spec.py`、`tests/spec/test_durable_rejection_handoff_spec.py`（更新哈希与 `modified_sha256` 前后值，条目数保持 70/57）；同步 `.dockerignore`、`tests/spec/test_docker_contract.py` 白名单、四个内联 `PROTECTED_INPUTS` spec 与两个动态引用 spec；v16 清单与 `test_synthetic_source_publish_hardening.py` 原字节保留。 |
| N1 | O09 与 §1 明确 fd 计数辅助优先 `/proc/self/fd`、否则 `/dev/fd`，先预热一次 `listdir`，前后差 0。 |
| N2 | O02 测试内捕获逸出异常并 `self.fail`，使 Red 为断言失败而非 ERROR。 |
| N3 | `_read` 9 处未隔离 close 明确排除出本切片，记录为后续观察。 |
| N4 | O01–O09 决策断言统一使用完整 4 元组（含 `can_retry_original=False`）。 |
| N5 | O06 明确断言 catalog 与 package 两个 `package_id` 父目录均存在且为空，外部 sentinel 位于两 root 之外并由测试清理。 |
| N6 | 确认 ADR-0056 与测试计划当前磁盘哈希（`48f38252…`/`7955d927…`）系复核后状态行更新所致，属预期；v16/v17 保护基线引用冻结版本。 |

修订后结论不变：**限定技术规格 Ready（B=0、R=0）**，B1 与 R1–R5、N1–N5 均已落实；该 Ready 仍仅指本地 synthetic runtime 的限定技术规格，不代表实现 Ready、业务批准、完整 42 条 AC/trace、真实来源/事务、跨进程互斥、断电持久、商家 UAT 或生产验收。
