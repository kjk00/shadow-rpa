# M1 无界面 CLI 组合根与订单摄取端到端规格独立复审报告（r2，2026-12-16）

- 审查角色：独立规格复审角色（与开发/测试角色分离；未参与被审 ADR/测试计划的编写、r1 处置或实现/行为测试编写）。
- 审查日期：2026-12-16。
- 被审对象：ADR-0052 草案 r2 与配套测试计划草案 r2；对照 r1 独立规格审查报告及其 §5.2 的 R-01–R-12、§5.3 的 N-01–N-14。
- 审查性质：仅针对规格文本、r1→r2 处置对照及与已冻结基线/已实现接口的静态一致性做对抗性复审；不执行行为测试、不启动浏览器/数据库/容器、不安装依赖、不创建提交。

## 1. 被审对象与哈希表（本次实际 `shasum -a 256` 复算）

| 文件 | 角色 | SHA-256（本次复算） |
| --- | --- | --- |
| `docs/adr/0052-m1-cli-composition-and-ingestion-entry-contract.md` | 被审 ADR 草案 r2 | `96b7d56e1bd8633352703283cae9804df57b8fc204ec1037c776551d34383201` |
| `docs/test-plans/m1-cli-composition-v1.md` | 被审测试计划草案 r2 | `e67ba174dc6476fcbeff7de95d93409d860de9162dcf737245859b36007348bd` |
| `docs/reviews/m1-cli-composition-spec-2026-12-16.md` | r1 审查报告（对照基线） | `b742bac5dca306fdd4f12e4a33043bcaf6cf5c0e622474408d149bcc83de1e8f` |

本次唯一写入文件为本报告；上述三个被读文件在审查期间均未修改。

## 2. 只读边界声明

- 未修改任何源码、测试、ADR、测试计划、fixture、既有报告、配置或 `.dockerignore`；唯一写入为新报告 `docs/reviews/m1-cli-composition-spec-r2-2026-12-16.md`。
- 未创建 commit、未发布、未发送消息、未安装依赖、未创建或启动容器、未运行行为测试/浏览器/MySQL。
- 未读取、执行或修改 `.legacy/pre-rebuild/`；未读取任何秘密或真实凭据；未使用网络。
- 仅执行 `shasum -a 256`、文本读取、`grep`、只读 Python 静态解析/JSON 加载等只读操作（`.venv/bin/python -B`，不写 `.pyc`）。

## 3. 实际执行的只读检查与结果摘要

