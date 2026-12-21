# S3.5c 安全 incident 规格静态核对报告

日期：2026-12-08。主链 REQ-EXEC-004 → AC-EXEC-004-02 → T-EXEC-004-02；关联 REQ-EXEC-001/003/005、REQ-AGT-001、REQ-DATA-002、REQ-TEN-001。依据 [ADR-0021](../adr/0021-safety-incident-admission-and-recovery.md)、[固定矩阵](../test-fixtures/s3-safety-incident-v1.json)、[测试计划](../test-plans/s3-safety-incident-v1.md)及[独立审查](../reviews/s3-safety-incident-2026-12-08.md)。本轮仅做M0合成规格静态测试，不执行业务reducer/HTTP/数据库，不能称业务Red/Green、完整AC通过、服务Ready或生产验收。

## 范围和固定向量

测试角色独占维护71个合成案例、18项planned/not_run上下文、14个静态测试方法、计划、报告和本轮 evidence 前缀；开发角色维护ADR-0021，主代理同步主规范，审查角色只读独立核对。fixture SHA-256 为 `5ddd2786baff87745ad848eac858bec78df93387aae8a623c811efec7db331fe`；测试 SHA-256 与测试计划及其余冻结输入的最终身份由 evidence 元数据记录。矩阵涵盖当前认证与原tenant/Agent/account/job/attempt/历史fencing绑定、可信证据、原批次整批拒绝后的独立风险登记、旧租约/确认窗口/封账、新持有者与两种claim顺序、风险与transport key区分、same-key及cross-key重放、恢复查询、拒绝前后崩溃与保留边界。

断言从合成输入事实独立推导限定资格、风险可信条件、去重结果和资源增量，并检查有效源态组合。它验证首次未解决风险使账号安全聚合版本增加一次；当前活动attempt首次设置动作屏障时内部版本增加一次；历史job/attempt/step、确认、普通ledger、水位、receipt、fencing token和重试预算保持零变化。提交结果未知的向量明确把安全写入结果标为未知，不伪称回滚或已经隔离。普通原批次全回滚并释放锁后，安全scope独立提交；提交前崩溃无持久成功，安全提交后拒绝缓存前崩溃保留不可变拒绝裁决快照并允许按原key恢复，不覆盖现存缓存、不重算业务裁决。屏障不等同浏览器已停止，也不授执行、清扫或解隔离权限。

## 执行记录

测试在现有 Python 3.12.15 / macOS 15.7.7 arm64 / Poetry 2.5.1 环境运行，没有安装依赖。独立基线通过：unit 744/744、spec 567/567、M0 67项OK/1条预期warning/0失败、`poetry check --lock` 通过。baseline、target、full-spec 首轮的精确命令、UTC起止、退出码、输入前后 SHA-256、输出哈希及原始日志位于 `docs/test-reports/evidence/s3-safety-incident-checks-2026-12-08.json` 及同前缀 `.txt` 文件。M0的67 OK计入当时存在的JSON项目扫描结果；本轮证据文件后续增加会改变扫描计数。

固定向量第一次正式目标运行14/14通过；计划补充拒绝裁决快照/缓存恢复边界后重新冻结，最终目标运行也为14/14，无错误或跳过，受保护输入前后哈希不变。冻结期间与最终目标命令均为：

```text
.venv/bin/python -m unittest discover -s tests/spec -p test_safety_incident_spec.py -v
```

完整规格第一次运行581项时失败2项，保留原始日志。其一是JSON扫描边界测试内调用M0 checker时退出1；另一项明确指出 README、路线图及m0-review的三条报告相对链接目标尚未落盘。两项由整合时报告文件缺失导致，不是业务行为Red；报告落盘后按同一命令重跑，结果记录在下文及最终 evidence。

报告落盘后最终独立执行：目标静态检查14/14、完整规格581/581通过，无失败、错误或跳过；最终全规格开始 `2026-12-08T07:33:54.350098+00:00`，结束 `2026-12-08T07:33:55.682330+00:00`。所有本切片保护输入前后摘要一致。最终日志为 `evidence/s3-safety-incident-target-final-2026-12-08.txt` 与 `evidence/s3-safety-incident-full-spec-final-2026-12-08.txt`。测试通过仅表明固定矩阵与静态合同检查一致，不升级为运行时行为证据。

测试在运行前后固定保护 OpenAPI、两份 workflow Schema、traceability.csv 和全部 src Python 共16个 SHA-256；测试自身逐项核对与基线相同。M0静态检查及文档门禁不等于完整JSON Schema实例/服务验收。主代理最终M0、Poetry锁与差异检查结果由主代理在 `docs/m0-review.md` 的整合复验中记录。

## 尚未执行

真实认证/撤销、可信事实签发与验证、事件批次和incident接收器、MySQL锁序/CAS/原子提交、claim竞争、同/异key并发、崩溃/outbox恢复、服务与Agent联动、浏览器停止、incident调和与隔离解除、授权商家UAT及生产验收均未执行。完整42条AC/trace仍为planned/not_run。18项测试上下文也保持planned/not_run。未来实现须为各行为先完成Ready，观察由缺失行为造成的Red，再实现并独立Green/Review；本报告不把规格检查误报成该业务顺序证据。
