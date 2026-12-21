# 工作流 DSL v1 规范

状态：拟定；M0 静态规范一致性复核于 2026-12-02 完成，草案尚未获业务批准。机器约束见 [JSON Schema](contracts/workflow.schema.json)，完整实例见 [订单采集示例](contracts/examples/collection.workflow.json)。对应 REQ-WF-001、REQ-WF-002、REQ-HUM-001、REQ-DATA-001、REQ-ADP-001、REQ-SEC-001。

## 1. 定位与版本

全批步骤事件纯投影按 [ADR-0014](adr/0014-step-batch-projection.md) 独立冻结：只对可信完整发布步骤快照和新增事件后缀试算，保持 1..100 步的顺序，按当前试算状态重新定位步骤。停止后只接受唯一在途终态与独立授权的按序 pending 清扫；清扫不清除 uncertain/quarantine，也不代表业务取消已完成。该内部计划合同不修改 DSL Schema 或事件 HTTP DTO。

DSL 描述可审计、预算有界的顺序只读采集流程，不是通用编程语言。根 schema_version 固定为 `1.0`，workflow_id 为 UUID，version 为递增正整数，adapter 必须指定精确 id/version。发布接口先验证完整定义并生成不可变 workflow_version_id；job 固定引用此资源 ID，不能在执行时追随“最新版本”。

草稿可修改，已发布版本不可改写。修订输入、步骤、探针、适配器或字段映射必须发布新版本。definition_sha256 对 RFC 8785 规范化 JSON 的 UTF-8 字节计算 SHA-256；契约中的金额和 token 为字符串，避免跨语言浮点表示歧义。Agent 执行前校验摘要，版本缺失或不匹配应拒绝执行并回报已知失败，禁止静默替换。

## 2. 根字段与输入

| 字段 | 规则 |
| --- | --- |
| schema_version | 固定 `1.0` |
| workflow_id / version / name / platform | 流程 UUID、正整数版本、名称、平台 slug；platform 必须与账号及适配器一致 |
| adapter | `{id, version}`；不可使用 latest、版本范围或远程代码地址 |
| inputs | 最多 32 个具名输入声明，支持 string/integer/boolean、required 及可选 format；运行值必须匹配，未声明参数拒绝 |
| execution | max_duration_seconds（1–7200）、max_records（1–10000）；所有步骤共享执行预算 |
| steps | 1–100 个按顺序执行的白名单步骤；step_id 唯一，必须引用前面已成功步骤的输出 |

输入声明中的 string 支持 date-time、date、plain，date-time 输入只接受 UTC Z；plain 最长 1024 字符。integer 须落在 JSON 安全整数范围且可声明 minimum/maximum；boolean 只接受 JSON 布尔值，不自动将字符串转布尔。跨字段规则如起始时间早于终止时间由适配器输入校验执行；不合法输入在创建任务时拒绝。

值引用只能采用 `{ "ref": "inputs.period_start" }` 或 `{ "ref": "steps.collect_orders.rows" }` 形式。运行时按结构化路径查找，不使用 eval、模板引擎、Python 表达式或 JavaScript。引用不能读取环境变量、文件、网络、凭据或其他任务输出。凭据只在账号配置保存 credential_refs，不能出现在 DSL、job inputs、步骤输出或日志。

## 3. 公共步骤规则

S3.8 的 [ADR-0025](adr/0025-durable-rejection-handoff.md) 不改变 DSL、步骤边或全批接受规则。普通计划只在私有 scratch 试算；合格拒收分支仅保存交接与停止，scratch 中的 started/failed/cancelled/cleanup 均不进入步骤或账本。后续接收物化不补造已拒步骤、不重发外部动作；原 active 步骤修复、过期终结和完整 complete 门禁保持独立待决。

