# S3.25 后继 synthetic runtime 观察项加固独立验收计划（ADR-0057）

日期：2026-12-19。状态：Ready；观察项加固最小切片 Red→Green、回归与独立复核已完成（Ready 审查 B=1/R=5/N=6 已修订；实现复核 B=0/R=2/N=5，R1/R2 经复审关闭，复审 B=0/R=0）。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。依据 [ADR-0057](../adr/0057-synthetic-runtime-observation-hardening.md)。沿用 [ADR-0056](../adr/0056-synthetic-publish-effect-identity-hardening.md)、[ADR-0055](../adr/0055-synthetic-publish-recovery-minimal-slice.md) 与[测试计划](s3-synthetic-publish-recovery-v1.md) 的全部公开合同、状态表、8 个 wire code 集合、预算与 trace 语义；本计划只覆盖 ADR-0056 复核观察 N2–N7 的防御纵深加固与测试守卫，不新增公开状态或错误码。

## 1. 范围与独立 oracle

- 目标文件：新行为测试 `tests/unit/test_synthetic_source_observation_hardening.py`；唯一实现写域 `src/shadow_rpa/execution/synthetic_source.py`。
- oracle 来源：冻结蓝图 `docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json` 的 `catalog_text`/`manifest_text`/`shards raw_text` 与预期行；本计划手算的决策元组、ledger 字段与文件状态。不得从被测实现或读取结果反推。
- 既有回归：`tests/unit/test_synthetic_source_publish_hardening.py`（14）、`tests/unit/test_synthetic_source_publish.py`（28）、`tests/unit/test_synthetic_source_reader.py`（24）、`tests/unit/test_synthetic_source_skeleton.py`（14）共 80 项保持原字节并通过。
- 全局约束：固定 8 个 wire code 集合，不造第九码；控制输入非法仍为 `ValueError("INVALID_SYNTHETIC_CONTROL_INPUT")`；失败决策 `state/passed/error_code/can_retry_original` 元组精确匹配；trace 事件字典恒含 `error_code` 键，序列化后不含路径、正文、digest、异常 repr；不声称硬实时或跨进程互斥。
- 故障注入接缝：patch `SyntheticRuntime._write_staged(parent_fd, name, data, state, role, t0)`、`SyntheticRuntime._ensure_parent(root_fd, name)`、`SyntheticRuntime._verify_published_facts(output, identity, state, t0, marker)`；patch 模块 `os.close` 包装器（捕获原函数；仅对目标 fd/武装后第一次 close 先调用原 close 再抛一次 `OSError` 并立即停用，非目标/已触发后一律委托原函数）；`package_before_publish` barrier 内关闭 `runtime._roots[0]`/`[1]`。包装器只按参数转发/抛错/记录参数，不依赖返回值形状。每个注入测试必须记录并断言注入命中次数恰为 1（角色顺序/目标 fd/武装标志/包装器调用次数），patch 上下文只包裹被测操作，不覆盖测试自身清理。所有决策断言使用完整 4 元组（含 `can_retry_original`）。

## 2. 加固行为矩阵

