# Claim recovery 冲突映射边界修订记录

日期：2026-12-21。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围为纯规格测试计划的 HTTP 决策边界，不新增服务端响应或错误码。

核对发现测试计划 §5 原先笼统声明“本纯规格计划不选择 HTTP 状态码”，与已冻结的 claim wire 已规定 committed replay 为 HTTP 200、`no_candidate` 为 HTTP 204 不一致。现将范围限定为：200/204 两项既有 wire outcome 保持冻结；同 key 异摘要冲突、不可见主体、commit-unknown、稳定拒绝与墓碑的具体映射仍待服务合同。未向 OpenAPI 擅自增加 409 或其他错误响应，也未在本节点固定认证/可见性错误优先级。

一致性守卫检查既冻结 outcome 与未决映射边界；successor manifest 记录测试计划、守卫与本报告输入，父 manifest 保持不变。

验证结果：spec 801/801、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 是 32 个 planned 测试路径尚未实现；`git diff --check` 通过。没有验证运行时 HTTP 行为，AC/trace 状态不变。
