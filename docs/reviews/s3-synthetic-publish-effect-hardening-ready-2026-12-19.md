# S3.25 后继 publish 生效点目录 fd 绑定、故障窗口与暂存清理加固独立规格审查报告（2026-12-19）

## 1. 角色与边界

角色：独立规格审查（SDD/TDD 门禁）。范围：REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001、REQ-TEN-001、REQ-EXEC-001。

本报告只对 ADR-0056 初稿与 `s3-synthetic-publish-effect-hardening-v1.md` 初稿做只读技术规格审查，并逐项核对上游 ADR-0040/0054/0055、既有 publish/recover 计划 P01–P28、两轮独立复核报告、当前源码与既有 28 项测试。除新建本报告外，**未修改** ADR、测试计划、源码、测试、证据、元数据或状态文档。

边界声明：本审查只针对本地 synthetic runtime 的局部技术规格与测试计划，**不代表业务批准**，不构成完整 42 条 AC/trace 通过、真实来源、服务事务、商家 UAT、跨进程互斥、断电持久或生产验收；这些仍为 planned/not_run。下文“Ready”仅指“限定技术规格 Ready”。

## 2. 审查输入与初稿哈希（实测）

下列哈希由本角色对磁盘文件重新计算 SHA-256；题述给定值均逐项一致。

| 输入 | 给定/初稿 SHA-256（实测） | 结论 |
| --- | --- | --- |
| `docs/adr/0056-synthetic-publish-effect-identity-hardening.md` | `e56b91b4977ad9f6c4516365134de3fcf7ad93e647ced454b9c19cb6c21a31da` | 与给定一致（初稿） |
| `docs/test-plans/s3-synthetic-publish-effect-hardening-v1.md` | `df75519af1e23f69bff9b71ac7fe86e23eb3372584c0ea31ee0e72c37bf0d9e1` | 与给定一致（初稿） |
| `docs/reviews/s3-synthetic-publish-recovery-implementation-rereview-2026-12-18.md` | `a0c43a9f953a4aac29472da188b862b0ad8c2711b50745d4d32f778546ce5dad` | 与给定一致（N2/N3 原文） |
| `docs/reviews/s3-synthetic-publish-recovery-implementation-rereview-r3-2026-12-18.md` | `f3d89a86fed20afe394d550a138171c07cd6d7f7af4afc6f610fb7f7822ec11e` | 一致（R3/N4 关闭补充） |
| `docs/adr/0040-synthetic-source-runtime-contract.md` | `bc4fbbd6d5dc7c9a1d5dc731c586b72717fd3b5196c7ae302c4bedd39404c388` | 一致（§1/§2/§3/§4/§6/§7 已核对） |
| `docs/adr/0054-synthetic-reader-minimal-slice.md` | `5176d670f0446368ddf73ecad8c1e618215bb11f64c5926e817232a009cbe416` | 一致 |
| `docs/adr/0055-synthetic-publish-recovery-minimal-slice.md` | `4ea44966eda9093d84732317ce6b138368a7bbd802f4a59f746524540a2eca74` | 一致 |
| `docs/test-plans/s3-synthetic-publish-recovery-v1.md` | `63da419e7b879f516392698f2fb277ba364a0478c7678758dac6ffaa29012926` | 一致（P01–P28 已核对） |
| `src/shadow_rpa/execution/synthetic_source.py` | `cb28c9484cbf9769f5e0150e04c2449ce5039742f8d5fac0e543b484a886ac68` | 与给定一致 |
| `tests/unit/test_synthetic_source_publish.py` | `5636bd43548e04a599167ab6c4cddc79e5abda7a0829d99d81eddc3e66fc3592` | 一致（既有 28 项，含 P10/P25–P28） |

只读核对补充：当前源码中 `_publish_no_replace` 仍以 `renameatx_np(-100, ...)` / `renameat2(-100, ...)` 调用；`_publish` 的 package/catalog effect 仍以 `os.path.join(self._package_root, ...)` / `self._catalog_root` 绝对路径调用；`_cleanup_stage` 仅对 `shards` 目录调用 `os.rmdir` 并忽略失败；`_hit` 捕获 effect 内 `OSError` 并转为 `_ReaderStop(_UNAVAILABLE)`；`_open_at` 捕获 `OSError` 后统一 `_fail(_UNAVAILABLE)`。以上与 ADR-0056 背景描述一致。

## 3. 逐项核对

