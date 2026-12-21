# S3.22 有界 synthetic 单行解码独立审查

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-SEC-001、REQ-WF-001。审查范围为 [ADR-0039](../adr/0039-bounded-synthetic-row-decoding.md) 单条给定原生 bytes 的有界纯解码。完整42条 AC/trace、实际来源/读取器/发布器、服务事务、商家 UAT 和生产验收不升级，不表示业务批准。

## 独立合同 Ready 审查

逐读 ADR-0039，并对照 ADR-0038 的字节/数字/Unicode映射及 ADR-0032 的原生值计费。API 仅 `decode_synthetic_row(raw, *, expected_occurrence_id, policy)`；无默认、无路径/I/O/时钟/回调/权限。exact bytes、expected小写UUID、policy五项精确原生类型在解析前检查；确认未知键为原生str之前不set/hash/lookup，拒绝输入hook。最大行字节在正文复制/UTF8解码前限制，允许有界正文整体解码但禁止先递归建立JSON树。

首错按参数、字节、单LF framing、严格UTF8/BOM、文本顺序的JSON/预算、最后occurrence匹配。payload根深度0；dict键和每个值节点均计费，进入允许token后先depth再node；完整合法解码码点在append前text收费，surrogate pair合并后只计1。未知token先格式拒绝，未闭合字符串如果已生成的合法码点先超text则先预算拒绝。重复键按解码后字符串判定，完整键结束即检查，早于其后缺冒号/值。数字先完整合法词法与分隔边界，才区分int/float；int逐digit构造且每步bit检查，不依赖默认十进制位数限制，不以任意预算大小移位；float只在有界token内转binary64，非有限拒绝。

此处是token逐项前置计费，故不套 ADR-0032 已有内存容器的直接子项len下界预检；该差异在ADR内已明示，并未改既有纯函数合同。手算空value为1节点/0文本/深度0；`{'x':[None,3]}` 为5节点/1码点/深度2/int幅值2，与计划一致。

结果普通赋值冻结、slots、repr/str只含状态/code；私有标签区分object/array，元组/冻结节点深冻结全部容器，eq/hash仅身份。显式copy_row每次迭代重建新原生dict/list，保存全部类型/顺序/码点/signedzero；只在此方法交付成功完整内容，失败无部分树。调用方输入及返回副本均不能反向修改历史结果；不承诺抵抗进程内反射。

结论：**ADR-0039 有限纯解码合同无当前 Ready 阻断**。读回ADR SHA-256 `6208613ab1f2d56794448695e729b03ea8d12db887e852330d90dea0c54fd112`；最终计划 SHA-256 `86ccc1dda25300b549cb7d9b38b1dc29b6dc0eb5468fddf0959f579c61c7863e` 已同步精确code/阶段，主代理随后冻结两者并授权测试。此审查本身不代替主代理的Red授权，更不表示已有Red/实现/Green。已提醒独立测试覆盖超过4300位整数的合法正例与预算拒绝例，避免实现简单拒绝所有长整数却冒称不依赖解释器位数限制。

## 后续独立核验

主代理冻结一致ADR/计划后，测试先编写并运行缺失API实际Red；本审查再读独立oracle、原始输出与执行身份。只有主代理核验后可授权唯一新模块实现。后续独审重点为迭代解析的状态/逗号与结束边界、surrogate和重复键、数字词法与预算构造前保证、深冻结及copy的调度空间、异常脱敏及无hook。必要风险探针将直接调用公开API，不使用被测实现生成oracle。当前未写src、行为测试或实际探针。

## 独立测试 oracle 复核

主代理授权后，逐读 `tests/unit/test_synthetic_row.py` 全38个方法；测试 SHA-256 `52dddc4cdb162f273f7279a4e940cc114461c04fa1ab863e78664f914c67e566`，ADR与计划仍匹配上述冻结身份。手写raw与预期未调用被测函数或标准JSON解码器生成答案；辅助line仅拼固定envelope。AST只读复核易混淆字面量，escaped LF/CR/Tab、转义 surrogate/nonBMP重复键均为目标原始字节，不是测试Python误解码。38方法均先显式断言API存在，缺模块时可生成可核验assertion失败，不能以ImportError/收集错误冒充Red。

原生类型/nohook、行/编码/JSON/首错、节点/文本/深度/int bit边界、合法5001digit整数与受控拒绝、float signedzero/最小subnormal/长指数、1500深树以及副本/身份eq/hash预期均与冻结合同相符。深树root+key+1500 arrays+int为1503节点、最大深1501；两者可独立手算。已告测试可按主代理授权运行真实Red，当前尚未将未读输出写成有效Red或实现授权。

## 真实 Red 独立核验

读回[原始Red](../test-reports/evidence/s3-synthetic-row-red-2026-12-12.txt)及[metadata](../test-reports/evidence/s3-synthetic-row-red-2026-12-12.json)，实际命令为 `.venv/bin/python -B -m unittest discover -s tests/unit -p test_synthetic_row.py -v`，UTC窗口05:53:11.228708至05:53:11.301527，exit1；38 tests / 38 failures / 0 errors。独立计数38条失败均为方法内明确 `missing ADR39 synthetic row API` assertion，不是环境/导入/收集失败。重新计算原始输出 SHA-256 `da0a0f2e6094e1fa6f41ddeefe80748fe9f7f7e6d9eac38dd7aae0742b44bc94` 与metadata相符，before/after字典完全相等，所有列明当前文件身份重新核验相符，目标模块仍不存在。

有效缺失行为Red成立，已告主代理；只有主代理可授权新增唯一业务模块。此时不声称实现、Green或完整读取器Ready。


## 最终实现独立复核（接替审查）

