# M1 控制面订单摄取与 MySQL 持久化实现 Green 独立复核报告（2026-12-16）

复核角色：独立实现复核（与开发/测试角色分离）
复核对象：本地合成子集“控制面订单摄取端口与 MySQL 持久化合同（M1 子切片 3a）”实现 Green
复核方式：只读检查、独立复算与对抗性逐条核对；未修改任何源码、测试、ADR、测试计划、证据文件、既有报告或 Git 状态；未创建 commit、未发布、未发送消息；未读取/执行/修改 `.legacy/pre-rebuild/`。

## 0. 结论摘要

- **阻断项：0**
- **需修订项：4**（R-01–R-04，均为实现记录报告/清单表述与证据不一致或待确认项，不改变实现与测试结果）
- **非阻断观察：10**（N-01–N-10）

**结论：0 阻断，同意接受“控制面订单摄取与 MySQL 持久化本地合成子集实现 Green”**，但要求同步修订 R-01–R-04 后作为最终记录归档。本结论仅覆盖该本地合成子切片，不构成完整 M1、业务 AC、CLI 端到端、B11 或生产验收。

## 1. 复核范围与方法

### 1.1 已读取并核对的输入（含实测 SHA-256）

| 输入 | 实测 SHA-256 | 与任务/报告一致性 |
| --- | --- | --- |
| `docs/adr/0050-m1-control-plane-order-ingestion-contract.md`（r4） | `04247bc21d3682c0bed22f4903af67bcfa8ff63f0fa3512c35e19c171b48cce5` | 一致 |
| `docs/test-plans/m1-control-plane-order-ingestion-v1.md`（r4） | `d4159ed0f2376b7f8cdc28a9b4fca2ab1ea01cd9eeba9fe21c2090a3bcba25b7` | 一致 |
| `docs/adr/0051-m1-mysql-environment-and-dependency-decision.md`（r2） | `b7aa616693483c55e6efc4ffa971331ad3d10f4f1d5b544795bab2db4ee24d5d` | 一致 |
| `src/shadow_rpa/control/__init__.py`（0 字节） | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 一致 |
| `src/shadow_rpa/control/ingestion.py` | `53506d5a56b7c058cbdfcedb68ac0d1087196f411f104d13b0bd9b2c28f461ed` | 一致 |
| `src/shadow_rpa/control/mysql_store.py` | `3a0a737c8805241f9e7196cd99709c3d0b4bd6e1bfffd9aa772548a7a840c56e` | 一致 |
| `src/shadow_rpa/control/migrations.py` | `ad0b25f898b050770183776f8356d5d141510abb16582c5ebdd5772733750fee` | 一致 |
| `tests/unit/test_order_ingestion_contract.py` | `61e88b2d6f25ccc8e2447989973198bdebe766a27dba946e1dadd94b9fc4f1cb` | 一致 |
| `tests/integration/test_mysql_business_idempotency.py` | `ffb525f7704ff2e0c099c794c970204774720c2b861919fc625b928f638c6b9a` | 一致 |
| `docs/test-reports/m1-control-plane-order-ingestion-implementation-2026-12-16.md` | `40d127db73ddf4868f3a7ec661a450ced6165de0f15495f91c0d1210b8ecee3f` | 一致 |
| budget v8 清单 | `8b7f19d06e499fbe94174a183a2a01c93afa73fe83d64047e2eb93714efc1754` | 一致 |
| handoff v8 清单 | `5e31fa2d3bb3725ea7227757cc043dbfd0cda4d29f52aa9703ce6a1e55bd5395` | 一致 |
| `pyproject.toml` | `2b12de7f7c9784bec0368222e3124ba539f286a249d84470b7409d67d0dae49b` | 一致 |
| `poetry.lock` | `806e00e4da1805e0483e13ba4dd1d86dafb91ce41dcf6269bd5eee3bfe0a9979` | 一致 |

规格审查历史（`...spec-2026-12-16.md`、`-r2`、`-r3`、`-r4` 与环境 r1）均已读取核对哈希：r4 `c2b58a5d…`、r3 `b066d0e5…`、r2 `3f6bc0b5…`、r1 `e3be7f85…`、环境 r1 `697c4449…`，与实现报告引用一致。

### 1.2 实际执行的只读检查命令与结果摘要

