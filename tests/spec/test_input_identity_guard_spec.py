"""Behavior tests for the ADR-0059 evidence input-identity three-way guard.

These tests use only the Python standard library and the new guard module.
The oracle is hand-constructed in this file; it is never derived from the
implementation under test. This is a static/engineering guard, not business
behavior and not production acceptance.
"""
from __future__ import annotations

import copy
import unittest

from tools.input_identity_guard import verify_input_identity


BASELINE = {"a": "h1", "b": "h2"}
EXPECTED_KEYS = {
    "stable",
    "baseline_drift",
    "window_drift",
    "missing_in_before",
    "missing_in_after",
    "extra_in_before",
    "extra_in_after",
}


class InputIdentityGuardSpec(unittest.TestCase):
    """G01–G09 plus C00 signature probe for ADR-0059."""

    def test_c00_signature_and_return_keys(self):
        # C00: unarmed probe confirms callable signature and exact return key set.
        result = verify_input_identity(
            copy.deepcopy(BASELINE), copy.deepcopy(BASELINE), copy.deepcopy(BASELINE)
        )
        self.assertIsInstance(result, dict)
        self.assertEqual(set(result.keys()), EXPECTED_KEYS)
        self.assertIsInstance(result["stable"], bool)
        for key in EXPECTED_KEYS - {"stable"}:
            self.assertIsInstance(result[key], list)

    def test_g01_three_way_equal(self):
        result = verify_input_identity(
            {"a": "h1", "b": "h2"}, {"a": "h1", "b": "h2"}, {"a": "h1", "b": "h2"}
        )
        self.assertEqual(
            result,
            {
                "stable": True,
                "baseline_drift": [],
                "window_drift": [],
                "missing_in_before": [],
                "missing_in_after": [],
                "extra_in_before": [],
                "extra_in_after": [],
            },
        )

    def test_g02_baseline_drift_n1_core(self):
        # before == after, but before != baseline: old two-way logic says stable=True.
        result = verify_input_identity(
            {"a": "h1", "b": "h2"}, {"a": "hX", "b": "h2"}, {"a": "hX", "b": "h2"}
        )
        self.assertIs(result["stable"], False)
        self.assertEqual(result["baseline_drift"], ["a"])
        self.assertEqual(result["window_drift"], [])
        self.assertEqual(result["missing_in_before"], [])
        self.assertEqual(result["missing_in_after"], [])
        self.assertEqual(result["extra_in_before"], [])
        self.assertEqual(result["extra_in_after"], [])

    def test_g03_window_drift(self):
        result = verify_input_identity(
            {"a": "h1", "b": "h2"}, {"a": "h1", "b": "h2"}, {"a": "h1", "b": "hY"}
        )
        self.assertIs(result["stable"], False)
        self.assertEqual(result["window_drift"], ["b"])
        self.assertEqual(result["baseline_drift"], [])

    def test_g04_missing_in_before(self):
        result = verify_input_identity(
            {"a": "h1", "b": "h2"}, {"a": "h1"}, {"a": "h1"}
        )
        self.assertIs(result["stable"], False)
        self.assertEqual(result["missing_in_before"], ["b"])
        self.assertEqual(result["missing_in_after"], ["b"])

    def test_g05_extra_in_before(self):
        result = verify_input_identity(
            {"a": "h1", "b": "h2"},
            {"a": "h1", "b": "h2", "c": "h3"},
            {"a": "h1", "b": "h2", "c": "h3"},
        )
        self.assertIs(result["stable"], False)
        self.assertEqual(result["extra_in_before"], ["c"])
        self.assertEqual(result["extra_in_after"], ["c"])

    def test_g06_after_only_missing(self):
        result = verify_input_identity(
            {"a": "h1", "b": "h2"}, {"a": "h1", "b": "h2"}, {"a": "h1"}
        )
        self.assertIs(result["stable"], False)
        self.assertEqual(result["missing_in_after"], ["b"])
        self.assertEqual(result["missing_in_before"], [])
        self.assertEqual(result["window_drift"], [])

    def test_g07_compound_with_mutual_exclusion(self):
        # key a has both baseline drift and window drift; by mutual exclusion
        # it is recorded only in baseline_drift, not window_drift.
        result = verify_input_identity(
            {"a": "h1", "b": "h2", "c": "h3"},
            {"a": "hA", "b": "h2", "d": "h4"},
            {"a": "hZ", "b": "hB", "d": "h4"},
        )
        self.assertIs(result["stable"], False)
        self.assertEqual(result["baseline_drift"], ["a"])
        self.assertEqual(result["window_drift"], ["b"])
        self.assertEqual(result["missing_in_before"], ["c"])
        self.assertEqual(result["missing_in_after"], ["c"])
        self.assertEqual(result["extra_in_before"], ["d"])
        self.assertEqual(result["extra_in_after"], ["d"])

    def test_g08_pure_function_does_not_mutate_inputs(self):
        baseline = {"a": "h1", "b": "h2"}
        before = {"a": "hX", "b": "h2"}
        after = {"a": "h1", "b": "hY"}
        b0, f0, a0 = copy.deepcopy(baseline), copy.deepcopy(before), copy.deepcopy(after)
        first = verify_input_identity(baseline, before, after)
        second = verify_input_identity(baseline, before, after)
        self.assertEqual(baseline, b0)
        self.assertEqual(before, f0)
        self.assertEqual(after, a0)
        self.assertEqual(first, second)

    def test_g09_empty_and_idempotent(self):
        first = verify_input_identity({}, {}, {})
        self.assertEqual(
            first,
            {
                "stable": True,
                "baseline_drift": [],
                "window_drift": [],
                "missing_in_before": [],
                "missing_in_after": [],
                "extra_in_before": [],
                "extra_in_after": [],
            },
        )
        self.assertEqual(first, verify_input_identity({}, {}, {}))


if __name__ == "__main__":
    unittest.main()
