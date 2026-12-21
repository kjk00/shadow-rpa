# Ready 审查报告：ADR-0059 证据输入身份三向比对守卫最小切片

日期：2026-12-19。角色：独立规格审查（review），不参与本节点执行与实现，不做状态同步。

审查对象：
- `docs/adr/0059-input-identity-three-way-guard.md`
- `docs/test-plans/input-identity-three-way-guard-v1.md`

审查方式：全部为只读核验（`shasum -a 256`、Python 标准库只读读取/推演、`grep`、`git status`/`git reflog`）。未运行会改写证据或工作树的命令；未创建 `tools/input_identity_guard.py` 与 `tests/spec/test_input_identity_guard_spec.py`（属实现写域）；未创建 commit、未发布、未触碰 `.legacy/pre-rebuild/`；除本报告外未新建或修改任何文件。

---

## 1. 必读输入哈希表

| # | 文件 | 本次重算 SHA-256 | 声称/冻结值核对 |
| --- | --- | --- | --- |
| 1 | `AGENTS.md` | `ac8289e17ddcf04242bbaabc175660f43ebac37839f86923a3602a1e32947201` | 与既有复核记录一致 |
| 2 | `docs/adr/0059-input-identity-three-way-guard.md` | `b833e90cbb3a5e0a2124bf71882f2fbe086dbadb78e14a9c694040a92087a28b` | **与冻结值一致** |
| 3 | `docs/test-plans/input-identity-three-way-guard-v1.md` | `2800e5a65a8319276b646c741c525a3def09cdb4f09fa1422e5a3fa74b32541e` | **与冻结值一致** |
| 4 | `docs/reviews/s3-synthetic-source-final-integration-2026-12-19.md` | `2b05196bf85cf99bf58dc6d031c30d6baabd9fecdba3e5bd46aa515afc9da144` | 已读回；§2.1/N1 为切片来源 |
| 5 | `docs/test-reports/s3-synthetic-source-final-integration-2026-12-19.md` | `856b682902b5b333bca554b896c513591749312c4ed1080643c395f3c0c6b8f3` | 与复核报告 §5 修订后值一致 |
| 6a | `docs/test-reports/evidence/s3-synthetic-source-final-integration-host-runner-2026-12-19.py` | `0aa53d85a9d02d18919ad0be106e1934e643d3f7f595145285eb0c5f0a7f9ca1` | 与复核报告 §1.1 一致 |
| 6b | `docs/test-reports/evidence/s3-synthetic-source-final-integration-docker-runner-2026-12-19.py` | `97eb846344327627d840bee50c5b75047383883961a15446cdfcd9131d4c3e85` | 与复核报告 §1.1 一致 |
| 7 | `docs/test-reports/evidence/s3-synthetic-source-final-integration-baseline-2026-12-19.json` | `1f2e1ee0790654da8545e8b71805b9d1a086de9e7c5409d7f159e0930fc5b3f6` | 与报告 §1 一致 |
| 8 | `tools/check_m0.py` | `bd1b2aea94ecb0b4788c5dc1bf01182306486cb7f6b3c2ad9e6a7b5f2352cb5f` | 已读回 |
| 9 | `tests/spec/test_m0_static_checks.py` | `8b18416b368ea913794a61da12af9eeb317db4492b542adc1d276cd3dfea1f85` | 已读回 |
| 10a | `.dockerignore` | `18b97af4f84fb67d4e2338fe252a844ddada6f884f5ec05f80c02a609ee12dca` | 与 baseline JSON/复核记录一致 |
| 10b | `tests/spec/test_docker_contract.py` | `18bb6f5bf214c32cc5ed2fb16feb7d8dc92777657acfb7696e3885c6f1414456` | 与 baseline JSON/复核记录一致 |
| 11 | `docs/traceability.csv` | `b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629` | 已读回 |
| 12 | v18 budget `…budget-successor-protected-inputs-v18-2026-12-19.json` | `95b9b35324c73e7eaeb693c273faa01e11063e1f7f974c90e73dc5141d6b65ca` | 与 baseline JSON 一致；sha256 条目 70 |
| 13 | v18 handoff `…handoff-successor-protected-inputs-v18-2026-12-19.json` | `453ab77e7abf353294688d13311835ede529716fb02f00b2616597df5b6b07bd` | 与 baseline JSON 一致；sha256 条目 57 |

