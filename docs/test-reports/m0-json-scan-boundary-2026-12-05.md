# M0 JSON 扫描边界执行记录

日期：2026-12-05。关联 REQ-WF-001 → AC-WF-001-00，测试见 [计划](../test-plans/m0-json-scan-boundary-v1.md) 与 [规格](../../tests/spec/test_m0_json_scan_boundary.py)。

测试先于工具实现添加。初次运行观察到 1 failure、0 errors：检查器输出比项目 JSON 集合多出 10 条 `.venv` JSON 路径；Red 终端输出没有保存为独立日志，因此不报告原始输出哈希。开发随后将扫描改为 `os.walk(topdown=True)` 并在递归前剪枝 `.git`、`.legacy`、`.venv`。

测试独立 Green：边界目标 1/1；全量单元 744/744；全量规格 346/346；M0 静态 20 OK、1 条预期 warning、0 failures。唯一 warning 为 39 个计划中的未来测试路径尚不存在。JSON 解析输出只含项目内 docs/contracts、docs/test-fixtures 与 src workflow schema；排除目录不产生诊断，SUMMARY 数量与 OK 行数一致。`poetry check --lock` 与 `git diff --check` 通过。

复验身份：测试文件 SHA-256 `35b2767a5c206bfe10e81e96841ff99feaea37c0394666c5bc785c7b605ee1cd`；`tools/check_m0.py` SHA-256 `bd1b2aea94ecb0b4788c5dc1bf01182306486cb7f6b3c2ad9e6a7b5f2352cb5f`。旧版 Red 在工具改动前观察到，但当时未保存测试输出哈希；本记录不补造历史证据。

该切片仅修正 M0 检查工具的文件遍历边界。42 条完整 AC/trace 仍 planned/not_run；未执行业务 UAT、Docker 容器构建/运行或生产验收。
