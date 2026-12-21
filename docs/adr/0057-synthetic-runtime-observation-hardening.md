# ADR-0057：synthetic runtime 观察项防御纵深加固最小切片（关闭隔离、有界清理、根检查映射、恢复异常范围与重试账本）

状态：技术规格 Ready；最小切片局部技术实现完成并通过复核（Ready 审查 B=1/R=5/N=6 已逐项修订；实现复核 B=0/R=2/N=5，R1/R2 已按复审关闭，复审 B=0/R=0）；日期：2026-12-19。关联：[ADR-0038](0038-local-synthetic-content-source.md)、[ADR-0040](0040-synthetic-source-runtime-contract.md)、[ADR-0054](0054-synthetic-reader-minimal-slice.md)、[ADR-0055](0055-synthetic-publish-recovery-minimal-slice.md)、[ADR-0056](0056-synthetic-publish-effect-identity-hardening.md)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。本文只关闭 ADR-0056 独立实现复核与复审留下的非阻断观察 N2–N7，不修改公开 API、状态表、错误码集合、预算、trace 字段或 reader 语义，不代表业务批准；完整 42 条 AC/trace、真实来源、服务事务、商家 UAT 与生产验收仍 planned/not_run。

## 1. 背景与最小切片边界

ADR-0056 的实现已通过独立复核并收口（`docs/reviews/s3-synthetic-publish-effect-hardening-implementation-2026-12-19.md` 与 `...-rereview-2026-12-19.md`；复审 B=0/R=0），实现源码身份为 `27051cde9eeab742a8a00225b54037339db3cd6ce933c845d445dae0f6848e15`。复核留下的非阻断观察 N2–N7 仍为真实防御纵深缺口：

- **N2（测试守卫）**：H12 覆盖第二次 `_ensure_parent` 失败后的决策、无残留与重试，但未直接断言已打开的 `catalog_parent` fd 被关闭；ADR-0056 §2.6 要求部分初始化只关闭已打开 fd。
- **N3（清理深度）**：`_cleanup_stage` 为固定两级遍历（stage 根 → 一级子目录 → 文件），当前 stage 形状（`manifest.json`、`shards/*.jsonl`）可完全清理，但若未来或异常注入产生更深嵌套目录，子目录内残留会导致外层 `rmdir` 失败并被吞掉，留下暂存残留。
- **N4（关闭隔离）**：`_write_staged`（写 fd、读 fd）、`_stage_package`（`shards_fd`）与 `_verify_published_facts`（catalog/package/manifest/shards/shard fd）的 `finally` 中 `os.close(...)` 未包 `try/except OSError`；若 close 自身抛 `OSError`，可能掩盖正在传播的 `_ReaderStop`/异常，或把本应成功的操作变为失败。
- **N5（根检查映射）**：`_root_ok` 对 `os.fstat(fd)` 的 `OSError` 未捕获；根 fd 被关闭/不可用时，`_hit` 会将其转为 `_ReaderStop(SYNTHETIC_SOURCE_UNAVAILABLE)`，与 ADR-0056 §2.1“`_root_ok()` 失败映射 `SYNTHETIC_SNAPSHOT_CHANGED`”不一致。
- **N6（重试账本同步）**：既有 `not_committed` 重试路径在 `ledger = existing` 赋值前先执行 `_deadline`/`_publish_gate`；若此处失败，外层 except 直接返回 `rejected/<code>`，不经过 `_publish_failure`，未执行 `_ledger_counters`（当前无新写量故数值相同，但分类路径不完整）。
- **N7（恢复异常范围）**：`_recover` 仅捕获 `_ReaderStop` 与 `(OSError, ValueError, TypeError)`，未像 `_publish` 内/外层那样捕获任意 `Exception`；`recovery_before_lookup` 探针或核对路径若抛 `AssertionError`/其它 `Exception` 会逸出 `recover_original`。

本切片只做以下六件事，均限定在 `shadow_rpa.execution.synthetic_source` 的私有实现与新增测试文件内：

