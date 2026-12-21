# S3.18 权威内容读取边界独立测试记录

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。依据 [ADR-0035](../adr/0035-authoritative-content-read-boundary.md) 与[独立计划](../test-plans/s3-content-read-boundary-v1.md)。主代理冻结后实际完成144个合成案例及22组串行顺序核对，新目标8/8、完整规格741/741通过；本项是M0内部逻辑合同核对，不称业务实现、业务Red/Green/TDD、服务Ready或生产验收。

## 计划与模型边界

fixture分别保存发布配置、执行/产出目录、受控清单发布登记、清单、原片段/原值、接纳/来源规则、返回片段和适配内容；count另存p原输入/原输出、独立R_p目录、原receipt、返回receipt与适配数据。独立比较集合、修订及逐节点精确type/value/dict顺序/list顺序/float.hex（含signed zero）后得出读取/适配结论。source/read/adapt/content/candidate/bind分别报告，content直接调用既有冻结纯函数，expected仅在测试外层比较。真实清单根、源根/分页、原件存储与枚举、字节计量、读取/映射/权限/事务及撤销均是未实现外部义务，不能由合成记录存在推导已具备。

前置字段案例不读取未来receipt；同值不同occurrence保留。原件/manifest/返回集分别变异，丢响应receipt仍在服务R_p目录，空集有已提交槽/零清单/同修订闭包且仍需来源断言。准备后的局部修订/证据信任/操作权限与无关W/其他p变化分开；提交未知 ordinary_writes=None，仅指可能提交，不能因bind=False声称零写。

## 冻结前静态准备修订

独立逐读及协同审查发现并在执行前纠正三处oracle层次：只改manifest槽不直接否定source；未知format阻断read及adapt；纯层nodes=0只使content失败，不冒充原件读取字节预算。admission成员错绑同时破坏read关联，亦明确其独立层次。

风险复核补出模型关系缺口：固定D配置/source/slot/entity、独立lineage断言需求、authority登记主体/实现/精确配置、count与独立source registration/Origin对应、当前信任缺项fail closed、必需资源成本键及fragment下界、受权恢复当前身份/租约/读取资格；均在冻结前新增事实及反例。None默认替换、offset改Z、bool/int/float和signed-zero改写、dict/row顺序等不得由Python普通相等掩盖。

准备脚本两次Python字符串引号语法错误发生在执行模型前，未运行shell后续命令或模型，不称Red；修正后只生成JSON/AST parse，尚未运行新目标。构造器只建立fixture，不调用model得出预期。

## 实际执行

独立审查在执行前确认144例/22顺序可交主代理冻结。主代理[冻结记录](evidence/s3-content-read-boundary-freeze-2026-12-11.json)保存ADR/计划/fixture/spec四份身份：ADR66d4f6e982a287e91b55625d6fb2a2d4510535d7fcbc9f74096ecf94b015913e、计划10719621c78abb178cfad2b5b824fe97a34c2f088420cc06000f26f01961d8bd、fixturefe741b3789b1e50a87714c68766bb6367058fe51467ef2fb7895392dd5db9087、spec7e2519bedc649d9ee9cf5e103dca4168092bbaeed42e45703f3a6923ddbb87ab。

首次采集器按事先约定schema读取freeze时，实际classification/sha256键与预设不同，在执行任何新目标前AssertionError退出1。[预检原输出](evidence/s3-content-read-boundary-test-initial-preflight-error-2026-12-11.txt)保留；按主代理通知仅适配采集器两个键，不改freeze或四份冻结输入。这是采集器预检问题，不是模型失败或业务Red。

之后使用既有 .venv/bin/python -B 运行[采集器](evidence/s3-content-read-boundary-test-runner-2026-12-11.py) initial：目标8/8，完整规格741/741，两个子进程均exit0；实际UTC与精确命令见[metadata](evidence/s3-content-read-boundary-test-initial-2026-12-11.metadata.json)，[目标raw](evidence/s3-content-read-boundary-test-initial-2026-12-11-target.txt)及[规格raw](evidence/s3-content-read-boundary-test-initial-2026-12-11-spec.txt)原样保存。采集器exit0表示证据采集和身份稳定核对完成，各子进程结果另列。

独立读回四份冻结输入、67项运行输入和两份raw摘要全部匹配，执行前后不变，见[最终身份核验](evidence/s3-content-read-boundary-test-final-identities-2026-12-11.json)。旧单元873/873基线由主代理保存，本轮无src变化，未重复单元。上述通过仅为静态合成关系与既有给定值内容函数组合的本地核对，不是实际清单发布、源根、读取器、服务事务或业务TDD。

## 未执行验收

实际清单发布/防伪、原件编码/无损映射、读取器/稳定枚举/终止与空集防幻读、完整R_p查询、平台/分页根、必要元数据归属政策、真实成本计量及资源/恢复配置、实际主体/权限/信任撤销、HTTP/MySQL/CAS/物理锁/真实并发/崩溃/outbox、完整verify/complete/checkpoint、Agent/浏览器、受权业务UAT、Docker新构建和生产验收均planned/not_run。42条AC/trace保持planned/not_run，草案不标业务批准。