- `shasum -a 256`：复算上述全部输入、全部 21 个证据输出/元数据/脚本文件哈希，与实现报告及 metadata 中记录的 `output_sha256`、输入哈希一致。
- `.venv/bin/python -B -m unittest discover -s tests/unit -p test_order_ingestion_contract.py -v`：`Ran 8 tests in 0.145s`，`OK`（U01–U08）。
- `.venv/bin/python -B -m unittest discover -s tests/spec -v`：`Ran 764 tests`，`OK`（含 6 个受保护输入守卫与第 7 个确认守卫）。
- `.venv/bin/python -B tools/check_m0.py`：`SUMMARY ok=339 warnings=1 failures=0`（与证据 `ok=338` 的差异见 N-08）。
- `git diff --check`：退出码 0，无输出。
- `git diff -- Dockerfile`：空（Dockerfile 未改动）。
- `poetry check --lock`：`All set!`；`poetry install --only main --dry-run`：仅解析 6 个既有主依赖包，不含 `pymysql`/`cryptography`。
- 独立 Python 脚本复算 fixture 向量：payload UTF-8 字节数 `2163`、`content_sha256=492430528bf779ce8c02027621f89bad043c330805a2fbc02a723c8e26e55806`、`request_sha256=2d5f1feeadcb4fa50aca26f6a9a11fc98e67cac92c724f72ec868277ce010657`，与 ADR-0050 r4 及测试一致；`idempotency_key` 不进入 `request_sha256`。
- 独立脚本按 `tools/m0_trace_migration.protected_input_bytes` 规范化后复算 v8 两份清单全部 67/53 条哈希：全部与磁盘匹配；`exact_src_files` 30 项与磁盘 `src` 文件集合（排除 `__pycache__`）完全一致。
- 解析 v8 清单 `m1_control_plane_order_ingestion_successor` 块：`updated_guard_hashes` 6 项、`modified_sha256` 仅 2 项（见 R-03）。
- 解析证据 metadata/JSON：核对 Red/Green/M20 命令、退出码、时间窗、`output_sha256`、容器 digest、端口、就绪信息、`remaining_container_names=[]`、M20 同容器 stop/start 与 7 项检查。
- 静态检查：AST/文本检索确认 `control` 包无 `eval`/`exec`/`subprocess`/`os.system`/`os.environ`/`getenv`，无 SQL 字符串拼接，`pymysql` 仅在 `_load_driver` 函数内导入，`__init__.py` 为 0 字节空文件。
- 文件 mtime 时间线核对：测试创建 13:22–13:24 → Red 13:25:36/13:25:45 → 实现 13:28:04–13:28:50 → Green MySQL 13:29:23 → v8 清单 13:30:23 → M20 13:31:22–13:31:37 → 主机回归 13:31:57–13:32:03 → 实现报告 13:33:07，符合 TDD 先后顺序。

## 2. 逐项核查结果

### 2.1 ADR-0050 r4 合同逐条一致性

**公开表面与包根**
- `src/shadow_rpa/control/__init__.py` 0 字节（哈希 `e3b0c442…`），包根为空、不导出名称。
- `ingestion.py:23` `__all__` 顺序精确为 `IngestionContext, OrderIngestionRequest, IngestionReceipt, IngestionResult, OrderIngestionPort, ingest_order_batch`。
- `mysql_store.py:24` `__all__` 顺序精确为 `MySqlConnectionConfig, MigrationStatus, MigrationError, apply_migrations, MySqlIngestionStore`。
- `migrations.py:14` `__all__ = []`，为非公开模块。

**值对象与校验顺序**
- `IngestionContext`（`ingestion.py:92–119`）：冻结 slots kw_only；`tenant_id/account_id/job_id/attempt_id` 精确 `UUID`、`platform/shop_external_id` 原生 `str` 且无控制字符与长度边界、`idempotency_key` 使用 `ingestion.py:34` 精确正则 `\A[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z`、`observed_at` 精确 UTC `datetime`（`type(value) is datetime` 且 `utcoffset() == 0`）；类型错 `TypeError`、取值错 `ValueError`，与 ADR 一致。
- `_validate_order_fields`（`ingestion.py:122–169`）：订单 `tenant_id/account_id` 精确 `UUID` 且与 context 匹配；`external_id` 1..256、`status` 1..64、`total_amount` 精确 `Decimal` 有限非负且小数位 ≤4/整数位 ≤16、`currency` `\A[A-Z]{3}\Z`、时间字段精确 UTC `datetime`、`source_created_at_raw/source_updated_at_raw` 1..128、`source_timezone` 1..64 且 `ZoneInfo` 可解析；均与 ADR 一致。
- `_validate_provenance`（`ingestion.py:172–203`）：`isinstance(provenance, Mapping)`；键集合必须含必填 7 键并可含 `fixture_id`/`case_id`；必填值与 context 精确对应（UUID 为 `str(UUID)`，`observed_at` 按 `_format_utc`，微秒非零保留 6 位）；`page` 原生 `int` ≥1；可选字符串 1..128；与 ADR 一致。
- `OrderIngestionRequest`（`ingestion.py:207–277`）：校验顺序为类型/容器 → `1..500`（L223）→ 逐订单字段 → 重复 `external_id` → provenance/上下文一致性 → 规范 JSON 编码字节 ≤2 MiB（`_MAX_PAYLOAD_BYTES = 2 * 1024 * 1024`，L33、L237）→ 摘要重算；`repr`/`str` 仅含 `tenant_id`、`attempt_id`、`batch_id`、`order_count`、`request_sha256`，不回显订单值/provenance。
- `IngestionReceipt`（`ingestion.py:281–337`）：精确 7 字段、`receipt_id` 小写带连字符 UUID、`entity=="order"`、原生 int 计数、`accepted_count == inserted+updated+unchanged` 且 1..500、`to_dict()` 精确 7 键、`repr` 精确格式；与 ADR 一致。
- 摘要算法：`ingestion.py:81` `_encode_json` 使用 `ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False`，`CanonicalOrder.to_dict()` → `content_sha256` → 请求对象 `{entity, scope, context, content_sha256}` → `request_sha256`；独立复算向量一致（2163 字节、两个 SHA-256 精确匹配）。

