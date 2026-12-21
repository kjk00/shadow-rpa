# Docker checks 配置合同测试计划

状态：2026-12-04，依据 [ADR-0013](../adr/0013-docker-development-checks.md) 冻结配置验收范围，先配置 Red，再实现与独立 Green。本计划关联 REQ-REL-001 → AC-REL-001-01 → T-REL-001-01；REQ-OPS-001、REQ-SEC-001 提供本地安全边界。完整 AC/trace 仍为 planned/not_run。

测试角色独占本计划、tests/spec/test_docker_contract.py、本轮执行报告及 docker-checks-* 原始证据；开发独占 Dockerfile、.dockerignore、compose.yaml；主代理维护 ADR 与主规范；审查角色只读。不得改业务代码、旧测试或锁文件，不新增 YAML 解析依赖。

配置测试以标准库解析 Compose 的 JSON 子集和 Dockerfile 指令，核对唯一 checks 服务、定向构建、无宿主挂载/秘密/端口/额外服务、无网络、只读和非 root 安全约束。默认命令必须仅由 unit → spec → M0 三段以 shell && 串联，禁止分号或容错跳过；任一前序失败不能执行后项。Dockerfile 固定 Python 3.12.15、Poetry 2.5.1，项目依赖由现有 lock 安装，lock 检查在安装之前；只 COPY 明确允许路径，最终 UID/GID 10001:10001，/opt/venv 位于仓库之外，源码不授予该 UID 所有权。

ignore 测试按有序规则对代表路径求有效包含结果，覆盖允许根文档、源码/测试/tools/docs、七项审查允许的历史日志，默认未知根文件拒绝，以及允许目录内的秘密、环境、缓存、归档、运行数据、虚拟环境、构建产物和未经允许新日志拒绝。解析器支持本轮使用的普通 glob、简单字符类、** 和 !；不实现完整 Docker 引擎，真实构建上下文行为另由构建验证。

开发前复核修正：ADR 未限定单阶段，允许外部阶段使用固定 Python 基础镜像、已命名阶段复用，以及从已完成可信命名阶段定向 COPY /opt 构建产物；不允许从任意外部镜像 COPY。中间安装可以使用 --no-root，最终包是否安装由容器实际 import 验证。最初测试对此的过度限制已在任何 Docker 配置实现前更正，并重新观察缺文件 Red。七项历史记录含本机路径元数据，其允许列表不代表内容完全合成。

开发预审另发现未知根文件向量错误套用了允许目录前缀：未知根文件仅在根级验证默认拒绝，不能要求 src/tests/tools/docs 内的新普通文件因该测试名字被拒绝。敏感路径仍在每个允许目录层级验证。收到暂停前开发已按此前放行写入三个草稿，因此该修正发生在草稿产生后；不移动文件制造缺文件 Red，也不声称最终测试与初始 Red 身份相同。解析器同时支持合法的简单字符类，避免要求实现为受限测试改写合法 ignore 语法。配置 Red 历史保留，且不称业务 TDD。

测试先在三个配置文件不存在时执行，缺文件必须为清晰 assertion failure，不能把导入、依赖、语法或环境错误当 Red。记录 UTC 时间、命令、测试/计划/ADR 的 SHA-256 和配置缺失状态；原计划要求同一测试身份用于 Green、不为实现改 oracle。本轮发生上述显式规范纠错例外，保留每次身份并单列最终测试身份，不声称全程同身份。配置 Red/Green 不称为业务 TDD。

配置实现后独立执行目标测试、全量 unit/spec、M0、poetry check --lock 和 git diff --check。另分层运行 docker compose config、镜像 build、容器 checks，以及容器 Python/Poetry、UID/GID、只读/网络配置探针；记录实际命令、退出码、架构、基础镜像标识与镜像 ID。宿主检查不能代替容器证据。若权限或外部源阻塞，报告真实失败和后续 not_run，不安装或启动 daemon，不发布镜像/部署服务。

本轮不覆盖真实 MySQL/Redis/Celery/API/浏览器、业务 UAT、生产部署、跨 OS Agent 或字节级可复现构建。静态配置通过也不证明依赖供应链或运行隔离已实际验证。Docker 新报告只内联证据概要，不链接镜像内明确排除的本轮原始日志。
