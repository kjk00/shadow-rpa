# S3.25 synthetic runtime 观察项加固（ADR-0057）独立实现复审报告

## 1. 头部、角色与边界

- **切片**：ADR-0057 synthetic runtime 观察项防御纵深加固最小切片（O-A–O-F / O01–O09）。
- **角色**：独立复审者，承接 `docs/reviews/s3-synthetic-runtime-observation-hardening-implementation-2026-12-19.md`（SHA-256 `82ad8e1076165ec1dc620dada5347d7e29835d3c9b77caca1e250eab5aa42388`）的发现闭环核验；不是实现者或测试作者。
- **日期**：2026-12-19。
- **审查范围**：核验 R1（M0 metadata `result` 与证据 txt 一致性、全部 metadata 哈希真实性）、R2（O06 受控注入创建断言与 manifest 角色命中）、N1（O05 `verify_calls==1`）、N2（Red txt 头部与行为 Red 性质）；独立复跑目标/全量 unit/全量 spec/M0/`git diff --check`；确认无新阻断。
- **修改约束**：除本报告外，**未修改**任何源码、测试、文档、证据、metadata、清单或配置文件。
- **边界声明**：本报告只覆盖本地 synthetic runtime 的 ADR-0057 限定技术切片，**不代表业务批准**，不构成完整 42 条 AC/trace 通过、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 或生产验收；这些仍为 `planned/not_run`。

## 2. 重算 SHA-256

| 产物 | 重算 SHA-256 | 核对结论 |
| --- | --- | --- |
| 原实现复核报告 | `82ad8e1076165ec1dc620dada5347d7e29835d3c9b77caca1e250eab5aa42388` | 与给定一致 |
| `tests/unit/test_synthetic_source_observation_hardening.py` | `99d1d684c13a00e32c01b60d6f003db2b847057be25d89fb93108dd52067c8b9` | 与给定一致；全部 7 份 metadata 均记录该哈希 |
| `src/shadow_rpa/execution/synthetic_source.py` | `f5beb7ded3a9635717929b8c52f67a3a90ad36cf8345f06ff53cef7a3018957e` | 未变；Green metadata 记录一致 |
| v17 budget 清单 | `f43d8b6574a84f4732e664adc3977f082090bc44c2e03b7e65cd83f44bdf37c8` | 未变 |
| v17 handoff 清单 | `a708dddf112d32302457e7f7fe2169440eeb2ff215bc356c4152df9e170fd583` | 未变 |

### 2.1 新证据 txt / metadata 哈希

| 证据 | txt SHA-256 | metadata SHA-256 |
| --- | --- | --- |
| red | `67df1cb02e3463d72c47a72f6656955b5206f38c6915eeea1d80a5069c12a557` | `7bbe4e8bf5bcf3d712edf08baaa94ac7c946c3b0b1fe974fa44a845024748e28` |
| targets | `87851529329e2c87695537891f81b02f6878beace33417ecab536cd2c746a71f` | `a6d0f6c938dc598f8a943c2fd39894008a30f8a2c47c067e7dbeeee569ec240e` |
| full-unit-green | `67a8eef76306a6c6a0c6c92045e163edebffabebba35037ee807d61262a0b7df` | `77d1b16ae09519cb01780e0b49bac3def369b6786f563c5a4c63ff170c972f69` |
| full-spec-green | `75a8608574e275b1b608d95b0068566e4ec9485cb1f02dfb02e7843a812baf5b` | `110850c57f91892e70804eea3a18993a9f68f0e3a1cfa943bb5e63c65a8ea149` |
| m0-green | `cbf16f07db4a976a5e2c7ac561ec9366b0301e86943fb3fd4f35309544c46377` | `4934a54d26fae556733e2663b79bf25bf81150032949e833a0033fe2f362deba` |
| diff-check | `a73d097f192929c96868cc208fa508377d6af931fa9656015adfd1f9b57b4766` | `950a6712b7c3184d2ce8c692fad2cccc614cda95e1b13998017487bac07c698d` |
| docker-checks | `323433857db70fdee5920529e4893ed37e0e3799b16248dbccaa26aead84ab83` | `dd89235b045e5b0dbd1cae8c057163e2ab557681f4bb2ef7be7f59ec9041a294` |

全部 7 份 metadata 的 `key_sha256`/`sha256` 与 `evidence_sha256` 逐项重算通过；`utc` 与对应 txt 的 `UTC_START` 完全一致；Green metadata 记录当前源码 `f5beb7de…` 与新测试 `99d1d684…`，Red metadata 刻意记录旧源码 `27051cde…` 与 `post_red_hardened_source_sha256=f5beb7de…`（该差异为预期）。Docker 新镜像 ID `08b07705d80a` 与 txt 中 manifest list 前缀一致。

