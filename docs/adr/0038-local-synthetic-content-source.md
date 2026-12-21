# ADR-0038：本地合成原件与受控清单内容源

状态：技术决策草案，范围已选但等待独立 Ready/审查；日期：2026-12-12。S3.21 只覆盖本地、合成、开发测试内容源，不代表真实商家或生产来源就绪。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。本文不新增 src、API、wire、Schema、DSL、依赖、基础设施或生产配置；完整42条 AC/trace、真实 MySQL/并发/崩溃、Agent/浏览器、商家 UAT 和生产验收仍 planned/not_run。

## 1. 决策和范围

按 [ADR-0037](0037-authoritative-manifest-publication-and-closure.md) D1–D8，本轮选择一个可在开发机上实际核验的 synthetic source：**本地内容包（content package）加独立测试目录受控 catalog**。控制面测试发布器可以创建测试用内容包和 catalog 登记；读取器只读取服务端固定的测试 catalog 记录及其绑定的本地文件，不能读取 Agent 自选路径、工作区任意文件或测试 fixture 自报的权威标记。

该选择只为获得可复现的本地原件/清单闭包证据，服务 D3/D4/D5/D6/D8 的有限合成验收。catalog 是未来真实服务必须建立的**信任边界**：在本 ADR 中由测试发布器以受控、可审计的本地操作管理，但其主体、权限、证据信任、撤销、持久化和并发语义尚不是生产实现。测试 fixture 只对本文定义的 synthetic 目录和内容包有效，不能证明平台来源、商家后台分页、真实凭据、外部存储一致性或生产容量。

不选择、不假设以下能力：商家或平台原生 manifest、云对象存储、签名/证书/密钥、远程分页根、生产 catalog、默认保留期限、生产资源数字、租户业务授权、浏览器实际输出或任何外部 source root。不存在独立 catalog 记录、固定本地根和已登记的 synthetic 包时，相关路径保持 disabled/planned_not_run。

## 2. 合成源的受控身份

### 2.1 内容包、catalog 和发布器

本地内容包是由测试发布器在专用 synthetic 包根下创建的一组不可变文件。测试运行器独立配置 catalog 根和 package 根；两者不是从 Agent/工作流参数派生的目录。catalog 是与内容包目录分离的受控登记目录；登记按 package UUID 和正整数 revision 唯一定位，只引用 package 根内推导出的相对目录，不接受绝对路径、.. 穿越、符号链接逃逸或运行时从 Agent 输入拼接路径。发布器是测试控制面角色，不是 Agent、浏览器 worker、重算器或被测业务步骤。

catalog 的每条 synthetic 登记按第3节精确 JSON v1 记录，绑定：测试租户/账号/作业/attempt/历史 fencing、固定 D 标识、成功 synthetic producer record、step_id/ordinal、输出槽、sourceKind/entity、包身份/revision、manifest 身份/revision及原始字节 SHA-256、格式版本、发布器主体/实现版本、登记时授权 revision，以及由独立测试控制面维护的当前操作授权和证据信任状态。登记文件是外置于 package 根的独立事实；manifest 中重复的输出绑定须与 catalog 记录及固定 D/producer record 相符，实际分片文件再分别与 manifest 相符。本文冻结 synthetic catalog JSON 文件形状，不规定生产 catalog 数据库或凭据实现。

Agent 提交的 path、manifest、complete、trusted、count、hash 或 package id 都不能创建或替换 catalog 登记；Agent 只能触发一个已由固定 D 定位的测试读取请求。生产者生成的本地包也必须先由测试发布器登记并通过独立闭包检查，才能进入读取路径。读取器不得从被测输入值反推出清单并把结果重新登记为权威。

### 2.2 D1/D2/D7 的合成边界

在本地 synthetic 范围内，D1 的发布/登记事实来源定为“专用测试发布器写入并提交的 catalog 登记”，其作用域仅是明确列出的 synthetic 测试租户、账号、attempt、D、输出槽和内容包 revision。D2 的发布和读取资格由控制面测试身份在每次登记/读取时分别核验；测试身份的操作授权与 catalog/格式证据信任是两个独立事实。D7 的当前证据信任只针对该测试发布器版本、catalog 记录版本和 synthetic 格式实现版本，撤销任一版本会阻断其后的新候选。

