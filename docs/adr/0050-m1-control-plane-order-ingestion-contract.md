# ADR-0050：M1 控制面订单摄取端口与 MySQL 持久化合同（本地合成子集）

状态：**草案 r4（r3 已获 0 阻断冻结；r4 为 ADR-0051 MySQL 8.4 环境实测后的勘误与驱动懒加载补充，待独立规格复审确认；审查报告见 [r1](../reviews/m1-control-plane-order-ingestion-spec-2026-12-16.md)、[r2](../reviews/m1-control-plane-order-ingestion-spec-2026-12-16-r2.md)、[r3](../reviews/m1-control-plane-order-ingestion-spec-2026-12-16-r3.md)）**。日期：2026-12-16。主链：REQ-EXEC-002 → AC-EXEC-002-01 → T-EXEC-002-01（计划测试路径 `tests/integration/test_mysql_business_idempotency.py`）；关联 REQ-DATA-001 → AC-DATA-001-01、REQ-CLI-001 → AC-CLI-001-01、REQ-DATA-002 → AC-DATA-002-01 的事务/幂等子范围。依赖 [ADR-0002](0002-storage-and-delivery.md)、[ADR-0003](0003-python-and-dependencies.md)、[ADR-0026](0026-attempt-receipt-budget.md)、[ADR-0027](0027-receipt-persist-provenance.md)、[ADR-0043](0043-m0-baseline-acceptance-and-m1-entry.md) §5 第 3 项、[ADR-0049](0049-m1-bounded-order-collection-contract.md) r3。

本 ADR 只冻结 [ADR-0043](0043-m0-baseline-acceptance-and-m1-entry.md) §5 第 3 项“控制面摄取与 CLI 整合”的**第一子切片**：本地合成订单摄取端口、真实 MySQL 表/唯一约束/迁移、事务/幂等/预算/恢复检查点与崩溃边界。**不包含** CLI 参数/退出码/输出组合（下一子切片 3b）、HTTP/FastAPI、认证/租户上下文、执行租约/fencing/stop/incident/step/事件/complete、receipt 与 persist 步骤可信来源（ADR-0027–0030）、products、真实平台、后台对账、业务批准或生产验收。完整 42 条 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run。

## 1. 问题与范围

已实现并独立复核的本地子集为：领域订单规范化（`shadow_rpa.domain.orders`）、受控浏览器边界（`shadow_rpa.browser.boundary`）与有界采集/标准映射（`shadow_rpa.collection.bounded`）。ADR-0049 r3 §8 明确“采集映射、MySQL/控制面摄取、CLI、会话/租户边界、真实商家与生产验收未实现或未执行”。本 ADR 补齐其中的控制面订单摄取与 MySQL 持久化子范围，使后续 CLI 子切片可在同一进程组合采集器与控制面端口，并满足“Agent/采集执行器不持有数据库凭据或直接访问数据库”。

本切片以 `controlled-browser-v1.json` 的 `baseline` 三订单及固定身份为合成输入，验证首次与重复采集计数、跨店/跨租户同业务 ID、不完整批次拒绝、版本更新/不变/冲突、receipt 预算、幂等重放与恢复检查点。本切片不实现“采集→入库”CLI 端到端，不将任何完整业务 AC 标为 passed。

## 2. 公开模块与精确 API

新增包 `shadow_rpa.control`，`src/shadow_rpa/control/__init__.py` 必须为空且不导出任何名称。仅以下两个公开模块可被外部导入：

### 2.1 `shadow_rpa.control.ingestion`

`__all__` 精确且顺序固定为：

```text
IngestionContext
OrderIngestionRequest
IngestionReceipt
IngestionResult
OrderIngestionPort
ingest_order_batch
```

**`IngestionContext`**：`@dataclass(frozen=True, slots=True, kw_only=True)`，字段：

| 字段 | 精确类型 | 校验 |
| --- | --- | --- |
| `tenant_id` | `uuid.UUID`（`type(x) is UUID`） | 非子类 |
| `account_id` | `uuid.UUID` | 非子类 |
| `platform` | 原生 `str` | 长度 1..64，无控制字符（`ord(ch) < 32` 或 `== 127` 拒绝） |
| `shop_external_id` | 原生 `str` | 长度 1..256，无控制字符 |
| `job_id` | `uuid.UUID` | 非子类 |
| `attempt_id` | `uuid.UUID` | 非子类 |
| `batch_id` | 原生 `str` | 长度 1..128，无控制字符；允许 fixture 的 `SYN-BATCH-001`（OpenAPI `Uuid` 线格式约束在 HTTP 切片另行校验，本切片不声称 HTTP 合同通过） |
| `idempotency_key` | 原生 `str` | 完整匹配 `\A[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z`（末尾换行不得匹配） |
| `observed_at` | 精确 `datetime` | tz-aware 且 UTC offset 等于 `timezone.utc`；拒绝 naive 与非 UTC |

