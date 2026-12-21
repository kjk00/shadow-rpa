# ADR-0042：独立 synthetic 夹具蓝图与当次根能力准备

状态：有限预备执行合同草案，等待测试/审查读回与主代理冻结；日期：2026-12-12。S3.25仍属M0，主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001。本文细化ADR-0038/0040的可执行准备，不改变它们或ADR-0041，不新增src、业务API、依赖、基础设施、生产配置或完整AC通过声明。

## 1. 本轮可完成的范围

本轮创建可重复审阅的独立人工字节蓝图，并在本次runner自有临时目录中实测安全定位、原子不可覆盖原语、文件集合/字节/occurrence闭包与身份约束清理。非零样本固定两分片三occurrence；零样本有独立catalog/manifest/包身份及实际存在的空shards目录。测试独立编写原始字节、原生值/类型/顺序oracle和摘要表，不能调用任何src或从被测读取结果生成预期。

当前shadow_rpa.execution.synthetic_source、SyntheticControlFixture及其控制门尚未实现。因此本轮只是独立fixture/OS原语准备，**不是ADR-0040同活runtime、同control门的合格发布**。不模拟runtime成功，不建capable=True通行位，不把脚本lock、单线程顺序或测试替身解释为同control资格门。本轮metadata固定qualified_publication=false、runtime_present=false、control_present=false；两个可见事件只称package_name_visible/catalog_name_visible。reader实现Ready继续关闭。

蓝图是可复用的人工输入；当前临时根的执行证据只绑定本次runner与本次根，清理后不能用来授权未来reader根。未来真正工厂必须自建另一次原先不存在的两空根、重测能力，并由独立fixture发布器在同活runtime/同control门中完成0038/0040全部资格与发布义务。本文不把这个后续门禁降为手工布尔批准。

## 2. 固定人工事实与原始字节

所有身份均为人工占位，不来自商家、真实租户或当前Agent。共有绑定tenant_id=fixture-tenant、account_id=fixture-account、definition_id=fixture-definition-v1、job_id=80000000-0000-4000-8000-000000000001、attempt_id=90000000-0000-4000-8000-000000000001、fencing_token=字符串7、producer_step_id=collect_items、producer_step_ordinal=整数0、source_kind=standard、entity=order。两包package_revision均为整数1。

|角色|非零样本|零样本|
|---|---|---|
|package_id|10000000-0000-4000-8000-000000000001|10000000-0000-4000-8000-000000000002|
|manifest_id|20000000-0000-4000-8000-000000000001|20000000-0000-4000-8000-000000000002|
|manifest_revision|30000000-0000-4000-8000-000000000001|30000000-0000-4000-8000-000000000002|
|registration_id|40000000-0000-4000-8000-000000000001|40000000-0000-4000-8000-000000000002|
|producer_record_id|50000000-0000-4000-8000-000000000001|50000000-0000-4000-8000-000000000002|
|output_slot|items-nonzero|items-zero|

发布身份占位publisher_id=fixture-publisher、publisher_version=fixture-preparation-v1、authorization_revision_at_publish=publish-fixture-r1。未来control映射中该主体有两个输出的publish scope；读取主体fixture-reader有独立read scope/current-r1授权revision。未来trust记录的publisher/catalog/format epoch分别publisher-e1、catalog-e1、format-e1，三trust均允许，producer占位事实为succeeded/committed=True。**这些只是一张未来control输入映射表，不是当前有效授权、信任或真实producer提交证据**。本轮不能据此声称通过当前授权/trust重核、防ABA或同门末次资格检查。

非零shard0的shard_id为60000000-0000-4000-8000-000000000001，行序为occurrence 70000000-0000-4000-8000-000000000001、70000000-0000-4000-8000-000000000002；shard1的shard_id为60000000-0000-4000-8000-000000000002，仅含70000000-0000-4000-8000-000000000003。manifest ordinal连续为0/1，path精确沿0038。第三行与第一行value相同，occurrence不同，不能按value去重。

三行payload原始JSON文本按以下顺序手写；每条完整行均为紧凑ASCII对象，外层键序occurrence_id、value，末尾一个LF，无其他空白：

```json
{"x":[null,3],"flag":true,"zero":-0.0}
{"text":"A\uD83D\uDE00","n":-0,"fraction":1.5}
{"x":[null,3],"flag":true,"zero":-0.0}
```

