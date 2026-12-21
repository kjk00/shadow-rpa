# S3.7 拒绝批次停止与恢复规格独立审查

日期：2026-12-08。状态：替补独立审查已完成，M0合成规格内部一致性核对通过；[ADR-0024](../adr/0024-rejected-batch-stop-and-recovery.md)仍为拟定，不表示用户批准或服务Ready。原审查者完成语义预审后工具不可用，明确未最终通过；以下保留预审过程，最终执行由替补审查者独立完成。审查角色仅写本记录和独占review证据/脚本，其余文件只读，不读取旧归档、不安装依赖、不新增业务实现。主链延续 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001；完整42条 AC/trace 仍 planned/not_run。

## 预审范围与必要边界

依据 ADR-0019/0021/0023，已知 step.failed 或 active step.cancelled 在普通批次前项合法、后项非法时，普通变更全回滚，不能依赖回滚前 scratch stop。若无独立核实的新风险，不能伪造 incident/quarantine 来补足停止。拟新增的独立接收只能保存归属已验证的原 attempt 单向停止与拒绝恢复关联；不能部分接受普通事件，不消费普通序号，不改 job/步骤/账号状态或新持有者。

触发材料须有当前有效 Agent 认证、租户可见性、原资源/主体/历史 fencing 绑定，以及服务核验的已知失败或活动取消证据；不能据客户端布尔、任意 URL、无效步骤或跨资源引用制造停止。主代理采用最小前缀：T1完整结构、活动准入、事件三元组/序号全部通过，且仅首个语义非法项之前的合法 stop 前缀可提供候选。本批新 started 只在另有可信真实原操作/启动来源绑定时允许收紧原 attempt，不能把 scratch 事件充当已提交历史；缺少材料仍是未 Ready 门禁。已证明 unknown、同结果已知/未知矛盾或其他可信新风险继续沿 ADR-0021；未核实新风险不等于已经证明 SAFE。

T2单向 stop 接收允许原执行租约后来到期，仅作为明确的历史绑定限权例外，不授予新动作、续租、records/artifact、普通事件或 complete/attempt 终结的额外资格。原活动 attempt 必须仍有正确 job 配对及同一 holder/token 所有权绑定；首次 stop 只使该 attempt version+1，已有 stop 不重复改写。T2发生并发 incident、账号已 quarantined 但仍保留同一原绑定时，允许首次写本 stop 字段，账号/风险集/既有动作屏障及其版本全0，不能把已有风险降级或清除。

当前存在新 holder 时，仅对原 attempt 已权威关闭的历史登记 already_closed 接收，不改任何生命周期/version；仍 active 却已释放绑定、换 holder/token 或 job 配对矛盾时拒绝并授权核对，不自动隔离。审查要求精确化原 held 绑定与 T2 quarantine 的区别，并明确 retired 只是已权威关闭、无活动资格的历史描述，不能引入新公开状态或把 active 换 holder 的矛盾改称 retired。ADR 已纳入这些澄清。当前新 holder、job、step、账号锁/风险集、token、预算和普通水位始终保持零变化。

## 两事务与缓存恢复风险

普通事务必须先全部回滚并释放原 key/资源锁，再由独立 stop scope 重新核验主体、历史绑定和目标 attempt，保存不可变接收结果、原 scope/key/规范化摘要/拒绝裁决关联及 audit/outbox。不能持普通锁等待另一连接，也不能把独立接收写成原批次部分提交。

原普通回滚后、stop 提交前崩溃，只能说明无持久 stop 成功承诺；不能把两个事务宣称为原子事务。若要承诺跨此间隙必然保留原裁决，仍需另行持久 handoff 合同。stop 已提交但普通拒绝缓存/响应未完成时，恢复须先使用已保存关联与原拒绝快照，不重跑普通业务、不根据最新 stop/租约改变拒因。

释放原 key 后，另一请求可能已为同 key 异内容保存确定响应。独立 stop 可有自己的接收结果，但不得覆盖原缓存或消除幂等冲突；同 key 已有成功/拒绝响应同样保持不可变。查询须区分独立 stop 接收已提交、原拒绝关联已保存和普通响应已缓存三个事实。精确 wire、保留/规范化、重试与升级预算仍单列未 Ready。

