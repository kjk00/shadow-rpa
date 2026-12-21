# ADR-0059：证据输入身份三向比对守卫最小切片（关闭最终整合复核 N1）

状态：技术规格 Ready；最小切片局部技术实现完成并通过复核（Ready 审查 B=0/R=0/N=2，R1 修订闭环；实现复核 B=0/R=0/N=3）；日期：2026-12-19。关联：[ADR-0043](0043-m0-baseline-acceptance-and-m1-entry.md)、[ADR-0044](0044-m0-trace-migration-and-technical-exit.md)。主链 REQ-EXEC/证据门禁支撑项，不新增业务行为。本文只关闭 S3.25 后继 synthetic source 全链最终整合复核留下的非阻断观察 N1，不改变任何产品源码、公开 API、状态表、错误码集合、预算、trace 字段或业务验收口径，不代表业务批准；完整 42 条 AC/trace、真实来源、服务事务、商家 UAT 与生产验收仍 planned/not_run。

## 1. 背景与最小切片边界

最终整合复核（`docs/reviews/s3-synthetic-source-final-integration-2026-12-19.md`）结论 B=0/R=0/N=5，其中 N1：`input_stable=true` 由 metadata 的 `before==after` 支持，但 runner 未直接比较 `before==baseline["baseline_sha256"]`，更强结论由复核者手工逐项重算补齐；建议后续 runner 增加该断言。

现有两个 runner（`docs/test-reports/evidence/s3-synthetic-source-final-integration-{host,docker}-runner-2026-12-19.py`）均按：
- `before = {name: sha256(ROOT/name) for name in baseline["baseline_sha256"].keys()}`
- `after = {name: sha256(ROOT/name) for name in input_files}`
- `input_stable = before == after`

即只做执行窗口内两向稳定，未断言 `before == baseline["baseline_sha256"]`。若 baseline 文件声明与执行前磁盘身份不一致（例如 baseline 声明漂移、输入文件被替换或漏配），两向比对仍可能返回 `true`，产生虚假的“输入身份未变”结论。

本切片只做以下一件事：

- **G-A 三向比对纯守卫**：新增 `tools/input_identity_guard.py`，仅用 Python 标准库，提供 `verify_input_identity(baseline_declared, before, after) -> dict`，对三组输入身份映射做三向比对并返回结构化结果：`stable`、`baseline_drift`、`window_drift`、`missing_in_before`、`missing_in_after`、`extra_in_before`、`extra_in_after`。`stable` 为真当且仅当三组键集合完全一致且逐项哈希完全一致（即 `before == baseline_declared` 且 `after == before`）。

不实现、不改变：

- **不改 runner 与既有证据**：两个 final-integration runner、其 metadata/raw、baseline JSON、主报告与独立复核报告一律保持原字节；本切片不把守卫接入既有 runner（避免连锁重写冻结证据），只提供可复用守卫与独立验证证据。
- **不改产品源码**：`src/` 下任何文件不变；`synthetic_source.py` 保持 `9c31ac24…`。
- **不改判定策略与阈值**：不新增错误码、不改 `check_m0.py`、不改 trace、不改预算、不改业务 AC/trace 状态。
- **不改公开 API**：守卫是新增独立工具模块，不改变任何既有模块的导入、签名或行为。
- **不升级验收**：不把局部技术守卫当作业务批准；不创建 commit、不发布、不触碰 `.legacy/pre-rebuild/`。

## 2. 不可妥协约束

