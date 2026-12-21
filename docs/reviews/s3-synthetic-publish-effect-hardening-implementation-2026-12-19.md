# S3.25 synthetic publish 生效点加固（ADR-0056）独立实现复核报告（2026-12-19）

## 1. 头部、范围与边界

- **切片**：ADR-0056“synthetic publish 生效点目录 fd 绑定、故障窗口与暂存清理加固最小切片”（H-A fd-bound publish effect primitive、H-B parent directory identity recheck、H-C failure window classification + complete fd-relative staging cleanup、H-D existence negative-proof distinction）。
- **日期**：2026-12-19。
- **审查范围**：独立重算并核对冻结规格、实现写域、行为测试、Red/Green 证据与 metadata、v15/v16 保护清单及必要守卫；独立运行主机与容器门禁；对新增实现做逐行审查与边界探测。除新建本报告外，**未修改**任何源码、测试、文档、证据、metadata 或清单文件。
- **边界声明**：本切片仅加固本地 synthetic runtime 的 publish 生效点、故障窗口与暂存清理，**不代表业务批准**，不构成完整 42 条 AC/trace 通过、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 或生产验收；这些仍为 planned/not_run。

## 2. 被审查产物与重算 SHA-256

下列哈希均由本角色对磁盘文件重新计算（`shasum -a 256` / Python `hashlib`），与题述给定值逐项核对。

| 产物 | 重算 SHA-256 | 结论 |
| --- | --- | --- |
| `docs/adr/0056-synthetic-publish-effect-identity-hardening.md` | `796fcf790c779b6bf7fe51271cafb846b10da4ee42a6af052f3f442a6f9ab882` | 与给定一致 |
| `docs/test-plans/s3-synthetic-publish-effect-hardening-v1.md` | `f3ef33e20dee85cf93171a3d246716021e07613d8cd66cb92fad2079c2161dfb` | 与给定一致 |
| `docs/reviews/s3-synthetic-publish-effect-hardening-ready-2026-12-19.md` | `b928d4e4cc42ca42f8584e00817eccf8eec72588a99d31d2b1e5bf848443b615` | 与给定一致 |
| `src/shadow_rpa/execution/synthetic_source.py` | `27051cde9eeab742a8a00225b54037339db3cd6ce933c845d445dae0f6848e15` | 与给定新值一致（旧基线 v15 记录 `cb28c948…`） |
| `tests/unit/test_synthetic_source_publish_hardening.py` | `3e20966881ce9c12965ccc2963f97c89d3b0c150694cbe1987f57428a7024ef1` | 与给定一致 |
| `docs/adr/0055-synthetic-publish-recovery-minimal-slice.md` | `4ea44966eda9093d84732317ce6b138368a7bbd802f4a59f746524540a2eca74` | 上游只读合同，与 Ready 记录一致 |
| `docs/adr/0054-synthetic-reader-minimal-slice.md` | `5176d670f0446368ddf73ecad8c1e618215bb11f64c5926e817232a009cbe416` | 上游只读合同，与 Ready 记录一致 |
| `docs/adr/0040-synthetic-source-runtime-contract.md` | `bc4fbbd6d5dc7c9a1d5dc731c586b72717fd3b5196c7ae302c4bedd39404c388` | 上游只读合同，与 Ready 记录一致 |
| `docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json` | `3b884e8dcc5ff8a42068413acb351fd26d4b974dde23093d74240972c8b7fb68` | 与 metadata key_sha256 一致 |
| v15 protected-inputs `…budget…v15-2026-12-18.json` | `020f866eeecf85af048dd6afc7128018b7dc1dcf17b8f7d3812313da72933dd0` | 历史文件保留；v16 `supersedes_manifest_sha256` 一致 |
| v15 handoff `…handoff…v15-2026-12-18.json` | `d4b661370f6353bf9f3b24a1816bfcaffeddfc035eb193c1fa070bd84050d8ce` | 历史文件保留；v16 `supersedes_manifest_sha256` 一致 |
| v14 protected-inputs / handoff | `68114c97…` / `6eeacbea…` | v15→v14 supersedes 哈希链一致，历史保留 |
| v16 protected-inputs `…budget…v16-2026-12-19.json` | `2b586b0678b075d3e70d41941f7265592a9f28c11edf076802f1d720dd4ac8e0` | 结构完整，70 项，supersedes v15 |
| v16 handoff `…handoff…v16-2026-12-19.json` | `9c94e95766e9aeb0653d6ea2b2dfb1a484bda46613563442291977e3d65f13c8` | 结构完整，57 项，supersedes v15 |

