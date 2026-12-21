# M1 无界面 CLI 组合根实现独立复核报告（2026-12-16）

角色：独立实现复核（只读）。被审对象：ADR-0052 r2（已冻结）子切片 3b「M1 无界面 CLI 组合根（本地合成子集）」的实现、行为测试、受保护输入 v9 升级与 Red/Green 证据。报告日期：2026-12-16。

## 0. 只读边界声明

本次复核遵守以下边界，未越界：

- 仅用 `shasum -a 256` / 只读 Python 脚本复算哈希、读取文件，**未修改任何被审文件**，仅新建本报告文件。
- **未**创建 commit、未发布、未发送消息、未暂存（`git diff --cached` 为空）、未运行任何 docker 命令、未安装依赖。HEAD 仍为 `4344ecf`（2026-12-03，S1），`git log --since=2026-12-15` 为空，确认无新增提交。
- **未**读取或修改 `.legacy/pre-rebuild/`（`.dockerignore` 第 36 行对该目录默认拒绝）。
- 仅在本地用现有 `.venv/bin/python -B`（`-B` 禁止写字节码）复跑主机单元测试与静态核对；未运行需要 docker/MySQL 的 E2E（环境不允许，按证据复核）。

## 1. 哈希表（shasum -a 256 复算）

### 1.1 被审实现与规格

| 文件 | 复算 SHA-256 | 对照 |
| --- | --- | --- |
| `docs/adr/0052-m1-cli-composition-and-ingestion-entry-contract.md` | `4b6c69c35abe98032acf8d2aceec420628862e0225fea3b53bfd344111d1dab4` | 与 unit-red 元数据一致；与 e2e-red 元数据不一致（见 R-01） |
| `docs/test-plans/m1-cli-composition-v1.md` | `a298400f1dd2caaa29507fe76cefee9cfc758d401593b47bd62453e67a33cf9d` | 与 unit-red 元数据一致；与 e2e-red 元数据不一致（见 R-01） |
| `src/shadow_rpa/cli/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 0 字节空文件，符合 ADR §2；与 v9 两清单一致 |
| `src/shadow_rpa/cli/main.py` | `8d50c90000ee21da74f4cf1aa35dee9bfa75e75e76a3a8995d78150f2c4a99b0` | 与 v9 两清单一致 |
| `tests/unit/test_cli_contract.py` | `c7b4a0db48da003b70fd56bf39f6253fea6193c02a929e44e8ae03a904b30e3e` | 与 unit-red 元数据一致 |
| `tests/e2e/test_headless_core_pipeline.py` | `bb2c364e2add6a95039aada184378882de0e27c6c2066753720c43bd679210fa` | 与 e2e-red 元数据 `1131796a…` **不一致**（文件在 Green 运行后又被修改，见 B-01/R-01） |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` | 与两份 Red 元数据一致 |

### 1.2 受保护输入 v9 清单与守卫

| 文件 | 复算 SHA-256 | 对照 |
| --- | --- | --- |
| `…budget-successor-protected-inputs-v9-2026-12-16.json` | `31be172aff37a4e381acc57581b11a2dd02864a15c549c82a38196459d5d3d48` | 清单内全部 69 条 sha256 与磁盘字节一致 |
| `…handoff-successor-protected-inputs-v9-2026-12-16.json` | `c6fd16689c0f95b9e349c4788134adcfadafa199395214f64568b01184598b40` | 清单内全部 55 条 sha256 与磁盘字节一致 |
| `tests/spec/test_attempt_receipt_budget_spec.py` | `aa7d4852eb7301fe563050b096d3d7a79cefb7d36e78678dd437e8af8ef97806` | successor `updated_guard_hashes` 已列出；长度断言 `len(m['sha256'])==69` |
| `tests/spec/test_durable_rejection_handoff_spec.py` | `955087e561b961ffe9e8883ee74a1ee08bc9a85ccd39818797c43ead4925d5a2` | 与 budget 清单 sha256、`modified_sha256.after` 一致 |
| `tests/spec/test_rejected_batch_stop_spec.py` | `146f3acaed76ece4fc3e364a74b07a7503489190375d1e39f29f0a0d08cd9dfb` | 与两清单 sha256、`modified_sha256.after` 一致 |
| `tests/spec/test_safety_incident_spec.py` | `6a89bcbe207d0766be61f7a510bdb6d7ae86532e813d53691fc323dc7616f745` | successor 已列出；内嵌守卫 35 条、长度断言 35 |
| `tests/spec/test_step_service_linkage_spec.py` | `b83ab7740d57d9dc05747d256a5ef6910e0500904022a644a594c70d3158d62e` | successor 已列出；内嵌守卫 43 条 |
| `tests/spec/test_terminal_attempt_cleanup_spec.py` | `8bd5f5c00b71a5dcb74751252b1a2e19d261842e2c90432076ae8ad29f50aa4b` | successor 已列出；内嵌守卫 41 条 |
| `.dockerignore` | `8b8f41078f481aae5f6a45014bb37b1fe8660f74dd91eac58d96b69cf492a1fb` | 7 历史日志 + 2 v9 清单显式允许 |
| `tests/spec/test_docker_contract.py` | `c2316e26ec1d18b8cb76d8890f535a90e2f2c7f8be0acb36580d17835912deb4` | 允许清单 7+2=9，其他证据仍拒绝 |

