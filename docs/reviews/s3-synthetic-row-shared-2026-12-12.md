# S3.24 synthetic 行私有共享核心独立审查

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001。范围仅给定行 bytes 的私有共享 nodes/text ledger 与受控解析微步检查；完整 runtime、合格 fixture 发布、文件读取/身份、来源与生产验收不在本切片。

## 输入保护与当前状态

在开发新合同/实现前，独立以独占创建模式保存59项关键输入 SHA-256：全部现有 src 与 tests/spec、旧38项单行测试、ADR-0038/0039/0040、现行两份 v2 successor、trace/契约/依赖锁。见[保护基线](../test-reports/evidence/s3-synthetic-row-shared-review-baseline-2026-12-12.json)，SHA-256 `045b5d6e41948f93f8a527e38c2cea670fb8a65b85c853f66eb0243851685d0e`。此基线是当前改动前审计输入，不覆盖历史manifest。

首轮基线记录时ADR-0041与独立测试计划尚待落盘，未给 scoped Ready。其后局部Ready见下文；测试职责负责独立oracle，开发职责负责精确合同和限定核心，审查不修改两者文件。

## 首轮风险交接

- shared ledger只累计payload nodes/text，单行bytes、每根depth与每整数bits仍沿ADR-0039；不能把它解释为整包I/O或occurrence闭包预算。
- 最终形状经主代理和开发明确限定为 `_RowLedger(*, policy)`、`_RowCheckpoint(*, stop_before_step)` 与 `_decode_synthetic_row_shared`。精确内部类型与固定步数中断，不接收callback/clock对象/时间脚本/任意用户代码。参数先原生type身份检查，非法输入不得触发hook或污染原ledger。
- 解析开始后的失败应终止/poison共享批上下文，后继调用不得继续交付部分行；各类失败与已消耗计数应冻结oracle。
- 长字符串、转义、数字扫描/整数构造、whitespace和容器/冻结每推进受控检查，不能整token扫描后才声称可中断；cutoff到达拒绝且后续零解析。这不是单调时钟、deadline或ADR-0040 RT17/18的时间验收。
- 旧公共API仍创建自己受控的单行ledger及无时限checkpoint，公开签名、错误、冻结内容和copy行为不能改变。旧38项只证明兼容，不作为新增共享/time行为的Red。

后续分别记录scoped Ready、真实缺失行为Red、实现身份、Green/回归与独立风险结论。完整42条AC/trace、runtime reader/publisher Ready、真实来源及生产验收均不升级。

## 局部 Ready 审查

已独立逐读 [ADR-0041](../adr/0041-shared-synthetic-row-core.md) 最终 SHA-256 `a3d483047568818ebfcd6b53c81be9689525fd73146ca26eb550ef09e28291d5` 与独立计划。合同明确精确私有接口/只读观察、参数错误不污染context、entry cutoff0也poison、失败ledger优先于stopped checkpoint、消费不回滚、后继零解析、跨行stage累计、固定步中断及原子边界。

数字先逐字符扫描完整合法词法和delimiter，再判int/float，合法int才逐digit计bits；不提前拒绝长整数前缀后的小数或指数。freeze_node覆盖所有payload节点（含object键）各一次，容器tuple转换有前后界但不声称可在原子转换内抢占。framing逐byte、UTF8前后、空白/字面值/转义/字符串与number推进均有固定stage；stop0入口前无内容扫描。

测试计划的预算和值oracle手算，stage先按手写输入断言数量/顺序，再用于定位cutoff，避免用任意loop次数猜结果。已提醒长整数前缀float正例须选实际有限值，例如1后N个0接e-N为1.0，不能把溢出的长整数接.0误判通过。

**本有限私有纯核心 scoped Ready 审查通过**，允许主代理冻结最终ADR/计划身份后，测试职责新增目标测试并观察真实缺失API/行为Red。Ready不是已执行Red/Green，不授权开发提前改源码；主代理核验Red后才可限定改造synthetic_row.py。真实时间、ADR-0040 RT17/18、运行器、合格发布fixture、文件安全与来源门禁保持未完成。

