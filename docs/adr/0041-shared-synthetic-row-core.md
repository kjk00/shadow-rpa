# ADR-0041：共享 synthetic 行预算与可中断微步纯核心

状态：局部实现输入草案，等待独立 Ready；日期：2026-12-12。S3.24仍属M0，主链REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联REQ-SEC-001。本文仅细化ADR-0039的私有解析接缝，不实现ADR-0040运行器、文件读取、发布器、恢复或时间控制，不代表业务批准；完整42条AC/trace与生产验收状态不升级。

## 1. 唯一范围与兼容边界

只修改shadow_rpa.execution.synthetic_row模块：抽出跨给定行共享的node/text预算，提供可信内部调用的确定性微步中断，替换whole-token NUMBER正则扫描。ADR-0039公开decode_synthetic_row签名、参数验证顺序、错误优先级、原生映射、深冻结结果与copy_row独立副本均保持不变；既有38项测试逐字保留。公开wrapper每调用创建独立ledger及无截止checkpoint，不接收、转发或保存任意callback，不增加包根导出、依赖、Schema/wire/DSL或公开usage字段。

本项名称为“共享预算与可中断微步”，不称真实时间deadline；step不是纳秒，禁止把本项测试报告为ADR-0040时间场景RT17/18通过。未来实际clock、I/O前后时限、受保护fixture发布、目标根能力和reader实现仍须独立Ready。

## 2. 固定私有接口

仅允许可信模块内部及独立测试从本模块导入下列下划线名称，不形成workflow/Agent接口：

```python
_RowLedger(*, policy: object)
# 只读观察字段 nodes_used: int, text_codepoints_used: int, failed: bool

_RowCheckpoint(*, stop_before_step: object)
# 只读观察字段 steps_completed: int, stopped: bool
# copy_trace() -> tuple[tuple[str, int, int], ...]

_decode_synthetic_row_shared(
    raw: object, *, expected_occurrence_id: object,
    ledger: object, checkpoint: object,
) -> SyntheticRowDecision
```

所有参数必需；缺/多参沿Python TypeError。ledger policy与ADR-0039五字段精确原生dict完全一致，按max_bytes、max_nodes、max_text_codepoints、max_depth、max_integer_bits顺序校验；先dict精确类型/长度、再键精确str、再键集合/取值，值仅原生int≥0。深复制为私有不可变五值快照，不保留调用方dict。checkpoint截止只接受None或原生int≥0，拒bool/子类/float/负数；None表示无截止，0在入口第一微步之前停止。构造非法统一固定ValueError("INVALID_SYNTHETIC_ROW_CONTEXT")，不得附实参/异常repr。

共享入口先检ledger/checkpoint精确类身份，再expected UUID/raw精确类型，沿ADR-0039规则且不触发未知对象hook。任一参数非法返回INVALID_SYNTHETIC_ROW_INPUT，不触碰合法context计数/failed/trace。所有原生身份/键检查先于hash/eq/len/iter/转换；不存在duck typing、子类、可注入clock、probe、函数或任意callback。ledger/checkpoint均slots，身份eq/hash，repr/str只含固定类型名及计数/布尔，不含policy值、raw、路径、字段名、occurrence或内容。只读观察字段普通赋值失败；不声称抵抗同进程反射。

## 3. 共享计费与失败终止

ledger nodes_used/text_codepoints_used初值0，成功行保留已收费值供下一行使用。node/text在原token构造前收费，不允许先建完整树再统计：每个payload容器/标量与object键计1节点，每个完整合法解码的key/value字符串码点计1文本。metadata envelope/occurrence不收费。depth每value根重新为0、bits每整数单独限制；max_bytes是每次给定raw上限，不是全包I/O或跨行字节预算。本文不建立occurrence唯一性/顺序/闭包，也不设置全包行数。

只有参数有效且context尚可用时受理本行并尝试entry微步；entry被截止0拒绝也算本行已受理失败，ledger.failed=True。受理后任一格式、编码、字节、node/text/depth/bits、occurrence或微步中断失败都将ledger.failed设True；已消费node/text与微步不回滚。失败decision无partial row；以前成功decision仍是独立深冻结结果。后继相同ledger调用在任何raw内容/framing/解析及checkpoint访问前返回SYNTHETIC_ROW_CONTEXT_CLOSED，不再交付新行；即使checkpoint同时stopped，仍优先CONTEXT_CLOSED。旧结果也不表示整个包候选可提交，上层包失败时必须丢弃全包候选。

若checkpoint已stopped但ledger尚未failed，则在参数核验后返回SYNTHETIC_ROW_CHECKPOINT_STOPPED并使该ledger失败；不得重置checkpoint逃逸。两个新code只限此私有纯层，公开wrapper无截止且不会复用ledger，因此不产生它们；未来runtime如何映射另行冻结。对象可在可信单线程中串行复用，调用期间不允许并发修改或重入；本项不引锁、不承诺跨线程原子性。

## 4. 微步、trace与固定截止

checkpoint.steps_completed初始0；每个微步推进前检查steps_completed >= stop_before_step（None跳过），达到即stopped=True、返回SYNTHETIC_ROW_CHECKPOINT_STOPPED，该被拒步不执行、不收费、不记trace。否则先记录一条(stage, stage_ordinal, global_step)，再将steps_completed加1并执行该步；global_step从0开始。stage_ordinal按同checkpoint同stage从0累计，跨行不重置。截止n允许前n个微步；若完整解析恰在第n步结束且没有后继步，则可以成功，不凭steps==n追溯失败。

