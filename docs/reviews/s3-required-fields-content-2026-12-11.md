# S3.17 required_fields 给定内容纯层独立审查

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-DATA-001、REQ-WF-001、REQ-SEC-001。当前结论：冻结合同、37项实际缺模块Red、限定新增实现、独立Green及风险审查已完成，本地纯层无剩余审查阻断。本结论不表示业务批准、完整实体/verify/complete、来源/授权、服务或生产验收。

## 契约身份与 Ready

独立重读 [ADR-0034](../adr/0034-required-fields-content-assessment.md)、ADR-0005/0006/0007/0031/0032/0033、订单/商品/共享领域模块、DSL字段集合及旧合成字段政策。当前 ADR SHA-256 为 `fda168ced820b0ee519981d3a5f3100dd6b2bd2d7b3d9e4fc29de126f8c58d76`；按该精确身份给出 Review Ready，见[独立就绪证据](../test-reports/evidence/s3-required-fields-content-review-ready-2026-12-11.json)。仅声明标准业务字段的内容能力，不把纯层结果接为服务执行资格；主代理另行记录冻结及测试授权，真实缺失行为 Red 和主代理实现授权前不得写 src。

预审发现草案实体用 orders/products，与已有固定 DSL/source policy 的 order/product 不一致；该项在冻结前修为精确 `order/order_canonical_utc_v1`、`product/product_canonical_utc_v1`，目前没有遗留命名阻断。时间数字也已明确为ASCII，避免 Unicode 数字被有界数字解析意外接纳。上述修订发生在 Ready 前，不作实现失败或业务 Red。

## 规则与风险边界

订单9项、商品7项业务字段与 ADR-0007 既有完整集合一致。所有标准业务值须存在且符合对应实体版本；None不被统一当作空值，也不将旧S3.14合成 nullable 规则提升为真实实体规则。原始 provenance.page 允许None只是元数据传递事实：本切片全树扫描可以读取它，但显式声明page、tenant/account/provenance或其他extra时没有可用逐值政策，须 FIELD_POLICY_UNAVAILABLE。未声明extra只完成通用内容形状及资源扫描，不声称其来源、实体或权限政策已验证。空源同样检查版本、实体和声明字段政策，不能以无行绕过能力不足。

金额6..21字符、16位整数与恰4位小数是给定领域 `to_dict()` 规范串的本地适配形状，非全部normalize输入语法。标准UTC秒/非零六位微秒和来源raw1..6位小数的语法、真实公历和匹配关系足够表达独立 oracle；raw完整offset最大32字符准确。合法非Z offset与其他非空时区统一标为当前政策能力不可用，不判为业务非法、不推导IANA真实性、不解决既有offset/IANA一致性未决。格式/日历非法先按字段错误，合法但不支持的offset再按能力错误；不处理不可达的UTC换算溢出。该能力收窄不引入ZoneInfo、时区文件读取或平台词典。

完整source扫描先于未知版本/extra政策，继承五项显式预算、深树迭代、环/别名计费、全部payload及occurrence/source关系。语义阶段只读取已确认原生dict与原生str；精确type身份判断和键类型核验先于查找、哈希、集合及正则，不允许未知对象或元类hook。每行先完整检查缺键，再按固定业务字段顺序检查全部值；全行值阶段完成后再检查时间对一致性，所以后行值错误优先于前行关系不一致。合法空集通过字段核对与独立non_empty拒绝空集分别成立，未产生无来源的成功候选。

## 保护基线与后续验证

已在实现前独立捕获7份guard、2份当前S3.16 successor、16份全部非缓存源码及trace，共26项原始文本/SHA，见[基线](../test-reports/evidence/s3-required-fields-content-review-baseline-2026-12-11.json)，SHA为 `bce266906ce8f9790753fe2bd8a533cde3c5e3c3ead0679aa1df9961a5389808`。Ready时26项仍逐字SHA一致，目标模块不存在，未修改旧src/tests/docs或历史证据。后续若新增源码触发精确库存失败，应保留原始失败后受控维护，不改变旧oracle或旧manifest；审查再独立核对差异。