## 接替独审读回

原审查角色达到会话轮数上限后，由接替角色重新逐读最终ADR、计划、原bb53源码及本报告，不直接沿用未验证的实现结论。读回ADR SHA-256 `a3d483047568818ebfcd6b53c81be9689525fd73146ca26eb550ef09e28291d5`、计划 `61f2e92bcd8c3aa85b87947a9ffa514e0f62759cd6d87d3c474f43cd00d16716`。计划已补有限float字节正例和溢出反例；共享预算、poison及微步oracle与合同一致，有限Ready无新增阻断。接替时59项审查保护输入逐字未变，新行为测试尚未落盘；没有将Ready计为Red或Green。

其后独立逐读新增35项[行为测试](../../tests/unit/test_synthetic_row_shared.py)，SHA-256 `6ef274f0202734ee9fa0a57343a8f1ef5abe164992f3b18f9d188bf8553b3ebe`。小树5nodes/1text、两行10/2、第二行text失败保留7nodes/1text与深度/整数逐根逐值oracle一致；metadata54码点、长字符串10055扫描/码点、surrogate8hex/56总码点、123数字4扫描/3digits及5/1003/1503冻结节点均可由手写输入独立计算。测试先断言固定stage数量/顺序，再取对应step定位中断，未以被测输出反推原生值或预算。缺API Red执行前无测试oracle阻断；真实Red结果仍需另核。

## 实际 Red 独立核验

已读回测试职责保存的[Red metadata](../test-reports/evidence/s3-synthetic-row-shared-testing-red-01-2026-12-12.json)及[原始输出](../test-reports/evidence/s3-synthetic-row-shared-testing-red-01-2026-12-12.txt)，raw SHA-256 `f95ae88c3a5a7ab52a758a9a7586b186b5dd4f253e8fe004b798449bc859dede`与记录一致。UTC 2026-12-12T08:37:46.918843+00:00至08:37:47.008389+00:00，现有环境unittest命令exit1，35 tests / 35 failures / 0 errors；模块正常导入，35项均在明确缺少私有_RowLedger API的断言失败，未把导入、依赖、语法或工具故障算作业务Red。9项输入前后稳定，旧源码仍bb53；冻结ADR/计划/新35测试及旧38测试身份无变化。

该缺失行为证据支持主代理随后仅授权synthetic_row.py内部核心改造；未提供Green或实际time/runtime能力结论。framing名称含bad_tail的测试实际使用合法raw最后字节cutoff，不能据此宣称新增坏尾字节行为验收。

## 首实现、独审探针与资源义务修正

首实现源码SHA-256 `97796a14d6537b71d744b5a2cba226d3b239dd824e5a69ecc99eaaf815335d7a`。逐读确认：framing逐byte在内容读取前命中步骤；NUMBER以实际逐字符状态机替代整token正则，完整词法后才构造整数；node/text在构造或append前收费；失败捕获保留已消费费用并关闭ledger；公共wrapper与共享入口使用同一parser。精确类型检查、policy快照、结果深冻结/复制及脱敏没有扩展为任意回调。测试职责独立新35/35、旧38/38、全unit974/974通过，首规格六处旧源hash失败单列交主代理维护，不计本层行为失败。

独审以手写13nodes/5text/depth3/bits7混合树、跨行第二次text失败6nodes/5text、12组数值词法/类型/5000位前缀有限float、深4000容器和恶意metaclass执行729次shared API调用；其中354个完整cutoff前缀均拒绝且保留正确trace前缀、失败账本后继零checkpoint。命令、UTC、八份稳定输入身份及raw摘要见[首probe metadata](../test-reports/evidence/s3-synthetic-row-shared-review-probes-01-2026-12-12.json)，脚本与原始输出同组保存。exit0仅绑定97796，不替代35项正式TDD、完整time或runtime验收。

