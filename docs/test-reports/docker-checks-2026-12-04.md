# Docker checks 配置与执行记录

日期：2026-12-04。关联 REQ-REL-001 → AC-REL-001-01 → T-REL-001-01，参考 [ADR-0013](../adr/0013-docker-development-checks.md) 和 [测试计划](../test-plans/docker-checks-v1.md)。已观察真实配置缺失 Red，配置和本机 Green 通过；两次实际镜像构建均被 Docker Hub 基础镜像元数据授权超时阻断，容器验收未执行。完整 AC/trace 保持 planned/not_run，不代表业务 TDD、生产部署或业务 UAT 已完成。

本轮测试只验证 Python checks 镜像与单次 Compose 入口合同。测试角色只写计划、配置测试、本报告和本轮证据；不改业务代码、旧测试、依赖或 Docker 配置。测试使用标准库解析 JSON 子集与 Dockerfile 指令，按有序 glob 检验 ignore 代表路径；这不是完整 Dockerfile/ignore 引擎。历史七项日志仅为审查允许的明确列表，内容包含本机路径等元数据，不能称为完全合成或以文件名推断脱敏。

## 已执行的配置 Red

实际命令：`/Users/jj/.local/bin/poetry run python -m unittest discover -s tests/spec -p test_docker_contract.py -v`。由 Poetry Python 包装脚本以同一解释器启动，完整捕获 stdout/stderr。开始 `2026-12-04T07:15:22.383865+00:00`，结束 `2026-12-04T07:15:22.423447+00:00`；目标 Dockerfile、.dockerignore、compose.yaml 在运行前后全部不存在。

结果：12 个方法，12 个明确配置缺失断言失败，0 errors，子进程退出 1。失败消息均为 `ADR-0013 missing configuration`，不是语法、导入、依赖或 Docker daemon 错误。原始证据保存在本地仓库的 `docs/test-reports/evidence/docker-checks-red-2026-12-04.txt`，未作为镜像输入，也未以 Markdown 链接绕过镜像链接检查。

| Red 时文件 | SHA-256 |
| --- | --- |
| tests/spec/test_docker_contract.py | 1eb60b28603644b63806960dce194d691d640e6a9698f253d82abb354cf7b30d |
| docs/test-plans/docker-checks-v1.md | d73b41f67cdf9cc3131b0e113e50cb4abf23ca315c6532b372b1ecadb451f307 |
| docs/adr/0013-docker-development-checks.md | d1817b88d14c8125656dd1204cae07abb441186c8b5a334fa9535a4ef32815a9 |
| Red 原始证据 | 0abd31717dea209f4dd60578e9dc23a7611824c619bf61ab804d907f3351763a |

上述身份运行前后相同，ADR 后续执行补记不改写其历史身份。配置测试范围包括默认命令按 unit → spec → M0 且 fail-fast、锁检查及安装顺序、Python/Poetry 固定版本、定向 COPY、外置虚拟环境、非 root 和 Compose 无网络/只读/无宿主挂载边界；ignore 代表路径包括允许源码及历史记录和拒绝敏感/归档/未知根文件。

开发前主代理发现初版测试过度限制单阶段及中间 --no-root 安装。ADR 没有限制安全多阶段构建；测试已在 Docker 文件仍不存在时修正，允许固定外部 Python 镜像/命名阶段复用与已完成命名阶段 /opt 构建产物复制，最终包安装由容器实际 import 另验。此修正不是为已有实现修改 oracle，旧 Red 日志保留。

修正后同一命令重跑，开始 `2026-12-04T07:18:31.469017+00:00`，结束 `2026-12-04T07:18:31.516627+00:00`，仍为 12 方法、12 缺配置断言失败、0 errors、退出 1，三个目标仍缺失且所有身份前后不变。

