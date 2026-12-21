# ADR-0039：给定 synthetic JSONL 单行的有界解码

状态：实现输入草案，等待独立 Ready；日期：2026-12-12。S3.22 为 M0 内有限前置纯层。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-SEC-001、REQ-WF-001。本文不表示业务批准；完整42条 AC/trace、真实文件读取/来源、服务事务、商家 UAT 和生产验收仍 planned/not_run。独立 Ready、测试实际缺失行为 Red 及主代理限定实现授权前不写 src。

## 1. 范围与独立责任

[ADR-0038](0038-local-synthetic-content-source.md) §3.1 已选择 synthetic JSONL 行的字节和原生值映射。此项只把一条**调用方已给定的 bytes**解码为受资源限制的原生行，检查其 occurrence 与调用方固定值相等；不读取文件、逐行分割整文件、发布/读取 catalog 或 manifest，不计算文件摘要，不建立输出闭包、真零、来源、权限、当前 trust、事务、恢复或见证。expected occurrence 自身格式合法或与行相等不证明来自独立权威清单。

调用方须在取得/拼接 raw 之前独立执行原始 I/O 字节和时间边界；本函数只限制已给定单行的解析。多行总 payload、文件集合、重复 occurrence、顺序、稳定性及实际累计 I/O 仍须未来读取器另行核验，不能把每行独立预算当整包共享预算。此处没有时钟、回调、环境变量、路径、日志或任意 workflow 代码。只用标准库，不新增依赖、wire、Schema、DSL、包根导出或生产配置。

## 2. 唯一 API、输入与输出

仅从模块 `shadow_rpa.execution.synthetic_row` 导入：

```python
decode_synthetic_row(
    raw: object, *, expected_occurrence_id: object, policy: object,
) -> SyntheticRowDecision

# 返回对象的公开只读字段与唯一内容交付方法
decision.passed: bool
decision.error_code: str | None
decision.copy_row() -> dict | None
```

所有实参必需，无默认；省略参数沿 Python 调用签名 TypeError，不作为业务错误。raw 必须为**原生 bytes**，拒 str、bytearray、memoryview、bytes 子类及任意流/迭代器，不隐式转换。expected_occurrence_id 必须原生 str，恰36码点，完整匹配小写 `[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}`；不 trim、自动规范化或接受尾 LF。

policy 必须原生 dict，键集合精确为 `max_bytes`、`max_nodes`、`max_text_codepoints`、`max_depth`、`max_integer_bits`，全必需且无额外字段。先检查 dict 类型/长度，再确认所有键为原生 str，才比较精确键集合和查值；不得先 set/hash/lookup 未知键。五值均为原生 int≥0，拒 bool、int子类、float、负数。按上述字段顺序检查值，再检查 expected_occurrence_id、raw 类型；任一非法返回 `INVALID_SYNTHETIC_ROW_INPUT`，不调用未知对象的 len/iter/hash/eq/repr/bool/转换。policy 在调用期间不得并发修改；函数不保留其引用。

成功返回 passed=True、error_code=None；失败为 passed=False 和固定 code，无部分行。返回对象须 frozen/slots，公开 repr/str 只含 passed/error_code，不能输出 raw、occurrence、payload、键、路径、摘要或异常 repr。成功保留的内容只能是模块自建的私有**深冻结树**：object 与 array 使用不同内部标签，object 按插入顺序保存键值项，array 按索引保存元素，全部容器只由不可变元组/冻结内部节点组成；标量仅原生 str/int/finite float/bool/None。不能仅把可变 dict/list 放进 frozen 外壳。内部树不是新的公开值格式，不要求调用方或测试依赖私有类名。结果相等/哈希采用对象身份，不递归比较树、不以宽松容器相等混同 bool/int 或 signed zero；不为内容缓存/序列化提供暗示。普通字段赋值拒绝，不承诺抵抗 Python 反射/进程内任意代码改写私有状态。

