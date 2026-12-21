# M1 首切片：受控浏览器边界测试计划 v1

状态：规格与未来测试设计，全部场景 planned/not_run；日期：2026-12-13。本文件不宣布实现Ready，不表示浏览器依赖、站点、网络隔离或测试已经存在。依据 [ADR-0004](../adr/0004-slice-readiness.md)、[ADR-0043](../adr/0043-m0-baseline-acceptance-and-m1-entry.md) 与 [ADR-0044](../adr/0044-m0-trace-migration-and-technical-exit.md)。

2026-12-15 关联合同：精确实现合同见 [ADR-0045](../adr/0045-m1-browser-boundary-contract.md)（已冻结 r5）；依赖与隔离环境决策见 [ADR-0046](../adr/0046-m1-browser-dependency-and-sandbox-decision.md)。该 ADR-0045 已按[独立审查 r1](../reviews/m1-browser-boundary-contract-2026-12-15.md)、[复审 r2](../reviews/m1-browser-boundary-contract-2026-12-15-r2.md)、[复审 r3](../reviews/m1-browser-boundary-contract-2026-12-15-r3.md)、[复审 r4](../reviews/m1-browser-boundary-contract-2026-12-15-r4.md) 修订为 r5 并由[复审 r5](../reviews/m1-browser-boundary-contract-2026-12-15-r5.md) 建议冻结后由主代理冻结，环境就绪仍为 blocked/not Ready（见[探测报告](../test-reports/m1-browser-environment-readiness-2026-12-15.md)）：已固定 `playwright==1.66.0` 并在项目 `.venv` 安装 Chromium 1259，但默认 sandbox 在工具沙箱与宿主复核中均被拒绝，网络隔离未实测；本计划全部场景保持 planned/not_run，未编写行为测试或实现。ADR-0045 §9 已给出 B01–B15 覆盖映射：B07/B08/B09/B10/B11/B13/B14 为部分覆盖，其余子项在本切片保持 not_run（例如缺结束标志、iframe/子资源/WebSocket/service worker/后台流量、同源重定向/下载/新窗口、DSL/适配器/发行配置注入、资源上限与故障注入子项），不得据此宣称完整覆盖 B08/B10/B11 等场景。ADR-0045 §9 同时明确 v1 通过定义：只有“覆盖”项可报告通过，部分覆盖中的 not_run 子项阻止宣称完整覆盖对应 B 编号或本切片完整通过，须由后续 fixture/ADR 修订补充后再单独 Ready/验收；安全环境前提不因行为覆盖缩减而降低。2026-12-15 后续：[ADR-0047](../adr/0047-m1-browser-isolated-environment.md) 在隔离容器中完成默认 Chromium sandbox 与全通道网络隔离实测并经独立复核，环境进入 Ready（仅允许行为测试与 Red 观察）；B01–B15 行为测试已按本计划与 ADR-0045 §9 编写（46 项）并观察到缺失目标模块的有效 Red，见[环境报告](../test-reports/m1-browser-environment-readiness-2026-12-15.md)第 6 节与 [Red 证据](../test-reports/evidence/m1-browser-boundary-red-2026-12-15.txt)；[ADR-0048](../adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md) 与 [controlled-browser-v2.json](../test-fixtures/controlled-browser-v2.json) 已补充部分覆盖子项的固定触发页面、观测合同与故障注入接缝，v2 测试同步处于 Red；实现尚未开始，切片未通过。

## 1. 需求与范围

主链：REQ-ADP-001 → AC-ADP-001-01 → T-ADP-001-01 的受控页面/浏览器边界子范围；关联 REQ-SEC-001 → AC-SEC-001-01 → T-SEC-001-01、REQ-ACC-001 → AC-ACC-001-01 → T-ACC-001-01、REQ-TEN-001 → AC-TEN-001-03 → T-TEN-001-03。后续完整采集、映射、持久化与CLI另行覆盖REQ-DATA-001/REQ-EXEC-002/REQ-CLI-001，不因本切片通过升级这些完整AC。