### 1.3 基线（冻结常量，确认未被本切片修改）

| 文件 | 复算 SHA-256 | 与单测 `BASELINE_HASHES` / 基线 |
| --- | --- | --- |
| `pyproject.toml` | `2b12de7f7c9784bec0368222e3124ba539f286a249d84470b7409d67d0dae49b` | 一致 |
| `poetry.lock` | `806e00e4da1805e0483e13ba4dd1d86dafb91ce41dcf6269bd5eee3bfe0a9979` | 一致 |
| `Dockerfile` | `08ab2d15dcba4d1b517bc5e27d8626f195675ac275af6cf454df9a379c4b755a` | 一致 |
| `compose.yaml` | `3860b54450eb1941e6a1040c14394c77dd42beff826c1489a625ef9629d7d782` | 12-04 既有未跟踪文件，本切片未改 |
| `docs/traceability.csv` | `b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629` | 42 行：3 passed + 39 planned |

### 1.4 证据元数据哈希核验

- unit-red 元数据 `inputs` 四项（测试、ADR、计划、fixture）全部与当前文件一致，元数据注明「Replayed with final test bytes」。
- e2e-red 元数据 `inputs` 中 ADR=`96b7d56e…`、计划=`e67ba174…`、E2E 测试=`1131796a…`，**均不等于当前冻结文件**（见 R-01）。E2E Red 元数据本身哈希未单独记录（其为被审输入而非基线）。

## 2. 执行检查摘要

