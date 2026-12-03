"""REQ-DATA-001 / T-DATA-001-01: fixture-driven S1.2 product values.

The existing domain package must import normally. Only the absence of the
specified product API is converted to an explicit missing-behavior assertion.
No browser, HTTP, persistence, or runtime authorization is exercised.
"""

from __future__ import annotations

import copy
import dataclasses
import decimal
import importlib
import importlib.util
import json
import unittest
from datetime import datetime
from pathlib import Path
from uuid import UUID

import shadow_rpa.domain
from shadow_rpa.domain.orders import InvalidInput, RecordScope


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / "docs/test-fixtures/s1-products-v1.json").read_text(encoding="utf-8"))
FIXTURE_SNAPSHOT = copy.deepcopy(FIXTURE)
API_MODULE = "shadow_rpa.domain.products"
PRIVATE_INPUT = "SYN-PRODUCT-PRIVATE-UNMAPPED-INPUT"


def scope_from_identity(identity: dict) -> RecordScope:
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
    source = copy.deepcopy(FIXTURE["baseline"][0]["source"])
    source.update(copy.deepcopy(case.get("set", {})))
    for name in case.get("remove", []):
        source.pop(name)
    source["private_unmapped_input"] = PRIVATE_INPUT
    return source


def context_state(context: decimal.Context) -> tuple:
    return (
        context.prec, context.rounding, context.Emin, context.Emax,
        context.capitals, context.clamp, dict(context.traps), dict(context.flags),
    )


class CanonicalProductContractTests(unittest.TestCase):
    def tearDown(self) -> None:
        self.assertEqual(FIXTURE, FIXTURE_SNAPSHOT, "The reviewed fixture must not mutate")

    def product_api(self):
        self.assertIsNotNone(
            importlib.util.find_spec(API_MODULE),
            "REQ-DATA-001 missing product behavior: implement "
            "products.normalize_product and precheck_duplicate_product_ids",
        )
        # Do not mask import errors inside an existing implementation.
        module = importlib.import_module(API_MODULE)
        for name in ("normalize_product", "precheck_duplicate_product_ids", "CanonicalProduct"):
            self.assertTrue(callable(getattr(module, name, None)), f"Missing product API: {name}")
        return module

    def normalize(self, source: dict, *, scope: RecordScope | None = None):
        api = self.product_api()
        before = copy.deepcopy(source)
        try:
            return api.normalize_product(
                source, scope=scope if scope is not None else scope_from_identity(FIXTURE["identity"]),
            )
        finally:
            self.assertEqual(source, before, "Normalization must not mutate mapped source")

    def assert_product(self, result: object, expected: dict, scope: RecordScope | None = None) -> None:
        api = self.product_api()
        self.assertIsInstance(result, api.CanonicalProduct)
        if not isinstance(result, api.CanonicalProduct):
            return
        self.assertIsInstance(result.price, decimal.Decimal)
        self.assertEqual(result.price, decimal.Decimal(expected["price"]))
        self.assertEqual(result.to_dict(), expected)
        self.assertIsInstance(result.to_dict()["price"], str)
        json.dumps(result.to_dict())
        trusted = scope if scope is not None else scope_from_identity(FIXTURE["identity"])
        self.assertEqual(result.tenant_id, trusted.tenant_id)
        self.assertEqual(result.account_id, trusted.account_id)
        self.assertEqual(result.shop_key, (trusted.tenant_id, trusted.platform, trusted.shop_external_id))
        self.assertEqual(result.product_key, (trusted.tenant_id, trusted.account_id, expected["external_id"]))
        self.assertEqual(result.source_updated_at.tzinfo, datetime.fromisoformat(expected["source_updated_at"]).tzinfo)
        self.assertEqual(result.source_updated_at, datetime.fromisoformat(expected["source_updated_at"]))
        self.assertEqual(result.source_updated_at_raw, expected["source_updated_at_raw"])
        self.assertFalse(hasattr(result, "status"))
        self.assertFalse(hasattr(result, "source_created_at"))

    def assert_issues(self, result: object, expected: list[dict], source: object) -> None:
        self.assertIsInstance(result, InvalidInput)
        if not isinstance(result, InvalidInput):
            return
        self.assertEqual(dataclasses.asdict(result), {"issues": tuple(expected)})
        self.assertEqual(set(vars(result)), {"issues"})
        for issue in result.issues:
            self.assertEqual(set(vars(issue)), {"field", "code"})
        rendered = repr(result) + str(result) + json.dumps(dataclasses.asdict(result))
        self.assertNotIn(PRIVATE_INPUT, rendered)
        self.assertNotIn(repr(source), rendered)
        if isinstance(source, dict):
            for value in source.values():
                if isinstance(value, str) and len(value) > 5:
                    self.assertNotIn(value, rendered)

    def test_all_missing_fields_have_stable_order_and_no_defaults(self) -> None:
        case = FIXTURE["missing_all_case"]
        source = copy.deepcopy(case["source"])
        self.assert_issues(self.normalize(source), case["expected_issues"], source)

    def test_untrusted_source_cannot_replace_scope_or_provenance(self) -> None:
        for row in FIXTURE["baseline"]:
            with self.subTest(external_id=row["source"]["external_id"]):
                source = copy.deepcopy(row["source"])
                source.update(copy.deepcopy(FIXTURE["spoofed_source"]))
                self.assert_product(self.normalize(source), row["expected"])

    def test_decimal_price_input_is_rejected_without_conversion(self) -> None:
        source = source_for({})
        source["price"] = decimal.Decimal(source["price"])
        self.assert_issues(
            self.normalize(source), [{"field": "price", "code": "INVALID_INPUT"}], source,
        )

    def test_nested_page_is_an_independent_immutable_snapshot(self) -> None:
        vector = FIXTURE["provenance_snapshot"]
        source = source_for({"set": {"page": vector["source_page"]}})
        result = self.normalize(source)
        self.assertIsInstance(result, self.product_api().CanonicalProduct)
        source["page"]["parts"][1]["sequence"].append(4)
        self.assertEqual(result.to_dict()["provenance"]["page"], vector["expected_page"])
        with self.assertRaises(TypeError):
            result.provenance["page"]["parts"][1]["sequence"][0] = 99
        with self.assertRaises(TypeError):
            result.provenance["page"]["parts"][1]["label"] = "changed"
        with self.assertRaises(TypeError):
            result.provenance["page"] = None
        first, second = result.to_dict(), result.to_dict()
        first["provenance"]["page"]["parts"][1]["sequence"].append(5)
        second["provenance"]["page"]["parts"][1]["label"] = "changed"
        self.assertEqual(result.to_dict()["provenance"]["page"], vector["expected_page"])
        self.assertEqual(second["provenance"]["page"]["parts"][1]["sequence"], [2, 3])
        json.dumps(result.to_dict())