| 检查 | 结果摘要 |
| --- | --- |
| 三文件哈希复算 | 见 §1；与任务给定值一致。 |
| r1 报告全文 + r2 ADR 全文 + r2 测试计划全文 | 已逐行读取；r2 ADR §8 提供 R-01–R-12 处置对照，测试计划状态标注 r2。 |
| `order_record` DDL（`migrations.py:89-108`） | 15 列：`tenant_id`/`account_id`/`external_id`/`platform`/`shop_external_id`/`status`/`total_amount`/`currency`/`source_created_at`/`source_created_at_raw`/`source_updated_at`/`source_updated_at_raw`/`source_timezone`/`provenance`(JSON)/`updated_at`。E01 的 11 字段 + provenance + platform/shop（identity）+ updated_at（时间窗）恰好覆盖全部 15 列。 |
| `audit_event`/`outbox_event` DDL（`migrations.py:110-137`） | `audit_event` 9 列：`audit_id`/`tenant_id`/`action`/`target`/`result`/`request_id`/`created_at`/`reason`/`evidence_ref`——**无 `payload`/`attempts`/`published_at` 列**。`outbox_event` 含 `payload JSON NOT NULL`、`attempts INT`、`published_at DATETIME(6) NULL`。 |
| 写入实现（`mysql_store.py:537-589`） | `audit_event` 写入 9 列（无 payload）；`outbox_event.payload` 为 JSON，恰好 9 键：`receipt_id`/`batch_id`/`entity`/`inserted_count`/`updated_count`/`unchanged_count`/`accepted_count`/`tenant_id`/`attempt_id`，`attempts=0`、`published_at=NULL`。 |
| provenance 9 键来源 | `_record_provenance`（`domain/common.py:142-151`）产出 7 键，`bounded.py:517-520` 补 `fixture_id`/`case_id` 得 9 键，`ingestion.py:172-203` `_validate_provenance` 校验；fixture `expected.provenance` 实际为 9 键。E01 的 9 键声明可推导。 |
| fixture 核对（`controlled-browser-v1.json`） | `expected` 12 字段；`expected.provenance` 9 键；`blocked_external_egress` 含 `must_fail_before_dns_or_connect:true`，与 E12 `pages_observed=[]` 一致；`selector_drift`/`session_invalid` 在探测/导航阶段终止，与 E04/E05 `pages_observed=[1]` 一致。 |
| 启动失败 cleanup 路径（`boundary.py`） | `browser_launch_failure` 在 `_startup_resources:2103` 消费 → `_start_failure(..., scope.run_id, _perform_cleanup(state, run=None))`（2388-2391）；`_early_start_failure`（408-410）与 `_perform_cleanup`（2272-2323）均返回 `run_id=state/scope.run_id`；固定故障 `cleanup_partial_temp_profile`/`cleanup_clock_invalid` 仅 `run is not None` 消费。r2 §4.3 关于“启动失败无法注入清理失败”的 `not_run` 理由成立。 |
| 守卫计数静态核对 | `PROTECTED_INPUTS` 条目：`test_rejected_batch_stop_spec.py`=42、`test_safety_incident_spec.py`=33、`test_step_service_linkage_spec.py`=41、`test_terminal_attempt_cleanup_spec.py`=39、`test_terminal_attempt_confirmation_spec.py`=17（仅哈希、无 src 集合断言）；硬编码 `len(m['sha256'])==67`（budget spec:238）、`len(PROTECTED_INPUTS)==33`（safety spec:258）。与 r1/r2 记载一致。 |
| v8 清单计数 | budget：67 条 `sha256` / 30 项 `exact_src_files`；handoff：53 条 `sha256` / 30 项 `exact_src_files`。r2 v9 增量（67→69、53→55、30→32、42/33/41/39→44/35/43/41、33→35、67→69）自洽。 |
| `.dockerignore` 与 Docker 合同 | 当前仅允许 7 个历史证据日志；`test_docker_contract.py:228` 断言 `test_ignore_admits_only_seven_reviewed_evidence_logs`。r2 计划追加 2 个 v9 清单 `!` 允许行并更新该断言，方向与 ADR-0013 一致。 |
| `schema_migration` DDL（`migrations.py:18-24`） | `applied_at DATETIME(6) NOT NULL` 无默认值；E10/E15 的篡改行 INSERT 未显式列 `applied_at`（见 N-11）。 |

## 4. R-01–R-12 关闭核对表

核对维度：① 是否有明确文本落点；② 文档内/文档间无互相冲突；③ 可实现；④ 期望可从 fixture/ADR/实现推导。

