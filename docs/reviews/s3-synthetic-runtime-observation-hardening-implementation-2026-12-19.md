# S3.25 synthetic runtime 观察项加固（ADR-0057）独立实现复核报告

## 1. 头部、角色与边界

- **切片**：ADR-0057“synthetic runtime 观察项防御纵深加固最小切片（关闭隔离、有界清理、根检查映射、恢复异常范围与重试账本）”，对应 O-A–O-F / O01–O09，关闭 ADR-0056 复核观察 N2–N7。
- **角色**：独立实现复核（SDD/TDD 门禁），不是实现者或测试作者。
- **日期**：2026-12-19。
- **审查范围**：重算冻结输入、实现、测试、保护清单与全部证据哈希；核对 metadata 与证据真实性；逐项核对 O-A–O-E / O-F 实现及 O01–O09 测试是否精确满足 ADR-0057 与测试计划；检查公开 API、状态表、8 个 wire code、预算、trace、reader 正常语义、既有 80 项原字节；检查 v17 保护清单迁移；独立复跑目标测试、全量 unit、全量 spec、`tools/check_m0.py`、`git diff --check`，并做针对性行为探测。
- **修改约束**：除本报告外，**未修改**任何源码、测试、文档、证据、metadata、清单或配置文件；探测脚本均以 `.venv/bin/python -B` 在临时目录运行并删除。
- **边界声明**：本报告只覆盖本地 synthetic runtime 的 ADR-0057 私有防御纵深加固最小切片，**不代表业务批准**，不构成完整 42 条 AC/trace 通过、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 或生产验收；这些仍为 `planned/not_run`。

## 2. 重算 SHA-256

以下均由本角色在 `/Users/jj/ai-project/lunwenxiugai/shadow-rpa` 重新计算（`shasum -a 256` / `hashlib.sha256`）；v17/v16 清单条目按 `protected_input_bytes` 归一化后校验。

| 产物 | 重算 SHA-256 | 核对结论 |
| --- | --- | --- |
| `docs/adr/0057-synthetic-runtime-observation-hardening.md` | `21a1057c78854dd02473ffa36e6d6963301108bc0edb74efe80bc3665d2067d8` | 与给定一致 |
| `docs/test-plans/s3-synthetic-runtime-observation-hardening-v1.md` | `ba1fb5061edfa3933bbd63ef931c2bc0d82dde6da474d3defb6b48a690f82397` | 与给定一致 |
| `docs/reviews/s3-synthetic-runtime-observation-hardening-ready-2026-12-19.md` | `67b0bb35f0c85186c66c4817dcd11e5edf593eb2b25f2ef3a4474c399b51d3bc` | 与各 metadata 记录一致 |
| `docs/adr/0040-synthetic-source-runtime-contract.md` | `bc4fbbd6d5dc7c9a1d5dc731c586b72717fd3b5196c7ae302c4bedd39404c388` | 与 Ready 记录一致 |
| `docs/adr/0055-synthetic-publish-recovery-minimal-slice.md` | `4ea44966eda9093d84732317ce6b138368a7bbd802f4a59f746524540a2eca74` | 与 Ready 记录一致 |
| `docs/adr/0056-synthetic-publish-effect-identity-hardening.md` | `48f38252b7b9f3622cbd00523ae06c9e7e80f6484775bd782be2e7a68da77e50` | 与 Ready 当前磁盘记录一致 |
| `src/shadow_rpa/execution/synthetic_source.py`（当前） | `f5beb7ded3a9635717929b8c52f67a3a90ad36cf8345f06ff53cef7a3018957e` | 与给定一致 |
| `src/shadow_rpa/execution/synthetic_source.py`（旧基线） | `27051cde9eeab742a8a00225b54037339db3cd6ce933c845d445dae0f6848e15` | 磁盘已为加固版；Red metadata 记录该旧身份，Red 证据 traceback 行号（如 `_recover:1669`）与当前源码（`:1691`）不同，符合旧源码运行痕迹 |
| `tests/unit/test_synthetic_source_observation_hardening.py` | `05ffc92640b2d5aa12a946a163675de3fcaa35e30c66262782eb3903c9e6d24b` | 与给定一致 |
| `docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json` | `3b884e8dcc5ff8a42068413acb351fd26d4b974dde23093d74240972c8b7fb68` | 与各 metadata 记录一致 |
| v17 budget 清单 | `f43d8b6574a84f4732e664adc3977f082090bc44c2e03b7e65cd83f44bdf37c8` | 与给定一致 |
| v17 handoff 清单 | `a708dddf112d32302457e7f7fe2169440eeb2ff215bc356c4152df9e170fd583` | 与给定一致 |
| v16 budget 清单 | `2b586b0678b075d3e70d41941f7265592a9f28c11edf076802f1d720dd4ac8e0` | 与 Ready 记录一致，v17 `supersedes_manifest_sha256` 匹配 |
| v16 handoff 清单 | `9c94e95766e9aeb0653d6ea2b2dfb1a484bda46613563442291977e3d65f13c8` | 与 Ready 记录一致，v17 `supersedes_manifest_sha256` 匹配 |