冻结哈希核对结论：主代理记录的两项冻结值（ADR-0059 `b833e90c…87a28b`、测试计划 `2800e5a6…32541e`）与本次重算**逐字符一致**。

补充只读事实：两份实现写域文件在本次审查时均不存在（`No such file or directory`），符合"Ready 先于实现"的时序；`git reflog` HEAD 仍为 `4344ecfc`，无 2026-12-19 新 commit。

---

## 2. 逐项核验结论

### 2.1 角色与边界（AGENTS.md）
- AGENTS.md 第 23–25 行要求三方写域分离、独立复核；第 7/15/17 行要求规格先行、行为测试先行、不得把草稿当已批准、不得编造事实。
- ADR §4（第 51 行）明确主代理/测试/审查三方独占写域，审查仅出 Ready 与实现复核报告。本审查报告未越权写入实现或测试写域。✓

### 2.2 行为合同自洽性与 G01–G09 覆盖
- 返回结构：ADR §1（第 18 行）定义 7 键（`stable` + 六个漂移列表）；测试计划 §2（第 13–23 行）逐键给出类型/含义，键集合一致、无第 8 键。✓
- 覆盖核对：G01 三向全等、G02 baseline 漂移、G03 窗口漂移、G04 before 缺键、G05 before 多键、G06 仅 after 缺键、G07 复合、G08 纯函数/不改输入、G09 空映射/幂等——baseline 漂移/窗口漂移/键缺失/键多出/复合/纯函数/空映射七类全部覆盖。✓
- `stable` 判定：ADR §2.2（第 31 行）与 §3 G01 一致（三组键集合与逐项哈希全等才为真）。✓
- **例外见 R1**：`window_drift` 是否重复收录已记入 `baseline_drift` 的键，规格文本与引用不自洽。

### 2.3 `window_drift` 重复记录规则一致性（审查重点）
- ADR §2.3（第 32 行）标题为"漂移分类互斥可判定"，但 `window_drift` 定义写作"三组都有该键、且 `before[k]==baseline_declared[k]`（**或已单独记 baseline_drift**）但 `after[k]!=before[k]`"。字面把"已单独记 baseline_drift"作为并列的收录条件，允许同一键同时进入两个列表，与"互斥"标题冲突。
- 测试计划 §2（第 19 行）断言"含已 baseline 漂移者是否重复由 ADR §2.3 规定：**不重复，见 G07**"——将 ADR 解读为"不重复"。
- 只读推演（不落盘）：G07（`baseline={a:h1,b:h2,c:h3}`、`before={a:hA,b:h2,d:h4}`、`after={a:hA,b:hB,d:h4}`）中，键 `a` 虽为 baseline 漂移，但 `after[a]==before[a]`，因此在"重复"与"不重复"两种解读下 `window_drift` **均为 `["b"]`，结果完全相同**。故 G07 无法区分、也无法证明该规则，"见 G07"为误引。
- 真正会触发分歧的场景（三组都有键、`before!=baseline` 且 `after!=before`）不在 G01–G09 中：不重复解读 `window_drift=[]`，重复解读 `window_drift=[该键]`。该场景零覆盖。
- 结论：构成 **R1**（详见 §3）。该问题不影响 G01–G09 任一预期值，也不影响 G02/N1 闭合，但属规格自称"互斥、精确 7 键合同"却留下的未决歧义。

