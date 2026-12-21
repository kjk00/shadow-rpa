# M1 首切片受控浏览器边界环境就绪探测（2026-12-15）

状态：**环境 Ready（仅允许行为测试与 Red 观察）；实现未开始，切片未通过**。第 1–4 节记录首轮环境探测（当次未安装依赖、未修改仓库）；第 5 节补录按 [ADR-0046](../adr/0046-m1-browser-dependency-and-sandbox-decision.md) 完成的依赖固定、项目浏览器安装与默认 sandbox 复核结果；第 6 节补录 [ADR-0047](../adr/0047-m1-browser-isolated-environment.md) 隔离容器默认 sandbox/全通道网络隔离实测、独立复核、B01–B15 行为测试 Red 与 [ADR-0048](../adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md) fixture v2 修订结果。本报告不宣称实现、行为测试通过、切片通过、业务批准或生产放行。

依据 [M1 受控浏览器边界计划](../test-plans/m1-controlled-browser-boundary-v1.md) 第 4 节、[ADR-0004](../adr/0004-slice-readiness.md)、[ADR-0043](../adr/0043-m0-baseline-acceptance-and-m1-entry.md) 与 [ADR-0044](../adr/0044-m0-trace-migration-and-technical-exit.md)。固定页面规格仍为 [controlled-browser-v1.json](../test-fixtures/controlled-browser-v1.json) 的 `controlled-orders-v1`。

## 1. 实际执行与身份

| 执行 | UTC 时间窗 | 退出码 | 证据 |
| --- | --- | --- | --- |
| `.venv/bin/python -B docs/test-reports/evidence/m1-browser-env-probe-2026-12-15.py` | 2026-12-15T02:57:29.871936+00:00 至 02:57:32.090560+00:00 | 0 | [phase-01 JSON](evidence/m1-browser-env-probe-2026-12-15.json)，SHA-256 `38e152756fe21b8e7306cca347429ae77adf5c563552b18e98957d29dc03b4a0`；[脚本](evidence/m1-browser-env-probe-2026-12-15.py) |
| `.venv/bin/python -B docs/test-reports/evidence/m1-browser-env-probe-2026-12-15-02.py` | 2026-12-15T02:58:01.940607+00:00 至 02:58:02.770843+00:00 | 0 | [phase-02 JSON](evidence/m1-browser-env-probe-2026-12-15-02.json)，SHA-256 `da19775802519767cc48127ac87c8a78eb3481dce14e1a9a17e5b92583763c04`；[脚本](evidence/m1-browser-env-probe-2026-12-15-02.py) |

探测脚本只读取环境、临时绑定 loopback 端口并在自有临时目录启动诊断进程；结束后关闭监听并删除临时 profile（phase-01 与 phase-02 的 `temp_profile_removed` 均为 true）。未修改仓库源码、测试、依赖或配置。

## 2. 环境事实

| 项目 | 当次实测 | 结论 |
| --- | --- | --- |
| 项目虚拟环境 | Python 3.12.15（`.venv/bin/python`），macOS 15.7.7 arm64 | 与既有 S1/S3 切片一致 |
| Poetry | `~/.local/bin/poetry` 版本 2.5.1；不在 PATH；`poetry check --lock` 输出 `All set!`、exit 0 | 锁文件与声明一致 |
| 依赖声明 | `pyproject.toml` 仅声明 `jsonschema (==4.26.0)`、`referencing (==0.37.0)`；`playwright` 未声明；锁 SHA-256 `de0b880f1c193cb21ae05b00a0a0819acefe5bdec5db30c618856074a4ec7bc5` | 项目环境不含浏览器自动化绑定 |
| Playwright Python 包 | `importlib.util.find_spec("playwright")` 在项目 `.venv` 返回 None | **阻塞**：无项目绑定的 Playwright 运行时 |
| 共享浏览器缓存 | `~/Library/Caches/ms-playwright/` 存在 `chromium-1255`、`chromium_headless_shell-1255`，均为 Google Chrome for Testing 159.0.8154.6；`.links` 指向另一本地项目环境，不是本仓库 `.venv` 或依赖锁 | 仅本机共享缓存事实，不能作为项目合格浏览器来源 |
| 系统浏览器 | `/Applications/Google Chrome.app` 版本 159.0.8154.59 | 非项目依赖，不能作为本切片 Ready 证据 |
| IPv4 loopback 原语 | 127.0.0.1 临时端口绑定、HTTP GET 返回 200 且标记匹配、关闭后连接被拒 | 平台原语 passed，不是浏览器证据 |
| IPv6 loopback 原语 | ::1 临时端口绑定、HTTP GET 返回 200 且标记匹配、关闭后连接被拒 | 平台原语 passed，单独记录，不由 IPv4 推断 |
| 共享缓存 Chromium 默认启动 | `chrome-headless-shell --headless --disable-gpu --dump-dom` 对 127.0.0.1/::1 均 exit -5；输出 `sandbox initialization failed: Operation not permitted`、GPU 进程退出 | 当前执行环境拒绝默认 Chromium sandbox；非项目合格证据 |
| 共享缓存 Chromium 诊断性 `--no-sandbox` 启动 | phase-02 仅作诊断：IPv4/IPv6 均 exit 0、导航到受控 loopback 页并输出标记、临时 profile 删除、监听关闭 | **非合格本机观察**；`--no-sandbox` 削弱浏览器隔离，未经实现 ADR 决策不得作为边界配置 |

