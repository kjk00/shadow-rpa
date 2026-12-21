# S3.25 独立人工 synthetic 夹具准备审查

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。审查只覆盖独立人工字节蓝图、手算预期及当次runner自有临时根的有限平台材料；本轮不存在ADR-0040 runtime/control，不把测试stand、锁或自报状态视作同runtime同控制门。

## 范围与初审门禁

已独立读回ADR-0038、0040、0041及S3.23平台失败/审查记录。开发独占新ADR-0042，测试独占新蓝图/计划/有限探针，审查独占本报告和新审查证据，主代理整合主文档。既有源码、测试、0038/0040/0041、锁与trace的独立预备身份已新建保存于[审查基线](../test-reports/evidence/s3-independent-synthetic-fixture-review-baseline-2026-12-12.json)；不修改这些输入。

与开发/测试收敛的最小范围：独立手写两分片三occurrence非零材料、独立真零材料、手算原生值/顺序/闭包/计费，并在当次自建两空根核验有限平台原语。必须明确qualified_publication、runtime_present、control_present均为false；两次名称可见只记录package_name_visible/catalog_name_visible准备事件，不称资格生效、committed或读取完成。运行后关闭销毁自有临时根，蓝图可重用，本次根/能力证据不能转授未来reader根。

| 风险 | 本轮门禁 |
| --- | --- |
| oracle由被测实现自证 | manifest/catalog/shard字节及预期行序/值/闭包人工独立冻结；不调用src或从读取结果/目录枚举反推预期。标准SHA只核对字节，不授权来源或全集 |
| 原子可见而非覆盖保护 | package目录及完整已关闭catalog临时文件分别用已核验EXCL原语；既有空/非空目标与记录原字节不变，不能先exists后rename或hardlink形成nlink2窗口 |
| 当前根身份失配 | 能力记录绑定当次父目录、两根dirfd/device/inode、OS/runtime/原语；历史临时根通过不自动启用当前或未来根 |
| 授权/trust自报 | fixture文件和准备stand不能签发当前scope/revision/trust；实际runtime/control保护发布边界仍待后续实现与独立验收 |
| 清理误删/旧证据失真 | finally仅按runner创建拥有记录清理，不接受任意用户路径，不跟symlink；根身份失配拒清理并如实报告，不把销毁unknown/orphan解释为未提交或恢复 |
| 环境缺失误计通过 | 旧socket PermissionError保持not_run，未实测项单列，不绕审批；原语能力和业务Red/Green分别记录 |

上述为准备节点范围建议，不是Ready或执行通过。待ADR/计划/蓝图落盘后独立核对手写oracle、实际探针和输入保护，再记录最终结论。完整reader合格发布、真实时间、当前权限/trust、来源/服务事务、42条AC/trace、商家UAT及生产验收状态不升级。

## 有限准备输入读回

独立逐读ADR-0042与测试计划，并实算确认冻结输入：ADR SHA-256 `702cb4c13f1a9a965c14e1e9f8c63d81164c7fe3ba0dbd2bc99a18b8fa627f43`、计划`e745c681908e80723e47ef45cbb5530f2cc2e2902a5fa740d0fda1fe12bc9115`、蓝图`3b884e8dcc5ff8a42068413acb351fd26d4b974dde23093d74240972c8b7fb68`。能力准备明确不替代0040控制门；FIFO/hardlink/目标替换/逐项目录消费等必要项已进入计划，socket/device/并发等未覆盖项单列。允许主代理冻结为“准备脚本写作/复核”范围，不是业务Ready，也尚未批准探针执行。

独立手写Python原生literal，与蓝图expected及三行原始JSONL解析结果逐级核对精确type、dict键序、array行序、码点与finite float/signedzero；没有调用src、eval/exec审阅字段或从实际执行文件生成预期。A/C各9nodes9text，B7nodes15text，累计25nodes33text、最大depth2/intbits2；A😀为2码点，JSON整数-0为int0，-0.0为保留负符号的float。A/C值相同仍保留三个不同occurrence，不能去重。两个包与catalog/manifest精确键和人工身份、ordinal/path/行序闭包、六文件固定长度/hash均匹配。实核证据见[蓝图审查脚本](../test-reports/evidence/s3-independent-synthetic-fixture-review-blueprint-2026-12-12.py)及[结果](../test-reports/evidence/s3-independent-synthetic-fixture-review-blueprint-2026-12-12.json)。

expected_rows_python_literal仅供审阅，不作为执行表达式。人工payload为任意合成对象；source_kind=standard/entity=order只是固定metadata占位，不表示标准订单数据、required_fields通过或业务内容验收。零包只核本合成格式下独立身份与空manifest/存在空shards的材料，不从不存在目录推零。下一步需独审实际准备脚本的定位、no-replace、固定oracle与清理，再由主代理确认有限执行。