S3.7 的 [ADR-0024](adr/0024-rejected-batch-stop-and-recovery.md) 不改变工作流或步骤转换。合格停止前缀所在原批次仍全部回滚；独立 stop 不把原 running/waiting_human 步骤补造成 failed/cancelled。新 started/waiting/resumed 继续被 stop 拒绝。ADR-0019 的独立 attempt 终结可在自身当前租约/held 及可信证据齐备时发生，不要求先补交被拒步骤，也不修改这些步骤；活动 cancelled 本身不证明 attempt 已知失败。complete(succeeded/cancelled) 的全部步骤终态条件及 ADR-0022 禁 active 清扫均保留，活动步骤修复和过期后终结不能据此推断已就绪。

S3.6 的 [ADR-0023](adr/0023-step-service-state-linkage.md) 只细化步骤事件与服务状态的成功批次联动，不增加 DSL 动作或续跑能力。step.failed/cancelled 建立停止屏障后禁止新 started/waiting_human/resumed；step.failed 不自动终结 attempt，仍需独立失败/未知收敛。step.uncertain 立即关闭/隔离，同一已准入完整批次只可继续按序清扫 pending；该事务内资格不可转移至下一请求。活动 attempt 的后续清扫另验有效租约与新的逐项授权，已终结 attempt 的独立清扫仍按 ADR-0022。任一路径均不证明外部动作已停或未知已结清。

S3.5c 的 [ADR-0021](adr/0021-safety-incident-admission-and-recovery.md) 将停止后的可信新风险放入独立 incident，而非补造步骤事件或绕过普通租约/封账门禁。原批次拒绝时步骤计划仍为空，安全屏障不证明步骤已停止、已 cancelled 或外部结果已结清；本地未收到确定响应时继续停止新动作。该接缝不增加 DSL 动作、任意代码、清扫资格或断点续跑能力，真实解释器与服务联动仍单独验收。

每步有 step_id、type、timeout_seconds（1–900）及唯一匹配的 config；允许附加非执行性的 description。未知字段、未知步骤、无上界循环、分支脚本、系统命令、包安装、动态代码下载、页面 evaluate 和任意 SQL 均拒绝。

页面入口、选择器、探针、标准化映射、分页行为均通过适配器注册的 `*_ref` 引用。适配器是经过版本化发布的受信代码，DSL 不可提交任意 URL、CSS、正则、JavaScript 或路径。navigate 参数值仅可来自已声明输入。适配器必须约束 origin、路径模板、输入编码和跳转；页面返回的 URL 也不自动获得导航授权。详细安全要求见 [安全规范](06-security.md)。

每步开始前检查租约、取消命令、剩余时限与账号锁；步骤执行期间保持独立心跳通道。超时不一律等于失败可重试：若结果无法确定，步骤和任务进入 uncertain。v1 不提供跨步骤自动断点续跑；安全重试重新创建 attempt 并重新执行，只有经过幂等证明的控制面批次可重传。

按 [ADR-0017](adr/0017-cancel-command-observation-contract.md)，Agent 收到取消命令即停止新动作；仅可先冲刷命令前已完成的事件，随后及时提交 cancel-observed，不能等待尚在途动作完成后推迟观察以提高水位。观察后才提交的成功事件及更早的 occurred_at 都不能获得取消竞争成功资格；在途结果仍须核对并区分安全停止与 uncertain。完整结果链、租约和回执绑定均由后续服务验证；本轮不改 DSL Schema、动作集或解释器。

上述 DSL 顺序和步骤语义不单独定义 attempt.failed/uncertain 与 complete 的终结权、job 重试收敛或账号隔离事务；业务决策人已选择 [ADR-0012](adr/0012-execution-lifecycle-decisions.md) D1a–D9 的方案 A。三个 attempt 事件与重试次数的 M0 子矩阵见 ADR-0019；历史终结同结局确认见 ADR-0020；步骤服务联动、独立安全 incident 和拒绝批次停止/持久交接目标分别见 ADR-0023–0025。上述 ADR 冻结的是内部目标语义，不代表服务可实现或 Ready；可信事实验证、具体传输与恢复接缝、真实事务和故障验收仍须独立 Ready。

