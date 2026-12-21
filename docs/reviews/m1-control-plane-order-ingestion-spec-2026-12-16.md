# 独立规格审查：M1 控制面订单摄取端口与 MySQL 持久化合同与测试计划（r1，2026-12-16）

审查角色：独立规格审查角色（与开发/主代理分离）。本轮只读审查，未编写或执行任何实现/测试代码，未读取 `.legacy/pre-rebuild/`，未安装依赖、创建基础设施、提交、发布或发送消息；未修改任何源码或文档，仅写入本报告文件。

## 1. 审查对象与关键输入哈希

以下 SHA-256 于 2026-12-16 以只读 `shasum -a 256` 计算，两份审查对象均与任务给定预期哈希一致：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0050-m1-control-plane-order-ingestion-contract.md`（草案 r1，审查对象） | `e88c4cd49a83513bba4f025aadf6311f40238e18b9becdad938fdb2233553fc1` |
| `docs/test-plans/m1-control-plane-order-ingestion-v1.md`（草案 r1，审查对象） | `e1f5e9ef7184dc76ed46b4889559d4f1cbdc0a0f4106b28a45cc3f56ece74004` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `docs/adr/0002-storage-and-delivery.md` | `80ee333e162267add2e1a125c15937fbdf506ec9fb8a349cc2dae7584f5b5e15` |
| `docs/adr/0003-python-and-dependencies.md` | `2df30ff134ab3b03e149909143ba6d3a27368b5c3caa04c323567680f0978585` |
| `docs/adr/0026-attempt-receipt-budget.md` | `d6903eda4eddafb07b82c4d7a9ff57eb6d8316fb97ddcc42da72a1504bd79f42` |
| `docs/adr/0027-receipt-persist-provenance.md` | `c6b38c97a539596c235386206dea3915d9147ee799bcf5bb79c651aa751203d2` |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `33cfedc621b301ad42e63965a195ef38aa9c7f805551f4924f95d196c397cfe0` |
| `docs/adr/0049-m1-bounded-order-collection-contract.md`（r3） | `61a4eb13805aa79e2a6b7bf1e358d1b1b8c7d0c47c06bcba761cb99db6aab55e` |
| `src/shadow_rpa/domain/orders.py` | `4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13` |
| `src/shadow_rpa/domain/common.py` | `5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de` |
| `src/shadow_rpa/collection/bounded.py` | `062f55d4a9bb0b6d133fb489763f30df4f3d7aaa6f716a0d3a4ba8e00bc4bcb9` |
| `docs/contracts/openapi.json` | `1a8e0ae70183d4c75be7746965750407b660238ec30bc80c3913479287b05e6f` |
| `pyproject.toml` | `9ac4ed3db229e30e6b6b5e602fb0f445c64637b4835d917968a04e95891f9c80` |
| `Dockerfile` | `08ab2d15dcba4d1b517bc5e27d8626f195675ac275af6cf454df9a379c4b755a` |
| `tools/check_m0.py` | `bd1b2aea94ecb0b4788c5dc1bf01182306486cb7f6b3c2ad9e6a7b5f2352cb5f` |
| `docs/03-architecture.md` | `a98c5c06beb8ae07ee4147e1a499873abbbe39cb22fbcbde2f2e8efd61cf2035` |
| `docs/04-domain-and-data.md` | `d40386b2e4a3b5de8562527234de07afa580c169c923e465247e4e51a2efe119` |
| `docs/07-test-and-acceptance.md` | `ed055dc42accd4e0d1dfd3a91a959be67fd45e9ec45df85d859fe8560d30e012` |

- `ADR-0051` 当前不存在；两份文档均以纯文本“ADR-0051（待创建）”引用，未写成已存在链接，无虚假链接。
- `tools/check_m0.py` 只读执行通过：`SUMMARY ok=329 warnings=1 failures=0`（唯一 WARN 为 34 个 planned 测试路径尚未创建，符合 Red 前状态）。
- `src/shadow_rpa/control` 尚不存在，符合 Red 前状态。

## 2. 逐项核对结果

### 2.1 文档内部一致性与相互一致性

- **公开 API 表面**：ADR-0050 §2.1 `:19-28` 与测试计划 U01 `:25` 的 `shadow_rpa.control.ingestion.__all__` 顺序一致（6 名称）；ADR §2.3 `:97` 与 U01 的 `shadow_rpa.control.mysql_store.__all__` 顺序一致（5 名称）；`control/__init__.py` 为空、`migrations` 非公开、不导出包根，二者一致。
- **错误码集合**：ADR §2.4 `:107` 的 10 个错误码（`INVALID_INGESTION_INPUT`、`BATCH_TOO_LARGE`、`DUPLICATE_EXTERNAL_ID`、`IDEMPOTENCY_CONFLICT`、`BATCH_CONFLICT`、`DATA_VERSION_CONFLICT`、`RECEIPT_BUDGET_EXCEEDED`、`INGESTION_STATE_INCONSISTENT`、`INGESTION_STORAGE_FAILED`、`INGESTION_COMMIT_UNKNOWN`）在测试计划 U05 `:29`、U06 `:30`、M03–M20 的引用中无额外码、无遗漏。
- **`ingest_order_batch` 校验顺序与映射**：ADR `:77-85` 的顺序（port → 容器/类型/空批 → >500 → 逐订单字段 → 重复 `external_id` → provenance/上下文一致性 → >2 MiB → 构造请求并计算摘要）与 U06 `:30` 的优先级断言一致（501 条即使字段非法仍 `BATCH_TOO_LARGE`；重复 `external_id` 即使 provenance 不一致仍 `DUPLICATE_EXTERNAL_ID`）；失败均不调用 `port.ingest`，未预期异常原样传播，与 U06 一致。ADR `:75`、`:77` 两处把校验章节误写为 §2.2（实际规则在 §2.1，§2.2 是摘要算法），属编辑性引用错误（见 N-01）。
- **摘要算法与固定向量（独立复算）**：直接读取 fixture `baseline.orders[].expected` 三单（`SYN-O-001` paid 12.3000、`SYN-O-002` pending 0.0000、`SYN-O-003` shipped 45.6700）按 ADR §2.2 `:89-93` 规则独立复算：
  - `records` JSON UTF-8 `payload` 字节数 `2163`；
  - `content_sha256 = 492430528bf779ce8c02027621f89bad043c330805a2fbc02a723c8e26e55806`；
  - `request_object` 编码后 `468` 字节，`request_sha256 = 2d5f1feeadcb4fa50aca26f6a9a11fc98e67cac92c724f72ec868277ce010657`。
  三项均与测试计划 §1 `:9-11` 常量完全一致。调换订单顺序后复算得到 `content_sha256 = 30e671b57c307962ae6c27675a4a4239c66830b476819363c8a4ab5ab8409fe9`、`request_sha256 = e9f053596e6159c80d0702cb0a74173859f9ca7678f01bd8df78e040a126aefb`，证明顺序敏感；`idempotency_key` 不在 `request_object` 中，与“修改 key 不改变 `request_sha256`”一致。`CanonicalOrder.to_dict()`（`domain/orders.py:49-63`）的字段、`total_amount` 四位小数格式、`_format_utc` 微秒规则与 ADR 引用一致。
- **公开类型字段校验**：`IngestionContext`、`OrderIngestionRequest`、`IngestionReceipt`、`IngestionResult`、`OrderIngestionPort`、`MySqlConnectionConfig`、`MigrationStatus`、`MigrationError` 的字段、类型/取值异常分工在 ADR 与 U02–U07 总体一致；但存在 ADR `:57`“四个 raw 字符串”与实际领域字段不符（B-03）、U07 对 `password` 非 `str` 同时断言 `TypeError`/`ValueError`（B-04）、M19 要求 ADR 未定义的 `MigrationError.to_dict()`（B-02）三处直接矛盾。
- **密封 `IngestionResult` 与测试取得方式**：ADR `:64-73` 与既有 `CollectionResult` 密封模式（`collection/bounded.py` 的元类/`__slots__`/`object.__new__`/`object.__setattr__`/禁用 `copy`/`deepcopy`/`__replace__`/pickle/属性写删抛 `AttributeError`）一致。测试计划 §1 `:16` 规定失败结果只经 `ingest_order_batch` 公开校验失败路径获得、假 port 不构造结果且被调用即抛哨兵，U05/U06 可执行，未通过修改私有状态伪造。
- **事务步骤 1–9 与故障映射**：ADR §2.5 `:111-139` 的顺序（步骤 3 预算行确保/锁定/核验 → 步骤 4 原 key 查询/重放/冲突 → 步骤 5 batch 复用/冲突 → 步骤 6 预算上限 → 步骤 7 按 `external_id` 升序锁订单并判定 inserted/updated/unchanged/冲突 → 步骤 8 新 receipt/幂等/预算 +1/audit 1 行/outbox 1 行 → 步骤 9 提交）与 ADR-0026 `:53` 的优先级（原 key 已提交确定响应 → 同 batch 复用/冲突 → 真正新 batch 检查预算）以及 `:43`（U=1000 仍允许同 batch 新 key 复用）一致。M03–M16、M18–M20 的期望与步骤语义逐项吻合（M04 同 key 重放零写入；M05 `IDEMPOTENCY_CONFLICT`；M06 仅新增幂等行；M07 `BATCH_CONFLICT`；M08 跨 tenant/跨 account 隔离与共享预算；M09–M13 版本/跨店判定；M14 999/1000 边界与满额复用；M15 预算不一致；M16 并发同 batch 与最后槽位；M18 连接失败 `INGESTION_STORAGE_FAILED`；M20 重启持久性）。M17 存在场景自相矛盾（B-01）。commit-unknown 与 1213 单次重试语义与 ADR `:135-139`、`not_run` `:70/:72` 基本一致，但 commit 阶段 1213 与“commit 抛异常一律 `INGESTION_COMMIT_UNKNOWN`”的边界未明确（N-08）。
- **表结构、约束与迁移**：ADR §3 `:143-164` 的 7 张表（`schema_migration`、`ingestion_attempt_budget`、`ingestion_receipt`、`ingestion_idempotency`、`order_record`、`audit_event`、`outbox_event`）、InnoDB/`utf8mb4`、`utf8mb4_bin`、`DECIMAL(20,4)`、`DATETIME(6)`、`CHAR(36)` UUID、`JSON`、主键/唯一键/外键/CHECK 与 M01 `:38`、M02 `:39` 一致；`ingestion_idempotency` 指向 `ingestion_receipt` 的外键使“幂等行指向缺失回执”不可达、`entity` CHECK 与公开 API 使 `entity != "order"` 不可达、`receipt_count` CHECK 使 >1000 不可写入，测试计划 `:52/:71` 的 `not_run` 说明准确。但除显式标注外多数非空列未写 `NOT NULL`，MySQL 的 CHECK 对 NULL 判定为 UNKNOWN 而通过、UNIQUE 也允许多个 NULL，存在绕过约束的缺口（R-01）。迁移行为（先建 `schema_migration`、更高版本 `MIGRATION_NEWER_THAN_CODE`、校验和不符 `MIGRATION_CHECKSUM_MISMATCH`、逐条 `CREATE TABLE IF NOT EXISTS`、成功后写版本行、DDL 隐式提交不声称原子回滚）与 M01、§4 `:71` 一致；但 checksum 的具体计算输入未冻结且 M01 无固定 v1 校验和向量（N-03）。
- **边界与依赖**：ADR §5 `:174-177` 与 U08 `:32` 的 AST 检查一致（`ingestion` 仅标准库与 `shadow_rpa.domain.*`；`mysql_store` 可导入 `ingestion`/`migrations`/驱动且不读环境变量；浏览器/采集/领域/执行/工作流不得导入 `control` 或驱动；禁止 `eval`/`exec`/`subprocess`/`os.system`/SQL 字符串拼接）。ADR-0003 `:24` 将 MySQL 驱动列为 control 组候选并注明“驱动选择经 ADR 补充”，ADR-0050 将驱动与 MySQL 8.4 实测留给待创建的 ADR-0051，未与既有约束冲突。`migrations` 非公开模块的允许导入范围未在 §5 单列（N-07）。
- **与 OpenAPI/fixture/受保护输入一致性**：OpenAPI `RecordsRequest.batch_id`/`Receipt.batch_id` 为 `Uuid`，而本切片使用 fixture `SYN-BATCH-001`；ADR `:40` 已明确本切片不声称 HTTP 合同通过，不构成冲突。fixture `expected` 三单与 `identity` 字段、`provenance` 键集合（含 `fixture_id`/`case_id`/`page`）与 ADR `:58`、测试计划 §1 `:7` 一致；M08 `:45` 使用的 `55555555…`/`66666666…` 与 fixture `expected_receipts.repeat_run` 的 `job_id`/`attempt_id`（fixture `:148-149`）相同但被用作新 tenant/新 account，属易混淆而非语义冲突（N-05）。受保护输入守卫共 7 个文件属实，但仅前 2 个（`test_attempt_receipt_budget_spec.py`、`test_durable_rejection_handoff_spec.py`）读取 v7 JSON 清单（63 条哈希/26 个 `exact_src_files`），其余 4 个内嵌 `PROTECTED_INPUTS` 并断言精确 `src` 集合，第 7 个 `test_terminal_attempt_confirmation_spec.py` 仅哈希 17 个路径且无 `src` 集合断言；测试计划 §3.4 `:64` 的“前 6 个按既有 successor 模式新增清单（v8）”表述与现状部分不符（R-02）。

### 2.2 测试计划可执行性与覆盖

- **U01–U08**：除 U07 `password` 非 `str` 矛盾（B-04）外均可执行。U03 的 `>2 MiB` 场景可达：按 ADR 合法约束构造 500 条订单（长文本字段用 3 字节 UTF-8 字符，`external_id` 唯一，`source_timezone` 使用合法 IANA 名 `America/Argentina/ComodRivadavia`，`provenance` 含最大长度 `platform`/`shop_external_id`/`batch_id`/`fixture_id`/`case_id`）实测 `payload = 2,220,501` 字节，超过 `2,097,152` 上限 `123,349` 字节；但 U03 `:27` 所写“各字段使用 3 字节 UTF-8 字符”不严谨（`currency`/`total_amount`/时间/`source_timezone` 受格式或 `ZoneInfo` 约束不能使用 3 字节字符，且省略可选 `fixture_id`/`case_id` 时约 1.76 MB 不会越界），建议在测试计划中写明构造要点（N-04）。
- **M01–M20**：M01–M16、M18–M20 可执行且期望来源独立于实现（fixture/显式变异/直接 SQL 预置/不变量断言）；M17 场景矛盾不可按原文执行（B-01）；M19 对 `MigrationError` 断言不存在的 `to_dict()`（B-02）。M14 直接 SQL 预置 999 条合法回执与预算行在表结构下可行；M16 并发按固定轮次断言最终不变量、允许实现内部 1213 重试且不掩盖失败，口径合理。
- **`not_run` 声明**：`INGESTION_COMMIT_UNKNOWN` 自动化故障注入、幂等行指向缺失回执、`entity != "order"`、`receipt_count > 1000`、迁移中途 DDL 失败重跑、1213 第二次仍死锁分支的 `not_run` 理由均成立（无公开故障注入接缝或受约束/CHECK 不可达），未通过删约束或改私有状态伪造覆盖；M20 以宿主机编排采集重启证据而非 unittest 内调用 docker，符合只读/不新增基础设施边界。未发现将完整 AC-EXEC-002-01/AC-DATA-001-01/AC-CLI-001-01/AC-DATA-002-01、B11、M1 或生产验收宣称为通过的夸大表述。
- **安全与合规边界**：两份文档未出现读取 `.legacy/pre-rebuild/`、安装未批准依赖、创建基础设施、提交/发布、敏感值回显、SQL 拼接、任意回调或动态执行设计；测试环境变量仅由测试读取并构造 `MySqlConnectionConfig`，实现代码明确禁止读取环境变量/DSN；M19 以 SQL 元字符字段验证参数化与不回显，方向正确。未发现未授权设计。

## 3. 新发现问题分级

### 阻断（冻结前必须修订）

1. **B-01｜测试计划 M17 场景自相矛盾，按原文不可执行**
   - 位置：`docs/test-plans/m1-control-plane-order-ingestion-v1.md:54`（§2.2 M17）；对照 `docs/adr/0050-m1-control-plane-order-ingestion-contract.md:123-125`（§2.5 步骤 7）。
   - 问题：M17 先要求“先成功入库 baseline 三单”，再“提交一个含两条订单的新 batch（`SYN-O-001` 触发 `DATA_VERSION_CONFLICT` 的跨店变体 + 新订单 `SYN-O-004`），使用全新 `(tenant, attempt)` 预算未建 → 返回 `DATA_VERSION_CONFLICT`；断言该新 tenant/attempt 所有表零写入……原 tenant 数据不变”。按 ADR 步骤 7，`DATA_VERSION_CONFLICT` 只在同一 `(tenant_id, account_id, external_id)` 已存在且 `platform`/`shop_external_id` 不同时触发；若使用全新 tenant/account，`order_record` 中不存在 `SYN-O-001`，该订单会被插入、`SYN-O-004` 也会插入，结果应为 `succeeded` 而非 `DATA_VERSION_CONFLICT`。若仅换新 attempt 而同 tenant/account，则“该新 tenant/attempt”和“原 tenant 数据不变”表述也不准确。该测试用于验证步骤 3 新建预算行随回滚消失，是事务零写入的关键断言，必须可执行。
   - 修订建议：改为“原 tenant/account + 全新 `attempt_id`（新 batch/key，该 `(tenant, attempt)` 预算行未建）”，批次包含 `SYN-O-001` 的跨店变体（`shop_external_id="SYN-SHOP-002"`）与 `SYN-O-004`；断言返回 `DATA_VERSION_CONFLICT`，该新 attempt 无 `order_record` 的 `SYN-O-004`、无 receipt/idempotency/audit/outbox，且该新 `(tenant, attempt)` 预算行不存在，baseline 三单及其原 attempt 数据不变。若坚持“全新 tenant”，则需先在该新 tenant/account 下预置一条 `SYN-O-001` 现有订单行再提交冲突变体，并同步调整断言。

2. **B-02｜测试计划 M19 要求 `MigrationError.to_dict()`，但 ADR 未定义该方法**
   - 位置：`docs/test-plans/m1-control-plane-order-ingestion-v1.md:56`（§2.2 M19）；对照 `docs/adr/0050-m1-control-plane-order-ingestion-contract.md:101`（§2.3 `MigrationError`）。
   - 问题：M19 断言“`MigrationError` 的 `repr`/`str`/`to_dict()` 不含订单原始字段值、密码、DSN、SQL 文本或底层异常消息”。ADR §2.3 仅定义 `MigrationError(code, message)` 的只读 `code` 属性与 `str(exc)==message`，未定义 `to_dict()`；按 ADR 正确实现后 M19 会因 `AttributeError` 失败，形成合同与测试的直接矛盾。
   - 修订建议：二选一并保持一致——(a) 将 M19 改为仅断言 `repr`/`str`/`code` 不含敏感值与 SQL/底层异常文本（推荐，保持 `MigrationError` 最小表面）；或 (b) 在 ADR §2.3 明确增加 `MigrationError.to_dict()` 的精确键（如 `code`、`message`）与值约束，并在 U07 增加对应断言。

3. **B-03｜ADR 要求校验“四个 raw 字符串”，但 `CanonicalOrder` 只有两个 raw 字段**
   - 位置：`docs/adr/0050-m1-control-plane-order-ingestion-contract.md:57`（§2.1 `OrderIngestionRequest` 构造校验）；对照 `src/shadow_rpa/domain/orders.py:27-30`、`docs/test-plans/m1-control-plane-order-ingestion-v1.md:27`（U03）。
   - 问题：ADR `:57` 写“四个 raw 字符串为原生 `str` 长度 1..128”。`CanonicalOrder` 的字段中只有 `source_created_at_raw`、`source_updated_at_raw` 两个 `*_raw` 字符串（`external_id`、`status`、`source_timezone` 已在同句分别列出）。该表述会令实现者困惑是否存在未列出的 raw 字段，或误将其他字段纳入同一长度限制；U03 也只笼统写“raw 空/129”。
   - 修订建议：改为“两个 raw 字符串（`source_created_at_raw`、`source_updated_at_raw`）为原生 `str`，长度 1..128”；U03 同步明确仅对这两个字段做空/129 断言。

4. **B-04｜测试计划 U07 将 `password` 非 `str` 同时归入 `TypeError` 与 `ValueError`**
   - 位置：`docs/test-plans/m1-control-plane-order-ingestion-v1.md:31`（§2.1 U07）；对照 `docs/adr/0050-m1-control-plane-order-ingestion-contract.md:99`（§2.3 `MySqlConnectionConfig`）。
   - 问题：U07 先写“host/port/user/password/database/connect_timeout_ms 非原生类型抛 `TypeError`”，随后又把“password 非 str”列入“越界（……）抛 `ValueError`”清单。同一输入不可能同时抛两种异常；ADR `:99` 规定类型不符抛 `TypeError`、越界抛 `ValueError`，`password` 仅允许原生 `str`（含空字符串），无长度越界规则。
   - 修订建议：从 U07 的 `ValueError` 清单移除“password 非 str”，仅在 `TypeError` 断言中保留；如需测试密码长度，应在 ADR 先冻结上限后再补。

### 需修订（冻结前应修订）

1. **R-01｜非空表列缺少显式 `NOT NULL`，MySQL CHECK/UNIQUE 可被 NULL 绕过**
   - 位置：`docs/adr/0050-m1-control-plane-order-ingestion-contract.md:147-157`（§3 表定义）；对照 `docs/test-plans/m1-control-plane-order-ingestion-v1.md:39`（M02）。
   - 问题：除 `schema_migration`、`ingestion_attempt_budget.receipt_count/updated_at`、`ingestion_receipt.receipt_id` 外，表定义未显式标注 `NOT NULL`（主键列由 MySQL 隐式非空，但其余键/枚举/哈希/计数/时间列均可为空）。MySQL 中 CHECK 对 NULL 求值为 UNKNOWN 从而通过，`ingestion_receipt.entity=NULL`、`rejected_count=NULL`、各计数 NULL、`order_record.total_amount=NULL`、`ingestion_idempotency.scope=NULL` 等可绕过 CHECK；`UNIQUE (tenant_id, attempt_id, batch_id)` 与 `PRIMARY KEY (tenant_id, scope, idempotency_key)` 在 NULL 参与时也不能保证唯一性。M02 未覆盖 NULL 插入，按当前 ADR 实现的表可通过现有断言但约束强度不足。
   - 修订建议：为所有必填列显式加 `NOT NULL`（`audit_event.reason`、`evidence_ref` 与 `outbox_event.published_at` 保持显式 `NULL`），并建议 M02 增加对 `entity=NULL`、`rejected_count=NULL`、计数 NULL、`total_amount=NULL`、`scope=NULL` 及含 NULL 的唯一键重复插入被拒绝的直接 SQL 断言。

2. **R-02｜测试计划 §3.4 对 6 个受保护输入守卫的“successor 清单（v8）”描述与现状不符**
   - 位置：`docs/test-plans/m1-control-plane-order-ingestion-v1.md:64`（§3.4）；对照 `tests/spec/test_attempt_receipt_budget_spec.py:236-242`、`tests/spec/test_durable_rejection_handoff_spec.py:233-237`、`tests/spec/test_rejected_batch_stop_spec.py:305-311`、`tests/spec/test_safety_incident_spec.py:258-265`、`tests/spec/test_step_service_linkage_spec.py:243-248`、`tests/spec/test_terminal_attempt_cleanup_spec.py:212-218`。
   - 问题：§3.4 写“前 6 个按既有 successor 模式新增清单（v8）并更新必要引用”。核对现状：仅 `test_attempt_receipt_budget_spec.py` 与 `test_durable_rejection_handoff_spec.py` 读取 v7 JSON 证据清单（`s3-synthetic-row-shared-{budget,handoff}-successor-protected-inputs-v7-2026-12-16.json`，63 条哈希/26 个 `exact_src_files`），可新增 v8 JSON 并更新引用；其余 4 个（rejected_batch_stop、safety_incident、step_service_linkage、terminal_attempt_cleanup）将 `PROTECTED_INPUTS` 内嵌在测试源码中并断言当前 `src` 精确集合等于内嵌清单（且清单已包含最新 `collection/bounded.py` 等），不存在可引用的 v7/v8 JSON 清单。按原文仅新增 v8 JSON 不会使这 4 个测试通过，也无法明确“不改写历史清单”与更新内嵌清单的关系。
   - 修订建议：将 §3.4 拆开说明：前 2 个新增 v8 JSON successor 清单并更新测试内引用；后 4 个明确维护方式（例如为各守卫新增 successor 规格测试文件/内嵌新清单并保留旧测试文件与历史证据，或明确允许原位更新内嵌 `PROTECTED_INPUTS` 且不改写证据文件），并给出各守卫预期新增的 `src/shadow_rpa/control/*` 条目；第 7 个的 17 路径说明可保留。

### 非阻断建议（不影响问题分级结论，但建议冻结修订时一并处理）

1. **N-01｜章节引用笔误**：ADR `:75`“已通过 §2.2 校验”与 `:77`“再按 §2.2 校验 `context`/`orders`”中的 §2.2 应为 §2.1（§2.2 为摘要算法；`:59` 已正确引用 §2.1 校验顺序）。建议统一改为 §2.1。
2. **N-02｜`MySqlIngestionStore` 公开面措辞自相矛盾**：ADR `:103` 写“无其他公开属性/方法”，但同段定义公开 `ingest(request)` 且 `OrderIngestionPort` 要求该方法。建议改为“除 `ingest` 外无其他公开属性/方法（内部可持有配置……）”。
3. **N-03｜迁移 checksum 计算输入未冻结、无固定 v1 向量**：ADR `:162` 只称“迁移定义的 64 位小写十六进制 SHA-256，跨运行稳定”，未规定对哪些字节（如按序 DDL 语句文本以何分隔符连接）求哈希；M01 `:38` 只断言 64 位小写十六进制及篡改后不匹配，未固定 v1 校验和常量。建议冻结计算定义并在测试计划 §1/M01 增加 v1 固定 checksum 常量，防止后续迁移定义微调时校验和语义漂移。
4. **N-04｜U03 的 2 MiB 构造说明不严谨**：测试计划 `:27` 写“500 条合法订单，各字段使用 3 字节 UTF-8 字符……`payload > 2097152` 字节”。`currency` 必须 `^[A-Z]{3}$`、`total_amount` 为 `Decimal`、时间为 UTC `datetime`、`source_timezone` 必须为合法 `ZoneInfo` 名、`job_id`/`attempt_id`/`observed_at` 为固定格式，不能使用 3 字节字符；且只有在长文本字段（含可选 `fixture_id`/`case_id`）取满长度时才越界（实测合法构造 500 条为 `2,220,501` 字节；不含可选字段约 1.76 MB）。建议写明构造约束与“需包含最大长度 `fixture_id`/`case_id` 等”，避免实现者构造出未越界的合法批次而误判测试。
5. **N-05｜M08 UUID 与 fixture `repeat_run` 语义混淆**：M08 `:45` 用 `55555555-5555-4555-8555-555555555555` 作新 tenant、`66666666-6666-4666-8666-666666666666` 作新 account，而 fixture `:148-149` 将这两个 UUID 用作 `expected_receipts.repeat_run` 的 `job_id`/`attempt_id`。虽不违反合同（UUID 任意），建议改用与 fixture 其他身份无关联的常量或在测试计划注明其仅为测试常量，避免误读为复用 fixture repeat_run 身份。
6. **N-06｜`MigrationStatus.to_dict()` 与 `repr`/`str` 精确格式未完全冻结**：ADR `:100` 仅说 `MigrationStatus.to_dict()` 精确 2 键，未说明键名及 `applied_versions` 导出为 tuple 还是 list，U07 `:31` 却断言精确 2 键与值；ADR `:62`/`:73` 对 `IngestionReceipt`/`IngestionResult` 的 `repr`/`str` 只给字段集合或 `IngestionResult(status=..., error_code=..., created_new_receipt=...)` 模板，未明确字符串是否带引号（如 `status='succeeded'` 与 `status=succeeded`）及 `None` 写法，U04/U05 要求精确。建议在 ADR 写出精确格式示例（如 `IngestionResult(status='succeeded', error_code=None, created_new_receipt=True)`、`MigrationStatus.to_dict()` 的键与类型）。
7. **N-07｜`shadow_rpa.control.migrations` 允许导入范围未在 §5 明确**：ADR §5 `:174-176` 只约束 `ingestion`、`mysql_store` 及浏览器/采集/领域/执行/工作流的反向导入，未单列非公开 `migrations` 模块可导入项；U08 `:32` 则对其做 AST 限制（不导入浏览器/采集/CLI/执行/工作流、不读 `os.environ`/`getenv`）。建议在 §5 补一条：`control.migrations` 仅可导入标准库与锁定的 MySQL 驱动（及必要的 `control` 内常量子模块），不得导入浏览器/采集/CLI/执行/工作流，不得读取环境变量中的 DSN/密码。
8. **N-08｜commit 阶段 1213 与 `INGESTION_COMMIT_UNKNOWN` 的优先级未明确**：ADR `:137` 规定“`commit()` 抛异常或连接在提交阶段断开：不重试、不重放，返回 `INGESTION_COMMIT_UNKNOWN`”，`:138` 又规定“仅对 MySQL 死锁（错误码 1213）允许最多 1 次整事务重试”。若 `commit()` 本身收到 1213，两条规则存在解释冲突。建议明确 1213 重试仅适用于步骤 2–8 的语句（回滚后整事务重试），提交阶段任何异常（含 1213）一律返回 `INGESTION_COMMIT_UNKNOWN` 且不重试。
9. **N-09｜步骤 3 `INSERT ... ON DUPLICATE KEY UPDATE` 的更新子句与初始时间未冻结**：ADR `:115` 未说明重复时更新哪些列（如无操作 `receipt_count=receipt_count` 或刷新 `updated_at`），`:147` 要求 `updated_at NOT NULL` 但未说明首次插入取值。该语句在已存在预算行时（如 M04/M06/M09/M12/M15）可能改变 `updated_at` 或产生隐式写入，影响“零写入/行内容不变”断言的精确性。建议冻结为无业务变更的更新子句（例如仅 `updated_at=UTC_TIMESTAMP(6)` 或完全 no-op）及初始插入 `updated_at=UTC_TIMESTAMP(6)`，并在 M04 等零写入断言中明确是否允许 `updated_at` 变化。
10. **N-10｜`MigrationError` 消息脱敏口径统一**：ADR `:101-102` 只写“消息不得包含密码或 DSN”，`:177` 则要求错误不输出密码、DSN、原始订单值或异常文本；M19 `:56` 进一步断言不含 SQL 文本或底层异常消息。建议将 `:101-102` 改为“消息为固定/脱敏文本，不得包含密码、DSN、SQL、底层驱动异常原文或订单原始值”，使三处一致。

## 4. 实际执行的只读命令

- `shasum -a 256` 核对两份审查对象、`controlled-browser-v1.json`、ADR-0002/0003/0026/0027/0043/0049、`domain/orders.py`、`domain/common.py`、`collection/bounded.py`、`docs/contracts/openapi.json`、`pyproject.toml`、`Dockerfile`、`tools/check_m0.py`、`docs/03-architecture.md`、`docs/04-domain-and-data.md`、`docs/07-test-and-acceptance.md`。
- 使用 `Read` 读取 ADR-0050 r1、测试计划 r1、参照报告 `docs/reviews/m1-bounded-order-collection-spec-2026-12-16-r3.md`，以及此前只读读取的 fixture、领域/采集实现、OpenAPI、相关 ADR、`pyproject.toml`、`poetry.lock`、`Dockerfile`、`.dockerignore`、`compose.yaml`、`tools/check_m0.py`、`docs/03/04/07` 与 7 个受保护输入守卫规格测试。
- 使用只读 `grep`/`sed`/`ls` 核对：fixture 身份与 `expected_receipts.repeat_run` 字段；`CanonicalOrder` 字段与 `to_dict()`；`RecordScope`/`_freeze_json`/`_record_provenance` 实现；ADR-0003 依赖候选、ADR-0026 预算/幂等/提交语义、ADR-0027 来源/事务约束、ADR-0043 §5 第 3 项、ADR-0049 冻结状态；7 个守卫测试的 `PROTECTED_INPUTS`/v7 JSON 引用与精确 `src` 集合断言；证据目录 successor 清单版本；`ADR-0051` 不存在；`src/shadow_rpa/control` 不存在。
- 使用只读 `python3` 脚本独立复算 fixture 三单的 `payload` 字节数（2163）、`content_sha256`、`request_sha256`、倒序摘要，并验证 500 条合法订单 `payload = 2,220,501` 字节 > `2,097,152` 字节（含 `ZoneInfo` 合法时区名校验）。
- 只读执行 `python3 tools/check_m0.py`：`SUMMARY ok=329 warnings=1 failures=0`。
- `git status --short` 核对工作区状态；未运行测试套件、未安装依赖、未创建容器/基础设施、未提交、未读取 `.legacy/pre-rebuild/`、未修改除本报告外的任何文件。

## 5. 结论

- **是否 0 阻断：否（4 项阻断、2 项需修订、10 项非阻断建议）。**
- **是否同意按当前 r1 原文冻结并进入 ADR-0051 环境 Ready 及后续 Red：不同意。** 必须先修订以下阻断项并重新送审确认：
  1. **B-01**：测试计划 M17 `:54` 修正“全新 `(tenant, attempt)`”与 `DATA_VERSION_CONFLICT` 的矛盾（改为原 tenant/account + 新 attempt，或先预置新 tenant 的现有订单）。
  2. **B-02**：统一 M19 `:56` 与 ADR `:101` 对 `MigrationError.to_dict()` 的合同（删除该断言或正式定义 `to_dict()` 并在 U07 覆盖）。
  3. **B-03**：ADR `:57` 将“四个 raw 字符串”改为 `CanonicalOrder` 实际的两个 raw 字段 `source_created_at_raw`、`source_updated_at_raw`，并同步 U03。
  4. **B-04**：测试计划 U07 `:31` 将“password 非 str”仅保留在 `TypeError` 断言中，删除其在 `ValueError` 清单中的重复归类。
  同时强烈建议在冻结前落实 R-01（表列 `NOT NULL` 与 NULL 绕过约束的 M02 覆盖）与 R-02（受保护输入守卫维护方式按实际 2 个 JSON successor + 4 个内嵌清单分别写清）；N-01–N-10 可在冻结修订时顺手处理。
- 本结论仅针对上述两份本地合成子集规格与测试计划；不表示环境 Ready、业务 Red/Green、完整 AC-EXEC-002-01/AC-DATA-001-01/AC-CLI-001-01/AC-DATA-002-01 通过、M1 通过或生产放行。
