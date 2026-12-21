# ADR-0033：persist_count_equals_source 给定内容的有界纯裁决

状态：实现输入草案，等待独立 Ready；日期：2026-12-11。S3.16 是 M0 内可单独实现的受限纯层。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-WF-001/AC-WF-001-01、REQ-SEC-001/AC-SEC-001-02。本 ADR 不表示业务批准，完整42条 AC/trace 保持 planned/not_run。

## 1. 切片与调用责任

[ADR-0031](0031-verification-authority-and-witness-binding.md) 要求控制面读取固定 source 的全部实际行及固定 persist p 的原输出、完整 R_p、各 receipt 原计数与实际摄取 occurrence，分别重算内容和核验来源。本项冻结单个 `persist_count_equals_source` 的给定内存内容判断，复用 [ADR-0032](0032-non-empty-content-assessment.md) 的完整快照扫描及 [ADR-0029](0029-persist-member-coverage.md) 的逐步精确覆盖；不引入 required_fields 的实体/额外字段政策或完整 verify。

调用方须另行从固定发布 D 取得前序标准 rows 引用与 p.accepted_count 引用，取得完整不可变局部读集，并独立核验来源接纳、标准输入/Origin/登记关联、实际摄取、当前信任、认证及租户/资源/attempt 归属。本函数只核对给定值之间的内容关系，无法证明所给快照是实际存储原件、R_p 没有被调用方遗漏、来源真实、分页完整或当前受权。满足本函数不授予来源、见证、步骤成功、执行或 complete 资格。

输入是原生 Python 值的局部适配合同，不是新的 DSL、wire、Schema、CanonicalOrigin、InputRegistration、SourceAdmission 或存储编码。本层不接受预计算 decision、trusted/admitted/passed 布尔、任意 facts、回调或任意工作流代码；不进行转换、normalize、I/O、数据库或浏览器动作。真实原件读取、完整性和信任仍是受权调用层责任。

## 2. 唯一 API、原始输入与冻结输出

仅标准库；仅从模块 `shadow_rpa.execution.persist_count` 导入，不要求包根重导出：

```python
assess_persist_count(
    source_snapshot: object, persist: object, receipts: object, output: object, *,
    expected_source: object, expected_persisted: object, row_budget: object,
    node_budget: object, text_budget: object, depth_budget: object,
    integer_bit_budget: object, member_budget: object,
) -> PersistCountDecision

@dataclass(frozen=True, slots=True)
class PersistCountDecision:
    passed: bool
    source_count: int | None
    accepted_count: int | None
    error_code: str | None
```

六个预算均必须显式提供，无默认，且均为原生 int≥0，拒绝 bool、int 子类、float 和负数；依签名 row/node/text/depth/integer_bit/member 顺序验证。省略必需实参属于 Python 调用签名错误，不作为内部失败码。预算是调用方对本次内存计算选择的资源上限，不是生产规模、execution.max_records、HTTP 字节限制或保留政策；不能替代分配/反序列化前的请求大小限制。

`expected_source` 是原生 str，完整匹配 `steps.[A-Za-z][A-Za-z0-9_-]{0,127}.rows`，最多139码点；`expected_persisted` 是原生 str，完整匹配 `steps.[A-Za-z][A-Za-z0-9_-]{0,127}.accepted_count`，最多149码点。所有点均为字面点；不 trim、转型或解释表达式，拒绝尾 LF 和其他输出。引用由调用方固定取得，语法合法不证明发布顺序、步骤类型、前序资格或权限。

`source_snapshot` 完整原样采用 ADR-0032 的精确 `{source_ref, member_ids, rows}`，每行精确 `{occurrence_id, value}`，包括全部实际 payload 对象树和独立取得的完整 occurrence 清单；不接受仅 count/hash 或缺失 rows。其全部原生类型、UUID、别名/环、节点/文本/深度/整数预算、双射和 source 引用规则原样适用。标准实体字段合法性仍由未来受控实体规则核验，扫描 JSON 形状不能冒称 required_fields。

