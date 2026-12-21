# S3.4a 取消命令与观察回执独立审查

日期：2026-12-07。主链 REQ-EXEC-005 → AC-EXEC-005-01 → T-EXEC-005-01；附属合同测试 T-EXEC-005-02。审查仅涉及 M0 未发布合同，不构成业务批准、完整 AC 通过、服务 Ready 或生产验收。

## Ready 审查

结论：合同子范围 Ready，无未解决阻断。审查先于新增目标测试的实际 Red 和 OpenAPI 修订。已独立阅读 ADR-0012/0017、Agent 协议、需求、架构、领域数据、工作流与验收文档、测试计划和固定 oracle。

固定 oracle 为167个合成完整 JSON 实例（23合法、144非法），fixture SHA-256 为 `430c638cd46456c7034e6c5ad1a4307b0de61e327e6ca0cacb2928c1520c8bf1`；12个上下文场景均为 planned/not_run。逐类核对取消响应两分支、观察请求/回执、恢复命令 pending/observed、heartbeat 条件和 complete 成功凭证条件，预期与 ADR 一致。UUID、UTC Z/六位小数及日历校验使用真实格式 checker；不得把 format 注解存在视为格式已执行。

审查发现并在 Red 前解决的事项：

1. 领域文档原 claim 先锁 job 再锁 account_lock，与 ADR-0017 相反。主代理已将其改为非锁候选选择、账号锁优先、锁内重新核验；架构和相关规格同步同一锁序。
2. 明确已提交同 key 同请求重放仍检查认证/归属，但不再次要求当前租约；使用新 key 二次确认则重新检查当前 attempt/Agent/fencing/有效租约，只返回既存回执，不重采水位。
3. 明确观察后只有新追加事件推进水位，历史事件重放不改事件所属观察窗口。
4. 明确 Agent 收到 cancel 即停止新动作、及时确认；只能先冲刷命令前已完成的事件，不能等待在途结果以推迟确认抬高水位。水位证明提交先后，不能独立证明真实外部完成时间，仍须可信结果/verify/receipt 链。
5. 完整追踪表维持42条 planned/not_run；新增测试标识为既有完整取消场景的附属合同范围。

继承风险：现有共享 `FencingToken` 使用 `$` 末尾正则，独立本地 Draft202012Validator 探针确认字符串 `1` 后附尾 LF 仍被接受；普通 `1` 被接受、`0` 被拒绝。本轮明确保持该共享对象不变，不新增局部不同 token 规则；ADR-0017 已记录需单独规格、Red/Green 和跨调用方守恒的后续合同切片。不能据本轮 Green 声称严格十进制绝对末尾格式已经验收。

## 实现后审查

结论：合同实现审查通过，无阻断。独立通读四个新增 DTO、两条新增路由、三个既有 Schema 的字段/条件增量。用户取消使用用户 Bearer 覆盖，观察路由继承既有 Agent Bearer；用户403/404描述采用用户语义，既有共享响应不变。

Red 证据核验：首次运行174项/147 failures/0 errors，含一条测试对既有 Agent scope 的非目标误判；原日志保留，不能将该条计为缺失目标行为。审查同时指出整文档引用遍历会误拒既有相对本地 workflow 引用。测试修正版保留既有 Agent scope，并仅检查目标引用范围；测试 SHA-256 为 `8a64aecbeb6b028a48e59b1744531d2f45f1acc219a498293b9b1dc37a475c3d`，fixture身份不变。修正后的实际 Red 为174项/146 failures/0 errors：136个缺新增 Schema 的明确断言、7个既有 heartbeat/complete/status 真实误判，以及2条缺路由和1条缺 Schema 集合断言。已核对[原始日志](../test-reports/evidence/s3-cancel-observation-corrected-red-2026-12-07.txt)与[元数据](../test-reports/evidence/s3-cancel-observation-corrected-red-2026-12-07-metadata.json)，日志 SHA-256 `d2b5dc5160a0fba88cd462d417601672ff80cacb2a9629ef3669390f85b0c357` 匹配，运行前后输入身份守恒。

独立执行 `.venv/bin/python -m unittest discover -s tests/spec -p test_cancel_observation_contract.py`：174/174通过，0 failures/0 errors。审查时 OpenAPI SHA-256 为 `4da1afcf8defe23e4900f524c815712a2133a4cc626b440d4213ce62c0afc631`。

另以独立内存探针检查75项非 fixture 组合：取消响应状态与 attempt/command存在性16项；heartbeat命令与ID/原因存在性12项；四种完成结局与观察ID形状16项；恢复状态与回执形状15项；四新DTO拒绝身份/权限影子字段16项。全部符合规格，0 errors；未修改仓库文件。

独立逐 JSON 节点比较主代理保存的修订前 OpenAPI（文件 SHA-256 `1d89e0539f49d444cca19c645f0cced9c5ecf4699898675a591bd17607aed556`）与修订后版本：仅13处获准新增，无既有字段修改/删除。共享 Uuid/FencingToken/UtcTimestamp/DateTime、全局 Agent security 全部不变。

