# S3.5d 终结后受限步骤清扫规格核对报告

日期：2026-12-08。依据 [ADR-0022](../adr/0022-terminal-attempt-cleanup.md)、[计划](../test-plans/s3-terminal-attempt-cleanup-v1.md)与[固定矩阵](../test-fixtures/s3-terminal-attempt-cleanup-v1.json)。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。

本轮是 M0 合成规格静态核对：85个案例、18个 planned/not_run 上下文，检查资格、顺序、账本/版本增量及恢复禁令，不执行业务 reducer、HTTP、MySQL 或 Agent。完整42条 AC/trace 仍 planned/not_run；不能称业务 Red/Green、服务 Ready 或生产验收。

独立只读基线已复跑：原 S3.5c目标14/14、全规格581/581、单元744/744通过。没有安装依赖或访问旧归档。源码、wire 契约、示例和 trace 共17项字节保持不变；另保护5份历史ADR。单元结果作为本轮基线保留，没有在源码未变时重复运行。

规格准备期间修正了以下合成源态与 oracle 缺口，均发生在相应正式冻结运行之前，不称缺失业务行为 Red：原步骤历史需要6条事件才可解释 a成功、b失败及attempt关闭，现已完整编码并从水位6、清扫序号7开始；never-started使用失败首事件水位1，后续cancelled*+pending*及全cancelled历史不伪造started；uncertain历史末项与原结局一致；已有成功缓存对应已持久清扫源态。主代理另要求区分原响应水位与当前持久水位，最终新增缓存响应7、持久水位8的恢复案例。

正式执行环境为现有 Python 3.12.15 / macOS 15.7.7 arm64。首次目标冻结84例时14/14通过；补入缓存旧响应水位案例后冻结85例，目标02仍14/14通过，随后完整规格595/595通过，均无失败、错误或跳过。这些是静态规格检查，不称业务 Red/Green。执行命令为：

```text
.venv/bin/python -m unittest discover -s tests/spec -p test_terminal_attempt_cleanup_spec.py -v
.venv/bin/python -m unittest discover -s tests/spec -v
```

最终目标开始2026-12-08T10:12:17.993284+00:00、结束10:12:18.059722+00:00；完整规格开始10:12:29.698349+00:00、结束10:12:31.020777+00:00，退出码均0。每轮26项输入前后摘要一致。最终身份为 fixture `69f32f9ce04847b44807935a8fcc1cdf08d331f210fd767ca937376e9bfadc29`、测试 `6b0d91651ec9bedf961ada115ff8f353a200c4a8f7a07659d630524ecb30d3cb`、ADR-0022 `4b8438b18ed6abcd8b19463b930bd38877c4f5039d88dc7e00e134a19e58ccd8`。测试中的独立事实推导核对所有85份显式结果；hash只固定身份，不能代替语义审查。

原始日志与对应metadata使用各自唯一文件名，不覆盖早期结果：

- `docs/test-reports/evidence/s3-terminal-attempt-cleanup-target-01-20261208T101130215167Z.txt`及`docs/test-reports/evidence/s3-terminal-attempt-cleanup-target-01-20261208T101130215167Z-metadata.json`。
- `docs/test-reports/evidence/s3-terminal-attempt-cleanup-target-02-20261208T101217993284Z.txt`及`docs/test-reports/evidence/s3-terminal-attempt-cleanup-target-02-20261208T101217993284Z-metadata.json`。
- `docs/test-reports/evidence/s3-terminal-attempt-cleanup-full-spec-01-20261208T101229698349Z.txt`及`docs/test-reports/evidence/s3-terminal-attempt-cleanup-full-spec-01-20261208T101229698349Z-metadata.json`。

主代理后续整合M0、Poetry锁与差异检查单列记录；本报告不预报其结果。

整合时主代理发现新 evidence 不在 checks 镜像上下文中，因此本报告将原始证据引用改为上述代码路径文本，避免镜像内出现无法解析的 Markdown 相对链接；没有扩大 Docker 构建上下文。随后复跑完整规格02，595/595通过，退出码0，包含 Docker合同与文档链接检查，26项冻结输入前后不变。日志为 `docs/test-reports/evidence/s3-terminal-attempt-cleanup-full-spec-02-20261208T101417214028Z.txt`，元数据为同前缀 `-metadata.json`。这次检查覆盖报告链接修订，不代表已构建或运行 Docker。

真实认证/资格签发、精确窗口及保留、HTTP/查询DTO/错误顺序、在途结果接收、完整状态联动、MySQL锁序/CAS/原子性/并发/崩溃/outbox、claim/incident/complete竞争、浏览器停止、授权商家UAT、Docker新构建和生产验收均未由本轮执行或放行。
