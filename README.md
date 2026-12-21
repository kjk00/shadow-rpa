# 企业电商自动化平台

2026-12-21 状态更新：当前活动里程碑为 M0。M1 本地合成子切片已完成并取得局部 Green 与独立复核，但 M1 的 14 项业务 AC 全部仍为 `planned/not_run`，完整 M1 验收准入条件尚未满足。追踪表共 42 项，其中 3 项 M0 passed、39 项业务验收 `planned/not_run`。详见[M1 完整验收准入缺口报告](docs/test-reports/m1-full-acceptance-entry-gap-2026-12-21.md)与[追踪矩阵](docs/traceability.csv)。以下历史区块保留各自记录时点。

历史基线（2026-12-02，保留）：本仓库已按用户要求启动全新重建。当前仍在 **M0 规范草案基线 v0.1 对齐**；S1.1/S1.2 纯领域规范化、S2.1 本地 DSL 校验与 S3.1 纯状态转换已有局部证据。S3.2 序号计划、S3.3a 事件合同、S3.3b 单事件裁决、S3.3c 全批步骤纯计划及 S3.3d 原始请求接缝已有局部独立证据。2026-12-05，S3.3e 完成 step_id 尾换行合同的实际 Red、限定修复与独立 Green/Review，并补核测试专用日期格式 checker；该次单元744/744、规格351/351，见[执行记录](docs/test-reports/s3-event-envelope-edge-2026-12-05.md)。原 S3.3d 保留检查经精确单字段归一化后仍保护其余合同，首次回归失败与维护记录均保留。2026-12-07，S3.4a 已完成取消命令与观察回执的合同规格、有效 Red、限定 OpenAPI 修订及独立 Green/Review：目标174/174、单元744/744、规格525/525，见[执行记录](docs/test-reports/s3-cancel-observation-2026-12-07.md)。共享账本、服务状态与账号锁联动、可信取消运行行为、检查点及真实事务仍需单独 Ready；S3.4b 已完成共享 FencingToken 尾 LF 格式缺口的旧合同 Red、单字段修复及独立目标29/29、1127次实例检查；全量单元744/744、规格554/554，详见[执行记录](docs/test-reports/s3-fencing-token-2026-12-07.md)。独立审查通过，历史门禁7种越界变异均被拒绝。后续先冻结服务状态/事件矩阵、重试预算和 incident 恢复合同。草案尚未获业务批准。

## 重建状态

