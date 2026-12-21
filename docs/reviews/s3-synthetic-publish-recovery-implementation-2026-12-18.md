# S3.25 后继 synthetic publish/recover 最小切片实现复核报告（2026-12-18）

## 1. 角色与边界

- 本报告由**独立实现复核角色**出具，仅做只读审查。除本报告文件外，未修改任何源码、测试、ADR、测试计划、证据或状态文档。
- 审查对象：ADR-0055 / 测试计划 `s3-synthetic-publish-recovery-v1` 所冻结的 RT-23–RT-28 局部技术实现，以及主代理声称的 Red→Green、全量门禁与 v14 successor 维护结果。
- 判定基准：ADR-0055 §1–§5、测试计划 P01–P28，上游合同 ADR-0040 §6/§7、ADR-0054、ADR-0039/0041/0042。
- 边界声明：本复核只针对**本地 synthetic runtime 的局部技术行为**。它不代表业务批准，不代表完整 42 条 AC/trace 通过，不代表真实来源、服务事务、商家 UAT 或生产验收；所有结论不构成外部签署。

## 2. 审查输入与哈希

下表哈希由本角色在审查时对磁盘文件重新计算（SHA-256），与题述给定值逐项一致：

| 输入 | 给定/实测 SHA-256 | 结论 |
| --- | --- | --- |
| `docs/adr/0055-synthetic-publish-recovery-minimal-slice.md` | `4ea44966…a2eca74` | 一致 |
| `docs/test-plans/s3-synthetic-publish-recovery-v1.md` | `63da419e…29012926` | 一致 |
| `src/shadow_rpa/execution/synthetic_source.py` | `9963f053…45923ab5` | 一致 |
| `tests/unit/test_synthetic_source_publish.py` | `6a4a168e…83faab6d` | 一致 |
| `docs/test-reports/evidence/s3-synthetic-row-shared-budget-successor-protected-inputs-v14-2026-12-18.json` | `68114c97…4ed8d0848` | 一致 |
| `docs/test-reports/evidence/s3-synthetic-row-shared-handoff-successor-protected-inputs-v14-2026-12-18.json` | `6eeacbea…9329fe` | 一致 |

其他证据的实测哈希（供追溯）：

| 证据 | SHA-256 |
| --- | --- |
| `s3-synthetic-publish-recovery-ready-2026-12-18.md` | `131bd170…ba910e1` |
| `…-red-2026-12-18.txt` | `4fe0b873…ed6ec7ed19` |
| `…-red-2026-12-18.metadata.json` | `51cfb8ba…5a846ca7` |
| `…-target-green-2026-12-18.txt` | `93413b92…ec456d274` |
| `…-full-unit-green-2026-12-18.txt` | `943995fb…42514785f` |
| `…-full-spec-green-2026-12-18.txt` | `948fd741…f0974f954` |
| `…-m0-green-2026-12-18.txt` | `49f6f874…9e30c354` |
| `…-docker-checks-2026-12-18.txt` | `c628cf21…d59d28ca` |
| `…-diff-check-2026-12-18.txt` | `3b3a269d…8fc14d5a` |

**关键身份差异**：Red 元数据 `s3-...-red-2026-12-18.metadata.json` 记录的行为测试哈希为 `fa93f96b…cabee6`、源码哈希为 `73d0bc7c…44ec618`（即 spec-ready 时的 disabled 版本）；当前测试文件哈希为 `6a4a168e…83faab6d`、源码为 `9963f053…45923ab5`。Green 证据未附带任何元数据文件，且全仓库无任何证据登记当前测试哈希 `6a4a168e…`。该差异构成本报告 R1 发现。

## 3. 逐项核对

### 3.1 写域与历史受保护输入（审查重点 1）

