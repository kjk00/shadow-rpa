# S3.25 synthetic publish 生效点加固（ADR-0056）独立实现复核复评报告（2026-12-19）

## 1. 头部、范围与边界

- **切片**：ADR-0056“synthetic publish 生效点目录 fd 绑定、故障窗口与暂存清理加固最小切片”。
- **复评日期**：2026-12-19。
- **复评范围**：针对前次独立实现复核报告（`docs/reviews/s3-synthetic-publish-effect-hardening-implementation-2026-12-19.md`）提出的 R1、R2 与 N1 的整改进行聚焦复评；核对测试文件新哈希、源码与 v16 清单未变、新证据集一致性，独立重跑主机与容器门禁。除新建本报告外，**未修改**任何其他文件。
- **边界声明**：本切片仅加固本地 synthetic runtime 的 publish 生效点、故障窗口与暂存清理，**不代表业务批准**，不构成完整 42 条 AC/trace 通过、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 或生产验收；这些仍为 planned/not_run。

## 2. 被审查产物与重算 SHA-256

所有哈希均由本角色对磁盘文件重新计算并与题述值核对。

| 产物 | 重算 SHA-256 | 结论 |
| --- | --- | --- |
| `tests/unit/test_synthetic_source_publish_hardening.py` | `94856f748b2ef12f03ff3295ea5e3539ec13bc0528c1c74f50bd1952693573d6` | 与给定新值一致；旧值 `3e209668…` 已被替换 |
| `src/shadow_rpa/execution/synthetic_source.py` | `27051cde9eeab742a8a00225b54037339db3cd6ce933c845d445dae0f6848e15` | 与上次一致，未改动 |
| v16 protected-inputs `…budget…v16-2026-12-19.json` | `2b586b0678b075d3e70d41941f7265592a9f28c11edf076802f1d720dd4ac8e0` | 与上次一致，未改动；70 项受保护输入哈希全部匹配 |
| v16 handoff `…handoff…v16-2026-12-19.json` | `9c94e95766e9aeb0653d6ea2b2dfb1a484bda46613563442291977e3d65f13c8` | 与上次一致，未改动；57 项受保护输入哈希全部匹配 |
| v15 protected-inputs / handoff | `020f866e…` / `d4b66137…` | 与上次一致，历史原字节保留 |
| `docs/adr/0056-synthetic-publish-effect-identity-hardening.md` | `796fcf790c779b6bf7fe51271cafb846b10da4ee42a6af052f3f442a6f9ab882` | 冻结规格未变 |
| `docs/test-plans/s3-synthetic-publish-effect-hardening-v1.md` | `f3ef33e20dee85cf93171a3d246716021e07613d8cd66cb92fad2079c2161dfb` | 冻结计划未变 |
| `docs/reviews/s3-synthetic-publish-effect-hardening-ready-2026-12-19.md` | `b928d4e4cc42ca42f8584e00817eccf8eec72588a99d31d2b1e5bf848443b615` | 独立 Ready 审查未变 |
| 前次实现复核报告 `…implementation-2026-12-19.md` | `31cc0e25065167929a7dd02b5b43c57b905e472c93d49673778f0eff89e63e14` | 新证据 metadata 引用一致，报告未改 |

说明：v16 两份清单均不跟踪 `tests/unit/test_synthetic_source_publish_hardening.py`，因此测试文件修订不需要也不应触发 v16 清单变更；v15/v16 文件字节保持原样。

### 2.1 新 review-fix 证据哈希

| 证据前缀 `s3-synthetic-publish-effect-hardening-review-fix-`（2026-12-19） | txt SHA-256 | metadata SHA-256 |
| --- | --- | --- |
| `targets` | `ab316fcc2cdc2b4cc823f3544e3c0a06d93967ef437edf82fa527e65a071f05c` | `1afa37bd4143c1e3c7a6c5fb556291d6ea8ee553edac81cefeccac4d277a0453` |
| `full-unit-green` | `79d9894a0bea117b03a1a325681fe8fa7dc09559fa9776ca110dc46317777e35` | `657556ef9bcaf0d6b6303cf6083129f81f3ac92e67d226a273bd72bf55d50a31` |
| `full-spec-green` | `b8b952f9d9758c38002659c55ae0a4930400e62396ecfa1b57818923517e2880` | `10ba1ba92801eb1e6795f5b61c944c0e7da5f266a10860c6bfdcaa6f40d165cf` |
| `m0-green` | `b1a190f0db1542778278703b829e4445bf37a0dae63b00320602b65d55c6e6b6` | `70e54709fc050e231165125dae235764c53fd003103f862d156bbf8cd6099609` |
| `diff-check` | `61010c3736d9406f4ddc6fc69a06669f9fa18217b231a7a1c067e965927c511d` | `ca2f4e327ec40295418fbd030fc8b48b18b7684cace0b1a34d3f2453d0752987` |
| `docker-checks` | `6c013a7c6baff8d98698a46129377731120a9a0f774d0805f2bb47aa05e48251` | `947db3aa59153186929a1200a0383fdf50cbc756753596dca9f209b13ef5c472` |

