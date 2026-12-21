# S3.6 活动步骤批次联动规格静态核对报告

日期：2026-12-08。依据 [ADR-0023](../adr/0023-step-service-state-linkage.md)、[计划](../test-plans/s3-step-service-linkage-v1.md)及[固定矩阵](../test-fixtures/s3-step-service-linkage-v1.json)。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-HUM-001、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。

本轮为M0合成规格静态检查：111个固定案例、9个连续事件历史上下文、28个planned/not_run运行上下文，不调用业务reducer/HTTP/MySQL/Agent。完整42条AC/trace仍planned/not_run；不称业务Red/Green、完整服务Ready或生产验收。

只读基线复跑单元744/744、规格595/595通过。使用已有Python 3.12.15 / macOS 15.7.7 arm64环境，没有安装依赖或访问旧归档。保护17份业务src/wire/Schema/示例/trace和7份历史ADR；新增目标不调用业务实现。

准备阶段独立审查指出初稿共用facts将同一事件known_failure与unknown_result均置True，违反新服务事实一致性。现按事件只给适用事实，另列同结果known/unknown矛盾拒绝及独立风险交接；未修改旧纯层。初稿首项非法案例第二项重复同序号，会先触发摘要冲突，已改成独立连续序号以实际覆盖首项语义拒绝。缓存已提交场景也使用真实已持久后的步骤/历史，另列原响应水位低于当前持久水位。上述为正式检查前的规格修订，不能称缺失业务行为Red。

已知安全停止但后项非法、无可信新风险时，普通stop全回滚；独立持久停止/拒绝恢复仍为服务Ready阻断。可信unknown被整批拒绝仅要求转交独立风险流程，不证明安全事务已提交。真实认证/资格、完整attempt/complete联动、HTTP恢复、精确存储/窗口/保留、MySQL并发/原子性/崩溃/outbox、浏览器停止、商家UAT、Docker新构建及生产验收均未执行。

首轮108例历史快照：正式目标第一次运行14/14通过，随后全量规格609/609通过，无失败、错误或跳过；两轮均退出码0，28项输入前后SHA-256一致。目标命令为 `.venv/bin/python -m unittest discover -s tests/spec -p test_step_service_linkage_spec.py -v`，全量命令为 `.venv/bin/python -m unittest discover -s tests/spec -v`。目标UTC开始2026-12-08T10:33:37.442999+00:00、结束10:33:37.516809+00:00；全量开始10:33:48.257556+00:00、结束10:33:49.701840+00:00。这些为合成oracle与文档静态检查，不是业务Red/Green或真实事务证据。

首轮108例历史身份：fixture `a3dc7db5da9d74019fe315ebe819f3657cab91d784c7d26d8c3fb1f666eda4ec`；静态测试 `33dc91679c4c917a546f17a1898debddd6defbbd46294604b4da93b14102fd2e`；ADR-0023 `5618a070a7c0dc12f61a8e64776cd8c156c6940f8735649ff729a0dace357072`。hash只固定输入身份，不替代语义审查。审查角色在相同身份下独立复跑目标14/14，并独立推导34个正向案例的完整源历史、状态/stop/关闭及逐事件版本，无差异；本段不冒充后续111例的最终身份。

首轮后主代理要求补核同一结果的事实一致性。开发精确化ADR：unknown_result与known_failure、step_success_verified、result_known任一同真均拒绝；单独safe_stop_confirmed与unknown并存合法。测试据此新增成功/未知、取消已知/未知两项矛盾负例及已停止但结果未知的合法uncertain对照，共111例。目标02实际运行14项、1项失败、0 errors，一致性断言暴露历史unknown/缓存事件残留成功事实；该测试在首个断言失败时停止，审查独立确认共两处step_success_verified=True，并指出这些事实不能代表一个曾合法提交的历史请求。随后将两事件事实收敛为归属绑定、unknown和在途资格，保留三项明确矛盾负例及其独立风险交接。原始失败日志不覆盖，此为规格数据/静态检查修订，不是缺失业务行为Red。

最终111例使用上述相同命令复跑：目标03为14/14、完整规格02为609/609，均无失败、错误或跳过、退出码0、28项输入前后SHA-256一致。目标03 UTC开始2026-12-08T10:37:31.252621+00:00、结束10:37:31.331280+00:00；完整规格02开始10:37:56.713593+00:00、结束10:37:58.119787+00:00。最终fixture `f3bc951b2a6c7e7cd9a5533779e853bfd454e99072c70cb2ed8434d6af107598`、测试 `e56eb9f9cd6e26aa9c2596b385741247122ef567fcec87d8c9620efc9b01c50a`、ADR-0023 `60babbed4904c896546c92bba59a4411123e786546f41a6b0e8107f859a145ef`。

审查在最终身份独立目标14/14通过，另以不导入测试oracle的脚本推导全部35个正向源历史、接受状态/停止/关闭/资格及逐事件版本，以及3个矛盾负例的零普通变更/风险交接，无差异。主代理接手本报告文字收尾时，独立核验下述5组metadata的输入前后相同及原始输出摘要，且完整规格02的28项输入与当前文件仍全部一致；计划、fixture、测试和ADR保持该最终运行身份。

每轮原始输出和metadata均使用唯一文件名，后续运行不覆盖早期证据；新evidence按Docker既有排除边界只写代码路径：

- `docs/test-reports/evidence/s3-step-service-linkage-target-01-20261208T103337442999Z.txt`，同前缀 `-metadata.json`。
- `docs/test-reports/evidence/s3-step-service-linkage-full-spec-01-20261208T103348257556Z.txt`，同前缀 `-metadata.json`。
- `docs/test-reports/evidence/s3-step-service-linkage-target-02-20261208T103652214115Z.txt`，同前缀 `-metadata.json`，为保留的真实静态失败。
- `docs/test-reports/evidence/s3-step-service-linkage-target-03-20261208T103731252621Z.txt`，同前缀 `-metadata.json`。
- `docs/test-reports/evidence/s3-step-service-linkage-full-spec-02-20261208T103756713593Z.txt`，同前缀 `-metadata.json`。

metadata记录精确命令、环境、UTC起止、退出码、输入前后及输出摘要。主代理后续整合复跑、M0、Poetry锁及差异检查单列记录；本报告不预报其结果。受保护源码未变时沿用本轮744/744单元基线，不无理由重复运行。
