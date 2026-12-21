# ADR-0056：synthetic publish 生效点目录 fd 绑定、故障窗口与暂存清理加固最小切片

状态：技术规格 Ready；最小切片局部技术实现完成并通过复核（Ready 审查 B=0，R1–R5 与 N1–N6 已修订；实现复核 B=0/R=2/N=7，R1/R2 经复审关闭、N1 已处理，复审 B=0/R=0）；日期：2026-12-19。关联：[ADR-0038](0038-local-synthetic-content-source.md)、[ADR-0039](0039-bounded-synthetic-row-decoding.md)、[ADR-0040](0040-synthetic-source-runtime-contract.md)、[ADR-0041](0041-shared-synthetic-row-core.md)、[ADR-0042](0042-independent-synthetic-fixture-publication.md)、[ADR-0054](0054-synthetic-reader-minimal-slice.md)、[ADR-0055](0055-synthetic-publish-recovery-minimal-slice.md)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。本文只关闭 ADR-0055 独立实现复核留下的 N2/N3 与同源暂存清理残留，不修改公开 API、状态表、错误码集合、预算、trace 字段或 reader 语义，不代表业务批准；完整 42 条 AC/trace、真实来源、服务事务、商家 UAT 与生产验收仍 planned/not_run。

## 1. 背景与最小切片边界

ADR-0055 的 publish/recover 最小切片已通过独立复核并收口，但复审（`docs/reviews/s3-synthetic-publish-recovery-implementation-rereview-2026-12-18.md`）保留两项非阻断观察，且主代理在冻结前复核实现时另复现一项同源清理缺陷：

- **N2（生效点路径重解析）**：`package_effect`/`catalog_effect` 在调用 `_publish_no_replace` 时使用 `os.path.join(self._package_root, ...)` / `self._catalog_root` 的绝对路径与 `AT_FDCWD`（`-100`）；`_root_ok()` 只对已保存根 fd 做 `fstat`，无法发现根路径或 `package_id` 父目录路径被重命名/替换后重新解析到新目录。若在工厂成功后被替换，生效可能写入替换目录。
- **N3（故障窗口错误映射）**：`_publish` 内层只捕获 `_ReaderStop`；package 生效后（`package_visible=True`）catalog 暂存阶段 `_write_staged` 的 `os.open`/`os.write`/`os.close`、`os.close(stage_fd)` 等原始 `OSError`（以及 `ValueError`/`TypeError`）会落到外层 `except`，被错误映射为 `rejected/False/SOURCE_UNAVAILABLE`，违反 ADR-0055 §3“package 目录生效后、catalog 生效前发生拒绝或故障，结果只能 unknown”。此外 `_ensure_parent`/`_published_exists` 等在建 ledger 后、进入内层 try 前抛出的原始异常会让 ledger 永久停在 `pending`；`AssertionError`/任意 `Exception` 会逸出 `_publish` 不返回 decision。
- **同源清理缺陷（N2/N3 同域）**：`finally` 清理使用绝对路径 `_cleanup_stage(parent_path, name)`；且对 `shards/` 目录只调用 `os.rmdir` 并忽略失败，导致 package 生效前失败后 `.stage-*` 目录连同 `shards/*.jsonl` 残留在 package 根中（实测复现）。根/父目录被替换时绝对路径清理也会指向替换目录而非实际暂存目录。
- **负证明区分（N6 关联）**：`_published_exists` 通过 `_open_at` 判定存在性，任何 `_ReaderStop`（含 symlink/非目录/IO 错误）都被当作“不存在”，可能让 `recover_original` 在父目录被替换为 symlink 等无法安全核对的情况下给出 `not_committed` 而非 `unknown`。

本切片只做以下四件事，均限定在 `shadow_rpa.execution.synthetic_source` 的私有实现内：