类型不符抛 `TypeError`，取值不符抛 `ValueError`；构造后不可变，`repr` 不回显密码（本类型无密码）或隐藏业务数据（仅字段名/标识）。

**`OrderIngestionRequest`**：`@dataclass(frozen=True, slots=True, kw_only=True)`，字段：

| 字段 | 精确类型 | 校验 |
| --- | --- | --- |
| `context` | 精确 `IngestionContext` | 不接受 duck type |
| `orders` | 精确 `tuple`，元素精确 `CanonicalOrder` | 长度 1..500；不接受 list/其他序列 |
| `content_sha256` | 原生 `str` | 64 位小写十六进制，等于按 §2.2 重算值 |
| `request_sha256` | 原生 `str` | 64 位小写十六进制，等于按 §2.2 重算值 |

构造器还校验（违反抛 `TypeError`/`ValueError`）：

- 每个订单为精确 `CanonicalOrder`，且字段满足：`tenant_id`/`account_id` 为精确 `UUID` 并与 `context` 相等；`external_id` 原生 `str` 1..256；`status` 原生 `str` 1..64；`total_amount` 精确 `Decimal`、有限、非负、小数位不超过 4 且整数位不超过 16；`currency` 原生 `str` 且匹配 `^[A-Z]{3}$`；`source_created_at`/`source_updated_at` 精确 `datetime`、tz-aware UTC；两个 raw 字符串（`source_created_at_raw`、`source_updated_at_raw`）为原生 `str` 长度 1..128；`source_timezone` 原生 `str` 长度 1..64 且 `zoneinfo.ZoneInfo` 可解析。
- `provenance` 必须是 `Mapping`，键集合必须包含且仅包含：必填 `platform`、`shop_external_id`、`job_id`、`attempt_id`、`observed_at`、`batch_id`、`page`；可选 `fixture_id`、`case_id`；其他键拒绝。必填字符串值必须分别等于 `context` 对应字段（`job_id`/`attempt_id` 为小写带连字符 UUID 字符串，`observed_at` 等于 `context.observed_at` 的 UTC `Z` 格式且微秒非零时保留 6 位）；`page` 必须为原生 `int` 且 ≥1；可选 `fixture_id`/`case_id` 若存在必须为原生 `str` 长度 1..128。
- 批次内 `external_id` 不得重复；直接构造请求时重复抛 `ValueError`，经 `ingest_order_batch` 调用时在构造前判定并返回 `DUPLICATE_EXTERNAL_ID`（见 §2.1 校验顺序）。
- 编码后 `orders` 记录数组（§2.2 `payload`）字节数不得超过 `2 * 1024 * 1024`；超过时 `ingest_order_batch` 返回 `BATCH_TOO_LARGE`。
- `repr`/`str` 仅含 `tenant_id`、`attempt_id`、`batch_id`、订单数量与 `request_sha256`，不输出订单字段值、`provenance` 值或原始文本。

**`IngestionReceipt`**：`@dataclass(frozen=True, slots=True, kw_only=True)`，字段精确为：`receipt_id`（小写带连字符 UUID 字符串）、`batch_id`（原生 `str` 1..128）、`entity`（固定 `"order"`）、`inserted_count`、`updated_count`、`unchanged_count`、`accepted_count`（均为原生 `int` ≥0，且 `accepted_count == inserted_count + updated_count + unchanged_count`，`accepted_count` 1..500）。构造器类型不符抛 `TypeError`、取值不符抛 `ValueError`。`to_dict()` 返回精确 7 键：`receipt_id`、`batch_id`、`entity`、`inserted_count`、`updated_count`、`unchanged_count`、`accepted_count`；`repr`/`str` 相同，精确格式为 `IngestionReceipt(receipt_id='<uuid>', batch_id='<batch>', entity='order', inserted_count=<n>, updated_count=<n>, unchanged_count=<n>, accepted_count=<n>)`（字符串按 Python `repr` 加单引号，字段顺序固定），不含订单内容或原始值。