**密封结果、端口与入口**
- `_SealedMeta`/`_Sealed`/`_new_sealed`（`ingestion.py:340–383`）与 `IngestionResult`（`ingestion.py:386–406`）：`__slots__` 精确 4 字段（`status, error_code, receipt, created_new_receipt`），拒绝直接构造、子类化、`copy`/`deepcopy`/`__replace__`/pickle，属性写删抛 `AttributeError`；`to_dict()` 精确 4 键，`repr` 精确格式，不含 receipt/订单/SQL/DSN/密码。
- `OrderIngestionPort`（`ingestion.py:432`）：`typing.Protocol` + `@runtime_checkable`，仅声明 `ingest`。
- `ingest_order_batch`（`ingestion.py:467–502`）：关键字限定；顺序为 port 协议/可调用 → context/orders 精确类型与空批 → >500（L478）→ 逐订单精确 `CanonicalOrder` 与字段 → 重复 `external_id` → provenance/上下文一致性 → payload >2 MiB（L499）→ `_build_request` → `return port.ingest(request)`；仅将字段/provenance 校验的 `TypeError`/`ValueError` 映射为 `INVALID_INGESTION_INPUT`，不吞 `port.ingest` 异常（原样传播），与 ADR 一致。

**MySQL 配置、迁移、存储与无驱动**
- `MySqlConnectionConfig`（`mysql_store.py:48–72`）：冻结 slots kw_only，`password` 字段 `repr=False`；原生类型与边界校验，`password` 允许空字符串；`repr` 不含密码。
- `MigrationStatus`（`mysql_store.py:76–100`）：冻结 slots kw_only；`applied_versions` 精确 tuple 原生 int 严格递增，`current_version` 原生 int ≥0；`to_dict()` 返回原生 list；`repr` 含两字段。
- `MigrationError`（`mysql_store.py:103–116`）：`Exception` 子类，`code` 仅允许 `MIGRATION_FAILED`/`MIGRATION_CHECKSUM_MISMATCH`/`MIGRATION_NEWER_THAN_CODE`，只读 `code` 属性，`str(exc)==message`，无 `to_dict()`。
- `_load_driver`（`mysql_store.py:119–124`）：函数内 `import pymysql`，异常返回 `None`；`_connect`（L127–137）以 `charset="utf8mb4"`、`connect_timeout=connect_timeout_ms/1000.0`、`autocommit=True` 连接。
- `apply_migrations`（`mysql_store.py:140–200`）：精确 config 类型检查；驱动缺失/连接失败 → `MigrationError("MIGRATION_FAILED", "migration failed")`；引导创建 `schema_migration`，读取 `version, checksum ORDER BY version`；行类型检查；已知版本 checksum 不符 → `MIGRATION_CHECKSUM_MISMATCH`；`version > max_known` → `MIGRATION_NEWER_THAN_CODE`；按序执行缺失迁移 statements 后参数化插入 `schema_migration` 行（`UTC_TIMESTAMP(6)`）；返回 `MigrationStatus(tuple(applied), max_known)`；`finally` 关闭连接。
- `MySqlIngestionStore`（`mysql_store.py:642–656`）：`__slots__ = ("_config",)`，构造仅接受精确 `MySqlConnectionConfig`，`repr` 为 `MySqlIngestionStore()`，仅公开 `ingest`；非精确 `OrderIngestionRequest` 直接返回 `INVALID_INGESTION_INPUT` 不连库；每次调用 `_ingest_request` 新建连接（`mysql_store.py:602–639`）。
- 无驱动行为：`apply_migrations` 抛 `MigrationError("MIGRATION_FAILED", "migration failed")`，`ingest` 返回 `INGESTION_STORAGE_FAILED`；无驱动证据 `17cd2985…`、`806bb4fa…` 与实测一致。

