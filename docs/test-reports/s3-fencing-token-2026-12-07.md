# S3.4b 共享 fencing token 格式合同测试报告

日期：2026-12-07。关联 REQ-EXEC-003 → AC-EXEC-003-01 → T-EXEC-003-01，并关联 REQ-AGT-001。范围是 ADR-0018 未发布 v1 传输格式草案；不代表业务批准、完整 AC 或生产验收。

## 目标、计划与独立 Ready

目标只修共享 FencingToken.pattern 的绝对末尾约束，保持字符串/ASCII 语义、不 trim/coerce、不增加长度或数值上限。依据 `docs/test-plans/s3-fencing-token-v1.md`，测试角色独立逐字符核对49向量预期（6合法、43非法），均一致；通过固定 base URI、离线 Registry 注册本地原始 workflow schema，保留 `./workflow.schema.json` 相对引用，22完整模板原 token=7 均合法。正式测试不以内联 schema 资格探针代替完整实例验证。主代理统一 Ready 后才新增正式测试。

冻结输入 SHA-256：

| 输入 | SHA-256 |
| --- | --- |
| 修复前 OpenAPI | `4da1afcf8defe23e4900f524c815712a2133a4cc626b440d4213ce62c0afc631` |
| fixture | `6e4b389514b0273df973fe03c41d3517d3a3b10a629f2928d46c48be2bf2d397` |
| 计划 | `be68298042c75877a03a351b9a37f91d6a8f613a960b59f81e7e9257291f673c` |
| 正式测试 | `1bf3b164db050d04cc55a43df12dd0f9f5773e005e39dc8a1cce39795dbdb54b` |

## 已执行 Red

命令：`.venv/bin/python -m unittest discover -s tests/spec -p test_fencing_token_contract.py -v`。由 `docs/test-reports/evidence/s3-fencing-token-run-2026-12-07.py` 包装记录原命令、环境、UTC、退出码及输入前后身份，包装器自身退出码不冒充子命令结果。实际测试/记录解释器为仓库 `.venv/bin/python`，Python 3.12.15。

Red 于 UTC `2026-12-07T11:28:07.208876+00:00` 至 `11:28:07.545724+00:00` 执行，子命令退出1；29个 unittest 方法，23个失败 subTest，0 errors。23处失败全部是 `lf_suffix`（`1\n`）在标量和22完整对象中误被旧合同接受；1127次向量实例检查中其余1104次通过。所有模板基线及六个辅助方法通过，没有环境、导入、引用或无关字段造成的假 Red。运行前后全部捕获输入身份一致。

原始日志和元数据分别位于 `docs/test-reports/evidence/s3-fencing-token-red-2026-12-07.txt` 与同名 `-metadata.json`。

## 已执行 Green、回归与 ECMAScript 探针

主代理核验实际 Red 后放行开发，开发仅修改共享 pattern。新 OpenAPI SHA-256 为 `1a8e0ae70183d4c75be7746965750407b660238ec30bc80c3913479287b05e6f`。目标 Green 沿用同一命令、同一测试/fixture/计划字节，于 UTC `2026-12-07T11:29:45.655067+00:00` 开始：29方法、0失败/错误，1127次向量实例检查全部通过。共享对象的12处直接引用和三个完整嵌套路径均经真实 Draft202012Validator 检查；输入不变、原始相对引用、拒远程读取及撤回唯一 pattern 后的完整 OpenAPI 摘要均通过。

首次全量规格检查有意在维护历史门禁前执行并保留：554方法、1失败、0错误。唯一失败是 `test_non_target_openapi_objects_preserved` 的旧固定摘要；这是授权格式变更触发的保留门禁差异，独立于目标 Red 的23处 LF 误接受。主代理随后只在私有比较副本精确断言新 pattern 并回退该单字段，保留 ADR-0017 全部固定增量摘要及原历史摘要。未删除共享对象、替换历史 hash 或跳过增量核对。