### 3.1 审查目标 1：N2/N3 覆盖与越界边界

- **N2 覆盖**：ADR §1 H-A 将 `_publish_no_replace(parent_fd, source_name, target_name, *, directory=False)` 改为以已打开父目录 fd 为源/目标 dirfd，不再传 `AT_FDCWD`/绝对路径；H-B 在 `_root_ok()` 后、`_publish_gate` 前复核父目录 fd 身份并从保存根 fd 重新安全定位；H02–H05 覆盖根路径替换、package/catalog 父目录替换与移除。覆盖方向正确。
- **N3 覆盖**：H-C 将 ledger 建立后、package 生效前的 `_ReaderStop`/`OSError`/`ValueError`/`TypeError` 归为 `not_committed`/`retryable=True`/`rejected`，package 生效后归为 `unknown`；同时修复 `_ensure_parent`/`_published_exists` 等建 ledger 后、内层 try 前异常导致 ledger 卡 `pending` 的问题；H08–H11 覆盖 package/catalog 暂存原始异常与 `_ensure_parent` 异常。方向正确，但 N3 原文还提到 `AssertionError`/任意 `Exception` 的防御纵深，ADR 未覆盖且仍宣称关闭 N3（见 R3）。
- **清理残留覆盖**：H-C 将 `finally` 清理改为父目录 fd + 相对名，完整回收 `.stage-*` 及嵌套 `shards/` 与文件；H06/H07 覆盖清理结果。方向正确，但部分初始化/关闭隔离与遍历细节仍需明确（见 N5）。
- **不越界**：ADR §1 明确不修改公开 API、`__all__`、decision 字段、8 个 wire code、状态表、预算、`2C+M+S`、trace 字段、reader、`ADR-0039` 公开 API、私有 row core、门持有语义及既有 66 项测试字节。规格未要求新增状态或错误码；H-C 的失败分类是对 ADR-0055 §3 的回归对齐，不是新状态表。未发现越界修改公开语义。

### 3.2 审查目标 2：父目录身份复核自洽性

- **身份元组**：只比较 `(st_dev, st_ino, st_mode)` 而不比较 `nlink`/`mtime`/`ctime` 的理由充分：package 父目录下创建 `.stage-*` 子目录会改变 `nlink`，写入文件/创建子目录会改变 `mtime`/`ctime`；`st_mode` 含类型与权限位，可发现类型替换或权限变化。应以打开父目录 fd 后的 `fstat` 记录身份，而非按路径 `stat`（建议在 ADR 中明确）。
- **重新定位**：要求经已保存根 fd 逐级 `O_NOFOLLOW` 安全打开同名父目录并比较身份，能发现父目录被改名/替换/移除/改为 symlink 或非目录；与 ADR-0038 §3.2 的固定根句柄相对定位一致。
- **失败映射与首错次序**：ADR §2.1 规定生效点次序为 `_root_ok()` → 父目录身份复核 → `_publish_gate(ledger)` → no-replace 原语，三者失败均映射 `SYNTHETIC_SNAPSHOT_CHANGED`。父目录复核与 `_publish_gate` 失败在对外 code 上均为 SNAPSHOT，放在 `_publish_gate` 之前不改变可观察首错 code；与 ADR-0055 §2/§3 的“双生效门”次序相容。
- **关键衔接问题**：当前 `_hit` 在 effect 内捕获 `OSError` 后转为 `_ReaderStop(_UNAVAILABLE)`；`_open_at` 捕获 `OSError` 后也统一 `_fail(_UNAVAILABLE)`（即使 `initial=False` 的 `_ReaderStop` 分支为 SNAPSHOT，`except OSError` 仍为 UNAVAILABLE）。若实现直接复用 `_open_at` 或在 effect 内让原始 `OSError` 逸出，H03/H04/H05 期望的 `SNAPSHOT_CHANGED` 会变成 `SOURCE_UNAVAILABLE`。ADR H-B 虽写了结果要求，但未说明必须由专用 helper 显式 `_fail(_SNAPSHOT)` 并处理 `_hit` 转换；这是需修订的精确性缺口（见 R1）。

### 3.3 审查目标 3：根路径替换语义

