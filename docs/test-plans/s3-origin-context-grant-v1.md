# S3.11 来源上下文登记/签发/提交静态计划

日期：2026-12-09。依据 [ADR-0028](../adr/0028-origin-context-grant.md)，延续 [ADR-0027](../adr/0027-receipt-persist-provenance.md)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-WF-001/002、REQ-EXEC-001/002/003、REQ-TEN-001、REQ-AGT-001。仅 M0 内部拟定逻辑协议，非业务批准或服务 Ready。

## 固定数据和判据

[合成矩阵](../test-fixtures/s3-origin-context-grant-v1.json)含76个显式案例、3份handle别名符号、1组关闭/撤销/重复撤销历史、输入信任撤销2种提交先后及组授权撤销2种提交先后。静态脚本为 `tests/spec/test_origin_context_grant_spec.py`，独立使用标准库核对身份/集合/代次和提交先后，不导入业务实现、不构造服务、不执行工作流。符号标签不是新增HTTP错误码或wire字段。

- 登记要求受权控制面验证者独立核验实际标准成员及已确认执行来源；Agent自报hash/count、成员自洽但来源未证、跨身份/定义/entity/source不成立。同输出槽同全部事实复用原登记，异成员/entity/执行身份冲突，不替换revision；输入已撤销即使同内容新key也拒，不使其重新trusted。
- 签发要求原Agent/attempt/fencing、可信登记修订/信任代次、当前persist和普通门禁；issued同组新key仅复用canonical handle，不多造组，closed/revoked不重开。原key已提交响应当前auth/归属先行，异摘要保持冲突；原响应仅历史快照。
- handle非bearer，跨tenant/Agent/attempt/token/定义、未知handle及错误Origin/信任代次拒。相同Origin的两个handle属于同group/generation/registration，换alias在原key请求中仍不同，新key已提交同batch可在适用门禁下复用。
- group issued→closed仅授权修订+1、generation不变；closed仅保留旧batch合法复用。issued/closed→revoked授权修订及generation各+1，全部alias同时失效，重复撤销不重复增加。永久终态/推进与waiting_human临时暂停分开：暂停保持issued但当前门禁拒，合法resume且全部门禁成立可再次通过新batch子门禁，不重开永久closed。
- group授权撤销不推翻既有receipt的输入可信证据；InputRegistration信任撤销才推进trust_epoch并阻新写及依赖的新成功。Origin绑定不可变registration revision，不将trust_epoch当内容身份。
- 提交点重核普通权限、lease、stop、当前registration/input/trust/authorization修订及handle代次；旧batch closed允许原步已推进，newbatch要issued及当前persist。原key已提交历史只读优先，不能借响应快照恢复当前授权。
- 两类撤销各两种串行顺序：records先则保留原receipt，撤销先则拒后续新key摄取。串行符号不是真实并发。签发grant/响应/audit/outbox统一目标提交或回滚；未知保留原身份核对，不猜重签、不改key/handle。

案例彼此独立，三个handle是可引用符号名册；不将不同case中的同名提案合为单一持久历史。receipt_delta=1只是“若其余摄取门禁与事务成立”的目标增量，不能证明完整records内容校验、预算、平台真实性、输入覆盖、verify或实际写入。输入来源的服务核验符号不等于已验证商家页面真实性。

## 实际执行计划

ADR稳定及四核心冻结后，现有虚拟环境运行 `.venv/bin/python -B -m unittest discover -s tests/spec -p test_origin_context_grant_spec.py -v`，再完整 `tests/spec`。本切片只新增静态规格，不制造业务Red或称TDD；真实失败如实保留。

旧50项保护输入、ADR27及上一轮fixture/plan/spec追加只读核验，精确13项非缓存源码集合保持。旧ADR、src、wire/schema、示例、trace、依赖与旧测试不改；不装依赖、创建基础设施或读取归档。报告先建立有效链接：[执行报告](../test-reports/s3-origin-context-grant-2026-12-09.md)。原始执行证据使用代码路径 `docs/test-reports/evidence/s3-origin-context-grant-test-*.txt`，不扩大Docker上下文。

## 后续运行门禁

fixture中9项上下文全部planned/not_run：可信执行验证根/成员验证器、传输与认证、规范化身份、MySQL原子性、授权/信任撤销竞争、alias/幂等并发、提交未知恢复、完整verify/平台真实性、Agent/浏览器/商家UAT。真实HTTP、数据库、Docker新构建及生产验收均不由静态通过证明，完整42条AC/trace保持planned/not_run。