待测范围包括实体/版本错配、空源政策门禁、全量9/7字段、未声明extra完整扫描、全部预算/首错、None/严格原生类型、金额与日期边界、raw/标准一致性、恶意对象/键/元类无hook、冻结脱敏输出及输入不变。必须先实际运行因缺模块/API造成的有效Red，再限定新增唯一模块并独立Green/回归/实现Review。来源根、受权原件适配、IANA/offset与额外字段能力、元数据归属政策、来源接纳/当前信任、见证/事件原子绑定、HTTP/数据库/Agent/浏览器、商家UAT与生产验收保持后续门禁；完整42条AC/trace继续planned/not_run。

## 冻结行为 oracle 核验

主代理Ready后，独立逐读 `tests/unit/test_required_fields_content.py` 全部37个行为方法。测试SHA为 `ac6093619a29f52a13cdcb66be0a0d0ad7a09bb04a11376373c03af299190fe6`，ADR/最终计划仍匹配冻结身份；实际37项缺模块Red当时尚未运行。fixture为自行构造的原生快照，不调用normalize、旧合成政策模型或被测函数计算期望，不mock内部裁决。必需参数、精确实体/版本、全行业务值/时间对阶段、空源政策、None/extra、冻结输出与恶意对象hook断言均与合同相符，允许据此执行真实Red。见[oracle证据](../test-reports/evidence/s3-required-fields-content-review-oracle-2026-12-11.json)。

独立核算资源边界：ADR-0032的node/text预算只计value payload，不计snapshot、member_ids、row封装或occurrence元数据。订单根dict为1节点，9个业务键及9个字符串值共18，基础19；追加x:list[None,3]新增键、list、None、int共4，阈值23；追加a/b两个共享{'n':None}每次新增外键、dict、内键、None共4，累计27，别名按每次出现计费。payload根深度0、x键与list深度1、list子项深度2，故depth=2通过、1拒绝。text仅原生payload键和值长度之和，跨行累计；合法空源所有五预算0仍须政策门禁。没有把封装元数据误计入既有预算，也不修改旧ADR。

## 实际缺失行为 Red 独立核验

独立读取[测试Red metadata](../test-reports/evidence/s3-required-fields-content-test-red-2026-12-11.metadata.json)及[原始输出](../test-reports/evidence/s3-required-fields-content-test-red-2026-12-11-target.txt)，重算输出SHA并逐项核验37个missing API断言。目标运行UTC 2026-12-11T08:16:59.069965+00:00至08:16:59.122932+00:00，exit1，37项测试/37项失败/0 errors；全部为find_spec返回None后的明确缺行为断言，不是导入、语法、工具或依赖失败。原始输出SHA为 `cd309ee37f330edcd484c0c2a54beba1d24c929d6cb40704f33dea02f0c6df16`。

Ready文件摘要匹配；59项冻结ADR/计划/测试、源码/测试/trace/静态检查器输入前后SHA一致，审查读回当前也一致；全部16项非缓存源码集合前后及当前一致，目标模块在Red前和核验时均缺失。确认有效缺失行为Red，见[独立核验](../test-reports/evidence/s3-required-fields-content-review-red-2026-12-11.json)。可交主代理决定限定新增唯一模块的实现授权；本审查不代替该授权，也尚未声称Green。


## 限定实现与独立代码审查

本轮接续首先只读核对59项冻结Red输入、37个明确缺API断言及原始输出SHA；核对时目标模块尚不存在。稍后保存的[续核记录](../test-reports/evidence/s3-required-fields-content-review-continuation-gate-2026-12-11.json)在实现交接后生成，故其中module_absent为false，不把该稍后观察冒充实现前事实；实现前只读结果已交主代理。主代理完成限定授权后，仅新增 `src/shadow_rpa/execution/required_fields.py`，SHA-256 `1688e95139e44277fa7df0d7cef75b625ff819ae49a6c730eb4f833a8b935929`。