### 2.4 G02（N1 核心）是否为真实行为 Red 触发点
- 现状 runner（host 第 86–99 行、docker 第 64–87 行）均以 baseline 键集构造 `before`/`after`，`input_stable = before == after`，确未断言 `before == baseline["baseline_sha256"]`。ADR §1（第 9–14 行）对现状的描述与源码逐字一致。✓
- G02（`before=after={a:hX,b:h2}`，baseline `{a:h1,b:h2}`）：旧两向实现 `before==after` 为 **True**，返回 `stable=True`；规格预期 `stable=False, baseline_drift=["a"]`。只读推演确认旧实现必然漏判 → **真实 Red 触发点成立**。✓
- Red 非导入/签名错误：测试计划 §4（第 45–47 行）规定 Red 基线为临时"旧两向实现"，`verify_input_identity` 签名与返回键集合与正式版一致；要求失败类型为 `AssertionError`，明确排除 `ImportError`/`ModuleNotFoundError`/`TypeError`/签名不匹配；C00（第 39–41 行）先用未武装基准探测签名与键集合。机制上已排除装配类假 Red。✓
- 附注：旧实现在 G03/G06 亦会因空漂移列表而失败，测试计划 §4 用"至少 G02、G04、G05、G06、G07 失败"表述，涵盖充分。✓

### 2.5 N1 闭合与不越界
- N1 内容（复核报告第 151 行）：`input_stable` 仅由 `before==after` 支持，建议 runner 增加 `before==baseline` 断言。
- 本切片以"新增可复用纯守卫 + 独立验证证据"方式闭合 N1，并明确不把守卫接入既有 runner（ADR §1 第 22 行、§4 第 51 行），以避免连锁重写冻结证据。理由已明确披露、可自洽；未改 runner、未改既有 metadata/raw/baseline/报告、未改 `src/`、未改 `check_m0.py`/trace/预算/业务 AC。✓
- 未发现把局部技术守卫称为业务行为、把局部 Green 升级为业务批准、或含糊不界定的表述；ADR §1/§5 与测试计划 §6 反复声明 42 条 AC/trace 仍 3 passed + 39 planned/not_run、真实来源/UAT/生产验收不变、不创建 commit、不发布、不触碰 `.legacy`。✓

### 2.6 测试接缝与 oracle
- ADR §2.5（第 34 行）与测试计划 §3（第 27 行）规定 oracle 为测试内手构造的基准映射与预期结果字典，不从被测实现反推；断言用完整或部分返回字典显式断言。✓
- G08（测试计划第 36 行）要求调用前深拷贝、调用后逐项相等，并对同输入连续两次调用结果 `==`。纯函数与不改输入有独立断言。✓
- 测试仅 import 新守卫与标准库；`tests/spec/test_m0_static_checks.py:11` 证实 `from tools.m0_trace_migration import …` 的 `tools.` 命名空间导入约定可用（`tools/` 无 `__init__.py`，为 PEP 420 命名空间包），新守卫可照此导入。✓

### 2.7 Docker 白名单是否无需改动
- `.dockerignore` 第 14–17 行含 `!tests/`、`!tests/**`、`!tools/`、`!tools/**`，新模块 `tools/input_identity_guard.py` 与新测试 `tests/spec/test_input_identity_guard_spec.py` 自动进入构建上下文。✓
- `Dockerfile` 第 39–40 行 `COPY tests ./tests` / `COPY tools ./tools` 整目录复制；`tests/spec/test_docker_contract.py:153–184` `permitted`/`copied` 断言已覆盖 `tools`/`tests` 目录来源。无需新增白名单条目。✓
- 新证据 `.metadata.json` 写入 `docs/test-reports/evidence/`，不在 `.dockerignore` 证据白名单内，故不进入容器构建上下文；`test_ignore_admits_only_reviewed_evidence_files`（第 228–275 行）按固定名单断言，新增证据文件不会使其失败。✓

