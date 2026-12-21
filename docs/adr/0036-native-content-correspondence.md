# ADR-0036：给定原生快照的无损对应纯层

状态：实现输入草案，等待独立 Ready；日期：2026-12-11。S3.19 是 M0 内可单独就绪的给定值纯层。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-WF-001、REQ-SEC-001。本文不表示业务批准；完整42条 AC/trace 保持 planned/not_run。独立 Ready、实际缺失行为 Red 及主代理实现授权前不写 src。

## 1. 范围与调用责任

[ADR-0035](0035-authoritative-content-read-boundary.md) §4 要求受权适配保留类型、值、顺序和有限 float signed zero。此项仅提供两个**给定原生快照**的对应结论：一侧命名 original 不使其成为实际权威原件，另一侧命名 adapted 不证明适配程序受权或从前者产生。调用方仍须独立完成固定 D/source 定位、已确认输出/不可变修订、权威 manifest 与分片/occurrence 全集、原件取得、格式映射版本及必要元数据政策、来源接纳与当前权限/证据信任等 ADR-0031/0035 门禁。两侧同样错误或遗漏的数据可能在本层对应通过，不能据此建立权威/完整性。

本层只接受 ADR-0032 已定义的完整原生 Python 快照，不解码存储或传输字节、不编码/normalize/转换、不调用受信或不受信适配器。它不支持 Decimal/datetime/领域对象、元数据封装变换、未来存储格式映射，不裁决 required_fields/count，不生成候选、接纳或见证，不授予步骤成功、执行或 complete。仅新增下面单模块，不修改旧模块、包根导出、DSL、wire、Schema或旧合同。

## 2. 唯一 API、输入与结果

仅标准库；只从 `shadow_rpa.execution.native_correspondence` 导入：

```python
assess_native_correspondence(
    original: object, adapted: object, *, expected_source: object,
    row_budget: object, node_budget: object, text_budget: object,
    depth_budget: object, integer_bit_budget: object,
) -> NativeCorrespondenceDecision

@dataclass(frozen=True, slots=True)
class NativeCorrespondenceDecision:
    passed: bool
    row_count: int | None
    error_code: str | None
```

全部实参必需，无默认。省略实参沿 Python 签名 TypeError，不返回内部 code。五预算均须原生 int≥0，依 row/node/text/depth/integer_bit 顺序检查，拒绝 bool/子类/float/负数。expected_source 为原生 str，最多139码点，完整匹配 `steps.[A-Za-z][A-Za-z0-9_-]{0,127}.rows`（点为字面点）；不 trim/转换，尾LF拒绝。其语法通过不证明来自固定 D 或受权。

original 与 adapted 各自严格沿 ADR-0032 的精确 `{source_ref, member_ids, rows}` 原生 dict；rows 每项精确 `{occurrence_id, value}`，value 是原生 dict；UUID、原生类型、有限 float、整数位数、环、别名、完整 payload、双射与固定 source 全部适用。所有行/成员/字段须完整传入，不以 count/hash/选择投影或预计算 decision 替代。payload 合法 bool/None/空串/Unicode/孤立 surrogate 等沿旧合同，不新增业务语义。

每侧**各自**使用调用方同一组五预算，分别对该侧所有 rows.value 累加；不把两侧资源相加，也不把 original 的剩余预算传给 adapted。metadata 与 payload 的计费范围、深度根0、直接子节点下界、别名每次重新计费均原样沿 ADR-0032。预算是本次内存纯计算上限，不是存储/HTTP字节限制、读取时限或生产默认；调用方仍须在分配/反序列化前限制原件取得。对应比较不另设生产预算，也不绕过两侧完整验证。

通过统一 `(True, len(original.rows), None)`，两侧合法空集允许 `(True, 0, None)`；任一拒绝统一 `(False, None, code)`。结果仅冻结 slots dataclass 和原生不可变标量，不含路径、输入值/键、source/member/政策、两侧部分行数或异常 repr，不保留输入引用。函数不改输入；调用后修改输入不改既有结果，调用期间不得并发修改两侧。