**`IngestionResult`**：密封类型（与 ADR-0049 `CollectionResult` 相同约束：不可直接构造、不可子类化、不可 `copy`/`deepcopy`/`__replace__`/pickle，属性写入/删除抛 `AttributeError`；只能由实现经 `object.__new__`/`object.__setattr__` 构造）。`__slots__` 精确 4 字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `status` | `"succeeded"` 或 `"failed"` | 终态 |
| `error_code` | `str \| None` | 成功为 `None`；失败为 §2.4 固定码之一 |
| `receipt` | `IngestionReceipt \| None` | 成功必须为精确 `IngestionReceipt`；失败必须为 `None` |
| `created_new_receipt` | 原生 `bool` | 仅本次调用创建新 receipt 时为 `True`；重放/复用/失败为 `False` |

合法矩阵：`("succeeded", None, receipt, True|False)`；`("failed", <固定码>, None, False)`。`to_dict()` 精确 4 键：`status`、`error_code`、`created_new_receipt`、`receipt`（`None` 或 `receipt.to_dict()`）。`repr`/`str` 相同，精确格式为 `IngestionResult(status={status!r}, error_code={error_code!r}, created_new_receipt={created_new_receipt!r})`（如 `IngestionResult(status='succeeded', error_code=None, created_new_receipt=True)`；字段顺序固定），不含 receipt、订单、字段值、SQL、DSN、密码或异常文本。重放与 batch 复用返回的 `IngestionReceipt` 按持久化行构造，字段值（含 `receipt_id` 与计数）与原 receipt 相同（不要求对象身份相同）。

**`OrderIngestionPort`**：`typing.Protocol`（`@runtime_checkable`），唯一方法 `ingest(self, request: OrderIngestionRequest) -> IngestionResult`。实现必须对已通过 §2.1 校验的请求返回 §2.5 终态，不得抛出预期存储错误；`MySqlIngestionStore` 是本切片唯一验收实现。

**`ingest_order_batch(*, port, context, orders) -> IngestionResult`**：关键字限定。先校验 `isinstance(port, OrderIngestionPort)` 且 `callable(getattr(port, "ingest", None))`（不满足返回 `failed/INVALID_INGESTION_INPUT` 且不调用 `port`）；再按 §2.1 校验 `context`/`orders`，校验顺序固定为：容器/类型与空批次 → 数量 >500 → 逐订单字段 → 重复 `external_id` → provenance/上下文一致性 → 序列化字节数 >2 MiB → 构造请求并计算摘要。失败映射：

| 触发 | 结果 `error_code` |
| --- | --- |
| `port` 不满足协议、`context`/`orders` 非精确类型、`orders` 为空、订单字段或 provenance 不合法 | `INVALID_INGESTION_INPUT` |
| 订单数 >500 或记录数组编码后 >2 MiB | `BATCH_TOO_LARGE` |
| 批次内 `external_id` 重复 | `DUPLICATE_EXTERNAL_ID` |

上述失败均不调用 `port.ingest`，无任何数据库副作用。通过后调用 `port.ingest(request)` 并原样返回其结果（不捕获未预期异常）。

### 2.2 摘要算法（独立可复算）

- `records = [order.to_dict() for order in orders]`（保持给定顺序，使用领域 `CanonicalOrder.to_dict()` 的精确字段与格式）。
- `payload = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")`。
- `content_sha256 = hashlib.sha256(payload).hexdigest()`。
- `request_object = {"entity": "order", "scope": "order_ingestion", "context": {"tenant_id": str(context.tenant_id), "account_id": str(context.account_id), "platform": context.platform, "shop_external_id": context.shop_external_id, "job_id": str(context.job_id), "attempt_id": str(context.attempt_id), "batch_id": context.batch_id, "observed_at": <§2.1 UTC Z 格式>}, "content_sha256": content_sha256}`；`request_payload = json.dumps(request_object, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")`；`request_sha256 = hashlib.sha256(request_payload).hexdigest()`。
- `idempotency_key` 不进入 `request_sha256`（用于绑定同一请求的多个 key 重放与冲突判定）。

### 2.3 `shadow_rpa.control.mysql_store`

`__all__` 精确且顺序固定为：`MySqlConnectionConfig`、`MigrationStatus`、`MigrationError`、`apply_migrations`、`MySqlIngestionStore`。

