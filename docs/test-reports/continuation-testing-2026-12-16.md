# CLI 防御结果边界独立测试记录（2026-12-16）

主链 REQ-CLI-001 → AC-CLI-001-01 → T-CLI-001-01，关联 REQ-SEC-001。依据 [ADR-0053](../adr/0053-cli-defensive-result-boundaries.md) 与[独立计划](../test-plans/cli-result-boundary-v1.md)。本报告由测试角色记录实际执行，不升级完整 AC、M1 或生产验收。

## 基线与准备

独立只读识别发现仓库使用标准库 unittest，未配置 pytest。本轮开始在未修改任何源码时实际执行：

| 命令 | 实际结果 |
| --- | --- |
| .venv/bin/python -B -m unittest discover -s tests/unit | 1015 tests / OK / exit 0，0.899s |
| .venv/bin/python -B -m unittest discover -s tests/spec | 764 tests / OK / exit 0，4.116s |

以上基线来自本轮工具输出，未额外持久化逐条原始日志，不冒称下述最终回归。Ready 绑定 ADR SHA-256 8ed378684cda14b45718e73ab1bcfa633937adba569ba94e1ddee9a3b2c58053、计划 0acecab45a144e8d493c7a519dbd6d52f963cef3731371255bace54201faf490；审查角色独立确认后主代理授权写测试。测试独占新增文件，未改生产源码、旧测试、依赖或基础设施。

## 真实 Red

新增 tests/unit/test_cli_result_boundary.py，通过公开 main 使用人工精确 DTO 与端口替换；不调用私有生产构造器或实现函数生成期望，无真实浏览器/网络/数据库。

首轮 [Red 原始输出](evidence/cli-result-boundary-testing-red-2026-12-16.txt)及[元数据](evidence/cli-result-boundary-testing-red-2026-12-16.metadata.json)保留 16 tests / 14 failures / 0 errors。其中 D13/D14 的 1200 层前置未触发本机 CPython 3.12 C JSON 解码递归门槛，这两失败属于测试输入深度选择问题，**不计缺失业务行为 Red**。仅将测试前置调整为文件字节上限内按倍增深度搜索，并先用标准库实际确认 RecursionError；不改进程递归限制或冻结规格。

最终测试字节 SHA-256 8855fe07186110139dfea9b1301e96f3da5b0c96aec3d0dade615ce1e0e72912。命令：

    .venv/bin/python -B -m unittest discover -s tests/unit -p test_cli_result_boundary.py -v

UTC 2026-12-16T10:33:57.622114+00:00 至 10:33:57.791043+00:00，目标子进程 exit 1，16 个测试方法、14 个真实断言失败、0 errors；11 个方法失败（D01/D05/D15 各有两个失败子场景）、5 个方法通过。[最终 Red 输出](evidence/cli-result-boundary-testing-red-final-2026-12-16.txt) SHA-256 e50468f637d2dccb5418c5565463a038ac3e7b379596e73907137b4da1884309；[元数据](evidence/cli-result-boundary-testing-red-final-2026-12-16.metadata.json)记录精确命令、Python 版本、UTC 与六份输入执行前后身份。

- D01–D08：同形普通对象/伪造 __class__ 被误接纳，导致错误状态、错误清理成功或合成敏感标记回显；均为真实公开 main 输出断言。
- D13/D14：真实超递归 JSON 已先确认标准库解码失败，main 错分 1 / CLI_INTERNAL_ERROR，期望 2 / CLI_CONFIG_INVALID。
- D15：配置与源行解码端口确定性 RecursionError 都错分 1，期望 2；该项不冒称真实递归字符串校验覆盖。
- D09/D10：人工精确 DTO 的空成功与固定失败正例已通过。D11/D12 采集/close 异常时关闭一次与清理优先已通过。D16 普通 RuntimeError 保持内部错误已通过。

最终 Red 窗口内源码仍为 23ae1a409b25efcd2a62669f2f42aa5db23b95f95abcde252482a6130894f306，冻结 ADR/计划、新测试与两份旧 CLI 测试身份前后相同。Red 交接主代理核实后才可授权开发。

## Green 与回归

开发确认源码 d220a065c6173dea1964d2e99a64833d73dd354eba2f70e7b9e3da6ec5ab1e5a 稳定后，测试角色独立并行执行四组主机检查。新测试与冻结 ADR/计划字节未变，各组元数据列明 12 项输入执行前后身份且一致。

