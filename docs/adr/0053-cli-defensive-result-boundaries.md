# ADR-0053：CLI 返回对象边界与 JSON 解析失败分类

状态：技术修订草案；经本轮独立 Ready 后仅用于既有合同修复，不表示业务批准。日期：2026-12-16。

## 1. 关联与范围

主链为 REQ-CLI-001 → AC-CLI-001-01 → T-CLI-001-01，关联 REQ-SEC-001。修订依据为 [ADR-0052](0052-m1-cli-composition-and-ingestion-entry-contract.md) §3.1–3.4、§7、[验收规范](../07-test-and-acceptance.md)及[独立计划](../test-plans/cli-result-boundary-v1.md)。本轮仍遵守 AGENTS.md 的 M0 规格优先约束，仅补齐已有本地合成 CLI 的防御性合同；不以历史局部 M1 Green 更改当前阶段配置或完整 AC/trace 状态。

## 2. 决策

1. 启动结果的 cleanup 以及 run.close() 的结果必须满足 `type(value) is CleanupResult`，采集结果必须满足 `type(value) is CollectionResult`，再执行已有字段合法性检查。两类公开结果已密封、不可子类化，故不存在合法子类兼容要求。仅提供同名字段的对象不构成有效结果。该检查是组合根合同校验，不承诺防御同进程任意代码或对真实资源停止的独立证明。
2. close 返回其他类型时，cleanup=null，退出码 6、CLI_CLEANUP_FAILED；禁止迁移/摄取，合法采集摘要保留。close 仍恰好一次，不重试。启动失败且 cleanup 类型非法时同样由清理失败优先。
3. 采集返回其他类型时，collection=null，仍关闭真实 BoundaryRun 恰好一次；关闭成功后退出码 1、CLI_INTERNAL_ERROR，不迁移/摄取。关闭失败则优先退出码 6。有效结果沿用原行为和输出字段。
4. 配置或源行的 JSON 解码及递归字符串校验触及 Python 递归限制时，在配置/源行处理的局部异常边界将 RecursionError 分类为退出码 2、CLI_CONFIG_INVALID。身份和资源摘要全为 null，读取凭据、启动浏览器、迁移和摄取次数均为零。不全局重分类 RuntimeError，不承诺接受任意深度 JSON，也不改变文件字节上限。
5. 输出仍为既有 13 键规范 JSON；错误不得包含路径、源行、密码或异常自由文本。

## 3. 测试、写域与门禁

测试仅通过公开 main 调用，在组合根导入端口与 BoundaryRun.close 上使用受控依赖替换，避免启动真实浏览器或数据库。该接缝不增加产品 API、workflow 任意代码入口或故障注入配置。独立测试应覆盖有效 DTO 正例、伪对象拒绝、清理一次和失败优先、禁止摄取以及配置/源行深 JSON 的分类。新增文件为 tests/unit/test_cli_result_boundary.py，既有 C01–C16 与历史 Red/Green 证据保持原字节。

测试可用 object.__new__/object.__setattr__ 构造公开密封 DTO 与无真实资源的 BoundaryRun，仅填固定公开观察字段；这是测试替身，不使用生产私有构造器或生产转换器生成期望，也不证明真实组件能生成相应结果。深 JSON 两入口另设普通 RuntimeError 对照，证明局部分类不会吞掉非预期内部错误。

主代理独占本 ADR、入口文档及必要受保护输入清单维护；开发独占 src/shadow_rpa/cli/main.py；测试独占新增计划/测试/本轮测试报告与原始证据；审查独占本轮独审报告。独立 Ready 后先观察实际 Red；确认失败是上述缺失行为而非环境问题后才授权实现。

现有源码库存校验只允许 CLI 源文件的新身份及必要传递摘要变化；旧清单保留，以新 v10 successor 记录当前身份，不削减路径/类型/历史保护断言。执行目标测试、完整 unit/spec、check_m0、diff 检查及仓库要求的 Docker checks；不能执行的检查明记 not_run。真实浏览器/MySQL E2E 历史证据不当作本轮重跑结果。

## 4. 验收与后果

局部验收为上述公开调用行为和回归检查通过，独立审查无未关闭阻断。实际执行、未运行项、完整业务 UAT 与生产验收分列；trace 保持 3 项 M0 passed / 39 项业务 planned/not_run。真实平台、凭据、容量与生产目标不在本轮裁定。
