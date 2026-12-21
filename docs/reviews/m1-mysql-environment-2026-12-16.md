# 独立复核：M1 MySQL 8.4 环境与驱动依赖证据（2026-12-16）

复核角色：独立测试/环境复核（与开发/主代理分离）。复核对象：[ADR-0051](../adr/0051-m1-mysql-environment-and-dependency-decision.md)（草案 r1，SHA-256 `4f31d95f3393d6c6fb85c8b64e1efb2c8f8902e1827f984b58d835a0eeec572d`）及其第 1 节证据，并对照 [ADR-0050](../adr/0050-m1-control-plane-order-ingestion-contract.md) r4、[ADR-0003](../adr/0003-python-and-dependencies.md)、[ADR-0046](../adr/0046-m1-browser-dependency-and-sandbox-decision.md)、[ADR-0047](../adr/0047-m1-browser-isolated-environment.md) 与[浏览器环境复核](m1-browser-environment-2026-12-15.md)。复核只确认环境与驱动依赖证据是否满足“环境 Ready（仅允许先写行为测试并观察 Red）”前提，不确认实现、行为测试通过、业务 AC、生产或 M1 验收。未读取 `.legacy/pre-rebuild/`，未修改任何源码/文档（本报告除外），未运行测试套件、未安装依赖、未创建容器或基础设施、未提交。

## 1. 被审证据

| 文件 | SHA-256 | 核对 |
| --- | --- | --- |
| `docs/adr/0051-m1-mysql-environment-and-dependency-decision.md` | `4f31d95f3393d6c6fb85c8b64e1efb2c8f8902e1827f984b58d835a0eeec572d` | 与任务给定一致；草案 r1，范围与不宣称项完整 |
| `docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.py` | `e168352c5c6ad1a4293b658e0c7aaf6f74593575a4bf1bc2f237528a13982a0b` | 与任务给定一致；仅使用合成凭据与临时库，不导入实现模块 |
| `docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.json` | `b49a3ca4fd591adb6ad517ec96e5d62791a04e1f67bb0aebe311ea3bceff6699` | 与任务给定一致；22 项 `checks` 全 true，时间窗与退出码一致 |
| `docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.metadata.json` | `918854d82a14589653b2fc6891e86ff6d67c189879d771a7fe691b7f97cd71db` | 与任务给定一致；输出/脚本哈希与时间窗一致；wheel 哈希字段需修订 |
| `docs/adr/0050-m1-control-plane-order-ingestion-contract.md`（r4） | `04247bc21d3682c0bed22f4903af67bcfa8ff63f0fa3512c35e19c171b48cce5` | 与任务给定一致；含 `innodb_lock_wait_timeout` 勘误与驱动懒加载条款 |
| `docs/adr/0003-python-and-dependencies.md` | `2df30ff134ab3b03e149909143ba6d3a27368b5c3caa04c323567680f0978585` | 参考文件；`control` 组职责与依赖分组依据 |
| `docs/adr/0046-m1-browser-dependency-and-sandbox-decision.md` | `190c8d89c19cc38ce3ce249a1367c7e9b11d6bfbafee5509430a9585f545659f` | 参考文件；可选依赖组与 checks 镜像边界先例 |
| `docs/adr/0047-m1-browser-isolated-environment.md` | `5ff75245f64f432993328687798e03b7c5838cf6e79ba773a1f9efb940bfb760` | 参考文件；环境 Ready 范围与复核先例 |
| `docs/test-reports/m1-browser-environment-readiness-2026-12-15.md` | `faa4c8bc8a65b3d93310726de731b2d49cd9ffa563a38047be7e838072a2ab84` | 参考文件；环境探测与 Ready 记录先例 |

## 2. 复核要点