| 开发放行前修正身份 | SHA-256 |
| --- | --- |
| tests/spec/test_docker_contract.py | b4e7d5906609fa4dab31b447c90c72f67e5f97be61fb48163d629ff1d90431b0 |
| docs/test-plans/docker-checks-v1.md | 83fac5f07cbb6f8984b25a6d86fa730de57e7c854293c02d6b425e48f5495a36 |
| docs/adr/0013-docker-development-checks.md | 37eae6d842df44883c097fa24639cad190fcf05e44540da0ee2b2d0a77e31652 |
| docker-checks-red-revised-2026-12-04.txt | cde41845215fee5cb604aa4d78434c60f8ac9e12073e4365de58f536b29fe3b7 |

开发预审随后发现未知根文件向量被错误应用到允许目录内部。最终测试将未知普通文件仅在根级验证默认拒绝，敏感路径仍覆盖所有目录层级；不能要求实现新增虚构文件名 deny。收到暂停前，开发已按前一放行写入三个草稿。因此该 oracle 修正发生在草稿产生后；没有移走文件制造 Red，也不能宣称最终测试与上述缺文件 Red 身份一致。测试还补充合法简单字符类支持，避免把受限解析器能力误作 ignore 规范限制。

`2026-12-04T07:21:41.259229+00:00` 至 `07:21:41.301059+00:00` 的实际检查记录在 `docker-checks-red-final-2026-12-04.txt`：三个草稿均已存在，12 方法中 4 项因当时解析器不支持合法字符类而失败。该文件名是当时保存名，不代表一次有效的缺文件 Red；其 SHA-256 为 `86a035550ea9197bb11f6d73b8661ce5115b9c9c03e5cc1c862671b7d973accc`。本轮只称配置合同验证，不称业务 TDD。最终测试身份与 Green 实测结果另行记录。

## Docker 环境检查

已执行只读版本查询：Docker CLI 29.10.0、Compose v5.7.0。初次沙箱内 `docker info` 因 socket 权限拒绝；按工具权限规则升级后，同一只读查询退出 0，engine 为 linux aarch64。此时尚无本轮镜像构建或容器运行证据，不能把可用 daemon 或宿主 Green 写作容器 Green。

## 首轮实现后检查

开发通知三个配置完成后，测试独立执行目标配置测试 12/12、全量 unit 469/469、M0 28 OK/1 warning/0 failure、poetry check --lock、git diff --check、docker compose config --format json，均退出 0。M0 warning 仍为 39 个 planned 测试路径不存在。Compose CLI 实际解析确认唯一 checks 服务及无网络/只读等设置；尚不证明容器运行。

全量 spec 此时 140 方法中 1 项失败：DEC-008 在章程与 M0 review 的门禁文本尚未同步。已报主代理修正；该失败不应写成 Docker 配置失败或隐藏为已通过，修齐后需复验，并在构建前避免将中间文档状态打包。此时尚未构建镜像。最终测试 SHA-256 为 `50c1b457f229380261a5e11db832ba69bf5fffc3b43785a4ff15c8cb134f0884`，计划为 `73562b0ff660dd2465f338dcfea459985d2805dea6231b231fc6739e77fb5c37`；它们与早前缺文件 Red 身份有上述明确差异。

## 独立本机 Green 与实际构建结果

主代理同步 DEC-008 后，测试独立执行以下完整轮次并保存 stdout/stderr，全部退出 0：

| 实际命令 | 结果 |
| --- | --- |
| poetry run python -m unittest discover -s tests/spec -p test_docker_contract.py -v | 12/12 |
| poetry run python -m unittest discover -s tests/unit | 469/469 |
| poetry run python -m unittest discover -s tests/spec | 140/140 |
| poetry run python tools/check_m0.py | 28 OK、1 预期 warning、0 failure |
| poetry check --lock | All set! |
| git diff --check | 通过 |
| docker compose config --format json | 实际 CLI 解析成功 |

本机 Green 原始输出为 `docs/test-reports/evidence/docker-checks-local-green-2026-12-04.txt`，SHA-256 `7c698e5a005674ea0c1e92167f6d9059ac7dbd54523c0e1db8f5d5e86e7efcd1`。Python 命令经现有 Poetry 环境的同一解释器运行，未安装依赖。M0 warning 为 39 个未来测试路径，完整 trace 42 行仍 planned/not_run。

