# M1 控制面订单摄取与 MySQL 持久化实现与 Red/Green 记录（2026-12-16）

状态：**按冻结的 ADR-0050 r4（r3 独立规格审查 0 阻断冻结 + r4 勘误复审 0 阻断）与测试计划 r4、ADR-0051 r2 完成行为测试（U01–U08 8 项 + M01–M19/M21 20 项）、观察到目标模块缺失 Red、完成 `src/shadow_rpa/control/` 实现并在真实 MySQL 8.4.13 隔离容器与主机回归中通过；M20 MySQL 重启持久性与重放连续性由宿主机编排脚本实测通过；受保护输入已按 v8 successor 维护；独立实现复核已完成（0 阻断、4 需修订、10 非阻断，R-01–R-03 已在本报告修订，R-04 已由 ADR-0051 r2 独立环境复核 0 阻断确认关闭），同意接受“控制面订单摄取与 MySQL 持久化本地合成子集实现 Green”**。本记录对应 [ADR-0043](../adr/0043-m0-baseline-acceptance-and-m1-entry.md) §5 第 3 项“控制面摄取与 CLI 整合”的第一子切片（控制面订单摄取端口与 MySQL 持久化合同）。

完整业务 AC/trace 保持 3 项 M0 静态 passed、39 项业务 planned/not_run；本记录不构成 M1 完整通过、CLI 端到端、B11、业务批准或生产验收。

## 1. 规格与环境决策状态

| 文件 | 版本 | SHA-256 | 审查结论 |
| --- | --- | --- | --- |
| [ADR-0050](../adr/0050-m1-control-plane-order-ingestion-contract.md) | r4 | `04247bc21d3682c0bed22f4903af67bcfa8ff63f0fa3512c35e19c171b48cce5` | r3 独立规格审查 0 阻断冻结（[r3 报告](../reviews/m1-control-plane-order-ingestion-spec-2026-12-16-r3.md) `b066d0e5…`）；r4 勘误（`innodb_lock_wait_timeout=10`、驱动懒加载、列 `NOT NULL`、迁移校验和、精确 `repr`、受保护输入说明）经 [r4 复审](../reviews/m1-control-plane-order-ingestion-spec-2026-12-16-r4.md)（`c2b58a5d…`）确认 0 阻断、0 需修订、5 非阻断，同意作为勘误补充 |
| [测试计划](../test-plans/m1-control-plane-order-ingestion-v1.md) | r4 | `d4159ed0f2376b7f8cdc28a9b4fca2ab1ea01cd9eeba9fe21c2090a3bcba25b7` | 随 ADR-0050 r3 冻结，r4 复审确认无意外改动；场景 U01–U08、M01–M21 与 §4 `not_run` 清单 |
| [ADR-0051](../adr/0051-m1-mysql-environment-and-dependency-decision.md) | r2 | `b7aa616693483c55e6efc4ffa971331ad3d10f4f1d5b544795bab2db4ee24d5d` | r1 环境复核（[报告](../reviews/m1-mysql-environment-2026-12-16.md) `697c4449…`）0 阻断、3 需修订、4 非阻断并同意环境 Ready（仅允许先写行为测试观察 Red）；已按 R1–R3/N1–N3 修订探针证据与 ADR 为 r2；r2 独立环境复核已补做（[报告](../reviews/m1-mysql-environment-2026-12-16-r2.md) `cc441e514b62b0872043b3141db99ce3cb12d8bec8bb6400f99533414ed66fcd`）：0 阻断、2 需修订、3 非阻断，r1 的 R1/R3 与 N1–N4 已关闭，同意确认 ADR-0051 r2 环境 Ready 与驱动依赖决策；其 2 项需修订为记录层勘误（ADR §1 写锁等待 1.003s 而 JSON 为 1.002s；探针 metadata 脱敏容器端口写 49818 而 JSON 为 50134），作为历史证据勘误记录、不改写已采集证据 |