| ID | 场景与 oracle |
| --- | --- |
| O01 | `_root_ok` 映射：`package_before_publish` barrier 内分别关闭 `runtime._roots[0]`（catalog 根）与 `runtime._roots[1]`（package 根）后释放；`publish` 返回 `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED/False`；对应 trace 事件 `error_code == "SYNTHETIC_SNAPSHOT_CHANGED"`；无最终 package/catalog、无 `.stage-*` 残留；`recover_original` 返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE/False` |
| O02 | `_recover` 任意异常：正常 `publish` 后 patch `_verify_published_facts` 依次抛 `AssertionError`、`RuntimeError`；测试捕获逸出异常并 `self.fail`（Red 为断言失败而非 ERROR）；`recover_original` 返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`；断言 patch 命中恰 1 次 |
| O03 | `_write_staged` 关闭隔离：patch `_write_staged` 包装器记录角色并在指定 `role` 武装标志；patch `os.close` 对武装后第一次 close 先实际关闭再抛一次 `OSError` 并停用；子例 `role="manifest"`（生效前）与 `role="catalog"`（生效后）均使 `publish` 返回 `published/True/None/False`；断言目标角色出现且 close 注入命中恰 1 次；最终 package/catalog 字节与蓝图一致；`recover_original` 为 `committed_same/True/None/False` |
| O04 | `_stage_package` 关闭隔离：patch `_write_staged` 记录 `role=="shard"` 的 `parent_fd`（`shards_fd`）；patch `os.close` 对该 fd 先实际关闭再抛一次 `OSError`；`publish` 返回 `published/True/None/False`；断言 `shards_fd` 已记录且 close 注入命中恰 1 次；最终 package/catalog 字节正确；两 root 无 `.stage-*` 残留 |
| O05 | `_verify_published_facts` 关闭隔离：正常 `publish` 后 patch `_verify_published_facts` 武装标志，patch `os.close` 对武装后第一次 close 先实际关闭再抛一次 `OSError` 并停用；子例 `recover_original` 返回 `committed_same/True/None/False`；子例再次 `publish` 返回 `reused/True/None/False`；断言 armed 与 close 注入命中恰 1 次；文件事实不变 |
| O06 | 嵌套清理与 symlink 安全：patch `_write_staged` 包装器在 `role=="manifest"` 时于 stage 根 `parent_fd` 下创建 `deep/l1/l2/file.txt`（目录深度 3、文件深度 4）与 `deep/l1/outside_link` 指向测试外部目录（两 root 之外，含 sentinel 文件），随后委托原实现；断言包装器被调用且条目已创建；`package_before_publish` `raise_before_effect` → `publish` 为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`；两 root 无 `.stage-*`/`shards`/`*.jsonl` 残留；外部 sentinel 仍存在且内容不变；catalog 与 package 两个 `package_id` 父目录均存在且为空 |
| O07 | 清理深度边界：注入 `d1/.../d7/file.txt`（目录深度 7、文件深度 8）→ 失败后全部清理、无 `.stage-*` 残留；另子例注入 `d1/.../d9/file.txt`（文件深度 10，超过 `_CLEANUP_MAX_DEPTH=8`）→ `publish` 仍为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`、不抛异常，且断言 `.stage-*` 仍存在、深度 10 文件仍存在（证明深度截断有界），测试临时目录清理负责回收残留；断言包装器命中恰 1 次 |
| O08 | 重试账本回归（预实现允许通过）：首次 `publish` 在 `package_before_publish` `raise_before_effect` 后为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`、ledger `phase=="not_committed"`、`retryable is True`；`control.replace_trust` 使用新 epoch 改变信任 marker 后再次同 bundle `publish` → `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED/False`；ledger 仍 `phase=="not_committed"`、`retryable is True`、`io_bytes`/`write_bytes` 与失败前一致；`recover_original` 为 `unknown/False/SYNTHETIC_SNAPSHOT_CHANGED/False`；另将 ledger `retryable` 置 `False` 后同场景重试失败，`retryable` 保持 `False` |
| O09 | fd 泄漏回归（预实现允许通过）：patch `_ensure_parent` 第二次调用抛 `OSError`；fd 计数辅助优先 `/proc/self/fd`、否则 `/dev/fd`，先预热一次 `listdir`，前后计数差 0；`publish` 为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`；无 `.stage-*` 残留；撤销 patch 后再次 `publish` 为 `published/True/None/False` |

## 3. 证据与门禁

1. 冻结 ADR 与计划后，在**当前未加固实现**（源码 `27051cde…`）上运行新测试文件，保存真实 Red（行为缺失：根检查映射、关闭隔离、深层清理、recover 异常范围），记录命令、UTC、退出码、完整输出与文件哈希及 `.metadata.json`；Red 不得为导入或装配错误。O08/O09 为回归守卫，实现前允许通过。
2. 主代理核验 Red 后才授权实现 `synthetic_source.py`；实现后保存新文件目标 Green、合成源目标（新文件 + 既有 80 项）Green、全量 unit Green、全量 spec Green 的完整命令/UTC/退出码/输出/哈希与 `.metadata.json`。
3. 执行 `tools/check_m0.py`、`git diff --check` 并保存同格式证据与 metadata；无缓存重建镜像（`docker compose build --no-cache checks`）后执行 `docker compose run --rm checks`，容器内 unit/spec/M0 必须对应当前文件与 v17 清单，保存完整输出、镜像 ID/创建时间与 metadata。
4. 受保护输入按 successor 维护 v17：历史 v16 原字节保留，仅更新 `src/shadow_rpa/execution/synthetic_source.py` 与 v16 已跟踪的两个守卫 `tests/spec/test_rejected_batch_stop_spec.py`、`tests/spec/test_durable_rejection_handoff_spec.py` 的哈希及 `modified_sha256` 前后值，条目数保持 70/57；同步 `.dockerignore` 与 `tests/spec/test_docker_contract.py` 的 v17 白名单；四个内联 `PROTECTED_INPUTS` spec 同步新源码哈希，两个动态引用 spec 指向 v17；`tests/unit/test_synthetic_source_publish_hardening.py` 原字节保留。
5. 独立实现复核无未关闭阻断后才同步状态文档（README、项目状态、路线图、测试验收、工作记忆）。
6. 边界声明：本切片仅加固本地合成 runtime 的私有防御纵深与测试守卫，不代表业务批准、完整 42 条 AC/trace、真实平台来源/事务、商家 UAT 或生产验收。