**本项判定：通过。** U01–U08 实测 8/8 通过。

### 2.2 事务与数据库语义

- 会话设置（`mysql_store.py:235–244`）：`SET SESSION time_zone='+00:00'`、`SET SESSION transaction_isolation='READ-COMMITTED'`、`SET SESSION innodb_lock_wait_timeout=%s`（10）、`SET autocommit=0`、`conn.begin()`，与 ADR 一致。
- 步骤 1：请求校验在 `ingest_order_batch`/`OrderIngestionRequest` 内完成，不连接数据库（`MySqlIngestionStore.ingest` 先做精确类型检查）。
- 步骤 3（`mysql_store.py:287–316`）：`INSERT INTO ingestion_attempt_budget ... ON DUPLICATE KEY UPDATE receipt_count = receipt_count` 后 `SELECT ... FOR UPDATE`，再 `SELECT COUNT(*) FROM ingestion_receipt WHERE tenant_id=%s AND attempt_id=%s`，核验类型、0..1000 且两者相等，否则 `_SemanticError("INGESTION_STATE_INCONSISTENT")`。
- 步骤 4（`mysql_store.py:318–331`）：按 `(tenant_id, scope='order_ingestion', idempotency_key)` `FOR UPDATE`；摘要不同 → `IDEMPOTENCY_CONFLICT`；回执缺失 → `INGESTION_STATE_INCONSISTENT`；否则返回原回执 `created_new_receipt=False`。
- 步骤 5（`mysql_store.py:333–367`）：按 `(tenant_id, attempt_id, batch_id)` 查 `ingestion_receipt ... FOR UPDATE`，校验 `entity/request_sha256/account_id/platform/shop_external_id/job_id`，任一不同 → `BATCH_CONFLICT`；回执缺失 → `INGESTION_STATE_INCONSISTENT`；插入新 `ingestion_idempotency` 行并返回原回执 `created_new_receipt=False`。判定优先级（key 重放 → batch → 预算）与 ADR 一致。
- 步骤 6（`mysql_store.py:369–371`）：`budget_count >= 1000` → `RECEIPT_BUDGET_EXCEEDED`，边界精确。
- 步骤 7（`mysql_store.py:373–485`）：`sorted(request.orders, key=lambda item: item.external_id)` 升序后逐行 `SELECT ... FOR UPDATE`；不存在插入（`updated_at=UTC_TIMESTAMP(6)`）；存在但 platform/shop 不同 → `DATA_VERSION_CONFLICT`；来单 `source_updated_at` 更晚 → 更新全部业务字段 + provenance + `updated_at`；相等 → 比较 `status/total_amount/currency/source_created_at/source_created_at_raw/source_updated_at_raw/source_timezone`，不同 → `DATA_VERSION_CONFLICT`，相同仅更新 provenance + `updated_at` 并 `unchanged++`；更早 → 不覆盖业务字段，仅更新 provenance + `updated_at` 并 `unchanged++`。provenance 不参与同版本业务字段比较，符合 ADR。
- 步骤 8（`mysql_store.py:487–599`）：新 UUIDv4 `receipt_id`；`ingestion_receipt`（`rejected_count=0`、`confirmed_at=UTC_TIMESTAMP(6)`）；`ingestion_idempotency`；预算 `+1`；`audit_event`（新 UUIDv4、`action='ingestion.order_batch.committed'`、`target=receipt_id`、`result='succeeded'`、`request_id=request_sha256`、`reason=None`、`evidence_ref=receipt_id`）；`outbox_event`（新 UUIDv4、`aggregate_id=receipt_id`、`event_type='ingestion.order_batch.committed'`、`event_version=1`、payload 精确 9 键、`attempts=0`、`next_attempt_at=UTC_TIMESTAMP(6)`、`published_at=None`、`created_at=UTC_TIMESTAMP(6)`）；返回 `created_new_receipt=True`。与 ADR 逐字段一致。
- 故障映射（`mysql_store.py:602–639`）：驱动缺失 → `INGESTION_STORAGE_FAILED`；连接/开始事务异常 → `INGESTION_STORAGE_FAILED`；`_execute_steps` 的 `_SemanticError` 回滚成功返回语义码，回滚失败返回 `INGESTION_COMMIT_UNKNOWN`；其他异常回滚失败返回 `INGESTION_COMMIT_UNKNOWN`，回滚成功且 `_mysql_error_code(exc)==1213` 且首次尝试则整事务重试一次，否则 `INGESTION_STORAGE_FAILED`（含 1205 锁等待超时）；`conn.commit()` 异常（含 1213）→ `INGESTION_COMMIT_UNKNOWN` 不重试；`finally` 关闭连接。
- SQL 全部参数化（`_execute`/`_fetchone` 均传 `params`），错误文本仅固定文案，不拼接/回显密码、DSN、SQL 或原始订单值；M19 证据覆盖元字符与不回显。
- Green MySQL 证据：输出 `2848a1af…`（`Ran 20 tests in 16.926s`，`OK`），metadata `ae4fbbd9…` 与磁盘输入哈希一致；M01–M19、M21 源码断言与 ADR 对应，未调用实现生成期望，无 skip/mock/monkeypatch。

