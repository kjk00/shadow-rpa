# ADR-0040：synthetic 内容源运行器、读取与发布接口

状态：实现输入草案，等待独立技术审查与环境能力核验；日期：2026-12-12。S3.23属于M0，主链REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联REQ-TEN-001、REQ-SEC-001、REQ-EXEC-001。本ADR细化ADR-0038，沿用其catalog/manifest/JSONL字节及身份合同，不修改ADR-0039公开单行API。技术规格通过、平台能力通过、实现Ready、实际Red/Green与业务批准分别记录；完整42条AC/trace仍planned/not_run。

## 1. 范围与唯一入口

目标是单进程、专用临时根、本地人工合成数据的受控运行器。测试运行器建立固定D/producer成功记录、当前授权和证据信任。Agent、workflow、被测步骤不能构造运行器、控制对象、路径、时钟或故障脚本；不能用payload/manifest自报的trusted、complete、hash创建资格。无HTTP、数据库、broker、真实凭据、SourceAdmission/见证事务。

未来模块shadow_rpa.execution.synthetic_source，不增加包根导出。唯一构造工厂为create_synthetic_runtime(*, catalog_root: object, package_root: object, control: object, clock: object, probe: object, policy: object)；返回RuntimeCreationDecision，passed/error_code为公开只读，take_runtime()仅成功返回此模块私有创建的runtime，失败None。不得同时加入第二套构造形状。运行器方法为read(*, subject_id: object, output_handle: object)、publish(*, subject_id: object, output_handle: object, bundle: object)、recover_original(*, subject_id: object, output_handle: object)、close()；所有参数必需、无默认、关键字限定，漏参/多参由Python调用TypeError处理。

control/clock/probe为本模块精确类型、拒绝子类/duck typing/任意callback，只能由测试运行器建立。catalog_root/package_root为不同且互不包含的非空原生str绝对路径，运行器自建0700目录；拒PathLike/相对路径/NUL/symlink及隐式转换。初始化先验证policy/内部对象，policy非法或max_read_ms=0时不打开根；成功才保存根device/inode/类型和句柄。bootstrap根打开是初始化工作，不算未来read；每次read的t0在重新定位根、stat或任何probe/I/O前取得，不能复用bootstrap结果排除操作工作。根被替换后disabled，不自动重建。

subject_id/output_handle仅非空原生str，索引控制面固定记录；请求不接收package_id/revision/path/trusted/预算覆盖。未知或无scope资源统一SOURCE_UNAVAILABLE，防止枚举其他租户。未知对象先原生类型身份检查，不调用len/iter/hash/eq/repr/bool/转换；dict先长度/type、键原生str再集合/lookup。

两个最终根名须原先不存在；工厂只在runner独立拥有的专用临时父目录下创建，逐级核验父链目录、禁止symlink，不接管、清空或chmod既有目录。根的词法不同不足以证明互不包含，须以安全目录句柄/身份定位复核。初始化失败仅回收本次已登记的自建对象。close幂等返回None，仅关闭自持句柄、释放屏障并禁用runtime，不删除目录；runner在finally按所有权记录销毁。

## 2. 控制fixture、权限和trust

测试接口SyntheticControlFixture(*, subjects: object, outputs: object, trust: object)全部必需；三输入原生tuple，元素精确原生dict。构造逐项验证并深复制为私有冻结记录，拒绝额外/缺失键，不保留可变引用：

|记录|精确必需字段及约束|
|---|---|
|subject|subject_id、authorization_revision为非空原生str；publish_handles、read_handles为不重复非空原生str的tuple，允许空，必须引用outputs|
|output|output_handle、definition_id、tenant_id、account_id、output_slot、source_kind、entity、publisher_id、publisher_version、authorization_revision_at_publish为非空原生str；job_id、attempt_id、producer_record_id、package_id、manifest_id、manifest_revision、registration_id为0038小写UUID；fencing_token、producer_step_id、producer_step_ordinal、package_revision、manifest_sha256精确沿0038；producer_state为原生str succeeded、producer_committed为原生bool True|
|trust|publisher_id、publisher_version、publisher_epoch、catalog_epoch、format_epoch为非空原生str；catalog_format_version、format_version为原生int1；publisher_trusted、catalog_trusted、format_trusted为原生bool|

一个output_handle唯一定位一份固定输出；package/revision和registration不得用于另一输出事实。人工fixture从Agent/包之外建立；manifest_sha256由独立手写字节确定，不从被测读取结果反推。没有已提交成功producer就没有可读/可发输出，不把本地fixture状态解释为真实producer证明。