- 实质结论：runtime 以工厂保存的两个根 fd 为事实根；H02 将根路径改名并在原路径建空目录后，publish 仍经保存根 fd/父目录 fd 写入原根，原路径替换目录零写入，同一 runtime `read` 仍经根 fd 返回蓝图行。这与 reader 现有 fd 定位模型（`_root_ok` 对根 fd 做 `fstat`，`_open_at` 从根 fd 逐级定位）一致。
- 措辞张力：ADR-0040 §1 字面有“根被替换后 disabled，不自动重建”；ADR-0056 §2.4 一方面说根路径替换后仍可发布，一方面宣称“不改变‘根被替换后 disabled，不自动重建’的上游合同”。若把“根被替换”理解为原路径指向新目录，则与 H02 的“仍 published”表面冲突。应明确区分“根 fd 身份/可用性失效仍 disabled 且不在原路径重建”与“仅原路径字符串被改名/替换，不构成根身份替换”；“替换目录保持零条目”也应改为“runtime 不写入替换目录，保持其测试创建时状态”。属措辞澄清（见 N1），不构成行为阻断。

### 3.4 审查目标 4：故障窗口分类与 `_hit` 现状

- 以 ledger `package_visible` 为唯一分界与 ADR-0055 §3“package 目录生效后、catalog 生效前故障只能 unknown”一致；`committed` 只读重放失败不修改 phase、`pending` 或重试中 `not_committed` 才进入失败分类，与既有实现结构相容。
- `_ensure_parent`/`_published_exists` 等建 ledger 后、内层 try 前异常纳入分类，可消除 ledger 永久 `pending`；H10 覆盖 `_ensure_parent` 首次调用异常，但未覆盖第二次 `_ensure_parent` 失败与部分初始化 fd 关闭（见 N3/N5）。
- `_hit` 已把 effect 内 `OSError` 转 `_ReaderStop(_UNAVAILABLE)`，因此 H-C 的“原始异常映射 SOURCE_UNAVAILABLE”主要覆盖 `_hit` 外的 `_write_staged`、`os.close(stage_fd)`、`_ensure_parent`、清理/关闭等路径；effect 内 OSError 实际以 `_ReaderStop(_UNAVAILABLE)` 形式到达内层分类，结果同为 UNAVAILABLE。ADR 应显式写明这一现状，避免实现者误以为 effect 内 OSError 仍以原始异常抛出（见 R1）。
- **错误码一致性**：H-C 规定 package 生效后 `_ReaderStop` 保留其 code；H04 期望 `unknown/False/SYNTHETIC_SNAPSHOT_CHANGED`。但 ADR-0040 §6 表明确“publish 期限或适用预算失败……publish 效果可能发生时 `unknown/False/SOURCE_UNAVAILABLE`”，ADR-0055 §2.3 又写“效果未知一律映射 SOURCE_UNAVAILABLE”。当前实现若在 `catalog_before_publish` 经 `advance_time` 触发 `_ReaderStop(_BUDGET)`，会返回 `unknown/False/SYNTHETIC_BUDGET_EXCEEDED`。ADR-0056 需要冻结“保留 code”与上述上游条文的优先级，并补相应测试或收窄表述（见 R2）。

### 3.5 审查目标 5：暂存清理

- 设计覆盖了刚复现的残留缺陷：基于父目录 fd 与相对名，完整回收 `.stage-*` 及嵌套 `shards/` 与文件，且不删除 `package_id` 父目录、不触碰替换路径或根外目录；清理/关闭异常吞掉，不覆盖已作出的 decision。H03/H04 可验证“替换路径零写入、原父目录无 `.stage-*`”，H06/H07 可验证嵌套 `shards/*.jsonl` 回收。
- 需注意的实现漏洞面：①清理遍历若使用 `os.path.join`/`os.path.isdir`/`shutil.rmtree` 或跟随 symlink，可能触碰替换路径/根外目录；应明确用父目录 fd 打开 stage（`O_NOFOLLOW|O_DIRECTORY`），fd 相对遍历，逐项 swallow，自底向上 rmdir，且清理路径不得调用 `_fail`/抛 `_ReaderStop`；②第二次 `_ensure_parent` 失败时 `catalog_parent` 已打开而 `package_parent` 未打开，需明确部分初始化 fd 所有权、避免未绑定变量/重复关闭，并让每个清理/关闭步骤独立 try/except，避免一个失败跳过其余 close；③新增的建 ledger 后失败分类应同步 `_ledger_counters(ledger, state)`，避免重试预算账本漏记；④H06 未断言 `package_id` 父目录仍存在，无法直接守卫“不删除父目录本身”。这些属精度与覆盖缺口（见 N3/N5），未发现规格本身要求清理失败改变决策。

