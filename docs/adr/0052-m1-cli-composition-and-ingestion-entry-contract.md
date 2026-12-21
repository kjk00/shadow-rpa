# ADR-0052：M1 无界面 CLI 组合根与订单摄取端到端合同（本地合成子集）

状态：**已冻结 r2（独立规格复审 0 阻断；r1 审查 R-01–R-12 与 r2 复审 R-13/N-11/N-13/N-14/N-15 已关闭，N-16 部分关闭并记录）**；日期：2026-12-16。主链：REQ-CLI-001 → AC-CLI-001-01 → T-CLI-001-01（计划测试路径 `tests/e2e/test_headless_core_pipeline.py`）；关联 REQ-ADP-001 → AC-ADP-001-01、REQ-DATA-001 → AC-DATA-001-01、REQ-EXEC-002 → AC-EXEC-002-01、REQ-SEC-001 → AC-SEC-001-01。承接 [ADR-0043](0043-m0-baseline-acceptance-and-m1-entry.md) §5 第 3 项“控制面摄取与 CLI 整合”的第二子切片（子切片 3b）；依赖已冻结的 [ADR-0045](0045-m1-browser-boundary-contract.md) r5、[ADR-0047](0047-m1-browser-isolated-environment.md)、[ADR-0048](0048-m1-browser-boundary-v2-fixture-and-fault-seams.md)、[ADR-0049](0049-m1-bounded-order-collection-contract.md) r3、[ADR-0050](0050-m1-control-plane-order-ingestion-contract.md) r4 与 [ADR-0051](0051-m1-mysql-environment-and-dependency-decision.md) r2。r1 独立规格审查报告见 [m1-cli-composition-spec-2026-12-16](../reviews/m1-cli-composition-spec-2026-12-16.md)（0 阻断、12 需修订、14 非阻断）；r2 处置对照见 §8。

本 ADR 只冻结本地合成子集的 CLI 组合根合同：无界面入口、参数/配置/源行文件校验、组合受控浏览器边界/有界采集/控制面 MySQL 摄取、结构化 JSON 输出、退出码、凭据隔离与清理。**不包含**真实商家平台登录/DOM 字段抽取、DSL/适配器/发行配置完整注入（B11）、HTTP/FastAPI、认证/租户上下文、执行租约/fencing/stop/incident/step/事件/complete、receipt/persist 可信来源、products、后台对账、业务批准或生产验收。完整 42 条 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run；本切片不将任何完整业务 AC 标为 passed。

## 1. 问题与决定

已实现并独立复核的本地子集：受控浏览器边界（`shadow_rpa.browser.boundary`）、有界采集与标准映射（`shadow_rpa.collection.bounded`）、控制面订单摄取端口与 MySQL 持久化（`shadow_rpa.control.ingestion`/`mysql_store`）。尚缺无界面入口把这些层在同一进程中组合成“采集→规范化→入库→结构化结果/退出码”的可执行闭环，并满足：

- 非法参数/配置/源行/凭据在启动浏览器、连接数据库或执行迁移前退出；
- 数据库凭据只由 CLI 组合根读取并交给控制面存储适配器，采集器与浏览器边界不持有数据库凭据；
- 重复运行不重复写业务数据，浏览器资源在成功或失败后都释放；
- 任务 ID（tenant/job/attempt/batch/run/receipt）、退出结果与固定错误码可追踪，不输出凭据、DSN、路径、URL、原始订单值或异常文本。

决定：

- 新增包 `shadow_rpa.cli`；`src/shadow_rpa/cli/__init__.py` 必须为空且不导出任何名称；唯一公开模块为 `shadow_rpa.cli.main`，`__all__` 精确且顺序固定为 `["main"]`。
- CLI 是唯一组合根；仅它可同时导入浏览器边界、采集层与控制面摄取/存储层；采集层与浏览器边界不接收存储对象或凭据。
- 单命令精确语法 `ingest-orders --config <path>`，通过 `python -m shadow_rpa.cli.main ingest-orders --config <path>` 运行；`main(argv=None, *, stdout=None, env=None) -> int` 可被测试直接调用。
- 每次运行固定把 `stdout` 写成恰好一个规范 JSON 对象加一个换行；`stderr` 始终为空；退出码固定为 0–6（见 §4）。
- 配置为 JSON 文件（无明文密码，密码仅从环境变量 `SHADOW_RPA_MYSQL_PASSWORD` 读取）；源行来自配置指定的 JSON 文件（相对路径按配置文件的词法绝对路径所在目录解析）。
- 执行顺序固定：① 参数 → ② `env` 类型检查 → ③ 配置文件/schema → ④ 源行文件 → ⑤ 凭据 → ⑥ 启动边界运行 → ⑦ 采集 → ⑧ 关闭边界运行并检查清理 → ⑨ 仅在采集成功、订单数 >0 且清理成功时执行迁移与摄取 → ⑩ 输出。采集失败/等待人工/合法空结果/清理失败时**不连接数据库、不执行迁移**。

## 2. 公开入口与签名

```python
def main(
    argv: Sequence[str] | None = None,
    *,
    stdout: TextIO | None = None,
    env: Mapping[str, str] | None = None,
) -> int: ...
```

