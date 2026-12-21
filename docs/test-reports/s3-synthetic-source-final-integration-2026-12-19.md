# S3.25 后继 synthetic source 全链最终整合复核（2026-12-19）

日期：2026-12-19。节点性质：纯验证与证据固化，不是新的行为切片；不产生新的 Red，ADR-0054–ADR-0058 各自的 Red/Green 证据继续保留。范围：核对 ADR-0054–0058 已落地的本地合成 reader / publish / recover 技术链在当前工作树中的一致性，复跑主机与容器门禁，固化输入身份。边界：局部技术 Green 不代表业务批准；完整 42 条 AC/trace 仍为 3 项 M0 passed + 39 项业务 planned/not_run；真实平台来源/事务、商家 UAT、生产验收与 B11 完整注入路径不变。未创建 commit、未发布、未修改 `.legacy/pre-rebuild/`。

## 1. 冻结基线

基线文件：`docs/test-reports/evidence/s3-synthetic-source-final-integration-baseline-2026-12-19.json`，SHA-256 `1f2e1ee0790654da8545e8b71805b9d1a086de9e7c5409d7f159e0930fc5b3f6`。其 `baseline_sha256` 记录 27 项输入：实现源码、5 个 synthetic source 测试文件、6 个受保护输入 spec 守卫、5 份 ADR、5 份测试计划、蓝图、v18 budget/handoff 清单、`.dockerignore` 与 `tests/spec/test_docker_contract.py`。

关键身份：

- `src/shadow_rpa/execution/synthetic_source.py`：`9c31ac24a589cc95fdb7ed1e1a5b70bcd4b8036562e25954e18fa860c8a493c5`
- v18 budget：`95b9b35324c73e7eaeb693c273faa01e11063e1f7f974c90e73dc5141d6b65ca`（70 项）
- v18 handoff：`453ab77e7abf353294688d13311835ede529716fb02f00b2616597df5b6b07bd`（57 项）
- 蓝图：`3b884e8dcc5ff8a42068413acb351fd26d4b974dde23093d74240972c8b7fb68`

ADR-0058 与测试计划的当前磁盘哈希分别为 `ee489c1b…` / `e28538be…`，与证据 metadata 中冻结哈希 `182188df…` / `5eff9787…` 不同；差异仅来自收口时状态行更新，与 ADR-0058 就绪复核 N1（状态行更新漂移）同类，不影响合同语义或 v18 清单引用。冻结 baseline JSON 的 note 作为历史证据原字节保留，其旧表述以本处更正为准。

## 2. 主机门禁

metadata：`docs/test-reports/evidence/s3-synthetic-source-final-integration-2026-12-19-host-gates.metadata.json`，SHA-256 `b34a387c11bb4d0246e14a7b90b0b3a49091bbf4f71735e8868f41576561df88`。窗口 UTC `06:02:21.039208Z` → `06:02:30.729682Z`。runner SHA-256 `0aa53d85a9d02d18919ad0be106e1934e643d3f7f595145285eb0c5f0a7f9ca1`。

| 门禁 | 命令 | 退出 | 结果 | 原始输出 SHA-256 |
| --- | --- | --- | --- | --- |
| 合成源目标 | `.venv/bin/python -B -m unittest discover -s tests/unit -p "test_synthetic_source_*.py" -v` | 0 | `Ran 93 tests ... OK` | `eb1833aa076a72d25c391e3be8ce6e32a483ae5b34cc3c9118216d91c298c0d2` |
| 全量 unit | `.venv/bin/python -B -m unittest discover -s tests/unit` | 0 | `Ran 1124 tests ... OK` | `70d2f90e7d8a5c9dd0d4df43856e8e26bd3fb3bff6fb750c52bd5415d1151ae2` |
| 全量 spec | `.venv/bin/python -B -m unittest discover -s tests/spec` | 0 | `Ran 764 tests ... OK` | `ce384351d9140867fa36d222a9ba979f58abcf4456ecf13f1291cb3a3deac8f7` |
| M0 | `.venv/bin/python -B tools/check_m0.py` | 0 | `SUMMARY ok=419 warnings=1 failures=0` | `3448cd776bb4c9e691fbc0b004d94794babdc975c35f8077f4647c6b14bc05f4` |
| diff | `git diff --check` | 0 | 空输出 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

M0 的 419 高于 ADR-0058 证据中的 415，原因是本次证据文件落盘后静态扫描计数增加；唯一 warning 仍为 32 条 planned 测试路径尚未建立，failures=0。runner 对 27 项基线输入执行前后哈希比对：`input_stable=true`。

## 3. Docker 门禁

metadata：`docs/test-reports/evidence/s3-synthetic-source-final-integration-2026-12-19-docker.metadata.json`，SHA-256 `88df135cfc38d2cc81bf79c6d7bd5c2e449feb470cb78e1e6c9414c943730207`。runner SHA-256 `97eb846344327627d840bee50c5b75047383883961a15446cdfcd9131d4c3e85`。

命令：`docker compose build --no-cache checks && docker compose run --rm checks`。窗口 UTC `06:02:50.237849Z` → `06:04:17.122957Z`，两步退出码均为 0。镜像 `shadow-rpa-checks:latest`，ID `sha256:213d35d6a5e09d004716fe3f78560d30283bfa3827e4732cb14face23a78810f`，创建于 `2026-12-19T06:04:07.351191675Z`。原始输出 `docs/test-reports/evidence/s3-synthetic-source-final-integration-2026-12-19-docker.txt`，SHA-256 `16a577e38710342de7e1e62efb88259dc141222fe5eb33c1a876036adff4d119`。

容器内结果：`Ran 1124 tests ... OK`、`Ran 764 tests ... OK`、`SUMMARY ok=221 warnings=1 failures=0`。容器 M0 计数 221 与主机 419 的差异来自 `.dockerignore` 白名单控制的构建上下文，不是源码或测试差异；容器前后 27 项基线输入哈希同样稳定。

## 4. 结论

本节点确认：在 v18 保护清单与当前源码/测试/守卫身份下，ADR-0054–0058 的本地合成技术链在主机与无缓存重建容器中均通过完整回归与 M0 静态检查；输入身份在执行窗口内未变。该结论只覆盖本地技术整合，不新增业务行为，不升级任何业务 AC/trace，不构成真实平台授权、B11 完整注入、商家 UAT 或生产验收。独立完成复核后同步状态入口。
