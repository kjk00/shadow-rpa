# 独立规格复审：M1 控制面订单摄取端口与 MySQL 持久化合同与测试计划（r3，2026-12-16）

审查角色：独立规格审查角色（与开发/主代理分离）。本轮只读复审，未编写或执行任何实现/测试代码，未读取 `.legacy/pre-rebuild/`，未安装依赖、创建基础设施、提交、发布或发送消息；未修改任何源码或文档，仅写入本报告文件。

## 1. 审查对象与哈希

以下 SHA-256 于 2026-12-16 以只读 `shasum -a 256` 计算，两份审查对象均与任务给定当前哈希一致：

| 文件 | SHA-256 |
| --- | --- |
| `docs/adr/0050-m1-control-plane-order-ingestion-contract.md`（草案 r3，审查对象） | `5de580d1b510e04cb292dae0d7493911c25e5b415a2235a14ee3a7b4aa6f4a44` |
| `docs/test-plans/m1-control-plane-order-ingestion-v1.md`（草案 r3，审查对象） | `8a552299071ecb91d451d891bd7a1592d28eb2045ecd897a65da7403bc42cd8f` |
| `docs/reviews/m1-control-plane-order-ingestion-spec-2026-12-16-r2.md`（r2 报告） | `3f6bc0b57e14733ba5b70d979f9c0b45bf569f2028a992278cdd810aef8198dd` |
| `docs/test-fixtures/controlled-browser-v1.json` | `342e4e03d57b10636933420e910916604be603e0322929c21289d78497c61dcb` |
| `src/shadow_rpa/domain/orders.py` | `4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13` |
| `src/shadow_rpa/domain/common.py` | `5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de` |

- 两份 r3 文档的全部相对 Markdown 链接经只读解析均指向存在文件（含 r1/r2 审查报告、ADR-0002/0003/0026/0043/0049 与 fixture）。
- `python3 tools/check_m0.py` 只读执行通过：`SUMMARY ok=329 warnings=1 failures=0`（唯一 WARN 为 34 个 planned 测试路径尚未创建，符合 Red 前状态）。
- `ADR-0051` 与 `src/shadow_rpa/control` 均尚不存在，符合 Red 前状态；两份文档仅以纯文本“待创建/由 ADR-0051 记录”引用 ADR-0051，未虚构链接或已安装依赖。

## 2. r2 问题关闭情况

### 2.1 阻断项（r2 新 B-01）

| 编号 | 状态 | 核对结果 |
| --- | --- | --- |
| B-01（M11 provenance 与 fixture 兼容、身份取值、external_id、自包含前置） | 已关闭 | 测试计划 r3 M11 `:49` 已改为自包含：先在同一测试内以 baseline `identity`（tenant `1111…`/account `2222…`/platform `demo-commerce`/shop `SYN-SHOP-001`、job `3333…`/attempt `4444…`/batch `SYN-BATCH-001`/observed_at `2026-12-02T00:00:00Z`）与新 key 摄取 fixture 三单（断言 `inserted_count=3`、`stored_row_count=3`）；再以 baseline `identity` 的 tenant/account/platform/shop 与 fixture `repeat_run` 的 job `5555…`/attempt `6666…`/batch `SYN-BATCH-002`/observed_at `2026-12-02T01:00:00Z` 及新 key 提交同内容三单。每条订单 provenance 必填字段显式写为 `platform="demo-commerce"`、`shop_external_id="SYN-SHOP-001"`、`job_id="55555555-5555-4555-8555-555555555555"`、`attempt_id="66666666-6666-4666-8666-666666666666"`、`observed_at="2026-12-02T01:00:00Z"`、`batch_id="SYN-BATCH-002"`、`page` 按 `expected_latest_provenance` 中对应 `external_id` 的 `page`（1/1/2）；可选 `fixture_id`/`case_id` 由测试显式构造并断言。断言仅将 `job_id`/`attempt_id`/`batch_id`/`observed_at`/`page` 五个 provenance 字段与 fixture `expected_latest_provenance` 对应条目比较，`external_id` 仅为行匹配键、不进入 provenance，`platform`/`shop_external_id` 取 baseline `identity`；与 fixture 实际结构（`controlled-browser-v1.json:147-161` 每条形如 `external_id` + 上述 5 个 provenance 字段）及 ADR `:58` 允许键集合一致。期望计数 `inserted=0/updated=0/unchanged=3/accepted=3/rejected=0/stored_row_count=3` 来自 fixture `repeat_run`，业务字段不变、provenance 更新为本次完整对象、`updated_at` 刷新、该 attempt 预算行 `receipt_count=1`，在 ADR 步骤 3–8 下可执行。r2 B-01 关闭。 |