## 3. 阶段与确定首错

以下 code 仅内部纯层使用，不新增 HTTP/Agent 错误映射。完成整个阶段才进入下一阶段；original 的错误优先于 adapted 全部错误，两侧完整验证优先于任何对应差异。

| 阶段 | 精确裁决与 code |
| --- | --- |
| 1 参数 | 依第2节先五预算再 expected_source，任何结构错误 `INVALID_CORRESPONDENCE_INPUT`；不读两侧快照 |
| 2 original 全部验证 | 用原 expected_source/五预算内部调用 `assess_non_empty(original, ...)`，执行其全部阶段；非 passed 且非 `EMPTY_ROWS` 时，返回 `ORIGINAL_` 拼接其原 code，例如 `ORIGINAL_INVALID_NON_EMPTY_INPUT`、`ORIGINAL_CONTENT_NODE_BUDGET_EXCEEDED`、`ORIGINAL_SOURCE_REFERENCE_MISMATCH`。`EMPTY_ROWS` 只说明此侧合法0行，继续 |
| 3 adapted 全部验证 | 独立用同组原预算调用 `assess_non_empty(adapted, ...)`；仅豁免 `EMPTY_ROWS`，其他失败返回 `ADAPTED_` 拼接原 code。不能因前侧非空或对应明显不同而跳过尾部/后侧验证 |
| 4 完整成员序列 | 先比较 member_ids 长度，再按列表索引逐项比较 UUID 字符串。任一长度/成员/顺序差异统一 `MEMBER_SEQUENCE_MISMATCH`，不能以集合或数量相等代替 |
| 5 完整行 occurrence 序列 | 两侧完整验证与阶段4保证行数相等，仍按 rows 索引逐项比较 occurrence_id；差异 `ROW_OCCURRENCE_SEQUENCE_MISMATCH`。先完成全部 occurrence 序列，再比较任意 payload |
| 6 完整 payload 对应 | 按 rows 索引，逐行 value 以第4节迭代深度优先规则比较；首个差异统一 `CONTENT_MISMATCH`，不暴露类型/字段/位置。不能只比第一行/声明字段或 Python 容器宽松相等 |
| 7 结果 | 通过返回完整行数；不要求非空，也不替代声明 non_empty 的独立要求 |

前缀适用于 ADR-0032 所有非 EMPTY_ROWS 失败 code，包括预算、metadata、payload、occurrence重复/双射、source 错误；不重写旧层错误或猜测原因。顶层坏预算/expected_source 不加侧前缀。每侧均必须和同一 expected_source 精确相等，所以通过阶段3后 source_ref 自然一致，无额外 source 对应 code。

metadata 值须保持：member_ids 独立列表顺序和 rows occurrence 独立列表顺序分别比较。某个快照的 member_ids 顺序可以与自身 rows 不同（旧层只要求双射），只要 adapted 分别保留这两个序列即对应。snapshot 三字段与 row 两字段封装 dict 的**键插入顺序不影响对应**，其精确键/原值已由完整验证及阶段4/5处理；这一豁免不适用于任何 value 内 payload dict，包括 provenance 等元数据子树。

## 4. 精确 payload 对应与有界遍历

两侧已完成 ADR-0032 完整合法性检查后，按以下固定顺序比较每个对应节点：