`copy_row()` 是唯一公开内容交付方式：失败返回 None；成功每次新建精确两字段原生 dict，按 `occurrence_id`、`value` 顺序插入；value 内每个 object/array 均重建为原生 dict/list，保留全部原生类型、码点、键/数组顺序及有限 float signed zero。不同调用的任何可变容器都不共享，改变副本不影响旧结果或另一副本。方法须迭代重建，不递归、normalize、序列化或执行用户回调；冻结和复制的调度栈随树深度增长，不一次展开巨大容器全部子项。允许返回完整副本的 O(nodes+text) 空间；解析持有完整结果本来也不声称 O(depth) 总内存。函数和副本方法均不写日志。

## 3. 单行字节与原生映射

raw 包括且必须以**唯一的末尾 LF 字节**结束；末尾 LF 之前不得有任何原始 LF 或 CR 字节，因此拒绝缺末LF、CRLF、多行、双末LF、空行和行内原始换行。行首/对象前后只允许 SP/HT；对象内部也仅允许 SP/HT 作为 JSON token 间空白，其他控制字符须合法转义。字符串中的 `\n`、`\r` 是转义值，不是原始换行，允许。仅一个 JSON 根对象，禁止尾随第二个值/垃圾。

在 max_bytes 下完成 framing 后，严格 UTF-8 解码全部行正文；拒绝 BOM、截断/过长UTF-8、错误续字节和直接编码的 surrogate，不能 replacement 或 surrogatepass。正文 bytes→str 的一次 O(max_bytes) 文本分配允许，它不是 JSON 树反序列化；不得先对 bytes/str 无界 strip、splitlines 或 json.loads。

根对象精确两个键 occurrence_id 与 value，顺序任意；键转义解码后判定，重复键、未知/缺失键拒绝。occurrence_id 值必须原生 JSON 字符串，精确满足第2节 UUID 格式；value 的 JSON token 必须对象，不允许 null、数组或标量代替。根 envelope 本身、其字段名和 occurrence 不计 payload 五项中的节点/文本/深度/整数预算，仍受 raw 字节上限。envelope key 只需有界解码至13码点，超出即未知字段；occurrence 字符串解码至36码点，超出立即格式拒绝，不构造后续未知 metadata 树。未知键或错误 metadata 类型在被发现时立即拒绝，不跳读/构造其值。

value 内只接受 JSON object/array/string/number/boolean/null，映射严格沿 ADR-0038：object→dict、array→list；整数词法→原生 int，`-0`→int 0；含小数点或指数的数→原生有限 IEEE-754 binary64 float，最近偶数舍入，保留 `-0.0`、`-0e0` 和下溢的 signed zero，溢出非有限拒绝；true/false→原生 bool，null→None。拒绝 NaN/Infinity、正号开头、前导零、缺整数/小数/指数数字及其他非JSON数值。没有自动数值提升、十进制保真或文本数字拼写保真承诺。

字符串按 JSON 转义解码；合法 high+low surrogate 转义对合成为一个对应码点，孤立转义 surrogate 保留为单个 Python 码点（沿 ADR-0032），不进行 Unicode 归一化。原始UTF-8非BMP字符与对应转义对得到相同码点。每个对象按**解码后的原生字符串**检查重复键：`a` 与 `\u0061`、原始非BMP字符与对应转义对均算重复；不允许后项覆盖前项。payload 键按字节文本出现次序保存，数组顺序不改；envelope 输入键序不构成 payload 键序。

## 4. 构造前预算与迭代解析

五预算是单次给定行的上限，无生产默认。max_bytes 计完整 raw（包括SP/HT和末LF）；在任何正文复制/解码前用原生 bytes 的 len 比较，超限 `SYNTHETIC_ROW_BYTE_BUDGET_EXCEEDED`。其余四项只计 value 完整对象树，沿 ADR-0032 的节点、码点、深度与整数幅值定义：

