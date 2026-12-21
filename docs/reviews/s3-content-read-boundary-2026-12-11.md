# S3.18 权威完整内容读取与受限适配独立审查

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。当前结论：本轮有限逻辑合同及合成模型审查通过，无剩余局部规格阻断。本轮仅M0逻辑合同及合成规格，不是读取器、平台验证根、真实存储事务或业务Red/Green。完整42条AC/trace仍planned/not_run。

## 初始合同与风险

独立阅读ADR-0027/0028/0030/0031/0033/0034及[ADR-0035](../adr/0035-authoritative-content-read-boundary.md)草案。初始草案已区分服务固定D/生产者实际输出定位、权威清单发布依据、全部本地分片读取、独立来源及分页断言；没有从同一返回列表重建清单后自称权威。真空集须有已确认输出、同修订零清单、完整枚举结束及独立接纳，不将not_found、异常空片或预算耗尽当零。count明确独立枚举固定p全部已提交receipt并读取原输出，读取/适配本身不签发来源、见证或执行权限。

向开发及测试职责提出两项具体澄清：无损适配须有逐节点精确类型/值及遍历顺序规则，Python的True==1、1==1.0或忽略dict顺序的普通相等不足证明；清单发布/格式实现身份的独立当前证据信任须进入读集与提交门禁，不只核验历史发布写权限或source根。授权撤销与历史证据信任仍分别裁决，不因发布者后来失去写权限自动否定历史事实。

初始ADR摘要及91项旧src/tests/ADR/trace保护身份见[独立基线](../test-reports/evidence/s3-content-read-boundary-review-baseline-2026-12-11.json)。后续独立核对只写本审查及review前缀新证据，不改旧合同、源码、测试、trace或历史证据。等待修订及具体fixture/model后核验oracle独立性和反例覆盖，不预先声称规格已通过。


## 冻结前模型审查与纠正

正文修订加入逐节点原生类型/完整值、finite float signed zero、list/occurrence/行顺序及影响预算首错的dict遍历顺序，并明确清单发布/格式实现的独立当前证据信任；仅停止以后发布的操作权限不追撤历史证据。独立合同Ready记录见[证据](../test-reports/evidence/s3-content-read-boundary-review-contract-ready-2026-12-11.json)，不表示读取器或业务实现Ready。

独立逐读首版fixture/model时发现四项具体关系缺口：来源必要断言直接取根自报要求、固定source/实体未与发布定义及生产者槽核对、count的Origin/registration未与独立来源登记关联、authority主体/实现及精确配置未单独核对。另发现当前信任仅all(values())会忽略缺项、恢复重读缺当前认证/归属/读取权限门禁，以及几项source/read/adapt/content预期分层不一致。均在首次执行前交测试职责纠正，原静态发现见[预审记录](../test-reports/evidence/s3-content-read-boundary-review-model-preflight-2026-12-11.json)，不冒称实际模型失败或业务Red。

修订模型分别保存固定definition_record、lineage_rule、publisher/reader/mapping/authority受控登记、目录/清单/原片/返回片/适配值及count原件索引，逐项核对具体身份/成员/值/修订；required assertions从固定lineage规则独立取得，根的能力与接纳覆盖分别核验。新增双弱化分页、整体自洽但错Origin/登记、未知authority/精确配置、缺trust/成本、受权恢复双错等反例。适配等价的测试专用投影逐节点编码原生类型、float.hex及顺序，未以True==1/1==1.0或忽略dict顺序的普通相等替代。测试模型不读expected，测试职责仅在外层断言比较预期。

局部count模型的registration.origin_id仅是此固定p关联的合成符号，不能推导一个InputRegistration只能对应一个Origin，ADR-0028允许多个p共享登记的规则未更改。模型为有限小型JSON事实的静态检查，递归投影不是新的生产序列化器或有界读取API。格式、清单发布权威、原件及闭包证据、真实字节/枚举成本、权限登记与来源根均仍为外部已独立建立的合成前提，模型不证明这些机制真实存在或可部署。

## 已执行独立核对

主代理[冻结记录](../test-reports/evidence/s3-content-read-boundary-freeze-2026-12-11.json)精确固定ADR、计划、fixture及模型四份身份，ADR SHA-256为 `66d4f6e982a287e91b55625d6fb2a2d4510535d7fcbc9f74096ecf94b015913e`；fixture144例与22组串行顺序。冻结后独立编写并执行[风险探针](../test-reports/evidence/s3-content-read-boundary-review-probe-2026-12-11.py)，58组检查全部通过，exit0，见[raw](../test-reports/evidence/s3-content-read-boundary-review-probe-2026-12-11.txt)及[metadata](../test-reports/evidence/s3-content-read-boundary-review-probe-2026-12-11.metadata.json)。探针独立变异当前信任缺项/撤销、根与接纳同时少分页、固定定义、authority身份、发布写权限与证据信任、类型/signed zero/顺序/元数据、完整本地读取但来源缺证、受权重读双错、相关修订及无关后继变化。

串行关系确认：已有绑定不因随后reader/mapping/recompute操作权限撤销而自动否定历史complete资格；后续证据信任撤销保留历史事件而阻止依赖它的新成功。publisher/source-root/grant操作-only撤销不单独追撤历史证据。提交未知时bind=False只表示尚无可确认绑定，ordinary_writes=None明确可能已提交；不能据此称全批零写入。失败重读即使具有限资源预算，也须满足模型保守的当前认证/归属/租约/读取权限门禁，重读结果仍不授权自动提交。

独立读回[测试执行metadata](../test-reports/evidence/s3-content-read-boundary-test-initial-2026-12-11.metadata.json)及两份原始输出并重算SHA匹配：目标8/8（144个合成案例、22组串行顺序），完整规格741/741，均exit0，执行输入前后稳定。首次采集器因freeze字段结构不一致在预检AssertionError，未执行目标模型；原输出保留为test-initial-preflight-error，随后仅修采集器读取现有freeze字段，四份冻结输入未改。该工具装配错误不称模型或业务Red。

[最终独立身份核对](../test-reports/evidence/s3-content-read-boundary-review-final-identities-2026-12-11.json)确认91份原src/tests/ADR/trace全保持原字节，四份冻结输入仍匹配；原17份非缓存源码无修改且无新增。本轮不改旧源码、业务测试、历史ADR、API/wire/Schema或trace，不安装依赖或创建基础设施。

## 验收范围

当前通过只支持权威定位、独立清单/分片闭包、来源与本地完整性分离、逐occurrence受限无损适配、原R_p完整读取及局部提交重核的有限逻辑一致性；没有实现权威清单发布、读取/解码/权限或真实事务，也不保证平台分页、真实空输入、外部exactly-once或生产容量。实际发布主体/验证根、存储编码/格式映射、完整R_p及空集防幻读、来源/分页证据、必要元数据/资源与恢复政策、物理锁/CAS/MySQL并发/崩溃/outbox、完整verify/complete/checkpoint、Agent/浏览器、商家UAT、Docker新构建和生产验收继续后续Ready。完整42条AC/trace仍planned/not_run，业务UAT仍须受权业务负责人。
