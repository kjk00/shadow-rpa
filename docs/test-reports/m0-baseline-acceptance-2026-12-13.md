# M0 三项基线静态检查执行记录

日期：2026-12-13。追踪：T-WF-001-00、T-EXEC-001-00、T-OPS-001-00。依据[冻结计划](../test-plans/m0-baseline-acceptance-v1.md)和[ADR-0043](../adr/0043-m0-baseline-acceptance-and-m1-entry.md)。限定静态测试编写 Ready 后新增三个专用文件18项检查，首次目标执行全部通过。无业务实现，业务 Red/Green 不适用；完整42行追踪及旧保护项不修改，不宣称完整 AC、业务批准或 M1 放行。

## Ready、输入与执行

独立评审与主代理确认限定 Ready 后冻结：ADR SHA-256 82914e93d6e7fe395c2d8055d4cd999ad20789608de4b7faf742874b32fdb9c9；计划49279c2e8c88440e321ff59896bdbc6219bae80aef15fa7cc807f2bbd45e1966；质量规范b412a128411bd2882b8da53d0b41ad834d4be4e20cfebefa3503710364234e24；验收规范2d2cbe0b9c563709b8b2fcacef0e5a6f6bcdd43423b71e18413aeae796bbe45a。测试不锁整仓摘要或未来状态；这些身份仅绑定本次执行。

首次目标执行前，独审发现初稿会跳过全未知源态行，以及一处依据被测文字选择期望的断言，已分别改为明确状态表全行核对和固定隔离环境期待，并补齐 ExecutionEvent 七类步骤事件结构。上述是未执行测试初稿的质量改进，不称业务失败/修复。之后三个目标首次均6/6通过。

随后执行 `.venv/bin/python -B docs/test-reports/evidence/m0-baseline-acceptance-run-2026-12-13.py`，UTC2026-12-13T02:08:33.292921+00:00至02:08:36.195825+00:00，exit0。每条精确命令、开始/结束时间、退出码、原始输出摘要及76项输入前后身份见[结果metadata](evidence/m0-baseline-acceptance-results-2026-12-13.json)，[采集脚本](evidence/m0-baseline-acceptance-run-2026-12-13.py)留存。76项包括全部现有src/tests、契约及本次冻结规范等，前后逐字一致。

| 实际执行 | 结果 | 原始输出 |
| --- | --- | --- |
| unittest discover，test_traceability_contract.py | 6/6，exit0 | [WF](evidence/m0-baseline-acceptance-target-wf-2026-12-13.txt) |
| unittest discover，test_state_spec_consistency.py | 6/6，exit0 | [EXEC](evidence/m0-baseline-acceptance-target-exec-2026-12-13.txt) |
| unittest discover，test_proposed_operating_targets.py | 6/6，exit0 | [OPS](evidence/m0-baseline-acceptance-target-ops-2026-12-13.txt) |
| unittest discover -s tests/unit | 974/974，exit0 | [unit](evidence/m0-baseline-acceptance-unit-2026-12-13.txt) |
| unittest discover -s tests/spec | 759/759，exit0 | [spec](evidence/m0-baseline-acceptance-spec-2026-12-13.txt) |
| tools/check_m0.py | 288 OK、1 warning、0 failures，exit0 | [M0](evidence/m0-baseline-acceptance-m0-2026-12-13.txt) |

warning为36个未来计划路径尚未存在，较此前39减少三个新文件；不是36条失败。288为本次metadata创建前静态扫描快照，新增证据JSON会使后续OK数变化，不是覆盖率或业务完成度。

执行后自查发现原76项身份未包含八份直接读取规范：00/01/03/04/05/08/09及ADR-0008。为补足这一实际证据缺口，采集脚本只追加这些输入和固定final-01输出名，原始六份输出和metadata保留。UTC2026-12-13T02:10:55.259891+00:00至02:10:58.277243+00:00执行 `.venv/bin/python -B docs/test-reports/evidence/m0-baseline-acceptance-run-2026-12-13.py final-01`，exit0；84项输入前后稳定，三个目标仍各6/6、unit974/974、spec759/759全部通过，M0为289 OK/1预期warning/0失败。精确命令、时间、身份和各新原始输出摘要见[最终metadata](evidence/m0-baseline-acceptance-results-final-01-2026-12-13.json)。此次只为修正采集输入遗漏复验，未改测试或业务；不继续扩大重复运行。

## 覆盖与未执行范围

WF验证需求/AC/T双向映射、归属和唯一性、安全路径、状态与证据、现有DSL结构与禁止能力；在自有临时根验证剪枝，仅创建人工无秘密哨兵并自动清理，没有访问真实恢复归档。EXEC比较明确枚举和04/ADR任务边，未知源/目标拒绝，核七类步骤事件与step_id、任务uncertain/终态及取消/租约/历史确认的有限声明。OPS核候选proposed范围、测量口径、责任与M2/M4冻结门禁。

这些有限结构/文字断言不能理解全部自然语言语义；完整异常语义与风险仍由独审逐项检查，最终整合与git diff检查由主代理另记。未新增/修改业务源码、wire、Schema、依赖或基础设施，未运行浏览器/MySQL/真实来源/商家UAT/生产验收，不冒称业务TDD。完整AC签核、追踪迁移和M1实现Ready继续各自门禁。
