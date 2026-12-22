# Claim recovery 等待与预算边界修订记录

日期：2026-12-22。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围为 Agent 协议中历史正常领取轮询描述与 claim recovery 服务门禁的边界，不设新的恢复预算或 SLA。

协议中的“0–25 秒等待及随机退避”现明确仅是历史正常领取轮询描述。它不构成 commit-unknown 恢复预算、重试期限、核对次数、运维升级阈值或服务 SLA；恢复/核对预算和退避必须由后续服务与部署合同提供。该限定与 ADR-0060 对“退避/核对预算及运维升级阈值没有已批准输入、本 ADR 不设数值”的约束一致。

新增静态守卫检查这项限定，并更新 successor manifest 记录协议与守卫输入。验证结果：spec 814/814、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 为 32 个 planned 测试路径尚未实现；`git diff --check` 通过。未验证运行时退避、恢复期限或服务 SLA，AC/trace 状态不变。
