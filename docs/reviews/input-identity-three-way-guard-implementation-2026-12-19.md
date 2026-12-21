# 实现复核报告：ADR-0059 证据输入身份三向比对守卫最小切片

日期：2026-12-19。角色：独立实现复核（review），不参与本节点实现与状态同步。

Git 根：`/Users/jj/ai-project/lunwenxiugai/shadow-rpa`（`lunwenxiugai` 不是 Git 根）。复核方式：全部只读核验（`shasum -a 256`、Python 标准库只读读取与内存推演、`grep`、`git status`/`git reflog`、只读门禁命令 `.venv/bin/python -B -m unittest ...`、`tools/check_m0.py`、`git diff --check`）。未运行会改写工作树的命令（未重建 Docker 镜像、未重写证据、未修改任何文件、未创建 commit、未发布、未触碰 `.legacy/pre-rebuild/`）。除本报告外未新建或修改任何文件。

---

## 1. 必读输入哈希表（本次逐项读回并重算 SHA-256）

| # | 文件 | 本次重算 SHA-256 | 声称/冻结值核对 |
| --- | --- | --- | --- |
| 1 | `AGENTS.md` | `ac8289e17ddcf04242bbaabc175660f43ebac37839f86923a3602a1e32947201` | 与 Ready 报告 §1 一致 ✓ |
| 2 | `docs/adr/0059-input-identity-three-way-guard.md` | `a3422cae13031844f6efe2a09d55876385f0f6e136e9c478b73ffab240f82b93` | 声称 `a3422cae…`（R1 修订后）**一致** ✓ |
| 3 | `docs/test-plans/input-identity-three-way-guard-v1.md` | `e2e3d12f6017bd37c19c538c4f3dd6a2c8dffb6f73fe5c9f9e0724a54728194b` | 声称 `e2e3d12f…`（R1 修订后）**一致** ✓ |
| 4 | `docs/reviews/input-identity-three-way-guard-ready-2026-12-19.md` | `6ca2e88d831f17906cedb48e920cb8d2ebc2a6dd686a01f4c70f1508cd307035` | 内容确认 B=0/R=0/N=2、§5 R1 修订登记；哈希未单独声称 |
| 5 | `docs/test-reports/input-identity-three-way-guard-2026-12-19.md` | `1b284b010af48b84b388470232f7a3789e2527bf4f0a3b8a0880b5b92d9f8b67` | 声称 `1b284b01…` **一致** ✓ |
| 6 | `tools/input_identity_guard.py` | `b4b34c520e6a5da9a6415bab7c64cc7811c8b72dae7ca7d492ea1f461467e85b` | 声称 `b4b34c52…` **一致** ✓ |
| 7 | `tests/spec/test_input_identity_guard_spec.py` | `dca531f76398a37c790308cf62eef25fc979eb785e08c76f9a22ab9918c6e7e5` | 声称 `dca531f7…` **一致** ✓ |
| 8a | `…/evidence/input-identity-guard-red-baseline-2026-12-19.py` | `6124da3c4526877d9f51e4bf1fc34b9ced959193c064e8aaafec74df08c6a5e2` | 声称 `6124da3c…` **一致** ✓ |
| 8b | `…/evidence/input-identity-guard-red-2026-12-19.txt` | `c73981ee86f57b9705ff97cd16e1735600c15a4994a2d1aa9be0d925b2591cd0` | 报告 §3 声称 `c73981ee…` **一致** ✓ |
| 8c | `…/evidence/input-identity-guard-red-2026-12-19.metadata.json` | `8f45c07cfed8915a232b7c653b868cb5af8865668421410d57c9916210f3401c` | 未单独声称；指向的 raw/baseline/test/spec_freeze 哈希全部自洽 ✓ |
| 9 | `…/evidence/input-identity-guard-green-target-2026-12-19.txt` | `3ea9960691ad42bb7d19b05ba344e1add18c1bf3adf2c805e4f85bf7148eba00` | 声称 `3ea99606…` **一致** ✓ |
| 10a | `…/evidence/input-identity-guard-green-full-spec-2026-12-19.txt` | `944fe910fee2e86b70cba0e6a8fd67595266cb772114ac18651255e8580b540b` | 声称 `944fe910…` **一致** ✓ |
| 10b | `…/evidence/input-identity-guard-green-full-unit-2026-12-19.txt` | `1880158b2d4ea0a4ba6b2f281d81a0ca43930532df9a470b7f716f9ceae286c4` | 声称 `1880158b…` **一致** ✓ |
| 10c | `…/evidence/input-identity-guard-green-m0-2026-12-19.txt` | `b73b04eed65b911b4f8f18a64fddfe22bcb73303be2ef1ed3e2885894c8a9901` | 声称 `b73b04ee…` **一致** ✓ |
| 10d | `…/evidence/input-identity-guard-green-diff-2026-12-19.txt` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 声称 `e3b0c442…`（空文件）**一致** ✓ |
| 11a | `…/evidence/input-identity-guard-docker-runner-2026-12-19.py` | `194e4e1648b8b411026ab0adbc5388fe4de59196f173c6e9853d34e167e48400` | 已读回；未单独声称 |
| 11b | `…/evidence/input-identity-guard-docker-2026-12-19.txt` | `e90907838509ddda039336badcb156b32eae8b25688e1b0cb5a5e4e6f3086055` | 与 docker metadata `evidence.sha256` **一致** ✓ |
| 11c | `…/evidence/input-identity-guard-docker-2026-12-19.metadata.json` | `fb30c4296ac1e3e30b1e4c1b03f582aaa98e424624e6f3b57313bd4aef5aab59` | 未单独声称；字段自洽 ✓ |
| 12 | `…/evidence/input-identity-guard-green-2026-12-19.metadata.json` | `76d5999bee9bebc67b47385afa61ff74534c219e181b46d175e68cc2d7aeb70c` | 声称 `76d5999b…` **一致** ✓ |
| 13a | `…/s3-synthetic-row-shared-budget-successor-protected-inputs-v18-2026-12-19.json` | `95b9b35324c73e7eaeb693c273faa01e11063e1f7f974c90e73dc5141d6b65ca` | 声称 `95b9b353…`，`sha256` 字典 **70** 项 ✓ |
| 13b | `…/s3-synthetic-row-shared-handoff-successor-protected-inputs-v18-2026-12-19.json` | `453ab77e7abf353294688d13311835ede529716fb02f00b2616597df5b6b07bd` | 声称 `453ab77e…`，`sha256` 字典 **57** 项 ✓ |
| 14 | `docs/traceability.csv` | `b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629` | 与 Ready 报告 §1 一致；实测 42 行、3 passed / 39 planned-not_run ✓ |
| 15a | `…/evidence/s3-synthetic-source-final-integration-host-runner-2026-12-19.py` | `0aa53d85a9d02d18919ad0be106e1934e643d3f7f595145285eb0c5f0a7f9ca1` | 与 Ready 报告 §1 冻结值一致，未改动 ✓ |
| 15b | `…/evidence/s3-synthetic-source-final-integration-docker-runner-2026-12-19.py` | `97eb846344327627d840bee50c5b75047383883961a15446cdfcd9131d4c3e85` | 与 Ready 报告 §1 冻结值一致，未改动 ✓ |
| 15c | `…/evidence/s3-synthetic-source-final-integration-baseline-2026-12-19.json` | `1f2e1ee0790654da8545e8b71805b9d1a086de9e7c5409d7f159e0930fc5b3f6` | 与 Ready 报告 §1 冻结值一致，未改动 ✓ |
| 15d | `src/shadow_rpa/execution/synthetic_source.py` | `9c31ac24a589cc95fdb7ed1e1a5b70bcd4b8036562e25954e18fa860c8a493c5` | ADR/报告声称 `9c31ac24…` **一致**，产品源码未改 ✓ |
| 15e | `tools/check_m0.py` | `bd1b2aea94ecb0b4788c5dc1bf01182306486cb7f6b3c2ad9e6a7b5f2352cb5f` | 与 Ready 报告 §1 一致，未改动 ✓ |
| 15f | `.dockerignore` | `18b97af4f84fb67d4e2338fe252a844ddada6f884f5ec05f80c02a609ee12dca` | 与 Ready 报告 §1 一致，未改动 ✓ |