def baseline_check(row: dict):
    def check(self: CanonicalProductContractTests) -> None:
        self.assert_product(self.normalize(copy.deepcopy(row["source"])), row["expected"])
    return check


def valid_check(case: dict):
    def check(self: CanonicalProductContractTests) -> None:
        expected = copy.deepcopy(FIXTURE["baseline"][0]["expected"])
        expected.update(copy.deepcopy(case["expected_fields"]))
        self.assert_product(self.normalize(source_for(case)), expected)
    return check


def invalid_check(case: dict):
    def check(self: CanonicalProductContractTests) -> None:
        source = source_for(case)
        self.assert_issues(self.normalize(source), [case["expected_issue"]], source)
    return check


def duplicate_check(case: dict):
    def check(self: CanonicalProductContractTests) -> None:
        sources = copy.deepcopy(case["sources"])
        before = copy.deepcopy(sources)
        result = self.product_api().precheck_duplicate_product_ids(sources)
        self.assertEqual(sources, before)
        if case["expected_issue"] is None:
            self.assertIsNone(result)
        else:
            self.assert_issues(result, [case["expected_issue"]], sources)
    return check


def scope_check(case: dict):
    def check(self: CanonicalProductContractTests) -> None:
        source = source_for({})
        original = self.normalize(source)
        identity = copy.deepcopy(FIXTURE["identity"])
        identity.update(case["set"])
        trusted = scope_from_identity(identity)
        changed = self.normalize(source, scope=trusted)
        expected = copy.deepcopy(FIXTURE["baseline"][0]["expected"])
        for name in ("tenant_id", "account_id"):
            expected[name] = identity[name]
        expected["provenance"]["shop_external_id"] = identity["shop_external_id"]
        self.assert_product(changed, expected, trusted)
        self.assertEqual(original.shop_key != changed.shop_key, case["shop_key_differs"])
        self.assertEqual(original.product_key != changed.product_key, case["product_key_differs"])
    return check


def decimal_check(context_case: dict, source_case: dict, traps: bool, preset: bool):
    def check(self: CanonicalProductContractTests) -> None:
        with decimal.localcontext() as context:
            context.prec = context_case["precision"]
            context.rounding = getattr(decimal, context_case["rounding"])
            for signal in context_case["traps"]:
                context.traps[getattr(decimal, signal)] = traps
            context.clear_flags()
            if preset:
                for signal in context_case["traps"]:
                    context.flags[getattr(decimal, signal)] = True
            source = source_for(source_case)
            before = context_state(context)
            try:
                result = self.normalize(source)
                if "expected_issue" in source_case:
                    self.assert_issues(result, [source_case["expected_issue"]], source)
                else:
                    expected = copy.deepcopy(FIXTURE["baseline"][0]["expected"])
                    expected["price"] = source_case["expected"]
                    self.assert_product(result, expected)
            finally:
                self.assertEqual(context_state(context), before)
    return check


for index, vector in enumerate(FIXTURE["baseline"], start=1):
    setattr(CanonicalProductContractTests, f"test_baseline_{index}", baseline_check(vector))
for group, factory in (
    ("valid_cases", valid_check), ("invalid_cases", invalid_check),
    ("duplicate_precheck_cases", duplicate_check), ("scope_variants", scope_check),
):
    for vector in FIXTURE[group]:
        setattr(CanonicalProductContractTests, f"test_{group}_{vector['case_id']}", factory(vector))
for vector in FIXTURE["decimal_context_cases"]:
    valid_source = {"set": {"price": vector["price"]}, "expected": vector["expected"]}
    invalid_sources = [
        case for case in FIXTURE["invalid_cases"]
        if case["case_id"] in {"malformed_price", "non_finite_price"}
    ]
    for source_case in [valid_source, *invalid_sources]:
        suffix = source_case.get("case_id", "valid")
        for traps in (False, True):
            for preset in (False, True):
                name = f"test_context_{vector['case_id']}_{suffix}_traps_{traps}_preset_{preset}"
                setattr(CanonicalProductContractTests, name, decimal_check(vector, source_case, traps, preset))


if __name__ == "__main__":
    unittest.main()
