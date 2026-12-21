# ADR-0054：synthetic 来源 reader 最小切片（工厂、控制面、单次 read 与私有共享 core）

状态：技术规格 Ready；最小切片局部技术实现完成并通过复核；日期：2026-12-18。关联：[ADR-0038](0038-local-synthetic-content-source.md)、[ADR-0039](0039-bounded-synthetic-row-decoding.md)、[ADR-0040](0040-synthetic-source-runtime-contract.md)、[ADR-0041](0041-shared-synthetic-row-core.md)、[ADR-0042](0042-independent-synthetic-fixture-publication.md)。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。本文只把 ADR-0040 §8 所述“下一最小切片”冻结为可执行边界，不修改 ADR-0038/0039/0040/0041/0042 的任何合同语义，不代表业务批准；完整 42 条 AC/trace、真实来源、服务事务、商家 UAT 与生产验收仍 planned/not_run。

## 1. 最小切片边界

仅实现“已由合格独立发布事实建立 fixture 的**单次 reader** + 私有共享 row 核心集成”。公开模块为 `shadow_rpa.execution.synthetic_source`，不增加包根导出。

- 属于本切片：RT-01–RT-22（创建/policy/根/控制面/scope/trust/安全定位/schema/闭包/真零/计费/共享 ledger/微步/时间/probe/末次门/state 表/操作重叠）、RT-29（publish/recover 固定 disabled 结果）、RT-30（ADR-0039 公开 API 与 38 项行为保持、私有 core 先 Red、脱敏与拥有目录清理）。
- 明确 disabled/not_run：RT-23–RT-28（publish/reuse/conflict/operation ledger、recover 三态与 retry_original）。在成功 runtime 上，禁用态 `publish()` 按 ADR-0040 §6 表返回固定 `rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`；禁用态 `recover_original()` 因无原 operation ledger 属“不可核对”，按同表返回固定 `unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`（`can_retry_original=False`）。两者均不抛 `NotImplementedError`，不静默返回 None，不创建 ledger、不写任何文件、不做 lookup I/O。首 reader 的 disabled 不豁免合格 fixture 发布义务（ADR-0040 §8）。
- 不实现：HTTP/FastAPI、认证/租户上下文、执行租约/fencing/stop/incident/step/complete、receipt/persist 可信来源、products、真实来源 D1–D8、数据库事务、浏览器/商家 UAT。

## 2. 不可妥协约束（逐条继承 ADR-0040/0042）

1. **fixture 发布**：独立 fixture 发布器在**同活 runtime、同 control 序列化门、当次新建两空根能力已核验**时，按 ADR-0038 §3.2 与 ADR-0040 §7 顺序发布蓝图字节：package 先成为不可读 orphan，catalog 完整记录经目录与文件两种 no-replace 原子原语可见才为登记点；记两个生效点。禁止调用被测 `runtime.publish`、禁止自报 trusted/complete/hash、禁止 copytree 或直写最终 catalog、禁止 hardlink 形成 nlink2 窗口。
2. **单进程序列化门**：末次资格核验、发布生效、read 冻结返回在同一控制门内有序进行；当前 revision 与历史 publish revision 分离，三 trust epoch 防 ABA，撤销后再恢复也必须判 `SNAPSHOT_CHANGED`。发布/recover 主体须精确等于固定 output.publisher_id、是该 subjects 的既有主体并持有该 output_handle 的当前 publish scope；只持有另一主体的 publish_handles 不构成代理发布（继承 ADR-0040 §2）。该主体关系由独立 fixture 发布器遵守，不因被测 publish 禁用而免除。
3. **新根能力重测**：每次 runtime 自建原先不存在的两空根并对**当次根**重测逐级 no-follow、`fstat` 同一 identity、regular+nlink1、FIFO 非阻塞打开与 postcheck、hardlink 检测、目录项有界枚举、file 与 directory 两种 no-replace；失败即 disabled，不沿用 S3.23/S3.25 旧根结果，不降级为普通 rename/realpath 前缀/hardlink 最终 catalog。socket/device 等受限环境保持 not_run，不计 PASS。
4. **首错与状态**：policy/精确类型/time0 → 固定 scope/当前资格 → trust → catalog → manifest → shard ordinal/行序 → 末次稳定性/资格；实际发现首个拒绝即停。固定 8 个 wire code 不变，不造第九码；脱敏 trace 至少含 run_id、stage、ordinal、file_role(catalog/manifest/shard)、shard_ordinal、requested/returned bytes、累计计数、error_code、生效点序号，不含路径、正文、字段名、digest、异常 repr。
5. **oracle 与 Red**：测试独立手写原始字节、原生值/顺序/闭包/计费 oracle 与脱敏 trace 预期，不从被测 API 或读取结果反推；冻结身份后先观察真实缺失行为 Red（非测试装配/依赖/导入故障），主代理核验后才授权有限实现。ADR-0039 公开签名、固定 code、脱敏 repr、独立 copy 与现有 38 项行为保持；私有 core 复用 ADR-0041 的 `_RowLedger`/`_RowCheckpoint`/`_decode_synthetic_row_shared`，不新建第二套 parser、不树后计费、不新增公开 usage 字段。
6. **保护基线**：当前已登记的 114 项保护输入逐字保持；实现成功后按 successor 模式新增 v11 清单，仅更新必要源码身份与传递摘要，历史 v10 及更早清单原字节保留，不删断言、不改历史事实。

