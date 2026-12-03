"""REQ-DATA-001 / T-DATA-001-01: reviewed S1.1 boundary vectors.

These pure-value checks do not cover products, persistence, HTTP, or runtime
authorization. Existing passing cases are regression evidence, not TDD Red.
"""

from __future__ import annotations

import copy
import dataclasses
import decimal
import json
import unittest
from datetime import datetime
from pathlib import Path
from uuid import UUID

from shadow_rpa.domain.orders import (
    CanonicalOrder, InvalidInput, RecordScope, normalize_order,
    precheck_duplicate_order_ids,
)


ROOT = Path(__file__).resolve().parents[2]
BOUNDARY_PATH = ROOT / "docs/test-fixtures/s1-order-boundaries-v1.json"
BOUNDARIES = json.loads(BOUNDARY_PATH.read_text(encoding="utf-8"))
BASE = json.loads((ROOT / BOUNDARIES["base_fixture"]).read_text(encoding="utf-8"))
BASE_ORDER = next(
    row for row in BASE["baseline"]["orders"]
    if row["source"]["external_id"] == BOUNDARIES["base_order_external_id"]
)
SYNTHETIC_SECRET = "SYN-PRIVATE-INPUT-DO-NOT-ECHO"


def scope() -> RecordScope:
    identity = BASE["identity"]
    return RecordScope(
        tenant_id=UUID(identity["tenant_id"]),
        account_id=UUID(identity["account_id"]),
        platform=identity["platform"],
        shop_external_id=identity["shop_external_id"],
        job_id=UUID(identity["job_id"]),
        attempt_id=UUID(identity["attempt_id"]),
        batch_id=identity["batch_id"],
        observed_at=datetime.fromisoformat(identity["observed_at"]),
    )


def source_for(case: dict) -> dict:
    source = copy.deepcopy(BASE_ORDER["source"])
    source.update(copy.deepcopy(case.get("set", {})))
    for field in case.get("remove", []):
        source.pop(field)
    source["private_unmapped_input"] = SYNTHETIC_SECRET
    return source


def context_state(context: decimal.Context) -> tuple:
    return (
        context.prec, context.rounding, context.Emin, context.Emax,
        context.capitals, context.clamp, dict(context.traps), dict(context.flags),
    )


class S1OrderBoundaryTests(unittest.TestCase):
    def assert_issue(self, result: object, expected: dict, source: object) -> None:
        self.assertIsInstance(result, InvalidInput)
        if not isinstance(result, InvalidInput):
            return
        self.assertEqual(dataclasses.asdict(result), {"issues": (expected,)})
        self.assertEqual(set(vars(result)), {"issues"})
        for issue in result.issues:
            self.assertEqual(set(vars(issue)), {"field", "code"})
        rendered = repr(result) + str(result) + json.dumps(dataclasses.asdict(result))
        self.assertNotIn(SYNTHETIC_SECRET, rendered)
        self.assertNotIn(repr(source), rendered)
        # The exact two-field shape excludes raw inputs even where a short
        # rejected value (e.g. 123) could occur incidentally in other text.
        if isinstance(source, dict):
            for value in source.values():
                if isinstance(value, str) and len(value) > 5:
                    self.assertNotIn(value, rendered)

    def test_nested_provenance_is_a_snapshot_and_serialization_is_independent(self) -> None:
        vector = BOUNDARIES["provenance_snapshot"]
        source = source_for({})
        source["page"] = copy.deepcopy(vector["source_page"])
        result = normalize_order(source, scope=scope())
        self.assertIsInstance(result, CanonicalOrder)
        if not isinstance(result, CanonicalOrder):
            return
        source["page"]["parts"].append(3)
        self.assertEqual(result.to_dict()["provenance"]["page"], vector["expected_page"])
        with self.assertRaises(TypeError):
            result.provenance["page"]["parts"][0] = 99
        with self.assertRaises(TypeError):
            result.provenance["page"]["replacement"] = 99
        first = result.to_dict()
        second = result.to_dict()
        first["provenance"]["page"]["parts"].append(4)
        self.assertEqual(second["provenance"]["page"], vector["expected_page"])
        self.assertEqual(result.to_dict()["provenance"]["page"], vector["expected_page"])
        json.dumps(second)


