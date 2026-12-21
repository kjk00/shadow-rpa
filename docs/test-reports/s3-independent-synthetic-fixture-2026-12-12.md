# S3.25 独立人工夹具与当次根准备测试记录

日期：2026-12-12。REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01，关联REQ-SEC-001。依据[计划](../test-plans/s3-independent-synthetic-fixture-v1.md)。独立字节蓝图与当前根准备已实际完成：18项原语、两包固定字节/闭包/精确原生行序核对及拥有根清理通过；既有规格741/741。没有业务Red/Green，reader/publisher/runtime/control实现Ready仍未开放。

Context7 Python资料检索实际返回 TypeError: fetch failed；未取得在线API文档。将逐读既有S3.23脚本使用的本地API与本机SDK原语文档后限定实现准备脚本，不把检索失败计能力通过。旧socket PermissionError仍not_run，不重试或绕审批。后续实际执行、身份及清理结果另记，完整42条AC/trace与生产验收不升级。

## 冻结输入与执行前审阅

开发、测试与独审核对后，主代理冻结ADR SHA-256 702cb4c1、计划e745c681（完整摘要见[准备冻结记录](evidence/s3-independent-synthetic-fixture-preparation-freeze-2026-12-12.json)）及[独立蓝图](evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json) SHA-256 3b884e8dcc5ff8a42068413acb351fd26d4b974dde23093d74240972c8b7fb68。蓝图原始metadata与JSONL均末恰一LF，行/键序独立手写；普通标准库JSON只核验有限人工材料，不冒称有界业务metadata reader。三行A/C各9nodes/9text，B为7nodes/15text，总25nodes/33text、depth2、integer bits2。B中A😀为2码点，词法-0映为原生int0；A/C的-0.0保持float负零，bool/int/float分别逐类型核对。source_kind/entity仅合成metadata占位，payload不表示标准订单业务字段或required_fields通过。

六个原始文件的固定长度为：非零catalog1057、manifest1176、两分片216/104；零catalog1054、manifest627。精确hash与手写文件/occurrence闭包见蓝图，hash只证明字节，不授来源或发布资格。expected_rows_python_literal只供人工审阅，执行未eval/exec，也未导入任何shadow_rpa模块。

新[准备脚本](evidence/s3-independent-synthetic-fixture-prepare-2026-12-12.py)经独审只读复核与主代理授权，最终SHA-256 5821e5b8e7e3c1a70cf08ebe5085fd36fcd37f14ee9282f46f56f89cca271a97；[执行授权](evidence/s3-independent-synthetic-fixture-execution-authorization-2026-12-12.json)保留冻结输入与范围。执行前曾修复脚本初稿text转义错误、逐项失败状态缺口、同时登记两根与SDK/catalog身份记录；这些是未执行初稿缺陷，没有制造业务Red。工具patch/静态核验的转义失败亦未执行probe或形成业务结果。冻结ADR/计划/蓝图未因脚本修订而改动。

## 一次实际准备执行

实际命令：.venv/bin/python -B docs/test-reports/evidence/s3-independent-synthetic-fixture-prepare-2026-12-12.py 01。UTC2026-12-12T10:48:56.180616+00:00至10:48:56.204881+00:00，exit0，4项冻结/脚本输入前后一致。[原始输出](evidence/s3-independent-synthetic-fixture-prepare-01-2026-12-12.txt) SHA-256 58ea6a70e9a24a94fcf57ddf2c40e0dcb9c4555814bdfb1b3cd262f609a44da5；[metadata](evidence/s3-independent-synthetic-fixture-prepare-01-2026-12-12.json)含精确命令、UTC、退出、输入摘要、每项状态、根身份、SDK摘要、可见事件与清理结果。证据以新建模式落盘，无覆盖失败或旧平台结果。

本次packages/catalog两空根先同时创建登记，uid501、device16777230，inode分别7352221/7352222，模式0700。每根实际通过9项，共18项：私有模式/dirfd regular/nlink1，文件与目录symlink拒绝，FIFO nonblock/postcheck，hardlink nlink2拒绝，持旧句柄时路径替换可见，用户层逐项目录消费2项，完整file EXCL，directory EXCL对空/非空目标不覆盖，以及probe临时项回收。EXCL失败返回EEXIST且源/目标身份与固定字节保持；逐项消费不证明内核零预取。没有复用S3.23其他根通过结论。

本机SDK sys/stdio.h 第37行RENAME_EXCL=0x00000004、第52行renameatx_np声明及rename.2第139–146行目标存在EEXIST条文已实际读回；SDK根为/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk。header SHA-256 903ab8dd48a74d66dda5dcd93f2f681c74f2ad54a9a87c5201d9ac059c51603c，man SHA-256 232f398f7ad6444cb363da84e77c900eb7cccb221b7d1686adf559259650c6c8。文档与当次根实测分别留证，不能推断任意文件系统支持。

非零/零两组材料实际写入、关闭后重读并匹配冻结字节、长度/hash、三方文件闭包和三行精确原生值/键序/行序；非零A/C相同value仍保留不同occurrence。两组各先package_name_visible，再catalog_name_visible；catalog缺失窗口仅为orphan准备观察。每组对已有最终file/目录以同字节和异字节源尝试EXCL，均拒绝且目标保持。没有将此解释为runtime reused/conflict/恢复或登记生效资格。

finally关闭句柄后仅清理本次注册uid/device/inode/type的自有树，逐级no-follow，删除前核身份，未发现替换或未知目录项。实际cleanup=removed、registered_objects_remaining=0、root_absent=true。临时路径原文不进入报告或metadata；根已销毁，capability_transferable=false，不授权未来runtime根。metadata同时固定qualified_publication=false、runtime_present=false、control_present=false。socket旧权限异常未重试，device、并发业务发布、当前scope/trust控制门、真实clock/reader预算和业务Red/Green均not_run。

## 既有规格回归与后续门禁

随后仅一次运行.venv/bin/python -B -m unittest discover -s tests/spec -v，UTC2026-12-12T10:49:14.249674+00:00至10:49:16.413681+00:00，exit0，741/741；[原始输出](evidence/s3-independent-synthetic-fixture-spec-01-2026-12-12.txt) SHA-256 eb67e69fa788ecfb77d244174a320dc400e2fda25cc825e1e22396cdd727d355，[metadata](evidence/s3-independent-synthetic-fixture-spec-01-2026-12-12.json)记录全部src/tests及契约配置等执行输入前后稳定。未改业务源码或既有测试，未重复unit；既有规格通过不算新reader/发布业务Green。114项原保护输入的最终整合审计由主代理单列。

本轮最小有价值结果是可独立审阅/复用的人工字节蓝图与已销毁当次根的有限原语材料。下一实现门禁仍需实际runtime/control创建两空根、重测目标根、同门资格末检与合格独立发布事实；再冻结真实clock/shared ledger/故障oracle，明确Ready后才观察缺失业务行为Red并限定实现。完整42条AC/trace、真实来源/MySQL事务、商家UAT及生产验收保持planned/not_run，草案不标业务批准。
