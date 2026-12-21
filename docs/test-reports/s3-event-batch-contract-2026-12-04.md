# S3.3d 事件请求接缝合同执行记录

日期：2026-12-04。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-AGT-001 及 REQ-EXEC-003/004/005 的后续服务边界。依据 [ADR-0015](../adr/0015-event-batch-request-boundary.md)、[测试计划](../test-plans/s3-event-batch-contract-v1.md) 和 [固定向量](../test-fixtures/s3-event-batch-contract-v1.json)。完整42条AC/trace继续planned/not_run，草案不代表业务批准。

## Ready 准备及发现

测试先独立给出195个完整合成请求，73项结构合法、122项非法，包含十类型全部100个有序双项组合（49合法、51非法），另有13项服务上下文全部planned/not_run。测试用不读取目标Schema的ADR形状oracle自查195/195一致，审查角色独立复算最终195/195一致；这只是Ready材料，不计实际合同Red或Green。目标spec在Ready核验时尚不存在，主代理确认Ready并授权后才新增。

Ready时fixture SHA-256：`733fe42e8f33ea81dde0f35ba965701126e20d1f491544a33c7631147c446134`；计划SHA-256：`727855dcea04e068f23e20cc7b0611c1fd20375cc549f30bcdbb40cb8b335a7a`。计划/报告的执行状态后续补记不改写这些历史时点身份。

审查在Ready前发现首版草案中的 `event_invalid_occurred_at_173` 以字符串 `not-a-date-time` 预期非法，然而现有固定环境没有注册date-time checker，实际不会验证这个format。测试独立确认FormatChecker实际支持date、email、idn-email、ipv4、ipv6、regex、time、uuid；date-time未注册，`conforms("not-a-date-time", "date-time")` 返回True。这是既有格式能力缺口，不能算本切片请求分支缺失的Red。

按主代理确定的最小范围，在Ready冻结前将该向量改为occurred_at=null，只验证既有string类型；未修改DateTime组件或依赖，也未安装可选实现。计划与ADR明确保留未来完整原始校验Ready前的日期格式修复门禁。本轮不能宣称日期格式或完整原始信封已验收。

测试准备自查及checker能力原始记录：`docs/test-reports/evidence/s3-event-batch-contract-ready-selfcheck-2026-12-04.txt`，UTC 08:56:16.067971，含fixture/计划/ADR身份和既有Green文件守恒核对。审查在Ready时预计旧Schema会错误接受78个多attempt/混合实例；该预计不充当下节实际执行的证据。

## 实际合同 Red

主代理直接核验fixture/计划身份、独立Ready结论、旧OpenAPI未改和目标spec不存在后授权新增测试。新增201方法：195个固定实例方法，另6个方法检查元模式/实际本地引用、远程retrieval拒绝、fixture/trace/context、公共数组分支、非目标OpenAPI对象守恒及主规格交叉链接。测试运行不依赖evidence日志；非目标OpenAPI守恒hash嵌于测试常量，因此不新增Docker上下文依赖。

实际命令：`/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/spec -p test_event_batch_contract.py -v`。UTC 2026-12-04 08:59:37.065877–08:59:37.870714（上海16:59:37.065877–16:59:37.870714），201方法中78个固定实例因多attempt/混合请求被旧Schema错误接受而失败，另1个缺少两个oneOf分支的静态断言失败；共79 failures、0 errors、退出1，其余122方法通过。没有把静态失败、Ready日期能力缺口、环境或引用错误算作78项实例Red；此为Schema合同修复，不称业务TDD。

环境为既有Poetry2.5.1、仓库Python3.12.15、macOS15.7.7 arm64，Git HEAD `4344ecfc2311d8dae8288cbef3d1435dfdab8938`，工作树已有未提交更改，无依赖安装或服务创建。全部旧src/unit/spec/fixture共38项及新测试/fixture在Red前后身份一致。OpenAPI前后均为SHA-256 `4fc4c6fe3d230f93a36d62ac5d79bc878421bea1dbe84bcbf8991e4c824cc7aa`。

| 冻结文件 | Red SHA-256 |
| --- | --- |
| tests/spec/test_event_batch_contract.py | 5bb3cbb9db1d4bb3d8187c46e22a5c6ee45bb751b7fd28b22fb534d3746b9fd1 |
| docs/test-fixtures/s3-event-batch-contract-v1.json | 733fe42e8f33ea81dde0f35ba965701126e20d1f491544a33c7631147c446134 |