规格审查历史：[r1](../reviews/m1-control-plane-order-ingestion-spec-2026-12-16.md)（4 阻断、2 需修订）→ [r2](../reviews/m1-control-plane-order-ingestion-spec-2026-12-16-r2.md)（B-01 与 R-01 新问题）→ r3（0 阻断）→ r4（0 阻断）。

记录层勘误处理决定：为保持已采集证据与已接受决策文件的字节链不被改写，ADR-0051 r2（`b7aa6166…`）与探针 metadata（`6752b66c…`）在本切片内保持原字节不变；环境复核 r2 的 R-01（ADR §1 锁等待耗时写 1.003s、探针 JSON 为 1.002s）与 R-02（metadata 脱敏容器端口写 49818、探针 JSON 为 50134）作为历史记录层勘误在此显式留档，实测结论以探针 JSON（`9c862d1c…`）为准。如后续确需订正，应作为 ADR-0051 新版本另行审查并同步更新全部引用哈希，不在本切片内改写历史证据或 ADR。

## 2. 实现摘要

新增包 `shadow_rpa.control`（包根为空，不导出任何名称）：

| 文件 | SHA-256 | 说明 |
| --- | --- | --- |
| `src/shadow_rpa/control/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 空包根（0 字节） |
| `src/shadow_rpa/control/ingestion.py` | `53506d5a56b7c058cbdfcedb68ac0d1087196f411f104d13b0bd9b2c28f461ed` | 公开 6 符号：`IngestionContext`、`OrderIngestionRequest`、`IngestionReceipt`、`IngestionResult`、`OrderIngestionPort`、`ingest_order_batch` |
| `src/shadow_rpa/control/mysql_store.py` | `3a0a737c8805241f9e7196cd99709c3d0b4bd6e1bfffd9aa772548a7a840c56e` | 公开 5 符号：`MySqlConnectionConfig`、`MigrationStatus`、`MigrationError`、`apply_migrations`、`MySqlIngestionStore`；驱动仅在函数内懒加载 |
| `src/shadow_rpa/control/migrations.py` | `ad0b25f898b050770183776f8356d5d141510abb16582c5ebdd5772733750fee` | 非公开模块：`schema_migration` 引导 DDL、v1 六张业务表 DDL 与校验和公式 |

实现要点：

- **纯值合同**：`IngestionContext`/`OrderIngestionRequest`/`IngestionReceipt` 为冻结 dataclass slots kw_only，类型不符 `TypeError`、取值不符 `ValueError`；`OrderIngestionRequest` 校验顺序为类型/容器 → 1..500 → 逐订单字段 → 重复 `external_id` → provenance/上下文一致性 → 编码字节 ≤2 MiB → 摘要重算一致；`repr`/`str` 仅含允许标识，不回显订单值、provenance 或原始文本。
- **独立摘要**：`records` 使用 `CanonicalOrder.to_dict()`，按 `ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False` 编码；fixture baseline 向量实测 `payload=2163` 字节、`content_sha256=492430528bf779ce8c02027621f89bad043c330805a2fbc02a723c8e26e55806`、`request_sha256=2d5f1feeadcb4fa50aca26f6a9a11fc98e67cac92c724f72ec868277ce010657`；`idempotency_key` 不进入 `request_sha256`。
- **密封结果**：`IngestionResult` 使用与 `CollectionResult` 相同的 `_SealedMeta`/`_Sealed`/`_new_sealed` 模式，`__slots__` 精确 4 字段，拒绝直接构造、子类化、`copy`/`deepcopy`/`dataclasses.replace`/pickle，属性写删抛 `AttributeError`；`to_dict()` 精确 4 键，`repr`/`str` 精确格式且不含 receipt/订单/SQL/DSN/密码。
- **摄取入口**：`ingest_order_batch` 关键字限定；固定顺序 port → context/容器/空批 → >500 → 逐订单字段 → 重复 `external_id` → provenance → >2 MiB → 构造请求并调用 `port.ingest(request)`；未预期异常原样传播。
- **迁移**：`apply_migrations` 先引导 `schema_migration`，检测 `MIGRATION_NEWER_THAN_CODE` 与 `MIGRATION_CHECKSUM_MISMATCH`（均不改 DDL/数据），按版本升序执行 `CREATE TABLE IF NOT EXISTS` 后写版本行；校验和按 ADR-0050 §3 公式对 `{version,name,statements}` 规范 JSON 计算；重复调用幂等返回 `applied_versions=()`。
- **事务步骤 1–9**：请求校验不连接数据库；会话设置 `time_zone='+00:00'`、`transaction_isolation='READ-COMMITTED'`、`innodb_lock_wait_timeout=10`、`autocommit=0` 后 `BEGIN`；预算行 `INSERT ... ON DUPLICATE KEY UPDATE receipt_count = receipt_count` 后 `SELECT ... FOR UPDATE` 并核验 `receipt_count` 与实际回执行数一致；幂等 key 同摘要重放返回原回执、异摘要 `IDEMPOTENCY_CONFLICT`；同 batch 新 key 同内容插入幂等行复用原回执、异内容/异归属 `BATCH_CONFLICT`；新 batch 满 1000 返回 `RECEIPT_BUDGET_EXCEEDED`；按 `external_id` 升序逐行 `SELECT ... FOR UPDATE` 判定插入/跨店冲突/新版本更新/同版本同内容仅更新 provenance/旧版本不覆盖；新回执（UUIDv4）、幂等行、预算 `+1`、1 行 `audit_event`、1 行 `outbox_event`（`payload` 精确 9 键、`next_attempt_at=created_at`、`published_at=NULL`）后提交。
- **故障映射**：连接/开始事务失败（未发出 `commit()`）→ `INGESTION_STORAGE_FAILED`；步骤 3–8 失败回滚成功按语义码或 `INGESTION_STORAGE_FAILED`，回滚失败 → `INGESTION_COMMIT_UNKNOWN`；`commit()` 异常（含 1213）→ `INGESTION_COMMIT_UNKNOWN` 不重试；仅步骤 2–8 的 1213 死锁允许最多 1 次整事务重试；1205 锁等待超时按 `INGESTION_STORAGE_FAILED`（会话 10 秒）。
- **依赖与安全边界**：`ingestion` 仅标准库与 `shadow_rpa.domain.*`；`mysql_store` 仅标准库、`ingestion`、`migrations` 与函数内懒加载的驱动；`migrations` 仅标准库；SQL 全部参数化，无 `eval`/`exec`/`subprocess`/`os.system`/`os.environ`/`getenv`，错误与 `repr`/`to_dict` 不回显密码、DSN、SQL、原始订单值或异常文本；驱动缺失时 `apply_migrations` 抛 `MigrationError("MIGRATION_FAILED", ...)`、`ingest` 返回 `INGESTION_STORAGE_FAILED`。

依赖变更（ADR-0051 r2）：`pyproject.toml`（SHA-256 `2b12de7f7c9784bec0368222e3124ba539f286a249d84470b7409d67d0dae49b`）新增可选 Poetry 组 `control`（`optional = true`），固定 `pymysql = "1.2.4"`、`cryptography = "51.0.1"`；`poetry.lock`（SHA-256 `806e00e4da1805e0483e13ba4dd1d86dafb91ce41dcf6269bd5eee3bfe0a9979`）已更新并通过 `poetry check --lock`（`All set!`）；`poetry install --with control` 已安装 `PyMySQL 1.2.4`、`cryptography 51.0.1`、`cffi 2.1.1`、`pycparser 3.12`；`main` 依赖、`agent` 组与 `Dockerfile` 的 `--only main` 未改，`poetry install --only main --dry-run` 仅解析既有 6 个主依赖包。

## 3. 行为测试

| 测试文件 | SHA-256 | 场景 |
| --- | --- | --- |
| [tests/unit/test_order_ingestion_contract.py](../../tests/unit/test_order_ingestion_contract.py) | `61e88b2d6f25ccc8e2447989973198bdebe766a27dba946e1dadd94b9fc4f1cb` | U01–U08（公开表面、上下文校验、请求与固定摘要向量、回执精确 repr、密封结果、`ingest_order_batch` 顺序与 port、纯值合同、静态依赖与安全 AST） |
| [tests/integration/test_mysql_business_idempotency.py](../../tests/integration/test_mysql_business_idempotency.py) | `ffb525f7704ff2e0c099c794c970204774720c2b861919fc625b928f638c6b9a` | M01–M19、M21（迁移/校验和/更高版本/连接失败、约束行为、首次入库全表逐列断言、同 key 重放/异内容、同 batch 新 key 复用/冲突、跨租户/账号隔离与共享预算、跨店/platform 冲突、新版本更新、fixture `repeat_run` 不变、同版本异内容冲突、旧版本不覆盖、预算 999/1000 边界、预算不一致、并发同 batch 与最后槽位各 3 轮、中途失败回滚零写入、存储失败映射与精确类型、SQL 元字符与不回显、锁等待超时映射） |

测试期望全部来自 ADR-0050 r4、ADR-0051 r2 与固定 fixture，不调用被测实现生成期望；单元测试仅依赖标准库与 `shadow_rpa.domain`，集成测试顶部 `import pymysql` 但目标模块缺失时显式 `fail` 为缺失模块 Red。

## 4. 目标缺失 Red 观察

在 `src/shadow_rpa/control` 不存在时先运行行为测试：

| 观察 | 环境与命令 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- | --- |
| 主机单元 Red | 主机 `.venv/bin/python -B -m unittest discover -s tests/unit -p test_order_ingestion_contract.py -v`（目标包不存在） | 05:25:36.906–05:25:36.978 | 1 | `Ran 8 tests`，`FAILED (failures=8)`，0 errors，均为 `target module shadow_rpa.control.ingestion is missing (Red)` | [输出](evidence/m1-control-plane-order-ingestion-red-unit-2026-12-16.txt)（SHA-256 `a908ca6b…`），[元数据](evidence/m1-control-plane-order-ingestion-red-unit-2026-12-16.metadata.json)（SHA-256 `abb545ed…`） |
| 隔离 MySQL 容器集成 Red | 隔离容器 `mysql:8.4` 镜像 digest `sha256:a81d043930e51745522bd5c430961cf8286f0a23f0a9a2a6e0108f7ea71b0902`（仅绑定 `127.0.0.1:51087`、合成 root 密码、`MYSQL_DATABASE=synthetic_ingest`、`--rm`）；`SHADOW_MYSQL_TEST_*` 指向该容器；`.venv/bin/python -B -m unittest discover -s tests/integration -p test_mysql_business_idempotency.py -v`（目标包不存在，驱动已安装、MySQL 就绪 attempts=7/7.752s） | 05:25:45.256–05:25:45.361 | 1 | `Ran 20 tests`，`FAILED (failures=20)`，0 errors，均为 `target module shadow_rpa.control.ingestion is missing (Red)` | [输出](evidence/m1-control-plane-order-ingestion-red-mysql-2026-12-16.txt)（SHA-256 `f7125a4c…`），[元数据](evidence/m1-control-plane-order-ingestion-red-mysql-2026-12-16.metadata.json)（SHA-256 `0111f63d…`） |

Red 均为目标模块缺失导致，非缺驱动、缺库、权限或环境变量错误；容器在采集后停止并确认无残留（`remaining_container_names=[]`）。

## 5. 实现后 Green（真实 MySQL 8.4.13 隔离容器）

在相同 digest 的 `mysql:8.4` 隔离容器（`127.0.0.1:51384` 动态端口、合成 root 密码、`--rm`，就绪 attempts=7/6.949s）运行集成测试：

| 检查 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| 集成测试 M01–M19、M21 | 05:29:06.309–05:29:23.346 | 0 | `Ran 20 tests in 16.926s`，`OK`（20/20，无 skip） | [输出](evidence/m1-control-plane-order-ingestion-green-mysql-2026-12-16.txt)（SHA-256 `2848a1af…`），[元数据](evidence/m1-control-plane-order-ingestion-green-mysql-2026-12-16.metadata.json)（SHA-256 `ae4fbbd9…`），容器停止后无残留 |
| M20 宿主机编排重启持久性 | 05:31:24.266–05:31:37.668 | 0 | 7 项检查全 true：迁移 v1、首次摄取 3 单、容器停止并重启（`StartedAt` 变化）、重启后 6 张业务表快照逐字节一致、同 key 重放 `created_new_receipt=False` 且同 `receipt_id` 且快照不变、同 batch 新 key 复用成功且预算保持 1、新 batch 摄取成功且预算连续 1→2（回执 2、幂等 3、订单 3） | [脚本](evidence/m1-control-plane-order-ingestion-m20-restart-2026-12-16.py)（SHA-256 `3370f5a9…`），[输出](evidence/m1-control-plane-order-ingestion-m20-restart-2026-12-16.json)（SHA-256 `a021f77c…`），[元数据](evidence/m1-control-plane-order-ingestion-m20-restart-2026-12-16.metadata.json)（SHA-256 `da9a72be…`），容器已 `docker rm -f` 且无残留 |

说明：M20 使用同一容器（不 `--rm`）执行 `docker stop` 后 `docker start`，验证已提交行在真实 MySQL 重启后仍存在，并验证重启后的幂等重放、batch 复用与预算连续性；测试结束删除容器。

## 6. 主机回归与无驱动检查

| 检查 | 时间窗（UTC） | 退出码 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/unit -v` | 05:31:56.222–05:31:57.036 | 0 | `Ran 982 tests in 0.654s`，`OK`（含 U01–U08 与既有回归） | [unit 输出](evidence/m1-control-plane-order-ingestion-green-unit-2026-12-16.txt)（SHA-256 `1da792e1…`） |
| `.venv/bin/python -B -m unittest discover -s tests/spec -v` | 05:31:57.042–05:32:02.046 | 0 | `Ran 764 tests in 4.759s`，`OK`（含 6 个受保护输入守卫与第 7 个确认守卫） | [spec 输出](evidence/m1-control-plane-order-ingestion-green-spec-2026-12-16.txt)（SHA-256 `7338c619…`） |
| `.venv/bin/python -B tools/check_m0.py` | 05:32:02.053–05:32:02.951 | 0 | `SUMMARY ok=338 warnings=1 failures=0`（唯一 WARN 为 33 个 planned 测试路径缺失，实现前既有预期；`ok` 由 331 增至 338 系新增证据/清单 JSON 解析计数） | [M0 输出](evidence/m1-control-plane-order-ingestion-green-m0-2026-12-16.txt)（SHA-256 `6e74f063…`） |
| `poetry check --lock` | 05:32:02.956–05:32:03.558 | 0 | `All set!` | [锁检查输出](evidence/m1-control-plane-order-ingestion-green-poetry-lock-2026-12-16.txt)（SHA-256 `a2428ed4…`） |
| `git diff --check` | 05:32:03.564–05:32:03.593 | 0 | 无输出（无空白错误） | [diff 检查输出](evidence/m1-control-plane-order-ingestion-green-diff-check-2026-12-16.txt)（SHA-256 `e3b0c442…`） |
| 无驱动主机检查（`PYTHONPATH` 注入使 `import pymysql` 抛 `RuntimeError` 的 shim） | 05:32:03.605–05:32:03.805 | 0 | 新增单元测试 8/8 OK；完整 unit 982/982 OK；探针输出 `apply_migrations: MIGRATION_FAILED migration failed`、`import_ok` | [无驱动单元输出](evidence/m1-control-plane-order-ingestion-green-no-driver-unit-2026-12-16.txt)（SHA-256 `806bb4fa…`），[无驱动探针输出](evidence/m1-control-plane-order-ingestion-green-no-driver-probe-2026-12-16.txt)（SHA-256 `17cd2985…`） |
| `poetry install --only main --dry-run` | 见文件 | 0 | 仅解析既有 6 个主依赖包，不涉及 `pymysql`/`cryptography` | [输出](evidence/m1-control-plane-order-ingestion-green-poetry-main-only-dry-run-2026-12-16.txt)（SHA-256 `82d8385f…`） |