这些是**合成测试决策**，不是生产身份、真实凭据或跨租户授权方案。测试发布器无权发布真实商家内容，也不能把本地 catalog 的 trust 传递给 SourceRootPolicy、RecomputeAuthority、SourceAdmission 或任何真实来源。权限撤销仅阻断尚未提交的合成登记/读取/候选；已提交的测试事实按既有历史边界保留，后续新候选仍需重核当前信任。

## 3. 精确包和清单合同（仅 synthetic）

### 3.1 固定格式和身份

本地内容包 v1 的根目录固定为 package 根下的 package UUID/revision 子目录，且包含且仅包含 manifest.json 与 shards/ 目录；shards/ 中只允许 manifest 列出的 regular files。catalog record 本身放在独立 catalog 根，以 package UUID/revision 作为唯一登记键，不能放进 package 目录充当自己的外部权威。格式版本必须与 catalog/manifest 精确相等，未知或不兼容版本拒绝。

manifest.json 是 UTF-8 JSON 单一对象：禁止 BOM、重复对象键、NaN/Infinity、尾随第二个 JSON 值和非 UTF-8 输入。重复键按 JSON 转义解码后的字符串判定，不能把 `a` 与 `\u0061` 当作不同键。其键集合必须精确为 format、format_version、package_id、package_revision、manifest_id、manifest_revision、output_binding、shards；format 固定为 shadow-rpa.synthetic-package，format_version 为整数 1。package_id、manifest_id 是小写标准 UUID，package_revision 是正的原生 JSON 整数，manifest_revision 是新的小写标准 UUID。本文所有整数位置均拒绝 boolean、fractional/exponent number，不能以 Python 的 True==1 或 1.0==1 放行；UUID 均为完整小写 `8-4-4-4-12` 十六进制串，不接受尾 LF、trim 或 UUID 自动规范化。output_binding 是下表所列精确对象，所有字段均必需，并须与独立 catalog record 及固定合成 producer record 逐字段相等：

| 字段 | v1 约束 |
| --- | --- |
| tenant_id, account_id, job_id, attempt_id | 非空原生 JSON 字符串，精确匹配合成控制面固定资源身份；job_id/attempt_id 按现有合同使用 UUID |
| fencing_token | 原生 JSON 字符串，精确符合 ADR-0018 且等于 producer record 的原 attempt 历史 token；当前读取资格另行核验，manifest 自述不授予 fencing |
| definition_id | 非空原生 JSON 字符串，精确定位控制面固定的不可变发布 D 身份/版本；不接受可变名称或客户端自选值 |
| producer_step_id, producer_step_ordinal | step_id 为原生 JSON 字符串，完整符合固定 D 的步骤 ID 规则；ordinal 为非负原生 JSON 整数，两者精确匹配已提交成功的合成 producer record |
| output_slot, source_kind, entity | 非空原生 JSON 字符串，精确匹配固定 D 中的输出槽和适用 source/entity |

shards 是按 ordinal 严格递增且从0连续的数组。每项键集合精确为 shard_id、ordinal、path、sha256、occurrences：shard_id 是小写 UUID；ordinal 是非负整数；path 必须精确为 shards/<shard_id>.jsonl；sha256 是该文件原始字节的64位小写十六进制 SHA-256；occurrences 是小写 UUID 数组且非空，顺序就是该分片内行顺序。分片 ordinal 顺序定义跨文件拼接顺序。重复 shard_id/path、重复 occurrence、空分片、空文件、额外键或字段类型偏差均拒绝。SHA-256 只核对 catalog/manifest 所绑定文件的原始字节完整性，不建立发布权威、来源真实性或全集完整性。

每个 shard 文件为 UTF-8 JSON Lines：每行一个 JSON 对象，键集合精确为 occurrence_id 与 value；occurrence_id 为小写 UUID，value 必须为 JSON object。行顺序与 occurrences 数组逐项完全相等。文件必须以单个 LF 结束，不允许空行、CRLF、BOM、重复键、尾随数据或其他编码；行内对象前后仅可有 JSON 的 SP/HT 空白，不能有未转义的控制字符。payload object 按 JSON 文本中出现的键顺序构造；数组保留顺序。payload 只含 ADR-0032 已允许的原生 JSON 对应值：object→dict、array→list、string→str、integer→int、finite fractional/exponent number→finite float、boolean→bool、null→None。字符串按 JSON 转义解码，保留码点；允许以转义形式出现的孤立 surrogate，合法转义 surrogate pair 解为对应码点，原始 UTF-8 字节中的 surrogate 编码拒绝。有限浮点按 IEEE-754 binary64 最近偶数舍入解码并保留 signed zero，溢出到非有限值拒绝；下溢为有限 signed zero 允许。整数词法 `-0` 解为原生 int 0，不承诺保留数字文本拼写。上述映射不是保留任意精度十进制文本；解码后的原生类型/值/键序才是 ADR-0036 的对应输入，不再 normalize、数值提升或默认替换。显式整数幅值位数预算只约束 payload int；所有数字词法的构造仍受原始字节和有界解析约束。未知对象或解码后重复对象键均拒绝。

