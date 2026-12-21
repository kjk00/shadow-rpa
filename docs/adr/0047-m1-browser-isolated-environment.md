# ADR-0047：M1 浏览器隔离执行环境与全通道网络隔离实测

状态：**环境决策与实测记录（2026-12-15，独立复核通过）**。本 ADR 依据 [ADR-0046](0046-m1-browser-dependency-and-sandbox-decision.md) 第 2 节决策 3/4 与 [ADR-0045](0045-m1-browser-boundary-contract.md) 第 1 节，选定并实测 M1 受控浏览器边界的隔离执行环境与网络隔离机制组合。结论仅表示**环境 Ready 进入行为测试与 Red 观察**；不表示 `shadow_rpa.browser.boundary` 已实现、B01–B15 已通过或 M1 首切片通过，完整业务 AC/trace 仍为 3 项 M0 passed、39 项业务 planned/not_run。日期：2026-12-15。

关联：[ADR-0045](0045-m1-browser-boundary-contract.md)（已冻结实现合同 r5）、[ADR-0046](0046-m1-browser-dependency-and-sandbox-decision.md)（依赖与项目浏览器来源）、[ADR-0013](0013-docker-development-checks.md)（checks 镜像合同不变）、[M1 受控浏览器边界计划](../test-plans/m1-controlled-browser-boundary-v1.md)、[M1 环境就绪报告](../test-reports/m1-browser-environment-readiness-2026-12-15.md)。主链：REQ-ADP-001 → AC-ADP-001-01 → T-ADP-001-01 边界子范围；关联 REQ-SEC-001 / AC-SEC-001-01。

## 1. 背景

2026-12-15 [ADR-0046](0046-m1-browser-dependency-and-sandbox-decision.md) 执行记录：项目 `.venv` 已固定 `playwright==1.66.0` 并安装项目本地 Chromium 1259，但默认 sandbox 在 agent 工具命令沙箱与请求绕过工具沙箱的宿主复核中均被拒绝（`sandbox initialization failed: Operation not permitted`；`chromium_sandbox=True` 时 `Target crashed`）。按 [ADR-0045](0045-m1-browser-boundary-contract.md) 第 1 节，环境必须同时满足默认 Chromium sandbox 与覆盖全部网络通道的隔离组合，否则保持 blocked；ADR-0046 第 2 节第 3 条要求不得以 `--no-sandbox` 绕过，并需在真正支持默认 sandbox 的宿主/隔离环境复核。

本机可用 Docker Desktop（Docker Server 29.9.3，aarch64，overlayfs）。其 Linux 容器内核允许非特权用户命名空间，可在容器内启用 Chromium 自带的默认 namespace sandbox，而无需关闭 sandbox 或添加 Linux capability。本轮据此做隔离环境决策与实测。

## 2. 决策

1. **M1 浏览器执行环境**：M1 受控浏览器行为测试与运行使用 Docker Desktop 的 Linux 隔离容器（aarch64，glibc 2.36），镜像基于项目固定 `python:3.12.15-slim-bookworm` 与项目 `pyproject.toml`/`poetry.lock` 构建：Poetry 2.5.1、`poetry check --lock`、`poetry install --with agent --no-root`（`playwright==1.66.0`、`greenlet==3.5.6`），`PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`，由项目锁定的 Playwright 1.66.0 命令执行 `playwright install --with-deps chromium` 安装 Linux 版 Chromium 1259（`Google Chrome for Testing 160.0.8195.19`，headless shell 与完整 Chromium 均记录版本与 SHA-256）。不使用系统 Chrome、共享 macOS 缓存或 Debian 系统 Chromium 作为合格来源；镜像配方与摘要见第 4 节，仅用于 M1 环境，不进入项目 checks 镜像、`Dockerfile`、`compose.yaml` 或 `.dockerignore` 合同，不改变 [ADR-0013](0013-docker-development-checks.md) 的 checks 镜像行为。
2. **容器隔离配置**：运行 M1 浏览器容器时固定使用
   `--network none --read-only --user 10001:10001 --cap-drop ALL --security-opt no-new-privileges:true --security-opt seccomp=unconfined --tmpfs /tmp --tmpfs /run --shm-size=512m -e HOME=/tmp`。
   其中 `seccomp=unconfined` 是必要取舍：Docker 默认 seccomp 禁止非特权 `unshare`/带命名空间标志的 `clone`，Chromium 用户命名空间 sandbox 无法初始化（实测报 `No usable sandbox` / `Target crashed`）；放宽 seccomp 后 Chromium 自带 sandbox 正常初始化，且容器仍保持非 root、无 capability（`CapEff=0`、`CapBnd=0`）、`NoNewPrivs=1`、只读根文件系统、无外部网络接口与路由。禁止 `--privileged`、禁止添加 capability、禁止 `--no-sandbox`；若上述配置下默认 sandbox 自检失败，`start_boundary_run` 必须按 ADR-0045 返回 `BROWSER_LAUNCH_FAILED` 或 `NETWORK_ISOLATION_UNAVAILABLE`，不得降级。
