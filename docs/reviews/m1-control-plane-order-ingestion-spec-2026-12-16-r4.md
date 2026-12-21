# 独立规格复审：M1 控制面订单摄取端口与 MySQL 持久化合同与测试计划（r4 勘误复审，2026-12-16）

审查角色：独立规格审查角色（与开发/主代理分离）。本轮为 r4 勘误复审，只读核对，未编写或执行任何实现/测试代码，未读取 `.legacy/pre-rebuild/`，未安装依赖、创建容器/基础设施、提交、发布或发送消息；未修改任何源码或文档，仅写入本报告文件。本报告仅就规格文本一致性给出结论，不替代环境复核角色对 ADR-0051 证据链的独立审查。

## 1. 审查对象与哈希

以下 SHA-256 于 2026-12-16 以只读 `shasum -a 256` 计算，均与任务给定当前哈希一致：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0050-m1-control-plane-order-ingestion-contract.md`（草案 r4，审查对象） | `04247bc21d3682c0bed22f4903af67bcfa8ff63f0fa3512c35e19c171b48cce5` |
| `docs/test-plans/m1-control-plane-order-ingestion-v1.md`（草案 r4，审查对象） | `d4159ed0f2376b7f8cdc28a9b4fca2ab1ea01cd9eeba9fe21c2090a3bcba25b7` |
| `docs/adr/0051-m1-mysql-environment-and-dependency-decision.md`（草案 r1，关联） | `4f31d95f3393d6c6fb85c8b64e1efb2c8f8902e1827f984b58d835a0eeec572d` |
| `docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.json`（环境证据，关联） | `b49a3ca4fd591adb6ad517ec96e5d62791a04e1f67bb0aebe311ea3bceff6699` |
| `docs/reviews/m1-control-plane-order-ingestion-spec-2026-12-16-r3.md`（r3 报告，基线） | `b066d0e521a46bffeb4c2fc4d3757bfa23c96d4071403790a9b5e4656575cee7` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |

关联证据文件只读核对：探针脚本 `docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.py` 为 `e168352c5c6ad1a4293b658e0c7aaf6f74593575a4bf1bc2f237528a13982a0b`、元数据 `docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.metadata.json` 为 `918854d82a14589653b2fc6891e86ff6d67c189879d771a7fe691b7f97cd71db`，均与 ADR-0051 `:7` 引用一致。

- 三份文档（ADR-0050 r4、测试计划 r4、ADR-0051 r1）相对 Markdown 链接经只读解析均指向存在文件（含 r1/r2/r3 报告、ADR-0051 与探针脚本/JSON/元数据）。
- `python3 tools/check_m0.py` 只读执行通过：`SUMMARY ok=331 warnings=1 failures=0`（唯一 WARN 仍为 34 个 planned 测试路径尚未创建，符合 Red 前状态）。
- 当前 `pyproject.toml` 尚无 `control` 组/`pymysql`/`cryptography`，`Dockerfile:20` 为 `poetry install --only main --no-root --no-ansi`，与 ADR-0051 §2“规格冻结并获独立环境复核后再更新锁文件与安装 `control` 组、checks 镜像不变”的时序一致。

## 2. r4 改动核对表

| # | r4 改动 | 文本位置 | 核对结果 | 结论 |
| --- | --- | --- | --- | --- |
| 1 | 锁等待变量勘误：`lock_wait_timeout` → `innodb_lock_wait_timeout=10` | ADR-0050 `:116` 步骤 2、`:141` 故障映射；测试计划 `:59` M21、`:65` Green（M01–M21） | ADR `:116` 会话设置明确 `innodb_lock_wait_timeout=10`；`:141` 明确锁等待超时按 `INGESTION_STORAGE_FAILED` 处理并注明“r3 误写为元数据锁变量 `lock_wait_timeout`，ADR-0051 环境实测确认 InnoDB 行锁等待由 `innodb_lock_wait_timeout` 控制并返回 1205”。与 ADR-0051 `:19`（`SET SESSION ... innodb_lock_wait_timeout=10` 生效、查询返回 `10`）与 `:20`（`innodb_lock_wait_timeout=1` 约 1.003 秒返回 1205、明示 r3 勘误）一致。只读抽取探针 JSON：`/server/innodb_lock_wait_timeout=50`、`checks[18] lock_wait_timeout_1205` 为 `ok=true, detail={"code":1205,"elapsed_s":1.003}`、`checks[19] deadlock_1213_observed` 含 1213、`all_checks_passed=true`、22 项检查全部 `ok=true`，与 ADR-0051 §1 表及 r4 勘误口径一致。 | 准确、充分 |
| 2 | 新增测试计划 M21 锁等待超时映射场景 | 测试计划 `:59`、`:65` | 场景可执行且与 ADR 语义自洽：另一连接 `BEGIN; SELECT ... FOR UPDATE` 持有预置预算行锁（服务端默认 50s），`MySqlIngestionStore` 会话按步骤 2 设 10s；步骤 3 的 `INSERT ... ON DUPLICATE KEY UPDATE` 与随后的 `SELECT ... FOR UPDATE` 会命中该行锁，约 10 秒后返回 1205。1205 属步骤 3–8 的数据库异常、非 1213 死锁不重试、未到 `commit()` 阶段，故按 ADR `:141` 映射为 `INGESTION_STORAGE_FAILED`（非 `INGESTION_COMMIT_UNKNOWN`），`receipt is None`、`created_new_receipt is False`，符合 ADR §2.4“所有失败结果 `receipt=None`、`created_new_receipt=False`”。回滚后零写入成立：预算行保持预置值（预置行本身已提交、store 侧无任何成功写入），无新回执/幂等/订单/audit/outbox。释放锁后重试：预算行存在且 `receipt_count` 等于实际回执数（0=0），步骤 4/5 无记录，步骤 6 未满，步骤 7 插入三单，步骤 8 新回执/幂等/预算 +1，返回 `succeeded`、`created_new_receipt is True`，成立。8–25 秒窗口：10s 超时相对 8s 下限与 25s 上限均留足连接/查询与调度余量，同时能区分未设置会话变量（等待默认 50s，超出窗口）或超时值设错（低于 8s）的实现缺陷；未见与 `connect_timeout_ms`（仅连接阶段）、1213 单次重试或 `commit()` 语义冲突，无稳定性/超时矛盾。 | 准确、可执行 |
| 3 | 驱动懒加载补充（ADR §2.3 `:105`） | ADR-0050 `:105`；ADR-0051 §2 `:34`；测试计划 U01 `:26`、U07 `:32`、U08 `:33`、§1 `:16`、§3.1 `:63`、§3.2 `:64` | ADR `:105` 与 ADR-0051 `:34` 逐项一致：MySQL 驱动属可选 Poetry `control` 组；`mysql_store` 与 `migrations` 不得在模块导入时导入驱动；模块导入与纯值合同测试须在未安装驱动的主机/checks 镜像可用；驱动缺失时 `apply_migrations` 抛 `MigrationError("MIGRATION_FAILED", ...)`、`ingest` 返回 `INGESTION_STORAGE_FAILED`（不泄露底层异常文本）。与既有合同一致：`apply_migrations` 已规定连接/查询/DDL 失败统一抛 `MIGRATION_FAILED`，`ingest` 失败统一走固定错误码且不回显异常文本，无新增错误码。U01 `:26`（`__all__`/包根导出）、U07 `:32`（纯值合同）均不连接数据库、不要求驱动，可在无 `control` 组主机/checks 镜像通过；U08 `:33` 已对 `ingestion.py`/`mysql_store.py`/`migrations.py` 的导入集合做 AST 白名单/禁止项断言，形成“顶层不得导入驱动”的静态约束。Dockerfile `:20` `--only main` 不安装 `control` 组，与 ADR-0051 §2 `:33`“不加入 main、checks 镜像不变”一致。残留：测试计划未新增对“驱动缺失时 `MIGRATION_FAILED`/`INGESTION_STORAGE_FAILED`”分支的显式断言项，以及 §1 `:16`/§3.2 `:64`“缺驱动属环境 Red”与无驱动主机运行 U01/U07/U08 的关系未加注（见 N-01、N-04）；属非阻断覆盖/措辞建议。 | 一致、充分（有非阻断建议） |
| 4 | 是否仍需独立环境复核 ADR-0051 证据链 | ADR-0051 `:3` 状态“草案 r1（待独立环境复核）”；`:7-27` §1；`:40` §3.1 | 是，仍需独立环境复核角色另行审查。规格文本层核对：ADR-0051 引用的脚本/JSON/元数据哈希、镜像 digest `sha256:a81d0439…b0902`、服务版本 `8.4.13`、22 项检查全部通过、`sql_mode` 字符串、锁等待 1205（`elapsed_s=1.003`）、死锁 1213、服务端默认 `innodb_lock_wait_timeout=50`、`caching_sha2_password`、重启持久性等，与探针 JSON 只读抽取值一致，无规格内矛盾。证据链完整性（脚本未篡改、时间窗与元数据、未修改 `pyproject.toml`/`poetry.lock`/`.venv`、容器生命周期）由环境复核角色独立核验，本报告不作替代结论。 | 仍需独立环境复核；规格文本引用一致 |
| 5 | r3 冻结内容未被意外改动 | ADR-0050 全文、测试计划全文（对比 r3 报告所述条款） | 与 r3 报告逐节对照，r4 实际差异仅限：版本/状态标记（r4、新增 ADR-0051 链接与报告引用）、ADR `:105` 懒加载条款、`:116` 步骤 2 变量名、`:141` 故障映射勘误说明、`:187` ADR-0051 由“待创建”改为链接、测试计划 `:59` 新增 M21 行、`:65` Green 改 M01–M21。r3 冻结条款（§2.1 API/字段/校验、§2.2 摘要与固定向量、§2.3 公开面/`MigrationError` 无 `to_dict()`、§2.4 10 个错误码、§2.5 步骤 3–9/预算/幂等/批复用/版本比较/回滚/1213 重试/commit-unknown、§3 7 张表与全列显式 `NOT NULL`/迁移公式、§5 边界、§6 受保护输入维护、§7 不宣称项；测试计划 §1 输入与摘要向量、U01–U08、M01–M20、§3.4 清单计数与断言维护、§4 `not_run`）均与 r3 一致，未见意外改动。r3 非阻断建议 N-01–N-05 中 N-01/N-04/N-05 未采纳（仍非阻断），N-02/N-03 对应本轮 N-03/N-02。 | 未发现意外改动 |

## 3. 新发现问题

### 阻断（冻结前必须修订）

无。

### 需修订（冻结前应修订）

无。

### 非阻断建议（不影响 0 阻断结论）

1. **N-01｜驱动缺失分支缺少显式测试断言项**：ADR-0050 r4 `:105` 规定驱动缺失时 `apply_migrations` 抛 `MigrationError("MIGRATION_FAILED", ...)`、`ingest` 返回 `INGESTION_STORAGE_FAILED`（不泄露底层异常文本）；测试计划 U01–U08 尚无对该分支的显式断言或场景编号，目前仅由 U01/U07（无驱动主机可运行）、U08（AST 禁止顶层导入驱动）间接约束，“模块导入不要求驱动”亦为隐性要求。建议在 U07/U08 增补“在未安装 `control` 组环境执行 U01/U07/U08 通过”的明确说明，并明确驱动缺失时 `MIGRATION_FAILED`/`INGESTION_STORAGE_FAILED` 分支的验证归属（可在无驱动单元环境直接断言，或在 §4 `not_run` 声明由静态复核确认）。不改变合同，不影响 r4 冻结。
2. **N-02｜§3.1 环境 Ready 清单未显式列 `sql_mode`**（r3 N-03 遗留）：测试计划 `:63` 的环境 Ready 清单仅写“版本/排序规则/事务能力实测”，而 M02 `:40` 注明 NULL 拒绝依赖严格 SQL 模式且 ADR-0051 已记录实测 `sql_mode`（`:15` 含 `STRICT_TRANS_TABLES`）。建议清单补“含 `sql_mode`（至少 `STRICT_TRANS_TABLES`）”，使 M02 环境前置显式可核验。
3. **N-03｜U08 末句仍硬编码 `pymysql`**（r3 N-02 遗留）：测试计划 `:33` 末句“既有模块不导入 `shadow_rpa.control` 或 `pymysql`”与同条前文“包名由 ADR-0051 锁定后写入断言”措辞不完全统一。ADR-0051 §2 已锁定 `PyMySQL==1.2.4`，可保留 `pymysql`，但建议统一为“ADR-0051 锁定的 MySQL 驱动（`pymysql`）”。
4. **N-04｜Red 阶段“缺驱动不算业务 Red”可加限定**：ADR-0050 `:188` 与测试计划 `:16`/`:64` 写“缺驱动/缺数据库/权限错误不算业务 Red”，与 r4 `:105` 驱动缺失时返回 `MIGRATION_FAILED`/`INGESTION_STORAGE_FAILED` 的运行时合同并不矛盾（前者针对目标模块缺失时的 Red 观察阶段，后者针对实现完成后的运行时行为），但建议加半句限定“Red 观察阶段的缺驱动环境失败”，并注明“未安装 `control` 组时 U01/U07/U08 仍须可运行通过”，避免误读为未安装驱动时单元测试应失败。
5. **N-05｜M21 细节说明可补强**：测试计划 `:59` 可补充两点：其一，另一连接持有预算行锁后，store 步骤 3 的 `INSERT ... ON DUPLICATE KEY UPDATE` 与 `SELECT ... FOR UPDATE` 均会命中该行锁；其二，8–25 秒窗口应自 `MySqlIngestionStore.ingest` 调用开始计时（本地连接建立耗时应远小于上下限余量），并说明若实现未设置会话变量则会等待服务端默认 50 秒而超出窗口，这正是该场景要捕获的缺陷。M21 依赖驱动直连辅助预置/持锁，属测试计划 `:14` 已允许的测试辅助范围，且未与 §4 `not_run` 冲突。

## 4. 其余重点核对

- **错误码与错误映射**：10 个固定错误码集合未变（ADR `:114`）；锁等待 1205 归入 `INGESTION_STORAGE_FAILED`、不触发 1213 单次重试、不进入 `INGESTION_COMMIT_UNKNOWN`，与 `:138-141` 故障映射及 M18/M21 一致；`commit()` 阶段异常（含 1213）→ `INGESTION_COMMIT_UNKNOWN` 且不重试的语义未被 r4 改动。
- **固定摘要向量与 fixture**：测试计划 `:9-11` 常量（payload 2163、`content_sha256=49243052…55806`、`request_sha256=2d5f1fee…10657`）与 fixture 哈希 `342e4e03…` 均未改动，与 r1–r3 独立复算结论一致；`repeat_run` 的 `expected_latest_provenance` 与 M11 兼容性未被 r4 触碰。
- **表结构、迁移与受保护输入**：7 张表定义、全列显式 `NOT NULL`、迁移校验和公式、v1 `name="v1_order_ingestion_schema"` 与 6 张业务表语句集合均未变；测试计划 §3.4 `:66-70` 的 budget v7 63/26→v8 67/30、handoff v7 49/26→v8 53/30、budget `len(m['sha256'])` 63→67、safety_incident `len(PROTECTED_INPUTS)` 29→33、4 个内嵌 42/33/41/39 与第 7 个 17 路径均与 r3 一致，未受 r4 影响。
- **门禁与不夸大声明**：ADR §6 `:187-190` 与测试计划 §3 `:63-71` 的 Ready→Red→Green→独立复核门禁顺序未变；§4 `:75-79` 的 `not_run`（`INGESTION_COMMIT_UNKNOWN` 故障注入、不可达分支、1213 二次死锁）与不宣称完整 AC/trace、B11、M1 或生产验收口径未变；ADR-0051 §4 `:48-51` 明确 `innodb_lock_wait_timeout=10` 仅为本地合成值、未验证生产 MySQL/TLS/HA/容量/高并发，未发现夸大声明。
- **安全/合规边界**：r4 新增条款要求驱动缺失时不泄露底层异常文本，与既有“错误消息/`repr` 不回显订单原始字段、SQL、密码、DSN 或异常文本”一致；ADR-0051 探针仅使用合成凭据与临时数据库、不读取仓库秘密、未修改 `pyproject.toml`/`poetry.lock`/`.venv`（当前仓库状态与之相符）；未发现新增基础设施、未批准依赖、动态执行或敏感值回显设计。
- **文档链接与工具**：三份文档相对链接全部存在；`python3 tools/check_m0.py` 通过（ok=331/warnings=1/failures=0）。

## 5. 实际执行的只读命令

- `shasum -a 256 docs/adr/0050-… docs/test-plans/m1-control-plane-order-ingestion-v1.md docs/adr/0051-… docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.json docs/reviews/…-r3.md docs/test-fixtures/controlled-browser-v1.json`
- `Read` / `sed -n` / `cat -n` 只读查看 ADR-0050 r4、测试计划 r4、ADR-0051 r1、r3 报告、`Dockerfile`、`pyproject.toml` 相关行
- `python3 tools/check_m0.py`（只读执行，ok=331/warnings=1/failures=0）
- 只读 Python 脚本解析三份文档相对 Markdown 链接目标是否存在（全部存在）
- 只读 Python 脚本解析探针 JSON：`all_checks_passed=true`、`len(checks)=22` 且全部 `ok=true`、`server.innodb_lock_wait_timeout=50`、`checks[2] strict_sql_mode`、`checks[3] deadlock_detection_on=1`、`checks[18] lock_wait_timeout_1205`（code 1205, elapsed 1.003s）、`checks[19] deadlock_1213_observed`（1213）、`image` digest；并计算探针脚本/元数据 SHA-256
- 未运行测试套件、未安装依赖、未创建容器/基础设施、未提交；未读取 `.legacy/pre-rebuild/`

## 6. 明确结论

- **阻断：0；需修订：0；非阻断建议：5（N-01–N-05）。**
- r4 三项改动（`innodb_lock_wait_timeout=10` 勘误与 M21、驱动懒加载条款、ADR-0051 链接与证据引用）均准确、充分，未引入新矛盾、失效链接、不可执行断言或超时/稳定性问题；r3 冻结内容未被意外改动（差异仅限声明的 r4 改动与版本标记）。
- **同意以 r4 作为 r3 冻结文本的勘误补充**（r3 0 阻断冻结结论在 r4 下继续成立），**允许在 ADR-0051 经独立环境复核角色复核通过（0 阻断）并完成 `pyproject.toml`/`poetry.lock` 依赖变更与 `poetry install --with control`、取得环境 Ready 后进入 Red 阶段**。ADR-0051 证据链仍需独立环境复核；本结论仅限规格文本一致性，不构成对探针证据链、实现或生产的验收。
