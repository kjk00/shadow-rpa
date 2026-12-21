# S3.23 synthetic 运行接口测试与平台核验记录

日期：2026-12-12。REQ-DATA-002 → AC-DATA-002-01 → T-DATA-002-01。依据[ADR-0040](../adr/0040-synthetic-source-runtime-contract.md)与[计划](../test-plans/s3-synthetic-source-runtime-v1.md)。独立读回最终ADR SHA-256 bc4fbbd6d5dc7c9a1d5dc731c586b72717fd3b5196c7ae302c4bedd39404c388。技术合同有限一致性已核对，不表示实现Ready、业务批准或新业务Green。

## 规格发现与收口

测试提出close/disabled/creation结果、控制非法异常、probe屏障API和合法动作、父链/当前根能力绑定、catalog/file共同上限、publish写量、recover状态与operation账本防预算重置。开发独占ADR修订后已读回：固定ValueError、完整状态表、幂等close、精确stage/action、5秒wall guard不延长deadline、解析微步checkpoint、原operation/t0共享、合格独立fixture发布顺序及主体资格均明确。计划30组业务场景全部planned/not_run，未写src或行为测试。

## 实际平台核验与失败记录

Context7 resolve Python返回TypeError: fetch failed，未取得在线Python文档。读取本机SDK sys/stdio.h、sys/attr.h及rename.2/open.2等，RENAME_EXCL声明0x00000004，文档规定受支持文件系统目标存在返回EEXIST。当前Darwin24.6.0/arm64；证据仅本次自建/private/tmp根，不授权未来任意设备/根。

UTC2026-12-12T07:28:31.482200000Z开始运行既有证据脚本：.venv/bin/python -B docs/test-reports/evidence/s3-synthetic-source-runtime-platform-2026-12-12.py。实际13项能力PASS/business_tests=0：0700/0600权限、dirfd regular身份、文件/目录symlink拒绝、FIFO nonblock和postcheck、nlink2检测、scandir有限消费、路径替换、文件no-replace、目录no-replace（空/非空目标）、文件/目录两线程竞争各单赢家、拥有根清理。脚本SHA-256 9838e8659fe44d9ae089cf3201152a579ce636f06e5c96f56eea73a58a2d8361。首轮shell尾部赋值zsh只读status失败，包装未成功，不能当完整成功执行。v2子进程再次运行该脚本exit0，13项原始输出保存在[raw](evidence/s3-synthetic-source-runtime-platform-v2-2026-12-12.txt)。

v2补充探针在socket fixture创建处PermissionError: Operation not permitted退出1，没有成功metadata。此前父链打开未形成完整汇总，不计追加通过。socket的require_escalated等待约572秒后被中断，无批准/执行完成证据；socket明确not_run，未建特权设备节点。v2脚本及raw保留，不把环境故障算业务Red。v2未执行fallback把unavailable列入passed存在报告缺陷，独审已指出；没有采用该汇总或产生成功json。后续不扩展probe，本节点仅采用13项primitive观察。

raw仅13项子进程输出，不含补充探针。probe read辅助函数EOF read(1)仅小样本平台检查，不是ADR业务reader或恰限预算证据。scandir只说明用户层逐项消费/提前停止，不证明内核零预取/常量内存。两线程primitive竞争不代表业务发布资格/事务/完整并发验收。当前原始输出未完整绑定最终ADR执行前后身份，故不将其冒称最终冻结业务证据。

## 未执行与生产验收

合格独立fixture发布实现、同runtime根能力绑定、完整reader共享预算/时间故障测试和新Red/Green仍未完成，继续阻断实现Ready。未运行业务发布/读取/恢复、SourceAdmission、真实来源、数据库事务、浏览器/商家UAT或生产验收。既有939/741回归及M0最终整合由主代理另记，不计本角色执行。未新增依赖/基础设施/提交/发布，完整42条AC/trace保持planned/not_run。
