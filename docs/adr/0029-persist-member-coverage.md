# ADR-0029：persist 实际输入成员覆盖子门禁

状态：拟定；日期：2026-12-10。S3.12 是 M0 内受限纯层规格，尚未独立 Ready，不表示业务批准或完整完成协议实现。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-EXEC-001/002/003、REQ-WF-001/002。完整42条 AC/trace 保持 planned/not_run。

## 1. 范围与调用前提

[ADR-0027](0027-receipt-persist-provenance.md) 的计数相等不能证明成员覆盖；[ADR-0028](0028-origin-context-grant.md) 已将实际标准输入绑定到登记修订。本项只核对给定固定 persist 全集、attempt 全部唯一 receipt、实际输入 occurrence 和逐步声明输出的精确覆盖。它不执行 workflow，不实现 complete、完整 verify、登记/来源验证器、鉴权、租约、DB、网络或 wire。

调用方必须先独立验证认证与租户/资源边界、固定发布 persist 完整清单、attempt 全部已确认 R，以及各实际输入与 receipt 成员；在同一权威修订/受保护裁决快照中验证登记当前信任仍有效。origin_id 是服务已验证的完整 CanonicalOrigin 符号，覆盖 tenant/account/job/attempt、发布定义、persist step/ordinal、entity、规范 source 和 registration/revision；本层只比较它及显式登记修订/信任代次，不凭符号格式证明这些事实。缺少此调用前提不得调用本层取得成功资格。无 trusted 布尔或任意 facts 字典。epoch 相等只检查快照内一致，不证明当前信任、撤销时效或来源真实性。

member_ids 是服务已独立核验的标准输入 occurrence 身份，作用域为 registration_id/revision；不是业务主键或内容 hash。同内容的两行必须具有不同 occurrence，均须覆盖。一个 registration 被两步引用时，两步各自覆盖完整输入，不能跨 persist 全局去重。receipt 重放必须由调用方归一成同一权威 receipt，不新增成员。receipt 中 member_ids 必须来自其已实际摄取的成员，不能将声明输入复制成摄取证据。

## 2. 冻结候选 API 与形状

仅标准库；模块 `shadow_rpa.execution.persist_coverage`：

```python
assess_persist_coverage(
    persists: object, receipts: object, outputs: object, *, member_budget: object
) -> PersistCoverageDecision

@dataclass(frozen=True, slots=True)
class PersistCoverage:
    step_id: str
    receipt_ids: tuple[str, ...]
    input_count: int
    accepted_count: int

@dataclass(frozen=True, slots=True)
class PersistCoverageDecision:
    eligible: bool
    coverage: tuple[PersistCoverage, ...]
    error_code: str | None
```

三个位置参数均为原生 list，条目均为原生 dict；只能含下列精确字段（全部必需）。不接受 tuple、Mapping、dataclass、自定义子类、未知字段、非字符串键或隐式转换；每个列表元素都须完成形状校验，之后才进入关系校验。没有接收任意嵌套 JSON 的位置，环、共享容器的非法位置和非原生值均按形状拒绝；合法容器共享不单独拒绝。

| 输入 | 精确字段 |
| --- | --- |
| persists 条目 | step_id、origin_id、registration_id、registration_revision、trust_epoch、member_ids |
| receipts 条目 | receipt_id、step_id、origin_id、registration_id、registration_revision、trust_epoch、member_ids、accepted_count、inserted_count、updated_count、unchanged_count |
| outputs 条目 | step_id、receipt_ids、accepted_count |

step_id 为 `[A-Za-z][A-Za-z0-9_-]{0,127}` 的完整匹配；全部 *_id（step_id 除外）和 member_ids/receipt_ids 的元素为小写 `8-4-4-4-12` 十六进制 UUID 完整匹配。registration_revision/trust_epoch 为原生 int≥1，四种 count 为原生 int≥0；bool、float 和 int 子类均拒绝。member_ids/receipt_ids 为原生 list。整数不强制虚构生产最大值。

persists 按固定发布 persist 顺序给出，最多100项（沿 workflow 步骤上限）；receipts 是完整 R，最多1000项；outputs 最多100项，每个 receipt_ids 最多1000项。输入可以为空。member_budget 必须显式提供、原生 int≥0，由调用者资源策略选择；persists 与 receipts 所有 member_ids 长度之和不得超过它。该上限计引用次数，共用登记的两步与输入/摄取两个视图分别计入预算，不是业务 max_records 或新生产容量常量。长度先核对预算再扫描成员；本层只处理有界内存快照，不接收迭代器/无限流，也不负责 HTTP 字节限制或调用方分配内存。

## 3. 全阶段拒绝顺序

以下内部 code 不新增 HTTP/业务错误码。先完成整个阶段，才进入下一阶段；同阶段按表中文字列序、输入数组顺序检查。任一拒绝均返回 `PersistCoverageDecision(False, (), code)`，无局部覆盖输出，不回显输入值、未知键、路径、成员或异常。