## 3. 发现闭环核验

### 3.1 R1：M0 metadata 与证据一致性

- `m0-green.metadata.json`：`result = "SUMMARY ok=409 warnings=1 failures=0"`，其 `evidence_sha256` 指向的 txt 末行同为 `SUMMARY ok=409 warnings=1 failures=0`，完全一致。
- 其余 6 份 metadata 的 `result` 均与各自 txt 末行/摘要一致：targets 89 OK、full-unit 1120 OK、full-spec 764 OK、diff-check exit 0、docker 219 ok/unit 1120/spec 764、red 9 tests/11 failures/0 errors。
- 全部 metadata 记录的新测试哈希 `99d1d684…` 与磁盘一致；key/evidence 哈希无错配。
- **结论：R1 已关闭。**

### 3.2 R2：O06 受控注入创建断言

- `tests/unit/test_synthetic_source_observation_hardening.py:491` 定义 `created = {"tree": False, "symlink": False}`。
- `:497-500` 在 `role == "manifest"` 分支先 `_inject_tree(parent_fd, ("deep", "l1", "l2"), file_name="file.txt", data=b"nested")` 再置 `created["tree"] = True`。
- `:501-504` 再 `_inject_tree(parent_fd, ("deep", "l1"), symlink=(_sentinel, "outside_link"))` 再置 `created["symlink"] = True`，随后 `:505-506` 委托原 `_write_staged`。
- `:514-516` 显式断言 `roles.count("manifest") == 1`、`created["tree"]`、`created["symlink"]`；注入失败时无法再空转通过。
- **结论：R2 已关闭。**

### 3.3 N1：O05 包装器调用次数

- `:440` 新增 `verify_calls = []`，`:443-445` 在 `fake_verify` 中 `_calls.append(1)` 且保留 `armed` 自增，`:471` 断言 `len(verify_calls) == 1`，并保留 `arm["fired"] == 1`（`:472`）。
- **结论：N1 已关闭。**

### 3.4 N2：Red 证据头部与行为 Red

- Red txt 首两行为 `UTC_START=2026-12-19T04:55:48Z` 与 `COMMAND=.venv/bin/python -B -m unittest discover -s tests/unit -p test_synthetic_source_observation_hardening.py -v`，与 Red metadata 的 `utc`/`command` 一致。
- 失败集合仍为 11 项：O01 root 0/1、O02 AssertionError/RuntimeError、O03 manifest/catalog、O04、O05 recover/reuse、O06、O07 depth8；O07 depth10、O08、O09 为预实现通过的回归守卫；末行 `FAILED (failures=11)`，无 ERROR。
- traceback 中 `synthetic_source.py:1669` 等行号仍对应旧源码 `27051cde…`，当前源码同处为 `:1691`，确认 Red 在旧源码上复跑且为行为失败。
- **结论：N2 已关闭。**

## 4. 独立复跑结果

| 命令 | 结果 |
| --- | --- |
| `.venv/bin/python -B -m unittest discover -s tests/unit -p "test_synthetic_source_*.py" -v` | `Ran 89 tests … OK` |
| `.venv/bin/python -B -m unittest discover -s tests/unit` | `Ran 1120 tests … OK` |
| `.venv/bin/python -B -m unittest discover -s tests/spec` | `Ran 764 tests … OK` |
| `.venv/bin/python -B tools/check_m0.py` | exit 0，`SUMMARY ok=409 warnings=1 failures=0`，与重建后的 metadata/txt 一致 |
| `git diff --check` | exit 0，无输出 |

Docker checks 未重复构建；重建后的证据含 `--no-cache` 完整输出、镜像 ID `08b07705d80a`、容器内 unit 1120/spec 764/M0 219 与 v17 清单引用，metadata 哈希一致。

## 5. 发现（B / R / N）

| 级别 | 计数 | 说明 |
| --- | --- | --- |
| B（阻断） | 0 | 未发现新的阻断性实现缺陷；源码哈希未变，原复核确认的 O-A–O-E/O-F 行为仍成立。 |
| R（收口前必须修复） | 0 | R1、R2 均已按 §3 关闭；无新增 R。 |
| N（非阻断观察） | 0 | N1、N2 已关闭；原复核 N3–N5（reader 未隔离 close、全局 `os.close` patch 注意项、depth10 残留由测试临时目录回收）仍为非阻断说明，不构成本次新发现。 |

## 6. 最终结论与限制声明

- **R1 已关闭、R2 已关闭；N1、N2 已关闭。**
- **B=0、R=0、N=0（本次复审无新增发现）**；ADR-0057 限定技术切片的实现复核闭环完成，无未关闭阻断项，可进入状态文档同步/收口。
- 本复审**不代表业务批准**；完整 42 条 AC/trace、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 与生产验收仍为 `planned/not_run`。