### 3.6 审查目标 6：测试计划 H01–H12

- **覆盖**：H01 静态守卫、H02 根路径替换、H03–H05 父目录替换/移除、H06–H07 暂存清理、H08–H11 原始异常窗口与 `_ensure_parent`、H12 回归/脱敏，覆盖 N2/N3/清理三项。oracle 来源为冻结蓝图字节/手算清单/ADR 状态表，不从被测 decision、目录状态或 reader 输出反推；H08–H10 通过 patch 私有方法注入故障，但期望元组独立给定。
- **期望元组核对**：H03 `rejected/False/SNAPSHOT_CHANGED` + recover `not_committed/False/SOURCE_UNAVAILABLE/can_retry_original=True`；H04 `unknown/False/SNAPSHOT_CHANGED` + recover `unknown/False/SOURCE_UNAVAILABLE`；H05 同 H03 且再次 publish 重建父目录成功；H08 `unknown/False/SOURCE_UNAVAILABLE`（不得 rejected）+ recover unknown；H09 `rejected/False/SOURCE_UNAVAILABLE` + recover `not_committed` 可重试 + 撤销 patch 后成功；H10 `rejected/False/SOURCE_UNAVAILABLE` + recover not_committed 可重试 + 再次成功。以上均与 ADR-0055 §3/§4 状态表一致。
- **H01 静态守卫**：冻结 `_publish_no_replace` 形参名与 `-100` 禁止方向正确，但“AST/文本”措辞不精确，文本子串匹配易受注释/格式/变量别名影响且不足以证明 `_publish_no_replace` 调用未传绝对路径；建议用 AST 检查所有 renameatx_np/renameat2 调用及 `_publish_no_replace` 调用实参（fd + 单组件名），并检查 `_publish` 不再用 `_package_root`/`_catalog_root` 做发布/清理路径。H08–H10 patch 的私有方法 `_write_staged`/`_ensure_parent` 未在 ADR/H01 中冻结为测试接缝，若实现改签名/返回形状可能使 Red 变成装配错误（见 N2）。
- **遗漏/缺口**：H11 标题含 `TypeError` 但正文仅 `ValueError`，且未指定注入接缝与完整 recover 元组（见 R4）；H12 对 H08 要求 trace 事件含 `error_code`，但 H08 注入的 `_write_staged` 原始 OSError 在 `_hit` 外抛出，冻结 trace 不产生带非空 `error_code` 的事件（见 R5）；H03/H04 仅覆盖身份不同/新建空目录，未覆盖父目录被替换为 symlink/普通文件（ADR H-B 明列），H10 未覆盖第二次 `_ensure_parent` 失败，H02 未断言 recover，H07 未断言 recover；建议补充（见 N3）。
- **回归项**：既有 66 项（publish 28 + reader 24 + skeleton 14）已在 §1/H12 明确原字节保持；P10 以 `mock.patch.object(..., side_effect=OSError)` patch `_publish_no_replace`，不校验实参，与新签名兼容，包含在 66 项内（建议 H12 显式点名）；v16 successor 维护已在 ADR §2.8/计划 §3.4 明确；Docker 无缓存重建已在计划 §3.3 明确，覆盖 R3 教训；但计划未明确 Green 各门禁证据/metadata 的保存要求及 v16 在 `.dockerignore`/`test_docker_contract` 白名单的同步（见 N4）。

### 3.7 审查目标 7：发现汇总

未发现阻断（B=0）；发现 5 项需修订（R1–R5）与 6 项观察（N1–N6），详见第 4 节。

## 4. 发现表（ID / 级别 / 问题 / 处置建议）

