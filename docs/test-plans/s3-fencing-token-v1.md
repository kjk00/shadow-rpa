# S3.4b 共享FencingToken绝对末尾合同测试计划

状态：2026-12-07 oracle草案，待独立Ready。依据 [ADR-0018](../adr/0018-fencing-token-wire-format.md)，主链 REQ-EXEC-003 → AC-EXEC-003-01 → T-EXEC-003-01，关联REQ-AGT-001。完整42条AC/trace及运行时验收保持planned/not_run，草案不视为业务批准。

只修未发布v1的共享FencingToken.pattern：ASCII正十进制字符串，绝对末尾无任何字符；不trim/coerce，不添加min/maxLength，不新增src、HTTP或持久化行为。真实租约、权威最新token、单调性和资源归属不由格式证明。

## 固定oracle和完整实例

固定向量见 docs/test-fixtures/s3-fencing-token-v1.json：49向量（6合法、43非法），22完整模板。每向量分别验证原始FencingToken和22个完整对象，共1127个实例有效性检查。原始Schema和完整嵌套实例分开报告，不能以抽取字段验证冒充完整对象接受/拒绝。

6合法向量为1/9/10/超过IEEE-754精确整数范围/30位/8192位ASCII正整数字符串；长向量只证明该固定长度无数值转换/业务cap，不证明无限输入容量、DB宽度或性能。43非法包括0/前导零/正负号/小数/指数/十六进制/字母、前中后空格、尾LF/双LF/CR/CRLF、前LF、tab/VT/FF/NUL/NEL/NBSP/EM SPACE/U+2028/U+2029/U+3000/BOM/零宽字符、阿拉伯和全角数字、Unicode数字后缀，以及number/bool/null/array/object。

直接引用必须由AST独立扫描确认恰好12处，所有字段仍只引用共享对象：ClaimResponse、HeartbeatRequest、HeartbeatResponse、EventBatchRequest、RecordsRequest、CompleteRequest、AttemptStatus、ArtifactUploadRequest、ArtifactConfirmRequest、CancelObservedRequest、CancelObservation、CancelCommandStatus。各模板的其余字段必须完整合法，先用原token=7验证所有基线，不能让无关缺字段造成假拒绝。

22模板覆盖12个直接对象；额外覆盖heartbeat cancel/continue、event attempt/step、records order/product、complete四种outcome、cancel command pending/observed；另逐一仅替换CancelCommandStatus.observation.fencing_token、AttemptStatus.cancel_command.fencing_token、AttemptStatus.cancel_command.observation.fencing_token，其他内外层token保留合法，证明真实嵌套传播。

ClaimResponse包含真实WorkflowSnapshot和完整合成DSL示例。引用 ./workflow.schema.json 不删除/内联替换；测试离线registry按固定base URI注册本地原始schema，显式拒绝其余远程retrieval。只核验token，此轮不扩展日期格式能力；FormatChecker沿用已存在UUID等能力，不把配置存在当日期全覆盖。

## Ready、Red与守恒

开发先完成ADR/协议；测试/审查独立复核49固定预期、22模板及离线基线。主代理统一Ready后才新增tests/spec/test_fencing_token_contract.py，目标使用真实Draft202012Validator和完整components refs，不采用手写token分类器代替Schema。

预期unittest按原始Schema/每个模板各一个方法循环49subTests，另辅助方法核验meta-schema、本地/拒远程refs、12引用精确集合、fixture身份/trace、模板合法及输入不变、完整OpenAPI撤回唯一pattern后的守恒。统计须同时报告方法数和失败subTest数。旧Python合同应仅因单尾LF误接受发生真实目标Red；不能计入导入/环境/引用/无关模板失败。记录命令、UTC、实际测试解释器、退出码、failures/errors及OpenAPI/计划/fixture/test的SHA256。修复前OpenAPI基准为4da1afcf8defe23e4900f524c815712a2133a4cc626b440d4213ce62c0afc631。

主代理核实实际Red后开发才能只改共享pattern。新目标守恒检查将私有副本中该字段恢复旧值，再验证完整OpenAPI基准摘要；不能删除整个共享对象或允许其他字段漂移。主代理维护历史非目标门禁，保留首次全spec失败，然后只精确断言新pattern并还原单字段，沿用S3.4a增量保护及原历史hash。测试/fixture/计划Red→Green字节保持不变，执行结果补报告。

目标命令：.venv/bin/python -m unittest discover -s tests/spec -p test_fencing_token_contract.py -v。Green后独立全量unit/spec、M0、锁/diff和Review分别记录。未改业务行为，不称业务TDD、服务Ready或完整AC通过。

## ECMAScript与未验收边界

如果本地node可用，以原生RegExp和同49向量分别探测旧/新pattern；非字符串先作JSON string类型门禁，不能让RegExp隐式coerce冒充Schema类型验证。记录Node版本与实际差异；旧Node若本就拒绝LF，只记录这一结果，不推广Python缺口。该探针是正则/类型局部检查，不是JavaScript完整JSON Schema实现或全部引擎支持证明。

6上下文全部planned/not_run：租约/权威token、认证与归属、分配单调性、真实并发资源锁、请求/DB宽度与资源耗尽、生产HTTP/Agent接收及跨语言兼容。MySQL/Redis、Docker新构建、浏览器、商家平台、UAT和生产验收未在本切片执行。证据只用代码路径，不链接被Docker上下文排除的evidence，也不要求规格测试读取evidence。
