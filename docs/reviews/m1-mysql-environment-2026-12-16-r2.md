# 独立环境复核：M1 MySQL 8.4 环境与驱动依赖证据（ADR-0051 r2，2026-12-16）

复核角色：独立环境复核（与开发/测试角色分离）。复核对象：[ADR-0051](../adr/0051-m1-mysql-environment-and-dependency-decision.md) 草案 r2 及其探针脚本/JSON/元数据证据链，对照 [r1 复核报告](m1-mysql-environment-2026-12-16.md)、[ADR-0050](../adr/0050-m1-control-plane-order-ingestion-contract.md) r4、[r4 规格复审报告](m1-control-plane-order-ingestion-spec-2026-12-16-r4.md)、`pyproject.toml`、`poetry.lock`、`Dockerfile` 与项目 `.venv`。本轮只读核对，仅写入本报告；未修改任何源码、测试、ADR、证据、其他报告或 Git 状态，未创建 commit、未发布、未发送消息、未下载/安装依赖、未创建容器；未读取/执行/修改 `.legacy/pre-rebuild/`。本复核只确认环境与驱动依赖决策，不确认实现、行为测试通过、业务 AC、M1 或生产验收。

## 1. 复核范围与方法

### 1.1 被审文件与哈希（只读 `shasum -a 256`）

| 文件 | 实际 SHA-256 | 核对 |
| --- | --- | --- |
| `docs/adr/0051-m1-mysql-environment-and-dependency-decision.md`（r2） | `b7aa616693483c55e6efc4ffa971331ad3d10f4f1d5b544795bab2db4ee24d5d` | 与任务给定一致 |
| `docs/reviews/m1-mysql-environment-2026-12-16.md`（r1 报告） | `697c4449ab258dd11c999b9e9d69950a666fe3e23adabd7c4a87f9b030b5a0a9` | 与任务给定一致 |
| `docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.py` | `78726f26b238aca2e38f2de44104c0be1145b57116112e0f3a4719cee7281ce0` | 与 ADR/metadata 引用一致 |
| `docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.json` | `9c862d1c9232f59ee7a5964215ab60c38608d055b6dcf49b0c3dcaa099216a26` | 与 ADR/metadata `output_sha256` 一致 |
| `docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.metadata.json` | `6752b66c222818fd78f69979b72371a39a5c4aeb4a3f0a31a680f479234801ca` | 与 ADR 引用一致 |
| `pyproject.toml` | `2b12de7f7c9784bec0368222e3124ba539f286a249d84470b7409d67d0dae49b` | 与任务给定一致 |
| `poetry.lock` | `806e00e4da1805e0483e13ba4dd1d86dafb91ce41dcf6269bd5eee3bfe0a9979` | 与任务给定一致 |
| `Dockerfile` | `08ab2d15dcba4d1b517bc5e27d8626f195675ac275af6cf454df9a379c4b755a` | `poetry install --only main --no-root --no-ansi` 未变 |
| `docs/reviews/m1-control-plane-order-ingestion-spec-2026-12-16-r4.md` | `c2b58a5d0c6c9d21506284e9f4a19b572715533fb14bdd67cba187d225ed480b` | r4 规格复审报告存在且 0 阻断 |

### 1.2 实际执行的只读命令与结果