### 2.1 证据文件哈希（txt / metadata）

| 证据前缀 `s3-synthetic-publish-effect-hardening-`（2026-12-19） | txt SHA-256 | metadata SHA-256 |
| --- | --- | --- |
| `red` | `6a641e9ab9c80f9f7242c05478f6fd13142bc2894f5023edd7546b4f4f11f81b` | `6f9cb061ecb6c5cecb50219e31c3e8710cc92ba14e0ab6195992e35f05ccc00b` |
| `targets` | `a9d70269a73dffe60693a0e7251f04684e6f992fe15945f0946e57f363a5cf49` | `41acd7f8cfbc4cf6f5bafef81b44ddec56cce6f1bae4f9044f66be9c326e1034` |
| `full-unit-green` | `c541f3cc8a699dca58ce9250b7d78ff3cd76830f19c8bee482443539e4c7b6ed` | `168896f293a95ee197673b7a649764bad0d9680c0f86697e96680c667d89f608` |
| `full-spec-green` | `cce6518f3a2f7b84b196cdbb52d966cf44bf48084243b601f0e3f8ea692b1240` | `f252462a63500b5014cad1423f3b0a6543252223ffa070726b40f28ec2c8a847` |
| `m0-green` | `5f14d57feb60615afcd5a52b428ac967014bea3ecb00bfd4de2cfff0304c3e74` | `f1ce5e5430c2f9a0931439a704b7511906d8f36061ccd1382dd573aedd2c627a` |
| `diff-check` | `6b2f06c4663df81dbee51f7234bc5228ade9c0370c144725bec68a1be9dfa23e` | `1b47e9ad147f57182b3b70b48d94feb0b0c8dd4bec3e1d1779de1e6607c657dd` |
| `docker-checks` | `ce1e3e7cc8b8cbfabe2a8d4dbffd2a871267c227d6543c9452fb9bff55be1b01` | `edcccfee68d952491fa8699f44c2505845aa947ca28fd554681aedea1bffecd0` |

全部 metadata 的 `evidence_sha256`、`evidence.sha256`、`key_sha256` 与实际磁盘文件一致。Red metadata 的 `sha256` 中 `synthetic_source.py` 记录旧基线 `cb28c948…`，与当前磁盘新文件不同属预期历史记录；Red 证据 txt 自身哈希与 metadata 一致。

## 3. 实际执行的独立命令与结果

以下命令均在 `/Users/jj/ai-project/lunwenxiugai/shadow-rpa` 执行：

1. **哈希与清单核对**：`shasum -a 256 …` 与 Python 脚本重算所有命名产物、证据、v14/v15/v16 清单及 metadata 引用哈希。
   - 结果：题述 5 个主产物哈希全部一致；v14→v15→v16 两份清单的 `supersedes_manifest_sha256` 链全部匹配；v16 清单磁盘条目 70/57 项中，除 `docs/traceability.csv` 外原始字节哈希全部匹配；`docs/traceability.csv` 原始哈希 `b249df0c…` 与清单记录 `de589584…` 不同，但 `tools/m0_trace_migration.protected_input_bytes()` 规范化后的哈希为 `de589584…`，与清单一致（这是既有 M0 三行迁移的受控规范化约定，v15 已如此）。
   - v16 相对 v15 仅 3 个受清单跟踪的条目变更：`src/shadow_rpa/execution/synthetic_source.py`、`tests/spec/test_rejected_batch_stop_spec.py`、`tests/spec/test_durable_rejection_handoff_spec.py`；4 个内联 `PROTECTED_INPUTS` spec 的哈希与磁盘/v16 清单核对一致，2 个动态引用 spec 指向 v16，`tests/spec/test_docker_contract.py` 与 `.dockerignore` 已纳入两份 v16 清单。