| 检查项 | 方法 | 结论 |
| --- | --- | --- |
| 公开表面/签名 | 读 `main.py` + 本地导入 | `__init__.py` 0 字节；`__all__==["main"]`；`main(argv=None,*,stdout=None,env=None)->int`，仅 `__main__` 守卫 `raise SystemExit(main())`；符合 ADR §2（类型标注细节见 N-01） |
| 9 阶段顺序 | 逐行核对 `main`/`_execute` | argv→env 类型→配置→源行→凭据→启动→采集→close→迁移/摄取→输出，顺序符合 ADR §1/§3.4；副作用前退出正确；一处阶段顺序偏差见 R-02 |
| 13 键规范 JSON | 读 `_payload`/`_write` + 本地复跑 | 13 键齐全；`sort_keys=True, ensure_ascii=False, separators=(",",":"), allow_nan=False` + 单换行；`stderr` 空；符合 |
| 退出码 0–6 | 矩阵逐项核对 | 成功 0、内部错误 1、参数/配置/凭据 2、边界/采集 3、等待人工 4、迁移/摄取 5、清理失败 6；符合 |
| 启动失败清理优先级 | 核对 §3.4 ⑥ | `start.passed is False` 时先判启动清理，失败优先 6、成功保留边界码 3；不调用 `run.close()`；符合 |
| `close()` 抛异常 cleanup=null | 核对 ⑦⑧ `try/except` | 异常或非法返回 → `cleanup_summary=None`、`cleanup_ok=False` → 6 + `CLI_CLEANUP_FAILED`；符合 |
| `CLI_INTERNAL_ERROR` 按阶段填充 | 核对 §4.1 各阶段 `ctx` 状态 | ②/③④/⑤/⑥/⑦/⑨/⑩ 各阶段字段填充与表格一致；清理失败优先于内部错误；符合 |
| 孤立代理项/非有限数字 | 核对 `_native_text`/`_validate_json_strings`/`_finite_float`/`_reject_constant` + AST 测试 | UTF-8 编码校验拒绝孤立代理项；`1e400`/`NaN`/`Infinity` 拒绝；本地 32 单测 OK；符合 |
| 符号链接词法解析 | 核对 `os.path.abspath` + `dirname` + C15 | 不解析配置符号链接目标；源行相对路径按词法配置父目录；指向普通文件的符号链接接受；符合 |
| 凭据边界 | 核对 `_KEY`/`env.get`/`MySqlConnectionConfig` | 仅读 `SHADOW_RPA_MYSQL_PASSWORD`；`password=field(repr=False)`；只封装进 `MySqlConnectionConfig`→`MySqlIngestionStore`；不作为参数传给采集/边界/摄取；符合 |
| 导入边界/无动态执行 | C01 AST + 人工复核 `import` 段 | 仅标准库 + 5 个允许项目模块；无 `pymysql`/私有模块/`migrations`；无 `eval`/`exec`/`subprocess`/`os.system`/`sys.exit`；其他包不反向导入 cli；符合 |
| 0 订单跳过数据库 | 核对 `if not orders: return 0` | 在 `apply_migrations` 之前，不连库不迁移；符合 |
| 仅 `MigrationError` 捕获映射码 | 核对 ⑨ | `except MigrationError` 在前并校验 `_MIGRATION_CODES`，其余 `Exception` 走 1；符合 |
| 调用关键字边界 | C08 AST + 签名比对 | `collect_bounded_orders(run/request/source_rows/clock/cancel/start_page)`、`ingest_order_batch(port/context/orders)` 精确匹配；符合 |
| 测试黑盒性 | 通读两个行为测试 | 期望来自 fixture/ADR 与硬编码规范常量，未调用被测实现生成期望；AST 静态检查基于规格；黑盒成立 |
| Red 环境区分 | 读元数据与 txt | 主机 32/32、容器 16/16 均为显式 `self.fail(MISSING_CLI)`，0 errors；浏览器/驱动/DB 错误不计业务 Red；版本与拓扑符合 ADR-0047/0051 |
| v9 计数与守卫哈希 | Python 独立复核 | budget 69 / handoff 55 / exact_src 32 / 内嵌 44·35·43·41 / 长度断言 69·35 全部一致；清单全部 sha256 与磁盘一致 |
| 越界宣称 | grep CLI 相关文档 | ADR/计划/规格复审均显式免责，无比宣称；无 CLI 实现报告 |
| trace 状态 | 解析 `traceability.csv` | 仍为 3 passed + 39 planned，未升级 |
| Docker/依赖/commit | git + 哈希 | 未改 pyproject/poetry.lock/Dockerfile/compose；无 commit、无暂存 |

## 3. 问题分级

分级：**B=阻断（Blocker）**、**R=需修订（Revision）**、**N=非阻断观察（Note）**。

### B-01（阻断）：E2E「Green」证据实际为 2 失败，且无最终测试文件的通过运行

- **证据**：`docs/test-reports/evidence/m1-cli-composition-e2e-green-2026-12-16.txt` 内容为 `Ran 16 tests … FAILED (failures=2)`；E13 `test_e13_delayed_load_success` 与 E14 `test_e14_iframe_rows_success` 在 `assert_no_residue` 失败：`browser/boundary residue: dirs=['shadow-rpa-boundary-22ojg67b'] processes=[]`。这是全证据目录中唯一的 E2E Green 文件（grep 全 evidence 无其他 E13/E14 通过记录）。
- **加剧因素**：该 Green 文件时间 14:33，而 `tests/e2e/test_headless_core_pipeline.py` 时间为 14:35（之后被修改）；当前文件中新增了 `clean_boundary_dirs()`（第 245–247 行）及 E08 的 `self.addCleanup(clean_boundary_dirs)`（第 602 行），且 `assert_no_residue` 失败行号由运行时的 260/699 变为当前 266/706——证明测试文件在 Green 运行后被改动，且**改动后未重新运行 E2E**。
- **性质判断**：两处失败的残留目录名完全相同、`/proc` 进程为空，最可能是 E08 故意注入 `cleanup_partial_temp_profile` 故障遗留的 `/tmp` 目录造成的跨用例污染，而非 delayed_load/iframe_rows 自身清理缺陷；但无论成因如何，当前证据不能证明最终测试文件下 E01–E16 全绿。
- **建议**：用最终测试字节在 ADR-0047 隔离容器 + 真实 MySQL 上重跑 E01–E16，生成新的、明确 `Ran 16 tests … OK` 的 Green 证据（含命令/时间窗/输出哈希/输入哈希元数据）；在此之前不得接受 Green。