- `git status --short`：仅查看状态，输出为仓库既有的大量修改/未跟踪文件；本轮复核未改动除本报告外的任何路径。
- `shasum -a 256 <上述文件>`：结果见 1.1；同时核对 ADR 内相对 Markdown 链接目标全部存在。
- `python3 tools/check_m0.py`：退出码 0，`SUMMARY ok=339 warnings=1 failures=0`（唯一 WARN 为 33 个 planned 测试路径尚未创建；ok 数较 r1 的 331 增加，源于新增文档/测试，无失败）。
- `/Users/jj/.local/bin/poetry check --lock`（Poetry 2.5.1）：输出 `All set!`，退出码 0；执行前后 `pyproject.toml`/`poetry.lock` 哈希不变。
- `.venv/bin/python` 调用 `importlib.metadata.version`：`PyMySQL 1.2.4`、`cryptography 51.0.1`、`cffi 2.1.1`、`pycparser 3.12`；`importlib.metadata.requires("PyMySQL")` 返回 `['cryptography>=46.0.7; extra == "rsa"', 'PyNaCl>=1.6.2; extra == "ed25519"']`，与 JSON 一致。
- 只读 Python 脚本解析探针 JSON 与 metadata：核对 28 项 `checks` 全为 `ok=true`、`all_checks_passed=true`；JSON/metadata 时间窗均为 `2026-12-16T05:08:41.382716+00:00` 至 `2026-12-16T05:08:56.688840+00:00`；`exit_code=0`；metadata `checks_total=28`、`checks_passed=28`；`output_sha256`/`script_sha256` 与实际文件哈希一致；`project_environment_before == project_environment_after` 且 `project_environment_unchanged=true`；`container_stop.remaining_container_names=[]`；`server`、`image`、`restart`、`connection_tls`、明文对照、28 项明细与 ADR §1 逐项比对（发现 2 处不一致，见第 4 节）。
- `shasum -a 256 /tmp/m1-mysql-wheels/*.whl`（只读）：目录仍存在，四个 wheel 实际摘要与 metadata `wheel_sha256` 及 `poetry.lock` 对应文件哈希完全一致。
- `Read` 只读查看 ADR-0051 r2、r1 报告、探针脚本/JSON/metadata、`pyproject.toml`、`Dockerfile`、r4 规格复审报告；`grep` 静态检查探针脚本导入与文件读写（仅标准库 + `pymysql`/`cryptography`，仅读取项目 `pyproject.toml`/`poetry.lock` 计算哈希并写证据 JSON，未读取环境变量/仓库秘密/`.legacy`，未导入 `shadow_rpa` 实现模块）。
- 只读查看 `/tmp/m1-mysql-wheels/crypto.json`、`cffi.json` 缓存以核对 manylinux 表述（未修改）。

## 2. R1–R3 与 N1–N4 逐项关闭情况

