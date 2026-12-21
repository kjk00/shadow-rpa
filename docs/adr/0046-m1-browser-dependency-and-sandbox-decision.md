# ADR-0046：M1 受控浏览器依赖与隔离环境决策

状态：技术决策（2026-12-15，主代理按项目规范自行判断）；依赖与浏览器实际安装结果见本记录末节及[M1 环境就绪报告](../test-reports/m1-browser-environment-readiness-2026-12-15.md)。本决策只解决 [ADR-0045](0045-m1-browser-boundary-contract.md) 合同列出的依赖/浏览器来源/沙箱前提，不表示 M1 首切片 Ready、行为测试已编写或业务批准；完整 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run。

关联：[ADR-0003](0003-python-and-dependencies.md)（Python/Poetry 与依赖分组）、[ADR-0004](0004-slice-readiness.md)（按切片 Ready）、[ADR-0013](0013-docker-development-checks.md)（checks 镜像不含浏览器）、[ADR-0044](0044-m0-trace-migration-and-technical-exit.md)（M0 技术退出）、[M1 受控浏览器边界计划](../test-plans/m1-controlled-browser-boundary-v1.md)、[M1 环境探测报告](../test-reports/m1-browser-environment-readiness-2026-12-15.md)。主链：REQ-ADP-001 → AC-ADP-001-01 → T-ADP-001-01 的边界子范围；关联 REQ-SEC-001 / AC-SEC-001-01。

## 1. 背景

2026-12-15 首轮环境探测记录：项目 Python 3.12.15 与 Poetry 2.5.1 锁检查通过，IPv4/IPv6 loopback 原语通过；但项目 `.venv` 无 `playwright`、未在 `pyproject.toml`/`poetry.lock` 声明，`~/Library/Caches/ms-playwright` 的 Chromium 1255 来自另一本地项目环境而非本项目来源；当前执行环境（agent 工具沙箱）下 Chromium 默认 sandbox 初始化被拒绝（`Operation not permitted`），`--no-sandbox` 仅作过非合格诊断观察。按计划第 4 节与 [ADR-0045](0045-m1-browser-boundary-contract.md) 第 1 节，这些是进入行为 Red 前的环境阻塞。

[安全规范](../06-security.md) 明确要求启用平台可用的浏览器沙箱，禁止以关闭沙箱作为默认兼容方案；[ADR-0013](0013-docker-development-checks.md) 的 checks 镜像只安装主依赖且不含 Playwright/Chromium；[ADR-0003](0003-python-and-dependencies.md) 将 Playwright 归入 `agent` 依赖组。

## 2. 决策

1. **依赖固定**：在 `pyproject.toml` 增加可选 Poetry 分组 `agent`，精确固定 `playwright==1.66.0`（2026-12-15 PyPI 最新版本，`requires-python >=3.10`，与项目 Python 3.12.15 兼容）；不放入 `main`，因此 `Dockerfile` 的 `poetry install --only main` 与 checks 镜像行为不变。锁文件由 Poetry 2.5.1 生成并 `poetry check --lock` 校验；本地浏览器切片使用 `poetry install --with agent` 安装。Playwright 的传递依赖随锁文件固定，不额外引入其他未声明依赖。升级 Playwright 必须另立 ADR/变更并重新做环境资格验证，不在本决策中自动跟随最新版。
2. **Chromium 来源**：只使用本项目 `.venv` 中 Playwright 1.66.0 自带命令安装的浏览器，设置 `PLAYWRIGHT_BROWSERS_PATH=0` 安装到项目 `.venv` 内的 Playwright 包目录，不共享其他项目缓存、不使用系统 Chrome 作为合格证据；`.venv` 已被 `.gitignore` 排除，不向仓库提交二进制。安装后记录 Playwright 版本、Chromium 修订、可执行文件版本与摘要到环境证据；若下载失败或权限受限，记录为环境阻塞，不降级用系统浏览器冒充。
3. **沙箱策略**：必须启用 Chromium 默认 sandbox；`--no-sandbox` 禁止作为默认、回退、CI 捷径或测试通过条件。当前 agent 工具沙箱内的失败首先作为**执行环境限制**记录，需在不受该工具沙箱限制的宿主环境复核：若宿主可初始化默认 sandbox，则合格浏览器运行必须在宿主环境执行；若宿主同样拒绝，则 M1 保持 blocked，不以关闭沙箱绕过。ADR-0045 的 `start_boundary_run` 在沙箱无法启用的环境中必须失败（`BROWSER_LAUNCH_FAILED` 或 `NETWORK_ISOLATION_UNAVAILABLE`），不得静默降级。
4. **网络隔离机制方向**：按 ADR-0045 第 1/5 节，实现必须采用“精确 origin 预准入 + 浏览器上下文请求路由拦截 + 仅允许当次 harness 源且默认拒绝的受控出口组合”，并对顶层、iframe、子资源、重定向、下载、新窗口、service worker、WebSocket 与后台流量逐通道给出 DNS/连接前拒绝的可观测证据；仅 Playwright 路由或页面失败不构成证据。具体实现若无法覆盖某通道，必须在启动自检返回 `NETWORK_ISOLATION_UNAVAILABLE` 并保持 blocked。该机制的行为测试与隔离实测在 Ready 后另行执行，本轮不宣称已验证。