| 阶段 | 规则与首错 code |
| --- | --- |
| 1 | 先按固定顺序检查 member_budget（原生 int≥0，拒 bool）、顶层 persists/receipts/outputs 是否原生 list 及数量上限（依次 ≤100、≤1000、≤100）。随后仅对原生 dict 条目中键精确为原生 str "member_ids" 且对应值确为原生 list 的字段读取 len：只迭代内置 dict.items，检查键的精确类型和值，不用查询/哈希未验证的键；按 persists 全部条目再 receipts 全部条目的顺序累计长度；不迭代成员、不校验成员值、不扫描其他字段。累计超过 member_budget 立即返回 MEMBER_BUDGET_EXCEEDED，即使别处条目、成员或字段格式错误。缺失/错误类型的 member_ids 不计入预扫描，留待本阶段后续完整结构校验。预算未超后，按 persists→receipts→outputs 顺序，且各条目按字段表列出的字段顺序，校验精确键、原生类型、UUID/count、列表长度和未知字段；任一形状错误返回 INVALID_COVERAGE_INPUT。此后才进入阶段2关系校验。 |
| 2 | 按 persists 条目顺序检查 step_id、再 origin_id 重复；随后按 receipts 条目顺序检查 receipt_id 重复；最后按 outputs 条目顺序检查 step_id、再各 receipt_ids 顺序检查重复：DUPLICATE_IDENTITY。此阶段不折叠任何重复。 |
| 3 | 按 persists 条目顺序，将每个 registration_id 首次出现的 registration_revision、trust_epoch、member_ids 集合与后续出现者比较；先 revision，再 trust_epoch，再集合。任一不同为 REGISTRATION_MISMATCH。比较集合不比较输入顺序，成员本身重复留阶段6拒绝。 |
| 4 | 依 receipts 条目顺序，先检查 step_id 已声明，再依 origin_id、registration_id、registration_revision、trust_epoch 顺序与对应 persist 完全相同；任一不符为 ORIGIN_BINDING_MISMATCH。不能借用其他 persist 的相同 source 或登记。 |
| 5 | 依 receipts 条目顺序，先检查 accepted_count≥1，再检查其等于 member_ids 长度，最后按 inserted_count、updated_count、unchanged_count 顺序检查分解和；任一不符为 RECEIPT_COUNT_MISMATCH。全 unchanged 合法；空 receipt 不合法。 |
| 6 | 按 persists 条目顺序，先检查该步输入 occurrence 不重复；再按 receipts 输入顺序检查归属该步的每个 receipt 内及 receipt 间 occurrence 不重复；最后检查其并集恰等于该步输入集，否则 COVERAGE_MISMATCH。重复/遗漏即使总数相等也拒绝，不按业务 ID/hash 去重。 |
| 7 | 先按 outputs 输入顺序检查其 step_id 集恰等于 persists 集；再按 persists 顺序，先比较每步 receipt_ids 集与 R_p，后比较 accepted_count 与该步 receipt 原 accepted 之和，否则 OUTPUT_MISMATCH。数组顺序无关，不允许输出包含其他步或未知 receipt。 |

通过后 coverage 按 persists 顺序；其中 receipt_ids 按 receipts 输入顺序复制为 tuple，input_count 是该步实际成员数，accepted_count 是 R_p 的权威和；eligible=True、error_code=None。输出只包含原生不可变标量、冻结 dataclass 与 tuple，不保留输入容器引用。函数不修改输入；调用期间调用方不得并发修改快照。之后修改输入不影响既有结果。阶段1完整结构校验的条目字段顺序为：persist step_id、origin_id、registration_id、registration_revision、trust_epoch、member_ids；receipt receipt_id、step_id、origin_id、registration_id、registration_revision、trust_epoch、member_ids、accepted_count、inserted_count、updated_count、unchanged_count；output step_id、receipt_ids、accepted_count。精确键集合校验先确认所有键都是原生 str，再检查键集合与该字段集相等；非字符串或未知/缺失键均为 INVALID_COVERAGE_INPUT。

## 4. 零、全集与证据边界

真实零是调用方已独立核验的合法空登记。此时该 persist 的 member_ids=[]，R_p 必须为空，输出 receipt_ids=[]/accepted_count=0；不能从缺失输入或无 receipt 推导真实零。缺少必需 member_ids 字段形状拒绝，非零输入配空 R 在覆盖阶段拒绝。无 persist 时仅 receipts=[]、outputs=[] 可满足本子门禁；仍不证明最终 verify。

完整 R 的单一 receipt 归属、固定 persist 全集和逐步精确覆盖一起核验；每步零/非零不单独授权成功。eligible 只表示覆盖子门禁满足，不授予 step.succeeded、attempt.succeeded、运行资格、外部 exactly-once、分页完整或业务正确。失败不撤销任何已摄取事实，也不处理 failed/uncertain 的有限安全元数据路径。

## 5. Ready、TDD 与未完成验收

草案须经主代理、独立测试与审查协调并记录冻结 SHA，确认上述 API 可实现且测试可独立表达。测试先编写行为测试并实际执行，观察由模块/API/覆盖行为缺失导致的 Red；收到独立 Ready 和该 Red 证据之前不创建业务模块。随后开发最小实现、运行相关回归，独立测试/审查再记录 Green 与风险。

计划覆盖正常多步/多批、同登记多 persist、同内容不同 occurrence、重复或缺失/异成员但等量、receipt 计数分解/全 unchanged、错误绑定/revision/epoch、缺失/额外输出、合法零/伪零、无 persist、1000/1001 receipt、预算边界、严格原生类型/未知键/尾换行/恶意键、拒绝优先级及深不可变/不修改输入。真实来源验证器、身份验证、HTTP、数据库原子性/竞争、完整 verify/complete、Agent/浏览器、商家 UAT、Docker 新构建与生产验收继续 planned/not_run；本地子范围 Green 不升级完整 AC。