subjects内subject_id唯一；outputs内output_handle、(package_id, package_revision)、registration_id分别唯一；trust按(publisher_id, publisher_version)唯一且每个output须存在对应记录。scope不能重复handle，不自动去重。三tuple允许空，但不能由空控制面取得资格。outputs在runtime生命周期内不可替换。replace_subject只替换既有subject，revision须为该subject从未使用过的新值；replace_trust只替换既有publisher/version，改变状态的维度必须使用全新epoch，同状态可轮换全新epoch、未变维可保留现值，至少一维变化。所有退休revision/epoch禁止复用。

控制管理方法replace_subject(*, subject_id, authorization_revision, publish_handles, read_handles)和replace_trust(*, publisher_id, publisher_version, publisher_epoch, catalog_epoch, format_epoch, publisher_trusted, catalog_trusted, format_trusted)全部实参必需、类型沿表，只由运行器测试线程调用。每次事实变更必须新revision/epoch，禁止ABA复用。控制fixture提供同一单进程序列化门：权限/trust替换、发布末次核验+生效、read末次核验+冻结返回有序进行；不是任意用户可传的lock/callback。

read核验当前read scope与三trust；历史authorization_revision_at_publish不替代当前资格，也不要求当前read授权revision仍等于发布历史revision。publish要求当前publish scope，当前authorization_revision等于本次固定发布事实。初始保存授权revision/三epoch，末次同门重核任何变化即SNAPSHOT_CHANGED，即使布尔恢复允许。文件读取期间不长期持门，允许受控屏障撤销；成功之后撤销不追改旧结果，后继候选重走门禁。

publish/recover的subject_id必须精确等于固定output.publisher_id且是当前subjects的既有主体，并同时具有该output_handle的publish scope；只持有另一主体的publish_handles不构成代理发布。v1不支持delegation。独立fixture发布器同样按此主体关系核验；读取主体可以不同，只按其独立read scope核验。

fixture/clock/probe构造与管理/观察方法的非法实参统一抛出固定ValueError("INVALID_SYNTHETIC_CONTROL_INPUT")，不带实参或底层异常文本；缺/多参沿Python签名TypeError。一次调用先完整核验再改变状态，失败保持旧事实，零文件I/O。runner须串行交付参数，校验/深复制期间不得并发修改；未知对象不触发hook。控制对象建立不等于真实发布已提交。

## 3. Policy、时钟与计费

policy精确原生dict，14键全必需无额外：max_catalog_bytes、max_file_bytes、max_package_bytes、max_io_bytes、max_directory_entries、max_files、max_occurrences、max_payload_nodes、max_payload_text_codepoints、max_payload_depth、max_payload_integer_bits、max_read_ms、max_recovery_attempts、max_recovery_ms。值原生int≥0，拒bool/子类/float/负数。非法初始化INVALID_SYNTHETIC_READ_POLICY且零根/目标I/O。每次操作策略快照不被调用者修改；恢复共享原操作I/O/外层时间/恢复累计次数时间。具体P0数字沿S3.21，非生产默认。

SyntheticClock(*, mode: object, initial_ns: object)：mode原生str system/manual，initial_ns原生int≥0，system必须0；manual的advance(*, delta_ns)仅非负原生int，不能传callback。每步骤前后单调now与t0比较，elapsed_ns >= max_read_ms×1,000,000即拒绝，恰截止失败，0不开始文件操作；时钟倒退/非法立即终止。恢复同时受外层及max_recovery_ms；等待/解析/末次核验均计入。受限UTF8解码、float转换、单个OS调用不可抢占，只前后检查，不声称硬实时。

固定块上限4096bytes，每次requested_bytes≤单文件剩余与实际累计I/O剩余。每次returned_bytes即时收费和hash，requested/returned分开记录。逻辑package尺寸只计manifest+shards各一次，catalog最终重读/恢复重读仍实际计费。文件安全stat后，读满stat.size并post-fstat/path/目录复核不变即可证明快照完成，**不额外read(1)探EOF**。因此C+M+S初读、catalog末次重读后总2C+M+S可构造恰限正例；不能在remaining0越额安排sentinel。实际读短、增长或stat变化整组拒绝。目录项/文件按0038唯一相对项计，N片为6+N项/2+N文件；额外项先计费再闭包拒绝，不枚举无关键，按一项推进，不先listdir全量。