## 4. 八种步骤

终结确认的 [ADR-0020](adr/0020-terminal-attempt-confirmation.md) 不改变步骤动作或 DSL：已终结 failed/uncertain 可在限权资格内确认原结局，即使步骤尚未全部清扫；确认后封闭普通事件账本，pending/活动步骤按真实历史保留，不补造 cancelled 或推断安全停止。S3.5d 的 [ADR-0022](adr/0022-terminal-attempt-cleanup.md) 仅为首次确认前、无活动步骤的按序 pending 清扫定义独立有限资格；允许分批清扫最早 pending 前缀，不授权接收在途终态，也不扩展 DSL。未 started 就终结的 attempt 不得伪造旧 planner 的 started 前提。未知或迟到在途风险仍需独立 incident/授权恢复；本轮不新增解释器、清扫或服务行为。

[ADR-0019](adr/0019-attempt-event-and-retry-matrix.md) 仅将 attempt 事件与安全重试目标矩阵细化为M0规格：关闭失败/未知 attempt 不隐式修改步骤状态或制造清扫；安全重排只安排新领取，仍从新 attempt 执行，不能跨步骤续跑。取消先登记禁止新的 attempt.started；结果未结清或无法证明停止/无活动操作时不得重排或释放账号。完整解释器、step到job/attempt联动、停止代次与终结后清扫接收继续单独 Ready，本轮不改工作流Schema或示例。

| type | config | 输出与语义 |
| --- | --- | --- |
| navigate | target_ref、params（具名输入引用） | 打开适配器白名单只读入口；输出最终页面入口摘要，不输出 Cookie 或原始页面 |
| wait | condition_ref | 等待适配器声明的可见性/就绪探针；超时依上下文确定 failed 或 uncertain |
| extract | collection_ref、max_records | 从当前页抽取一次；输出 `{rows, count}`，不自动翻页 |
| paginate | collection_ref、pagination_ref、max_pages、max_records | 包含当前首页，逐页抽取并按适配器稳定外部 ID 去重；输出 `{rows, count, page_count, truncated}` |
| normalize | source（前序 rows 引用）、profile_ref | 使用版本化映射解析标准订单或商品，金额保持十进制字符串；输出 `{rows, count}` 与质量摘要 |
| persist | source、entity（order/product） | 将标准记录分批经 Agent records API 幂等提交；输出 `{receipt_ids, accepted_count}`；不能直连数据库 |
| wait_for_human | reason_code、message、success_probe_ref | 原因 login/challenge/confirmation；进入 waiting_human，等待本地人工处理，再以探针验证；输出 verified=true 与时间 |
| verify | check、source，及条件字段 | check 仅 non_empty / required_fields / persist_count_equals_source；任何核对失败阻止成功完成 |

verify 的 required_fields 需非空字段名数组；persist_count_equals_source 需 source 引用前序标准 rows、persisted 引用某前序 persist 输出的 accepted_count，且该 persist 的 source 必须为同一标准 rows；non_empty 不接受其他条件字段。source 必须引用前序标准 rows（non_empty 也可原始 rows），不能将字符串“非空”冒充记录验证。每个 persist 前必须有同源、覆盖实体必填字段的 required_fields 核对，之后必须有引用该 persist 的同源计数核对；具体字段集合、静态预算及错误顺序见 [ADR-0007](adr/0007-local-workflow-validation.md)。

运行时成功证据按 [ADR-0030](adr/0030-successful-completion-evidence.md) 核对每个已发布 verify 的实际检查、字段集合、source 及适用 persist 依赖，不能从 step.succeeded 或客户端 passed 推断核对通过。见证依赖局部读集，正常后续步骤推进不自动否定前置 required_fields；依赖成员/修订变化则须重验。真实零输入仍须适用检查，若流程声明 non_empty，空输入不能通过；无 persist 也须最终 verify。本项不改动作、DSL Schema 或示例。

