# S3.21 本地合成内容源独立验收计划

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-TEN-001、REQ-SEC-001、REQ-EXEC-001。依据 [ADR-0038](../adr/0038-local-synthetic-content-source.md)、[ADR-0037](../adr/0037-authoritative-manifest-publication-and-closure.md) D1–D8、[ADR-0035](../adr/0035-authoritative-content-read-boundary.md) 的读取义务。当前交付是有限合成源的验收设计及独立规格核对，未创建内容包、发布器、读取器、行为测试或合成行为 oracle；下列场景均 planned/not_run。现有回归实测另列[测试记录](../test-reports/s3-local-synthetic-content-source-2026-12-12.md)。

## 1. 目标与证据边界

验收对象是测试运行器固定 POSIX 根下独立 catalog 与 package 的三方对应：受控登记原始字节、manifest 原始字节及其声明的有序闭包、实际文件与行。成功只能说明同一 synthetic 输出修订在本地读齐并按冻结映射保留原值，不证明真实商家来源、分页结束、SourceAdmission、生产鉴权或见证事务。完整42条 AC/trace 不升级。

独立测试使用自己编写的预期清单与精确原始字节，逐 occurrence 列出顺序、原生类型、键序和 signed zero；不得调用被测发布器、读取器或已有 S3.18 模型生成预期结果。正例由受控测试发布器登记，负例通过明确故障点改变一种独立事实；不能仅设置 trusted/complete/count/hash 布尔或摘要决定结果。需要更改 manifest 字节且维持合法登记的正例，必须走新独立修订，不在旧 revision 上补造权威。

当前不冻结函数名、DTO、锁、生产 catalog 或 OS 凭据。实现前需另行冻结最小接口、结果是否可携带私有内容、内外错误映射、当前授权/trust 夹具接口及可观察故障点；只有该合同就绪后，才能写真实缺失行为测试并进入 Red。

## 2. 有限测试策略和显式预算

下表 P0 是本计划选择的**本地测试数值**，无任何生产默认或容量含义。每个未来用例必须完整记录实际 policy；未填写某项、用 bool/子类/float/负数/字符串替代原生非负 int，或由 Agent/workflow 放宽预算，均先拒绝且不开始读取。具体字段名以实现前冻结接口为准；时间按ADR使用整数毫秒，由单调纳秒时钟与budget×1,000,000直接比较。

| 预算项目 | P0 数值 | 计费与边界断言 |
| --- | --- | --- |
| 单个 catalog record | 8192 bytes | 文件 stat 预检和实际读取均有界 |
| 单个文件 | 16384 bytes | catalog/manifest/shard 均受适用单文件边界约束 |
| package 文件总量 | 65536 bytes | manifest 与所有 shard 各一次的逻辑尺寸；stat预检且首次实际读取核对 |
| catalog+package 实际累计I/O | 73728 bytes | 每次实际读取计费，包含catalog最终重读、稳定性核对与恢复重读；不能安排超出剩余额度的读取 |
| 目录项 | 64 | 目标键唯一相对项：catalog UUID目录/record，package UUID目录/revision目录/manifest/shards目录/所有实际分片；合法N分片为6+N |
| 文件数 | 18 | catalog record、manifest、全部 shard，不能只计 payload 文件 |
| occurrence/实际行数 | 128 | manifest 声明及实际解析分别受限，不能声明少量后无界解析 |
| payload 节点 | 4096 | 全部 occurrence 累计；含 dict 键节点，沿 ADR-0032 |
| payload 文本 | 16384 Unicode 码点 | 全部 key/value 字符串累计；不以 UTF-8 bytes 替代 |
| payload 深度 | 32 | 每个 value 根深度0 |
| 单个 payload int 幅值 | 256 bits | 按 abs(int).bit_length；bool 是独立类型 |
| 完整读取总时限 | 2000 ms | 单调时钟，定位至最终稳定性复核均计入 |
| 原 key 只读恢复次数 | 2 | 恢复没有新登记/重算/换 key 权限 |
| 恢复累计时限 | 500 ms | 同时受外层2000 ms读取时限限制 |

