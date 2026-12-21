# S3.19 给定原生快照对应独立测试记录

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。依据 [ADR-0036](../adr/0036-native-content-correspondence.md) 与[计划](../test-plans/s3-native-correspondence-v1.md)。独立API/oracle已Ready，主代理冻结合同、授权28项行为测试，在真实缺模块Red核验后授权唯一模块实现。目标28项与全单元901项Green；完整规格首次6项源码库存失败、维护后1项清单数量失败均原样保留，最小维护后的最终完整规格741项Green。给定值通过不证明权威原件、读取完整性、适配受权、来源接纳或服务事务，完整42条AC/trace及生产验收不升级。

## 规范与Ready

主代理[Ready](evidence/s3-native-correspondence-ready-2026-12-11.json)冻结ADR SHA-256 64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5、计划 SHA-256 7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048。精确API、完整原件先于适配验证、两侧独立原预算、member序列及rows occurrence序列阶段、payload精确type/值/顺序/signedzero与统一CONTENT_MISMATCH均已独立核对。前缀只加于旧non_empty非EMPTY_ROWS拒绝；合法空空允许通过，但不使non_empty通过。

冻结前主代理把payload四类差异码归一为CONTENT_MISMATCH，计划在Ready前同步，不保留可见类别oracle。首次测试Ready身份采集碰到ADR正在修订，旧SHA断言退出，未写Ready证据也未写/跑行为测试；后继当前身份重核见[测试Ready](evidence/s3-native-correspondence-test-ready-2026-12-11.json)。这属于准备身份问题，不称行为Red。

## 独立行为oracle

Ready后仅新增tests/unit/test_native_correspondence.py，28个命名方法，SHA-256 9ecaa4d48e24d6ef9b44f4159a877e175f7dab2d38c278d91b62af0950ce84a6。自行构造完整原生快照，直接写阶段/code/对应期望，不调用S3.18模型或被测函数产出预期，不mock内部决定。预算独立手算：{'x':[None,3]}每侧5节点/1文本/depth2/bit2，两行10/2；别名{'a':shared,'b':shared}且shared={'n':None}每侧9节点/4文本/depth2。深1500子树迭代创建/改尾，不deepcopy深树或使用测试自身递归比较。

覆盖完整原件/适配前缀与双错优先、两侧各自恰限/累计/超1、宽容器下界、深树/环/别名逐出现、成员/occurrence独立序列、封装键序豁免、payload所有原生标量/键序/list/尾行/未知字段/元数据、Unicode/孤立surrogate、bool/int/float和signedzero、恶意对象/键/元类无hook，以及冻结脱敏输出/输入不变/无活引用。相同对象两侧仍不得跳过完整验证。

## 实际执行

原review会话达到轮数上限，主代理安排独立接替审查review_s319，期间未运行Red。接替逐读28方法/冻结合同并确认无oracle阻断，见[oracle接替证据](evidence/s3-native-correspondence-review-oracle-successor-2026-12-11.json)。

使用既有.venv/bin/python -B与[采集器](evidence/s3-native-correspondence-test-runner-2026-12-11.py) red真实执行：UTC 2026-12-11T10:22:19.110837+00:00至2026-12-11T10:22:19.171824+00:00，目标子进程exit1，28项测试/28 failures/0 errors。全部为find_spec返回None后明确missing ADR36 API断言，不是导入、工具、依赖或装配失败。采集器exit0仅表示原始失败捕获、失败性质及输入稳定性检查完成，不是行为通过。

[Red raw](evidence/s3-native-correspondence-test-red-2026-12-11-target.txt)原样保存，SHA-256 51f6a99a944eed1f2076e77ba0e3e8b81174b623adf5d70f51b339d5b9e14ebe；[Red metadata](evidence/s3-native-correspondence-test-red-2026-12-11.metadata.json)记录精确UTC/命令/exit、Ready摘要及67项冻结输入/源码/测试/wire/依赖/trace执行前后identity，全一致。测试侧独立读回当前输入及raw摘要一致，目标模块在执行前及读回时仍缺失；有效Red交主代理与独立审查核验后才授权限定实现，不自行跨越实现门禁。

## 首次 Green 与库存回归

旧测试会话达到轮数上限后，主代理安排testing_s319接替。先读原报告/采集器并检查无现存Green输出，接续既有冻结测试，不重做Ready/Red。未修改ADR、计划、行为测试或实现，使用同一既有.venv与[原采集器](evidence/s3-native-correspondence-test-runner-2026-12-11.py) green。UTC 2026-12-11T10:25:12.980266+00:00至10:25:15.618159+00:00，目标28项exit0、全单元901项exit0、完整规格741项exit1（6 failures/0 errors）。