[ADR-0031](adr/0031-verification-authority-and-witness-binding.md) 进一步限定 verify 的见证来源：受权控制面读取完整不可变内容/receipt 依赖执行检查，并独立核验适用来源接纳。内容合格不等于来源真实，候选生成不等于步骤成功；后者须与唯一成功事件原子绑定并通过原普通事件门禁。批次后项非法时不得留下可完成的局部见证绑定，也不授予终态补证或自动重跑。三类 check 与 DSL 结构保持不变。

## 5. 分页完整性

S3.16 按 [ADR-0033](adr/0033-persist-count-content-assessment.md) 单独收敛persist_count_equals_source给定值纯裁决：给定源完整行/成员与固定persist的输入、R_p及原输出精确绑定后核对计数。合法空源配空R_p/零输出可通过该check，流程若声明non_empty仍须独立通过；现有动作/Schema/示例不变，真实来源及服务绑定另行验收。

S3.15 按 [ADR-0032](adr/0032-non-empty-content-assessment.md) 只提供 non_empty 的给定值纯裁决：空对象行计为一行，合法空集返回 EMPTY_ROWS；全行完整形状、payload预算及局部来源/occurrence必须先通过，不能仅看首行非空。标准字段、平台来源/分页、候选和见证另核验，现有DSL动作、Schema及示例不变。

分页上限 max_pages 为 1–100，max_records 为 1–10000，且不得超过根 execution.max_records。满足下一页结束探针才算完整；到达上限而仍存在后续数据时，返回 truncated=true 并使步骤以已知错误 PAGINATION_LIMIT_REACHED 结束，禁止默默截断后标记 succeeded。重复页面指纹、外部 ID 无进展、下一页失败均需有界终止并提供脱敏诊断。

正常结束输出 truncated=false。页内重复 ID、同 ID 内容冲突、缺失稳定主键等按适配器的数据质量规则拒绝或明确去重，不以数组位置当业务 ID。采集期间平台数据变化应记录时间范围与去重口径；若无法保证后台快照一致性，验收说明必须披露，不能承诺强一致快照。

## 6. 人工处理与会话

wait_for_human 的 timeout_seconds 同时是人工等待上限，等待计入全局预算；不因人工等待无限续命。Agent 本地 CLI（M1）或 PySide6（M3）展示受控提示，浏览器保持在获授权设备上。人工点击继续仅触发探针重检，探针未通过继续等待或到时失败。普通通知、截图或成功页面标题不能代替经过适配验证的登录探针。

同一账号会话不可跨并发执行共享。credential_refs 由 Agent 本地保护存储解析；服务端任务不下发明文口令。平台会话失效时进入人工路径或已知失败，不尝试绕过平台验证。

## 7. Schema 之外必须完成的语义校验

S3.11 按 [ADR-0028](adr/0028-origin-context-grant.md) 将标准输入登记固定到原 attempt、发布定义及同源运行输出，不能把 Agent hash/count 直接升级成 verify 事实。新 batch 需当前该 persist 执行资格、有效输入及普通提交门禁；步骤推进后原来源的已提交 batch 可在当前普通准入下复用，不能借上下文发起新批。输入信任与句柄写权限分别核验；真实零行仍需独立同源证据与完整 verify，来源登记不等于完整分页/输入覆盖验证。本项不扩展 DSL Schema。

S3.10 按 [ADR-0027](adr/0027-receipt-persist-provenance.md) 要求每个 persist 输出只引用其可信原来源的完整唯一 receipt 集，accepted_count 等于这些 receipt 原 accepted_count 之和。相同 source 或相同总数不允许借用其他 persist 的成员；同一个 receipt 不重复累计。成功须同时满足各步核对及整个 attempt 的精确全集，真实零行仍需同源上游/verify 证据，空集合不能证明真实零行。来源协议和完整运行 verify 尚须 Ready，本项不扩展 DSL Schema。