非零常规样本限2个分片、每片2行；分片ID与 occurrence 全不相同，至少两行 value 内容相同但 occurrence 不同。该样本结构为8个目录项、4个文件；合法零为6项、2文件，只有空 shards 清单及存在的空 shards/ 目录。固定根及共享祖先不计目录项，目标项最终复核不重复计结构项；不枚举其他key/revision/orphan，额外子项计入后再拒绝。共享祖先仅因无关发布发生mtime变化，不单独拒绝目标包。小树 `{'x':[None,3]}` 为5节点、1码点、深度2、整数幅值2 bits；两行累计10节点/2码点。文本另用同样码点数量但不同 UTF-8 字节长度的合成字符串区分两种预算。

首次逻辑尺寸与累计I/O必须分别手算。例如catalog为C bytes、manifest为M、分片合计S，初读至少C+M+S；若稳定性核对再次读取catalog，累计至少2C+M+S，不能继续声称只消耗C+M+S。每个未来用例必须记录接口实际规定的所有重读，按该完整序列构造累计恰限/超1；P0仅适用于连同重读不超过73728 bytes的小样本，不由前三项预算相加推断必定足够。

对每个预算单独构造0、恰限、超1三种边界，其余预算显式足够；需要恰限字节的文件用合法 JSON whitespace 调整并重新计算独立 manifest/catalog 字节，禁止放入违反格式的填充键。目录项、文件、occurrence 数量按独立手写集合计数。时间不用真实 sleep 或增大超时绕过失败：冻结的故障注入须能提供可控单调时钟，断言截止前/恰截止/超截止行为及最后一次稳定性复核仍计时。若接口未定义恰截止的比较关系，该边界仍为 Ready 缺口。

测试访问策略拟限运行器新建的专用临时目录：目录0700、文件0600，仅合成 UUID、固定占位主体与人工构造值。合成数据真实性由测试责任人及固定人工fixture来源保证，代码不承诺能从任意payload内容识别其是否真实商家记录或个人数据。计划不读取用户其他目录，不建立真实商家连接。临时包/catalog 在用例结束的 finally 清理，进程意外结束时由下一次同一测试运行器仅清理其自己登记的临时根；不扫描用户工作区。最终仓库证据只保留脱敏 code、用例ID、UTC、时长及输入身份，不保留 payload/原路径。该策略在实现 Ready 时须与目录句柄和发布规则一并冻结，当前未执行清理或创建目录。

## 3. 计划场景矩阵

下列编号是本切片局部场景，不替代 T-DATA-002-01 的真实 MySQL/outbox 事务验收。表中成功指完整 synthetic 读取可供后续处理，不能直接形成 SourceAdmission、见证或外部执行资格。仅标明可由冻结合同独立判断的预期类别；精确多错优先顺序需在实现 Ready 前冻结。