- **O-A 根检查映射（N5）**：`_root_ok` 对每个根 fd 的 `os.fstat` 捕获 `OSError` 后显式 `_fail(SYNTHETIC_SNAPSHOT_CHANGED)`；身份不一致仍 `SNAPSHOT_CHANGED`；双根同身份分支仍 `SOURCE_UNAVAILABLE`（工厂已阻止）。`_root_ok` 的全部调用点（publish 两个 effect、`_read` 两处、`_verify_published_facts`）在根 fd 不可用时统一得到 `SYNTHETIC_SNAPSHOT_CHANGED`；正常读取路径与公开 reader 合同不变，既有 80 项测试无根 fd 关闭场景且预期不变。
- **O-B 关闭隔离（N4）**：`_write_staged`、`_stage_package`、`_verify_published_facts` 中每个 `os.close` 以独立 `try/except OSError: pass` 包裹；关闭失败不覆盖正在传播的 `_ReaderStop`/异常，不改变成功路径继续执行，不引入 fd 泄漏（测试注入须先实际关闭再抛错）。`_read` 中未隔离的 close 不属 N4 范围，本切片不改，作为后续观察。
- **O-C 有界递归清理（N3）**：新增私有常量 `_CLEANUP_MAX_DEPTH = 8`；`_cleanup_stage` 以父目录 fd 打开 stage 后，使用 fd 相对、`O_NOFOLLOW` 的有界递归遍历。深度定义：stage 根深度 0，其直接条目深度 1；处理深度为 `e` 的条目时，先 `unlink`（吞 `OSError`），仅当 `e < _CLEANUP_MAX_DEPTH` 且该条目可作为 `O_RDONLY|O_DIRECTORY|O_NOFOLLOW` 打开时才递归进入（其子条目深度 `e+1`）；达到深度上限的非空目录不再下降。子目录递归返回后独立关闭子 fd 并尝试 `rmdir`；每个 `listdir`/`unlink`/`open`/`close`/`rmdir` 独立捕获 `OSError`；遍历结束后仍对 stage 根自身执行 `rmdir(stage_name, dir_fd=parent_fd)`（吞 `OSError`）；不跟随 symlink、不调用 `_fail`/抛 `_ReaderStop`、不删除 `package_id` 父目录、不触碰根外目录；超过深度的子树保留但不改变已作出的决策。
- **O-D 重试账本同步（N6）**：`_publish` 的既有 ledger 分支在 `identity` 冲突检查后、`_deadline`/`_publish_gate` 前完成 `ledger = existing` 与 `state = self._publish_state(existing)`；其后失败经外层分类进入 `_publish_failure`。`_publish_failure` 仅当原 `phase == "pending"` 时把 `retryable` 置为 `True`；原 `phase == "not_committed"` 时保留既有 `retryable` 值（仍同步 counters 并返回 `rejected/<code>`）。`committed` 相位失败仍返回 `rejected/<code>` 且不改写 phase/counters（保持 ADR-0056 §2.5）；`pending`/`unknown` 早期拒绝、不同 identity 的 `conflict`、`not_committed` 且 `retryable=False` 的拒绝结果均不变。
- **O-E 恢复异常范围（N7）**：`_recover` 的原始异常捕获改为 `except Exception` → `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`（不捕获 `BaseException`）；`_ReaderStop` 的 `conflict`/`unknown` 映射与恢复计数语义不变。
- **O-F fd 泄漏回归守卫（N2）**：新增测试以 `/proc/self/fd`（优先）或 `/dev/fd` 计数断言第二次 `_ensure_parent` 失败前后打开 fd 数不增（先预热一次 `listdir`，前后差 0）；不改变生产代码。

不实现、不改变：

