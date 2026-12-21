# M0 最终技术收口独立验证（2026-12-14）

状态：初始指定回归、最终文档专项/完整spec/静态/diff及两轮保护身份比较均通过；本报告末节记录最终文档复核。最终签核文本及其后的收尾静态检查由主代理另记。测试角色不替主代理宣布阶段退出，不代表业务批准、M1 Ready、商家 UAT 或生产放行。

关联：REQ-WF-001 → AC-WF-001-00 → T-WF-001-00；REQ-EXEC-001 → AC-EXEC-001-00 → T-EXEC-001-00；REQ-OPS-001 → AC-OPS-001-00 → T-OPS-001-00。依据[验收规范](../07-test-and-acceptance.md)、[ADR-0043](../adr/0043-m0-baseline-acceptance-and-m1-entry.md)和[ADR-0044](../adr/0044-m0-trace-migration-and-technical-exit.md)。这是已有行为回归，没有新增业务实现或有效的新行为 Red，不声称本轮是新 TDD；最终通过不能单独证明历史开发顺序。

## 本轮实测与时间边界

实际入口为 `.venv/bin/python -B docs/test-reports/evidence/m0-final-testing-2026-12-14-runner.py initial`，exit 0。UTC 时间窗：**2026-12-14T03:03:57.602965+00:00 至 2026-12-14T03:04:00.966499+00:00**。工作目录 `/Users/jj/ai-project/lunwenxiugai/shadow-rpa`；已有项目 Python 3.12.15，macOS 15.7.7 arm64；未安装依赖。

本次新建[采集 runner](evidence/m0-final-testing-2026-12-14-runner.py)，顺序执行并保存真实命令、UTC、退出码、计数、合并的 stdout/stderr 和输出 SHA-256。失败时继续保留证据，不删除失败后替换为通过；本轮实际无失败、无重跑。runner 不属于工作流定义。

完整[initial metadata](evidence/m0-final-testing-2026-12-14-initial-results.json) SHA-256 为 `a75a265ef0cfe7b7bd9d2449f36363c2c4262e520c54e96ce1c4268067b8c35b`，保存299项输入的前后身份，包括全部现有 src/tests Python 文件、相关规范/合同/工具、29项既有 protected/manifest 证据、依赖声明/锁及本轮 runner。采样范围与排除项在 metadata 中，不是原子文件系统快照。

这299项在本轮两个采样端点均一致，`changed_inputs=[]`；这不排除中间改后还原，也不覆盖执行结束后的修改。主代理/开发随后修改文档属于新的输入版本。本报告和 initial metadata 在运行结束后生成，未进入本轮 M0 扫描。最终证据还须比较两轮输入身份，明确代码、测试、契约、依赖锁与 trace 的保护范围是否有变化；当前尚未作出“两轮之间无变化”的结论。

## 命令及结果

以下均于2026-12-14执行，时间为UTC；完整微秒时间、退出码及原始输出摘要见 metadata。下表每条命令 exit 0。