| 局部 ID | 合成安排及独立断言 |
| --- | --- |
| SYN-01 | 独立 catalog、合法 manifest、2分片4行逐项相符；按 ordinal/occurrence 读出4行，保留相同内容的两个独立 occurrence |
| SYN-02 | 扰动实际创建/目录枚举顺序；结果仍由 manifest ordinal/occurrence 决定 |
| SYN-03 | 每次只错 tenant/account/job/attempt/fencing/D/producer step/ordinal/output slot/source_kind/entity 中一项；请求无可见资源资格时统一 SOURCE_UNAVAILABLE，已读包内部绑定不符按冻结阶段拒绝，不返回部分内容 |
| SYN-04 | Agent 自报路径、package_id、trusted/complete/count/hash 试图改变固定槽；不能建立登记、选文件或扩大读取范围 |
| SYN-05 | 已提交成功 producer record 缺失、未成功、不同输出修订或仅 scratch 自述；拒绝，不能由同内容补足 |
| SYN-06 | catalog缺失/package已发布但未登记 orphan；不可读取，不把目录存在当登记提交 |
| SYN-07 | catalog/manifest/row 三处分别缺必需键、额外键、错type；布尔不能冒充整数，UUID大小写/尾LF/非标准形式拒绝 |
| SYN-08 | catalog/manifest 分别未知format/version、双方版本不一致；不猜映射，归入冻结版本阶段拒绝 |
| SYN-09 | 三种文件分别 BOM、非UTF-8、转义解码后重复键（如a与\u0061，含嵌套payload）、NaN/Infinity、尾随第二值；整包拒绝且诊断无内容 |
| SYN-10 | shard缺末LF、多余末空行、内部空行、CRLF、多个对象同一行或行 envelope 的 value 非object；整包拒绝 |
| SYN-11 | manifest缺片/额外片、重复shard_id/path、ordinal缺口/重排、空occurrences、空文件；不跳过坏片、不降级零 |
| SYN-12 | 实际目录缺文件、额外文件/目录、manifest缺失、shards目录缺失；与独立manifest逐项不符即拒绝 |
| SYN-13 | occurrence跨分片重复、等数量换身份、遗漏、额外行、行序调换；集合数/hash相同也不能代替精确序列 |
| SYN-14 | shard原字节变化或manifest SHA不符；失败不可用，不能在旧revision补digest/刷新catalog放行 |
| SYN-15 | payload原生 bool/int/float/null/string/list/dict；保留完整键序、数组顺序、未知payload字段、Unicode码点与-0.0；接受转义孤立surrogate并保留、合法转义pair解为对应码点，拒绝原UTF-8 surrogate编码；浮点按binary64最近偶数舍入，允许有限signed-zero下溢、拒绝溢出；-0整数映射为int0。不用True/1/1.0宽松相等替代类型对应 |
| SYN-16 | fractional/exponent转换成为非有限、整数超位数、嵌套/文本/行数超限；整组拒绝，不转默认值或截断尾项 |
| SYN-17 | 合法唯一零：已提交catalog、存在revision目录、合法空shards manifest、存在且空的shards/、绑定/hash及稳定性成立；输出零行 |
| SYN-18 | 无目录、无catalog、无manifest、无权限、空查询、未开始、解析失败、预算耗尽分别冒充零；全部拒绝且不能输出合法空快照 |
| SYN-19 | 零清单下额外文件、空shard文件、count/empty替代字段或未知版本；均非唯一真零 |
| SYN-20 | 合法零只给后续配置核验；non_empty仍失败，不能把零读取成功解释为业务verify或count/required_fields必定通过 |
| SYN-21 | 根/中间目录/manifest/catalog/shard任一级symlink、绝对/..路径、hardlink或子目录代替普通文件；安全的临时FIFO/socket fixture与非普通文件类型探针分列，不创建特权device节点。验证不跟随、不因特殊文件阻塞、不读取根外诱饵；不具备安全实测条件的OS分支明确not_run |
| SYN-22 | 不具备目录句柄/no-follow能力的平台；该source disabled，不降为realpath前缀检查 |
| SYN-23 | 定位/打开/流式读/终复核处分别替换inode、改变size/mtime/ctime、增删目录项或替换catalog原字节；整组丢弃，SYNTHETIC_SNAPSHOT_CHANGED按冻结阶段返回 |
| SYN-24 | 旧前半片+新后半片、同字节不同revision或hash匹配但catalog被替换；不得拼接为一个成功快照 |
| SYN-25 | stat size先超限、实际增长越限、文件数/目录项/manifest声明过多；在对应分配/读取前拒绝，实际重读仍累计，不以stat替代流量预算；安全多项枚举达到上限即停止，不能listdir全量后检查 |
| SYN-26 | P0的每一预算缺失/类型非法/0/恰限/超1，跨片累计以及一个预算不能抵扣另一个；预算失败不给部分rows |
| SYN-27 | 有发布权限无读取权限；有读取权限无发布权限；权限由外部控制面决定，historical authorization_revision不替代当前资格 |
| SYN-28 | publisher/catalog/format任一当前trust缺失或撤销；即使主体当前可读取且历史登记曾受权，仍拒绝新候选 |
| SYN-29 | 读取中授权或trust revision变化；最终复核拒绝，不沿用最初通过；历史catalog/包不追写 |
| SYN-30 | 成功读取先完成再撤销，以及撤销先发生两种顺序；不追改既有合成事实，后继新候选仍重新核验当前门禁 |
| SYN-31 | 同key同完整事实重放复用原不可变登记；不同manifest/绑定/publisher等任一事实冲突，拒绝且不覆盖已有文件/登记 |
| SYN-32 | 两个并发发布尝试使用同key，分别同事实/异事实；不覆盖原最终目录或暴露半份catalog，失败方不得任选赢家或换key刷新事实 |
| SYN-33 | 完整临时包未发布、最终包有但catalog未提交、catalog写入中断、提交响应丢失四故障点；未知状态拒绝当前候选并停止新动作，不能一次not_found证明未提交 |
| SYN-34 | 原key有界只读核对：已提交同事实复用；已提交异事实冲突；尚不能确定保持未知；仅充分未提交证明+当前普通门禁俱全才能裁决retry_original |
| SYN-35 | 恢复次数/累计时间/外层读取期限分别耗尽；不换key、不发布新revision、不修改文件、不无界自动循环 |
| SYN-36 | 无关来源/其他输出修订合法变化；不单凭无关事件使当前局部快照失效；成功候选/complete的更外层门禁仍独立 |
| SYN-37 | 路径、payload、hash、异常文本中放入可识别合成诱饵；日志及失败结果仅允许冻结脱敏字段，不泄漏行内容、路径、字段名、digest或异常repr |
| SYN-38 | 成功/失败/取消/故障注入后只保留脱敏证据，测试自身临时目录按已冻结清理规则销毁；发布器拒绝固定受控根之外的路径及不受控输入。测试责任人审核fixture全为人工合成，不宣称程序能识别任意payload是否来自真实商家/个人 |

