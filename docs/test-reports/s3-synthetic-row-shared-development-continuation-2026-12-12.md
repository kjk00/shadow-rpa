# S3.24 开发职责续核

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001。本记录只报告开发角色对既有修正源码的静态读回，不替代独立测试、实现审查或主代理整合。当前阶段仍为 M0；完整42条 AC/trace、真实来源、服务事务、业务 UAT 和生产验收不升级。

## 输入与限定范围

已逐读 AGENTS.md、ADR-0039、[ADR-0041](../adr/0041-shared-synthetic-row-core.md)、[独立计划](../test-plans/s3-synthetic-row-shared-v1.md)、当前完整 synthetic_row.py 及[独审记录](../reviews/s3-synthetic-row-shared-2026-12-12.md)。本次没有修改源码、冻结 ADR/计划、新旧行为测试或任何既有文件；唯一新增文件为本记录。

读回 SHA-256：

|输入|SHA-256|
|---|---|
|src/shadow_rpa/execution/synthetic_row.py|dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae|
|docs/adr/0041-shared-synthetic-row-core.md|a3d483047568818ebfcd6b53c81be9689525fd73146ca26eb550ef09e28291d5|
|docs/test-plans/s3-synthetic-row-shared-v1.md|61f2e92bcd8c3aa85b87947a9ffa514e0f62759cd6d87d3c474f43cd00d16716|
|tests/unit/test_synthetic_row_shared.py|6ef274f0202734ee9fa0a57343a8f1ef5abe164992f3b18f9d188bf8553b3ebe|
|tests/unit/test_synthetic_row.py|52dddc4cdb162f273f7279a4e940cc114461c04fa1ab863e78664f914c67e566|

## 宽容器修正核对

当前源码已包含独审记录要求的微修，不再是首实现97796身份。`_Frame.append`逐次为object key和标量执行freeze_node，已经冻结的_Object/_Array直接复用；`_Frame.freeze`只执行当前容器freeze_node、freeze_before、一次有限items转tuple及freeze_after。该方法已经没有遍历全部items、仅跳过已冻结子容器的重复for扫描。

payload迭代循环一次只处理当前frame的一个token、子容器或关闭操作，子容器关闭后逐次append到父容器，没有批量调度全部子项。标量和key各有一次freeze_node，容器只在关闭时有一次；父容器不递归重冻子树。公开copy_row仍以逐子项iterator栈重建独立dict/list，无递归展开、callback或clock。以上为静态读回结论，具体stage数量、cutoff和copy行为由独立测试及探针另证。

## 其余实现义务核对

- policy/ledger/checkpoint/raw/expected均先核对精确原生或上下文类身份；合法policy按固定顺序形成tuple快照。非法共享参数在访问计数和checkpoint前返回，无用户hook适配。上下文使用slots和只读property；repr只含固定类型名与计数/布尔。
- payload token进入前先guard，再depth、node预算检查和收费；完整合法字符串码点在append前检查并收费。node/text保存在ledger并跨行累计；depth/整数bits每值约束，bytes每行约束。失败捕获设failed，不回滚计数；下一次有效调用优先CONTEXT_CLOSED并不访问checkpoint。
- checkpoint每visit先检查截止，拒绝步不加trace、不计步；成功步的stage ordinal及global step跨行累计。stop0在entry前关闭账本；成功恰在截止前最后允许步结束不会追溯拒绝。trace只保存固定stage与整数，无内容、路径或occurrence。
- framing逐byte推进；UTF8、float、tuple原子操作均有冻结合同要求的前后步骤。数字是显式逐字符状态机，完整合法词法后才判int/float；合法int逐digit先算0至9再乘加并检查bits，没有whole-token NUMBER正则或整token int转换。
- public wrapper创建独立ledger与无截止checkpoint，直接复用shared实际parser；没有第二套公开parser、任意回调、外部I/O、新依赖或wire/Schema/DSL变化。结果私有树仍由冻结节点和tuple组成，失败decision无部分行。

## 交接与验收边界

开发角色在当前dd990源码中未发现需要另行源码修复的局部阻断。首实现Green和probe01只绑定97796，不能直接用来证明本次修正；需要独立测试重跑新35项、旧38项及相关回归，独审重新读回并执行probe02，再由主代理维护必要的源码身份/传递摘要并核验保护基线。旧失败与历史manifest必须保留。

本角色本次未执行行为测试，不新增Red/Green声明。step中断不等于真实时间deadline，UTF8/float/tuple内部不可抢占；trace空间随有限输入与微步数增长。完整读取器仍须合格独立发布夹具、当次目标根能力、真实clock、整包I/O/闭包及当前授权/trust等独立Ready，以上均没有由该纯层读回获得验收。