2. **目标测试**：`.venv/bin/python -B -m unittest discover -s tests/unit -p "test_synthetic_source_*.py" -v`
   - 结果：`Ran 80 tests … OK`，退出码 0（14 项加固 + 既有 66 项）。
3. **全量 unit**：`.venv/bin/python -B -m unittest discover -s tests/unit`
   - 结果：`Ran 1111 tests … OK`，退出码 0。
4. **全量 spec**：`.venv/bin/python -B -m unittest discover -s tests/spec`
   - 结果：`Ran 764 tests … OK`，退出码 0。
5. **M0 静态检查**：`.venv/bin/python -B tools/check_m0.py`
   - 结果：退出码 0，`SUMMARY ok=394 warnings=1 failures=0`，`traceability rows checked (42)`，`WARN 32 planned test paths are absent; expected before implementation`。较证据记录的 `ok=391` 多 3 项，经 diff 确认是证据生成后新增的 3 个 metadata JSON（`diff-check`、`docker-checks`、`m0-green`）被本次扫描计入，不影响通过结论。
6. **`git diff --check`**：退出码 0，无输出（clean）。
7. **Docker 容器检查**：`docker compose run --rm checks`（复用证据中 `--no-cache` 重建后的镜像；本次未重复重建）
   - 结果：退出码 0；容器内 unit `Ran 1111 tests … OK`、spec `Ran 764 tests … OK`、M0 `SUMMARY ok=217 warnings=1 failures=0`，且输出包含 v16 清单。
8. **独立边界探测（只读临时目录脚本，不改仓库）**：
   - AST 检查：模块内无 `-100` 数值字面量（无 `UnaryOp(USub, Constant(100))`）、无 `AT_FDCWD` 文本；`renameatx_np`/`renameat2` 调用第 1/3 参数均为 `Name('parent_fd')`；`_publish` 内无 `_package_root`/`_catalog_root` 属性引用。
   - fd 泄漏探测：H04/H07/H08/H09/H12（含第二次 `_ensure_parent` 失败）/H13 场景发布及 recover 前后 `/dev/fd` 计数差均为 0。
   - committed 重放探测：publish 成功后将 catalog 内容篡改，再次 `publish` 返回 `rejected/False/SYNTHETIC_REGISTRATION_CONFLICT/False`，私有 ledger `phase` 仍为 `committed`，未被改写为 `unknown`。
   - H04/H07 trace 探测：`package_before_publish` / `catalog_before_publish` 事件 `error_code` 均为 `SYNTHETIC_SNAPSHOT_CHANGED`，与预期一致（但见 R2 测试断言缺口）。

## 4. 发现（B / R / N）

### B（阻断，必须修复）：无（B=0）

未发现违反 ADR-0056 §2 或 §3 的实现阻断缺陷。独立审查确认 H-A/H-B/H-C/H-D 的核心实现行为符合冻结合同；未发现 fd 泄漏、替换路径重定向、symlink 跟随、暂存残留、错误窗口映射错误或公开面变更。

### R（收口前必须修复）：2 项

