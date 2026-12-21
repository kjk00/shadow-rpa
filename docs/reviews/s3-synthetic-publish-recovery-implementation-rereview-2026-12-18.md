# S3.25 后继 synthetic publish/recover 最小切片实现第二轮独立复核报告（2026-12-18）

## 1. 角色与边界

- 本报告由**独立实现复核角色（第二轮复审）**出具，仅做只读审查。除新建本报告文件外，未修改任何源码、测试、ADR、测试计划、证据、元数据或状态文档。
- 审查对象：上一轮复核报告 `docs/reviews/s3-synthetic-publish-recovery-implementation-2026-12-18.md`（SHA-256 `2a0d9778…969791c`，B=1、R=2、N=2）所指出的 B1/R1/R2/N1/N2 关闭情况，以及主代理声称的修复后 Red→Green、全量门禁与 v15 successor 维护结果。
- 判定基准：ADR-0055 §1–§5、测试计划 `s3-synthetic-publish-recovery-v1` P01–P28，以及上一轮报告冻结的关闭标准。
- 边界声明：本复核只针对**本地 synthetic runtime 的局部技术实现与证据链**，不代表业务批准，不代表完整 42 条 AC/trace 通过，不代表真实来源、服务事务、商家 UAT 或生产验收；所有结论不构成外部签署。

## 2. 审查输入与哈希（含实测）

下列哈希由本角色在审查时对磁盘文件重新计算（SHA-256），与题述给定值逐项一致：

| 输入 | 给定/实测 SHA-256 | 结论 |
| --- | --- | --- |
| `docs/reviews/s3-synthetic-publish-recovery-implementation-2026-12-18.md` | `2a0d977805beead31687ed1d6fc8d7b2c28361398694c5a7c57f1c99b969791c` | 一致（上一轮报告字节未改） |
| `docs/adr/0055-synthetic-publish-recovery-minimal-slice.md` | `4ea44966eda9093d84732317ce6b138368a7bbd802f4a59f746524540a2eca74` | 一致 |
| `docs/test-plans/s3-synthetic-publish-recovery-v1.md` | `63da419e7b879f516392698f2fb277ba364a0478c7678758dac6ffaa29012926` | 一致 |
| `src/shadow_rpa/execution/synthetic_source.py` | `cb28c9484cbf9769f5e0150e04c2449ce5039742f8d5fac0e543b484a886ac68` | 一致 |
| `tests/unit/test_synthetic_source_publish.py` | `5636bd43548e04a599167ab6c4cddc79e5abda7a0829d99d81eddc3e66fc3592` | 一致（最终冻结测试） |
| `…-review-fix-red-2026-12-18.txt` | `700783a6739d6f1c74662f038ce0e44c7ff5baefdf23d4fd1248504e9bd5fbb1` | 一致 |
| `…-review-fix-b1-red-2026-12-18.txt` | `f5ad0edcdf674e982befd8b3368c379e78346de60ab8d220d6daf47dc2a4afa2` | 一致 |
| `…-review-fix-targets-2026-12-18.txt` | `a65d588882838cebbf146bd11c35e855f98179dccbafe817ba53005037dde231` | 一致 |
| `…-review-fix-full-unit-green-2026-12-18.txt` | `82a3d226e2dcce789a24f353ff62f1373b6394184c913480af9a85452d93be62` | 一致 |
| `…-review-fix-full-spec-green-2026-12-18.txt` | `36f544ec5246de6ef6fb6ae95c570c58376a8588d6b0f608ed60e46b7a7f47cf` | 一致 |
| `…-review-fix-m0-green-2026-12-18.txt` | `1b51ed27b3e5df2061204e04112ac38fd6c30b6abd0a00f335591b7b1bdb5518` | 一致 |
| `…-review-fix-docker-checks-2026-12-18.txt` | `7430af3c71fa9241bff19d36fcaf1b4ad396bbb7192547e39664f0eeb7df81cf` | 一致 |
| `…-review-fix-diff-check-2026-12-18.txt` | `c902f61cc33dad295075e5165ed6b8f506d4b0c65b381c70e80d58dee2538a0f` | 一致 |
| `s3-synthetic-row-shared-budget-successor-protected-inputs-v15-2026-12-18.json` | `020f866eeecf85af048dd6afc7128018b7dc1dcf17b8f7d3812313da72933dd0` | 一致 |
| `s3-synthetic-row-shared-handoff-successor-protected-inputs-v15-2026-12-18.json` | `d4b661370f6353bf9f3b24a1816bfcaffeddfc035eb193c1fa070bd84050d8ce` | 一致 |