- 逐项比较 v13→v14 两份 successor 清单：`budget` 70 项、`handoff` 57 项受保护输入，**键集合无增删**；`exact_src_files` 仍为 33 个源码文件，**内容与数量不变**；两份 v14 的 `supersedes_manifest_sha256` 精确等于 v13 清单文件自身哈希（`2d56ce23…`、`f4d43aca…`），历史清单原字节保留。
- v13→v14 只有 3 个哈希变化：`synthetic_source.py`（授权源码）、`tests/spec/test_durable_rejection_handoff_spec.py`、`tests/spec/test_rejected_batch_stop_spec.py`（后两者即 ADR-0055 §2.6 授权的“必要 spec guard”，且仅更新源码身份与传递摘要；`rejected` spec 的 45 项硬编码哈希与 v14 清单完全一致，未删断言、未改历史事实）。
- 受保护输入逐项回读磁盘：`docs/traceability.csv` 的差异由 `tools/m0_trace_migration.protected_input_bytes` 的**授权三行迁移归一化**解释，归一化后哈希与清单一致，不构成篡改。`docs/07`、`docs/08`、`README.md`、`cli/main.py` 等另有时戳的文件均为上一 reader 节点/前序维护产物，且 `cli/main.py` 在 v14 清单中哈希一致。
- 结论：写域符合授权范围，未发现改动历史 v13 清单、业务 trace、合同、真实平台文档或 legacy 的证据（traceability 的归一化迁移属既有授权扩展）。

### 3.2 Red 真实性与 Green 证据（审查重点 2）

- Red 证据：`27 failures/0 errors`，EXIT=1；27 个失败绝大多数为行为断言（`published/reused` 等预期 vs 实际 `rejected/SOURCE_UNAVAILABLE`），确属 disabled publish/recover 的行为缺失。
- **但 P07 的 Red 是装配错误**：`max_read_ms=0` 时工厂按 ADR-0040 §6 直接返回 `BUDGET_EXCEEDED`，测试在 `_context()` 的 `assertTrue(decision.passed)` 失败（red txt 第 342/211 行），并非 publish 行为缺失，违反测试计划 §3.1「Red 须为缺失的 publish/recover 行为，非 import、装配或依赖故障」。
- **Red 后测试文件被改写**：Red 元数据登记测试哈希 `fa93f96b4aedb8ce…`，当前测试哈希为 `6a4a168e80e57a4e…`（题述给定值）；P07 由 `max_read_ms=0` 策略重写为 `advance_time` probe（`max_read_ms=1`）。改写无记录，且**Green 侧无 metadata 登记源码/测试哈希**（证据目录仅有 Red 的 metadata）。
- 本角色独立复跑：目标 28/28 OK、spec 764/764 OK，与 Green 证据的 `Ran 28/1097/764 … OK`、`EXIT=0` 一致；当前源码/测试哈希与题述一致。Green 可复现，但 Red↔Green 的 TDD 证据链不闭合（见 R1）。

### 3.3 契约复用与公开面（审查重点 3）

- `synthetic_source.py` 未导入 `json`，无 `json.loads` 业务解析（P06 的 AST 断言亦覆盖）；`__all__` 仍为 6 个既有名字，无新增公开 API。
- publish/recover 复用 reader 同一套 `_parse_catalog`/`_parse_manifest`/`_parse_binding`/`_validate_catalog`/`_validate_manifest` 与 `_RowLedger`/`_RowCheckpoint`/`_decode_synthetic_row_shared`（`_bundle_identity` 仅做字节/shape 校验；行解码与计费均走共享入口）。无第二套 parser、无树后补计费。符合。

### 3.4 publish 状态语义与双生效点（审查重点 4）

- `published/reused/conflict/rejected/unknown` 的 passed/error_code/can_retry 映射与 ADR-0040 §6/§7 一致；目标测试 P09/P11–P13/P25/P26 覆盖双生效点顺序、同事实复用、异事实冲突、orphan 不修补、after-effect 与丢响应判 unknown。
- `_publish_no_replace`（955–969 行）使用 `renameatx_np(…,4)`/`renameat2(…,1)` 且 EEXIST/ENOTEMPTY→REGISTRATION、其它→UNAVAILABLE；P10 以 mock 能力失败验证 disabled。符合。
- 生效点重核仅覆盖 control marker（`_publish_gate` 1119–1126 行），文件系统身份未重核；见 N2。

### 3.5 原 operation ledger（审查重点 5）

- 每 output 唯一 ledger（`_ledgers` 字典以 output_handle 为键），首次合法效果前登记原 t0、事实、预算与主体；`pending/unknown` 后继 publish 拒绝且不重置期限/I/O（1384–1399 行），P14/P15/P16 覆盖；close 销毁可用性（P17）、重建 runtime 无法取得未提交证明。符合。

