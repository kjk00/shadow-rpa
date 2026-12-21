# S3.16 persist_count_equals_source 给定内容纯层测试计划

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；依据 [ADR-0033](../adr/0033-persist-count-content-assessment.md)，关联 ADR-0029/0031/0032。本计划仅验收模块 `shadow_rpa.execution.persist_count` 对给定完整内存对象的纯内容判断。完整42条 AC/trace 保持 planned/not_run，业务 UAT 仍由授权业务负责人执行。

## Ready 与 TDD 门禁

独立测试已核对唯一 API、四个原始位置参数、六项显式预算和阶段首错，可按合同直接表达 oracle；本计划不自行宣布 Ready。主代理先记录 ADR 冻结身份和 Ready，再写行为测试。测试和审查独立核对期望后，真实运行缺失目标模块/API导致的断言失败并保存原始证据；工具、依赖、装配错误不称行为 Red。主代理确认有效 Red 后开发才新增唯一业务模块，随后独立目标 Green、既有单元及完整规格回归。

## 独立 oracle

测试自行构造原生 dict/list/str 的 source_snapshot、单个 persist、完整给定 R_p 和原 output；不引用旧合成规格 helper，不调用被测函数或 coverage/non_empty 的结果计算期望，不以 mock 内部裁决制造不可达错误。source 固定为 `steps.collect.rows`，persisted 固定为 `steps.save.accepted_count`，手工分配不同 occurrence 和 receipt UUID。期望按 ADR 六阶段手工指定。

| 范围 | 目标断言 |
| --- | --- |
| API 与结果 | 必需实参无默认；冻结 slots dataclass 仅 passed/source_count/accepted_count/error_code；合法非空为 True/n/n/None；所有拒绝均 False/None/None/code；无局部数字、来源或内容回显 |
| 原件与零 | 单/多 receipt、全 unchanged、同内容不同 occurrence 分别覆盖；合法空 source、空 R_p、正确原 output 为 0/0；EMPTY_ROWS 只豁免非空条件，其他 source 失败不放行；空 receipt 非法 |
| 完整 source | 全部元数据、payload 尾部、双射和固定引用须通过；坏尾部、重复或等数量替换、缺失 rows/count/hash 替代均拒绝；深树、环、别名按 ADR32 完整计费 |
| 原始 receipt/output | origin/registration/revision/epoch/step 绑定；每 receipt accepted 正数且等于成员数和三项分解；重复 ID、重叠/遗漏/异成员、原 output 缺/多/错 ID、错误原 count 均拒绝；数组重排合法 |
| 固定引用和成员 | 同源其他 persist 不能替代固定 p；p.source_ref 必须同 expected_source；已自洽覆盖另一等量成员集仍 SOURCE_MEMBERSHIP_MISMATCH，不仅比较数字 |
| 严格输入 | 六预算显式原生非负 int；精确 dict 长度/键、原生列表/字符串/整数、引用/UUID 全串/长度；未知信任标签、tuple/Mapping/生成器/子类拒绝；恶意对象/键/元类不执行 hook |
| 预算 | source 五预算沿 ADR32；member 计 persist 与 receipts 两视图，不计 source；原始 revision/epoch/count 先检查类型符号及位数再算分解；派生 len/sum 不受原始整数位数重复限制；1000/1001 receipts 与 receipt_ids |
| 优先级 | 六预算/引用 → 全 source → 3a 固定宽度 → 3b 成员长度 → 3c 全元数据/整数 → 原 coverage/output → p/source/member；先完整阶段再后续关系 |
| 纯性 | 输入成功/失败均不变；输出冻结不保留输入引用，事后改输入不改结果，不执行 I/O/转换/回调 |

合法空值测试允许 row/node/text/depth/member 预算为0，但 revision/epoch 至少为1，因而 integer_bit_budget 至少为1；整数位预算0应拒绝有效persist元数据。最终计数相等已由 source 双射、成员相等和 coverage 蕴含，不编造 COUNT_MISMATCH 可达用例。恶意键构造时必要hash不算被测行为，进入函数前才武装 hook；深树/环不用结构 repr/deepcopy 作标签。

## 执行与范围

目标命令：`.venv/bin/python -B -m unittest discover -s tests/unit -p test_persist_count_content.py -v`；后续单元和完整规格回归各自保留原始输出。证据使用新前缀 `s3-persist-count-content-test-*`，含 UTC、命令、退出码、ADR/计划/测试及非缓存源码完整清单前后 SHA，Red 与 Green 分开，不覆盖旧证据。新增源码触发的库存保护失败原样保留并交主代理受控维护，不修改历史守卫、不当作行为 Red。

真实原件读取/完整 R_p 取得、平台/分页来源根、标准实体字段规则、来源接纳/当前信任、受权适配、候选/见证原子绑定、HTTP/MySQL/并发/崩溃/撤销、完整 verify/complete/checkpoint、Agent/浏览器、商家 UAT、Docker 新构建与生产验收均不由本纯层测试验收。执行结果另见新报告。