catalog同时受max_catalog_bytes及max_file_bytes，以较小者限制；manifest/shard受max_file_bytes，manifest+shards总量受max_package_bytes。publish输入总字节与写入分别沿上述catalog/file/package限制，每个目标文件只写一次且不得超过已验证输入长度；write_bytes单列，不能用读I/O余额抵扣。发布后独立重读与最终核验仍完整计max_io_bytes，不因写量合规而豁免。

## 4. Probe与可观察首错

SyntheticProbe(*, script: object)仅原生tuple，每项精确dict键stage、ordinal、action、argument。stage枚举root_locate、catalog_open、catalog_read、catalog_validated、manifest_open、manifest_read、manifest_validated、directory_next、shard_open、shard_read、row_token、before_final_snapshot、before_final_qualification、package_before_publish、package_after_publish、catalog_before_publish、catalog_after_publish、before_response、recovery_before_lookup、cleanup_before_remove。ordinal为非负原生int，按同stage发生序从0编号。action仅barrier、advance_time、raise_before_effect、raise_after_effect、drop_response；argument分别为非空原生屏障str、非负原生int或None。无eval/表达式/shell/path/回调，workflow不能提供script。文件替换/trust撤销由独立线程在barrier操作自己临时fixture，不由probe执行任意代码；屏障有运行器超时与finally释放。

probe trace只保留run_id、stage、ordinal、file_role(catalog/manifest/shard)、shard_ordinal或None、requested_bytes、returned_bytes、累计计数、error_code、生效点序号。零I/O事件的bytes为0；不输出路径、正文、字段名、digest、异常repr。可观察拒绝后的零后续内容I/O、每次重读、构造前预算，句柄close等清理事件分列。测试不得仅由False推断未先读取根外文件。

script以(stage, ordinal)唯一，barrier标签全script唯一；不在同一点叠加动作。raise_before_effect仅package_before_publish/catalog_before_publish，raise_after_effect仅对应after阶段，drop_response仅before_response；其他stage只允许barrier/advance_time，动作至多命中一次，未知组合在构造时拒绝。固定内部故障不接受用户异常对象。

唯一观察接口copy_trace()每次交付独立原生list/dict；wait_until_barrier(*, name: object, timeout_ms: object)返回bool，release_barrier(*, name: object)返回None。name须既有标签、timeout_ms须原生int≥0，等待按独立系统单调时钟有界，到达True/超时False；释放幂等，close释放全部屏障。每个runtime屏障最多等待独立wall clock 5000ms，超时释放并使当前操作rejected/SOURCE_UNAVAILABLE；若publish效果可能发生则unknown/SOURCE_UNAVAILABLE。该5000ms只是测试死锁保护，非生产默认，不延长原操作deadline。manual clock仍只由advance推进，wall guard不伪造manual elapsed；等待前后及每次唤醒检查原操作时限。runner另以有限watchdog和finally回收线程。

每stage在动作开始前检查deadline并命中script，完成或拒绝后追加恰一条trace。catalog_read/manifest_read/shard_read每次有界OS读取各一次，含最终catalog重读；未调用read则requested/returned均0。directory_next为对目标package目录或shards迭代器的一次next尝试，包含耗尽；同stage ordinal按所有目标目录访问序累计。row_token覆盖metadata及payload，每推进一个语法字符、完整转义码点、数字digit、容器开闭及冻结节点均有checkpoint；UTF8解码/float转换前后各有checkpoint，不仅每行/大token首末。累计计数精确为io_bytes、write_bytes、logical_package_bytes、directory_entries、files、declared_occurrences、rows、payload_nodes、payload_text_codepoints、parse_steps。每run新建，恢复沿原run累计。trace不控制门禁，空间受有限字节/节点/解析推进量共同约束，不声称常量内存。

先policy/type/time0→固定scope→trust→catalog→manifest→shard ordinal/行序→final snapshot→final资格；每动作先deadline、适用budget、安全类型身份、字节/解析。token内沿0039首错。初始scope与trust同时失败先scope，不继续读后项找“优先错误”。

catalog/manifest先完整验证固定schema的键集合、类型和同文件结构；语法、未知/缺失/重复键、整数位置bool/非整数词法先PACKAGE_INVALID。版本位仅合法正整数进入支持性判断，0/负数先PACKAGE_INVALID。只有该文件完整合法后，format/catalog_format或其版本不是支持值才FORMAT_UNSUPPORTED；未知format须先通过有界非空字符串类型检查，超该字段固定格式名长度即PACKAGE_INVALID。支持版本再跨文件绑定。建立有效事实后发生替换/变化才SNAPSHOT_CHANGED。