完整命令、时间窗与输入哈希见[主机回归元数据](evidence/m1-control-plane-order-ingestion-green-host-2026-12-16.metadata.json)（SHA-256 `a797f396…`）。

既有 `tests/collection`、`tests/browser`、`tests/security` 需 ADR-0047 隔离浏览器容器且本轮未改动 `browser`/`collection`/`domain`/`execution`/`workflow` 源码（受保护输入守卫逐文件哈希与精确 `src` 集合断言已通过），本轮未复跑；如复核要求可另行复跑。

## 7. 受保护输入 v8 successor 维护

新增 `src/shadow_rpa/control/` 4 个文件后，6 个守卫按既有 successor 模式处理，未删除断言、未跳过测试、未改写历史清单或历史证据：

- 新增 [budget v8 清单](evidence/s3-synthetic-row-shared-budget-successor-protected-inputs-v8-2026-12-16.json)（SHA-256 `8b7f19d06e499fbe94174a183a2a01c93afa73fe83d64047e2eb93714efc1754`，67 条 `sha256`、30 项 `exact_src_files`）与 [handoff v8 清单](evidence/s3-synthetic-row-shared-handoff-successor-protected-inputs-v8-2026-12-16.json)（SHA-256 `5e31fa2d3bb3725ea7227757cc043dbfd0cda4d29f52aa9703ce6a1e55bd5395`，53 条 `sha256`、30 项 `exact_src_files`）；v8 记录 `m1_control_plane_order_ingestion_successor` 块，历史 v6/v7 及更早清单原字节保留。
- `test_attempt_receipt_budget_spec.py` 改指 v8 并将 `len(m['sha256'])` 断言 63→67；`test_durable_rejection_handoff_spec.py` 改指 v8。
- 4 个内嵌 `PROTECTED_INPUTS` 测试原位追加 4 个新 `src` 文件哈希，条目数由 38/29/37/35 增至 42/33/41/39；`test_safety_incident_spec.py` 长度断言 29→33；第 7 个 `test_terminal_attempt_confirmation_spec.py` 未改动并保持通过。
- 6 个守卫修改前后哈希如下（完整记录于本表；两份 v8 清单的 `modified_sha256` 仅覆盖其 `sha256` 集合内的 2 个守卫 `test_durable_rejection_handoff_spec.py` 与 `test_rejected_batch_stop_spec.py`，`updated_guard_hashes` 列出全部 6 个守卫路径的 after 哈希）：