| 编号 | r1 问题 | r2 核对结果 | 状态 |
| --- | --- | --- | --- |
| R1 | metadata `wheel_sha256` 非哈希 | 四个字段均为 64 位小写十六进制 SHA-256（正则校验通过）；只读复算 `/tmp/m1-mysql-wheels` 四个 wheel 得 `e169bed9…8840`、`bd30acaa…89c2`、`f81b3b8f…4fcf`、`a076f3f4…c85e`，与 metadata 及 `poetry.lock` 中对应文件哈希逐字一致；另有独立 `wheel_source_note` 说明来源与“未入库、探针时本地计算”。 | **已关闭** |
| R2 | ADR §1 表述超出 JSON | 主要问题已修订：`0.0000` 新增独立 `decimal_zero_roundtrip` 检查（`ok=true, detail="0.0000"`）；就绪明确“attempts=8，含成功那次；7 次失败后成功”；默认 TLS 记录 `Ssl_cipher=TLS_AES_256_GCM_SHA384`，`ssl_disabled=True` 无 `cryptography` 失败（退出码 1、`RuntimeError`）与安装后成功（`ssl_cipher=""`、`select_1=true`）均入 JSON。逐项比对 MySQL 8.4.13、`sql_mode`、`utf8mb4`/`utf8mb4_0900_ai_ci`、`DECIMAL(20,4)` 含 `0.0000` 回读、`DATETIME(6)`、JSON 中文往返、CHECK 3819（负金额/超范围）、NOT NULL 1048、UNIQUE 1062、FK 1452、会话 `+00:00`/`READ-COMMITTED`/`10`、`innodb_lock_wait_timeout=1` 返回 1205、反向加锁 1213、`ON DUPLICATE KEY UPDATE count=count` 保持 `count=0` 与 `updated_at=2026-12-02T01:02:03.456789`、回滚不可见、`UTC_TIMESTAMP(6)` 偏差 0.001s、`caching_sha2_password`、`docker restart` 退出 0/`StartedAt` 变化/重启后 `attempts=2, 1.044s`/`persisted_row=["12.3000","2026-12-02T00:00:00.123456"]`、容器移除、项目环境前后哈希不变、就绪 `attempts=8` 含成功，均与 JSON 一致。**残留**：ADR §1 `:20` 写“约 1.003 秒返回 1205”，JSON `lock_wait_timeout_1205.detail.elapsed_s=1.002`（见 R-01）。 | **部分关闭（留 R-01）** |
| R3 | 依赖依据表述超出证据 | JSON `pymysql_requires_dist` 确由脚本 `importlib.metadata.requires("PyMySQL")` 实测生成（脚本 `:119`），值与当前 `.venv` 元数据一致；ADR §2 已引用该 `requires_dist` 并明确 `cryptography` 仅属 `rsa` extra；manylinux 表述已收窄为“PyPI 索引查询时列出…本切片仅实测 macOS arm64 下载与安装，manylinux 可用性待后续 Linux 环境安装验证”，§4 亦声明未实测 Linux/x86_64 运行，未过度宣称；`cffi`/`pycparser` 版本已同时记录在 JSON 与 metadata。 | **已关闭**（附 N-01） |
| N1 | `project_venv_touched=false` 硬编码、无前后哈希 | 脚本 `snapshot_project()` 记录 `pyproject.toml`/`poetry.lock` SHA-256 与 `.venv` 中 `pymysql`/`cryptography` 存在性，探针前后各快照一次并由脚本比较相等（`:567-571`）；JSON `before`/`after` 完全一致（`9ac4ed3d…`/`c9e18fe1…`，两包均 `false`），`project_environment_unchanged=true`。 | **已关闭** |
| N2 | `cffi`/`pycparser` 仅 metadata | JSON `driver_probe_environment.packages` 现含四包版本 `PyMySQL 1.2.4`、`cryptography 51.0.1`、`cffi 2.1.1`、`pycparser 3.12`，与 metadata 及 `.venv`/`poetry.lock` 一致。 | **已关闭** |
| N3 | 容器移除未检查 | 脚本 `finally` 中 `docker stop` 后执行 `docker ps -a --filter name=^…$` 负向检查，JSON `container_removed_after_stop` `ok=true, detail.exit_code=0, remaining_container_names=[]`，ADR §1 已引用。 | **已关闭** |
| N4 | r4 规格复审待确认 | `docs/reviews/m1-control-plane-order-ingestion-spec-2026-12-16-r4.md` 存在，结论为阻断 0、需修订 0、非阻断 5，同意 r4 作为 r3 勘误补充并允许在 ADR-0051 环境复核 0 阻断及依赖变更/安装后进入 Red。 | **已关闭** |

## 3. 依赖决策与当前仓库状态核对

- `pyproject.toml:17-22` 存在 `[tool.poetry.group.control]` 且 `optional = true`，依赖仅 `pymysql = "1.2.4"`、`cryptography = "51.0.1"`；未加入 `main`、`agent` 或 `core`。`poetry.lock` 中 `pymysql`、`cryptography`、`cffi`、`pycparser` 的 `groups` 均为 `["control"]`，`jsonschema`/`referencing` 仍为 `main`，`playwright` 仍为 `agent`。
- `poetry check --lock` 输出 `All set!`（退出码 0）；项目 `.venv` 四包版本（1.2.4/51.0.1/2.1.1/3.12）与 `poetry.lock` 和 ADR §1/§2 完全一致。
- `Dockerfile:19-20` 保持 `poetry check --lock && poetry install --only main --no-root --no-ansi`，checks 镜像不安装 `control` 组，与 ADR §2 一致。
- 探针期间项目哈希（`pyproject.toml 9ac4ed3d…`、`poetry.lock c9e18fe1…`）与当前仓库哈希（`2b12de7f…`、`806e00e4…`）不同，系探针后按依赖决策更新；探针 JSON/metadata 的 before/after 自身一致，ADR 仅声称探针未修改项目文件，未声称当前文件仍为探针时哈希。
- ADR §4 明确列出未运行/不宣称项（未实测 x86_64/Windows/Linux 集成、未验证生产 MySQL/TLS/HA/备份/容量/高并发、未注入 `INGESTION_COMMIT_UNKNOWN` 或 1213 二次死锁、不宣称完整 AC/M1/生产验收），未发现生产验收或未实测项的越界宣称。