manifest/catalog均紧凑ASCII JSON且末尾恰一个LF；键序沿0038字段列举，output_binding键序沿0038表，shard条目键序shard_id、ordinal、path、sha256、occurrences。manifest格式和版本沿0038，catalog格式/版本沿0038；catalog.package_relative_path由固定package_id/1组成。零manifest的shards精确为空数组，实际shards目录存在且为空，无empty/count/complete/trusted扩展字段。

所有文件的最终准确字节、长度、SHA-256与独立预期由测试角色写入下节载体，并经开发/审查读回后由主代理冻结SHA；本文不由开发生成测试摘要或原生值oracle。摘要只证明这些固定字节，没有来源或资格含义。

## 3. 测试独占蓝图载体与独立预期

载体为docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json。顶层精确字段blueprint_version=整数1、scope=preparatory_only、control_facts=placeholders_only、bundles数组；每bundle字段为label、catalog_text、manifest_text、shards、expected。label分别nonzero/zero；前两text是最终文件的完整ASCII字符串，shards数组每项精确字段shard_id、raw_text。写入文件时只将既存字符串编码ASCII/UTF8，不能json.dumps重新序列化包或根据执行读回改蓝图。测试可用标准库JSON读取这个受审阅证据载体；它不是业务metadata reader或其性能/预算证明。

expected包含package_entries、shard_paths、occurrence_order、rows、payload_totals、file_bytes、sha256、expected_rows_python_literal、numeric_types、negative_zero_paths。payload_totals含nodes、text_codepoints、max_depth、max_integer_bits；file_bytes/sha256以catalog.json、manifest.json及shards/<shard_id>.jsonl为逻辑文件键，分别是预先固定的原生整数和小写64位摘要。numeric_types每项含path/type，type仅int/float/bool；negative_zero_paths是路径数组，路径使用相对rows的JSON-pointer，如/0/value/zero。零样本rows/occurrence_order/所有shard项均为空，payload累计nodes/text为0，max_depth/max_integer_bits为0（空集合统计值，不表示解析过根对象）。

expected_rows_python_literal仅供人工审阅，禁止eval/exec。实际执行脚本另写独立Python原生literal；比较精确原生类型、object键序、array行序、码点、整数与finite float值、float负零符号，不能用宽松==混同bool/int或负零。payload预算手算，不能从src、解码结果或trace反推；hash用标准库对手写原始字节独立计算后固定，执行时只核对既存表，不回填修正。

文件闭包分三组独立事实比较：受冻结蓝图expected清单、原始manifest/catalog固定文本所声明清单、当前根内实际目录/文件/行。普通JSON解析可用于本准备脚本核验人工有限文本，必须标为非业务oracle实现；不得把它冒充未来构造前有界metadata reader。

## 4. 当次runner拥有根与能力执行

只在/private/tmp下由本次runner独占创建随机专用父目录，模式0700；catalog和packages两个不同且互不包含的子根原先必须不存在，由本脚本独占创建0700。这只是预备stand，不是0040工厂。保存run_id、UTC、OS/架构/Python、uid、父/root的device/inode/type/mode与打开句柄，根从绝对路径父链逐级不跟随symlink安全定位；不chmod、接管或清空既有目录。

所有能力必须在本次实际根上实测，逐项记录pass/fail/not_run及对应根身份；不沿用S3.23其他目录的13项PASS。至少核验：目录句柄相对stat/open/fstat的同一身份；0700/0600；逐级no-follow；regular+nlink1；FIFO替换的nonblocking打开与postcheck；hardlink检测；目标路径替换可见；逐项目录枚举；完整file与directory两种no-replace（包括目标已有空/非空目录和不同文件内容不覆盖）。如果实现采用Darwin renameatx_np/RENAME_EXCL，需本机SDK声明/文档与当次根成功/已存在失败证据。普通rename、exists后rename、hardlink最终catalog均不合格。

socket创建若受环境限制，保留实际异常类别与not_run，绝不能把unavailable加入passed；不创建特权device节点，不借其他工具绕审批。当前预备脚本只需已支持的有限原语即可完成本轮限定fixture材料；未覆盖socket/device竞态不计能力通过，仍阻塞依赖该覆盖的未来reader验收。异常输出只含固定事件/异常类别，不含正文或底层异常repr。

