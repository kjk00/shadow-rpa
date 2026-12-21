# ADR-0032：non_empty 给定内容的有界纯裁决

状态：实现输入草案，等待独立 Ready；日期：2026-12-11。S3.15 是 M0 内可单独实现的受限纯层。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-WF-001/AC-WF-001-01、REQ-SEC-001/AC-SEC-001-02。本 ADR 不表示业务批准，完整42条 AC/trace 保持 planned/not_run。

## 1. 切片与调用责任

[ADR-0031](0031-verification-authority-and-witness-binding.md) §7 允许后继冻结单一纯内容 API。本项只实现 non_empty 对**给定的完整内存内容**的判断，并核对其局部来源引用及 occurrence 一一对应；不一次引入 required_fields、count、平台根或服务协议。内容通过不证明调用方已经取得完整实际输入，更不证明平台/账号来源、分页结束、执行归属、当前信任或权限。调用方须另行独立核验这些事实、固定发布 D 中的前序 source、快照取得完整性及不可变读取；本函数不接收 trusted、admission、authority 或候选见证。缺少调用责任不得据此签发可用见证。

下述形状只定义本函数的原生 Python 值适配合同。它不是 CanonicalOrigin、InputRegistration、SourceAdmission、HTTP/wire、存储格式、规范JSON编码或真实快照签发方案。已归一化领域对象、Decimal、datetime、MappingProxyType 等须由未来受控调用适配独立转换成该合同；此纯层不执行转换、normalize、I/O、任何回调或浏览器动作。标准 rows 的字段类型完整性仍由未来实体规则核验，不在 non_empty 中借 JSON 形状冒称 required_fields。

## 2. 唯一模块 API、输入与输出

仅标准库；仅从模块 `shadow_rpa.execution.non_empty` 导入，不要求包根重导出：

```python
assess_non_empty(
    snapshot: object, *, expected_source: object, row_budget: object,
    node_budget: object, text_budget: object, depth_budget: object,
    integer_bit_budget: object,
) -> NonEmptyDecision

@dataclass(frozen=True, slots=True)
class NonEmptyDecision:
    passed: bool
    row_count: int | None
    error_code: str | None
```

所有预算都必须显式提供，无默认，且必须是原生 int≥0，bool/int 子类/float/负数均拒绝。它们是调用方对本次内存计算选择的上限，不是 execution.max_records、HTTP字节上限、生产容量或保留政策；本函数不代替调用方在分配或反序列化前的请求大小限制。省略必需实参属于 Python 调用签名错误，不把 TypeError 作为内部裁决或业务失败。

`expected_source` 是原生 str，完整匹配 `steps.[A-Za-z][A-Za-z0-9_-]{0,127}.rows`，两个点是字面点；长度最多139码点。只接受该完整串，不 trim、不转型，拒尾LF、其他输出和任意表达式。它由调用方从固定发布配置取得，语法合法不证明它确是前序/存在/受权。

snapshot 必须是原生 dict，精确三个必需字段，未知/缺失字段拒绝：

| 字段 | 本地含义和原生形状 |
| --- | --- |
| source_ref | 与 expected_source 相同语法的原生 str，声明实际内容所属输出槽 |
| member_ids | 原生 list，元素均为原生 str、小写 `8-4-4-4-12` 十六进制UUID完整串，每个恰36码点；独立取得的完整 occurrence 清单 |
| rows | 原生 list，条目为精确 `{occurrence_id, value}` 两字段的原生 dict；occurrence_id 格式同 member_ids 元素，value 必须为原生 dict，是该 occurrence 的完整给定对象行 |

所有结构键必须是原生 str；不接受容器/字符串子类、Mapping、tuple、迭代器、dataclass 或隐式转换。空对象行 `{}` 是一行，non_empty 不保证其业务字段有效。相同内容的两行只要 occurrence 不同即可存在；UUID是局部身份格式，不是可信来源证明。member_ids 与 rows 两个列表均可为空，缺字段不等同空。

结果不复制或保留任何输入容器/行/成员/来源串，也不返回错误路径、实际值、未知键、异常repr或部分结果：通过返回 `(True, len(rows), None)`；合法完整空集返回 `(False, 0, "EMPTY_ROWS")`；其他拒绝一律 `(False, None, code)`。输出只有冻结dataclass、原生bool/int/str/None，调用后改变输入不影响旧结果。函数不修改输入；调用期间调用方不得并发修改快照，不承诺线程并发快照能力。

## 3. payload 值树与资源计费

只在各 rows.value 的对象树内接受原生 dict/list/str/int/float/bool/None，拒 bytes、set、Decimal、datetime、任意对象及全部子类。dict键只能原生str。float必须有限，NaN及正负无穷拒绝；bool是合法内容标量，预算与计数位置仍拒bool。原生int以 `abs(value).bit_length()` 计幅值位数（0为0位，正负同预算），超过显式 integer_bit_budget 拒绝；本函数不把数字转字符串，不虚构JSON/数据库整数宽度。字符串允许所有Python码点，包括空串、Unicode及孤立surrogate；这里只按码点计费且不编码/序列化，不据此承诺UTF-8可传输。

计费对全部 rows.value 累加，元数据由第4节的固定宽度与 row_budget 另行约束：