- **`MySqlConnectionConfig`**：冻结 dataclass slots kw_only：`host`（原生 str 1..255）、`port`（原生 int 1..65535）、`user`（原生 str 1..128）、`password`（原生 str，允许空字符串，`repr=False`）、`database`（原生 str 1..64）、`connect_timeout_ms`（原生 int 100..60000，默认 `5000`）。类型不符抛 `TypeError`，越界抛 `ValueError`；`repr` 不显示密码。
- **`MigrationStatus`**：冻结 dataclass slots kw_only：`applied_versions`（原生 tuple，元素原生 int 递增）、`current_version`（原生 int ≥0）；`to_dict()` 精确 2 键：`{"applied_versions": [<int>...], "current_version": <int>}`（`applied_versions` 为原生 `list`，元素为原生 `int`）；`repr`/`str` 仅含这两个字段。
- **`MigrationError`**：`Exception` 子类，构造 `MigrationError(code, message)`，提供只读 `code` 属性与 `str(exc)==message`；`code` 为 `MIGRATION_FAILED`、`MIGRATION_CHECKSUM_MISMATCH`、`MIGRATION_NEWER_THAN_CODE` 之一（构造时校验，非法抛 `ValueError`）；消息为固定/脱敏文本，不得包含密码、DSN、SQL、底层驱动异常原文或订单原始值；不定义 `to_dict()`。
- **`apply_migrations(config) -> MigrationStatus`**：仅接受精确 `MySqlConnectionConfig`（否则 `TypeError`）。连接失败、查询或 DDL 失败统一抛 `MigrationError("MIGRATION_FAILED", ...)`（消息不含密码/DSN）；版本校验失败抛对应 `MigrationError` 码。行为见 §3。
- **`MySqlIngestionStore`**：构造仅接受精确 `MySqlConnectionConfig`（否则 `TypeError`）；除 `ingest` 外无其他公开属性/方法（内部可持有配置，但 `repr` 不显示密码/DSN）。`ingest(request)` 仅接受精确 `OrderIngestionRequest`（否则返回 `failed/INVALID_INGESTION_INPUT`，不连接数据库）。每次调用独立新建数据库连接（不共享长连接），实现 §3 事务语义。
- **驱动依赖与懒加载**（r4 补充，见 [ADR-0051](0051-m1-mysql-environment-and-dependency-decision.md)）：MySQL 驱动属于可选 Poetry `control` 依赖组；`mysql_store` 与 `migrations` 不得在模块导入时导入驱动，模块导入与纯值合同测试须在未安装驱动的主机/checks 镜像中可用。驱动缺失时 `apply_migrations` 抛 `MigrationError("MIGRATION_FAILED", ...)`、`ingest` 返回 `INGESTION_STORAGE_FAILED`（不泄露底层异常文本）。

### 2.4 固定错误码

摄取结果 `error_code` 仅允许：`INVALID_INGESTION_INPUT`、`BATCH_TOO_LARGE`、`DUPLICATE_EXTERNAL_ID`、`IDEMPOTENCY_CONFLICT`、`BATCH_CONFLICT`、`DATA_VERSION_CONFLICT`、`RECEIPT_BUDGET_EXCEEDED`、`INGESTION_STATE_INCONSISTENT`、`INGESTION_STORAGE_FAILED`、`INGESTION_COMMIT_UNKNOWN`。`reason_code` 不设字段；所有失败结果 `receipt=None`、`created_new_receipt=False`。错误消息/`repr` 不回显订单原始字段、SQL、密码、DSN 或异常文本。

### 2.5 摄取优先级与事务内判定顺序

单个事务内固定顺序（语义错误均回滚，零持久写入）：

1. 请求精确类型/字段校验（§2.1）；不合法返回 `INVALID_INGESTION_INPUT`，不连接数据库。
2. 连接、设置会话 `time_zone='+00:00'`、`transaction_isolation='READ-COMMITTED'`、`innodb_lock_wait_timeout=10`、`autocommit=0`；开始事务。
3. 锁定并核验 attempt 预算行（§3 `ingestion_attempt_budget`）：执行 `INSERT INTO ingestion_attempt_budget (tenant_id, attempt_id, receipt_count, updated_at) VALUES (%s, %s, 0, UTC_TIMESTAMP(6)) ON DUPLICATE KEY UPDATE receipt_count = receipt_count`（已存在时不改动任何列，含 `updated_at`），随后 `SELECT ... FOR UPDATE`；核验 `receipt_count <= 1000` 且等于该 `(tenant_id, attempt_id)` 的 `ingestion_receipt` 实际行数；不一致返回 `INGESTION_STATE_INCONSISTENT`。
4. 按 `(tenant_id, scope='order_ingestion', idempotency_key)` 查 `ingestion_idempotency`（存在则 `FOR UPDATE`）：
   - 存在且 `request_sha256` 等于请求值：按 `receipt_id` 读取原 `ingestion_receipt`；缺失返回 `INGESTION_STATE_INCONSISTENT`；存在则结束事务（不写入任何行）并返回 `succeeded`、原 receipt、`created_new_receipt=False`。
   - 存在且摘要不同：返回 `IDEMPOTENCY_CONFLICT`。