| 编号 | r1 问题（摘要） | r2 关闭证据（文本落点） | 核对结论 |
| --- | --- | --- | --- |
| R-01 | 边界启动失败且自动清理失败时优先级/退出码冲突；清理成功判定误用 `run.run_id` | ADR §3.4:89-90（启动失败先判启动结果清理，以 `start_result.run_id` 比对；清理失败优先 `CLI_CLEANUP_FAILED`/退出码 6，否则保留边界码/退出码 3；启动失败不调 `close()`）；§4:130-131 矩阵；§4.1:149；§7:193 `not_run` 及理由 | **关闭**。启动清理判定用 `start_result.run_id`、`run.close()` 判定用 `run.run_id`，二者不混用；§4.3:94 的 `not_run` 理由（固定接缝仅 `run is not None` 触发清理失败）经 `boundary.py` 核对成立。 |
| R-02 | `close()` 抛异常时无 `CleanupResult` 却称“有失败摘要” | ADR §3.4:92（`close()` 抛异常/返回非法 → 清理失败且 `cleanup=null`、顶层 `CLI_CLEANUP_FAILED`/退出码 6）；§4:136；§4.1:141；§7:193 | **关闭**。合法 `CleanupResult` 才输出摘要，非法/抛异常为 `null`，与 §4:120 的 `cleanup` 可空 schema 一致。 |
| R-03 | `env` 非 `Mapping` 的 `CLI_INTERNAL_ERROR` 与 ①/② 校验优先级未定义 | ADR §1:23（② 定位）、§2:38（明确 `非法argv+非法env`→2、`合法argv+非法env`→1）、§3.4:85-87；§4.1:145；测试计划 C10:34、C13:37 | **关闭**。组合向量已显式写入正文与测试，无歧义。 |
| R-04 | `CLI_INTERNAL_ERROR` 身份字段/`run_id`/`cleanup` 未按阶段定义 | ADR 新增 §4.1:139-152 八行阶段填充表；§4:137；测试计划 C10/C13 | **关闭**。阶段划分与 §3.4 的 ①–⑩ 顺序一致，清理失败优先规则与 R-01/R-02 无冲突。 |
| R-05 | JSON 转义孤立代理项破坏“始终写 JSON”不变量 | ADR §2:41、§3.1:51/54、§3.2:58、§3.3:76（路径/配置/源行/全部 JSON 串须 UTF-8 可编码、拒绝 `U+D800`–`U+DFFF`）；测试计划 C03/C04/C14 | **关闭**。覆盖范围含键与值、配置与源行与 argv 路径。 |
| R-06 | 符号链接配置的相对解析基准与源行符号链接规则未定义 | ADR §3.1:52（CWD 词法绝对化、不解析符号链接、`config_dir` 为词法父目录）、§3.2:69、§3.3:76（源行文件允许指向普通文件的符号链接）；测试计划 C06/C15 | **关闭**。词法基准统一；C15 用目录 A/B 符号链接场景锁定基准。 |
| R-07 | E01 “与 fixture expected 逐列相等”缺 platform/shop/updated_at 派生说明 | 测试计划 E01:46（按 `(tenant_id,account_id,external_id)` 逐行断言 11 字段 + provenance JSON 9 键 + platform/shop 取自 identity + `updated_at` 时间窗）；E02:47；ADR §8:207 | **关闭（正文）**。经 DDL 核对覆盖 `order_record` 全部 15 列，派生来源明确、期望可推导。§8 处置摘要措辞另见 N-15。 |
| R-08 | E2E 镜像/MySQL/挂载/环境变量/manylinux 未验证规则缺可执行细节 | ADR §6:182-183；测试计划 §1:9-13（临时 Dockerfile 换 `--with agent,control`、只读挂载 + `PYTHONPATH`、`mysqladmin ping` 重试、`SHADOW_MYSQL_TEST_*`/`SHADOW_RPA_MYSQL_PASSWORD` 注入、无 wheel → `blocked/not_run`）；§4.1:67-68 | **关闭**。镜像/网络/挂载/初始化/注入/不可用规则均有落点；manylinux 仅 PyPI 查询的风险由 `blocked/not_run` 消化。 |
| R-09 | v9 清单不进入 Docker checks 上下文；门禁未纳入 Docker 重建 | ADR §6:184、§5:176；测试计划 §4.2:76（追加 2 个 v9 `!` 允许行、更新 `test_docker_contract.py` 断言为 7+2）、§4.1:69（Green 含 `docker compose build/run checks`，不可执行记 `not_run`） | **关闭**。经 `.dockerignore` 与 `test_docker_contract.py:228` 核对，处置方向与 ADR-0013 一致。 |
| R-10 | C/E 覆盖缺口与 `not_run` 未列全 | 测试计划新增 C13–C16（37-40）、E12–E16（57-61）；§4.3:80-102 覆盖/未运行矩阵 | **关闭（经矩阵）**。r1 建议允许“或列明覆盖矩阵”，矩阵已覆盖主要错误码映射/阶段填充/防御分支 `not_run`。少量 C 正例未单列见 N-16。 |
| R-11 | v9 successor 清单路径/计数/断言/守卫更新/归一化未定 | ADR §6:184；测试计划 §4.2:73-76。复算 v8=67/30、53/30，守卫 42/33/41/39/17 与硬编码 67/33 | **关闭**。v9 目标数 69/55/32/44/35/43/41/35/69 与增量自洽；trace 归一化沿用 `protected_input_bytes`。 |
| R-12 | `canceled` 嵌套状态与 `waiting_human` 的 `reason_code` 防御未明确 | ADR §3.4:93-96（结果类型/状态集合防御；`canceled` 嵌套原样、顶层 `failed/COLLECTION_CANCELLED`/退出码 3；`waiting_human` 要求 `error_code is None` 且 `reason_code=="login"`，否则 `CLI_INTERNAL_ERROR`）；§4:118/132；§4.1:150；§4.2:160；测试计划 §4.3:97-98 | **关闭**。顶层映射与嵌套原样输出不矛盾，防御校验与输出 schema 自洽。 |

结论：R-01–R-12 **12 项全部关闭**（文本落点明确、无互相冲突、可实现、期望可推导）。

## 5. N-01–N-14 处置意见