| 检查 | 原命令 | 子命令退出码 | 结果 |
| --- | --- | --- | --- |
| 目标 Green | `.venv/bin/python -m unittest discover -s tests/spec -p test_fencing_token_contract.py -v` | 0 | 29方法，1127向量实例检查通过 |
| 首次完整规格 | `.venv/bin/python -m unittest discover -s tests/spec -v` | 1 | 554方法，只有旧摘要门禁1失败 |
| 维护后完整规格 | `.venv/bin/python -m unittest discover -s tests/spec -v` | 0 | 554方法通过 |
| 完整单元 | `.venv/bin/python -m unittest discover -s tests/unit -v` | 0 | 744方法通过 |
| 锁一致性 | `/Users/jj/.local/bin/poetry check --lock` | 0 | `All set!` |
| diff格式 | `git diff --check` | 0 | 通过 |
| ECMAScript | `node docs/test-reports/evidence/s3-fencing-token-ecmascript-probe-2026-12-07.cjs` | 0 | 旧/新各49向量，无oracle差异 |

上述日志/元数据使用 `docs/test-reports/evidence/s3-fencing-token-<phase>-2026-12-07.txt` 和同名 `-metadata.json`，phase 依次为 `target-green`、`first-full-spec`、`final-full-spec`、`unit-green`、`lock`、`diff`、`ecmascript`。每次运行捕获的所有输入前后身份均未变化；Red→Green 目标测试、fixture、计划 SHA-256 均与上表冻结身份相同。运行结束后的文档整合不由这些早期命令证明；最终 M0 静态检查及独立 Review 另记。

ECMAScript 探针实际使用 Node `v26.13.1`、V8 `14.6.202.34-node.40`。非字符串先以 `typeof value === 'string'` 拒绝，再调用原生 `RegExp.test`。旧表达式在该引擎本就拒绝单尾 LF；新表达式同样拒绝。旧/新各49向量均与固定 oracle 一致，不能将 Python 的实际 Red 推广为 ECMAScript 同类缺陷。探针仅证明本地原生正则/类型门禁，不是 JavaScript 完整 JSON Schema 验证器，也不代表全部引擎或生产接收器兼容。

## 独立 Review 与文档整合

独立[审查](../reviews/s3-fencing-token-2026-12-07.md)已完成，无本地合同阻断。审查重新执行目标29方法通过，独立递归比较确认唯一合同字段差异；七种私有单字段变异均被历史门禁拒绝，覆盖旧/错误 pattern、token.type、token新增description/maxLength、S3.4a观察水位约束与既有Uuid.type。主代理同步 README、需求、验收、路线、切片门禁、ADR 和 M0 审查当前状态，冻结 fixture/计划不变，S3.4a 历史记录保留。

整合后主代理实跑规格554/554、0失败/错误，M0静态59项OK、1条预期warning、0失败；warning仍为39个未来业务测试路径。原始日志与元数据为 s3-fencing-token-integrated-spec-2026-12-07 和 s3-fencing-token-final-m0-2026-12-07，均退出0、捕获输入前后身份不变。M0的59是运行时JSON扫描快照，尚不含运行结束后新写入的该次自身metadata；新增证据JSON导致OK条数递增，不代表新增业务能力。git diff --check在文档整合后也通过。

## 未执行验收边界

Context7 对新增离线 Registry API 的检索尝试返回 `fetch failed`，网页补检未取得内容；本地实际安装 API 的资格探针及正式离线实例运行均已成功。未据此承诺其他版本或运行环境支持。

六个运行时上下文继续 planned/not_run：权威租约/token、认证与归属、token 分配单调性、真实锁与并发、请求/持久化宽度及资源限制、生产 HTTP/Agent 接收和跨语言兼容。42条完整 AC/trace 继续 planned/not_run。MySQL/Redis、Docker 新构建、浏览器、商家平台、业务 UAT 与生产验收均不在本轮执行范围。