- `argv=None` 时使用 `sys.argv[1:]`；`argv` 必须为原生 `list` 或 `tuple` 且元素均为原生 `str`，否则输出 `CLI_ARGUMENT_INVALID` 并返回 2（不读文件、不读环境变量、不启动浏览器、不连接数据库）。
- `stdout=None` 时使用 `sys.stdout`；`env=None` 时使用 `os.environ`。
- `env` 类型检查固定在执行顺序 ②（`argv` 校验之后、读取配置文件之前）：`env` 非 `None` 且不是 `collections.abc.Mapping` 时输出 `CLI_INTERNAL_ERROR` 并返回 1（不读任何文件、不读任何环境变量键、不启动资源）。因此 `main(非法 argv, env=object())` 先命中 ① 返回 2（`CLI_ARGUMENT_INVALID`）；`main(语法合法 argv, env=object())` 即使配置文件非法/缺失也先命中 ② 返回 1（`CLI_INTERNAL_ERROR`）。
- `main` 不调用 `sys.exit`，总是返回退出码；模块仅在 `if __name__ == "__main__": raise SystemExit(main())` 时把返回值转为进程退出码。
- `main` 捕获预期失败与未预期异常，始终只向 `stdout` 写一个 JSON 对象（紧凑、`sort_keys=True`、`ensure_ascii=False`、`separators=(",", ":")`、`allow_nan=False`、末尾单个 `\n`），从不向 `stderr` 写任何内容；不输出 traceback、异常消息、配置路径、数据库主机/用户/数据库名、密码、SQL、URL 或原始订单/源行值。
- 输出中的全部字符串均为原生 `str` 且 UTF-8 可编码（见 §3.2/§3.3 的孤立代理项拒绝规则与固定 ASCII 错误码/ID），因此 `ensure_ascii=False` 序列化后的 UTF-8 字节必然可编码；`stdout.write` 自身抛出 I/O 异常属于调用方输出流故障，不在合同内（`not_run`），`main` 仍不写 `stderr`。
- 包根 `shadow_rpa.cli.__init__` 0 字节且无导出；`shadow_rpa.cli.main.__all__ == ["main"]`。

## 3. 参数、配置文件与源行文件

### 3.1 参数

`argv` 必须精确等于 `["ingest-orders", "--config", <path>]`（长度 3、精确字符串）：

- 其他命令、缺参、多参、`--help`、`--config=<path>` 等一律 `CLI_ARGUMENT_INVALID`（退出码 2）。
- `<path>` 必须是原生 `str`，长度 1..4096，不含控制字符（`ord(ch) < 32` 或 `127`，含 NUL），且 UTF-8 可编码（不含 `U+D800`–`U+DFFF` 孤立代理项）；否则 `CLI_ARGUMENT_INVALID`。
- 路径解析：按当前工作目录做词法绝对化（`os.path.abspath(path)`，**不**解析符号链接）；`config_dir = os.path.dirname(abspath)` 为该词法绝对路径的父目录。
- 配置文件必须存在、为普通文件（按 `os.stat` 判断，允许指向普通文件的符号链接）、字节数 ≤ 256 KiB（262144 字节，读取前先 `stat` 限制）、严格 UTF-8、合法 JSON（拒绝重复键、`NaN`/`Infinity` 常量与非有限浮点数，例如 `1e400` 解析得到的 `inf`），顶层必须是 JSON 对象。
- 配置文件中的全部 JSON 字符串（键与值）必须 UTF-8 可编码（不含孤立代理项），否则 `CLI_CONFIG_INVALID`。

### 3.2 配置文件精确 schema

顶层对象必须且只能包含 7 个键：`schema_version`、`fixture_id`、`case_id`、`identity`、`collection`、`source_rows_path`、`mysql`。缺键、多键、类型不符（`bool` 不算 `int`）、取值不符均 `CLI_CONFIG_INVALID`（退出码 2）。任何字符串（含键名与值）含孤立代理项（`U+D800`–`U+DFFF`）或无法 UTF-8 编码均 `CLI_CONFIG_INVALID`。

- `schema_version`：原生 int，精确等于 `1`。
- `fixture_id`：原生 str，精确等于 `"controlled-orders-v1"`（本切片只支持该本地合成 fixture）。
- `case_id`：原生 str，必须属于 `{"baseline","empty_page","iframe_rows","delayed_load","session_invalid","selector_drift","blocked_external_egress"}`（ADR-0045/0049 已接受的 v1 case；其他字符串一律配置错误，不启动浏览器）。
- `identity`：对象，必须且只能包含 9 个键：`tenant_id`、`account_id`、`job_id`、`attempt_id`、`platform`、`shop_external_id`、`batch_id`、`idempotency_key`、`observed_at`：
  - 4 个 UUID 键：原生 str，匹配 `\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\Z` 且 `str(UUID(s)) == s`（小写带连字符规范形式）。
  - `platform`：原生 str，1..64 字符，无控制字符，无首尾空白（`value == value.strip()`）；`shop_external_id`：原生 str，1..128 字符，无控制字符，无首尾空白（满足 ADR-0045 scope 上限；本切片**不支持** 129..256 的 ADR-0050 上限，见 §7）；`batch_id`：原生 str，1..128 字符，无控制字符，无首尾空白。
  - `idempotency_key`：原生 str，完整匹配 `\A[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z`。
  - `observed_at`：原生 str，匹配 `\A[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z\Z`，解析为有效日期时间且为 UTC；拒绝 naive、非 `Z` 偏移、非法日期时间。解析后的 UTC `datetime` 同时用于 `RecordScope.observed_at` 与 `IngestionContext.observed_at`；其规范化输出遵循既有 ADR-0049/0050 `_format_utc` 规则（微秒为 0 时无小数，非零微秒固定 6 位，例如 `.5Z` 归一为 `.500000Z`）。