### 3.6 recover 语义（审查重点 6）

- 无 ledger/closed→unknown 且零 lookup（1510–1523 行，P18/P20 覆盖）；当前 publish scope/revision/trust 核验（1530–1535 行，P19 覆盖）；外层原 publish t0、次数与累计时限零 lookup 边界（P20/P21 覆盖）。
- `committed_same/conflict/not_committed/unknown` 状态、`can_retry_original` 精确性与 `not_committed` 充分负证明（phase + `_published_exists` 双重检查，1536–1541 行）符合 ADR-0040 §7；P22–P27 覆盖。
- **recover 在 `_busy` 时返回 `rejected/False/UNAVAILABLE`（1060–1061 行）**，与已冻结并复核的测试计划 P01「closed/busy…recover→unknown/False/SOURCE_UNAVAILABLE」冲突；P28 测试（546–547 行）却断言 `rejected`。规范内部不一致，见 R2。

### 3.7 预算与 trace（审查重点 7）

- `_read_fd` 以 `max_io_bytes - state["io_bytes"]` 限制每次读取（1650–1684 行），`write_bytes` 在 `_write_staged` 单独累计（1204–1226 行），两者不互抵；deadline 从入口 t0（publish 1372 行、recover 沿 ledger t0 1516 行）；trace 脱敏（P28 断言无路径/字段名/digest），stage 与 ordinal 有序（P09）。无硬实时宣称。符合。

### 3.8 v14 successor 与门禁（审查重点 8）

- 两份 v14 清单自身 SHA 与题述一致（`68114c97…d0848`、`6eeacbea…9329fe`）。
- `exact_src_files`（33 项）与条目数（70/57）在 v13→v14 不变；`supersedes_manifest_sha256` 精确等于 v13 清单文件自身哈希（`2d56ce23…`、`f4d43aca…`），历史 v13 字节保留。
- v13→v14 仅 3 个哈希变化：`synthetic_source.py`（授权实现）、`test_durable_rejection_handoff_spec.py`、`test_rejected_batch_stop_spec.py`（两者为授权「必要 spec guard」的身份更新；硬编码 `PROTECTED_INPUTS` 与 v14 清单逐项一致，动态读取 v14 清单）。受保护输入在授权的 traceability 归一化下全部匹配磁盘。
- spec guard 身份与当前源码哈希一致，全量 spec 764/764 通过。符合。

### 3.9 未覆盖但破坏合同的实现问题（审查重点 9）

- 发现 B1（bundle 键类型未先做原生身份校验，可触发 hook 且未捕获异常逸出）、N1（窄路径 fd 泄漏）、N2（生效点未重核文件系统身份）。详见发现表。

## 4. 发现表（ID / 级别 / 问题 / 处置）