### 2.8 受保护清单 successor 理由
- 只读核验：v18 budget/handoff 的 `sha256` 条目分别为 **70 / 57**（与 ADR §4 声称一致）；两份清单全文均**不含** `input_identity`/`input_identity_guard` 引用，且 `sha256` 键中**无任何 `tools/` 条目**。✓
- 新增测试 `tests/spec/test_input_identity_guard_spec.py` 不在 `sha256` 枚举中；既有被跟踪条目（含 `tests/spec/test_durable_rejection_handoff_spec.py`、`tests/spec/test_rejected_batch_stop_spec.py`）身份未变。故"未改变 v18 已跟踪的任何输入身份、不新增 successor"的理由**成立**。✓
- 先例张力见 N2。

### 2.9 门禁命令与证据格式一致性
- 测试计划 §5 目标集（G01–G09 + C00、全量 spec、全量 unit、`tools/check_m0.py`、`git diff --check`、无缓存 Docker checks）与 S3.25 最终整合节点（主报告 §2/§3）的命令形态一致；每项保存命令/UTC/退出码/完整输出/文件哈希/`.metadata.json`，证据写入 `docs/test-reports/evidence/` 且不覆盖 final-integration 证据。✓
- `ok=warnings=1 failures=0` 声明 `ok` 为证据时点快照、不作固定目标（测试计划第 54 行），与最终整合复核 N4 的处理一致；新增 `.metadata.json` 仅抬高 host M0 `ok`（`check_m0.py:77` 对每个 `.json` 输出 `JSON parsed`），Docker 侧证据 JSON 被白名单排除，符合既有节点惯例。✓

### 2.10 计数硬编码与 traceability 边界
- `tools/check_m0.py` 无 spec/test 计数硬编码：仅 `len(rows)`（第 276 行）与 `missing_planned`（第 278 行）动态计数，无 `764`/`1124`/`93` 等字面量。✓
- `docs/traceability.csv` 实测 42 行：`passed=3`、`planned=39`、`evidence=not_run` 39；3 项 passed 为 `T-WF-001-00`/`T-EXEC-001-00`/`T-OPS-001-00`（M0 技术退出）。与 ADR/测试计划/最终整合复核的"3 passed + 39 planned/not_run"边界一致。✓

---

## 3. 分级结论

### B（阻断）：0

无阻断项。N1 核心（G02）为真实行为 Red；不越界、测试接缝、Docker 白名单、门禁格式、计数边界均成立。

### R（需修订）：1

**R1 — `window_drift` 与 baseline 漂移"是否重复记录"规则自相矛盾且误引 G07**

- 位置：
  - `docs/adr/0059-input-identity-three-way-guard.md` 第 32 行（§2.3 约束 3）
  - `docs/test-plans/input-identity-three-way-guard-v1.md` 第 19 行（§2 表格 `window_drift` 行）、第 35 行（G07）
- 证据：
  1. ADR §2.3 标题"漂移分类互斥可判定"与其 `window_drift` 条件中的"（或已单独记 baseline_drift）"并存：字面把"已单独记 baseline_drift"列为并列收录条件，允许同一键同时进入 `baseline_drift` 与 `window_drift`，与"互斥"冲突。
  2. 测试计划 §2 将 ADR 解读为"不重复"并写"见 G07"；但只读推演显示 G07 中键 `a` 的 `after==before`，在"重复"与"不重复"两解读下 `window_drift` 均为 `["b"]`，G07 不能作为该规则的判定依据。
  3. 真正区分两解读的场景（三组都有键、`before!=baseline` 且 `after!=before`）未被 G01–G09 覆盖：不重复→`window_drift=[]`，重复→`window_drift=[键]`。
- 影响：不改变任何 G01–G09 预期，不影响 G02 与 N1 闭合；但规格自称精确互斥 7 键合同，却留下一个"实现成相反行为也不违反任何用例"的未决点。
- 建议：
  1. 将 ADR §2.3 的 `window_drift` 条件改为"且 `before[k]==baseline_declared[k]`（**即未记入 baseline_drift**）但 `after[k]!=before[k]`"，与"互斥"标题一致；
  2. 测试计划 §2 删除"见 G07"、改为"见 ADR §2.3"；若需用用例固化，可在 G07 中让键 `a` 同时含 baseline 与窗口漂移（例如将 `after["a"]` 由 `hA` 改为 `hZ`）并保留 `window_drift=["b"]` 预期，使该规则真正可测；
  3. 修订后须重新计算 ADR-0059 与测试计划的 SHA-256，更新主代理冻结记录与本报告 §1 哈希表；本报告其余结论自动保持。