本切片准备并验证仅测试harness可创建的本机受控页面、真实Chromium生命周期和网络边界。固定事实来源为 [controlled-browser-v1.json](../test-fixtures/controlled-browser-v1.json) 的 `controlled-orders-v1`：三个合成订单、两页、同源iframe、延迟加载、真空页、失效会话及选择器漂移变体。首切片只核验这些页面可被独立观测和正确区分，尚不实现通用DSL解释器、订单采集器、来源见证、MySQL摄取、CLI、真实平台登录或远程人工接管。

## 2. 冻结的逻辑接口与权限边界

以下是供后续接口设计和黑盒测试使用的逻辑契约，不指定当前不存在的Python类名或包API。开始行为测试前，还须在实现ADR中冻结精确函数签名、严格输入类型/错误码、取消/时间接缝及并发所有权；本计划不是对这些未冻结源码接口的替代。

| 接缝 | 可信输入与来源 | 必须可观测的输出/约束 |
| --- | --- | --- |
| harness创建 | 固定fixture修订、枚举case_id；测试运行器生成run身份、可信租户/店铺测试scope和显式页数/总时限/资源上限；独占自有临时根 | 只绑定一个实际loopback地址的系统分配临时端口，交付精确origin和harness内私有句柄；无0.0.0.0/::监听，无真实商家数据；未就绪不交付可导航origin |
| 浏览器运行上下文 | harness句柄、精确origin、独立临时profile、测试专用出口策略；可信来源是测试代码，不能由DSL/适配器/发行配置启用 | 新run不共享context/profile；页面、iframe和子资源仅允许精确origin的受控HTTP请求，禁外部DNS/非loopback请求、其他端口、重定向、下载与弹窗导航；策略先于首次导航生效 |
| 页面探针 | 固定case、可信当前scope和独立fixture预期；禁止靠页面提供的标签自授运行权限 | 页面就绪、测试会话/店铺身份、当前页序号、稳定加载完成及结束标志分别可观察；真零只能在身份/结构/结束均成立时成立；会话失效与缺定位器不能变为真零 |
| 导航/请求准入 | 浏览器实际请求URL和请求类别；可信origin/策略不可变 | 在DNS/连接前拒绝不允许的目标，记录脱敏拒绝类别和run关联；不能只检查顶层页面而漏iframe/子资源/worker/socket；若无法证明某通道被覆盖或禁用则该环境不Ready |
| 关闭与清理 | 当前run拥有的句柄、进程、监听和临时根登记；由harness持有，不接受用户路径 | 成功、失败、超时和取消均关闭本run页面/context/浏览器及服务监听，再删除自有临时材料；未知/替换对象停止递归并报告遗留，不删除用户profile或其他run资源 |

地址边界是精确的 `(scheme, numeric loopback host, ephemeral port)`，不接受localhost/外部主机名或混淆形式；IPv4与IPv6分别验证各自绑定及请求策略，不把一种成功推断为另一种已支持。一般和生产策略仍在DNS/连接前拒绝127.0.0.1与::1；测试例外仅绑定当次harness，不能从工作流输入传递。

本切片不承诺浏览器路由拦截本身覆盖全部网络通道。Ready须选定并实测浏览器拦截与隔离执行环境的组合，列明service worker、WebSocket、后台流量等通道如何禁用/阻断；无法覆盖时保持not_run/blocked，不通过禁用日志或只观察页面失败声称出口安全。网络负例使用保留域名/本地受控计数器，不连接真实商家或探测公网服务。

## 3. 未来行为场景

所有下列场景均 planned/not_run；测试预期应从固定fixture及此边界独立构造，不调用被测实现来生成期望。