package UUID 是受控 synthetic 输出槽标识；package revision 是其正整数不可变快照序号。v1 不单独发布 file revision：包内每个文件身份/字节都由 package UUID+revision+固定相对路径共同定位。manifest_id/manifest_revision 是每个包快照唯一的新 UUID。任一数据文件字节、manifest 字节、文件/分片/occurrence 集合、绑定或顺序变化，都必须分配从未使用过的 package revision 与 manifest UUID，写入新目录，不能复用、就地修改或让两个 manifest 指向同一 package revision。revision 不要求跨 package 比较。sha256 不替代 revision。

catalog v1 每条登记是 UTF-8 JSON 单一对象，禁止 BOM、解码后重复键、NaN/Infinity、尾随值；键集合精确为 catalog_format、catalog_format_version、registration_id、package_id、package_revision、manifest_id、manifest_revision、manifest_sha256、format_version、package_relative_path、output_binding、producer_record_id、publisher_id、publisher_version、authorization_revision_at_publish。catalog_format 固定为 shadow-rpa.synthetic-catalog，catalog_format_version 与 format_version 均为原生 JSON 整数1；registration_id、package_id、manifest_id、manifest_revision、producer_record_id 均为小写标准 UUID；package_revision 为正的原生 JSON 整数；publisher_id、publisher_version、authorization_revision_at_publish 为非空原生 JSON 字符串，逐项等于独立测试控制面冻结的主体、实现版本和发布授权 revision，不能仅凭字段非空成立。package_relative_path 必须等于 {package_id}/{package_revision}，其中 revision 使用无前导零的正十进制表示；manifest_sha256 为 manifest.json 原始字节的64位小写十六进制 SHA-256；output_binding 按上表精确匹配 manifest、固定 D 及 producer record。登记文件存为 catalog 根下 {package_id}/{package_revision}.json。目录/文件内容及 catalog 根访问权由本地测试控制面维护，不接受 fixture、Agent 或业务步骤在执行中写入。

current authorization 与 evidence trust 不写在不可变 catalog record 中，也不由 record 内的 authorization_revision_at_publish 代替。测试控制面独立维护其当前主体 scope、授权 revision 及发布器/catalog/格式证据信任 epoch/state；读写每次核验当前值，提交前再核验相关值未变。该控制面是本地 synthetic 的信任锚，而不是经本文证明安全的生产 catalog。

### 3.2 完整文件与 occurrence 顺序

发布器先在同一 package 根的临时目录完整写入 package/revision，重新读取并验证 manifest、每个 shard 的 SHA-256 和 occurrence 闭包；之后以**不可覆盖的原子发布**将完整目录置于从未存在的最终 package/revision 路径。普通可能覆盖既有空目录的 rename、先查不存在再覆盖均不满足该义务。catalog record 同样先在其最终目录中的私有临时文件完整写入、校验并关闭，再以不可覆盖的原子发布使最终名称可见；不能先独占创建最终文件再逐字节写入，让读者看到半条已登记记录。当前授权/trust 的末次核验与发布生效须在测试控制面同一受保护裁决边界有序进行，不能把“先检查、后无保护发布”当原子资格。具体平台原语、序列化和故障注入须后续 Ready 实测；不支持该能力的平台保持发布路径 disabled。

catalog 最终名称的完整记录原子可见是本地登记生效点；目录已发布但 catalog 不存在时属于不可读取 orphan。临时文件/目录与 orphan 不可由读取器修补、采用或自动重新登记。目标键目录定位不枚举其他 package/revision，不要求整个专用根没有其他包或正在发布的私有临时项。登记重放同一 key/同一事实复用原记录；同 key 异事实为冲突，不覆盖。该流程只冻结本地可见性顺序，不声称断电持久性、跨进程事务或跨文件系统原子性；失败或状态未知时保留原 key，按第4节拒绝候选并只读核对。