其他实测哈希（供追溯）：

| 文件 | SHA-256 |
| --- | --- |
| v14 budget 清单 | `68114c97dc8b6ef0438f6c7a370368591f108b1081116d23b4d4eff4ed8d0848` |
| v14 handoff 清单 | `6eeacbea21ce7ff7ae68a264c3e504fd174a4f894bd674d5d14d1638879329fe` |
| 旧 Red metadata（保留） | `51cfb8bac0a04d6993e4f2979196614e33986ca6a6caeeac161edc1f5a846ca7` |
| 旧 Red 输出（保留） | `4fe0b873d6a0bdb98041a99326afc47b6f8012a476be684c7f8fc5ed6ec7ed19` |
| review-fix red metadata | `6fdd98239db960a11b50f71ff49e2938df901c7dbb2c86e8f04609e5751ccec2` |
| review-fix b1-red metadata | `711107639a63b4440eda74275978657ac267b3fb8446928af2a2d4e33428d094` |
| review-fix targets metadata | `3b980a28c9d0a5a6ad643808e985621b299a75e8e888b5e8cb913ed1f48f4e04` |
| review-fix full-unit metadata | `d2209f25c388a6ba3125e1cc4156a8818f23d80fd03e720caf71fedbf442f044` |
| review-fix full-spec metadata | `8109c7eb7d9e1945ed62d7bb6943ba0e67f244b05a5fb73eb05252f42f4967d4` |
| review-fix m0 metadata | `77983b5ec83cb02f7865a770e96da03f4296acd01bf32fa2915e42e4da78dbd7` |
| review-fix docker metadata | `b63eff8a1ba477542cf20badc35ba10f80867d1f7eceb5e57b2eb45d7725cc61` |
| review-fix diff metadata | `f22c1b73f5dd7a1634ea9867e4a60bf17939431880eaf299ef2a38700c4eeae7` |

## 3. 逐项关闭核实

### 3.1 B1：bundle 键原生 str 精确校验（已关闭）

- 当前 `_bundle_identity`（`synthetic_source.py:1068–1076`）在 `type(bundle) is not dict` 后、任何 `frozenset`/字典 lookup 之前，先执行：
  `for key in bundle: if type(key) is not str: _fail(_UNAVAILABLE)`。之后才做三键集合比较与取值、bytes/tuple/UUID 精确类型检查。
- P02（`test_synthetic_source_publish.py:286–314`）已新增两个子例：
  - `str_subclass_key`：三个原生键 + 一个 `_EvilKey("extra")` 额外键；
  - `str_subclass_only_key`：三个键全部为 `_EvilKey`；
  并保留 `_Evil()` 未知对象子例。预期均为 `rejected/False/SOURCE_UNAVAILABLE`。