### 2.2 需修订项（r2 新 R-01）

| 编号 | 状态 | 核对结果 |
| --- | --- | --- |
| R-01（§3.4 清单计数与硬编码长度断言） | 已关闭 | 测试计划 r3 §3.4 `:66-68` 已准确拆分：budget v7 为 63 条哈希/26 个 `exact_src_files`，handoff v7 为 49 条哈希/26 个 `exact_src_files`（实测证据清单确为 63/26 与 49/26）；新增 4 个 `src` 文件后 budget v8 为 67/30、handoff v8 为 53/30；要求更新两测试的清单引用并同步更新 budget 测试 `len(m['sha256'])` 断言 63→67（实测 `tests/spec/test_attempt_receipt_budget_spec.py:238` 为 63）；4 个内嵌守卫当前条目数 38/29/37/35、加入 4 个新 `src` 文件后为 42/33/41/39（实测一致），要求同步更新 `test_safety_incident_spec.py` 的 `len(PROTECTED_INPUTS)` 断言 29→33（实测 `:258` 为 29），并注明其余 3 个内嵌守卫无硬编码长度断言（实测 rejected_batch_stop/step_service_linkage/terminal_attempt_cleanup 均仅断言精确 `src` 集合，无长度断言）；第 7 个 `test_terminal_attempt_confirmation_spec.py` 仅哈希 17 个既有路径、不扩表（实测 `:125` 为 17）。ADR r3 `:188` 已同步说明 2 个 JSON successor 测试与 4 个内嵌测试的维护方式及“历史 JSON 清单文件与历史证据原字节保留”。r2 R-01 关闭。 |

### 2.3 非阻断建议（r2 N-01–N-09）

| 编号 | 状态 | 核对结果 |
| --- | --- | --- |
| N-01（U07 措辞） | 已关闭 | 测试计划 r3 U07 `:32` 改为“非原生类型（含 `password` 非 `str`、`port`/`connect_timeout_ms` 为 `bool` 等非原生 int）抛 `TypeError`”，语义清晰；`ValueError` 清单不再含 password。 |
| N-02（§1 未使用变体） | 已关闭 | 测试计划 r3 §1 `:13` 已删除“同版本同内容”单订单变体，仅保留新版本、同版本异内容、旧版本三类；同版本同内容由 M11 fixture `repeat_run` 覆盖。 |
| N-03（M11 自包含） | 已关闭（有非阻断隔离建议，见新 N-01） | M11 `:49` 已显式包含首次 baseline 摄取前置与 repeat_run 阶段，不再依赖“在 M03 之后”的外部状态；断言与期望来源独立。 |
| N-04（U08 AST 对齐驱动/白名单/migrations） | 已关闭（残余硬编码名，见新 N-02） | 测试计划 r3 U08 `:33` 已改为：`ingestion` 仅标准库+`domain.*`、不导入 MySQL 驱动（包名由 ADR-0051 锁定后写入断言）、mysql_store/migrations 等；`mysql_store` 仅导入标准库、`control.ingestion`、`control.migrations` 与 ADR-0051 锁定的驱动（白名单断言）；`migrations` 仅导入标准库（及如需的锁定驱动），不导入 `control.ingestion`/`mysql_store`、浏览器/采集/CLI/执行/工作流，不读环境变量。与 ADR r3 `:178-181` 对齐。末句“既有模块不导入 `shadow_rpa.control` 或 `pymysql`”仍硬编码 `pymysql`，见新 N-02。 |
| N-05（M02 NULL 与严格模式措辞） | 已关闭（建议 §3.1 同步列 sql_mode，见新 N-03） | 测试计划 r3 M02 `:40` 改为“必填列插入 `NULL` 被 `NOT NULL` 约束拒绝（依赖严格 SQL 模式，ADR-0051 记录实测 `sql_mode`），非 `NULL` 重复键插入被 UNIQUE/PRIMARY KEY 拒绝”，消除了“NULL 键绕过唯一性”的歧义；与 ADR `:148-160` 的显式 `NOT NULL` 一致。 |
| N-06（M14 预置完整合法行） | 已关闭（列表可补 receipt_id/updated_at，见新 N-04） | 测试计划 r3 M14 `:52` 已要求预置辅助按完整合法行提供全部 `NOT NULL` 列并列出字段（tenant/account/platform/shop/job/attempt/batch/entity/content_sha256/request_sha256/四计数/rejected_count=0/confirmed_at）；与 ADR `:150` 的 `NOT NULL` 定义兼容。括号列表未显式列 `receipt_id` 与预算行 `updated_at`，见新 N-04。 |
| N-07（M17 措辞与主键列显式 NOT NULL） | 已关闭 | 测试计划 r3 M17 `:55` 改为“无该 attempt 回执、该新 key 无幂等行、`audit_event`/`outbox_event` 较提交前行数与内容不变（无新行）”，与无 `attempt_id` 列的表结构一致；ADR r3 `:146-158` 已为 `version`/`receipt_id`/`audit_id`/`event_id` 显式加 `NOT NULL`，`:160` 改为“所有列（含主键列）均显式 `NOT NULL`”，与表定义逐项一致。 |
| N-08（历史清单/内嵌清单说明） | 已关闭（措辞可再统一，见新 N-05） | ADR r3 `:188` 与测试计划 §3.4 `:66-67` 已区分：JSON 证据清单新增 successor、历史 JSON/证据原字节保留；4 个内嵌 `PROTECTED_INPUTS` 在测试源码内原位增补并同步硬编码长度断言。 |
| N-09（rejected_count/stored_row_count 归属） | 已关闭 | 测试计划 r3 M03 `:41` 与 M11 `:49` 均明确 `IngestionReceipt` 四计数与 fixture 对应字段相等，`rejected_count=0` 由 `ingestion_receipt` 列断言、`stored_row_count=3` 由 `order_record` 行数断言，二者不属于 `IngestionReceipt` 字段。 |