5. 按 `(tenant_id, attempt_id, batch_id)` 查 `ingestion_receipt`（`FOR UPDATE`）：
   - 存在且 `entity=="order"`、`request_sha256` 等于请求值：读取原 receipt；为当前新 key 插入一行 `ingestion_idempotency`（指向原 receipt，`request_sha256` 同值）并提交；返回 `succeeded`、原 receipt、`created_new_receipt=False`；不新增 receipt/预算/audit/outbox/订单写入。
   - 存在但实体/摘要/归属任一不同：返回 `BATCH_CONFLICT`。
6. 仅对真正新 batch：若 `receipt_count >= 1000` 返回 `RECEIPT_BUDGET_EXCEEDED`。
7. 按 `external_id` 升序加载并锁定已存在订单行（`SELECT ... FOR UPDATE`），逐行判定（排序保证锁序稳定）：
   - 不存在：插入新行，`inserted_count + 1`。
   - 已存在且 `platform`/`shop_external_id` 与上下文不同：整批回滚返回 `DATA_VERSION_CONFLICT`。
   - 已存在且来单 `source_updated_at` 更晚：更新全部业务字段与 `provenance`，`updated_count + 1`。
   - 已存在且 `source_updated_at` 相等：业务字段（`status`、`total_amount`、`currency`、`source_created_at`、`source_created_at_raw`、`source_updated_at_raw`、`source_timezone`）全部相等时仅更新 `provenance`，`unchanged_count + 1`；任一业务字段不同则整批回滚返回 `DATA_VERSION_CONFLICT`。
   - 已存在且来单 `source_updated_at` 更早：不覆盖业务字段，仅更新 `provenance`，`unchanged_count + 1`。
   - 所有被接受的行（含 inserted/updated/unchanged）的 `provenance` 更新为本次观测来源，`updated_at=UTC_TIMESTAMP(6)`；`provenance` 不参与同版本同内容比较。
8. 插入一份新 `ingestion_receipt`（`receipt_id` 为新 UUIDv4 小写字符串，`confirmed_at=UTC_TIMESTAMP(6)`，计数满足 `accepted_count=inserted+updated+unchanged`、`rejected_count=0`）；插入当前 key 的 `ingestion_idempotency` 行；预算 `receipt_count = receipt_count + 1`、`updated_at = UTC_TIMESTAMP(6)`；插入 1 行 `audit_event` 与 1 行 `outbox_event`。
9. 提交。提交成功返回 `succeeded`、新 receipt、`created_new_receipt=True`。

事务与故障映射：

- 连接或开始事务阶段失败（未发出 `commit()`）：返回 `INGESTION_STORAGE_FAILED`，不返回 `INGESTION_COMMIT_UNKNOWN`。
- 步骤 3–8 任一语句失败：尝试回滚；回滚成功时语义冲突类按上述码返回，其他数据库异常返回 `INGESTION_STORAGE_FAILED`；回滚失败或结果不可确认返回 `INGESTION_COMMIT_UNKNOWN`。回滚后所有表零写入（步骤 3 的 `INSERT ... ON DUPLICATE KEY` 行若原先不存在也随回滚消失）。
- `commit()` 抛异常（含 1213）或连接在提交阶段断开：不重试、不重放，返回 `INGESTION_COMMIT_UNKNOWN`；调用方须以原 key/batch 查询或重放，不能假设已提交或未提交。
- 仅对步骤 2–8（`commit()` 发出前）的 MySQL 死锁（错误码 1213）允许最多 1 次整事务重试（回滚后重新开始步骤 2）；第二次仍死锁返回 `INGESTION_STORAGE_FAILED`。其他错误与 `commit()` 阶段异常不重试。
- 锁等待超时按 `INGESTION_STORAGE_FAILED` 处理（会话 `innodb_lock_wait_timeout` 固定为 10 秒；r4 勘误：r3 误写为元数据锁变量 `lock_wait_timeout`，ADR-0051 环境实测确认 InnoDB 行锁等待由 `innodb_lock_wait_timeout` 控制并返回 1205）；本切片不承诺高并发吞吐或生产超时值。

