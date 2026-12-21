# S3.16 persist_count_equals_source 受限纯层独立审查

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-WF-001/AC-WF-001-01、REQ-SEC-001/AC-SEC-001-02。最终局部结论：冻结契约及38个测试 oracle 独立 Review Ready，实际缺失行为 Red 已独立核验；后继实现逐读、86组独立行为断言、最小库存维护与完整规格身份复核均通过，无剩余局部审查阻断。本结论不表示业务批准、完整 verify/complete、服务或生产验收。

## Ready 与冻结身份

独立逐读 ADR-0029/0031/0032、现有 non_empty/persist_coverage 模块及 ADR-0007/DSL 计数规则，核对 [ADR-0033](../adr/0033-persist-count-content-assessment.md) SHA256 `46e812a208f3359b08df15c087bf7d451232c38a7b26e0e3a1d195ee7eceb8ba`，给出受限纯层契约 Ready。身份及核对范围见 [独立 Ready 证据](../test-reports/evidence/s3-persist-count-content-review-ready-2026-12-11.json)。主代理已单独冻结并授权测试编写；Ready 不等于用户业务批准。

固定 source 与 persist accepted_count 引用具有精确语法和长度；完整 source 元数据、全部 payload、occurrence 双射及 source 关系先行，只有合法 EMPTY_ROWS 可以按零继续。旧覆盖层前的适配先限制 dict/list 宽度与成员长度，再完成原生类型、字符串格式和全部原始 revision/epoch/count 整数位数校验，避免未防护的宽封装、恶意键或无界算术进入旧层。随后重算原始 receipt 计数分解、实际给定成员覆盖及原 output 一致性，再核对固定 p、同 source 和完整 occurrence 集。

不接受预计算 passed/trusted/decision；不能以源与输出总数相等替代逐成员覆盖或跳过尾部内容。合法空源可通过 count，但不使独立 non_empty 通过。最终数值相等由先前集合与覆盖不变量蕴含，部分旧覆盖错误码及最终 COUNT_MISMATCH 没有合规可达反例，不编造覆盖。返回只含冻结标量和固定错误码，不保留内容、不回显部分计数、不执行未知对象/元类 hook。

## 证据与待核验

已独立捕获七个旧源码保护 guard、两份当前 successor、全部非缓存 src 和 traceability 的原始文本及 SHA，供后续最小库存维护逐字比较，见 [独立基线](../test-reports/evidence/s3-persist-count-content-review-baseline-2026-12-11.json)。独立逐读38个行为方法与原生fixture构造，测试 oracle 不引用被测实现、旧helper或mock内部分支；测试SHA为 `851622356b7fa0cffcfa7e89300d4d52d8cfcc63b92e9a34c23238ca7a4b72d9`，见 [oracle核验](../test-reports/evidence/s3-persist-count-content-review-oracle-2026-12-11.json)。随后实际目标运行 exit1，38个预期 missing API 断言失败，0 errors；原始输出SHA、全源码清单、ADR/计划/测试前后身份一致，模块缺失，确认为有效缺失行为 Red，见 [Red证据核验](../test-reports/evidence/s3-persist-count-content-review-red-2026-12-11.json)。主代理据此授权唯一模块实现。Green及实现审查尚待，不将计划描述为已执行。

## 验收范围与未完成项

内容通过仅说明给定原生内存对象满足局部合同。调用层仍须独立取得完整不可变实际 source、原 R_p/receipt/output，核验实际摄取、登记/Origin关联、来源接纳、当前信任和认证归属，并在分配/反序列化前限制请求。标准实体/额外字段规则、来源根/分页证据、候选与见证原子绑定、HTTP/数据库并发/崩溃/撤销、完整 verify/complete/checkpoint、Agent/浏览器、商家 UAT、Docker 新构建及生产验收继续 planned/not_run；完整42条 AC/trace 不升级，业务 UAT 仍需受权业务负责人。

## 后继独立实现审查（2026-12-11）