| ID | 级别 | 问题 | 处置建议 |
| --- | --- | --- | --- |
| R1 | 需修订 | **父目录复核失败映射与 `_hit`/`_open_at` 现状未明确衔接**：`_hit` 把 effect 内 `OSError` 转为 `_ReaderStop(_UNAVAILABLE)`；`_open_at` 把 `OSError` 统一映射 `_fail(_UNAVAILABLE)`。H-B 要求重定位失败/非目录/symlink/身份不同一律 `SNAPSHOT_CHANGED`，若实现复用 `_open_at` 或让 OSError 逸出，H03/H04/H05 会得到 `SOURCE_UNAVAILABLE` 而非 `SNAPSHOT_CHANGED`；H-C 也未说明 effect 内 OSError 已由 `_hit` 转换。 | 在 ADR H-B/§2.3 明确：父目录身份复核必须使用专用安全定位 helper（基于保存根 fd，`O_NOFOLLOW`，关闭临时 fd），捕获所有 open/fstat `OSError` 后显式 `_fail(_SNAPSHOT)`，不得依赖 `_open_at(initial=True)` 的 UNAVAILABLE 映射；在 H-C 注明 `_hit` 已将 effect 内 OSError 转为 `_ReaderStop(_UNAVAILABLE)`，原始异常分类适用于 `_hit` 外路径（`_write_staged`、`os.close(stage_fd)`、`_ensure_parent`、清理/关闭等）。 |
| R2 | 需修订 | **故障窗口错误码与上游条文未冻结优先级**：H-C 规定 package 生效后 `_ReaderStop` 保留 code，H04 期望 `unknown/False/SNAPSHOT_CHANGED`；但 ADR-0040 §6 表规定 publish 预算/期限失败且效果可能发生时 `unknown/False/SOURCE_UNAVAILABLE`，ADR-0055 §2.3 又写“效果未知一律映射 SOURCE_UNAVAILABLE”。当前实现在 package 生效后遇到 `_ReaderStop(_BUDGET)`（如 `catalog_before_publish` `advance_time`）会返回 `unknown/False/BUDGET_EXCEEDED`。 | 在 ADR-0056 §2/§3 明确 package_visible=true 时各类 code 的优先级：raw OSError/ValueError/TypeError→UNAVAILABLE；快照/资格变化→unknown/SNAPSHOT_CHANGED；`_BUDGET` 是保留 BUDGET_EXCEEDED 还是按 ADR-0040 §6 映射 SOURCE_UNAVAILABLE 必须二选一并冻结，相应补充 H 用例（如 `catalog_before_publish` `advance_time`）；同时说明 ADR-0055 §2.3“效果未知一律 SOURCE_UNAVAILABLE”与保留具体 code 的关系。 |
| R3 | 需修订 | **N3 关闭范围表述偏大**：ADR 头部声称关闭 N3，但 H-C 只覆盖 `_ReaderStop`/`OSError`/`ValueError`/`TypeError`，未覆盖 N3 原文提到的 `AssertionError`/任意 `Exception` 防御纵深；package 生效后若出现这类异常会逸出 `_publish`（不返回 decision，ledger 可能停在 pending/unknown）。 | 二选一并写入 ADR：①将 `except Exception`（在 `_ReaderStop` 之后，不捕获 `BaseException`/`SystemExit`/`KeyboardInterrupt`）按 `package_visible` 分类为 rejected/unknown + SOURCE_UNAVAILABLE，并补故障注入用例；②明确将任意 `Exception`/`AssertionError` 排除出本切片，删除“关闭 N3”的绝对表述，保留为独立观察，避免夸大。 |
| R4 | 需修订 | **H11 覆盖与 oracle 不完整**：标题写 `ValueError`/`TypeError`，正文只注入 `ValueError`，无 `TypeError` 用例；未指定注入接缝（H08/H09 明确 patch `_write_staged` 按 role，H11 未说明）；package 路径仅写“recover_original 可重试”，未给出完整 `(state, passed, error_code, can_retry_original)` 元组及 package revision/catalog 文件断言。 | 明确 H11 的注入方式（如 patch `SyntheticRuntime._write_staged` 按 role 注入，或 patch 更低层 `os.write`/`os.open`）；补齐 `TypeError` 在 catalog 暂存（期望 `unknown/False/SOURCE_UNAVAILABLE`）与 package 暂存（期望 `rejected/False/SOURCE_UNAVAILABLE`）两个用例，或收窄标题并说明 TypeError 由其他用例覆盖；package 路径明确 recover 为 `not_committed/False/SOURCE_UNAVAILABLE/can_retry_original=True`，catalog 路径明确 package revision 存在、最终 catalog 不存在、无 `.stage-*` 残留。 |
| R5 | 需修订 | **H12 对 H08 trace `error_code` 的断言与冻结 trace 结构不一致/有歧义**：H08 在 `_write_staged`（`_hit` 之外）注入原始 `OSError`，当前/拟议冻结 trace 不会产生带非空 `error_code` 的事件；若 H12 要求 H08 出现非空 `error_code`，在“不改变 trace 字段/stage”约束下不可满足；若仅要求事件字典含 `error_code` 键，则措辞应明确。 | 修订 H12：所有 trace 事件断言含 `error_code` 键且序列化后不含路径、正文、digest、异常 repr；H03/H04 额外断言对应 `package_before_publish`/`catalog_before_publish` 事件 `error_code == SYNTHETIC_SNAPSHOT_CHANGED`；H08 不要求非空 `error_code` 事件，除非 ADR 明确新增原始异常 trace 事件（不推荐，会改变 trace 事件集合）。 |
| N1 | 观察 | **根路径替换措辞与 ADR-0040 §1 可误读**：实质与 reader fd 模型一致，但“不改变‘根被替换后 disabled，不自动重建’的上游合同”在字面上易与 H02“根路径被替换后仍 published”冲突；“替换目录保持零条目”也应表述为“runtime 不写入替换目录，保持测试创建时状态”。 | 在 ADR §2.4 增补一句：ADR-0040 §1 的“根被替换后 disabled”指保存的根 fd 身份/可用性失效时 disabled 且不在原路径自动重建；仅原路径字符串被重命名/替换不构成根身份替换，runtime 继续以保存根 fd 为事实根，不探测原路径。 |
| N2 | 观察 | **H01 静态守卫实现耦合且覆盖不足；H08–H10 私有 patch 接缝未冻结**：文本子串匹配 `os.path.join(self._package_root` 易受格式/注释/别名影响，且未直接断言 `_publish_no_replace` 实参无绝对路径；H08/H09 patch `_write_staged`、H10 patch `_ensure_parent`，若实现调整私有签名/返回形状（如 `_ensure_parent` 返回 `(fd, identity)`），Red 可能变成装配错误。 | H01 改为 AST 检查：renameatx_np/renameat2 调用不含 `-100`/`AT_FDCWD`；`_publish_no_replace` 调用实参为父目录 fd + 单组件相对名；`_publish` 发布/清理路径不使用 `_package_root`/`_catalog_root` 拼接；H08–H10 在计划中明确所依赖私有方法签名（或改为 patch `os` 层）以避免装配错误。 |
| N3 | 观察 | **测试覆盖缺口**：H03/H04 只覆盖父目录身份不同（改名+新建空目录），H05 覆盖缺失，未覆盖 ADR H-B 明列的父目录被替换为 symlink/普通文件；H10 只覆盖首次 `_ensure_parent` 失败，未覆盖第二次失败（`catalog_parent` 已打开）及 fd 关闭；H06 未断言 `package_id` 父目录仍保留；H02 未断言 recover，H07 未断言 recover。 | 增加 H03/H04 变体（父目录替换为 symlink/普通文件，期望 SNAPSHOT_CHANGED、替换对象零写入）；H10 增加第二次 `_ensure_parent` 失败子例并验证无 fd 泄漏；H06 断言父目录存在且仅 `.stage-*`/嵌套内容被清理；H02/H07 可补 recover 断言（H02 committed_same，H07 unknown）。 |
| N4 | 观察 | **Green 证据/metadata 与 v16 白名单细节**：计划 §3.1 明确 Red 记录命令/UTC/退出码/输出/哈希，但 §3.2–§3.3 对 Green 目标/全量/M0/diff/Docker 无同样明确的证据与 metadata 保存要求；v16 successor 未点名 `.dockerignore` 与 `tests/spec/test_docker_contract.py` 白名单同步；P10 兼容性未显式点名（虽包含于 66 项）。 | 在计划 §3 增补每项 Green 门禁（新文件+66 项、全量 unit、全量 spec、M0、diff-check、无缓存重建 Docker）保存命令、UTC、退出码、完整输出、文件哈希与 metadata 的要求；明确 v16 同步 `.dockerignore` 与 Docker contract 白名单；H12 显式写明 P10 的 `mock.patch.object(..., side_effect=OSError)` 与新签名兼容且原字节保留。 |
| N5 | 观察 | **清理与部分初始化实现精度**：ADR §2.6 已要求 fd 清理和吞异常，但未明确清理遍历必须 `O_NOFOLLOW` 且 fd 相对、逐项独立 swallow、不得调用 `_fail`/抛 `_ReaderStop`；未明确第二次 `_ensure_parent` 失败时仅关闭已打开 `catalog_parent`、每个 close 独立 try/except；新增建 ledger 后失败路径是否同步 `_ledger_counters`。 | 在 ADR §2.6/H-C 增补：清理使用父目录 fd 打开 stage（`O_NOFOLLOW|O_DIRECTORY`），递归/自底向上删除嵌套 shards 与文件，逐项捕获异常，不 follow symlink、不拼接绝对路径、不调用 `_fail`；部分初始化只关闭已打开 fd 且每个 close 独立捕获；所有失败分类路径同步 `_ledger_counters(ledger, state)`。 |
| N6 | 观察 | **`not_committed` 只读核对失败语义可能偏宽**：ADR §2.5 称“`committed`/`not_committed` 的既有只读重放路径不因核对失败被改写为 `unknown`”，但 ADR-0055 §4 要求 `not_committed` 必须在门内证明无最终包/catalog/orphan，否则 unknown；当前 `_published_exists` 捕获所有 `_ReaderStop`（包括 symlink/IO 错误）并当作“不存在”，若父目录被替换为 symlink，recover 可能返回 not_committed 而非 unknown。 | 明确 `_published_exists`/recover 对“确定不存在（ENOENT）”与“无法安全核对/IO 错误（symlink、非目录、权限等）”的区分；至少在本切片文字中说明该边界是否保持现状，并在补测 symlink 父目录替换时同步冻结 recover 期望。 |