- `collection`：对象，必须且只能包含 3 个键：`max_pages`（原生 int 1..100）、`max_records`（原生 int 1..10000）、`max_total_ms`（原生 int 1..300000）。
- `source_rows_path`：原生 str，1..4096 字符，无控制字符（含 NUL）。相对路径按 `config_dir`（§3.1 的**词法**配置路径父目录，不解析配置文件符号链接目标）拼接并词法规范化；绝对路径按原样。文件读取与校验规则见 §3.3。
- `mysql`：对象，必须且只能包含 5 个键：`host`（原生 str 1..255，无控制字符）、`port`（原生 int 1..65535）、`user`（原生 str 1..128，无控制字符）、`database`（原生 str 1..64，无控制字符）、`connect_timeout_ms`（原生 int 100..60000）。**禁止**出现 `password` 或任何其他键（配置中不得含明文密码）。

CLI 使用固定边界策略：`BoundaryPolicy(max_pages=collection.max_pages, max_startup_ms=10000, max_navigation_ms=5000, max_load_wait_ms=3000, max_probe_ms=3000, max_total_ms=collection.max_total_ms, max_cleanup_ms=5000, max_browser_processes=1)`；边界 host 固定 `"127.0.0.1"`；`BoundaryScope.run_id` 每次调用由 CLI 生成新的小写 UUIDv4 字符串；`SystemBoundaryClock()` 与 `CancelSignal()` 每次调用新建并在边界与采集层间共享（CLI 从不调用 `cancel()`）。

### 3.3 源行文件精确 schema

源行文件必须存在、为普通文件（按 `os.stat` 判断，允许指向普通文件的符号链接）、字节数 ≤ 2 MiB（2097152 字节，读取前先 `stat` 限制）、严格 UTF-8、合法 JSON（拒绝重复键、`NaN`/`Infinity` 常量与非有限浮点数，例如 `1e400` 解析得到的 `inf`），顶层为对象且必须且只能包含 4 个键。文件内全部 JSON 字符串（键与值）必须 UTF-8 可编码（不含孤立代理项），否则 `CLI_CONFIG_INVALID`：

- `schema_version`：原生 int 精确等于 `1`。
- `fixture_id`：原生 str，精确等于配置的 `fixture_id`。
- `case_id`：原生 str，精确等于配置的 `case_id`。
- `pages`：JSON 对象；键必须匹配 `\A[1-9][0-9]{0,2}\Z` 且数值 1..100（拒绝 `"0"`、`"01"`、`"101"` 等）；值必须为 JSON 数组；每个元素必须为 JSON 对象。将键转为原生 int 后传给 `SourceRows.from_pages`；其 `TypeError`/`ValueError`（含行值类型不支持）映射为 `CLI_CONFIG_INVALID`。`pages` 允许为空对象或稀疏页；页内行与页序号的一致性由采集层在运行时按 ADR-0049 判定，不在配置阶段伪造。

### 3.4 校验顺序与副作用前退出

固定顺序：① `argv` 类型/语法/路径文本 → ② `env` 类型检查 → ③ 配置文件读取与 §3.2 校验 → ④ 源行文件读取与 §3.3 校验 → ⑤ 凭据环境变量 → ⑥ 启动边界运行 → ⑦ 采集 → ⑧ 关闭边界运行并检查清理 → ⑨ 采集成功且订单数 >0 时执行迁移与摄取 → ⑩ 输出。

- ① 失败：`CLI_ARGUMENT_INVALID`，退出码 2；② 失败：`CLI_INTERNAL_ERROR`，退出码 1；③④ 失败：`CLI_CONFIG_INVALID`，退出码 2。①②③④ 任一失败时输出中所有身份字段（`tenant_id`/`job_id`/`attempt_id`/`batch_id`）、`run_id`、`collection`、`ingestion`、`cleanup` 均为 `null`；不读取凭据环境变量、不启动浏览器、不连接数据库、不执行迁移。
- ⑤ 凭据：仅读取环境变量键 `SHADOW_RPA_MYSQL_PASSWORD`（`env` 映射中必须存在该键且值为原生 `str`；空字符串允许）。缺失或值非 `str` → `CLI_CREDENTIAL_MISSING`，退出码 2；此时配置与源行已通过校验，输出包含 `tenant_id`/`job_id`/`attempt_id`/`batch_id`，其余 `run_id`/`collection`/`ingestion`/`cleanup` 为 `null`；不启动浏览器、不连接数据库、不执行迁移。
- ⑥ 启动边界：调用 `start_boundary_run(*, fixture_id, case_id, host="127.0.0.1", scope, policy, clock, cancel)`。启动返回后先判定启动结果的清理是否成功：`cleanup.closed is True`、`cleanup.error_code is None`、`cleanup.remaining == ()`、`cleanup.run_id == start_result.run_id`（启动结果的 `run_id` 可为 `None`，此时要求 `cleanup.run_id is None`）。
  - 若启动未通过（`passed is False`）：不调用 `run.close()`（无 `run`）。若启动结果的清理不满足上述判定 → 按**清理失败优先**输出 `failed/CLI_CLEANUP_FAILED`、退出码 6，`run_id` 为启动返回的原生 str（否则 `null`），`collection`/`ingestion` 为 `null`，`cleanup` 为启动结果清理摘要（若形状有效，否则 `null`）。若清理成功 → 输出 `failed`、`error_code` 为边界固定错误码（必须是原生非空 str，否则 `CLI_INTERNAL_ERROR` 退出码 1）、退出码 3，`run_id` 为启动返回的原生 str（否则 `null`），`collection`/`ingestion` 为 `null`，`cleanup` 为启动结果清理摘要；不执行采集/迁移/摄取。
  - 若启动通过但 `take_run()` 未返回 `BoundaryRun`：`CLI_INTERNAL_ERROR`、退出码 1，`run_id` 为启动返回的原生 str（否则 `null`），`collection`/`ingestion` 为 `null`，`cleanup` 为启动结果清理摘要（若有效，否则 `null`）；不调用 `close()`。