| 初轮检查 | 实际结果 | 原始输出 / 元数据 |
| --- | --- | --- |
| 目标 D01–D16 | 16 tests，OK，exit 0 | [输出](evidence/cli-result-boundary-testing-green-initial-target-2026-12-16.txt) / [元数据](evidence/cli-result-boundary-testing-green-initial-target-2026-12-16.metadata.json) |
| 全量 unit | 1031 tests，OK，exit 0 | [输出](evidence/cli-result-boundary-testing-green-initial-unit-2026-12-16.txt) / [元数据](evidence/cli-result-boundary-testing-green-initial-unit-2026-12-16.metadata.json) |
| 全量 spec | 764 tests，6 failures，0 errors，exit 1 | [输出](evidence/cli-result-boundary-testing-green-initial-spec-2026-12-16.txt) / [元数据](evidence/cli-result-boundary-testing-green-initial-spec-2026-12-16.metadata.json) |
| M0 静态 | ok=348 / warnings=1 / failures=0，exit 0 | [输出](evidence/cli-result-boundary-testing-green-initial-m0-2026-12-16.txt) / [元数据](evidence/cli-result-boundary-testing-green-initial-m0-2026-12-16.metadata.json) |

初轮六项规格失败均是源码身份守卫仍固定旧 main.py 的 23ae…94f306，而本轮限定实现已为 d220…ab1e5a。未删除、跳过或放宽行为断言；失败原始输出已保留并交主代理维护新 successor 与必要传递摘要。目标全部通过，包括伪装对象属性读取零次、真实深 JSON 归类 2 与普通 RuntimeError 保持 1。

M0 唯一 warning 为 32 个未来 planned 测试路径未实现；348 是执行时 JSON 文件扫描快照，不表示业务覆盖增长或完整验收。

主代理完成六处守卫及 v10 successor 维护后，独立最终复验如下。元数据保存 14 项输入（含两份 v10 清单）执行前后身份，全部稳定，源码/冻结测试仍为 d220…ab1e5a / 8855…e72912。

| 最终检查 | 实际结果 | 原始输出 / 元数据 |
| --- | --- | --- |
| 全量 spec | 764 tests，OK，exit 0 | [输出](evidence/cli-result-boundary-testing-green-final-spec-2026-12-16.txt) / [元数据](evidence/cli-result-boundary-testing-green-final-spec-2026-12-16.metadata.json) |
| M0 静态 | ok=354 / warnings=1 / failures=0，exit 0 | [输出](evidence/cli-result-boundary-testing-green-final-m0-2026-12-16.txt) / [元数据](evidence/cli-result-boundary-testing-green-final-m0-2026-12-16.metadata.json) |

最终规格输出 SHA-256 7ce1082e81d2186a7ba1e595346b98f0fbfd524fc98366d77a56799822c912a5；M0 输出 553e80a1041ef61a76393e66620b8fb94e60bf855f3bfc63386c1335b17e88c6。354 仍只是此时 JSON 扫描快照；唯一 warning 同前。

在主代理 Docker 上下文显式清单维护后，另行执行 .venv/bin/python -B -m unittest discover -s tests/spec -p test_docker_contract.py -v：UTC 10:47:56.772014 至 10:47:59.074227，12 tests / OK / exit 0。输出与元数据分别位于 docs/test-reports/evidence/cli-result-boundary-testing-docker-contract-final-2026-12-16.txt 与同名 .metadata.json，输出 SHA-256 e5b19096736ad14ef140ffe3b852e6b888b0afe7340088b72c00bedfb3191d23；四项身份前后稳定（.dockerignore 478f7874d633bc1d990d17236b3c033140c956ae4b446ebfe989bf25a49696bc，合同测试 148e3b57477343be8a75b1cc84c466720137052e1abea6a67f34e68b0b240857，源码与新测试同上）。此项是主机合同测试，实际 Docker build/run 由主代理另记。

## 验收范围

本轮仅验证本地 CLI 合同的结果对象边界、局部 JSON 递归异常分类与组合清理约束。人工 DTO 不证明真实浏览器资源停止或真实采集结果生成；当前端口替换不等于真实 MySQL 事务/E2E。Docker checks 由主代理独立执行并另记，测试角色不把历史 E2E 当本轮运行。完整 trace 保持 3 项 M0 passed / 39 项业务 planned/not_run，业务 UAT 与生产验收仍未执行。