## 5. 修订后结论

- **阻断项：B=0**。ADR-0056 与测试计划准确识别并覆盖 N2（生效点 fd 绑定 + 父目录身份复核）、N3（package 生效后错误映射与 ledger 卡 pending）及同源暂存清理残留；未要求修改公开 API、状态表、8 个 wire code、预算、trace、reader 或门持有语义；H02–H11 期望元组与 ADR-0055 §3/§4 状态表一致（H03/H05 recover not_committed 可重试、H04 recover unknown、H08 unknown vs H09 rejected 均一致）；既有 66 项、v16 successor 与 Docker 无缓存重建均已纳入。
- **需修订项：R=5**（R1–R5），均为规格/测试计划的精确性与覆盖修订，不改变本切片的技术方向，但应在冻结 ADR/测试计划并进入真实 Red 前落实：父目录复核失败必须显式映射 SNAPSHOT 并避开 `_hit`/`_open_at` 的 UNAVAILABLE 转换（R1）；冻结 package 生效后各错误码与 ADR-0040 §6/ADR-0055 §2.3 的优先级（R2）；收窄或补齐 N3 的异常类型关闭范围（R3）；补齐 H11 的 TypeError 与注入接缝/元组（R4）；修正 H12 对 H08 trace `error_code` 的断言（R5）。
- **观察项：N=6**（N1–N6），不阻断，但建议随修订一并处理，尤其是根路径替换措辞澄清、H01 AST 守卫、symlink/非目录父目录与第二次 `_ensure_parent` 失败覆盖、Green 证据/v16 白名单及清理精度。
- **结论：无阻断（B=0），限定技术规格 Ready。** 该 Ready 以主代理在冻结前落实 R1–R5 的文字/覆盖修订为前提，且仅指本地 synthetic runtime 的限定技术规格；不代表实现 Ready，也不代表业务批准、完整 42 条 AC/trace 通过、真实来源/服务事务/跨进程互斥/断电持久/商家 UAT 或生产验收；这些仍为 planned/not_run。