### 2.1 证据 txt 与 metadata 重算

| 证据 | txt SHA-256 | metadata SHA-256 | metadata 记录一致性 |
| --- | --- | --- | --- |
| red | `a790cc086b03fdece581be75ca382b86fcf24a5e30d96adb887cbdf2d081b7bf` | `0a93c72f9735f17f864d9d0998631a8efe85c5eb171102bacfc338d0c7778a36` | 记录旧源码 `27051cde…`、9 tests/11 failures/0 errors，证据一致；`post_red_hardened_source_sha256=f5beb7de…` 正确 |
| targets | `c207127fee161f874931e446bae71d93b42209a77a8a09fab3ca7a364c82cb46` | `a090b2779479f3ea94547bb877995c43134e8170892581e43c1de746ead2664a` | 89 tests OK，一致 |
| full-unit-green | `59766ca391d7f13e6d0269b6b992dc5721f3fd62a8724e500a23e3ace63345df` | `39cb102432661bcb86744c0353703cbffa394bcce28d3cd4010615436b0bb31c` | 1120 tests OK，一致 |
| full-spec-green | `3da33130533c998070a2ee39f883fe4ea65393ab7fc630dad10d28ed4703b6bf` | `5dfc68430f1c4df7158a361f9d35907f7eee695ad37f237017d98e58331f7d00` | 764 tests OK，一致 |
| m0-green | `64a5c7a5b9a51f0c0741617d60f5df5780714bf882784b6c2c1046b06e8afd49` | `daa35b41417892090782c8700af65b9b3c931747cca5b8a9807d96d5c440ca46` | **metadata `result` 记为 `ok=403`，但证据 txt 实际为 `SUMMARY ok=406 warnings=1 failures=0`；见 R1** |
| diff-check | `12f4dd9c8115cae1575255524952b9bfb4a33f29de546259003fbc6d501c9633` | `5372628911d773d5ad241525bffd7e011e11d27f4479d1926c86c33add15e13d` | exit 0，一致 |
| docker-checks | `6004ef37463153b5d8b8fd8946689801a1fd7057ba458feab4bfee3b58a77966` | `90cab4ce21a98002aea7de7368e5b3a46cb81fca52d7d8a7f6a10bc2fd320cdd` | 219 ok / unit 1120 / spec 764 / v17 引用；镜像 ID `8016156f8b15` 与证据一致 |

所有 metadata 的 `key_sha256`/`sha256` 与 `evidence_sha256` 均逐项重算通过；Red 的旧源码哈希差异是刻意记录，不是错误。

### 2.2 证据真实性与 Red/Green 核验

