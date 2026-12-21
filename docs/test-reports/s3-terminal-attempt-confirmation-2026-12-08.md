# S3.5b 历史终结确认静态规格检查记录

日期：2026-12-08。关联 REQ-EXEC-001 → AC-EXEC-001-01 → T-EXEC-001-01，及 REQ-EXEC-003/004/005、REQ-AGT-001、REQ-DATA-002。依据 [ADR-0020](../adr/0020-terminal-attempt-confirmation.md)、[计划](../test-plans/s3-terminal-attempt-confirmation-v1.md)、[合成矩阵](../test-fixtures/s3-terminal-attempt-confirmation-v1.json)、[独立审查](../reviews/s3-terminal-attempt-confirmation-2026-12-08.md)。本轮仅为 M0 静态规格检查，不是业务 Red/Green、完整 AC 通过或生产验收。

## 计划与审查修订

固定66个合成案例：17首确认、1新 key 同内容读取、4已提交同 key 读取、44拒绝；11个上下文保持 planned/not_run。8个静态方法核对身份、固定覆盖、四种原终结快照、认证/历史绑定、窗口、证据/水位/receipt、幂等差异、封账、资源增量和保护输入。测试不实现 reducer，不调用现有业务模块生成预期。

初稿65例经独立审查发现 uncertain 首确认源快照继承 queued/released，属于不可能源态；已改为 current job uncertain/lock quarantined，同时统一两个 uncertain 拒绝案例及调和案例的原证据。另补1例缺省窗口不能抹除既有 unknown/quarantine。修订前 fixture 未保存独立原始副本，本报告不补造该快照；审查发现与修正不称行为 Red。计划明确 request_changes 的 null 表示省略可选字段，非 wire null。

## 已执行历史与中途失败

最初只读基线使用仓库 Python3.12.15：unit744/744、spec559/559、M0为62 OK/1预期warning/0失败；Poetry2.5.1 锁检查通过。原始临时日志位于 /tmp/s3-terminal-cleanup-baseline-{unit,spec,m0}-2026-12-08.txt。

随后用本轮 evidence runner 正式捕获完整单元744/744（输入前后hash不变）；由于主文档已提前引用尚未落地的新ADR/fixture/计划，第二次完整规格559方法出现2失败，原样保存在 evidence/s3-terminal-attempt-confirmation-baseline-spec-2026-12-08.txt。该结果是整合中断链，不能算缺失业务行为 Red，也不能覆盖最初全绿基线。源码及单元测试此后不改，受保护的src字节检查通过后复用该744证据。

## 本轮最终执行

2026-12-08 按顺序执行如下检查，退出码均为0，关键输入在每次运行前后hash相同。

| 检查 | 实际命令 | 结果 |
| --- | --- | --- |
| 目标静态规格 | `.venv/bin/python -m unittest discover -s tests/spec -p test_terminal_attempt_confirmation_spec.py -v` | 8/8 |
| 完整规格 | `.venv/bin/python -m unittest discover -s tests/spec -v` | 567/567 |
| M0一致性 | `.venv/bin/python tools/check_m0.py` | 65 OK、1预期warning、0失败 |
| 锁一致性 | `/Users/jj/.local/bin/poetry check --lock` | All set! |
| 已跟踪差异格式 | `git diff --check` | 无输出 |

本轮先前正式运行单元744/744仍有效；保护测试确认OpenAPI、双方Schema、src及trace的16个hash与本轮基线完全一致。M0唯一warning为39个未来计划测试路径不存在。65 OK为该次JSON扫描快照，后续新增证据JSON会改变计数。目标首次即通过，无业务Red/Green宣称。

完整命令、UTC起止、退出码、方法数、输入前后SHA-256及原始日志hash写入代码路径 `evidence/s3-terminal-attempt-confirmation-checks-2026-12-08.json`；保护文件清单为 `evidence/s3-terminal-attempt-confirmation-protected-inputs-2026-12-08.json`。为保持Docker既有检查上下文，不把被排除的本轮evidence文件作为Markdown链接或测试运行依赖。报告和审查补入结果后由主代理另行作最终文档检查，不无谓重复单元。

| 冻结输入 | SHA-256 |
| --- | --- |
| ADR-0020 | `8efa7a49d8ba224e8e5c5181a5b1cf78f07f6db7021a8d1b09085803d3a3697b` |
| 66例fixture | `bb4075cdadcd52aa9d0559c1661d4c0d35b265ede65d3950f4b82dd44cf19490` |
| 静态测试 | `52419e39675fb63824fb5708df228a589f0d364078ef0b6c00c7af39b9226d80` |
| 测试计划 | `12a80e8e2b53e19a7aedf63ec0b83d534cf8245d741633439a865b91452d2976` |

## 未执行验收

可信事实签发、窗口参数/持久化、规范化算法、真实认证撤销、MySQL并发/原子性/崩溃/outbox、清扫/incident/调和恢复、检查点及receipt预算、Agent/浏览器/真实商家UAT与生产验收仍 planned/not_run。完整42条AC/trace不变；有限确认例外不授权执行或清扫。未来实现仍须单独Ready、观察目标缺失行为Red、实现并独立Green/Review。