其后开发自查与独审共同发现一项黑盒计数未能证明的静态资源义务：_Frame.freeze对全为已冻结子容器的宽array再次for扫描，仅skip子容器而不产生中断点。freeze_node总数虽正确，这段重复宽扫描没有逐项checkpoint。主代理已授权仅在同一row源码内将object key/标量freeze_node移至逐次append，freeze只保留容器及tuple原子前后步骤，从而消除该扫描；合同/stage/35项及旧38项保持冻结。未以既有Green掩盖此风险，首实现与首probe/guard证据全部保留。修后须独立Green、源码复读、probe02及保护审计；本段尚不作最终通过结论。

## 微修后续核与最终局部结论

接替审查职责重新逐读最终源码SHA-256 `dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae`、冻结ADR/计划及原新旧测试，确认_Frame.append逐子项完成object key/标量freeze_node，已冻结子容器由其原解析完成时计一次，_Frame.freeze只执行当前容器freeze_node与有界tuple转换前后微步，没有宽容器重复skip扫描。公共wrapper及shared仍使用同一parser/ledger；未增加任意callback、clock、运行器、公开usage或包根API。UTF8/float/tuple仍是受既有资源界约束的不可抢占原子步，copy_row不附截止；单线程串行context及同进程反射限制保持原合同。

已读回[probe02 metadata](../test-reports/evidence/s3-synthetic-row-shared-review-probes-02-2026-12-12.json)、脚本及raw：最终dd9904及其余7份输入SHA均与当次before/after一致，exit0，raw摘要`2632065a9ebdb08dbd47285c8f44bcb53dced42e9fd96c95f23aa985a6e3ece0`匹配。该历史实际执行的729调用/354完整cutoff前缀/深4000容器已绑定当前最终源码，本次不重复并不冒称由接替角色重新执行全部探针。

本次另实际执行一个针对修正点的窄探针：1000个空子数组手算1003nodes、1text、1002containers，完整结果正确；在freeze_node ordinal500前停止，已执行前缀精确500、失败无部分结果、后继旧ledger零checkpoint访问。AST检查也确认freeze体无循环或推导式，结合源码逐读排除原重复扫描。UTC2026-12-12T09:20:14.870664+00:00至09:20:14.883813+00:00，现有Python命令exit0，八输入前后稳定，见[本次探针与读回证据](../test-reports/evidence/s3-synthetic-row-shared-review-continuation-2026-12-12.json)及同名py。该有限样本不作全局复杂度、硬实时或生产容量证明。

独立读回测试职责continuation01目标35/35、旧公开38/38、全单元974/974及continuation02规格741/741，四份metadata的exit0、前后身份与raw摘要均实际核对，全部绑定dd9904；冻结ADR a3d483、计划61f2、新测试6ef274与旧测试52dddc不变。微修后六处旧源hash失败已由测试保留原输出；旧97796的首次规格Green和微修后失败均未覆盖，不把库存维护本身称新增业务TDD。

保护维护另以独立只读脚本重新逆构：原106输入中99项逐字未变，仅已授权源码及六guard变化。四处直接guard将最终dd9904还原为原bb53、两处manifest路径还原为本节点前v2指向，六份逆构SHA均精确匹配原保护基线；未删除断言或改变其他检查。两份新shared v2 successor只变当前源与必要传递guard摘要、追加s324_freeze_refinement注记；去除注记并还原sha256后与原manifest结构精确相等，当前sha256条目逐项匹配文件，原manifest摘要不变。见[独立保护审计](../test-reports/evidence/s3-synthetic-row-shared-review-continuation-guards-2026-12-12.json)及同名py。

**S3.24给定行纯核心最终独立实现审查通过，无剩余局部阻断**；原35项缺API Red、首实现、微修和最终Green的身份/范围分别保留。主代理最终静态整合另记。完整reader Ready仍须ADR-0040所列合格独立发布夹具、当次目标根能力、实际clock接缝及共享I/O/时间oracle；本层只具备给定bytes共享node/text与step中断，未证明文件取得前预算、当前授权/trust、清单闭包/真零、发布恢复或来源真实性。ADR-0040 RT17/18、42条AC/trace、真实服务/事务、商家UAT与生产验收状态不升级。