- N-01（shop_external_id 128 vs 256）：ADR §3.2:65 与 §7:194 明示“不支持 129..256”，**已关闭**。
- N-02（strip 差异）：§3.2:65 与 §5:175-176 记录为兼容事实，**保留观察**（不影响合同）。
- N-03（observed_at 小数归一化）：§3.2:67 说明 `_format_utc` 规则并新增 C16 向量，**已关闭**。
- N-04（错误码映射附录）：新增 §4.2:154-163，**已关闭**。
- N-05（摄取失败/异常传播区分）：§3.4:99-100、§4.1:151 记录为兼容事实，**保留观察**。
- N-06（早期启动失败 run_id/cleanup 形状）：§3.4:89-91 已按 `start_result.run_id` 区分，**保留观察**（已吸收）。
- N-07（close 幂等/故障接缝）：§3.4:92 与 §6/E08/E09 记录为兼容事实，**保留观察**。
- N-08（精确类型检查）：§3.4:92 与 §5:174 记录为兼容事实，**保留观察**。
- N-09（静态检查实现细节）：测试计划 C01/C08/C09/C12 明确 `__future__`、`sys.executable`、import blocker、固定哈希常量，**已关闭**。
- N-10（资源释放外部证据）：E01/E02/E13/E14 增加容器 `/tmp` 无 `shadow-rpa-boundary-*` 残留与无 Chromium/Chrome 进程断言，**已关闭**。
- N-11（E10 `applied_at` 与 E01 `updated_at` 细节）：ADR §8 明确“N-11–N-14 为观察记录，不改变合同”，E01 已加 `updated_at` 时间窗；但 E10/E15 的 `schema_migration` 篡改行 INSERT 仍未显式列 `applied_at`（DDL `NOT NULL`）。**保留观察**：测试实现需补 `applied_at`（如 `UTC_TIMESTAMP(6)`），否则 INSERT 失败。不阻断。
- N-12（not_run 补防御分支）：§4.3 矩阵已列 `cleanup_clock_invalid`/`harness_bind_failure`/`live_browser_instances` 等未运行分支，**已关闭**。
- N-13（凭据措辞与运行时证明）：§5:174 仍写“不传给 `ingest_order_batch`”，而 `port=MySqlIngestionStore(config)` 端口对象内部持有 password。ADR §8 将其归入“N-11–N-14 观察记录”。**保留观察**：建议实现前澄清为“密码不作为独立参数传递，仅封装在控制面存储适配器端口内”。
- N-14（`1e400` 数字溢出非有限数）：r2 §3.3:76 仅写拒绝 `NaN`/`Infinity`，未覆盖数字溢出 `inf` 的分类。**保留观察**：建议实现前明确 `parse_float` + `math.isfinite` 或确认其落入源行层 `ROW_VALIDATION_FAILED`。不阻断。

## 6. 新发现问题分级（B / R / N）

### 6.1 阻断（B）

**B-00：无阻断项（0 项）。**

### 6.2 新增需修订（R）

**R-13（新，需修订，非阻断）：E01 中 `audit_event`/`outbox_event` 列清单混用。**

- 证据：测试计划 E01:46 写“`audit_event`/`outbox_event` 各 1 行（`action`/`event_type`、`target`/`aggregate_id`、`request_id`、`payload` 精确 9 键、`attempts=0`、`published_at IS NULL`）”。
- 实际：`audit_event` DDL（`migrations.py:110-121`）与写入（`mysql_store.py:540-553`）均无 `payload`/`attempts`/`published_at` 列（仅有 `audit_id`/`tenant_id`/`action`/`target`/`result`/`request_id`/`created_at`/`reason`/`evidence_ref`）；仅 `outbox_event`（`migrations.py:124-136`、`mysql_store.py:575-589`）有 `payload`（恰好 9 键）、`attempts=0`、`published_at=NULL`。
- 判定：E01 以斜杠合写两表列，其中 `request_id`（仅 audit 有）、`payload 精确 9 键`/`attempts`/`published_at`（仅 outbox 有）未加表归属，字面可误读为“两表均含 payload 9 键/attempts/published_at”，与 DDL 不符。
- 分级理由：DDL 明确、outbox payload 9 键可从 `mysql_store.py:556-572` 唯一推导，不会导致实现无法进行或期望不可推导；按复审要求列为**需修订**而非阻断。
- 建议：按表拆分列清单——`audit_event`：`action`/`target`/`request_id`/`result`/`reason`/`evidence_ref`/`created_at`；`outbox_event`：`event_type`/`aggregate_id`/`payload`（9 键）/`attempts=0`/`published_at IS NULL`。

### 6.3 新增非阻断观察（N）

