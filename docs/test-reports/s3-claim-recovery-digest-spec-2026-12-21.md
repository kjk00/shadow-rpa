# Claim recovery 摘要规格 checker 与守卫迁移记录

日期：2026-12-21。范围：M0 纯规格工具和合同守卫；不实现 Agent、HTTP 服务、数据库 reservation 或 commit-unknown 恢复。

本节点新增 `tests/spec/test_claim_request_digest_spec.py`。测试对当前 ClaimRequest 的字符串/枚举/对象/数组值域核对 fixture canonical UTF-8 与 SHA-256；用非 ClaimRequest JCS 原语 probe 核对 UTF-16 key 排序；用 raw JSON 样例检查重复键、转义后同名键、嵌套重复键、孤立高/低 surrogate 和合法 surrogate pair；另核对 Schema 负例发生在 digest 前。此 checker 是有限协议规格 oracle，不是通用 RFC 8785 实现，也不作为生产实现证据。

Claim 请求 golden 值由本机 Node.js v26.13.1 的 ECMAScript 字符串序列化、UTF-16 property-key 排序和内置 SHA-256 离线复算。Node 未加入项目依赖；逐项原始输入、canonical UTF-8、hex 和 digest 保存于独立 [Node oracle evidence](evidence/claim-jcs-node-reference-2026-12-21.json)，checker 将其与 fixture 分别比对。`CR-CANON-09` 是独立的 JCS 排序原语 probe，不是合法 ClaimRequest，不生成 claim body digest。原始响应/提交、key tombstone 与 MySQL 行为均未测试。

wire contract 更新后，完整 spec 首轮 792 项中 9 项 protected-input / canonical OpenAPI 守卫失败，目标为原 OpenAPI hash 或 S3.4b pattern-only baseline。失败清单限于 7 个 protected-input 守卫、EventBatch preserved OpenAPI AST 守卫和 FencingToken pattern-only baseline 守卫。开发只维护这些守卫的当前受控输入身份，不改业务 oracle、源代码、旧 evidence manifest 或冻结历史 ADR。新的受控输入映射见 [successor manifest](evidence/s3-claim-recovery-digest-spec-successor-2026-12-21.json)。既有 2026-12-19 manifest 原样保留。

运行记录：纯 digest spec checker 12/12 通过；完整 spec 793/793、unit 1124/1124 通过；M0 检查 428 OK、1 项预期 warning、0 failures；`git diff --check` 通过。两份 2026-12-21 successor manifest 记录当前规格输入身份，两个 2026-12-19 父 manifest 保持不变。这些检查只证明静态规格与输入身份守恒。真实 Agent 跨语言 JCS parser、运行时 body digest、HTTP replay、MySQL/CAS 并发、commit-unknown 恢复和业务 AC 仍需后续 Ready/TDD。