- max_nodes：每个容器/标量出现计1，dict每个键另外计1；payload根对象本身计1。`{"x":[null,3]}` 为5节点。元数据不计，不把已知非空当预算通过。
- max_text_codepoints：所有 payload 字符串值和对象键的解码后 Python len 累加；`\u0061` 计1、合法surrogate pair计1、孤立surrogate计1，raw字节数另算。空串计0。
- max_depth：value 根对象深度0，对象键、对象值、数组元素均为父容器深度+1。空根在depth0可通过，非空根的键和值depth1。上例最深2。
- max_integer_bits：只约束 payload int 的 `abs(value).bit_length()`，0为0位，正负同预算；bool不算int，float（包括指数词法）不套整数预算。

解析必须显式迭代状态机/栈，不调用递归 JSON 树解码再检查预算，也不能先建完整容器/字符串/大整数再判上限；不得依赖 Python recursion limit 或默认 int十进制位数限制定义业务错误。允许扫描有界正文以确定token结束，但不能先建立无界中间列表/副本。payload 的每个值token（或键起始引号）确认是语法允许的起始字符后，在构造其值/容器前依次检查 depth、node剩余额度并收费；键只允许引号，value根只允许左花括号。未知起始字符先格式拒绝。遇 `{`/`[` 先收费才建空容器/推入框架；此后按文本顺序一次推进一个子项，禁止将全部子项预先调度入栈。

这里输入尚未解码，不能先知道完整容器 len；不采用 ADR-0032 给定容器的“直接子项数量下界”预检。每个实际后继token进入前逐个计费即可；这只细化字节解码阶段，不改变既有纯函数的错误顺序。字符串在每个**完整合法解码码点**加入缓冲前查剩余文本额度并收费；无效转义/控制字符在不能形成码点时先格式拒绝，已合法产生的码点超限优先于尚未扫描到的未闭合引号。合法surrogate pair须合并后计1，不能先按两个码点误拒。重复键只在完整合法解码的键结束后检查，且优先于该键后缺冒号/值的后续错误。

数字先扫描完整合法 JSON number token 及其合法分隔边界，确定整数还是float；不因整数前缀位数大就提前拒绝随后具有 `.0`/指数的float。合法int在构造前按十进制digit逐步累计幅值，每步只允许已有受限值乘10加一位，检查bit_length再继续；临时值最多比当前受限值多4位，不允许先构造全数或 `1 << max_integer_bits`。首次超限即 `SYNTHETIC_ROW_INTEGER_BUDGET_EXCEEDED`；不调用整token的 int(string)，从而不受默认4300位限制。float可在完整词法与max_bytes内对其token作受限binary64转换，非有限映射格式拒绝；超长指数仍受max_bytes扫描/分配边界，不能另行构造指数大整数。

全部中间树、冻结和copy都须迭代，测试含超过通常Python递归深度的合法受预算输入。充分预算下超过4300位的合法整数也须成功，例如5001位十进制 `1` 后接5000个 `0` 在max_integer_bits=20000及充分max_bytes下得到人工构造的 `10**5000`；不能把解释器默认十进制位数限制当格式错误或隐含额外政策。测试不得通过十进制repr/str该大整数引入无关默认限制。结果树本身由max_nodes/max_text/max_bytes约束；整数大小由max_integer_bits与词法字节数双重约束。解析错误只能固定code，不能把解释器异常repr或正文附带返回。

## 5. 阶段与固定首错

本模块的code仅为内部纯层结果，不新增HTTP/Agent映射。按阶段完成后再进入下一阶段；解析阶段内按文本token发现顺序失败即停，不为寻找后项错误继续扫描：