| ID | 位置 | 问题与依据 | 建议最小修复 |
| --- | --- | --- | --- |
| **R1** | `tests/unit/test_synthetic_source_publish_hardening.py:224-236`、`:246-260` | **H01 静态守卫不完整且 `-100` 常量检查为空转**。① Python AST 中源码 `-100` 解析为 `UnaryOp(USub, Constant(100))`，不是 `Constant(value=-100)`，因此 `:247-249` 的 `assertNotEqual(node.value, -100)` 永不触发；若源码写成 `AT_FDCWD = -100` 并以变量名传入 rename 调用，`:256-259` 只检查参数不是 `UnaryOp`，也会漏过。② 测试计划 H01 与 ADR §3 要求核对公开面（`__all__` 与公开签名不变），但本测试只检查 `runtime.publish`、`runtime.recover_original` 两方法（`:231-236`），未检查 `runtime.read`、`runtime.close`、`create_synthetic_runtime` 签名。当前实现本身经独立 AST 检查确实满足约束，但冻结守卫本身未真正覆盖其声称的约束。 | 在 H01 增加对 `UnaryOp(USub, Constant(100))`/常量折叠的检查，或遍历常量与赋值拒绝 `-100`/`AT_FDCWD` 绑定；对 rename 调用断言第 1/3 实参是同一父目录 fd 表达式（如 `parent_fd`）且不是 `AT_FDCWD`；补充 `read`/`close`/`create_synthetic_runtime` 的签名断言（或显式引用既有 P01/R01 守卫并保持同文件可审计）。 |
| **R2** | `tests/unit/test_synthetic_source_publish_hardening.py:320-348`、`:387-406`、`:519-538` | **H04/H07 缺少 trace `error_code` 断言，未完全落实冻结测试计划 H14**。计划 H14 明确要求 H03/H04/H06/H07 对应 `package_before_publish`/`catalog_before_publish` 事件 `error_code == "SYNTHETIC_SNAPSHOT_CHANGED"`；H03（`:317-318`）与 H06（`:384-385`）有断言，H04/H07 未断言，而 H14 测试本身（`:519-538`）只运行 `package_before_publish` 的 `raise_before_effect` 场景，未覆盖 H03/H04/H06/H07。独立探测确认当前实现对 H04/H07 确实记录 `SNAPSHOT_CHANGED`，因此这是测试覆盖缺口而非行为错误。 | 在 H04（symlink/file 两子例）与 H07 发布断言后增加 `events["package_before_publish"]["error_code"] == SNAPSHOT` / `events["catalog_before_publish"]["error_code"] == SNAPSHOT`；并在 H14 或单独断言中确保 H03/H04/H06/H07 的对应 trace 事件均被覆盖。 |

### N（非阻断观察/说明）：7 项