| 实际命令 | UTC 开始—结束 | 实测结果 | 原始输出 |
| --- | --- | --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_m0_trace_migration.py -q` | 03:03:57.745862—03:03:57.877222 | 5/5，OK | [migration](evidence/m0-final-testing-2026-12-14-initial-migration.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_traceability_contract.py -q` | 03:03:57.877804—03:03:57.949183 | 6/6，OK | [WF](evidence/m0-final-testing-2026-12-14-initial-wf.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_state_spec_consistency.py -q` | 03:03:57.949572—03:03:57.989787 | 6/6，OK | [EXEC](evidence/m0-final-testing-2026-12-14-initial-exec.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_proposed_operating_targets.py -q` | 03:03:57.990042—03:03:58.030092 | 6/6，OK | [OPS](evidence/m0-final-testing-2026-12-14-initial-ops.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -q` | 03:03:58.030372—03:04:00.112962 | 764/764，OK | [spec](evidence/m0-final-testing-2026-12-14-initial-spec.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/unit -q` | 03:04:00.113312—03:04:00.672102 | 974/974，OK | [unit](evidence/m0-final-testing-2026-12-14-initial-unit.txt) |
| `.venv/bin/python -B tools/check_m0.py` | 03:04:00.672406—03:04:00.857178 | 295 OK / 1 warning / 0 failures | [M0](evidence/m0-final-testing-2026-12-14-initial-m0.txt) |
| `git diff --check` | 03:04:00.857929—03:04:00.898602 | exit 0，无输出 | [whitespace](evidence/m0-final-testing-2026-12-14-initial-whitespace.txt) |
| `git rev-parse HEAD` | 03:04:00.898878—03:04:00.909064 | `4344ecfc2311d8dae8288cbef3d1435dfdab8938` | [HEAD](evidence/m0-final-testing-2026-12-14-initial-head.txt) |
| `git status --short --untracked-files=normal` | 03:04:00.909292—03:04:00.919393 | 留存已有改动及未跟踪文件清单 | [worktree](evidence/m0-final-testing-2026-12-14-initial-worktree.txt) |

专项属于完整 spec 的子集，不累计为新增覆盖。唯一 warning 是36条未来计划测试路径不存在，与独立CSV清点一致，不是36项测试失败。**295只是当次项目文件扫描快照，不是固定目标或业务完成度**；新增证据JSON会影响之后计数。`git diff --check` 不检查未跟踪文件内容，不能据此宣称新报告或全仓所有文件均已检查。HEAD仅供定位，工作区有既有未提交改动，实际运行输入以摘要为准。

## 独立核对三行及逆向基线

UTC **2026-12-14T03:04:00.920365+00:00**，runner 独立核验 exit 0，结果存于 metadata 的 `independent_trace`。附加核验不导入生产迁移helper，也不复用测试的期望构造函数；直接根据ADR三个完整键和固定基线比较原字节：

- 表头与42条数据行数量、顺序保持一致。
- 仅REQ-WF-001、REQ-EXEC-001、REQ-OPS-001对应的三个M0完整键，各将status/evidence改为passed及同一实际存在的技术退出报告路径，共六个单元格。
- 三行其余七列、分隔符及行尾保持基线字节；其余**39行逐行原字节相同**，仍为planned/not_run。
- 仅将三行新值反向恢复后，整个CSV与固定基线逐字节相同；未通过重新排序或CSV重新序列化消除差异。
- 报告存在仅证明路径有效，不替代人工语义核对或最终签核。

| 对象 | SHA-256 |
| --- | --- |
| 固定基线及独立逆向恢复字节 | `de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c` |
| 本轮traceability.csv | `b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629` |

现有迁移专项的负向案例也在本轮5/5回归范围内；本轮独立附加核验针对当前字节，不称新增行为Red/Green。

## 关键输入SHA-256

下列输入前后采样一致，完整299项见 metadata。protected/manifest仅只读采样，未修改保护范围；既有保护断言实际运行，不等于本角色重新人工审核每份历史证据。

| 输入 | SHA-256 |
| --- | --- |
| `docs/07-test-and-acceptance.md` | `2d2cbe0b9c563709b8b2fcacef0e5a6f6bcdd43423b71e18413aeae796bbe45a` |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `82914e93d6e7fe395c2d8055d4cd999ad20789608de4b7faf742874b32fdb9c9` |
| `docs/adr/0044-m0-trace-migration-and-technical-exit.md` | `c71c6e195f47525ccd56fb1ce807f6db92185d9c7744bef49700dae2718dc5f8` |
| `docs/reviews/m0-technical-exit-2026-12-13.md` | `e74b570b8caa9e73132d42ecdf25679448378d0f5d1dcebded7a184bd9de8f2a` |
| `docs/test-reports/m0-technical-exit-2026-12-13.md` | `ff34438b3bcd3ee499eff3e147a0c087181fe9359ad1b063c12bf427ffd63f21` |
| `docs/project-status-and-estimates-2026-12-13.md` | `46d0c3939885162025c4c2b488ff75cb72acea6b1abaa931153f3bc793bf31a3` |
| `tools/check_m0.py` | `bd1b2aea94ecb0b4788c5dc1bf01182306486cb7f6b3c2ad9e6a7b5f2352cb5f` |
| `tools/m0_trace_migration.py` | `033bbc9517a153e28360ccb646ba827d71b789818aa189918bd132701f9d87c1` |
| `tests/spec/test_m0_trace_migration.py` | `7dcbdaf04808725786dcaa48933209378a7d89ebd8fc5e6eb19ed7d4c95f38cc` |
| `tests/spec/test_traceability_contract.py` | `653c14a4c9308f3703dc86ba284e96b2eee80c1d7617e3e611c22b2e674e8a73` |
| `tests/spec/test_state_spec_consistency.py` | `f1b3636a7fe305025f850ff795a8eba64282928e5122c6c3192613ccf123be7a` |
| `tests/spec/test_proposed_operating_targets.py` | `a5fe64d02ddf36d3ecb21e2226cb0319420239a759c8d181e0809c7196f76cd2` |
| `pyproject.toml` | `250972d6c392e45a62242447f73ec07604323dc2765a01178947700f4cf0fa28` |
| `poetry.lock` | `de0b880f1c193cb21ae05b00a0a0819acefe5bdec5db30c618856074a4ec7bc5` |
| 本轮runner | `32cb1f8bc30bbab4be2d4042d8f8fb9a6988d4730a942d2853092f8c1dcc24c8` |

## 既有报告、阻断及未执行项

[既有独立评审](../reviews/m0-technical-exit-2026-12-13.md)已建议技术退出，其2026-12-13结果是历史报告，不冒充本轮执行；上表才是2026-12-14本次实际结果。机器结构/文本断言和人工语义审查的责任仍分开。

本次输入时存在最终技术收口的文档阻断：退出报告仍为整合候选、最终签核段尚未填写；进度入口仍写候选/独审待完成，验收规范若干当前表述仍称42项全部planned/not_run，而trace实际为3项passed、39项planned/not_run。独审的推荐结论不自动代替主代理最终整合决定。主代理/开发随后修正文档，具体收敛结果见下方“最终文档复核实测”；不把initial发现描述为最终输入仍存在的问题。

initial阶段计划但尚未执行：比较initial与最终输入清单，核验代码、测试、契约、锁与trace是否原字节不变；阅读文档变更，执行受影响专项、M0静态检查和差异复核。initial阶段没有提前填写该复核结论。

本次未执行真实Chromium启动/导航及网络隔离、HTTP/MySQL/Redis集成、真实来源验证、商家UAT、容量/长稳/灾备、发行安装或生产验收。36条未来路径缺失和39项业务AC未验收不作为通过项目。真实商家UAT仍须获授权业务负责人验收；不由本次回归授予授权、批准需求或承诺生产目标。M1首切片仍须独立Ready；本次结果仅供M0最终技术签核使用。

本角色仅新建本报告和获授权前缀下的证据文件，保留src/tests、既有报告、保护manifest及其余已有改动；未访问恢复归档或秘密，未安装依赖、创建基础设施、提交、建分支或变更配置。待最终文档完成通知后继续必要复核。

## 2026-12-14 最终文档复核实测

接到主代理“文档收口已完成到可审查状态、暂不再改规格”的通知后执行本节检查。上文的文档阻断与等待说明保留为initial时点记录；本节是更新后的实际结论。

实际执行 `.venv/bin/python -B docs/test-reports/evidence/m0-final-testing-2026-12-14-final-runner.py`，exit 0。UTC时间窗 **2026-12-14T03:10:00.933752+00:00 至 2026-12-14T03:10:03.606441+00:00**。新增[final runner](evidence/m0-final-testing-2026-12-14-final-runner.py)复用身份已核对不变的initial采集函数，但仍使用其独立字节检查，不导入迁移helper或测试期望。没有修改initial证据，没有覆盖失败输出。

完整[final metadata](evidence/m0-final-testing-2026-12-14-final-results.json) SHA-256：`3df93032cf059d773e50149f328df05339980b410f259925378e5a5e9da80f16`，记录微秒时间、命令/输出SHA、initial到final变化清单、106项保护清单及final前后身份。final runner自身摘要单列于该metadata。

| 最终实际命令 | UTC 开始—结束 | 结果 / exit | 原始输出 |
| --- | --- | --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_m0_trace_migration.py -q` | 03:10:01.041890—03:10:01.129539 | 5/5，OK，0 | [migration](evidence/m0-final-testing-2026-12-14-final-migration.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_traceability_contract.py -q` | 03:10:01.130003—03:10:01.177884 | 6/6，OK，0 | [WF](evidence/m0-final-testing-2026-12-14-final-wf.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_state_spec_consistency.py -q` | 03:10:01.178162—03:10:01.220891 | 6/6，OK，0 | [EXEC](evidence/m0-final-testing-2026-12-14-final-exec.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -p test_proposed_operating_targets.py -q` | 03:10:01.221154—03:10:01.262582 | 6/6，OK，0 | [OPS](evidence/m0-final-testing-2026-12-14-final-ops.txt) |
| `.venv/bin/python -B -m unittest discover -s tests/spec -q` | 03:10:01.262859—03:10:03.308444 | 764/764，OK，0 | [spec](evidence/m0-final-testing-2026-12-14-final-spec.txt) |
| `.venv/bin/python -B tools/check_m0.py` | 03:10:03.308734—03:10:03.510288 | 297 OK / 1 warning / 0 failures，0 | [M0](evidence/m0-final-testing-2026-12-14-final-m0.txt) |
| `git diff --check` | 03:10:03.511197—03:10:03.557585 | 无输出，0 | [whitespace](evidence/m0-final-testing-2026-12-14-final-whitespace.txt) |

07/08更新同时影响其它规格检查，本轮因此复跑完整spec，未重复unit。initial的974/974单元结果继续适用于本次未变的代码/测试/契约/依赖身份；不是将其伪记为final再次运行。297是本次快照计数，新增JSON导致计数变化不构成固定目标；唯一warning仍为36条未来计划测试路径缺失。

### initial到final的保护身份比较

以initial的`inputs_after`与final的`inputs_before/inputs_after`分别比较路径集合和SHA-256；新增、删除或内容改变都计为变化。**106项保护输入在两轮采样端点及final执行前后均无变化**，`protected_changes_before=[]`、`protected_changes_after=[]`，分项如下：

| 保护范围 | 项数 | 初始→最终结果 |
| --- | --- | --- |
| src Python/JSON代码及包内Schema | 19 | 路径及SHA均相同 |
| tests现有测试 | 47 | 路径及SHA均相同 |
| tools现有检查及迁移helper | 2 | 路径及SHA均相同 |
| docs/contracts，包括OpenAPI、DSL Schema、示例及Agent协议 | 4 | 路径及SHA均相同 |
| AGENTS.md、pyproject.toml、poetry.lock、traceability.csv、迁移前fixture | 5 | 路径及SHA均相同 |
| 既有protected/manifest证据 | 29 | 路径及SHA均相同 |

保护范围覆盖上述已捕获文件及后续同范围、同后缀的新文件；沿用initial的后缀与排除规则。此结论是采样端点的字节一致，不宣称连续监控或排除瞬时修改后还原。final采集的全部输入执行前后也无变化，`changed_during_final=[]`。新增证据文件不作为既有保护文件的变化。

两轮之间实际变化仅为README、07验收规范、08路线、ADR-0043、docs/m0-review.md、进度入口、退出整合报告，以及initial结束后新增的本测试报告。ADR-0044及docs/reviews下既有技术退出独审在这两个采样端点没有新变化，保留实际摘要事实；不根据拟议编辑清单推定已经改动。

| 最终文档输入 | final执行前后相同的SHA-256 |
| --- | --- |
| `README.md` | `bcf389305d95c5076e1abd2495b8b8fe84999da2ae81e37de823d7adbbff6e9a` |
| `docs/07-test-and-acceptance.md` | `1d877e61a9313d9afbc9d0c9e3e8c5dd4ca7c77723b6abaf665d5140340827f3` |
| `docs/08-delivery-roadmap.md` | `49e6a74e85d764061f12ae8b298a957d9661040f194f46203da9a960839d91e6` |
| `docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md` | `33cfedc621b301ad42e63965a195ef38aa9c7f805551f4924f95d196c397cfe0` |
| `docs/m0-review.md` | `a317032b73c831edcefa77af4d3a43abba16f349572c947283968a02517a1b79` |
| `docs/project-status-and-estimates-2026-12-13.md` | `d5eb4ccb6fa5529828e2978559e5cb0c86239a67bdfa0c115352cfc3767ef1ab` |
| `docs/test-reports/m0-technical-exit-2026-12-13.md` | `3866fea287e0ca384bd6f021981ec25d72f20165fa740cccbc2e261ac017e770` |

UTC **03:10:03.558580+00:00**再次独立核对trace：仍精确三行六单元变更，其余39行业务行保持原字节；当前SHA仍为`b249df0c1f527d7179f98f031bbe43dddeef6c8aa45996956596315402005629`，反向恢复与固定基线逐字相同，SHA仍为`de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c`。

### 当前口径、结论与交接边界

人工阅读确认：07/08顶部已明确3项M0静态passed、39项业务planned/not_run，并将历史“42项全planned”和旧检查数字限定为当时快照；README、m0-review及进度入口一致保留当前M0配置、需求草案未获业务批准和M1候选未Ready。ADR-0043补充迁移前后时点；ADR-0044第5节继续要求本日独立验证、审查与主代理签核。退出报告已补本日实际检查，最终决定仍明确待补录。本角色未发现上述输入中阻止主代理在取得审查结论后完成技术签核的测试失败或现时状态冲突。

**测试侧结论：支持主代理结合独立审查完成限定范围的M0工程技术签核。** 本角色不代签最终决定；最终签核文字尚待主代理补录属于已声明的交接事项，不能当作已完成。先前initial发现的“当前39/3口径未对齐”问题已由这些现时说明解决，历史文字按时点保留。

本节metadata和报告追加均在final命令后生成，未纳入final的M0扫描；后续签核/报告更新需由主代理执行收尾静态及差异检查，并以新时间和计数记录，不能直接复用297。本次仍未执行真实浏览器、网络隔离、MySQL/Redis、商家UAT、容量/长稳/灾备、发行或生产验收；这些边界及业务负责人责任保持不变。没有安装依赖、修改代码/测试/契约/锁/trace或既有保护清单，也没有补称TDD。