- **Red**：证据为 9 test methods / 11 subtest failures / 0 errors；失败集合为 O01（root 0/1）、O02（AssertionError/RuntimeError）、O03（manifest/catalog）、O04、O05（recover/reuse）、O06、O07 depth8；O07 depth10、O08、O09 为预实现通过的回归守卫。失败均为断言失败（行为缺失），无导入/装配错误；O02 在测试内 `try/except` 捕获后 `self.fail`，证据最终为 FAIL 而非 ERROR。旧源码身份与 traceback 行号一致。
- **Green**：targets 89（9 新 + 14 publish hardening + 66 既有）、full unit 1120、full spec 764、M0 exit 0 failures=0、docker 219 ok / unit 1120 / spec 764；均在本角色独立复跑中重现（见 §4）。

## 3. 逐项核对

### 3.1 O-A / O01 `_root_ok` fstat `OSError` → SNAPSHOT

- 实现：`synthetic_source.py:1789-1800` 对每个根 fd 的 `os.fstat(fd)` 包 `try/except OSError: _fail(_SNAPSHOT)`；身份不一致仍 `_fail(_SNAPSHOT)`；双根同身份仍 `_fail(_UNAVAILABLE)`（工厂 `:2120-2121` 已阻止）。
- 调用点核对：publish 两个 effect（`:1595`、`:1611`）、`_read` 两处（`:1887`、`:2064`）、`_verify_published_facts`（`:1477`）均经该实现统一映射；`_ReaderStop` 在 publish 走 `_publish_failure` → `rejected/SNAPSHOT`，在 recover 走 `except _ReaderStop` → `unknown/SNAPSHOT`。
- 测试 O01（`:303-324`）在 `package_before_publish` barrier 关闭 `_roots[0]`/`[1]`，断言完整 4 元组 `rejected/False/SNAPSHOT/False`、trace `error_code=SNAPSHOT`、无最终 package/catalog、无 `.stage-*` 残留、recover `unknown/False/UNAVAILABLE/False`。
- 独立探测：直接在 `_read` 入口前关闭根 fd（index 0/1）均返回 `('rejected', False, 'SYNTHETIC_SNAPSHOT_CHANGED')`，证明 `_read` 侧映射生效；既有 reader 正常路径与 24 项 reader 测试不受影响。
- 结论：符合 ADR §1 O-A、§2.1 与计划 O01；未造第九码。

### 3.2 O-B / O03–O05 关闭隔离

- 实现：`_write_staged` 写 fd `:1221-1224`、读 fd `:1231-1234`；`_stage_package` `shards_fd :1250-1253`；`_verify_published_facts` catalog `:1418-1421`、manifest `:1436-1439`、package `:1441-1444`、shard `:1466-1469`、shards `:1473-1476`，每个 `os.close` 独立 `try/except OSError: pass`，仅吞 close 自身异常，不吞 `_read_fd`/`_open_at`/业务检查异常；close 失败后按原控制流继续。
- 测试 O03（manifest/catalog）断言角色命中 1 次、close 注入命中 1 次且已停用、`published/True/None/False`、蓝图字节、recover `committed_same`；O04 记录 `shards_fd`、断言两个 shard parent 同一 fd 且注入命中 1 次、`published`、无 `.stage-*`；O05（recover/reuse）断言注入命中 1 次、`committed_same`/`reused`、文件事实不变。
- 注入接缝：测试先真正关闭目标 fd 再抛一次 `OSError` 并立即停用，非目标/已触发后委托原函数；O03/O04 断言角色/目标 fd/武装标志，O05 断言 fired 次数（armed 计数的独立断言缺失，见 N1）。
- 结论：三个方法及 `_verify_published_facts` 的每个 fd 均隔离，符合 O-B；`_read` 的 9 处未隔离 close 明确排除出本切片（N3）。

### 3.3 O-C / O06–O07 有界递归清理与 symlink 安全