| ID | 级别 | 问题 | 处置（可执行修复建议，本角色未修改任何文件） |
| --- | --- | --- | --- |
| B1 | **B 阻断** | `_bundle_identity`（`synthetic_source.py:1070–1073`）直接用 `frozenset(bundle)` 做集合比较，**未在集合/lookup 前校验键为原生 str**，与同文件 `_validate_policy`（168–176 行）/`_exact_dict`（185+）的写法不一致。复现：含 `str` 子类键且其 `__eq__` 抛错的 bundle 传入 `publish()`，会触发 `__eq__` hook，且 `AssertionError` 不在 `_publish` 的 `except (OSError, ValueError, TypeError)`（1498 行）捕获范围内，**未捕获异常直接从 `publish()` 逸出**。违反 ADR-0040 §1/§2「键原生 str 再集合/lookup、未知对象不触发 `__eq__`」及测试计划 P02「bool/int/str/dict 子类和未知对象不触发 hook；非法输入 rejected/False/SOURCE_UNAVAILABLE」冻结 oracle。 | 在 1071 行 `frozenset` 之前先 `for key in bundle: if type(key) is not str: _fail(_UNAVAILABLE)`；考虑将外层 `except` 扩展到覆盖 hook 抛出的异常类型（仍须返回固定 decision，不造第九码）。在 P02 增「str 子类键」子例并观察 Red→Green。源码哈希变更后按 successor 模式新增 v15 两份清单、更新两份 spec guard 身份，重跑 target/unit/spec/m0/docker/diff 全部门禁。 |
| R1 | **R 需修订** | TDD 证据链不闭合：Red 的 P07 是**装配失败**（`max_read_ms=0` 工厂拒绝，`_context` 断言失败，见 red txt 342/211 行），非行为缺失；Red 后测试文件从 `fa93f96b…` 改为当前 `6a4a168e…`（P07 重写），无变更记录；Green 无 metadata 登记哈希。 | 记录 Red 期测试哈希与 P07 装配错误的原因；用**最终冻结测试**在禁用源码上重跑一次 Red 留证（或至少在 Green metadata 中登记当前源码/测试哈希、完整命令与退出码并说明 P07 修正理由）；补 Green metadata 文件。 |
| R2 | **R 需修订** | `recover_original` 在 `_busy` 返回 `rejected/False/UNAVAILABLE`（`synthetic_source.py:1060–1061`），与测试计划 P01（第 17 行，已由规格复核 N4 定稿）「recover→unknown/False/SOURCE_UNAVAILABLE」冲突；P28（546–547 行）却断言 `rejected`。上游 ADR-0040 §6 的 recover 行「不可核对→unknown」倾向 unknown。 | 由主代理澄清 P01/P28 的权威语义并同步 ADR-0055/计划/测试/实现。若以 P01 为准，将 busy-recover 改为 `unknown/False/UNAVAILABLE`，同步调整 P28 断言并重跑门禁；若确认为 rejected，须修订 P01 与规格复核结论留痕。 |
| N1 | **N 观察** | `_publish`（1428–1429 行）的两个 `_ensure_parent` 调用位于 `try/finally`（1432/1484）之前；若第二个 `_ensure_parent` 或后续初始化抛 `OSError`，第一个已打开的父目录 fd 不会被 finally 关闭，存在窄路径 fd 泄漏。 | 将两个 `_ensure_parent` 纳入 try，或在异常路径补偿关闭已打开的父目录 fd；新增相应异常注入测试。 |
| N2 | **N 观察** | fresh publish 的两个生效点只调用 `_publish_gate` 核 control marker，`_root_ok()` 仅在 `_verify_published_facts`/read 中调用（1356/1735/1912 行）；`_publish_no_replace` 使用绝对路径 + `AT_FDCWD`，若根或 `package_id` 父目录在 barrier 处被替换，生效点不核文件系统身份。ADR-0055 §3 仅明文要求 control 门重核，故列为观察。 | 如需覆盖该威胁模型，在 `package_effect`/`catalog_effect` 入口增加 `_root_ok()` 与父目录 fd 身份复核；并在 P25 增目录/根替换的 barrier 用例。 |

## 5. 结论

发现项计数：**B=1，R=2，N=2**。

存在一项未关闭的阻断（B1：bundle 键类型未先做原生身份校验，可触发 `__eq__` hook 且未捕获异常逸出 `publish()`，直接违反「不可妥协约束」与 P02 冻结 oracle），以及两项需修订（R1：Red 含装配失败且测试在 Red 后改写、Green 无哈希元数据；R2：recover busy 状态与已冻结 P01 冲突）。

**因此当前不具备进入状态同步的条件。** 应先关闭 B1、R1、R2（含相应测试增补、v14 successor 维护与全量门禁重跑），再由本角色或同等独立复核确认无未关闭阻断后，方可同步状态文档。

除上述发现外，RT-23–RT-28 的主体行为、reader 既有回归（38 项）、全量 unit 1097/1097、spec 764/764、M0 `ok=375 warnings=1 failures=0`、Docker checks `ok=207 warnings=1 failures=0`、`git diff --check` exit 0 均可复现且与证据一致；写域、parser 复用、预算/trace 分离、v14 清单继承与历史字节保留等其余重点核对均符合。

本结论**不代表业务批准，不代表完整 42 条 AC/trace 通过，不代表真实来源、服务事务、商家 UAT 或生产验收**；这些仍为 planned/not_run。即使 B1/R1/R2 关闭，结论也仅限 ADR-0055 最小切片的局部技术实现完成。