- 2026-12-17，CLI 组合根完成一次限定范围的防御性合同修订：按 [ADR-0053](docs/adr/0053-cli-defensive-result-boundaries.md) 与[独立计划](docs/test-plans/cli-result-boundary-v1.md)，D01–D16 独立测试覆盖结果对象精确类型、清理一次/失败优先与配置/源行深 JSON 局部递归分类。原实现独立 Red（14 项断言失败/0 errors），实现后目标 16/16、全量 unit 1031/1031、spec 764/764、Docker checks（Unit 1031 / Spec 764 / M0 `ok=207`）全绿；独立审查 R1/R2 关闭、无阻断，见[测试报告](docs/test-reports/continuation-testing-2026-12-16.md)、[独审](docs/reviews/continuation-quality-2026-12-16.md)与[Docker 记录](docs/test-reports/continuation-docker-2026-12-17.md)。v10 受保护输入 successor 保留历史 v9 原字节；仍不宣称完整 AC/B11/完整 M1/生产验收，trace 保持 3 passed + 39 planned，未创建 commit。
- 2026-12-16，M1 本地合成闭环按 [ADR-0043](docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md) §5 的依赖顺序完成三个子切片并取得独立复核：受控浏览器边界 v1+v2（36+13 行容器行为测试，[复核](docs/reviews/m1-browser-boundary-review-fixes-2026-12-16.md)）、有界订单采集与标准映射（29 项采集测试，[复核 r2](docs/reviews/m1-bounded-order-collection-implementation-2026-12-16-r2.md)）、控制面 MySQL 摄取（20 项集成 + 重启持久性，[复核](docs/reviews/m1-control-plane-order-ingestion-implementation-2026-12-16.md)）；随后子切片 3b 以 [ADR-0052](docs/adr/0052-m1-cli-composition-and-ingestion-entry-contract.md) r2 冻结 CLI 合同，新增 `src/shadow_rpa/cli`，C01–C16 主机 32/32、E01–E16 隔离容器 16/16、Docker checks（Unit 1015 / Spec 764 / M0 `ok=195`）全绿，独立复核原始 B=1/R=2/N=2 处置后为 B=0/R=0/N=1。[实现与 Green 报告](docs/test-reports/m1-cli-composition-implementation-2026-12-16.md)与[就绪报告 §11](docs/test-reports/m1-browser-environment-readiness-2026-12-15.md#11-后续执行m1-无界面-cli-组合根实现与-green2026-12-16)记录证据。仍不宣称完整 AC、B11、完整 M1 或生产验收；未创建 commit。
- 2026-12-15，主代理按 [ADR-0044](docs/adr/0044-m0-trace-migration-and-technical-exit.md) 第5节在[退出整合报告](docs/test-reports/m0-technical-exit-2026-12-13.md)完成本轮限定范围的 M0 工程技术签核：独立审查无剩余阻断，收尾检查与证据见报告末节；M0 技术收口完成并进入 M1 首个切片准备，仓库当前 M0 配置保留，39项业务 AC 仍 planned/not_run，需求草案待业务确认。同日完成 M1 首切片环境就绪探测（[报告](docs/test-reports/m1-browser-environment-readiness-2026-12-15.md)）：Python 3.12.15、Poetry 2.5.1 锁检查与 IPv4/IPv6 loopback 原语通过，但项目 `.venv` 缺 Playwright、无项目合格 Chromium 来源、DNS/连接前拒绝与各通道隔离未验证，结论 blocked/not Ready；并形成浏览器边界精确实现合同 [ADR-0045](docs/adr/0045-m1-browser-boundary-contract.md)（经 r1–r4 独立审查修订、r5 独立复审无阻断后于 2026-12-15 冻结；仅冻结合同文本，不表示 Ready）。同日按 [ADR-0046](docs/adr/0046-m1-browser-dependency-and-sandbox-decision.md) 在可选 `agent` 组固定 `playwright==1.66.0`、安装到项目 `.venv`，并以 `PLAYWRIGHT_BROWSERS_PATH=0` 安装项目本地 Chromium 1259（`Google Chrome for Testing 160.0.8195.19`）；但 Chromium 默认 sandbox 在当前工具沙箱与请求绕过工具沙箱的宿主复核中均被拒绝（`sandbox initialization failed: Operation not permitted`），按决策不得以 `--no-sandbox` 绕过，M1 首切片保持 blocked/not Ready。未写行为测试或实现。随后按 [ADR-0047](docs/adr/0047-m1-browser-isolated-environment.md) 在 Docker Desktop Linux 隔离容器（非 root、`cap_drop ALL`、`no-new-privileges`、只读根、`--network none`、`seccomp=unconfined`）中复核：同一项目锁定 Playwright 1.66.0 + Chromium 1259 以默认 sandbox 成功启动（未用 `--no-sandbox`），全通道网络隔离探针 14 项全通过、DNS 计数 0/禁止 loopback 端口 0；独立复核 0 阻断，环境进入 Ready（仅允许行为测试与 Red 观察）。已按 ADR-0045 §9 编写 B01–B15 行为测试 46 项并观察到缺失目标模块的有效 Red（[证据](docs/test-reports/evidence/m1-browser-boundary-red-2026-12-15.txt)），并以 [ADR-0048](docs/adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md)/[fixture v2](docs/test-fixtures/controlled-browser-v2.json) 补充部分覆盖子项触发页面、观测合同与故障注入接缝；实现尚未开始，M1 首切片未通过，完整业务 AC 仍 3 passed / 39 planned/not_run。

- 2026-12-14，继续 M0 最终整合复核，按 [ADR-0044](docs/adr/0044-m0-trace-migration-and-technical-exit.md) 对齐三行追踪迁移后的当前口径：3项 M0 静态验收为 passed，39项业务验收为 planned/not_run。最终技术签核与实际检查统一见[退出整合报告](docs/test-reports/m0-technical-exit-2026-12-13.md)，当前决策及下一切片准入见[进度入口](docs/project-status-and-estimates-2026-12-13.md)。以下各条保留对应日期的历史范围与结果；草案仍待业务确认，M1 首切片尚未 Ready。

- 2026-12-13，按 [ADR-0043](docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md) 补齐 M0 原计划的追踪、状态一致性和 proposed 目标三个专用规格测试，同步 S3.24/S3.25 进度。独立目标18/18、单元974/974、规格759/759通过，计划测试缺失路径由39降为36；执行与独审结果见[测试报告](docs/test-reports/m0-baseline-acceptance-2026-12-13.md)和[审查](docs/reviews/m0-baseline-acceptance-2026-12-13.md)。本轮保留 trace 和旧保护检查原字节，实际静态证据单列，不补称业务 TDD、不宣布 M0 退出。后续先完成受控追踪迁移及有限 M1 切片 Ready，完整来源读取器与生产门禁仍独立验收。

- 2026-12-12，S3.25按 [ADR-0042](docs/adr/0042-independent-synthetic-fixture-publication.md) 完成人工非零/真零夹具与当次根准备：两根各9项原语检查通过，两包固定字节/闭包/原生行序核对通过，自有临时材料全部清理；现有规格741/741通过，见[测试报告](docs/test-reports/s3-independent-synthetic-fixture-2026-12-12.md)和[独审](docs/reviews/s3-independent-synthetic-fixture-2026-12-12.md)。本轮无业务源码改动，未实现runtime/control或同门合格发布，reader Ready及完整AC/生产验收不升级。

- 2026-12-12，S3.24按 [ADR-0041](docs/adr/0041-shared-synthetic-row-core.md) 完成私有跨行预算与可中断解析核心。35项真实缺API Red后限定改造；宽容器冻结微修经独立续测，新35/35、兼容38/38、全单元974/974通过，六处源码保护摘要维护后规格741/741通过。原失败与历史清单保留，见[测试报告](docs/test-reports/s3-synthetic-row-shared-2026-12-12.md)及[独审](docs/reviews/s3-synthetic-row-shared-2026-12-12.md)。这是给定bytes的纯层；实际时钟、合格发布夹具、当次根能力与完整读取器仍须独立Ready，完整AC和生产验收不升级。

- 2026-12-12，S3.23按 [ADR-0040](docs/adr/0040-synthetic-source-runtime-contract.md) 收口本地 synthetic 来源运行接口、当前授权/trust、共享预算/时间与原操作恢复合同；[独立计划](docs/test-plans/s3-synthetic-source-runtime-v1.md)、[测试记录](docs/test-reports/s3-synthetic-source-runtime-2026-12-12.md)和[审查](docs/reviews/s3-synthetic-source-runtime-2026-12-12.md)分列未来场景与本机能力。读取器实现 Ready 仍待合格独立发布夹具、当次目标根能力绑定及冻结的共享预算/逐步时间行为测试。平台探针与旧回归不计发布器/读取器业务Green，完整AC和生产验收不升级。

- 2026-12-12，S3.22按 [ADR-0039](docs/adr/0039-bounded-synthetic-row-decoding.md) 冻结给定 synthetic JSONL 单行的有界解码合同：五项显式预算、精确原生值映射、发现顺序首错及不可变脱敏结果。有限 Ready 后已观察38项真实缺模块Red；实现及整数临时幅值微修后，独立目标38/38、单元939/939、规格741/741通过，最终审查与整合范围见[测试报告](docs/test-reports/s3-synthetic-row-2026-12-12.md)及[独审](docs/reviews/s3-synthetic-row-2026-12-12.md)。本层不读取文件或证明清单闭包/来源；完整读取器与生产验收仍独立门禁。

- 2026-12-12，S3.21按 [ADR-0038](docs/adr/0038-local-synthetic-content-source.md) 细化本地合成内容包与独立受控 catalog：固定 JSON/JSONL 格式、修订身份、完整文件/occurrence 闭包、唯一真零、当前授权与证据信任及有界读取。验收范围和实现前置条件见[测试计划](docs/test-plans/s3-local-synthetic-content-source-v1.md)；实际检查与独立风险结论分别见[测试报告](docs/test-reports/s3-local-synthetic-content-source-2026-12-12.md)和[审查](docs/reviews/s3-local-synthetic-content-source-2026-12-12.md)。本节点为 M0 规格工作；读取器/发布器最小接口及故障注入等仍须后续独立 Ready，真实来源、完整 AC 和生产验收状态不升级。

- 2026-12-11，S3.19按 [ADR-0036](docs/adr/0036-native-content-correspondence.md) 推进给定原生快照无损对应纯层：独立Ready后实际28项缺模块Red，限定新增native_correspondence.py。两侧完整预算校验及成员/行序、精确类型/值/键序/signed zero对应已有目标28/28、单元901/901通过；最终规格741/741及24组独立真实API风险探针通过，审查确认无局部阻断，见[测试报告](docs/test-reports/s3-native-correspondence-2026-12-11.md)和[审查](docs/reviews/s3-native-correspondence-2026-12-11.md)。给定值对应不证明实际原件、清单权威、来源/权限或服务事务；完整AC/生产验收状态不升级。

- 2026-12-11，S3.18按 [ADR-0035](docs/adr/0035-authoritative-content-read-boundary.md) 完成权威原件读取与无损适配的M0逻辑核对：144个合成案例、22组串行顺序，目标8/8、完整规格741/741及独立58组风险探针通过，见[测试报告](docs/test-reports/s3-content-read-boundary-2026-12-11.md)与[审查](docs/reviews/s3-content-read-boundary-2026-12-11.md)。真实读取器、清单发布依据、服务事务仍需独立Ready/TDD；本轮未新增业务源码，完整AC/生产验收状态不升级。

- 2026-12-11，S3.17 按 [ADR-0034](docs/adr/0034-required-fields-content-assessment.md) 实现required_fields受限内容纯层：独立Ready与37项实际缺模块Red后，仅新增required_fields.py。订单9/商品7项业务字段、UTC/Z版本能力、完整payload预算及错误顺序已有独立目标37/37、单元873/873与214组审查探针通过；首次6项源码清单失败保留并最小维护，最终规格733/733通过，见[测试报告](docs/test-reports/s3-required-fields-content-2026-12-11.md)及[审查](docs/reviews/s3-required-fields-content-2026-12-11.md)。完整来源/元数据鉴权、服务、业务UAT和生产验收仍为后续门禁，完整AC/trace不升级。

- 2026-12-11，S3.16 按 [ADR-0033](docs/adr/0033-persist-count-content-assessment.md) 完成单个固定persist的给定内容计数纯层。沿用已冻结合同及38项实际缺模块Red，限定新增模块后独立目标38/38、单元836/836通过；首次6项源码清单失败保留，最小维护后规格733/733通过。独立实现探针86组通过，最终范围见[测试报告](docs/test-reports/s3-persist-count-content-2026-12-11.md)与[审查](docs/reviews/s3-persist-count-content-2026-12-11.md)。来源真实性、完整读取、字段政策和服务事务仍独立验收，完整AC/trace不升级。

- 2026-12-11，S3.15 按 [ADR-0032](docs/adr/0032-non-empty-content-assessment.md) 实现给定内容的有界 non_empty 纯函数。独立 Ready 后取得30项缺模块实际 Red，再限定新增模块；独立目标30/30、单元798/798、规格733/733及审查56项断言通过。首次规格的6项源码清单失败原样保留并受控维护，执行见[测试报告](docs/test-reports/s3-non-empty-content-2026-12-11.md)和[审查](docs/reviews/s3-non-empty-content-2026-12-11.md)。passed只描述给定值，来源验证、required_fields/count、见证与服务事务仍须独立切片；完整42条AC/trace保持planned/not_run。

- 2026-12-11，S3.14 独立复核补出字段政策实体错配和固定内容来源错绑两处静态模型漏检；先保存13处误接受失败，再限定修正模型。新增27个内容上下文/独立门禁案例，累计168个唯一案例；新目标5/5、原目标16/16、完整规格733/733通过，既有单元768/768复验通过。当前独立风险审查结论及范围见[审查记录](docs/reviews/s3-verification-authority-2026-12-11.md)，过程与最终身份见[独立测试报告](docs/test-reports/s3-verification-authority-final-2026-12-11.md)。这是 M0 有限静态模型纠错，不是业务服务 TDD；精确内容 API、可信来源根与真实事务继续按独立 Ready 门禁推进。

- 2026-12-11，S3.14 后继修正来源规则/lineage、producer 执行槽、当前来源接纳授权及提交未知恢复的静态模型缺口，新增35例与20个恢复场景，累计141个合成案例；目标16/16、完整规格728/728通过，原24及32处模型误接受失败和清单维护失败均保留，见[后继记录](docs/test-reports/s3-verification-authority-2026-12-10.md)。精确内容 API、真实事务与服务实现尚未 Ready；独立审查进度见[审查记录](docs/reviews/s3-verification-authority-2026-12-11.md)。

- 2026-12-10，S3.14 按 [ADR-0031](docs/adr/0031-verification-authority-and-witness-binding.md) 收敛来源接纳、受限内容重算与见证原子绑定的 M0 逻辑合同。来源真实性和内容检查分别核验，候选仅请求内试算，唯一见证随普通成功事件全批提交；权限撤销和证据信任撤销分别裁决。实际验证根、精确内容 API 与真实事务仍须后续 Ready/TDD，不由本合同自动具备。

- 2026-12-10，S3.13 按 [ADR-0030](docs/adr/0030-successful-completion-evidence.md) 完成成功证据快照的局部规格核对：组合固定步骤/水位、receipt 全集及覆盖、verify 局部依赖、当前信任与提交门禁。109个合成案例、目标12/12、全规格712/712及独立审查通过，见[测试报告](docs/test-reports/s3-successful-completion-evidence-2026-12-10.md)与[审查](docs/reviews/s3-successful-completion-evidence-2026-12-10.md)。本轮仍为 M0 逻辑规格，完整 verify/complete、可信验证器与真实事务尚未实现或验收。

- 2026-12-10，S3.12 按 [ADR-0029](docs/adr/0029-persist-member-coverage.md) 实现实际输入 occurrence 覆盖纯层。先取得25项缺失 API Red，移除超出 ADR 的包根导出测试后，保留24项行为与原 Red 一致。独立目标24/24、单元768/768、规格700/700及代码审查通过，见[测试报告](docs/test-reports/s3-persist-member-coverage-2026-12-10.md)和[审查](docs/reviews/s3-persist-member-coverage-2026-12-10.md)。来源验证、持久化事务、完整 verify/complete 与完整 AC/trace 仍未验收。

- 2026-12-09，S3.11 按 [ADR-0028](docs/adr/0028-origin-context-grant.md) 冻结来源输入登记、共享上下文签发与当前提交门禁，区分句柄授权撤销与输入证据信任撤销。76个合成案例完成目标13/13、完整规格700/700核对，独立审查270项断言0失败，详见[测试报告](docs/test-reports/s3-origin-context-grant-2026-12-09.md)和[审查](docs/reviews/s3-origin-context-grant-2026-12-09.md)。本轮是 M0 内部逻辑合同，来源验证器、wire 和真实事务尚未实现。

- 2026-12-09，S3.10 按 [ADR-0027](docs/adr/0027-receipt-persist-provenance.md) 细化 receipt 与原 persist 的可信来源、跨步骤复用冲突、逐步成员与计数以及缺失来源的恢复边界。67个合成案例完成目标13/13、完整规格687/687核对；独立审查338项断言0失败，详见[测试报告](docs/test-reports/s3-receipt-persist-provenance-2026-12-09.md)和[审查](docs/reviews/s3-receipt-persist-provenance-2026-12-09.md)。本项仍是 M0 内部规格，现有 wire 不新增来源字段，来源签发/传递、完整 verify/complete/检查点及真实事务仍须独立 Ready，不代表服务已实现或完整 AC 已验收。

- 2026-12-09，S3.9 按 [ADR-0026](docs/adr/0026-attempt-receipt-budget.md) 细化每 attempt 共享1000份已提交 receipt 的预算、重复批次复用、满额拒收及提交未知恢复；成功 complete 必须核验权威全集，取消/stop 后拒绝新 key records，原 key 已提交响应保留限权只读恢复。85个合成案例与8组串行历史完成目标19/19核对，独立审查5777项断言0失败，见[测试报告](docs/test-reports/s3-attempt-receipt-budget-2026-12-09.md)及[审查](docs/reviews/s3-attempt-receipt-budget-2026-12-09.md)。本轮仍为 M0 静态规格工作；服务、真实事务、业务 UAT 和完整 AC/trace 保持后续门禁。

- 2026-12-09，S3.8 按 [ADR-0025](docs/adr/0025-durable-rejection-handoff.md) 补齐新接收路径的持久拒收交接规格：完整私有试算后，仅原子保存 handoff、原拒因、请求键标记和 stop；后续维护补齐接收与缓存，普通批次零写入。94个合成向量、目标28/28及全规格655/655通过，[测试报告](docs/test-reports/s3-durable-rejection-handoff-2026-12-09.md)与[独立审查](docs/reviews/s3-durable-rejection-handoff-2026-12-09.md)记录静态范围和保留失败。提交点仍核验当前租约与权限，提交前不承诺持久；真实事务、恢复 wire、活动步骤修复及过期终结仍须后续 Ready/TDD，草案批准及完整 AC/trace 状态不变。

- 2026-12-08，S3.7 按 [ADR-0024](docs/adr/0024-rejected-batch-stop-and-recovery.md) 细化拒绝后独立停止与裁决恢复：普通批次全回滚，独立事务仅收紧原 attempt 的 stop 并保存原拒绝关联；可信新风险仍走 ADR-0021。105 个合成向量完成目标18/18、全规格627/627静态核对，执行及审查结论见[测试报告](docs/test-reports/s3-rejected-batch-stop-2026-12-08.md)与[独立审查](docs/reviews/s3-rejected-batch-stop-2026-12-08.md)。本项仍为 M0 草案；两事务间持久交接、活动步骤修复、过期终结及真实事务仍为后续门禁。

- 2026-12-08，S3.6 按 [ADR-0023](docs/adr/0023-step-service-state-linkage.md) 完成七类步骤事件的成功活动批次联动规格核对：人工等待/恢复同步 job 与 attempt，取消保持粘滞，step.failed/cancelled 只建立停止屏障，step.uncertain 同事务关闭并隔离。三种清扫分别核验权限，逐事件累计版本，后项非法整批普通回滚。111个合成案例、目标14/14、全量规格609/609通过，[独立审查](docs/reviews/s3-step-service-linkage-2026-12-08.md)无剩余局部规格阻断，见[测试报告](docs/test-reports/s3-step-service-linkage-2026-12-08.md)。无新风险的已知安全停止在批次拒绝后的独立持久屏障/恢复合同仍阻断完整服务 Ready；本项为 M0 静态核对，服务与真实事务未实现。

- 2026-12-08，S3.5d 按 [ADR-0022](docs/adr/0022-terminal-attempt-cleanup.md) 完成终结后步骤清扫的内部规格核对：独立有限资格、首确认前、无活动步骤，只按发布顺序分批记录 pending→cancelled。清扫推进旧账本和对应步骤版本，保留历史结局、旧 attempt 元数据及当前 job/账号锁；不证明浏览器已停或风险结清。85个合成案例、目标14/14、完整规格595/595通过，[独立审查](docs/reviews/s3-terminal-attempt-cleanup-2026-12-08.md)无剩余规格阻断，详见[执行记录](docs/test-reports/s3-terminal-attempt-cleanup-2026-12-08.md)。这是 M0 内部规格，服务、真实事务及完整 AC/trace 仍 planned/not_run。此前“清扫待冻结”是各切片当时范围，本项只细化该受限子范围。

- 2026-12-08，S3.5c 按 [ADR-0021](docs/adr/0021-safety-incident-admission-and-recovery.md) 继续细化独立安全 incident：普通事件拒绝或终结后封账不丢弃可信新风险；原归属核验后持久登记并建立账号安全屏障，历史结局/确认/普通事件水位不变。响应丢失或查询未见记录不授权继续动作。本项是 M0 内部规格，静态执行与独立审查见[记录](docs/test-reports/s3-safety-incident-2026-12-08.md)及[审查](docs/reviews/s3-safety-incident-2026-12-08.md)，不代表 HTTP/数据库/Agent 已实现；完整 AC/trace 仍 planned/not_run。
- 2026-12-08，S3.5b 继续按 [ADR-0020](docs/adr/0020-terminal-attempt-confirmation.md) 补齐已终结 failed/uncertain attempt 的同结局 complete：原主体与历史绑定、有限确认窗口、原证据核对、不可变历史响应和首确认封账；不改当前 job/账号锁、不恢复旧执行资格。本轮是 M0 规格推进，静态检查与独立审查结果见对应记录，服务实现及完整 AC/trace 仍 planned/not_run。
- 2026-12-08，S3.5a 按 [ADR-0019](docs/adr/0019-attempt-event-and-retry-matrix.md) 完成 attempt 事件、安全失败分层与重试次数的独立规格核对及主文档同步：138个事件案例、6个重放案例、14个预算场景；目标静态检查5/5、单元744/744、规格559/559。M0检查62项OK、1条预期warning、0失败；详见[执行记录](docs/test-reports/s3-attempt-event-matrix-2026-12-08.md)与[审查](docs/reviews/s3-attempt-event-matrix-2026-12-08.md)。本轮未新增业务实现，静态检查不称业务Red/Green；完整42条AC/trace仍planned/not_run。后续先冻结终结后确认权限、incident恢复及完整服务联动合同。
- 2026-12-07 最终 M0 静态复核为49项OK、1条预期warning、0失败；该数字为S3.4a历史快照；S3.4b整合后静态快照为59项OK、1条预期warning、0失败，尚不含该次检查结束后自身metadata；新增证据JSON导致计数变化，详见两轮执行记录。warning为39个未来计划测试路径尚不存在。规格回归和静态检查仅证明各自本地范围，生产验收单列。
- 原有脚本、界面、配置、测试及虚拟环境已移动到本机 `.legacy/pre-rebuild/`。原有 25 个源文件/配置/测试文件的 SHA-256 校验记录保存在归档的 `MANIFEST.json` 中。
- `.legacy/` 不纳入 Git；归档可能含敏感材料，恢复和迁移前必须人工检查。不要将归档复制到新业务实现中。
- 原有 Git 仓库当时没有提交历史；本次未创建提交，也未修改 Git 配置。
- 旧版 51 项测试不计入新系统质量证据。新系统已有订单/商品规范化、可信 RecordScope、金额/时间边界、重复 ID 预检和不可变来源快照；原 64 项订单测试保留，新增 82 项商品测试。订单边界历史见 [ADR-0005](docs/adr/0005-s1-order-boundaries.md)，商品规格及对应 Red/Green 见 [ADR-0006](docs/adr/0006-product-normalization.md) 和 [商品执行记录](docs/test-reports/s1-products-2026-12-03.md)。
- S2.1 的 validator Ready、局部行为 Red/Green 与 wheel 资源证据见 [DSL 执行记录](docs/test-reports/s2-workflow-2026-12-03.md)。S3.1 仅提供无 I/O 状态转换裁决，历史 Red 未能核验，不据此宣称完整 TDD 或 Done，详见 [S3.1 记录](docs/test-reports/s3-state-machine-2026-12-04.md)。S3.2 仅比较给定 attempt 的事件摘要，返回不可变追加计划；没有实现事件 HTTP 接收、摘要生成、数据库事务、租约鉴权、浏览器采集或崩溃恢复，完整 AC 和追踪矩阵仍为 planned/not_run。
- S3.3b 的 `project_step_event` 只裁决一个步骤的一条新事件，检查绑定事实、版本、取消门禁并返回停止/隔离意图；该结果不授权执行，也不证明节点停止、账号隔离或批次提交。关联 [ADR-0011](docs/adr/0011-step-event-projection.md)，完整 AC/trace 保持 planned/not_run。
- 业务决策人已选择 [ADR-0012](docs/adr/0012-execution-lifecycle-decisions.md) D1a–D9 的方案 A；服务 DTO 和恢复合同仍须冻结、独立复核。S3.3c 的 `plan_step_event_batch` 按 [ADR-0014](docs/adr/0014-step-batch-projection.md) 返回全批不可变步骤变更，后项拒绝时返回空计划；顺序、停止后在途结果和清扫均逐项核验。独立 Green/Review 已通过；纯层不更新 job/attempt/账号锁或证明实际隔离，完整 AC/trace 保持 planned/not_run。
- 文档中的接口、状态机、安全与运维要求均为目标规范；通过实现、测试及业务验收后，才能标记为已完成。

## 文档入口

| 文档 | 解决的问题 |
|---|---|
| [项目章程](docs/00-project-charter.md) | 建设目标、范围、假设、决策权限 |
| [需求与验收条件](docs/01-requirements.md) | 需求编号、业务规则、优先级 |
| [质量属性](docs/02-quality-attributes.md) | 容量、性能、可用性、恢复目标的定义 |
| [架构](docs/03-architecture.md) | 控制面、执行面、依赖与部署边界 |
| [领域与数据](docs/04-domain-and-data.md) | 领域模型、约束、事务、数据正确性 |
| [流程规范](docs/05-workflow-spec.md) | DSL、状态机、版本与恢复规则 |
| [安全规范](docs/06-security.md) | 租户、凭据、受限执行及审计 |
| [测试与验收](docs/07-test-and-acceptance.md) | TDD、测试分层与放行门禁 |
| [实施路线](docs/08-delivery-roadmap.md) | 里程碑、依赖、进出条件 |
| [运行维护](docs/09-operations.md) | 部署、告警、备份、恢复和升级 |
| [切片就绪与分阶段验证（ADR-0004）](docs/adr/0004-slice-readiness.md) | S1/DSL Ready 门禁及按实际依赖安排兼容验证 |
| [执行生命周期政策裁决及就绪门禁（ADR-0012）](docs/adr/0012-execution-lifecycle-decisions.md) | 已裁决政策方向及全批投影的剩余状态/事件合同门禁 |
| [全批步骤纯投影（ADR-0014）](docs/adr/0014-step-batch-projection.md) | 完整步骤快照、逐项绑定、试算顺序及停止后清扫的内部合同 |
| [追踪矩阵](docs/traceability.csv) | 需求到测试及证据的追踪 |
| [API 契约](docs/contracts/openapi.json) | 控制服务与 Agent 接口 |
| [Agent 协议](docs/contracts/agent-protocol.md) | 租约、心跳、事件与结果提交 |
| [DSL Schema](docs/contracts/workflow.schema.json) | 流程文档的结构约束 |
| [开发约定](CONTRIBUTING.md) | 规范变更、TDD 和审查方法 |

## 技术方向

模块化控制服务与独立执行 Agent：FastAPI、MySQL、Redis/服务端 Celery、对象存储、Python/Playwright Agent；SQLite 仅用于 Agent 本地非权威配置及缓存。macOS/Windows/Linux Agent 通过 HTTPS 与控制面通信。PySide6 在 M3 引入。S1.1/S1.2 本地已复验 Python 3.12.15 / Poetry 2.5.1 与锁文件；其余技术选择均以 [ADR](docs/adr/0001-control-agent-boundaries.md) 及各切片兼容验证为依据，不能据此视为已安装、已锁定或已支持。

Docker 已纳入技术基线：先提供当前 Python 包的一次性 checks 镜像和 Compose 入口，控制面/数据库容器在对应切片引入；桌面 Agent 默认本机运行。配置合同和验收边界见 [ADR-0013](docs/adr/0013-docker-development-checks.md)。镜像构建与容器运行结果单独记录，不等同于生产部署。

安装并启动 Docker 后，在仓库根目录执行：

```sh
docker compose build checks
docker compose run --rm checks
```

构建需要联网拉取基础镜像与安装锁定依赖；检查容器以非 root 用户离线、只读运行，依次执行单元测试、规格检查与 M0 文档检查，失败即停止。命令不启动数据库或其他常驻服务，执行结果与限制见 [Docker 检查记录](docs/test-reports/docker-checks-2026-12-04.md)。

## 实施顺序

M0 规范及契约 → M1 无界面核心与真实采集闭环 → M2 集中控制、调度与多节点 → M3 可视化客户端 → M4 生产验收。

每个业务切片：关联需求和验收条件 → 编写并确认预期失败测试 → 实现 → 重构 → 独立验证。规范变更先于行为变更。

当前尚未提供真实商家平台、授权店铺与业务容量。已在章程中记录；这些信息会阻断对应真实平台验收或容量承诺，不阻断核心契约与隔离测试设计。

## 2026-12-18 S3.25 后继：synthetic reader 最小切片

按 [ADR-0054](docs/adr/0054-synthetic-reader-minimal-slice.md) 完成“同活 runtime + 同 control 门合格夹具下的单次 reader + 私有共享 row core”局部实现：目标 38/38、unit 1069/1069、spec 764/764、M0 `ok=372 warnings=1 failures=0`、Docker checks `ok=207 warnings=1 failures=0`。独立发布/recover 仍 disabled；RT-23–RT-28、真实平台来源、服务事务、完整业务 AC/trace、商家 UAT 与生产验收不变，仍为 planned/not_run。见[实现复核](docs/reviews/s3-synthetic-reader-minimal-implementation-2026-12-18.md)。

## 2026-12-18 S3.25 后继：synthetic publish/recover 最小切片

按 [ADR-0055](docs/adr/0055-synthetic-publish-recovery-minimal-slice.md) 与[测试计划](docs/test-plans/s3-synthetic-publish-recovery-v1.md) 完成 RT-23–RT-28 的 publish/reuse/conflict/operation ledger、recover 三态与 `can_retry_original` 局部实现：目标 publish 28/28、合成源目标 66/66、unit 1097/1097、spec 764/764、M0 `ok=385 warnings=1 failures=0`、`git diff --check` 0；无缓存重建镜像后 Docker checks 容器内 unit 1097、spec 764、M0 `ok=215 warnings=1 failures=0`。最终冻结测试在禁用态源码变体上重跑 Red 为 27 failures/0 errors，B1 针对性 Red 复现旧实现 `_EvilKey.__eq__` 失败。受保护输入经 v14→v15 successor 维护，历史清单保留。首轮复核 B1/R1/R2/N1/N2 已关闭，复审新发现 R3（旧镜像）经重建镜像后关闭；N2 父目录/路径身份复核、N3 外层异常防御边界仍为非阻断观察。完整业务 AC/trace、真实平台来源/事务、商家 UAT 与生产验收仍为 planned/not_run。见[首轮复核](docs/reviews/s3-synthetic-publish-recovery-implementation-2026-12-18.md)、[复审](docs/reviews/s3-synthetic-publish-recovery-implementation-rereview-2026-12-18.md)与[复审补充](docs/reviews/s3-synthetic-publish-recovery-implementation-rereview-r3-2026-12-18.md)。

## 2026-12-19 S3.25 后继：synthetic publish 生效点加固

按 [ADR-0056](docs/adr/0056-synthetic-publish-effect-identity-hardening.md) 与[测试计划](docs/test-plans/s3-synthetic-publish-effect-hardening-v1.md) 完成 H01–H14 生效点加固最小切片：publish 生效原语改为父目录 fd 相对 no-replace，生效前复核父目录身份（`_root_ok` → `_parent_ok` → `_publish_gate`），以 `package_visible` 分类故障窗口并按冻结优先级映射 error_code，`finally` 以父目录 fd 完整清理嵌套暂存，`_published_exists` 区分确定缺失与无法安全核对。未加固源码 `cb28c948…` 上真实 Red 为 14 tests / 20 failures / 0 errors；修复后目标 80/80（14 新增 + 66 既有）、unit 1111/1111、spec 764/764、M0 `ok=397 warnings=1 failures=0`、`git diff --check` 0；无缓存重建镜像后 Docker checks 容器内 unit 1111、spec 764、M0 `ok=217 warnings=1 failures=0`。受保护输入经 v15→v16 successor 维护，历史清单保留。独立实现复核 B=0/R=2/N=7，R1（H01 静态守卫空转与公开签名覆盖）与 R2（H04/H07 trace 断言）及 N1 经复审关闭，复审 B=0/R=0。仅本地合成技术切片，不代表业务批准；完整业务 AC/trace、真实平台来源/事务、商家 UAT 与生产验收仍为 planned/not_run。见[实现复核](docs/reviews/s3-synthetic-publish-effect-hardening-implementation-2026-12-19.md)与[复审](docs/reviews/s3-synthetic-publish-effect-hardening-implementation-rereview-2026-12-19.md)。

## 2026-12-19 S3.25 后继：synthetic runtime 观察项加固

按 [ADR-0057](docs/adr/0057-synthetic-runtime-observation-hardening.md) 与[测试计划](docs/test-plans/s3-synthetic-runtime-observation-hardening-v1.md) 完成 O01–O09 观察项防御纵深加固最小切片：`_root_ok` 根 fd `fstat` 失败显式映射 `SNAPSHOT_CHANGED`；`_write_staged`/`_stage_package`/`_verify_published_facts` 的 close 独立隔离；`_cleanup_stage` 改为 `_CLEANUP_MAX_DEPTH=8` 的 fd 相对有界递归清理且不跟随 symlink；既有 ledger 重试提前同步账本，`_publish_failure` 仅 `pending` 翻转 `retryable`；`_recover` 捕获任意 `Exception`（不含 `BaseException`）。未加固源码 `27051cde…` 上真实 Red 为 9 tests / 11 failures / 0 errors（O08/O09 为回归守卫预实现通过）；修复后源码 `f5beb7de…`，目标 89/89（9 新增 + 14 生效点加固 + 66 既有）、unit 1120/1120、spec 764/764、M0 `ok=409 warnings=1 failures=0`、`git diff --check` 0；无缓存重建镜像后 Docker checks 容器内 unit 1120、spec 764、M0 `ok=219 warnings=1 failures=0`。受保护输入经 v16→v17 successor 维护，历史清单原字节保留。独立实现复核 B=0/R=2/N=5，R1（M0 metadata 与证据不符）与 R2（O06 注入创建断言缺失）及 N1/N2 经复审关闭，复审 B=0/R=0。仅本地合成技术切片，不代表业务批准；完整业务 AC/trace、真实平台来源/事务、商家 UAT 与生产验收仍为 planned/not_run。见[实现复核](docs/reviews/s3-synthetic-runtime-observation-hardening-implementation-2026-12-19.md)与[复审](docs/reviews/s3-synthetic-runtime-observation-hardening-implementation-rereview-2026-12-19.md)。

## 2026-12-19 S3.25 后继：synthetic reader 关闭隔离

按 [ADR-0058](docs/adr/0058-synthetic-reader-close-isolation.md) 与[测试计划](docs/test-plans/s3-synthetic-reader-close-hardening-v1.md) 完成 C01–C09/E01–E02 reader close 隔离最小切片，关闭 ADR-0057 实现复核 N3：`_read` 的 9 处 `os.close` 全部独立隔离 `OSError`，成功路径保持 `read_complete`，正在传播的 `SYNTHETIC_SNAPSHOT_CHANGED`/`SYNTHETIC_PACKAGE_INVALID` 首错码不再被 close 异常改写为 `UNAVAILABLE`。未加固源码 `f5beb7de…` 上真实 Red 为 4 tests / 13 failures / 0 errors；修复后源码 `9c31ac24…`，目标 93/93（4 新增 + 89 既有）、unit 1124/1124、spec 764/764、M0 `ok=415 warnings=1 failures=0`、`git diff --check` 0；无缓存重建镜像后 Docker checks 容器内 unit 1124、spec 764、M0 `ok=221 warnings=1 failures=0`。受保护输入经 v17→v18 successor 维护，历史清单原字节保留。独立规格 Ready B=0/R=0/N=1；实现复核 B=0/R=0/N=1（N1 为 M0 计数时点差异）。仅本地合成技术切片，不代表业务批准；完整业务 AC/trace、真实平台来源/事务、商家 UAT 与生产验收仍为 planned/not_run。见[实现复核](docs/reviews/s3-synthetic-reader-close-hardening-implementation-2026-12-19.md)。

## 2026-12-19 S3.25 后继：synthetic source 全链最终整合复核

按[最终整合报告](docs/test-reports/s3-synthetic-source-final-integration-2026-12-19.md)对 ADR-0054–0058 已落地的本地合成 reader/publish/recover 技术链做纯验证与证据固化，不新增行为。冻结 27 项基线输入且执行前后身份稳定；主机目标 93/93、unit 1124/1124、spec 764/764、M0 `ok=419 warnings=1 failures=0`、`git diff --check` 0；无缓存重建镜像后 Docker checks 容器内 unit 1124、spec 764、M0 `ok=221 warnings=1 failures=0`。独立复核 B=0/R=0/N=5，R1/R2 已修订闭环。仅本地技术整合，不升级业务 AC/trace、B11、真实平台来源/事务、商家 UAT 或生产验收；未创建 commit、未发布。见[独立复核](docs/reviews/s3-synthetic-source-final-integration-2026-12-19.md)。

## 2026-12-19 ADR-0059 后继：证据输入身份三向比对守卫

按 [ADR-0059](docs/adr/0059-input-identity-three-way-guard.md) 与[测试计划](docs/test-plans/input-identity-three-way-guard-v1.md) 增加纯标准库守卫 `tools/input_identity_guard.py`，对 baseline 声明、执行前、执行后三组输入身份做三向比对，闭合最终整合复核 N1（既有 runner 仅 `before==after` 两向比对）。旧两向实现上真实 Red 10 tests / 6 failures / 0 errors（含 G02 N1 核心）；修复后目标 10/10、spec 774/774（764+10）、unit 1124/1124、M0 `ok=424 warnings=1 failures=0`、`git diff --check` 0；无缓存重建镜像后 Docker checks unit 1124、spec 774、M0 `ok=221 warnings=1 failures=0`。守卫不接入既有 runner、不改产品源码/冻结证据，v18 清单原字节保留、无需 successor。Ready B=0/R=0/N=2（R1 已修订），实现复核 B=0/R=0/N=3（B1 断链已修订闭环）。仅工程/证据门禁加固，不升级业务 AC/trace、B11、真实平台、UAT 或生产验收；未创建 commit、未发布。见[实现报告](docs/test-reports/input-identity-three-way-guard-2026-12-19.md)与[实现复核](docs/reviews/input-identity-three-way-guard-implementation-2026-12-19.md)。

## 2026-12-21 M1 完整验收准入缺口盘点

用户选择"开启 M1 完整验收"后按[准入缺口报告](docs/test-reports/m1-full-acceptance-entry-gap-2026-12-21.md)核查：M1 完整验收的准入输入（责任人任命、真实平台授权与商家样本、14 项 AC 完整口径、数据地域/个人信息约束、UAT 签收）在仓库中均不存在，章程明确标注"尚未指定/尚未提供"，故 **M1 完整验收当前不具备启动条件**。M1 共 14 项业务 AC 全部 planned/not_run（7 项有本地合成子集测试路径、7 项路径尚未建立）；本地合成 Green 不代签完整 M1。报告只盘点缺口、给出责任人最小提供清单，不升级任何 AC/trace、不伪造授权、不代签 UAT；独立核验原始 B=0/R=0/N=2，后续补记关闭 N-1，N-2 所涉当前代码 suite 已复跑 unit 1124/1124、spec 774/774、M0 `ok=424 warnings=1 failures=0`，历史子切片专项数字未逐项重跑，见[核验报告](docs/reviews/m1-full-acceptance-entry-gap-2026-12-21.md)。待责任角色按清单提供输入后，再按 ADR-0004 对每项 AC 单独走 Ready→Red→实现→Green→复核流程。
