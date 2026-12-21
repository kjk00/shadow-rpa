# ADR-0013：Docker 开发检查与后续部署边界

状态：2026-12-04 用户要求在技术上加入 Docker；配置合同经独立 Ready 后实现，本机配置与回归检查已通过。两次实际构建均在 Docker Hub 基础镜像认证阶段超时，容器内检查未执行，不能宣称镜像可运行。执行证据见 [Docker 检查记录](../test-reports/docker-checks-2026-12-04.md)。服务部署及生产验收分别记录。关联 REQ-REL-001 → AC-REL-001-01 → T-REL-001-01；关联 REQ-OPS-001、REQ-SEC-001。完整 AC/trace 保持 planned/not_run。

## 1. 采用范围

Docker 作为 Linux 控制面及可复现开发/测试环境的技术基线；本轮只提供已有 Python 包的 checks 镜像和 Compose 单次检查入口。后续 M1 真实 MySQL 切片、M2 Redis/服务端 Celery 和控制 API 按需增加各自服务、网络、健康检查、迁移和故障测试；当前没有这些服务的业务实现，不创建占位服务或启动基础设施。

桌面 macOS/Windows/Linux Agent 仍通过 HTTPS 连接控制面，默认在授权设备本机运行浏览器/人工接管。可选 Linux 无头 Agent 容器须另过浏览器 sandbox、受限出站、资源/会话隔离和真实 Chromium 验收；Docker checks 镜像不含 Playwright/Qt，不据此宣称多 OS Agent 或生产部署已验证。

## 2. 可执行配置合同

- 根目录提供 Dockerfile、.dockerignore、compose.yaml，不添加项目运行依赖、不修改 poetry.lock。Python 固定本地已复验的 3.12.15，候选基础镜像 python:3.12.15-slim-bookworm；Poetry 引导固定 2.5.1，项目依赖仅从现有 lock 安装，先检查 poetry check --lock，不运行 lock/update。基础镜像 digest 与 Poetry 引导传递依赖若未完整固定则明确限制，不承诺字节级复现。
- 镜像默认按顺序执行 unit、spec、tools/check_m0.py；任何前序失败必须返回非零并停止。与本机相同检查范围，无静默跳过、联网业务、安装浏览器或模拟服务。项目包安装在 /opt 的虚拟环境（不将 .venv 放到仓库扫描路径）；最终检查用户 UID/GID 为 10001:10001，源码 root-owned，不以 root 执行检查。构建中使用 root 安装依赖与创建用户是允许的。
- Dockerfile 只 COPY 明确允许的项目清单、源码、测试、tools、docs、必要根文档及自身配置；禁止 COPY 整个上下文。工作目录 /workspace，依赖虚拟环境 /opt/venv；构建安装需要网络，最终运行检查不需要网络。默认命令不能靠当前宿主 .venv 或 PYTHONPATH 才能导入项目。
- compose.yaml 采用 YAML 1.2 的 JSON 子集，使 stdlib 可对其配置语义直接测试；唯一服务 checks，build context 为当前目录、使用 Dockerfile，单次退出、不自动重启。运行 network_mode:none、read_only:true、tmpfs:/tmp、cap_drop:[ALL]、security_opt:[no-new-privileges:true]，非 root。无 ports、volumes、env_file、secrets、privileged、host namespace、docker.sock、其他服务依赖。应用临时写入使用 /tmp，无额外应用可写卷，禁止挂载宿主仓库或 home；read_only 限制根文件系统，不宣称 Docker 自动提供的设备/运行时挂载也全部只读。
- .dockerignore 先默认排除全部，再逐项允许必要文件/目录（包括父目录规则），最后对允许目录内 .env*、秘密/凭据、运行数据、缓存、.git/.legacy/.aws/.codex/.agents、虚拟环境及构建产物作递归排除。不得读取、打包或发送 .legacy 内容。未知根文件默认不进入上下文。目录内新 fixture/源码须保持合成、无真实敏感材料；ignore 不能代替代码审查。
- 历史 Markdown 证据链接必须继续校验，不为容器跳过链接检查。docs/test-reports/evidence 默认排除；仅审查通过的七份合成测试历史日志（含本机路径和工具时间元数据）精确允许：s3-event-sequence-red-2026-12-04.txt、s3-execution-evidence-red-2026-12-04.txt、s3-execution-evidence-green-2026-12-04.txt、s3-step-event-red-2026-12-04.txt、s3-step-event-red-metadata-2026-12-04.txt、s3-step-event-green-2026-12-04.txt、s3-step-event-green-metadata-2026-12-04.txt。同名文件内容变化仍须重新审查；本地 checks 镜像不发布。新证据只通过明确新增允许项进入上下文；Docker 本轮报告可内联证据概要，不链接被排除的临时日志。

## 3. 分层验收

基础构建配置不冒充业务 TDD。本轮配置测试先对不存在的配置作明确失败，再实现配置并复核；这仅是配置合同 Red/Green。测试必须从解析后语义核对 Compose 安全边界、检查命令 fail-fast、锁文件使用、最终非 root 和定向 COPY，并以代表路径核验 ignore 的有效顺序，不能只检查文件存在或关键字。

执行检查分开报告：本机 unit/spec/M0/lock/diff；Compose config 解析；镜像构建；容器内 unit/spec/M0 与非 root/只读/网络隔离检查。镜像实测若执行，记录基础镜像标识、架构、Python/Poetry、命令/退出码和镜像 ID；本机通过不能写作 Docker/Linux 通过。只读查询 Docker engine 后，按权限规则构建并运行一次性 checks 容器，结束后不保留服务；若拉取/构建/运行受权限或外部源阻塞，准确记录失败或 not_run，不启动/安装 Docker daemon。无提交、镜像发布、生产资源创建或生产验收。

## 4. 后续门禁

真实 MySQL/Redis/浏览器服务分别在其切片 SDD→TDD 后加入 Compose；迁移、凭据注入、端口仅绑定本机/私网、持久卷、健康就绪、资源限制、备份恢复和重试故障测试随服务冻结。生产基础镜像 digest/漏洞审查、构建依赖可追溯性、只读运行和安全配置须另取证；不能把 checks 镜像当生产控制面。容器销毁不等于业务取消或删除外部副作用，fencing/租约/uncertain 的权威仍在控制面事务。