## 3. 数据表、约束与迁移

全部表使用 InnoDB、`utf8mb4`；标识/键/枚举/哈希/原始字符串列使用 `COLLATE utf8mb4_bin`（区分大小写）；时间列 `DATETIME(6)` 存 UTC；金额 `DECIMAL(20,4)`；UUID 以 `CHAR(36)` 小写带连字符存储（本切片采用可读存储，不声称 BINARY(16) 优化）。迁移定义随包发布在 `shadow_rpa.control.migrations`（非公开模块），当前仅 v1。

**`schema_migration`**：`version INT NOT NULL PRIMARY KEY`、`name VARCHAR(128) NOT NULL`、`checksum CHAR(64) NOT NULL`、`applied_at DATETIME(6) NOT NULL`。

**`ingestion_attempt_budget`**：`tenant_id CHAR(36) NOT NULL`、`attempt_id CHAR(36) NOT NULL`、`receipt_count INT NOT NULL`（CHECK 0..1000）、`updated_at DATETIME(6) NOT NULL`；PRIMARY KEY `(tenant_id, attempt_id)`。

**`ingestion_receipt`**：`receipt_id CHAR(36) NOT NULL PRIMARY KEY`、`tenant_id CHAR(36) NOT NULL`、`account_id CHAR(36) NOT NULL`、`platform VARCHAR(64) NOT NULL`、`shop_external_id VARCHAR(256) NOT NULL`、`job_id CHAR(36) NOT NULL`、`attempt_id CHAR(36) NOT NULL`、`batch_id VARCHAR(128) NOT NULL`、`entity VARCHAR(16) NOT NULL`（CHECK `='order'`）、`content_sha256 CHAR(64) NOT NULL`、`request_sha256 CHAR(64) NOT NULL`、`inserted_count INT NOT NULL`、`updated_count INT NOT NULL`、`unchanged_count INT NOT NULL`、`accepted_count INT NOT NULL`、`rejected_count INT NOT NULL DEFAULT 0`（CHECK `=0`）、`confirmed_at DATETIME(6) NOT NULL`；CHECK `accepted_count = inserted_count + updated_count + unchanged_count` 且各计数 ≥0；UNIQUE `(tenant_id, attempt_id, batch_id)`。

**`ingestion_idempotency`**：`tenant_id CHAR(36) NOT NULL`、`scope VARCHAR(32) NOT NULL`（CHECK `='order_ingestion'`）、`idempotency_key VARCHAR(128) NOT NULL`、`request_sha256 CHAR(64) NOT NULL`、`receipt_id CHAR(36) NOT NULL`、`created_at DATETIME(6) NOT NULL`；PRIMARY KEY `(tenant_id, scope, idempotency_key)`；FOREIGN KEY `receipt_id` REFERENCES `ingestion_receipt(receipt_id)`。

**`order_record`**：`tenant_id CHAR(36) NOT NULL`、`account_id CHAR(36) NOT NULL`、`external_id VARCHAR(256) NOT NULL`、`platform VARCHAR(64) NOT NULL`、`shop_external_id VARCHAR(256) NOT NULL`、`status VARCHAR(64) NOT NULL`、`total_amount DECIMAL(20,4) NOT NULL`（CHECK ≥0）、`currency CHAR(3) NOT NULL`、`source_created_at DATETIME(6) NOT NULL`、`source_created_at_raw VARCHAR(128) NOT NULL`、`source_updated_at DATETIME(6) NOT NULL`、`source_updated_at_raw VARCHAR(128) NOT NULL`、`source_timezone VARCHAR(64) NOT NULL`、`provenance JSON NOT NULL`、`updated_at DATETIME(6) NOT NULL`；PRIMARY KEY `(tenant_id, account_id, external_id)`；`provenance` 存最近观测来源的完整 JSON 对象（含 `fixture_id`/`case_id` 若提供）；`updated_at` 由数据库 `UTC_TIMESTAMP(6)` 写入。