同一code覆盖多种内部缺陷时，不伪称可以从公开结果区分其内部先后。文件系统阶段测试须有可观察的打开/读取次数、拒绝后零进一步I/O及原字节/登记不变证据；单看最终False不能证明禁止路径没有先被读取。涉及当前授权/trust、目录替换和发布竞争的案例须用受控屏障插入确切阶段，不能依赖随机调度或碰运气改文件。

首错按已修订ADR的实际有界阶段发现：政策→固定scope/当前资格→catalog→manifest→分片ordinal/行序→最终稳定性/当前资格；各访问/分配前检查适用预算。不得为寻找代码列表中更早的错误继续扫描被拒包。初始无效内容与建立有效事实后的变化分开测试；同一步多故障精确映射仍待最小接口冻结。有界反序列化需观察构造前限制：未知schema字段下深嵌套、超长数字词法、超深payload、超过剩余额度的容器/行，都不得先构造完整对象再交纯层预算检查；metadata int不套用payload bit预算，但受严格类型/值与原始字节界约束。此处提出可观察验收义务，不指定尚未冻结的parser API。

## 4. 实现前 Ready 清单

- v1 catalog/manifest/JSONL 每个字段的精确type/UUID/数字/字符串语义，转义surrogate与数字转码边界，以及格式失败/预算失败/变化失败的阶段顺序可独立判定。
- 目录项/文件数/重复复核与实际字节计费、时间单位与恰截止、整数预算适用范围、分配前检查方法已无歧义。
- 发布的最终目录不覆盖保证、catalog完整可见提交点、已存在同事实/异事实判定、orphan与提交未知原key核对有明确最小接口与故障点。
- 固定D/producer定位、外置当前授权/trust、登记与读取资格、读取中与最终核验的接口/结果约束及测试夹具已冻结；不能用包内字段创建权限。
- POSIX能力/no-follow/普通文件/单链接、有限枚举/读取、流式解析和稳定性检查的支持范围已核验；没有此支持的平台保持disabled。
- 本地数值策略、synthetic-only数据、访问权限、销毁、证据采集和脱敏规则已冻结，开发/测试/审查明确分离写范围。

前述精确最小接口与环境夹具尚未定义，本轮不宣布发布器/读取器实现 Ready；技术规格评审通过不越过该门禁。后续主代理记录冻结身份后才编写独立行为测试、实际观察缺失行为 Red、授权有限实现、执行独立 Green/Review。基础文件/环境错误不得计为业务Red。

## 5. 执行和报告方式

未来每个实际用例记录：ID、固定需求链、catalog/manifest/包修订身份、明确policy、仅合成数据声明、预期脱敏code或成功行/类型/顺序、故障插入阶段、实际退出/结果、UTC及耗时、执行前后必要输入身份与无意外写入核对。原始失败保留，不删除断言、跳过失败或改预算掩盖缺陷。当前没有创建上述实际用例，不能把表格38组场景写成38项通过。

真实平台D1–D8、生产身份/凭据/保留策略、SourceAdmission、R_p持久全集、物理事务/锁/CAS/MySQL并发/崩溃、HTTP/Agent/浏览器、完整verify/complete/checkpoint、商家UAT、Docker新构建和生产验收仍planned/not_run。现有回归只证明其原有代码与规格范围。
