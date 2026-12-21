# 测试计划 v1：证据输入身份三向比对守卫（ADR-0059）

对应 [ADR-0059](../adr/0059-input-identity-three-way-guard.md)。状态：冻结供独立 Ready 审查；最小切片局部技术实现完成并通过复核（Ready 审查 B=0/R=0/N=2；实现复核 B=0/R=0/N=3）；日期：2026-12-19。本计划只覆盖 `tools/input_identity_guard.py` 纯守卫行为，不覆盖业务行为、真实平台或生产验收。

## 1. 被测对象与写域

- 被测模块：`tools/input_identity_guard.py`，唯一公开函数 `verify_input_identity(baseline_declared, before, after) -> dict`。
- 写域：仅 `tools/input_identity_guard.py`（实现）与 `tests/spec/test_input_identity_guard_spec.py`（测试）。
- 不得改动：`src/`、既有 runner/metadata/raw/baseline/报告、ADR-0054–0058 及其测试、v18 清单、`.dockerignore`、`check_m0.py`。

## 2. 返回结构合同

函数返回字典必须恰好包含以下 7 个键，且六个漂移字段为字符串列表、确定性排序：

| 键 | 类型 | 含义 |
| --- | --- | --- |
| `stable` | bool | 三向键集合与逐项哈希全等才为真 |
| `baseline_drift` | list[str] | 三组都有该键但 `before[k] != baseline_declared[k]` |
| `window_drift` | list[str] | 三组都有该键、`before[k]==baseline_declared[k]`（未记入 `baseline_drift`）但 `after[k]!=before[k]`；与 `baseline_drift` 互斥，不重复（见 ADR §2.3） |
| `missing_in_before` | list[str] | baseline 声明有、before 缺失 |
| `missing_in_after` | list[str] | baseline 声明有、after 缺失 |
| `extra_in_before` | list[str] | before 有、baseline 未声明 |
| `extra_in_after` | list[str] | after 有、baseline 未声明 |

## 3. 行为用例 G01–G09

基准映射（测试内手构造）：`baseline_declared={"a":"h1","b":"h2"}`，`before`/`after` 按用例派生。所有断言用完整返回字典或部分键显式断言，不从被测实现反推期望值。

- **G01 三向全等**：before/after 均为 `{"a":"h1","b":"h2"}` → 返回 `stable=True`，六个列表全 `[]`。
- **G02 baseline 漂移（N1 核心）**：`before=after={"a":"hX","b":"h2"}` → `stable=False`，`baseline_drift=["a"]`，`window_drift=[]`，其余列表空。附注：旧两向实现 `before==after` 为真，必然给出 `stable=True`，此用例为真实 Red 触发点。
- **G03 窗口漂移**：`before={"a":"h1","b":"h2"}`，`after={"a":"h1","b":"hY"}` → `stable=False`，`window_drift=["b"]`，`baseline_drift=[]`。
- **G04 before 缺键**：`before=after={"a":"h1"}` → `stable=False`，`missing_in_before=["b"]`、`missing_in_after=["b"]`。
- **G05 before 多键**：`before=after={"a":"h1","b":"h2","c":"h3"}` → `stable=False`，`extra_in_before=["c"]`、`extra_in_after=["c"]`。
- **G06 仅 after 缺键**：`before={"a":"h1","b":"h2"}`，`after={"a":"h1"}` → `stable=False`，`missing_in_after=["b"]`，`missing_in_before=[]`，`window_drift=[]`。
- **G07 复合漂移（含互斥判定）**：`baseline={"a":"h1","b":"h2","c":"h3"}`，`before={"a":"hA","b":"h2","d":"h4"}`，`after={"a":"hZ","b":"hB","d":"h4"}` → `stable=False`，`baseline_drift=["a"]`（键 `a` 同时满足 `before!=baseline` 与 `after!=before`，但按互斥规则只记入 `baseline_drift`、不进 `window_drift`），`window_drift=["b"]`，`missing_in_before=["c"]`、`missing_in_after=["c"]`，`extra_in_before=["d"]`、`extra_in_after=["d"]`。所有列表确定性排序。本例用键 `a` 固化"`window_drift` 不重复收录 baseline 漂移者"规则。
- **G08 纯函数不修改输入**：调用前深拷贝三个映射，调用后断言三者与拷贝逐项相等；同输入连续调用两次返回字典 `==`。
- **G09 空映射与幂等**：三者均为 `{}` → `stable=True`、六列表空；重复调用幂等。

### 序号探测（C00）

先用未武装的基准运行确认函数签名与返回键集合，再逐用例断言。C00 只探测，不参与 Red 计数。

## 4. Red 观察合同

- Red 基线：一个临时“旧两向实现”版本 `tools/input_identity_guard.py`，其 `verify_input_identity` 仅返回 `{"stable": before == after, ...其余列表空}`，签名与返回键集合与正式版一致。
- 观察方式：将 Red 版本落到写域，运行 G01–G09（目标测试），必须出现断言失败：至少 G02、G04、G05、G06、G07 失败（baseline 漂移/键缺失/键多出被旧实现漏判），且失败类型为 `AssertionError`，不得为 `ImportError`/`ModuleNotFoundError`/`TypeError`/签名不匹配。
- 记录：保存完整输出、测试数、失败数、errors 数（预期 errors=0）、UTC、命令、退出码与文件哈希到 `.metadata.json`。

## 5. Green 门禁

- 目标：G01–G09（含 C00 探测）全绿。
- 全量 spec：`tests/spec` discover 全绿（基线 764 项 + 本切片新增项）。
- 全量 unit：`tests/unit` discover 全绿（基线 1124 项，本切片不新增 unit 测试）。
- M0：`tools/check_m0.py`（`ok=warnings=1 failures=0`，`ok` 为证据时点快照，不作为固定目标）。
- `git diff --check`：exit 0。
- Docker checks：无缓存重建后容器内 unit/spec/M0 全绿；确认 `!tools/`、`!tests/` 放行新模块与新测试，无需新增 `.dockerignore` 白名单。
- 每项保存命令、UTC、退出码、完整输出、文件哈希与 `.metadata.json`；红/绿证据写入 `docs/test-reports/evidence/`，不覆盖既有 final-integration 证据。

## 6. 复核与不越界

- 独立 Ready 审查：核对边界、测试接缝、Red 场景、不越界约束，出具 Ready 报告。
- 独立实现复核：核对实现、Red/Green 证据、哈希、v18 清单原字节、边界声明；结论无未关闭阻断后同步状态文档。
- 不越界声明：本计划不新增业务行为、不改 runner 与冻结证据、不升级 42 条 AC/trace、不声称真实平台/UAT/生产验收、不创建 commit、不发布、不触碰 `.legacy/pre-rebuild/`。