**`audit_event`**：`audit_id CHAR(36) NOT NULL PRIMARY KEY`、`tenant_id CHAR(36) NOT NULL`、`action VARCHAR(64) NOT NULL`、`target VARCHAR(128) NOT NULL`、`result VARCHAR(32) NOT NULL`、`request_id CHAR(64) NOT NULL`、`created_at DATETIME(6) NOT NULL`、`reason VARCHAR(128) NULL`、`evidence_ref VARCHAR(128) NULL`。仅新 batch 成功提交写 1 行：`audit_id` 新 UUIDv4、`action='ingestion.order_batch.committed'`、`target=receipt_id`、`result='succeeded'`、`request_id=request_sha256`、`created_at=UTC_TIMESTAMP(6)`、`reason=NULL`、`evidence_ref=receipt_id`。

**`outbox_event`**：`event_id CHAR(36) NOT NULL PRIMARY KEY`、`tenant_id CHAR(36) NOT NULL`、`aggregate_id VARCHAR(128) NOT NULL`、`event_type VARCHAR(64) NOT NULL`、`event_version INT NOT NULL DEFAULT 1`、`payload JSON NOT NULL`、`attempts INT NOT NULL DEFAULT 0`、`next_attempt_at DATETIME(6) NOT NULL`、`published_at DATETIME(6) NULL`、`created_at DATETIME(6) NOT NULL`。仅新 batch 成功提交写 1 行：`event_id` 新 UUIDv4，`aggregate_id=receipt_id`，`event_type='ingestion.order_batch.committed'`，`event_version=1`，`payload` JSON 精确键 `receipt_id`、`batch_id`、`entity`、`inserted_count`、`updated_count`、`unchanged_count`、`accepted_count`、`tenant_id`、`attempt_id`；`attempts=0`，`created_at=UTC_TIMESTAMP(6)`，`next_attempt_at=created_at`，`published_at=NULL`。

除显式 `NULL` 列外，所有列（含主键列）均显式 `NOT NULL`；CHECK 与 UNIQUE 不允许通过 NULL 绕过。

**迁移行为**：

- `apply_migrations(config)` 连接后先创建 `schema_migration`（若不存在），读取已应用版本：若存在版本号大于代码已知最高版本返回 `MIGRATION_NEWER_THAN_CODE`；若已知版本行的 `checksum` 与代码定义不符返回 `MIGRATION_CHECKSUM_MISMATCH`；上述失败均不做任何 DDL/数据修改。
- 按版本升序应用缺失迁移：逐条执行该迁移语句（v1 全部使用 `CREATE TABLE IF NOT EXISTS`），全部成功后插入对应 `schema_migration` 行（`checksum` 按下方公式计算，`applied_at=UTC_TIMESTAMP(6)`）；返回 `MigrationStatus(applied_versions=本次应用版本元组, current_version=当前最高版本)`。重复调用幂等：`applied_versions=()`，`current_version` 不变。
- 迁移校验和公式：对 `json.dumps({"version": <int>, "name": <str>, "statements": [<按执行顺序的精确 SQL 字符串>]}, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")` 计算 SHA-256 小写十六进制。v1 的 `name` 固定为 `"v1_order_ingestion_schema"`，`statements` 固定为按序创建 6 张业务表（`ingestion_attempt_budget`、`ingestion_receipt`、`ingestion_idempotency`、`order_record`、`audit_event`、`outbox_event`）的 `CREATE TABLE IF NOT EXISTS` 语句；`schema_migration` 由 `apply_migrations` 引导创建，不计入 v1 `statements`。修改 v1 语句必须提升迁移版本或修订本 ADR；测试计划不固定 v1 校验和字面量，改以两空库稳定性与篡改检测验证。
- MySQL DDL 隐式提交：若迁移中途失败，返回 `MigrationError("MIGRATION_FAILED", ...)`，已执行 DDL 可能保留；重跑因 `IF NOT EXISTS` 安全，且版本行仅在完整成功后写入；本切片不声称多语句迁移原子回滚。
- 迁移失败/校验失败不得删除既有表或历史版本行。

## 4. 检查点与恢复边界

- 本切片的“摄取检查点”由同一事务提交的 `ingestion_receipt`、`ingestion_idempotency` 与 `ingestion_attempt_budget` 组成：提交后重启/重连可据此重放原 key、复用同 batch 或判断预算；未提交事务在连接断开/服务重启后由 MySQL 回滚，不留下业务行或 receipt。
- 每次 `ingest` 独立连接；连接丢失不等于提交失败或成功：`commit()` 阶段异常映射 `INGESTION_COMMIT_UNKNOWN`；调用方以原 key/batch 重放核对，不能换 key 重做。
- **不在本切片范围**：事件水位/step/attempt/fencing 绑定的跨请求检查点、complete 成功证据、跨步骤自动续跑、真实崩溃注入下的 commit-unknown 自动化测试（见测试计划 `not_run`）。真实 MySQL 重启后的已提交持久性需在环境证据中实测。

