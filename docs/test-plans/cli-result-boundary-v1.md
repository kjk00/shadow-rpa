# CLI 结果类型边界独立测试计划 v1

状态：草案，等待独立 Ready；日期：2026-12-16。主链为 REQ-CLI-001 → AC-CLI-001-01 → T-CLI-001-01，关联 REQ-SEC-001。依据 [ADR-0053](../adr/0053-cli-defensive-result-boundaries.md)，本文刻画 ADR-0052 §3.4 已有的 `CleanupResult` / `CollectionResult` 类型义务及 §3.1–3.3 配置/源行解析失败分类，不将任何完整业务 AC 标为通过。

## 范围与接缝

仅通过公开 `shadow_rpa.cli.main.main` 观察退出码与规范 JSON；用标准库 `unittest.mock` 替换组合根引用的 `start_boundary_run`、`collect_bounded_orders`、`apply_migrations`、`ingest_order_batch` 及 `BoundaryRun.close`。不启动浏览器、监听端口或数据库，不增加公开生产故障接口。配置与空源行文件使用测试拥有的临时目录；密码与故障标记均为合成值。

实际类型正例使用公开 DTO 类的人工槽位实例：测试用 `object.__new__` / `object.__setattr__` 分配 `BoundaryRun`、`CleanupResult`、`CollectionResult` / `BoundaryStartResult`，仅填入本计划列明的公开字段与 `BoundaryRun.run_id` 必要槽位；不调用生产私有构造器、不以生产序列化器生成期望。该人工实例只证明 CLI 对精确类型的接纳与组合，不证明浏览器或采集器生成这些结果。伪装对象用独立普通对象和可观察属性读取计数构造。

`BoundaryRun` 不承载真实资源；其 `close` 替换为计数函数或抛出固定合成异常。迁移/摄取替换为遇调用即失败的哨兵，防止测试误连数据库。所有替换通过上下文管理器恢复；不修改受保护 C01–C16 文件或既有历史证据。

## 行为矩阵

| 场景 | 期望 | 副作用与输出约束 |
| --- | --- | --- |
| D01：采集端口返回同形 `succeeded` 普通对象 | 1 / CLI_INTERNAL_ERROR，collection=null | close 恰好一次；迁移/摄取零调用；不读取伪装属性 |
| D02：采集端口返回同形 `failed` 普通对象，错误码带合成敏感标记 | 1 / CLI_INTERNAL_ERROR，collection=null | close 恰好一次；不透传敏感错误码；零迁移/摄取 |
| D03：采集端口返回同形 `waiting_human` 普通对象 | 1 / CLI_INTERNAL_ERROR，collection=null | 不输出 waiting_human；close 恰好一次；零迁移/摄取 |
| D04：采集端口返回同形 `canceled` 普通对象 | 1 / CLI_INTERNAL_ERROR，collection=null | 不输出采集取消码；close 恰好一次；零迁移/摄取 |
| D05：close 返回同形成功清理普通对象 | 6 / CLI_CLEANUP_FAILED，cleanup=null | 保留真正 CollectionResult 的成功摘要；零迁移/摄取；不读取伪装属性 |
| D06：close 返回同形失败清理普通对象，字段带合成敏感标记 | 6 / CLI_CLEANUP_FAILED，cleanup=null | 不透传伪装清理字段；close 恰好一次；零迁移/摄取 |
| D07：启动失败并返回伪装成功清理对象 | 6 / CLI_CLEANUP_FAILED，cleanup=null | 采集、close、迁移、摄取均零调用；不读取伪装属性 |
| D08：伪装采集结果与伪装清理结果同时出现 | 6 / CLI_CLEANUP_FAILED，collection/cleanup=null | 清理失败优先；close 恰好一次；零迁移/摄取 |
| D09：真正 CollectionResult 成功空结果与真正 CleanupResult | 0 / succeeded | close 一次；collection/cleanup 摘要精确；零迁移/摄取 |
| D10：真正 CollectionResult 固定失败码与真正 CleanupResult | 3 / 固定采集错误码 | 失败摘要保留；close 一次；零迁移/摄取 |
| D11：采集抛出异常，真正清理成功 | 1 / CLI_INTERNAL_ERROR，collection=null | close 一次；不输出异常文本；零迁移/摄取 |
| D12：close 抛出异常 | 6 / CLI_CLEANUP_FAILED，cleanup=null | 成功采集摘要保留；close 一次；不输出异常文本；零迁移/摄取 |
| D13：配置 JSON 解码超过当前解释器递归限制 | 2 / CLI_CONFIG_INVALID | 身份与资源摘要全部 null；凭据读取、启动、采集、close、迁移、摄取均零调用 |
| D14：源行 JSON 解码超过当前解释器递归限制 | 2 / CLI_CONFIG_INVALID | 合法配置不使身份提前输出；其余约束同 D13 |
| D15：标准库解码端口注入 RecursionError | 2 / CLI_CONFIG_INVALID | 分别确认配置/源行的局部异常分类；其余约束同 D13，不称真实递归字符串校验覆盖 |
| D16：配置文件读取端口或采集端口抛出普通 RuntimeError | 1 / CLI_INTERNAL_ERROR | 不全局把 RuntimeError 改成配置错误；配置阶段身份全 null/不读凭据；采集阶段仍 close 一次；不泄漏异常文本 |

所有场景断言完整 13 键 JSON、规范排序/紧凑格式/唯一末尾换行、stderr 为空、身份与 run_id 按阶段保留、输出不含合成密码/路径/URL/原始值/异常文本。伪装对象的属性计数在拒绝后必须为零，证明先核类型后读字段。

深 JSON 用当前 `sys.getrecursionlimit()` 派生深度生成原生 UTF-8 数组字节，不修改进程递归限制且保持低于文件上限；测试先以标准库 `json.loads` 明确确认其触发 `RecursionError`，再交给 main，避免把成功解码误当越限条件。D15 在标准库解码端口注入确定的 RecursionError，分别验证配置/源行局部分类；此项不计作真实递归字符串校验覆盖。实际解码超过递归限制由 D13/D14 独立覆盖，递归字符串校验的深度特定边界仍不作任意深度保证。类型伪装还包括 `__class__` 声称为相应 DTO 的普通对象，防止误用 `isinstance` 接纳。

## 执行与证据

1. ADR 与计划 Ready 后新增 `tests/unit/test_cli_result_boundary.py`，先在未修复源码上执行，记录真实断言失败与通过对照，不以 import/environment error 作为业务 Red。
2. 保存 UTC 起止、精确命令、退出码、完整 stdout/stderr、源码/ADR/计划/测试 SHA-256；新证据使用 `cli-result-boundary-testing-*` 名称，历史证据不覆盖。
3. 将 Red 及输入身份交接主代理与开发，开发仅修复精确类型拒绝边界与配置/源行局部递归失败分类。
4. 最终源码上执行目标、全单元、全规格与 M0 静态检查，分别记录结果；规格库存维护若由主代理授权，保存先失败及维护后的独立复验。
5. 报告明确区分既有基线、目标 Red/Green、当前未执行 Docker/真实浏览器/真实 MySQL 与完整 AC/生产验收。

当前所有 D01–D16 均 planned/not_run；本计划尚未授权写入行为测试或实现。
