# S3.8 拒绝批次持久交接规格独立审查

日期：2026-12-09。状态：独立审查完成，M0合成规格内部一致性核对通过。ADR-0025及配套材料仍为拟定规格，不表示用户批准、业务实现或服务Ready。主链REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。完整42条AC/trace保持planned/not_run。

审查角色只写本记录及独占review证据，其余文件只读。未读取旧归档、安装依赖、修改业务代码、提交或部署。开发、测试、审查由独立协作者承担，主代理负责主文档集成和状态报告。

## 预审边界

ADR-0024的旧记录及证据保留不改。新ADR只对完整请求规划、全部普通准入和账本校验通过、首个语义非法项之前已有可信合法停止前缀的窄分支调整事务边界。必须在持原key预约和稳定资源锁期间先完成私有scratch规划，不能先写普通业务再宣称回滚却保留同事务停止。

原handoff提交点须重新验证当前认证、租约、held及fencing；初次准入快照不是提交时有效性的替代。提交前失效则原事务整体回滚，无本次持久保证；若另走ADR-0024，只能承认该旧路由的回滚至独立stop提交间隙。控制面保证仅从handoff确认提交起成立，不证明浏览器或商家请求已经停止。

原key marker须区别于普通响应cache。同key同digest先恢复已存交接，同key异digest冲突且不覆写；缓存命中本身不能生成候选。交接保存原拒绝裁决、证据和真实启动绑定，同事务保存首次stop及audit/outbox；job、step、普通ledger/watermark、账号与数据均零变更。首stop版本仅false→true时增加一次。

维护物化须依当前服务维护权限与已提交候选，不能借过期执行租约启动动作、替Agent执行普通结果、续租或清stop。Agent凭据撤销不得删除已经提交的stop，但当前Agent读缓存/查询仍须认证。证明失效、撤销或出现可信矛盾时保留stop并升级，不能重新计算原拒因或伪造接收。

后续receipt须明确T1交接时已保存停止快照与T2物化时当前状态；原attempt已关闭或已有新holder不意味着可以覆写旧接收或再增首stop版本。内部worker租约和CAS代次不是执行租约或公开生命周期；过期worker不能完成新代次、覆写结果或清除证据。

## 向量预审中发现的时序问题

初稿的无handoff及已确认回滚支路沿用了默认T2 stop=true、attempt version+1，与T1无stop且本次未提交矛盾；没有另一合法提交来源，不能凭预期标签接受。初稿waiting物化案例又在H1已stop后追加step.waiting_human，违反持久stop禁止新waiting动作的门禁。已要求失败支路回到原快照，waiting案例将真实waiting历史置于H1之前；测试协作者已反馈修正，最终独立审计仍将逐向量核对。

一个全批合法step.failed案例被列为no_handoff，却同时断言所有普通资源零增量，可能把“不适用handoff”混成“普通批次拒绝”。审查要求与ADR-0023普通接受分支分开；测试协作者选择替换为合法非stop前缀加后项非法的真正拒收案例。以上属于静态规格矛盾修正，不是业务缺失行为Red/Green。

主代理另发现marker恢复重新套普通有效lease/held门禁、worker只查服务身份却遗漏租户/归属、H1提交缺当前风险/公开配对/归属字段，以及不合格材料全部标fallback的问题。独立审查认可这些限制：恢复已存裁决不重跑普通资格，但当前Agent读取授权仍必须通过；后台维护限定原租户和历史归属；H1再次核验当前门禁；fallback仅指原合格候选可能另行核验，不授接收资格或提交保证。测试target03-boundary-check保留四项静态失败，后续补强后通过。

快照字段初稿还把未提交计划统一写成handoff_snapshot，并把此前H2接收与H1前已有ADR-0024接收混作一个来源。审查要求未提交与未知支路不提供持久H1快照；planned_handoff_snapshot另列，真既有ADR-0024与H2_prior_materialization分别标明。主代理随后发现finalized marker/query无条件把cache称为saved_refusal；已补finalized但cache absent的同key重放和查询，保持接收阶段与完整响应缓存分开。target05保留三项静态失败；最终94例/28项冻结后复核这些问题均已消除。

## 最终独立执行

审查先阅读AGENTS、ADR-0019/0020/0021/0023/0024及ADR-0025，对照计划与全部固定向量，另核对README、需求、架构、领域、工作流、安全、验收、路线、运维、Agent协议及M0记录共11份主文档的目标边界。没有导入测试oracle、derive、业务reducer或planner来产生独立结论。最终四项核心输入如下，两次最终执行的43项输入前后均稳定；36项保护输入（31项既有核心及5项旧integration原始日志）全部匹配，13项精确非pycache源码集合完全匹配。

