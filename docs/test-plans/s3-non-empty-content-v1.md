# S3.15 non_empty 给定内容纯层测试计划

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；依据 [ADR-0032](../adr/0032-non-empty-content-assessment.md)。本计划只验收模块 `shadow_rpa.execution.non_empty` 的给定内容纯裁决，不证明输入取得完整性、可信来源、权限、候选/见证或服务事务。42条完整AC/trace保持planned/not_run。

## Ready与顺序

主代理已记录[Ready身份](../test-reports/evidence/s3-non-empty-content-ready-2026-12-11.json)：ADR SHA-256为72fdd80952f4fddbc10cdc0e6df54d741bb0409e9944c62bbbe4a6bf21a550aa，现有Python3.12.15/锁检查通过且目标模块缺失。开发未写src。测试先按本合同写独立行为测试，经审查核对oracle后真实运行；仅缺目标模块/API导致的断言失败才作为局部行为Red，工具/装配错误不冒称Red。随后开发限于新模块实现，测试独立Green、既有单元及规格回归，审查独立检查代码与风险。

## 固定行为与预期

测试使用内存合成原生dict/list/str值，避免复用S3.14静态模型作为oracle。source为固定`steps.collect.rows`；occurrence用两个不同小写UUID（可同内容），期望直接按ADR六阶段和给定小树节点数手工确定，不调用被测函数计算期望。

| 范围 | 目标断言 |
| --- | --- |
| 唯一API/结果 | 仅模块导入；冻结slots dataclass字段passed,row_count,error_code；无包根重导出要求；拒绝无部分计数/输入回显 |
| 内容与完整性 | 单/多行、空对象行、空集、顺序重排、同内容不同occurrence；尾部非法值不能因首行非空跳过 |
| 严格原生输入 | 五预算严格int且显式；精确封装/行键；容器/字符串/数字子类、MappingProxy、tuple、generator拒绝；不执行恶意对象len/iter/hash/eq/repr/bool/转换hook |
| 元数据/关系 | 完整source语法/尾LF/最大step长度；UUID完整小写格式；成员或行重复先于集合失配；相同数量错成员仍拒绝；来源不匹配后于payload/关系 |
| payload | 原生dict/list/str/int/finite float/bool/None；非有限float/非JSON对象/非原生键拒绝；surrogate仅按码点不输出/编码 |
| 资源 | 行数先检查两列表len；payload节点含dict键、根depth0、文本含键按码点、int幅值位数；0/恰边界/超1、跨行累计；直接子节点下界优先尚未访问坏节点 |
| 图与次序 | 活动祖先环拒绝、非祖先别名按每次出现重计；深链不依赖Python递归；先元数据、再payload、再双射、固定source、non_empty |
| 纯性/脱敏 | 输入不变、输出不可变且不保留行/成员/source；调用后输入改变不改结果；函数不授信或触发外部动作 |

结果预期：合法非空`(True,n,None)`，合法空集`(False,0,EMPTY_ROWS)`，其余`(False,None,code)`。自定义恶意对象只用于验证拒绝期间不触发hook，其构造时必要的hash不计为被测调用行为。深树/环不使用deepcopy或结构repr作测试标签。

## 执行与边界

目标命令为`.venv/bin/python -B -m unittest discover -s tests/unit -p test_non_empty_content.py -v`。保留少量raw及metadata，含UTC、退出码、ADR/计划/测试前后SHA和非缓存src完整基线；缺模块Red与实际Green分开。完整规格中新增源码集合保护失败须另记为库存维护，旧历史证据不覆盖，不算行为Red。执行结果见[测试报告](../test-reports/s3-non-empty-content-2026-12-11.md)。

真实来源根、源证据复核、快照取得/编码与受权适配、实体字段规则、receipt count、原子见证、HTTP/MySQL/并发/崩溃、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建与生产验收均未由本局部测试验收。
