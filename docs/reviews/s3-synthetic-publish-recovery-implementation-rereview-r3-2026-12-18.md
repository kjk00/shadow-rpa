# S3.25 后继 synthetic publish/recover 第二轮独立复核 R3 补充报告（2026-12-18）

## 1. 角色与边界

- 本报告由**上一轮独立复核角色（复审）**出具，仅做只读审查；除新建本补充报告外，未修改任何源码、测试、证据、元数据或状态文档。
- 审查对象：上一轮报告 `docs/reviews/s3-synthetic-publish-recovery-implementation-rereview-2026-12-18.md` 提出的 R3（Docker checks 证据为陈旧镜像）与 N4（P07 修正缺少文字说明）的关闭情况。
- 边界声明：本结论只针对本地 synthetic runtime 的局部技术实现与门禁证据，不代表业务批准，不代表完整 42 条 AC/trace 通过，不代表真实来源、服务事务、商家 UAT 或生产验收。

## 2. 核实输入与哈希

本角色对磁盘文件重新计算 SHA-256，与题述给定值逐项一致：

| 输入 | 实测 SHA-256 | 结论 |
| --- | --- | --- |
| 上一轮复核报告 `s3-synthetic-publish-recovery-implementation-rereview-2026-12-18.md` | `a0c43a9f953a4aac29472da188b862b0ad8c2711b50745d4d32f778546ce5dad` | 一致 |
| 新 Docker checks 证据 `…-review-fix-docker-checks-2026-12-18.txt` | `f509264b7c117cdc574b6bf8b803b4e9b3cdb4b36e8eb81de5cc027f63ce4e1b` | 一致 |
| 新 Docker metadata `…-review-fix-docker-checks-2026-12-18.metadata.json` | `b82397d1a728981cc5bcc5dd7d4dc7809d79e5ce95557be366c55b106c7f7157` | 一致 |
| 更新后的 Red metadata `…-review-fix-red-2026-12-18.metadata.json` | `86c3682c196ddaacff77c6860b8587898b297965bc396e753ff7bc5e60e2c6cc` | 一致 |

另核对：新 Docker metadata 的 `key_sha256` 与当前磁盘的 ADR/计划/源码（`cb28c948…`）/测试（`5636bd…`）/蓝图/v15 清单逐项一致；`evidence_sha256` 与 txt 实测哈希一致；更新后的 Red metadata 的 `key_sha256` 亦全部一致，`evidence_sha256`（`700783a6…`）与 Red 输出一致。

## 3. 逐项核实

1. **Docker 命令、退出码与 UTC**：新证据头部 `COMMAND=docker compose build --no-cache checks && docker compose run --rm checks`，`UTC_START=2026-12-18T04:49:30.867321+00:00`，`UTC_END=2026-12-18T04:49:39.348299+00:00`，`EXIT=0`；与 metadata 的 `command`、`exit=0` 一致。证据 txt 未逐行保留 build 日志，但命令头、镜像重建时间戳与镜像 inspect 结果互相印证。
2. **容器内结果**：输出显示 `Ran 1097 tests ... OK`、`Ran 764 tests ... OK`、`SUMMARY ok=215 warnings=1 failures=0`，`EXIT=0`；输出中出现 v15 清单（`s3-synthetic-row-shared-budget-successor-protected-inputs-v15-2026-12-18.json` 与 `…handoff…v15…` 各 1 次，共 2 次，且同时出现 v14 历史清单）。与 metadata `result`（`SUMMARY ok=215 warnings=1 failures=0; unit 1097 OK; spec 764 OK; v15 manifest referenced`）一致。
3. **本地镜像**：`docker image inspect shadow-rpa-checks:latest` 返回 ID `sha256:0fd458ad9f7153b11004f16fd6a5923e64540875b5184321e49f79cbfacff3e3`、创建时间 `2026-12-18T04:49:29.465156338Z`（本地 12:49:29 +0800），晚于源码（12:24:47）、冻结测试（12:41:00）、`.dockerignore`/v15 清单（12:42:02/12:42:08），且早于本次 run 开始（04:49:30.867Z）；ID 与时间均与题述预期一致，确认已无缓存重建并用于本次运行。
4. **metadata 一致性**：Docker metadata 的 `evidence_sha256` 与实际 txt 哈希一致，`command`、`exit`、`result` 与输出一致，`key_sha256` 全部匹配磁盘。
5. **N4 的 P07 说明**：更新后的 Red metadata 已新增 `p07_note`，完整说明：旧 Red（测试哈希 `fa93f96b…`）P07 因 `max_read_ms=0` 使工厂先拒绝而在 fixture 装配失败；P07 重写为 `advance_time` probe + `max_read_ms=1` 使 deadline 在 publish 内被检验；最终冻结测试（`5636bd…`）在禁用变体上重跑得 28 tests、27 failures、0 errors。N4 已关闭。
6. **残留观察**：N2（父目录/根路径身份复核未覆盖）与 N3（`_publish` 外层 except 对 `AssertionError`/原始 OSError 的边界）仍维持上一轮的非阻断观察定位，不构成阻断或门禁证据缺口。

## 4. 结论

- **R3 已关闭**：Docker 镜像已无缓存重建（ID `sha256:0fd458ad…`，创建于 `2026-12-18T04:49:29Z`），容器内实际运行当前源码与测试（unit 1097、spec 764），M0 为 `ok=215 warnings=1 failures=0`，输出包含 v15 清单；证据与 metadata 哈希、命令、退出码、UTC 均一致。
- N4 已通过 Red metadata 的 `p07_note` 关闭；N2/N3 仍为非阻断观察。
- 未发现其他未关闭阻断。**R3 已关闭，上一轮 B1/R1/R2 已关闭，局部技术实现与门禁证据完整，可进入状态同步。**
- 本结论**不代表业务批准，不代表完整 42 条 AC/trace 通过，不代表真实来源、服务事务、商家 UAT 或生产验收**；这些仍为 planned/not_run，结论仅限 ADR-0055 最小切片的局部技术实现与门禁证据完整。
