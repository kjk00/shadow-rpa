# 独立复核：M1 浏览器边界 fixture v2 与故障注入接缝（2026-12-15）

复核角色：独立测试/审查。复核对象：[ADR-0048](../adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md)（SHA-256 `2d841f930cad30f4c7a41283596888bac9a6f7ac56294ac5a0776f62d3323674`）与 [controlled-browser-v2.json](../test-fixtures/controlled-browser-v2.json)（SHA-256 `9ecf9994ef36cc0e8d31df785c357ff263d1ba5ec481b855f210521379ef6651`）。复核只确认修订文本、固定触发页面/观测合同/故障注入接缝是否关闭 ADR-0045 §9 的部分覆盖 not_run 子项规格缺口，不确认实现、v2 测试通过、业务 AC 或生产验收。

## 1. 复核要点

1. **兼容性**：ADR-0048 明确 v1 `controlled-orders-v1` 合同语义与现有测试不变；仅新增 `controlled-orders-v2` fixture、10 个固定触发 case 与私有测试故障接缝；`__all__` 仍为 16 个公开符号，不新增公开参数/结果字段/旁路开关。
2. **固定触发页面与观测合同**：v2 覆盖 B07 缺结束标志、B08 iframe/子资源/WebSocket/service worker/后台 fetch、B09 同源重定向与其他重定向目标混淆、B10 下载/弹窗；对异步通道定义触发完成标记、等待上限与导航结果汇总规则，逐 case 给出固定类别与 `BlockedAttempt` 数量；service worker 通过“泄漏行不得出现”给出可观测断言；下载要求不落盘、弹窗要求不逃逸。所有触发只使用合成数据与保留域名 `blocked.invalid`。
3. **故障注入接缝**：`shadow_rpa.browser._faults` 为私有模块、不属于公开 API；`arm_fault`/`clear_faults` 一次性生效，固定覆盖 bind 失败、浏览器启动失败、`live_browser_instances` 触发 `BOUNDARY_RESOURCE_BUDGET_EXCEEDED`、清理临时 profile 失败与清理时钟非法；结果错误码/cleanup/remaining 与 ADR-0045 第 7 节一致，不吞原始错误、不降级 sandbox、不清理未登记资源。
4. **B11 边界**：v2 保留固定注入向量，明确边界 API 无配置面，DSL/适配器/发行配置注入路径由对应切片以固定向量验收；不在本修订中宣称完整覆盖 B11。
5. **范围与状态**：ADR-0048 不授权实现、不表示 v2 测试通过或切片通过；业务 AC/trace 状态不变；环境前提仍按 ADR-0047。

## 2. 结论

- 阻断项：0；需修订项：0；非阻断建议：0。
- 结论：同意冻结 ADR-0048（v2 扩展 r1）。该修订补齐了 ADR-0045 §9 部分覆盖 not_run 子项的固定触发页面、观测合同与故障注入接缝规格缺口；v2 行为测试仍需先编写并观察有效 Red 后才可授权实现，v1+v2 全部通过也只表示受控浏览器边界覆盖子集通过，不构成 M1 首切片完整通过或生产放行。