## 准备脚本执行前审查

独审只读初稿发现原生text literal误转义为退格加其他字符，与冻结A😀不同；逐项primitive失败仍保持not_run也不利于真实记录。均交测试在执行前修正，没有运行已知错误脚本或修改冻结三输入。测试另补本机SDK声明/man摘要和catalog最终文件身份。最终脚本SHA-256 `5821e5b8e7e3c1a70cf08ebe5085fd36fcd37f14ee9282f46f56f89cca271a97`已逐读及AST只读核对，未导入或执行probe。

确认：人工原生A😀 literal为2码点；不导入src、不eval/exec；两空根先登记后各自核9项原语，失败分项标fail而未启动后项保留not_run；同目录EXCL成功后registry按源前缀迁移全部后代，既有目标失败保留源/目标stable身份；check_package从固定expected对比实际项、字节及类型/键序/signedzero，目录前后元数据稳定；清理仅uid/device/inode/type匹配的登记对象，未知项或身份变化拒递归，不跟symlink。SDK文件只作本机声明佐证，不能取代当次根结果；完整catalog关闭重读后才使名称可见，事件保存最终regular文件身份。

执行前有限脚本审查无剩余阻断，见[只读审查记录](../test-reports/evidence/s3-independent-synthetic-fixture-review-script-2026-12-12.json)。已建议主代理冻结该身份后，仅授权测试角色运行一次有限准备；本角色不运行准备probe。实际结果/清理仍待读回，本结论不是业务Ready、合格发布或执行通过。

## 实际结果读回与最终结论

主代理冻结脚本5821e5并授权后，测试职责于UTC2026-12-12T10:48:56.180616+00:00至10:48:56.204881+00:00实际执行prepare-01，exit0。独审读回[raw](../test-reports/evidence/s3-independent-synthetic-fixture-prepare-01-2026-12-12.txt)及[metadata](../test-reports/evidence/s3-independent-synthetic-fixture-prepare-01-2026-12-12.json)，raw SHA-256 `58ea6a70e9a24a94fcf57ddf2c40e0dcb9c4555814bdfb1b3cd262f609a44da5`实际匹配；ADR/计划/蓝图/脚本四输入前后及现时摘要一致，没有重复执行准备脚本。

当次Darwin24.6.0 arm64/Python3.12.15的catalog/packages两根分别9项、共18项primitive通过；两根uid/dev及不同inode明确保存，目录和完整file EXCL实际成功，并对既有file、空目录及非空目录返回EEXIST(17)，脚本检查源/目标身份与原字节不变。SDK header/man现时摘要与记录相符。两包固定字节/hash、三方闭包、有序原生行/类型/键序/signedzero、独立真零材料实读检查通过；结果表中的固定长度/hash为审阅过的预期，实际一致性由脚本逐文件实读断言建立，不能把表本身当权威。

四个可见事件严格为非零package→catalog、零package→catalog，每个package事件时catalog名缺失，两最终catalog文件为0600/regular/nlink1，保存实际device/inode。没有把名称可见称登记资格生效。正常finally清理报告removed、登记对象剩余0、父根已不存在；本审查结合已读的uid/dev/ino/type受控清理源码和实际exit0接受该当次结果，不重新寻找或复用已销毁根，不把清理当unknown恢复或未提交证明。socket仍沿历史环境限制not_run，device/业务并发/当前scope-trust控制门/真实时间与业务Red-Green未执行。

测试另于UTC10:49:14.249674+00:00至10:49:16.413681+00:00实际执行既有规格741/741、exit0；独审核对原始输出摘要`eb67e69fa788ecfb77d244174a320dc400e2fda25cc825e1e22396cdd727d355`和前后输入身份，scope明确existing_spec_regression_only/business_green=false。独立重算审查68项及主代理114项原保护基线，全部逐字一致，未维护旧guard或改源码/旧合同/测试/依赖/trace。读回与保护审计见[最终审查证据](../test-reports/evidence/s3-independent-synthetic-fixture-review-final-2026-12-12.json)及同名py。

**S3.25有限人工夹具蓝图与当次根准备审查通过，无剩余本节点阻断。** 本轮确实补出独立手写bytes/手算oracle与绑定当次两根的真实原语、闭包和销毁证据；不是仅新增文字，也不是业务TDD。qualified_publication/runtime_present/control_present/capability_transferable均false，reader Ready保持关闭。未来必须建立真实runtime/control生命周期，在另一次原先不存在的两空根重测能力、同活runtime同control门核当前发布主体/scope/revision/三trust，再由独立fixture发布器完成受保护生效事实；随后冻结真实clock/metadata/reader共享预算与故障oracle，按独立Ready→真实Red→限定实现→Green/Review推进。完整42条AC/trace、真实来源/服务事务、商家UAT与生产验收状态不升级，主代理最终静态整合另记。