| 守卫文件 | 修改前 SHA-256 | 修改后 SHA-256 |
| --- | --- | --- |
| `tests/spec/test_attempt_receipt_budget_spec.py` | `596bb00e374f4cb44ae4bbadc7feeb1f3ea20667c23ffa3b3b4784d99dbd3624` | `18f0d86ffb6412df28d3bb2ab15b046f6d46e65acc09b6f44e86122461f57580` |
| `tests/spec/test_durable_rejection_handoff_spec.py` | `74bd95de58d0cbf0c7dd866c8fa22283b0c5ebc6b7673bf25232a6ef3cb4832a` | `c06576e103304f77c9e29ecfd18147bf8deee7b5db3c394fd285963ac95c6124` |
| `tests/spec/test_rejected_batch_stop_spec.py` | `09455b742eb8d10579a5eb18b81aa60043adbffa948fa2b4f4fe70c2b17df12a` | `7f87cda839496159de14e8c5b492abaf0ae9ea2a78d79cf865e86e47ca9c0fff` |
| `tests/spec/test_safety_incident_spec.py` | `cafba8cf650dfe2619435c471d4c5f03907940e4acdd95da8b4bf509bf10cdee` | `fa75756a645b66ac6f7b6aa94c013411019c5c1e719d7302d96bc53e00c33e24` |
| `tests/spec/test_step_service_linkage_spec.py` | `3c5952ee50d220462ab177a9f24d9608c528ef633bf4010ec814cbbc436a66f5` | `ff9a41b011efe21557ea9c514f655b7ccc36b9e5433774a0491146eb9cbe072d` |
| `tests/spec/test_terminal_attempt_cleanup_spec.py` | `c78ad5da028b4f60b30224d0daac3626787e16879ce98c89e2f6762c34e2dc98` | `f35a64e04151eb26417ceb2248faa39bf92146e39a6b9ab3a8accc6917123653` |