- **H-A 生效点 fd 绑定**：`_publish_no_replace(parent_fd, source_name, target_name, *, directory=False)` 改用已打开父目录 fd 作为 `renameatx_np`（Darwin，`RENAME_EXCL`）或 `renameat2`（Linux，`RENAME_NOREPLACE`）的源/目标 dirfd，源与目标都只是该 fd 下的单一名字；模块内不再向发布原语传 `AT_FDCWD` 或绝对路径，也不再用 `_package_root`/`_catalog_root` 拼接发布或清理路径。
- **H-B 父目录身份复核**：`_ensure_parent(root_fd, name)` 打开父目录 fd 时记录 `fstat` 的 `(st_dev, st_ino, st_mode)` 并返回 `(parent_fd, identity)`；每个生效点在 `_root_ok()` 之后、`_publish_gate(ledger)` 之前，用专用 helper `_parent_ok(root_fd, name, parent_fd, expected)` 复核：父目录 fd 的 `fstat` 身份未变，且从已保存根 fd 经 `O_NOFOLLOW` 安全定位同名父目录所得 `(st_dev, st_ino, st_mode)` 与打开时一致。`_parent_ok` 必须捕获自身 `fstat`/定位的全部 `OSError` 与 `_ReaderStop` 并**显式** `_fail(SYNTHETIC_SNAPSHOT_CHANGED)`，不得依赖 `_open_at(initial=True)` 的 UNAVAILABLE 映射；定位用临时 fd 必须关闭。缺失、非目录、symlink 或身份不同一律在生效前 `SYNTHETIC_SNAPSHOT_CHANGED`。
- **H-C 故障窗口与清理**：ledger 建立后、package 生效前的任何 `_ReaderStop` 或原始异常 → ledger `not_committed`、`retryable=True`、`rejected/False/<code>`；package 生效后的任何失败 → ledger `unknown`，error_code 按 §2.5 的冻结优先级映射。清理改为基于父目录 fd 与相对名执行，完整回收 `.stage-*` 及其嵌套 `shards/` 与文件，且清理/关闭自身异常不改变已作出的决策；`committed` ledger 的只读核对失败不修改其 phase。
- **H-D 负证明区分**：新增 fd 相对的 `_exists_at` 判定：仅当逐级 `O_NOFOLLOW` 打开得到 `ENOENT`（组件确定缺失）才判“不存在”；symlink、非目录、非普通文件、nlink≠1、stat/fstat 不一致或其它 I/O 错误一律 `SYNTHETIC_SOURCE_UNAVAILABLE`（无法安全核对）。`_published_exists` 改用该判定：`publish` 前置检查遇到无法核对时在生效前 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`；`recover_original` 的 `not_committed` 负证明遇到无法核对时返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`，不得给出 `not_committed`。

不实现、不改变：

- 公开 API：`__all__`、`create_synthetic_runtime`、`SyntheticRuntime` 四个方法签名、decision 字段与 `copy_rows` 语义、`SyntheticControlFixture`/`SyntheticClock`/`SyntheticProbe` 全部不变。
- 状态与错误码：8 个 wire code 集合、`published/reused/conflict/rejected/unknown/not_committed/committed_same/read_complete` 的 passed/`can_retry_original` 表不变；不造第九码；§2.5 只冻结既有失败类的 error_code 映射，不新增状态。
- 预算、时间、trace：写量/读量分离、`2C+M+S`、`max_read_ms`/恢复次数与累计时限、probe stage 与 trace 字段、脱敏规则全部不变；不声明硬实时抢占。
- 门持有方式：不改变 `_publish_gate` 现有快照核验与生效调用的既有顺序，不新增跨 runtime/跨进程互斥，不声明断电持久性。
- reader 语义、ADR-0039 公开 API、私有 row core、`tests/unit/test_synthetic_source_publish.py`（28 项）与 `tests/unit/test_synthetic_source_reader.py`（24 项）、`tests/unit/test_synthetic_source_skeleton.py`（14 项）全部保持原字节与行为。

## 2. 不可妥协约束