| ID | 场景 | 关键断言 |
| --- | --- | --- |
| B01 | 创建与关闭IPv4 harness | 临时端口只在127.0.0.1监听；页面可由真实Chromium导航；关闭后监听和本run子进程消失 |
| B02 | IPv6当次能力 | ::1绑定、导航、拒绝策略与清理单独执行；若环境缺能力如实阻塞该支持项，不以IPv4替代 |
| B03 | 三订单两页 | 依fixture明确的page_partition独立观测两个页面与结束标志，ID/页序不丢不重；未测试持久化receipt计数 |
| B04 | iframe与延迟加载 | 同源iframe保持同一scope；加载完成前不能据空DOM报告零条，完成后内容匹配固定预期 |
| B05 | 真零 | 身份、结构和明确结束标志通过的空页与未加载页区别；不制造空receipt |
| B06 | 会话失效/店铺错绑 | 失效探针为等待人工候选、错绑明确拒绝；不报告已登录、成功或真零，不自动点击绕过验证 |
| B07 | 选择器漂移/缺结束标志 | 缺结构或无法证明分页结束须明确拒绝，不能计零、无限等待或无限翻页 |
| B08 | 所有请求层外联 | 顶层、iframe、子资源及所选技术允许的后台通道发起外部保留域名/地址请求时，DNS/连接前阻断；独立计数/隔离证据证明未发出 |
| B09 | URL混淆和origin越界 | localhost、userinfo、非HTTP、相同host异port、非选定loopback地址、编码/解析歧义及内网/链路本地目标均拒绝；直接与重定向分别覆盖 |
| B10 | 重定向/下载/新窗口 | 同源和外源重定向都拒绝，下载不落非受控文件，新窗口不能取得放宽策略或逃逸scope |
| B11 | 输入启用loopback例外 | DSL、适配器配置、发行配置注入network.allow_loopback均执行前拒绝；一般/生产策略的IPv4/IPv6 loopback负例保留 |
| B12 | run隔离 | 两run不同scope及profile，关闭一方不影响另一方；会话/cookie/页面数据不可串用；越权harness句柄不能跨run复用 |
| B13 | 预算与中断 | 页数、启动/导航/等待/总时间及资源上限显式；边界值通过、超限拒绝，真实时间/取消可中断；不得无限延时或吞异常 |
| B14 | 部分启动与异常清理 | bind失败、浏览器启动失败、首次导航失败、超时、取消和清理异常各留结果；清理只触及本run登记资源 |
| B15 | 脱敏 | 正常/拒绝/异常输出不含cookie、profile原始路径、完整页面内容或未知输入；固定错误类别能追踪run而不回显敏感值 |

本计划的B编号是子场景索引，不新增完整AC或替换追踪矩阵中的原计划测试路径。计划行为测试位置为 `tests/browser/test_controlled_store_adapter.py` 的边界子集及 `tests/security/test_restricted_execution.py` 的网络子集；精确函数/错误/预算合同Ready后才编写对应行为测试。

## 4. 环境就绪记录与进入Red的门禁

当前仅沿用项目候选Python3.12/Poetry方向，不将旧切片的Python、依赖锁或系统浏览器观察当本切片兼容证明。进入实现前，独立记录当次Python/Poetry、Playwright包、Chromium修订/来源、OS/芯片、实际浏览器模式、网络隔离机制和所用依赖锁；本计划不猜测已安装版本或支持矩阵。新依赖/浏览器获取按必要范围处理，网络或权限故障单列环境阻塞，不算目标缺失行为Red。

Ready必须同时具备：精确实现ADR/API与错误/预算/时间合同；固定页面字节/fixture预期及审阅身份；真实Chromium启动/导航冒烟；网络隔离各通道与DNS/连接前拒绝可观测证据；当次监听/目录能力与清理策略；冻结黑盒场景及独立测试/审查同意。没有真实浏览器或隔离环境时，只能继续规格准备，不能用mock页面、内存HTTP或成功退出的空脚本替代。

Ready后先编写实际缺失行为测试并确认失败来源，再授权有限实现；启动失败、缺依赖、权限或导入错误不冒充业务Red。报告分列技术冒烟、目标Red/Green、回归、清理和未运行项。所有必要检查通过且独审无阻断，才可宣布此边界子范围通过；完整订单闭环、会话生命周期、受限执行AC、MySQL、真实商家与生产验收仍单独门禁。

2026-12-15 通过定义补充（r3 引入，r5 冻结文本保持一致）：按 [ADR-0045](../adr/0045-m1-browser-boundary-contract.md) §9 的覆盖映射，本切片 v1 只对“覆盖”项报告通过；标为“部分覆盖”的 not_run 子项（缺结束标志、iframe/子资源/WebSocket/service worker/后台流量触发、同源重定向/下载/新窗口、DSL/适配器/发行配置注入、`max_browser_processes` 拒绝、bind/启动/清理异常故障注入等）阻止宣称完整覆盖对应 B 编号或宣称本切片完整通过，须由后续 fixture/ADR 修订补充固定触发页面、观测合同或故障注入接缝后单独 Ready/验收。环境 Ready 门禁（真实 Chromium 默认 sandbox、全通道网络隔离与 DNS/连接前拒绝证据等）不因行为覆盖缩减而降低。

