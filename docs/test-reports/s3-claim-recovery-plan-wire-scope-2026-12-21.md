# Claim recovery 计划 wire 范围说明

日期：2026-12-21。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围仅为纯规格测试计划的证据与 HTTP 映射边界。

测试计划 §1 原先笼统写为不得自行指定 HTTP 状态码，容易被理解为本计划也不承认已冻结的 claim HTTP 200 committed snapshot 与 HTTP 204 `no_candidate`。现已明确遵守这两个既有 wire outcome，同时禁止计划新增其他状态码、错误码、响应 envelope 或查询路由。冲突/不可见、commit-unknown、稳定拒绝和墓碑的额外 HTTP 映射继续待服务合同。

新增断言覆盖计划范围文字与冻结 wire outcome，受控 successor manifest 更新计划和测试输入摘要；历史父 manifest 未修改。

验证结果：spec 804/804、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 为 32 个 planned 测试路径尚未实现；`git diff --check` 通过。该节点不证明 HTTP/Agent 运行时行为；AC/trace 状态不变。