## 3. 新发现问题

### 阻断（冻结前必须修订）

无。

### 需修订（冻结前应修订）

无。

### 非阻断建议（不影响 0 阻断结论）

1. **N-01｜M11 自包含前置与 M03 共享固定 baseline batch 的顺序/隔离细节**：测试计划 r3 M11 `:49` 首次 baseline 摄取使用与 M03 相同的固定 `identity`（tenant `1111…`/account `2222…`/attempt `4444…`/batch `SYN-BATCH-001`）但新 key。若集成测试在同一数据库内按非 M03→M11 顺序运行，M11 先创建该 batch 回执后，M03 会命中步骤 5 同 batch 复用并得到 `created_new_receipt=False`，与 M03 `:41` 的 `created_new_receipt is True` 期望冲突；若 M03 先运行，M11 首次摄取则为同 batch 复用（返回原回执 `inserted_count=3`，断言仍通过，但会额外新增一条该新 key 的幂等行），此时 M11 末尾“新回执/幂等/audit/outbox 各 1”应理解为 repeat_run 阶段（attempt `6666…`）相对摄取前的增量，而非整个 M11 测试的总增量（fresh DB 下首次 baseline 摄取也会产生 1 回执/1 幂等/1 audit/1 outbox）。建议：将 M11 首次 baseline 摄取的 tenant/account 改为独立随机值（订单 `tenant_id`/`account_id` 同步变异，platform/shop 与 repeat_run provenance 仍取 baseline/repeat_run 常量，期望不变），或明确声明 M11 在独立数据库/按 M03→M11 顺序运行，并注明末尾“各 1”为 repeat_run 阶段增量。属测试隔离/表述细节，不改变合同或 M11 可执行性。
2. **N-02｜驱动包名残余硬编码**：测试计划 r3 U08 `:33` 末句“既有模块不导入 `shadow_rpa.control` 或 `pymysql`”与 ADR r3 `:178`“`control.ingestion` 不得导入 `pymysql`”仍写死 `pymysql`，而 ADR-0051 尚未锁定驱动包名（ADR-0003 称驱动选择经 ADR 补充）。建议在 ADR-0051 确定驱动后统一改为“ADR-0051 锁定的 MySQL 驱动”（或保留 `pymysql` 仅作示例并补充锁定驱动名断言），避免驱动变更时 AST 检查遗漏。
3. **N-03｜§3.1 环境 Ready 清单未列 `sql_mode`**：测试计划 r3 M02 `:40` 已注明 NULL 拒绝依赖严格 SQL 模式且“ADR-0051 记录实测 `sql_mode`”，但 §3.1 `:62` 的 ADR-0051 环境 Ready 清单只列“镜像、隔离参数、版本/排序规则/事务能力实测……”，建议把 `sql_mode`（至少 `STRICT_TRANS_TABLES`）加入该清单，使 M02 的环境前置显式可核验。
4. **N-04｜M14 括号列字段清单可补全**：测试计划 r3 M14 `:52` 括号“全部 `NOT NULL` 列”列出 receipt 的字段但未列 `receipt_id`（PK，NOT NULL），预算行也未列 `updated_at`（ADR `:148` 要求 `updated_at NOT NULL`）。虽“完整合法行”已隐含，建议补全为“含 `receipt_id`、预算行 `updated_at`”等，避免预置辅助遗漏。
5. **N-05｜测试计划 `:69` 与 `:67` 措辞可统一**：测试计划 r3 `:67` 允许在 4 个内嵌守卫测试源码内更新 `PROTECTED_INPUTS`，`:69` 又写“不得删除断言、跳过失败或改写历史清单/历史证据”；建议将 `:69` 的“历史清单”限定为 JSON 证据清单/归档证据（与 ADR `:188` 口径一致），明确内嵌清单按 `:67` 原位增补不属于“改写历史清单”，消除字面歧义。

