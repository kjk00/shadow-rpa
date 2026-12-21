# ADR-0016：执行事件原始合同边界补充

状态：拟定；2026-12-05。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，并关联 REQ-AGT-001 的事件协议。仅定义完整原始 ExecutionEvent 的本地 Schema 子范围；草案尚未获业务批准，不表示 HTTP、状态映射、租约、持久化或完整 AC 已就绪。

## 背景与决定

S3.3d 已固定原始事件批次请求结构，但明确未覆盖两个既有缺口：jsonschema 4.26.0 的裸 FormatChecker 没有注册 date-time，而 ExecutionEvent.step_id 的 $ 末尾锚点可能在尾换行前匹配。下一个补充门禁只解决这两个本地 wire-schema 边界，保留 S3.3a/3d 的测试、向量和执行证据身份。

1. DateTime 继续使用共享的 type: string 与 format: date-time；不改 OpenAPI 组件或其它载荷。门禁必须在离线 Draft 2020-12 validator 中提供实际注册且可拒绝非法日期的 date-time checker，并验证完整 ExecutionEvent 实例及至少一个嵌套 EventBatchRequest 实例。FormatChecker 对象存在、Schema 元模式通过或只有字符串类型拒绝，均不算格式覆盖。
2. 接受 RFC3339 的大写/小写 T 与 Z、Z/±HH:MM offset；-00:00 也接受，表示 UTC 时间已知而本地 offset 未知。所有形式均表达一个 UTC 瞬时，由事件消费者按 UTC 语义解释/归一化。接受四位年份 0000..9999、有效日历日期、至少一位的任意长度小数秒、以及 +23:59 边界。共享 DateTime 不得改为仅 Z，也不得套用 UtcTimestamp 的六位小数限制。拒绝无时区、无效日历/时钟/offset、offset 分钟 60、秒值 60 及尾随 CR/LF。RFC3339 允许秒值 60 表示条件闰秒；为保持本地 validator 可确定且可复现，本切片明确采用排除闰秒的项目子集，不声称支持完整且依赖动态闰秒公告的 RFC3339 时间集合。
3. ExecutionEvent.properties.step_id.pattern 只把末尾约束从 $ 改为绝对末尾 (?![\\s\\S])。现有 ASCII 字符集、大小写和 1..128 长度不变；完整事件实例测试覆盖七种 step 类型、长度 1/128/129、非法首字符和尾 LF/CR/CRLF/U+2028/U+2029。另用原生 ECMAScript 正则探针确认末尾语义，不把 Python 正则引擎等同于所有 Schema 消费端。
4. date-time checker 由测试专用标准库解析器实现，先以 ASCII 字符类完整匹配 RFC3339 时间语法，再独立验证 proleptic Gregorian 日历、时钟、闰秒排除、offset 数值范围；不通过 datetime.fromisoformat 单独推断格式，也不把任意长度 fraction 转成受精度限制的对象。通过专用 FormatChecker 实例的 checks 明确注册，并由同一实例用于 checker 断言和 Schema validator；不得修改 jsonschema 的共享 class-level checker registry。此 checker 只证明该测试 validator 的格式行为，不代表生产/runtime 已实现日期格式校验；它不成为生产入口或新增依赖。测试不得访问网络引用，失败输出只含合成 case ID、Schema 名与失败关键字。

## 范围外与后续门禁

本 ADR 不统一 DSL 与事件 step_id 的长度/大小写，不证明 step_id 属于已发布工作流或当前步骤，不新增 occurred_at 的字面 Z 限制，不改变其它 DateTime 字段、时间规范、错误映射或传输行为。测试 checker 不是生产运行时入口。它不验证事件顺序、摘要/来源真实性、租户/attempt 归属、认证、fencing、数据库事务、服务端状态迁移、取消、恢复、浏览器、UAT 或生产目标。

Ready 时先冻结本 ADR 对应的独立测试计划、固定合成向量、依赖/格式 checker 方案和 Red 命令；测试与审查分别复核 oracle。只在旧合同的完整实例验证观察到实际格式误接受及 step_id 末尾误接受后，才授权对应 checker harness/依赖与上述单一 OpenAPI pattern 修订。Green 后同步需求/协议/验收/路线/M0 记录；完整 AC/trace 继续 planned/not_run。

## 2026-12-05 接续核验与证据口径

开发、测试及审查角色已分别核对冻结计划、向量、测试、旧 OpenAPI 和原始 Red 输出的 SHA-256，均与已有执行记录一致；本轮主代理据此确认该本地 Schema 子范围 Ready。原始目标 Red 为 5 个方法、7 个失败子断言、0 errors，仅证明七类步骤事件的 step_id 尾 LF 被旧 pattern 误接受。测试专用 date-time checker 在该次 Red 前已存在，29 个时间向量首次记录即通过；这部分属于现有测试能力补充，不能补称历史 Red 或业务 TDD。审查另以相同完整事件和裸 FormatChecker 做只读对照，实际观察到 19 个非法时间向量误接受；本轮独立对照证据与原始 Red 分开记录。

此次合同修订仍只允许上述单一 step_id pattern；不改 DateTime、checker、固定预期、依赖或生产实现。fixture 中 draft_pending_independent_ready 与计划首行的草案状态保留为冻结时快照，当前门禁状态以执行记录及本节的独立复核为准；任何后续状态补记均不得改写 Red 时的文件身份或预期。

首次全量规格回归实际运行 351 个方法，其中旧 S3.3d 的非目标 OpenAPI 保留检查有 1 项失败：它把本切片获准修改的 step_id pattern 也纳入历史哈希。为保留原检查的保护范围，允许额外维护 tests/spec/test_event_batch_contract.py 中的该检查：先断言当前 pattern 精确等于本 ADR 的新值，只在用于历史比较的副本中将此单一值还原旧 pattern，再沿用原 PRESERVED_OPENAPI_SHA256；不得重算历史哈希、删除断言或豁免整个 ExecutionEvent。该旧测试文件的身份发生有意变化，须保存修改前后哈希并撤销“所有旧测试均未改变”的当前状态声明；旧 fixture、ADR、固定预期及历史 Red/Green 证据保持不变。独立负向探针须证明旧/任意错误 pattern、DateTime 或其它 ExecutionEvent 字段的漂移仍被拒绝，之后重新执行受影响规格回归。此兼容维护是静态检查的版本演进，不另称业务 TDD。
