# ADR-0055：synthetic 来源 publish/recover 最小切片（原 operation ledger、复用、冲突与原 key 恢复）

状态：技术规格 Ready；日期：2026-12-18。关联：[ADR-0038](0038-local-synthetic-content-source.md)、[ADR-0039](0039-bounded-synthetic-row-decoding.md)、[ADR-0040](0040-synthetic-source-runtime-contract.md)、[ADR-0041](0041-shared-synthetic-row-core.md)、[ADR-0042](0042-independent-synthetic-fixture-publication.md)、[ADR-0054](0054-synthetic-reader-minimal-slice.md)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。本文只把 ADR-0040 §7 的 RT-23–RT-28 冻结为可执行边界，不修改上游合同的任何语义，不代表业务批准；完整 42 条 AC/trace、真实来源、服务事务、商家 UAT 与生产验收仍 planned/not_run。

## 1. 最小切片边界

公开模块仍为 `shadow_rpa.execution.synthetic_source`，不增加包根导出；公开 runtime 方法保持 `publish(*, subject_id, output_handle, bundle)`、`recover_original(*, subject_id, output_handle)`、`read(*, subject_id, output_handle)`、`close()`。

- 属于本切片：RT-23（publish 输入/计费/双生效点）、RT-24（同 key 同事实复用与异事实冲突）、RT-25（每 output 单一原 operation ledger）、RT-26（recover 当前资格、次数/时限/共享原 t0 与 I/O）、RT-27（committed_same/conflict/not_committed 三态）、RT-28（unknown、not_committed 与 can_retry_original）。
- 保持回归：ADR-0054 的 RT-01–RT-22、RT-29、RT-30 全部行为、38/38 目标测试与既有 oracle 保持；本切片不得借发布实现改写 reader 语义、ADR-0039 公开 API 或私有共享 row core。RT-29 在新增 publish/recover 实现后继续成立：其 `publish` 用例使用非法 `bundle={}`，按 §2 精确 shape 校验仍为 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`；其 `recover_original` 用例使用由独立 fixture 发布器登记、无原 operation ledger 的 output_handle，按 §4 仍为 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`。该断言不得因本切片实现而删改或改写为成功语义；本切片的成功行为必须由独立新增用例在 fresh runtime 上用有效 bundle 与自建 ledger 证明。
- 不实现：HTTP/FastAPI、认证/租户上下文、执行租约/fencing/stop/incident/step/complete、receipt/persist 可信来源、products、真实来源 D1–D8、数据库事务、浏览器/商家 UAT、跨 runtime/跨进程互斥、断电持久性。
- 本切片中的 synthetic publisher 是 ADR-0040 的测试运行器内部受控发布器，不是真实平台发布服务；成功 decision 只代表本地合成事实登记，不授予候选提交资格、read scope 或业务结论。

## 2. 不可妥协约束

1. **前置事实**：当次 runtime 仍由工厂在 runner 自有临时父目录新建两空根并重测安全定位、no-replace 与清理能力。reader fixture 仍由独立测试侧发布器按 ADR-0042 和 ADR-0040 §8 在同活 runtime/同 control 门下发布；被测 publish 只能用于本切片新增的、有独立字节 oracle 的发布场景，不能替代或污染 reader 既有 fixture。
2. **精确类型与首错**：入口先取 t0（publish 从 API 入口新取；recover 沿用 §4 的原 publish t0，不在入口新取），再按精确原生类型校验参数；未知对象不得触发 `__hash__`、`__eq__`、`__len__`、`__iter__`、`__bool__`、`__repr__`、`__str__`。首错次序为：t0/类型/shape → 当前 publish 主体与 scope → 当前三 trust → 输入字节/共享 ledger/闭包/行序 → 双生效门 → 最终对外响应。`subject_id` 必须精确等于固定 `output.publisher_id`，且是当前 subjects 中持有该 `output_handle` 当前 publish scope 的既有主体；另一主体的 publish_handles 不构成代理发布。
3. **固定错误码**：继续复用 8 个 wire code，不造第九码；控制输入非法仍是固定 `ValueError("INVALID_SYNTHETIC_CONTROL_INPUT")`。publish/recover 的效果未知一律映射 `SYNTHETIC_SOURCE_UNAVAILABLE`；预算不足（含 deadline、适用字节预算、恢复次数/累计时限）映射 `SYNTHETIC_BUDGET_EXCEEDED`；最终资格/快照变化映射 `SYNTHETIC_SNAPSHOT_CHANGED`；同 key 异事实映射 `SYNTHETIC_REGISTRATION_CONFLICT`。
4. **写域与原子性**：只允许写入 runtime 自建并登记的两个根，临时目录 0700、文件 0600、只写一次、关闭后重读验证；package 完整目录先经已实测 directory no-replace 成为不可读 orphan，catalog 完整记录再经已实测 file no-replace 可见才为登记生效点。禁止普通覆盖 rename、先 exists 后 rename、独占建最终 catalog 后逐字写入、hardlink 形成 nlink2 窗口、copytree 或路径逃逸。无当次能力即 disabled。
5. **预算与 oracle**：publish 的 t0 从 API 入口覆盖输入验证、写、重读与最终核验；写入字节单列 `write_bytes`，重读/最终核验仍计 `max_io_bytes`，两者不得互相抵扣。catalog 受 `min(max_catalog_bytes, max_file_bytes)`，manifest/shard 受 `max_file_bytes`，manifest+shards 逻辑总量受 `max_package_bytes`，行数/行字节/节点/文本/深度/整数位仍沿 ADR-0039/0041；oracle 由冻结蓝图字节与测试手算清单独立给出，不从被测输出反推。
6. **保护基线**：当前已登记 v13 的两份 successor 清单逐字保持；实现成功后仅按 successor 模式新增 v14 清单，更新必要源码身份与传递摘要，历史清单原字节保留，不删断言、不改历史事实。

