# S3.17 required_fields 给定内容纯层独立测试计划

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-WF-001/AC-WF-001-01、REQ-DATA-001/AC-DATA-001-01、REQ-SEC-001/AC-SEC-001-02。已独立核对 [ADR-0034](../adr/0034-required-fields-content-assessment.md) 及其 ADR-0031/0032/0033、ADR-0005/0006/0007、领域实体与 DSL 依据，测试职责确认精确输入、政策能力与首错 oracle 可表达；等待主代理记录独立审查及冻结 Ready。此时未编写行为测试、未运行 Red、未新增业务源码；完整42条 AC/trace 保持 planned/not_run。

## 已核对依据与政策能力限制

ADR-0031 要求读取固定 source 的标准 rows，按固定 D 声明字段逐 occurrence 核验，采用明确版本的对应实体字段规则，并核验所有声明额外字段；合法 None 随具体规则处理。字段、额外字段或版本规则不可用须拒绝，不能只以键存在通过。本纯层通过不证明实际 normalize/来源/分页、来源接纳或当前受权，不授予候选、见证、事件成功或 complete 资格。

ADR-0007 的订单标准字段集合为 external_id、status、total_amount、currency、source_created_at、source_created_at_raw、source_updated_at、source_updated_at_raw、source_timezone；商品为 external_id、title、price、currency、source_updated_at、source_updated_at_raw、source_timezone。两实体分别核对，不以另一实体政策代替；可信归属、observed_at 生成及实际来源须调用层另验。

主代理已选最小本地 v1 能力：仅支持 source_timezone=UTC、来源原文使用 Z；其他时区或 offset 返回 FIELD_POLICY_UNAVAILABLE，不把合法但当前不支持的值宣判非法，不裁决 offset 与 IANA 一致性。金额固定四位、UTC 时间采用 to_dict 形态属于本地 canonical 适配合同，不泛化成旧领域 normalize 输入合同。额外声明字段无明确版本规则时 fail closed；None 仅随具体规则允许。空 source 也须核验配置、实体版本和政策能力，不能以空列表绕过不可用规则。精确可用字段/版本、日期形态、错误分类和顺序仍以新 ADR 冻结为准。

旧 normalize 接受 Mapping 并做金额/时间转换，ZoneInfo 还可能读系统 tzdata，不宜直接用作严格原生、无 I/O 的标准 rows 验证。测试不调用旧 normalize 生成期望，不以当前实现输出作为规范依据。

## Ready 前可测试性核对

| 门禁 | 须由 ADR-0034 冻结的输入与首错 |
| --- | --- |
| API 与输出 | 唯一模块/函数、全部必需参数、冻结 slots 标量输出、统一拒绝形状；禁止来源/字段值/异常 repr 回显 |
| 快照 | ADR-0032 精确 source_ref/member_ids/rows、完整 payload 扫描与 occurrence 双射；仅 EMPTY_ROWS 可作结构合法零继续 |
| 配置与版本 | 固定实体、精确版本/字段集合、字段名语法与长度/数量、重复、错实体及未知版本；未知规则的可用性拒绝 |
| 逐字段 | ID/状态/标题长度、币种、四位非负金额、标准 UTC 与 raw 同一时点；时间精度/日历/非支持offset的错误分类、None与声明额外字段规则 |
| 有界与严格类型 | 所有预算显式无默认、原生类型、宽度/长度先行、完整源扫描先于行字段；未知对象/键/元类无hook，不调用任意回调或工作流代码 |
| 阶段优先 | 配置/预算、完整source、政策能力、逐行字段等明确全阶段先后；双错向量独立推导，不能随实现修期望 |

## 拟议行为覆盖

独立 oracle 自建原生完整快照，手写正常/异常值和预期；不导入被测实现、旧合成规格模型或 mock 内部决策，不接受 trusted/passed/预计算结果代替实际内容。最终按 ADR 可达分支细化，本表不称已执行。

