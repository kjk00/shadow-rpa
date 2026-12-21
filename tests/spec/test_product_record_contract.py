"""Explicit S1.2 fixture/HTTP-draft structural and pattern checks.

This is not a JSON Schema validator and does not execute HTTP DTO mapping,
authentication, ingestion, or a complete Draft 2020-12 validation.
"""

from __future__ import annotations

import io
from tools.m0_trace_migration import normalize_traceability_bytes
import csv
import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OPENAPI = json.loads((ROOT / "docs/contracts/openapi.json").read_text(encoding="utf-8"))
SCHEMAS = OPENAPI["components"]["schemas"]
PRODUCTS = json.loads((ROOT / "docs/test-fixtures/s1-products-v1.json").read_text(encoding="utf-8"))
ORDERS = json.loads((ROOT / "docs/test-fixtures/controlled-browser-v1.json").read_text(encoding="utf-8"))


class ProductRecordContractSpec(unittest.TestCase):
    def test_fixture_links_to_existing_requirement_acceptance_and_trace(self) -> None:
        with io.StringIO(normalize_traceability_bytes((ROOT / "docs/traceability.csv").read_bytes()).decode("utf-8")) as handle:
            rows = list(csv.DictReader(handle))
        trace = [
            row for row in rows
            if all(row[name] == PRODUCTS[name] for name in ("requirement_id", "acceptance_id", "test_id"))
        ]
        self.assertEqual(len(trace), 1)
        self.assertEqual((trace[0]["status"], trace[0]["evidence"]), ("planned", "not_run"))
        expected = PRODUCTS["required_source_fields"]
        self.assertEqual(expected, ["external_id", "title", "price", "currency", "updated_at_raw", "source_timezone"])
        self.assertEqual([issue["field"] for issue in PRODUCTS["missing_all_case"]["expected_issues"]], expected)
        for group in ("valid_cases", "invalid_cases", "duplicate_precheck_cases", "scope_variants"):
            case_ids = [case["case_id"] for case in PRODUCTS[group]]
            self.assertEqual(len(case_ids), len(set(case_ids)), group)
        self.assertTrue(all(set(expected) <= set(row["source"]) for row in PRODUCTS["baseline"]))

    def test_record_times_and_raw_values_are_required_and_use_utc_schema(self) -> None:
        self.assertEqual(SCHEMAS["UtcTimestamp"]["type"], "string")
        self.assertEqual(SCHEMAS["UtcTimestamp"]["format"], "date-time")
        for name, source_times in (
            ("OrderRecord", ("source_created_at", "source_updated_at")),
            ("ProductRecord", ("source_updated_at",)),
        ):
            schema = SCHEMAS[name]
            self.assertFalse(schema["additionalProperties"])
            for field in (*source_times, "observed_at"):
                self.assertIn(field, schema["required"])
                self.assertEqual(schema["properties"][field], {"$ref": "#/components/schemas/UtcTimestamp"})
            for field in source_times:
                raw = field + "_raw"
                self.assertIn(raw, schema["required"])
                self.assertEqual(schema["properties"][raw]["type"], "string")
                self.assertEqual(schema["properties"][raw]["minLength"], 1)
        self.assertNotIn("source_created_at", SCHEMAS["ProductRecord"]["properties"])
        self.assertNotIn("status", SCHEMAS["ProductRecord"]["properties"])

    def test_amount_patterns_enforce_integer_scale_and_literal_decimal_point(self) -> None:
        valid = ["0", "0.0000", "12.3000", "9999999999999999.9999"]
        invalid = [
            "10000000000000000", "10000000000000000.0000", "12.34567",
            "1x2345", "1e2345", "-0.0000", "-1", "NaN", "Infinity", "1\n",
        ]
        for name, field in (("OrderRecord", "total_amount"), ("ProductRecord", "price")):
            schema = SCHEMAS[name]["properties"][field]
            self.assertEqual(schema["type"], "string")
            pattern = re.compile(schema["pattern"])
            for value in valid:
                with self.subTest(record=name, value=value):
                    self.assertIsNotNone(pattern.search(value))
            for value in invalid:
                with self.subTest(record=name, value=value):
                    self.assertIsNone(pattern.search(value))

    def test_utc_timestamp_pattern_has_z_and_maximum_six_fractional_digits(self) -> None:
        pattern = re.compile(SCHEMAS["UtcTimestamp"]["pattern"])
        valid = ["2026-12-03T00:00:00Z", "2026-12-03T00:00:00.1Z", "2026-12-03T00:00:00.123456Z"]
        invalid = [
            "2026-12-03T00:00:00.1234567Z", "2026-12-03T00:00:00x123456Z",
            "2026-12-03T00:00:00+00:00", "2026-12-03T00:00:00",
            "2026-12-03 00:00:00Z", "2026-12-03T00:00:00Z\n",
        ]
        for value in valid:
            self.assertIsNotNone(pattern.search(value), value)
        for value in invalid:
            self.assertIsNone(pattern.search(value), value)

    def test_id_and_title_fixture_boundaries_match_public_character_limits(self) -> None:
        maximum = next(case for case in PRODUCTS["valid_cases"] if case["case_id"] == "maximum_lengths")
        for field, limit, invalid_id in (("external_id", 256, "long_id"), ("title", 2048, "long_title")):
            schema = SCHEMAS["ProductRecord"]["properties"][field]
            self.assertEqual((schema["type"], schema["minLength"], schema["maxLength"]), ("string", 1, limit))
            self.assertEqual(len(maximum["set"][field]), schema["maxLength"])
            invalid = next(case for case in PRODUCTS["invalid_cases"] if case["case_id"] == invalid_id)
            self.assertEqual(len(invalid["set"][field]), schema["maxLength"] + 1)
        self.assertEqual(SCHEMAS["OrderRecord"]["properties"]["external_id"], SCHEMAS["ProductRecord"]["properties"]["external_id"])
        self.assertEqual(len(maximum["set"]["title"].encode("utf-8")), 3 * 2048)

    def test_fixed_record_field_projections_fit_public_allowed_fields(self) -> None:
        # Project known expected data only. This is no production DTO mapper.
        for name, rows in (("OrderRecord", ORDERS["baseline"]["orders"]), ("ProductRecord", PRODUCTS["baseline"])):
            schema = SCHEMAS[name]
            for row in rows:
                domain = row["expected"]
                projected = {key: value for key, value in domain.items() if key not in {"tenant_id", "account_id"}}
                projected["observed_at"] = domain["provenance"]["observed_at"]
                self.assertTrue(set(schema["required"]) <= set(projected))
                self.assertTrue(set(projected) <= set(schema["properties"]))
                for field, value in projected.items():
                    definition = schema["properties"][field]
                    if "$ref" in definition:
                        self.assertEqual(definition["$ref"], "#/components/schemas/UtcTimestamp")
                        definition = SCHEMAS["UtcTimestamp"]
                    if definition["type"] == "string":
                        self.assertIsInstance(value, str)
                        self.assertGreaterEqual(len(value), definition.get("minLength", 0))
                        self.assertLessEqual(len(value), definition.get("maxLength", len(value)))
                        if "pattern" in definition:
                            self.assertIsNotNone(re.search(definition["pattern"], value), field)
                for field in ("source_updated_at", "source_created_at"):
                    if field in domain:
                        self.assertNotEqual(projected["observed_at"], domain[field])


if __name__ == "__main__":
    unittest.main()