- 旧实现复现：B1 针对性变体为当前源码仅移除上述 3 行预检（`/tmp/shadow-rpa-publish-b1-prefix-src/.../synthetic_source.py`，SHA-256 `6a4ef5b765f68b126a5fc5fe45d81f40a6345ab739727ee5182a37a3c5c2d44a`，与当前源码 diff 仅该 3 行）。本角色独立复跑 P02：`str_subclass_only_key` 在旧实现 `frozenset(bundle)` 处触发 `_EvilKey.__eq__`，抛出 `AssertionError: str subclass key __eq__ hook triggered`，`FAILED (failures=1)`。说明：`str_subclass_key` 因集合大小不同（4 对 3）在旧实现中未触发 `__eq__`，真正暴露旧缺陷的是 `str_subclass_only_key`；两个子例均已覆盖。
- 当前实现下本角色直接调用验证：`extra_subclass`、`only_subclass`、`evil_obj` 三种输入均返回 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`，未触发 `_EvilKey.__eq__`。P02 在当前冻结测试中通过。

### 3.2 R1：Red/Green 证据链与 P07（已关闭，附文档观察 N4）

- **最终冻结测试 Red**：`review-fix-red` 使用当前测试哈希 `5636bd…` 与禁用态源码变体（`/tmp/shadow-rpa-publish-red-src/.../synthetic_source.py`，SHA-256 `2c572e168b6f2649571e12ed28b0dec0c99d785474875e074ba82ce46a070acc`；与当前源码 diff 仅将 `publish`/`recover_original` 替换为 ADR-0054 disabled 返回）。本角色独立复跑：`Ran 28 tests`、`FAILED (failures=27)`、0 errors、退出码 1，无 import/装配/依赖错误。
- **P07 旧装配错误已消除**：新 Red 中 P07 在 `test_synthetic_source_publish.py:364` 以行为差异失败（实际 `rejected/SOURCE_UNAVAILABLE`，期望 `rejected/BUDGET_EXCEEDED`），不再是 `max_read_ms=0` 导致工厂拒绝、`_context` 装配断言失败；当前 P07（`360–373` 行）使用 `advance_time` probe 与 `max_read_ms=1`。P02/P10/P18 在禁用变体中通过属预期（它们期望拒绝/unknown，disabled 语义恰好一致）。
- **B1 针对性 Red**：见 3.1，真实复现旧实现 `_EvilKey.__eq__` 失败。
- **Green 证据与元数据**：8 份 review-fix 证据均配有 `.metadata.json`，登记完整 `command`、`exit`、`result`、`evidence_sha256`、`key_sha256`；本角色逐项复核：所有 `key_sha256` 与当前磁盘的 ADR/计划/源码/测试/蓝图/v15 清单一致，源码均为 `cb28c948…`、测试均为 `5636bd…`，证据文件哈希与元数据一致，退出码与输出一致。修复后目标证据为 66 项 OK（28 publish + 24 reader + 14 skeleton），全量 unit 1097、spec 764、M0 `ok=385`、diff-check exit 0，均可复现（见第 4 节）。
- **P07 修正说明**：未找到主代理新增的独立修复记录或 metadata note 专门说明 P07 从 `max_read_ms=0` 重写为 `advance_time` 的原因；该修正目前只能从新旧 Red 证据、测试文件差异与上一轮报告推断。鉴于最终冻结测试 Red 已重跑且为纯行为失败、旧 Red 证据/元数据保留、Green metadata 完整，R1 的实质关闭条件已满足；该文字留痕缺口记为新观察 N4（非阻断）。

### 3.3 R2：recover 在 `_busy` 时语义（已关闭）

- 当前 `recover_original`（`synthetic_source.py:1056–1065`）在 `_closed or _busy` 时返回 `_OperationDecision("unknown", False, _UNAVAILABLE)`。
- 测试计划 P01 第 17 行明确「closed/busy 固定拒绝（publish→rejected/False/SOURCE_UNAVAILABLE；recover→unknown/False/SOURCE_UNAVAILABLE，精确语义见 P18）」；P18 亦为 unknown/False/SOURCE_UNAVAILABLE。
- P28（`test_synthetic_source_publish.py:548–566`）已同步断言 `("unknown", False, UNAVAILABLE)`；P28 及 P17/P18 在独立复跑中通过。R2 关闭。

### 3.4 N1：`_publish` 两个 `_ensure_parent` 的 fd 异常关闭（已修复）

- 当前 `_publish`（`synthetic_source.py:1431–1436`）先取得 `catalog_parent`，第二个 `_ensure_parent` 置于 `try/except BaseException`，异常时 `os.close(catalog_parent)` 后重抛；外层 `except (OSError, ValueError, TypeError)` 映射为 `rejected/False/SOURCE_UNAVAILABLE`。
- 内层主体 `try/finally`（`1439–1504`）在 `finally` 中关闭已打开的 `stage_fd`（若存在）、清理 `package_stage`/`catalog_stage`、并关闭 `package_parent` 与 `catalog_parent`。逐路径阅读确认：第二个 `_ensure_parent` 失败、`os.mkdir`/`os.open`/`_stage_package`/`_hit`/`_write_staged` 等异常路径均能关闭已打开父目录 fd，未发现 fd 泄漏路径。N1 修复成立。
- 备注：测试文件未新增专门的 fd 泄漏回归用例（仍为 28 项 publish 测试）；当前为代码审查确认，属非阻断观察。

### 3.5 N2：`package_effect`/`catalog_effect` 的 `_root_ok()`（部分缓解，残留观察）

- `package_effect`（`synthetic_source.py:1446–1455`）与 `catalog_effect`（`1465–1474`）入口均已增加 `self._root_ok()`，随后才执行 `_publish_gate(ledger)` 与 `_publish_no_replace`。N2 建议的根检查已落地。
- **仍为残留观察**（不夸大）：两个 effect 仍以绝对路径 `os.path.join(self._package_root, ...)` / `self._catalog_root` 调用 `_publish_no_replace`（`AT_FDCWD`），未改为使用父目录 fd 或复核 `package_id` 父目录 fd 身份；且 `_root_ok()`（`1649–1657` 行）比较的是已保存根 fd 的 `fstat` 与创建时统计（dev/ino/mode），并不能检测根路径被重命名/替换后重新解析到新目录的情况，也未新增 P25 目录/根替换 barrier 用例。鉴于 ADR-0055 §3 仅明文要求生效点重核 control 门，此项维持非阻断观察：N2 部分缓解、残留观察仍成立。

### 3.6 v15 successor、守卫与白名单（符合）

- v14→v15 两份清单：`budget` 条目数 70、`handoff` 57，均未增删键；`exact_src_files` 均为 33 且与当前 `src` 文件集合一致（spec 守卫断言，独立复跑通过）。
- `supersedes_manifest_sha256` 分别精确等于 v14 文件实测哈希 `68114c97…`、`6eeacbea…`；v14 历史清单 mtime 保持 12:15，字节与上一轮记录哈希一致，历史保留成立。v15 顶层仅新增 `synthetic_publish_recovery_review_fix_successor`，并更新 `created_at_utc`/`sha256`/`supersedes_manifest`/`supersedes_manifest_sha256`/`revision_reason`；所有既有嵌套 successor 记录逐项相同。
- v14→v15 的 `sha256` 仅 3 项变化：`src/shadow_rpa/execution/synthetic_source.py`（`9963f053…`→`cb28c948…`）、`tests/spec/test_durable_rejection_handoff_spec.py`（`9e70643b…`→`71379639…`）、`tests/spec/test_rejected_batch_stop_spec.py`（`34c48f6f…`→`52dd5e69…`）；`review_fix_successor.modified_sha256` 的 before/after 与 v14/v15 条目逐项一致。
- 以 `tools.m0_trace_migration.protected_input_bytes` 授权归一化核对：v15 budget 70/70、handoff 57/57 条目全部与磁盘一致（未归一化时仅 `docs/traceability.csv` 因既有授权三行迁移而差异，属已知授权归一化）。
- 四个内联 `PROTECTED_INPUTS` 守卫（`test_rejected_batch_stop_spec.py`、`test_safety_incident_spec.py`、`test_step_service_linkage_spec.py`、`test_terminal_attempt_cleanup_spec.py`）均已将 `synthetic_source.py` 更新为 `cb28c948…`；两个动态读取 v15 清单的守卫（`test_attempt_receipt_budget_spec.py`、`test_durable_rejection_handoff_spec.py`）均已引用 v15 文件名。
- `.dockerignore` 第 456–457 行已加入 budget/handoff 两份 v15 清单；`tests/spec/test_docker_contract.py` 第 261–262 行已加入 v15 名单。主机全量 spec 764/764 通过（含 `test_docker_contract`）。
- 说明：review-fix 原始 `.txt`/`.metadata.json` 本身未加入 `.dockerignore` 白名单；本轮要求指向 v15 证据清单，v15 清单已加入，且 Docker 证据本身存在 R3（见下）。

## 4. 独立复跑结果

以下均由本角色在当前工作区以只读方式执行（`PYTHONDONTWRITEBYTECODE=1`、`python -B`，未写入仓库文件；执行后 `find` 确认仓库无新增/修改文件）：

| 命令 | 实际结果 | 与证据核对 |
| --- | --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/unit -p test_synthetic_source_publish.py -q` | `Ran 28 tests`，`OK`，EXIT 0 | 与冻结测试/目标一致 |
| `.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_synthetic_source_*.py' -q` | `Ran 66 tests`，`OK`，EXIT 0 | 与 targets 证据 66 OK 一致 |
| `.venv/bin/python -B -m unittest discover -s tests/unit -q` | `Ran 1097 tests`，`OK`，EXIT 0 | 与 full-unit 证据 1097 OK 一致 |
| `.venv/bin/python -B -m unittest discover -s tests/spec -q` | `Ran 764 tests`，`OK`，EXIT 0 | 与 full-spec 证据 764 OK 一致 |
| `.venv/bin/python -B tools/check_m0.py` | `SUMMARY ok=385 warnings=1 failures=0`，EXIT 0 | 与 m0 证据一致 |
| `git diff --check` | 无输出，EXIT 0 | 与 diff-check 证据一致 |
| `PYTHONPATH=/tmp/shadow-rpa-publish-red-src .venv/bin/python -B -m unittest discover -s tests/unit -p test_synthetic_source_publish.py -q` | `Ran 28 tests`，`FAILED (failures=27)`，0 errors | 与 Red 证据 27 failures/0 errors 一致 |
| `PYTHONPATH=/tmp/shadow-rpa-publish-b1-prefix-src .venv/bin/python -B -m unittest tests.unit.test_synthetic_source_publish.SyntheticPublishRecoveryTests.test_p02_bundle_exact_types_and_no_unknown_hooks -q` | `FAILED (failures=1)`，`_EvilKey.__eq__` 触发 | 与 b1-red 证据一致 |
| 当前实现直接验证 `_EvilKey` 额外键/仅子类键/`_Evil()` | 均 `rejected/False/SOURCE_UNAVAILABLE`，无 hook | 符合 P02 |
| Docker checks | **未复跑**（避免构建/容器写操作）；检查证据与本地镜像信息发现异常 | 见 R3 |