全部新 metadata 的 `evidence_sha256`、`evidence.sha256`、`key_sha256` 与实际磁盘文件一致；`key_sha256` 已同步引用新测试文件哈希 `94856f74…`、未变源码 `27051cde…`、两份 v16 清单及前次实现复核报告 `31cc0e25…`。旧证据集 7 个 txt 的哈希与上次复核记录逐一一致，历史记录未被改写。

## 3. 实际执行的独立命令与结果

均在 `/Users/jj/ai-project/lunwenxiugai/shadow-rpa` 执行：

1. **哈希与清单核对**：`shasum -a 256` 与 Python 脚本重算测试文件、源码、v15/v16 清单、新证据 txt/metadata 及 metadata 引用哈希。
   - 结果：全部与给定/记录一致；v16 两份清单 70/57 项受保护输入经 `protected_input_bytes` 规范化后哈希全部匹配；旧证据 txt 哈希不变。
2. **目标测试**：`.venv/bin/python -B -m unittest discover -s tests/unit -p "test_synthetic_source_*.py" -v`
   - 结果：`Ran 80 tests … OK`，退出码 0。
3. **全量 unit**：`.venv/bin/python -B -m unittest discover -s tests/unit`
   - 结果：`Ran 1111 tests … OK`，退出码 0。
4. **全量 spec**：`.venv/bin/python -B -m unittest discover -s tests/spec`
   - 结果：`Ran 764 tests … OK`，退出码 0。
5. **M0 检查**：`.venv/bin/python -B tools/check_m0.py`
   - 结果：退出码 0，`SUMMARY ok=400 warnings=1 failures=0`，`traceability rows checked (42)`。新证据记录为 `ok=397`，经 diff 确认差值恰为证据生成后新增的 3 个 review-fix metadata JSON（`diff-check`、`docker-checks`、`m0-green`），不改变通过结论。
6. **`git diff --check`**：退出码 0，无输出。
7. **Docker 容器检查**：`docker compose run --rm checks`（复用 review-fix 证据中 `--no-cache` 重建后的镜像）
   - 结果：退出码 0；容器内 unit `Ran 1111 tests … OK`、spec `Ran 764 tests … OK`、M0 `SUMMARY ok=217 warnings=1 failures=0`，与新证据 `docker-checks` 输出一致。

## 4. 整改闭环核对表（R1 / R2 / N1）

| ID | 复核位置（新测试文件行号） | 核对结果 | 说明 |
| --- | --- | --- | --- |
| **R1** | `tests/unit/test_synthetic_source_publish_hardening.py:226-252`、`:262-283` | **已关闭** | ① 公开面：除既有 `__all__`、`publish`、`recover_original` 外，新增 `runtime.read` 参数名与全部 `KEYWORD_ONLY` 检查（`:237-242`）、`runtime.close` 无参数检查（`:243`）、`create_synthetic_runtime` 参数名及 `KEYWORD_ONLY`/`VAR_KEYWORD` 检查（`:244-252`）；与实现 `synthetic_source.py:1033`、`:1045`、`:1056`、`:1683`、`:2057-2058` 一致。② `-100` 检查新增 `UnaryOp(USub, Constant(100))` 分支（`:266-269`），并新增对所有 `ast.Name` 的 `AT_FDCWD` 拒绝（`:270-272`）；原 `Constant` 检查保留但不再空转。③ rename 原语断言 `len(args)>=3`、`args[0]` 与 `args[2]` 均为 `ast.Name` 且 `id == "parent_fd"`（`:273-283`），与实现 `synthetic_source.py:960`、`:964` 的实际调用精确匹配；独立 AST 复核确认源码无 `-100`/`AT_FDCWD` 且调用参数确为 `parent_fd`。 |
| **R2** | `tests/unit/test_synthetic_source_publish_hardening.py:371-374`（H04）、`:433-435`（H07）；既有 H03 `:340-341`、H06 `:411-412` | **已关闭** | H04 的 symlink 与 file 两子例均断言 `events["package_before_publish"]["error_code"] == SNAPSHOT`；H07 断言 `events["catalog_before_publish"]["error_code"] == SNAPSHOT`；H03/H06 原断言保留，H03/H04/H06/H07 四处 trace 覆盖完整，符合冻结测试计划 H14 要求。独立运行目标测试通过，且上次独立探测已确认实现确实记录 `SYNTHETIC_SNAPSHOT_CHANGED`。 |
| **N1** | `tests/unit/test_synthetic_source_publish_hardening.py:482-488`（H10）、`:563-570`（H14） | **已处理** | 两处 trace 脱敏禁止列表均新增 `context["catalog_root"]`、`context["package_root"]`、`self.tmp`，与既有 `/tmp/`、`catalog_bytes`、`manifest_bytes`、`sha256` 等并列；在 macOS 主机路径下也能捕获实际根路径泄漏。 |

