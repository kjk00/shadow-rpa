# S3.24 synthetic 行解析共享预算与可中断微步独立计划

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001。范围仅给定bytes的纯解析内部前置层，不含文件/metadata读取、完整runtime、来源/权限/trust、发布/恢复。依据 [ADR-0041](../adr/0041-shared-synthetic-row-core.md)，测试侧已独立读回精确接口/固定错误/微步协议。行为场景均planned/not_run；主代理与独审确认局部Ready及冻结身份前不写行为测试或src。

## 独立 oracle

测试手写envelope与payload字节和预期原生值，不用被测API或JSON反解生成oracle。空payload为1node/0text/根depth0；value为x→[null,3]时5nodes/1text/最深2/int幅值2bits。两行累计10nodes/2text：恰限成功，9nodes或1text须第二行拒绝。depth每根0、integer bits每整数，不累计不同整数的位数。失败后的账本语义由ADR精确定义，禁止用重建/reset绕过已花费用或已终止状态。

本切片选择step-only可中断前置核心：_RowLedger(*, policy)、_RowCheckpoint(*, stop_before_step)、_decode_synthetic_row_shared(raw, *, expected_occurrence_id, ledger, checkpoint)。没有真实/manual clock或deadline脚本。每步开始前completed>=cutoff即拒绝，stop0在entry前停止，拒绝步不消费。stage/ordinal与global step形成确定观察记录；长字符串、数字扫描/构造、SP/HT、escape、冻结及UTF8/float前后可定位中断。测试先按手写输入独立断言必要stage存在、数量或上下界与顺序，再取特定已知stage/ordinal的global step作cutoff定位；预算/原生值/错误oracle仍手算，不由被测输出反推。

ledger公开只读观察为nodes_used/text_codepoints_used/failed，checkpoint为steps_completed/stopped与copy_trace不可变tuple三元组；stage ordinal及global step跨行累计。构造非法固定ValueError(INVALID_SYNTHETIC_ROW_CONTEXT)，共享参数非法INVALID_SYNTHETIC_ROW_INPUT且不改变合法context；解析失败poison且不回滚计费，后继返回SYNTHETIC_ROW_CONTEXT_CLOSED并零checkpoint访问。已停止checkpoint配新ledger返回SYNTHETIC_ROW_CHECKPOINT_STOPPED并使新ledger失败。共享max_bytes每行独立，不承诺总I/O。

stop0拒绝entry也poison已受理合法ledger；ledger.failed与checkpoint.stopped同时存在时CONTEXT_CLOSED优先。最终局部合同身份：ADR-0041 SHA-256 a3d483047568818ebfcd6b53c81be9689525fd73146ca26eb550ef09e28291d5；本计划最终身份由主代理/测试在写测试前另存证据，不以自引用hash写入本文件。

精确小样本stage oracle：空value完整raw每byte恰一framing_byte；payload x→[null,3]有5个freeze_node（root/key/list/null/int），两个容器各有freeze_before/after；token123有4个number_scan（3digits+delimiter）及3个integer_digit，true有4个syntax_char消费；metadata与payload string_codepoint总数按解码码点手算，payload文本预算仅payload。UTF8前后各1，合法float前后各1，非有限float无after。宽数组N个null有N+3个payload节点（root/key/list加N），freeze_node总数必须精确相等，不允许只在close处记一次。SP/HT每字符一syntax_char；长普通字符串每码点一string_scan及string_codepoint；Unicode hex每digit一escape_digit（配对surrogate8）。中断在这些固定stage已知ordinal定位；独立stage数量/顺序断言防止整体扫描后仅伪造末尾stage。

## 计划覆盖（planned/not_run）

- 精确私有构造/API、strict原生输入、未知对象/子类不触发hook；无新包根公开API。
- 跨行/片模拟调用累计nodes/text，0/恰限/超1，depth每根0、bits每整数；byte策略适用范围与账本失败/复用明确。
- 参数拒绝不poison合法ledger；解析开始后失败poison、后继零解析，不reset费用或篡改原ledger；首错与既有ADR-0039保持或明确限定新私有code。
- 内部长字符串/数字/whitespace/escape/容器开闭及冻结微步cutoff；UTF8与float前后中断；stop0零已消费步骤，before_result仍受cutoff。
- 结果frozen/slots/身份eq-hash/脱敏repr，copy_row独立且迭代；失败无部分内容，无输入、路径、正文或异常repr泄露。
- Unicode/surrogate、signedzero、数字超4300位、深度超递归限等既有公开行为保持；旧38测试不能替代新共享/中断Red。

数字oracle额外锁定完整词法优先：极长整数前缀后接.0或exponent在bits0下作为有限float通过；相同长前缀接非法尾字元/不完整小数/指数先FORMAT，不能先按bits失败；完整合法整数才进入integer_digit受限乘加。冻结逐节点stage必须在相应节点冻结之前，父容器不重复计子树。tuple转换是有界不可中断原子步骤，只有前后中断点；copy_row成本不附加到旧checkpoint，不冒称copy有deadline。

有限float正例固定为数字1后1000个0再接e-1000，独立预期1.0；另以0后1000个0不是合法整数词法，不能作正例。小整数位数已大于bits0的123.0为123.0；1后1000个0接.0溢出，应FORMAT而非INTEGER，不能误称所有长前缀浮点均成功。非法数字尾字元/小数/指数预期仍先FORMAT。

## 测试侧局部Ready核对

测试已独立逐读ADR-0041§2–5：精确strict上下文、policy快照、错误优先级、poison与保留计费、跨行微步累计、stage及原子步边界均能形成上述独立oracle；无测试侧技术一致性阻断。未知输入hook防护/冻结内部/公开共用同一parser仍需独审源码，不以黑盒替代。等待独审和主代理冻结当前ADR/计划；随后才写预计30–40个命名行为测试和实际Red。

## 执行门禁与证据

开发ADR、测试本计划与新测试、审查风险记录分写域。先独立Ready、冻结ADR/计划输入与测试oracle，再实际运行缺API/行为assertion Red，排除导入/环境/工具故障；主代理审核后才授权源码。目标Green和独立Review后运行相关回归，旧manifest/source guard失败保留交主代理维护，测试不改旧断言或依赖。

使用现有.venv/bin/python -B与unittest，不安装依赖。仅新建s3-synthetic-row-shared-testing-*证据，保存实际命令/UTC/退出/raw SHA与前后输入身份，失败不覆盖。真实/manual时钟、deadline/等待/OS调用和ADR-0040 RT17/18完整时间场景不在本切片；完整reader/runtime、I/O预算、catalog发布、权威来源、42条AC/trace、真实服务事务及业务UAT/生产验收保持planned/not_run。
