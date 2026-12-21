# CLI 结果边界与 JSON 递归分类独立审查（2026-12-16）

角色：独立审查；范围：REQ-CLI-001 → AC-CLI-001-01 → T-CLI-001-01，关联 REQ-SEC-001。按 AGENTS.md 保持 M0 规格优先约束。本报告仅审查既有本地合成 CLI 两处合同缺口，不将历史 M1 局部结果解释为当前阶段批准、完整 AC、业务 UAT 或生产验收。

## 1. 原始发现与实际探针

使用现有 .venv/bin/python -B 执行本地合成探针；未启动浏览器、监听端口或数据库，未安装依赖。读取 AGENTS.md、ADR-0050/0051/0052、既有 CLI 实现审查、CLI/摄取/存储源码。未修改这些文件。

被审原始 src/shadow_rpa/cli/main.py SHA-256 为 23ae1a409b25efcd2a62669f2f42aa5db23b95f95abcde252482a6130894f306；ADR-0052 SHA-256 为 4b6c69c35abe98032acf8d2aceec420628862e0225fea3b53bfd344111d1dab4。

### R1：结果对象只检查字段，未执行精确类型合同

_cleanup_summary 原第 276 行与 _collection_summary 原第 312 行仅通过 getattr 读取同名字段。独立 SimpleNamespace 成功清理对象被 _cleanup_ok(value, 'synthetic') 判断为 True；同形成功采集对象被 _collection_summary 接纳。ADR-0052 §3.4 已要求精确结果 DTO；错误对象可被当作清理成功并解除后续摄取门禁。此为组合根结果合同缺失，不声称恶意同进程代码隔离或真实资源停止证明。

最小修复应在读取任何伪装属性前判定 type(value) is CleanupResult / CollectionResult；保留 close 恰好一次、清理失败优先及禁止迁移/摄取。需要公开 main 测试锁定错误对象拒绝与真实 DTO 对照。

### R2：文件递归错误被错误分类为内部故障

配置处理原第 425 行仅捕获 _ConfigError/OSError/UnicodeError/ValueError/TypeError。在临时目录写入带 bad 键、值为 1100 层数组的合法 JSON，长度 2209 字节、远低于 256 KiB，但其 schema 明确非法。公开 main 返回 1 / CLI_INTERNAL_ERROR；900 层同形文件返回 2 / CLI_CONFIG_INVALID。合法配置引用含 1100 层行字段数组的源文件（2310 字节）亦返回 1 / CLI_INTERNAL_ERROR。两者身份与资源摘要全 null。

ADR-0052 §3.1–3.4 要求配置/源行校验失败归类 2 / CLI_CONFIG_INVALID。修复应限定于文件解码/递归字符串校验边界，拒绝超过 Python 递归能力的输入；不得将全局 RuntimeError 重分类，不承诺支持任意深度 JSON。

## 2. 初次 Ready 审查

已逐读 [ADR-0053](../adr/0053-cli-defensive-result-boundaries.md) 与 [独立测试计划](../test-plans/cli-result-boundary-v1.md)。ADR 明确两个问题、写域、先 Red 再实现及范围限制；DTO 测试 D01–D12 的公开 main 接缝、精确类型人工实例、伪装属性零读取与资源零调用设计没有阻断。

初次 Ready 存在一项阻断：计划只列 D01–D12，未覆盖 ADR-0053 §2.4 的配置与源行递归分类；执行步骤还仅授权类型修复。已要求补充两个文件入口的公开 main 负例与普通 RuntimeError 保持内部错误的对照。补齐前两个问题合并切片不可 Ready。

## 3. 当前结论与限制

初次结论：规格 Ready 待上述计划缺口关闭，原实现 R1/R2 尚待真实 Red 和实现验证。本报告后续追加限定复审结果，不覆盖本节历史判断。

未执行 Docker、真实浏览器、真实 MySQL 或生产验收；未全量重评历史证据。鉴权/真实资源所有权在原合同中明确不属于本地合成子集，不能据本次未发现更多局部问题宣称生产租户安全。完整 trace 应继续保持 3 项 M0 passed / 39 项业务 planned/not_run。

## 4. Ready 复审

测试计划已补 D13/D14 两个真实解码递归限制负例、D15 两入口解码故障注入及 D16 普通 RuntimeError 对照。D15 表格与正文明确只证明局部异常分类，不冒称真实字符串校验的深度覆盖；执行范围同时包含精确类型与递归分类。初次计划缺项及随后两处文字不一致均已关闭。

本次独立 Ready 绑定 ADR-0053 SHA-256 8ed378684cda14b45718e73ab1bcfa633937adba569ba94e1ddee9a3b2c58053、计划 SHA-256 0acecab45a144e8d493c7a519dbd6d52f963cef3731371255bace54201faf490。结论：限定技术规格无未关闭阻断，可先写行为测试并在原实现观察 Red；尚不授权跳过 Red 直接实现，不表示业务批准。原实现 R1/R2 的关闭仍需最终实现、独立回归与风险复核。