其他核对：
- 新测试仍使用冻结蓝图字节与手算预期作为 oracle，未从被测 API 推导期望；故障注入接缝仍仅为 `_write_staged(parent_fd, name, data, state, role, t0)` 与 `_ensure_parent(root_fd, name)`，包装器只按参数转发/抛错、不依赖返回值形状；未发现测试弱化或删减既有断言。
- 源码与 v16 清单未变，因此上次复核关于实现行为（H-A/H-B/H-C/H-D、fd 绑定、父目录身份、故障窗口、清理、负证明）的结论继续成立；本次未发现新引入的行为风险。

## 5. 新证据内部一致性与边界声明核对

- `targets` 证据 txt：`Ran 80 tests … OK`，metadata：`exit=0`、`80 tests OK (14 hardening + 66 existing)`，与主机独立运行一致。
- `full-unit-green`：txt `Ran 1111 tests … OK`，metadata `exit=0`；`full-spec-green`：txt `Ran 764 tests … OK`，metadata `exit=0`；主机独立运行一致。
- `m0-green`：txt `SUMMARY ok=397 warnings=1 failures=0`、`traceability rows checked (42)`，metadata `exit=0`、`M0 static checks OK`；主机运行 `ok=400` 的差值已解释为 3 个后建 metadata JSON。
- `diff-check`：txt 仅含命令与 UTC，metadata `exit=0`、`git diff --check clean`；主机独立运行退出码 0。
- `docker-checks`：txt 首行命令为 `docker compose build --no-cache checks && docker compose run --rm checks`，包含 v16 两份清单解析输出、M0 `SUMMARY ok=217 warnings=1 failures=0`、unit `Ran 1111 tests … OK`、spec `Ran 764 tests … OK`；metadata `exit=0`、`note` 明确记录 review-fix 迭代与 `--no-cache` 重建、v16 manifests 在上下文中；与本次 `docker compose run --rm checks` 独立结果一致。
- 新证据 txt/metadata 中未发现业务批准、完整 42 条 AC 完成或生产验收声明；全部 metadata 引用哈希与磁盘一致。

## 6. 剩余/新发现（B / R / N）

- **B（阻断）：0**。
- **R（收口前必须修复）：0**；R1、R2 均已关闭。
- **N（非阻断观察）：无新增阻断性观察**。前次报告中的 N2–N7（H12 未直接断言 fd 计数、`_cleanup_stage` 固定两级遍历、部分 finally close 未捕获、`_root_ok` fstat OSError 边界、重试前 gate 计数同步、`_recover` 异常捕获范围）因源码未变仍然存在，均为非阻断观察，不影响本次 R1/R2/N1 闭环与收口结论。H01 中保留的 `ast.Constant` `-100` 检查（`:263-265`）在 Python AST 下仍属冗余，但已有 `UnaryOp` 与 `AT_FDCWD` 检查覆盖，不构成缺陷。

## 7. 最终结论

- **R1、R2 已全部关闭，N1 已处理；未关闭的阻断项 B=0、需修复项 R=0。**
- 测试文件新哈希 `94856f74…` 与全部新证据、metadata 一致；源码 `27051cde…` 与 v16 清单未变且受保护输入哈希全部匹配；旧证据与 v15 历史记录保留；主机与容器门禁全部通过。
- **支持本切片按当前本地合成技术范围收口**（以状态文档同步等既定流程另行完成为前提）；该结论仅指本地 synthetic runtime 的 ADR-0056 最小技术切片。
- **限制声明**：本复评仅针对本地合成技术切片，**不代表业务批准**；完整 42 条 AC/trace、真实平台来源、服务事务、跨进程互斥、断电持久、商家 UAT 与生产验收仍为 planned/not_run。