原始输出：`docs/test-reports/evidence/s3-event-batch-contract-red-2026-12-04.txt`，SHA-256 `7367042ff01bd9875492de6b6bfa84eb634aae317544ee49d4f677fda7d70eb8`；命令/UTC/环境/FormatChecker实际列表/全部文件身份及分类：`docs/test-reports/evidence/s3-event-batch-contract-red-metadata-2026-12-04.txt`，SHA-256 `d6973daf12a8d54d48cea420b7b099c7ec8d795bbefaf8e7bfa2d375d150783e`。计划和报告状态补记不属于冻结测试/oracle身份。主代理直接读回该原始Red并核验旧38/冻结2及OpenAPI未改后，才授权开发修订Schema。

## 独立 Green 与回归

开发仅修改EventBatchRequest和events操作description后，测试角色于UTC2026-12-04 09:02:57.460856–09:03:00.098566（上海17:02:57.460856–17:03:00.098566）独立运行检查，开发自测不计作此独立证据。环境仍为上述Python3.12.15/Poetry2.5.1，FormatChecker实际列表未变、date-time仍未注册。

下列命令全部退出0；`poetry`均使用`/Users/jj/.local/bin/poetry`绝对路径：

| 检查 | 实际命令 | 结果 |
| --- | --- | --- |
| 目标合同 | `poetry run python -m unittest discover -s tests/spec -p test_event_batch_contract.py -v` | 201/201通过，195固定实例和6补充方法 |
| 全量单元 | `poetry run python -m unittest discover -s tests/unit -v` | 744/744通过 |
| 全量规格 | `poetry run python -m unittest discover -s tests/spec -v` | 345/345通过，含原144项与新增201项 |
| M0静态 | `poetry run python tools/check_m0.py` | 30 OK、1预期warning、0失败；39个未来测试路径，OK包含虚拟环境JSON解析 |
| 锁 | `poetry check --lock` | All set |
| 差异 | `git diff --check` | 通过 |

测试运行无失败、错误或跳过。旧src/unit/spec/fixture38项和新冻结测试/fixture2项均与Red身份一致，检查期间上述文件和OpenAPI身份不变。OpenAPI新SHA-256为`7f3453c350a8c4fef03acaca9e5823cabc34e6ba61217557273841ebc997e642`。将获准EventBatchRequest及events操作description排除后的完整OpenAPI规范化SHA-256在Red/Green均为`c6f0253afbcd4c744c4c4c4792bdfc748c42a04c106636e92d1fed0298563352`，确认其他组件、paths、responses及错误结构没有变化。

完整Green输出：`docs/test-reports/evidence/s3-event-batch-contract-green-2026-12-04.txt`，SHA-256 `e21cfae418a064c9d141d7f1507e24be28ea150ee7852e90a4e15c6fa0604ce3`；逐命令UTC/环境/FormatChecker列表/全部身份：`docs/test-reports/evidence/s3-event-batch-contract-green-metadata-2026-12-04.txt`，SHA-256 `793b98bd715b104110ad97fda71c924bc64eaf4928959fd571c5b8c41cd1ea15`。这些新增原始证据未纳入Docker镜像，仅以仓库路径记录。测试通过不证明日期格式、真实HTTP422/409或共享账本等服务行为。

## 独立 Review

审查角色只读独立复验目标201/201、非目标OpenAPI完整规范化hash、OpenAPI当前身份及旧38/冻结2项身份，结论无剩余阻断。额外真实Schema探针包括：全部十类型长度1..4的11,110实例（2,803允许、8,307拒绝）、40个同identity数量边界及110个非法信封探针，均0偏差。这些临时命令只在stdout执行，没有持久化探针源码或原始日志；本节准确记录独立审查反馈，不冒充它们包含在Green日志，不计为unittest方法。日期格式和step_id末尾边界等既有缺口仍未验收。

## 执行边界与未验收范围

本轮在主代理确认独立Ready后才新增目标spec，以真实Draft2020-12 validator、本地引用和显式拒绝远程retrieval验证完整请求实例，先观察旧Schema误判导致的断言失败，再由主代理核验并授权开发。开发仅改获准对象，测试/审查独立给出上述Green/Review。Schema合同修复不称业务TDD；主文档整合后的最终静态结果另行补记。

共享账本、started先确认、结构后的409冲突/缺口、真实422无普通部分提交、同key响应缓存/新key租约、认证归属/fencing、仅新增后缀投影、拒绝unknown的持久incident、状态/锁/取消/complete和MySQL事务/崩溃恢复均仍planned/not_run。Docker、受控浏览器、真实商家平台、业务UAT与生产验收不在本轮执行范围。