## 8. 未运行与不宣称项

- **独立复核**：独立实现复核报告 [docs/reviews/m1-control-plane-order-ingestion-implementation-2026-12-16.md](../reviews/m1-control-plane-order-ingestion-implementation-2026-12-16.md)（SHA-256 `91f08f3094b491b059c439a1ece53e1322b246e04e4e9a33fc46b1f323b82b8f`）给出 0 阻断、4 需修订（R-01–R-04）、10 非阻断，同意接受“控制面订单摄取与 MySQL 持久化本地合成子集实现 Green”。本报告在独立复核时的 SHA-256 为 `40d127db73ddf4868f3a7ec661a450ced6165de0f15495f91c0d1210b8ecee3f`；按 R-01–R-03 修订后的最终哈希记录在[就绪报告 §10](m1-browser-environment-readiness-2026-12-15.md) 与工作记忆。R-01（Green MySQL 端口笔误 51098→51384）、R-02（M20 时间窗更正为 05:31:24.266–05:31:37.668）、R-03（补齐 6 个守卫修改前后哈希表并更正 v8 `modified_sha256` 覆盖范围表述）已在本报告修订；R-04 已由 ADR-0051 r2 独立环境复核（`cc441e51…`，0 阻断、2 需修订、3 非阻断）确认关闭，其 2 项记录层勘误按 §1 决定保留原字节并显式留档。复核非阻断观察（如 N-01 步骤 2 会话设置阶段不产生 1213 锁操作、实现仅对步骤 3–8 的 1213 重试；N-02 未来版本与旧校验和同时存在时检查顺序；N-04 未实际构建 Docker checks 镜像）不构成阻断，留待后续切片澄清/验证。
- **`not_run` 子项**（与测试计划 r4 §4 一致，不通过删除约束、修改私有状态或 monkeypatch 伪造）：`INGESTION_COMMIT_UNKNOWN` 的 `commit()` 阶段断线/进程崩溃自动化注入；步骤 4 幂等行指向缺失回执分支；步骤 5 `entity != "order"` 分支；预算 `receipt_count > 1000` 分支；迁移中途 DDL 失败后重跑分支；1213 二次死锁返回 `INGESTION_STORAGE_FAILED` 分支。
- **范围外**：CLI 入口/参数/退出码/结构化输出/凭据组合（子切片 3b）、真实浏览器→MySQL 端到端、HTTP/FastAPI、认证/租户上下文、执行租约/fencing/stop/incident/step/事件/complete、receipt/persist 可信来源、products、真实平台、后台对账、备份恢复、容量或生产 MySQL 配置。
- **不宣称**：完整 AC-EXEC-002-01、AC-DATA-001-01、AC-CLI-001-01、AC-DATA-002-01 通过；不宣称 B11、M1 完整通过或生产验收；完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。
- **提交**：本轮未创建 commit；未执行发布、发送消息或修改 Git 身份；未安装 ADR-0051 之外的依赖。
