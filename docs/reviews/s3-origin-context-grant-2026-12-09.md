# S3.11 Origin context grant 独立审查

日期：2026-12-09。状态：独立审查完成，M0 合成规格内部一致性核对通过。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。ADR28 仍为拟定规格，不表示业务批准、HTTP/服务 Ready、业务实现或业务 TDD；完整42条 AC/trace 继续 planned/not_run。

审查只写本记录及本切片 review 前缀证据，不读取归档、不安装依赖、不提交。开发负责 ADR28，测试负责固定案例/计划/spec/报告，主代理整合主文档。

## 预审边界

已独立复核 ADR27 的可信来源、原 key 限权响应恢复、新 key 旧 batch 复用和成功来源核验边界。输入登记必须有服务可读取并独立核验的实际标准成员，或来自显式可信执行验证根的可独立核验证据；Agent hash/count、格式校验或仅 Agent 身份签名不能自行升级为可信来源，无实际可用可信验证器则拒绝登记。结构/成员核验也不保证商家页面真实性或完整分页。

context_id 非 bearer，必须绑定原主体、attempt、fencing、不可变 Origin/登记修订与签发代次；同 Origin 多 handle 不产生新来源或预算。共同 GrantGroup 与授权代次撤销覆盖全部别名，不能换 handle 绕过；同 key 完整身份仍区分不同 handle。新 batch 提交点重核当前该 persist/输入和全部普通准入；旧 batch 复用不要求原 persist 仍 running，但仍须当前普通门禁。原 key 已保存响应先当前认证/归属后只读，不因 grant 或来源后来撤销而覆写。

Grant 写资格撤销与输入证据信任撤销必须分开：前者拒绝新 key，不自动否定已提交 receipt 的成功证据，也不证明平台风险；后者保留历史，推进信任代次并阻断依赖该来源的新写/成功。不可变 Origin 只绑定登记身份/修订，不把可变 trust_epoch 纳入身份去重绑历史 receipt。真实授权、签发、信任根、SQL/锁/CAS、HTTP、业务 TDD 和真实运行验收仍待后续 Ready。

审查开始捕获49项只读保护文件及13项源码精确集合，见代码路径 `docs/test-reports/evidence/s3-origin-context-grant-review-protected-inputs.txt`。最终独立审计确认全部保护 SHA 和源码集合匹配。

## 最终独立执行

已阅读并对照 ADR27、ADR28、计划、76个显式案例、规格测试与测试报告；先理解现有 review-audit.py 的判据，再独立执行，不导入业务实现。审查覆盖登记来源/成员验证、同槽复用/冲突、原 key 与新 key 的裁决顺序、非 bearer handle、共享 alias 代次、关闭/撤销/重复撤销、两类撤销各2种串行先后及事务 commit/rollback/unknown。未发现本切片内未解决的静态规格阻断。

实际命令（均使用 PYTHONDONTWRITEBYTECODE=1）：

    .venv/bin/python -B docs/test-reports/evidence/s3-origin-context-grant-review-audit.py
    .venv/bin/python -B -m unittest discover -s tests/spec -p test_origin_context_grant_spec.py -v

最终留证执行 UTC：audit 2026-12-09T13:10:22.322419Z–13:10:22.425330Z；target 2026-12-09T13:10:22.322427Z–13:10:22.427607Z。审计270断言、0失败、exit=0；目标13/13、0失败/错误/跳过、exit=0。证据为 `docs/test-reports/evidence/s3-origin-context-grant-review-audit-final.txt` 和 `docs/test-reports/evidence/s3-origin-context-grant-review-target-final.txt`（含命令、UTC、输入摘要、输出及退出码）。既有 test-target-02-recorded 和 test-full-spec-02-recorded 原始记录也已核验，分别13/13和700/700。另于 UTC 12:58:04.686900Z–12:58:06.126930Z 实际执行完整 tests/spec -q，700/700，exit=0；不称业务验收。

四项冻结核心 SHA-256 前后匹配：

- ADR28：534214719b852a54db9367d196994b115178fbf306c338d36a2e306a682a7606
- fixture：17a2318c71acb5ae38c8c2897f27f2b2a3ec6e32bd27cf79e865e22e0e3b4eb1
- plan：34162421f28cb97c5e913c5dd8b0658f297a205ca7a5c78cd41a4952ba828fe4
- spec：c24f42827581b10fd3daa9f0e33254629775b5f0bd386e59d4bcb8314dbeeca9

9项运行上下文仍全部 planned/not_run；真实可信执行验证根/成员验证器、HTTP认证与 wire、请求规范化、MySQL原子性/锁/CAS/崩溃/outbox、实际撤销竞争与时效、alias幂等并发、未知提交恢复、完整verify/平台真实性、Agent/浏览器/商家UAT、Docker新构建及生产均未执行。receipt_delta=1只是其余完整摄取门禁成立时的目标增量，静态串行历史不证明真实并发或外部恰好一次。

执行准备中曾发生 functions.exec JavaScript 解析错误及 apply_patch 格式验证错误，均在目标操作启动前，未修改核心输入；不计规格失败或业务 Red。审计脚本实际执行无失败且未修改。报告与 review 证据现已冻结。