phase-02 的 `--no-sandbox` 观察只说明共享缓存二进制在当前机器可被手工启动，不证明 Playwright 控制、上下文隔离、网络策略或清理策略；不能据此把任何 B01–B15 场景标为通过。

## 3. 未执行与阻塞项

以下均 **not_run / blocked**，没有用 mock、内存 HTTP 或空脚本替代：

- **项目依赖与浏览器来源**：项目 `.venv` 无 `playwright` 包，`pyproject.toml`/`poetry.lock` 未声明；没有经本项目锁与兼容验证的 Chromium 修订/来源。
- **受控浏览器运行上下文**：Playwright 启动、独立临时 profile、精确 origin 策略、策略先于首次导航生效均未实测。
- **网络隔离**：DNS/连接前拒绝、外部保留域名/地址负例、service worker、WebSocket、后台流量、重定向/下载/新窗口均未验证；当前也没有选定并实测的隔离执行环境组合。
- **页面探针与 fixture 场景**：B01–B15 全部仍 planned/not_run；会话失效、选择器漂移、真零、iframe/延迟加载、分页结束等未执行。
- **实现合同**：尚无 M1 浏览器边界实现 ADR 冻结精确 Python 接口、严格输入类型、错误码、页数/时间/资源预算、取消/时间接缝与并发所有权。
- **环境安全决策**：默认 Chromium sandbox 在当前执行环境被拒绝；是否允许某种受控启动参数、是否需要不同隔离执行环境，必须由实现 ADR/环境决策明确，不能默认采用 `--no-sandbox`。

## 4. 结论与下一步

**结论：M1 首切片环境 Ready 验证未通过，仍为 blocked/not Ready。** 本轮仅完成真实环境探测并保留阻塞证据；未安装依赖、未创建基础设施、未编写业务测试或实现、未提交。

要进入行为 Red，需按顺序完成并独立复核：

1. 决策并授权项目依赖变更：在 `pyproject.toml`/`poetry.lock` 固定 Playwright 版本并取得项目合格 Chromium 来源/修订；记录实际安装与兼容结果（本轮未执行）。
2. 冻结 M1 浏览器边界实现 ADR：精确 API 签名、错误类别、预算/时间/取消接缝、run/handle 所有权、启动参数与 sandbox 要求、网络隔离机制组合及清理合同。
3. 实测真实 Playwright + Chromium 启动/导航、独立 profile、loopback 导航、DNS/连接前拒绝及 service worker/WebSocket/后台通道隔离，保留可观测证据与脱敏输出。
4. 由测试与审查角色确认 Ready 后，再按 [计划](../test-plans/m1-controlled-browser-boundary-v1.md) 编写缺失行为测试并观察真实 Red；当前不开放实现。

完整业务 AC/trace 状态不变：3 项 M0 静态 passed、39 项业务 planned/not_run；本报告不升级任何业务 AC、M1 整体 Ready、商家 UAT 或生产验收。

## 5. 后续执行：ADR-0046 依赖与项目浏览器决策结果（2026-12-15）

本节补录 [ADR-0046](../adr/0046-m1-browser-dependency-and-sandbox-decision.md) 决策 1–3 的实际执行结果；第 1–4 节的首轮探测事实保留为历史记录。完整命令、输入摘要与执行细节见 ADR-0046 第 4 节。

| 执行 | UTC 时间窗 | 退出码 | 证据与结果 |
| --- | --- | --- | --- |
| `PLAYWRIGHT_BROWSERS_PATH=0 .venv/bin/python docs/test-reports/evidence/m1-browser-env-probe-2026-12-15-03.py` | 2026-12-15T03:10:34.882685+00:00 至 03:10:37.604550+00:00 | 0 | [phase-03 JSON](evidence/m1-browser-env-probe-2026-12-15-03.json)，SHA-256 `110e74301caadf190ff44eab2016f2ccd9ba84688c22864a742faae646419459`；[脚本](evidence/m1-browser-env-probe-2026-12-15-03.py) |
| `PLAYWRIGHT_BROWSERS_PATH=0 .venv/bin/python docs/test-reports/evidence/m1-browser-env-probe-2026-12-15-04.py`（请求绕过工具命令沙箱的宿主复核） | 2026-12-15T03:16:32.866029+00:00 至 03:16:34.405376+00:00 | 0 | [phase-04 JSON](evidence/m1-browser-env-probe-2026-12-15-04.json)，SHA-256 `bde1422dc74d19920664b28623aedd49334e4970adcc6ceb741b5f926b348afe`；[脚本](evidence/m1-browser-env-probe-2026-12-15-04.py) |

已解除的首轮阻塞：