- 实现：`_CLEANUP_MAX_DEPTH = 8`（`:43`）；`_cleanup_stage`（`:1300-1316`）以父目录 fd、`O_RDONLY|O_DIRECTORY|O_NOFOLLOW` 打开 stage，调用 `_cleanup_dir(stage_fd, 1)`，结束后独立关闭 stage fd 并 `rmdir(stage_name, dir_fd=parent_fd)`（吞 `OSError`）；`_cleanup_dir`（`:1318-1345`）每项先 `unlink`（吞 `OSError`），仅 `depth < _CLEANUP_MAX_DEPTH` 时以 `O_NOFOLLOW` 打开目录递归（子项深度 `depth+1`），每层 `listdir/unlink/open/close/rmdir` 独立捕获 `OSError`；不调用 `_fail`、不抛 `_ReaderStop`、不使用路径拼接/`isdir`/`rmtree`/绝对路径、不删除 `package_id` 父目录、不触碰根外目录。
- 深度语义：stage 根 0、直接条目 1；目录 d1..d7（深度 1..7）被打开，深度 8 文件可被父目录（深度 7）`unlink`；深度 8 非空目录不再下降；结束后仍对 stage 根 `rmdir`。
- 测试 O06 注入 `deep/l1/l2/file.txt`（目录 3、文件 4）与外部 symlink，断言无残留、sentinel 不变、两 `package_id` 父目录存在且为空；O07 depth8（d1..d7 + file，文件深度 8）全清理，depth10（d1..d9 + file，文件深度 10）保留 `.stage-*` 与深度 10 文件，证明有界截断。
- 独立探测（直接调用 `_cleanup_stage`）：depth8 文件树全清理；depth9 文件树保留 `.stage-*`；depth8 空目录树全清理；depth9 空目录树保留（因深度 8 目录未打开，其内深度 9 子目录导致 rmdir 失败）；外部 symlink 目标文件内容不变且 stage 被清理。
- 结论：深度语义与 ADR §2.3 精确一致；O06 的“受控条目已创建”缺少显式成功断言（R2）。

### 3.4 O-D / O08 重试账本同步

- 实现：`_publish` existing 分支在 identity 冲突检查后、`_deadline`/`_publish_gate` 前完成 `ledger = existing` 与 `state = self._publish_state(existing)`（`:1527-1528` before `:1529-1530`）；其后失败经内层/外层 `except` 进入 `_publish_failure`（`:1492-1505`）。`_publish_failure` 仅当原 `phase == "pending"` 时置 `retryable=True`；原 `phase == "not_committed"` 保留既有 `retryable` 值并同步 counters；`committed` 直接返回 `rejected/<code>` 且不改 phase/counters；`pending` 且 `package_visible` 仍映射 `unknown`。
- 测试 O08（`:564-589`）断言首次失败 `not_committed/True`、改 trust 后 `rejected/SNAPSHOT` 且 io/write 不变、recover `unknown/SNAPSHOT`、手动置 `retryable=False` 后重试失败仍保持 `False`（防御性不变量）。
- 独立探测 `_publish_failure` 真值表：pending→not_committed/True；not_committed/True→保持 True；not_committed/False→保持 False；committed→phase 与 counters 不变；pending+visible→unknown，`unknown` 相位不改写。
- 结论：符合 O-D 与 ADR §2.4；O08 为回归守卫，预实现亦通过（Red 证据确认）。

### 3.5 O-E / O02 恢复异常范围

- 实现：`_recover` 先 `except _ReaderStop`（`_REGISTRATION`→`conflict`，其它→`unknown/<code>`），再 `except Exception: return unknown/False/UNAVAILABLE`（`:1696-1701`），不捕获 `BaseException`；`finally` 仍更新 `recovery_elapsed_ns`（`:1702-1703`）。
- 测试 O02 对 `_verify_published_facts` 注入 `AssertionError`/`RuntimeError`，测试内捕获逸出异常并 `self.fail`，断言命中 1 次并返回 `unknown/False/UNAVAILABLE/False`。
- 独立探测：注入 `KeyboardInterrupt` 从 `recover_original` 逸出（未被捕获），确认不含 `BaseException`。
- 结论：符合 O-E 与 ADR §2.5。

