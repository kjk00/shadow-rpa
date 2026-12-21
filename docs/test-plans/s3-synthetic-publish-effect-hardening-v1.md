# S3.25 后继 publish 生效点加固独立验收计划（ADR-0056）

日期：2026-12-19。状态：Ready；加固最小切片 Red→Green、回归与独立复核已完成（Ready 审查 B=0；实现复核 B=0/R=2/N=7，R1/R2 经复审关闭，复审 B=0/R=0）。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。依据 [ADR-0056](../adr/0056-synthetic-publish-effect-identity-hardening.md)。沿用 [ADR-0055](../adr/0055-synthetic-publish-recovery-minimal-slice.md) 与[测试计划](s3-synthetic-publish-recovery-v1.md) 的全部公开合同、状态表、8 个 wire code 集合、预算与 trace 语义；本计划只覆盖 N2/N3/暂存清理残留/负证明区分的加固行为，不新增公开状态或错误码。

## 1. 范围与独立 oracle

- 目标文件：新行为测试 `tests/unit/test_synthetic_source_publish_hardening.py`；唯一实现写域 `src/shadow_rpa/execution/synthetic_source.py`。
- oracle 来源：冻结蓝图 `docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json` 的 `catalog_text`/`manifest_text`/`shards raw_text` 与预期行；本计划手算的条目集合、决策元组与文件状态。不得从被测实现或读取结果反推。
- 既有回归：`tests/unit/test_synthetic_source_publish.py`（28）、`tests/unit/test_synthetic_source_reader.py`（24）、`tests/unit/test_synthetic_source_skeleton.py`（14）共 66 项保持原字节并通过；其中 P10 以 `mock.patch.object(module, "_publish_no_replace", create=True, side_effect=OSError)` 注入，不校验实参，与新签名兼容且原字节保留。
- 全局约束：固定 8 个 wire code 集合，不造第九码；控制输入非法仍为 `ValueError("INVALID_SYNTHETIC_CONTROL_INPUT")`；失败决策 `state/passed/error_code/can_retry_original` 元组精确匹配；trace 事件字典恒含 `error_code` 键，序列化后不含路径、正文、digest、异常 repr；不声称硬实时或跨进程互斥。
- 故障注入接缝：patch `SyntheticRuntime._write_staged(parent_fd, name, data, state, role, t0)` 与 `SyntheticRuntime._ensure_parent(root_fd, name)`；包装器只按调用参数转发或抛错、不依赖返回值形状；这两个私有签名在本切片保持。注入的异常类型为 `OSError`、`ValueError`、`TypeError`、`AssertionError`。

## 2. 加固行为矩阵

