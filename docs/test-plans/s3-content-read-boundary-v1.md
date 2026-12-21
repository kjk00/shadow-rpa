# S3.18 权威内容读取边界合成规格计划

日期：2026-12-11。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01；关联 REQ-DATA-001、REQ-WF-001/002、REQ-TEN-001、REQ-EXEC-001/003/004/005。依据 [ADR-0035](../adr/0035-authoritative-content-read-boundary.md)，前提为 ADR-0031 §3 与 ADR-0032/0033/0034 的给定值边界。本轮只核对 M0 内部逻辑合同，不是业务实现、业务 Red/Green/TDD、读取器 Ready、完整 AC 或生产验收。

## 独立输入与可核对 oracle

fixture分别保存固定 D/执行槽、已确认输出目录、受控发布者scope和登记、权威manifest、原件片段、独立SourceAdmission及其覆盖断言、返回的片段、适配后的原生快照。正例中的服务记录和验证根资格均是外部已独立核验前提的合成表示，不是当前实现能力；这些符号不能由Agent的trusted/complete/count/hash设置。manifest不是从返回行生成：原件、manifest、返回行、接纳分别建立，可各自变异并互相核对。空集有已确认固定槽、权威零manifest和固定零片格式规则，仍要求来源所需断言。

读取模型检查固定身份/修订、发布登记与实现scope/当前证据信任、分片精确全集及边界、每个occurrence恰一次、原值和固定顺序、读取前后相关修订；无损适配按节点精确原生type、值、list顺序和dict插入顺序投影，拒绝True/1/1.0及-0.0/+0.0等Python宽松相等与调序。原件外部封装元数据另核验，行value的未知字段和元数据必须完整保留。模型不实现实际读取/解码/鉴权/清单发布。

count额外独立保存固定p、服务R_p索引、每receipt原件、p原输出及返回/适配对象；R_p绝不由读取成功的receipts或output自生成。覆盖丢响应receipt、漏/混入/重复、等数异成员、原计数改写、重造output及真实零。前置required_fields不依赖未来receipt，无关p变化不影响该局部读集。

source、read、adapt、content、candidate、bind分别输出；read拒绝而数学content通过必须存在。content仅直接运行已冻结0032/33/34给定值纯函数，不重造实体字段规则，也不把passed当来源/读取证据。模型控制流只从输入事实推导，expected只在unittest外层比较，不能被model读取。新模型是测试文件内部函数，不是业务API。

## 计划覆盖

- 固定D/槽/attempt错绑、未提交scratch、Agent自选引用及自称清单、publisher scope/登记缺失或证据信任撤销。
- 缺/额外/重复分片、尾片失败、混合修订、枚举无权威结束、等量异成员、重复occurrence及相同内容不折叠、读取期间变化。
- 缺失/未读/错误伪零与真实零；non_empty和required_fields/count的空集内容结论分开，零仍有来源断言。
- 全payload/必要元数据/顺序/类型精度不丢失，尾字段/尾行删除、默认替换、offset改UTC、金额改写、未知映射/格式、封装元数据搬移、资源及恢复策略缺失/超限。
- R_p独立全集与p原输出、丢响应receipt、原分解/成员/计数保真，固定p错绑、其他p无关变化。
- 当前权限/证据信任与相关读集提交重核；全局W/后继/其他p变化不单独否定局部依据；后项拒批/必写失败/提交未知及原key核对；撤销与绑定两顺序保留历史。

## 冻结与执行

先写本计划、fixture、测试模型与显式预期，交独立审查；主代理冻结精确SHA后才运行新目标。目标命令为 .venv/bin/python -B -m unittest discover -s tests/spec -p test_content_read_boundary_spec.py -v；完整规格命令为 .venv/bin/python -B -m unittest discover -s tests/spec -q。已有单元基线由主代理保留，本轮无src变化，不无故重复单元。新证据仅content-read-boundary-test-*，使用创建新文件模式，记录UTC/命令/返回码/raw SHA与输入前后身份。实际模型/fixture不一致或工具错误均如实保留，不称业务Red。

实际清单受权发布及防伪根、存储编码/格式与无损映射、读取器/枚举/终止协议、完整R_p集合修订与空集防幻读、来源根和分页、必要元数据政策、资源恢复默认、实现/权限/撤销、HTTP/MySQL/CAS/物理锁/真实并发/崩溃/outbox、完整verify/complete/checkpoint、Agent/浏览器、业务UAT、Docker新构建及生产验收均planned/not_run。42条AC/trace保持planned/not_run；业务UAT仍由受权业务负责人执行。

冻结前静态复核补项：固定D配置与source/slot/entity关联；固定lineage规则独立于root声明；authority登记主体/实现/精确配置；count与source registration/Origin对应；当前信任缺项fail closed；资源计量必需键和fragment下界；恢复当前归属/租约/读取权限与预算。准备期oracle层次纠错与脚本引号语法错误另记，不称业务或模型Red。
