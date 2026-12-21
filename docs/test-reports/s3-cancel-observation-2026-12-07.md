# S3.4a 取消命令与观察回执合同执行记录

当前状态：2026-12-07 已完成局部合同规格/固定oracle Ready、测试自身缺陷修正及重新独立Ready、修正版实际Red、限定OpenAPI修订及首轮独立目标Green；全量规格旧门禁已精确维护，期间PathItem维护缺陷已修正；独立目标174、unit744、spec525通过，主文档整合后M0/锁/差异通过，独立Review无阻断。主链 REQ-EXEC-005 → AC-EXEC-005-01 → T-EXEC-005-01，附属合同测试ID T-EXEC-005-02；关联 REQ-EXEC-001/AC-EXEC-001-01。完整42条AC/trace仍 planned/not_run，草案未获业务批准。

范围仅为 ADR-0017 的未发布v1 HTTP声明与Schema结构。本地合同Red/Green不称业务TDD，不证明运行时认证、租约、事件串行、状态/锁联动、幂等、水位取样、MySQL或生产行为。

计划和fixture中的待Ready状态文字是Red前冻结快照，字节保留不代表独立Ready仍未执行；本报告记录实际门禁结果。固定fixture为167个合成实例（23合法、144非法）及12项未运行上下文。主代理与审查确认计划/oracle Ready后添加174个unittest方法（167固定实例、7辅助检查），没有新增或修改src、依赖或基础设施。环境为Python3.12.15、macOS15.7.7 arm64、jsonschema4.26.0、referencing0.37.0；FormatChecker在本测试实例独立注册date-time日历checker，未修改全局注册。环境版本探针输出保存在 docs/test-reports/evidence/s3-cancel-observation-environment-2026-12-07.txt：实际执行测试的 .venv 子进程为Python3.12.15；metadata中的runner_python=3.15.0是运行证据包装器的宿主Python版本，不能当作测试解释器版本。既有共享FencingToken的美元尾锚点接受尾LF是已知继承格式债务，本切片不修复，也不宣称Green证明严格绝对末尾格式。

## 首次执行与测试纠正

精确目标命令：.venv/bin/python -m unittest discover -s tests/spec -p test_cancel_observation_contract.py -v。首次输出保存在 docs/test-reports/evidence/s3-cancel-observation-red-2026-12-07.txt，对应metadata记录精确UTC起止、命令、退出码、输入前后SHA-256。实际174方法、147 failures、0 errors、退出1；147中含1项非目标失败：新测试将继承Agent安全要求误写为 agentBearerAuth:[]，而旧全局为 agentBearerAuth:[agent:execute]，导致既有只读GET断言失败。不能把147全部作为缺失行为Red。

审查同时指出：辅助本地引用遍历全OpenAPI会碰到既有相对文件 ./workflow.schema.json，不应按本轮纯本地fragment引用规则拒绝；首次该检查在更早的目标Schema缺失断言处停止，尚未触发此问题。纠正遍历范围为本轮目标Schema和两条新路由，保留既有相对引用合同。两项均为测试编写修正，167例fixture及预期没有改变，OpenAPI也没有改变。原始首次日志、metadata和身份不覆盖。

首次测试SHA-256为 ef1c4d8fa4609f63cc2abebcc5538c633a35cf43b1684c86e70496ea9d1c5598；纠正后测试为 8a64aecbeb6b028a48e59b1744531d2f45f1acc219a498293b9b1dc37a475c3d。固定fixture SHA-256为 430c638cd46456c7034e6c5ad1a4307b0de61e327e6ca0cacb2928c1520c8bf1，计划为 c09e402329b405f39682ff54312642ff0bd1bf949f12e00c9329feeaf5123e41，未修复OpenAPI为 1d89e0539f49d444cca19c645f0cced9c5ecf4699898675a591bd17607aed556。

## 修正版实际Red

审查独立核验修正版测试Ready后，以相同精确目标命令重新运行，实际174方法、146 failures、0 errors、退出1。输出保存在 docs/test-reports/evidence/s3-cancel-observation-corrected-red-2026-12-07.txt 及同前缀metadata。Red执行前后所有记录输入SHA-256不变，包括旧OpenAPI、167例oracle和修正版测试。

