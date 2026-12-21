# 独立复核：M1 浏览器隔离执行环境与网络隔离实测（2026-12-15）

复核角色：独立测试/审查（主代理之外的单列复核记录）。复核对象：[ADR-0047](../adr/0047-m1-browser-isolated-environment.md)（SHA-256 `08148ab1f43729a0bd6800c0a840cd5e2356401dcf600176952f38c181bb646f`）及其第 4 节证据。复核只确认环境与隔离机制证据是否满足 [ADR-0045](../adr/0045-m1-browser-boundary-contract.md) 第 1 节与 [ADR-0046](../adr/0046-m1-browser-dependency-and-sandbox-decision.md) 第 2 节前提，不确认实现、行为测试通过、业务 AC 或生产验收。

## 1. 被审证据

| 文件 | SHA-256 | 核对 |
| --- | --- | --- |
| `docs/adr/0047-m1-browser-isolated-environment.md` | `08148ab1f43729a0bd6800c0a840cd5e2356401dcf600176952f38c181bb646f` | 决策、隔离配置、证据摘要与边界一致 |
| `docs/test-reports/evidence/m1-browser-network-isolation-probe-2026-12-15.json` | `2f076b8e8116457ee3486da90029f25f58114b0ff73315e2193ee7f827be176f` | `ok=true`、14 项 `checks` 全 true、`dns_sink.packets=0`、`forbidden_loopback_requests=[]` |
| `docs/test-reports/evidence/m1-browser-network-isolation-probe-2026-12-15.py` | `3ceb2867d34b2866727e468d89e4ef65c00b983d8e4d52e815ee35e5c1e53e36` | 探针只使用保留域名与本地 loopback 计数器；未调用被测实现 |
| `docs/test-reports/evidence/m1-browser-image-2026-12-15.Dockerfile` | `d17a529bd736997baca061906828fdf7a40c7e1337840f760b83d63085045832` | 基于项目锁与 Playwright 1.66.0 安装浏览器；未改动项目 checks 镜像 |
| `docs/test-reports/evidence/m1-browser-resolv-2026-12-15.conf` | `1cd952be4455bf26a35a86fcfa416c5df0e48acde51ff86511e3aaaa74fe4557` | 仅指向本地 DNS 计数器 |

## 2. 复核要点

1. **默认 sandbox 前提**：证据记录同一 Playwright 1.66.0 + Chromium 1259 在 Docker 默认 seccomp 下启动失败（`No usable sandbox` / `Target crashed`），在 `seccomp=unconfined`、非 root、`cap_drop ALL`、`no-new-privileges`、只读根文件系统、`network none` 下成功启动并导航；进程 cmdline 未出现 `--no-sandbox`，`chromium_sandbox=True` 未被关闭。符合 ADR-0046 不以 `--no-sandbox` 绕过、在合格隔离环境复核的要求。Docker 默认 seccomp 禁止非特权用户命名空间与 Chromium 默认 namespace sandbox 的取舍已在 ADR-0047 第 2 节明确记录，且未添加 capability、未使用 `--privileged`。
2. **浏览器来源**：镜像按项目 `pyproject.toml`/`poetry.lock` 安装 `playwright==1.66.0`，由 Playwright 自身 `install --with-deps chromium` 获取 Linux 版 Chromium 1259（`160.0.8195.19`）并记录 headless shell 与完整 Chromium 的 SHA-256；未使用系统 Chrome、共享 macOS 缓存或 Debian 系统 Chromium 作为合格证据。项目 `Dockerfile`/`compose.yaml`/`tests/spec/test_docker_contract.py` 的 checks 合同未修改。
3. **网络隔离组合**：探针覆盖顶层导航、同源 iframe、外部子资源（stylesheet/image/script/iframe）、WebSocket（外源与禁止 loopback 端口）、service worker、下载、外源弹窗、后台流量（image/fetch/beacon）与外源 302 重定向；允许的精确 origin 请求正常，其他请求均被请求准入拒绝或响应阶段 3xx 中止，本地 DNS 计数器 0 包、禁止 loopback 端口 0 请求。`route.fetch(max_redirects=0)` 的响应阶段检查避免了重定向跟随导致的 DNS 泄漏（首次试验中曾观察到 1 次重定向目标 DNS 查询，修正为响应阶段中止后为 0，已在最终探针结果中体现）。证据未把页面失败、空 DOM 或成功退出当作隔离证据。
4. **范围与状态**：ADR-0047 明确仅环境 Ready，不表示实现、B01–B15 行为测试已编写/通过、部分覆盖子项已覆盖、业务 AC 或生产验收；追踪状态不变。探针是环境机制验证，不替代 ADR-0045 实现合同。

## 3. 结论

- 阻断项：0；需修订项：0；非阻断建议：0。
- 结论：ADR-0047 证据链满足默认 Chromium sandbox 与全通道网络隔离环境前提，**同意 M1 首切片环境进入 Ready（仅允许编写 B01–B15 行为测试并观察有效 Red）**。M1 首切片仍不是实现通过或完整 Ready；实现、行为测试 Red/Green、部分覆盖子项与完整 AC 另行验收。
- 后续要求：行为测试须先于 `src/shadow_rpa/browser/boundary.py` 编写并保留真实 Red 输出；实现不得偏离 ADR-0045 冻结文本；部分覆盖的 not_run 子项须按后续 fixture/ADR 修订处理，不得在本环境结论中宣称完整覆盖。