### 3.6 O-F / O09 fd 计数守卫

- 测试 O09（`:592-616`）`_fd_count` 优先 `/proc/self/fd`、否则 `/dev/fd`，先预热 `listdir` 再比较前后计数差 0；patch `_ensure_parent` 第二次调用抛 `OSError`，断言调用 2 次、`rejected/False/UNAVAILABLE/False`、无 `.stage-*` 残留、撤销 patch 后 `published`。
- 实现侧：第一次 `_ensure_parent` 成功后，第二次失败时 `except BaseException` 内独立关闭 `catalog_parent`（`:1572-1577`）；生产代码未为 O09 改动。
- 结论：符合 O-F 与 ADR §2.6，为预实现通过的回归守卫（Red 证据确认）。

### 3.7 O01–O09 oracle 与注入命中总览

| ID | 性质 | Red 证据 | 当前实现 | 核对结论 |
| --- | --- | --- | --- | --- |
| O01 | 行为 Red | UNAVAILABLE×2 | SNAPSHOT×2 + trace + recover unknown/UNAVAILABLE | 通过 |
| O02 | 行为 Red | 逸出异常被测试捕获为 FAIL | unknown/UNAVAILABLE，命中 1 | 通过 |
| O03 | 行为 Red | manifest rejected / catalog unknown | published + 蓝图字节 + committed_same，命中 1 | 通过 |
| O04 | 行为 Red | rejected/UNAVAILABLE | published + 无残留，命中 1 | 通过 |
| O05 | 行为 Red | unknown / rejected | committed_same / reused，文件不变 | 通过（armed 计数断言缺失，N1） |
| O06 | 行为 Red | `.stage-*` 残留 | 无残留 + sentinel 不变 + 父目录空 | 通过（受控条目创建断言缺失，R2） |
| O07 | 行为 Red | depth8 残留 | depth8 清理、depth10 有界保留 | 通过 |
| O08 | 回归守卫 | 预实现通过 | not_committed/True 与 io/write 不变 | 通过 |
| O09 | 回归守卫 | 预实现通过 | fd 差 0、无残留、重试 published | 通过 |

## 4. 独立复跑结果

均在 `/Users/jj/ai-project/lunwenxiugai/shadow-rpa` 使用 `.venv/bin/python -B`，未写缓存：