## 5. Red 独立核验

初版 Red 的 D13/D14 在深度前置断言失败，不能算对应业务 Red；初版文件已保留。测试角色仅调整深度查找，在文件预算内倍增直到标准库确实抛 RecursionError，再执行公开 main。独审最初仅核对初版元数据和输出尾部便过早建议实现，主代理指出前置失败后立即撤回；最终 Red 已逐条核对失败栈。

最终 [Red 原始输出](../test-reports/evidence/cli-result-boundary-testing-red-final-2026-12-16.txt) 与 [元数据](../test-reports/evidence/cli-result-boundary-testing-red-final-2026-12-16.metadata.json) 的六项输入前后相同且与实际字节一致；输出 SHA-256 e50468f637d2dccb5418c5565463a038ac3e7b379596e73907137b4da1884309 复算匹配。最终测试 SHA-256 8855fe07186110139dfea9b1301e96f3da5b0c96aec3d0dade615ce1e0e72912；源码仍为原始 23ae1a409b25efcd2a62669f2f42aa5db23b95f95abcde252482a6130894f306。

最终 16 个测试方法、14 项断言失败（含子例）、0 errors。D13/D14 均已通过解码递归前置，并在实际 main 返回 1、预期 2 的断言失败；D01–D08 与 D15 为结果接纳/泄漏/分类缺行为；D09–D12、D16 对照通过。独审接受该限定 Red；最终实现仍须复核。

## 6. 实现与库存维护复核

最终源码 SHA-256 d220a065c6173dea1964d2e99a64833d73dd354eba2f70e7b9e3da6ec5ab1e5a。与主代理保存的原始基线逐字比较，仅新增两个结果类导入、将两个 summary 的首分支改成精确 type 拒绝、在文件处理局部 except 中追加 RecursionError。先判类型再读取任何属性，原字段检查与 close/摄取流程保留，未扩大为全局 RuntimeError 捕获。

独审实际执行 .venv/bin/python -B -m unittest discover -s tests/unit -p test_cli_result_boundary.py -v，16/16 通过。另在 UTC 2026-12-16T10:43:38.126353+00:00 至 10:43:38.129550+00:00 通过公开 main 执行三项风险探针：凭据映射 get 抛 RecursionError 仍为 1 / CLI_INTERNAL_ERROR；配置与源行分别使用标准库先证实可解码、但递归字符串校验超限的 1100 层 JSON，均为 2 / CLI_CONFIG_INVALID，身份全 null，启动零调用。探针只属本机观察，不是任意解释器深度保证。

六个库存 guard 逐字逆构均回到基线：两处清单路径 v10 还原 v9，四处最终源码摘要还原原摘要。两份历史 v9 原字节保持不变；新 v10 的 sha256 键集合和 32 项源码集合未变，继承的其他字段值均未变，仅增加本轮 successor 元数据。budget 69 项只更新 CLI 源码、durable 与 rejected 两个传递 guard 摘要；handoff 55 项只更新 CLI 源码与 rejected 摘要。全部当前保护摘要按既有 protected_input_bytes 规则复算匹配；其中 trace 使用 ADR-0044 已有历史归一规则，不冒称其为当前文件原字节摘要。未删除或弱化类型、路径、计数与历史断言。

本轮两个局部实现发现 R1/R2 已关闭，限定源码与受保护输入维护无未关闭阻断。全回归、Docker 与入口最终状态由测试和主代理分别留存后再记录；本节不将其尚未复核的结果写成实际执行。

## 7. 独立测试证据与 Docker 上下文复核

已读 [测试报告](../test-reports/continuation-testing-2026-12-16.md)，并复算目标、unit、最终 spec、最终 M0、主机 Docker 合同五组原始输出摘要及元数据，全部匹配、执行窗口输入前后稳定。实际结果分别为 16/16、1031/1031、764/764、M0 354 OK / 1 warning / 0 failures、主机 Docker 合同 12/12；均 exit 0。目标与 unit 后六 guard 的限定维护与记录一致；最终 spec/M0 的 14 项输入与当前字节匹配。唯一 M0 warning 是 32 项未来计划路径缺失，静态计数不是业务覆盖率。

Docker 上下文及其合同测试相对基线只增加 19 个精确证据路径：16 份本轮原始测试输出/元数据、1 份库存维护记录、2 份 v10。递归拒绝规则保持，未扩大为通配证据放行；合同测试同名清单逐项对应。实际 Docker build/run 由主代理执行并另记，本审查不把主机合同 12/12 写成实际容器运行。

当前限定结论：两个实现发现和技术规格问题已关闭，独立回归证据及上下文维护无未关闭阻断。当前阶段、完整业务 AC/trace、真实平台、UAT 与生产验收保持前述限制。