- **N-15（新，观察）**：ADR §8 R-07 处置摘要写“fixture `expected` 12 列 + `provenance` 12 列（含 9 个 provenance 字段）”，措辞不精确（“provenance 12 列”与 E01 正文及 `order_record` DDL 的 15 列不符）。E01 正文正确且可实现，§8 仅为处置说明，不影响合同。建议改为“`expected` 12 字段（11 列 + provenance JSON 9 键）+ platform/shop 取自 identity + `updated_at` 时间窗”。
- **N-16（新，观察）**：R-10 覆盖矩阵未逐一列出少量 C 系列正例向量（`argv=None`/tuple、`自定义 stdout`、文件大小精确边界 262144/262145 与 2097152/2097153、空密码正例、`pages` 键 `"100"`/稀疏页）。r1 R-10 允许“或列明覆盖矩阵”，§4.3 已列矩阵，故不构成未关闭 R；记录为观察，建议实现时补齐或显式标注 `not_run`。

## 7. 明确结论

- **问题计数**：阻断（B）**0** 项；需修订（R）——r1 的 12 项（R-01–R-12）**全部关闭**，本次复审新发现 **1** 项（R-13，仍未关闭的需修订项合计 1）；非阻断观察（N）——r1 的 14 项已逐项处置，本次新增 **2** 项（N-15、N-16），N 合计 **16** 项。
- **是否同意冻结 r2**：**同意以 0 阻断冻结 r2。** R-13 为纯列清单措辞混用，实际 DDL 与写入实现明确、期望可唯一推导，不影响可实现性与冻结决定；建议在冻结前就地按表拆分列清单，或最迟在测试实现前书面澄清。N-11/N-13/N-14 为承接观察，不改变合同，按 ADR §8 记录即可。
- **冻结前/实现前建议（非阻断）**：落实 R-13 的列清单拆分；E10/E15 补 `applied_at`（N-11）；澄清 §5:174 凭据措辞（N-13）；明确 `1e400` 分类（N-14）。

## 7.1 冻结前处置补记

- **R-13 已关闭**：测试计划 E01 按表拆分列清单——`audit_event` 有 `action`/`target`/`result`/`request_id`/`reason`/`evidence_ref`/`created_at`，无 `payload`/`attempts`/`published_at`；`outbox_event` 有 `aggregate_id`/`event_type`/`event_version`/`payload`（精确 9 键）/`attempts=0`/`published_at IS NULL`。端到端测试 E01 按此清单断言。
- **N-15 已关闭**：ADR §8 R-07 摘要改为“`expected` 12 字段（11 列 + `provenance` JSON 9 键）”。
- **N-11 已关闭**：E10/E15 的 `schema_migration` 篡改行 `INSERT` 显式写入 `applied_at=UTC_TIMESTAMP(6)`。
- **N-13 已关闭**：ADR §5 明确密码封装在 `MySqlConnectionConfig`/`MySqlIngestionStore` 端口对象内，不作为独立调用参数传给 `ingest_order_batch`。
- **N-14 已关闭**：ADR §3.1/§3.3 与测试计划 C03/C04 明确拒绝 `1e400` 等非有限浮点数（`CLI_CONFIG_INVALID`）。
- **N-16 部分关闭**：单元测试补充 `argv=None`、`tuple` 非法命令、稀疏页键 `"100"` 与非有限浮点向量；自定义 `stdout` 由所有直接调用测试覆盖；精确文件大小正例边界（262144/262145、2097152/2097153）与空密码正例仍标 `not_run`（空密码会进入浏览器启动，主机无受控环境）。
- **冻结后最终哈希**（独立复算）：ADR-0052 r2 `4b6c69c35abe98032acf8d2aceec420628862e0225fea3b53bfd344111d1dab4`；测试计划 r2 `a298400f1dd2caaa29507fe76cefee9cfc758d401593b47bd62453e67a33cf9d`。本报告 §1 哈希表保留审查时字节，不因后续修订改写。

## 8. 范围声明

本复审只覆盖规格文本（ADR-0052 草案 r2、`docs/test-plans/m1-cli-composition-v1.md` 草案 r2）及其与 r1 报告、只读基线、已实现接口/守卫计数的静态一致性；**不确认**任何实现存在或正确，**不确认** `tests/unit/test_cli_contract.py`/`tests/e2e/test_headless_core_pipeline.py` 已编写或通过，**不确认**真实浏览器/MySQL 行为测试已执行，**不确认**完整 AC-CLI-001-01、AC-ADP-001-01、AC-DATA-001-01、AC-EXEC-002-01、AC-DATA-002-01、B11、完整 M1 或生产验收；不改变 `docs/traceability.csv` 的 3 项 M0 passed、39 项业务 planned/not_run 状态。本次未运行任何 docker/安装/提交操作，未读取 `.legacy/pre-rebuild/`。