## 4. 其余重点核对结果

- **M11 可执行性与期望来源独立性**：r3 M11 `:49` 的 provenance 必填 7 字段、可选 2 字段、fixture 5 字段比较、tenant/account/platform/shop 取值均已明确，`external_id` 明确仅为匹配键不入 provenance；fixture `repeat_run` 的计数/行数/`expected_latest_provenance` 与 baseline `identity` 均独立于被测实现，测试构造的可选 `fixture_id`/`case_id` 亦独立。在 ADR 步骤 3–8 下：首次 baseline 摄取（若空库）插入 3 单并创建 attempt `4444…` 预算行 1；repeat_run 使用新 attempt `6666…` 创建新预算行，步骤 7 三单已存在、`source_updated_at` 相等、业务字段相等（`provenance` 不参与比较）→ `unchanged_count=3`，步骤 8 新回执/幂等/audit/outbox 各 1、预算 `receipt_count=1`，可执行（隔离细节见 N-01）。
- **M17 新 attempt 回滚场景**：测试计划 r3 `:55` 保持 r2 修订，原 tenant/account + 新 attempt `9999…`，步骤 3 新建 `(tenant, 9999…)` 预算行，步骤 4/5 无记录，步骤 6 预算未满，步骤 7 `SYN-O-001` 跨店变体命中 platform/shop 不同 → 整批回滚 `DATA_VERSION_CONFLICT`，`SYN-O-004` 不插入、预算行随回滚消失，原 attempt 及 baseline 数据不变；第二批次字段非法订单在 `ingest_order_batch` 校验阶段返回 `INVALID_INGESTION_INPUT`、不调用 port/数据库。断言与 ADR 步骤 3–7 一致。
- **表定义与 NOT NULL 一致性**：ADR r3 `:146-160` 中 7 张表所有列均显式 `NOT NULL`，仅 `audit_event.reason`/`evidence_ref` 与 `outbox_event.published_at` 为显式 `NULL`；主键列 `version`/`receipt_id`/`audit_id`/`event_id` 已补 `NOT NULL`。与 M02 NULL 拒绝断言、M14 完整合法行预置、M17 预算行回滚语义兼容（见 N-03/N-04）。
- **迁移校验和**：ADR r3 `:166` 公式、v1 `name="v1_order_ingestion_schema"` 与 6 张业务表语句集合未变；测试计划 `:15` 与 M01 `:39` 仍以 64 位小写十六进制、两独立空库同值、篡改触发 `MIGRATION_CHECKSUM_MISMATCH` 验证，一致。
- **事务、故障映射与错误码**：ADR r3 `:116` 步骤 3 无操作 `ON DUPLICATE KEY UPDATE receipt_count = receipt_count`、`:131` 步骤 8 预算 `updated_at=UTC_TIMESTAMP(6)`、`:138-139` commit 阶段异常（含 1213）→ `INGESTION_COMMIT_UNKNOWN` 且不重试、步骤 2–8 的 1213 最多重试 1 次、第二次 `INGESTION_STORAGE_FAILED`，与 M04/M05/M07/M09/M12/M15/M16 及 `:77` `not_run` 一致；10 个错误码集合未变，无新增/遗漏。
- **公开类型与 `repr`/`to_dict()`**：ADR r3 `:61`、`:63`、`:74`、`:101`、`:102`、`:104` 与 U03/U04/U05/U07、M03/M19 一致；`MigrationError` 不定义 `to_dict()`，M19 仅断言 `repr`/`str`/`code`；`MySqlIngestionStore`“除 `ingest` 外无其他公开属性/方法”表述清晰。
- **依赖边界与安全合规**：ADR r3 `:178-181` 与 U08 `:33` 的 AST 白名单/禁止导入/禁止读取环境变量方向一致（残余驱动名硬编码见 N-02）；未发现 `eval`/`exec`/`subprocess`/`os.system`/SQL 字符串拼接、任意回调或动态执行设计；测试环境变量仅由测试读取构造 `MySqlConnectionConfig`；未读取 `.legacy/pre-rebuild/`、未新增基础设施/未批准依赖/提交/发布/敏感值回显；`not_run` 声明与不夸大完整 AC/trace、B11、M1 或生产验收的口径未变。
- **链接、工具与 fixture 一致性**：两份 r3 文档相对链接全部存在；`python3 tools/check_m0.py` 通过（ok=329/warnings=1/failures=0）；`ADR-0051` 与 `src/shadow_rpa/control` 不存在；fixture 中 `7777…`/`8888…`/`9999…` 均未出现（测试常量不冲突）；`repeat_run` 的 `expected_latest_provenance` 键集合（`external_id`、`job_id`、`attempt_id`、`batch_id`、`observed_at`、`page`）与 M11 新表述一致。

