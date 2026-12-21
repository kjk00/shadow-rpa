# Claim recovery 准入边界对齐记录

日期：2026-12-21。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。范围为当前 claim recovery 准入清单与已完成的内部协议/wire 节点对齐，不新增 API、服务行为或实现授权。

准入清单此前仍把 ADR-0019 的历史未决描述当作现行 claim 状态，并把内部协议矩阵/wire 一致性冻结列为将来前置条件。现已改为引用现行 ADR-0060/OpenAPI/Agent 协议：当前冻结项是必需 Idempotency-Key、同 key 同请求已提交重放 HTTP 200 原快照、`no_candidate` HTTP 204 且 reservation 保留；其他冲突/未知/墓碑映射、查询路由及运行实现仍待服务/API Ready。清单不再要求重复完成内部 wire 对齐，但也不授权进入服务实现。

ADR-0019 的历史原句保持不变；当前状态以路线图状态索引为准。静态守卫检查该边界、trace 状态及受控 successor manifest。

验证结果：spec 803/803、unit 1124/1124；M0 `ok=428 warnings=1 failures=0`，warning 为 32 个 planned 测试路径尚未实现；`git diff --check` 通过。AC-EXEC-001-01 及所有相关 AC/trace 保持原状态。