审查指出初始固定向量将摘要冲突时的本次拒绝快照视作未保存，与独立事务必要写入冲突。主代理裁决并由开发精确化：receipt下本次合格候选的scope/key/canonical digest/原裁决关联仍须保存，可标明原key摘要冲突及没有该key缓存恢复权；旧单key恢复索引/cache不覆写。相同事实对应另一个合格原拒绝请求时，只追加候选关联，不新增receipt或attempt版本。独立stop传输scope的同key异内容与原events缓存竞争分开处理：前者保留旧stop响应/冲突，本次合格新事实的独立接收另行限权查询，不冒充冲突key的响应。

独立只读核对README、需求、架构、领域、工作流、安全、验收、路线、运维、Agent协议及M0记录共11份主文档，均将本轮描述为M0目标、保留未持久handoff/活动步骤修复/过期终结等门禁。审查建议将Agent协议的全步骤终态限定为complete(succeeded/cancelled)，主代理已明确，并补充ADR-0020失败/未知的同结局确认不要求全部步骤terminal、不修复步骤。

## 停止后终结的真实缺口

普通批回滚后，原 active 步骤仍可能是 running/waiting_human。ADR-0019 允许独立 attempt.failed/uncertain 关闭而保留全部步骤行；只要新的独立终结证据、当前有效租约、held/当前 fencing 等普通门禁成立，就不必为关闭补造被拒步骤事件。ADR-0020 随后的同结局确认也不要求全部步骤 terminal。独立 stop 本身不能替代 KNOWN/UNKNOWN、SETTLED/STOPPED/IDLE，也不使 waiting_human 获得 running→queued 的重试边。

相反 succeeded/cancelled 的 complete 仍须全部步骤 terminal，ADR-0022 清扫又要求没有 active。active cancelled 的回滚事实不自动成为 attempt 已知失败，不创建用户取消命令；单向 stop 既不修复 active 步骤，也不提供终结后在途终态接收资格。若没有合法独立 attempt 终结或明确步骤元数据修复合同，该收敛路径仍未 Ready。原租约到期、旧 attempt 与当前 holder 已分离后的关闭/恢复同样不能借 stop 接收例外放行。

stop 粘滞，旧 key 重放、查询、续租、超时或通知送达均不证明可以清除；控制面屏障只证明后续新授权被拒绝，不证明浏览器或已发商家请求已经停止。真实资格签发/撤销、HTTP/存储/恢复、MySQL并发/CAS/崩溃/outbox、Agent/浏览器/商家UAT、Docker新构建和生产验收继续 planned/not_run。本预审不是最终规格批准、业务 Red/Green 或服务 Ready。

## 最终独立执行与证据

替补审查者先实际确认exec_command可用，再读取AGENTS、本轮ADR/计划/fixture/测试和相关ADR-0019/0020/0022/0023。没有导入业务实现、访问旧归档、安装依赖、提交、部署或修改Git配置。最终冻结身份如下；两次独立执行中的32项输入前后均一致，25项src/wire/Schema/示例/trace/历史ADR保护项全部匹配既有冻结值。测试报告作为当时文档身份纳入metadata；target运行时报告SHA-256为2722ae131ae868e5b3e08fa82a0204c877035b9af573d2255a8262394c37a9a8，随后收尾更新，audit运行时已为最终097fe7e290c7eb175bcbb870e5fb69c3b17fa3c0c4e4b93e8786a548c0be25d7。两次运行各自前后稳定，当前报告只与audit记录身份相同；报告收尾没有改变冻结的fixture/test/plan/ADR，不为报告文字更新重复目标测试。744/744单元基线保留，本审查没有无理由复跑。

| 输入 | SHA-256 |
| --- | --- |
| ADR-0024 | 6bbc061dc5b57bf1e1fbf90aaa9164cdc72ff0504b67c2d0cd37163a0d5e793d |
| 固定fixture | 3b172aaa351327506751b570da484c38c781c857048b630134816452e1089ee7 |
| 规格测试 | d5152cb0538e31b30467d3274f3227d8db552bd3e78d0e8bc3dd632b435a6f01 |
| 计划 | 98ab32e644c285abd8191354953bac3c00d7496a237933456d08726fbb8d0236 |

独立目标命令：

    .venv/bin/python -m unittest discover -s tests/spec -p test_rejected_batch_stop_spec.py -v