- node_budget：每个payload值出现计1节点，包括容器、None及其他标量；dict每个键另外计1节点。元数据snapshot、rows列表、row封装、occurrence和source串不计payload节点。每个row.value根dict深度为0，根本身计1；其对象键、值及list元素深度均为父容器深度+1。空rows消耗0 payload节点。
- text_budget：每个payload原生str值及dict键按 `len` 的码点数累加；不包含元数据，不是JSON序列化或UTF-8字节数。先比较长度与剩余额度，不编码、不扫描内容、不截断。
- depth_budget：任一payload节点（含dict键）的深度不得超过它。0允许根空dict；非空根的键/值深度为1。
- 共享的非祖先容器引用允许，每次出现完整重新计费；不按id全局去重。任何回到当前祖先路径的容器引用是环，拒绝，不把环当重复别名或空内容。row间共享也按每个出现计费。调用方不得用循环图替代JSON值树。

实现必须使用有界的迭代遍历，不能递归依赖Python recursion limit，不能先把整个树深拷贝/序列化/flatten，不能先展开一个巨大容器的全部子节点入栈。访问原生dict/list才可用其内置len/items/迭代；不调用用户对象的len/iter/hash/eq/repr/bool/数值转换，也不捕获并打印任意异常。形状已知的内置对象不需要执行工作流提供的代码。

## 4. 确定阶段与首错优先

以下只定义内部纯层 code，不新增HTTP或Agent协议错误。先完成一个阶段，才进入下一阶段。任一拒绝返回第2节统一结果，无内容部分成功。

| 阶段 | 全阶段规则与首错code |
| --- | --- |
| 1 预算与封装 | 按签名顺序检查 row/node/text/depth/integer_bit预算，再检查 expected_source；任一无效为 INVALID_NON_EMPTY_INPUT。随后snapshot原生dict且len恰3，先确认所有键原生str再比较精确键集合；检查source_ref格式、member_ids原生list、rows原生list，失败同code。此时只读两个list长度，先member_ids再rows，任一个超过row_budget即 ROW_BUDGET_EXCEEDED；不扫描元素。有效空集在row_budget=0时可进入后续阶段。 |
| 2 全部元数据形状 | 先按member_ids顺序校验UUID，再按rows顺序校验原生row dict、len恰2、全部键原生str后精确键集合、occurrence_id格式、value原生dict；任一失败 INVALID_NON_EMPTY_INPUT。不得在发现首行存在后提前pass。此阶段不检查重复、不比较来源引用、不遍历payload。 |
| 3 全部payload有界检查 | 按rows顺序，每行value采用dict插入顺序/list索引顺序深度优先；dict每项先键后值。节点处先检查允许的原生类型及finite float，失败 INVALID_NON_EMPTY_CONTENT；遇原生容器先判断是否回到当前祖先，环同code。然后依次检查深度 CONTENT_DEPTH_EXCEEDED、计入节点后节点总数 CONTENT_NODE_BUDGET_EXCEEDED；标量int再查 CONTENT_INTEGER_BUDGET_EXCEEDED，str再累计text并查 CONTENT_TEXT_BUDGET_EXCEEDED。容器自身计费后，list的直接子节点最少len个，dict最少2×len个：若其下界超过当前剩余node_budget，立即 CONTENT_NODE_BUDGET_EXCEEDED，不先扫描子项。该预检故意优先于尚未访问子项的格式/环/深度错误。dict键在作为下一个节点访问时先检查原生str，否则 INVALID_NON_EMPTY_CONTENT；不哈希或查找该非法键。即使所有行数量已知非零，也须完成全部payload检查才进入阶段4。 |
| 4 occurrence关系 | 先按member_ids顺序检查重复，再按rows顺序检查occurrence_id重复，任一 DUPLICATE_OCCURRENCE；再比较两者集合完全相等，不同 OCCURRENCE_MISMATCH。输入顺序可以不同，不能只比数量；相同业务值不全局去重。 |
| 5 固定引用 | source_ref必须精确等于expected_source，否则 SOURCE_REFERENCE_MISMATCH。不能只比较两个客户端自选串即证明来源，该比较仅保证调用方固定引用与给定快照局部一致。 |
| 6 内容非空 | len(rows)>0时通过，否则 EMPTY_ROWS。合法空集并不证明实际提取成功或分页结束；未知/错误来源不能借空集越过前阶段。 |

多个payload错误按上述深度优先访问次序返回第一项；字典插入顺序不同可改变多错误首错，但不能使有错误的完整输入通过。环检查采用活动祖先而非全局seen，正常别名按重复出现计费。所有类型判断必须先于可能触发自定义行为的操作；对原生dict未知/非原生键只迭代读出并按精确type拒绝，不能先set/hash/lookup未知键。

## 5. Ready与验证安排

本草案须先由测试职责独立检查API可测性、审查职责核对与ADR-0031/安全及预算一致；主代理记录冻结身份和Ready。Ready前不写src；随后测试先写并真实运行缺模块/API/行为导致的有效Red，确认非工具/依赖/装配失败后，开发才实现。该流程只允许此模块，不顺带扩包根导出、签发见证、业务服务或生产wire。

计划行为覆盖：单/多行、raw/标准值对象、空集/空对象行、同内容不同occurrence、重排双射、重复/缺/多成员；所有严格类型及恶意子类/键无hook执行；尾LF/自选错误引用；合法标量、非有限float/大整数/Unicode/深树/别名/环；五种预算为0及恰边界/超1、多行累计、容器下界预检及尾部错误不能因首行非空漏掉；各阶段优先级、不可变/脱敏输出及不修改输入。

真实来源根/平台及分页独立证据、运行实际快照取得与受权适配、实体required_fields、receipt count完整验证、候选/见证原子绑定、认证与租户/资源授权、HTTP/数据库事务/并发/崩溃与撤销、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建和生产验收继续planned/not_run。源引用与occurrence语法合法、纯内容passed都不签发来源、见证、执行或完成资格。