## 5. 有界metadata与共享payload核心

catalog/manifest可在其max_file_bytes内保留原始bytes和严格UTF8正文；显式固定schema状态机，禁止json.loads完整建树再检查。未知/重复解码key立即拒绝，不构造未知值；key限schema最长合法名，UUID/digest/固定格式分别限36/64/固定长度，绑定字符串限独立期望长度；超立即拒绝。metadata整数逐digit构造，临时最多比已有幅值+4bits，不调用whole-token int或str(巨大int)，不依赖4300digit限制，不套payload bit预算。revision规范十进制保留原始合法数字lexeme用于package_relative_path/filename对照，控制输入int若需转换用有界逐位十进制；路径超过平台组件限制为SOURCE_UNAVAILABLE，不截断/换名。

shards每项进入前检查剩余文件/目录额度，occurrence每项进入前检查声明总行额度，加入有序清单和去重集合；实际行数另验不抵扣。每行buffer append前受file/io/max_file_bytes限制，LF提交，空行/CRLF/截断拒绝；无无界readline或整片splitlines。安全stat的实际manifest+shards尺寸逐个加入package逻辑总量，不以声明hash代替。

0039公开decode_synthetic_row(raw, *, expected_occurrence_id, policy)无usage/clock；不得逐行重置全包nodes/text，也不得copy完整树后统计。后续reader授权明确覆盖synthetic_row.py私有核心提取：公开wrapper创建单行ledger；runtime一次package ledger，跨行共享nodes/text/occurrences，depth每根0，bits每整数。token/键允许起始后先depth再node；合法码点append前text；digit乘加前后受bits；首错完全沿0039。私有core在token/字符/digit/容器推进前后checkpoint，不保留一次巨大正则扫描后冒称每步可观察。UTF8解码、受max_bytes的float转换和OS调用作为有界原子步前后查时间，不硬抢占。

保持0039公开签名/固定code/冻结结果/脱敏repr/独立copy，不新增公开usage字段。该refactor必须先冻结跨行/时间测试并观察缺失行为Red；现有38项与全回归是行为保持证据，不能替代新Red。不同方案须先修ADR重新Ready，不能临时换双parse/树后计费。

## 6. Read精确顺序与结果

1. t0/policy/类型/当前subject-output/read scope/trust在任何目标I/O前核验；保存授权revision、三epoch、固定output，不采用历史publish revision当当前read权限。
2. 从固定根句柄逐级安全定位catalog UUID/revision文件，初始不可见/无权限/不安全类型统一SOURCE_UNAVAILABLE；完整读取schema/binding/hash身份。初始非法按§4完整schema/版本/绑定次序PACKAGE_INVALID或FORMAT_UNSUPPORTED；只有建立该文件初始有效事实后再变化为SNAPSHOT_CHANGED。
3. 定位package UUID/revision/manifest/shards，安全stat/open/fstat身份相同、regular且nlink1，所有链禁止symlink；核对catalog→manifest原始hash/identity/revision/output与独立固定记录。目录按条枚举并核精确集合。
4. 按manifest ordinal/occurrences流式读每片、hash、单行解码，共享ledger。缺/额外/重复/换序/空片/hash/混版/映射错误均整组拒绝，不采样/拼旧新/降零。初始缺陷PACKAGE_INVALID，已建立有效事实后的替换/变化SNAPSHOT_CHANGED。
5. 最终复核目标链仍指向原句柄、文件device/inode/size/mtime_ns/ctime_ns、package/shards身份/稳定元数据与完整项集合；再次完整读catalog并原bytes比较，I/O累计。manifest/shards不重读正文，依赖受控不可变revision和同OS用户恶意写排除边界；不声称抵抗保持全部可观察元数据的内核/同用户攻击。无关包/其他revision导致共享祖先mtime变化不单独失败。
6. 控制门内重核deadline/当前read scope/授权revision/三trust epoch/state/output固定事实；变化SNAPSHOT_CHANGED。仍同门冻结完整成功结果及生效点。唯一零必须已登记空manifest+存在空shards目录+全部复核；不推导non_empty或商家全集。