- **项目依赖**：可选 Poetry `agent` 组固定 `playwright==1.66.0`（`pyproject.toml` SHA-256 `9ac4ed3db229e30e6b6b5e602fb0f445c64637b4835d917968a04e95891f9c80`，`poetry.lock` SHA-256 `c9e18fe1e2ee3359fcf390c18f4517dd21d8e80e623bf475261237e97c163446`）；`poetry check --lock` 输出 `All set!`、exit 0；`poetry install --with agent` 安装 `playwright 1.66.0` 与 `greenlet 3.5.6` 到项目 `.venv`，`main` 组与 `Dockerfile` 的 `--only main` 不变。
- **项目合格 Chromium 来源**：使用 `PLAYWRIGHT_BROWSERS_PATH=0 .venv/bin/python -m playwright install chromium` 安装到项目 `.venv` 内的 Playwright `.local-browsers/`，得到 `chromium-1259`、`chromium_headless_shell-1259`、`ffmpeg-1013`（均有 `INSTALLATION_COMPLETE`）；可执行文件版本为 `Google Chrome for Testing 160.0.8195.19`，摘要见 ADR-0046 第 4.1 节。安装命令末尾因当前环境拒绝删除空锁目录 `__dirlock` 而报告 `Failed to install browsers`，该空目录残留且当前无法删除；升级/重装前需在不受限宿主清理，已安装浏览器的运行不受影响。
- **回归检查**：安装后首次规格测试因静态链接检查扫描到 `.venv` 内 Playwright 自带文档的示例链接而失败 1 项；仅在 `tests/spec/test_m0_static_checks.py::test_markdown_relative_links_exist` 增加 `.venv` 排除（与既有 JSON 扫描边界一致），未改业务断言。复跑规格 764/764、单元 974/974 通过，`tools/check_m0.py` 为 304 OK / 1 条预期 warning / 0 failure，`git diff --check` exit 0；该测试文件变更已单列于 ADR-0046 第 4.1 节供独立复核。

仍未通过的阻塞：

- **默认 sandbox**：`chromium.launch()` 的 Playwright 默认行为（`chromium_sandbox=False`，即 `--no-sandbox`）虽可通过 loopback 导航，但属非合格诊断；显式 `chromium_sandbox=True` 在 `Browser.new_page` 报 `Target crashed`，直接运行项目 headless shell 默认 sandbox exit -5 并输出 `sandbox initialization failed: Operation not permitted`。在请求绕过工具命令沙箱的宿主复核（phase-04）中结果相同，`sandbox_verified=false`。按 ADR-0046 第 2 节第 3 条，M1 首切片保持 blocked/not Ready，不以 `--no-sandbox` 绕过。
- **网络隔离**：DNS/连接前拒绝、service worker、WebSocket、后台流量、重定向/下载/新窗口通道仍未实测。
- **实现合同**：ADR-0045 已于 2026-12-15 经独立审查 r1、r2、r3、r4 修订至 r5 后冻结（[复审 r5](../reviews/m1-browser-boundary-contract-2026-12-15-r5.md) 无阻断并建议冻结）；冻结仅针对合同文本，不改变环境 blocked/not Ready。
- **行为测试**：B01–B15 仍全部 planned/not_run，未编写测试、未观察行为 Red、未新增 `src`。

**结论更新：依赖与项目浏览器来源阻塞已解除，实现合同 ADR-0045 已冻结；默认 sandbox 阻塞在工具沙箱与宿主复核中均仍存在，M1 首切片保持 blocked/not Ready。** 下一步需在真正支持 Chromium 默认 sandbox 的宿主/隔离环境复核，随后实测全通道网络隔离；环境 Ready 后再按冻结的 ADR-0045 与计划编写 B01–B15 行为测试并观察有效 Red。完整业务 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run。

## 6. 后续执行：ADR-0047 隔离环境实测与 ADR-0048 fixture v2 修订（2026-12-15）

本节补录环境阻塞解除与行为测试 Red 结果；第 1–5 节保留历史记录。