原审查角色因会话轮数限制中断，未写回实现结论；主代理指派接替审查角色完成本节。前文Ready/oracle/Red为原角色分阶段记录，不代表最终时点仍无实现。接替角色重新逐读最终源码、冻结ADR/计划及38项测试，没有修改业务源码或测试。最终源码SHA-256 bb53df3f13a8bb617b342378d5709ba035913100071e3cfa56ed9efdc96effbe；冻结ADR/计划/测试仍为前述6208613a/86ccc1dd/52dddc4c完整身份。

源码核验：未知输入先检查原生type身份，policy键确认原生str后才hash/lookup；字节上限先于framing/UTF8。显式frame逐token在构造前计depth/node，字符串合法码点append前计text；surrogate pair仅完整合法low escape时合并，完整解码键即检查重复。number先完整词法/分隔边界，再分float/int；有限binary64和逐digit bit检查不依赖整串int转换。没有json.loads、递归树解析、文件/网络/数据库/时钟/日志或用户回调。

可变frame不逃逸；容器关闭即转成区分object/array的frozen、slots、eq=False节点及tuple，不保留list/dict。decision采用身份eq/hash、repr只含状态/code；copy用iterator continuation每次推进一个子项，重建原生容器，不一次调度全部宽度。允许受max_bytes约束的文本和完整结果空间，不声称总内存O(depth)。

原实现c52f整数表达式先加ord再减48，0时临时值可到ASCII量级，不严格满足ADR额外最多4bits义务。主代理仅授权先digit=ord(char)-48，再value=value*10+digit。接替审查精确逆替换并重算，完全恢复首次源码SHA-256 c52f4c5b6052cc54e7e5bff0195c98d41a7045aab5b7e57d8c2bb673107fd984，无夹带变化。digit为0–9，临时10v+digit小于2^(bit_length(v)+4)，0时至多4bits。此义务由源码论证核验，不能仅用黑盒Green证明；合同及测试未改。

## 最终公开API风险探针

前审查消息报告初轮42探针、seed399的500组树及宽容器内存观察，但未形成持久raw；不把500组或内存数字列作接替角色执行证据。接替角色找到并逐读原42探针脚本，确认手写bytes/独立数学和原生值oracle后，对最终bb53实际重新执行 .venv/bin/python -B /tmp/s3-synthetic-row-review-2026-12-12.py。UTC2026-12-12T06:33:06.985552至06:33:07.110799，exit0，42组通过；源码前后SHA一致。

42组含非法number/literal delimiter与逗号状态、surrogate先text后坏转义、非BMP键碰撞、重复键与缺冒号首错、255/256及负整数bit边界、6001位合法整数、float signed-zero/下溢、深6000迭代解析/双copy及超深拒绝。脚本既有bytes中的反斜杠u字面量产生Python SyntaxWarning，原始输出保留；断言实际全部执行通过，警告不计行为Red。大整数用10**6000数学值核对，不作十进制repr。

[探针raw](../test-reports/evidence/s3-synthetic-row-review-probes-2026-12-12.txt) SHA-256 49fd9c60410639e05f99d0e1010bf7680ca7485eacd47ef24d963e18dc074785；[探针metadata及审计](../test-reports/evidence/s3-synthetic-row-review-probes-2026-12-12.json) SHA-256 296dcc5f6adb4039dcaf31088e85d71daa69b7c7c9eb9cdb8b2c4313df28354f，列明脚本路径/SHA、UTC、命令、exit、冻结输入和源码身份。均x模式新建，不覆盖旧证据。接替报告编写中一条外层JavaScript模板含Markdown反引号导致SyntaxError；Python未执行、文件未修改，不计行为失败，随后改正文完成。

## 旧guard与证据守恒审计

独立读109项整合保护基线，103项SHA不变；恰6份旧库存guard变化。撤回新增synthetic_row摘要、safety计数22→21、budget计数56→55及现行manifest路径后，六文件逐字恢复/tmp原始字节且SHA匹配基线。原断言保留，无删除/弱化验收条件，没有更新既有业务源码/锁/契约/trace掩盖失败。

现行handoff/budget v2逐项比较v1：仅最终synthetic_row SHA、必要rejected guard及budget中的handoff guard传递SHA改变，另附s322_integer_refinement元数据；exact_src_files、其余字段与SHA一致。v2 previous_manifest摘要独立匹配保留的v1；现行全部sha256实际重算相符。两轮首次spec失败raw与历史manifest均保留，没有改历史通过证据。

读回[Green2 metadata](../test-reports/evidence/s3-synthetic-row-green2-2026-12-12.json)和[final2 metadata](../test-reports/evidence/s3-synthetic-row-final2-2026-12-12.json)，所有raw摘要匹配、各自before==after。Green2最终源目标38/38、全单元939/939通过，规格六项期待旧源码SHA的失败保留；最小维护后final2规格741/741通过，69项当前输入身份完全匹配。这些为独立测试职责执行结果，接替审查没有重复整套单元/规格。

## 结论与保留门禁

**最终bb53实现的有限单行解码范围独立审查通过，无当前实现阻断。** 风险探针与合同一致，微修资源义务和六guard/两版successor受控维护均独立核验。主代理仍须完成M0静态、差异检查及整合记录。

给定bytes的单行预算不证明原始I/O边界、整包累计预算、manifest闭包/顺序/真零、当前授权/trust、来源接纳、见证或事务恢复。ADR-0038完整读取器/发布器Ready、真实来源/HTTP/MySQL/竞争/崩溃、Agent/浏览器、商家UAT及生产验收仍单列；完整42条AC/trace不升级，不把实现输入草案称作业务批准。