1. **哈希与证据链**：四份证据/ADR 及 ADR-0050 r4 的 SHA-256 与任务给定逐字一致；metadata 的 `output_sha256`、`script_sha256` 与实际文件哈希一致；JSON 与 metadata 的 `started_utc`/`finished_utc` 均为 `2026-12-16T05:04:35.362475+00:00` 至 `2026-12-16T05:04:50.719697+00:00`，`exit_code=0`，`checks_total=22`、`checks_passed=22`、`all_checks_passed=true`，逐项 `ok` 均为 true；镜像 ID 与 repo digest 均为 `sha256:a81d043930e51745522bd5c430961cf8286f0a23f0a9a2a6e0108f7ea71b0902`、平台 `linux/arm64`，与 ADR 表述一致；容器参数仅在 `MYSQL_ROOT_PASSWORD` 处脱敏，JSON 与 metadata 的脱敏参数一致，未泄露凭据；探针脚本只使用硬编码合成凭据与 `synthetic_ingest` 临时库，仅导入标准库、`pymysql`、`cryptography`，未导入 `shadow_rpa` 实现模块，未读取环境变量、仓库秘密或 `.legacy`，除证据 JSON 输出外无仓库写操作；容器在 `finally` 中 `docker stop`。项目 `pyproject.toml`/`poetry.lock` 在探针日期未被修改，当前 `.venv` 与 `poetry.lock` 也未见 `pymysql`/`cryptography` 安装项，支持“临时 venv 未改项目环境”的表述；但 JSON 的 `project_venv_touched=false` 是脚本硬编码值而非实测结果，且未记录变更前后文件哈希。
2. **环境实测覆盖**：JSON 的 22 项检查实质支撑 ADR-0051 §1 表格的核心声明：服务版本 `8.4.13`；就绪 `attempts=8`、`seconds=7.187`；`sql_mode` 含 `STRICT_TRANS_TABLES` 等完整字符串且 `NOT NULL` 返回 1048、CHECK 返回 3819；服务端 `utf8mb4`/`utf8mb4_0900_ai_ci`，表/列显式 `utf8mb4_bin` 且 `SYN-Shop-A`/`syn-shop-a` 并存、精确查询命中 1 行（`exact=1,total=2`）；`DECIMAL(20,4)` 最大值、`DATETIME(6)` 微秒与 `JSON` 中文往返；CHECK 负金额/超范围、`NOT NULL`、UNIQUE 1062、FK 1452；会话 `+00:00`/`READ-COMMITTED`/`innodb_lock_wait_timeout=10` 生效；行锁等待 1205 耗时 `1.003s`；反向加锁观察到 1213（`[null, 1213]`）；`ON DUPLICATE KEY UPDATE count = count` 保持 `count=0` 与原 `updated_at`；`ROLLBACK` 后行不可见；`UTC_TIMESTAMP(6)` 与宿主 UTC 偏差 `0.001s`；新建应用用户插件为 `caching_sha2_password` 且 PyMySQL 1.2.4 + cryptography 51.0.1 连接成功；`docker restart` 退出 0、`StartedAt` 变化、重启后 `attempts=2/1.029s` 就绪且已提交行 `12.3000`/`DATETIME(6)` 可读。未发现将未覆盖的核心环境能力写成已覆盖；但存在少量表述精度问题（见第 3 节 R2/R3）。
3. **驱动依赖决策**：`PyMySQL==1.2.4` + `cryptography==51.0.1`（传递 `cffi==2.1.1`、`pycparser==3.12`）作为可选 Poetry `control` 组而非 `main`，与 ADR-0003 的 `control` 组职责一致；`Dockerfile` 的 `poetry install --only main` checks 镜像不安装该组，checks 镜像行为不变；ADR-0050 r4 已补充 `mysql_store`/`migrations` 顶层不得导入驱动、缺驱动时 `MigrationError("MIGRATION_FAILED", ...)` 与 `INGESTION_STORAGE_FAILED` 的懒加载条款，与 ADR-0051 §2 一致。当前项目 `pyproject.toml` 尚无 `control` 组、`poetry.lock`/`.venv` 未安装这四个包，符合“探针阶段未改动、依赖变更须在环境复核通过后执行”的表述；未发现未经授权安装项目依赖、创建持久基础设施或安全/合规问题。
4. **隔离与安全边界**：容器仅绑定 `127.0.0.1:49818:3306`（动态端口）、使用合成凭据与 `--rm`，探针结束时 `docker stop`；为验证重启持久性使用容器本地可写层而非只读根文件系统的取舍，已在 ADR-0051 §1 与 metadata `notes` 如实记录。ADR-0051 §4 清楚列出未运行/不宣称项：未实测 `INGESTION_COMMIT_UNKNOWN` 注入、1213 第二次死锁分支、x86_64/Windows、Linux 控制面镜像；未宣称生产 MySQL 配置、TLS、高可用/复制、备份恢复、容量、连接池或完整 AC/M1/生产验收。未发现越界宣称。
5. **门禁与状态**：`python3 tools/check_m0.py` 退出码 0，输出 `SUMMARY ok=331 warnings=1 failures=0`，markdown 相对链接检查 1797 条通过（唯一 warning 为 34 个计划测试路径在实现前缺失，属预期）；ADR-0051 文档链接有效。ADR-0051 仍为草案 r1（待本复核）；ADR-0050 r4 与测试计划 r4 仍标注待独立规格复审确认，环境 Ready 不应被理解为规格冻结或实现授权。

## 3. 问题分级

### 阻断（0）

无。

### 需修订（3）