所有操作decision frozen/slots，eq/hash按身份，repr/str仅state/passed/error_code，不递归展示内容。公开字段state、passed、error_code、can_retry_original；copy_rows()只在read_complete返回新原生list，每行occurrence_id/value两键dict、迭代重建全部可变容器，保留类型/顺序/码点/signedzero，其余state为None，无部分行。read_complete/passed True、publish published或reused/True；其他拒绝rejected或unknown/False。recover状态见后文；恢复核对不授予候选资格。

固定code复用0038八项：INVALID_SYNTHETIC_READ_POLICY、SYNTHETIC_SOURCE_UNAVAILABLE、SYNTHETIC_TRUST_UNAVAILABLE、SYNTHETIC_FORMAT_UNSUPPORTED、SYNTHETIC_BUDGET_EXCEEDED、SYNTHETIC_PACKAGE_INVALID、SYNTHETIC_SNAPSHOT_CHANGED、SYNTHETIC_REGISTRATION_CONFLICT。0039 INPUT/FORMAT/ENCODING/OCCURRENCE映射PACKAGE_INVALID，预算错误映射BUDGET_EXCEEDED，deadline映射BUDGET_EXCEEDED。效果未知unknown加SOURCE_UNAVAILABLE，不造第九wire code。拒绝立即停止后续内容I/O，仅必要close清理。

RuntimeCreationDecision仅公开passed/error_code及take_runtime()，frozen/slots、身份eq/hash、repr/str仅passed/error_code。成功error_code=None，每次take_runtime返回同一runtime，失败每次None。单runtime的操作串行；read与其他未结束read/publish/recover重叠拒绝，不新建预算。控制线程可在屏障改变事实，不承诺跨runtime/跨进程互斥。

|边界|固定结果（code为本节完整常量的后缀简写）|
|---|---|
|creation policy非法|False/INVALID_SYNTHETIC_READ_POLICY，零根I/O|
|creation policy合法且max_read_ms=0|False/BUDGET_EXCEEDED，零根I/O|
|creation其他对象/路径非法、根已存在、平台不支持或自建失败|False/SOURCE_UNAVAILABLE，不读目标内容|
|read/publish参数类型非法、无scope、closed/disabled/操作冲突|rejected/False/SOURCE_UNAVAILABLE，零后续内容I/O|
|read/publish初始trust缺失或False|rejected/False/TRUST_UNAVAILABLE，零目标内容I/O|
|read/publish期限或适用预算失败|rejected/False/BUDGET_EXCEEDED；publish效果可能发生时unknown/False/SOURCE_UNAVAILABLE|
|read工具/响应失败且未交付完整结果|rejected/False/SOURCE_UNAVAILABLE；read不写提交、不建恢复ledger|
|recover无原ledger、closed/disabled或不可核对|unknown/False/SOURCE_UNAVAILABLE，零lookup I/O|

所有成功state的error_code=None、can_retry_original=False；所有失败state必须有code，copy_rows()返回None。not_committed为passed=False/error_code=SOURCE_UNAVAILABLE，仅§7全部条件满足时can_retry_original=True；其余失败恒False。conflict为False/REGISTRATION_CONFLICT。disabled publish/recover按上表返回，不以NotImplementedError或静默None代替。

## 7. Publish和原key恢复

bundle精确原生dict键catalog_bytes、manifest_bytes、shards；前两原生bytes；shards原生tuple，项为(shard_id原生UUID, raw原生bytes)两元素tuple，顺序与manifest一致。先type/shape/字节/共享ledger/闭包，再写临时0700目录/0600文件并关闭后独立重读验证；输入digest不代替实读。写入与重读受总时限和适用字节预算，写量单列不冒充0038读I/O。

package目录发布前、catalog完整record发布前分别在同控制门重核当前publish scope/revision/三trust/epoch，再调用已实测原子且不可覆盖发布原语。package先成为不可读orphan；catalog最终名称完整可见才为登记生效点。普通覆盖rename、先exists后rename、独占建最终catalog再逐字写入均不满足。两生效点不是跨文件事务，不承诺断电持久或跨进程。

目标已有时只读核对同完整事实复用原registration/历史publish revision，异事实REGISTRATION_CONFLICT，不覆盖/补digest/换key；只有目录无catalog的orphan不能被普通publish修补采用。并发在最终生效门排序，不任选赢家。无经实测目录和文件no-replace能力时publisher disabled，不用catalog hardlink引入nlink2窗口。