1. **精确类型与首错不变**：入口 t0/类型/shape → 当前 publish 主体与 scope → 当前三 trust → 输入字节/共享 ledger/闭包/行序 → 双生效门 → 最终对外响应。生效点门内次序为 `_root_ok()` → `_parent_ok(...)` → `_publish_gate(ledger)` → no-replace 原语；三者失败均映射 `SYNTHETIC_SNAPSHOT_CHANGED`（`_publish_gate` 保持现有把资格异常归一为 SNAPSHOT 的语义）。未知对象不得触发任何 hook。
2. **fd 绑定**：package 与 catalog 两种生效的源、目标名均为相对父目录 fd 的单一名字（`.stage-<hex>`、`<revision>`、`<revision>.json`、`.stage-<hex>.json`）；不得用绝对路径、`AT_FDCWD`、realpath 前缀或重新按路径解析父目录。原语失败仍按现有规则映射：`EEXIST`/`ENOTEMPTY` → `SYNTHETIC_REGISTRATION_CONFLICT`，其余 → `SYNTHETIC_SOURCE_UNAVAILABLE`。
3. **父目录身份**：身份为打开父目录 fd 后的 `fstat` `(st_dev, st_ino, st_mode)`（不是按路径 `stat`）；复核只比较这三项，不比较 `nlink`/`mtime`/`ctime`（暂存创建子目录会改变父目录 `nlink`/`mtime`/`ctime`）。重新定位必须走已保存根 fd 的逐级 `O_NOFOLLOW` 安全打开并比较三项身份；任何失败（缺失、symlink、非目录、I/O 错误）由 `_parent_ok` 显式 `_fail(SYNTHETIC_SNAPSHOT_CHANGED)`，且在生效前停止，替换对象零写入。`_hit` 已把 effect 内原始 `OSError` 转为 `_ReaderStop(SYNTHETIC_SOURCE_UNAVAILABLE)`，因此 effect 内 OSError 以 `_ReaderStop` 形式到达内层分类；原始异常分类主要覆盖 `_hit` 外路径（`_write_staged`、`os.close(stage_fd)`、`_ensure_parent`、`_published_exists`、清理/关闭等）。
4. **根路径替换语义**：runtime 的事实根是工厂保存的两个根 fd，不是路径字符串。ADR-0040 §1 的“根被替换后 disabled，不自动重建”指保存的根 fd 身份/可用性失效（`_root_ok` 失败、fd 不可用）时 disabled 且不在原路径重建；仅原路径字符串被重命名/替换、保存根 fd 仍指向原目录不构成根身份替换。此情形下生效仍只通过已保存根 fd 与其下已打开父目录 fd 完成，runtime 不探测也不写入原路径上的替换目录，替换目录保持测试创建时状态；不新增路径重解析。该语义与 reader 现有 fd 定位一致。
5. **故障窗口分类与 error_code 优先级**：以 ledger 的 `package_visible` 为唯一分界。`committed`/`not_committed` 的既有只读重放路径（含 committed 的 `reused` 核对）不因核对失败被改写为 `unknown`，只按原规则返回 `rejected/<code>` 且不修改 phase；只有 `pending` 或正在重试的 `not_committed` ledger 才进入失败分类。分类表：
   - **package 生效前（`package_visible` 不为 True）**：`_ReaderStop(code)` → ledger `not_committed`、`retryable=True`、`rejected/False/<code>`（保留原 code，如 BUDGET/SNAPSHOT/UNAVAILABLE）；原始 `OSError`/`ValueError`/`TypeError`/其它 `Exception` → ledger `not_committed`、`retryable=True`、`rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`。
   - **package 生效后（`package_visible=True`）**：`_ReaderStop(_SNAPSHOT)`（根/父目录身份、门标记、最终资格变化）→ ledger `unknown`、`unknown/False/SYNTHETIC_SNAPSHOT_CHANGED`（ADR-0040 §2 与 ADR-0055 §2.3）；`_ReaderStop` 为 `_BUDGET` 或 `_REGISTRATION` → ledger `unknown`、`unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`（按 ADR-0040 §6 表“publish 效果可能发生时 unknown/SOURCE_UNAVAILABLE”，冲突态只由已提交事实只读核对给出）；其余 `_ReaderStop` 与原始 `OSError`/`ValueError`/`TypeError`/其它 `Exception` → ledger `unknown`、`unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`。
   - **异常范围**：内层与外层均按 `except _ReaderStop` 后 `except Exception` 分类（不捕获 `BaseException`/`SystemExit`/`KeyboardInterrupt`）；所有失败分类路径同步 `_ledger_counters(ledger, state)`。`ADR-0055 §2.3` 的“效果未知一律映射 SOURCE_UNAVAILABLE”与“预算不足映射 BUDGET_EXCEEDED”“快照变化映射 SNAPSHOT_CHANGED”按失败类别并行理解：本切片冻结为 `unknown` 仅保留 `_SNAPSHOT` 的专属码，其余效果未知/预算/原语冲突统一 `SOURCE_UNAVAILABLE`；`not_committed` 与 `rejected` 路径继续保留 `_BUDGET` 等专属码。
6. **清理**：`finally` 必须通过仍打开的父目录 fd 清理 package 暂存目录（含嵌套 `shards/` 与其中文件）、catalog 暂存文件，并关闭父目录 fd。清理遍历必须用父目录 fd 以 `O_RDONLY|O_DIRECTORY|O_NOFOLLOW` 打开 stage，fd 相对 `listdir`/`unlink`/`rmdir` 自底向上删除，不拼接绝对路径、不使用 `os.path.join`/`os.path.isdir`/`shutil.rmtree`、不跟随 symlink、不调用 `_fail` 或抛 `_ReaderStop`；每个条目的删除与每个 fd 的关闭都独立 `try/except OSError` 吞掉，不覆盖已作出的 decision。部分初始化（第二次 `_ensure_parent` 失败）只关闭已打开的 `catalog_parent`，每个 close 独立捕获。不删除 `package_id` 父目录本身，不触碰替换路径或根外目录。
7. **oracle 与 Red**：新测试使用冻结蓝图字节与手算预期，不从被测 API 反推；测试通过 patch 私有方法 `SyntheticRuntime._write_staged(parent_fd, name, data, state, role, t0)` 与 `SyntheticRuntime._ensure_parent(root_fd, name)` 注入故障，包装器只按调用参数转发或抛错、不依赖返回值形状；这两个私有签名在本切片保持。先在当前（未加固）实现上观察真实行为 Red（不是导入/装配错误），再授权限定实现。既有 66 项目标测试保持原字节通过。
8. **保护基线**：当前 v15 的两份 successor 清单逐字保持；实现成功后按 successor 模式新增 v16 清单，仅更新授权源码身份与必要守卫身份/传递摘要，历史清单原字节保留。

