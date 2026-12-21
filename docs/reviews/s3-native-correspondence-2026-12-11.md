# S3.19 给定原生快照对应纯层独立审查

日期：2026-12-11。主链REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。当前为合同局部Ready审查阶段；尚未声称行为Red、实现、Green或代码审查完成。完整42条AC/trace保持planned/not_run，不表示业务批准。

## 合同与能力边界

独立重读ADR-0032、ADR-0035及[ADR-0036](../adr/0036-native-content-correspondence.md)。给定original/adapted仅为两份原生完整快照的命名，前者不因此成为权威存储原件，后者不因此证明适配受权。两侧分别完整通过既有non_empty的结构/资源/occurrence/source规则，仅豁免合法EMPTY_ROWS，再比较成员列表顺序、完整行occurrence顺序及全部payload。给定对应结论不能代替实际manifest/分片/R_p完整读取、来源/分页接纳、元数据鉴权、受权存储映射、当前信任或见证/事务门禁。

预算在每侧各自累计，不能两侧合算或传递剩余额度；原件完整错误先于适配侧任意错误，两侧完整验证先于内容差异。封装snapshot/row键插入顺序可不同，payload内dict键序仍是被比较内容；同一侧member_ids与rows各自可重排双射，但两侧须分别保留两条序列。类型判断先于合法原生标量比较；dict/list长度、dict当前键和其值DFS、list索引、finite float signed zero均有明确规则。别名拓扑不比较，每次出现仍计费/核对，双方同对象不得提前通过，环仍按原侧验证拒绝。

遍历必须使用按深度增长的迭代续项栈，不flatten、不深拷贝、不预铺全部子项，不调用未知对象/键/元类hook；旧occurrence集合的行数内存成本仍保留，不能把整个函数谎报为O(depth)。资源上限仅指给定内存值计算，不是存储/网络字节、生产规模或调用前分配预算。结果冻结slots只含不可变标量，拒绝无部分行数/输入引用/路径/值泄漏，显式要求调用期间无并发修改。

## Ready身份与计划核对

初审正文与测试计划的API及阶段可表达，无能力越界阻断。主代理在冻结前决定将阶段6全部payload差异统一为CONTENT_MISMATCH，保留严格比较规则和MEMBER_SEQUENCE_MISMATCH、ROW_OCCURRENCE_SEQUENCE_MISMATCH。首次[Ready观察](../test-reports/evidence/s3-native-correspondence-review-ready-2026-12-11.json)恰逢新ADR已写、旧计划尚未更新，因而是混合身份的历史观察，不作为最终Ready或测试授权；将由一致身份的final successor取代，历史不覆盖。

[初始保护基线](../test-reports/evidence/s3-native-correspondence-review-baseline-2026-12-11.json)保存93份旧src/tests/ADR/trace身份。当前尚未写src或行为测试；待计划与新ADR一致，主代理冻结后才能写行为测试、独立核对oracle及真实缺模块Red，再由主代理授权唯一新模块。真实读取/根/存储映射、服务及生产验收保持后续门禁。


最终独立Ready见[successor](../test-reports/evidence/s3-native-correspondence-review-ready-final-2026-12-11.json)：ADR SHA-256 `64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5`，计划SHA-256 `7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048`，两份均与CONTENT_MISMATCH统一合同一致。93项旧保护文件仍原字节，目标模块/行为测试均尚不存在。手算小树{'x':[None,3]}为5节点/文本1/深度2/bit2，跨两行分别累计10节点/文本2；别名{'a':shared,'b':shared}、shared={'n':None}每次完整计费共9节点/文本4。合同与oracle可表达，无当前局部Ready阻断；真实行为测试及有效缺模块Red必须另行留证，不由Ready代替。

## 接替审查：独立行为oracle

原审查因会话上限交接；历史证据保留。接替审查已逐读28个行为测试方法，核对冻结ADR-0036/计划、ADR-0032/0035及既有non_empty代码。API、显式参数、两侧完整验证与确定优先、成员及行独立序列、全部payload精确type/值/dict插入顺序/list/signedzero、每侧独立预算、合法空集、恶意对象无hook、深树/别名/环、输入不变与冻结脱敏结果均与合同一致。手写预期不调用被测函数生成答案，不mock内部决策。payload差异统一CONTENT_MISMATCH，测试不虚称外部可区分内部不同payload差异先后。