## 3. 工厂与控制面（继承 ADR-0040 §1–§4）

- 唯一构造工厂 `create_synthetic_runtime(*, catalog_root, package_root, control, clock, probe, policy)`；返回 `RuntimeCreationDecision`，仅公开 passed/error_code 与 `take_runtime()`。拒绝子类/duck typing/任意 callback；catalog_root/package_root 为不同且互不包含的原生 str 绝对路径，工厂在 runner 自有临时父目录下自建 0700 两空根，逐级核验父链、禁 symlink、只回收本次登记对象。
- `SyntheticControlFixture(*, subjects, outputs, trust)` 三输入原生 tuple、元素精确原生 dict，深复制冻结、唯一索引、scope 引用有效、当前 revision/epoch 防 ABA；控制管理方法全实参必需、完整校验后改变，非法实参固定 `ValueError("INVALID_SYNTHETIC_CONTROL_INPUT")`。
- `SyntheticClock(*, mode, initial_ns)`、`SyntheticProbe(*, script)` 精确类型与合法 action 组合；t0 在每次 read 重新定位根与任何 probe/I/O 前取得，不复用 bootstrap 结果；elapsed ≥ budget×1e6 即拒绝；probe script 唯一 (stage, ordinal) 与唯一屏障标签，wait/release/close 与 5 秒 wall guard 不延长 deadline。

## 4. 读取结果

`read(*, subject_id, output_handle)` 返回 frozen/slots 的 `ReadDecision`，公开 state/passed/error_code/can_retry_original；仅 read_complete 的 `copy_rows()` 交付独立原生 list，每行精确两键 dict，保留类型/顺序/码点/signed zero；其余 state 返回 None 且无部分行。真零仅在已登记空 manifest + 存在空 shards 目录 + 完整复核后成立，不由不存在/无权限/预算耗尽推导。

## 5. 测试、写域与门禁

主代理独占本 ADR、入口文档与保护清单维护；测试独占新计划、行为测试、蓝图重读与执行证据；审查独占本轮独立报告。独立 Ready 后先观察 red，再授权实现 `synthetic_source.py` 与必要的私有 core 集成。执行目标测试、全量 unit/spec、check_m0、diff 检查及仓库要求的 Docker checks；不能执行的检查明记 not_run。真实浏览器/MySQL E2E 历史证据不当作本轮重跑结果。

## 6. 验收与后果

局部验收为上述公开调用行为、真 Red→Green、回归与独立审查无未关闭阻断。人工 DTO/端口替身不证明真实平台来源、权限停止或真实事务；当前阶段、完整业务 AC/trace、真实平台、UAT 与生产验收保持前述限制。