S3.9 的 [ADR-0026](adr/0026-attempt-receipt-budget.md) 规定所有 persist 步骤及 order/product 共享本 attempt 最多1000份已提交唯一 receipt，不能按步骤或请求 key 重领预算。该证据表示预算与 execution.max_records、分页、单批条数/字节及执行时限分别生效，不推算乘积容量。新 batch 全 unchanged 仍消费1份；重复 batch 复用原计数，真实零输入不调用 records、不制造空 receipt。达到上限不自动完成、失败或跨步骤续跑；成功仍精确核验全部成员与 verify，records 和随后 step 事件不是同一事务。本轮不修改 Schema 或示例，完整执行语义仍待 Ready。

JSON Schema 负责类型、字段与数值上界，不足以完成以下规则；发布与执行前必须实现独立语义校验器，并为其先写拒绝测试：

1. workflow_id 与发布路径一致；版本唯一、递增，平台与适配器声明匹配。
2. 步骤 ID 唯一；引用输入存在，步骤输出只向后使用，类型匹配，引用无环且不存在越权路径。
3. 所有适配器 ref 均存在于指定精确版本，导航只读且来源授权；本地安装包完整性和版本相符。
4. 输入声明的 required、format、上下界匹配运行值，时间区间有效；不接收凭据值。
5. 单步时限与分页/记录上限不突破全局预算；运行中实际用量也必须检查。
6. 有 persist 的流程必须在其前校验标准字段，并在其后用 verify 核对 accepted_count；最后一步必须为 verify。
7. 非 persist 流程也必须最终验证其声明结果；成功前所有必需步骤均 succeeded，不能忽略 failed、cancelled 或 uncertain。

按 [ADR-0010](adr/0010-execution-evidence-contract.md)，无 persist 的成功流程可以 receipt_ids=[] 完成，但仍须最终验证。persist 的真实输入为零条时，不调用要求至少一条记录的 records API、不生成空 receipt，输出 receipt_ids=[]、accepted_count=0；上游须区分真实空列表与会话/权限/加载故障，verify 仍须核对结果。是否为合法零输入及服务端 receipt 全集不能由 CompleteRequest Schema 判断，执行器/上下文/持久化验收仍未完成。

## 8. 示例与验收意图

2026-12-03 按 ADR-0007 对未发布草案统一 step_id、标准字段及计数 source/persisted 合同；Schema 模式使用绝对末尾以符合搜索匹配语义。S2.1 仅实现本地结构/引用/预算/核对链校验；适配器清单与实体匹配、运行 inputs、发布路径/版本及实际步骤执行仍须独立验收。valid 不表示允许发布或执行。

[示例](contracts/examples/collection.workflow.json) 使用虚构且尚未实现的 `demo-commerce` 平台与 `demo-orders` 适配器：人工登录验证 → 订单入口 → 列表就绪 → 有界分页 → 标准化 → 必填字段核对 → 幂等入库 → 计数核对。它只证明拟定格式和语义，不能用于任何真实平台，也不是适配完成证据。

M0 的 JSON 解析、文件引用和静态边界检查不等于完整 JSON Schema Draft 2020-12 验证。2026-12-03，S2.1 的 DSL Ready 门禁已按 ADR-0007 实测：固定版本 validator 的 Schema 元模式、示例实例、OpenAPI 同源引用及结构向量检查通过；实际命令和结果见 [S2.1 执行记录](test-reports/s2-workflow-2026-12-03.md)。该 Ready 仅适用于本地 validator 子切片，不表示完整 REQ-WF-001、AC-WF-001-01、解释器、分页、租约、探针或执行门禁已验收。后续 DSL 切片仍须各自完成 Ready 和先失败测试；真实授权平台对账后才能声称首个平台接入完成。

## S3.17 required_fields 给定标准内容纯层（2026-12-11）

按 [ADR-0034](adr/0034-required-fields-content-assessment.md) 推进。不改变DSL/Schema/示例；固定字段集合须覆盖对应实体业务必填集，空源不豁免未知政策。局部纯内容通过不构成步骤成功或完整verify/complete。完整42条AC/trace、服务/真实事务、商家UAT和生产验收继续planned/not_run，草案不标业务批准。