- ⑦–⑧ 采集与关闭：启动成功后必须调用 `collect_bounded_orders(run=..., request=..., source_rows=..., clock=..., cancel=..., start_page=1)` 恰好一次；无论采集返回或抛出异常，随后必须调用 `run.close()` 恰好一次（不重试）。清理成功判定：`cleanup.closed is True`、`cleanup.error_code is None`、`cleanup.remaining == ()`、`cleanup.run_id == run.run_id`。`run.close()` 抛异常或返回非 `CleanupResult`/字段不合法时视为清理失败且 `cleanup=null`；任何清理失败（判定不满足或 `close()` 抛异常/返回非法）时顶层固定为 `status="failed"`、`error_code="CLI_CLEANUP_FAILED"`、退出码 6，`collection` 保留已得到的合法采集摘要（采集抛异常/结果非法则为 `null`），`ingestion` 为 `null`，`cleanup` 为合法清理摘要（`close()` 抛异常/返回非法时为 `null`），不执行迁移/摄取。
- 采集结果防御校验：必须为 `CollectionResult` 且 `status` 属于 `{"succeeded","failed","waiting_human","canceled"}`，摘要字段类型合法（`pages_observed` 为原生 int 序列、`accepted_count` 为原生 int、`field_issues` 为 `{"field","code"}` 原生 str 列表）；否则按 `CLI_INTERNAL_ERROR`、退出码 1、`collection=null`。
  - `status=="canceled"`（防御分支）：嵌套 `collection.status` 原样输出 `"canceled"`；顶层 `status="failed"`、`error_code="COLLECTION_CANCELLED"`、退出码 3。
  - `status=="failed"`：`error_code` 必须为原生非空 str（否则 `CLI_INTERNAL_ERROR` 退出码 1）；顶层 `status="failed"`、`error_code=collection.error_code`、退出码 3。
  - `status=="waiting_human"`：要求 `collection.error_code is None` 且 `collection.reason_code` 为原生 str 且精确等于 `"login"`（否则 `CLI_INTERNAL_ERROR` 退出码 1）；顶层 `status="waiting_human"`、`error_code=null`、`reason_code="login"`、退出码 4。
  - `status=="succeeded"`：顶层进入迁移/摄取判定；`len(orders)==0` 时顶层成功、`ingestion=null`，不连接数据库、不执行迁移。
- ⑨ 迁移与摄取（仅当采集 `succeeded`、`len(orders)>0` 且清理成功）：构造 `MySqlConnectionConfig(host=..., port=..., user=..., password=<来自 SHADOW_RPA_MYSQL_PASSWORD>, database=..., connect_timeout_ms=...)`，先 `apply_migrations(config)`，成功后再 `ingest_order_batch(port=MySqlIngestionStore(config), context=IngestionContext(...), orders=collection.orders)`。
  - `apply_migrations` 仅捕获 `MigrationError`：`error_code=exc.code`（必须属于 `{"MIGRATION_FAILED","MIGRATION_CHECKSUM_MISMATCH","MIGRATION_NEWER_THAN_CODE"}`，否则 `CLI_INTERNAL_ERROR` 退出码 1），顶层 `failed`、退出码 5，`collection` 保留成功摘要、`ingestion=null`、`cleanup` 保留成功摘要。其他异常按 `CLI_INTERNAL_ERROR` 退出码 1。
  - 摄取结果按 `IngestionResult.to_dict()` 原样映射到 `ingestion`（精确 4 键；`status` 必须为 `"succeeded"` 或 `"failed"`，`failed` 时 `error_code` 为原生非空 str，否则 `CLI_INTERNAL_ERROR` 退出码 1 且 `ingestion=null`）；成功退出码 0，失败退出码 5。`ingest_order_batch` 抛出的未预期异常按 `CLI_INTERNAL_ERROR`、退出码 1、`ingestion=null`。

## 4. 输出 schema、状态与退出码

输出对象必须且只能包含以下 13 个键（始终全部存在）：

| 键 | 类型/取值 |
| --- | --- |
| `schema_version` | 原生 int，固定 `1` |
| `command` | 原生 str，固定 `"ingest-orders"` |
| `status` | `"succeeded"` / `"failed"` / `"waiting_human"` |
| `error_code` | `null` 或固定错误码字符串（见下） |
| `reason_code` | `null` 或 `"login"`（仅 `waiting_human`） |
| `run_id` | `null` 或边界运行 ID 字符串 |
| `tenant_id` | `null` 或规范小写 UUID 字符串 |
| `job_id` | `null` 或规范小写 UUID 字符串 |
| `attempt_id` | `null` 或规范小写 UUID 字符串 |
| `batch_id` | `null` 或配置中的 `batch_id` 字符串 |
| `collection` | `null` 或对象：精确 7 键 `status`、`error_code`、`reason_code`、`run_id`、`pages_observed`（int 列表）、`accepted_count`（int）、`field_issues`（`{"field","code"}` 列表）；不包含 `orders`；`status` 原样来自 `CollectionResult.status`（防御分支可为 `"canceled"`） |
| `ingestion` | `null` 或 `IngestionResult.to_dict()` 的精确 4 键：`status`、`error_code`、`created_new_receipt`、`receipt`（`null` 或 `IngestionReceipt.to_dict()` 7 键） |
| `cleanup` | `null` 或对象：精确 4 键 `closed`（bool）、`error_code`（null 或 str）、`remaining`（str 列表）、`run_id`（null 或 str） |