哈希结论：**所有声称哈希与磁盘逐字符一致**；三份 `.metadata.json` 与对应 raw/基线/测试/规格冻结哈希全部自洽。无哈希造假或无心漂移。

---

## 2. 逐项核验结论

### 2.1 角色与边界（AGENTS.md）
- 复核仅出本报告，未写实现/测试写域、未同步状态、未创建 commit/发布/触碰 `.legacy`。`git reflog` HEAD 仍为 `4344ecfc`（2026-12-03），无 12-19 新 commit；`git status` 显示本节点新增文件均为未跟踪（`??`），无已暂存改动。✓

### 2.2 实现逻辑 correctness（审查重点）
- `tools/input_identity_guard.py:16` 的 `verify_input_identity` 仅依赖 `typing` 与内建 `dict`/`set`/`sorted`，无文件/网络 I/O、无副作用；入口处 `dict(...)` 三份拷贝（第 37–39 行）保证纯读不改输入。✓
- `stable`（第 58–65 行）要求六个漂移列表全空：等价于键集合三者相等且逐项值三者相等（`baseline_declared == before == after`），闭合 ADR §2.2。✓
- `baseline_drift`（第 51 行）= 三向共有键且 `before[k] != baseline[k]`；`window_drift`（第 53–56 行）= 三向共有键、不在 `baseline_drift_set` 且 `after[k] != before[k]`——即隐含 `before[k]==baseline[k]`，与 ADR §2.3 **R1 修订后**文本（第 32 行"即未记入 baseline_drift"）一致，两列表互斥、同一键不会重复。✓
- `missing_in_*`/`extra_in_*`（第 45–48 行）基于集合差，六个列表均 `sorted`，确定性排序。✓
- 返回恰好 7 键（第 67–75 行）。✓
- 独立穷举核验：对 `{'a','b'}` 子集与 `h1/hX` 取值组合共 **729 例**，逐例断言 stable 等价性、输入不变、全列表有序、互斥、键集精确——**0 违例**。✓
- 结论：三向比对真实闭合 N1（旧 `before==after` 在 baseline 漂移时漏判），互斥规则按修订后规格实现，纯函数/不改输入/确定性/纯标准库全部成立。