逐读该模块及复用的ADR-0032扫描路径：九项必需关键字无默认；预算、引用、实体、版本及全部字段列表语法先核验，原生类型身份判断不触发未知元类；set/policy lookup只接收已验证原生字符串。全source按原五预算直接调用既有完整扫描，只豁免合法空源EMPTY_ROWS。声明额外字段先于集合不全；每行全部缺键先于该行值，固定业务顺序独立于声明顺序；全行值通过后才比较时间对，不把前行关系错误提前到后行字段错误之前。

金额以有界ASCII正则核对，不转换Decimal或输入对象。标准/原始时间先原生类型、长度和ASCII完整语法，再用有界分量构造纯Gregorian值；未查询时区、未做offset换算，合法非Z offset返回能力不可用，非法日历或offset语法仍按值非法处理。原始Z微秒右补0与规范串同一时点比较，未新增created≤updated约束。UTC之外非空时区为能力不可用；未声明元数据仅做通用扫描，未虚构来源、tenant/account权限或完整实体鉴权。输出冻结slots只含不可变标量，不持有输入；纯层没有I/O、执行授权或服务事务。

独立按ADR直接编写[风险探针](../test-reports/evidence/s3-required-fields-content-review-probe-2026-12-11.py)，未导入行为测试fixture、normalize、旧规格oracle或mock内部结果。覆盖订单/商品全部字段缺失及None/空/原生错误类型、16种合法金额整数宽度和非法ASCII/精度、真实Gregorian日期/极值年/微秒1..6位、offset/时区能力、完整尾payload及阶段双错、2500层深树、环、恶意元类/参数/键/值无hook、冻结脱敏输出。214组独立内容断言全部通过，命令exit0，执行前后模块/ADR/冻结行为测试/探针SHA一致，见[原始结果](../test-reports/evidence/s3-required-fields-content-review-implementation-2026-12-11-probe.txt)与[metadata](../test-reports/evidence/s3-required-fields-content-review-implementation-2026-12-11.metadata.json)。

## 库存维护与最终证据核对

独立读回首次Green原始规格输出，733项中6项精确源码集合守卫失败保留；这类库存维护失败不称业务Red。主代理最小维护后独立逐字/AST核对，四份内嵌PROTECTED_INPUTS只增加目标模块摘要，除safety守卫计数19→20外正文还原后完全等于实现前字节；handoff/budget两守卫仅转指新的successor清单，budget计数53→54。两份新清单分别只新增目标源码、exact source路径及必要的一/两项传递guard摘要；其余旧字段原值不变，旧清单仍逐字保留。

[独立库存审查器](../test-reports/evidence/s3-required-fields-content-review-inventory-2026-12-11.py)真实执行exit0，确认原16项非缓存源码、trace、终结确认guard及全部冻结行为测试不变；唯一新增源码使集合为17项，59项Red输入仅6项授权库存guard有差异。结果见[审查raw](../test-reports/evidence/s3-required-fields-content-review-inventory-2026-12-11.txt)及[metadata](../test-reports/evidence/s3-required-fields-content-review-inventory-2026-12-11.metadata.json)。没有改旧业务oracle、合同、wire、历史manifest或trace来消除失败。

独立读回测试职责的[最终metadata](../test-reports/evidence/s3-required-fields-content-test-final-2026-12-11.metadata.json)，三个原始输出SHA均重算匹配，执行输入前后稳定：目标37/37、全单元873/873、完整规格733/733，全部exit0。当前本地纯层审查通过；完整AC/trace仍42条planned/not_run，真实来源根/标准原件取得与受权适配、offset/IANA和extra政策、完整实体元数据/认证归属、当前信任、唯一见证/事件原子提交、HTTP/数据库并发/崩溃/撤销、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建和生产验收均未据此升级。