旧保留门禁维护已审读：每个新增路径、Schema、参数、安全声明及三个既有 Schema 的精确增量先检查固定 canonical SHA，再只移除获准增量；原历史整文档 SHA 保持不变。独立运行保留测试基线通过；私有内存对新增 Schema、用户路由授权、新字段、complete 条件和既有心跳边界、共享格式、全局安全、恢复响应、必填字段、receipt上限共10项变异，全部产生预期断言失败、0 errors。未改磁盘合同或放宽保护。

首次全量规格回归发现两条既有维护门禁不兼容新增合同（整文档保留hash及所有路径必须以/agents/开头），日志保留。主代理精确维护后，保留门禁通过；M0路径例外曾错误忽略合法的 path-level parameters，审查要求精确允许 `parameters` 与 `post` 并核验 JobId，随后已修正。独立私有内存追加4项路径门禁变异（新增未评审非 Agent 路径、空用户授权、额外 GET、错误路径参数）全部被断言拒绝，基线通过，0 errors。

已读取并独立核验最终[目标日志](../test-reports/evidence/s3-cancel-observation-final-target-green-2026-12-07.txt)、[单元日志](../test-reports/evidence/s3-cancel-observation-final-unit-green-2026-12-07.txt)及[确认规格日志](../test-reports/evidence/s3-cancel-observation-confirmed-spec-green-2026-12-07.txt)：174/174、744/744、525/525，全部退出码0，日志摘要与各自元数据一致、执行期间输入身份无变化，OpenAPI均为上述 `4da1afcf…` 版本。曾命名为 final-spec-green 的中间日志实际退出1，保留为维护失败记录，最终结果以 confirmed-spec-green 为准。两个既有测试文件的精确维护是显式身份变化，不声称全部旧测试文件字节未改。

## 独立终端探针方法与结果

这些探针使用 `.venv/bin/python -` 从标准输入运行 Python，0退出；没有新增 unittest 方法或单独 evidence 文件。下述75/10/4不计入174/744/525的方法数量。仅操作加载后的私有对象，未修改磁盘合同、fixture或测试。

75项分支探针直接从当前 OpenAPI 加载 components，在独立 Draft202012Validator 中按名称引用完整 Schema，使用 FormatChecker 与拒绝远程读取的 Registry；输入使用固定合成 UUID、有效 UTC 时刻及完整基础字段。通过 `itertools.product` 逐项穷举以下集合，不引用 fixture 的 expected_valid：

| Schema/范围 | 输入集合及独立期望 | 数量 |
| --- | --- | --- |
| JobCancelResponse | cancelled/cancel_requested/running/uncertain × attempt_id有/无 × command_id有/无；仅 cancelled且两个ID均无，或cancel_requested且均有合法 | 16 |
| HeartbeatResponse | continue/cancel/unknown × command_id有/无 × reason有/无；仅continue且两个字段均无，或cancel且ID有合法 | 12 |
| CompleteRequest | 四个outcome × 观察ID省略/合法UUID/null/非法字符串；省略沿用合法原证据，附带时只有成功+UUID合法 | 16 |
| CancelCommandStatus | awaiting_observation/observed/pending × 回执省略/完整/null/空对象/多余字段；仅awaiting且省略或observed且完整合法 | 15 |
| 四个新DTO | 各合法对象分别追加tenant_id/agent_id/permissions/is_admin；全部非法 | 16 |

10项保留变异通过 importlib 从当前 `tests/spec/test_event_batch_contract.py` 加载模块，对其 OPENAPI 变量逐次设置独立深拷贝，只运行 `EventBatchContractTests('test_non_target_openapi_objects_preserved').run(unittest.TestResult())`。原始输入要求0 failures/0 errors；每次单变异要求恰1 failure/0 errors，之后恢复原变量。变异分别为：新增观察请求允许额外属性、用户路由改Agent授权、新观察ID字段去UUID约束、complete新条件改cancelled、既有心跳最大间隔改301、共享FencingToken正则改通配、全局Agent安全数组变更、既有恢复响应描述漂移、移除AttemptStatus原fencing必填、receipt上限改1001。

4项M0路径变异同样使用 importlib 加载 `tests/spec/test_m0_static_checks.py`，在私有模块中暂替换 load_json 使其仅对 OpenAPI 返回深拷贝；直接运行 `test_openapi_refs_resolve_and_api_prefix_is_consistent`。分别追加/jobs/other、清空用户路由security、给用户路由增加GET、把JobId参数改为AttemptId；每次恰1 failure/0 errors，原始基线0/0。最后恢复load_json。终端输出为：

```text
independent_branch_and_shadow_probes 75 passed; errors=0
independent_preservation_mutations 10 rejected; baseline_passed=True; errors=0; disk_unchanged=True
independent_m0_path_mutations 4 rejected; baseline_passed=True; errors=0; disk_unchanged=True
```

## 运行时与生产边界

实际用户/Agent 鉴权和租户隔离、跨对象绑定、attempt/fencing/lease、命令粘滞与单次水位、同 key/异 key 幂等、取消成功竞争、未知副作用隔离、只读恢复、MySQL 统一锁序/死锁/崩溃、audit/outbox 原子性均未在此合同审查中执行。Agent、浏览器、商家平台、业务 UAT 和生产验收保持未执行。