读取器先由固定 D/合成 producer record 定位 catalog 键，再核验当前授权/信任；它不枚举或采用 Agent 给出的路径。读取顺序由 manifest 的分片 ordinal 和 occurrences 顺序决定，不受文件系统目录枚举顺序影响。

一次读取只有在下列集合逐项相等时才形成“完整 synthetic 读取”：catalog 登记的 manifest identity/revision/SHA-256 与包中的 manifest 原始字节；manifest 分片全集与 shards/ 目录实际项全集；每个分片实际文件 SHA-256 与 manifest；manifest occurrence 序列与 JSONL 行实际 occurrence 序列；每个 occurrence 只出现一次并归属于唯一文件/ordinal；输出绑定与固定 D/producer record；package/manifest/files 的身份和修订在读取期间保持一致。shards/ 目录不得有额外文件/子目录，package 根不得有其他文件/目录。缺文件、额外文件、重复/遗漏 occurrence、不可读文件、hash 不符、混合 revision、解析失败或绑定不符，均使整组读取失败，不丢弃坏项、不拼接旧新 revision。

本 ADR 的 synthetic 测试目标是 POSIX 本地文件系统。读取器必须从测试运行器固定根目录句柄出发，逐级打开目录；每级目录和文件均禁止 symlink，目录必须为目录，文件必须为 regular file 且链接数为1。打开文件前以不跟随链接的类型检查拒绝 FIFO/socket/device；打开时同时采用 no-follow 与不会因 FIFO 等替换而阻塞的方式，再以 fstat 确认同一 regular file，不能仅在可能阻塞的 open 之后检查类型；目录项 stat 与最终文件句柄的身份也须一致。仅检查 realpath 前缀不够。不能使用这些受控定位/打开语义的平台保持该 source disabled。每个打开文件以 fstat 记录 device/inode/size/mtime_ns/ctime_ns，目录以不跟随链接的 stat/fstat 身份检查；读取前后复核目标路径仍指向该句柄、元数据、包/shards 目录项集合和 catalog record 身份/原始字节。不得因持有旧目录句柄就忽略目标路径被替换。每个文件按块读取并即时计实际字节及 SHA-256；manifest 中的 digest 校验其内容。catalog/manifest/shards 任一变化、身份替换、revision/hash 不符或目录项变化，统一丢弃整组快照。SHA-256 在此仅作为本地字节完整性校验；信任仍依赖测试控制面独占写入 catalog 根和包 revision 发布后不变的约束。拥有同一 OS 用户任意写权限的恶意主体不在本 synthetic source 的安全保证范围内。

测试发布器必须在登记前独立检查 manifest 对本地文件的闭包；读取器仍要重新读取并核对，而不能只相信发布器保存的 complete 标记。catalog 与 manifest 的关系不能由“读取到的文件列表和自身相等”自证；catalog 登记、manifest 内容和实际文件是三组可独立比较的事实。这个本地文件系统闭包证明只说明该 synthetic 根内读齐，不说明任何商家或远程平台全集。

### 3.3 唯一真实零表示

本 ADR 为 synthetic source 规定唯一真实零表示：catalog 已提交登记的 package/revision 目录存在，合法 manifest 中 shards 为精确空数组，shards/ 是存在且无子项的目录，manifest 声明完整闭包由空数组定义，catalog 与 manifest revision/绑定/hash 均匹配。读取器完成授权、目录项、revision、manifest 字节和稳定性核验后才可判定零。不允许额外 empty/count 字段。零包必须有独立 manifest/catalog 登记事实，不能通过目录不存在、glob 无结果、一次空查询、无权限、解析错误、读取未开始、预算耗尽或发布器未提交来表示。

零包可以进入 required_fields/count 等后续配置核验；声明 non_empty 的路径仍按 ADR-0032 返回空内容失败。任何非零包只要有一个缺失/不可读/额外文件或 occurrence 不完整，就拒绝整包，不能降级为零。D5 的零语义仅适用于该 synthetic 格式，不推断其他 source 类型的空集表示。

## 4. 冲突、并发和当前资格

