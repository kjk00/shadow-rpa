# S3.13 成功完成证据独立规格核对

日期：2026-12-10。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。结论：109个合成案例、12/12目标静态检查、712/712完整规格回归通过；仅为 M0 内部逻辑核对，不称业务 Red/Green、完整服务 Ready、业务批准或生产验收。

## 目标与计划范围

依据 [ADR-0030](../adr/0030-successful-completion-evidence.md) 和 [测试计划](../test-plans/s3-successful-completion-evidence-v1.md)，核对当前身份先于历史响应恢复、普通成功门禁、固定完整步骤/水位、精确 R 与逐步分区、verify 局部读集与成功事件关联、取消观察例外、提交竞争及资源增量。[固定矩阵](../test-fixtures/s3-successful-completion-evidence-v1.json) 含 identity9、admission15、steps15、receipts11、witnesses30、verify_inventory7、cancellation7、schedules8、recovery4、resource_effects3。

独立规格检查实际投影 source 的 slot/attempt/发布/登记修订/信任代次/成员/内容，以及 persist 的 Origin/精确 R_p/原计数/occurrence；按集合比较匹配关系，并推演八组顺序状态。无关后继事件或其他 persist 的合法成员不使早期局部读集失效。八组顺序只抽取成员、信任、租约和水位偏序，其他完成门禁假设在完成前独立成立；它们不是完整执行历史、数据库竞争或实际并发证据。

required_fields 的逐行字段政策（包括额外声明字段）由独立核验结果符号表达；合法 None 不按通用非空规则拒绝。本测试不重造领域验证器，不实现实际检查算法。ADR-0029 coverage 子门禁以合格前提表达，不重实现其既有纯函数。符号 verifier/result 不代表真实来源验证根或真实商家内容已验收。

## 执行与维护记录

预审在执行前发现 fixture 生成时共享 source/read_source 对象导致部分单边变异同时改变两边；已拆除别名后重新生成，并由审查重新核对。该问题是执行前数据修正，不伪称已观察业务失败。首次目标运行11方法，10通过、1 error，原因是测试误用 CSV 的 result 字段（实际为 evidence）；修正测试字段，保留42条 planned/not_run断言。这是测试维护错误，不是业务 Red。随后补齐 G2、完整 verify 清单、合法 None/零及资源增量，目标12/12自测通过后冻结输入。

正式执行 UTC 2026-12-10T08:52:23 至 08:52:25，Python项目虚拟环境、-B、PYTHONDONTWRITEBYTECODE=1。输入身份、实际完整命令、退出码及原始输出 SHA 见 `docs/test-reports/evidence/s3-successful-completion-test-2026-12-10-metadata.json`；两次命令间四核心输入未变。

| 已执行检查 | 结果 | 原始记录 |
| --- | --- | --- |
| unittest discover 目标规格 | 12/12，exit0 | `docs/test-reports/evidence/s3-successful-completion-test-2026-12-10-target.txt` |
| unittest discover tests/spec 全套 | 712/712，exit0 | `docs/test-reports/evidence/s3-successful-completion-test-2026-12-10-full-spec.txt` |

冻结 ADR SHA-256 为 a6fcc16b5eb7aaafce903897587f668bcddaf2753623b894919164dc442fb989；fixture 为 ee768005db29073e7579984156ae1b3efed9ebf079353c5b9f01e594802c7104；plan 为 487fedeaf0094f769bbe27ec1bb40dab2cff9f7df9efedb736fc2fd6a7b9db23；test 为 690eb176cb98389fc8e72f4ec4d94200d720b524396f909eadb3d51f1f130be6。本角色只写本轮计划、fixture、spec、报告和三份新证据文件；未改 src、wire、旧 guard/证据、trace、依赖或 Docker 配置，未安装依赖或创建基础设施。独立审查由审查角色另记，主代理整合回归另记。

## 未完成验收

真实执行验证根、输入/分页完整性、verify 实际内容算法与见证签发/防伪/撤销、HTTP/规范化/错误/查询/保留、成功新 key 恢复、MySQL 锁/CAS/原子性/真实并发/崩溃/outbox/提交未知、Agent/浏览器/商家 UAT、Docker 新构建与生产验收未运行。完整42条 AC/trace 仍 planned/not_run；静态通过不证明服务或完整 verify/complete 已实现。