实际18/18通过，exit=0。唯一原始输出为 `docs/test-reports/evidence/s3-rejected-batch-stop-review-20261208T111455102817Z-b3fec5a8-target.raw.txt`；唯一metadata为 `docs/test-reports/evidence/s3-rejected-batch-stop-review-20261208T111455102817Z-b3fec5a8-target.metadata.json`。

审查另写独立脚本 `docs/test-reports/evidence/s3-rejected-batch-stop-review-audit.py`，不导入测试模块、derive、业务reducer或planner。逐向量核对已提交T1/T2连续账本、T2对T1的不可变前缀、步骤状态/版本/启动marker、水位、首个语义非法前的真实scratch停止种类和逐项源态、真实启动来源、attempt事件终结与complete终结的差异、锁/历史holder/当前新holder绑定、原attempt唯一首stop版本和全部无关资源零增量、不可变receipt与原拒因快照、候选关联和原key单索引分离、传输key冲突、只读和权限边界。

审计遍历105个向量，2694个不变量断言，0失败。分类为63个满足可信T1字段/前缀上下文、35个无效请求、7个只读请求。63个不表示T2都可接收，仍包括源态矛盾、当前身份/绑定失败、风险交接和提交失败；7个只读请求中6个查询处置、1个吊销凭据拒绝。无效请求按其负例目的归类，没有强行把非法源态要求成合法执行历史。实际处置：stop_recorded 23、already_closed 5、read_existing 7、query 6、reject 47、reconciliation_required 7、independent_risk_handoff 6、commit_failed 3、commit_unknown 1。24项运行上下文和42条完整trace仍planned/not_run。

唯一审计原始输出为 `docs/test-reports/evidence/s3-rejected-batch-stop-review-20261208T111502730668Z-c33c5653-audit.raw.txt`；metadata为 `docs/test-reports/evidence/s3-rejected-batch-stop-review-20261208T111502730668Z-c33c5653-audit.metadata.json`；执行记录器为 `docs/test-reports/evidence/s3-rejected-batch-stop-review-runner.py`。所有新原始证据仅使用代码路径引用，维持Docker排除边界。

## 修复过的问题与最终判断

早期target01计数断言失败必须保留；target02的17/17和早期完整spec 626/626虽曾通过，随后发现历史约束不足，不能充作最终规格通过证据。真实问题包括waiting案例缺少已确认waiting历史/水位3/step版本2；closed failed/uncertain未解释消费原拟序号3；succeeded/cancelled未满足complete全步骤terminal；同结果known_failure与success没有交ADR21；同job新holder已经running时原job仍描述为queued；历史receipt重放同样沿用了非法当前历史。后续测试先增加历史断言并实际运行target03观察11个失败subtest，修正后target04中间18/18通过；这属于静态规格核对修正，不是业务缺失行为Red/Green。

主代理和独立审查又发现closed无holder仍继承held账号门禁。最终安全failed/succeeded/cancelled无holder使用released；attempt.uncertain使用quarantined、original_historical、原历史token和account_bound_attempt=original，不虚构ADR21 incident；真实新holder使用held、advanced token和bound=new。该区别同时防止把历史quarantine当作新执行授权。

替补审查发现三个activecancelled向量仅更改prefix标签、显式scratch仍继承step.failed，无法证明取消前缀。已反馈测试协作者，测试先补一致性断言运行target05观察3个失败subtest，最终scratch改成真实step.cancelled并逐项检查源态；closedcancelled为单步骤a、用户取消、已接受step.cancelled、水位3和complete.cancelled来源。最终独立审计也覆盖此问题，未只依赖标签或测试derive的结果。

已修问题在上述冻结输入中均完成复核，无本切片范围内尚未解决的静态规格阻断。测试协作者另报告最终目标18/18和完整tests/spec 627/627通过；这不是审查者重复执行完整回归，完整回归原始证据由测试报告负责。本轮结论仅为M0合成规格内部一致性审查通过。可信证据/资格签发验证撤销、实际HTTP和存储恢复、持久handoff、未提交active步骤修复、过期终结、真实MySQL事务/并发/崩溃/outbox、Agent/浏览器/商家UAT、Docker新构建和生产验收均仍planned/not_run；没有声称业务TDD、真实DB或生产通过。
