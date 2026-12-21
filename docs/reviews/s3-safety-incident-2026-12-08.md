# S3.5c 独立安全 incident 接收与报告恢复规格审查

日期：2026-12-08。关联 `REQ-EXEC-004 → AC-EXEC-004-02 → T-EXEC-004-02`，以及 `REQ-EXEC-001/003/005`、`REQ-AGT-001`、`REQ-DATA-002`、`REQ-TEN-001`。审查角色只写本记录，其余文件只读；不访问旧归档、不安装依赖、不新增业务实现。

## 当前结论与范围

[ADR-0021](../adr/0021-safety-incident-admission-and-recovery.md)、固定矩阵与目标静态规格测试的独立核对无当前规格阻断。本审查仅针对 M0 规格，不能替代业务批准、服务 Ready、行为 Red/Green、认证证据签发、MySQL 事务或完整 AC 验收。

## 已核对的规格边界

1. 当前身份先于缓存：报告、重放与查询先核验当前有效 Agent 身份和租户可见性，再以服务权威历史核实 account/job/原 attempt/原 Agent/历史 fencing/证据来源绑定。自报 tenant、任意制品引用、错误文本或客户端时间不授予隔离其他账号的权力。撤销的凭据不能通过旧缓存取得报告结果；材料不足时保持停止并走另行授权的升级渠道。
2. 旧资格不屏蔽新风险：租约过期、新 token、原 attempt 已关闭或已确认、普通账本封闭和 complete 确认窗口到期均不自动丢弃已核实风险。incident 限权资格不恢复执行，也不放宽普通 events/records/heartbeat/complete。
3. 普通拒绝与安全提交分开：原事件请求不拆批、不排序和不部分接受。只有能界定来源并核验的独立风险材料才可触发安全事务；不可解析字节或普通 422 不能证明风险已经登记。已核实风险须先原子提交 incident、隔离、屏障及 audit/outbox，才返回确定的业务拒绝结果；安全提交未知不能被普通错误响应掩盖。
4. 新执行者不被伪报已停止：没有 held 行时仍须建立持久 claim gate；新 attempt 已存在时从账号锁内重读当前持有者，持久建立禁止新动作/普通服务写入屏障与停止通知意图。原 token 不覆盖当前锁，不创建新 attempt，不改任何 job/attempt/step 公开状态、历史终结、CompleteResponse 或普通水位。屏障提交只证明服务授权被阻止，不证明浏览器或平台在途请求已停。
5. 版本精确分层：新风险接收记录恰一份，账号安全聚合因新增未解决风险引用增一次版本；当前活动 attempt 仅在首次置内部屏障时增一次版本。已有屏障下的新风险仍加入账号风险集。重复相同事实、查询、历史终结及其他资源保持零变化；任一必需写失败则整体回滚。
6. claim 竞争按同一账号门禁串行化：incident 先提交则 claim 不创建 attempt/token 或消费预算；claim 先提交则 incident 锁内读取新持有者并屏障它。原与当前 job/attempt 不同时按稳定资源顺序锁定，不持旧 attempt 反向等待账号。扫描、续租、完成和调和必须锁内重验未解决风险集。
7. 传输 key 不等于风险身份：同 key 重放先认证，异内容保留幂等冲突；其中新增且独立核实的风险仍登记，不被冲突或原缓存吞掉。同事实换 key 不重复增版本；已调和的旧事实重放不重新隔离，新事实可建立新的风险记录。不可变接收快照不声称当前安全状态或授权继续。
8. 查询只恢复报告结论：接收中、响应丢失、数据库回滚或权威查询 not_seen 均要求停止并有界核对，不能推导从未执行、安全或可恢复。查询不续租、不采样事件水位、不确认 complete、不清扫或解隔离。
9. 隔离只由授权调和处理：须证明账号全部未解决风险结清、相关旧执行者已 fencing 且无活动操作，并在锁内重验当前风险集。单个 incident 解决、complete、清扫、缓存/窗口/证据到期不自行解锁；保留、删除和去重墓碑须与 DEC-007b 一起冻结，不以静默清理丢失风险。

主代理指出原普通事务与独立安全事务的 key/锁接缝后，开发补充 ADR 第3节与第4.3节；审查已重新核对：原普通试写和 key/account/job/attempt 锁先全部回滚释放，独立安全操作范围重新预约 key、鉴权并读取当前持有者，安全提交后才另行写普通拒绝缓存。两次事务不承诺整体原子；安全提交前崩溃保持未知/停止，安全提交后拒绝缓存或响应前崩溃按风险身份去重恢复。原 key 已有缓存或异内容冲突时不覆盖原响应，安全接收结果另查；不能持原 key 等待另一连接的安全提交。当前无新增规格阻断。

## 固定输入与静态检查