每个根的primitive测试在专用隔离子目录完成并回收。冻结fixture实际package/catalog集合不得混入probe临时项。记录no-replace拒绝前后目标字节与身份不变；如演示并发，只计原语单赢家，不授业务资格或跨进程事务。任一必要定位/no-replace能力失败即停止该根的fixture落盘，不退化为不安全替代；保留失败与清理证据。

## 5. 本轮人工fixture落盘与独立重读顺序

1. 先完成计划、手写蓝图、独立oracle和本ADR审阅/冻结。探针脚本不导入任何shadow_rpa模块、不安装依赖、不执行workflow代码。输入摘要与脚本身份先记录，执行后再读回比较。
2. 为每个固定package_id独占创建目录，并在同一package根内创建私有staging目录。全部regular文件O_EXCL、0600，完整处理短写、关闭后独立安全重读；目录0700。按固定bytes/hash/manifest/occurrence清单核对完整staging包，无缺失或多项，不借被测row parser。
3. 在package_id目录句柄内，以实测no-replace将完整staging目录一次置为最终revision名1；记录package_name_visible事件（含单调序号和句柄身份）。此刻catalog不存在，材料只是orphan，不可称已登记或可读候选。
4. 在catalog根对应package_id目录内，以私有临时regular文件写完整catalog字节、关闭并重读；no-replace到最终1.json，记录catalog_name_visible事件。事件顺序必须严格包先catalog后，没有当前control资格门，不称0038登记生效/合格发布。
5. 从当前根句柄独立重读catalog/manifest/shards，核固定字节、hash、三方闭包、行序/类型/值与正负零；每个目标文件读取前后核device/inode/size/mtime_ns/ctime_ns/nlink，目标路径仍指向同一对象，目录集合不变。两包共同存在不能被当额外项：闭包只枚举该package/revision及shards，不要求整个根仅一个包。零包必须实际存在空shards，缺目录不算零。
6. 每个样本演示对已有最终file/目录同字节和异字节的no-replace失败，完整前后身份/bytes不变；仅是原语不覆盖观察，不称runtime reused/REGISTRATION_CONFLICT、原key恢复、not_committed或retry_original。破坏性负例只在另一个独占stand或自有复制材料中进行，不能改已冻结蓝图或默默修补已出现orphan。

该脚本可按显式有限file尺寸读满，不额外EOF read(1)，但不将其成本记录升级为ADR-0040 reader预算/时间行为通过。脚本会创建一个完整受审人工内容包；它没有实现当前授权/trust、同门资格、运行时账本、恢复或候选提交。

## 6. 证据、清理与本轮完成标准

测试独占新计划、蓝图、探针脚本/raw/metadata及报告；审查独占风险记录；开发仅本ADR；主代理维护主文档与整合。证据文件以独占新建模式保存，重跑使用新后缀，不覆盖失败。metadata至少包含command、UTC开始/结束、exit、脚本/ADR/计划/蓝图执行前后SHA、raw SHA、run_id、scope、qualified_publication/runtime_present/control_present固定false、逐项primitive结果与根身份、两样本visibility事件、固定期望/实际hash长度/闭包是否相符、cleanup逐项结果、planned/not_run缺口。不得用单个capable或complete布尔代替逐项证据，不在stdout打印路径或payload；专用权限元数据可保存脱敏root角色、uid/dev/ino。

runner在finally先关闭所有句柄和线程，再仅按自己拥有记录定位和清理对象；清理前逐级不跟随链接核uid/device/inode/type，不能对任意输入路径rmtree。若根/父或任何待删目录身份不符，拒绝递归、停止清理并报告unremoved_owned_material/identity_mismatch，不跟随替换项删除外部。正常清理须证明本次登记文件/目录及自建父根均不存在。若异常中断，遗留只作本次拥有材料报告，不扫描工作区/历史stand，不声称没有提交或取得重试资格。

本轮完成标准是：冻结蓝图与oracle经独立读回；本次根必要原语具有真实结果；两包字节与闭包实读符合固定预期；拒绝覆盖的目标不变；正常或异常清理结果如实保存；既有114项保护输入未被本轮改动。平台/人工fixture检查没有业务缺失行为Red，不声称TDD。已有回归只说明既有纯层；完整runtime/合格独立fixture发布、当前scope/trust/控制门、真实clock/metadata/reader预算与故障行为仍待后续独立Ready及实际Red→限定实现→Green/Review。业务批准、完整42条AC/trace、真实来源/事务、商家UAT及生产验收不升级。