| ID | 位置 | 观察与 rationale | 建议 |
| --- | --- | --- | --- |
| **N1** | `tests/unit/test_synthetic_source_publish_hardening.py:534-536` | H14 trace 脱敏用固定子串 `"/tmp/"` 检查路径泄漏，但主机 macOS 临时目录为 `/private/var/folders/…`（Red 证据失败信息可见），若 trace 泄漏实际临时路径不会被该断言捕获；Docker Linux 下才有效。 | 将 `context["catalog_root"]`、`context["package_root"]`、`self.tmp` 等实际路径加入禁止子串，或断言不包含任意绝对路径前缀。 |
| **N2** | `tests/unit/test_synthetic_source_publish_hardening.py:481-501` | H12 覆盖了第二次 `_ensure_parent` 失败后的决策、无暂存残留与重试，但未直接断言 `catalog_parent` fd 已关闭；ADR §2.6 要求部分初始化只关闭已打开 fd。实现代码 `synthetic_source.py:1550-1555` 已正确关闭，独立探测 `/dev/fd` 计数差为 0。 | 可在 H12 的 `fail_on=2` 子例前后比较打开 fd 数，形成回归守卫。 |
| **N3** | `src/shadow_rpa/execution/synthetic_source.py:1290-1339` | `_cleanup_stage` 为固定的两级遍历（stage 根 → 一级子目录 → 文件），能完整清理当前 stage 形状（`manifest.json`、`shards/*.jsonl`），且每步独立 `try/except OSError`、不跟随 symlink、不调用 `_fail`；但若未来 stage 出现更深嵌套目录，子目录内未清理的目录会导致外层 `rmdir` 失败并被吞掉，留下残留。 | 本切片形状下可接受；若未来扩展 stage 结构，建议改为受深度上限约束的递归 fd 相对删除。 |
| **N4** | `src/shadow_rpa/execution/synthetic_source.py:1220`、`:1227`、`:1243`、`:1412`、`:1427`、`:1429`、`:1451`、`:1455` | `_write_staged`、`_stage_package`、`_verify_published_facts` 的 `finally` 中 `os.close(...)` 未包 `try/except OSError`；若 close 自身抛 OSError，可能掩盖原始 `_ReaderStop`/异常或逸出。当前路径下结果通常仍映射为 `SOURCE_UNAVAILABLE`，且不覆盖已作出决策（决策后的清理/父 fd 关闭均已独立捕获），风险较低。 | 若追求与 §2.6 一致的关闭隔离，可将这些 close 也包独立 `try/except OSError`（非本切片行为阻断）。 |
| **N5** | `src/shadow_rpa/execution/synthetic_source.py:1767-1775`、`:1683-1694` | `_root_ok` 对 `os.fstat(fd)` 的 `OSError` 未捕获，若根 fd 在运行中被关闭（例如另一线程在 publish 期间调用 `close()`，而 `close()` 未检查 `_busy`），`_hit` 会将其转为 `_ReaderStop(_UNAVAILABLE)`，在 package 生效后表现为 `unknown/UNAVAILABLE` 而非 ADR §2.1 所列 `_root_ok()` 失败的 `SNAPSHOT_CHANGED`；共享根身份分支也抛 `_UNAVAILABLE`（创建时已阻止）。属既有边界，非本切片测试场景。 | 如需严格对齐 §2.1，可将 `_root_ok` 的 fstat OSError 归一为 `_fail(_SNAPSHOT)`，并考虑 `close()` 与 `_busy` 的串行约束。 |
| **N6** | `src/shadow_rpa/execution/synthetic_source.py:1505-1506`、`:1516` | 既有 `not_committed` 重试路径在 `ledger = existing`（`:1516`）之前先执行 `_deadline` 与 `_publish_gate`；若在此处失败，局部 `ledger` 仍为 `None`，外层 `except` 直接返回 `rejected/<code>`，不经过 `_publish_failure`，因此未同步 `_ledger_counters`。可观察 decision 与 phase（保持 `not_committed`、可重试）符合预期，且该路径尚未产生新写量；仅计数同步路径不完整。 | 可记录为观察；若严格按 §2.5“所有失败分类路径同步 `_ledger_counters`”，可将 `ledger = existing` 提前到 `_deadline` 之前并让外层走 `_publish_failure`。 |
| **N7** | `src/shadow_rpa/execution/synthetic_source.py:1674-1679` | `_recover` 仅捕获 `_ReaderStop` 与 `(OSError, ValueError, TypeError)`，未像 `_publish` 内/外层那样捕获 `Exception`；若 `recovery_before_lookup` 的探针或核对路径抛出 `AssertionError`/其他 `Exception`，会逸出 `recover_original`（`finally` 仍更新 `recovery_elapsed_ns`）。当前 H01–H14 未注入此类 recover 异常，属于既有边界。 | 若 §2.5 的“任意 `Exception` 防御”也适用于 recover，可追加 `except Exception: return _OperationDecision("unknown", False, _UNAVAILABLE)`（不捕获 `BaseException`）。 |

## 5. 逐项核对清单（ADR-0056 §2.1–§2.8 与 §3）