其余三个输入仅表示一个固定 p，字段全部必需且必须精确相等：

| 输入 | 精确形状与字段顺序 |
| --- | --- |
| persist | 原生 dict：step_id、source_ref、origin_id、registration_id、registration_revision、trust_epoch、member_ids |
| receipts | 原生 list，至多1000个原生 dict；每项为 receipt_id、step_id、origin_id、registration_id、registration_revision、trust_epoch、member_ids、accepted_count、inserted_count、updated_count、unchanged_count |
| output | 原生 dict：step_id、receipt_ids、accepted_count；是调用方取得的 p 原输出适配值，不由本层从 receipts 重造 |

除 persist 新增的 `source_ref` 外，其字段沿 ADR-0029：step_id 原生 str 完整匹配 `[A-Za-z][A-Za-z0-9_-]{0,127}`，最多128码点；各 UUID 原生 str 恰36码点且完整匹配小写 `8-4-4-4-12` 十六进制格式；revision/epoch 原生 int≥1，四种 count 原生 int≥0；member_ids、receipt_ids 均为原生 list，receipt_ids 至多1000项。persist.source_ref 适用与 expected_source 同样的语法与139码点上限。

所有结构键只能原生 str，先类型检查再哈希/集合/查找；原生 dict 必须先通过精确长度限制再迭代键。所有字符串先限制长度再正则匹配。拒绝未知/缺失字段、所有容器/字符串/整数子类、Mapping、tuple、生成器及任意隐式转换；不得调用未知对象或其元类的 len/iter/hash/eq/repr/bool/数值转换。类型判定必须使用 `type(value) is int` 等身份比较，不能把未知类型放进类型tuple/set作成员比较而触发元类eq/hash。原生 dict.items 预算预扫描仅逐项读取键与值，不查询或哈希尚未验证的键。

通过统一返回 `PersistCountDecision(True, source_count, accepted_count, None)`；合法完整零输入可通过为 `(True, 0, 0, None)`。**每一个拒绝均返回 `(False, None, None, code)`**，不暴露部分 count、source/p/receipt/成员、payload、未知键、路径或异常 repr。输出只含冻结 dataclass 及原生不可变标量，不保留输入容器、行、成员、来源或输出引用。函数不修改输入；调用期间调用方不得并发修改快照，调用后修改输入不影响已有结果。

## 3. 有界适配与原始整数

row/node/text/depth/integer_bit_budget 对 source payload 和元数据的含义完整沿 ADR-0032。member_budget 独立限制 persist.member_ids 与 receipts 所有 member_ids 的**长度总和**，输入与摄取两个视图分别计费；不计 source_snapshot.member_ids（该列表由 row_budget 限制），不是业务主键去重、生产容量或新的来源证明。成员预算只读已知原生 list 的长度，先于全部成员元素校验。

同一个 integer_bit_budget 还限制 persist 及 receipts 的每个原始 registration_revision/trust_epoch，以及 receipts 的四种原始 count 和 output.accepted_count。先验证原生 int 和非负/正数，再按 `int.bit_length(value)` 限制每个值的幅值位数；不将整数转字符串。不符合类型/符号为 INVALID_PERSIST_COUNT_INPUT，幅值超限为 COUNT_INTEGER_BUDGET_EXCEEDED。不能在完成全部原始整数限制前做 count 分解加法或调用覆盖层。

integer_bit_budget 不再独立限制由已受限内存长度得到的 source_count 或 coverage 的派生和；它们仍受 row_budget/member_budget 及最多1000份 receipt 约束。若每个原始计数最多 B 位，1000项 accepted_count 之和最多 B+10 位；一次分解和只有三项。对原生 int 的类型、符号、位数检查不执行未知代码。合法零仍需要正的 revision/epoch，因而 integer_bit_budget=0 不能使有效 persist 元数据通过；不因源为空而跳过原件检查。

