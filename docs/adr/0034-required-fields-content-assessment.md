# ADR-0034：required_fields 给定标准内容的受限版本纯裁决

状态：实现输入草案，等待独立 Ready；日期：2026-12-11。S3.17 是 M0 内可单独就绪的受限纯层。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-DATA-001/AC-DATA-001-01、REQ-WF-001/AC-WF-001-01、REQ-SEC-001/AC-SEC-001-02。本文不表示业务批准，完整42条 AC/trace 保持 planned/not_run。Ready、实际缺失行为 Red 及主代理授权前不得写 src。

## 1. 范围、既有依据与保留决策

[ADR-0031](0031-verification-authority-and-witness-binding.md) §3 要求实际读取全部标准行、按明确版本的对应实体规则逐值核验固定字段集合，以及核验所有声明额外字段；不能以键存在或统一 not-null 代替。[ADR-0007](0007-local-workflow-validation.md) 冻结订单9个、商品7个业务必填字段。[ADR-0005](0005-s1-order-boundaries.md)、[ADR-0006](0006-product-normalization.md) 与现有领域 `to_dict()` 提供已有业务长度、金额和规范时间的依据。本项只提供这些给定内存值的一种精确本地适配判断，不执行 normalize，不改变旧领域、DSL、wire、示例或其他 ADR。

本切片的已知版本能力明确收窄为：业务金额采用领域 `to_dict()` 已有的非负四位小数字符串；规范时间采用其 UTC Z 序列化形状；source_timezone 只支持精确 `UTC`，原始来源时间只支持 Z 形式。其他 IANA 时区或合法 offset 形式返回 FIELD_POLICY_UNAVAILABLE，不能由此判为业务非法或认为领域不支持。offset/IANA 不一致如何处理仍为旧规范的未决业务政策，本切片不裁定、不查时区表、不调用 ZoneInfo 或 I/O。未实现的政策能力保持拒绝可用结果。

调用方从固定发布 D 取得 entity、精确字段政策版本、required_fields 和前序标准 source，另行取得完整不可变实际快照，并独立核验来源接纳、执行归属、分页、当前信任及认证/租户/资源/attempt 权限。给定值通过不能证明这些事实、创建候选/见证、授权步骤成功、执行或 complete。标准业务字段的全量核验不替代归属/来源元数据及完整实体鉴权；本 API 无 tenant/account/authority/admitted/trusted 参数。

## 2. 唯一 API 与本地适配

仅标准库，只从 `shadow_rpa.execution.required_fields` 导入，不增加包根导出：

```python
assess_required_fields(
    snapshot: object, *, expected_source: object, entity: object,
    policy_version: object, required_fields: object, row_budget: object,
    node_budget: object, text_budget: object, depth_budget: object,
    integer_bit_budget: object,
) -> RequiredFieldsDecision

@dataclass(frozen=True, slots=True)
class RequiredFieldsDecision:
    passed: bool
    row_count: int | None
    error_code: str | None
```

所有参数必需，无默认。省略实参是 Python 签名 TypeError，不作为内部 code。五预算沿 ADR-0032，必须显式原生 int≥0，拒 bool/子类/float/负数；依 row/node/text/depth/integer_bit 顺序核验。它们是本次内存计算上限，不是生产规模、DSL max_records、HTTP 字节限制或部署默认；调用层仍须在分配/反序列化前限流限量。

expected_source 沿 ADR-0032：原生 str，长度≤139，完整匹配 `steps.[A-Za-z][A-Za-z0-9_-]{0,127}.rows`，点为字面点。entity、policy_version 均原生 str，长度1..64，完整匹配 `[A-Za-z][A-Za-z0-9_-]{0,63}`。不 trim、转型或执行表达式，尾 LF 拒绝。语法合法不证明配置或政策受权。

required_fields 必须原生 list，长度1..64；全部元素原生 str，长度1..64，完整匹配 `[A-Za-z][A-Za-z0-9_]{0,63}`，且不能重复；先扫描全部元素类型/长度/格式，再检查重复，不按输入数组顺序决定业务字段校验顺序。字段预算采用现有 DSL 的64项结构限制，不另设生产默认。

snapshot 完整沿 ADR-0032 的原生 `{source_ref, member_ids, rows}`；每项为精确 `{occurrence_id, value}`，value 是完整原生 dict 行。全部 metadata、UUID、payload 原生类型、有限float、整数位数、深树/环/别名计费、occurrence 双射和 source 固定引用必须完整核验。不能删掉元数据/未知字段或只传所选字段、第一行、count/hash、预计算 decision。

本形状不是领域对象、生产存储编码、HTTP DTO、InputRegistration 或 SourceAdmission。CanonicalOrder/CanonicalProduct、Decimal/datetime/UUID 对象、MappingProxyType 等不直接接受；受权调用层未来须独立定义原件取得及无损适配。输入 value 可保留领域 `to_dict()` 的 tenant_id、account_id、provenance 或其他字段，但本版本只对第3节列明的业务标准字段执行实体语义，其他内容仍完成 ADR-0032 的全树扫描。不得把业务字段全量通过称为这些元数据已鉴权或完整实体全部政策已覆盖。

