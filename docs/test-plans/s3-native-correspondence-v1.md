# S3.19 给定原生快照无损对应独立测试计划

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；依据 [ADR-0036](../adr/0036-native-content-correspondence.md) 冻结候选，沿 ADR-0035 无损对应责任及 ADR-0032 完整给定内容边界。当前仅独立API/oracle计划，不编写或运行业务测试；主代理冻结Ready及明确授权Red后才写 tests/unit/test_native_correspondence.py。完整42条AC/trace、服务和生产验收保持planned/not_run。

## 独立oracle及能力边界

拟唯一API为 assess_native_correspondence(original, adapted, *, expected_source, row_budget, node_budget, text_budget, depth_budget, integer_bit_budget)，来自 shadow_rpa.execution.native_correspondence。结果冻结slots，只有passed/row_count/error_code；成功给完整原件行数，失败False/None/脱敏code，不带输入引用或路径/原值。两侧均为ADR-0032原生完整快照，非领域对象或存储编码。

参数结构先于原件；原件完整ADR-0032验证先于适配侧；两侧各自使用同样显式预算而非共享预算总和。仅结构完整EMPTY_ROWS可继续；空空对应可pass，但不使non_empty通过。两侧都完整通过后才比较member_ids精确顺序、rows occurrence精确顺序，最后全部payload逐节点精确原生type/值、dict键插入顺序、list顺序、finite float signed zero。snapshot及row封装键插入顺序不构成payload语义，允许调序。精确内部code以冻结ADR为唯一依据，Ready前独立审查其可达性及首错。

通过只说明给定原生值对应，不证明实际原件/manifest完整读取、SourceAdmission/平台分页、tenant/account/provenance已鉴权、适配实现有权、存储字节无损、候选/见证/执行资格。测试不调用S3.18合成模型造期望，不用被测函数生成oracle，不mock内部结果制造不可达code。

## 拟写行为覆盖

- 必需签名/无默认、原生五预算0/恰限/超1及bool/int子类拒绝；expected_source长度边界、尾LF/非法格式/恶意对象在读两侧前拒绝。
- 完整原件先于适配；两侧各自缺封装、非法source、成员/rows元数据、尾部未知值/键、NaN/Inf、重复或等量异成员均有明确前缀code；原件尾部预算或内容失败优先于适配封装错，两侧错误优先于member/row/payload差异。
- 两侧预算各自计费：相同单树恰限可通过，不把两侧相加；跨行累计、宽容器直接子节点下界先于坏尾部、别名每次出现重新计费、环拒绝；深度超过Python recursion限制的树可通过/精确深度拒绝，比较阶段也不得递归。
- member_ids集合相同但顺序不同；rows occurrence同身份集合调序；两者同时变化先member；相同值不同occurrence分别保留，不能按业务ID/hash折叠。
- True/1/1.0、-0.0/+0.0、正负有限float、原生None/str/int/float/bool/list/dict；dict同键值不同插入顺序、嵌套/list/多行/尾行/未知payload/元数据顺序及值变化；snapshot和row封装调序仍通过。
- 别名拓扑不同但逐出现值/类型/顺序相同可对应；不能只比较对象身份，也不能同一对象直接绕过两侧完整验证。
- 预算、source、snapshot/row封装、member列表、payload键/值中的恶意对象/子类/元类不得执行len/iter/hash/eq/repr/bool/转换；拒生成器/Mapping/Decimal/datetime等未支持对象。严格未知type判断用身份，避免元类eq/hash。
- 结果冻结slots/标量脱敏；成功失败都不修改输入，不保留引用，调用后修改输入不改旧结果；深树不通过deepcopy/递归等方式写oracle。

计划使用适量命名unittest方法及表驱动边界子例，测试直接构造完整原生快照与手写期望，覆盖业务可观察关系和错误优先，不镜像内部遍历实现。

## Ready、真实Red及独立回归