3. **全通道网络隔离组合**：采用“执行环境无外部网络出口 + 浏览器上下文精确 origin 请求准入与响应阶段 3xx 拒绝 + WebSocket 路由关闭 + service worker 阻断 + 禁止下载 + 关闭后台网络/预测/DNS 预取”的组合，逐通道保留可观测证据：
   - 容器网络命名空间仅含 loopback（无默认路由、无非 loopback 接口），任何外部 DNS/连接在发出前即无路由可达；测试用本地 DNS 计数器（127.0.0.1:53）与禁止 loopback 端口计数器验证未被触达。
   - Playwright context 对全部请求注册 `route`：仅放行当次 harness 精确 origin（scheme 精确 `http`、host 精确 `127.0.0.1`/`::1`、port 精确 harness 端口）；其余按 ADR-0045 §5.4 固定类别拒绝并记录；允许 origin 的请求通过 `route.fetch(max_redirects=0)` 在响应阶段检查，3xx 一律中止且不跟随、不解析 Location；WebSocket 通过 `route_web_socket` 拦截并关闭；context 设置 `service_workers="block"` 与 `accept_downloads=False`；浏览器启动参数关闭后台网络、组件更新、Domain Reliability、同步、ping、breakpad、默认应用/扩展、客户端钓鱼检测与网络预测/预连接/DNS 预取（`--disable-background-networking --disable-component-update --disable-domain-reliability --disable-sync --no-pings --disable-breakpad --disable-default-apps --disable-extensions --disable-client-side-phishing-detection --disable-features=NetworkPrediction,PreconnectToSearch,OptimizationHints,Translate,MediaRouter --dns-prefetch-disable`）。
   - 该组合是环境/机制决策；ADR-0045 实现合同（精确错误码、`BlockedAttempt`、粘性状态、清理等）保持不变，由后续实现按其落地；实现若无法覆盖或证明某通道，必须按合同返回 `NETWORK_ISOLATION_UNAVAILABLE`/`NETWORK_CHANNEL_UNSUPPORTED`。
4. **Ready 范围**：本 ADR 与独立复核通过后，M1 首切片环境视为 Ready，可进入行为测试编写与有效 Red 观察；不表示实现已存在、测试已通过或切片验收通过。实现前仍须先写 B01–B15 行为测试并观察 Red；部分覆盖的 not_run 子项仍按 ADR-0045 §9 由后续 fixture/ADR 修订处理，不因本环境决策变为覆盖。

## 3. 验证结果

| 项目 | 实测结果 |
| --- | --- |
| 宿主容器运行时 | Docker Server 29.9.3；Docker Desktop aarch64 overlayfs；容器内核 `Linux-7.0.14-linuxkit-aarch64-with-glibc2.36` |
| 基础镜像 | `python:3.12.15-slim-bookworm`，镜像 ID `sha256:6a0e06f5ba0b373d051aabd3fffb9b873f27f9a2a3a14bcbe37dee6f0e3bbc70`（linux/arm64） |
| M1 探测镜像 | `m1-pw-probe:local`，镜像 ID `sha256:dcd8fb15fc888f420aabc1fa3bdbdf74417daa2a781166c6cf4cd2771fef9628`（linux/arm64）；配方见第 4 节 |
| Python / Poetry / 依赖 | Python 3.12.15；Poetry 2.5.1；`poetry check --lock` 通过；`playwright 1.66.0`、`greenlet 3.5.6`、`jsonschema 4.26.0` |
| 浏览器来源与版本 | Playwright 1.66.0 `playwright install --with-deps chromium` 安装 `chromium-1259`、`chromium_headless_shell-1259`、`ffmpeg-1013`；实际启动 headless shell 路径 `/opt/pw-browsers/chromium_headless_shell-1259/chrome-headless-shell-linux-arm64/chrome-headless-shell`，`--version` 为 `Google Chrome for Testing 160.0.8195.19`，SHA-256 `0841865bba63ad1fcd14e552156b529c3697723ae1e76f6924178e3e626f5450`；完整 Chromium 路径 `/opt/pw-browsers/chromium-1259/chrome-linux-arm64/chrome`，SHA-256 `efca349dce367922c6f7c5542ceac52f0af9325f1531988e4c26706a954d37b6` |
| 默认 sandbox 对照 | Docker 默认 seccomp 下 `chromium.launch(chromium_sandbox=True)` 失败（`No usable sandbox` / `Target crashed`）；`seccomp=unconfined` 下同一 Playwright/Chromium 成功启动并导航，`browser.version=160.0.8195.19`；进程 cmdline 未出现 `--no-sandbox`（`no_sandbox_flag_present=false`），`chromium_sandbox=True` 未传关闭沙箱参数 |
| 容器身份 | 探测运行 `uid=10001 gid=10001`；`CapEff=0000000000000000`、`CapBnd=0000000000000000`、`NoNewPrivs=1`、`Seccomp=0`（seccomp 过滤关闭以允许用户命名空间）；`--read-only`、`--network none`、`--cap-drop ALL` |
| 全通道网络隔离实测 | 探针全部 14 项检查为 true：允许的精确 origin 顶层导航 200 且标记匹配；同源 iframe 内容读取成功；外部子资源（stylesheet/image/script/iframe）4 项请求准入拒绝；WebSocket 2 个 URL 被 `route_web_socket` 拦截并关闭；service worker 注册计数 0、active worker 0、无 controller、无 `/sw.js` 请求；下载被 `accept_downloads=False` 取消且无落盘文件；外源弹窗只产生 chrome-error 页且导航被拒；后台流量（image/fetch/beacon ping）全部请求准入拒绝；外源 302 重定向在响应阶段中止且未跟随；本地 DNS 计数器收到 0 包；禁止 loopback 端口计数器收到 0 请求；`/proc/net/dev` 无外部接口活动 |
| 证据摘要 | 探针脚本 SHA-256 `3ceb2867d34b2866727e468d89e4ef65c00b983d8e4d52e815ee35e5c1e53e36`；结果 JSON SHA-256 `2f076b8e8116457ee3486da90029f25f58114b0ff73315e2193ee7f827be176f`；镜像配方 SHA-256 `d17a529bd736997baca061906828fdf7a40c7e1337840f760b83d63085045832`；DNS 配置 SHA-256 `1cd952be4455bf26a35a86fcfa416c5df0e48acde51ff86511e3aaaa74fe4557` |
| 探测时间窗 | 2026-12-15T03:54:22.964171+00:00 至 2026-12-15T03:54:30.021207+00:00 |