- **隔离环境与默认 sandbox**：按 [ADR-0047](../adr/0047-m1-browser-isolated-environment.md) 在 Docker Desktop 的 Linux 隔离容器（aarch64，Python 3.12.15，Poetry 2.5.1，项目锁 `playwright==1.66.0`，Playwright 自身安装的 Chromium 1259 / `Google Chrome for Testing 160.0.8195.19`）中，使用 `--network none --read-only --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges:true --security-opt seccomp=unconfined` 运行；`chromium_sandbox=True` 成功启动并导航，进程 cmdline 未出现 `--no-sandbox`。Docker 默认 seccomp 下同一启动失败（`No usable sandbox`/`Target crashed`），故 `seccomp=unconfined` 的必要取舍与补偿隔离已在 ADR-0047 记录。
- **全通道网络隔离实测**：探针 [脚本](evidence/m1-browser-network-isolation-probe-2026-12-15.py) / [结果 JSON](evidence/m1-browser-network-isolation-probe-2026-12-15.json)（SHA-256 `2f076b8e8116457ee3486da90029f25f58114b0ff73315e2193ee7f827be176f`）14 项检查全 true：允许精确 origin 导航与同源 iframe 正常；外部子资源、iframe、WebSocket、service worker、后台 fetch、外源重定向、下载、弹窗全部被拒/取消/不逃逸；本地 DNS 计数器 0 包、禁止 loopback 端口 0 请求。执行时间窗 2026-12-15T03:54:22.964171+00:00 至 03:54:30.021207+00:00，镜像配方与 DNS 配置摘要见 ADR-0047 第 3/4 节。
- **独立复核**：[环境复核报告](../reviews/m1-browser-environment-2026-12-15.md)（SHA-256 `8b0e9f70bf294447142f4303843c8c714aaf3c0a740f684ed616614111cdc84f`）结论 0 阻断，同意环境 Ready（仅允许编写行为测试并观察 Red）。
- **行为测试与 Red**：按 ADR-0045 §9 与测试计划编写 [tests/browser/test_controlled_store_adapter.py](../../tests/browser/test_controlled_store_adapter.py)（33 项）与 [tests/security/test_restricted_execution.py](../../tests/security/test_restricted_execution.py)（13 项），合计 46 项；在目标模块 `shadow_rpa.browser.boundary` 不存在时运行得到 46 failures / 0 errors，均为明确的缺失目标模块 Red（非依赖/权限/导入错误）。证据见 [Red 输出](evidence/m1-browser-boundary-red-2026-12-15.txt)（SHA-256 `5e7d090be01d50ad3de0b7f86d7ded834c54bc53b2302cb3a2de7c9150b3d8f5`）与 [元数据](evidence/m1-browser-boundary-red-2026-12-15.metadata.json)；在 ADR-0047 隔离容器内（`--network none --read-only --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges:true --security-opt seccomp=unconfined`，挂载只读源码/测试/fixture）复跑同样为 33+13 failures / 0 errors，证据见 [容器 Red 输出](evidence/m1-browser-boundary-red-container-2026-12-15.txt)（SHA-256 `91c78ac8fa247de7184f6055e067009ce7b7bfff4e6c74504b38c224712ce1ae`）与 [元数据](evidence/m1-browser-boundary-red-container-2026-12-15.metadata.json)。
- **fixture/ADR 修订**：[ADR-0048](../adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md) 与 [controlled-browser-v2.json](../test-fixtures/controlled-browser-v2.json) 补充 10 个固定触发 case（缺结束标志、iframe/子资源/WebSocket/service worker/后台 fetch、同源与歧义重定向、下载、弹窗）及私有测试故障注入接缝 `shadow_rpa.browser._faults`（bind/启动/清理故障与 `max_browser_processes` 确定性触发）；[v2 复核报告](../reviews/m1-browser-boundary-v2-2026-12-15.md) 结论 0 阻断并同意冻结。v2 行为测试已随上述 46 项编写并处于 Red；B11 DSL/适配器/发行配置完整注入路径仍按 ADR-0048 由对应后续切片验收，不在边界 v2 宣称覆盖。
- **当前结论**：M1 首切片环境 Ready；B01–B15 行为测试已编写并观察到有效 Red；尚未新增 `src/shadow_rpa/browser/boundary.py` 实现或 `_faults`，未进入 Green；部分覆盖子项已由 ADR-0048/fixture v2 规格修订，仍需限定授权实现与后续验收。完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run；不构成 M1 首切片通过、业务批准或生产放行。

## 7. 后续执行：受控浏览器边界实现与 Green（2026-12-15）

本节补录第 6 节之后受控浏览器边界实现与测试结果；第 1–6 节保留历史记录。

- **实现**：新增 `src/shadow_rpa/browser/` 下 `boundary.py`、`_network.py`、`_fixture.py`、`_faults.py` 与空包根 `__init__.py`，实现 ADR-0045 r5 的 16 个公开符号与 ADR-0048 v2 fixture/故障注入接缝。
- **行为测试 Green**：在 ADR-0047 隔离容器内运行 46 项行为测试，`tests/browser` 33/33、`tests/security` 13/13 全部通过，证据见 [容器 Green 输出](evidence/m1-browser-boundary-green-container-2026-12-15.txt)（SHA-256 `d113711d7c3707613ee5b06435c63ecbbd3003aaaef0faea2a2a7c7b91691a02`）与[元数据](evidence/m1-browser-boundary-green-container-2026-12-15.metadata.json)。
- **主机回归**：`tests/unit` 974/974、`tests/spec` 764/764、`tools/check_m0.py` `SUMMARY ok=312 warnings=1 failures=0`、`poetry check --lock` `All set!`、`git diff --check` 均通过；6 个历史规格守卫按既有 successor 模式新增 v4 受保护输入清单（历史清单保留）。详见[实现与 Green 记录](m1-browser-boundary-implementation-2026-12-15.md)。
- **当前结论**：受控浏览器边界 v1+v2 覆盖子集实现 Green；独立实现审查尚未完成，切片未宣布通过；B11 DSL/适配器/发行配置完整注入路径、完整 M1 闭环、业务批准与生产验收仍未完成。完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。

## 8. 独立审查问题修复与复测补录（2026-12-16）

本节接续第 7 节，记录独立实现审查后的修复与复测；第 1–7 节保留历史记录。