同一 synthetic 登记身份、package revision、manifest revision、文件/occurrence 闭包和发布器事实完全相同的重复请求，按 ADR-0031/0035 的既有基线复用原不可变事实；同一身份出现任一不同事实即冲突，拒绝候选，不能 last-write-wins、覆盖 catalog、在原 revision 上修改文件或换标签刷新 Admission/见证。新 revision 必须由测试发布器以独立新输出事实提交，不能用新 key 掩盖旧冲突。

登记发布状态或后续候选绑定提交状态未知时，当前候选立即拒绝；本地读取本身不创建持久提交事实。不能凭一次 not_found、进程退出或目录未见而声称未提交，也不能改用新 key 或重新发布同一输出。只可沿 ADR-0031 §6 保留原 key 做有界只读核对，只有充分证明未提交且当前 synthetic 普通门禁仍有效时，才可对原请求作 retry_original 裁决。这个恢复规则不授权无限重读、换包、修改文件或补造 manifest。

权限和证据信任必须分别重核：测试身份当前没有登记/读取 scope 时拒绝新操作；catalog、manifest 格式或发布器版本当前 trust 被撤销时，拒绝依赖它的新候选，即使历史登记曾有写权限。仅停止测试发布器后续写入不自动改写已提交历史；撤销精确 catalog/格式证据信任才阻断依赖该版本的新绑定。任何本地 synthetic 事实都不能绕过租户、账号锁、attempt/fencing、D/step 准入或 ADR-0031 的 SourceAdmission/重算权限。

## 5. 有界读取、恢复和 synthetic 数据保护

本地读取必须先取得测试运行器受控配置中的有限边界；不允许 Agent 或 workflow 自选或放宽。每次读取必需显式提供下列原生 int≥0 的上限，无默认值，bool/子类/float/负数均非法，缺失/类型错误/超限前无法配置均禁用本次读取：单个 catalog record 字节、单个文件字节、package 文件总字节（含 manifest 与所有 shards）、catalog+package 实际累计 I/O 字节、总目录项数、文件数、occurrence/行数、payload 节点数、payload 文本码点数、payload 深度、单个整数幅值位数、读取总时限、恢复次数和恢复累计时限。两个时限的单位均为整数毫秒，以单调纳秒时钟与 budget×1,000,000 比较，不取整后延长额度；其他计数单位按下段。各具体数值由本地测试策略提供且每个测试用例记录所用数值；它们不是生产默认、服务容量或商家规模承诺。

预算按以下方式计费，不能由摘要或声明 count 替代：

- 单 catalog 字节上限约束该 record；单文件上限约束 catalog、manifest 和每个 shard；package 总字节约束 manifest+shards 各文件一次的逻辑尺寸。打开/解析前检查安全 stat size，并在首次读取时按实际字节核对逻辑尺寸；声明尺寸不能代替实际读取。catalog+package 实际累计 I/O 上限对本次操作中每次读取到的每个原始字节计费，包括 catalog 最终重读、稳定性核对和任何恢复重读，不因同文件重复读取而豁免。读前不能安排超过剩余 I/O 额度的读取，额度耗尽且尚不能证明 EOF/完成时整组拒绝；后续最小接口须暴露可独立核验的计费方式。
- 目录项按两个固定根之下与目标键有关的**唯一相对项**计一次：catalog 的 package UUID 目录及 revision.json；package 的 package UUID 目录、revision 目录、manifest.json、shards 目录和其全部实际子项。合法 N 分片包共6+N项，文件数为2+N。固定根及其共享祖先不计，重复定位/最终复核不重复计结构项。非预期文件/目录同样计入后再作闭包拒绝；不枚举固定根或 package UUID 目录中的无关键、其他revision或orphan。只对目标 revision 包根和 shards 做有界逐项枚举，不能先 listdir 全目录后才查数量。目标路径链核对 device/inode/类型及目标子项仍绑定原句柄；包根/shards 还核对稳定元数据和完整项集合。无关包发布引起共享祖先 mtime 变化不单独构成目标快照变化。
- manifest shards 数量先受文件/目录项剩余额度约束，occurrences 受行上限约束，须在构造完整列表前逐项检查；实际 JSONL 行数再次累计且与 manifest 完全一致。payload 节点/文本/深度/整数预算严格沿 ADR-0032 的 node、Unicode码点、root depth=0 与 int.bit_length 语义跨全部 occurrence 累计，不能先构造超限完整树再调用纯函数。metadata 整数不使用 payload bit预算，但必须严格满足本节类型/值合同及原始字节上限；其字符串/整数构造不得隐式依赖解释器默认限额作为已定义政策。catalog/manifest 解析须按固定 schema 逐项限制容器深度/形状，拒绝未知字段的任意深嵌套；payload 解析须按预算有界构造。不能无界递归解析、先 json.loads 巨大嵌套对象后再检查、先建 manifest 全量展开副本或无界整行缓冲。具体迭代/token解析机制、数字构造上界和深度拒绝的可测证明须在后续实现 Ready 冻结。
- 读取总时限从根目录定位开始至稳定性复核结束，恢复有独立次数及累计时限，且受同一外层总时限和累计 I/O 额度约束。总时限为0时不启动文件操作；恢复次数或恢复时限为0时不进入恢复循环。每次有界读取、解析步和最终核对前后检查时间，不启动已超时的新步骤。该检查不声称可抢占任意阻塞系统调用或故障文件系统；仅启用经能力验证的本地文件系统路径，非阻塞打开规则不得省略，硬期限隔离/中止机制若被目标接口要求仍须独立 Ready。