| 条款 | 核对结论 | 证据/说明 |
| --- | --- | --- |
| §2.1 精确类型与首错、生效点门次序 | **通过** | `package_effect`（`synthetic_source.py:1572-1580`）与 `catalog_effect`（`:1588-1597`）均严格为 `_root_ok()` → `_parent_ok(...)` → `_publish_gate(ledger)` → `_publish_no_replace`；`_parent_ok` 显式 `_fail(_SNAPSHOT)`；入口/类型/qualification 顺序未变。边界 N5 见上。 |
| §2.2 fd 绑定 | **通过** | `_publish_no_replace(parent_fd, source_name, target_name, *, directory=False)`（`:955-969`）以同一 `parent_fd` 作为 rename 源/目标 dirfd；调用处（`:1577-1578`、`:1594-1595`）仅传相对单名 `.stage-<hex>`、`<revision>`、`.stage-<hex>.json`、`<revision>.json`；模块无 `-100`/`AT_FDCWD`；`_publish` 无 `_package_root`/`_catalog_root`；错误映射 `EEXIST/ENOTEMPTY → REGISTRATION`，其余 `UNAVAILABLE`（`:965-968`）未变。 |
| §2.3 父目录身份 | **通过** | `_ensure_parent`（`:1245-1262`）记录打开 fd 的 `fstat` `(st_dev, st_ino, st_mode)`；`_parent_ok`（`:1264-1282`）仅比较三项，先复核 `parent_fd` fstat，再经保存根 fd 以 `_open_at(root_fd, (name,), directory=True, initial=True)` 逐级 `O_NOFOLLOW` 重新定位并比较；fstat `OSError` 与 `_ReaderStop` 均显式 `_fail(_SNAPSHOT)`；临时 fd 在 `finally` 关闭且 close 异常独立捕获；不比较 `nlink`/`mtime`/`ctime`。 |
| §2.4 根路径替换语义 | **通过** | `_publish` 只使用保存的 `self._roots` 与已打开父目录 fd；H02 实测改名两根本身并在原路径建空目录后仍 `published/True/None`，替换目录条目为 0，原根内出现 package/catalog 事实，同一 runtime `read` 返回蓝图行，`recover_original` 为 `committed_same/True/None`；无路径重解析。 |
| §2.5 故障窗口分类与 error_code 优先级 | **通过**（边界 N6/N7） | `_publish_failure`（`:1471-1483`）以 `phase` 与 `ledger.get("package_visible", False)` 分类：package 生效前 `_ReaderStop(code)` 保留 code、原始 `Exception` 映射 `UNAVAILABLE`、ledger `not_committed`/`retryable=True`/`rejected`；package 生效后仅 `_SNAPSHOT` 保留 `SNAPSHOT_CHANGED`，`_BUDGET`/`_REGISTRATION`/其余及原始异常映射 `unknown/UNAVAILABLE`；`state` 非空时同步 `_ledger_counters`；内/外层均为 `except _ReaderStop` 后 `except Exception`，不捕获 `BaseException`；`committed` 重放失败经外层（局部 `ledger is None`）返回 `rejected/<code>` 且不改 phase（独立篡改测试确认）；重试 `not_committed` 失败路径保持 `not_committed`/可重试并同步计数。边界见 N6/N7。 |
| §2.6 暂存清理 | **通过**（边界 N3/N4） | 内层 `finally`（`:1611-1618`）通过仍打开的 `package_parent`/`catalog_parent` fd 清理 package 暂存目录（`_cleanup_stage`，`:1290-1339`，含嵌套 `shards/` 与文件）及 catalog 暂存文件（`_cleanup_file`，`:1284-1288`），并关闭父目录 fd；清理以 `O_RDONLY|O_DIRECTORY|O_NOFOLLOW` 打开 stage，fd 相对 `listdir`/`unlink`/`rmdir`，每项独立 `try/except OSError` 吞掉，不拼接绝对路径、不使用 `os.path.join`/`shutil.rmtree`、不跟随 symlink、不调用 `_fail`/抛 `_ReaderStop`，不删除 `package_id` 父目录；第二次 `_ensure_parent` 失败仅关闭已打开的 `catalog_parent`（`:1550-1555`），每个 close 独立捕获；清理不改变已作出的 decision。H08/H11/H12 与独立 fd/残留探测通过。 |
| §2.7 oracle 与 Red | **通过**（R1/R2 为守卫/覆盖缺口） | 新测试 oracle 来自冻结蓝图字节、手算条目与 ADR-0055 状态表，未从被测 decision/读取结果反推；故障注入仅 patch `_write_staged(parent_fd, name, data, state, role, t0)` 与 `_ensure_parent(root_fd, name)`，包装器按参数转发/抛错、不依赖返回值形状；Red 证据 14 tests / 20 failures / 0 errors，失败均为断言失败（H01 签名、H02 重定向、H03–H07 身份/映射、H08 残留、H10/H11 异常窗口、H12 pending、H13 预算码），H09/H14 为回归守卫通过，非导入/装配错误。H01 静态守卫缺陷与 H04/H07 trace 覆盖缺口见 R1/R2。 |
| §2.8 保护基线 | **通过** | v14/v15 两份清单原字节保留且 supersedes 哈希链逐级匹配；v16 两份清单按 successor 结构新增 `synthetic_publish_effect_hardening_successor`，仅更新授权源码 `synthetic_source.py` 及受清单跟踪的必要守卫 `test_durable_rejection_handoff_spec.py`、`test_rejected_batch_stop_spec.py` 的身份；4 个内联 `PROTECTED_INPUTS` spec、2 个动态引用 spec、`test_docker_contract.py` 白名单与 `.dockerignore` 已同步 v16/新哈希并通过全量 spec。`docs/traceability.csv` 清单摘要采用规范化基线哈希，与既有守卫读取方式一致。 |
| §3 行为合同 H01–H14 | **通过**（R1/R2 例外见上） | H02 根路径替换、H03–H05 package 父目录替换/移除、H04 symlink/普通文件、H06–H07 catalog 父目录替换、H08–H09 探针失败清理、H10/H11 `OSError`/`ValueError`/`TypeError`/`AssertionError` 窗口、H12 首次/第二次 `_ensure_parent`、H13 生效前后预算码、H14 决策面与 trace 脱敏均按冻结预期通过；独立复核确认无暂存残留、替换对象零写入、父目录保留、错误元组精确匹配。H01 守卫与 H04/H07 trace 断言见 R1/R2。 |