**本项判定：通过。** 轻微边界差异见 N-01、N-02。

### 2.3 7 张表 DDL 与迁移 v1

- `migrations.py:17` `SCHEMA_MIGRATION_STATEMENT`：`schema_migration` 4 列显式 NOT NULL，PK `(version)`，`ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin`。
- `migrations.py:30–138` `V1_STATEMENTS` 按序 6 条 `CREATE TABLE IF NOT EXISTS`：`ingestion_attempt_budget`（L32）、`ingestion_receipt`（L43）、`ingestion_idempotency`（L75）、`order_record`（L89）、`audit_event`（L110）、`outbox_event`（L124）；逐列与 ADR-0050 §3 核对：类型（`CHAR(36)`、`INT`、`DATETIME(6)`、`DECIMAL(20,4)`、`JSON`、`VARCHAR(...)`）、显式 NOT NULL/NULL、DEFAULT、PK、UNIQUE `uq_ingestion_receipt_batch (tenant_id, attempt_id, batch_id)`、FK `ingestion_idempotency.receipt_id REFERENCES ingestion_receipt(receipt_id)`、全部 CHECK（预算 0..1000、回执 `entity='order'`/`rejected_count=0`/计数非负/`accepted_count = inserted+updated+unchanged`、幂等 `scope='order_ingestion'`、订单 `total_amount >= 0`）、表选项 `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin` 均一致。
- `migrations.py:141–154` `_checksum` 对 `{"version","name","statements"}` 以 `ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False` 编码后 SHA-256；`V1_NAME = "v1_order_ingestion_schema"`（L28）；`V1_CHECKSUM`（L165）；`MIGRATIONS` 仅 v1（L167）；`MAX_VERSION = 1`（L171）。
- 迁移失败/校验失败不破坏既有数据：`apply_migrations` 在执行任何 DDL 前先完成版本/校验和检查；M01 覆盖重复调用幂等、校验和不符、更高版本、错误密码/类型；M02 覆盖 CHECK/FK/UNIQUE 约束行为；证据通过。

**本项判定：通过。**

### 2.4 依赖、导入与安全边界

- `ingestion.py` 仅导入标准库与 `shadow_rpa.domain.orders.CanonicalOrder`；`migrations.py` 仅导入标准库；`mysql_store.py` 仅导入标准库、`ingestion`、`migrations`，`pymysql` 仅在 `_load_driver` 函数内导入；全仓库其他模块无 `shadow_rpa.control`/`pymysql` 导入。
- AST/文本检查：无 `eval`/`exec`/`subprocess`/`os.system`/`os.environ`/`getenv`；无 SQL 拼接；错误与 `repr`/`to_dict` 不泄露敏感值。
- `pyproject.toml`：将 `control` 组移除后重建哈希为 `9ac4ed3db229e30e6b6b5e602fb0f445c64637b4835d917968a04e95891f9c80`，与 2026-12-15 环境报告记录的先前哈希完全一致，证明本切片仅新增可选 `control` 组（`pymysql = "1.2.4"`、`cryptography = "51.0.1"`），未改 `main` 与 `agent` 组。
- `poetry.lock`：解析分组正确（`main`: attrs/jsonschema/jsonschema-specifications/referencing/rpds-py/typing-extensions；`agent`: playwright/greenlet；`control`: pymysql/cryptography/cffi/pycparser）；`poetry check --lock` 通过；`.venv` 中 `importlib.metadata.version` 为 PyMySQL 1.2.4、cryptography 51.0.1、cffi 2.1.1、pycparser 3.12。
- `Dockerfile` 未改动（`git diff -- Dockerfile` 为空），使用 `poetry install --only main --no-root --no-ansi`；`poetry install --only main --dry-run` 输出仅 6 个主依赖包，不含 `pymysql`/`cryptography`，兼容性证据充分；未实际执行 Docker 镜像构建（N-04）。

