# ADR-0051：M1 MySQL 8.4 隔离环境实测与驱动依赖决策

状态：**草案 r2（r1 环境复核见 [2026-12-16](../reviews/m1-mysql-environment-2026-12-16.md)：0 阻断、3 需修订；r2 修订 R1–R3 证据元数据与表述后待复核确认，同意环境 Ready 仅允许先写行为测试并观察 Red）**。日期：2026-12-16。关联 [ADR-0002](0002-storage-and-delivery.md)、[ADR-0003](0003-python-and-dependencies.md)、[ADR-0026](0026-attempt-receipt-budget.md)、[ADR-0043](0043-m0-baseline-acceptance-and-m1-entry.md) §5 第 3 项、[ADR-0050](0050-m1-control-plane-order-ingestion-contract.md) r4 与测试计划 [m1-control-plane-order-ingestion-v1.md](../test-plans/m1-control-plane-order-ingestion-v1.md) r4。本 ADR 只记录本地合成子集的 MySQL 8.4 隔离环境能力实测与驱动依赖决策，不表示生产 MySQL 配置、备份恢复、容量、跨平台控制面部署或生产验收。

## 1. 环境实测事实

2026-12-16 在宿主 macOS arm64（Python 3.12.15、Docker 29.9.3）上，以本地 `mysql:8.4` 镜像（`linux/arm64`，镜像 ID 与 repo digest 均为 `sha256:a81d043930e51745522bd5c430961cf8286f0a23f0a9a2a6e0108f7ea71b0902`）启动隔离容器并运行只读探针 [m1-mysql-env-probe-2026-12-16.py](../test-reports/evidence/m1-mysql-env-probe-2026-12-16.py)（SHA-256 `78726f26b238aca2e38f2de44104c0be1145b57116112e0f3a4719cee7281ce0`），结果 [JSON](../test-reports/evidence/m1-mysql-env-probe-2026-12-16.json)（SHA-256 `9c862d1c9232f59ee7a5964215ab60c38608d055b6dcf49b0c3dcaa099216a26`，28 项检查全部通过）与 [元数据](../test-reports/evidence/m1-mysql-env-probe-2026-12-16.metadata.json)（SHA-256 `6752b66c222818fd78f69979b72371a39a5c4aeb4a3f0a31a680f479234801ca`）。探针只使用合成凭据与临时数据库 `synthetic_ingest`，不读取仓库秘密、不导入实现模块。

容器启动参数（密码脱敏）：`docker run -d --rm --name m1-mysql-probe-2026-12-16 -p 127.0.0.1:<动态端口>:3306 -e MYSQL_ROOT_PASSWORD=<合成> -e MYSQL_DATABASE=synthetic_ingest mysql:8.4`。端口仅绑定宿主 `127.0.0.1`；为验证 `docker restart` 后已提交数据持久性使用容器本地可写层（非只读根文件系统）；探针结束时 `docker stop` 移除容器。探针在临时虚拟环境 `/tmp/m1-mysql-driver-probe-venv`（含 `PyMySQL==1.2.4`、`cryptography==51.0.1`、`cffi==2.1.1`、`pycparser==3.12`）运行；探针前后记录并断言项目 `pyproject.toml`、`poetry.lock` 哈希与 `.venv` 无 `pymysql`/`cryptography` 的状态不变（`project_environment_unchanged=true`），**未修改**项目 `pyproject.toml`、`poetry.lock` 或 `.venv`。

