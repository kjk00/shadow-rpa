# S3.13 成功完成证据内部规格核对计划

日期：2026-12-10。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-EXEC-001/003/004/005、REQ-WF-001/002、REQ-TEN-001、REQ-AGT-001。依据 [ADR-0030](../adr/0030-successful-completion-evidence.md)。这是 M0 内部目标规格，不是业务批准、HTTP/数据库实现或完整服务 Ready。

## 拟核对目标

固定合成事实与显式预期，独立核对成功证据的组合关系。测试仅使用标准库，位于 `tests/spec/test_successful_completion_evidence_spec.py`；不导入执行服务，不把 Agent 声明当作来源验证器，不对真实数据库或网页作断言。

1. 当前认证/原归属先于历史幂等恢复；原 key 同内容返回不可变原响应，异内容冲突。新 key 才进入当前普通完成资格与完整证据核对。历史响应不证明当前运行资格或当前信任。
2. 固定发布步骤集合完整且全部 succeeded，活动操作为零，最终事件序号等于权威水位；末步成功不能单独代替完成。
3. 提交 receipt 精确等于权威 R；同数量异成员、响应丢失漏报、跨归属均拒绝。每 persist 分区、occurrence 覆盖与输出按 ADR-0029 的既有子门禁；完整来源和当前信任仍须调用方独立核验。
4. 每个 verify 有可信不可变见证并绑定该步唯一成功事件。实际核对完成先于成功事件接受/绑定，不要求核对时自身事件已提交。source 内容/成员及登记修订、count 的 persist/Origin/R_p/原计数/occurrence 为相关读集；无关后继事件和其他 persist 的合法新 receipt 不使前序局部见证失效。
5. 无 persist 仍需最终 verify；合法零有独立上游真实零证据，不能由空 receipt 推导。group 写授权撤销与输入信任撤销分开：前者不自动否定既有证据，后者阻断依赖的新成功。
6. 取消沿 ADR-0012/0017 的可信观察水位例外：不能仅按 cancel=true 拒绝或仅按客户端时间接受。缺少完整观察绑定、可信先完成材料或成功事件超水位均不授权成功。
7. 提交点重读当前资格与所有相关依赖；records/信任撤销/取消/租约失效的先后明确。无关更新重新核验后不必自动否定局部见证。原子失败、提交未知与响应丢失的恢复不改 key、不重放平台动作。

## 固定数据与执行

合成矩阵为 `docs/test-fixtures/s3-successful-completion-evidence-v1.json`。共109个案例（identity9、admission15、steps15、receipts11、witnesses30、verify_inventory7、cancellation7、schedules8、recovery4、resource_effects3）。案例各自独立，符号数据和读集不是新增 wire 字段、数据库表或 API。required_fields 的实际值按实体逐字段政策独立核验（包括额外声明字段）；合法 None 可通过，不在静态模型重造领域验证器。coverage.eligible 是 ADR-0029 的合格子门禁前提，本测试不再实现该函数。静态核对以独立集合运算、读集投影和串行状态推演比对显式 expected，不调用业务实现，不声称真实并发。八组顺序仅抽取成员/信任/租约/水位偏序，其余完成门禁假设在完成决策前独立成立；不是完整执行历史或实际并发。先稳定 ADR 与 fixture，再记录 SHA 与实际命令/退出码。只运行目标测试和完整规格回归；业务代码未变不重复新建业务测试或宣称 Red/Green。

目标命令：`.venv/bin/python -B -m unittest discover -s tests/spec -p test_successful_completion_evidence_spec.py -v`；完整规格：`.venv/bin/python -B -m unittest discover -s tests/spec -q`。执行结果另记 `docs/test-reports/s3-successful-completion-evidence-2026-12-10.md`。原始输出仅保存少量 `docs/test-reports/evidence/s3-successful-completion-test-*` 文件，不扩大 Docker 上下文。

## 仍未运行的验收

可信执行验证根、verify 的实际内容算法/签发防伪、完整身份与请求规范化、HTTP/错误/查询映射、MySQL行锁/CAS/唯一约束/原子写入、真实撤销与成员竞争、崩溃/outbox/提交未知恢复、Agent/浏览器/真实商家 UAT、Docker 新构建和生产验收继续 planned/not_run。完整42条 AC/trace 不因本轮静态通过升级。