**本项判定：通过。**

### 2.5 TDD 与证据真实性

- **Red 真实性**：red-unit 输出 `a908ca6b…`、metadata `abb545ed…`，`Ran 8 tests`，8 个失败均为 `AssertionError: unexpectedly None : target module shadow_rpa.control.ingestion is missing (Red)`（`tests/unit/test_order_ingestion_contract.py:182–187`），时间 `05:25:36.906054–05:25:36.977982`，退出码 1，`control_package_absent=true`；red-mysql 输出 `f7125a4c…`、metadata `0111f63d…`，`Ran 20 tests`，20 个失败均为同一显式缺失模块 Red（`tests/integration/test_mysql_business_idempotency.py:221–226`），时间 `05:25:45.255679–05:25:45.361114`，容器端口 `51087`，就绪 `attempts=7/7.752s`，镜像 digest `sha256:a81d043930e51745522bd5c430961cf8286f0a23f0a9a2a6e0108f7ea71b0902`，`remaining_container_names=[]`。非缺驱动/缺库/权限/环境变量错误。
- **Green MySQL 证据**：输出 `2848a1af…`（`Ran 20 tests in 16.926s`、`OK`），metadata `ae4fbbd9…`，时间 `05:29:06.308871–05:29:23.346181`，`container_port=51384`、启动参数 `-p 127.0.0.1:51384:3306`，就绪 `attempts=7/6.949s`，输入哈希与磁盘一致，`remaining_container_names=[]`。输出与 metadata 自洽（实现报告正文端口笔误见 R-01）。
- **M20 重启持久性**：脚本 `3370f5a9…`、输出 `a021f77c…`、metadata `da9a72be…`；metadata 时间 `05:31:24.266262–05:31:37.668319`；脚本使用同一容器名 `m1-control-ingestion-m20-20261216`、不 `--rm`，执行 `docker stop -t 10` 后 `docker start`，`StartedAt` 变化 true、`container_running_after_stop=false`；重启后 6 张业务表快照逐字节一致；同 key 重放 `created_new_receipt=false` 同 `receipt_id` 且快照不变；同 batch 新 key 复用成功预算保持 1；新 batch 成功预算 1→2（回执 2、幂等 3、订单 3）；7 项检查全 true；容器清理无残留。真实同容器 stop/start 已核实。
- **主机回归与无驱动**：green-host metadata `a797f396…`，7 个 run 的时间/退出码/`output_sha256` 与磁盘一致：unit `1da792e1…`（`Ran 982 tests in 0.654s OK`）、spec `7338c619…`（`Ran 764 tests in 4.759s OK`）、m0 `6e74f063…`（`SUMMARY ok=338 warnings=1 failures=0`）、poetry-lock `a2428ed4…`（`All set!`）、diff-check `e3b0c442…`（空）、no-driver-unit `806bb4fa…`（8/8 OK）、no-driver-probe `17cd2985…`（`apply_migrations: MIGRATION_FAILED migration failed`、`import_ok`）；main-only dry-run `82d8385f…`。
- **修改记录/伪造/跳过**：无 skip/mock/monkeypatch；文件 mtime 时间线与 TDD 顺序一致；无证据显示未记录修改或伪造；`not_run` 清单（commit-unknown 注入、幂等缺回执、`entity != "order"`、预算 >1000、迁移中途 DDL 失败重跑、1213 二次死锁）与测试计划 r4 §4 一致且如实。

**本项判定：通过。** 观察项见 N-03、N-05、N-06、N-09、N-10。

### 2.6 受保护输入 v8 successor 维护

- budget v8（`8b7f19d0…`）`sha256` 67 条、`exact_src_files` 30 项；handoff v8（`5e31fa2d…`）`sha256` 53 条、`exact_src_files` 30 项；所有条目经 `protected_input_bytes` 规范化后与磁盘完全一致（`docs/traceability.csv` 规范化哈希 `de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c` 匹配）；`supersedes_manifest_sha256` 与 v7 清单实际哈希一致。
- 6 个守卫当前哈希与报告一致：`test_attempt_receipt_budget_spec.py` `18f0d86f…`、`test_durable_rejection_handoff_spec.py` `c06576e1…`、`test_rejected_batch_stop_spec.py` `7f87cda8…`、`test_safety_incident_spec.py` `fa75756a…`、`test_step_service_linkage_spec.py` `ff9a41b0…`、`test_terminal_attempt_cleanup_spec.py` `f35a64e0…`；handoff/rejected_batch_stop 的 before 哈希与 v7 清单一致。
- 修改内容核对：budget 守卫读取 v8 并断言 `len(m['sha256'])==67` 与 `exact_src_files`；handoff 守卫读取 v8 并断言 exact src；4 个内嵌 `PROTECTED_INPUTS` 解析条目数为 42/33/41/39，均含 4 个新 control 文件条目且哈希与磁盘一致；`test_safety_incident_spec.py` 长度断言 29→33；未见删除断言、跳过测试或改写历史证据（历史清单原字节保留）。
- 第 7 个守卫 `test_terminal_attempt_confirmation_spec.py` 当前哈希 `7f5e6191…`，`PROTECTED_INPUTS` 17 条、不含 control 文件，spec 764 测试通过。
- `git diff --check` 与测试结果与报告一致；注意 6 个守卫在 Git 中为未跟踪文件，无法用 `git diff` 核对差异（N-10），已通过 v7/v8 哈希、内嵌条目与测试通过数验证。
- **观察**：报告 §7 L95 称“完整前后哈希记录在 v8 清单的 `modified_sha256` 中”，实际 v8 仅记录 2 个守卫（见 R-03）。