1. **纯标准库、纯函数**：守卫只依赖 `dict`/`set`/`typing` 等标准库，不读写文件、不调用网络、不产生副作用、不依赖项目依赖组；对同一输入确定返回同一结果。
2. **三向键集合与逐项哈希全等才 stable**：`stable` 为真要求 `keys(baseline_declared) == keys(before) == keys(after)` 且对每个键 `baseline_declared[k] == before[k] == after[k]`；任一键缺失、多出或哈希不等都必须判 `stable=False`，并给出为什么。
3. **漂移分类互斥可判定**：`baseline_drift` 仅收录三组都有该键但 `before[k] != baseline_declared[k]`；`window_drift` 仅收录三组都有该键、且 `before[k] == baseline_declared[k]`（即**未**记入 `baseline_drift`）但 `after[k] != before[k]`——两个列表互斥，同一键不得同时进入二者；`missing_in_before`/`missing_in_after` 为 baseline 声明存在但本次观测缺失的键；`extra_in_before`/`extra_in_after` 为本次观测多出但 baseline 未声明的键。所有列表确定性排序。
4. **不改输入**：不修改传入的三个映射（纯读）。
5. **测试接缝与 oracle**：新测试放 `tests/spec/test_input_identity_guard_spec.py`，只 import 新守卫与标准库；oracle 为测试内手构造的基准映射与预期结果字典，不从被测实现反推。真实 Red 在“旧两向实现”（仅 `before==after`）上观察：必须在 baseline 漂移、键缺失、键多出等场景出现断言失败（AssertionError），不得是导入错误或签名不匹配。
6. **既有回归原字节**：ADR-0054–0058 源码、测试、清单、runner、metadata、报告、`.dockerignore`、Docker 白名单全部保持原字节；本切片不新增受保护清单 successor（因未改变任何受保护输入身份），但须在证据中说明为何无需 successor。

## 3. 行为合同（测试计划 G01–G09 对应）

- **G01 三向全等**：`baseline_declared == before == after`（键与值全等）→ `stable=True`，六个漂移列表全空。
- **G02 baseline 漂移（N1 核心）**：键集合一致，`before[k] != baseline_declared[k]` 且 `after[k] == before[k]` → `stable=False`，`baseline_drift=[k]`，`window_drift=[]`。此场景旧两向实现 `before==after` 仍为真，故为真实 Red 触发点。
- **G03 执行窗口漂移**：`before==baseline_declared`，`after[k] != before[k]` → `stable=False`，`window_drift=[k]`，`baseline_drift=[]`。
- **G04 before 缺键**：baseline 声明有 `k`，before 与 after 均无 → `stable=False`，`missing_in_before=[k]`、`missing_in_after=[k]`。
- **G05 before 多键**：before 与 after 均有 baseline 未声明的 `x` → `stable=False`，`extra_in_before=[x]`、`extra_in_after=[x]`。
- **G06 仅 after 缺键**：before 与 baseline 全等，after 缺 `k` → `stable=False`，`missing_in_after=[k]`、`missing_in_before=[]`、`window_drift=[]`。
- **G07 复合漂移**：同时含 baseline 漂移、窗口漂移、缺失、多出 → `stable=False`，四类列表均按预期收录且确定性排序。
- **G08 纯函数与不改输入**：调用前后三个映射字节级不变；同输入连续两次调用结果 `==`。
- **G09 空映射与幂等**：空 baseline/before/after → `stable=True`、漂移列表空；重复调用幂等。

## 4. 测试、写域与门禁

主代理独占本 ADR、测试计划、入口状态文档；测试独占新行为测试文件 `tests/spec/test_input_identity_guard_spec.py`、Red/Green 证据与元数据；审查独占 Ready 与实现复核报告。独立 Ready 后先在“旧两向实现”上观察真实 Red（断言失败，非导入/装配错误），再授权唯一实现写域 `tools/input_identity_guard.py`。Green 阶段执行目标（G01–G09）、全量 spec、全量 unit、`tools/check_m0.py`、`git diff --check` 与无缓存重建后的 Docker checks；每项保存命令、UTC、退出码、完整输出、文件哈希与 `.metadata.json`。受保护清单：本切片未改变 v18 已跟踪的任何输入身份，故不新增 successor；须在证据与复核中确认 v18 budget/handoff 两份清单原字节保留、条目数 70/57 不变。Docker 侧因 `!tools/`、`!tools/**`、`!tests/`、`!tests/**` 已放行，新守卫与测试自动进入 checks 构建上下文，无需改 `.dockerignore` 白名单；须在 `tests/spec/test_docker_contract.py` 复核中确认无新增白名单需求。独立实现复核无未关闭阻断后才同步状态文档。

## 5. 验收与后果

局部验收为 G01–G09 行为、真实 Red→Green、全量门禁与独立复核无未关闭阻断。本切片只提供可复用的证据输入身份三向比对守卫并固化其验证证据，关闭最终整合复核 N1；不修改既有 runner 与冻结证据、不证明真实平台来源、服务事务或业务验收；完整 42 条 AC/trace、真实来源、商家 UAT 与生产验收仍 planned/not_run。
