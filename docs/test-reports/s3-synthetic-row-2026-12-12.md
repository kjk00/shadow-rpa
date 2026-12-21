# S3.22 有界 synthetic 单行解码独立测试记录

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；依据 [ADR-0039](../adr/0039-bounded-synthetic-row-decoding.md) 与[计划](../test-plans/s3-synthetic-row-v1.md)。已独立Ready、38项真实缺模块Red、限定实现及整数临时构造微修后，最终bb53实现目标38/38、全单元939/939和规格741/741通过。两次各6项源码库存/hash失败均原样保留并经主代理最小维护。尚非完整AC验收。完整42条AC/trace、文件来源、服务与生产验收不升级。

## Ready与独立oracle

主代理逐字SHA核对后冻结ADR SHA-256 6208613ab1f2d56794448695e729b03ea8d12db887e852330d90dea0c54fd112、计划 86ccc1dda25300b549cb7d9b38b1dc29b6dc0eb5468fddf0959f579c61c7863e，确认模块不存在，开发/测试/审查有限Ready通过后授权测试角色仅新增[行为测试](../../tests/unit/test_synthetic_row.py)。测试最终SHA-256 52dddc4cdb162f273f7279a4e940cc114461c04fa1ab863e78664f914c67e566；38个命名方法的AST计数与unittest发现数一致。

独审在执行前逐读测试，确认首错、预算与手写字节oracle无阻断。测试不调用被测函数生成预期；小树手算5nodes/1text/depth2/bits2，深1500数组手算1503nodes/depth1501/text1，5001位整数以手写词法及数学值10**5000构造独立期望，不依赖int(decimal_text)或改解释器限制。覆盖原生type/nohook、framing/UTF8、精确envelope/decoded重复键、数字词法/binary64/signed-zero/surrogate、键序/数组序、五显式预算/阶段、深树迭代、结果冻结脱敏/身份相等和独立copy。

准备期间工具文本的反斜杠转义曾导致两次证据采集命令自身语法检查退出；Python未开始运行测试，也未创建证据文件，不计行为Red。测试文件的编写期转义修正均在独审确认与正式执行之前；最终冻结测试如上述SHA，不能把准备错误冒称目标缺失行为。

## 实际Red

使用既有环境实际执行命令：.venv/bin/python -B -m unittest discover -s tests/unit -p test_synthetic_row.py -v。

UTC窗口2026-12-12T05:53:11.228708+00:00至05:53:11.301527+00:00；目标子进程exit1，38 tests / 38 failures / 0 errors。38次均为find_spec返回None后明确断言 REQ-DATA-002 missing ADR39 synthetic row API，不是ImportError、依赖、语法或工具失败。采集命令exit0只表示正确保存并核验实际失败，不是业务通过。

[Red原始输出](evidence/s3-synthetic-row-red-2026-12-12.txt) SHA-256 da0a0f2e6094e1fa6f41ddeefe80748fe9f7f7e6d9eac38dd7aae0742b44bc94；[Red metadata](evidence/s3-synthetic-row-red-2026-12-12.json) SHA-256 0022263bdd4a9b5d7bff82253071ca4d09b1f6220dc96e4b0721728c1bc20068。metadata保存精确命令/UTC/exit、原始摘要及64份源码/测试/冻结ADR和计划/依赖/trace输入前后SHA，执行期间一致；模块在正式运行前后均不存在。文件采用x模式新建，未覆盖历史证据。

有效Red交主代理及审查核验后，测试角色停在实现授权前；不写业务src、不自行改冻结ADR/计划/测试，不提前宣称Green。后续由主代理授权限定实现，再独立执行目标/全单元/规格与代码审查。

## 首次独立Green与源码库存失败

主代理及审查分别读回Red的原始输出/metadata/当前身份，确认有效缺失行为后授权开发仅新增synthetic_row.py。首次实现SHA-256 c52f4c5b6052cc54e7e5bff0195c98d41a7045aab5b7e57d8c2bb673107fd984；测试侧在开发未自行跑目标之前独立并行执行目标、全单元与完整规格。

| 精确命令 | 实际结果 | UTC窗口 |
| --- | --- | --- |
| .venv/bin/python -B -m unittest discover -s tests/unit -p test_synthetic_row.py -v | exit0，38 tests，OK | 06:08:31.951880–06:08:32.032008 |
| .venv/bin/python -B -m unittest discover -s tests/unit -v | exit0，939 tests，OK | 06:08:31.952244–06:08:32.503517 |
| .venv/bin/python -B -m unittest discover -s tests/spec -v | exit1，741 tests，6 failures / 0 errors | 06:08:31.953407–06:08:34.045519 |

日期均为2026-12-12 UTC。[目标raw](evidence/s3-synthetic-row-green-target-2026-12-12.txt) SHA-256 d7afc2020383535db79bd19914cdb925425c7629abccb4a5b166a910dc6b7090；[全单元raw](evidence/s3-synthetic-row-green-unit-2026-12-12.txt) f6d8855916e95e6ae98698e26e6a0e086786b2f3035cd93773ec5f3bcc0b3de9；[首次规格raw](evidence/s3-synthetic-row-green-spec-2026-12-12.txt) d75059bc4ff844fe6408e67cbee138ef908c867dbfa6a821e5fa940e2f79ad3e；[Green metadata](evidence/s3-synthetic-row-green-2026-12-12.json) 1f3cc0ca9f01f4c79afdadc1bf9195edb074b4c1a7767034ba18be47911d7243。65项源码/测试/冻结合同和计划/依赖/trace在检查前后一致，三项冻结SHA和唯一模块SHA均未变。

