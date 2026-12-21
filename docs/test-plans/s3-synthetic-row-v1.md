# S3.22 有界 synthetic JSONL 单行解码独立测试计划

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-SEC-001。依据 [ADR-0038](../adr/0038-local-synthetic-content-source.md) 的 synthetic 字节与有界解析义务和 [ADR-0039](../adr/0039-bounded-synthetic-row-decoding.md) 精确合同。独立核对结论见下；主代理冻结身份及明确授权后才写行为测试/运行缺失API Red。

## 范围和独立预期

目标只解码给定一条原生bytes JSONL行，无文件I/O、catalog、来源验证、完整包读取、权限、重试、服务事务或见证。候选API为 `decode_synthetic_row(raw, *, expected_occurrence_id, policy)`，模块 `shadow_rpa.execution.synthetic_row`；policy为精确原生dict，五个显式原生非负int限额：max_bytes、max_nodes、max_text_codepoints、max_depth、max_integer_bits。精确结果/错误阶段以独立冻结ADR为准，不由测试猜定。

测试直接构造手写原始bytes及手算期望，不调用实现或标准JSON解码器生成oracle。允许测试辅助函数只拼接固定ASCII envelope，不替被测解析器决定期望。payload精确类型用type身份判断，float signed zero用copysign，dict键序逐项比较，深树用迭代构造/检查，避免测试自身递归成为失败。

拟约35–40个命名unittest方法，以少量表驱动子例覆盖关键边界；每个方法先明确断言模块/API存在，缺模块时产生可核验的行为缺失assertion，不把ImportError、SyntaxError、工具失败或超时当作有效Red。

## 计划覆盖

- raw/expected/policy严格原生类型、必需参数无默认、policy五键精确集合、bool/子类/恶意对象/元类及非法键无hook；参数检查先于读取raw长度或解析。
- bytes为0/恰限/超1，末单LF、内部LF/CR/CRLF/双LF/缺LF、SP/HT边界、escaped控制符与原始控制符、BOM、非法UTF8。
- 精确row object两键，envelope键序不影响，value必须object，occurrence严格UUID；额外/缺失/重复键、转义解码后同键、嵌套payload重复键、尾随第二值/逗号/截断、禁止NaN/Infinity及非JSON数字/字符串/词法。
- 所有原生JSON值/嵌套结构和payload键插入顺序；bool/int/float类型区分，integer -0、finite float signed zero、binary64舍入/underflow/overflow、转义孤立surrogate和pair、Unicode码点保留。
- payload根深度0，dict键node/text和完整未知字段扫描，空object最低1node；五预算0/恰限/超1、跨容器累计、超深/超宽构造前限制、巨大整数不依赖解释器默认4300位限制。
- 原始行完整格式与预算先于expected occurrence不匹配；词法/结构/预算发现首错依ADR冻结阶段，不为寻找更早code扫描后项。
- 深1500级合法树及超1拒绝；成功结果深冻结/slots、公开repr/str脱敏；copy_row失败None，成功每次独立原生dict/list，修改前次副本/输入policy不影响结果或后次副本，深复制不依赖递归。

手算小树 `{'x':[None,3]}` 为5nodes/1文本码点/深度2/int幅值2bits；空value为1node/0text/深度0/intbits0。occurrence_id与row envelope不计payload nodes/text/depth。对象键/值和数组元素均为父depth+1。文本按完整合法解码码点增量收费，配对surrogate算1，合法产生码点超限优先于后见未闭合；key完整decode后重复优先于后续缺冒号。值/键确认允许起始token后先depth再node，未知起始字符先格式拒绝；数字先扫描完整合法词法/分隔再按int/float分支处理。不能沿用ADR-0032已构造容器的len下界预检。

整数合法长数测试直接手写数字词法`1`加5000个`0`，独立expected为`10**5000`，bit预算20000；不以被测解码器或`int(decimal_text)`计算oracle，也不改解释器digit cap。浮点测试以手写已知精确二进制可表示值、signed-zero和`9007199254740993.0`舍入至`9007199254740992.0`；超长指数与溢出/下溢边界按binary64合同判断。深1500构造使用`{'x':`后1500个`[`加`0`及匹配尾部，手算深度1501、nodes1503、text1；逐层iterative检查副本，不递归assertEqual深树。

精确code沿ADR：INVALID_SYNTHETIC_ROW_INPUT、SYNTHETIC_ROW_BYTE_BUDGET_EXCEEDED、INVALID_SYNTHETIC_ROW_FORMAT、INVALID_SYNTHETIC_ROW_ENCODING、SYNTHETIC_ROW_DEPTH_EXCEEDED、SYNTHETIC_ROW_NODE_BUDGET_EXCEEDED、SYNTHETIC_ROW_TEXT_BUDGET_EXCEEDED、SYNTHETIC_ROW_INTEGER_BUDGET_EXCEEDED、SYNTHETIC_ROW_OCCURRENCE_MISMATCH。参数policy→expected→raw；然后bytes→framing→全正文UTF8→文本顺序JSON/envelope/payload→尾随检查→expected occurrence匹配→深冻结。

结果只公开passed/error_code与copy_row，frozen/slots，公开repr/str无内容；测试不依赖私有tagged节点名字。两个内容相同的decision采用身份eq/hash；成功copy_row按occurrence_id/value顺序重建全部原生容器，每次容器无别名共享，失败None。结果内部深冻结义务由独立实现审查核验，黑盒通过反复副本隔离及无公开可变引用验证其可观察后果。

## 独立合同核对结论

2026-12-12，测试侧已逐读ADR-0039第2–5节，精确输入、原生映射、增量预算/阶段、深冻结副本和脱敏结果均能以独立黑盒oracle表达，无测试侧Ready阻断。只读/无I/O和private tree实现义务仍须实现审查，不以黑盒结果替代源码核验。待独立审查及主代理冻结ADR/计划SHA后才写测试，测试作者不先写src。

## Ready、真实Red及后续独立验证

Ready前必须可独立判断：完整签名/结果字段与copy_row、错误集合和首错阶段、JSON数字/Unicode映射、预算计费与增量构造时机、深树迭代要求、禁止调用输入hook、结果冻结与脱敏。主代理冻结ADR/计划身份后，测试只在授权路径写行为测试，独审确认oracle后运行目标真实缺模块/API Red。

实际Red/Green及最终回归使用现有`.venv/bin/python -B`与unittest；本轮不安装依赖。经主代理批准，必要精简原始输出和metadata仅以新文件写入 `docs/test-reports/evidence/s3-synthetic-row-{red,green,final}-2026-12-12.{txt,json}`，只按实际阶段创建，不覆盖首次失败。metadata记录UTC/精确命令/exit/raw SHA、冻结ADR/计划/测试及必要源码/依赖/trace身份；冻结输入意外变化立即停下并报告，不悄悄刷新oracle。

测试取得有效Red并交主代理/审查核验后才允许开发实现唯一模块；测试角色不写src。Green后独立目标、全单元、完整规格和必要静态检查；旧源码清单不兼容应保留首次失败并由主代理最小维护，不删断言或改预算掩盖缺陷。

## 未验收

通过本层只能证明给定单行按受限synthetic v1解码。读取器/发布器、文件系统/no-follow、清单完整闭包、来源/权限/信任、production catalog、服务事务、HTTP/MySQL、完整verify/complete/checkpoint、Agent/浏览器、商家UAT和生产验收仍planned/not_run。完整42条AC/trace不升级，不因合成纯层通过声称业务批准。