每runtime每output_handle至多一个原publish operation ledger；首次publish从API入口就取得t0，类型/shape/字节/共享ledger解析均受该期限。scope/trust/输入合法后、文件效果前登记run_id、原t0、原事实及已累计预算，不把前述验证时间排除。pending/unknown期间后继publish一律拒绝，不覆盖ledger或重置期限/I/O；read不能替代恢复，也不创建恢复ledger。完成后同事实publish仅以原ledger的剩余期限/I/O进行有界只读核对，全部仍同事实才reused；耗尽按预算拒绝，不新建ledger/revision或抹去历史失败。仅not_committed且can_retry_original=True允许原请求再publish，沿原ledger累计全部成本/期限，不生成第二operation。close销毁ledger可用性，重建runtime不能取得未提交证明。

recover_original只读原output_handle/package/revision/registration key，不新建、修改或换标签；只核当前publisher的publish scope、当前authorization_revision等于固定发布事实及三trust，不凭read scope授恢复权，不凭历史授权代当前资格。无原ledger/重启时保持unknown且不lookup。入口先查原外层deadline、剩余恢复次数/累计时限；0或耗尽不启动lookup，unknown/BUDGET_EXCEEDED。真正lookup前尝试加1；恢复累计各次从lookup前到本次退出的完整elapsed（含等待/解析/末次核验），重读加原I/O。外层仍用原publish t0，不随返回/再调用重置。

state仅committed_same、conflict、not_committed、unknown。committed_same须完整登记/闭包/原事实可核验且当前资格允许，不返回rows、不授read scope；conflict为同key已提交异事实。not_committed只能同一仍活runtime原operation记录在门内证明catalog发布原语从未调用、无最终包/catalog/orphan、无同key进行中发布；一次not_found、重启、原语异常/响应丢失不够，均unknown。not_committed且当前普通publish门禁与资源仍全有效才can_retry_original True，不自动发布。committed_same/passed True只表示恢复核对完成，非read_complete/候选提交。

## 8. 平台、访问与Ready

reader能力独立核验：固定根目录句柄相对定位、每级no-follow、打开前不跟随stat拒FIFO/socket/device、打开时no-follow+不会因FIFO替换阻塞、fstat同一regular/nlink1、逐项枚举、目标链重核。publisher额外需directory和完整file两类no-replace原子发布。无能力对应路径disabled，不降为realpath前缀/普通rename。本轮Context7 Python3.12 OS查询fetch failed，未取得当前API文档；本文仅冻适配器义务。Darwin renameatx_np/RENAME_EXCL具体文档与当前根实测由测试报告单列，不凭概念名称启用。

只允许runner自建专用临时根，人工占位身份/自造payload；不承诺程序识别任意真实个人数据。finally关闭并销毁自己登记根；异常退出下次仅依据同runner拥有记录清理，不扫工作区/用户目录，不跟symlink删除外部。unknown/orphan测试结束销毁不等于恢复/重新登记；证据仅脱敏code/run/UTC/计费trace/输入身份。

fixture顺序唯一：runner建立并登记专用临时父目录→工厂建立原先不存在的两空根→独立fixture发布器在同runtime仍活、同control门、同根device/inode能力已核验时完成§7顺序→reader重读全部事实。工厂成功仅为初始化成功，fixture提交前read为SOURCE_UNAVAILABLE。独立fixture发布器不是被测runtime.publish，不能调用被测reader/row parser生成预期；按独立手写原始字节和手算有序清单独立实读核对hash/闭包，保存授权/trust revision、两个发布生效点、根身份及原语结果证据。

平台probe须绑定实际临时根device、目录句柄能力、OS/runtime、具体原语；别的目录/设备通过不自动授权当前根，也不能以capable=True代证据。独立fixture发布器未完成能力/来源审查时，reader仍不Ready。仅mkdir+写最终catalog、copytree、自报complete或从读取结果反推manifest均不构成合格发布。首reader可disabled publish/recover，但不可豁免fixture发布义务。

当前技术草案等待独立测试/审查，未开放实现Ready。下一最小切片为“已由合格独立发布事实建立fixture的单次reader+私有共享row核心”；publish/recover可disabled，但不得为生成fixture绕过0038发布原子资格。Ready须完成平台文档/能力probe目标根绑定、独立fixture来源、精确入口/全部字段与错误状态oracle、共享ledger/time/checkpoint测试、故障注入与保护基线。然后测试先实际缺失行为Red，主代理才授权reader及私有core改造，再独立Green/Review。完整业务UAT仍需授权业务负责人。
