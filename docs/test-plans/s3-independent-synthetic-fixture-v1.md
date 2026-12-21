# S3.25 独立人工字节蓝图与当次根原语准备计划

日期：2026-12-12。主链 REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联 REQ-SEC-001。依据 ADR-0038/0040/0041，待开发 ADR-0042 和独审收口后才执行准备探针。完整业务场景仍 planned/not_run；本计划不开放 runtime、control、reader 或 publisher 实现 Ready，不生成业务 Red/Green。

## 对象和独立 oracle

固定载体为 docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json。顶层 blueprint_version=1、scope=preparatory_only、control_facts=placeholders_only；bundles 包含非零和真零两组。每组 catalog_text、manifest_text 和 shards 中 raw_text 是独立手写紧凑 ASCII JSON 原始字符串；文件仅按 ASCII/UTF8 编码写入，不经 JSON 序列化重建。外层 JSON 仅为安全保存这些字符串的载体。任何非ASCII真实业务资料不属于本轮。

非零组两片三 occurrence：第一片 A/B，第二片 C。A 的 value 为 {"x":[null,3],"flag":true,"zero":-0.0}；B 为 {"text":"A\uD83D\uDE00","n":-0,"fraction":1.5}；C 与 A value 相同但 occurrence 不同。零组使用独立 package/manifest/catalog UUID、shards=[] 且实际存在空 shards 目录。固定身份与绑定见 ADR-0042；当前授权/trust 字段仅未来人工占位，不作实际控制事实。

每组 expected 手写 package_entries、shard_paths、occurrence_order、rows、payload_totals、numeric_types、negative_zero_paths 和人工 Python literal 审阅文本；执行绝不 eval。nodes/text/depth/bits 按规则手算，rows 值、精确原生类型、dict 键序、surrogate pair 和 float signed zero 分别核对，不以普通相等掩盖类型/符号。摘要仅使用标准 hashlib 对固定原始 bytes 计算并独立固定填表；不得用被测解析器/reader、文件枚举或生成输出反推预期集合/行序。SHA 只说明字节，不授发布权威。

## 准备探针范围

1. 先读回冻结 ADR/本计划/蓝图及脚本身份。Context7 Python 文档检索若失败，明确记录；已有本地平台脚本/API和本机SDK文档可作有限核对，不把在线文档失败记通过。
2. runner 在允许临时区域自建0700专用父目录，固定登记自身uid/device/inode；其中创建互相分离的0700 package/catalog 两根。分别记录当次 dirfd 身份、运行平台和具体原语，不能把旧根或其他设备结果移植过来。
3. 在每根分别核验 no-follow dirfd 定位、regular/nlink1、0600文件、symlink拒绝和原始字节读回，并实际执行FIFO nonblocking打开/postcheck、hardlink nlink2检测、持有旧句柄时目标路径替换可见、逐项目录枚举提前停止。各必要项绑定本轮该根，不复用旧probe。directory/file 两类 no-replace 原语须对既有空/非空目标证明 EEXIST、目标身份/原字节与源不变，禁止普通覆盖 rename 或 hardlink 作替代。失败即该分项失败/未执行，不允许标记 pass 后回退。
4. 独立写临时完整包、关闭后独立读取核对固定 bytes/hash/手写全集和行序，再以当次已核验原语使 package 名称可见；catalog 最终名仍缺失时仅记录 orphan-like 准备状态。完整 catalog 临时文件关闭后再使最终名可见，事件仅 package_name_visible/catalog_name_visible。两组分别核验真零目录事实。此单线程顺序没有真实 runtime/control 同门资格，固定 qualified_publication=false、runtime_present=false、control_present=false，不能称合格登记或恢复证明。
5. 只读核对最终文件 bytes/长度/hash、目录实际项与预先手写集合；实际枚举仅比较 oracle，不生成清单。不同 occurrence 相同内容不能去重。受控文件名只用固定人工 UUID/固定相对名；不读取工作区任意内容。
6. finally 先关闭持有句柄，清理只允许登记的当次自建父根；先核 uid/device/inode，失配拒绝递归删除并脱敏报告，拒绝未知清理路径。不得跟外链清理外部对象。记录清理前后身份/结果；正常退出后根销毁，能力证据不能授权未来 reader 根。异常/状态未知不重新发起准备操作。

本轮 socket 分项不重试先前 PermissionError、不绕权限升级，明确 not_run；不建设备节点，不安装依赖。并发/真实clock与当前scope/trust撤销故障注入不在本轮最小准备结果中，不以既有probe抵充。

## 证据与门禁

开发独占 ADR-0042；测试独占本计划、报告和 s3-independent-synthetic-fixture-* 新证据；审查独占风险报告，主代理整合。ADR/计划/蓝图完成独立审阅并冻结后再写/运行probe。脚本写成后独审复读、主代理确认准备范围后执行。保存实际命令、UTC、退出、原始脱敏输出、输入前后 SHA、当前两根 dev/ino、各项状态和清理结果；路径原文不写报告/metadata。执行异常只报固定code/异常类型，不打印路径或traceback。所有证据采用独占新建，不覆盖历史失败。

通过只表示独立蓝图和当次已销毁根的有限原语准备。后续最小有价值节点仍须真实 runtime/control 创建两空根、当次能力重测、受保护资格末检和独立 fixture 发布生效事实，再冻结共享 ledger/真实时间/fault oracle；明确 Ready 后测试实际缺失业务行为 Red，主代理才授权实现。完整42条AC/trace、MySQL/outbox、真实来源、商家UAT和生产验收不升级。