ADR-0029 自身未限制原始整数位数，其内部键扫描也不先限制异常 dict 宽度。本适配必须完成本节及下一节阶段3全部防护后，才能调用它；不得直接将未防护对象送入旧层。旧模块及历史合同不作更改。

## 4. 确定阶段与拒绝优先

以下仅是内部纯层 code，不新增 HTTP/Agent 协议错误。先完成一整个阶段再进入下一阶段；任一失败立即返回第2节统一拒绝形状。

| 阶段 | 全阶段规则与首错 code |
| --- | --- |
| 1 预算和固定引用 | 按第2节顺序验证六个预算，再 expected_source、expected_persisted 的原生类型/长度/完整语法；任一失败 INVALID_PERSIST_COUNT_INPUT。该阶段不读取 source 或 count 输入。 |
| 2 完整 source | 以 source_snapshot、expected_source 和原五预算直接调用现有 `assess_non_empty`，完整执行 ADR-0032 六阶段。其所有失败 code 原样传播（包括 INVALID_NON_EMPTY_INPUT、ROW_BUDGET_EXCEEDED、payload预算/格式、occurrence、SOURCE_REFERENCE_MISMATCH），**唯独**已通过前五阶段的 EMPTY_ROWS 作为结构合法的 source_count=0 继续；正常通过取其完整 row_count。不得把其他失败或任意非空第一行当合法，不允许调用方传入替代 decision。 |
| 3a 固定宽度封装 | 依次验证 persist 原生 dict 且 len=7、receipts 原生 list 且 len≤1000、output 原生 dict 且 len=3，再按 receipts 输入顺序验证每项原生 dict 且 len=11。任何失败 INVALID_PERSIST_COUNT_INPUT；先做这些长度防护，不遍历键或成员。 |
| 3b 成员长度预扫描 | 按 persist、全部 receipts 顺序，仅迭代各原生 dict.items，找到精确原生 str 键 member_ids 且值为原生 list 时累计 len，超过 member_budget 即 MEMBER_BUDGET_EXCEEDED。非法/缺失/非list字段不计入，留3c拒绝；不扫描成员，不查找未验证键，不扫描output。因此预算超限优先于3c的未知键、错误字段及整数。 |
| 3c 完整元数据和整数 | 按 persist→receipts输入顺序→output；每条先确认全部键原生 str，再比较精确键集合，之后按第2节表内字段顺序验证类型、长度、格式、整数符号/位数及列表全部元素。member_ids原生list后按顺序核验UUID；output.receipt_ids先原生list及len≤1000，再按顺序核验UUID。格式/类型/符号/未知字段为 INVALID_PERSIST_COUNT_INPUT；原始int超位数为 COUNT_INTEGER_BUDGET_EXCEEDED。本阶段不做关系/重复检查，不做count分解加法。 |
| 4 原始覆盖和输出 | 内部构造只含 ADR-0029 原六字段的 persist 适配dict（仅去掉 source_ref，不更改任何原始计数/成员），调用 `assess_persist_coverage([adapted_persist], receipts, [output], member_budget=member_budget)`。receipts和output保持原值；不得合成替代原输出或覆盖自报计数。其完整七阶段及所有错误code原样传播：INVALID_COVERAGE_INPUT、MEMBER_BUDGET_EXCEEDED、DUPLICATE_IDENTITY、REGISTRATION_MISMATCH、ORIGIN_BINDING_MISMATCH、RECEIPT_COUNT_MISMATCH、COVERAGE_MISMATCH、OUTPUT_MISMATCH。本切片只有一份persist，部分旧code在通过适配后无可达反例，但不得扩改旧合同或编造可达性。 |
| 5 固定p与同源绑定 | 从已合法 expected_persisted 提取唯一 p step_id，先比较 persist.step_id，失败 PERSIST_REFERENCE_MISMATCH；再比较 persist.source_ref 与 expected_source，失败 PERSIST_SOURCE_REFERENCE_MISMATCH；最后比较已经完整校验的 source_snapshot.member_ids 集合与 persist.member_ids 集合完全相等，失败 SOURCE_MEMBERSHIP_MISMATCH。只比较集合而非数组顺序，不能只比长度或使用业务ID/hash替代 occurrence。 |
| 6 计数结果 | 返回阶段2完整source_count及内部coverage唯一条目的重算accepted_count。前面source双射、精确覆盖、原计数分解/输出一致及成员相等已经蕴含二者相等；不新增不可达的COUNT_MISMATCH错误code，也不通过mock内部裁决编造此错误的测试覆盖。 |

