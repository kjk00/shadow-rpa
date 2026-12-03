"""Behavior checks for the proposed S1.1 canonical order contract.

The core fixture cases are reviewed synthetic data and do not exercise
persistence or runtime tenancy. Supplemental tests check defensive boundaries.
"""

from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

from shadow_rpa.domain.orders import (
    CanonicalOrder,
    InvalidInput,
    RecordScope,
    normalize_order,
    precheck_duplicate_order_ids,
)


ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "docs/test-fixtures/controlled-browser-v1.json"


def load_fixture() -> dict:
    with FIXTURE_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def scope_from_fixture(identity: dict) -> RecordScope:
    return RecordScope(
        tenant_id=UUID(identity["tenant_id"]),
        account_id=UUID(identity["account_id"]),
        platform=identity["platform"],
        shop_external_id=identity["shop_external_id"],
        job_id=UUID(identity["job_id"]),
        attempt_id=UUID(identity["attempt_id"]),
        batch_id=identity["batch_id"],
        observed_at=datetime.fromisoformat(identity["observed_at"].replace("Z", "+00:00")),
    )


class CanonicalOrderContractTests(unittest.TestCase):
    def test_baseline_orders_match_fixture_field_by_field(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])

        for row in fixture["baseline"]["orders"]:
            source = dict(row["source"])
            source.update(
                {
                    "tenant_id": "SYN-UNTRUSTED-TENANT",
                    "account_id": "SYN-UNTRUSTED-ACCOUNT",
                    "platform": "untrusted-platform",
                    "shop_external_id": "SYN-UNTRUSTED-SHOP",
                    "job_id": "SYN-UNTRUSTED-JOB",
                    "attempt_id": "SYN-UNTRUSTED-ATTEMPT",
                    "batch_id": "SYN-UNTRUSTED-BATCH",
                    "observed_at": "not-a-trusted-timestamp",
                }
            )
            with self.subTest(external_id=row["source"]["external_id"]):
                result = normalize_order(source, scope=scope)
                self.assertIsInstance(result, CanonicalOrder)
                if not isinstance(result, CanonicalOrder):
                    continue
                self.assertIsInstance(result.total_amount, Decimal)
                self.assertEqual(result.total_amount, Decimal(row["expected"]["total_amount"]))

                expected = dict(row["expected"])
                expected_provenance = dict(expected["provenance"])
                expected_provenance.pop("fixture_id")
                expected_provenance.pop("case_id")
                expected["provenance"] = expected_provenance
                self.assertEqual(result.to_dict(), expected)
                self.assertEqual(result.tenant_id, scope.tenant_id)
                self.assertEqual(
                    result.shop_key,
                    (scope.tenant_id, scope.platform, scope.shop_external_id),
                )
                self.assertEqual(
                    result.order_key,
                    (scope.tenant_id, scope.account_id, row["source"]["external_id"]),
                )

    def test_missing_required_amount_returns_redacted_field_issue(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])
        case = next(row for row in fixture["cases"] if row["case_id"] == "missing_required_field")
        source = dict(fixture["baseline"]["orders"][0]["source"])
        source["external_id"] = case["input_external_id"]
        source.pop("total_amount")

        result = normalize_order(source, scope=scope)

        self.assertIsInstance(result, InvalidInput)
        if not isinstance(result, InvalidInput):
            return
        self.assertEqual(len(result.issues), 1)
        self.assertEqual((result.issues[0].field, result.issues[0].code), ("total_amount", case["expected_error_code"]))
        self.assertNotIn(case["input_external_id"], repr(result))

    def test_excess_money_scale_is_rejected_without_echoing_value(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])
        case = next(row for row in fixture["cases"] if row["case_id"] == "invalid_money_precision")
        source = dict(fixture["baseline"]["orders"][0]["source"])
        source["total_amount"] = case["input_total_amount"]

        result = normalize_order(source, scope=scope)

        self.assertIsInstance(result, InvalidInput)
        if not isinstance(result, InvalidInput):
            return
        self.assertEqual(len(result.issues), 1)
        self.assertEqual((result.issues[0].field, result.issues[0].code), ("total_amount", case["expected_error_code"]))
        self.assertNotIn(case["input_total_amount"], repr(result))

    def test_same_scope_and_external_id_produce_the_same_order_key(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])
        case = next(row for row in fixture["cases"] if row["case_id"] == "duplicate_external_id")
        baseline_source = fixture["baseline"]["orders"][0]["source"]
        normalized_orders = []
        for value in case["input_external_ids"]:
            source = dict(baseline_source)
            source["external_id"] = value
            normalized = normalize_order(source, scope=scope)
            self.assertIsInstance(normalized, CanonicalOrder)
            if isinstance(normalized, CanonicalOrder):
                normalized_orders.append(normalized)

        self.assertEqual(len(normalized_orders), len(case["input_external_ids"]))
        self.assertEqual(normalized_orders[0].order_key, normalized_orders[1].order_key)

    def test_duplicate_order_ids_fail_the_pure_batch_precheck(self) -> None:
        fixture = load_fixture()
        case = next(row for row in fixture["cases"] if row["case_id"] == "duplicate_external_id")
        sources = [{"external_id": value} for value in case["input_external_ids"]]

        result = precheck_duplicate_order_ids(sources)

        self.assertIsInstance(result, InvalidInput)
        if not isinstance(result, InvalidInput):
            return
        self.assertEqual(len(result.issues), 1)
        self.assertEqual((result.issues[0].field, result.issues[0].code), ("external_id", case["expected_error_code"]))
        self.assertNotIn(case["input_external_ids"][0], repr(result))

    def test_invalid_currency_shape_is_rejected_without_echoing_value(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])
        source = dict(fixture["baseline"]["orders"][0]["source"])
        source["currency"] = "cny"

        result = normalize_order(source, scope=scope)

        self.assertIsInstance(result, InvalidInput)
        if isinstance(result, InvalidInput):
            self.assertEqual(result.issues[0].field, "currency")
            self.assertNotIn("cny", repr(result))

    def test_record_scope_rejects_naive_or_non_utc_observed_at(self) -> None:
        fixture = load_fixture()
        identity = fixture["identity"]
        scope_values = {
            "tenant_id": UUID(identity["tenant_id"]),
            "account_id": UUID(identity["account_id"]),
            "platform": identity["platform"],
            "shop_external_id": identity["shop_external_id"],
            "job_id": UUID(identity["job_id"]),
            "attempt_id": UUID(identity["attempt_id"]),
            "batch_id": identity["batch_id"],
        }

        with self.assertRaises(ValueError):
            RecordScope(**scope_values, observed_at=datetime(2026, 12, 2))
        with self.assertRaises(ValueError):
            RecordScope(
                **scope_values,
                observed_at=datetime(2026, 12, 2, tzinfo=timezone(timedelta(hours=8))),
            )

    def test_record_scope_provenance_is_immutable_and_serialized_as_a_copy(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])
        source = dict(fixture["baseline"]["orders"][0]["source"])
        result = normalize_order(source, scope=scope)
        self.assertIsInstance(result, CanonicalOrder)
        if not isinstance(result, CanonicalOrder):
            return

        with self.assertRaises(TypeError):
            result.provenance["page"] = 99
        serialized = result.to_dict()
        serialized["provenance"]["page"] = 99
        self.assertEqual(result.provenance["page"], source["page"])

    def test_source_time_requires_rfc3339_separator_and_offset(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])
        source = dict(fixture["baseline"]["orders"][0]["source"])
        source["created_at_raw"] = "2026-11-30 09:15:00+08:00"

        result = normalize_order(source, scope=scope)

        self.assertIsInstance(result, InvalidInput)
        if isinstance(result, InvalidInput):
            self.assertEqual(result.issues[0].field, "created_at_raw")

    def test_empty_required_strings_are_rejected(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])
        baseline = fixture["baseline"]["orders"][0]["source"]

        for field_name in ("external_id", "status"):
            source = dict(baseline)
            source[field_name] = ""
            with self.subTest(field=field_name):
                result = normalize_order(source, scope=scope)
                self.assertIsInstance(result, InvalidInput)
                if isinstance(result, InvalidInput):
                    self.assertEqual(result.issues[0].field, field_name)

    def test_duplicate_precheck_rejects_empty_external_id(self) -> None:
        result = precheck_duplicate_order_ids([{"external_id": ""}])

        self.assertIsInstance(result, InvalidInput)
        if isinstance(result, InvalidInput):
            self.assertEqual(result.issues[0].field, "external_id")
            self.assertNotIn("''", repr(result))

    def test_negative_zero_serializes_as_nonnegative_zero(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])
        source = dict(fixture["baseline"]["orders"][0]["source"])
        source["total_amount"] = "-0.00"

        result = normalize_order(source, scope=scope)

        self.assertIsInstance(result, CanonicalOrder)
        if isinstance(result, CanonicalOrder):
            self.assertEqual(result.to_dict()["total_amount"], "0.0000")

    def test_source_time_with_more_than_microsecond_precision_is_rejected(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])
        source = dict(fixture["baseline"]["orders"][0]["source"])
        source["created_at_raw"] = "2026-11-30T09:15:00.1234567+08:00"

        result = normalize_order(source, scope=scope)

        self.assertIsInstance(result, InvalidInput)
        if isinstance(result, InvalidInput):
            self.assertEqual(result.issues[0].field, "created_at_raw")

    def test_nested_provenance_is_deeply_immutable(self) -> None:
        fixture = load_fixture()
        scope = scope_from_fixture(fixture["identity"])
        source = dict(fixture["baseline"]["orders"][0]["source"])
        source["page"] = {"parts": [1, 2]}

        result = normalize_order(source, scope=scope)

        self.assertIsInstance(result, CanonicalOrder)
        if not isinstance(result, CanonicalOrder):
            return
        source["page"]["parts"].append(3)
        with self.assertRaises(TypeError):
            result.provenance["page"]["parts"][0] = 9
        serialized = result.to_dict()
        serialized["provenance"]["page"]["parts"].append(4)
        self.assertEqual(result.to_dict()["provenance"]["page"]["parts"], [1, 2])


if __name__ == "__main__":
    unittest.main()
