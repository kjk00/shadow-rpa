# S3.2 事件批次序号与重放纯裁决测试计划

状态：计划基线；2026-12-04 已完成独立 Ready、实际行为 Red 与独立 Green，局部 52/52、全量单元 301/301、规格 33/33。草案未获业务批准。需求链：REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01。依据 [ADR-0009](../adr/0009-event-sequence-planning.md) 与 [固定向量](../test-fixtures/s3-event-sequence-v1.json)，命令及证据见 [执行记录](../test-reports/s3-event-sequence-2026-12-04.md)；完整 AC 与 trace 保持 planned/not_run。

## 输入和门禁

仅测试 `shadow_rpa.execution.event_sequence.assess_event_batch` 的无 I/O 追加计划，以及包级公开导出。测试角色独立写 `tests/unit/test_event_sequence.py` 和 `tests/spec/test_event_sequence_spec.py`；开发只写新模块及 execution 包导出；主代理维护规格和固定向量，审查只读。行为 API 实现前须观察预期 Red；原 249 项单元、28 项规格须保留。复用现有 Python 3.12/Poetry，不安装包或创建服务。

固定向量使用符号事件目录；每项案例的 `confirmed`/`incoming` 引用目录键，测试先深复制再传入；负向边界可在测试中显式构造，不从实现取预期。目录的 64 位摘要仅作合成比较标记。

`expected.last` 是期望水位，`expected.ack_refs`/`expected.new_refs` 分别引用确认 ID 和新增摘要对应的目录键，`expected.error` 是期望错误码。可选 `edits` 按顺序在指定 scope（confirmed/incoming）及 0 基 index 处删除指定字段，用于验证形状错误优先级；只改该案例的深复制值，不改目录。

## 行为与负向验收

1. 从空历史接受 sequence=1；仅新后缀、连续重放子区间、重放前缀加新后缀均按 ADR 返回当前/新水位、所有确认 ID 及仅新增的不可变摘要。精确覆盖批次长度 1、100、0、101。
2. 同序号不同 ID、同 ID 不同序号、同 ID/序号不同摘要、批内完全重复、批内 ID/序号重复均 `IDEMPOTENCY_CONFLICT`，不返回部分追加。
3. 首条超过 N+1、批内跳号、无冲突倒序均 `EVENT_SEQUENCE_GAP`；末条出错仍整批拒绝、保留原水位。
4. 非完整、无序、重复 ID、错形状历史返回 `INVALID_EVENT_HISTORY`、None 水位；无效批次返回 `INVALID_EVENT_BATCH`、原水位。逐项覆盖非原生容器/字典、额外或缺失字段、非原生键/值、非法 UUID/摘要、尾换行、bool/float/int 子类或非正 sequence、生成器不被消费。
5. 混合错误按历史→批次形状→全批冲突→缺口顺序；固定向量必须含“前部缺口+后部冲突”和“前部冲突+后部坏形状”，防止局部提前返回违反优先级。
6. 结果与追加摘要均 frozen/slots；tuple 成员无可变引用，成功后改输入不影响结果，所有路径不改输入；拒绝不回显私有标记、ID 或摘要。
7. 原状态机 API 与包导出不受影响；函数不承担时钟、网络、数据库、摘要生成或认证。纯逻辑无这些调用只作代码边界审查，不能据此声称运行时网络/权限验收。

## 实际证据与保留范围

行为 Red 必须是目标 API 缺失或违反上述合同的断言失败；缺包、语法、环境错误不算。规格测试仅核对追踪、fixture、协议和 OpenAPI 描述，不充当 Red。Green 后执行目标行为、全量单元、全量规格、`tools/check_m0.py`、`poetry check --lock` 与 `git diff --check`，单列方法数与子用例覆盖，报告真实命令及不通过项。

本计划不验收原始 ExecutionEvent 字段到摘要映射、RFC 8785/哈希生成、HTTP Idempotency-Key 原响应缓存、跨 attempt 全局 event_id 唯一、实际租约/鉴权、数据库并发、状态联动、检查点和恢复。真实浏览器/商家 UAT/生产验收均不在本切片；未执行项不得计通过。
