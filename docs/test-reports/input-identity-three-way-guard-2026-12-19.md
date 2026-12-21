# ADR-0059 证据输入身份三向比对守卫 — 实现报告

日期：2026-12-19。对应 [ADR-0059](../adr/0059-input-identity-three-way-guard.md) 与[测试计划](../test-plans/input-identity-three-way-guard-v1.md)。这是纯工程/证据门禁加固节点，不新增业务行为、不产生新的业务 Red、不升级业务 AC。

## 1. 节点目的与闭合项

闭合 S3.25 后继 synthetic source 全链最终整合复核（`reviews/s3-synthetic-source-final-integration-2026-12-19.md`）的非阻断观察 N1：既有 final-integration 两个 runner 的 `input_stable = before == after` 只做两向比对，未断言 `before == baseline["baseline_sha256"]`，更强结论此前靠复核者手工逐项重算补齐。

本节点新增可复用的纯标准库守卫 `tools/input_identity_guard.py`，对 baseline 声明、执行前磁盘、执行后磁盘三组输入身份做三向比对并返回结构化漂移结果。守卫不接入既有 runner（避免连锁重写冻结证据），以“能力 + 独立验证证据”方式闭合 N1。

## 2. 规格冻结

- ADR-0059：`a3422cae13031844f6efe2a09d55876385f0f6e136e9c478b73ffab240f82b93`（R1 修订后）
- 测试计划：`e2e3d12f6017bd37c19c538c4f3dd6a2c8dffb6f73fe5c9f9e0724a54728194b`（R1 修订后）
- 独立 Ready：[报告](../reviews/input-identity-three-way-guard-ready-2026-12-19.md)，最终 B=0/R=0/N=2（R1 修订登记见其 §5）。

## 3. 真实 Red

在旧两向基线实现（`docs/test-reports/evidence/input-identity-guard-red-baseline-2026-12-19.py`，SHA-256 `6124da3c…`）上运行 G01–G09 + C00：

- 结果：**10 tests / 6 failures / 0 errors**，失败类型均为 `AssertionError`。
- 失败用例：G02（N1 核心）、G03、G04、G05、G06、G07。
- C00、G01、G08、G09 通过（旧实现在这些场景恰好正确）。
- G02 证明：`before==after` 但 `before!=baseline` 时，旧逻辑判 `stable=True`，漏判 baseline 漂移。
- 证据：`input-identity-guard-red-2026-12-19.txt`（SHA-256 `c73981ee…`）、`.metadata.json`。

## 4. 实现与写域

- 唯一实现写域 `tools/input_identity_guard.py`，SHA-256 `b4b34c520e6a5da9a6415bab7c64cc7811c8b72dae7ca7d492ea1f461467e85b`。
- 新测试 `tests/spec/test_input_identity_guard_spec.py`，SHA-256 `dca531f76398a37c790308cf62eef25fc979eb785e08c76f9a22ab9918c6e7e5`。
- 实现遵守 ADR §2：纯标准库、纯函数、不改输入、返回恰好 7 键、六个漂移列表确定性排序、`baseline_drift` 与 `window_drift` 互斥。
- 未改任何产品源码（`synthetic_source.py` 保持 `9c31ac24…`）、既有 runner、metadata/raw/baseline、ADR-0054–0058 及其测试、`.dockerignore`、`check_m0.py`、trace、预算。

## 5. Green 门禁

| 门禁 | 结果 | 证据 |
| --- | --- | --- |
| 目标测试 | 10/10 OK | `input-identity-guard-green-target-2026-12-19.txt` |
| 全量 spec | 774/774 OK（764+10） | `input-identity-guard-green-full-spec-2026-12-19.txt` |
| 全量 unit | 1124/1124 OK | `input-identity-guard-green-full-unit-2026-12-19.txt` |
| M0 | `ok=424 warnings=1 failures=0` | `input-identity-guard-green-m0-2026-12-19.txt` |
| `git diff --check` | exit 0（空） | `input-identity-guard-green-diff-2026-12-19.txt` |
| Docker checks（无缓存重建） | unit 1124 / spec 774 / M0 `ok=221 warnings=1 failures=0`，exit 0 | `input-identity-guard-docker-2026-12-19.{txt,metadata.json}` |

- Docker 镜像 `sha256:3d7397…`，created `2026-12-19T11:05:46Z`，落在 build 窗口内。
- 容器 spec 774 含新增 10 项，证明 `!tools/`、`!tests/` 放行新守卫与新测试；无需改 `.dockerignore` 白名单。
- 容器 M0 221 与主机 422 的差值来自 `.dockerignore` 排除新增证据 JSON（既有已知归因，非源码/测试差异）。
- M0 `ok` 为证据时点快照，不作为固定目标。
- 独立实现复核发现 B1：本报告第 15 行与实现复核报告正文两处相对链接误写为 `reviews/...`（相对 `docs/test-reports/` 或 `docs/reviews/` 均不成立），导致最终树全量 spec 2 failures、M0 `failures=1`。已修复两处链接语法（改为纯文本/`../reviews/`），于 `2026-12-19T11:09:59Z` 重跑全量 spec（774/774 OK）与 M0（`ok=424 warnings=1 failures=0`），重新固化 raw 证据；`ok` 由 422 漂移到 424 是证据 `.json` 增加所致，`failures` 保持 0。

## 6. 受保护清单与 successor

- v18 budget `95b9b353…`（70 项）、handoff `453ab77e…`（57 项）原字节保留。
- 本节点未改变任何 v18 已跟踪的输入身份；新增守卫在 `tools/`、新测试在 `tests/spec/`，均非 v18 清单条目；故不新增 successor。
- 由独立实现复核确认上述判断。

## 7. 边界

本节点仅提供可复用的输入身份三向比对守卫并固化验证证据，不把守卫接入既有 runner、不证明真实平台来源、服务事务或业务验收。完整 42 条 AC/trace 仍为 3 项 M0 passed + 39 项业务 planned/not_run；B11 完整注入、真实平台授权、商家 UAT 与生产验收仍 planned/not_run。未创建 commit、未发布、未发送消息、未触碰 `.legacy/pre-rebuild/`。
