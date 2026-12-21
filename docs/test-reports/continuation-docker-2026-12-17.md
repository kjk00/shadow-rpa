# 2026-12-17 CLI 防御性修订 Docker 检查

本记录由主代理补录，范围是 ADR-0053 局部修订后的仓库检查，不改变完整业务验收状态。

## 执行结果

- 构建：`docker compose build checks`，退出码 0；镜像 `shadow-rpa-checks`，ID `sha256:64e17ba1cd8af96a28e74c6e2ae4ef662a6405672b907826649b02a8c7ffebd5`。
- 运行：`docker compose run --rm checks`，退出码 0。
- 容器汇总：`ok=206`、`warnings=1`、`failures=0`；唯一 warning 是 32 条未来 planned 测试路径缺失。
- 输出：见 [原始输出](evidence/cli-result-boundary-docker-run-2026-12-17.txt) 和 [元数据](evidence/cli-result-boundary-docker-run-2026-12-17.metadata.json)。输出 SHA-256 为 `cb02bd975c605f0bafaf001f394301cad59fbe7670b9b4a1057023fefb5dedda`。

## 输入稳定性与边界

执行前后 `src/shadow_rpa/cli/main.py`、新增行为测试、ADR-0053、测试计划、Docker 构建文件、依赖锁及 Docker allowlist 的 SHA-256 均一致。检查使用项目 Dockerfile/compose 的 checks 合同，未安装额外依赖，未创建提交前基础设施。

本记录只证明本地 checks 容器内的单元、规格和 M0 静态检查；本轮没有重新运行真实浏览器/MySQL E2E、真实平台 UAT 或生产验收。完整 trace 仍为 3 项 M0 passed、39 项业务 `planned/not_run`。