| 命令 | 结果 |
| --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/unit -p "test_synthetic_source_*.py" -v` | `Ran 89 tests … OK` |
| `.venv/bin/python -B -m unittest discover -s tests/unit` | `Ran 1120 tests … OK` |
| `.venv/bin/python -B -m unittest discover -s tests/spec` | `Ran 764 tests … OK` |
| `.venv/bin/python -B tools/check_m0.py` | exit 0，`SUMMARY ok=409 warnings=1 failures=0`（当前磁盘因证据 metadata 增加 3 个 JSON 而比证据记录时的 406 多 3；证据文件自身为 406，metadata 写 403，见 R1） |
| `git diff --check` | exit 0，无输出 |

Docker checks 未重复构建（证据含 `--no-cache` 完整输出、镜像 ID `8016156f8b15`、容器内 unit 1120/spec 764/M0 219/v17 清单引用，metadata 哈希一致）；本角色仅核验证据，不声称重新执行容器。

## 5. 越界与保护基线核对

### 5.1 公开面 / 状态 / 错误码 / 预算 / trace / reader

- `__all__` 仍为 6 项：`RuntimeCreationDecision`、`SyntheticRuntime`、`SyntheticControlFixture`、`SyntheticClock`、`SyntheticProbe`、`create_synthetic_runtime`；`SyntheticRuntime` 公开方法仍为 `read/publish/recover_original/close`；`copy_rows` 仍只在 row decision 上。
- 8 个 wire code 集合未扩充；新增 `SYNTHETIC_SNAPSHOT_CHANGED` 使用仅为既有码；`INVALID_SYNTHETIC_CONTROL_INPUT` 仍为 `ValueError("INVALID_SYNTHETIC_CONTROL_INPUT")`；row 内部码非本切片新增。
- `_POLICY_KEYS` 仍 14 项，`2C+M+S`、`max_read_ms`、恢复次数/累计时限、probe stage 与 trace 字段、脱敏规则未改。
- reader 正常语义未改：24 项 reader 测试通过；仅关闭根 fd 时 `_root_ok` 映射为 SNAPSHOT（Ready 报告 R1 修订已明确该边界），正常路径与公开合同不变。
- 既有 80 项原字节：重算 `test_synthetic_source_publish_hardening.py=94856f748b2ef12f03ff3295ea5e3539ec13bc0528c1c74f50bd1952693573d6`、`publish.py=5636bd43548e04a599167ab6c4cddc79e5abda7a0829d99d81eddc3e66fc3592`、`reader.py=d52402756c49b2cd51dd388511ca7fbd265314b5809bc9c0a65a5201e9a4204c`、`skeleton.py=0a52542a47e5c2530a862fb67fc91ea214faebdba5887cdfa37b09e67686e962`，与 Ready 记录一致，未修改。

### 5.2 v17 保护清单与同步

- 条目数：budget 70、handoff 57；`supersedes_manifest_sha256` 分别指向 v16 的 `2b586b06…`/`9c94e957…`，v16 文件哈希重算一致，历史原字节保留。
- v16→v17 差异仅 3 条，且均属授权范围：`src/shadow_rpa/execution/synthetic_source.py`（`27051cde…`→`f5beb7de…`）、`tests/spec/test_rejected_batch_stop_spec.py`（`9f30faa4…`→`03d5dd7e…`）、`tests/spec/test_durable_rejection_handoff_spec.py`（`28ec216a…`→`97fd3b92…`）；两份清单的 `modified_sha256` 前后值与 v16/v17 实际条目逐项一致。
- 用 `protected_input_bytes` 归一化后，v17 全部 70/57 条哈希与磁盘文件逐项匹配（`docs/traceability.csv` 原始字节哈希与清单不同是 `normalize_traceability_bytes` 的历史授权归一化所致，非缺陷）。
- `.dockerignore:460-461` 与 `tests/spec/test_docker_contract.py:265-266` 均已新增两份 v17 清单 allow/reviewed 行；`.dockerignore=44c17bd202cdd25817e0bdab8ada7ed1e68300fde89690b3f6801eefc014f640`、`test_docker_contract.py=e9e875f1d222e0c8355ae100b2f42a37958b5e288da628eefdeb32c3e969c25c`，与 docker metadata 记录一致。
- 四个内联 `PROTECTED_INPUTS` spec（`test_rejected_batch_stop_spec.py`、`test_terminal_attempt_cleanup_spec.py`、`test_safety_incident_spec.py`、`test_step_service_linkage_spec.py`）均已更新 `synthetic_source.py` 为 `f5beb7de…`；两个动态引用 spec（`test_attempt_receipt_budget_spec.py` 仍断言 `len(m['sha256'])==70`，`test_durable_rejection_handoff_spec.py`）均指向 v17 清单。后三个内联 spec 不在 v16/v17 清单跟踪范围，故无需列入 `modified_sha256`。

## 6. 发现（B / R / N）

### B（阻断）：0

未发现 ADR-0057 §2 或 §3 的实现阻断缺陷；O-A–O-E/O-F 行为与冻结合同一致，主机与容器门禁均绿，无 fd 泄漏、错误窗口映射错误、越界修改或公开面变更。

### R（收口前必须修复）：2 项

| ID | 位置 | 问题与依据 | 建议最小修复 |
| --- | --- | --- | --- |
| **R1** | `docs/test-reports/evidence/s3-synthetic-runtime-observation-hardening-m0-green-2026-12-19.metadata.json` 的 `result` 字段 | metadata 记 `SUMMARY ok=403 warnings=1 failures=0`，但其 `evidence_sha256` 指向的 txt 文件实际为 `SUMMARY ok=406 warnings=1 failures=0`；本角色复跑因后续新增 3 个 metadata JSON 得到 `ok=409`。哈希与 exit 0/failures=0 均真实，仅 `result` 字符串与证据不符，证据元数据自洽性受损。 | 将 metadata `result` 修正为其证据文件真实输出 `SUMMARY ok=406 warnings=1 failures=0`（或注明 run 时 ok 数），并保持 `evidence_sha256` 不变；不要改证据 txt。 |
| **R2** | `tests/unit/test_synthetic_source_observation_hardening.py:489-500`（O06） | 计划 §2 O06 要求“断言包装器被调用且受控条目已创建”。当前只断言 `roles.count("manifest")==1`，未断言 `_inject_tree` 创建的嵌套条目/symlink 在委托原实现前确实存在。若注入因平台差异抛错，`_publish` 吞异常仍返回 `rejected/UNAVAILABLE`，测试其余断言仍可通过，O06 会空转，无法证明嵌套清理/symlink 安全被实际覆盖。 | 在 `fake_write` 内创建后设置显式标志（如 `created["tree"]=True` / `created["symlink"]=True` 或记录 `os.listdir` 结果），测试末尾断言标志为真；注入命中次数仍保持 1。实现行为已由本角色探测确认，非实现缺陷。 |

### N（非阻断观察/说明）：5 项

| ID | 位置 | 观察与建议 |
| --- | --- | --- |
| **N1** | `tests/unit/test_synthetic_source_observation_hardening.py:439-469`（O05） | `fake_verify` 的 `armed` 自增但未单独断言调用恰 1 次；`fired==1` 已证明注入命中一次，但第二次 `_verify_published_facts` 调用不会被发现。建议增加 `verify_calls` 计数并断言为 1。 |
| **N2** | `docs/test-reports/evidence/s3-synthetic-runtime-observation-hardening-red-2026-12-19.txt` | Red 证据 txt 缺少 `UTC_START`/`COMMAND` 行（metadata 已记录命令与 UTC），与 Green 证据格式不一致；不影响 Red 真实性，建议后续统一格式。 |
| **N3** | `src/shadow_rpa/execution/synthetic_source.py:1903,1936,1938,2027,2029,2046,2050,2055,2061` | `_read` 的 9 处 `os.close` 未做 O-B 式隔离；ADR §1 O-B 明确排除本切片，作为后续观察保留。 |
| **N4** | O03–O05 的模块 `os.close` patch | 全局 patch 必须在命中后先真正关闭并立即停用，否则 fd 号复用可能导致非确定性误触发；当前测试均已断言 fired 次数并停用，风险已受控。 |
| **N5** | O07 depth10 子例 | 有界截断导致 `.stage-*` 与深度 10 文件保留，依赖测试临时目录 `shutil.rmtree` 回收；符合计划设计，不污染其他测试（每测试 root 唯一）。 |

## 7. 结论与限制声明

- **阻断项 B=0**：无未关闭阻断性实现缺陷；ADR-0057 的 O-A–O-E/O-F 实现与 O01–O09 测试整体精确满足冻结合同，Red→Green 真实，主机与容器门禁通过。
- **收口前必须修复项 R=2**：R1（M0 metadata `result` 与证据不符）、R2（O06 受控注入创建断言缺失）。两项均不改变实现行为结论，按审查职责本次未修改证据或测试，已给出最小修复位置与建议。
- **非阻断观察 N=5**：按 §6 记录，不阻断收口。
- 本复核**不代表业务批准**；完整 42 条 AC/trace、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 与生产验收仍为 `planned/not_run`。
