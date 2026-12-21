# S3.11 来源上下文逻辑协议静态核对报告

日期：2026-12-09。依据 [ADR-0028](../adr/0028-origin-context-grant.md)、[计划](../test-plans/s3-origin-context-grant-v1.md)及[合成矩阵](../test-fixtures/s3-origin-context-grant-v1.json)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。

目标13/13、完整规格700/700实际通过，退出码均0，无失败、错误或跳过。76个显式合成案例、3个handle符号、关闭/撤销/重复撤销历史及输入信任/组授权两类撤销各两种提交先后由13个方法分组核对。本轮仅M0静态内部协议，不是业务批准、服务Ready或业务TDD；真实HTTP/MySQL/Agent/浏览器/UAT/生产未执行。完整42条AC/trace与9项运行上下文保持planned/not_run。

## 范围和限制

受权控制面验证者必须独立核验实际标准成员和执行来源；Agent hash/count、成员自洽或格式合法不足。同槽相同完整事实复用原登记，异成员/entity/执行身份冲突，输入已撤销时同事实newkey仍拒。

issued组重复签发只复用canonical context；closed/revoked不重开。handle非bearer，绑定原Agent/tenant/attempt/fencing/Origin/登记修订。同Origin alias共享group/generation；原key换alias仍是异完整请求，新key同源旧batch须当前门禁成立。group授权撤销推进授权修订与generation，使全部旧alias失效，但不推翻已提交receipt的输入可信证据；输入信任撤销单独推进trust_epoch并阻依赖的新成功，Origin不含可变trust_epoch。

waiting_human临时暂停保持issued而当前门禁拒；合法resume可在全部门禁恢复时通过新batch子门禁，不重开永久closed。提交点重核auth、普通权限、lease/stop、登记/输入/trust/授权修订及handle代次。closed仅允许旧batch合法复用，新batch须issued与当前persist/input。原key已保存响应先当前auth/历史归属，再只读原快照；撤销不重算旧响应，旧issued/trusted也不授权当前动作。

四组显式串行历史区分records先提交保留receipt，撤销先提交拒后续摄取。静态历史不证明真实并发、撤销时效或MySQL锁/原子性。grant/响应/audit/outbox的成功/回滚/未知为目标增量；未知保留原操作身份核对，不轮换key/handle猜重签。receipt_delta=1仅为其余完整摄取门禁及事务成立时的目标，不证明真实写入、平台页面真实性、分页/输入覆盖、完整verify或浏览器行为。

## 实际执行

先直接执行目标13/13、完整规格700/700，工具会话保留输出但未持久保存精确UTC。随后为可复核留证，按相同冻结核心再次实际执行。target-02-recorded：UTC 2026-12-09T12:19:55.362191+00:00至12:19:55.425614+00:00，13/13；full-spec-02-recorded：UTC 2026-12-09T12:19:55.431386+00:00至12:19:56.855724+00:00，700/700。均退出0，无失败/错误/跳过，不补造首次UTC。

命令为现有.venv Python的-B -m unittest discover -s tests/spec；目标附-p test_origin_context_grant_spec.py -v。两轮均设置PYTHONDONTWRITEBYTECODE=1，58项输入前后相同；旧50项保护及ADR27/上一轮fixture/plan/spec共54项保护匹配，13项非缓存src精确集合匹配。本切片未重跑单元，744/744是此前进展检查证据，不作新来源运行验收。

原始证据代码路径：docs/test-reports/evidence/s3-origin-context-grant-test-target-02-recorded.txt、docs/test-reports/evidence/s3-origin-context-grant-test-full-spec-02-recorded.txt。每份含命令、UTC、退出码、58项输入摘要、保护结果及原始unittest输出，不扩大Docker上下文。

测试前补缺60→76例，均在首次实际测试前，不称业务Red。准备生成/包装请求曾有JavaScript解析失败及Python换行/引号SyntaxError，测试未启动；修正后才写入及实际执行，不将准备故障计为规格失败。实际unittest均通过，不制造TDD历史。

冻结四核心SHA-256：

- ADR28：534214719b852a54db9367d196994b115178fbf306c338d36a2e306a682a7606。
- fixture：17a2318c71acb5ae38c8c2897f27f2b2a3ec6e32bd27cf79e865e22e0e3b4eb1。
- 计划：34162421f28cb97c5e913c5dd8b0658f297a205ca7a5c78cd41a4952ba828fe4。
- 静态测试：c24f42827581b10fd3daa9f0e33254629775b5f0bd386e59d4bcb8314dbeeca9。

测试仅写本轮fixture/plan/spec/report及test证据，开发写ADR28，review独审，主代理整合主文档。完整规格执行时报告仍为明确待执行的链接占位，本报告结果随后补记；主代理最终整合回归另记。旧ADR/src/wire/schema/trace/依赖/旧测试均未由测试修改。来源wire传递、可信验证根/成员验证器、规范化/错误/查询、真实存储/索引/CAS/锁及撤销时效、MySQL崩溃/未知/outbox、恢复预算/保留、完整verify/平台验收、Docker新构建与生产仍须后续Ready、实际缺失行为Red、实现与独立Green/Review。