## 5. 边界与依赖约束

- `shadow_rpa.control.ingestion` 仅可导入标准库与 `shadow_rpa.domain.*`；不得导入 `pymysql`、`shadow_rpa.control.mysql_store`、`shadow_rpa.control.migrations`、浏览器/采集/CLI/执行模块。
- `shadow_rpa.control.mysql_store` 可导入标准库、`shadow_rpa.control.ingestion`、`shadow_rpa.control.migrations` 与锁定的 MySQL 驱动；不得导入浏览器/采集/CLI/执行模块，不得读取环境变量中的 DSN/密码。
- `shadow_rpa.control.migrations` 仅可导入标准库与锁定的 MySQL 驱动（如需）；不得导入浏览器/采集/CLI/执行/工作流、`shadow_rpa.control.ingestion` 或 `shadow_rpa.control.mysql_store`，不得读取环境变量中的 DSN/密码。
- `shadow_rpa.browser.*`、`shadow_rpa.collection.*`、`shadow_rpa.domain.*`、`shadow_rpa.execution.*`、`shadow_rpa.workflow.*` 不得导入 `shadow_rpa.control.*`、MySQL 驱动或任何数据库连接；采集执行器不持有数据库凭据。后续 CLI 作为组合根读取配置并只把 `OrderIngestionPort` 传入摄取函数，不把凭据交给采集器。
- 不得使用 `eval`/`exec`/`subprocess`/`os.system`/SQL 字符串拼接；所有 SQL 使用参数化占位符（表名/固定 SQL 除外）。错误/`repr`/`to_dict` 不输出密码、DSN、原始订单值或异常文本。

## 6. 测试与就绪门禁

1. **规格先于实现**：本 ADR 与测试计划先经独立规格审查 0 阻断后冻结；随后完成 [ADR-0051](0051-m1-mysql-environment-and-dependency-decision.md)（MySQL 8.4 隔离环境实测与驱动依赖决策）并取得环境 Ready。
2. **Red**：先新增 `tests/unit/test_order_ingestion_contract.py` 与 `tests/integration/test_mysql_business_idempotency.py`；目标模块缺失时在真实 MySQL 环境与主机观察由缺失目标模块导致的 Red（缺驱动/缺数据库/权限错误不算业务 Red）。
3. **Green**：实现后在真实 MySQL 8.4.13 隔离容器环境运行集成测试（含迁移、事务、幂等、预算、并发、重启持久性证据）；主机运行 `tests/unit`、`tests/spec`、`tools/check_m0.py`、`poetry check --lock`、`git diff --check`；新增 `src` 后按既有 successor 模式维护受保护输入：2 个读取 JSON 证据清单的规格测试新增 successor JSON 清单并更新引用，历史 JSON 清单文件与历史证据原字节保留；4 个内嵌 `PROTECTED_INPUTS` 的规格测试按既有做法原位增补条目（含同步其硬编码长度断言）；不改写历史证据文件。
4. **独立复核**：实现 Green 后由独立审查角色复核，0 阻断才接受实现 Green。完整业务 AC/trace 不因此升级；CLI 端到端与退出码留给下一子切片 3b。

## 7. 未运行与不宣称项

- 不实现 CLI 入口、退出码、结构化输出、凭据组合与真实浏览器→MySQL 端到端；不实现 HTTP/FastAPI、认证/租户上下文、执行租约/fencing/stop/incident/step/事件/complete、receipt 与 persist 可信来源、products、后台对账。
- 不宣称完整 AC-EXEC-002-01、AC-DATA-001-01、AC-CLI-001-01、AC-DATA-002-01 通过；不宣称生产 MySQL 配置、备份恢复、容量或 M1 完整通过。
- 真实 `commit()` 阶段断线/进程崩溃的 `INGESTION_COMMIT_UNKNOWN` 自动化触发与核对流程标 `not_run`（无故障注入接缝，不通过修改私有状态伪造）；MySQL 服务重启后的已提交数据持久性以隔离容器实测证据为准。