## 3. 验证、回滚与边界

- 验证顺序：更新 ADR/依赖声明 → Poetry 锁定与安装 `agent` 组 → 项目内安装 Chromium → `poetry check --lock` 与现有 unit/spec/check_m0 回归 → 真实 Playwright + Chromium 启动/loopback 导航与默认 sandbox 复核 → 更新环境报告；行为测试、ADR-0045 冻结和全通道隔离验收仍单列门禁。
- 回滚：`poetry remove --group agent playwright` 并恢复 `pyproject.toml`/`poetry.lock` 原字节；删除项目 `.venv` 内 Playwright 浏览器目录即可，不影响仓库源码或其他项目缓存。依赖变更不修改 `src/`、`tests/`、契约或追踪表。
- 本决策不授权 M1 实现、不宣布 M1 Ready、不改变当前 M0 配置与业务草案状态；不创建提交、基础设施或生产资源。

## 4. 执行记录

（安装与复核结果补录于本节，保持上述决策文本不变。）

### 4.1 依赖固定与项目浏览器安装（2026-12-15）

- 依赖变更前输入：`pyproject.toml` SHA-256 `250972d6c392e45a62242447f73ec07604323dc2765a01178947700f4cf0fa28`，`poetry.lock` SHA-256 `de0b880f1c193cb21ae05b00a0a0819acefe5bdec5db30c618856074a4ec7bc5`；变更后：`pyproject.toml` SHA-256 `9ac4ed3db229e30e6b6b5e602fb0f445c64637b4835d917968a04e95891f9c80`，`poetry.lock` SHA-256 `c9e18fe1e2ee3359fcf390c18f4517dd21d8e80e623bf475261237e97c163446`（见 [phase-03 证据](../test-reports/evidence/m1-browser-env-probe-2026-12-15-03.json) `dependency_inputs`）。
- `~/.local/bin/poetry lock`：输出 `Resolving dependencies...` / `Writing lock file`，exit 0；`~/.local/bin/poetry check --lock`：输出 `All set!`，exit 0。
- `~/.local/bin/poetry install --with agent`：exit 0；安装 `greenlet 3.5.6`、`playwright 1.66.0`，并重新安装当前项目 `shadow-rpa (0.1.0)`；`playwright` 仅在可选 `agent` 组，未加入 `main`。
- `PLAYWRIGHT_BROWSERS_PATH=0 .venv/bin/python -m playwright install chromium`：下载到项目 `.venv/lib/python3.12/site-packages/playwright/driver/package/.local-browsers/` 下 `chromium-1259`、`chromium_headless_shell-1259`、`ffmpeg-1013`，三者均有 `INSTALLATION_COMPLETE` 标记；`.links` 条目为 `c7e9ddcfc4fa479e22d68b4b27d3ecbd6e195312`，未使用 `~/Library/Caches/ms-playwright` 共享缓存或系统 Chrome。下载完成后命令在清理安装锁目录时报告 `Failed to install browsers` / `Error: [safe-delete] broker denied delete: path=.../.local-browsers/__dirlock`；空目录 `__dirlock` 残留，当前执行环境中 `rmdir`/删除被拒绝（`Operation not permitted` / safe-delete `EISDIR`）。随后再次执行 `playwright install chromium` 时因该残留锁未完成并在工具超时终止（exit 137/SIGTERM），未产生新下载；升级/重装前须在不受该限制的宿主环境删除该空锁目录。此残留不影响已安装浏览器的运行（phase-03 已实际启动验证）。
- 项目浏览器可执行文件记录：headless shell 路径 `.venv/lib/python3.12/site-packages/playwright/driver/package/.local-browsers/chromium_headless_shell-1259/chrome-headless-shell-mac-arm64/chrome-headless-shell`，大小 183262224 字节，SHA-256 `83a1c817c918894af63c481d9a43ea62a762eed6e9236aa872b6d768dc8428b2`，`--version` 为 `Google Chrome for Testing 160.0.8195.19`；完整 Chromium 启动器路径 `.venv/lib/python3.12/site-packages/playwright/driver/package/.local-browsers/chromium-1259/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing`，大小 33568 字节，SHA-256 `8ea845f35af88a28249d24ec69fd0822a9d1cba79a6f351ae4e26d16dab7e7cb`，`--version` 为 `Google Chrome for Testing 160.0.8195.19`。Playwright Python 包版本 1.66.0，传递依赖 `greenlet 3.5.6`。
- 回归修正：安装 Playwright 后首次完整规格测试 1 项失败——`tests/spec/test_m0_static_checks.py::test_markdown_relative_links_exist` 扫描到 `.venv` 内 Playwright 自带文档的示例相对链接缺失。仅在该测试的扫描排除项增加 `.venv`（与 `tests/spec/test_m0_json_scan_boundary.py` 既有 `EXCLUDED_PARTS` 一致），不改变其他静态检查或业务断言；复跑规格 764/764、单元 974/974 通过，`tools/check_m0.py` 为 304 OK / 1 条预期 warning / 0 failure，`git diff --check` exit 0。该项测试文件变更单列于此，供独立复核确认。