### 2.3 G01–G09 覆盖与 oracle
- `tests/spec/test_input_identity_guard_spec.py` 仅 import 新守卫与标准库（`copy`/`unittest`），oracle 为文件内手构造的映射与期望字典（第 16–25、46–57、64–70、116–121 行），不从被测实现反推。✓
- G01 三向全等、G02 baseline 漂移（N1 核心）、G03 窗口漂移、G04 before 缺键、G05 before 多键、G06 仅 after 缺键、G07 复合、G08 纯函数/不改输入、G09 空映射/幂等，另有 C00 签名与键集探测——全部覆盖 ADR §3/计划 §3 声明场景。✓
- G08（第 123–133 行）：调用前 `deepcopy` 三映射，调用后逐项相等断言，且同输入连续两次调用结果 `==`——真实验证不改输入与幂等。✓
- G07（第 110–121 行）：`after["a"]=hZ` 使键 `a` 同时满足 baseline 漂移与窗口漂移；实现只记入 `baseline_drift`，`window_drift=["b"]`。独立复核确认：若实现取"重复收录"相反解读，`window_drift` 会是 `["a","b"]`，故 G07 **真正区分** R1 的两种解读，修订有效。✓

### 2.4 Red 真实性
- Red 基线 `input-identity-guard-red-baseline-2026-12-19.py` 确为旧两向逻辑（`stable = before == after`，第 12–22 行），签名与 7 键结构与正式版一致，作为历史证据原字节保留（哈希 `6124da3c…`）。✓
- 独立复现（内存注入旧实现到 `sys.modules`，不落盘、不改文件，再用同一测试文件跑 unittest）：**10 tests / 6 failures / 0 errors**；失败用例 G02/G03/G04/G05/G06/G07；raw 输出中六处均为 `AssertionError`，无 `ImportError`/`ModuleNotFoundError`/`TypeError`/签名不匹配。与 red raw（第 18–90 行）及 metadata（`tests_run=10, failures=6, errors=0, failed_cases` 同集）完全一致。✓
- G02 失败点为 `assertIs(result["stable"], False)` 得到 `True`（raw 第 22–24 行）——正是"before==after 但 before!=baseline 时旧逻辑判 stable=True"的 N1 漏判，**真实行为 Red 成立**。✓