独立测试和审查先确认精确ADR、code、阶段、预算及oracle可表达。主代理冻结ADR/计划SHA并授权后才编写行为测试，再交独立审查oracle，执行实际缺模块/API/行为Red。测试以find_spec明确断言缺API，避免导入/环境/语法错误被当作Red。保存UTC/精确命令/exit/raw SHA以及冻结输入、所有非缓存源码/测试/trace执行前后identity，新增证据文件使用x模式，不能覆盖旧证据。

有效Red经独立核验和主代理授权后开发仅新增模块；之后独立目标、全单元及完整规格，并保存首次源码库存失败，交主代理最小维护后再最终回归。工具/装配/清单维护失败不称业务Red，不改变冻结测试/oracle/旧合同/历史证据消除失败。实际执行在新报告另记。

## 仍未验收

实际权威清单发布、原件/分片/全集完整读取、稳定R_p与空集、存储编码及受权无损适配、平台/分页根、SourceAdmission与当前信任、完整实体/必要元数据归属政策、候选/唯一见证/事件事务绑定、HTTP/MySQL/锁/CAS/真实并发/撤销/崩溃/outbox、完整verify/complete/checkpoint、Agent/浏览器、受权业务UAT、Docker新构建和生产验收继续planned/not_run。此局部给定值纯层不升级完整AC/trace或草案业务批准。

## 精确合同独立核对（Ready前）

已独立逐读ADR-0036候选，SHA-256 64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5，及现有ADR-0032/0035与non_empty实现：上述API、阶段、原生类型与有界性oracle可表达，无测试侧阻断；等待独立审查及主代理记录Ready。

精确code为 INVALID_CORRESPONDENCE_INPUT；两侧任何非EMPTY_ROWS失败完整沿旧层并分别加 ORIGINAL_/ADAPTED_ 前缀；成员长度/值/顺序统一 MEMBER_SEQUENCE_MISMATCH；完整rows occurrence序列先于payload，差异 ROW_OCCURRENCE_SEQUENCE_MISMATCH。payload按精确类型、同类型容器长度、dict当前项键再该值深度优先、list当前项子树、同型标量值顺序裁决，所有payload首差异统一 CONTENT_MISMATCH，不向调用者暴露差异类别/位置。dict前项值差异先于后项键差异，后行occurrence差异先于前行payload差异；同型list调序按其第一个节点差异返回，无独立list-order code。

资源oracle手算使用小树：单value={}为1节点/0文本/深度0；{'x':[None,3]}为5节点（根dict、键x、list、None、int），文本1、深度2、整数bit2；两行累计10节点/2文本。两侧均恰限时通过，不把两侧合为10/20。别名{'a':shared,'b':shared}且shared={'n':None}为9节点（根1，每次外键+dict+内键+None各4），文本4，深度2；共享与独立复制的值都按相同节点出现计费。宽dict根直接子项下界若超过剩余node预算，优先 CONTENT_NODE_BUDGET_EXCEEDED，不执行坏键hook。深树oracle用迭代构造，避免测试自己的deepcopy/递归成为失败原因。

精确验证包含孤立surrogate原生str，比较不编码；同一对象两侧仍完整验证，双方相同坏环或非法值不得靠identity通过。完整旧code前缀覆盖包括INVALID_NON_EMPTY_INPUT、ROW_BUDGET_EXCEEDED、INVALID_NON_EMPTY_CONTENT、CONTENT_DEPTH_EXCEEDED、CONTENT_NODE_BUDGET_EXCEEDED、CONTENT_INTEGER_BUDGET_EXCEEDED、CONTENT_TEXT_BUDGET_EXCEEDED、DUPLICATE_OCCURRENCE、OCCURRENCE_MISMATCH及SOURCE_REFERENCE_MISMATCH，不编造不存在code。

冻结前由主代理选定payload错误归一：CONTENT_MISMATCH替代四类差异码，API和完整验证/成员/行序阶段不变。逐类型/长度/键序/list/精确值/signedzero反例仍独立覆盖；因最终code相同，不把内部两种payload差异先后伪称可由外部结果区分。第一次Ready身份采集恰遇ADR正在修订，SHA断言退出且未写证据/运行任何行为测试；后继按当前精确身份重新核验。
