"""Read-only current checker contrast; not reconstructed historical Red."""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry


ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location(
    "execution_event_edge_contract_probe",
    ROOT / "tests/spec/test_execution_event_edge_contract.py",
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

bare_checker = FormatChecker()
assert "date-time" not in bare_checker.checkers
assert "date-time" in module.EDGE_FORMAT_CHECKER.checkers
checks = 0
bare_accepted = 0
configured_rejected = 0

for vector in module.FIXTURE["date_time_vectors"]:
    if vector["expected_valid"]:
        continue
    event = module.template("step_started")
    event["occurred_at"] = vector["value"]
    request = {
        "fencing_token": module.FIXTURE["request_template"]["fencing_token"],
        "events": [copy.deepcopy(event)],
    }
    for schema_name, instance in (("ExecutionEvent", event), ("EventBatchRequest", request)):
        bare = Draft202012Validator(
            module.schema_wrapper(schema_name),
            format_checker=bare_checker,
            registry=Registry(retrieve=module.deny_retrieval),
        )
        bare_errors = list(bare.iter_errors(instance))
        configured_errors = list(module.validator(schema_name).iter_errors(instance))
        keywords = sorted({str(error.validator) for error in configured_errors})
        assert not bare_errors, vector["case_id"]
        assert configured_errors and "format" in keywords, vector["case_id"]
        checks += 1
        bare_accepted += not bare_errors
        configured_rejected += bool(configured_errors)
        print(
            f"case={vector['case_id']}; schema={schema_name}; "
            f"bare_accepted={not bare_errors}; configured_failed_keywords={keywords}"
        )

assert checks == 38
print(
    f"SUMMARY checks={checks}; bare_accepted={bare_accepted}; "
    f"configured_rejected={configured_rejected}; discrepancies=0"
)