- **独立审查**：[审查报告](../reviews/m1-browser-boundary-implementation-2026-12-16.md)（SHA-256 `f725e63c9cb6d024e2aae791af634b0d02097409842457123620f37486591df4`）结论为 1 项阻断（B1 清理将僵尸子进程判为存活，直接容器运行 `tests/browser` 8/33 失败）、5 项需修订（R1–R5）、5 项非阻断（N1–N5），不建议接受实现 Green。
- **修复前 Red**：记录直接容器运行既有 Red（33 项 8 failures，[输出](evidence/m1-browser-boundary-direct-red-2026-12-16.txt) SHA-256 `8cf8997c…`）；补充 R1–R5 行为测试后用临时还原源码观察 Red（browser 36 项 3 failures/27 errors、security 13 项 6 failures，[browser](evidence/m1-browser-boundary-r1-r5-red-browser-2026-12-16.txt)、[security](evidence/m1-browser-boundary-r1-r5-red-security-2026-12-16.txt) 与[元数据](evidence/m1-browser-boundary-r1-r5-red-2026-12-16.metadata.json)）。
- **修复**：修复 B1（`/proc/<pid>/stat` 死亡态识别）、R1（密封类型复制/序列化抛 `TypeError`）、R2（规范化期望 URL 比较）、R3（超时优先返回 `BOUNDARY_TIME_BUDGET_EXCEEDED`）、R4（IANA 特殊用途前缀拒绝与 `2000::/3` 限定）、R5（`open_page` 与导航操作后复核）以及 N2、N5；N1/N3/N4 保留为后续改进项。
- **行为测试 Green**：在 ADR-0047 隔离容器内以直接 `python` 与 `sh -c` 包装两种方式复测，`tests/browser` 36/36、`tests/security` 13/13 全部通过（直接 browser [输出](evidence/m1-browser-boundary-green-container-direct-2026-12-16.txt) SHA-256 `031d9870…`；直接 security [输出](evidence/m1-browser-boundary-green-container-direct-security-2026-12-16.txt) SHA-256 `a8c1c614…`；包装 [输出](evidence/m1-browser-boundary-green-container-wrapper-2026-12-16.txt) SHA-256 `c6e6d1b4…`；[元数据](evidence/m1-browser-boundary-green-container-2026-12-16.metadata.json) SHA-256 `8168b5e7…`）。
- **主机回归**：`tests/unit` 974/974、`tests/spec` 764/764、`tools/check_m0.py` `SUMMARY ok=318 warnings=1 failures=0`、`poetry check --lock` `All set!`、`git diff --check` 通过（[元数据](evidence/m1-browser-boundary-review-green-host-2026-12-16.metadata.json) SHA-256 `f472a3b2…`）。6 个历史规格守卫按既有 successor 模式新增 v5 受保护输入清单，历史清单与证据保留。详见[修复与复测记录](m1-browser-boundary-review-fixes-2026-12-16.md)。
- **当前结论**：阻断项与需修订项已修复且复测通过；独立复核尚未完成，切片仍未宣布通过；B11 DSL/适配器/发行配置完整注入路径、完整 M1 闭环、业务批准与生产验收仍未完成。完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。

### 8.1 独立复核补录

- **独立复核**：[复核报告](../reviews/m1-browser-boundary-review-fixes-2026-12-16.md)（SHA-256 `a5e615eabcc9e1255d96f4eaeee454451d40304b7266ae3192edc99ad5675f80`）结论为 0 阻断、0 需修订、5 项非阻断观察，同意接受“受控浏览器边界 v1+v2 覆盖子集实现 Green”。
- **独立复测**：在 ADR-0047 隔离容器内直接以 `python` 为入口运行 `tests/browser` 36/36、`tests/security` 13/13 通过无 skip；主机 `tests/unit` 974/974、`tests/spec` 764/764、`tools/check_m0.py` `ok=318 warnings=1 failures=0`、`poetry check --lock` `All set!`、`git diff --check` 通过；证据、元数据、v5 清单与历史哈希一致。
- **当前结论**：受控浏览器边界 v1+v2 覆盖子集实现 Green 已获独立复核确认；仍不构成 M1 首切片完整通过、B11 DSL/适配器/发行配置完整注入路径验收、完整 M1 闭环、业务批准或生产验收。保留非阻断项（N1 含 `object.__new__` 旁路、N3、N4 及复核新增观察）供后续改进；完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。

## 9. 后续执行：M1 有界订单采集与标准映射实现与 Green（2026-12-16）

本节补录第 8 节之后 ADR-0043 §5 第 2 项候选切片“有界采集与标准映射”的规格冻结、Red/Green 与实现；第 1–8 节保留历史记录。

- **规格冻结**：ADR-0049 与配套测试计划经独立规格审查三轮（[r1](../reviews/m1-bounded-order-collection-spec-2026-12-16.md) 5 阻断/7 需修订 → [r2](../reviews/m1-bounded-order-collection-spec-2026-12-16-r2.md) 1 阻断/3 需修订 → [r3](../reviews/m1-bounded-order-collection-spec-2026-12-16-r3.md) 0 阻断/0 需修订同意冻结）。冻结文件：`docs/adr/0049-m1-bounded-order-collection-contract.md`（SHA-256 `61a4eb13…`）、`docs/test-plans/m1-bounded-order-collection-v1.md`（SHA-256 `0f953811…`）。
- **实现**：新增空包根 `src/shadow_rpa/collection/__init__.py` 与 `src/shadow_rpa/collection/bounded.py`（SHA-256 `6e9c58fe…`），公开 5 符号（`CollectionBudget`、`CollectionRequest`、`SourceRows`、`CollectionResult`、`collect_bounded_orders`），复用边界 `BoundaryRun` 与领域 `normalize_order`，不访问数据库/网络/CLI/DSL，不关闭调用方 `BoundaryRun`。
- **行为测试与 Red/Green**：新增 `tests/collection/test_bounded_order_collection.py`（27 项，SHA-256 `87bb201d…`），在隔离容器观察目标模块缺失 Red（27 failures/0 errors，初始与最终测试文件版本各一次，[初始输出](evidence/m1-bounded-order-collection-red-2026-12-16.txt) `ce269eb1…`、[最终输出](evidence/m1-bounded-order-collection-red-final-2026-12-16.txt) `3f8a7b53…`）。实现后在 ADR-0047 隔离容器直接 `python` 与 `sh -c` 包装两种方式复测：collection 27/27、browser 36/36、security 13/13 全部 OK 无 skip（[容器元数据](evidence/m1-bounded-order-collection-green-container-2026-12-16.metadata.json) `0cab7314…`）。
- **主机回归**：`tests/unit` 974/974、`tests/spec` 764/764、`tools/check_m0.py` `SUMMARY ok=323 warnings=1 failures=0`、`poetry check --lock` `All set!`、`git diff --check` 通过（[主机元数据](evidence/m1-bounded-order-collection-green-host-2026-12-16.metadata.json) `62aecbb8…`，`inputs_stable=true`）。6 个历史规格守卫按既有 successor 模式新增 budget/handoff v6 受保护输入清单（`7a4b4110…`、`b235bff0…`），v5 及更早清单与历史证据保留。详见[实现与 Red/Green 记录](m1-bounded-order-collection-implementation-2026-12-16.md)。
- **未运行与不宣称**：`COLLECTION_CLOCK_INVALID` 与探针一致性防御分支标 `not_run`；真实商家/DOM/DSL/MySQL/receipt/CLI/控制面摄取/生产验收未覆盖；独立实现复核尚未完成，切片未宣布通过。完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。

