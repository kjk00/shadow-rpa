"""T-OPS-001-00: proposed measurement and freeze gates, no production results."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    return re.split(r"\n## ", text.split(heading, 1)[1], maxsplit=1)[0]


class ProposedOperatingTargetsTests(unittest.TestCase):
    def test_unfrozen_production_targets_and_candidate_windows_are_proposed(self) -> None:
        quality = read("docs/02-quality-attributes.md")
        statement = next(p for p in quality.split("\n\n") if "proposed" in p)
        for token in ("容量", "SLO", "RPO", "RTO", "1/3/5", "72 小时", "7 天", "生产承诺"):
            self.assertIn(token, statement)
        self.assertIn("协议格式、正确性不变量及资源安全上限不因此降为可选建议", statement)
        acceptance = section(read("docs/07-test-and-acceptance.md"), "## 7. 性能、长稳与生产目标的冻结")
        self.assertIn("proposed", acceptance)
        self.assertIn("不得将候选数值用于销售、合同或上线承诺", acceptance)

    def test_capacity_measurement_lists_workload_and_reference_environment(self) -> None:
        baseline = section(read("docs/02-quality-attributes.md"), "## 1. 先定义负载基线")
        for field in ("组织数", "活跃店铺数", "日任务数", "峰值到期任务数", "页数/记录量", "浏览器并发数", "人工等待比例", "数据保留期", "CPU/内存", "网络与平台限速", "适配器版本"):
            self.assertIn(field, baseline)
        self.assertIn("参考环境", baseline)
        self.assertIn("测量口径", baseline)
        self.assertIn("平台限流和授权频率始终优先", baseline)

    def test_latency_success_denominators_and_failure_categories_are_defined(self) -> None:
        quality = section(read("docs/02-quality-attributes.md"), "## 2. 可用性与延迟")
        rows = {}
        for line in quality.splitlines():
            if line.startswith("|"):
                cells = [c.strip() for c in line.strip("|").split("|")]
                if len(cells) == 3:
                    rows[cells[0]] = cells
        for metric in ("控制 API 可用性", "调度延迟", "排队时间", "领取后启动延迟", "业务完成率", "数据完整性", "资源稳定性"):
            self.assertIn(metric, rows)
            self.assertTrue(rows[metric][1])
            self.assertTrue(rows[metric][2])
        self.assertIn("约定窗口", rows["控制 API 可用性"][1])
        self.assertIn("p50/p95/p99", rows["调度延迟"][1])
        for category in ("系统失败", "平台失败", "人工等待", "取消", "跳过"):
            self.assertIn(category, rows["业务完成率"][1])
        acceptance = section(read("docs/07-test-and-acceptance.md"), "## 7. 性能、长稳与生产目标的冻结")
        self.assertIn("不得只以成功任务作分母", acceptance)
        self.assertIn("全部应执行任务", acceptance)

    def test_m2_measurement_baseline_is_separate_from_m4_production_freeze(self) -> None:
        quality = read("docs/02-quality-attributes.md")
        self.assertRegex(quality, r"M2 冻结首轮容量测试[^。]+实测容量基线[^。]+不形成生产承诺")
        self.assertRegex(quality, r"M4 在业务规模和部署条件确认后[^。]+冻结生产容量与 SLO/RPO/RTO 目标")
        for path in ("docs/00-project-charter.md", "docs/08-delivery-roadmap.md", "docs/07-test-and-acceptance.md"):
            with self.subTest(path=path):
                text = read(path)
                self.assertRegex(text, r"M2[^。\n]*容量[^。\n]*基线")
                self.assertRegex(text, r"M4[^。\n]*生产[^。\n]*(?:SLO|RPO|RTO)")

    def test_freeze_roles_evidence_and_recovery_definitions_are_explicit(self) -> None:
        acceptance = section(read("docs/07-test-and-acceptance.md"), "## 7. 性能、长稳与生产目标的冻结")
        for token in ("业务负责人", "开发/技术", "测试", "运维", "参考环境", "部署条件", "生产候选发布前", "数据源", "观察窗口", "备份频率与范围"):
            self.assertIn(token, acceptance)
        charter = read("docs/00-project-charter.md")
        for decision in ("DEC-002", "DEC-007d"):
            row = next(line for line in charter.splitlines() if line.startswith("| " + decision + " |"))
            self.assertIn("业务负责人", row)
            self.assertIn("运维", row)
            self.assertIn("M4", row)
            self.assertIn("冻结", row)
        quality = section(read("docs/02-quality-attributes.md"), "## 4. 灾备与恢复")
        self.assertIn("RPO（允许数据损失窗口）", quality)
        self.assertIn("RTO（服务恢复时限）", quality)
        self.assertIn("独立环境", quality)
        operations = section(read("docs/09-operations.md"), "## 8. 备份、恢复与数据删除")
        for token in ("MySQL", "对象", "密钥", "隔离环境", "M4"):
            self.assertIn(token, operations)

    def test_soak_and_uat_are_candidate_windows_with_recorded_results_required(self) -> None:
        quality = section(read("docs/02-quality-attributes.md"), "## 6. 稳定性与验收证据")
        for token in ("建议", "72 小时", "7 天", "正式目标由业务与运维", "缺少真实账号", "not_run"):
            self.assertIn(token, quality)
        acceptance = section(read("docs/07-test-and-acceptance.md"), "## 7. 性能、长稳与生产目标的冻结")
        self.assertIn("当前建议门槛", acceptance)
        self.assertIn("运行时长、中断和数据", acceptance)
        self.assertIn("不得改动统计口径制造通过", acceptance)


if __name__ == "__main__":
    unittest.main()
