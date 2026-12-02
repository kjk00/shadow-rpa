# 工作流 DSL v1 规范

状态：拟定；M0 静态规范一致性复核于 2026-12-02 完成，草案尚未获业务批准。机器约束见 [JSON Schema](contracts/workflow.schema.json)，完整实例见 [订单采集示例](contracts/examples/collection.workflow.json)。对应 REQ-WF-001、REQ-WF-002、REQ-HUM-001、REQ-DATA-001、REQ-ADP-001、REQ-SEC-001。

## 1. 定位与版本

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

每步有 id、type、timeout_seconds（1–900）及唯一匹配的 config；允许附加非执行性的 description。未知字段、未知步骤、无上界循环、分支脚本、系统命令、包安装、动态代码下载、页面 evaluate 和任意 SQL 均拒绝。

页面入口、选择器、探针、标准化映射、分页行为均通过适配器注册的 `*_ref` 引用。适配器是经过版本化发布的受信代码，DSL 不可提交任意 URL、CSS、正则、JavaScript 或路径。navigate 参数值仅可来自已声明输入。适配器必须约束 origin、路径模板、输入编码和跳转；页面返回的 URL 也不自动获得导航授权。详细安全要求见 [安全规范](06-security.md)。

每步开始前检查租约、取消命令、剩余时限与账号锁；步骤执行期间保持独立心跳通道。超时不一律等于失败可重试：若结果无法确定，步骤和任务进入 uncertain。v1 不提供跨步骤自动断点续跑；安全重试重新创建 attempt 并重新执行，只有经过幂等证明的控制面批次可重传。

## 4. 八种步骤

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

verify 的 required_fields 需非空字段名数组；persist_count_equals_source 需 persisted 引用某前序 persist 输出的 accepted_count；non_empty 不接受其他条件字段。source 必须引用前序标准 rows（non_empty 也可原始 rows），不能将字符串“非空”冒充记录验证。

## 5. 分页完整性

分页上限 max_pages 为 1–100，max_records 为 1–10000，且不得超过根 execution.max_records。满足下一页结束探针才算完整；到达上限而仍存在后续数据时，返回 truncated=true 并使步骤以已知错误 PAGINATION_LIMIT_REACHED 结束，禁止默默截断后标记 succeeded。重复页面指纹、外部 ID 无进展、下一页失败均需有界终止并提供脱敏诊断。

正常结束输出 truncated=false。页内重复 ID、同 ID 内容冲突、缺失稳定主键等按适配器的数据质量规则拒绝或明确去重，不以数组位置当业务 ID。采集期间平台数据变化应记录时间范围与去重口径；若无法保证后台快照一致性，验收说明必须披露，不能承诺强一致快照。

## 6. 人工处理与会话

wait_for_human 的 timeout_seconds 同时是人工等待上限，等待计入全局预算；不因人工等待无限续命。Agent 本地 CLI（M1）或 PySide6（M3）展示受控提示，浏览器保持在获授权设备上。人工点击继续仅触发探针重检，探针未通过继续等待或到时失败。普通通知、截图或成功页面标题不能代替经过适配验证的登录探针。

同一账号会话不可跨并发执行共享。credential_refs 由 Agent 本地保护存储解析；服务端任务不下发明文口令。平台会话失效时进入人工路径或已知失败，不尝试绕过平台验证。

## 7. Schema 之外必须完成的语义校验

JSON Schema 负责类型、字段与数值上界，不足以完成以下规则；发布与执行前必须实现独立语义校验器，并为其先写拒绝测试：

1. workflow_id 与发布路径一致；版本唯一、递增，平台与适配器声明匹配。
2. 步骤 ID 唯一；引用输入存在，步骤输出只向后使用，类型匹配，引用无环且不存在越权路径。
3. 所有适配器 ref 均存在于指定精确版本，导航只读且来源授权；本地安装包完整性和版本相符。
4. 输入声明的 required、format、上下界匹配运行值，时间区间有效；不接收凭据值。
5. 单步时限与分页/记录上限不突破全局预算；运行中实际用量也必须检查。
6. 有 persist 的流程必须在其前校验标准字段，并在其后用 verify 核对 accepted_count；最后一步必须为 verify。
7. 非 persist 流程也必须最终验证其声明结果；成功前所有必需步骤均 succeeded，不能忽略 failed、cancelled 或 uncertain。

## 8. 示例与验收意图

[示例](contracts/examples/collection.workflow.json) 使用虚构且尚未实现的 `demo-commerce` 平台与 `demo-orders` 适配器：人工登录验证 → 订单入口 → 列表就绪 → 有界分页 → 标准化 → 必填字段核对 → 幂等入库 → 计数核对。它只证明拟定格式和语义，不能用于任何真实平台，也不是适配完成证据。

M0 检查 JSON 可解析、文件引用可解析，并按现有静态检查明确覆盖示例的基本边界和引用顺序；这些检查不等于完整 JSON Schema Draft 2020-12 验证。首个涉及工作流 DSL 的 M1 切片进入 Ready 前，须选定并记录 validator 名称与版本，验证 Schema 元模式及示例实例，并确认 API 中嵌入的流程定义引用同一 Schema。M1 再以先失败测试验证语义拒绝、分页上限、探针、租约失效和数据核对；通过真实授权平台对账后，才能声称首个平台接入完成。