### 2.5 Green 门禁独立复跑（发现偏差，见 §3 B1）
只读复跑结果：
- 目标测试：`.venv/bin/python -B -m unittest tests.spec.test_input_identity_guard_spec -v` → `Ran 10 tests ... OK`，exit 0。**与报告 10/10 一致** ✓
- 全量 unit：`unittest discover -s tests/unit` → `Ran 1124 tests ... OK`，exit 0。**与报告 1124/1124 一致** ✓
- `git diff --check` → exit 0（空）。**与报告一致** ✓
- 全量 spec：`unittest discover -s tests/spec` → `Ran 774 tests ... FAILED (failures=2)`，exit 1。**与报告"774/774 OK"不一致** ✗（失败详情见 §3 B1）
- M0：`tools/check_m0.py` → `SUMMARY ok=423 warnings=1 failures=1`，exit 1。**与报告"ok=422 warnings=1 failures=0"不一致**（failures 非 0）✗（详情见 §3 B1）
- Docker checks：本次**未重建镜像**（避免改写工作树）；仅核验证据内部一致性——docker metadata `exit_code=0`、镜像 `sha256:3d7397b9…`、unit 1124 / spec 774、`SUMMARY ok=221 warnings=1 failures=0`、`input_stable=true`、identity_before/after 与当前守卫/测试哈希一致；raw 中确有 `sha256:3d7397b9…` 导出行与 1124/774/221 摘要。证据自洽 ✓
- **Docker 计数差归因**：`.dockerignore` 第 25 行 `docs/test-reports/evidence/**` 排除全部证据 JSON，仅第 26 行起逐项白名单放行；本节点新增的证据 `.json` 不在白名单，故容器 M0 只解析白名单内 JSON（ok=221），主机解析全部工作树 JSON（ok=422，复跑时因两份新 metadata JSON 漂移为 423/若修复链接则 424）。差值确来自证据 JSON 白名单，**非源码/测试差异**；容器与主机 unit 1124 / spec 774 一致，佐证无源码/测试漂移。✓

### 2.6 不越界、successor 与表述边界
- 未改产品源码：`synthetic_source.py` 哈希 `9c31ac24…` 与冻结值一致；未改 `check_m0.py`（`bd1b2aea…`）、`.dockerignore`（`18b97af4…`）、trace（`b249df0c…`）、v18 两份清单（`95b9b353…`/`453ab77e…`）、既有 runner 与 baseline（§1 第 15a–15c 行）。✓
- 未把守卫接入 runner：`grep` 确认 `verify_input_identity`/`input_identity_guard` 只出现在守卫自身、新测试与新 Docker 证据 runner 的**身份哈希常量**中；两个 final-integration runner（host 第 99 行、docker 第 87 行）仍是 `input_stable = before == after`，原字节保留。✓
- 未升级业务 AC：trace 仍 42 行、3 passed + 39 planned/not_run；报告 §7 与测试计划 §6 明确 42 条 AC/trace、真实来源、商家 UAT、生产验收仍 planned/not_run。✓
- 未把纯工具守卫误称为业务行为、未把局部 Green 升级为业务批准、M0 `ok` 明确为"证据时点快照，不作为固定目标"（green summary metadata `gates.m0.note`、报告 §5）。✓
- successor 理由成立：v18 budget/handoff 的 `sha256` 字典分别为 70/57 项，全文无 `input_identity`、`tools/`、`test_input_identity_guard` 引用；新增守卫在 `tools/`、新测试在 `tests/spec/` 均非 v18 条目；原字节保留。Ready N2 先例张力已显式确认。✓
- N1 闭合方式披露真实：报告 §1/§7 明确为"能力 + 独立验证证据"级闭合，未声称 runner 已新增断言。✓