成功结果为 `RequiredFieldsDecision(True, len(rows), None)`，合法空集允许 `(True, 0, None)`；任一拒绝统一 `(False, None, code)`，不泄露部分行数、entity/source/字段名/路径、值、成员、政策输入或异常 repr。输出仅冻结 slots dataclass 和原生不可变标量，不保留输入引用、不改输入；调用后修改输入不改变旧结果。调用期间不得并发修改输入。

## 3. 固定实体、版本及字段规则

仅以下精确二元组具有本切片的政策能力，不能混用另一实体的版本或由调用方传入规则/回调：

| entity / policy_version | 完整业务字段集合及固定校验顺序 |
| --- | --- |
| order / order_canonical_utc_v1 | external_id、status、total_amount、currency、source_created_at、source_created_at_raw、source_updated_at、source_updated_at_raw、source_timezone |
| product / product_canonical_utc_v1 | external_id、title、price、currency、source_updated_at、source_updated_at_raw、source_timezone |

required_fields 必须覆盖对应完整集合。本版本没有额外字段的已知逐值政策；声明任何集合以外字段（包括另一实体的字段、tenant_id、account_id、provenance、page 或任意 nullable_x）都返回 FIELD_POLICY_UNAVAILABLE，即使该键存在、值为None或输入为空。unknown entity/version、二者错配同样拒绝可用政策。未声明额外 payload 字段并不会自动成为已验证字段。未来支持额外字段必须先冻结精确版本/type/value/None政策、Ready及TDD，不能输入一份自称规则的dict来扩权。

每行无论 required_fields 的排列，都完整核验对应全部业务字段。字段存在和合法值是两项独立要求，业务标准字段均不接受 None；不把 None 变空串/0/当前时间。现有 provenance.page 缺省可以是 None 是元数据传递规则，ADR-0032 全树允许它；这不是声明 page 已被 required_fields 语义核验的理由，也不从旧合成nullable fixture推导实体事实。

| 字段 | 本适配已知版本的逐值规则 |
| --- | --- |
| external_id | 原生 str，码点长度1..256，不 trim/改大小写；空白等按既有 exact ID 规则保留，不维护平台词典 |
| status（仅订单） | 原生 str，长度1..64；非空未知状态保留，不维护平台状态词典 |
| title（仅商品） | 原生 str，长度1..2048，不 trim |
| total_amount / price | 原生 str，长度6..21，整数部分为单个ASCII 0或无前导0的1..16位ASCII十进制数字，随后字面点及恰4位ASCII小数；不接受符号、负零、指数、前导零、空白、float/Decimal或非四位小数。此为 `to_dict()` 规范串适配约束，不能扩称所有合法 normalize 输入。可仅正则校验，无 Decimal context 或数值转换 |
| currency | 原生 str，恰3个ASCII大写字母 `[A-Z]{3}`；不查询币种词典 |
| source_created_at / source_updated_at | 原生 str，长度20或27，完整匹配四位年 `YYYY-MM-DDTHH:MM:SSZ` 或 `YYYY-MM-DDTHH:MM:SS.ffffffZ`；年1..9999、真实公历日期、时0..23/分秒0..59，不接受闰秒；带小数时恰6位且不可全0（零微秒使用seconds形状）。无offset、空白、尾LF或隐式转换。按原生有界分量解析，不依赖机器本地时区 |
| source_created_at_raw / source_updated_at_raw | 原生 str，长度20..32，完整 RFC3339 来源语法为四位年/真实日期、时分秒和可选1..6位小数，再接 Z 或 `[+-]HH:MM`（HH0..23、MM0..59）；不接受无offset、超过六位或闰秒。语法/日历合法但非Z返回 FIELD_POLICY_UNAVAILABLE；本版本不转换offset、不裁定IANA一致性 |
| source_timezone | 必须原生 str且非空；精确 `UTC` 属本版本能力。其他非空字符串一律 FIELD_POLICY_UNAVAILABLE，不查询其IANA真实性，也不判定它业务非法。空串/None/非str为 INVALID_REQUIRED_FIELD_VALUE；没有新增IANA长度业务上限，其读取已由全payload text_budget约束 |

所有正则使用完整串语义，固定格式字段先类型和长度再匹配；时间中的数字均仅ASCII 0..9，日期分隔符、T、Z和offset符号均为字面字符。日期校验可用标准库纯公历值构造，只在原生且固定长度/语法的字符串解析后使用；不能调用 normalize、领域构造、ZoneInfo、任何用户对象方法、编码/反序列化、网络、文件或回调。

已支持Z形式的 raw 与对应标准时间须表示完全相同的年月日时分秒及微秒；raw 的无小数/1..6位小数按右补0至六位进行比较，不修改输入。两对按 created 再 updated 顺序检查，不额外要求 created≤updated。该一致性只说明给定值的同一时点，不证明来源、实际执行或时区真实性；合法offset但UTC换算溢出是否归为非法等边界不由本版本处理，因为其政策已不可用。