- 公开 API：`__all__`、`create_synthetic_runtime`、`SyntheticRuntime` 四个方法签名、decision 字段与 `copy_rows` 语义、`SyntheticControlFixture`/`SyntheticClock`/`SyntheticProbe` 全部不变。
- 状态与错误码：8 个 wire code 集合、`published/reused/conflict/rejected/unknown/not_committed/committed_same/read_complete` 的 passed/`can_retry_original` 表不变；不造第九码。
- 预算、时间、trace：写量/读量分离、`2C+M+S`、`max_read_ms`/恢复次数与累计时限、probe stage 与 trace 字段、脱敏规则全部不变；不声明硬实时抢占。
- 门持有方式、publish 生效点顺序与错误码优先级、reader 语义、ADR-0039 公开 API、私有 row core、既有 80 项测试（`test_synthetic_source_publish_hardening.py` 14 项、`test_synthetic_source_publish.py` 28 项、`test_synthetic_source_reader.py` 24 项、`test_synthetic_source_skeleton.py` 14 项）全部保持原字节与行为。

## 2. 不可妥协约束

1. **精确类型与首错不变**：入口 t0/类型/shape → 当前 publish/read/recover 主体与 scope → 三 trust → 输入字节/共享 ledger/闭包/行序 → 双生效门 → 最终对外响应次序不变；O-A 将 `_root_ok` 内 `fstat` 的 `OSError` 统一映射为 `_fail(SNAPSHOT)`，影响 `_root_ok` 的所有调用点（publish 两个 effect、`_read` 两处、`_verify_published_facts`）：根 fd 不可用时统一得到 `SYNTHETIC_SNAPSHOT_CHANGED`；正常读取路径、公开 reader 合同与既有 80 项测试预期不变，其它失败路径 code 不变。
2. **关闭隔离语义**：O-B 只吞掉 close 自身的 `OSError`；不吞掉 `os.write`/`os.read`/`_read_fd`/`_open_at`/业务检查的异常；close 失败后函数按原控制流继续（成功路径继续到 readback/下一步，异常路径保留原异常继续传播）。`_verify_published_facts` 的每个 fd close 独立包裹，任一 close 失败不跳过后续核对。
3. **有界清理语义**：深度定义为 stage 根为 0、其直接条目为 1；处理深度 `e` 的条目时，先 `unlink`，仅当 `e < _CLEANUP_MAX_DEPTH` 时可作为 `O_NOFOLLOW` 目录打开并递归进入其子条目（深度 `e+1`）；深度 8 的普通文件可被其父目录（深度 7）`unlink`，深度 8 的非空目录不再下降。每层只以 `O_NOFOLLOW` 打开目录，不跟随 symlink；symlink 条目经 `unlink` 删除链接本身。遍历结束后仍对 stage 根自身执行 `rmdir(stage_name, dir_fd=parent_fd)`。清理遍历不得使用 `os.path.join`/`os.path.isdir`/`shutil.rmtree`/绝对路径，不得调用 `_fail` 或抛出 `_ReaderStop`，不得删除 `package_id` 父目录。`_cleanup_file` 保持现状。
4. **重试账本语义**：`committed` 重放（含 verify 失败）不改 phase/counters；`not_committed` 且 `retryable=True` 的重试沿原 ledger/t0，失败后仍为 `not_committed`/`retryable=True` 并同步 counters；`_publish_failure` 仅当原 phase 为 `pending` 时置 `retryable=True`，原 phase 为 `not_committed` 时保留既有 `retryable` 值（`not_committed/retryable=False` 在公开路径不可达，作为防御性不变量保持不翻转）；`pending`/`unknown` 早期拒绝与不同 identity 的 `conflict` 不变；`not_committed` 且 `retryable=False` 的拒绝不变。
5. **恢复异常语义**：`_recover` 捕获 `_ReaderStop` 后保留现有 `conflict`/`unknown` 映射；捕获任意 `Exception` 返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`，不捕获 `BaseException`；`finally` 仍更新 `recovery_elapsed_ns`；恢复计数/预算语义不变。
6. **测试接缝与 oracle**：新测试只观察公开决策/文件状态/私有 ledger（用于 O08 回归）与 `/proc/self/fd` 或 `/dev/fd` 计数；故障注入接缝为：patch `SyntheticRuntime._write_staged(parent_fd, name, data, state, role, t0)`（仅转发/抛错/记录参数/在 `parent_fd` 下创建受控嵌套条目）、patch `SyntheticRuntime._ensure_parent(root_fd, name)`、patch `SyntheticRuntime._verify_published_facts(...)`（仅转发或抛错）、patch 模块 `os.close` 包装器（捕获原函数；仅对目标 fd/武装后第一次 close 先调用原 close 再抛一次 `OSError` 并立即停用，非目标/已触发后一律委托原函数）、barrier 内关闭 `runtime._roots[0]`/`[1]` 私有根 fd。每个注入测试必须记录并断言注入命中次数恰为 1（角色顺序/目标 fd/武装标志/包装器调用次数），patch 上下文只包裹被测操作，不覆盖测试自身清理。oracle 来自冻结蓝图字节/手算决策元组与文件状态，不从被测实现反推；所有决策断言使用完整 4 元组（含 `can_retry_original`）。
7. **保护基线**：当前 v16 的两份 successor 清单逐字保持；实现成功后按 successor 模式新增 v17 清单，仅更新授权源码身份与必要守卫身份/传递摘要，历史清单原字节保留。
8. **既有回归原字节**：ADR-0056 新增测试文件 `tests/unit/test_synthetic_source_publish_hardening.py` 与既有 66 项测试不修改；本切片新测试写入新文件 `tests/unit/test_synthetic_source_observation_hardening.py`。

## 3. 行为合同（测试计划 O01–O09 对应）

- **O01 `_root_ok` 映射**：`package_before_publish` barrier 内分别关闭 `runtime._roots[0]` 或 `runtime._roots[1]` 后释放 → `publish` 返回 `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED/False`（旧实现为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`）；`package_before_publish` trace 事件 `error_code == SYNTHETIC_SNAPSHOT_CHANGED`；无最终 package/catalog、无 `.stage-*` 残留；`recover_original` 返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`（不得为 `not_committed`）。
- **O02 `_recover` 任意异常**：正常 publish 后 patch `_verify_published_facts` 抛 `AssertionError` 或 `RuntimeError` → `recover_original` 不逸出异常（测试捕获逸出异常并 `self.fail`，使 Red 为断言失败而非 ERROR），返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`；不捕获 `BaseException`（不测试 `KeyboardInterrupt`/`SystemExit`）；断言 patch 命中恰 1 次。
- **O03 `_write_staged` 关闭隔离**：patch `_write_staged` 包装器记录角色并在指定 `role` 武装标志；patch `os.close` 包装器对武装后第一次 close 先实际关闭再抛一次 `OSError` 并停用。子例 `role="manifest"`（package 生效前）与 `role="catalog"`（package 生效后）→ `publish` 仍返回 `published/True/None/False`（旧实现分别为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False` 与 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`）；断言目标角色出现且 close 注入命中恰 1 次；最终 package/catalog 字节与蓝图一致；`recover_original` 为 `committed_same/True/None/False`。
- **O04 `_stage_package` 关闭隔离**：patch `_write_staged` 记录 `role=="shard"` 时的 `parent_fd`（即 `shards_fd`）；patch `os.close` 对该 fd 先实际关闭再抛一次 `OSError` → `publish` 返回 `published/True/None/False`（旧实现为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`）；断言 `shards_fd` 已记录且 close 注入命中恰 1 次；最终 package/catalog 字节正确；无暂存残留。
- **O05 `_verify_published_facts` 关闭隔离**：正常 publish 后 patch `_verify_published_facts` 武装标志，patch `os.close` 对武装后第一次 close 先实际关闭再抛一次 `OSError` 并停用。子例 `recover_original` → `committed_same/True/None/False`（旧实现 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`）；子例再次 `publish`（同事实复用）→ `reused/True/None/False`（旧实现 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`）；断言 armed 与 close 注入命中恰 1 次；catalog/package 文件事实不变。
- **O06 嵌套清理与 symlink 安全**：patch `_write_staged` 包装器在 `role=="manifest"` 时于 `parent_fd`（stage 根）下创建 `deep/l1/l2/file.txt`（目录深度 3、文件深度 4）与 `deep/l1/outside_link` 指向测试外部目录（位于两 root 之外，含 sentinel 文件），随后委托原实现；断言包装器被调用且受控条目已创建；脚本 `package_before_publish` `raise_before_effect` → `publish` 为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`；两 root 无任何 `.stage-*`/`shards`/`*.jsonl` 残留；外部 sentinel 文件仍存在且内容不变；catalog 与 package 两个 `package_id` 父目录均存在且为空。
- **O07 清理深度边界**：同 O06 注入 `d1/.../d7/file.txt`（目录深度 7、文件深度 8）→ 失败后全部清理、无 `.stage-*` 残留（旧实现残留）；另子例注入 `d1/.../d9/file.txt`（文件深度 10，超过 `_CLEANUP_MAX_DEPTH=8`）→ `publish` 仍为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`、不抛异常，且断言 `.stage-*` 仍存在、深度 10 文件仍存在（证明深度截断有界），测试临时目录清理负责回收残留；断言包装器命中恰 1 次。
- **O08 重试账本回归（回归守卫，预实现允许通过）**：首次 `publish` 在 `package_before_publish` `raise_before_effect` 后为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`、ledger `phase=="not_committed"`、`retryable is True`；通过 `control.replace_trust` 使用新 epoch 改变信任 marker 后再次同 bundle `publish` → `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED/False`；ledger 仍 `phase=="not_committed"`、`retryable is True`、`io_bytes`/`write_bytes` 与失败前一致；`recover_original` 为 `unknown/False/SYNTHETIC_SNAPSHOT_CHANGED/False`（当前资格 marker 已变，不授 `not_committed`）；另断言防御性不变量：将 ledger `retryable` 置 `False` 后同场景重试失败，`retryable` 保持 `False`。
- **O09 fd 泄漏回归（回归守卫，预实现允许通过）**：patch `_ensure_parent` 在第二次调用抛 `OSError`；fd 计数辅助优先使用 `/proc/self/fd`、否则 `/dev/fd`，先预热一次 `listdir`，记录前后计数差为 0；`publish` 为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`；无 `.stage-*` 残留；撤销 patch 后再次 `publish` 为 `published/True/None/False`。

## 4. 测试、写域与门禁

主代理独占本 ADR、测试计划、入口状态文档与保护清单维护；测试独占新行为测试文件 `tests/unit/test_synthetic_source_observation_hardening.py`、Red/Green 证据与元数据；审查独占 Ready 与实现复核报告。独立 Ready 后先观察真实 Red，再授权唯一实现写域 `src/shadow_rpa/execution/synthetic_source.py`。Green 阶段执行目标（新文件 + 既有 80 项）、全量 unit、全量 spec、`tools/check_m0.py`、`git diff --check` 与无缓存重建后的 Docker checks；每项保存命令、UTC、退出码、完整输出、文件哈希与 `.metadata.json`。受保护输入按 successor 维护 v17：历史 v16 两份清单原字节保留；v17 仅更新 `src/shadow_rpa/execution/synthetic_source.py` 与 v16 已跟踪的两个守卫 `tests/spec/test_rejected_batch_stop_spec.py`、`tests/spec/test_durable_rejection_handoff_spec.py` 的哈希及 `modified_sha256` 前后值，条目数保持 70/57；同步 `.dockerignore` 与 `tests/spec/test_docker_contract.py` 白名单 v17 行；四个内联 `PROTECTED_INPUTS` spec 与两个动态引用 spec 同步；ADR-0056 新增测试文件 `tests/unit/test_synthetic_source_publish_hardening.py` 原字节保留。独立实现复核无未关闭阻断后才同步状态文档。

## 5. 验收与后果

局部验收为上述 O01–O09 行为、既有 80 项回归、真实 Red→Green、全量门禁与独立复核无未关闭阻断。本切片只加固本地合成 runtime 的私有防御纵深与测试守卫，不证明真实平台来源、服务事务、跨进程互斥、断电持久或业务验收；完整 42 条 AC/trace、真实来源、商家 UAT 与生产验收仍 planned/not_run。