- **R1：metadata 的 `wheel_sha256` 字段不是哈希值**。四个条目均为“downloaded from PyPI ... see `/tmp/m1-mysql-wheels` (not committed)”描述文本，字段名易被误读为已记录 wheel 完整性摘要；且 `/tmp` 目录未提交，无法仅凭仓库证据复核 wheel 字节。只读复核时 `/tmp/m1-mysql-wheels` 仍存在，可复算出实际摘要（`pymysql-1.2.4-py3-none-any.whl` `e169bed906168fffd0088925f45b3df024c2775c6fd128da0df773d47c458840`、`cryptography-51.0.1-cp311-abi3-macosx_11_0_arm64.whl` `bd30acaa76c9f3a0037cb2a9250558bf207b98b9fc97dc1322654986f8a789c2`、`cffi-2.1.1-cp312-cp312-macosx_11_0_arm64.whl` `f81b3b8f3d4e343550fa4baa0e479bba9f2d29ce9c2e9b51d1ce1718d7442fcf`、`pycparser-3.12-py3-none-any.whl` `a076f3f489b39b43ed13563a1dafe42447445bec2e294154ec5c57fcdda4c85e`）。建议将字段改为实际 SHA-256，或改名为 `wheel_source_note` 并明确“未提交、仅来源说明”；该问题不改变实测结论。
- **R2：ADR-0051 §1 个别实测表述超出 JSON 直接记录**。`DECIMAL(20,4)` 行写“精确往返（含 `0.0000`）”，但 JSON `decimal_datetime_json_roundtrip` 仅断言并记录 `9999999999999999.9999`，`0.0000` 仅在大小写唯一键用例中插入、未回读断言；就绪时间写“8 次重试，每次 1 秒”，JSON `attempts=8` 实际包含成功那一次尝试（7 次失败重试）；“以非 TLS TCP 连接成功”可由脚本 `connect()` 未传 `ssl` 参数推断，但 JSON 未记录 `Ssl_cipher`/TLS 状态。建议修订为与证据严格一致的措辞，或补充对应断言/记录。
- **R3：依赖决策中的依据表述超出已提交证据**。ADR-0051 §2 写“探针确认 `PyMySQL==1.2.4` 未声明 `cryptography` 为必需依赖”，但探针脚本未检查包元数据、也未做缺少 `cryptography` 的对照；同时写“PyPI 提供 macOS arm64 与 manylinux aarch64/x86_64 的 `cryptography`/`cffi` wheel”，而 metadata 仅记录 macOS arm64 wheel 下载，仓库内无 manylinux wheel 证据（§4 已正确声明未实测 x86_64/Linux 运行）。建议改为“依据 PyPI 元数据/后续锁安装验证”或将 manylinux 可用性收窄为待后续安装验证，并补充 `cffi`/`pycparser` 的实测记录位置说明。

### 非阻断（4）

- **N1**：JSON `project_venv_touched=false` 为脚本硬编码，非独立测量；虽然当前 `.venv`/`poetry.lock`/`pyproject.toml` 状态与修改时间支持未改动，建议后续探针记录变更前后哈希或移除该自证字段。
- **N2**：JSON `driver_probe_environment` 只记录 `pymysql`/`cryptography` 版本，`cffi==2.1.1`、`pycparser==3.12` 仅在 metadata 中列出；建议将四个包版本与安装来源统一记录在 JSON/metadata 同一处。
- **N3**：JSON 仅记录 `container_stop.exit_code=0`，未记录停止后容器不存在检查；`--rm` 语义下预期已移除，可补充 `docker ps/inspect` 负向检查。
- **N4**：ADR-0050 r4 与测试计划 r4 仍待独立规格复审确认；环境 Ready 结论仅覆盖环境前提，行为测试编写与 Red 观察应在规格冻结及 ADR-0051 §3.1 依赖锁定/安装步骤完成后进行。

## 4. 实际执行只读命令

- `shasum -a 256` 核对 ADR-0051、探针脚本/JSON/metadata、ADR-0050 r4 及参考 ADR-0003/0046/0047、浏览器环境报告哈希。
- `python3 tools/check_m0.py`（退出码 0；`SUMMARY ok=331 warnings=1 failures=0`；markdown 相对链接检查 1797 条通过）。
- 只读 `python3` 脚本解析探针 JSON 与 metadata：核对 22 项检查全 true、时间窗、退出码、输出/脚本 SHA-256、镜像 ID/平台、脱敏参数与重启记录一致性。
- `Read` 与 `grep`/`ls` 只读检查探针脚本静态行为（导入、文件写入、环境变量/秘密/`.legacy` 访问）、证据目录、测试计划 M20/M21、项目 `pyproject.toml`/`poetry.lock`/`.venv` 与 Dockerfile；`shasum -a 256 /tmp/m1-mysql-wheels/*.whl` 只读复算临时 wheel 摘要。

## 5. 结论

- 阻断项：0；需修订项：3；非阻断项：4。
- 结论：ADR-0051 的 MySQL 8.4.13 隔离环境与驱动依赖证据链满足环境 Ready 前提，**同意 M1 控制面订单摄取首切片环境进入 Ready（仅允许先编写行为测试并观察 Red）**；R1–R3 为证据元数据/表述修订项，不改变 0 阻断结论，建议在依赖锁定与行为测试前随 ADR 修订处理。
- 前提与边界：ADR-0051 §3.1 要求的 `pyproject.toml`/`poetry.lock` 依赖变更与 `poetry install --with control` 须在本环境复核通过后执行并记录；ADR-0050 r4 与测试计划 r4 仍须经独立规格复审确认冻结后方可进入实现。本结论不确认实现、行为测试通过、业务 AC、完整 M1 或生产验收，也不宣称生产 MySQL 配置、TLS、高可用、备份恢复或 x86_64/Linux 控制面部署。