6项失败全部是精确源码集合未包含新增synthetic_row.py，分别位于attempt_receipt_budget、durable_rejection_handoff、rejected_batch_stop、safety_incident、step_service_linkage、terminal_attempt_cleanup旧guard；无本层行为失败。测试侧保存完整首次失败后交主代理受控维护，不改旧guard、历史证据、测试oracle或预算。完整规格在维护和最终复验前不能称通过。

## 最终独立规格复验

主代理随后仅维护上述六份源码库存guard及两份本轮successor manifest，保留历史manifest原字节。测试侧先读回首次Green三份raw摘要，并核对当前源码与冻结ADR/计划/行为测试四SHA不变；相对首次Green保护输入，恰有获授权的六guard发生变化，无其他旧源码/测试/依赖/trace变化。两份新successor列入本次身份采集；具体维护正确性及109项整合基线由主代理/审查独立核验。

2026-12-12 UTC 06:14:16.420304–06:14:18.520856，只执行 .venv/bin/python -B -m unittest discover -s tests/spec -v，exit0，741 tests / OK。[最终spec raw](evidence/s3-synthetic-row-final-2026-12-12.txt) SHA-256 e636b17411e937c19c4c97a9325dfdd6dde6a5b36d9adf845a7af38c640e9ac1；[最终metadata](evidence/s3-synthetic-row-final-2026-12-12.json) 752e72b2ad782442714998d92cb9c233a01f1f609bd035b31a7d4b93011be25a。67项输入在执行前后一致，metadata列明六guard首次Green/当前SHA和四份冻结输入。

未重复目标38项或全单元939项：最小维护未改变业务源码、冻结测试、其预算或单元输入；首次Green结果在该身份下仍适用。测试报告仅确认独立行为/回归结果，独立代码风险审查另记，M0静态/锁/全差异与整合保护基线由主代理执行。

## 整数临时构造微修与Green2

上述最终规格仅绑定首次c52f实现。开发自查与独审随后确认：整数逐digit表达式先乘10加ord再减48，会在中间值加入ASCII偏移，不能严格保证ADR的临时最多+4bit。主代理授权唯一源码拆出digit后再乘加；公开合同、冻结ADR/计划/38项测试和预算均不变，测试不把这种源码级资源义务伪称可由已有黑盒结果自动证明。首次Green/final证据全部保留。新源码SHA-256 bb53df3f13a8bb617b342378d5709ba035913100071e3cfa56ed9efdc96effbe。

2026-12-12 UTC 06:23:03.388894–06:23:05.420495，独立重新执行同样目标、全unit、完整spec三命令：目标38/38 exit0、全单元939/939 exit0；规格741项exit1，6failures/0errors，全部是旧guard仍期待c52f而当前bb53的源码hash不符，无本层行为失败。67项输入前后一致，三项冻结身份不变。

[Green2目标raw](evidence/s3-synthetic-row-green2-target-2026-12-12.txt) SHA-256 1e18d56e3bb9e035c0795c07e242688286e1ec03e6700796b08b5a8aee1a8538；[Green2单元raw](evidence/s3-synthetic-row-green2-unit-2026-12-12.txt) 84d972b538bf68007fcdd26352925c6242b51534b8591e4a8a58da55db137212；[Green2规格raw](evidence/s3-synthetic-row-green2-spec-2026-12-12.txt) 0c8b502882d0ed5235a63f0116ae7febcd4f885be9843be7f7f383156364fe82；[Green2 metadata](evidence/s3-synthetic-row-green2-2026-12-12.json) 3fa6c6bb1e399bcd2ba642f5cfd081fe2ea5690b3a23eee83972c14a85a5a76f。测试侧将原始失败交主代理最小维护，不自行改旧guard或覆盖历史successor。

主代理在保存Green2失败后，仅将四份guard的直接源码hash改为bb53，另两份handoff/budget guard改指新v2 successor manifest；v2仅调整当前源码、必要transitive SHA及本次integer refinement记录，旧manifest未覆盖。测试侧再次核对三份Green2 raw摘要、四份冻结输入及相对Green2恰有六份获授权guard变化，原successor原字节不变，两份新v2纳入输入集。

2026-12-12 UTC 06:26:42.875543–06:26:44.932645，仅执行相同完整spec命令，exit0，741 tests / OK。[Final2 spec raw](evidence/s3-synthetic-row-final2-2026-12-12.txt) SHA-256 b19c7dac2bdebbf381fd4302d36144f1eec3462e3b025be0c81aac72658291c9；[Final2 metadata](evidence/s3-synthetic-row-final2-2026-12-12.json) af9609acc15b9bcdf782b40e484f34a6c07fd941b9a9d2d4dcbd7167bda45d98。69项输入前后一致。最终结论明确绑定bb53df3f13a8bb617b342378d5709ba035913100071e3cfa56ed9efdc96effbe，未重复无变化的Green2目标/全unit；当前38项测试SHA与原Red完全一致。代码风险与资源构造证明由独审补充，主代理负责最终M0/锁/差异和整合基线。

## 未验收

本层只针对调用方给定bytes，无文件I/O、catalog/manifest、原件闭包、权限/trust、来源接纳、候选/见证、HTTP/MySQL/并发/崩溃、Agent/浏览器、商家UAT或生产验收。未安装依赖、创建提交、发布资源、改用户配置或访问恢复归档。
