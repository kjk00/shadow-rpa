# S3.25 后继 reader 最小切片实现复核报告（2026-12-18）

范围：ADR-0054 / 测试计划 `s3-synthetic-reader-minimal-v1` 的局部技术复核。复核按独立检查清单执行，覆盖行为测试、源码、受保护输入继承、构建门禁和证据一致性；本报告不等同外部人员签署，也不把局部技术 Green 升级为业务批准。

## 1. 复核结论

- reader 最小切片的骨架层与完整单次 read 层均已实现并通过目标测试 38/38。
- 全量 unit 1069/1069、spec 764/764、M0 `ok=372 warnings=1 failures=0`、`git diff --check` 与 Docker checks `ok=207 warnings=1 failures=0` 均通过。
- 受保护输入从 v10 → v11（skeleton 源码登记）→ v12（完整 reader 源码登记）→ v13（复核修订源码登记）按 successor 模式维护，历史清单字节保留。
- publish/recover 仍固定 disabled：`publish=rejected/False/SYNTHETIC_SOURCE_UNAVAILABLE`，`recover_original=unknown/False/SYNTHETIC_SOURCE_UNAVAILABLE`，`can_retry_original=False`。
- RT-23–RT-28、真实来源/服务事务、完整业务 AC/trace、商家 UAT 与生产验收仍为 planned/not_run。trace 不变：3 项 M0 passed，39 项业务 planned/not_run。

结论：**局部技术实现完成并可进入状态同步；实现 Ready 仅限本 ADR 最小切片，不代表完整业务验收。**

## 2. 复核发现与关闭

### R1（已关闭）：末次包身份核验不完整

初版在末次快照阶段只重读了 catalog，并重新打开 package/shards 目录，但没有把目录 `device/inode/mode/size/mtime_ns/ctime_ns/nlink` 与初读身份逐项比较，可能在目录被替换但 catalog 未变时漏报。

修复：末次阶段比较 package 与 shards 目录的 `_identity()`，保持 `SYNTHETIC_SNAPSHOT_CHANGED` 固定错误码。对应源码身份更新到 v13。

### R2（已关闭）：`row_token` trace 的 payload 计数不是逐行累计

初版在所有行解码完成后才把 `_RowLedger` 的 nodes/text 写入 state，导致中间 `row_token` 事件的 counters 仍显示 0。

修复：每行 `copy_row()` 成功后立即更新 `payload_nodes` 与 `payload_text_codepoints`，再记录 `row_token` 事件，保证 trace 中累计计数在事件发生点已生效。对应源码身份更新到 v13。

### N1（已关闭）：D15 的全局 `json.loads` 补丁与 mock broker 冲突

`tests/unit/test_cli_result_boundary.py::test_d15` 原补丁作用于全局 `json.loads`；本机 `unittest.mock` broker 也调用该接口，导致补丁计数提前消耗，CLI 没有收到预期的 `RecursionError`。D13/D14 的真实深递归输入仍通过，ADR-0053 合同未被削弱。

修复：D15 改为补丁 `cli._load_json`，在配置/来源两个入口分别注入 `RecursionError`，仍验证“首错分类 + 零 boundary start”。该测试文件不在受保护输入清单内。

### N2（已关闭）：v11/v12 清单的累积维护

骨架层完成后新增 v11；完整 reader 完成后新增 v12；复核修订完成后新增 v13。每个版本保留前序清单原字节、只更新必要源码/守卫身份，并有对应维护证据文本。

### B（无未关闭阻断）

未发现仍未关闭的阻断问题。以下为明确保留的范围边界，不作为缺陷：

- 未实现 publish/reuse/conflict/operation ledger、recover 三态与 retry_original（RT-23–RT-28）。
- 未接真实浏览器、真实来源、MySQL 事务、认证/租户上下文或业务 UAT。
- 目录项枚举使用 `os.scandir(fd)` 逐项推进；不宣称抵抗同用户内核级元数据保持攻击。
- 时间检查为步骤前后检查，不宣称硬实时抢占。

## 3. 证据索引

- Red：`docs/test-reports/evidence/s3-synthetic-reader-minimal-reader-red-2026-12-18.txt`
- Green（目标）：`docs/test-reports/evidence/s3-synthetic-reader-minimal-reader-green-2026-12-18.txt`
- Green（unit）：`docs/test-reports/evidence/s3-synthetic-reader-minimal-full-unit-green-2026-12-18.txt`
- Green（spec）：`docs/test-reports/evidence/s3-synthetic-reader-minimal-full-spec-green-2026-12-18.txt`
- M0：`docs/test-reports/evidence/s3-synthetic-reader-minimal-m0-green-2026-12-18.txt`
- Docker：`docs/test-reports/evidence/s3-synthetic-reader-minimal-docker-checks-2026-12-18.txt`
- 清单维护：v11/v12/v13 successor manifests + `s3-synthetic-reader-minimal-*-inventory-maintenance-2026-12-18.txt`

## 4. 范围声明

本复核只证明合成 reader 最小切片的局部行为与回归。它不证明完整 `AC-DATA-002-01`、`AC-CLI-001-01`、`AC-ADP-001-01`，不证明 M1 完成，不证明真实平台授权或生产验收，也不改变 trace 中业务项的 planned/not_run 状态。
