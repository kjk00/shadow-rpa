# S3.23 synthetic 发布/读取运行时合同独立审查

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-TEN-001、REQ-SEC-001、REQ-EXEC-001。范围为本地人工合成来源的运行时合同，不是生产实现、业务批准或完整AC验收。

## 审查输入与当前状态

已独立阅读 ADR-0038 的 catalog/manifest/JSONL 字节、独立登记、闭包、当前授权/trust、安全定位/发布、共享预算及原key恢复义务；已阅读 ADR-0039 的单行纯解码合同与 S3.21 独立计划。ADR-0039 的局部行为通过不证明完整读取器/发布器 Ready。

接续审查已独立逐读 ADR-0040 初始草案、现有 `synthetic_row.py` 与 S3.22 审查记录，并核对主代理的112项保护基线。当前不宣布技术规格通过或实现Ready；最终结论以修订合同和平台证据读回为准。

## 初审发现与交接

以下事项已逐项发给开发职责，并获明确采纳；本角色不修改ADR、不编写业务实现或行为测试。

| ID | 初始缺口 | 所需收口 |
| --- | --- | --- |
| R1 | 工厂自建空根与首reader需要已发布fixture之间缺生命周期 | 固定为同runner自建空根、同根能力核验、独立合格发布器提交，再读取；不以预写catalog或自报submitted代替独立发布事实 |
| R2 | recover只接output_handle，未明确原operation与多次publish对应 | 每output原操作ledger、unknown/pending防重置、原t0/I/O与恢复次数累计、read不建立提交恢复事实 |
| R3 | constructor/管理/关闭/disabled错误语义未全定义 | 精确类型先拒、无hook/无部分变更、固定脱敏异常或decision、close幂等与关闭后零I/O |
| R4 | probe和barrier的观察、释放、超时与ordinal尚不精确 | 可独立查询脱敏trace、确定性到达/释放、有限wall guard且等待计时，不能manual clock不推进就无限等待 |
| R5 | row_token不足以证明巨字符串/整数内部可注入截止 | 微步checkpoint需覆盖字符/digit/容器推进，明确可观察stage与编号，不以旧整token正则首末检查替代 |
| R6 | FORMAT_UNSUPPORTED与字段非法的首错未冻结 | 完整合法schema后判格式/版本，非法未知/缺失/重复/type先按PACKAGE_INVALID；不为版本分类跳过预算和schema |
| R7 | 恢复核对的当前权限、历史授权revision与无原ledger行为未精确 | 固定原发布主体的当前publish资格/trust、无ledger保持unknown，committed_same不授予读取或候选资格 |

另已提示控制fixture需要精确唯一索引、scope引用有效性、每subject revision与每trust epoch的防ABA历史，非法替换不得修改原事实。结果冻结、copy独立、日志脱敏和根身份失效禁用均属于未来行为验收，不能只由字段声明认定已实现。

现有单行源码的 `_Parser` 自有nodes/text计数，`_NUMBER` 对整number token作正则扫描；这符合既有给定单行范围，但不提供跨行ledger或解析微步时间检查。ADR-0040允许未来受控私有接缝重构，必须先冻结新行为测试、实际缺失行为Red，再授权有限改造。旧38项单行Green只作兼容回归，不是reader Red/Green。

## 必须分别核验的边界

- 受控运行器固定身份、D/成功producer和目标槽定位，与 Agent/工作流输入隔离；当前读取授权和发布授权分开，当前trust独立于历史发布authorization revision。
- 发布末次资格校验与不可覆盖生效在同一受保护裁决边界，catalog完整原子可见为登记点；并发、orphan及响应丢失不能被目录存在或一次not_found消解。
- catalog→manifest→分片/行→最终重核按实际发现顺序失败即停；初始无效事实与建立事实后的变化明确区分，错误只暴露固定代码。
- 全部occurrence共享node/text预算，depth按每个payload根0，integer是单个幅值；不先构造超限内容再统计。单行API无usage/clock，未来内部接缝、时间检查与可观测拒绝前界须明确。
- metadata固定schema逐项有界解析，未知字段深树和任意长数字不能先完整反序列化；字节、逻辑尺寸与每次实际I/O分别计费，EOF证明与截止比较须无歧义。
- 固定根目录句柄、安全无跟随/非阻塞打开、普通文件单链接、路径链与句柄一致、目标目录有限枚举和最终稳定性复核；POSIX能力探针不是业务Red/Green。
- 原key恢复只读、受次数与时间/总I/O约束，足够未提交证明和当前普通门禁前不允许retry_original；完整AC/trace与真实来源继续planned/not_run。
- 仅人工合成数据、临时根访问模式、销毁责任及脱敏证据；不能声称程序能识别任意真实商家/个人数据。