| 项目 | 实测结果 | 对 ADR-0050 的意义 |
| --- | --- | --- |
| 服务版本 | `8.4.13`（MySQL Community Server - GPL） | 固定 `mysql:8.4` 镜像 digest 作为本切片真实数据库 |
| 就绪时间 | 约 7.2 秒（`attempts=8`，含成功那次；7 次失败后成功） | 测试编排需等待就绪后再连接 |
| `sql_mode` | `ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION` | 严格模式成立：`NOT NULL` 显式插入 `NULL` 返回 1048；CHECK 违反返回 3819 |
| 字符集/排序规则 | 服务端 `utf8mb4` / `utf8mb4_0900_ai_ci`；表/列显式 `utf8mb4_bin` 生效 | 区分大小写唯一键与查询实测（`SYN-Shop-A` 与 `syn-shop-a` 可并存，精确查询仅命中 1 行） |
| 类型能力 | `DECIMAL(20,4)` 精确往返（`9999999999999999.9999` 与 `0.0000` 分别回读断言）；`DATETIME(6)` 微秒往返；`JSON` 中文往返 | 满足 ADR-0050 §3 |
| 约束能力 | CHECK 拒绝负金额与超范围计数（3819）；`NOT NULL` 拒绝 NULL（1048）；UNIQUE 拒绝重复（1062）；外键拒绝孤儿行（1452） | 满足 M02 断言与表约束强度 |
| 会话设置 | `SET SESSION time_zone='+00:00'`、`transaction_isolation='READ-COMMITTED'`、`innodb_lock_wait_timeout=10` 均生效（查询返回 `+00:00` / `READ-COMMITTED` / `10`）；`UTC_TIMESTAMP(6)` 与宿主 UTC 偏差 0.001 秒 | 事务步骤 2 可行 |
| 行锁等待超时 | 另一连接持有 `FOR UPDATE` 行锁时，`innodb_lock_wait_timeout=1` 约 1.003 秒返回 1205 | **勘误**：ADR-0050 r3 误写元数据锁变量 `lock_wait_timeout`；InnoDB 行锁等待由 `innodb_lock_wait_timeout` 控制，已在 r4 修正并新增 M21 |
| 死锁检测 | `innodb_deadlock_detect=1`；两连接反向加锁实测触发 1213 | 支持 ADR-0050 单次整事务重试策略（强制二次死锁分支仍 `not_run`） |
| 幂等 upsert | `INSERT ... ON DUPLICATE KEY UPDATE count = count` 保持原 `count` 与 `updated_at` 不变 | 满足步骤 3 无操作更新子句与零写入断言 |
| 事务回滚 | 未提交插入在 `ROLLBACK` 后不可见 | 满足失败回滚零写入 |
| 认证插件与传输 | 新建应用用户 `caching_sha2_password`；PyMySQL 1.2.4 默认连接实测机会性协商 TLS（`Ssl_cipher=TLS_AES_256_GCM_SHA384`，未校验证书）；显式 `ssl_disabled=True` 时，未安装 `cryptography` 的临时 venv 以全新用户完整认证失败并报 `RuntimeError: 'cryptography' package is required ...`，安装 `cryptography` 后同一明文连接成功（`Ssl_cipher` 为空） | 默认 TLS 路径与明文回退路径均需记录；明文/无 TLS 服务端必须携带 `cryptography`（见 §2） |
| 重启持久性 | `docker restart` 返回 0，`StartedAt` 变化，重启后约 1 秒就绪，已提交行（`12.3000`、`DATETIME(6)`）完整可读 | 支持 M20 重启持久性与重放连续性证据 |

探针脚本执行时间窗：2026-12-16T05:08:41.382716+00:00 至 2026-12-16T05:08:56.688840+00:00，退出码 0；容器停止后已确认不存在（`remaining_container_names=[]`）。探针为环境能力实测，不替代 ADR-0050 行为测试；不通过修改私有状态伪造 commit-unknown 或死锁重试二次失败。

## 2. 驱动与依赖决策

- **驱动选择**：固定 `PyMySQL==1.2.4`（纯 Python，wheel `pymysql-1.2.4-py3-none-any.whl`，探针记录 SHA-256 `e169bed906168fffd0088925f45b3df024c2775c6fd128da0df773d47c458840`）。不选择需要系统 C 客户端库的驱动（如 `mysqlclient`）或引入 ORM/迁移框架（SQLAlchemy/Alembic 留待后续需要时另行 ADR），避免扩大本切片依赖面与构建要求。
- **认证依赖**：MySQL 8.4 默认认证插件为 `caching_sha2_password`。探针实测 `PyMySQL==1.2.4` 的包元数据 `requires_dist` 为 `['cryptography>=46.0.7; extra == "rsa"', 'PyNaCl>=1.6.2; extra == "ed25519"']`，即 `cryptography` 仅属于 `rsa` extra、不是默认必需依赖。PyMySQL 1.2.4 默认连接在服务端支持时机会性协商 TLS（不校验证书）；当服务端未提供 TLS 或显式禁用 TLS 时，`caching_sha2_password` 完整认证需要 `cryptography` 做 RSA 公钥加密——探针以无 `cryptography` 临时 venv 实测报错、安装后同一明文连接成功。ADR-0050 冻结的 `MySqlConnectionConfig` 无 TLS 字段，不能假设服务端始终提供 TLS，因此显式固定 `cryptography==51.0.1`（满足 `cryptography>=46.0.7`）。Poetry 锁定其传递依赖 `cffi==2.1.1`、`pycparser==3.12`；探针记录四个 macOS arm64/纯 Python wheel 的实际 SHA-256（见证据元数据）。PyPI 索引查询时列出 `cryptography`/`cffi` 的 macOS arm64 与 manylinux aarch64/x86_64 wheel，但本切片仅实测 macOS arm64 下载与安装，manylinux 可用性待后续 Linux 环境安装验证。
- **依赖分组**：在 `pyproject.toml` 新增可选 Poetry 组 `control`（`optional = true`），仅在该组固定 `pymysql = "1.2.4"` 与 `cryptography = "51.0.1"`；**不**加入 `main` 依赖，`core`/`agent` 组、`Dockerfile` 的 `poetry install --only main` checks 镜像与 `poetry.lock` 既有主依赖语义保持不变。与 [ADR-0003](0003-python-and-dependencies.md) 的 `control` 组职责一致。
- **懒加载要求**（已同步 ADR-0050 r4）：`shadow_rpa.control.mysql_store` 与 `shadow_rpa.control.migrations` 不得在模块顶层导入 MySQL 驱动；模块导入、`__all__` 检查与纯值合同测试（U01/U07/U08）必须在未安装 `control` 组的 checks 镜像/主机中通过。驱动缺失时 `apply_migrations` 抛 `MigrationError("MIGRATION_FAILED", ...)`、`ingest` 返回 `INGESTION_STORAGE_FAILED`（不泄露底层异常文本）。
- **安装与验证范围**：规格冻结并获独立环境复核后，执行 `poetry lock` 更新锁文件、`poetry check --lock` 输出 `All set!`、在项目 `.venv` 执行 `poetry install --with control` 安装四个包；集成测试在项目 `.venv`（含 `control` 组）针对隔离 MySQL 容器运行。Docker checks 镜像不安装 `control` 组，仍运行 `tests/unit`、`tests/spec`、`tools/check_m0.py`。
- **测试环境凭据**：集成测试仅通过测试进程环境变量读取 `SHADOW_MYSQL_TEST_HOST`、`SHADOW_MYSQL_TEST_PORT`、`SHADOW_MYSQL_TEST_USER`、`SHADOW_MYSQL_TEST_PASSWORD`、`SHADOW_MYSQL_TEST_DATABASE` 并构造 `MySqlConnectionConfig`；测试使用合成 root/应用凭据（`caching_sha2_password`），不读取仓库秘密、生产凭据或 DSN。实现代码不得读取环境变量。