**本项判定：通过，附 R-03 报告表述修订。**

### 2.7 报告准确性

- 报告中规格/测试/实现/证据的 SHA-256、计数（8/20/982/764/338 等）、时间窗（除 M20 外）、结论与磁盘/证据一致；未越界宣称完整 AC/M1/生产验收/CLI/端到端；`not_run` 如实；明确声明独立复核尚未完成。
- 发现 2 处事实性偏差（R-01、R-02）、1 处清单覆盖范围表述不实（R-03）、1 项环境复核待确认（R-04）。

## 3. 阻断项（B-xx）

无。

## 4. 需修订项（R-xx）

| 编号 | 位置 | 问题 | 证据 | 要求 |
| --- | --- | --- | --- | --- |
| R-01 | 实现报告 §5 第 63 行 | Green MySQL 容器端口写作 `127.0.0.1:51098`，与证据不一致 | `docs/test-reports/evidence/m1-control-plane-order-ingestion-green-mysql-2026-12-16.metadata.json:11` 为 `127.0.0.1:51384:3306`、`:21` 为 `"container_port": 51384`；输出/元数据哈希 `2848a1af…`/`ae4fbbd9…` 与报告所列一致 | 将报告端口更正为 `51384`（或改为引用 metadata 字段而不写死端口） |
| R-02 | 实现报告 §5 第 68 行 | M20 时间窗写作 `05:31:03.872–05:31:16.634`，与证据不一致 | `m1-control-plane-order-ingestion-m20-restart-2026-12-16.metadata.json:8–9` 为 `started_utc=2026-12-16T05:31:24.266262+00:00`、`finished_utc=2026-12-16T05:31:37.668319+00:00`；M20 JSON 输出哈希 `a021f77c…` 与报告所列一致 | 将报告 M20 时间窗更正为 `05:31:24.266–05:31:37.668`（UTC） |
| R-03 | 实现报告 §7 第 95 行 | 报告称 6 个守卫“完整前后哈希记录在 v8 清单的 `modified_sha256` 中”，实际两份 v8 清单的 `modified_sha256` 仅含 `test_durable_rejection_handoff_spec.py` 与 `test_rejected_batch_stop_spec.py`（budget 清单 2 项、handoff 清单 1 项），其余 4 个内嵌守卫的 before/after 仅出现在报告正文与 `updated_guard_hashes` 的 after 值中 | 解析 budget/handoff v8 `m1_control_plane_order_ingestion_successor.modified_sha256` 分别为 2 项/1 项；`updated_guard_hashes` 6 项仅含 after 哈希；`sha256` 集合仅含 handoff/rejected_batch_stop 两守卫路径 | 更正报告表述为“完整前后哈希记录在本报告与 v8 的 `updated_guard_hashes`（after）/`modified_sha256`（仅 JSON 清单内守卫）中”，或补充记录其余 4 个守卫的 before/after 哈希到报告表格；不得改写历史清单或历史证据 |
| R-04 | 实现报告 §1 第 13 行、§8 第 99 行；`docs/adr/0051-m1-mysql-environment-and-dependency-decision.md` r2 | ADR-0051 r2 的独立环境复核因此前 429 未执行，报告已如实披露为待补确认项；本次实现复核仅核对 ADR-0051 r2 与证据自洽，不能替代独立环境复核结论 | 报告 §1/§8 明示“r2 独立环境复核确认因工具频率限制（429）未执行，仍待补做确认”；环境 r1 报告 `697c4449…` 仅覆盖 r1 | 在宣称完整环境/实现归档前补做 ADR-0051 r2 独立环境复核并记录 0 阻断结论；在补做前保持该待确认项显式标注 |

## 5. 非阻断观察（N-xx）