## 3. publish 合同

`bundle` 必须是精确原生 dict，键恰为 `catalog_bytes`、`manifest_bytes`、`shards`；前两者为原生 bytes，`shards` 为原生 tuple，每项为 `(shard_id 原生 UUID, raw 原生 bytes)` 两元素 tuple，顺序与 manifest 一致。先 type/shape 与字节/共享 ledger 解析，再写临时材料并独立重读；输入 digest 不代替实读。

首次 publish 从 API 入口取得 t0，scope/trust/输入合法后、任何文件效果前登记 run_id、原 t0、原事实、输出句柄、发布主体、授权 revision、三 trust epoch、完整输入身份与已累计预算，形成每 runtime 每 output_handle 唯一的原 operation ledger。pending/unknown 期间后继 publish 一律拒绝，不覆盖 ledger、不重置期限或 I/O。close 后 ledger 可用性销毁，重建 runtime 不能取得未提交证明。

两个生效点分别在同 control 门内重核当前 publish scope、authorization_revision、三 trust epoch/state 与固定 output 事实后，再调用已实测原语。package 目录生效后、catalog 生效前发生拒绝或故障，结果只能 unknown，`can_retry_original=False`；catalog 完整可见才为 published/reused 成功点。成功后同事实 publish 只以原 ledger 的剩余期限/I/O 做有界只读核对，全部仍同事实才 reused；异事实 conflict；剩余资源不足按预算拒绝。只有目录无 catalog 的 orphan 不能被普通 publish 修补采用。

## 4. recover 合同

`recover_original` 只读原 output_handle/package/revision/registration key，不新建、修改或换标签；只核当前 publisher 的 publish scope、当前 authorization_revision 等于固定发布事实及三 trust，不凭 read scope 授权，不凭历史授权代当前资格。无原 ledger、runtime closed、重启后保持 unknown/False/SOURCE_UNAVAILABLE 且零 lookup I/O。

入口先查原外层 deadline、剩余恢复次数与累计恢复时限；任一为 0 或耗尽时不启动 lookup，返回 unknown/False/BUDGET_EXCEEDED。真正 lookup 前尝试次数加 1；每次恢复累计从 lookup 前到本次退出的完整 elapsed（含等待、解析与末次核验），重读计入原 I/O。外层仍用原 publish t0，不随返回或再调用重置。

state 仅 `committed_same`、`conflict`、`not_committed`、`unknown`。`committed_same` 须完整登记/闭包/原事实可核验且当前资格允许，passed True、error_code None、不返回 rows、不授 read scope；`conflict` 为同 key 已提交异事实，passed False/REGISTRATION_CONFLICT；`not_committed` 只能由同一仍活 runtime 的原 operation ledger 在门内证明 catalog 发布原语从未调用、无最终包/catalog/orphan、无同 key 进行中发布，passed False/SOURCE_UNAVAILABLE；其余 not_found、重启、原语异常或响应丢失均 unknown/False/SOURCE_UNAVAILABLE。仅 `not_committed` 且当前普通 publish 门禁与资源仍全有效时 `can_retry_original=True`，不自动发布。

## 5. 结果、trace 与门禁

所有 publish/recover decision 为 frozen/slots、身份 eq/hash、repr/str 仅 state/passed/error_code；公开 state/passed/error_code/can_retry_original，无 `copy_rows`。成功 state 的 error_code=None、can_retry_original=False，除 `not_committed` 特例外失败均 False。probe trace 仍只含 run_id、stage、ordinal、file_role、shard_ordinal、requested/returned bytes、累计计数、error_code、生效点序号；不含路径、正文、字段名、digest、异常 repr。发布新增 stage 仅沿用已冻结的 package/catalog before/after publish 与 before_response，恢复沿用 recovery_before_lookup/cleanup_before_remove；不声明硬实时抢占。

测试先写独立行为测试并观察真实 Red（行为缺失，而非导入/装配错误）；主代理核验后才授权限定实现 `synthetic_source.py`。Green 阶段执行目标、全量 unit/spec、check_m0、git diff --check 与仓库要求的 Docker checks；保护清单按 successor 维护 v14。独立实现复核无未关闭阻断后才同步状态文档。局部 Ready 不等于业务验收。