146项失败分为：136项新增DTO不存在的明确合同断言、7项既有完整实例真实误判、2条新路由缺失、1项目标Schema集合缺失。7项实例分别为complete成功引用观察回执、cancel心跳合法ID、cancel心跳带原因、cancel心跳缺ID、continue心跳违规原因、AttemptStatus待观察命令、AttemptStatus已观察命令。新增DTO缺失时用明确存在性断言失败，未执行不存在的引用，不以unresolved ref、import或环境error冒充Red。已有GET继承权限保护、format checker和remote retrieval等辅助检查通过。此Red是合同结构缺失证据，不是业务TDD。

主代理核验修正版实际Red后方可通知开发限定修订。合同Green、旧保护门禁的合法增量兼容维护和最终回归另记，不能用后续成功覆盖上述首次失败。

## Red完成时计划的后续检查

Red完成时，开发限定修复、独立目标Green、全量unit/spec、M0、锁/diff和最终Review均尚待执行；后续实际结果见下列章节。旧非目标OpenAPI保留测试与合法新增DTO/路由的兼容维护由主代理负责，不删历史保护断言或重算历史hash，首次真实回归失败必须保留。

12项服务上下文仍planned/not_run：用户权限/租户归属、新请求租约及当前绑定、同key已提交响应回放、新key再次确认过门禁、只采样一次连续已提交水位、仅新事件推进水位、跨对象身份/水位关系、取消成功竞争完整证据、只读恢复、未知副作用隔离、真实MySQL锁序/并发/死锁、audit/outbox/幂等及崩溃响应丢失。HTTP实现、容器新镜像、浏览器、授权商家平台、业务UAT和生产验收亦未在本切片执行。

## 首轮独立Green与真实回归发现

开发收到主代理对修正版实际Red的放行后修改限定合同。测试独立运行目标174/174、全量unit744/744均退出0；首次全spec525方法出现2 failures、0 errors、退出1。这次OpenAPI为 a29523ecadff537ce7ba08191bad596714852e724899c7df410916e1c826bb2a，各检查执行中输入身份均不变；输出分别保存在 evidence/s3-cancel-observation-target-green-2026-12-07.txt、unit-green、initial-spec及同前缀metadata。此处initial-spec的真实失败结果保留，不能称全量Green。

两项失败是旧合同门禁与合法用户取消增量的维护接缝：test_event_batch_contract.py 的非目标全OpenAPI保留hash纳入了新增路由/DTO；test_m0_static_checks.py 第276行要求所有path以 /agents/ 开头，拒绝新增的唯一用户 /jobs/{job_id}/cancel。主代理负责精确规范化新增授权范围并保留旧hash，以及仅允许该用户路径、保持其他路径Agent前缀约束；测试角色没有改旧测试。维护后必须独立回归，不能删除断言、重算历史hash或扩大到任意用户路径豁免。

开发后续将用户路由403/404改为内联ErrorResponse与用户语义，避免复用专称Agent的共享响应文字；共享responses不变。当前OpenAPI变为4da1afcf8defe23e4900f524c815712a2133a4cc626b440d4213ce62c0afc631，最终回归需针对该版本记录，不能用此前a295版本的通过替代。

## 旧门禁维护后的独立回归

主代理按照ADR执行精确维护后，测试以冻结的当前OpenAPI4da1af版本重新运行目标174/174、全量unit744/744，退出0，0 failures/errors/skips；日志为 evidence/s3-cancel-observation-final-target-green-2026-12-07.txt、final-unit-green及metadata。目标spec SHA8a64aec...与fixture430c638c...保持Red后的冻结身份。

当轮全spec525方法出现1 failure、0 errors、退出1，日志名为 evidence/s3-cancel-observation-final-spec-green-2026-12-07.txt，文件名虽含green，实际失败已在metadata如实记录并保留。原因是M0新用户路径例外仅允许PathItem含post，漏掉合法的path-level parameters；失败断言拒绝了parameters键。主代理随后精确允许parameters+post并核验JobId引用，未扩大为其他用户路径，也未修改167例oracle或目标测试。