## 6. 修订后 ADR 与测试计划 SHA-256

本审查初稿时未修改 ADR-0056 与测试计划，初稿实测哈希为：

- ADR-0056 初稿 SHA-256：`e56b91b4977ad9f6c4516365134de3fcf7ad93e647ced454b9c19cb6c21a31da`
- 测试计划初稿 SHA-256：`df75519af1e23f69bff9b71ac7fe86e23eb3372584c0ea31ee0e72c37bf0d9e1`

主代理随后按 R1–R5 与 N1–N6 修订并冻结，最终哈希（由主代理重新计算并登记）：

- ADR-0056 最终 SHA-256：`796fcf790c779b6bf7fe51271cafb846b10da4ee42a6af052f3f442a6f9ab882`
- 测试计划最终 SHA-256：`f3ef33e20dee85cf93171a3d246716021e07613d8cd66cb92fad2079c2161dfb`

## 7. 主代理修订落实记录（2026-12-19）

主代理已逐项落实审查意见，未改变审查结论方向：

| ID | 处置 |
| --- | --- |
| R1 | ADR §1 H-B 与 §2.3 明确专用 helper `_parent_ok`：捕获自身 `fstat`/定位的全部 `OSError` 与 `_ReaderStop` 后显式 `_fail(SYNTHETIC_SNAPSHOT_CHANGED)`，不得依赖 `_open_at(initial=True)` 的 UNAVAILABLE 映射，临时 fd 必须关闭；§2.3 同时注明 `_hit` 已把 effect 内 OSError 转为 `_ReaderStop(_UNAVAILABLE)`，原始异常分类适用于 `_hit` 外路径。 |
| R2 | ADR §2.5 新增完整 error_code 优先级表：package 生效前 `_ReaderStop(code)` → `rejected/code`、原始异常 → `rejected/UNAVAILABLE`；package 生效后 `_SNAPSHOT` → `unknown/SNAPSHOT_CHANGED`，`_BUDGET`/`_REGISTRATION`/其余与原始异常 → `unknown/SOURCE_UNAVAILABLE`；并说明与 ADR-0040 §6、ADR-0055 §2.3 的关系。测试计划新增 H13 覆盖生效前后预算失败码。 |
| R3 | ADR §2.5 明确内层与外层按 `except _ReaderStop` 后 `except Exception` 分类（不捕获 `BaseException`），关闭 N3 的 `AssertionError`/任意 `Exception` 防御面；H10/H11 增加 `AssertionError` 子例。 |
| R4 | H11 补齐 `ValueError`/`TypeError`/`OSError`/`AssertionError` 子例、明确 patch `_write_staged` 按 `role` 注入、补齐 package 路径 recover 元组（`not_committed/False/UNAVAILABLE/can_retry_original=True`）与无 `.stage-*` 残留断言；catalog 路径补齐 package revision/最终 catalog/残留断言。 |
| R5 | H14 修订 trace 断言：所有事件含 `error_code` 键且序列化无路径/正文/digest；H03/H04/H06/H07 断言对应生效点事件 `error_code == SYNTHETIC_SNAPSHOT_CHANGED`；H10/H11 不要求 `_write_staged` 注入产生非空 `error_code` 事件。 |
| N1 | ADR §2.4 澄清：ADR-0040 §1 的“根被替换后 disabled”指保存根 fd 身份/可用性失效；仅原路径字符串被改名/替换不构成根身份替换，runtime 不探测也不写入替换目录。 |
| N2 | H01 改为 AST 守卫（无 `-100` 常量、rename 调用不用 `AT_FDCWD`、`_publish` 不引用 `_package_root`/`_catalog_root`）；计划 §1 冻结 `_write_staged`/`_ensure_parent` 私有注入签名与包装器不依赖返回值形状。 |
| N3 | 新增 H04（package 父目录替换为 symlink/普通文件）、H07（catalog 父目录替换为 symlink）、H12 第二次 `_ensure_parent` 失败子例；H08 断言 `package_id` 父目录仍存在；H02 补 `recover_original` committed_same、H09 补 recover unknown。 |
| N4 | 计划 §3 逐项明确 Green 证据/UTC/退出码/输出/哈希/metadata 保存要求、v16 同步 `.dockerignore` 与 `test_docker_contract` 白名单、四个内联 `PROTECTED_INPUTS` spec 同步；H14 显式点名 P10 兼容与 66 项原字节。 |
| N5 | ADR §2.6 明确清理遍历使用 `O_RDONLY|O_DIRECTORY|O_NOFOLLOW` 打开 stage、fd 相对自底向上删除、逐项独立 swallow、不拼接绝对路径/不跟随 symlink/不调用 `_fail`；部分初始化只关闭已打开 `catalog_parent` 且每个 close 独立捕获；§2.5 明确失败分类同步 `_ledger_counters`。 |
| N6 | 新增 ADR §1 H-D 与 §3 合同：`_exists_at` 仅对逐级 `O_NOFOLLOW` 的 `ENOENT` 判不存在，symlink/非目录/IO 错误等无法核对一律 `SOURCE_UNAVAILABLE`；`recover_original` 负证明无法核对时返回 `unknown/False/SOURCE_UNAVAILABLE`、`can_retry_original=False`，不得给出 `not_committed`；H04/H07 同步冻结该期望。 |

修订后结论不变：**无阻断（B=0），限定技术规格 Ready**；R1–R5 与 N1–N6 均已落实。该 Ready 仍仅指本地 synthetic runtime 的限定技术规格，不代表实现 Ready、业务批准、完整 42 条 AC/trace、真实来源/事务、跨进程互斥、断电持久、商家 UAT 或生产验收。
