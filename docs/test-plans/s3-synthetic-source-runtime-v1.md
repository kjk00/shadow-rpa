# S3.23 synthetic 运行接口独立验收计划

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-TEN-001、REQ-SEC-001、REQ-EXEC-001。依据 [ADR-0040](../adr/0040-synthetic-source-runtime-contract.md)，最终技术读回 SHA-256 bc4fbbd6d5dc7c9a1d5dc731c586b72717fd3b5196c7ae302c4bedd39404c388。沿用 ADR-0038/0039。本计划业务场景全部 planned/not_run；平台能力另记，不是 reader/publisher Green，不开放实现 Ready，不表示业务批准。

## 1. 固定输入与独立 oracle

沿用 [S3.21 计划](s3-local-synthetic-content-source-v1.md) 的14项 P0：catalog8192、file16384、package65536、实际I/O73728 bytes；目录项64、文件18、occurrence128、nodes4096、text16384码点、depth32、integer256 bits、read2000ms、recovery2次/500ms。无生产默认。字段精确沿ADR-0040，catalog同时受catalog/file较小值限制。

基础样本2片各2行，8目录项/4文件；允许相同value但不同occurrence。零样本6项/2文件，独立登记且存在空shards目录。catalog C、manifest M、shards合计 S 时，完整读取I/O为2C+M+S，不加EOF探测读。每预算单独0/恰限/超1，其余显式充分。value为x→[null,3]时5节点/1码点/depth2，两个occurrence累计10节点/2码点，不能每行重置。

预期原始字节、清单及原生值测试手写，不用被测API反推。fixture顺序：runner拥有临时父目录→工厂建两空根→独立fixture发布器在同control门、同活runtime、实测绑定根中完整写入/关闭/独立重读→目录no-replace→catalog no-replace→reader重读。保留双生效点、授权revision/trust epoch、根device/inode和原语结果。copytree、直写最终catalog、自报complete均不合格。该fixture尚未实现，reader仍未Ready。

## 2. 后续行为矩阵（全部 planned/not_run）

