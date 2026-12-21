# S3.5a attempt 事件与安全重试矩阵规格检查记录

日期：2026-12-08。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，及 REQ-EXEC-003/004/005、REQ-DATA-002。依据 [ADR-0019](../adr/0019-attempt-event-and-retry-matrix.md)、[测试计划](../test-plans/s3-attempt-event-matrix-v1.md)、[独立审查](../reviews/s3-attempt-event-matrix-2026-12-08.md)。本轮只检查 M0 静态规格，不引入业务实现，不构成业务 Red/Green、完整 AC 验收或业务批准。

## 计划与独立核对

独立核对固定矩阵的 138 个事件案例（61 接受、77 拒绝）、6 个请求/事件重放案例、14 个预算场景和 11 个 planned/not_run 上下文；18 个核心案例覆盖三类事件与六种有效活动配对。检查范围为 started 唯一准入、取消/stop 门禁、已知失败与未知结局分层、SAFE 每项缺失、安全重排与 leased 专有证明、waiting_human/取消禁止直 queued、预算与版本、水位和步骤不变性。fixture 是合成规格编码，不是 wire DTO、函数签名或可信事实签发实现。

测试不调用现有 reducer 生成 expected，也不在测试内实现新的业务 reducer。完整 42 条 AC/trace 保持 planned/not_run。开发维护 ADR/fixture，测试维护测试计划/测试/本报告，审查独立核验 oracle，主代理整合主文档；写范围互不重叠。

## 首次实际检查

`.venv/bin/python -m unittest discover -s tests/spec -p test_attempt_event_matrix_spec.py -v` 实际执行 5 个方法，4 通过、1 失败，退出 1。失败仅为 docs/m0-review.md 缺少 ADR-0019 交叉引用；首次独立审查曾发现的路线图引用在本次执行前已经补齐。该失败是文档整合缺口，不能算作缺失业务行为 Red。运行前后捕获的关键文件 hash 一致。测试源文件与 fixture 未因该失败改动。

执行环境为仓库 `.venv/bin/python`、Python 3.12.15。完整命令、UTC 起止、退出码、关键输入前后身份和日志 hash 集中保存在 [检查汇总](evidence/s3-attempt-event-matrix-checks-2026-12-08.json)，首次原始结果见 [首次目标日志](evidence/s3-attempt-event-matrix-initial-target-2026-12-08.txt)；记录包装器会返回实际子命令退出码。

## 文档整合后的实际检查

2026-12-08 UTC 03:59 文档整合后的独立检查结果如下。所有运行捕获的关键输入在各自执行前后 hash 相同；目标测试和 fixture 从首次失败至最终通过均未改动。单元回归 UTC 03:58 已通过，此后未修改源码或单元测试。

| 检查 | 实际命令 | 退出码 | 结果 |
| --- | --- | --- | --- |
| 目标静态规格 | `.venv/bin/python -m unittest discover -s tests/spec -p test_attempt_event_matrix_spec.py -v` | 0 | 5 方法通过 |
| 完整单元 | `.venv/bin/python -m unittest discover -s tests/unit -v` | 0 | 744 方法通过 |
| 完整规格 | `.venv/bin/python -m unittest discover -s tests/spec -v` | 0 | 559 方法通过 |
| M0 一致性 | `.venv/bin/python tools/check_m0.py` | 0 | 62 项 OK、1 warning、0 failure |
| 锁一致性 | `/Users/jj/.local/bin/poetry check --lock` | 0 | All set! |
| 已跟踪差异格式 | `git diff --check` | 0 | 无输出 |

原始输出均由[检查汇总](evidence/s3-attempt-event-matrix-checks-2026-12-08.json)中的 output_path 与摘要定位。M0 的唯一 warning 为 39 个未来计划测试路径尚不存在，符合当前 M0 边界。62 项 OK 是该次 JSON 扫描快照，新增证据 JSON 会影响数目；本轮共用一个汇总文件，该文件在 M0 前已经存在，避免每次为 M0 新建 metadata 后又改变扫描数量。M0 执行时本报告已存在，文档链接可核验；之后只补入本节实际结果。

最终主文档及独立审查整合后，UTC 04:05 再次执行汇总中的 `integrated-m0` 与 `integrated-diff`，两项退出码均为 0、捕获输入前后身份不变；M0 仍为 62 项 OK、1 条预期 warning、0 failure，差异格式检查无输出，未重复执行单元或规格测试。

固定身份为：

| 文件 | SHA-256 |
| --- | --- |
| fixture | `66bde82d741588c15bc0d4cca9fb3a1a553bb8885cab792e3b5f680e5b4981b8` |
| 目标静态测试 | `02666c3f6c30d05d689bc0c9d83973440ea0fdba784a7744edfaf70ad5ced36d` |
| ADR-0019 | `ab0fc1843a0e7318e54fa6ac26dab9d9c2c9d330a93de37645d5aefea0bee182` |
| 测试计划 | `d92c2e46965463603c58b41e25bad2054236b780dcda79ee27d10b5c9aa4abf4` |

静态矩阵与主规格同步闭环通过。fixture 中的 `oracle_draft_pending_independent_ready` 是冻结草拟输入的历史标记，未重写为业务批准；本次独立规格核对及检查结果以本报告和审查记录为准。未来业务行为仍须另行冻结实现合同、观察真实缺失行为 Red，再实现及独立 Green/Review。

## 尚未执行的验收

可信事实签发、真实认证/租约/fencing 与 HTTP 账本接收、终结后 complete/清扫权限、unknown incident 的持久屏障及拒绝/超时/响应丢失恢复、step→job/attempt 全联动、退避/deadline/checkpoint/receipt 预算、MySQL 并发/崩溃/outbox 与 claim 关联恢复、授权调和和解除隔离均 planned/not_run。Agent/浏览器/商家平台、Docker 新构建、业务 UAT 和生产验收不在本轮证据范围。业务 UAT 仍须授权业务方签收。
