# S3.25 后继 synthetic source 全链最终整合复核 — 独立复核报告

日期：2026-12-19。角色：独立复核（review），不参与执行与状态同步。

复核对象：`docs/test-reports/s3-synthetic-source-final-integration-2026-12-19.md`（主代理报告，SHA-256 `25f6feecb70f828e0bbf8990dd8549fb9c5b5062f9584a304463e96bd0db4f8e`）。

复核方式：全部为只读核验（`hashlib`/`shasum`、JSON/文本读取、`git status`/`git reflog`）。未重跑任何会改写证据或工作树的命令；未创建 commit、未发布、未触碰 `.legacy/pre-rebuild/`；除本报告外未新建或修改任何文件。

---

## 1. 必读输入哈希表

### 1.1 报告与元数据类

| 文件 | 声称 SHA-256（来源） | 本次重算 SHA-256 | 结论 |
| --- | --- | --- | --- |
| `AGENTS.md` | 无（必读输入） | `ac8289e17ddcf04242bbaabc175660f43ebac37839f86923a3602a1e32947201` | 已读回，边界约定见 §6 |
| 主报告 `.md` | 无自述哈希 | `25f6feecb70f828e0bbf8990dd8549fb9c5b5062f9584a304463e96bd0db4f8e` | 已读回 |
| baseline JSON | `1f2e1ee0…b3f6`（报告 §1） | `1f2e1ee0790654da8545e8b71805b9d1a086de9e7c5409d7f159e0930fc5b3f6` | 一致 |
| host runner `.py` | `0aa53d85…9ca1`（报告 §2） | `0aa53d85a9d02d18919ad0be106e1934e643d3f7f595145285eb0c5f0a7f9ca1` | 一致 |
| host metadata `.json` | `b34a387c…df88`（报告 §2） | `b34a387c11bb4d0246e14a7b90b0b3a49091bbf4f71735e8868f41576561df88` | 一致 |
| docker runner `.py` | `97eb8463…3e85`（报告 §3） | `97eb846344327627d840bee50c5b75047383883961a15446cdfcd9131d4c3e85` | 一致 |
| docker metadata `.json` | `88df135c…0207`（报告 §3） | `88df135cfc38d2cc81bf79c6d7bd5c2e449feb470cb78e1e6c9414c943730207` | 一致 |
| docker raw `.txt` | `16a577e3…4d119`（报告 §3） | `16a577e38710342de7e1e62efb88259dc141222fe5eb33c1a876036adff4d119` | 一致 |

### 1.2 host raw 输出（声称值来自 host metadata `runs[].raw_sha256`）