## 4. 新发现问题

### 阻断（0）

无。

### 需修订（2）

- **R-01｜ADR §1 锁等待耗时与 JSON 不一致**：ADR-0051 r2 `:20` 写“`innodb_lock_wait_timeout=1` 约 1.003 秒返回 1205”，但 r2 JSON `checks[lock_wait_timeout_1205].detail.elapsed_s` 为 `1.002`（脚本 `round(..., 3)` 实测值）。建议改为“约 1.002 秒”或“约 1 秒”，使表述与 r2 证据严格一致；不改变 1205 可观察性的结论。
- **R-02｜metadata 容器端口与 JSON 不一致**：metadata `docker.container_run_args_redacted` 中端口为 `127.0.0.1:49818:3306`，而 r2 JSON `container_run_args_redacted` 与 `container_port` 均为 `50134`（疑为沿用 r1 旧值）。metadata 的时间窗、退出码、`output_sha256`/`script_sha256`、28 项检查计数与 JSON 均一致，仅该脱敏参数不一致；建议订正 metadata 端口为 `50134`，并同步更新 ADR §1 引用的 metadata SHA-256 后重新核对。

### 非阻断（3）

- **N-01｜manylinux 索引查询记录未入库**：ADR §2 已收窄为“PyPI 索引查询时列出…未实测”，表述本身无过度宣称；`poetry.lock` 也记录了 `cryptography`/`cffi` 的 manylinux 文件哈希，且只读查看 `/tmp/m1-mysql-wheels/crypto.json`、`cffi.json` 缓存确含 manylinux aarch64/x86_64 文件名，但这些查询缓存未提交。建议在 metadata/后续记录中注明索引来源，或将措辞改为“依据 PyPI 索引/`poetry.lock` 列出，未实测”。
- **N-02｜“未校验证书”为脚本推断项**：ADR §1 称默认 TLS“未校验证书”，JSON 记录了 `Ssl_cipher`/`tls_used`，但未单独记录 `ssl_verify_cert`/`ssl_verify_identity` 状态；该结论可由探针 `connect()` 未传任何 `ssl` 校验参数及 PyMySQL 默认行为推断。建议后续探针如再运行可显式记录校验状态，不影响当前 TLS 机会性协商与明文回退结论。
- **N-03｜流程时序记录建议**：当前 `pyproject.toml`/`poetry.lock` 变更（文件时间 13:17）及 `tests/unit/test_order_ingestion_contract.py`、`tests/integration/test_mysql_business_idempotency.py`、实现报告（13:22–13:41）均晚于 r1 环境 Ready（13:07）但早于本次 r2 复核确认；依赖内容与 ADR §2 决策一致，且 r1 已给出 0 阻断环境 Ready。建议后续文档如实记录实际门禁顺序，避免将 r2 表述为依赖变更/实现的前置条件；不影响本次环境与依赖决策结论。

## 5. 明确结论

- 计数：**阻断 0；需修订 2（R-01、R-02）；非阻断 3（N-01–N-03）**。r1 的 R1、R3 与 N1–N4 已关闭；R2 除 R-01 数值残留外均已修订关闭。
- 结论：**0 阻断，同意确认 ADR-0051 r2 的 MySQL 8.4.13 隔离环境 Ready 与驱动依赖决策**（`control` 可选组固定 `PyMySQL==1.2.4` 与 `cryptography==51.0.1`，传递锁定 `cffi==2.1.1`、`pycparser==3.12`，不进入 `main`，checks 镜像保持 `--only main`；`poetry check --lock` 通过且 `.venv` 版本与 lock 一致）。
- 条件与边界：R-01、R-02 为证据表述/元数据一致性需修订项，不构成阻断，建议在后续文档/证据冻结前订正；若修改 metadata 文件，须同步更新 ADR §1 引用哈希。本结论仅限环境与依赖决策，不确认实现、行为测试通过、业务 AC、完整 M1 或生产验收，也不宣称生产 MySQL 配置、TLS、高可用、备份恢复或 x86_64/Linux 控制面部署。