def valid_check(case: dict):
    def check(self: S1OrderBoundaryTests) -> None:
        result = normalize_order(source_for(case), scope=scope())
        self.assertIsInstance(result, CanonicalOrder)
        if not isinstance(result, CanonicalOrder):
            return
        serialized = result.to_dict()
        for field, expected in case["expected_fields"].items():
            self.assertEqual(serialized[field], expected, field)
        json.dumps(serialized)
    return check


def invalid_check(case: dict):
    def check(self: S1OrderBoundaryTests) -> None:
        source = source_for(case)
        result = normalize_order(source, scope=scope())
        self.assert_issue(result, case["expected_issue"], source)
    return check


def duplicate_check(case: dict):
    def check(self: S1OrderBoundaryTests) -> None:
        sources = [{"external_id": value} for value in case["external_ids"]]
        result = precheck_duplicate_order_ids(sources)
        if case["expected_issue"] is None:
            self.assertIsNone(result)
        else:
            self.assert_issue(result, case["expected_issue"], sources)
    return check


def configure_context(context: decimal.Context, case: dict, traps: bool, preset: bool) -> None:
    context.prec = case["precision"]
    context.rounding = getattr(decimal, case["rounding"])
    for signal in case["traps"]:
        context.traps[getattr(decimal, signal)] = traps
    context.clear_flags()
    if preset:
        context.flags[decimal.Inexact] = True
        context.flags[decimal.Rounded] = True


def decimal_value_check(case: dict):
    def check(self: S1OrderBoundaryTests) -> None:
        with decimal.localcontext() as context:
            configure_context(context, case, traps=True, preset=False)
            source = source_for({"set": {"total_amount": case["amount"]}})
            result = normalize_order(source, scope=scope())
            self.assertIsInstance(result, CanonicalOrder)
            if isinstance(result, CanonicalOrder):
                self.assertEqual(result.total_amount, decimal.Decimal(case["expected"]))
                self.assertEqual(result.to_dict()["total_amount"], case["expected"])
    return check


def decimal_context_check(case: dict, source_case: dict, traps: bool, preset: bool):
    def check(self: S1OrderBoundaryTests) -> None:
        with decimal.localcontext() as context:
            configure_context(context, case, traps=traps, preset=preset)
            source = source_for(source_case)
            before = context_state(context)
            try:
                result = normalize_order(source, scope=scope())
                if "expected_issue" in source_case:
                    self.assert_issue(result, source_case["expected_issue"], source)
                else:
                    self.assertIsInstance(result, CanonicalOrder)
                    if isinstance(result, CanonicalOrder):
                        self.assertEqual(
                            result.total_amount, decimal.Decimal(source_case["expected"]),
                        )
                        self.assertEqual(
                            result.to_dict()["total_amount"], source_case["expected"],
                        )
            finally:
                self.assertEqual(context_state(context), before)
    return check


for vector in BOUNDARIES["valid_cases"]:
    setattr(S1OrderBoundaryTests, "test_valid_" + vector["case_id"], valid_check(vector))
for vector in BOUNDARIES["invalid_cases"]:
    setattr(S1OrderBoundaryTests, "test_invalid_" + vector["case_id"], invalid_check(vector))
for vector in BOUNDARIES["duplicate_precheck_cases"]:
    setattr(S1OrderBoundaryTests, "test_precheck_" + vector["case_id"], duplicate_check(vector))
for vector in BOUNDARIES["decimal_context_cases"]:
    setattr(S1OrderBoundaryTests, "test_decimal_value_" + vector["case_id"], decimal_value_check(vector))

context_vector = BOUNDARIES["decimal_context_cases"][0]
context_sources = [
    {
        "case_id": vector["case_id"],
        "set": {"total_amount": vector["amount"]},
        "expected": vector["expected"],
    }
    for vector in BOUNDARIES["decimal_context_cases"]
] + [
    vector for vector in BOUNDARIES["invalid_cases"]
    if vector["case_id"] in {"malformed_amount", "not_finite_amount"}
]
for vector in context_sources:
    for traps in (False, True):
        for preset in (False, True):
            name = f"test_decimal_context_{vector['case_id']}_traps_{traps}_preset_{preset}"
            setattr(
                S1OrderBoundaryTests, name,
                decimal_context_check(context_vector, vector, traps, preset),
            )


if __name__ == "__main__":
    unittest.main()