S3.17后继执行：独立续核59项冻结输入及37项实际缺模块Red后，主代理授权仅新增 required_fields.py；冻结ADR/计划/行为测试保持原字节。独立目标37/37、全单元873/873及214组风险探针通过。首次完整规格6项精确源码库存失败原样保留，主代理仅维护6处库存guard并追加两份successor及必要传递摘要，旧清单、原16项非缓存源码、终结确认guard与trace不改。独立最终规格733/733通过，实现审查见[测试报告](test-reports/s3-required-fields-content-2026-12-11.md)和[审查](reviews/s3-required-fields-content-2026-12-11.md)。冻结ADR保留其就绪前历史状态，本段及后继证据说明实际推进；不扩大UTC/Z业务字段纯层范围，完整AC/trace、真实来源/归属权限/事务、商家UAT和生产验收仍planned/not_run。

## S3.18 权威内容读取与受限适配边界（2026-12-11）

依据 [ADR-0035](adr/0035-authoritative-content-read-boundary.md)。从原attempt固定发布D解析verify/source及适用persist，拒绝客户端自选路径、替代原件或scratch生产者输出。完整读取与适配不推进步骤/水位，不建立公开候选；绑定前重核相关局部读集与权限/信任，其他p或无关后继变化不单独推翻前置内容结论。DSL/Schema及示例不变。 完整42条AC/trace保持planned/not_run，业务UAT/生产验收另列，草案不表示业务批准。

独立冻结后实际完成144个合成案例、22组串行顺序的目标8/8与完整规格741/741，独立风险探针58组通过。旧业务源码、已有测试、wire/Schema/示例、依赖与42条trace均保持原字节；本轮为有限M0逻辑核对，不称业务TDD。执行身份与范围见[测试报告](test-reports/s3-content-read-boundary-2026-12-11.md)及[独立审查](reviews/s3-content-read-boundary-2026-12-11.md)。下一实际读取切片仍须先明确存储/原件格式、清单发布验证依据、受权读取/映射实现及精确预算/恢复API，再独立Ready/TDD；真实来源、服务事务、业务UAT和生产验收不升级。


## S3.19 给定原生快照无损对应纯层（2026-12-11）

沿 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，依据 [ADR-0036](adr/0036-native-content-correspondence.md) 收敛 ADR-0035 §4 中可独立实现的给定值对应检查。输入为两个 ADR-0032 原生快照及固定 source 和五项显式预算；分别完整验证后，核对 occurrence 清单和行序、完整 payload 类型/值、dict 插入顺序及有限 float 的 signed zero。封装键顺序不影响对应，合法空集可对应通过；拒绝只返回脱敏代码，不保留输入。

本轮先冻结精确 API、阶段/首错及预算合同，经独立测试与审查 Ready 后才写测试并实际观察缺失行为 Red，再授权唯一新模块实现。该纯层不读取原件、不证明来源/清单权威或实际全集，不取代必要元数据映射、权限/信任、真实存储与事务。开发、测试、审查写域分离；执行证据后续另记，完整42条AC/trace及服务、业务UAT、生产验收仍planned/not_run，草案不表示业务批准。


S3.19执行记录：冻结ADR SHA-256 64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5、计划7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048及28项行为测试后，独立实际缺模块Red为28 failures/0 errors，才授权唯一新模块。独立目标28/28、全单元901/901通过；首次规格回归6项精确库存失败已保留。主代理维护六处库存及两份新successor，首次最终回归另暴露遗漏的safety库存长度20→21，已单独补录该维护遗漏及失败，未改业务源码或冻结测试；最终规格与审查结果后续另记。见[测试报告](test-reports/s3-native-correspondence-2026-12-11.md)和[独立审查](reviews/s3-native-correspondence-2026-12-11.md)。完整42条AC/trace、实际原件读取/来源与受权适配、服务事务、业务UAT和生产验收状态不升级。
