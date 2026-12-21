# S3.24 共享预算与可中断微步纯解析独立测试记录

日期：2026-12-12。REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。范围仅给定bytes的纯解析前置层；[计划](../test-plans/s3-synthetic-row-shared-v1.md)。精确接口经开发/独审收口及主代理局部Ready冻结后，测试已编写35项新行为并实际观察缺API Red；主代理核验后授权唯一源码改造，独立目标35/35、公开兼容38/38、全单元974/974通过，规格首次6项旧源码身份失败保留，主代理最小维护后独立741/741通过；实现独审结论另记。测试角色未更改源码、旧测试、spec保护或依赖。

后续按独立Ready→冻结真实oracle→实际缺API/行为Red→主代理限定源码授权→独立Green/Review顺序留证。最终方案为stop_before_step可中断前置核心，无真实/manual时钟或deadline脚本；完整ADR-0040 RT17/18时间、reader/runtime、42条AC/trace、来源/事务、业务UAT及生产验收不升级。

## 局部Ready与实际Red

主代理及独审冻结ADR-0041 SHA-256 a3d483047568818ebfcd6b53c81be9689525fd73146ca26eb550ef09e28291d5、计划61f2e92bcd8c3aa85b87947a9ffa514e0f62759cd6d87d3c474f43cd00d16716后，才新增tests/unit/test_synthetic_row_shared.py，SHA-256 6ef274f0202734ee9fa0a57343a8f1ef5abe164992f3b18f9d188bf8553b3ebe。接替独审逐读35项oracle，节点/文本/metadata54/long10055/surrogate8hex56codepoint/number123 scan4 digit3/freeze5、1003、1503手算一致，无测试侧阻断。framing测试方法名含bad_tail，但实际仅合法raw末byte之前cutoff；不把名字当已执行坏尾字节新增场景。

UTC2026-12-12T08:37:46.918843+00:00至08:37:47.008389+00:00，实际命令.venv/bin/python -B -m unittest discover -s tests/unit -p test_synthetic_row_shared.py -v，exit1，35 tests/35 assertion failures/0 errors。每项模块正常导入，明确断言缺ADR41私有_RowLedger API；不是ImportError/SyntaxError/依赖或工具故障。执行时源码仍为旧bb53df3f13a8bb617b342378d5709ba035913100071e3cfa56ed9efdc96effbe。9项输入前后身份完全一致，旧38项测试52dddc4cdb162f273f7279a4e940cc114461c04fa1ab863e78664f914c67e566不变。

原始失败保存在[Red raw](evidence/s3-synthetic-row-shared-testing-red-01-2026-12-12.txt)，SHA-256 f95ae88c3a5a7ab52a758a9a7586b186b5dd4f253e8fe004b798449bc859dede；[metadata](evidence/s3-synthetic-row-shared-testing-red-01-2026-12-12.json)含精确command/UTC/exit、9输入前后身份与runner身份，采用新建模式不覆盖。此前一次工具patch字符串转义造成apply_patch拒绝、未写文件，不是业务Red；修正工具输入后才冻结有效测试并执行上述真实Red。此后主代理核验有效Red才限定授权唯一源码，实现及独立Green如下。

## 首实现独立Green与首次规格失败

主代理核验有效Red及保护输入后，开发仅改synthetic_row.py；首实现SHA-256 97796a14d6537b71d744b5a2cba226d3b239dd824e5a69ecc99eaaf815335d7a。开发只做静态自读后交测试，测试于UTC08:43:32.811197至08:43:34.915548独立并行运行四项，所有ADR/计划/35项新测试/38项旧测试及必要源码配置共9输入在各执行窗口前后一致：

| 实际命令（均以前缀.venv/bin/python -B -m unittest） | 结果 | 原始证据 |
| --- | --- | --- |
| discover -s tests/unit -p test_synthetic_row_shared.py -v | exit0，35/35 | [target raw](evidence/s3-synthetic-row-shared-testing-green-target-01-2026-12-12.txt)及同名json |
| discover -s tests/unit -p test_synthetic_row.py -v | exit0，38/38 | [public raw](evidence/s3-synthetic-row-shared-testing-green-public-01-2026-12-12.txt)及同名json |
| discover -s tests/unit -v | exit0，974/974 | [unit raw](evidence/s3-synthetic-row-shared-testing-green-unit-01-2026-12-12.txt)及同名json |
| discover -s tests/spec -v | exit1，741执行、6 failures、0 errors | [spec raw](evidence/s3-synthetic-row-shared-testing-green-spec-01-2026-12-12.txt)及同名json |

六处旧guard分别属于attempt_receipt_budget、durable_rejection_handoff、rejected_batch_stop、safety_incident、step_service_linkage、terminal_attempt_cleanup；均断言源身份bb53，而限定授权改造为97796。不改旧断言、不刷新历史manifest、不重写失败raw，已交主代理最小维护。spec raw SHA-256 0d0544871621a6bf8dda91e70f677f33ea53fff126eab2336d59ab5cc4fba3fc。四份json分别保存精确UTC/command/exit/raw SHA及前后9输入；其中named_test_count=35表示冻结新行为方法数量，并非public/unit/spec实际执行数，执行数以上表和原始unittest输出为准。