`error_code` 只能取以下来源之一（不新增自由文本）：CLI 自有 `CLI_ARGUMENT_INVALID`、`CLI_CONFIG_INVALID`、`CLI_CREDENTIAL_MISSING`、`CLI_CLEANUP_FAILED`、`CLI_INTERNAL_ERROR`；ADR-0045 的固定边界错误码；ADR-0049 的固定采集错误码；ADR-0050 的固定摄取错误码；ADR-0050/0051 的迁移错误码 `MIGRATION_FAILED`、`MIGRATION_CHECKSUM_MISMATCH`、`MIGRATION_NEWER_THAN_CODE`。完整映射见 §4.2。

状态与退出码矩阵（**清理失败优先**：⑥ 启动结果清理失败或 ⑧ `run.close()` 清理失败时，顶层固定 `failed/CLI_CLEANUP_FAILED`、退出码 6、`ingestion=null`、不摄取，覆盖启动错误/采集失败/等待人工/迁移/摄取/内部错误结果）：

| 情形 | status | error_code | reason_code | 退出码 | collection | ingestion | cleanup |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 成功（含 0 订单真空页） | `succeeded` | `null` | `null` | 0 | 有 | 0 订单为 `null`；否则成功结果 | 有（成功） |
| 参数/配置/源行/凭据错误 | `failed` | `CLI_ARGUMENT_INVALID` / `CLI_CONFIG_INVALID` / `CLI_CREDENTIAL_MISSING` | `null` | 2 | `null` | `null` | `null` |
| 边界启动失败（启动清理成功） | `failed` | 边界固定错误码 | `null` | 3 | `null` | `null` | 有（启动结果成功摘要） |
| 边界启动失败且启动清理失败 | `failed` | `CLI_CLEANUP_FAILED` | `null` | 6 | `null` | `null` | 有（失败摘要）或 `null` |
| 采集失败或防御性 `canceled` | `failed` | 采集固定错误码（`canceled` 映射 `COLLECTION_CANCELLED`） | `null` | 3 | 有（`canceled` 原样） | `null` | 有（成功） |
| 等待人工（`session_invalid`） | `waiting_human` | `null` | `"login"` | 4 | 有 | `null` | 有（成功） |
| 迁移失败 | `failed` | `MigrationError.code` | `null` | 5 | 有（成功） | `null` | 有（成功） |
| 摄取失败 | `failed` | 摄取固定错误码 | `null` | 5 | 有（成功） | 有（失败结果） | 有（成功） |
| 清理失败（`run.close()` 判定失败/抛异常） | `failed` | `CLI_CLEANUP_FAILED` | `null` | 6 | 有或 `null` | `null` | 有（失败摘要）或 `null`（抛异常/非法返回） |
| 未预期内部错误 | `failed` | `CLI_INTERNAL_ERROR` | `null` | 1 | 有或 `null`（按 §4.1 阶段） | `null` | 有或 `null`（按 §4.1 阶段） |

### 4.1 `CLI_INTERNAL_ERROR` 填充规则（按阶段）

未预期内部错误统一 `status="failed"`、`error_code="CLI_INTERNAL_ERROR"`、`reason_code=null`、退出码 1；各阶段字段填充如下（清理失败优先于内部错误：若已发生清理失败，仍按退出码 6 输出）：

| 发生阶段 | tenant/job/attempt/batch | run_id | collection | ingestion | cleanup |
| --- | --- | --- | --- | --- | --- |
| ② `env` 非 `Mapping` | 全 `null` | `null` | `null` | `null` | `null` |
| ③④ 配置/源行处理异常（配置尚未通过校验） | 全 `null` | `null` | `null` | `null` | `null` |
| ⑤ 凭据阶段异常（配置已通过） | 配置值 | `null` | `null` | `null` | `null` |
| ⑥ `start_boundary_run` 抛异常 | 配置值 | `null` | `null` | `null` | `null` |
| ⑥ 启动结果错误码非法 / 启动通过但无 `run` | 配置值 | 启动返回原生 str 或 `null` | `null` | `null` | 启动结果合法摘要或 `null` |
| ⑦ 采集抛异常 / 采集结果非法 / `failed` 缺错误码 / `waiting_human` 的 `reason_code != "login"` | 配置值 | `run.run_id` | `null` | `null` | 关闭成功摘要或 `null`（关闭失败则改按退出码 6） |
| ⑨ 迁移非 `MigrationError` 异常 / 迁移码非法 / 摄取抛异常 / 摄取结果非法 | 配置值 | `run.run_id` | 成功摘要 | `null` | 成功摘要 |
| ⑩ 输出序列化/写入故障 | 配置值 | `run.run_id` | 已得摘要或 `null` | 已得摘要或 `null` | 已得摘要或 `null`；不保证写出 JSON（`not_run`） |

### 4.2 错误码来源映射（附录）