阶段4完整沿 ADR-0029：receipt 原 accepted_count≥1、等于该 receipt 实际给定摄取成员数，且等于 inserted/updated/unchanged 原计数之和；全 unchanged 合法。所有 receipt 的 origin/registration/revision/epoch 与该固定 p 一致；成员无重叠且逐步恰好覆盖；原 output 精确描述该 p 的完整 R_p 和权威 accepted 和。不能因 source 与 output 数字相等便跳过尾部 receipt、分解、重复、异成员或原输出检查。

覆盖先于阶段5绑定：例如有效覆盖了另一组同等数量成员的 p，在阶段5 SOURCE_MEMBERSHIP_MISMATCH 拒绝；receipt 本身偏离其给定 persist 成员则先得到 COVERAGE_MISMATCH。错误原输出与错误固定p同时存在时，先得到 OUTPUT_MISMATCH。source的任何非EMPTY_ROWS错误都优先于count封装/预算/关系错误；这些是有意冻结的可测试顺序。

## 5. 零、occurrence 与证明边界

给定合法完整空source时，persist.member_ids必须为空，R_p必须是空list，原output必须有正确step_id、receipt_ids=[]和accepted_count=0；正revision/epoch、source/p固定引用与全部封装门禁仍适用。空receipt（accepted_count=0）非法；缺失输入、查询未见receipt、空输出对象或跳过source失败均不能推导真实零。本函数对零的通过也不使另一个声明的non_empty通过。

同内容不同 occurrence 分别计数、分别覆盖。source成员与rows顺序可不同，receipt和output ID顺序可不同；不跨occurrence、跨receipt或业务主键折叠。同源另一个persist不能冒充固定p，其他step receipt不能混入R_p。这里只核对单个p局部读集，不建立完整attempt固定persist全集或最终水位事实，不用调用方提供的precomputed coverage/non_empty结果代替重算。

通过只说明本次给定的完整内存对象满足本合同；实际存储原件真实性、R_p取得完整性、实际摄取与登记/Origin绑定的独立核验仍不可由纯层补造。失败不回滚已摄取事实，不控制浏览器停止，不实现有限重试或外部exactly-once。

## 6. Ready、TDD 与待验收

先由独立测试确认API及阶段oracle可表达、审查确认ADR-0029/0031/0032/DSL一致及无hook/预算边界，再由主代理记录冻结身份与Ready。Ready前不写src；随后独立测试先写并真实运行因本模块/API/行为缺失导致的有效Red，主代理明确授权后开发才新增该唯一模块。不得将工具、依赖或装配失败当业务Red，不改旧source、ADR、历史守卫或证据，不扩包根导出或引入依赖/基础设施。

计划行为覆盖：单/多receipt、全unchanged、原计数分解、空/非空、空receipt、异成员等量、遗漏/重复/重叠、原输出错误ID/count、异step/origin/revision/epoch、同源另p、source/p固定引用、来源完整payload尾部错误、source元数据/关系与count错误优先、所有预算零/恰边界/超1、1000/1001receipt、异常宽封装、严格原生类型与恶意对象/键/元类无hook、UUID/引用尾LF和长度、元数据任意大int及派生和、深树/环/别名、脱敏/冻结结果与不修改输入。

真实来源根、标准实体/额外字段政策、实际快照/receipt完整读取与原件映射、来源接纳及当前信任、候选/见证/事件原子绑定、认证/租户/资源授权、HTTP/数据库事务/并发/崩溃/撤销、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建和生产验收继续planned/not_run。本地纯层Green不升级完整AC或生产验收。