| 范围 | 计划断言 |
| --- | --- |
| 订单/商品 | 两实体合法全字段、单行/多行/合法零；缺字段、None、非法类型/长度/格式，尾行失败不能被首行掩盖 |
| 标准字段 | ID/名称/状态零/恰限/超1、未知非空状态；金额四位/精度/整数位/负数/非原生；币种ASCII大写 |
| 时间/能力 | 日历/闰日/UTC精度/raw对应；其他合法时区/offset按不可用政策拒绝，不转换offset或裁决其UTC换算越界，不新增offset/IANA一致性断言 |
| 配置/额外 | 固定集合漏项、重复、错实体/版本、未知额外规则；声明额外值须合法、None随规则，空source也不跳过规则门禁 |
| 全source | 元数据、所有payload尾部、occurrence唯一与双射、固定引用；count/hash替代、缺rows、等数异成员、尾LF均拒绝 |
| 预算 | 每项预算零/恰界/超1、异常宽封装、长字符串/原始整数、深树/环/别名；完整payload错误与字段错误/预算错误双错优先 |
| 无hook | 子类/Mapping/tuple/生成器、恶意对象/键/元类；未知对象不执行len/iter/hash/eq/repr/bool/转换 |
| 结果纯性 | 成功/失败输入不变；冻结标量不保留引用/不泄密，调用后改输入不改结果 |

## 已核对精确 oracle

唯一模块为 shadow_rpa.execution.required_fields，函数 assess_required_fields 接受 snapshot 及九项必需关键字：expected_source/entity/policy_version/required_fields 和五预算；结果 RequiredFieldsDecision 仅含 passed/row_count/error_code，冻结 slots，拒绝统一 False/None/code。order/order_canonical_utc_v1 与 product/product_canonical_utc_v1 是唯一可用二元组；不支持额外声明逐值政策，不制造已实现nullable规则的测试。输入字段可重排但实体值按固定9/7字段顺序核验，全部业务字段 None 非法；未声明元数据 None 可通过完整 JSON 扫描，但不获语义认证。

严格首错：五预算/expected_source/entity/version/字段列表全部语法再重复 → 完整 ADR32 source（仅豁免EMPTY_ROWS）→ 实体版本能力/全部声明可用/完整集合 → rows顺序每行先全部必填键再固定顺序值 → 全部行通过后按rows顺序created再updated时间对 → 成功。双错包括阶段2尾部payload或source关系先于未知版本、extra先于缺集合、行内缺键先于非法值、后行非法值先于前行时间不一致。

金额长度6..21、整数最多16位、四位小数；标准UTC仅20码点秒形态或27码点非零六位小数形态。raw语法允许Z/合法offset，日历合法非Z即政策不可用；Z小数1..6位右补零后比较同一时点，合法零微秒raw可与标准秒形态匹配。不要求created≤updated。其他非空source_timezone一律政策不可用，不进行IANA真实性检查；空/None/非str非法。

## Ready、Red 与证据

独立测试及审查先确认精确合同与 oracle 可表达，由主代理记录 Ready 和 ADR/计划冻结 SHA 后，才编写 tests/unit/test_required_fields_content.py。随后在现有 Python3.12/锁环境预检，实际运行因目标模块/API缺失导致的断言 Red；工具、依赖、语法或装配错误不算有效 Red。保存 UTC、命令、退出码、raw 及 ADR/计划/测试、非缓存源码执行前后 SHA，主代理核验后再授权开发。

新增证据仅使用 s3-required-fields-content-test-* 前缀，不覆盖旧证据。限定实现后独立目标/全单元/完整规格；源码库存守卫首次失败如实保存，交主代理最小维护后回归，不改冻结测试或旧守卫来制造 Green。真实根、源原件与完整输入取得、当前信任、服务绑定/事务/并发/崩溃、完整verify/complete/checkpoint、Agent/浏览器、商家 UAT、Docker 新构建和生产验收继续单列 planned/not_run。