### 9.1 独立复核问题修复补录（2026-12-16）

- **独立复核**：[报告](../reviews/m1-bounded-order-collection-implementation-2026-12-16.md)（SHA-256 `e232e202e4b14a26a22ab891ed941434b664be3e57aba48d91ef6cd992a9c86c`）发现阻断 1 项（B-01：`page_url` 返回后缺少取消/时钟/总预算复核）、需修订 1 项（N-01：实现记录表述与 C09 摘要）与 5 项非阻断观察，不同意接受实现 Green。
- **修复前 Red**：新增 2 项 `page_url` 后复核确定性回归测试，隔离容器直接运行 29 项，`FAILED (failures=2)`、0 errors（[输出](evidence/m1-bounded-order-collection-review-fix-red-2026-12-16.txt) `ce249b0b…`，[元数据](evidence/m1-bounded-order-collection-review-fix-red-2026-12-16.metadata.json) `7e7397d6…`）。
- **修复与 Green**：`bounded.py` 在 `page_url` 返回后先复核取消/时钟/总预算再解释结果与调用 `open_page`（新哈希 `062f55d4…`）；隔离容器直接 `python` 与 `sh -c` 包装复测 collection 29/29、browser 36/36、security 13/13 通过（[元数据](evidence/m1-bounded-order-collection-review-fix-green-container-2026-12-16.metadata.json) `57c121ef…`）；主机 unit 974、spec 764、M0 `ok=328 warnings=1 failures=0`、poetry、diff-check 通过（[元数据](evidence/m1-bounded-order-collection-review-fix-green-host-2026-12-16.metadata.json) `8ff0c3a0…`）。6 个规格守卫按 successor 模式新增 v7 清单（`e9909e79…`、`b9ab27db…`），v6 及更早保留。详见[修复与复测记录](m1-bounded-order-collection-review-fixes-2026-12-16.md)。
- **当前结论**：B-01 与 N-01 已处置，重新独立复核尚未完成，切片仍未宣布通过；非阻断观察保留待后续改进；完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。

### 9.2 第二轮独立复核补录（2026-12-16）

- **独立复核 r2**：[复核报告](../reviews/m1-bounded-order-collection-implementation-2026-12-16-r2.md)（SHA-256 `c24846a6d62ce85825328f00e95cccb57aee371aee28353eb1b06ddc6259e3f4`）结论为 0 阻断、0 需修订、7 项非阻断观察（保留上一轮 5 项 + 新增 2 项），同意接受“有界订单采集与标准映射本地合成子集实现 Green”。B-01 已按 ADR-0049 r3 §3.3 在 `page_url` 返回后、解释结果与调用 `open_page` 前补齐取消 > 时钟非法 > 总预算复核；N-01 已关闭。
- **独立复测**：隔离容器直接以 `python` 为入口复跑 collection 29/29（两次）、browser 36/36、security 13/13 通过无 skip；主机 `tests/unit` 974/974、`tests/spec` 764/764、`tools/check_m0.py` `ok=329 warnings=1 failures=0`（与记录 328 的差异经核实为文档补录与 metadata 后续写入）、`poetry check --lock`、`git diff --check` 通过；证据、metadata、v7 清单链与历史哈希一致。
- **当前结论**：有界订单采集与标准映射本地合成子集实现 Green 已获独立复核确认；仍不构成 M1 完整通过、B11 完整注入路径验收、CLI/MySQL/receipt 闭环、控制面摄取、业务批准或生产验收。保留非阻断观察 7 项供后续改进；完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。

## 10. 后续执行：M1 控制面订单摄取与 MySQL 持久化合同实现与 Green（2026-12-16）

本节补录第 9 节之后 ADR-0043 §5 第 3 项“控制面摄取与 CLI 整合”的第一子切片“控制面订单摄取端口与 MySQL 持久化合同”（子切片 3a）；第 1–9 节保留历史记录。