---

## 3. 分级结论

### B（阻断）：1

**B1 — 实现报告引入破损相对链接，导致当前工作树全量 spec 与 M0 门禁失败，报告的 Green 声明在最终树上不可复现**

- 文件/行：`docs/test-reports/input-identity-three-way-guard-2026-12-19.md:15`
- 字段：Markdown 链接（源文本形如 `[报告]` 加相对路径 `reviews/input-identity-three-way-guard-ready-2026-12-19.md`）。报告位于 `docs/test-reports/`，而 Ready 报告位于 `docs/reviews/`；正确相对路径应为 `../reviews/input-identity-three-way-guard-ready-2026-12-19.md`。（此处以纯文本引用破损路径，避免复核报告本身再次引入断链。）
- 证据：
  1. `tools/check_m0.py:54–68` 的 `check_links` 在当前树输出 `FAIL missing relative link: docs/test-reports/input-identity-three-way-guard-2026-12-19.md -> reviews/input-identity-three-way-guard-ready-2026-12-19.md`；`SUMMARY ok=423 warnings=1 failures=1`（报告 §5 声称 `ok=422 warnings=1 failures=0`）。
  2. `tests/spec/test_m0_static_checks.py:314`：`AssertionError: missing relative links: docs/test-reports/input-identity-three-way-guard-2026-12-19.md -> reviews/input-identity-three-way-guard-ready-2026-12-19.md`。
  3. `tests/spec/test_m0_json_scan_boundary.py:31`：`self.assertEqual(completed.returncode, 0)` 因 M0 返回 1 而失败（`1 != 0`）。
  4. 全量 spec 复跑 `Ran 774 tests ... FAILED (failures=2)`；报告 §5 声称"全量 spec 774/774 OK"。
  5. 时序证据（mtime）：Green 证据写入于本地 19:04:25–19:04:26（11:04:13Z 起），而报告写入于 19:06:14；报告是在 Green 门禁取证**之后**才创建并引入破损链接，故当时取证为真、最终树回归。docker metadata（19:05:57）与 green summary metadata（19:06:07）又在 M0 取证之后新增两份 `.json`，使 `ok` 从 422 漂移（修复链接后应为 424，符合用户"ok 为时点快照、允许漂移"约定）；但 `failures=1` 不满足"只要 failures=0"的约定，构成阻断。
- 影响：不触及守卫实现与测试本身（目标测试、unit、diff-check、Red 均正确），但**最终树无法通过全量 spec 与 M0 门禁**，报告 §5 的 Green 声明不实，不能据此同步状态。
- 建议（属主代理写域，本复核不代改）：① 将第 15 行链接的相对路径改为 `../reviews/input-identity-three-way-guard-ready-2026-12-19.md`；② 重新独立复跑全量 spec 与 `tools/check_m0.py`，确认 `failures=0` 并重新取证（新 raw 哈希）；③ 更新报告 §5 表格与 green summary metadata 的 raw 哈希/计数；④ 重算实现报告 SHA-256（将不再是 `1b284b01…`，须同步登记）；⑤ 完成后重新提交实现复核。请勿改动守卫实现、测试、源码、runner、冻结证据或 v18 清单。（本建议中的路径均以纯文本引用，避免复核报告本身引入断链。）