35项实际通过的是共享预算、失败终止与step中断行为，不是真实/manual时钟deadline；UTF8/float/tuple仅有界原子前后微步，中间不可抢占。成功copy不消费旧checkpoint，不声称其有截止。完整runtime、reader、发布/恢复、权限/trust、真实来源与服务事务、商家UAT及生产验收均未执行。

## 最终独立规格复验

主代理仅维护六处guard的授权源码身份及必要successor指向，保留旧manifest原字节与首次失败，并提供逆构回基线证据。测试未维护这些文件。UTC2026-12-12T08:45:19.855490+00:00至08:45:21.944311+00:00，独立重新执行.venv/bin/python -B -m unittest discover -s tests/spec -v，exit0，741/741。未重复已稳定的新35/旧38/全单元。

最终[spec raw](evidence/s3-synthetic-row-shared-testing-green-spec-02-2026-12-12.txt) SHA-256 22a17854930be833b6956b2a5e7218e0aac0a7678f1590357e53b8ce0e9fd5ff；[metadata](evidence/s3-synthetic-row-shared-testing-green-spec-02-2026-12-12.json)保存精确命令/UTC/exit与9输入前后稳定身份。源码仍97796，ADR a3d483、计划61f2、新测试6ef274和旧38的52dddc保持冻结。此局部纯层通过不升级真实时间/文件源/服务事务/完整AC及生产验收，实现独审与主代理最终静态整合分别记录。

## 宽容器冻结微修后独立续测

2026-12-12接替测试职责重新读回AGENTS、冻结ADR/计划及既有报告，核对ADR a3d483、计划61f2、新35项测试6ef274与旧38项测试52dddc摘要一致；实际Red metadata及原始输出的f95ae8摘要读回相符，exit1、35项明确assertion failures成立。此前一次工具调用字符串转义被执行器拒绝、未运行命令或写文件，不计测试Red。

当前源码SHA-256 dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae；独审发现的重复宽扫描微修后，测试职责于UTC2026-12-12T09:17:25.572841+00:00至09:17:27.821361+00:00独立并行复跑四项。仍使用原runner，suffix为continuation01，所有新证据以独占创建模式保存、不覆盖首实现或失败；每项9输入在执行窗口前后一致。

| 实际命令（均以前缀.venv/bin/python -B -m unittest） | 结果 | 原始输出与同名metadata |
| --- | --- | --- |
| discover -s tests/unit -p test_synthetic_row_shared.py -v | exit0，35/35 | [target continuation01](evidence/s3-synthetic-row-shared-testing-green-target-continuation01-2026-12-12.txt) |
| discover -s tests/unit -p test_synthetic_row.py -v | exit0，38/38 | [public continuation01](evidence/s3-synthetic-row-shared-testing-green-public-continuation01-2026-12-12.txt) |
| discover -s tests/unit -v | exit0，974/974 | [unit continuation01](evidence/s3-synthetic-row-shared-testing-green-unit-continuation01-2026-12-12.txt) |
| discover -s tests/spec -v | exit1，741执行、6 failures、0 errors | [spec continuation01](evidence/s3-synthetic-row-shared-testing-green-spec-continuation01-2026-12-12.txt) |

六处spec失败均为原保护guard期望首实现97796、当前获授权微修为dd990；分属attempt_receipt_budget、durable_rejection_handoff、rejected_batch_stop、safety_incident、step_service_linkage、terminal_attempt_cleanup。首次微修后规格失败raw SHA-256 fc11cb595b652d682c27e8f4e372f2ba42fd272a8c6dedde5687b07897ed71f2已保留并交主代理维护，测试未改guard、源码、冻结测试/计划/ADR或依赖。新35/旧38/单元Green绑定dd990，不替代独审逐读资源义务，也不升级真实时间/完整reader、42条AC/trace、业务UAT或生产验收。维护后规格复验另记。

主代理完成六guard及两份v2 successor的必要身份维护后，测试于UTC2026-12-12T09:19:50.122690+00:00至09:19:52.230949+00:00仅独立重跑.venv/bin/python -B -m unittest discover -s tests/spec -v，exit0、741/741、0 failures/errors。新35/旧38/全单元未因仅guard维护而重复；源码仍dd990，冻结ADR/计划/新旧测试摘要保持，9项输入前后完全一致。最终[spec continuation02 raw](evidence/s3-synthetic-row-shared-testing-green-spec-continuation02-2026-12-12.txt) SHA-256 5ee1b455009e2ba2cc0f617b3b836d1c4bf7fa8849c67b2ca9af8a3ff779e75a；[metadata](evidence/s3-synthetic-row-shared-testing-green-spec-continuation02-2026-12-12.json)保存命令、UTC、exit及前后身份。测试职责只追加本报告及独占新证据，保留历史与本轮首次失败；最终实现审查和主代理整合检查分别记录。完整reader/runtime、真实时间、真实来源/事务、42条AC/trace、业务UAT及生产验收状态不升级。