## 3. 行为合同（测试计划 H01–H14 对应）

- 根路径替换：工厂成功后把两根本身改名并在原路径新建空目录，`publish` 仍 `published/True/None`；原路径新目录保持空；原（已改名）根内出现 package/catalog 事实；`read` 经同一 runtime 返回蓝图预期行；`recover_original` 返回 `committed_same/True/None`。
- package 生效前父目录被替换/移除/改为 symlink 或普通文件：`package_before_publish` barrier 内替换或移走 `package_root/<package_id>` 后释放 → `rejected/False/SYNTHETIC_SNAPSHOT_CHANGED`；替换对象（新目录/symlink 指向目录/普通文件）零写入且保持测试创建时状态；原父目录无 `.stage-*` 残留；无最终 catalog；`recover_original`：确定无最终包/catalog 时为 `not_committed/False/SYNTHETIC_SOURCE_UNAVAILABLE`、`can_retry_original=True`，父目录被替换为 symlink/普通文件而无法安全核对时为 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`、`can_retry_original=False`。父目录被移除后再次 `publish` 允许重建父目录并成功。
- catalog 生效前父目录被替换/改为 symlink：`catalog_before_publish` barrier 内替换 `catalog_root/<package_id>` 后释放 → `unknown/False/SYNTHETIC_SNAPSHOT_CHANGED`；替换对象零写入；原父目录无 `.stage-*` 文件；package revision 已存在；`recover_original` 返回 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`。
- 暂存清理：`package_before_publish` 的 `raise_before_effect` 后，两 root 内无任何 `.stage-*` 条目或 `shards/*.jsonl` 残留，`package_id` 父目录仍存在；`catalog_before_publish` 的 `raise_before_effect` 后，catalog 父目录无 `.stage-*` 文件且最终 catalog 不存在、package revision 保留、`recover_original` 为 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`。
- 原始异常与任意 `Exception` 窗口：package 生效前在 `_ensure_parent`（首次与第二次调用）或 package 暂存阶段注入 `OSError`/`ValueError`/`TypeError`/`AssertionError` → `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`、ledger 不卡在 `pending`、无暂存残留、`recover_original` 为 `not_committed/False/SYNTHETIC_SOURCE_UNAVAILABLE`、`can_retry_original=True`、随后正常 `publish` 成功；package 生效后在 catalog 暂存阶段注入 `OSError`/`ValueError`/`TypeError`/`AssertionError` → `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`（不得为 `rejected`）、无 catalog 最终文件、无暂存残留、`recover_original` 为 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`。
- 生效后预算失败：`catalog_before_publish` 的 `advance_time` 令外层 deadline 命中 → `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`（package 已生效，不保留 BUDGET 码）；`package_before_publish` 的同类预算失败 → `rejected/False/SYNTHETIC_BUDGET_EXCEEDED`。
- 静态守卫：`_publish_no_replace` 形参为 `parent_fd, source_name, target_name, *, directory=False`；AST 检查模块不存在 `-100` 常量，rename 原语调用不使用 `AT_FDCWD`；`_publish` 不使用 `_package_root`/`_catalog_root` 拼接发布或清理路径；`__all__` 与公开签名不变。

## 4. 测试、写域与门禁

主代理独占本 ADR、测试计划、入口状态文档与保护清单维护；测试独占新行为测试文件 `tests/unit/test_synthetic_source_publish_hardening.py`、Red/Green 证据与元数据；审查独占 Ready 与实现复核报告。独立 Ready 后先观察真实 Red，再授权唯一实现写域 `src/shadow_rpa/execution/synthetic_source.py`。Green 阶段执行目标（新文件 + 既有 66 项）、全量 unit、全量 spec、`tools/check_m0.py`、`git diff --check` 与无缓存重建后的 Docker checks；每项保存命令、UTC、退出码、完整输出、文件哈希与 `.metadata.json`。受保护输入按 successor 维护 v16，并同步 `.dockerignore` 与 `tests/spec/test_docker_contract.py` 白名单；历史 v15 原字节保留。独立实现复核无未关闭阻断后才同步状态文档。

## 5. 验收与后果

局部验收为上述行为、既有 66 项回归、真实 Red→Green、全量门禁与独立复核无未关闭阻断。本切片只加固本地合成 runtime 的 publish 生效点与清理，不证明真实平台来源、服务事务、跨进程互斥、断电持久或业务验收；完整 42 条 AC/trace、真实来源、商家 UAT 与生产验收仍 planned/not_run。