### N（非阻断观察）：2

- **N1**：守卫未接入既有 runner，N1 为"能力 + 独立验证证据"级闭合。N1 字面建议"runner 增加 `before==baseline` 断言"，本切片明确不接入 runner（ADR 第 22/51 行），以新增可复用守卫与独立验证证据替代，理由是避免连锁重写冻结证据。理由披露充分、不越界；建议在实现复核证据中显式写明"N1 以守卫能力 + 独立验证证据闭合，runner 与冻结证据原字节保留，未直接新增 runner 断言"，避免读者误以为 runner 已改。
- **N2**：v18 successor 先例张力。两份 v18 清单确无新守卫/新测试引用，条目 70/57 与"不新增 successor"理由成立；但既往 successor 曾用 `added_test_files` 登记新增测试文件（如 `m1_cli_composition_review_fix_successor` 的 `tests/unit/test_cli_argument_stage_review_fix.py`）。建议实现复核时显式确认新增 `tests/spec/test_input_identity_guard_spec.py` 不被视为受保护输入，并确认 budget/handoff 原字节保留、70/57 不变（ADR §4 已列为复核项）。

---

## 4. 最终结论

**B=0 / R=1 / N=2。**

- **是否 Ready**：主体规格可支撑进入 Red 观察，但**尚未达到完全 Ready**。R1 为准入修订项：必须在 Red 观察完成后、进入唯一实现写域 `tools/input_identity_guard.py` 之前修订 ADR §2.3 与测试计划 §2，并重新计算/登记两份文件的冻结 SHA-256。
- **是否可进入 Red 观察**：**可以**。R1 不影响 G01–G09 任一预期值，也不影响 G02 的真实 Red 触发点与 N1 闭合；旧两向实现上的 Red 观察（断言失败、errors=0）可按测试计划 §4 独立进行。
- **不可**在 R1 未修订的情况下直接授权实现写域：否则规格中"互斥"合同与 `window_drift` 文本将持续矛盾，且无用例能发现实现取了相反解读。

报告结束。

---

## 5. R1 修订登记（主代理，2026-12-19）

- 原冻结哈希：ADR-0059 `b833e90cbb3a5e0a2124bf71882f2fbe086dbadb78e14a9c694040a92087a28b`、测试计划 `2800e5a65a8319276b646c741c525a3def09cdb4f09fa1422e5a3fa74b32541e`。
- 主代理按 R1 建议修订：① ADR §2.3 约束 3 将 `window_drift` 条件改为"且 `before[k]==baseline_declared[k]`（即未记入 `baseline_drift`）"，明确与 `baseline_drift` 互斥、同一键不得同时进入二者；② 测试计划 §2 `window_drift` 行删去"见 G07"、改引 ADR §2.3 并写明互斥不重复；③ G07 将 `after["a"]` 由 `hA` 改为 `hZ`，使键 `a` 同时满足 baseline 漂移与窗口漂移，预期 `window_drift=["b"]` 不变——由此 G07 可真正区分"重复/不重复"两解读，固化互斥规则。
- 修订后冻结哈希：ADR-0059 `a3422cae13031844f6efe2a09d55876385f0f6e136e9c478b73ffab240f82b93`、测试计划 `e2e3d12f6017bd37c19c538c4f3dd6a2c8dffb6f73fe5c9f9e0724a54728194b`。
- 修订未触碰任何实现写域、证据、源码、清单或 runner；§1–§4 其余核验结论自动保持。结论更新：B=0 / R=0 / N=2，规格 Ready，可进入 Red 观察与后续实现授权。