1. 先以 `type(left) is type(right)` 核验精确原生类型身份；不同返回 `CONTENT_MISMATCH`，所以 True/int、int/float、dict/list 不可混同。不对未知类型执行相等/哈希；未知对象及子类早已由阶段2/3拒绝。
2. 若同为 dict 或同为 list，先比较内置 len；不同返回 `CONTENT_MISMATCH`。相同长度才逐个继续，不先深比较一个有利前缀。空容器对应通过。
3. dict 按各自插入/遍历顺序成对取一个 item；先比较这对原生 str 键，字符串不同返回 `CONTENT_MISMATCH`（包括同键集合重排或不同键）。键相同才深度优先比较其值，完成该值整棵子树后才取下一对 item。不能先扫完全部键序列再返回后键差异；前项值差异优先于后项键差异。
4. list 按索引成对取一个元素并深度优先比较，完成其子树后才取下一个元素。顺序改变导致的首差异按节点原生类型/值/长度/键序列规则返回，没有另一个无依据的 list-order 布尔。
5. 同类型标量按原始值精确比较；str 不 trim/编码/Unicode归一化，int 不转字符串/float，bool 不当数值，None 只对应 None。原生有限 float 须数值相同并保留 signed zero：`-0.0` 与 `0.0` 返回 `CONTENT_MISMATCH`；其余同类型标量值不同同 code。不用普通 `==` 判断容器或整棵树，不要求跨对象内存身份相同。

不把共享别名的对象身份/拓扑作为内容差异：两个位置共享同一 dict 与两个独立但逐节点相同 dict 可以对应；每个出现须重新比较，不按 id 全局跳过。祖先环在每侧验证阶段拒绝，不能由双方同环或同引用绕过。相同对象作为两侧输入也必须完成两侧完整验证及对应，不能用 `original is adapted` 提前通过。

实现必须迭代，使用每层迭代器续项/索引等方式一次调度一个子项（dict可保留当前一对键/值），比较栈空间随当前深度增长，不递归依赖 Python 调用栈；不能先深拷贝/flatten/序列化整树、转 list(items) 或将巨大容器全部子节点一次入栈。整个函数沿用每侧合法性检查的 occurrence 集合内存开销，不能把该部分谎报为 O(depth)；O(depth)约束针对树遍历/对应调度栈。时间受给定预算下每次节点出现约束，别名按每次出现重新计费/比较。

只使用已验证原生 dict/list/str/int/finite float/bool/None 的内置操作；不执行用户对象、恶意键或元类的 len/iter/hash/eq/repr/bool/转换/回调，不把未知 type 放入 set/tuple 用相等比较。不能调用 normalize、领域构造、编码、网络、文件、数据库、浏览器或工作流代码。

## 5. 独立 Ready、TDD 与验收边界

开发先仅起草本 ADR；独立测试核对 API/全部首错/两侧预算/差异 oracle，独立审查核对 ADR-0032/0035、无 hook 和无能力越界。主代理冻结合同/计划并记录 Ready 后，测试才写行为测试，真实运行因为模块/API/行为缺失的有效 Red，保留原始输出、命令/UTC/退出码及冻结输入摘要；主代理核验并授权后，开发才新增唯一 `native_correspondence.py`。独立目标 Green、全单元/规格回归及代码 Review 分别留证；工具/依赖/装配失败不称业务 Red，合成规格模型通过不称本 API 的行为 TDD。

计划至少覆盖：单/多/空行与空对象行、完整source及尾部错误、成员列表及行 occurrence 独立重排、封装键重排通过/payload键重排拒绝、前行payload错与后行occurrence差异、前项子树错与后项键错、所有原生标量、True/1/1.0/正负0、Unicode与孤立surrogate、同内容异occurrence、未知/新增/删除字段、list顺序/长度、跨行共享与独立副本/深树/环、全部预算零/恰限/超1/累计/每侧独立、两侧双错优先、原生子类/恶意对象/键/元类无hook、不改输入/冻结脱敏结果。不能用被测函数自己计算预期，不能 mock 内部结果制造不可达分支。

真实原件/权威清单/分片及 R_p 完整读取、存储格式和受权无损映射、全部必要元数据政策、平台/分页来源、来源接纳/当前权限与证据信任、候选/见证/事件原子绑定、HTTP/MySQL/并发/崩溃/撤销、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建及生产验收继续 planned/not_run。给定两侧对应通过只支持 ADR-0035 的一个内容子核对，不证明调用方已满足其整体合同；完整42条AC/trace不升级。