| 本机 Green 时配置身份 | SHA-256 |
| --- | --- |
| Dockerfile | 08ab2d15dcba4d1b517bc5e27d8626f195675ac275af6cf454df9a379c4b755a |
| .dockerignore | a0ac3097a541dd4608a15429ab6a406e859ae4e7b18c93bea8d4a4999837c92d |
| compose.yaml | 3860b54450eb1941e6a1040c14394c77dd42beff826c1489a625ef9629d7d782 |
| tests/spec/test_docker_contract.py | 50c1b457f229380261a5e11db832ba69bf5fffc3b43785a4ff15c8cb134f0884 |
| docs/test-plans/docker-checks-v1.md | 4f1094cc29633ea1f3b207e11e84cfccc6ced45af589419507f2531c9b2e2e76 |

随后按工具权限规则获准执行 `docker compose build checks`，原固定镜像 `python:3.12.15-slim-bookworm` 连续两次在基础元数据阶段失败，均退出 1：`failed to authorize: DeadlineExceeded: context deadline exceeded`。第二次是一次有界重试；没有更换镜像站、修改 daemon/proxy 或启动服务。Docker engine 本身可访问，架构 linux aarch64；本地缓存没有该 Python 镜像或本轮 checks 镜像。额外公共连接查询 `curl -I --max-time 20 https://registry-1.docker.io/v2/` 退出 28，20 秒连接超时。构建原始输出保留在本次会话工具记录，未另存为完整本地日志，不伪造其文件身份。

两次构建都未到 COPY、Poetry 安装或检查阶段，因而没有获得基础镜像 digest、本轮镜像 ID 或容器内 Python/Poetry 版本。容器 checks、从 /tmp 导入已安装 wheel/Schema、UID/GID、只读根文件系统、/tmp 临时写入、无网络、构建上下文七日志精确白名单和归档/秘密/宿主环境排除的实际引擎验证均为 not_run。不能从静态测试或本机通过推断这些已验证。runtime 不带 Poetry 是多阶段方案的预期；其 builder bootstrap 固定 2.5.1 目前仅有静态证据。

配置本地验收已通过，Linux 镜像构建及运行验收因外部源阻断仍未完成。真实 MySQL/Redis/Celery/API/浏览器、跨 OS Agent、业务验收、供应链/漏洞检查和生产验收不属于本轮。没有提交、镜像发布或长期服务；报告/ADR 后续元数据补记与尝试构建时的工作树字节不得混称相同镜像快照。主代理在文档收口后另做最终规格/M0 检查。

公共源恢复后的待执行顺序为 `docker compose build checks` → `docker compose run --rm --no-deps checks`；前者成功后通过 `docker compose images -q checks` 查询实际镜像 ID，再对该 ID 执行 `docker image inspect`，记录架构、最终用户等信息；不依赖随项目名变化的自动镜像名。独立探针可通过 `docker compose run --rm --no-deps --workdir /tmp checks python -c 'import shadow_rpa; print(shadow_rpa.__file__)'` 验证导入来自 /opt/venv 的已装包，再验证该包的 workflow.schema.json 资源。另以一次性容器 inspect/实际写入探针核对 network_mode:none、read_only、tmpfs:/tmp、cap_drop/no-new-privileges 和 UID/GID，以及镜像内只含七个精确允许历史记录、无 .legacy/宿主虚拟环境/新 Docker 原始日志。以上命令和探针均为未来步骤，本轮未执行，也不因写入计划而计为通过。

最终只读审查独立复跑配置测试 12/12，通过多阶段安装路径、定向 COPY、ignore 顺序及七份历史日志身份、安全配置和状态报告核验，无静态合同阻断。主代理完成文档收口后复跑全量规格 140/140、M0 28 OK/1 预期 warning/0 failure、锁文件与差异检查，均通过。审查和本机检查均不关闭上述镜像/容器 not_run 项。