修正后，测试再次独立运行同一全spec命令，525/525、0 failures/errors/skips、退出0。最终成功输出为 evidence/s3-cancel-observation-confirmed-spec-green-2026-12-07.txt 及metadata，不覆盖前次失败。全部当前版本检查在执行中输入身份均不变。

## 独立Review范围

审查角色报告：目标合同、当前全量回归与授权范围无剩余阻断；另独立执行75项分支/额外属性探针、10项OpenAPI保留门禁变异、4项M0路径门禁变异，均符合预期。方法及结果记录在 docs/reviews/s3-cancel-observation-2026-12-07.md；这些为独立终端检查，没有单独evidence原始日志，也不计入174/744/525个unittest方法数。共享FencingToken尾LF债务明确保留，不把严格格式通过或后续服务验收混入Review结论。

## 主文档整合后的实际检查

以下列出当前版本的独立代码检查，以及主代理完成README、需求、架构、领域、流程、验收、路线、ADR及M0记录同步后的M0/锁/差异检查，均退出0，检查期间所有记录输入身份保持不变。target/unit/spec在主文档整合前已针对当前合同执行；整合没有src、合同、目标测试或fixture的新变更。

| 检查 | 精确子命令 | 实际结果 | 原始输出路径（docs/test-reports/evidence/下） |
|---|---|---|---|
| 目标合同 | .venv/bin/python -m unittest discover -s tests/spec -p test_cancel_observation_contract.py -v | 174/174 | s3-cancel-observation-final-target-green-2026-12-07.txt |
| 全量单元 | .venv/bin/python -m unittest discover -s tests/unit -v | 744/744 | s3-cancel-observation-final-unit-green-2026-12-07.txt |
| 全量规格 | .venv/bin/python -m unittest discover -s tests/spec -v | 525/525 | s3-cancel-observation-confirmed-spec-green-2026-12-07.txt |
| M0静态 | .venv/bin/python tools/check_m0.py | 47 OK、1预期warning、0失败；39个未来计划测试路径 | s3-cancel-observation-m0-final-2026-12-07.txt |
| 锁文件 | /Users/jj/.local/bin/poetry check --lock | All set | s3-cancel-observation-lock-final-2026-12-07.txt |
| 差异 | git diff --check | 通过 | s3-cancel-observation-diff-final-2026-12-07.txt |

每项同前缀metadata记录UTC、实际子命令退出码和输入/输出SHA-256；证据包装器记录runner_python3.15.0，实际测试子进程为3.12.15。M0统计随新增JSON证据元数据数量增加，47为该次扫描的实际值；后续主代理整合复核的计数应单独记录，不能倒改原输出。三个测试结果均无失败、错误或跳过；额外审查终端探针不加入这些unittest数量。

最终OpenAPI SHA-256：4da1afcf8defe23e4900f524c815712a2133a4cc626b440d4213ce62c0afc631。纠正后Red→当前Green的目标测试8a64aecbeb6b028a48e59b1744531d2f45f1acc219a498293b9b1dc37a475c3d、fixture430c638cd46456c7034e6c5ad1a4307b0de61e327e6ca0cacb2928c1520c8bf1、计划c09e402329b405f39682ff54312642ff0bd1bf949f12e00c9329feeaf5123e41均保持相同字节。授权例外仅为前述两个旧spec门禁的精确维护；不能声称全部旧测试身份不变。

生产验收保持未执行：本地Schema不证明权限/租约/fencing真实性、事务幂等、观察水位一次性及跨对象绑定、取消成功竞争、事件/complete/scanner/claim并发、未知结果隔离落库、真实MySQL/Redis故障恢复、HTTP/浏览器、授权商家平台、Docker新镜像、业务UAT或生产容量。完整42条AC/trace、12上下文仍planned/not_run；共享FencingToken尾LF仍需独立规格/Red/修复切片。

最终主代理复核补记：全部metadata落盘后，主代理直接执行tools/check_m0.py（不再新增JSON证据），实际49 OK、1预期warning、0失败，197个引用（含1个外部本地Schema）及42条trace检查通过；47→49来自后补JSON元数据纳入解析。主代理文档整合后又直接复跑spec525/525与git diff --check通过。这些是主代理复核，不冒充测试角色47项独立存证输出。