- **规格冻结**：[ADR-0050](../adr/0050-m1-control-plane-order-ingestion-contract.md) r4（SHA-256 `04247bc21d3682c0bed22f4903af67bcfa8ff63f0fa3512c35e19c171b48cce5`，r3 独立规格审查 0 阻断冻结、r4 勘误复审 0 阻断、0 需修订、5 非阻断）与[测试计划](../test-plans/m1-control-plane-order-ingestion-v1.md) r4（SHA-256 `d4159ed0f2376b7f8cdc28a9b4fca2ab1ea01cd9eeba9fe21c2090a3bcba25b7`）；环境与依赖决策 [ADR-0051](../adr/0051-m1-mysql-environment-and-dependency-decision.md) r2（SHA-256 `b7aa616693483c55e6efc4ffa971331ad3d10f4f1d5b544795bab2db4ee24d5d`）固定 `mysql:8.4` digest `sha256:a81d043930e51745522bd5c430961cf8286f0a23f0a9a2a6e0108f7ea71b0902`（MySQL 8.4.13）与可选 Poetry `control` 组 `PyMySQL==1.2.4`、`cryptography==51.0.1`（传递锁定 `cffi==2.1.1`、`pycparser==3.12`），不进入 `main`、`Dockerfile` 保持 `--only main`。ADR-0051 r2 独立环境复核（[报告](../reviews/m1-mysql-environment-2026-12-16-r2.md)，SHA-256 `cc441e514b62b0872043b3141db99ce3cb12d8bec8bb6400f99533414ed66fcd`）结论 0 阻断、2 需修订、3 非阻断，同意确认环境 Ready 与依赖决策；其 2 项记录层勘误（ADR §1 写锁等待 1.003s 而探针 JSON 为 1.002s；探针 metadata 脱敏端口写 49818 而 JSON 为 50134）按“历史证据/决策文件原字节保留”原则显式留档，不改写 ADR-0051 r2 或探针 metadata。
- **实现**：新增空包根 `src/shadow_rpa/control/__init__.py`（0 字节，`e3b0c442…`）与 `ingestion.py`（`53506d5a…`，公开 6 符号）、`mysql_store.py`（`3a0a737c…`，公开 5 符号）、非公开 `migrations.py`（`ad0b25f8…`，7 张 InnoDB/`utf8mb4_bin` 表与校验和迁移）。`ingestion` 仅标准库 + `shadow_rpa.domain`；驱动仅在 `mysql_store._load_driver()` 函数内懒加载，缺失时 `apply_migrations` 抛 `MigrationError("MIGRATION_FAILED", ...)`、`ingest` 返回 `INGESTION_STORAGE_FAILED`；SQL 全参数化，无 `eval`/`exec`/`subprocess`/`os.environ`。
- **行为测试与 Red/Green**：新增 `tests/unit/test_order_ingestion_contract.py`（U01–U08，8 项，`61e88b2d…`）与 `tests/integration/test_mysql_business_idempotency.py`（M01–M19、M21，20 项，`ffb525f7…`）。在 `src/shadow_rpa/control` 不存在时于主机观察单元 Red（8 failures/0 errors，`a908ca6b…`）与真实 MySQL 8.4.13 隔离容器观察集成 Red（20 failures/0 errors，`f7125a4c…`），均为显式目标模块缺失 Red。实现后在相同 digest 的隔离 MySQL 容器运行集成 20/20 OK（16.926s，无 skip，`2848a1af…`，metadata `ae4fbbd9…`）；宿主机编排脚本对同一容器执行 `docker stop`/`docker start` 验证 M20 重启持久性（重启后 6 张业务表快照逐字节一致、同 key 重放同 `receipt_id` 且 `created_new_receipt=False`、同 batch 新 key 复用预算保持 1、新 batch 预算连续 1→2；7 项检查全 true，输出 `a021f77c…`，metadata `da9a72be…`，容器无残留）。
- **主机回归**：`tests/unit` 982/982、`tests/spec` 764/764、`tools/check_m0.py` `ok=338 warnings=1 failures=0`（复核/收尾复跑为 `ok=339`，差异为 green-host metadata JSON 在 m0 后生成新增解析计数）、`poetry check --lock` `All set!`、`git diff --check` 通过；无驱动 shim 下模块导入、`apply_migrations` 返回 `MIGRATION_FAILED`、新单元 8/8 与全单元 982/982 通过；`poetry install --only main --dry-run` 仅解析既有 6 个主依赖包（[主机元数据](evidence/m1-control-plane-order-ingestion-green-host-2026-12-16.metadata.json)，`a797f396…`）。既有 `tests/collection`、`tests/browser`、`tests/security` 本轮未复跑（未改动相关源码，受保护输入逐文件哈希与精确 `src` 断言通过）。
- **受保护输入**：6 个规格守卫按既有 successor 模式新增 budget/handoff v8 清单（`8b7f19d0…` 67 条/30 `exact_src_files`；`5e31fa2d…` 53 条/30 `exact_src_files`），4 个内嵌 `PROTECTED_INPUTS` 条目数 38/29/37/35→42/33/41/39，budget 长度断言 63→67、safety 长度断言 29→33；v6/v7 及更早清单与历史证据原字节保留，未删除断言或跳过测试。
- **独立实现复核**：[报告](../reviews/m1-control-plane-order-ingestion-implementation-2026-12-16.md)（SHA-256 `91f08f3094b491b059c439a1ece53e1322b246e04e4e9a33fc46b1f323b82b8f`）结论 0 阻断、4 需修订（R-01 Green MySQL 端口笔误、R-02 M20 时间窗、R-03 v8 `modified_sha256` 覆盖范围表述、R-04 环境 r2 复核待确认）、10 非阻断，同意接受“控制面订单摄取与 MySQL 持久化本地合成子集实现 Green”。R-01–R-03 已在[实现与 Red/Green 记录](m1-control-plane-order-ingestion-implementation-2026-12-16.md)（修订后 SHA-256 `d137b07bec94ce7e0b3d008c5ed7d85f189b13cc6f0010549dc329b6eda844ab`）中修订，R-04 由环境 r2 复核 0 阻断确认关闭。
- **未运行与不宣称**：`not_run` 子项（`INGESTION_COMMIT_UNKNOWN` 自动化注入、步骤 4 幂等缺回执、步骤 5 `entity != "order"`、预算 >1000、迁移中途 DDL 失败重跑、1213 二次死锁）与测试计划 r4 §4 一致；CLI 入口/参数/退出码/结构化输出/凭据组合（子切片 3b）、真实浏览器→MySQL 端到端、HTTP/FastAPI、认证/租户上下文、执行租约/fencing/stop/incident/step/事件/complete、receipt/persist 可信来源、products、真实平台、后台对账、备份恢复、容量或生产 MySQL 配置均未覆盖；不宣称完整 AC-EXEC-002-01、AC-DATA-001-01、AC-CLI-001-01、AC-DATA-002-01、B11、完整 M1 或生产验收。完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run；未创建 commit、未发布、未发送消息。