| 来源 | 固定错误码 | 出现阶段 |
| --- | --- | --- |
| CLI 自有 | `CLI_ARGUMENT_INVALID`、`CLI_CONFIG_INVALID`、`CLI_CREDENTIAL_MISSING`、`CLI_CLEANUP_FAILED`、`CLI_INTERNAL_ERROR` | ①–⑩ |
| 边界启动（ADR-0045） | 边界 `BoundaryStartResult.error_code` 固定集合（如 `INVALID_BROWSER_BOUNDARY_INPUT`、`INVALID_BOUNDARY_POLICY`、`FIXTURE_CASE_UNKNOWN`、`HARNESS_HOST_UNSUPPORTED`、`BOUNDARY_CLOCK_INVALID`、`BOUNDARY_CANCELLED`、`BROWSER_LAUNCH_FAILED`、`NETWORK_ISOLATION_UNAVAILABLE`、`HARNESS_START_FAILED`、`BOUNDARY_TIME_BUDGET_EXCEEDED`、`BOUNDARY_RESOURCE_BUDGET_EXCEEDED`、`BROWSER_CONTEXT_FAILED` 等，完整清单以 ADR-0045 为准） | ⑥ |
| 采集（ADR-0049） | `INVALID_COLLECTION_INPUT`、`COLLECTION_CANCELLED`（防御）、`COLLECTION_CLOCK_INVALID`、`COLLECTION_TIME_BUDGET_EXCEEDED`、`PAGE_LIMIT_EXCEEDED`、`RECORD_LIMIT_EXCEEDED`、`SOURCE_PAGE_MISMATCH`、`SOURCE_ROW_MISMATCH`、`DUPLICATE_EXTERNAL_ID`、`ROW_VALIDATION_FAILED`、`BOUNDARY_OPERATION_FAILED`，以及边界透传码 `ADAPTER_STRUCTURE_ERROR`、`NETWORK_TARGET_BLOCKED`、`NAVIGATION_FAILED`、`NETWORK_CHANNEL_UNSUPPORTED`、`BOUNDARY_RUN_CLOSED`、`INVALID_BROWSER_BOUNDARY_INPUT`、`BROWSER_CONTEXT_FAILED` | ⑦ |
| 迁移（ADR-0050/0051） | `MIGRATION_FAILED`、`MIGRATION_CHECKSUM_MISMATCH`、`MIGRATION_NEWER_THAN_CODE` | ⑨ |
| 摄取（ADR-0050） | `INVALID_INGESTION_INPUT`、`BATCH_TOO_LARGE`、`DUPLICATE_EXTERNAL_ID`、`BATCH_CONFLICT`、`IDEMPOTENCY_CONFLICT`、`DATA_VERSION_CONFLICT`、`INGESTION_COMMIT_UNKNOWN`、`INGESTION_STORAGE_FAILED`、`RECEIPT_BUDGET_EXCEEDED`、`INGESTION_STATE_INCONSISTENT`（`ingestion.error_code`） | ⑨ |
| 清理（ADR-0045） | `CLEANUP_INCOMPLETE`（仅出现在 `cleanup.error_code`，不出现在顶层 `error_code`；顶层固定 `CLI_CLEANUP_FAILED`） | ⑥⑧ |

补充规则：

- `CLI_ARGUMENT_INVALID`/`CLI_CONFIG_INVALID`：四个身份字段与 `run_id`/`collection`/`ingestion`/`cleanup` 均为 `null`。`CLI_CREDENTIAL_MISSING`：四个身份字段有值，其余 `run_id`/`collection`/`ingestion`/`cleanup` 为 `null`。
- `cleanup` 摘要字段来自 `CleanupResult`（`closed`/`error_code`/`remaining` 转为列表/`run_id`）；启动结果清理判定使用 `start_result.run_id`，`run.close()` 判定使用 `run.run_id`。
- 成功/失败输出不含订单数组、源行、URL、路径、DSN、密码、异常文本；只包含上述固定键与 ID/计数/回执。

## 5. 凭据与依赖边界

- `shadow_rpa.cli.main` 是唯一组合根：可导入标准库、`shadow_rpa.browser.boundary`、`shadow_rpa.collection.bounded`、`shadow_rpa.control.ingestion`、`shadow_rpa.control.mysql_store`、`shadow_rpa.domain.orders`；**不得**直接导入 `pymysql`、`shadow_rpa.browser._fixture`/`_faults`/`_network`、`shadow_rpa.control.migrations` 或其他私有模块；不得使用 `eval`/`exec`/`subprocess`/`os.system`；除默认 `env` 的 `os.environ` 外不得读取其他环境变量；仅读取 `SHADOW_RPA_MYSQL_PASSWORD` 作为数据库密码。
- 密码只放入 `MySqlConnectionConfig.password`（`repr=False`）并封装在传给 `MySqlIngestionStore` 的端口对象内；不作为独立参数传给 `BoundaryScope`/`BoundaryPolicy`/`CollectionRequest`/`SourceRows`/`collect_bounded_orders`/`ingest_order_batch`。`ingest_order_batch` 收到的 `port` 对象内部持有密码，CLI 不把密码字符串本身作为调用参数传递。`collect_bounded_orders` 调用仅允许关键字 `run`、`request`、`source_rows`、`clock`、`cancel`、`start_page`；`ingest_order_batch` 调用仅允许关键字 `port`、`context`、`orders`。
- `shadow_rpa.browser.*`、`shadow_rpa.collection.*`、`shadow_rpa.domain.*`、`shadow_rpa.execution.*`、`shadow_rpa.workflow.*`、`shadow_rpa.control.*` 不得导入 `shadow_rpa.cli`；控制面模块不得读取环境变量。
- CLI 不修改 `pyproject.toml`/`poetry.lock`、不新增依赖、不改变 `Dockerfile`/`compose.yaml` 的 checks 镜像合同；MySQL 驱动仍由 `control` 可选组提供并在 `mysql_store` 内懒加载。

## 6. 环境、测试与 Ready 门禁

