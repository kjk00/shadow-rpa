# M0 静态 JSON 扫描边界测试计划

关联：REQ-WF-001 → AC-WF-001-00。

目标：验证 `tools/check_m0.py` 仅枚举仓库项目文件，并在目录遍历时剪枝 `.git`、`.legacy` 与 `.venv`。测试比较工具输出的 JSON 清单与按相同边界遍历得到的仓库清单，检查排除目录未出现在诊断中，并确认 SUMMARY 的 OK 数等于输出 OK 行数。

执行：`python -m unittest tests.spec.test_m0_json_scan_boundary -v`，以及全量 unit/spec、`python tools/check_m0.py`、`poetry check --lock` 和 `git diff --check`。本地恢复归档不作为测试输入，也不读取其文件内容。

该计划是静态检查工具的局部回归，不改变 42 条完整 AC/trace 的 planned/not_run 状态，也不证明业务能力或生产验收。
