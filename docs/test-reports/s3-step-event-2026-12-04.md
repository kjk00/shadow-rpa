# S3.3b 单步骤事件纯裁决执行记录

日期：2026-12-04。状态：Ready、实际 Red、开发、独立 Green 与最终独立审查已完成，无剩余阻断。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-004/005 仅为取消/未知结果的本地计划子范围。规范仍为未获业务批准的草案，完整 AC/trace 维持 planned/not_run。

## 范围与角色

依据 [ADR-0011](../adr/0011-step-event-projection.md)、[测试计划](../test-plans/s3-step-event-v1.md) 和 [合成向量](../test-fixtures/s3-step-event-v1.json)，只验收一个步骤、一个新步骤事件的纯裁决：可信 facts 三元组绑定、状态边、原生值与版本、取消门禁和停止/隔离意图。它不验证事实来源，不处理 HTTP、租户/租约、历史重放、批次原子、job/attempt/账号锁传播、complete 或真实执行。

主代理维护 ADR/主规格并核验 Ready/Red 后授权；开发独占新模块及 execution 包导出；测试独占新测试、计划、fixture、报告和本轮原始证据；审查只读独立检查。未安装依赖、创建服务、读取恢复归档、提交或发布。

## 环境与基点

使用现有 `/Users/jj/.local/bin/poetry`，Poetry 2.5.1、Python 3.12.15。Git HEAD 为 `4344ecfc2311d8dae8288cbef3d1435dfdab8938`；工作树在本轮开始前已有大量修改及未跟踪文件，HEAD 不独自标识被测内容，不能用此记录声称已提交。Red 时目标 `src/shadow_rpa/execution/step_event.py` 不存在。现有 execution 三文件与新测试/fixture 的 SHA-256 记录在 [Red 元数据](evidence/s3-step-event-red-metadata-2026-12-04.txt) 中。

## 已执行 Ready 与基线

- 测试及审查分别从 ADR 独立复算 149 个完整案例，全部与固定 oracle 一致：22 接受、127 拒绝；49 个案例覆盖七事件乘七源态。8 个 context_only_cases 全部 planned/not_run，不计通过。
- 实现前独立基线：`poetry run python -m unittest discover -s tests/unit -q` 301/301，`poetry run python -m unittest discover -s tests/spec -q` 124/124。
- 主代理收到审查 Ready 后授权测试，才新增目标行为与静态测试；新静态命令 `poetry run python -m unittest discover -s tests/spec -p test_step_event_spec.py -v` 4/4 通过。这些静态检查不充当业务 Red。

## 实际 Red 与授权顺序

命令为 `/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/unit -p test_step_event_projection.py -v`。实际开始 2026-12-04 04:14:44.729467 UTC，结束 04:14:45.249775 UTC（上海 12:14:44.729467–12:14:45.249775）。运行 168 个方法，168 failures、0 errors，退出码 1。149 个固定向量方法加 19 个补充方法各自在 API 存在断言处失败；168 段均为 `REQ-EXEC-001 missing ADR-0011 step-event projection API`，没有用导入、语法或环境错误充当 Red。补充方法内部尚未在缺失 API 后执行的表驱动子用例不单独计为失败数或方法数。

[原始 Red 日志](evidence/s3-step-event-red-2026-12-04.txt) 共 213,794 字节，SHA-256 `dff475e80308f10b0bb979e816f49e337950a07cf87aa30fffda92526a16c4d9`。命令、精确时间、退出码、模块不存在与文件身份均见 Red 元数据。主代理读回日志并核验 168 段失败、零 errors 及哈希后才授权开发写入实现。测试及 fixture oracle 随后冻结，不为实现调整。计划状态文字在该哈希快照后如实更新，属于状态更新而非 oracle 改动。

## 实际独立 Green 与回归

开发完成后，测试独立执行与 Red 相同的目标命令。实际开始 2026-12-04 04:16:54.718170 UTC，结束 04:16:55.240174 UTC（上海 12:16:54.718170–12:16:55.240174），168/168 通过，退出 0、无跳过。149 个固定向量及补充方法内的表驱动边界均执行；方法数不包含额外子用例计数。

[原始 Green 日志](evidence/s3-step-event-green-2026-12-04.txt) 共 37,989 字节，SHA-256 `7d531771bd9e90bcfc00cfab0f6ec47a434c51205317cdf72a4df5ed01049dac`。[Green 元数据](evidence/s3-step-event-green-metadata-2026-12-04.txt) 记录实际命令/时间/退出码及被测源码、测试、fixture 身份。两份新测试及 fixture 的哈希与 Red 完全相同；现有 state_machine.py/event_sequence.py 哈希亦保持不变。新增 step_event.py 为 `d1917374d7d2f86bc29f5bf10143b0478bafa8a1bc57fef729814796509271e1`，execution/__init__.py 为 `9e6d48620df9540168fc02c69518789500fd7051ac4692191f83c0c49528d9e1`。

相同验证窗口独立执行：

| 实际命令（使用上述 Poetry 绝对路径） | 结果 |
| --- | --- |
| `poetry run python -m unittest discover -s tests/unit -q` | 469/469 通过，无跳过 |
| `poetry run python -m unittest discover -s tests/spec -q` | 128/128 通过，无跳过 |
| `poetry run python tools/check_m0.py` | 28 OK、1 预期 warning、0 失败；217 个 Markdown 相对链接、161 个 OpenAPI 引用，其中外部相对文件引用 1 项 |
| `poetry check --lock` | All set，退出 0 |
| `git diff --check` | 退出 0 |

唯一 warning 为 39 个未来测试路径尚不存在。28 OK 包含扫描现有 .venv JSON 等静态项，不代表 28 项业务能力。主代理后续整合链接时可能改变静态链接数量，不改变此验证窗口的实际结果。

## 独立审查与保留门禁

独立审查完成并报告无阻断，核验 Ready、149 项 oracle、168 个实际 Red 断言及原始哈希；最终独立复跑目标行为 168/168、新静态 4/4，通过源码检查及 Green 身份核对。审查另用独立状态/事件 oracle 枚举 802,816 组（7 源态 × 7 事件 × 2 取消标志 × 2^13 全部 facts 布尔组合）全部一致，另 56 个 hostile 输入探针通过，覆盖四映射的碰撞动态键、动态标量与 dict 子类。探针脚本仅位于 `/private/tmp/shadow-rpa-review-step-event.py`，属于独立本地审查证据，不计 unittest 方法数，也不计完整 AC 或生产验收。

8 项外层上下文、42 条完整 AC/trace、真实浏览器/商家、业务 UAT 及生产验收继续未执行。S3.1 历史 Red 缺口不由此关闭。纯停止/隔离意图不证明真实节点已停止或账号锁已更新，单步骤版本 +1 不构成数据库 CAS、跨步骤恢复或整批原子保证。