接续审查重算 ADR、计划和冻结测试的 SHA，分别仍为 `46e812a208f3359b08df15c087bf7d451232c38a7b26e0e3a1d195ee7eceb8ba`、`bd87611b369f6faf2af5183f45701e6d432a6140b66ec706a5eecfc64318d440`、`851622356b7fa0cffcfa7e89300d4d52d8cfcc63b92e9a34c23238ca7a4b72d9`。重新逐读 ADR-0033、既有 non_empty/persist_coverage 与全部38项测试 oracle 后，未发现冻结合同冲突。旧 Ready 和缺模块 Red 证据保留，上述历史“尚待实现”仅描述其当时状态。

逐读新增 `persist_count.py`，核对六阶段实现：严格原生类型与长度先于键遍历/正则；全部固定封装先于成员预算；成员预算先于字段扫描；全部原始整数符号和幅值限制先于覆盖算术；source 完整检查只豁免合法 EMPTY_ROWS；原 receipt/output 不由适配器重造；覆盖先于固定 p/source/成员绑定；拒绝只返回脱敏冻结标量。原有两个模块和包根导出均未改，无新增 I/O、回调、来源/授权事实或业务执行行为。

审查独立编写[断言脚本](../test-reports/evidence/s3-persist-count-content-cont-review-probe-2026-12-11.py)，未导入既有测试 helper、规格模型或内部预计算裁决，全部输入及期望自行构造。UTC 2026-12-11T05:58:50.807564+00:00 至 05:58:50.867302+00:00 实际运行 exit0，86组断言通过：0–8 occurrence 的单/多 receipt 分区与重排、全 unchanged、所有 count 元数据槽及预算上的恶意对象、三种封装恶意键、成员预算与异常键优先级、尾 receipt 宽度、原始整数恰边界/超界、合法零、原输出优先、完整 source 尾部检查和同数量异成员。各组同时检查精确冻结输出形状；毒对象调用计数为零。运行前后完整非缓存源码、冻结 ADR/测试和脚本 SHA 一致，见[原始输出](../test-reports/evidence/s3-persist-count-content-cont-review-probe-2026-12-11.raw.txt)及[运行元数据](../test-reports/evidence/s3-persist-count-content-cont-review-probe-2026-12-11.metadata.json)。

当前局部实现无审查阻断；最终库存维护差异与全回归结论见下节。86组有限断言不构成穷举证明，不扩大上述验收范围。

## 最终库存与回归身份复核

审查以原25项基线为准独立归一化每一处实际文本差异，并未运行主代理的写入脚本。四个直接 guard 仅新增该模块路径/SHA、安全事件计数18→19，以及赋值重建带来的等号后单空格删除；两处间接 guard 仅切换 successor 路径，budget 计数52→53。确认原有断言、oracle 和业务行为未改。两份新 successor 仅追加新模块的保护/精确源码路径，更新已改变 guard 的必要传递摘要和新维护说明；全部39及53项保护摘要逐份匹配。其余19项原基线（含全部旧源码、确认 guard、trace 和两份旧 successor）逐字及 SHA 不变，唯一新增非缓存源码是 `persist_count.py`，SHA 为 `1ccb924010934464839103a448e61a58e55812c429d017484fdd825f743a912e`。见[独立库存审计脚本](../test-reports/evidence/s3-persist-count-content-cont-review-inventory-2026-12-11.py)及[结果](../test-reports/evidence/s3-persist-count-content-cont-review-inventory-2026-12-11.json)。

主代理首次维护因误假定 handoff 存在固定数量断言而退出1，部分直接 guard 与新 handoff 清单已写；后继限定预期文本核验后完成。该准备错误单列于维护记录。审查第一次精确归一化亦因上述赋值空格删除而拒绝，随后仅允许这一非语义空格差异后通过；两者均不称缺失业务行为 Red。首次733项规格的6项源码清单失败保留，未覆盖历史 evidence 或放宽精确集合。

读取独立测试最终 metadata 与原始输出，重算 raw SHA、60项冻结输入 SHA 及前后身份全部一致，确认最终完整规格733/733、exit0。目标38/38与单元836/836沿用本轮独立初回归，期间业务/单元输入未变；审查自行执行的86组断言另行记录，不将读取测试结果描述为审查重跑全套。最终身份复核见[证据](../test-reports/evidence/s3-persist-count-content-cont-review-final-test-verification-2026-12-11.json)。局部实现、测试及最小库存维护无剩余审查阻断，完整42条 AC/trace、服务和生产验收状态不变。