| ID | 场景与 oracle |
| --- | --- |
| H01 | 静态守卫：`__all__` 精确列表与 `create_synthetic_runtime`/runtime 四方法签名不变；`_publish_no_replace` 形参为 `(parent_fd, source_name, target_name, *, directory=False)`；AST 检查模块内不存在 `-100` 常量、`renameatx_np`/`renameat2` 调用不使用 `AT_FDCWD`；`_publish` 函数体内不引用 `_package_root`/`_catalog_root` 属性 |
| H02 | 根路径替换零重定向：工厂成功后把 `catalog_root`、`package_root` 分别重命名为 `*-moved` 并在原路径各建空目录；`publish` 返回 `published/True/None`；原路径两个新目录条目数为 0；`*-moved` 根内出现 package revision（manifest+shards）与 catalog 文件；同一 runtime `read` 返回蓝图 nonzero 预期行；`recover_original` 返回 `committed_same/True/None` |
| H03 | package 生效前父目录被替换为空目录：`package_before_publish` barrier 内把 `package_root/<package_id>` 改名为 `-old` 并新建同名空目录；释放后 `publish` 返回 `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED`；新父目录条目数为 0；原 `-old` 父目录无 `.stage-*` 条目；catalog 根无最终 catalog；`recover_original` 返回 `not_committed/False/SYNTHETIC_SOURCE_UNAVAILABLE`、`can_retry_original=True` |
| H04 | package 生效前父目录被替换为 symlink 或普通文件（两子例）：barrier 内把父目录改名后在同名路径建指向空目录的 symlink，或建普通文件；释放后 `publish` 返回 `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED`；symlink 目标目录/普通文件保持测试创建时状态（零写入）；原 `-old` 父目录无 `.stage-*`；`recover_original` 返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`、`can_retry_original=False`（无法安全核对，不得给出 `not_committed`） |
| H05 | 父目录被移除后拒绝且可重试：`package_before_publish` barrier 内仅把 `package_root/<package_id>` 改名为 `-old`（不建新）；释放后 `publish` 返回 `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED`；原父目录无 `.stage-*`；`recover_original` 返回 `not_committed/False/SYNTHETIC_SOURCE_UNAVAILABLE`、`can_retry_original=True`；随后再次 `publish` 重建父目录并返回 `published/True/None` |
| H06 | catalog 生效前父目录被替换为空目录：`catalog_before_publish` barrier 内把 `catalog_root/<package_id>` 改名为 `-old` 并新建同名空目录；释放后 `publish` 返回 `unknown/False/SYNTHETIC_SNAPSHOT_CHANGED`；新父目录条目数为 0；原 `-old` 父目录无 `.stage-*` 文件；package revision 存在；最终 catalog 不存在；`recover_original` 返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE` |
| H07 | catalog 生效前父目录被替换为 symlink：barrier 内改名后建指向空目录的 symlink；释放后 `publish` 返回 `unknown/False/SYNTHETIC_SNAPSHOT_CHANGED`；symlink 目标目录保持零条目；原 `-old` 父目录无 `.stage-*` 文件；package revision 存在；`recover_original` 返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE` |
| H08 | package 生效前 probe 失败清理完全：`package_before_publish` 的 `raise_before_effect` 后 `publish` 为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`；两 root 递归遍历无任何 `.stage-*` 条目、无 `shards` 目录、无 `*.jsonl` 残留；`package_id` 父目录仍存在；无最终 package/catalog；`recover_original` 为 `not_committed/False/SYNTHETIC_SOURCE_UNAVAILABLE`、`can_retry_original=True` |
| H09 | catalog 生效前 probe 失败清理：`catalog_before_publish` 的 `raise_before_effect` 后 `publish` 为 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`；package revision 存在；catalog 父目录无 `.stage-*` 文件；最终 catalog 不存在；`recover_original` 为 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE` |
| H10 | package 生效后 catalog 暂存原始/任意异常 → unknown：patch `_write_staged`，仅 `role=="catalog"` 时依次注入 `OSError`、`ValueError`、`TypeError`、`AssertionError`；每个子例 `publish` 返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`（不得为 `rejected`）；package revision 存在；catalog 父目录无 `.stage-*`；最终 catalog 不存在；`recover_original` 为 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE` |
| H11 | package 生效前暂存异常 → rejected + 可重试：patch `_write_staged`，`role=="manifest"` 时依次注入 `OSError`、`ValueError`、`TypeError`、`AssertionError`；每个子例 `publish` 返回 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`；两 root 无 `.stage-*` 残留；`recover_original` 为 `not_committed/False/SYNTHETIC_SOURCE_UNAVAILABLE`、`can_retry_original=True`；撤销 patch 后再次 `publish` 返回 `published/True/None` |
| H12 | `_ensure_parent` 异常不卡 pending（首次与第二次调用两子例）：patch `_ensure_parent` 在首次调用（catalog 父目录）或第二次调用（package 父目录，此时 `catalog_parent` 已打开）抛 `OSError`，其余调用委托原实现；`publish` 返回 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`；无 `.stage-*` 残留；`recover_original` 为 `not_committed/False/SYNTHETIC_SOURCE_UNAVAILABLE`、`can_retry_original=True`；撤销 patch 后再次 `publish` 返回 `published/True/None` |
| H13 | 生效前后预算失败码优先级：`catalog_before_publish` 的 `advance_time` 使外层 deadline 命中（`max_read_ms=1`，推进 1ms）→ `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`（package 已生效，按 ADR-0040 §6 不保留 BUDGET 码）；`package_before_publish` 的同类 `advance_time` → `rejected/False/SYNTHETIC_BUDGET_EXCEEDED` |
| H14 | 回归与 trace 脱敏：既有 66 项原字节通过（含 P10 与新 `_publish_no_replace` 签名兼容）；H03/H04/H06/H07 的 trace 中对应 `package_before_publish`/`catalog_before_publish` 事件 `error_code == "SYNTHETIC_SNAPSHOT_CHANGED"`；H10/H11 不要求产生非空 `error_code` 事件（`_write_staged` 在 `_hit` 之外）；所有 trace 事件含 `error_code` 键且 `json.dumps` 后不含 `/tmp/`、`catalog_bytes`、`manifest_bytes`、`sha256`；失败决策无 `copy_rows`、frozen/slots 与身份 eq/hash 语义不变 |

## 3. 证据与门禁

1. 冻结 ADR 与计划后，在**当前未加固实现**（源码 `cb28c948…`）上运行新测试文件，保存真实 Red（行为缺失：路径重解析、错误映射、残留清理、负证明），记录命令、UTC、退出码、完整输出与文件哈希及 `.metadata.json`；Red 不得为导入或装配错误。
2. 主代理核验 Red 后才授权实现 `synthetic_source.py`；实现后保存新文件目标 Green、合成源目标（新文件 + 既有 66 项）Green、全量 unit Green、全量 spec Green 的完整命令/UTC/退出码/输出/哈希与 `.metadata.json`。
3. 执行 `tools/check_m0.py`、`git diff --check` 并保存同格式证据与 metadata；无缓存重建镜像（`docker compose build --no-cache checks`）后执行 `docker compose run --rm checks`，容器内 unit/spec/M0 必须对应当前文件与 v16 清单，保存完整输出、镜像 ID/创建时间与 metadata。
4. 受保护输入按 successor 维护 v16：历史 v15 原字节保留，仅更新授权源码身份与必要守卫身份/传递摘要；同步 `.dockerignore` 与 `tests/spec/test_docker_contract.py` 的 v16 白名单；四个内联 `PROTECTED_INPUTS` spec 同步新源码哈希。
5. 独立实现复核无未关闭阻断后才同步状态文档（README、项目状态、路线图、测试验收、工作记忆）。
6. 边界声明：本切片仅加固本地合成 runtime 的 publish 生效点与清理，不代表业务批准、完整 42 条 AC/trace、真实平台来源/事务、商家 UAT 或生产验收。