## 待完成核验

等待新合同与计划稳定落盘后记录具体问题、修订与最终结论。最终核验112项原保护输入身份，不修改源码、行为测试、既有ADR、wire、Schema、依赖、trace或历史证据。

## 合同独立读回

ADR-0040 当前 SHA-256 为 `bc4fbbd6d5dc7c9a1d5dc731c586b72717fd3b5196c7ae302c4bedd39404c388`。开发修订已覆盖 R1–R7，并补齐 publish 入口 t0、固定 publisher 主体绑定、完成重复沿原 ledger 预算、原 key retry 不创建第二 operation。

技术规格层：**局部收口，可进入测试 Ready 复核**。ADR-0038（`a5f1ad21bdb53e2f3f10a6bed951398562cfe55e12e727179bdb31dfad1761b9`）及 ADR-0039（`6208613ab1f2d56794448695e729b03ea8d12db887e852330d90dea0c54fd112`）身份保持。

平台能力层：已有 probe/v2 仅证明一次受控临时根上的 POSIX no-follow、非阻塞类型检查、句柄身份、目录项有界消费、不可覆盖文件/目录原子原语及并发结果；probe 声明 `business_tests=0`，不能授权未来任意根或作为 reader/publisher Green。socket 在受限环境下若不可建必须标为 not_run，不得计 PASS；失败原始输出应另存，不覆盖。

实现 Ready：**未开放**。尚缺合格独立 fixture 发布事实、按当次目标根绑定的能力证据，以及冻结的共享 ledger/时间/checkpoint/故障注入新行为测试。Ready 后再观察真实缺失行为 Red，才授权有限实现；Red不作为先行Ready的前置成果。现有 `synthetic_row.py` 单行目标 38/38 与全回归不替代这些门禁。

业务批准与生产验收：**未发生，planned/not_run**。本地 synthetic 事实不证明真实商家来源、权限、事务、容量、UAT 或发布。

## 原输入保护独立审计

独立重算主代理112项保护基线的每个文件 SHA-256，全部一致，mismatches为空。结果以新文件且独占创建模式保存于[审计证据](../test-reports/evidence/s3-synthetic-source-runtime-review-protected-inputs-2026-12-12.json)，SHA-256 `c7d44c4ed9bfa2dfef1ed7d36c33472971a4dcd57032a1c241d740dec075eafd`。保护范围含既有源码、所有现有行为与规格测试、ADR-0038/0039及更早冻结合同、wire/Schema/示例、锁、trace和检查配置；没有为通过旧guard维护库存或改历史事实。

主代理现有回归metadata另保留单元939/939、首次规格741项中2失败；该失败由新计划/报告尚未落盘的7个引用造成，属文档装配失败，不是新业务Red。审查未重复完整回归，最终静态与规格结果由主代理另记。socket权限升级等待后被中断，未取得批准/执行证据；该分支保持not_run，不计能力通过，未来实现不得据此获得socket安全验收。

## 测试交接与最终结论

已逐读稳定落盘的[30组计划](../test-plans/s3-synthetic-source-runtime-v1.md)，SHA-256 `ad3729a4ee140f93f35dc02edcd48eb84bac8b090365253eafb0b0335e5fcd6c`，与最终 ADR-0040 身份一致；阶段/首错、当前scope/trust、防ABA、共享计费、末次稳定性、原key恢复及只读首切片范围相符。30组均为 planned/not_run，未冒称执行通过。

[测试记录](../test-reports/s3-synthetic-source-runtime-2026-12-12.md)如实保留首轮shell包装失败、v2 socket环境失败、缺成功metadata及权限等待中断。13项原始能力观察可佐证当前临时根的有限OS原语；未成功的补充部分和socket不计PASS。既有脚本fallback潜在误计未用于通过结论，raw保留且无新业务测试。

**S3.23有限技术合同与验收设计独立审查通过，无剩余当前规格一致性阻断。** 平台仅采纳上述13项primitive观察；完整reader/publisher实现Ready仍未开放，新Red/Green、真实来源、完整42条AC/trace、业务批准与生产验收均未完成。下一节点须先完成合格独立fixture发布器、当次根能力绑定及冻结的新行为oracle，独立Ready后依次Red、限定实现、Green和Review。