## 4. 执行记录与可复现步骤

- 镜像配方见 [m1-browser-image-2026-12-15.Dockerfile](../test-reports/evidence/m1-browser-image-2026-12-15.Dockerfile)；在临时构建上下文复制项目 `pyproject.toml` 与 `poetry.lock`，以该 Dockerfile 执行 `docker build -t m1-pw-probe:local <context>`。构建过程需要网络获取 apt 依赖与 Playwright 浏览器下载；构建产物只存在本地 Docker 镜像，不进入仓库或项目运行依赖。
- 探针脚本见 [m1-browser-network-isolation-probe-2026-12-15.py](../test-reports/evidence/m1-browser-network-isolation-probe-2026-12-15.py)，结果 JSON 见 [m1-browser-network-isolation-probe-2026-12-15.json](../test-reports/evidence/m1-browser-network-isolation-probe-2026-12-15.json)，DNS 配置见 [m1-browser-resolv-2026-12-15.conf](../test-reports/evidence/m1-browser-resolv-2026-12-15.conf)。探针运行命令：

```sh
docker run --rm --network none --read-only --user 10001:10001 \
  --cap-drop ALL --security-opt no-new-privileges:true \
  --security-opt seccomp=unconfined \
  --tmpfs /tmp --tmpfs /run --shm-size=512m -e HOME=/tmp \
  -v "$PWD/docs/test-reports/evidence/m1-browser-network-isolation-probe-2026-12-15.py:/probe.py:ro" \
  -v "$PWD/docs/test-reports/evidence/m1-browser-resolv-2026-12-15.conf:/etc/resolv.conf:ro" \
  -v "<empty-output-dir>:/out" m1-pw-probe:local python /probe.py
```

- 探针只读运行、只绑定容器内 loopback 临时端口与本地 DNS 计数器，使用保留域名 `blocked.invalid`，不连接真实商家或公网服务；退出后容器自动删除，未修改仓库源码或测试。
- 回滚：删除本地探测镜像 `docker image rm m1-pw-probe:local` 并移除本 ADR 证据文件即可；不影响项目 `Dockerfile`、`compose.yaml`、`pyproject.toml`/`poetry.lock` 或 `.venv`。
- 已知边界：本轮只验证环境与隔离机制组合，不实现 `shadow_rpa.browser.boundary`、不编写/执行 B01–B15 行为测试；探测镜像中 Playwright/Chromium 的安装与运行不改变 checks 镜像合同；M1 行为测试 Red 观察与后续有限实现单独记录。

## 5. 复核与后续

- 独立环境复核报告见 [M1 浏览器隔离环境复核（2026-12-15）](../reviews/m1-browser-environment-2026-12-15.md)（SHA-256 `8b0e9f70bf294447142f4303843c8c714aaf3c0a740f684ed616614111cdc84f`）；复核对象为本 ADR 与第 4 节证据，复核结论为 0 阻断、同意环境 Ready（仅允许编写行为测试并观察 Red）。
- 后续顺序：按 ADR-0045 §9 与测试计划先编写 B01–B15 行为测试并观察有效 Red；再由主代理限定授权实现；部分覆盖的 not_run 子项由后续 fixture/ADR 修订（见后续记录）补充固定触发页面、观测合同或故障注入接缝后单独 Ready/验收。
- 本 ADR 不构成 M1 实现、切片通过、业务批准或生产放行；完整 AC/trace 状态不变。
