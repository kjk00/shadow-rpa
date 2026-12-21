# M0 三行追踪迁移独立测试记录

日期：2026-12-13。关联 T-WF-001-00、T-EXEC-001-00、T-OPS-001-00。依据[计划](../test-plans/m0-trace-migration-v1.md)及 ADR-0044。测试独立构建唯一expected迁移字节，包含每个M0行的status/evidence负向变异，以及退出报告存在性和行绑定检查。

## 迁移前实测

在主代理修改 CSV/helper/旧guard 前，`.venv/bin/python -B -m unittest discover -s tests/spec -p test_m0_trace_migration.py -k current_traceability -v` 首次实际失败，exit1：唯一的 current-bytes 断言发现三条仍是 planned/not_run，与唯一目标 passed/technical-exit-report 字节视图不符；无导入、依赖或解析错误。[原始输出](evidence/m0-trace-migration-test-red-2026-12-13.txt)、[精确命令/UTC/摘要](evidence/m0-trace-migration-test-red-2026-12-13.json)已保留。该失败仅为预期的追踪迁移前状态，业务TDD不适用。

## 迁移后执行

主代理补充退出报告存在性测试后，先实际观察到该断言失败：追踪路径存在但报告尚未建立；报告建立后迁移后检查通过。项目虚拟环境 Python 3.12.15，所有命令 exit 0：

| 检查 | 命令 | 结果 |
| --- | --- | --- |
| 迁移专项及负向变异 | .venv/bin/python -B -m unittest discover -s tests/spec -p test_m0_trace_migration.py -v | 5/5 |
| 完整规格 | .venv/bin/python -B -m unittest discover -s tests/spec -q | 764/764 |
| 单元回归 | .venv/bin/python -B -m unittest discover -s tests/unit -q | 974/974 |
| M0 静态检查 | python3 -B tools/check_m0.py | 293 OK，1 条预期 warning，0 failure；warning 是36个未来计划测试路径缺失 |
| 差异空白检查 | git diff --check | 通过，无输出 |

最终原始输出、UTC、退出码、命令摘要及输入 SHA-256 见[执行证据 JSON](evidence/m0-trace-migration-final-2026-12-13.json)及同名前缀 TXT。上一轮18项 M0 专项、单元974/974、规格759/759和人工语义评审记录见[基线验收报告](m0-baseline-acceptance-2026-12-13.md)。此轮未安装依赖、未执行真实浏览器/MySQL/商家 UAT；完整业务 TDD 不适用。

本轮确认三个 M0 静态技术 AC 的追踪与证据迁移范围。其余39个业务验收继续 planned/not_run，不表示业务行为、M1整体Ready、业务批准或生产验收。主代理整合与独立最终评审仍须完成。