- 规格先于实现：本 ADR 与配套 [测试计划](../test-plans/m1-cli-composition-v1.md) 先经独立规格审查 0 阻断并处置 r1 审查的 R-01–R-12 后再冻结。
- 行为测试：`tests/unit/test_cli_contract.py`（C01–C16，主机与 Docker checks 镜像均可运行，仅标准库）与 `tests/e2e/test_headless_core_pipeline.py`（E01–E16，在 ADR-0047 隔离容器中运行真实 Chromium + 真实 MySQL 8.4.13）。期望来自 `controlled-browser-v1.json`、ADR-0049/0050/0051 与本 ADR，不调用被测 CLI 生成期望。
- 端到端测试镜像：以 ADR-0047 的本地镜像配方（`docs/test-reports/evidence/m1-browser-image-2026-12-15.Dockerfile`）为基础，在本地临时构建文件中追加 `poetry install --with control --no-root --no-ansi`（或等价 `--with agent,control`），使镜像同时包含 Playwright 1.66.0/Chromium 与 ADR-0051 锁定的 `control` 组四包（`PyMySQL==1.2.4`、`cryptography==51.0.1`、`cffi==2.1.1`、`pycparser==3.12`）。不修改项目 `Dockerfile`/`compose.yaml`/`pyproject.toml`/`poetry.lock`。构建时若 PyPI 无可用 manylinux wheel 或无法安装锁定版本，记录 `blocked/not_run`，不回退到未锁定版本或非官方来源。记录临时配方 SHA-256、镜像 ID/digest 与容器内六包版本。
- 端到端运行拓扑：`src`、`tests`、`docs/test-fixtures` 只读挂载到 `/workspace` 对应路径并设 `PYTHONPATH=/workspace/src`（不要求镜像安装项目包）；MySQL 使用 ADR-0051 固定的 `mysql:8.4` digest，以 `--network none` 启动并注入合成 `MYSQL_ROOT_PASSWORD` 与 `MYSQL_DATABASE=m1cli_bootstrap`；CLI 容器使用 ADR-0047 隔离参数（`--network container:<mysql容器> --read-only --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges:true --security-opt seccomp=unconfined --tmpfs /tmp --tmpfs /run --shm-size=512m -e HOME=/tmp`），通过 `--network container:` 共享 MySQL 的仅 loopback 网络命名空间访问 `127.0.0.1:3306`。测试以 `SHADOW_MYSQL_TEST_HOST/PORT/USER/PASSWORD/DATABASE` 读取管理员连接信息（root，默认具备 CREATE/DROP 权限）并创建/删除 `m1cli_*` 临时库；CLI 子进程的 `SHADOW_RPA_MYSQL_PASSWORD` 与同进程调用 `main(..., env=...)` 的 `env` 映射由测试显式注入。测试结束删除 MySQL/CLI 容器并确认无残留。该测试镜像与容器仅用于本地证据，不进入项目 `Dockerfile`/`compose.yaml`/运行依赖。镜像摘要、命令、时间窗与输出哈希记录在证据元数据中。
- 受保护输入 v9：按既有 successor 模式新增 `docs/test-reports/evidence/s3-synthetic-row-shared-budget-successor-protected-inputs-v9-2026-12-16.json` 与 `docs/test-reports/evidence/s3-synthetic-row-shared-handoff-successor-protected-inputs-v9-2026-12-16.json`，历史 v8 及更早清单/证据原字节保留。v9 纳入 `src/shadow_rpa/cli/__init__.py`、`src/shadow_rpa/cli/main.py`（`exact_src_files` 30→32；budget `sha256` 67→69；handoff `sha256` 53→55）并更新 6 个守卫文件哈希；`test_attempt_receipt_budget_spec.py` 长度断言 67→69；4 个内嵌 `PROTECTED_INPUTS` 守卫条目数 42/33/41/39→44/35/43/41 且 `test_safety_incident_spec.py` 长度断言 33→35；`docs/traceability.csv` 按 `tools.m0_trace_migration.protected_input_bytes` 规范化基准校验。`.dockerignore` 按 ADR-0013 显式允许上述两个 v9 JSON 证据文件进入构建上下文，并更新 `tests/spec/test_docker_contract.py` 的允许清单断言（7 个历史日志 + 2 个 v9 清单；其他未审查证据仍拒绝）。
- Red：先编写上述测试；在 `shadow_rpa.cli` 不存在时于主机观察单元测试缺失目标模块 Red（C 系列失败均为显式缺失模块，0 errors）并在隔离容器观察端到端缺失目标模块 Red（E 系列失败均为显式缺失模块，0 errors；环境/驱动/数据库错误不算业务 Red）。保留命令、时间窗、输出与输入哈希元数据。
- Green：实现 `src/shadow_rpa/cli/{__init__.py,main.py}` 后在隔离容器运行 `tests/e2e`（含真实浏览器、真实 MySQL 迁移/摄取/重复运行/冲突/清理失败），主机运行 `tests/unit`（含 C 系列）、`tests/spec`、`tools/check_m0.py`、`poetry check --lock`、`git diff --check`；按 CONTRIBUTING 重建并运行 Docker checks（`docker compose build checks` + `docker compose run --rm checks`，覆盖 tests/unit + tests/spec + check_m0；如因环境无法执行须记录 `not_run` 原因且不宣称通过）。保留命令、时间窗、输出、元数据与输入哈希。
- 独立复核：实现 Green 后由独立审查角色复核；0 阻断才接受“M1 无界面 CLI 本地合成闭环实现 Green”。完整业务 AC/trace 不因此升级。

## 7. 未运行与不宣称项