| ID | 验收 oracle |
| --- | --- |
| RT-01 | 唯一factory/方法签名与必需关键字，漏/多参TypeError；creation frozen/slots/身份eq-hash/脱敏repr，take_runtime重复返回同对象 |
| RT-02 | policy精确14键，恶意子类/键不触发hook；非法policy→INVALID_SYNTHETIC_READ_POLICY且零根I/O；合法time0→BUDGET_EXCEEDED |
| RT-03 | 拒既有/相对/NUL/PathLike/symlink/嵌套根；安全父链身份；只回收拥有对象；close幂等None不删根，closed/disabled固定结果 |
| RT-04 | fixture精确三tuple/dict/唯一键/引用/成功producer；深复制；管理方法完整校验后改变；固定ValueError；退休revision/epoch禁ABA |
| RT-05 | scope先trust，未知/越权统一SOURCE_UNAVAILABLE；publish/recover主体须output.publisher_id及当前publish scope，read主体独立 |
| RT-06 | 只由output_handle定位，固定tenant/account/D/attempt/token/step/output绑定；不得接收path/trusted/预算覆盖 |
| RT-07 | 当前read revision与历史publish revision分开；初始trust任一False拒绝；末次revision/epoch变化含撤销再恢复均SNAPSHOT_CHANGED |
| RT-08 | dirfd逐级nofollow；stat/open/fstat身份、regular/nlink1；symlink/FIFO替换/socket/device拒绝，trace证明拒绝后零内容I/O |
| RT-09 | catalog/manifest严格UTF8/精确schema/解码重键/整数词法；完整schema后未知正版本FORMAT_UNSUPPORTED，0/负/非整数先PACKAGE_INVALID |
| RT-10 | catalog/manifest/固定控制记录三方身份与hash匹配；初始缺陷PACKAGE_INVALID，有效事实建立后变化SNAPSHOT_CHANGED |
| RT-11 | shards/occurrences全集、唯一、顺序及实际行一致；缺/额外/空片/hash/混版/截断整组失败，无partial rows |
| RT-12 | 已登记空manifest+空shards目录+完整复核才真零；not_found/无权/预算不足不得降零，不推导non_empty成功 |
| RT-13 | 4096块上限，requested≤remaining，returned即时计费；catalog最终重读再收费；恰2C+M+S成功，少1失败且不额外read(1) |
| RT-14 | 目录项/文件按目标唯一相对项计，额外项先计再拒；逐项枚举含耗尽；不枚举无关键；无关祖先mtime不单独失败 |
| RT-15 | metadata构造前有界、未知值不构造、无完整json.loads；revision词法及数字不依赖4300digit默认上限 |
| RT-16 | payload nodes/text/occurrences跨行跨片累计；depth每根0、bits每整数；depth→node、append前text、digit受bits；不能树后计费 |
| RT-17 | parse微步覆盖字符/码点/digit/容器/冻结，UTF8/float前后checkpoint；长token内部manual时钟恰截止失败 |
| RT-18 | t0含定位/等待/解析/末次门；elapsed>=ms×1e6失败；0不打开根；有界原子OS/float不声称硬抢占 |
| RT-19 | probe精确script/唯一stage-ordinal/标签/合法action组合；无callback；copy_trace独立脱敏；wait/release/close与5秒wall guard不延长deadline |
| RT-20 | final核路径仍指原句柄、完整元数据/目录集合/catalog原字节；同控制门检查资格/deadline并冻结 |
| RT-21 | state/passed/code/can_retry表精确；仅read_complete有独立copy_rows，保留类型/顺序/码点/signedzero；其余无行 |
| RT-22 | runtime操作重叠拒绝不新预算；控制线程仅受控屏障改事实，不宣称跨runtime/跨进程互斥 |
| RT-23 | publish bundle/字节/写量与读量独立计费；t0含输入验证；包先orphan、catalog完整可见后登记；两个生效点同门资格核验 |
| RT-24 | 同key同事实复用registration，异事实REGISTRATION_CONFLICT；orphan不能修补采用；无覆盖rename/hardlink窗口 |
| RT-25 | 每output唯一原operation ledger；pending/unknown重publish拒绝；完成重放只用原剩余I/O/deadline；close后证明失效 |
| RT-26 | recover当前publish资格、原key只读；lookup前次数+1；共享原t0/I/O和累计恢复时间；0/耗尽零lookup且unknown/BUDGET_EXCEEDED |
| RT-27 | committed_same需完整原事实/闭包/资格，无rows；conflict精确；not_committed只可活ledger证明未调用catalog发布且无包/catalog/orphan/进行中发布 |
| RT-28 | not_found/重启/原语异常/丢响应均unknown；not_committed passedFalse/SOURCE_UNAVAILABLE，仅全部门禁有效才can_retry_originalTrue |
| RT-29 | 首reader可disabled publish/recover，固定结果不抛NotImplementedError；仍须合格fixture发布与当前根能力绑定 |
| RT-30 | 原0039公开API/38行为保持；私有core新跨行/时间先实际Red；脱敏trace、人工synthetic与拥有目录finally清理 |

code后缀沿ADR完整常量，不造第九wire code。read失败不建恢复ledger；发布效果可能发生时unknown/SOURCE_UNAVAILABLE。恢复不授候选资格。

## 3. 门禁

结果见[报告](../test-reports/s3-synthetic-source-runtime-2026-12-12.md)。本轮primitive只证明本机专用临时根有限能力，不能替代当前runtime根绑定/合格fixture发布。scandir仅用户层逐项消费，不证明内核零预取。下一步仍须独立Ready、冻结测试身份、实际缺失行为Red后才授权reader和私有core，再Green/回归/独审。真实来源D1–D8、完整42条AC/trace、事务/MySQL、浏览器/商家UAT与生产验收保持planned/not_run。