## 3. 测试环境与执行门禁

1. **环境 Ready 前提**：本 ADR 经独立环境复核 0 阻断；随后完成 `pyproject.toml`/`poetry.lock` 依赖变更与 `poetry install --with control`，记录锁文件哈希与安装包版本；`poetry check --lock`、主机 `tests/unit`/`tests/spec`/`tools/check_m0.py`、`git diff --check` 保持通过。
2. **隔离数据库启动**：按 §1 参数启动固定 digest 的 `mysql:8.4` 容器（仅绑定 `127.0.0.1` 动态端口、合成凭据、`--rm`），等待就绪；为集成测试创建合成应用用户（`caching_sha2_password`）与临时数据库，测试结束停止容器。测试进程通过环境变量取得连接参数；不在 unittest 内调用 `docker`（M20 重启持久性由宿主机编排脚本实测）。
3. **Red**：先新增 `tests/unit/test_order_ingestion_contract.py` 与 `tests/integration/test_mysql_business_idempotency.py`；在 `shadow_rpa.control` 缺失时分别于主机（单元，checks 依赖集）与已就绪隔离 MySQL 容器（集成，`.venv` 含 `control` 组）观察由目标模块缺失导致的 Red；缺驱动/缺库/权限失败不计作业务 Red。
4. **Green**：实现后在真实 MySQL 8.4.13 隔离容器运行 `tests/integration`（M01–M21），主机运行 `tests/unit`（U01–U08）、`tests/spec`、`tools/check_m0.py`、`poetry check --lock`、`git diff --check`；宿主机编排采集 M20 重启持久性证据；按既有 successor 模式维护受保护输入清单。
5. **独立复核**：实现 Green 后独立复核 0 阻断才接受本子切片实现 Green。完整 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run；不创建 commit、不发布。

## 4. 未运行与不宣称项

- 未实测 x86_64/Windows/Linux 宿主运行集成测试，未实测 Linux 控制面服务容器镜像；仅验证 macOS arm64 宿主 + Docker `linux/arm64` MySQL 容器与锁定 wheel 的平台可用性。
- 未验证生产 MySQL 配置、TLS、高可用/复制、备份恢复、容量、连接池、高并发吞吐或超时调优；`innodb_lock_wait_timeout=10` 仅为本地合成值。
- 未自动化注入 `INGESTION_COMMIT_UNKNOWN`（commit 阶段断线/崩溃）或 1213 第二次死锁分支；仅以真实环境验证 1205/1213 可观察及重启后已提交持久性。
- 不宣称完整 AC-EXEC-002-01/AC-DATA-001-01/AC-CLI-001-01/AC-DATA-002-01、B11、M1 或生产验收通过；不新增 UI、不安装未在本 ADR 记录的依赖。