## 11. 后续执行：M1 无界面 CLI 组合根实现与 Green（2026-12-16）

本节补录第 10 节之后 ADR-0043 §5 第 3 项“控制面摄取与 CLI 整合”的子切片 3b：无界面 CLI 组合根与本地合成端到端闭环；第 1–10 节保留历史记录。

- **规格冻结**：[ADR-0052](../adr/0052-m1-cli-composition-and-ingestion-entry-contract.md) r2（SHA-256 `4b6c69c35abe98032acf8d2aceec420628862e0225fea3b53bfd344111d1dab4`）与[测试计划](../test-plans/m1-cli-composition-v1.md) r2（`a298400f1dd2caaa29507fe76cefee9cfc758d401593b47bd62453e67a33cf9d`），经独立规格 r1（0 阻断、12 需修订、14 观察）与 r2（0 阻断、R-01–R-12 关闭）复审后冻结。CLI 只组合已冻结的 browser/collection/control 边界，不访问驱动、浏览器私有模块或迁移实现。
- **实现**：新增空包根 `src/shadow_rpa/cli/__init__.py`（0 字节）与 `main.py`（复核修复后 SHA-256 `23ae1a409b25efcd2a62669f2f42aa5db23b95f95abcde2524829df73d7007b150a0712576550`）；固定 argv → env 类型 → 配置 → 源行 → 凭据 → 启动 → 采集 → close → 迁移/摄取 → 规范 JSON 输出阶段顺序，复核 R-02 后路径文本校验严格先于 env 类型检查。
- **行为测试与 Red/Green**：C01–C16 共 32 项主机单元 `32 failures/0 errors` 显式缺失模块 Red（`1df69af2…`）；E01–E16 共 16 项在隔离 Chromium + 真实 MySQL 8.4.13 上以最终测试字节 replay Red（`16 failures/0 errors`，`0f24d61b…`）。复核修复后 E2E `Ran 16 tests … OK`（`64d52fe5…`），主机 CLI 单元 32/32、全量 unit 1015/1015、spec 764/764、`check_m0.py` `ok=345 warnings=1 failures=0`、`git diff --check` 通过。
- **Docker checks**：首次运行因 opt-in 构建上下文缺少 v9 清单/Markdown 引用证据而失败（2 failures + 18 errors，容器内 M0 468 条缺失链接）。将 `.dockerignore` 改为 404 项显式证据放行后，`docker compose build checks` 与 `run --rm checks` 均退出 0：Unit 1015 OK、Spec 764 OK、`SUMMARY ok=195 warnings=1 failures=0`。宿主 `poetry check --lock` 无可执行文件，记 `not_run`；镜像 builder 的等价步骤随 build 成功执行。
- **受保护输入与复核**：v9 budget/handoff 清单追加 `m1_cli_composition_review_fix_successor`（新 SHA-256 `5cf02c46…`、`86c3e73e…`），条目数仍为 69/55、精确源码 32。独立实现复核原始结论 B=1、R=2、N=2；B-01（E2E Green 证据失败）由最终 green4 关闭，R-01（Red 与最终字节脱节）由 final-bytes replay 关闭，R-02（阶段顺序）与 N-01（argv 注解）已修复，N-02（受保护测试文件内冗余三元）保留为唯一非阻断观察。处置后 B=0、R=0、N=1。详见[实现报告](m1-cli-composition-implementation-2026-12-16.md)与[复核补记](../reviews/m1-cli-composition-implementation-2026-12-16.md#6-复核后处置补记主代理2026-12-16)。
- **当前结论**：M1 无界面 CLI 本地合成闭环实现 Green；仍不宣称完整 AC-CLI-001-01、B11、完整 M1 或生产验收。完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run；未创建 commit、未发布、未发送消息。
