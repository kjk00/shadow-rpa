# S3.25 后继 synthetic reader 关闭隔离独立验收计划（ADR-0058）

日期：2026-12-19。状态：Ready；观察项加固最小切片 Red→Green、回归与独立复核已完成（Ready 审查 B=0/R=0/N=1；实现复核 B=0/R=0/N=1）。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。依据 [ADR-0058](../adr/0058-synthetic-reader-close-isolation.md)。沿用 [ADR-0057](../adr/0057-synthetic-runtime-observation-hardening.md)、[ADR-0056](../adr/0056-synthetic-publish-effect-identity-hardening.md)、[ADR-0055](../adr/0055-synthetic-publish-recovery-minimal-slice.md) 与[测试计划](s3-synthetic-reader-minimal-v1.md) 的全部公开合同、状态表、8 个 wire code 集合、预算与 trace 语义；本计划只覆盖 ADR-0057 复核观察 N3 的 reader close 隔离与测试守卫，不新增公开状态或错误码。

## 1. 范围与独立 oracle

- 目标文件：新行为测试 `tests/unit/test_synthetic_source_reader_close_hardening.py`；唯一实现写域 `src/shadow_rpa/execution/synthetic_source.py`。
- oracle 来源：冻结蓝图 `docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json` 的 `catalog_text`/`manifest_text`/`shards raw_text` 与预期行；本计划手算的决策元组与文件状态。不得从被测实现或读取结果反推。
- 既有回归：`tests/unit/test_synthetic_source_publish_hardening.py`（14）、`tests/unit/test_synthetic_source_observation_hardening.py`（9）、`tests/unit/test_synthetic_source_publish.py`（28）、`tests/unit/test_synthetic_source_reader.py`（24）、`tests/unit/test_synthetic_source_skeleton.py`（14）共 89 项保持原字节并通过。
- 全局约束：固定 8 个 wire code 集合；失败决策 `state/passed/error_code/can_retry_original` 元组精确匹配；trace 事件字典恒含 `error_code` 键；不声称硬实时或跨进程互斥。
- 故障注入接缝：patch 模块 `os.close` 包装器（捕获原函数；仅对武装后第 N 次 close 先调用原 close 再抛一次 `OSError` 并立即停用，其余一律委托原函数）；patch 模块 `_open_at` 仅记录 `(fd, root_fd, components, directory, initial)`，原样转发。先用未武装探测运行确认 nonzero bundle 的 11 次 close 序号与记录，再按序号武装。每个注入测试必须断言注入命中恰 1 次；patch 上下文只包裹被测操作，不覆盖测试自身清理。所有决策断言使用完整 4 元组（含 `can_retry_original`）。

## 2. 加固行为矩阵

| ID | 场景与 oracle |
| --- | --- |
| C01 | catalog_fd close：武装第 1 次 close → `read` 为 `read_complete/True/None/False`，行结果逐字等于蓝图；注入命中 1 次 |
| C02 | manifest_fd close：武装第 2 次 close → 同 C01 |
| C03 | package_fd close：武装第 3 次 close → 同 C01 |
| C04 | shard_fd close：武装第 4 次 close（第 1 分片）→ 同 C01；子例第 5 次 close（第 2 分片）同样通过 |
| C05 | shards_fd close：武装第 6 次 close → 同 C01 |
| C06 | final_fd close：武装第 7 次 close → 同 C01 |
| C07 | 最终 package_fd close：武装第 8 次 close → 同 C01 |
| C08 | 最终 shards_fd close：武装第 9 次 close → 同 C01 |
| C09 | 最终分片 fd close：武装第 10 次 close（第 1 分片）→ 同 C01；子例第 11 次 close（第 2 分片）同样通过 |
| E01 | 首错码 SNAPSHOT：正常发布后篡改 catalog 文件使末次快照与首次读取不同，武装第 7 次 close → 旧实现 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`，新实现 `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED/False`；注入命中 1 次 |
| E02 | 首错码 PACKAGE：正常发布后篡改第 1 个分片文件使 digest 与清单不符，武装第 4 次 close → 旧实现 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE/False`，新实现 `rejected/False/SYNTHETIC_PACKAGE_INVALID/False`；注入命中 1 次 |

## 3. 证据与门禁

1. 冻结 ADR 与计划后，在**当前未加固实现**（源码 `f5beb7de…`）上运行新测试文件，保存真实 Red（行为缺失：成功路径被 close 异常改写、首错码被掩盖），记录命令、UTC、退出码、完整输出、文件哈希与 `.metadata.json`；Red 不得为导入或装配错误。
2. 主代理核验 Red 后才授权实现 `synthetic_source.py`；实现后保存新文件目标 Green、合成源目标（新文件 + 既有 89 项）、全量 unit、全量 spec 的完整命令/UTC/退出码/输出/哈希与 `.metadata.json`。
3. 执行 `tools/check_m0.py`、`git diff --check` 并保存同格式证据与 metadata；无缓存重建镜像（`docker compose build --no-cache checks`）后执行 `docker compose run --rm checks`，容器内 unit/spec/M0 必须对应当前文件与 v18 清单，保存完整输出、镜像 ID/创建时间与 metadata。
4. 受保护输入按 successor 维护 v18：历史 v17 原字节保留，仅更新 `src/shadow_rpa/execution/synthetic_source.py` 与 v17 已跟踪的两个守卫 `tests/spec/test_rejected_batch_stop_spec.py`、`tests/spec/test_durable_rejection_handoff_spec.py` 的哈希及 `modified_sha256` 前后值，条目数保持 70/57；同步 `.dockerignore` 与 `tests/spec/test_docker_contract.py` 的 v18 白名单；四个内联 `PROTECTED_INPUTS` spec 同步新源码哈希，两个动态引用 spec 指向 v18；ADR-0056/0057 新增测试文件原字节保留。
5. 独立实现复核无未关闭阻断后才同步状态文档（README、项目状态、路线图、测试验收、工作记忆）。
6. 边界声明：本切片仅加固本地合成 reader 的私有防御纵深与测试守卫，不代表业务批准、完整 42 条 AC/trace、真实平台来源/事务、商家 UAT 或生产验收。
