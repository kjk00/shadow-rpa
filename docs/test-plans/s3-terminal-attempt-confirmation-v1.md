# S3.5b 历史终结确认静态规格检查计划

日期：2026-12-08。状态：M0 规格草案，待独立核对。主链 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01；关联 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002。依据 [ADR-0020](../adr/0020-terminal-attempt-confirmation.md)、[合成矩阵](../test-fixtures/s3-terminal-attempt-confirmation-v1.json)。完整42条 AC/trace 及11个服务上下文保持 planned/not_run。

本轮仅核对已终结 failed/uncertain attempt 的同结局 complete 确认目标。不新增服务、reducer、HTTP/Schema 字段、依赖或基础设施，不授权清扫。OpenAPI、双方工作流 Schema、src 全部 Python 文件和追踪矩阵以本轮保护输入代码路径 `docs/test-reports/evidence/s3-terminal-attempt-confirmation-protected-inputs-2026-12-08.json`记录的16个 SHA-256 为准，逐项核验字节未变。

## 固定输入与范围

矩阵包含66个独立合成案例：17个首确认、1个新 key 同内容读取、4个已提交同 key 读取、44个拒绝；另11个 planned/not_run 上下文不当成行为案例。snapshot_changes 覆盖 baseline_snapshot；request_changes 覆盖 baseline_request，其中 null 仅表示省略原可选字段，**不是 wire null**。trusted_context 是服务权威事实的规格符号，不是 Agent 可提交布尔值。所有 ID、窗口时间及版本均为合成值，五分钟差值不构成默认策略。错误标签除既有两个 CONFLICT 外均为检查分类符号，不新增 HTTP 错误码。

每例固定预期裁决、规则、资源增量、原结局/版本、历史响应或拒绝、不变性及无执行许可。测试只合并规格 overlay 并比较手工列明的预期，不计算业务裁决，不调用现有 reducer 生成 expected。固定文件身份保护 oracle；独立审查判断其语义正确性，文件 hash 本身不证明语义。

## 核对覆盖

1. 四种原终结快照及 failed attempt / uncertain job 分层；相反结局冲突；活动或其他终态不从本资格获得放宽。
2. 原 tenant/Agent/job/account/attempt/历史 fencing/关闭代次；当前有效认证与凭证轮换；吊销先于缓存；客户端时间或授权声称无效。
3. closed_at 含、expires_at 不含，倒退/过期/缺省/非法窗口拒绝新确认；配置失败不撤销既有 unknown/quarantine；执行租约已过期不阻有效限权确认。
4. 当前更高 token、新 attempt、其他 job 使用账号、授权调和之后，响应仍表达旧终结快照，所有当前资源不变。未清扫步骤和 leased 未 started 历史不伪造。
5. 原失败/未知证据、水位精确相等、已确认 receipt 子集、已有相关制品归属及空集合边界。
6. 同 key 同内容/异内容、新 key 首确认/同内容读取/异内容冲突、到期或撤销后的新 key 拒绝、已提交响应丢失读取；规范化算法和真实并发仍待冻结。
7. 首写仅 attempt version 与确认写入各+1；job/lock/steps/预算/token/水位/租约均0增量；读取和普通拒绝全部0。封账后新 events/records 拒绝；迟到在途结果/unknown 需独立 incident，封账不屏蔽风险。

## 执行与证据

测试角色独占本计划、fixture、新增 tests/spec/test_terminal_attempt_confirmation_spec.py、本轮报告及 evidence/s3-terminal-attempt-confirmation-*；开发只维护 ADR-0020，主代理同步主文档，审查独立核对固定预期。初稿审查发现 uncertain 案例继承 queued/released 的无效源快照，须在冻结前修正并保留记录；不把规格修正称业务 Red。

独立核对后执行目标静态检查、完整 tests/spec、M0 checker、Poetry 锁一致性及 git diff --check。已有本轮744个单元的实际通过证据且受保护源码字节不变，可复用，不重复无必要检查。runner 保存 UTC、命令、实际退出码、输入前后 SHA-256、方法数与原始日志。中途主文档提前引用尚未创建文件造成的559方法/2失败保留，不能算缺失业务行为 Red。

## 未执行验收

可信证据签发、窗口配置/存储、请求规范化、真实认证撤销、同/异内容并发、确认与清扫竞争、事务崩溃/outbox、封账后 incident、清扫服务、Agent/浏览器/业务 UAT/生产均 planned/not_run。未来业务实现仍须精确合同 Ready → 观察目标缺失行为 Red → 实现 → 独立 Green/Review；本轮静态通过不替代该流程。