| 阶段 | 裁决与code |
| --- | --- |
| 1 参数 | 第2节policy→expected UUID→raw类型；任一非法 `INVALID_SYNTHETIC_ROW_INPUT`，不读raw内容 |
| 2 原始字节 | 超max_bytes `SYNTHETIC_ROW_BYTE_BUDGET_EXCEEDED`，优先于framing/编码错误 |
| 3 framing | 缺末单LF、原始CR/内部LF、空行等 `INVALID_SYNTHETIC_ROW_FORMAT` |
| 4 编码 | BOM或严格UTF8解码失败 `INVALID_SYNTHETIC_ROW_ENCODING`，优先于任何JSON/payload预算错误 |
| 5 完整JSON/envelope/payload | 按第3/4节状态机；语法、字段、metadata UUID、重复键、非有限float等 `INVALID_SYNTHETIC_ROW_FORMAT`。值/键进入时先depth `SYNTHETIC_ROW_DEPTH_EXCEEDED`、再node `SYNTHETIC_ROW_NODE_BUDGET_EXCEEDED`；合法字符串码点append前text `SYNTHETIC_ROW_TEXT_BUDGET_EXCEEDED`；完整合法整数逐digit构造时bit `SYNTHETIC_ROW_INTEGER_BUDGET_EXCEEDED`。已发生预算错误不为后项语法缺陷继续解析；未形成允许起始token则格式先拒绝 |
| 6 固定occurrence | 完整行、所有预算和尾随内容已通过后，occurrence_id与expected精确不同 `SYNTHETIC_ROW_OCCURRENCE_MISMATCH`；不能因早见匹配而跳过value尾部，或因早见不匹配而跳过格式/预算 |
| 7 冻结结果 | 返回完整深冻结结果及可复制原生行，passed=True/error_code=None；任何前阶段失败不保留可交付部分行 |

根 `value` 在文本中先于 occurrence 时，先按发现顺序完成其解析/预算，再处理后见metadata；根字段顺序不能用来绕过格式/预算，但多错首项可以随文本发现次序变化。`max_nodes=0` 的合法value起始对象在创建前node拒绝；`max_depth=0`允许空对象，非空键进入时depth先于node；text0允许空字符串；integer_bits0允许整数0及-0、拒非零整数。

## 6. 独立 Ready、TDD 与验证边界

测试职责先独立核对每种正反映射、构造前预算及首错oracle；审查职责核对 ADR-0038/0032/0036 一致、无hook、深冻结/复制、无I/O和资源安全。主代理记录ADR/计划身份与局部Ready后，测试写目标行为测试并实际运行缺模块/API/行为导致的有效Red；确认非工具/依赖/装配故障，再授权开发仅新增 `synthetic_row.py`。目标Green、全单元/规格回归和独立实现审查分别留证。旧规格的源码保护清单若需受控维护须保留首次失败，不能通过删断言或改历史证据伪造Green。

最少覆盖：单/多字段与空对象、envelope逆序/转义键；bytes/expected/policy精确类型和恶意子类/键不触发hook；缺/双LF、CRLF、多行、SP/HT、BOM/坏UTF8、控制字符/转义；未知/缺/重键及解码后碰撞；每种原生标量与int/float/bool、-0/int0/float signedzero、binary64舍入/下溢/溢出/长指数、超4300位整数受控拒绝；Unicode/nonBMP/surrogate pair/孤立surrogate、payload键序/数组序；五预算0/恰限/超1/累计及metadata豁免、深度1500等迭代路径、未闭合字符串与text预算的发现顺序、wrong occurrence最后判断；frozen/slots/脱敏repr/str、连续copy独立与改副本无影响。不能用被测函数生成预期，不以静态合成模型替代此API实际Red/Green。

此局部Ready不开放 ADR-0038 的完整文件/发布器/读取器Ready。文件安全打开、catalog不可覆盖原子可见、当前身份/权限/trust、整包预算/时间/闭包/真零/顺序/变更、原key恢复、来源接纳/见证、HTTP/MySQL/竞争/崩溃、Agent/浏览器、商家UAT和生产验收仍单独门禁。单行解码成功只说明给定字节可在此policy下形成相应原生行；完整42条AC/trace状态不升级。