| 输入 | SHA-256 |
| --- | --- |
| ADR-0025 | 7f58288bddc106cc93c3687f05445fb811c05987fdd442d18c1ed4816ce97866 |
| 固定fixture | b6b3498d90d575bc6937f28b1326f632f3cbb00bcf933ba29e316d89b64c8f50 |
| 规格测试 | 89717156e6dd0207131b36bdae8257807e92d5c11905732be2dd430251ade41e |
| 计划 | c2ac6845dc29b07daf903e5da18e5d514b5d822540d2af856d79e0386f90d664 |

独立目标命令为：

    .venv/bin/python -m unittest discover -s tests/spec -p test_durable_rejection_handoff_spec.py -v

实际28/28通过，exit=0。唯一原始输出为 `docs/test-reports/evidence/s3-durable-rejection-handoff-review-20261209T024034807860Z-79e404a6-target.raw.txt`；metadata为 `docs/test-reports/evidence/s3-durable-rejection-handoff-review-20261209T024034807860Z-79e404a6-target.metadata.json`。

独立审计命令为：

    .venv/bin/python docs/test-reports/evidence/s3-durable-rejection-handoff-review-audit.py

脚本遍历全部94个向量，独立重建H0/H2连续账本、状态/版本/启动标记和水位，逐项识别严格合法停止前缀与真实启动来源，再核对H1当前门禁、失败支路无虚假stop、首stop版本、H1后无新started/waiting/resumed、原key只读恢复/冲突、当前Agent与内部维护权限、陈旧worker代次、H1/H2及既有接收来源、缓存独立、风险分流和全部无关资源零增量。实际2531项不变量断言，0失败，exit=0。向量分布为request52、worker33、cache_worker2、query7；处置包括handoff_committed9、no_handoff31、commit_not_confirmed3、commit_unknown1、existing_marker5、key_conflict1、existing_response1、recovery_denied1、finalized11、already_finalized2、worker_deferred8、escalation12、worker_commit_unknown1、cache_committed1及只读查询7。20项真实运行上下文和完整42条trace均planned/not_run。

唯一审计原始输出为 `docs/test-reports/evidence/s3-durable-rejection-handoff-review-20261209T024034807868Z-383a8bca-audit.raw.txt`；metadata为 `docs/test-reports/evidence/s3-durable-rejection-handoff-review-20261209T024034807868Z-383a8bca-audit.metadata.json`。审查执行记录器为 `docs/test-reports/evidence/s3-durable-rejection-handoff-review-runner.py`；每次实际运行保存精确命令、UTC起止、退出码、前后输入摘要、保护身份、原始输出字节数和SHA-256。

首次独立审计记录 `docs/test-reports/evidence/s3-durable-rejection-handoff-review-20261209T023913371955Z-3c52530c-audit.raw.txt` 及同名前缀metadata须保留：2513项断言中1项失败来自审查脚本过强地要求每个escalation都有durable_stop，命中了故意stop丢失的源态矛盾负例。该负例正确行为是不补写stop、不伪造接收或成功保证，并进入授权核对；审查修正为保持输入stop而不凭空恢复，核心fixture/test/plan/ADR均未改动。此失败不是业务缺失行为Red。

## 判断与未执行门禁

最终冻结输入未发现本切片内未解决的静态规格阻断。停止保证仅从H1确认提交起成立；提交前崩溃、当前门禁失效及提交未知仍不能声称已持久停止。H2首次物化保留H1 stop快照；真正既有ADR-0024接收沿用其原快照，另存本次H1历史；后来的关闭、新holder、incident和cache阶段均不重写旧结果。发现stop丢失、绑定矛盾或证明失信时升级核对，不把状态矛盾伪装成合法历史或补写权限。

测试协作者报告完整tests/spec 655/655通过，由其报告负责原始证据；本审查未重复完整回归。744/744单元基线仅保留为历史执行，本轮源码未变不无理由复跑。业务TDD、真实MySQL唯一约束/锁/CAS/事务/提交竞争/崩溃/outbox、可信签发撤销与保留、精确HTTP恢复、维护权限与预算、活动步骤修复和过期终结、Agent/浏览器/商家UAT、Docker新构建与生产验收均仍planned/not_run。该结论仅为M0合成规格内部一致性通过，不是业务批准、完整AC通过或服务Ready。