## 5. 发现表（ID / 级别 / 问题 / 处置）

| ID | 级别 | 状态 / 问题 | 处置（本角色未修改任何文件） |
| --- | --- | --- | --- |
| B1 | 阻断（上一轮） | **已关闭**：`_bundle_identity` 已在集合/lookup 前对 bundle 每个键做 `type(key) is not str` 精确校验；P02 新增额外子类键与仅子类键子例，旧变体在仅子类键上真实触发 `_EvilKey.__eq__` 失败；当前实现均返回 `rejected/False/SOURCE_UNAVAILABLE` 且不触发 hook。 | 无需进一步修复；保留 P02 子例作为回归守卫。 |
| R1 | 需修订（上一轮） | **已关闭**：最终冻结测试在禁用变体上重跑 Red 为 27 failures/0 errors（P07 已为行为失败），B1 针对性 Red 真实复现旧失败，8 份 Green/Red 证据 metadata 完整登记命令/退出码/哈希并与当前源码/测试一致。 | 实质关闭；P07 修正文字说明缺口见 N4。 |
| R2 | 需修订（上一轮） | **已关闭**：`recover_original` 在 `_closed`/`_busy` 返回 `unknown/False/SOURCE_UNAVAILABLE`，与 P01/P18 一致；P28 已同步断言 unknown 并通过。 | 无需进一步修复。 |
| N1 | 观察（上一轮） | **已修复**：`_publish` 第二个 `_ensure_parent` 异常时关闭已打开的 `catalog_parent`；主体 `try/finally` 覆盖 `stage_fd`、两个父目录 fd 与 stage/catalog 清理；未发现异常路径 fd 泄漏。 | 无需进一步修复；可选补充 fd 泄漏异常注入回归测试。 |
| N2 | 观察（上一轮） | **部分缓解，残留观察**：`package_effect`/`catalog_effect` 已调用 `_root_ok()`，但父目录 fd 身份仍未复核，effect 仍用绝对路径 + `AT_FDCWD`；`_root_ok()` 仅校验已保存根 fd 的 fstat，不检测根路径替换。 | 若需覆盖该威胁模型：effect 改为基于已打开父目录 fd 执行 no-replace，或在 effect 内重新解析并核对根/父目录 `(st_dev, st_ino, st_mode)` 与创建时身份一致，并补 P25 目录/根替换 barrier 用例；否则按 ADR-0055 §3 维持非阻断观察。 |
| R3 | **需修订（本轮新发现，未关闭）** | **Docker checks 证据来自陈旧镜像，未验证当前源码/测试/v15**：`review-fix-docker-checks` 输出为 `Ran 1031 tests`（当前工作区 unit 为 1097，差值 66 恰为 skeleton 14 + reader 24 + publish 28），M0 为 `ok=207`/200 个 JSON parsed（主机为 `ok=385`/378 个 JSON parsed），且输出中 0 次出现 v14/v15 清单；本地 `docker images` 显示 `shadow-rpa-checks:latest` 创建于 `2026-12-18 11:09:14 +0800`（03:09:14 UTC），早于源码（12:24）、测试（12:41）、`.dockerignore`/v15（12:42）。`docker compose run --rm checks` 未加 `--build`，不会重建既有镜像。因此该证据及 metadata 虽登记当前哈希，实际容器运行的是旧代码/旧测试，且未验证 v15 白名单（旧一轮 Docker 证据同样为 1031，说明 Docker 门禁从未覆盖本切片）。 | 执行 `docker compose build --no-cache checks`（或 `docker compose run --build --rm checks`）重建镜像后重跑，确认容器内 unit 1097、spec 764、M0 `ok=385` 且输出解析到 v15 清单；重新生成 Docker 证据与 metadata（更新命令、UTC、退出码、结果与 `key_sha256`）。在 R3 关闭前，不应宣称 Docker 门禁已对当前实现通过。 |
| N3 | 观察（本轮新发现，非阻断） | **`_publish` 外层 except 的残留边界**：`_bundle_identity` 修复后只会抛 `_ReaderStop`，外层 `except _ReaderStop` 可捕获，当前不存在 hook 异常逸出路径；但外层 `except (OSError, ValueError, TypeError)`（`synthetic_source.py:1507–1508`）未覆盖 `AssertionError`/任意 `Exception`（防御纵深不足），且 package 生效后（`package_visible=True`）若 catalog 暂存阶段 `_write_staged` 的 `os.open`/`os.write`/`os.close` 抛出原始 `OSError`，会被外层映射为 `rejected/SOURCE_UNAVAILABLE`，而 ADR-0055 §3 要求该窗口故障结果只能为 `unknown`。 | 可选加固：在 `_write_staged`/暂存路径将原始 `OSError` 转为 `_ReaderStop(_UNAVAILABLE)`，或在 `_publish` 外层 except 中依据 `ledger.get("package_visible")` 返回 `unknown`；对不可预期异常增加防御性映射并补相应故障注入测试。当前 P25 的 probe 故障路径均通过，属潜在边界而非现存测试失败。 |
| N4 | 观察（本轮新发现，非阻断） | **P07 修正缺少文字说明**：旧 Red 的 P07 装配错误及测试改写原因仅记录在上一轮复核报告中；主代理未新增修复记录/metadata note 说明 P07 从 `max_read_ms=0` 改为 `advance_time` probe 的理由，也未在文字中登记旧测试哈希 `fa93f96b…` 到 `5636bd…` 的变更。 | 建议补一段简短修复记录或 metadata note，写明旧 Red 测试哈希、P07 装配错误原因、新 P07 设计（`advance_time` probe + `max_read_ms=1`）及最终冻结测试重跑结果；不阻断代码结论。 |