copy_trace交付不可变原生tuple，内层三元组也只含原生str/int，不含byte offset、raw、正文、字段名、occurrence、digest或异常。trace用于观察，不作为预算/值oracle。保留每微步trace的空间随有限raw+nodes+text和扫描次数增长，不声称常量内存；调用方负责在构造raw前施加外层资源界，本模块不证明全包总内存。

|stage|恰一微步的含义|
|---|---|
|entry|参数有效、context可用后的入口，先于raw长度/字节/framing内容检查|
|framing_byte|按raw从头到尾检查一个字节的LF/CR framing；不得先无界切片/contains扫描|
|utf8_before、utf8_after|分别在受max_bytes约束的正文切片及严格UTF8 decode之前、成功decode之后；失败decode没有after|
|syntax_char|消费一个SP/HT、结构标点、字符串引号或true/false/null的字面字符之前；不含下列专门scanner已消费的内容|
|string_scan|普通字符串正文每个原生码点、反斜线及其escape marker消费前；关闭引号由syntax_char处理|
|escape_digit|每个Unicode转义hex digit读取/检验前；surrogate第二段按实际检查顺序逐digit，不一次正则扫描整段|
|string_codepoint|完整合法解码码点加入字符串缓冲前；payload文本预算在本步中检查/收费；无效escape先格式拒绝，不伪造码点|
|number_scan|数字词法扫描每个字符读取前，含可选负号、全部digit、小数点、指数符号；终止delimiter也需一次观察微步（不消费delimiter）|
|integer_digit|完整合法整数词法确认后，每digit幅值乘加前；digit先算0至9，再受限乘10加digit，临时最多多4bits|
|float_before、float_after|分别在受max_bytes约束的完整float token切片/转换前及成功有限转换后；非有限/失败无after|
|freeze_node|每个payload节点冻结前一次；object键与标量各一次，容器在其子项冻结后一次；不跳过宽容器逐项推进|
|freeze_before、freeze_after|每个容器有限items转tuple并建立冻结节点前/成功后；tuple转换是受nodes/raw界约束的不可中断原子步|
|before_result|完整语法/预算、尾随输入和固定occurrence相等均通过后，构造成功decision之前|

微步只证明可在明确推进处停止；UTF8、float转换和tuple冻结原子步中不能抢占，不把这解释为硬实时保证。中断检查优先于同一步尚未执行的格式/预算错误；已在前步发现的错误立即返回，不为寻找后续中断再扫描。expected mismatch在完整解析后、before_result之前裁决，保留ADR-0039首错。失败ledger的后续调用不增加trace。

## 5. 有界数字与冻结实现义务

删除_NUMBER whole-token regex，改显式JSON number状态机；每字符number_scan后才推进，先完整确认语法与delimiter、识别int/float，不能把超长整数前缀在见到.0/指数前按bits误拒。非法词法先FORMAT；合法int再逐integer_digit累计并检查幅值，保留>4300位合法整数及signed zero原行为。不能先切片长token再扫描；float只在完整词法通过后允许受max_bytes约束的切片/转换，前后微步如上。UUID固定36字符的有界正则可保持。

字符串、空白、常量、转义、number与冻结均显式迭代；宽容器不能一次调度全部子项。freeze_node只用于已有受预算树的冻结推进，不负责补算node/text。每个节点只出现一次freeze_node；父容器复用已经冻结的子容器，不递归重冻其子树。frame items转tuple的有界原子转换可保留，必须有freeze前后微步和逐节点可中断推进，不用全树第二次parse/copy计费。

公开copy_row继续迭代重建原生容器、无callback/时钟，独立副本不共享任何可变容器；本项不将外部copy成本附加到原checkpoint，也不声称copy有截止。public wrapper与shared入口须共用同一实际parser与ledger收费逻辑，不能维持一套旧公开parser加一套静态模拟shared oracle。

## 6. 局部Ready、Red与验证

开发独占本ADR及仅获明确Red后授权的synthetic_row.py；测试独占新计划、test_synthetic_row_shared.py和执行证据；审查独占风险报告。主代理维护主文档/保护清单与授权记录。先冻结本文及独立计划，经测试/审查确认局部Ready，再由测试编写目标行为测试并实际观察缺失私有API/行为导致Red；不能以SyntaxError、依赖故障或改旧测试制造Red。主代理核验后才授权源码。

至少覆盖：两行nodes/text恰限/超1、不同容器累计、metadata豁免、每根depth/每整数bits/逐行bytes、policy脱离/精确类型无hook、失败成本不回滚+poison后零解析、参数拒绝无context变更、独立ledger隔离；stop0/1/恰n/None、checkpoint跨行计数、已停止checkpoint不可复用、trace脱敏不可变；长空白/字符串/escape/数字扫描及逐位整数中途停止、完整float词法不被bits误拒、原子UTF8/float/tuple前后、宽/深冻结逐节点中断、成功副本保持。trace只用于定位已冻结stage，不用被测输出生成原生值或预算预期；预算和值oracle独立手算。

旧38项、全unit/spec回归及独立实现审查分别留证。源码库存维护如因授权改造而失败须保存首次原输出，只修必要源身份与传递摘要，不删断言、不篡改历史manifest。局部纯层Green不升级reader、真实时间、权限/trust、文件安全、发布资格、事务、商家UAT或生产验收。