任何超限、截断、解析错误、目录变化或 revision 不稳定都使整组候选不可用，不采样、不截断、不把部分内容当完整。当前本地配置缺具体预算数值时，ADR 仅为预算类别和计费决策，不授权实现或执行读取测试。

诊断只使用下列内部固定 code，不输出路径/行内容/字段名/值/摘要/异常 repr，也不新增 HTTP/wire：INVALID_SYNTHETIC_READ_POLICY（预算缺失/非法）；SYNTHETIC_SOURCE_UNAVAILABLE（初始登记不存在、资源不可见或请求 scope 不符，统一避免目录枚举）；SYNTHETIC_TRUST_UNAVAILABLE（初始当前发布/格式/catalog 证据信任不可用）；SYNTHETIC_FORMAT_UNSUPPORTED（合法读取到的版本或格式不支持）；SYNTHETIC_BUDGET_EXCEEDED（任一显式资源边界）；SYNTHETIC_PACKAGE_INVALID（初始 schema、字节编码、hash、目录闭包或 occurrence 不匹配）；SYNTHETIC_SNAPSHOT_CHANGED（建立初始有效事实后读取/最终重核时 catalog、授权、trust、目录项、inode/stat 或 revision 改变）；SYNTHETIC_REGISTRATION_CONFLICT（同一 catalog key 的异事实）。这些代码列表不是需要额外扫描全包才能满足的全局排序：先政策，再固定scope/当前资格，再按 catalog→manifest→分片ordinal→行序执行有界读取、格式/闭包核验，最后完成稳定性/当前资格复核。任何阶段访问/分配前均先检查其预算，实际发现首个拒绝即停止，不为寻找“优先级更高”的后项继续读取。初始无效事实与已建立事实后的变化按上列区分；同一步多故障及精确调用映射仍须最小接口 Ready 时冻结。发布冲突只用于登记写阶段。外部响应可将多个内部拒绝折叠成既有公共错误，不得扩大暴露面。日志仅可保留 code、UTC/耗时、测试 run id 和经授权的 opaque registration id。

恢复只允许对原 key 进行有界只读核对，遵守 ADR-0031 §6；没有有效预算时不启动自动循环。恢复过程不得修改包、manifest、catalog 或生成新 revision；测试发布器若需修正数据，必须创建新的独立 synthetic package revision 并重新登记。读取、核对和失败诊断只保留脱敏代码/引用，不输出完整 payload、凭据或任意异常 repr。

本 ADR 的包、catalog 和日志仅允许合成数据。测试发布器不得写入真实商家记录、生产凭据、Cookie、个人数据或未经授权的导出；专用 synthetic 根、catalog 和测试产物需有明确的本地访问边界、清理/销毁规则和审计记录。具体目录权限、保留时长、加密、备份和生产数据分类由数据保护/安全责任人在真实服务 Ready 前另行裁定；没有裁定时，禁止把真实数据放入该路径。

## 6. 与 ADR-0037 D1–D8 的决策映射