2026-12-15 实现与 Green 补录：[ADR-0045](../adr/0045-m1-browser-boundary-contract.md) r5 与 [ADR-0048](../adr/0048-m1-browser-boundary-v2-fixture-and-fault-seams.md) 的受控浏览器边界实现已写入 `src/shadow_rpa/browser/`（`boundary.py`、`_network.py`、`_fixture.py`、`_faults.py`、空包根 `__init__.py`）。在 ADR-0047 隔离容器中，`tests/browser` 33/33 与 `tests/security` 13/13 共 46 项行为测试通过；主机回归 `tests/unit` 974/974、`tests/spec` 764/764、`tools/check_m0.py` `ok=312 warnings=1 failures=0`、`poetry check --lock` `All set!`、`git diff --check` 通过。6 个历史规格守卫按既有 successor 模式新增 v4 受保护输入清单并更新必要引用/计数，历史清单与 Red/Green 证据保留。详见[实现与 Green 记录](../test-reports/m1-browser-boundary-implementation-2026-12-15.md)。独立实现审查尚未完成；本切片仍不宣布通过，B11 DSL/适配器/发行配置完整注入路径、完整 M1 闭环、业务批准与生产验收仍未完成，完整 AC/trace 状态不变（3 项 M0 passed、39 项业务 planned/not_run）。

2026-12-16 独立审查修复补录：[独立实现审查报告](../reviews/m1-browser-boundary-implementation-2026-12-16.md) 发现 1 项阻断（B1 僵尸进程导致直接容器运行 8/33 失败）、5 项需修订（R1 密封类型复制异常类型、R2 规范化 URL 比较、R3 时间预算优先级、R4 IANA 特殊用途地址、R5 操作后时钟/取消/总预算复核）与 5 项非阻断。已补充覆盖 R1–R5 的行为测试并观察修复前 Red（直接容器 browser 36 项 3 failures/27 errors、security 13 项 6 failures；另有 B1 既有直接运行 8 failures Red），随后修复 B1、R1–R5、N2、N5。修复后在 ADR-0047 隔离容器内以直接 `python` 与 `sh -c` 包装两种方式复测，`tests/browser` 36/36、`tests/security` 13/13 全部通过；主机回归 `tests/unit` 974/974、`tests/spec` 764/764、`tools/check_m0.py` `ok=318 warnings=1 failures=0`、`poetry check --lock` 与 `git diff --check` 通过。6 个历史规格守卫按既有 successor 模式新增 v5 受保护输入清单，历史 v4 及更早清单与历史证据保留。详见[修复与复测记录](../test-reports/m1-browser-boundary-review-fixes-2026-12-16.md)。N1/N3/N4 非阻断项保留待后续改进；独立复核尚未完成，本切片仍不宣布通过，B11 完整注入路径、完整 M1 闭环、业务批准与生产验收仍未完成，完整 AC/trace 状态不变（3 项 M0 passed、39 项业务 planned/not_run）。

2026-12-16 独立复核补录：[独立复核报告](../reviews/m1-browser-boundary-review-fixes-2026-12-16.md)（SHA-256 `a5e615eabcc9e1255d96f4eaeee454451d40304b7266ae3192edc99ad5675f80`）结论为 **0 阻断、0 需修订、5 项非阻断观察**，同意接受“受控浏览器边界 v1+v2 覆盖子集实现 Green”。独立复核在 ADR-0047 隔离容器内直接以 `python` 为入口复测 `tests/browser` 36/36、`tests/security` 13/13 通过无 skip，主机 `tests/unit` 974/974、`tests/spec` 764/764、`tools/check_m0.py` `ok=318 warnings=1 failures=0`、`poetry check --lock` 与 `git diff --check` 通过；证据、元数据、v5 清单与历史哈希一致。保留非阻断项（N1 含 `object.__new__` 旁路、N3、N4 及复核新增观察）供后续改进。本结论仅针对 ADR-0045 v1 覆盖项与 ADR-0048 v2 新增覆盖子项；**不等于** M1 首切片完整通过、B11 DSL/适配器/发行配置完整注入路径验收、完整 M1 闭环、业务批准或生产验收，完整 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run。