- 不实现/不验证真实商家平台登录与 DOM 字段抽取、真实账号/会话、DSL/适配器/发行配置完整注入（B11）、HTTP/FastAPI、认证/租户上下文、执行租约/fencing/stop/incident/step/事件/complete、receipt/persist 可信来源、products、后台对账、备份恢复、容量与生产 MySQL 配置。
- 不宣称完整 AC-CLI-001-01、AC-ADP-001-01、AC-DATA-001-01、AC-EXEC-002-01、AC-DATA-002-01 通过，不宣称 B11、完整 M1 或生产验收；完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。
- `INGESTION_COMMIT_UNKNOWN` 的 `commit()` 阶段断线/崩溃注入、1213 二次死锁、迁移中途 DDL 失败重跑等仍按 ADR-0050 §7 标 `not_run`；CLI 的 `canceled` 防御分支（CLI 从不取消自身 `CancelSignal`）标 `not_run`；`run.close()` 抛异常/返回非法对象、启动失败且启动清理失败（现有固定故障接缝无法在启动失败时触发清理失败）、`cleanup_clock_invalid`（会遗留真实资源，仅在容器销毁前不单独运行）、`stdout.write` I/O 故障、`main` 在启动成功后遇到非预期内部异常等防御分支标 `not_run` 并在测试计划 §4 覆盖矩阵列明。
- 本切片只支持 `shop_external_id` 1..128（ADR-0045 scope 上限），不支持 ADR-0050 的 129..256；真实商家/生产环境不在本切片。
- 不创建 commit、不发布、不发送消息、不安装 ADR-0051 之外的依赖。

## 8. r1 审查处置对照（r1 → r2）

| 编号 | 处置 | 落点 |
| --- | --- | --- |
| R-01 | 明确启动失败时先判定启动结果清理（以 `start_result.run_id` 比对）；清理失败优先输出 `CLI_CLEANUP_FAILED` 退出码 6，否则保留边界错误码退出码 3；启动失败不调用 `run.close()`；`run.close()` 判定仅适用于启动成功后的 `run` | §3.4 ⑥–⑧、§4 矩阵、§4.1 |
| R-02 | 明确 `run.close()` 抛异常或返回非法时 `cleanup=null`，顶层固定 `CLI_CLEANUP_FAILED` 退出码 6；合法 `CleanupResult` 才输出摘要 | §3.4 ⑦–⑧、§4 矩阵、§4.1、§7 |
| R-03 | 将 `env` 类型检查固定在顺序 ②（① `argv` 之后、③ 配置之前）；补充 `非法 argv + 非法 env` 与 `合法 argv + 非法/缺失配置 + 非法 env` 组合向量 | §1、§2、§3.4、§4.1；测试计划 C10/C13 |
| R-04 | 新增 §4.1 按阶段规定 `CLI_INTERNAL_ERROR` 的身份字段/`run_id`/`collection`/`ingestion`/`cleanup` 填充规则 | §4.1；测试计划 C10/C13 |
| R-05 | 配置、源行、`argv` 路径与全部 JSON 字符串（键与值）要求 UTF-8 可编码，拒绝孤立代理项；补充 C03/C04/C14 负例 | §2、§3.1–§3.3；测试计划 C03/C04/C14 |
| R-06 | 明确配置路径按 CWD 词法绝对化，`config_dir` 为词法绝对路径父目录（不解析配置符号链接目标）；源行文件与配置文件均允许指向普通文件的符号链接 | §3.1–§3.3；测试计划 C06/C15 |
| R-07 | E01 明确 `order_record` 列比对清单：fixture `expected` 12 字段（11 列 + `provenance` JSON 9 键）；`platform`/`shop_external_id` 取自 identity；`updated_at` 仅断言位于测试时间窗内、不与 fixture 比较 | 测试计划 E01/E02 |
| R-08 | 明确临时测试镜像构建步骤（ADR-0047 配方 + `control` 组四包）、只读挂载 + `PYTHONPATH`、MySQL 初始化/root 权限/就绪等待、`SHADOW_MYSQL_TEST_*` 与 `SHADOW_RPA_MYSQL_PASSWORD` 注入、manylinux 不可用时 `blocked/not_run` 规则 | §6；测试计划 §1/§4 |
| R-09 | 为两个 v9 清单增加 `.dockerignore` 显式允许项并更新 `tests/spec/test_docker_contract.py` 断言；Green 门禁包含 Docker checks 重建与运行（不可执行则记录 `not_run`） | §6；测试计划 §4 |
| R-10 | 扩充测试覆盖：C13–C16（env 优先级、代理项、符号链接、observed_at 小数）与 E12–E16（`blocked_external_egress`、`delayed_load`、`iframe_rows`、`MIGRATION_NEWER_THAN_CODE`、`MIGRATION_FAILED`）；新增覆盖/未运行矩阵 | 测试计划 §2/§3/§4.4 |
| R-11 | 明确 v9 清单文件名、新增条目、`exact_src_files` 30→32、budget `sha256` 67→69、handoff 53→55、长度断言 67→69 与 33→35、4 个内嵌守卫增量 42/33/41/39→44/35/43/41、6 守卫哈希更新与 trace 归一化基准 | §6；测试计划 §4.2 |
| R-12 | 明确防御性 `canceled` 时嵌套 `collection.status` 原样输出 `"canceled"`、顶层映射 `failed/COLLECTION_CANCELLED` 退出码 3；`waiting_human` 要求 `reason_code` 原生 str 且精确等于 `"login"`，否则 `CLI_INTERNAL_ERROR`；采集结果状态/摘要类型防御校验 | §3.4 ⑦–⑧、§4.1、§4.2；测试计划 §4.4 |

非阻断观察处置：N-01 已在 §3.2/§7 明示 129..256 不支持；N-02/N-05/N-06/N-07/N-08 核对为兼容事实并记录于 §3.4/§5；N-03 已在 §3.2 说明 `observed_at` 小数归一化并加 C16 向量；N-04 已新增 §4.2 错误码映射附录；N-09 已在测试计划 C01/C08/C09/C12 明确 `__future__`、`sys.executable`、import blocker 子进程与固定哈希常量；N-10 已在 E01/E02/E13/E14 增加容器内 `/tmp` 无 `shadow-rpa-boundary-*` 残留与无残留 Chromium 进程的额外资源断言；N-11–N-14 为观察记录，不改变合同。