## 6. 结论

- 上一轮问题关闭情况：**B1、R1、R2 已关闭；N1 已修复；N2 已部分缓解（父目录/路径身份复核仍为残留观察）**。当前代码实现与主机门禁（publish 目标 28/28、合成源目标 66/66、全量 unit 1097/1097、全量 spec 764/764、M0 `ok=385 warnings=1 failures=0`、`git diff --check` exit 0）均独立复现且与证据一致，未发现新的代码阻断或合同破坏；v15 successor 继承、历史 v14 字节保留、四个内联守卫及两个动态守卫、`.dockerignore`/`test_docker_contract` 的 v15 白名单静态核对均符合。
- **但本轮新发现 R3（需修订，未关闭）**：修复后 Docker checks 证据来自 `2026-12-18 11:09:14 +0800` 构建的陈旧镜像（容器内仅 1031 项 unit、M0 `ok=207`/200 JSON、无 v15 清单），并未实际执行当前源码/测试与 v15 白名单。按 ADR-0055 §5 的 Green 门禁与证据一致性要求，**当前暂不宜进入状态同步**；应先重建镜像重跑 Docker checks，确认容器内 unit 1097、spec 764、M0 `ok=385` 并解析 v15 清单，重新生成证据与 metadata 后，再由独立角色确认 R3 关闭。
- 若将 R3 作为纯证据补齐项处理，则在 R3 关闭后，本报告可明确结论为：**上一轮 B1/R1/R2 已关闭，N1 已修复、N2 已部分缓解/关闭，局部技术实现可进入状态同步**。N3、N4 为不阻断的加固/留痕观察。
- 本结论**不代表业务批准，不代表完整 42 条 AC/trace 通过，不代表真实来源、服务事务、商家 UAT 或生产验收**；这些仍为 planned/not_run。即使 R3 关闭，结论也仅限 ADR-0055 最小切片的局部技术实现与门禁证据完整。
