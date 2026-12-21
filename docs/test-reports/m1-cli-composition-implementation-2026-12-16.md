# M1 无界面 CLI 组合根实现报告（2026-12-16）

结论：在 ADR-0052 r2 与测试计划 r2 冻结规格范围内，完成 `shadow_rpa.cli` 无界面组合根、C01–C16 主机单元测试、独立复核修复回归测试，以及 E01–E16 隔离容器端到端行为测试。独立实现复核原始结论为 B=1、R=2、N=2；处置后为 B=0、R=0、N=1（N-02 非阻断，因位于受保护字节集内暂不修改）。本报告**只接受“M1 无界面 CLI 本地合成闭环实现 Green”**，不接受完整 AC-CLI-001-01、B11、完整 M1 或生产验收。

## 1. 规格与范围

- ADR：`docs/adr/0052-m1-cli-composition-and-ingestion-entry-contract.md`，冻结 r2，SHA-256 `4b6c69c35abe98032acf8d2aceec420628862e0225fea3b53bfd344111d1dab4`。
- 测试计划：`docs/test-plans/m1-cli-composition-v1.md`，冻结 r2，SHA-256 `a298400f1dd2caaa29507fe76cefee9cfc758d401593b47bd62453e67a33cf9d`。
- 规格审查：`docs/reviews/m1-cli-composition-spec-2026-12-16.md`（r1）、`docs/reviews/m1-cli-composition-spec-r2-2026-12-16.md`（r2 与冻结前处置）。
- 实现复核：`docs/reviews/m1-cli-composition-implementation-2026-12-16.md`，含 §6 处置补记的最终 SHA-256 `ef16b99d1b2cab9599942d1d755790175a1af300ed2d81b7b82341665aead2b8`。
- 规格先于实现；Red 先于 Green；E2E 使用真实 Chromium 与真实 MySQL 8.4.13，但仍属于本地合成证据。

## 2. 实现文件

