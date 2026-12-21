"""Exercise the maintained preservation gate without changing repository input."""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location(
    "event_batch_preservation_mutation_probe",
    ROOT / "tests/spec/test_event_batch_contract.py",
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
original = module.OPENAPI
before = copy.deepcopy(original)


def preserves(document):
    module.OPENAPI = document
    try:
        case = module.EventBatchContractTests(
            "test_non_target_openapi_objects_preserved"
        )
        result = unittest.TestResult()
        case.run(result)
        assert not result.errors, "case=preservation_probe_infrastructure"
        assert result.testsRun == 1
        return result.wasSuccessful()
    finally:
        module.OPENAPI = original


cases = [("authorized_current_contract", copy.deepcopy(original), True)]
for case_id, path, value in (
    ("old_pattern_rejected", ("ExecutionEvent", "properties", "step_id", "pattern"),
     "^[A-Za-z][A-Za-z0-9_-]{0,127}$"),
    ("arbitrary_pattern_rejected", ("ExecutionEvent", "properties", "step_id", "pattern"), ".*"),
    ("date_time_drift_rejected", ("DateTime", "format"), "date"),
    ("event_non_pattern_drift_rejected", ("ExecutionEvent", "properties", "sequence", "minimum"), 0),
    ("step_id_other_property_drift_rejected", ("ExecutionEvent", "properties", "step_id", "type"), "integer"),
    ("response_drift_rejected", ("EventBatchResponse", "type"), "array"),
):
    document = copy.deepcopy(original)
    node = document["components"]["schemas"]
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    cases.append((case_id, document, False))

for case_id, document, expected in cases:
    actual = preserves(document)
    assert actual == expected, f"case={case_id}; preservation_gate_mismatch"
    print(f"case={case_id}; expected_pass={expected}; actual_pass={actual}")

assert original == before, "case=original_input_not_mutated"
print(f"SUMMARY checks={len(cases)}; rejected_mutations={len(cases) - 1}; discrepancies=0; original_unchanged=True")