## 4. 阶段、首错与完整扫描

以下为内部 code，不新增HTTP/Agent错误。一个阶段全部完成才进入下一阶段；任何错误返回第2节统一拒绝结果。

| 阶段 | 确定规则与首错 |
| --- | --- |
| 1 参数结构 | 依第2节顺序核验五预算、expected_source、entity、policy_version、required_fields的容器/长度及全部字段类型/语法，最后重复字段；任何失败 INVALID_REQUIRED_FIELDS_INPUT。此阶段不读snapshot。语法有效但未知政策留阶段3 |
| 2 完整source | 原五预算和expected_source直接内部调用现有assess_non_empty，完整执行ADR-0032所有阶段。除EMPTY_ROWS外，任何失败code原样传播；EMPTY_ROWS仅表示本地结构合法的0行，继续阶段3。不得接收替代decision或为第一行/字段存在提前通过 |
| 3 政策与声明集合 | 先核对entity/version精确二元组；再按required_fields输入顺序检查每个声明是否有本版本逐值规则。任一缺能力 FIELD_POLICY_UNAVAILABLE；最后检查完整业务必填集合被覆盖，否则 REQUIRED_FIELD_SET_INCOMPLETE。空源也必须通过。声明extra且同时缺必填时，政策不可用优先 |
| 4 全行业务字段 | rows输入顺序逐行；每行先按第3节固定字段顺序检查所有业务键存在，缺任意键 REQUIRED_FIELD_MISSING；全部存在后按相同顺序检查该行全部字段类型/格式/值/政策能力，首错 INVALID_REQUIRED_FIELD_VALUE 或明确的 FIELD_POLICY_UNAVAILABLE。本行全过才检查下一行，不因首行合法而跳过尾行 |
| 5 时间对一致性 | 阶段4已完整核验全部行后，再按rows顺序、每行created（订单）再updated核对raw/标准同一时点；不一致 SOURCE_TIME_VALUE_MISMATCH。后行字段非法优先于前行时间对不一致 |
| 6 内容结论 | 成功返回本次完整row_count；不调用non_empty作为额外必需条件，合法空集通过required_fields不使流程声明的non_empty通过 |

阶段4：同一行有缺键与已存在非法值时先缺键；同一行多个非法值按固定业务字段顺序；某行合法结构但其他时区/offset政策不可用时只拒绝当前结果，不替调用层证明合法/非法。阶段2中的尾部payload非法、预算、occurrence或source错误均优先于阶段3的未知版本/extra字段关系。阶段1真正参数结构错误仍先行。

完整payload扫描包括未声明字段和全部元数据，沿ADR-0032使用迭代深度优先、活动祖先环检测、别名每次重新计费及容器直接子节点下界预算。不得递归依赖Python调用栈、深拷贝/flatten/序列化完整树，或一次将巨大容器全部子项入栈。之后语义阶段只访问已验证原生dict键和有界原生str；不得调用未知对象/元类的len/iter/hash/eq/repr/bool/转换。类型判断使用身份比较，不把未知type放入tuple/set触发元类eq/hash。

## 5. Ready、TDD与计划验证

开发仅起草本ADR。独立测试职责先核对可表达oracle、版本/实体/None/空集/阶段首错；审查职责核对与ADR-0005/0006/0007/0031/0032/0033相容、无时区I/O及元数据能力越界。主代理记录冻结SHA和Ready；随后测试职责编写并真实运行因缺模块/API/行为导致的有效Red并保存原始证据。主代理授权后开发才新增唯一模块；随后独立目标Green、单元/完整规格回归和Review。工具/依赖/装配或源码清单维护失败不称业务Red，不修改旧合同/冻结行为或历史证据消除失败。

计划覆盖：订单9/商品7字段全量、错实体政策、缺版本/未知版本/混用版本、字段重排/重复/缺集合/extra未知政策、空源仍拒错政策、合法空源与non_empty分开；缺键/None/空串/错误原生类型/金额四位边界/未知非空状态；规范UTC秒/非零六位微秒与raw1..6位/真实日历/闰日/尾LF/闰秒/超六位；合法offset和其他时区不可用且不裁定未决一致性；raw/标准时点不符；先缺键后值、全行值先于时间对、后行错误不被首行掩盖；完整payload的深树/环/别名/未知字段错误、五预算0/恰限/超1/累计及首错；恶意子类/键/元类无hook、拒转换/预计算决策、输出冻结脱敏与输入不变。不得mock内部结果制造不可能分支或以静态合成政策替代实体真实规则。

真实来源根/平台与分页证据、完整标准原件取得与受权适配、IANA/offset政策能力及其未决一致性、额外字段版本规则、完整实体/归属元数据政策、来源接纳/当前信任、候选/唯一见证/事件原子绑定、HTTP/数据库并发/撤销/崩溃、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建和生产验收继续planned/not_run。业务UAT仍须受权业务负责人；本纯层通过不关闭完整AC/trace。