[目标raw](evidence/s3-native-correspondence-test-green-2026-12-11-target.txt)、[全单元raw](evidence/s3-native-correspondence-test-green-2026-12-11-unit.txt)、[首次规格raw](evidence/s3-native-correspondence-test-green-2026-12-11-spec.txt)与[Green metadata](evidence/s3-native-correspondence-test-green-2026-12-11.metadata.json)保留精确命令/UTC/exit/raw SHA与68项输入前后身份。metadata SHA-256 5c22fde59c7cb3de8b12dd98be4db05ab0489098524814b00d652533b76234fb；目标raw 6854c37a1c564e4f781a938d44b23123795193f74a7d1d65b28e973e1b0a11b5，全单元raw 249dc72c96c72036be1d138795e33fc4cb3f3d1637a84d5a7f8e4fd118a2690e，首次规格raw 4442d059973a8dd52bd8f3383e8dceb037cbfa2233b3d77be02e4a21ed2e1393。独立读回全部摘要及当前身份一致，模块SHA-256 31e2d03ce12103b33e4792d116db7b1897eec74986a4e6147fd210050ef5e179，冻结三输入SHA不变。

首次6失败全部为精确src集合新增native_correspondence.py（attempt_receipt_budget、durable_rejection_handoff、rejected_batch_stop、safety_incident、step_service_linkage、terminal_attempt_cleanup），不是行为失败。测试侧保存原始失败并交主代理，未修改历史清单、guard或实现。主代理维护六guard、两个successor与必要传递SHA后授权仅完整spec与身份复验。

[复验采集器](evidence/s3-native-correspondence-test-final-spec-2026-12-11.py)仅跑全spec，事先核对Red/Green raw摘要、冻结三SHA、实现SHA、六guard维护前后身份与旧manifest摘要，未重复目标/全单元。第一次复验741项仍1failure/0errors：safety_incident清单实际21项但固定len断言仍20；[raw](evidence/s3-native-correspondence-test-final-spec-2026-12-11-spec.txt)与[metadata](evidence/s3-native-correspondence-test-final-spec-2026-12-11.metadata.json)均保留。采集器最后因子进程非0而exit1，不称最终Green；执行前后所有受保护输入保持一致。已交主代理补齐必要数量断言。

该数量失败属于主代理首次库存维护遗漏，非业务Red。主代理仅修20→21并追加[数量维护审计](evidence/s3-native-correspondence-inventory-cardinality-followup-2026-12-11.json)，不覆盖前次失败；测试侧[第二次复验采集器](evidence/s3-native-correspondence-test-final-spec-2-2026-12-11.py)核对相对上次仅该guard的审计SHA变化，再只跑完整spec。UTC 2026-12-11T10:28:15.677789+00:00至10:28:17.780863+00:00，741项通过、exit0。[最终raw](evidence/s3-native-correspondence-test-final-spec-2-2026-12-11-spec.txt) SHA-256 a67ed43ae1b34db453f44c679230f923ca55118ecc301f719bb8fbe24bb775f4；[最终metadata](evidence/s3-native-correspondence-test-final-spec-2-2026-12-11.metadata.json) SHA-256 a8e0d91019c74b4220b80b5ed19f6228703e7a9f019f63adb6b480a8a4d114da。84项输入前后身份一致，运行后独立逐项读回及raw摘要仍一致。

最终未重复目标28项/全单元901项：两次库存维护均未改变任何src、冻结ADR/计划/行为测试或unit输入。三个冻结SHA与前述值完全一致，唯一模块始终为31e2d03ce12103b33e4792d116db7b1897eec74986a4e6147fd210050ef5e179。已执行的本层目标、全单元与最终规格支持局部给定原生值纯层结论；独立代码审查另由review_s319负责，测试Green不替代其结论、业务批准或生产验收。

## 未验收范围

真实原件/权威清单/分片及完整R_p读取、存储格式及受权无损适配、必要元数据归属政策、平台/分页来源、来源接纳/当前权限/证据信任、候选/唯一见证/事件原子绑定、HTTP/MySQL/真实并发/撤销/崩溃/outbox、完整verify/complete/checkpoint、Agent/浏览器、受权商家UAT、Docker新构建及生产验收继续planned/not_run，完整42条AC/trace不升级。