[独立oracle successor证据](../test-reports/evidence/s3-native-correspondence-review-oracle-successor-2026-12-11.json)固定ADR、计划、测试三个SHA并核验93项旧保护文件原字节，模块仍不存在。无当前阻断，已通知测试可执行真实缺模块Red；这不是实现授权，也不表示Red或Green已完成。后续须独立核验原始Red及身份后由主代理授权。

## 接替审查：真实Red核验

独立读回原始输出及metadata，28 tests / 28 failures / 0 errors，每个失败均为方法内明确的缺失ADR36 API断言；目标命令exit 1，不是依赖、导入或收集错误。冻结ADR/计划/行为测试SHA与Ready一致，执行前后全部采集输入相同；93项旧保护文件仍原字节，目标模块仍不存在。[独立Red successor证据](../test-reports/evidence/s3-native-correspondence-review-red-successor-2026-12-11.json)记录原命令、UTC、exit及raw/metadata SHA。有效Red已交主代理，只有主代理可授权唯一新模块实现；当前未声称Green。

## 接替审查：实现及最终局部结论

独立逐行审查唯一新模块native_correspondence.py（SHA-256 `31e2d03ce12103b33e4792d116db7b1897eec74986a4e6147fd210050ef5e179`），未发现冻结ADR-0036范围内阻断。参数精确原生检查先于读两侧；每侧完整调用既有assess_non_empty，预算独立而非合算，仅合法EMPTY_ROWS例外；成员序列、全部行occurrence、payload依次分阶段核验。比较先精确type，后原生标量eq，float保留signedzero；逐层iterator continuation只调度一个子项，无递归、全宽展开或identity捷径。结果冻结slots仅状态/完整行数/code，不保留输入；无I/O、适配回调、包根导出或服务授权越界。调用期间禁止并发修改的合同仍适用。树调度栈随深度增长，旧验证occurrence集合仍有O(rows)成本。

[真实独立探针](../test-reports/evidence/s3-native-correspondence-review-probe-successor-2026-12-11.metadata.json)直接调用公开API，24项全部通过，恶意键hook调用0次。覆盖跨行别名与最后出现的signedzero/大整数变化、1024bit边界、Unicode/孤立surrogate键、相邻float和最小subnormal、嵌套类型/未知键/顺序、合法空原件与适配尾部错误、原件预算先于source/适配错误、后行occurrence先于前行payload。深6000合法/超深/末端差异均准确；输入预分配后宽20000及200000的额外峰值分别2298/2211字节，作为局部支持观测，绝非生产容量承诺。探针不mock内部decision，也不以被测实现生成oracle。

独立读回目标28和全单元901通过的原始输出/SHA；首次741规格的6库存失败、第一次维护后固定数量残留的1失败均保留。主代理补修safety库存21项后，最终741规格全部通过，0失败/0错误；最终采集输入前后与当前身份一致。仅guard维护后未重跑已通过且源码/单元测试原字节稳定的unit。

[库存审查](../test-reports/evidence/s3-native-correspondence-review-inventory-successor-2026-12-11.json)将6个当前guard逆构至旧基线SHA，证实仅四字典新增模块、两manifest引用与54→55，以及safety20→21；无接受条件弱化。两新successor只增加新模块、必要传递guard身份与exact_src清单；旧manifest保留，其余87旧保护文件不变。

[最终独立审查证据](../test-reports/evidence/s3-native-correspondence-review-final-successor-2026-12-11.json)记录代码风险判断、原命令/UTC/exit/raw SHA和最终输入身份。局部实现审查PASS，不把给定两侧对应当实际原件取得、清单权威、来源根、受权存储映射、元数据鉴权、服务/事务/Agent能力；完整42AC/trace、业务UAT、Docker新构建与生产验收保持planned/not_run。未把草案标为业务批准。
