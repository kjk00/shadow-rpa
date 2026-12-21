# 独立规格复审：M1 控制面订单摄取端口与 MySQL 持久化合同与测试计划（r2，2026-12-16）

审查角色：独立规格审查角色（与开发/主代理分离）。本轮只读复审，未编写或执行任何实现/测试代码，未读取 `.legacy/pre-rebuild/`，未安装依赖、创建基础设施、提交、发布或发送消息；未修改任何源码或文档，仅写入本报告文件。

## 1. 审查对象与哈希

以下 SHA-256 于 2026-12-16 以只读 `shasum -a 256` 计算，两份审查对象均与任务给定当前哈希一致：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0050-m1-control-plane-order-ingestion-contract.md`（草案 r2，审查对象） | `1cc90072356bff64805da2aa47ab47a0167ce1b9f61b1ce5beca066895cd29aa` |
| `docs/test-plans/m1-control-plane-order-ingestion-v1.md`（草案 r2，审查对象） | `fcd6a98828254e2df1871d34ec392966e45d8efc1df753b6c0f4fad86d695d6c` |
| `docs/reviews/m1-control-plane-order-ingestion-spec-2026-12-16.md`（r1 报告） | `e3be7f8526d54cc02fd352baeeac8ad0763aede232897911d54dfcf87202eff7` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `src/shadow_rpa/domain/orders.py` | `4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13` |
| `src/shadow_rpa/domain/common.py` | `5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de` |

- 两份 r2 文档的全部相对 Markdown 链接经只读解析均指向存在文件（含 r1 审查报告、ADR-0002/0003/0026/0043/0049 与 fixture）。
- `python3 tools/check_m0.py` 只读执行通过：`SUMMARY ok=329 warnings=1 failures=0`（唯一 WARN 为 34 个 planned 测试路径尚未创建，符合 Red 前状态）。
- `ADR-0051` 仍不存在，两份文档均以纯文本“待创建/由 ADR-0051 记录”引用，未写成已存在链接；`src/shadow_rpa/control` 尚不存在，符合 Red 前状态。

## 2. r1 问题关闭情况

### 2.1 阻断项（B-01–B-04）

| 编号 | 状态 | 核对结果 |
| --- | --- | --- |
| B-01（M17 矛盾） | 已关闭 | 测试计划 r2 `:55` 已改为：先成功入库 baseline 三单（原 tenant `1111…`/account `2222…`/attempt `4444…`）；再使用**原 tenant/account 与全新 `attempt_id`**（`99999999-9999-4999-8999-999999999999`，新 batch/key，该 `(tenant, new_attempt)` 预算行未建）提交 `SYN-O-001` 跨店变体（`shop_external_id="SYN-SHOP-002"`）与新订单 `SYN-O-004`。按 ADR §2.5 步骤 3，步骤 3 为该新 attempt 创建预算行（receipt_count=0 与实际 0 条一致），步骤 4/5 无 key/batch，步骤 6 预算未满，步骤 7 先按 `external_id` 升序处理 `SYN-O-001`：已存在订单行 platform/shop 为 `demo-commerce`/`SYN-SHOP-001`，与上下文 `SYN-SHOP-002` 不同，整批回滚返回 `DATA_VERSION_CONFLICT`，`SYN-O-004` 不插入、步骤 3 新建预算行随回滚消失；原 attempt 预算行及 baseline 三单/回执/幂等/audit/outbox 不受影响。断言可执行且与 ADR `:116-131` 一致。另提交含一条合法新订单与一条字段非法订单的批次，`ingest_order_batch` 在调用 port 前返回 `INVALID_INGESTION_INPUT`、该 attempt 零写入，亦成立。 |
| B-02（`MigrationError.to_dict()`） | 已关闭 | ADR r2 `:102` 明确 `MigrationError` 仅提供只读 `code` 与 `str(exc)==message`，且“不定义 `to_dict()`”；测试计划 r2 M19 `:57` 改为断言 `MigrationError` 的 `repr`/`str`/`code` 不含敏感值，U07 `:32` 不再要求 `to_dict()`。合同与测试一致。 |
| B-03（四个 raw 字符串） | 已关闭 | ADR r2 `:57` 改为“两个 raw 字符串（`source_created_at_raw`、`source_updated_at_raw`）为原生 `str` 长度 1..128”，与 `src/shadow_rpa/domain/orders.py:28,30` 的 `CanonicalOrder` 字段一致；测试计划 U03 `:28` 同步明确“两个 raw 字段 `source_created_at_raw`/`source_updated_at_raw` 空/129”。 |
| B-04（U07 `password` 异常类型） | 已关闭 | 测试计划 r2 U07 `:32` 已将“`password` 非 `str`”仅列入非原生类型 `TypeError` 断言；`ValueError` 越界清单仅保留 port/timeout/host/user/database，删除 password。与 ADR `:100` 一致。 |

### 2.2 需修订项（R-01–R-02）

| 编号 | 状态 | 核对结果 |
| --- | --- | --- |
| R-01（NOT NULL 与 M02 NULL 覆盖） | 已关闭 | ADR r2 `:148-158` 为全部必填列显式加 `NOT NULL`（仅 `audit_event.reason`/`evidence_ref` 与 `outbox_event.published_at` 保持显式 `NULL`），`:160` 明确“除显式 `NULL` 列外，所有列均为 `NOT NULL`；CHECK 与 UNIQUE 不允许通过 NULL 绕过”。7 张表检查无遗漏：`schema_migration`（name/checksum/applied_at）、`ingestion_attempt_budget`（tenant_id/attempt_id/receipt_count/updated_at）、`ingestion_receipt`（除 PK 外全部业务列/计数/confirmed_at）、`ingestion_idempotency`（全部列）、`order_record`（全部列）、`audit_event`（除 reason/evidence_ref）、`outbox_event`（除 published_at）均非空。测试计划 r2 M02 `:40` 增加 `entity`/`rejected_count`/各计数/`total_amount`/`scope`/`tenant_id` 等 NULL 插入被拒及键列 NULL 不绕过唯一性断言。与 M14 `:52` 预置 999 条合法回执/预算行的直接 SQL 兼容（需按“合法回执行”补齐所有 NOT NULL 列，见 N-06）。 |
| R-02（受保护输入维护说明） | 部分关闭，见新 R-01 | 测试计划 r2 §3.4 `:65-69` 已按实际拆分为：前 2 个读 v7 JSON 清单并新增 v8、中间 4 个内嵌 `PROTECTED_INPUTS` 在测试源码内更新并保留既有条目、第 7 个仅保护既有 17 个路径不扩表，机制说明与守卫源码基本一致。但 `:66` 的条目计数不准确（handoff v7 实际 49 条哈希而非 63 条），且未提及更新守卫测试中的硬编码长度断言（`test_attempt_receipt_budget_spec.py:238` 的 63、`test_safety_incident_spec.py:258` 的 29），按原文操作会导致规格测试失败，列为新 R-01。 |

### 2.3 非阻断建议（N-01–N-10）

| 编号 | 状态 | 核对结果 |
| --- | --- | --- |
| N-01（§2.2→§2.1 引用） | 已关闭 | ADR r2 `:76`、`:78` 均已改为 §2.1 校验；§2.2 仅用于摘要算法。 |
| N-02（`MySqlIngestionStore` 公开面措辞） | 已关闭 | ADR r2 `:104` 改为“除 `ingest` 外无其他公开属性/方法”，与 `OrderIngestionPort.ingest` 一致。 |
| N-03（迁移 checksum 定义） | 已关闭 | ADR r2 `:166` 冻结公式：对 `{"version": <int>, "name": <str>, "statements": [<按执行顺序的精确 SQL 字符串>]}` 以 `ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False` 编码后计算 SHA-256；v1 `name` 固定 `"v1_order_ingestion_schema"`、`statements` 固定为按序创建 6 张业务表的 `CREATE TABLE IF NOT EXISTS` 语句，`schema_migration` 由引导创建不计入，修改 v1 语句须升版本或修订 ADR；测试计划 r2 `:15` 与 M01 `:39` 不固定字面量，改断言 64 位小写十六进制、两独立空库同值、篡改触发 `MIGRATION_CHECKSUM_MISMATCH`。公式确定性充分，测试可执行；不固定 DDL 字面量属明确声明的取舍，可接受。 |
| N-04（U03 2 MiB 构造说明） | 已关闭 | 测试计划 r2 U03 `:28` 已区分合法固定格式字段（`currency`/`total_amount`/时间/`source_timezone`/UUID）与取满长度并用 3 字节 UTF-8 字符的长文本字段（`external_id`、`status`、两个 raw、`platform`、`shop_external_id`、`batch_id`、可选 `fixture_id`/`case_id`），注明缺省可选字段约 1.76 MB 不越界、需含最大长度 `fixture_id`/`case_id`；独立复算合法构造（500 条、最大长度、合法 IANA 时区）约 2.21–2.22 MB > 2,097,152 字节，可达。 |
| N-05（M08 UUID 混淆） | 已关闭 | 测试计划 r2 M08 `:46` 改用 `77777777-7777-4777-8777-777777777777`（新 tenant）与 `88888888-8888-4888-8888-888888888888`（新 account），并注明与 fixture `repeat_run` 的 `5555…`/`6666…` 无关；核对 fixture 中未出现 `7777…`/`8888…`，不冲突。 |
| N-06（`MigrationStatus.to_dict()` 与 repr 精确格式） | 已关闭 | ADR r2 `:101` 冻结 `MigrationStatus.to_dict()` 精确 2 键 `{"applied_versions": [<int>...], "current_version": <int>}`（`applied_versions` 为原生 `list`）；`:63` 冻结 `IngestionReceipt` `repr`/`str` 精确格式；`:74` 冻结 `IngestionResult` `repr`/`str` 精确格式（含单引号与 `None`/`True`/`False` 表示）。U04 `:29`、U05 `:30`、U07 `:32` 已同步精确断言。 |
| N-07（`migrations` 导入边界） | 已关闭（有残余测试建议，见新 N-04） | ADR r2 `:180` 明确 `shadow_rpa.control.migrations` 仅可导入标准库与锁定的 MySQL 驱动（如需），不得导入浏览器/采集/CLI/执行/工作流、`control.ingestion` 或 `control.mysql_store`，不得读取环境变量 DSN/密码；与 U08 的 AST 检查方向一致。U08 尚未断言 migrations 不导入 ingestion/mysql_store 及 mysql_store 的完整允许导入白名单，且硬编码 `pymysql`，列为非阻断建议。 |
| N-08（commit 阶段 1213 优先级） | 已关闭 | ADR r2 `:138` 明确 `commit()` 抛异常（含 1213）或提交阶段断开均不重试、不重放，返回 `INGESTION_COMMIT_UNKNOWN`；`:139` 明确 1213 单次整事务重试仅适用于步骤 2–8（`commit()` 发出前），第二次仍死锁返回 `INGESTION_STORAGE_FAILED`，其他错误与 commit 阶段异常不重试。与 `:136`、`:137` 及测试计划 `:77` `not_run` 一致。 |
| N-09（步骤 3 无操作更新子句与 `updated_at`） | 已关闭 | ADR r2 `:116` 冻结 `INSERT INTO ingestion_attempt_budget (tenant_id, attempt_id, receipt_count, updated_at) VALUES (%s, %s, 0, UTC_TIMESTAMP(6)) ON DUPLICATE KEY UPDATE receipt_count = receipt_count`（已存在时不改任何列含 `updated_at`）；`:131` 新 batch 步骤 8 同时更新 `receipt_count = receipt_count + 1` 与 `updated_at = UTC_TIMESTAMP(6)`。测试计划 r2 M04 `:42`、M05 `:43`、M07 `:45`、M09 `:47`、M12 `:50`、M15 `:53` 已同步断言预算行各列（含 `updated_at`）在重放/冲突/不一致场景不变。 |
| N-10（`MigrationError` 脱敏口径） | 已关闭 | ADR r2 `:102` 明确消息为固定/脱敏文本，不含密码、DSN、SQL、底层驱动异常原文或订单原始值；`:103`、`:108`、`:182` 与测试计划 M19 `:57` 一致。 |

## 3. 新发现问题

### 阻断（冻结前必须修订）

1. **B-01（r2 新）｜M11 的 provenance 期望表述与 fixture `expected_latest_provenance` 不兼容，按原文不可执行**
   - 位置：`docs/test-plans/m1-control-plane-order-ingestion-v1.md:49`（M11）、`:7`（§1 固定输入）；对照 `docs/test-fixtures/controlled-browser-v1.json:147-161`（`baseline.expected_receipts.repeat_run`）与 `docs/adr/0050-m1-control-plane-order-ingestion-contract.md:58`（§2.1 provenance 校验）。
   - 问题：M11 写“provenance 的 7 个必填字段与 `expected_latest_provenance` 逐项相等”。核对 fixture，`expected_latest_provenance` 的三条记录每条形如 `{"external_id": "SYN-O-001", "job_id": "5555…", "attempt_id": "6666…", "batch_id": "SYN-BATCH-002", "observed_at": "2026-12-02T01:00:00Z", "page": 1}`，只有 6 个键：其中 `job_id`、`attempt_id`、`batch_id`、`observed_at`、`page` 是 7 个必填 provenance 字段中的 5 个，**缺少 `platform` 与 `shop_external_id`**，且多出 `external_id`（fixture 用于按订单关联的投影键）。ADR §2.1 `:58` 要求 provenance 键集合“包含且仅包含”必填 7 键与可选 `fixture_id`/`case_id`，未知键 `external_id` 会被拒绝，缺少 `platform`/`shop_external_id` 也会被拒绝。因此按字面将 `expected_latest_provenance` 作为 provenance 期望或逐项比较 7 个必填字段均不可执行（缺键/未知键/校验失败），M11 的期望来源与断言需修正。此外 M11 未明确 repeat_run 的 tenant/account/platform/shop 取值；按 ADR 步骤 7，若要与 M03 已入库订单匹配为 unchanged，context 的 platform/shop 必须仍为 baseline identity 的 `demo-commerce`/`SYN-SHOP-001`，tenant/account 亦应为 `1111…`/`2222…`，否则会变成新订单或 `DATA_VERSION_CONFLICT`。
   - 修订建议：改写 M11 为：tenant/account/platform/shop 取 fixture `identity`（`1111…`/`2222…`/`demo-commerce`/`SYN-SHOP-001`），job/attempt/batch/observed_at 取 `repeat_run`（`5555…`/`6666…`/`SYN-BATCH-002`/`2026-12-02T01:00:00Z`），新 key；每条订单 provenance 的必填字段为 `platform="demo-commerce"`、`shop_external_id="SYN-SHOP-001"`、`job_id=5555…`、`attempt_id=6666…`、`observed_at="2026-12-02T01:00:00Z"`、`batch_id="SYN-BATCH-002"`、`page` 按 `expected_latest_provenance` 对应订单的 `page`（1/1/2）；可选 `fixture_id`/`case_id` 由测试显式构造并断言。断言时仅将 `expected_latest_provenance` 中的 `job_id`/`attempt_id`/`batch_id`/`observed_at`/`page` 五个 provenance 字段与数据库/请求逐项比较，`external_id` 仅作为行匹配键、不进入 provenance；其余计数/行数期望继续取自 fixture `repeat_run`。修订后 M11 可执行且期望独立于被测实现（fixture + baseline identity + 测试构造可选值）。

### 需修订（冻结前应修订）

1. **R-01（r2 新）｜§3.4 对两个 v7 清单的条目数描述不准确，且遗漏守卫测试的硬编码长度断言更新**
   - 位置：`docs/test-plans/m1-control-plane-order-ingestion-v1.md:66`（§3.4）；对照 `tests/spec/test_attempt_receipt_budget_spec.py:236-242`、`tests/spec/test_durable_rejection_handoff_spec.py:233-237`、`tests/spec/test_safety_incident_spec.py:258-262` 与 `docs/test-reports/evidence/s3-synthetic-row-shared-{budget,handoff}-successor-protected-inputs-v7-2026-12-16.json`。
   - 问题：测试计划写前 2 个测试“读取 v7 JSON 证据清单（63 条哈希/26 个 `exact_src_files`）”。实际核对：budget v7 清单为 63 条 `sha256`（26 条 `src/` + 37 条文档）与 26 个 `exact_src_files`；handoff v7 清单为 **49 条 `sha256`**（26 条 `src/` + 23 条文档）与 26 个 `exact_src_files`。纳入 4 个新 `src/shadow_rpa/control/*.py` 后，budget v8 应为 67 条哈希/30 个 `exact_src_files`，handoff v8 应为 53 条哈希/30 个 `exact_src_files`。此外 `test_attempt_receipt_budget_spec.py:238` 硬编码 `len(m['sha256']) == 63`，切换 v8 后必须改为 67；`test_safety_incident_spec.py:258` 硬编码 `len(PROTECTED_INPUTS) == 29`，按 §3.4 `:67` 在测试源码内加入 4 个新 `src` 文件后必须改为 33。测试计划仅写“更新这两个测试的清单引用”与“更新内嵌清单”，未提及这些硬编码长度断言，按原文执行会导致规格测试失败。其余 4 个内嵌守卫无长度断言，条目数分别为 rejected_batch_stop 38、safety_incident 29、step_service_linkage 37、terminal_attempt_cleanup 35，加入 4 个新 `src` 文件后分别为 42/33/41/39。
   - 修订建议：将 `:66` 改为“budget v7 为 63 条哈希/26 个 `exact_src_files`，handoff v7 为 49 条哈希/26 个 `exact_src_files`；新增 v8 后分别为 67/30 与 53/30，并更新 budget 测试的 `len(m['sha256'])` 断言为 67（若保留断言）”；在 `:67` 补充“同步更新 `test_safety_incident_spec.py` 的 `len(PROTECTED_INPUTS)` 断言为 33”，并说明其余内嵌守卫无硬编码长度断言。

### 非阻断建议（不影响问题分级结论）

1. **N-01｜U07 措辞小误**：测试计划 r2 `:32` 写“非原生类型（含 `password` 非 `str`、`bool` 计数等）抛 `TypeError`”，其中“`bool` 计数等”语义不清（U07 不涉及回执计数），建议改为“含 `password` 非 `str`、`bool` 等非原生 int”并明确 `port`/`connect_timeout_ms` 对 `bool` 抛 `TypeError`。
2. **N-02｜§1 版本类场景残留未使用变体**：测试计划 r2 `:13` 仍列“同版本同内容（业务字段与 `SYN-O-001` 相同……使用新 batch/observed_at/page/case_id 以改变 provenance）”，但 r2 已将 M11 改为 fixture `repeat_run` 三单场景，该单订单变体当前无测试编号引用；建议删除或注明仅作补充/备用，避免死定义。
3. **N-03｜M11 的测试顺序/前置状态依赖**：M11 `:49` 以“在 M03 之后”依赖 M03 已入库 baseline 三单（否则 `inserted_count` 会是 3 而非 0）；建议在测试计划中明确该前置条件由共享夹具/同一顺序测试流程保证，或由测试辅助在 M11 前显式确认/准备 M03 状态，避免集成测试方法执行顺序变化导致误失败。
4. **N-04｜U08 AST 检查未覆盖 ADR `:180` 的全部限制且硬编码驱动名**：U08 `:33` 未断言 `control/migrations.py` 不导入 `control.ingestion`/`control.mysql_store`（ADR `:180` 明确禁止），也未断言 `control/mysql_store.py` 仅导入允许模块（stdlib/ingestion/migrations/锁定驱动）；另外 U08 检查 `pymysql`，而 ADR-0051 尚未锁定驱动名（ADR-0003 称驱动经 ADR 补充）。建议在 ADR-0051 确定驱动后，将 U08 的禁止导入断言对齐 ADR `:178-181`（含 migrations 禁止导入项与 mysql_store 白名单/驱动包名）。
5. **N-05｜M02 NULL 拒绝依赖严格 SQL 模式与措辞澄清**：M02 `:40` 依赖 MySQL 对 `NOT NULL` 列显式插入 `NULL` 报错，MySQL 8.4 默认 `STRICT_TRANS_TABLES` 下成立，但非严格模式可能降级为警告/隐式默认；建议 ADR-0051 环境实测证据记录 `sql_mode`（或在测试环境固定严格模式）。另“含 `NULL` 的键值不能绕过唯一性（分别以 `NULL` 插入或重复插入被拒绝验证）”在键列已 `NOT NULL` 后实际是“NULL 插入被 NOT NULL 拒绝 + 非 NULL 重复插入被 UNIQUE 拒绝”，建议按此拆分表述。
6. **N-06｜直接 SQL 预置辅助需覆盖全部 NOT NULL 列**：M14 `:52`、M15 `:53` 的预置 999 条回执/预算行与不一致场景需由测试辅助显式提供所有 `NOT NULL` 列（含 `updated_at`、`platform`、`shop_external_id`、`job_id`、`attempt_id`、`content_sha256`、`request_sha256`、`rejected_count` 等）；计划称“合法回执行/预算行”已隐含兼容，建议在 §1 `:14` 或 M14 注明预置辅助按完整合法行构造，避免实现者误用省略列导致 `NOT NULL` 失败。
7. **N-07｜M17 表述与 PK 列 `NOT NULL` 措辞**：M17 `:55` 写“无该 attempt 回执/幂等/audit/outbox”，但 `audit_event`/`outbox_event` 没有 `attempt_id` 列、`ingestion_idempotency` 通过 `receipt_id` 关联回执；建议改为“该新 key 无幂等行、`audit_event`/`outbox_event` 较提交前行数与内容不变（无新行）”。另 ADR `:160` 写“主键列由 MySQL 保证非空，显式声明一致”，而 `:146-158` 中 `version`/`receipt_id`/`audit_id`/`event_id` 未逐字写 `NOT NULL`，建议直接补写 `NOT NULL` 或调整措辞以消除歧义。
8. **N-08｜“不改写历史清单/证据”与内嵌清单原位更新的关系**：ADR `:188` 写“按既有 successor 模式维护受保护输入清单，不改写历史清单/证据”，测试计划 §3.4 `:67` 允许在 4 个守卫测试源码内更新内嵌 `PROTECTED_INPUTS`；建议统一说明“历史清单/证据”特指 JSON 证据清单文件（v6/v7 等原字节保留），4 个内嵌清单按既有做法随切片原位增补，或改用 successor 规格测试文件承载新清单，避免门禁文本歧义。
9. **N-09｜M03/M11 回执计数与数据库断言混写**：M03 `:41` 与 M11 `:49` 把 fixture 的 `rejected_count=0`、`stored_row_count=3` 与 `IngestionReceipt` 的四个计数并列为“回执计数与 fixture 相等”；`IngestionReceipt.to_dict()` 仅 7 键，不含 `rejected_count`/`stored_row_count`。建议明确这两个值分别由 `ingestion_receipt.rejected_count` 列与 `order_record` 行数断言验证，不属于 `IngestionReceipt` 字段。

## 4. 其余重点核对结果

- **M11 期望来源独立性与可执行性**：fixture `repeat_run` 的计数（inserted=0、updated=0、unchanged=3、accepted=3、rejected=0、stored_row_count=3）与 `expected_latest_provenance` 独立于被测实现；baseline `identity` 的 platform/shop 与测试构造的可选 `fixture_id`/`case_id` 亦独立。除 B-01 所述 7 字段表述外，场景在 ADR 步骤 3–8 下成立：新 attempt `6666…` 预算行从 0 变 1；步骤 7 三单已存在且 `source_updated_at` 相等、业务字段相等（`provenance` 不参与同版本比较）→ `unchanged_count=3`；步骤 8 生成新回执/幂等行/audit/outbox 各 1。修订 B-01 后可执行。
- **M17 新 attempt 回滚场景**：在 ADR 步骤 3–7 下成立（详见 §2.1 B-01 核对）；步骤 3 的 `INSERT ... ON DUPLICATE KEY UPDATE receipt_count = receipt_count` 对新 attempt 创建预算行，步骤 7 `SYN-O-001` 跨店冲突触发整批回滚，预算行随回滚消失；同 batch 中 `SYN-O-004` 因排序在 `SYN-O-001` 之后或即使先处理也随回滚消失，断言正确。第二批次字段非法订单在 `ingest_order_batch` 校验阶段返回 `INVALID_INGESTION_INPUT`，不调用 port、不连接数据库，正确。
- **NOT NULL 表定义与 M02/M14 兼容性**：ADR r2 `:148-158` 与 `:160` 一致；M02 直接 SQL NULL 拒绝断言可执行；M14/M15 预置 SQL 只要按合法完整行填写所有 `NOT NULL` 列即可兼容（见 N-05/N-06）。`ingestion_receipt.rejected_count INT NOT NULL DEFAULT 0` 对显式 `NULL` 仍由 `NOT NULL` 拒绝，符合 M02 预期（依赖 MySQL 严格模式）。
- **迁移校验和与 M01**：ADR r2 `:166` 公式确定性充分（固定 JSON 键、排序键、紧凑分隔符、UTF-8），v1 name 固定、6 张业务表语句集合固定且不含引导表 `schema_migration`；测试计划 `:15` 与 M01 `:39` 的两空库同值/64 位小写十六进制/篡改检测/重复调用幂等/更高版本拒绝/错误密码 `MIGRATION_FAILED` 均可执行。不固定 DDL 字面量使测试无法独立重算字面校验和，但计划已明确以稳定性与篡改检测替代，且 ADR 声明修改 v1 语句须升版本或修订 ADR，属合理说明。
- **`repr`/`str`/`to_dict()` 精确合同**：ADR r2 `:61`（`OrderIngestionRequest` 仅含 tenant_id/attempt_id/batch_id/订单数量/request_sha256）、`:63`（`IngestionReceipt` 精确 7 字段格式）、`:74`（`IngestionResult` 精确 3 字段格式）、`:101`（`MigrationStatus.to_dict()` 精确 2 键且 `applied_versions` 为 list）与 U03 `:28`、U04 `:29`、U05 `:30`、U07 `:32` 逐项一致；M03/M04/M06/M11 的 `to_dict()`/`repr` 断言可执行。
- **事务步骤 3–9 与故障映射**：步骤 3 无操作 `ON DUPLICATE KEY UPDATE` 不修改 `updated_at`，与 M04/M05/M07/M09/M12/M15 零写入/不变断言一致；步骤 8 预算更新含 `updated_at=UTC_TIMESTAMP(6)`；`:138`/`:139` 明确 commit 阶段任何异常（含 1213）→ `INGESTION_COMMIT_UNKNOWN` 且不重试，步骤 2–8 的 1213 最多重试 1 次、第二次 `INGESTION_STORAGE_FAILED`，与 M16 并发说明及 `:77` `not_run` 一致。
- **边界与依赖**：ADR r2 `:178-182` 明确 `ingestion` 仅标准库+`domain.*`、`mysql_store` 可导入 ingestion/migrations/驱动且不读环境变量、`migrations` 仅标准库+锁定驱动（如需）且不得导入 ingestion/mysql_store、其余包不得导入 `control.*` 或驱动；与 U08 的 AST 方向一致（残余覆盖缺口见 N-04）。未发现 `eval`/`exec`/`subprocess`/`os.system`/SQL 拼接、任意回调或动态执行设计；测试环境变量仅由测试读取并构造 `MySqlConnectionConfig`，实现代码禁止读取环境变量/DSN。
- **fixture/领域/OpenAPI/既有 ADR 一致性**：fixture `identity` 与 `baseline.orders[].expected`、`CanonicalOrder` 字段/`to_dict()`（`domain/orders.py:49-63`）、`_format_utc`/`_record_provenance`（`domain/common.py:142-151`）与 ADR §2.1/§2.2 一致；`repeat_run` 的 5555/6666 与 M08 新常量 7777/8888 不冲突；M17 的 9999 不在 fixture 中；OpenAPI `batch_id` 为 `Uuid` 与 `SYN-BATCH-001` 的差异已由 ADR `:40` 明确不声称 HTTP 合同，无冲突；ADR-0026 的优先级（原 key 恢复 → 同 batch 复用/冲突 → 真正新 batch 预算）与 ADR-0050 §2.5 一致，ADR-0027 的 receipt/事务范围未被越界声明；ADR-0051 尚未创建，两份文档仅纯文本引用，未虚构链接或依赖已安装。
- **安全、合规与不夸大声明**：两份文档未出现读取 `.legacy/pre-rebuild/`、安装未批准依赖、创建基础设施、提交/发布、敏感值回显、SQL 拼接或动态执行；M19 以含 SQL 元字符字段验证参数化与不回显；`not_run`（commit-unknown 故障注入、幂等行指向缺失回执、`entity != "order"`、`receipt_count > 1000`、迁移中途 DDL 失败重跑、1213 第二次仍死锁）理由成立，未通过删约束/改私有状态伪造；未宣称完整 AC/trace、B11、M1 或生产验收通过。

## 5. 实际执行的只读命令

- `shasum -a 256` 核对 ADR-0050 r2、测试计划 r2、r1 报告、fixture、`domain/orders.py`、`domain/common.py`。
- 使用 `Read` 读取 ADR-0050 r2、测试计划 r2、r1 报告，以及 r1 阶段已只读读取的 fixture、领域/采集实现、OpenAPI、相关 ADR、`pyproject.toml`、`poetry.lock`、`Dockerfile`、`.dockerignore`、`compose.yaml`、`tools/check_m0.py`、`docs/03/04/07` 与 7 个受保护输入守卫规格测试。
- 使用只读 `python3` 脚本核对 fixture 顶层结构、`baseline.expected_receipts.repeat_run` 的完整 JSON（含 `expected_latest_provenance` 键集合）、`7777…`/`8888…`/`9999…`/`5555…`/`6666…` 在 fixture 中的出现情况；统计 budget/handoff v7 清单的 `sha256` 条数、`src/`/文档构成与 `exact_src_files` 数量、当前 `src` 文件数；解析并核对两份 r2 文档全部相对 Markdown 链接存在性。
- 使用只读 `grep`/`sed`/`ls` 核对守卫测试中的 `PROTECTED_INPUTS`/v7 JSON 引用、精确 `src` 集合断言、硬编码长度断言（budget 63、safety_incident 29、confirmation 17）、4 个内嵌清单条目数（38/29/37/35）、`ADR-0051` 不存在、`src/shadow_rpa/control` 不存在、ADR-0049 冻结状态与 ADR-0043 §5 第 3 项。
- 只读执行 `python3 tools/check_m0.py`：`SUMMARY ok=329 warnings=1 failures=0`。
- 未运行测试套件、未安装依赖、未创建容器/基础设施、未提交、未读取 `.legacy/pre-rebuild/`、未修改除本报告外的任何文件。

## 6. 结论

- **是否 0 阻断：否（1 项阻断、1 项需修订、9 项非阻断建议）。** r1 的 4 项阻断 B-01–B-04 与 R-01 均已正确关闭；R-02 已按实际拆分为 2 个 JSON successor 与 4 个内嵌清单维护，但计数与硬编码断言更新说明不完整（新 R-01）；N-01–N-10 均已处理或有合理说明。
- **是否同意按当前 r2 原文冻结 ADR-0050 r2 与测试计划 r2 并进入 ADR-0051 环境 Ready 与 Red 阶段：不同意。** 冻结前必须修订：
  1. **B-01（新）**：修正测试计划 M11 `:49` 对 `expected_latest_provenance` 的断言表述——fixture 条目仅含 `external_id` + 5 个 provenance 字段（`job_id`/`attempt_id`/`batch_id`/`observed_at`/`page`），缺少 `platform`/`shop_external_id` 且 `external_id` 不得进入 provenance；应明确 tenant/account/platform/shop 取 baseline `identity`，`platform="demo-commerce"`、`shop_external_id="SYN-SHOP-001"`，只按 `external_id` 关联比较上述 5 个字段，可选 `fixture_id`/`case_id` 由测试构造并断言。
  同时建议冻结前落实 **R-01（新）**：§3.4 `:66` 区分 budget v7（63 条哈希/26 `exact_src_files`）与 handoff v7（49 条哈希/26 `exact_src_files`），新增 v8 后分别为 67/30 与 53/30，并补充更新 budget 测试 `len(m['sha256'])` 断言 63→67、safety_incident 测试 `len(PROTECTED_INPUTS)` 断言 29→33；N-01–N-09 可在冻结修订时顺手处理。
- 本结论仅针对上述两份本地合成子集规格与测试计划；不表示环境 Ready、业务 Red/Green、完整 AC-EXEC-002-01/AC-DATA-001-01/AC-CLI-001-01/AC-DATA-002-01 通过、M1 通过或生产放行。