| 编号 | 观察 | 证据/说明 |
| --- | --- | --- |
| N-01 | 1213 死锁重试仅包裹 `_execute_steps`（步骤 3–8），`_start_transaction`（步骤 2）异常直接返回 `INGESTION_STORAGE_FAILED`，未重试 | `mysql_store.py:611–615` vs `:620–630`；ADR 叙述“步骤 2–8 的 1213 最多一次重试”在步骤 2 存在轻微范围差异；当前测试未覆盖步骤 2 死锁，不影响主路径，建议后续澄清合同或实现 |
| N-02 | `apply_migrations` 按 `ORDER BY version` 遍历，若同时存在未来版本行与旧版本校验和错误，可能先抛 `MIGRATION_CHECKSUM_MISMATCH` 而非 ADR 叙述顺序中的 `MIGRATION_NEWER_THAN_CODE` | `mysql_store.py:160–175`；当前 M01 分别测试单因素场景，不影响正确性 |
| N-03 | Red 表现为 `setUp` 内显式 `AssertionError`（缺失模块），而非未捕获 `ModuleNotFoundError` | `tests/unit/test_order_ingestion_contract.py:182–187`、`tests/integration/test_mysql_business_idempotency.py:221–226`；输出明确为 `target module ... is missing (Red)`，属显式目标缺失 Red，非环境错误 |
| N-04 | `Dockerfile --only main` 仅通过 `poetry install --only main --dry-run` 证据验证，未实际构建 Docker 镜像 | `green-poetry-main-only-dry-run` 输出 `82d8385f…`；`git diff -- Dockerfile` 为空；建议在镜像构建门禁中复核 |
| N-05 | `git diff --check` 仅覆盖已跟踪文件，新增未跟踪的 `src/shadow_rpa/control/*`、测试与证据不在其检查范围 | 证据输出为空（`e3b0c442…`）；可另行对新增文件做空白检查 |
| N-06 | M20/集成测试快照使用 `ORDER BY 1` 对首列存在并列的多行表不保证严格顺序 | 本次证据实际一致；建议后续改为全列 `ORDER BY` 以消除潜在不稳定 |
| N-07 | `.venv` 中 `pymysql.__version__` 属性返回 `"2.2.8"`，但 `importlib.metadata.version('PyMySQL')`、dist-info METADATA 与 `poetry show` 均为 `1.2.4`，与 `poetry.lock` 一致 | 属驱动包自身 `__version__` 属性异常，不影响依赖锁定一致性；记录备查 |
| N-08 | 复核时复跑 `tools/check_m0.py` 输出 `ok=339`，证据记录为 `ok=338` | 差异已定位为 `green-host` metadata JSON 在 m0 运行后生成，新增 1 条 `JSON parsed` 及链接计数增加（1804→1835）；报告已说明 331→338 原因，非伪造或错误 |
| N-09 | `tests/collection`、`tests/browser`、`tests/security` 本轮未复跑 | 报告 §6 已如实披露；本轮未改动相关源码，受保护输入逐文件哈希与 exact src 断言通过；如需要可另行复跑 |
| N-10 | 6 个受保护输入守卫文件在 Git 中为未跟踪文件，无法用 `git diff` 核对修改差异 | `git ls-files tests/spec` 仅含 3 个早期文件；已通过 v7/v8 哈希、内嵌条目数/内容与 spec 764 测试通过验证，未见删断言或跳过 |

## 6. 复核结论

1. **阻断项：0**。未发现违反 ADR-0050 r4 冻结合同、事务/数据库语义、DDL/迁移、依赖/安全边界、TDD/证据真实性或受保护输入维护的阻断性缺陷。
2. **同意接受**“控制面订单摄取与 MySQL 持久化本地合成子集实现 Green”。
3. **需修订项 R-01–R-04** 不影响实现与测试结果，但应在最终归档前修订/补确认：更正报告 Green MySQL 端口与 M20 时间窗；更正报告 §7 关于 v8 `modified_sha256` 覆盖范围的表述或补齐哈希记录；补做 ADR-0051 r2 独立环境复核或保持显式待确认。
4. 本结论仅覆盖本地合成子切片；不构成完整 AC-EXEC-002-01、AC-DATA-001-01、AC-CLI-001-01、AC-DATA-002-01、B11、M1 完整通过、CLI 端到端或生产验收。

复核期间仅新增本报告文件 `docs/reviews/m1-control-plane-order-ingestion-implementation-2026-12-16.md`；未修改任何源码、测试、ADR、测试计划、证据文件、既有报告或 Git 状态；未创建 commit、未发布、未发送消息；未读取/执行/修改 `.legacy/pre-rebuild/`。