## 5. 实际执行的只读命令

- `shasum -a 256` 核对 ADR-0050 r3、测试计划 r3、r2 报告、fixture、`domain/orders.py`、`domain/common.py`。
- 使用 `Read` 读取 ADR-0050 r3、测试计划 r3，以及 r1/r2 阶段已只读读取的 r1/r2 报告、fixture、领域/采集实现、OpenAPI、相关 ADR、`pyproject.toml`、`poetry.lock`、`Dockerfile`、`.dockerignore`、`compose.yaml`、`tools/check_m0.py`、`docs/03/04/07` 与 7 个受保护输入守卫规格测试。
- 使用只读 `python3` 脚本核对 fixture `repeat_run` 的 `expected_latest_provenance` 键集合与 `page`（1/1/2）、`7777…`/`8888…`/`9999…` 在 fixture 中的出现次数（均为 0）；统计 budget/handoff v7 清单 `sha256` 条数（63/49）与 `exact_src_files`（26/26）、4 个内嵌守卫 `PROTECTED_INPUTS` 条目数（38/29/37/35）；解析并验证两份 r3 文档全部相对 Markdown 链接存在性。
- 使用只读 `grep`/`ls` 核对 `test_attempt_receipt_budget_spec.py:238` 的 63 断言、`test_safety_incident_spec.py:258` 的 29 断言、`test_terminal_attempt_confirmation_spec.py:125` 的 17 断言、`ADR-0051` 不存在、`src/shadow_rpa/control` 不存在。
- 只读执行 `python3 tools/check_m0.py`：`SUMMARY ok=329 warnings=1 failures=0`。
- 未运行测试套件、未安装依赖、未创建容器/基础设施、未提交、未读取 `.legacy/pre-rebuild/`、未修改除本报告外的任何文件。

## 6. 结论

- **r2 问题关闭情况**：新阻断 B-01 已关闭；新需修订 R-01 已关闭；非阻断建议 N-01–N-09 均已处理或落实，仅余 5 项非阻断编辑/隔离细节建议。
- **是否 0 阻断：是（0 阻断、0 需修订）。**
- **是否同意冻结 ADR-0050 r3 与测试计划 r3 并进入 ADR-0051 环境 Ready 与 Red 阶段：同意。** 建议在冻结编辑或 ADR-0051 阶段顺手处理 N-01–N-05（M11 首次 baseline 摄取与 M03 的隔离/增量口径、驱动包名对齐 ADR-0051、§3.1 补充 `sql_mode`、M14 列清单补 `receipt_id`/预算 `updated_at`、§3.4 `:69` 与 `:67` 措辞统一）；本结论仅针对该本地合成子集规格与测试计划，不表示环境 Ready、业务 Red/Green、完整 AC-EXEC-002-01/AC-DATA-001-01/AC-CLI-001-01/AC-DATA-002-01 通过、M1 通过或生产放行。
