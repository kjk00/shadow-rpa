# S3.4b 共享 fencing token 格式独立审查

日期：2026-12-07。关联 REQ-EXEC-003 → AC-EXEC-003-01 → T-EXEC-003-01，并关联 REQ-AGT-001。仅审查 M0 未发布传输格式合同；不代表完整 AC、业务批准、运行租约或生产验收。S3.4a 的历史债务记录与当时证据保持原义。

## Ready 规格审查

ADR-0018 与 Agent 协议的单字段修复规格无阻断。唯一允许的合同修改为 `FencingToken.pattern`：`^[1-9][0-9]*$` → `^[1-9][0-9]*(?![\s\S])`。保留原 `type:string` 和其余对象/字段，不凭空增加长度或数字范围，不 trim、强制转型、按浮点数解释。

独立遍历当前 OpenAPI JSON，确认恰12处直接引用共享 FencingToken：ClaimResponse、HeartbeatRequest、HeartbeatResponse、EventBatchRequest、RecordsRequest、CompleteRequest、AttemptStatus、ArtifactUploadRequest、ArtifactConfirmRequest、CancelObservedRequest、CancelObservation、CancelCommandStatus 的 properties.fencing_token。另须检查三个间接嵌套路径：CancelCommandStatus.observation.fencing_token、AttemptStatus.cancel_command.fencing_token、AttemptStatus.cancel_command.observation.fencing_token。直接引用与嵌套实例不混计。

Ready 重点为：合法 ASCII 1/9/10、大整数文本及长串；非法零/前导零/正负号/小数与指数/首尾中间空白/尾LF、CR、CRLF、Unicode行分隔符/Unicode数字/JSON非字符串；完整对象只替换目标字段，避免其他错误造成假拒绝。Python 的实际旧 Red 与 ECMAScript 实测分开；JavaScript RegExp.test 对非字符串会强制转型，必须先做 string 类型门禁或仅对字符串报告正则结果。

测试 oracle/计划独立 Ready 通过，无阻断。49个固定向量（6合法、43非法）、22完整模板，共1127次标量/完整对象有效性检查；6个上下文均 planned/not_run。fixture SHA-256 为 `6e4b389514b0273df973fe03c41d3517d3a3b10a629f2928d46c48be2bf2d397`，计划为 `be68298042c75877a03a351b9a37f91d6a8f613a960b59f81e7e9257291f673c`。独立用字符串首字符/逐字符ASCII集合判断核对49个期望，全一致；以私有Schema副本内联本地原workflow schema的资格探针确认22个原token=7的完整模板均合法。正式测试仍须用原始相对引用与离线registry，不以内联资格探针替代正式引用验收。

## 实际 Red 独立复核

已核验 `docs/test-reports/evidence/s3-fencing-token-red-2026-12-07.txt` 及其 metadata：旧 OpenAPI SHA-256 仍为 `4da1afcf8defe23e4900f524c815712a2133a4cc626b440d4213ce62c0afc631`；29个测试方法实际运行，23个失败 subTest 全部且仅为 `lf_suffix`（标量及22完整模板），errors=0。目标对象被误接受，诊断为 `True != False`、无 Schema 错误关键词；辅助方法与完整模板基线均通过，未把导入、环境、引用或其他结构错误算作目标 Red。测试 SHA-256 为 `1bf3b164db050d04cc55a43df12dd0f9f5773e005e39dc8a1cce39795dbdb54b`，输出 SHA-256 为 `eeb5b26d3d04cd36c16028145fb1c556877a91c4abf2271ed18788faa6b3f46a`。metadata 的输入前后摘要一致。

新增测试使用真实 Draft202012Validator 验证完整对象，仅替换固定 token_path，保留原 workflow 相对引用并以固定 URI 的离线 registry 注册原 Schema；未抽取字段替代完整对象验证。Oracle/计划/测试的 Green 摘要已与 Red 核对一致。

## Green、守恒与独立变异复核

审查结论：本地合同子范围无阻断。审查侧重新执行 `.venv/bin/python -m unittest discover -s tests/spec -p test_fencing_token_contract.py -v`，29个方法全通过，覆盖49向量×（标量+22完整对象）=1127次有效性检查；未新增业务实现。以独立读取的本轮修复前 OpenAPI（原始字节 SHA-256 与基准一致）递归比较当前 JSON，唯一结构差异为 `components/schemas/FencingToken/pattern`，当前合同 SHA-256 为 `1a8e0ae70183d4c75be7746965750407b660238ec30bc80c3913479287b05e6f`。type 与所有其他字段不变。

已核验测试角色的 target-green、first-full-spec、final-full-spec、unit-green metadata/输出：目标29方法全过；首次全spec为554方法、1failure、0errors，唯一失败是旧历史保留摘要且原输出已保存；维护后554方法全过；unit为744方法全过。Red→Green间 fixture、计划及新测试的字节摘要均守恒。这里区分已执行本地检查与未执行生产验收，不把初次旧门禁失败隐去。

历史门禁修订只在私有比较副本断言精确新 pattern 后回退这一个字段，原 `PRESERVED_OPENAPI_SHA256` 和 S3.4a 每一新增对象/字段固定摘要保持原值。审查侧直接调用该门禁，基线通过；随后每次仅改变私有 OPENAPI 副本的一个值，七种变异均实际被拒绝：旧pattern、错误pattern、token.type改为integer、token新增description、token新增maxLength、S3.4a CancelObservation水位minimum修改、既有Uuid.type修改。pattern变异在精确断言失败，取消对象变异在S3.4a固定摘要失败，其余变异在原历史摘要失败。未改动真实合同文件，探针前后合同摘要一致；未删除整个共享对象、更新原历史摘要或跳过旧增量核对。

审查侧及正式证据均观察到 Node v26.13.1 对旧/新 pattern 的49向量结果与 oracle 一致，旧表达式已拒绝单尾LF。正式探针显式执行 string 类型门禁；这只是原生正则/类型检查，不是 JavaScript 完整 JSON Schema 接收器验收。Python 旧 Red 不能推广为所有引擎缺陷。

## 运行时边界

格式合法不证明当前 token、单调性、按整数语义比较、tenant/Agent/account/attempt绑定、认证、有效租约、锁互斥或未知副作用隔离。真实 HTTP 接收器、数据库宽度、资源/请求体限制与性能、MySQL并发/崩溃、Agent、业务UAT和生产验收仍需后续门禁。