**因此阻断数 = 1，非 0 阻断。**

### R-01（需修订）：E2E Red 元数据输入哈希与冻结文件不一致，未按最终字节复现 Red

- **证据**：e2e-red `.metadata.json` 中 `inputs` 记录 E2E 测试=`1131796abd…`、ADR=`96b7d56e…`、计划=`e67ba174…`，而当前复算分别为 `bb2c364e…`、`4b6c69c3…`、`a298400f…`；对照 unit-red 元数据明确写有「Replayed with final test bytes」且四项输入全部匹配。E2E Red txt 的 `setUp` 行号为 267，当前文件为 274，佐证 E2E 测试在 Red 之后变更。
- **影响**：Red 门禁要求「先编写上述测试，在 `shadow_rpa.cli` 不存在时观察有效 Red」。当前 E2E Red 证据对应的是早期测试/规格字节，未覆盖最终 E13/E14 版本。
- **建议**：以最终 E2E 测试与冻结 ADR/计划字节，在移除 `shadow_rpa.cli` 的临时副本中复现 Red，更新元数据 `inputs` 哈希（应保持 16 failures、0 errors、全为显式缺失模块）。

### R-02（需修订）：路径文本校验与 env 类型校验的阶段顺序与 ADR 不一致

- **证据**：ADR §3.4 定义阶段①为「`argv` 类型/语法/**路径文本**」，阶段②为 env 类型检查；§2 明确「env 类型检查固定在顺序②（argv 校验之后）」。但 `main.py` 中路径文本校验（`_native_text(argv[2], 1, 4096)`，第 407 行）位于 `_execute()` 内，而 env 类型检查在 `main()`（第 593 行）先于 `_execute()` 调用（第 596 行）。本地实测：`main(["ingest-orders","--config","bad\x00path"], env=object())` 返回退出码 **1 / CLI_INTERNAL_ERROR**，按冻结合同应命中①返回 **2 / CLI_ARGUMENT_INVALID**。
- **影响**：仅在「路径文本非法 **且** env 非 Mapping」组合下出现；ADR §2 给出的两个示例（参数语法非法 + 非法 env；语法合法指向非法/缺失配置 + 非法 env）实现均满足，现有 C10/C13 未覆盖该组合，故不影响已记录 Vector。
- **建议**：将路径文本校验前移到 `main()` 的阶段①（与 argv 类型/语法同批），或在阶段②之前完成路径文本判定，使顺序与 §3.4 严格一致；补充一条 C 系列负例锁定该组合。

### N-01（非阻断）：`main` 的 `argv` 类型标注为 `Any`

- ADR §2 签名为 `argv: Sequence[str] | None`，实现为 `argv: Any = None`（第 576 行）。运行期已用原生 list/tuple + 全 str 严格校验，行为正确；仅静态签名偏离，建议后续对齐注解。

### N-02（非阻断）：单测 C13 存在无效三元表达式

- `tests/unit/test_cli_contract.py` 第 763–764 行 `call_main(argv, env=env) if expected_code != 2 or identity else call_main(argv, env=env)` 两分支完全相同，属冗余（断言本身正确）。建议简化为一式，避免误导维护者。

## 4. 结论

- **是否 0 阻断：否。** 存在 1 项阻断（B-01）、2 项需修订（R-01、R-02）、2 项非阻断观察（N-01、N-02）。
- **是否接受「M1 无界面 CLI 本地合成闭环实现 Green」：不接受。** 唯一 E2E Green 证据显示 `FAILED (failures=2)`，且最终测试文件在该运行后又被修改而未复跑，无法确认 E01–E16 全绿；须按 B-01 重跑并留存通过证据后重新复核。
- 实现代码本身对照 ADR-0052 r2 的公开表面、9 阶段顺序、13 键 JSON、退出码、清理优先级、凭据/导入边界、调用关键字、0 订单跳过与迁移错误码映射均逐项符合；单元测试主机复跑 32/32 通过；v9 清单计数与守卫哈希、docker 允许清单、trace 状态、基线哈希与「无 commit/无越界宣称」均核验通过。缺陷集中在**证据闭环**（E2E Green/Red 与最终字节脱节）与一处**阶段顺序细节**。

## 5. 范围声明

- 本复核**不确认**完整 AC-CLI-001-01 / AC-ADP-001-01 / AC-DATA-001-01 / AC-EXEC-002-01 / AC-DATA-002-01 通过，**不确认** B11、完整 M1 或生产验收。
- 完整 42 条 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run；本复核不改变 `docs/traceability.csv`。
- ADR §7 / 测试计划 §4.3 标为 `not_run` 的防御分支（启动失败且启动清理失败、`run.close()` 抛异常/非法返回、`cleanup_clock_invalid`、防御性 `canceled`、`waiting_human` 非 `"login"`、⑥⑦⑨⑩ 阶段非预期内部异常、`stdout.write` I/O 故障、`INGESTION_COMMIT_UNKNOWN`、1213 二次死锁、迁移中途 DDL 失败重跑等）不因本次复核转为已验证。
- 本复核未运行 docker/安装依赖/提交/发布/消息，未读取 `.legacy/pre-rebuild/`，未修改除本报告外的任何文件。

## 6. 复核后处置补记（主代理，2026-12-16）

- **B-01 已关闭**：以复核修复后的最终实现字节在 ADR-0047 隔离容器 + ADR-0051 MySQL 上复跑 E01–E16，证据 `docs/test-reports/evidence/m1-cli-composition-e2e-green-2026-12-16.txt` 为 `Ran 16 tests … OK`，输出 SHA-256 `64d52fe5f77e0b3c2bbfd5121f13050717e5b9995f9d45b784604b4da92af078`；元数据记录 green4、时间窗与最终 `src/shadow_rpa/cli/main.py` 哈希 `23ae1a409b25efcd2a62669f2f42aa5db23b95f95abcde2524829df73d7007b150a0712576550`。
- **R-01 已关闭**：使用最终冻结 ADR/测试计划与最终 E2E 测试字节，在移除 `shadow_rpa/cli` 的临时源码副本中以相同隔离拓扑复现 Red；证据为 `Ran 16 tests … FAILED (failures=16)`、16 条显式缺失模块断言、`0 errors`，输出 SHA-256 `0f24d61baa32606279093362b8914b6c93f1208f1e3c7a1cfc0b4307c67db838`，元数据注明 setUp 行号 274 与 red 源码副本。
- **R-02 已关闭**：`main()` 阶段①现同时完成 argv 类型、语法与路径文本校验（`_argv_path_text_ok`），之后才执行阶段② env 类型检查；新增独立回归测试 `tests/unit/test_cli_argument_stage_review_fix.py` 锁定“路径文本非法 + env 非 Mapping”组合返回 `2 / CLI_ARGUMENT_INVALID`。该回归测试独立于受保护的 C01–C16 字节集，因此原测试文件哈希保持 `c7b4a0db48da003b70fd56bf39f6253fea6193c02a929e44e8ae03a904b30e3e`。
- **N-01 已关闭**：`main` 的 `argv` 标注改为 `Sequence[str] | None`，运行期 list/tuple 严格校验不变。
- **N-02 保留为观察**：冗余三元表达式位于受保护的 `tests/unit/test_cli_contract.py` 字节集内；为避免不必要的受保护输入膨胀，本轮不修改该字节，后续随该测试文件计划性修订一并处理。
- v9 两份受保护输入清单保留文件名与条目数，追加 `m1_cli_composition_review_fix_successor`，更新 `main.py`、`test_rejected_batch_stop_spec.py` 及四个内嵌守卫的实现哈希；budget/handoff 清单新 SHA-256 分别为 `5cf02c46c3141f2adeecbd8e6e7549a9b20f2a530790415b9c1a2d36af8d39e3`、`86c3e73e8091346821f920a161d9f83cb90ca429df73d7007b150a0712576550`。
- 复核修复后重建并复跑 Docker checks：`Ran 1015 tests … OK`、`Ran 764 tests … OK`、`SUMMARY ok=195 warnings=1 failures=0`；输出 SHA-256 `2334e7a7d16298709c1a62c7506eda9b2a31089e73f735fa82952f73f931aae6`（build）与 `464eef97dd4bb78233d75e8c4a6b957cbdf519387f47b03ad619deea3a1ce76c`（run）。
- 处置后状态：B=0、R=0、N=1（N-02 非阻断）。本补记不改变原始复核报告 §1–§5 的历史结论，也不改变 trace 的 3 项 M0 passed、39 项业务 planned/not_run。