## 6. 证据内部一致性与状态约束核对

- **Red 证据**：txt 记录 `Ran 14 tests`、`FAILED (failures=20)`、`EXIT=1`；metadata 记录 `exit=1`、`result="14 tests, 20 failures, 0 errors"`、`red_is_behavioral=true`、旧源码 `cb28c948…`；txt 中 0 个 `ERROR:`、20 个 `FAIL:`，失败均为行为断言差异，非导入/装配错误。H09/H14 通过符合“回归守卫允许预实现通过”的说明。
- **Green 证据**：targets metadata 记录 80 tests OK、exit 0，txt 实测 `Ran 80 tests … OK`；full-unit 1111 OK、full-spec 764 OK、m0 exit 0、diff-check exit 0、docker exit 0 且 txt 输出与 metadata 结果一致；所有 metadata 引用哈希、证据文件哈希、v16 清单引用均一致；Docker metadata 明确记录 `--no-cache` 重建与 v16 manifests 在上下文中，容器输出含 unit 1111、spec 764、M0 ok=217。
- **无越界声明**：Green/Red 证据与 metadata 中未发现业务批准或完整 42 条 AC 完成的声明；边界声明与 ADR-0056/测试计划/Ready 报告一致。
- **42 行 traceability**：`docs/traceability.csv` 共 42 条数据行；当前磁盘原始内容为 39 行 `planned/not_run` + 3 行既有授权 M0 迁移 `passed`（`m0-technical-exit-2026-12-13.md`，文件 mtime 2026-12-13，本切片未改动）；`tools/m0_trace_migration.protected_input_bytes` 规范化回基线后仍为 42 行 `planned/not_run`，spec 守卫（`test_attempt_receipt_budget_spec.py:242-245`、`test_durable_rejection_handoff_spec.py:240-243`）据此断言全部 42 行为 `planned/not_run` 并通过；`check_m0.py` 报告 `traceability rows checked (42)`。未发现本切片将任何 AC/trace 行标记为通过。

## 7. 结论与限制

- **阻断项：B=0**，无未关闭阻断性实现缺陷；ADR-0056 H-A/H-B/H-C/H-D 的实现行为与冻结规格一致，主机及容器门禁全部通过。
- **收口前必须修复项：R=2**（R1 H01 静态守卫空转/覆盖不足；R2 H04/H07 trace 断言缺失与 H14 覆盖缺口）。两项均为测试/守卫质量问题，不改变实现行为结论；按审查职责本次未修改任何测试或代码，已给出最小修复位置与建议。
- **非阻断观察：N=7**（N1–N7），不阻断收口，建议按需处理（尤其 N1 脱敏路径、N2 fd 计数守卫）。
- **限制声明**：本报告只覆盖本地 synthetic runtime 的 ADR-0056 最小技术切片；**不代表业务批准**，不构成完整 42 条 AC/trace、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 或生产验收；完整 42 条 AC/trace、真实来源、服务事务、商家 UAT 与生产验收仍为 planned/not_run。