| 文件 | SHA-256 | 说明 |
| --- | --- | --- |
| `src/shadow_rpa/cli/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 空包标记，公开表面由 `main.py` 定义 |
| `src/shadow_rpa/cli/main.py` | `23ae1a409b25efcd2a62669f2f42aa5db23b95f95abcde2524829df73d7007b150a0712576550` | `main(argv=None, *, stdout=None, env=None) -> int`，`__all__ == ["main"]` |
| `tests/unit/test_cli_contract.py` | `c7b4a0db48da003b70fd56bf39f6253fea6193c02a929e44e8ae03a904b30e3e` | C01–C16，保留受保护字节不变 |
| `tests/unit/test_cli_argument_stage_review_fix.py` | `53b0f695299f2a7926aabf4366c48212d6cd6c20afca335807bdcba50d886073` | 复核 R-02 的独立回归测试，位于受保护字节集外 |
| `tests/e2e/test_headless_core_pipeline.py` | `bb2c364e2add6a95039aada184378882de0e27c6c2066753720c43bd679210fa` | E01–E16 |

实现遵守固定阶段顺序：argv 类型/语法/路径文本 → env Mapping 类型 → 配置读取与校验 → 源行读取与校验 → `SHADOW_RPA_MYSQL_PASSWORD` → `start_boundary_run` → `collect_bounded_orders` → `run.close()` → `apply_migrations`/`ingest_order_batch` → 规范 JSON 输出。复核 R-02 后，路径文本校验已前移到 `main()` 阶段①，严格先于阶段② env 类型检查；`argv` 注解与 ADR 对齐为 `Sequence[str] | None`。

输出固定为 `json.dumps(..., sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"`，stderr 为空。退出码 0–6、清理失败优先、13 键身份字段、凭据边界、AST 调用关键字与无驱动/无浏览器导入均按规格实现。

## 3. Red 证据

### 3.1 主机 C 系列 Red

- 证据：`docs/test-reports/evidence/m1-cli-composition-unit-red-2026-12-16.txt`
- 输出 SHA-256：`1df69af2a339bc17fea49bbe389eab9c0808aed62d20078856a650bd3d9b5d41`
- 结果：`Ran 32 tests … FAILED (failures=32)`，0 errors；全部为显式 `RED: target module shadow_rpa.cli.main is not implemented`。
- 元数据 SHA-256：`da38131ec980aff474aef77649a243f1358b51048a2c75b72ee81f44ef3d2814`。

### 3.2 隔离容器 E 系列最终 Red

原始 Red 在独立复核中被指出与最终测试字节脱节（R-01）。已按最终冻结 ADR/计划与最终 E2E 测试字节重新观察：

- 证据：`docs/test-reports/evidence/m1-cli-composition-e2e-red-2026-12-16.txt`
- 输出 SHA-256：`0f24d61baa32606279093362b8914b6c93f1208f1e3c7a1cfc0b4307c67db838`
- 结果：`Ran 16 tests … FAILED (failures=16)`，0 errors；16 条均为 `setUp` 中显式缺失模块断言（行 274）。
- 元数据 SHA-256：`d30a52e8745d499734a28321c9cc8e19903faad317517975c1fa6ac444fc6bbe`。
- 方法：临时源码副本移除 `shadow_rpa/cli`，挂载为 `/workspace/src:ro`；`tests` 与 `docs/test-fixtures` 仍为只读。浏览器、驱动、数据库或环境错误不计为业务 Red。

## 4. Green 证据

### 4.1 主机单元与静态检查

| 检查 | 结果 | 证据 SHA-256 |
| --- | --- | --- |
| CLI 单元测试 C01–C16 | `Ran 32 tests … OK` | `d5af0d0b088e655216faceb74d761d2d5d2d67457446bad8430a669a78b192a5` |
| 全量单元测试（含 R-02 回归） | `Ran 1015 tests … OK` | `a5d10980727a4fc8e954b97856ea20dfe785bd72a2120bf25c58e3fda1498ce6` |
| 全量 spec | `Ran 764 tests … OK` | `ff24f3b3b59359f018818dbff9f39692056eac54aecb32a3df8b96a2d3911677` |
| `tools/check_m0.py` | `SUMMARY ok=345 warnings=1 failures=0`，32 项 planned 路径缺失警告符合预期 | `dcd4c6891f894012fad963cd1451bfbbd935478152b8dc4a7e769779439560d8` |
| `git diff --check` | 退出码 0，空输出 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

`poetry check --lock` 在当前宿主 shell 无 `poetry` 可执行文件，记录 `not_run`（证据 `m1-cli-composition-poetry-check-2026-12-16.txt`，SHA-256 `e7fd4f68f9da8b626bd07dc20f4d439f69619c17e57fb1bc0ad6721151899f2f`）。等价检查由 Dockerfile builder 的 `RUN poetry check --lock && poetry install --only main --no-root --no-ansi` 在容器构建中执行且构建退出码 0（见 §4.3）。

### 4.2 隔离容器 E2E Green

- 证据：`docs/test-reports/evidence/m1-cli-composition-e2e-green-2026-12-16.txt`
- 输出 SHA-256：`64d52fe5f77e0b3c2bbfd5121f13050717e5b9995f9d45b784604b4da92af078`
- 结果：`Ran 16 tests … OK`，16/16 通过。该运行是复核修复后的 green4，覆盖 E01–E16 全部行为。
- 元数据 SHA-256：`3a5191eb00fb176b5cbc2b96a5ff333c693361f34ab7d8769daa56725f1626b8`。
- 临时镜像：`m1-cli-e2e:local`，镜像 ID `sha256:43ed130cf4567a546e4141e9fc69d8f27d42f79a8e78288caa61a824f403202d`，临时 Dockerfile SHA-256 `10e941ee137a5f5ffe6f32268244cbd787a30e4cff956a5bead9b49b5c5ec6ee`。
- 容器内版本：Playwright 1.66.0、greenlet 3.5.6、PyMySQL 1.2.4、cryptography 51.0.1、cffi 2.1.1、pycparser 3.12。
- MySQL 镜像 digest `sha256:a81d043930e51745522bd5c430961cf8286f0a23f0a9a2a6e0108f7ea71b0902`，`--network none`；CLI 以 `--network container:<mysql容器>`、只读根文件系统、非 root、cap-drop ALL、no-new-privileges、tmpfs 与合成凭据运行。
- 任何阶段结束均确认无 CLI/MySQL 容器残留，测试自身清理 `/tmp/shadow-rpa-boundary-*` 故障注入残留。

### 4.3 Docker checks

首次运行失败（证据 SHA-256 `7e7be01b2b7cfc06dcacd6826ed9b68178a9ff576ae958357731df0f1caac5d9`）：Unit 1014 OK，Spec 2 failures + 18 errors，原因是 v9 清单与 Markdown 相对链接引用的历史证据文件不在 `.dockerignore` opt-in 构建上下文内；容器内 `check_m0.py` 因此产生 468 条缺失链接失败。

修复方式：将 `.dockerignore`（SHA-256 `062155d4a18808a9bd4bf25cc85158fe9721389c6512cb371ad392fd8c36bf4e`）的证据放行从 9 项扩展为 **404 项显式文件清单**，来源为已审查 Markdown 相对链接、v9 受保护输入 `sha256` 键与此前历史日志；未列出的路径仍默认拒绝，合同中的 `unreviewed.txt` 等拒绝向量仍拒绝。

复核修复后最终重建与运行：

- build 证据 SHA-256：`2334e7a7d16298709c1a62c7506eda9b2a31089e73f735fa82952f73f931aae6`，退出码 0。
- run 证据 SHA-256：`464eef97dd4bb78233d75e8c4a6b957cbdf519387f47b03ad619deea3a1ce76c`，退出码 0。
- 结果：Unit `Ran 1015 tests … OK`；Spec `Ran 764 tests … OK`；`SUMMARY ok=195 warnings=1 failures=0`。
- checks 镜像 ID：`sha256:c8444930cf49c5b6c72d7643cbfdf1e103aaae94b837488954780217c1b3cd2b`。
- 元数据 SHA-256：`de22e0604dacfe89af35f12b2bca0ddcbef8978b10c70878976ba95e4a4773c9`。

`Dockerfile`、`compose.yaml`、`pyproject.toml`、`poetry.lock` 均未改动：SHA-256 分别为 `08ab2d15dcba4d1b517bc5e27d8626f195675ac275af6cf454df9a379c4b755a`、`3860b54450eb1941e6a1040c14394c77dd42beff826c1489a625ef9629d7d782`、`2b12de7f7c9784bec0368222e3124ba539f286a249d84470b7409d67d0dae49b`、`806e00e4da1805e0483e13ba4dd1d86dafb91ce41dcf6269bd5eee3bfe0a9979`。

## 5. 受保护输入 v9 维护

两份 v9 清单保留原文件名与条目数，追加 `m1_cli_composition_review_fix_successor`：

| 清单 | SHA-256 | `sha256` 条目 | `exact_src_files` |
| --- | --- | ---: | ---: |
| budget successor v9 | `5cf02c46c3141f2adeecbd8e6e7549a9b20f2a530790415b9c1a2d36af8d39e3` | 69 | 32 |
| handoff successor v9 | `86c3e73e8091346821f920a161d9f83cb90ca429df73d7007b150a0712576550` | 55 | 32 |

复核修复只更新 `src/shadow_rpa/cli/main.py` 与 `tests/spec/test_rejected_batch_stop_spec.py` 的实际哈希，以及四个内嵌 `PROTECTED_INPUTS` 守卫中的 `main.py` 哈希；C01–C16 测试文件字节未变。守卫文件最终哈希：

- `test_attempt_receipt_budget_spec.py`：`aa7d4852eb7301fe563050b096d3d7a79cefb7d36e78678dd437e8af8ef97806`
- `test_durable_rejection_handoff_spec.py`：`955087e561b961ffe9e8883ee74a1ee08bc9a85ccd39818797c43ead4925d5a2`
- `test_rejected_batch_stop_spec.py`：`82fbf186b91424f2e54b873f4c884e3bcb2de3286c005dd2dd81c47b11ffeb7f`
- `test_safety_incident_spec.py`：`d8304a5ae4db0f0384fd2b8014686062f2305a34a2d16b363926ee134ae9188a`
- `test_step_service_linkage_spec.py`：`56bf589eeab9a7b5bd9e8f8786565ecc6e1f699f6fb0ed4de54a6d80043069be`
- `test_terminal_attempt_cleanup_spec.py`：`1af7619b6ab6ef9ae11999258257af15640785359dae1199e0da4a57a8957486`

`docs/traceability.csv` 仍按 `tools.m0_trace_migration.protected_input_bytes` 的规范化字节校验，未修改。

## 6. 独立复核处置

原始复核报告结论：B-01（E2E Green 实际 2 失败且最终测试未复跑）、R-01（Red 元数据与最终字节不符）、R-02（路径文本校验晚于 env 类型检查）、N-01（argv 注解 `Any`）、N-02（C13 冗余三元）。

处置：

- B-01：green4 全绿，见 §4.2。
- R-01：最终字节 Red replay，见 §3.2。
- R-02：`_argv_path_text_ok()` 前移到 `main()` 阶段①，独立 C17 回归测试锁定组合向量。
- N-01：`argv: Sequence[str] | None`。
- N-02：保留；该行位于受保护 C01–C16 字节集，避免无谓膨胀，后续计划性修订处理。

处置后 B=0、R=0、N=1。复核报告 §6 已记录补记。

## 7. 未运行与不宣称项

- 不宣称完整 AC-CLI-001-01、AC-ADP-001-01、AC-DATA-001-01、AC-EXEC-002-01、AC-DATA-002-01 通过；不宣称 B11、完整 M1 或生产验收。
- `docs/traceability.csv` 仍为 3 项 M0 passed、39 项业务 planned/not_run。
- ADR §7 / 测试计划 §4.3 的 `not_run` 防御分支不因本切片转为已验证：启动失败且启动清理失败、`run.close()` 抛异常/非法返回、`cleanup_clock_invalid`、防御性 `canceled`、`waiting_human` 非 `"login"`、⑥⑦⑨⑩ 阶段非预期内部异常、`stdout.write` I/O 故障、`INGESTION_COMMIT_UNKNOWN`、1213 二次死锁、迁移中途 DDL 失败重跑等。
- 宿主 `poetry check --lock` 为 `not_run`，容器构建中的等价步骤为 Green。
- 未创建 commit、未发布、未发送消息、未安装 ADR-0051 之外依赖、未读取或修改 `.legacy/pre-rebuild/`。