固定矩阵修订为71例与18个上下文后，审查角色逐类只读复核初稿发现的源态矛盾均已修复：当前活动 holder 与 held/quarantined 锁状态匹配；leased/leased、waiting_human/waiting_human 及原 running attempt/job 配对一致；uncertain 原 job 与 open incident 保持 quarantined。`commit_unknown` 仅将可能受安全提交影响的三项增量及 guard/barrier 标为未知，其余已回滚普通事务资源为零；重建拒绝结果的案例现在明确从安全事务持久的原裁决快照恢复，并标记恢复后原拒绝确认。初稿的下列问题均已关闭，且均是静态规格修订，不是缺失业务行为 Red：

- `barrier_new_leased`、`barrier_waiting_human` 的 job/attempt 活动源态配对不一致；`active_original` 的原 job 仍继承 failed，与同一当前 running attempt 冲突。
- 当前活动持有者案例继承 released 账号锁；uncertain 原 job 和已有 open incident 的撤销缓存案例也继承 released。这些源态不能充当正常权威快照，须分别使用 held 或 quarantined 并保持真实状态不变。
- `commit_outcome_unknown` 将真实资源增量和隔离结果写成零/未隔离，会把“客户端不能确认提交”误作“事务已回滚”；可能已经提交的安全结果必须明确未知，不能证明零变化。
- `replay_after_safety_before_refusal_cache` 已明确增加 `original_cache=reconstructed_from_snapshot`，ordinary refusal 在该案例中为已确认。

针对最新 ADR 与 fixture 的额外抽查确认：同 key 异内容且含新风险时仍登记风险并保留原冲突；命中已有原缓存但独立发现新风险时安全结果另行关联、原缓存不覆盖；安全提交与拒绝缓存间崩溃时安全接收快照/原拒绝裁决快照可分开恢复；查询 registered、processing 与 not_found 均不授予继续执行或解隔离。新增拒绝快照不冒充完整 HTTP 响应，ADR 明确按保存裁决恢复、先重新核验当前身份并检查原 key，不能按新 quarantine 重算原因。审查未发现该恢复偏序与两事务独立 key scope/锁释放规则冲突。

审查角色只读复跑冻结目标：`.venv/bin/python -m unittest discover -s tests/spec -p test_safety_incident_spec.py -v`，14/14 通过，退出码0。测试内固定 fixture SHA-256 `e8ab0959ff12eb39b6e28e013399381a880f44e380690b2e2bfd60bf8513331c`，并核对16份受保护源码/契约/trace输入及主文档 ADR-0021 引用。独立核验的文件身份：fixture `e8ab0959ff12eb39b6e28e013399381a880f44e380690b2e2bfd60bf8513331c`；静态测试 `dfe208547acdfddab1970eeb11995cf98b0a97efa3483b984ee7b9a62e0ded83`；ADR-0021 `b02652c46020b36362951e378e1750a1e861379d197c03cf58097f66b34b4974`。该14项是合成输入/静态文档检查，非服务行为 Red/Green；全量规格整合由测试与主代理另行记录。

## 最终输入补充复核（2026-12-08）

前文 `e8ab0959…` fixture 与 `dfe20854…` 测试摘要是早期独立审查的输入身份，保留为历史记录。测试元数据后续记录了最终 fixture/测试修订；早期摘要本身不能证明这些修订已获审查。续作中审查角色重新只读核对当前最终输入及拒绝裁决快照/恢复关联断言，并独立复跑 `.venv/bin/python -m unittest discover -s tests/spec -p test_safety_incident_spec.py -v`：14/14 通过，0错误/跳过，退出码0，无新增规格阻断。主代理据审查角色回执追加本段，不改写原执行日志。

本次核验身份：fixture `5ddd2786baff87745ad848eac858bec78df93387aae8a623c811efec7db331fe`；测试 `c3d57426b2ac9cbf0dbdf1c301d2f292e4e1408d75bcfd5ba9924e9ad30a84f2`；ADR-0021 `b02652c46020b36362951e378e1750a1e861379d197c03cf58097f66b34b4974`。ADR与此前审查身份一致；本段只补齐最终静态输入的审查覆盖，不升级为业务行为、服务 Ready 或完整 AC 证据。

## 剩余门禁

barrier 生效后必要风险补报、只读查询和停止通知必须有各自限权接缝，不能用普通服务写入禁令吞掉后续风险，也不能借此恢复续租或外部操作。此为实现 Ready 的观察项；本 ADR 只冻结必要语义，未定义 wire 接口。

可信来源签发/验证/撤销、当前身份与资源权限、HTTP 接收/查询 DTO 及错误顺序、规范化与风险身份算法、保留/容量/请求预算、精确表索引和多资源锁位置/CAS、完整 step→job/attempt 终结联动、终结后清扫、授权调和与解除隔离、claim 响应丢失关联、检查点/receipt 预算、真实 MySQL 并发/崩溃/原子性/outbox、Agent/浏览器/商家 UAT、Docker 及生产验收均未由本记录执行或放行。未来相应实现仍须独立 Ready、实际缺失行为 Red、实现及独立 Green/Review；完整42条 AC/trace 保持 `planned/not_run`。