| ADR-0037 项 | 本 ADR 的 synthetic 决策 | 仅对该范围有效的验收证据 | 未完成/失败时阻塞 |
| --- | --- | --- | --- |
| D1 来源事实 | 专用测试发布器提交独立 catalog 登记；固定 synthetic scope | 发布器主体版本、catalog 登记、包/manifest 身份和责任人审计记录 | 合成包不进入权威读取路径；真实来源仍 disabled |
| D2 授权 | 测试身份的登记/读取 scope 与 Agent 输入完全分离 | 越权、跨租户/attempt/slot、Agent 自封 trusted/complete/path 负例 | 新登记/读取/候选拒绝；不影响给定值纯层 |
| D3 格式/修订 | 版本化包目录、manifest、package/manifest revision及固定相对文件身份；不另设 file revision；未知版本拒绝 | 正反格式样例、revision 变更和不可变性证据 | 该格式所有读取/适配阻塞；其他已定义纯层不受影响 |
| D4 闭包 | manifest 分片/文件/occurrence 全集与实际本地文件逐项核对，顺序固定 | 漏/额外/重复/混版/不可读/顺序变化案例及本地重读证据 | synthetic 非零和零读取均阻塞；给定值纯层不受影响 |
| D5 真零 | 唯一空 manifest + 零文件闭包 + 已提交输出登记 | 零包正例及无目录/空查询/错误/预算耗尽假零负例 | **仅阻塞 synthetic 零成员路径**；非零 synthetic 读取不因 D5 单项失败阻塞 |
| D6 唯一性/冲突 | 同事实复用；异事实拒绝；未知提交保留原 key 有界只读恢复 | 重复、异事实、并发和提交未知的裁决记录 | 新登记持久化/候选绑定阻塞；既有可核验事实按既有边界读取 |
| D7 当前信任 | 测试授权与 catalog/格式/发布器证据信任分离，撤销阻断新候选 | 授权撤销、trust 撤销及两种先后顺序案例 | 相关新候选阻塞；历史合成事实不追写 |
| D8 预算/保护/恢复 | 显式有限读取/恢复；仅合成数据和本地清理边界 | 超限、截断、失败恢复、脱敏和清理记录 | 该 synthetic 读取/候选准备阻塞；纯内存给定值函数不受影响 |

## 7. 可评审验收范围与 Ready 触发条件

本 ADR 的验收只审查技术决策和本地合成事实，不宣称业务行为 Green。独立测试/审查可在后续计划中核对：

1. 已登记 package/manifest/file identity 与 revision 的正例；同一内容异 occurrence、同名异 attempt、跨租户/slot 错绑和 Agent 自报权威的拒绝。
2. 完整多文件、多 occurrence、固定分片/文件/行顺序的本地读取；缺失、额外、重复、混版、权限/解码错误、尾文件变化和目录顺序扰动的整组拒绝。
3. 唯一真实零包与每种假零；required_fields/count 可继续接收合法空集，non_empty 仍拒绝零行。
4. 同事实幂等、异事实冲突不可覆盖；提交未知的停止新动作、原 key 有界只读核对、充分未提交证明后的 retry_original，以及无界重试/换 key 的拒绝。
5. 当前授权与 catalog/格式/发布器 trust 分开撤销，两种先后顺序和历史事实保留；不把 source root、重算权限或缓存响应当发布权。
6. 每个用例的文件/节点/时间/恢复预算、脱敏输出和 synthetic-only 数据边界；任何预算缺失、真实数据或未授权访问均 fail-closed。

进入后续实现/测试 Ready 前仍需独立确认本 ADR 的 v1 字节合同可实现且无歧义，再冻结测试发布器与读取器最小接口、当前授权/trust 夹具及受保护发布顺序、每项预算的具体测试数值及实际I/O计费观测、查询/调用及同一步错误映射、本地访问权限及清理时长、不可覆盖发布和安全打开的平台能力、有界解析/数字构造方式、故障注入和证据采集方式。格式字段/编码、revision及闭包语义已由本 ADR 作 synthetic 决策，不应在实现中另行猜测。Ready 前不写 src/API，不把 fixture 的静态 JSON 当生产 catalog，不把本地文件系统闭包当真实平台权威。

本地 synthetic 决策不能关闭 ADR-0037 其他真实来源待决项；不能证明外部平台 manifest、商家数据全集、真实分页结束、跨进程事务、MySQL/CAS/锁、证据信任根或生产容量。相应能力继续 disabled/planned_not_run，直到业务/平台/安全责任人提供独立决策、证据和后续 Ready。