### 4.2 默认 sandbox 复核（2026-12-15）

| 执行 | UTC 时间窗 | 退出码 | 证据与结果 |
| --- | --- | --- | --- |
| `PLAYWRIGHT_BROWSERS_PATH=0 .venv/bin/python docs/test-reports/evidence/m1-browser-env-probe-2026-12-15-03.py`（当前工具命令沙箱内） | 2026-12-15T03:10:34.882685+00:00 至 03:10:37.604550+00:00 | 0 | [phase-03 JSON](../test-reports/evidence/m1-browser-env-probe-2026-12-15-03.json)，SHA-256 `110e74301caadf190ff44eab2016f2ccd9ba84688c22864a742faae646419459`；[脚本](../test-reports/evidence/m1-browser-env-probe-2026-12-15-03.py) |
| `PLAYWRIGHT_BROWSERS_PATH=0 .venv/bin/python docs/test-reports/evidence/m1-browser-env-probe-2026-12-15-04.py`（请求绕过工具命令沙箱的宿主复核） | 2026-12-15T03:16:32.866029+00:00 至 03:16:34.405376+00:00 | 0 | [phase-04 JSON](../test-reports/evidence/m1-browser-env-probe-2026-12-15-04.json)，SHA-256 `bde1422dc74d19920664b28623aedd49334e4970adcc6ceb741b5f926b348afe`；[脚本](../test-reports/evidence/m1-browser-env-probe-2026-12-15-04.py) |

phase-03 观察：

- Playwright 默认 `chromium.launch()`（Playwright 的 `chromium_sandbox` 默认为 false，即传入 `--no-sandbox`）：启动、loopback 导航与标记匹配均通过，但按本 ADR 第 2 节第 3 条标为**非合格诊断**（`qualification="non_qualifying_sandbox_disabled"`），不得作为边界配置或 Ready 证据。
- `chromium.launch(chromium_sandbox=True, headless=True)`：可取得浏览器版本 160.0.8195.19，但 `Browser.new_page` 报 `Target crashed`，`status="failed"`。
- 直接运行项目 headless shell 默认 sandbox（`--headless --disable-gpu --dump-dom`，不带 `--no-sandbox`）：exit -5，输出 `sandbox initialization failed: Operation not permitted` 与 GPU 进程退出，`status="blocked"`。

phase-04 在请求绕过工具命令沙箱的宿主复核中，`chromium_sandbox=True` 仍在 `Browser.new_page` 报 `Target crashed`；项目 headless shell 直接默认 sandbox 仍 exit -5、`sandbox initialization failed: Operation not permitted`；`sandbox_verified=false`。未使用 `--no-sandbox` 作为合格回退。

### 4.3 结论

- 决策 1（依赖固定）与决策 2（项目合格 Chromium 来源）已执行并取得证据：Playwright 1.66.0 由 `pyproject.toml`/`poetry.lock` 固定于可选 `agent` 组，Chromium 1259 安装于项目 `.venv` 并记录版本/摘要；`Dockerfile` 的 `--only main` 安装范围不变。
- 决策 3（默认 sandbox）未通过：当前工具命令沙箱与请求绕过工具沙箱的宿主复核均无法初始化 Chromium 默认 sandbox；按本 ADR 第 2 节第 3 条，**M1 首切片保持 blocked/not Ready**，不得以 `--no-sandbox` 绕过，需在真正支持默认 sandbox 的宿主/隔离环境复核。
- 决策 4（网络隔离机制）尚未实测，仍为未验证；ADR-0045 仍需独立测试/审查复核冻结，B01–B15 行为测试未编写、未观察行为 Red。
- 完整业务 AC/trace 保持 3 项 M0 passed、39 项业务 planned/not_run；本执行记录不构成 M1 Ready、业务批准或生产放行。

### 4.4 后续复核（2026-12-15，ADR-0047）

后续 [ADR-0047](0047-m1-browser-isolated-environment.md) 在 Docker Desktop 的 Linux 隔离容器中复核默认 Chromium sandbox 与全通道网络隔离：同一项目锁定 Playwright 1.66.0 + Linux Chromium 1259 在 `seccomp=unconfined`、非 root、`cap_drop ALL`、`no-new-privileges`、只读根文件系统、`--network none` 下以 `chromium_sandbox=True` 成功启动（未传 `--no-sandbox`），并取得全通道网络隔离实测证据。环境据此进入 Ready（仅允许编写 B01–B15 行为测试并观察 Red），详见 ADR-0047 与[环境报告](../test-reports/m1-browser-environment-readiness-2026-12-15.md)第 6 节；本 ADR 第 2 节决策与第 4.3 节历史结论保留，不表示实现或切片通过。
