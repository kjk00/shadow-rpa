# S3.16 persist_count_equals_source 独立测试报告

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；依据 [ADR-0033](../adr/0033-persist-count-content-assessment.md) 与 [测试计划](../test-plans/s3-persist-count-content-v1.md)。状态：独立 oracle 与38项实际缺模块 Red 已核验；限定纯层实现后，独立目标38/38、全单元836/836通过，最小源码库存维护后完整规格733/733通过。服务、业务 UAT 与生产验收未执行。

冻结 ADR SHA-256 为 `46e812a208f3359b08df15c087bf7d451232c38a7b26e0e3a1d195ee7eceb8ba`，Ready见[身份记录](evidence/s3-persist-count-content-ready-2026-12-11.json)。本报告后续只追加本次真实执行结果，不覆盖历史证据。测试不证明 source/receipt 原件真实性、完整 R_p 取得、来源接纳、当前权限或服务事务；完整42条 AC/trace、商家 UAT 与生产验收继续 planned/not_run。

## 已执行 Red

主代理冻结后编写38项行为测试，独立审查逐读 fixture 与期望后才运行。测试计划 SHA-256 为 `bd87611b369f6faf2af5183f45701e6d432a6140b66ec706a5eecfc64318d440`，测试 SHA-256 为 `851622356b7fa0cffcfa7e89300d4d52d8cfcc63b92e9a34c23238ca7a4b72d9`。测试不导入旧规格模型或用被测模块推导期望；未 mock 内部结果制造不可达计数错误。合法空集与B=1原始分解和3等边界均直接按合同决定期望。

UTC 2026-12-11T05:00:34.349046 起执行既有 Python3.12 环境，AST 与既有依赖可用性预检通过。目标命令 `.venv/bin/python -B -m unittest discover -s tests/unit -p test_persist_count_content.py -v` 退出1：38项测试、38个缺模块断言失败、0 errors，均为 `find_spec` 返回 None 后的预期缺行为断言；不是 import/工具/依赖错误。目标模块执行前缺失，ADR/计划/测试及全部非缓存源码文件和 SHA 执行前后完全一致。证据 runner 退出0，已核对上述事实。

原始输出见 [Red raw](evidence/s3-persist-count-content-test-red-2026-12-11-target.txt)，完整时间、命令、退出码及输入身份见 [Red metadata](evidence/s3-persist-count-content-test-red-2026-12-11.metadata.json)，采集器见 [runner](evidence/s3-persist-count-content-test-runner-2026-12-11.py)。该有效 Red 已交主代理核验，再由主代理授权开发。

## 接续独立测试与首次回归

接续测试独立重算 ADR/计划/测试三份冻结 SHA，读取 Ready、Red metadata 和原始输出；38项均为缺模块断言失败、0 errors，原输出 SHA 与前后输入身份全部一致。逐读38个测试方法确认其期望直接来自 ADR 六阶段，不以被测代码、旧规格模型或 mock 判定生成 oracle。开发前原15项非缓存源码未变且目标模块仍缺失，见[接续准备证据](evidence/s3-persist-count-content-cont-test-preflight-2026-12-11.json)。

开发通知完成后，独立使用[新采集器](evidence/s3-persist-count-content-cont-test-runner-2026-12-11.py)运行目标、全单元和完整规格，结果分别为38/38、836/836通过；完整规格733项中6项失败、0 errors。六项均因新增 `src/shadow_rpa/execution/persist_count.py` 不在历史精确源码集合而失败，未出现内容行为或其他规格失败。原始失败保留，交主代理作最小源码清单及传递摘要维护，不将其称为缺失业务行为 Red。完整 UTC、命令、退出码和执行前后输入 SHA 见[首次回归身份](evidence/s3-persist-count-content-cont-test-initial-2026-12-11.metadata.json)，[目标输出](evidence/s3-persist-count-content-cont-test-initial-2026-12-11-target.txt)、[单元输出](evidence/s3-persist-count-content-cont-test-initial-2026-12-11-unit.txt)、[规格原始失败](evidence/s3-persist-count-content-cont-test-initial-2026-12-11-spec.txt)分别保存。

三次执行期间的冻结合同、测试、全部单元/规格源码、traceability、静态检查器及非缓存业务源码前后完全一致；运行器退出0表示证据采集与稳定性核对完成，不表示首次规格已通过。最终维护后的完整规格结论另行追加，旧失败与旧证据不覆盖。

## 最小库存维护后最终规格

独立按初回归 SHA 与预先保存的审查基线逐字重建维护预期：四个直接 guard 仅新增该模块的路径及 SHA，安全事件清单计数18→19；handoff/budget 两个 guard 仅换用新 successor，budget 数量52→53。两份新 successor 仅新增该模块到保护映射和精确源码集合，并更新实际修改的 rejected-stop/handoff guard 传递摘要及新增维护来源说明。旧 manifest、全部旧源码、trace、原确认 guard、其余单元/规格测试、冻结 ADR/计划/目标测试均未改，当前全部16项非缓存源码与首次 Green 身份一致。主代理维护首次脚本的 count-assertion 假定错误按维护记录保留，未视为业务 Red；本次独立核验不执行其写入脚本。

随后仅重跑受维护影响的完整规格：733/733通过，0失败、0 errors、0跳过；新模块及单元输入未变，沿用本轮已独立执行的目标38/38、单元836/836。独立重建及最终运行见[最终采集器](evidence/s3-persist-count-content-cont-test-final-runner-2026-12-11.py)，真实 UTC、命令、退出码、前后全部冻结输入 SHA 见[最终身份](evidence/s3-persist-count-content-cont-test-final-2026-12-11.metadata.json)，[规格输出](evidence/s3-persist-count-content-cont-test-final-2026-12-11-spec.txt)原样保存。最终执行全部输入前后一致，初回归6处库存失败及缺模块 Red 均保留。

以上 Green 仅证明本地给定内容纯层；不证明实际来源/分页、原件读取及完整 R_p、当前信任、服务原子绑定或真实事务。完整42条 AC/trace、HTTP/MySQL、Agent/浏览器、商家 UAT、Docker 新构建和生产验收继续 planned/not_run，业务批准状态不升级。