### R（需修订）：0

除 B1 外未发现需修订项。守卫逻辑、G01–G09、Red、哈希、metadata 自洽、边界、successor、Docker 归因均成立。

### N（非阻断观察）：3

- **N1（承接 Ready）**：守卫未接入既有 runner，N1 以"能力 + 独立验证证据"闭合；runner 与冻结证据原字节保留，未直接新增 runner 断言。建议在状态同步文本中显式写明这一点，避免误读。
- **N2（承接 Ready）**：v18 successor 先例张力；本次已复核新增测试不被视为受保护输入、budget/handoff 原字节与 70/57 条目保留。
- **N3**：新 Docker 证据 runner（`input-identity-guard-docker-runner-2026-12-19.py`）自身仍用 `input_stable = before == after` 校验**两份证据文件**在构建前后的身份（metadata 显示 `true`）；该语境无 baseline 声明、对象亦非 product 输入身份，不构成 N1 复现，但读者不应把它与守卫的三向比对混同。

---

## 4. 最终结论

**B=1 / R=0 / N=3。**

- **是否可进入状态同步**：**否**。当前工作树全量 spec 774 中 2 failures、`tools/check_m0.py` `failures=1`，与实现报告声称的"774/774 OK、M0 failures=0"不符；根因为实现报告第 15 行破损相对链接（B1）。守卫实现、测试与 Red/Green 核心证据本身正确且哈希自洽，但须先按 §3 B1 修订并重新取证、重新复核，确认全量 spec 与 M0 均为 `failures=0` 后，方可进入状态同步。
- 未创建 commit、未发布、未触碰 `.legacy/pre-rebuild/`；除本报告外未新建或修改任何文件。

报告结束。

---

## 5. B1 修订登记（主代理，2026-12-19）

- 原实现报告 SHA-256 `1b284b010af48b84b388470232f7a3789e2527bf4f0a3b8a0880b5b92d9f8b67`；独立实现复核发现 B1，指出实现报告第 15 行链接相对 `docs/test-reports/` 误写为 `reviews/...`（不成立），并连带发现本复核报告正文第 98/106 行以 markdown 链接语法引用同一破损路径，被 `check_links` 当作真实链接，导致最终树全量 spec 2 failures、M0 `failures=1`。
- 主代理修订：① 实现报告第 15 行链接相对路径改为 `../reviews/input-identity-three-way-guard-ready-2026-12-19.md`；② 本复核报告第 98/106 行把示例链接改为纯文本路径引用（保留原意，不再引入断链）；③ 于 `2026-12-19T11:09:59Z` 重跑全量 spec（774/774 OK）与 `tools/check_m0.py`（`ok=424 warnings=1 failures=0`），重新固化两份 raw 证据；④ 更新 green summary metadata 的 spec/m0 raw 哈希与计数，并在实现报告 §5 增补 B1 处置说明。
- 修订后哈希：实现报告 `74f2b195995fe083bb756ddf91b51c14a4d5fa9200df9c33e34afb976b3217a1`、green summary metadata `eade416ea9433cfc6b2d64340211b955798f30841982a67140f63cfc7b91d4d9`。本复核报告在写入本节前的哈希为 `e0e382221b8b10882b0d59f015e13ca555aa2a9d1a3ca0a289b22414470cafa9`，写入本节后的最终哈希为 `7e0aee0964ef50300237e7da451e2c66bf2e4f733402866a3b76e8bd2a8382d2`。
- 最终复跑（主代理）：M0 `ok=424 warnings=1 failures=0`、全量 spec OK、全量 unit OK、`git diff --check` exit 0。守卫实现、测试、Red/Green 核心证据、Docker 证据、v18 清单均未改动。
- 结论更新：B=0 / R=0 / N=3，可进入状态同步。N1/N2/N3 承接原复核观察，均非阻断。