| raw 文件 | 声称 = 重算 SHA-256 | 退出码 |
| --- | --- | --- |
| `…-targets.txt` | `eb1833aa076a72d25c391e3be8ce6e32a483ae5b34cc3c9118216d91c298c0d2` | 0 |
| `…-unit.txt` | `70d2f90e7d8a5c9dd0d4df43856e8e26bd3fb3bff6fb750c52bd5415d1151ae2` | 0 |
| `…-spec.txt` | `ce384351d9140867fa36d222a9ba979f58abcf4456ecf13f1291cb3a3deac8f7` | 0 |
| `…-m0.txt` | `3448cd776bb4c9e691fbc0b004d94794babdc975c35f8077f4647c6b14bc05f4` | 0 |
| `…-diff.txt` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`（空文件） | 0 |

5/5 一致。

### 1.3 baseline_sha256 逐项对磁盘重算（声称值来自 baseline JSON，重算值逐项相同）

| # | 文件 | SHA-256（声称=重算） |
| --- | --- | --- |
| 1 | `src/shadow_rpa/execution/synthetic_source.py` | `9c31ac24a589cc95fdb7ed1e1a5b70bcd4b8036562e25954e18fa860c8a493c5` |
| 2 | `tests/unit/test_synthetic_source_reader.py` | `d52402756c49b2cd51dd388511ca7fbd265314b5809bc9c0a65a5201e9a4204c` |
| 3 | `tests/unit/test_synthetic_source_publish.py` | `5636bd43548e04a599167ab6c4cddc79e5abda7a0829d99d81eddc3e66fc3592` |
| 4 | `tests/unit/test_synthetic_source_publish_hardening.py` | `94856f748b2ef12f03ff3295ea5e3539ec13bc0528c1c74f50bd1952693573d6` |
| 5 | `tests/unit/test_synthetic_source_observation_hardening.py` | `99d1d684c13a00e32c01b60d6f003db2b847057be25d89fb93108dd52067c8b9` |
| 6 | `tests/unit/test_synthetic_source_reader_close_hardening.py` | `59a5823673aa39647b5d61c207a34d55f0cbdd3ccfa696d631a4071129f060e8` |
| 7 | `tests/spec/test_rejected_batch_stop_spec.py` | `8337e41ed59d6dc601317952b81bf5f43b74def4f9b6226a9566f41ef8f54570` |
| 8 | `tests/spec/test_durable_rejection_handoff_spec.py` | `ace0bdab6f2d3b7d2658ef23e892266f8b4aebc0c7886bd80b2d3d9d438fb30a` |
| 9 | `tests/spec/test_terminal_attempt_cleanup_spec.py` | `7ce7abdbed762fcbc2029aabba734ec8dd45819b25eff61e6231c9bd4661f195` |
| 10 | `tests/spec/test_safety_incident_spec.py` | `b46afdb8c38e06794c78fe299c5cd49216f564d38192815be31bc7219098ed8c` |
| 11 | `tests/spec/test_step_service_linkage_spec.py` | `79a821ecced8c4b632a81ba85f83bcf7c278ce756dacd677ff2c88421e327052` |
| 12 | `tests/spec/test_attempt_receipt_budget_spec.py` | `1c81154db3ba5a858f9297c85a69e18a979b2851175d3653aeb5a3bf724d5ef6` |
| 13 | `docs/adr/0054-synthetic-reader-minimal-slice.md` | `5176d670f0446368ddf73ecad8c1e618215bb11f64c5926e817232a009cbe416` |
| 14 | `docs/adr/0055-synthetic-publish-recovery-minimal-slice.md` | `4ea44966eda9093d84732317ce6b138368a7bbd802f4a59f746524540a2eca74` |
| 15 | `docs/adr/0056-synthetic-publish-effect-identity-hardening.md` | `48f38252b7b9f3622cbd00523ae06c9e7e80f6484775bd782be2e7a68da77e50` |
| 16 | `docs/adr/0057-synthetic-runtime-observation-hardening.md` | `7ebc827ee2d95b888723455e20db88b1c986b3fabaf06ad8eb54537d4d8bb68c` |
| 17 | `docs/adr/0058-synthetic-reader-close-isolation.md` | `ee489c1b4708fb95398d3791d954276d28ac577b1fe25661909a9e2d77068310` |
| 18 | `docs/test-plans/s3-synthetic-reader-minimal-v1.md` | `f3a9661571fefbafe1e32a7e42f3e9e85ca4710d9929a5a9b904fafa005eefa0` |
| 19 | `docs/test-plans/s3-synthetic-publish-recovery-v1.md` | `63da419e7b879f516392698f2fb277ba364a0478c7678758dac6ffaa29012926` |
| 20 | `docs/test-plans/s3-synthetic-publish-effect-hardening-v1.md` | `7955d9273e6d568b683e4143f2fe210360984857edfb15e9651aeecd46ff730a` |
| 21 | `docs/test-plans/s3-synthetic-runtime-observation-hardening-v1.md` | `5dce189d5ccc65baaeeef6335479fba4ce058194304c881ff95838fac766e8b4` |
| 22 | `docs/test-plans/s3-synthetic-reader-close-hardening-v1.md` | `e28538bed3023df6d82a3202ad63e6e1ddb47af9357c42f630fca16c20c46d34` |
| 23 | 蓝图 `s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json` | `3b884e8dcc5ff8a42068413acb351fd26d4b974dde23093d74240972c8b7fb68` |
| 24 | v18 budget `…protected-inputs-v18-2026-12-19.json` | `95b9b35324c73e7eaeb693c273faa01e11063e1f7f974c90e73dc5141d6b65ca` |
| 25 | v18 handoff `…protected-inputs-v18-2026-12-19.json` | `453ab77e7abf353294688d13311835ede529716fb02f00b2616597df5b6b07bd` |
| 26 | `.dockerignore` | `18b97af4f84fb67d4e2338fe252a844ddada6f884f5ec05f80c02a609ee12dca` |
| 27 | `tests/spec/test_docker_contract.py` | `18bb6f5bf214c32cc5ed2fb16feb7d8dc92777657acfb7696e3885c6f1414456` |

**27/27 缺失 0、不符 0**。注意：实际条目数为 **27**，不是报告所称的 28（见 R1）。

冻结哈希（baseline JSON `frozen_evidence_hashes`）：ADR-0058 `182188df013be490ddb49d29d127c315181c7fe69de0a0be589ab6be6e90a581`；测试计划 `5eff9787e851571534616df6bca90c390a58de13ba6b5050089dbf8e8f11f3e1`。与当前磁盘哈希确实不同，详见 §5。

---

## 2. 逐项核验结论

### 2.1 baseline 一致性与 `input_stable`

- 27 项 `baseline_sha256` 逐项对磁盘重算：全部一致（§1.3）。
- host metadata：`before == after`（27 项），且 `before`/`after` 均与 `baseline_sha256` 逐项相同，`input_stable=true` 字段与之一致。
- docker metadata：同上，`before == after == baseline_sha256`，`input_stable=true` 一致。
- 结论：报告"输入身份在执行窗口内未变"成立。**但报告三处写"28 项"，实际为 27 项（R1）。**
- 边界说明（N1）：runner 的 `input_stable` 仅比较 `before==after`，并未直接比对冻结 baseline；更强结论由本次独立逐项重算支撑，故结论仍成立。

### 2.2 metadata / raw / runner SHA-256

§1.1、§1.2 全部重算一致。docker metadata 中 `image.id` 为截断值 `sha256:213d3`（12 字符），报告 §3 引用的是 `full_id` `sha256:213d35d6a5e09d004716fe3f78560d30283bfa3827e4732cb14face23a78810f`，与 metadata 一致（见 N5）。

### 2.3 raw 文件内容计数

| 报告声称 | raw 文件实测 | 结论 |
| --- | --- | --- |
| targets `Ran 93 tests ... OK` | `Ran 93 tests`，末尾 `OK` | 一致 |
| 全量 unit `Ran 1124 tests ... OK` | `Ran 1124 tests`，末尾 `OK` | 一致 |
| 全量 spec `Ran 764 tests ... OK` | `Ran 764 tests`，末尾 `OK` | 一致 |
| M0 `SUMMARY ok=419 warnings=1 failures=0` | 同文；`WARN 32 planned test paths are absent` | 一致 |
| diff 空输出 | 文件长度 0，哈希为空串哈希 | 一致 |
| Docker `Ran 1124`、`Ran 764`、`SUMMARY ok=221 warnings=1 failures=0` | docker.txt 第 260/265/491 行分别命中，无 `FAILED` | 一致 |

### 2.4 UTC / 退出码 / 镜像 / `--no-cache`

- host 窗口：metadata `06:02:21.039208Z → 06:02:30.729682Z`，与报告 §2 一致；5 个 run 的 `exit_code` 均为 0。
- docker 窗口：metadata `06:02:50.237849Z → 06:04:17.122957Z`，与报告 §3 一致；build、run 两步 `exit_code` 均为 0，总 `exit_code=0`。
- 镜像：`shadow-rpa-checks:latest`，`full_id` 与 `created_at=2026-12-19T06:04:07.351191675Z` 与报告一致；创建时间落在 build 窗口（06:02:50→06:04:08）内，自洽。
- `--no-cache`：docker runner 第 50 行与 docker metadata `steps[0].command` 均含 `docker compose build --no-cache checks`；docker.txt 显示全新 build 过程（load Dockerfile/context、FROM 解析、DONE），与"无缓存重建"一致。

### 2.5 Docker M0 221 与主机 419 的差异归因

- `tools/check_m0.py:project_json` 对构建上下文中所有 `.json` 逐一输出 `OK JSON parsed:`。实测 JSON parsed 行数：host=412、docker=214、ADR-0058 m0-green 证据=408；对应 `ok` 差值恰好等于 JSON 文件数差值（419-221=198、419-415=4）。
- host 与 docker 的 `before`/`after` 中源码与测试文件哈希完全相同且等于 baseline；差异只能来自构建上下文中 `.json` 文件数不同。
- `.dockerignore` 为 `**` 全排除 + 显式 `!` 白名单；白名单中无任何 `final-integration` 条目，本节点新增证据 JSON 不在容器内。
- 结论：报告"差异来自 `.dockerignore` 白名单构建上下文，不是源码或测试差异"成立。报告未把 221 当固定目标（见 §6）。

### 2.6 ADR-0058 / 测试计划漂移

- 当前磁盘哈希 `ee489c1b…` / `e28538be…` 与 baseline JSON 记录一致（§1.3）；冻结哈希 `182188df…` / `5eff9787…` 来自 Ready 复核收口（见 `docs/reviews/s3-synthetic-reader-close-hardening-ready-2026-12-19.md:135`）。
- 当前两份文件状态行确实包含 Ready/实现复核完成后的新增文本（ADR-0058 第 3 行、测试计划第 3 行），与"状态行更新"说明方向一致。
- v18 budget/handoff（70/57 项，`sha256` 字段计数已核实）不含 `182188df`/`ee489c1b`/测试计划文件名的哈希引用，仅通过 `synthetic_reader_close_isolation_successor.modified_sha256` 引用源码与两个守卫；漂移不影响清单引用。
- 报告"不影响合同语义"：当前 ADR 第 20 行仍声明 8 码集合、状态表、trace 不变；未发现语义变更。但"仅"字无法字节级复核（N2）。
- 报告把该先例写作"与 ADR-0058 实现复核 N1 同类"属误引（R2）：实现复核 N1（`…implementation-2026-12-19.md:121`）是 M0 计数时点差异 `415 vs 418`；状态行更新的先例是 Ready 复核 N1（ADR-0057，`…ready-2026-12-19.md:125`）与运行时观察 Ready N6。

### 2.7 边界声明

- `docs/traceability.csv`：42 行，`passed=3`、`planned=39`，`planned` 行 `evidence=not_run`；报告"3 项 M0 passed + 39 项业务 planned/not_run"成立。
- 报告 §1、§3、§4 明确不升级业务 AC/trace，不声称 B11、真实平台、UAT、生产验收；未发现把验证节点称为新 TDD 切片、把容器计数当固定目标、或把局部 Green 升级为业务批准的表述。
- `git reflog`：HEAD 仍为 `4344ecfc`（2026-12-03），近 8 条无 2026-12-19 新 commit；报告"未创建 commit"成立。"未发布"与"未改 `.legacy/pre-rebuild/`"为边界声明，证据集内无反面证据；本复核按指令未检查 `.legacy` 内容（N3）。

---

## 3. 分级结论

### B（阻断）：0

无阻断项。证据真实、自洽、未越界，核心验证结论成立。

### R（需修订）：2

**R1 — baseline 条目计数错误（事实性）**
- 位置：`docs/test-reports/s3-synthetic-source-final-integration-2026-12-19.md` 第 7 行（"记录 28 项输入"）、第 30 行（"对 28 项基线输入执行前后哈希比对"）、第 38 行（"容器前后 28 项基线输入哈希同样稳定"）。
- 证据：`baseline_sha256` 实际键数 = 27（§1.3 逐项表）；host/docker metadata 的 `before`/`after` 键数均 = 27；全部 27 项对磁盘一致。
- 建议：三处 `28` 改为 `27`；如状态文档引用该数字，同步核对。

**R2 — 漂移先例误引（引用精度）**
- 位置：主报告第 16 行；`docs/test-reports/evidence/s3-synthetic-source-final-integration-baseline-2026-12-19.json` 第 39 行 `note` 字段（同样表述）。
- 证据：`docs/reviews/s3-synthetic-reader-close-hardening-implementation-2026-12-19.md:121` 的 N1 为 M0 计数时点差异（`ok=415` vs `ok=418`），非状态行更新；状态行更新的对应先例为 `docs/reviews/s3-synthetic-reader-close-hardening-ready-2026-12-19.md:125` 的 N1（ADR-0057）及 `...runtime-observation-hardening-ready-2026-12-19.md` 的 N6。
- 建议：改为"与 ADR-0058 **就绪复核** N1（状态行更新）同类"，或删除具体 N1 引用仅保留"与既往状态行更新同类"；两处同步。

### N（非阻断观察）：5

- **N1**：`input_stable=true` 由 metadata `before==after` 支持，但 runner 未直接比较 `before==baseline`；本次已独立重算补齐该更强校验。建议后续 runner 增加该断言。
- **N2**："差异仅来自状态行更新"中的"仅"无法字节级复核——冻结版本只保留哈希、未保留字节或 diff；当前状态行新增文本与说明一致。建议未来冻结时留存字节或 unified diff。
- **N3**："未发布""未改 `.legacy/pre-rebuild/`"属边界声明，证据集内无独立验证记录；本复核按指令未检查 `.legacy`。未发现矛盾。
- **N4**：M0 `ok` 为时点快照（随 `.json` 文件数变化）：host 412 / docker 214 / ADR-0058 408 条 JSON parsed，差值可完全解释 419/221/415。报告未将其当固定目标，合规；后续引用时应注明时点。
- **N5**：docker metadata 的 `image.id` 为 12 字符截断 `sha256:213d3`，报告引用的是 `full_id`；两者一致，但读者需区分字段。

---

## 4. 最终结论

**可进入状态同步，但须先修订 R1、R2（均为表述/引用层面，不涉及任何门禁或证据重算）。**

- 无 B：报告及证据真实、自洽、未越界；27 项输入对磁盘一致、`input_stable` 由 metadata 支持、全部 SHA-256/计数/UTC/退出码/镜像/`--no-cache` 重算一致、Docker 与主机计数差归因正确、边界声明成立、无过度表述。
- R1（28→27）与 R2（N1 误引）不改变任何验证结论，但属证据固化文档中的事实性错误，建议在状态同步前或同步同时修正；修正后本复核结论自动保持。

复核报告结束。

---

## 5. R1/R2 修订登记（主代理，2026-12-19）

- 原复核时主报告 SHA-256 为 `25f6feecb70f828e0bbf8990dd8549fb9c5b5062f9584a304463e96bd0db4f8e`；主代理已按 R1 将三处“28 项”改为“27 项”，按 R2 将漂移先例改为“ADR-0058 就绪复核 N1（状态行更新漂移）”，并声明冻结 baseline JSON 的 note 作为历史证据原字节保留、以主报告更正为准。修订后主报告 SHA-256 为 `856b682902b5b333bca554b896c513591749312c4ed1080643c395f3c0c6b8f3`。
- 修订未触碰任何门禁输出、metadata、runner、baseline JSON 或源码/测试；baseline JSON SHA-256 仍为 `1f2e1ee0790654da8545e8b71805b9d1a086de9e7c5409d7f159e0930fc5b3f6`，原第 §1–§4 核验结论继续成立。
- 结论更新：B=0 / R=0 / N=5。N1–N5 仍为非阻断观察，不影响进入状态同步。
