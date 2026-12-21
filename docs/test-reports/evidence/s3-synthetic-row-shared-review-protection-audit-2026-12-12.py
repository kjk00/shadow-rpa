"""Independent final S3.24 source/guard/history audit, no source mutations."""
import ast
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path.cwd()
EVIDENCE = ROOT / "docs/test-reports/evidence"
ROW = "src/shadow_rpa/execution/synthetic_row.py"
OLD = "bb53df3f13a8bb617b342378d5709ba035913100071e3cfa56ed9efdc96effbe"
FINAL = "dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae"
DIRECT = ("tests/spec/test_rejected_batch_stop_spec.py",
          "tests/spec/test_safety_incident_spec.py",
          "tests/spec/test_step_service_linkage_spec.py",
          "tests/spec/test_terminal_attempt_cleanup_spec.py")
POINTERS = (("handoff", "tests/spec/test_durable_rejection_handoff_spec.py"),
            ("budget", "tests/spec/test_attempt_receipt_budget_spec.py"))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(name):
    return (ROOT / name).read_bytes()


baseline = json.loads((EVIDENCE / "s3-synthetic-row-shared-review-baseline-2026-12-12.json").read_text())
before = {name: digest(read(name)) for name in baseline["sha256"]}
assert before[ROW] == FINAL
changed = {name for name, old in baseline["sha256"].items() if before[name] != old}
assert changed == {ROW, *DIRECT, *(path for _, path in POINTERS)}
integration_baseline = json.loads((EVIDENCE / "s3-synthetic-row-shared-integration-baseline-2026-12-12.json").read_text())
integration_before = {name: digest(read(name)) for name in integration_baseline["sha256"]}
integration_changed = {name for name, old in integration_baseline["sha256"].items() if integration_before[name] != old}
assert integration_changed == changed
reverse = {}
for name in DIRECT:
    content = read(name).decode()
    assert content.count(FINAL) == 1
    restored = content.replace(FINAL, OLD).encode()
    reverse[name] = digest(restored)
    assert reverse[name] == baseline["sha256"][name]

manifests = {}
for kind, name in POINTERS:
    content = read(name).decode()
    constants = [node.value for node in ast.walk(ast.parse(content))
                 if isinstance(node, ast.Constant) and type(node.value) is str]
    paths = [value for value in constants
             if value.startswith("docs/test-reports/evidence/s3-synthetic-row-shared-" + kind)
             and value.endswith(".json")]
    assert len(paths) == 1
    current_name = paths[0]
    old_name = "docs/test-reports/evidence/s3-synthetic-row-" + kind + "-successor-protected-inputs-v2-2026-12-12.json"
    assert content.count(current_name) == 1
    reverse[name] = digest(content.replace(current_name, old_name).encode())
    assert reverse[name] == baseline["sha256"][name]
    old = json.loads(read(old_name))
    current = json.loads(read(current_name))
    assert set(old["sha256"]) == set(current["sha256"])
    expected_changes = {ROW, "tests/spec/test_rejected_batch_stop_spec.py"}
    if kind == "budget":
        expected_changes.add("tests/spec/test_durable_rejection_handoff_spec.py")
    changes = {key for key in old["sha256"] if old["sha256"][key] != current["sha256"][key]}
    assert changes == expected_changes
    assert all(digest(read(key)) == value for key, value in current["sha256"].items())
    assert current["exact_src_files"] == old["exact_src_files"]
    for key, value in old.items():
        if key != "sha256":
            assert current[key] == value
    assert all(key.startswith("s324_") for key in set(current) - set(old))
    manifests[current_name] = dict(sha256=digest(read(current_name)),
                                   changed_sha256_keys=sorted(changes),
                                   historical_manifest_unchanged=(digest(read(old_name)) == baseline["sha256"][old_name]))
    assert manifests[current_name]["historical_manifest_unchanged"]

# First successor evidence remains immutable after the refinement successor.
first = json.loads((EVIDENCE / "s3-synthetic-row-shared-integration-guard-maintenance-2026-12-12.json").read_text())
for name, sha in first["written_sha256"].items():
    if name.endswith(".json"):
        assert digest(read(name)) == sha

old_source = Path("/private/tmp/s3-synthetic-row-shared-before-2026-12-12.py").read_text()
assert digest(old_source.encode()) == OLD
new_source = read(ROW).decode()
preserved = ("_Object", "_Array", "SyntheticRowDecision", "_Rejected", "_fail", "_uuid")
nodes = lambda text: {node.name: ast.get_source_segment(text, node)
                      for node in ast.parse(text).body
                      if isinstance(node, (ast.ClassDef, ast.FunctionDef))}
old_nodes, new_nodes = nodes(old_source), nodes(new_source)
for name in preserved:
    assert old_nodes[name] == new_nodes[name]
frame = next(node for node in ast.parse(new_source).body if isinstance(node, ast.ClassDef) and node.name == "_Frame")
freeze = next(node for node in frame.body if isinstance(node, ast.FunctionDef) and node.name == "freeze")
assert not any(isinstance(node, (ast.For, ast.While)) for node in ast.walk(freeze))
assert "_NUMBER" not in new_source
assert not (ROOT / "src/shadow_rpa/execution/synthetic_source.py").exists()
actual_src = sorted(str(path.relative_to(ROOT)) for path in (ROOT / "src").rglob("*")
                    if path.is_file() and "__pycache__" not in path.parts)
assert actual_src == next(iter(json.loads(read(path))["exact_src_files"] for path in manifests))
trace = list(csv.DictReader((ROOT / "docs/traceability.csv").read_text().splitlines()))
assert len(trace) == 42 and all((item["status"], item["evidence"]) == ("planned", "not_run") for item in trace)
after = {name: digest(read(name)) for name in before}
assert before == after
assert integration_before == {name: digest(read(name)) for name in integration_before}
assert all(digest(read(name)) == details["sha256"] for name, details in manifests.items())
frozen = {
    "docs/adr/0041-shared-synthetic-row-core.md": "a3d483047568818ebfcd6b53c81be9689525fd73146ca26eb550ef09e28291d5",
    "docs/test-plans/s3-synthetic-row-shared-v1.md": "61f2e92bcd8c3aa85b87947a9ffa514e0f62759cd6d87d3c474f43cd00d16716",
    "tests/unit/test_synthetic_row_shared.py": "6ef274f0202734ee9fa0a57343a8f1ef5abe164992f3b18f9d188bf8553b3ebe",
}
assert all(digest(read(name)) == sha for name, sha in frozen.items())
validated_runs = {}
for label, count in (("green-target-02", 35), ("green-public-02", 38), ("green-unit-02", 974)):
    path = EVIDENCE / ("s3-synthetic-row-shared-testing-" + label + "-2026-12-12.json")
    run = json.loads(path.read_text())
    raw_output = path.with_suffix(".txt").read_bytes()
    assert run["exit_code"] == 0 and run["input_stable"] and run["before"] == run["after"]
    assert run["before"][ROW] == FINAL and run["raw_sha256"] == digest(raw_output)
    assert ("Ran " + str(count) + " tests in").encode() in raw_output and raw_output.rstrip().endswith(b"OK")
    validated_runs[label] = dict(count=count, metadata_sha256=digest(path.read_bytes()), raw_sha256=digest(raw_output))
specs = []
for path in sorted(EVIDENCE.glob("s3-synthetic-row-shared-testing-*.json")):
    run = json.loads(path.read_text())
    if run.get("exit_code") == 0 and "tests/spec" in run.get("command", []) and run.get("before", {}).get(ROW) == FINAL:
        specs.append((path, run))
assert specs
path, run = specs[-1]
raw_output = path.with_suffix(".txt").read_bytes()
assert run["input_stable"] and run["before"] == run["after"] and run["raw_sha256"] == digest(raw_output)
assert b"Ran 741 tests in" in raw_output and raw_output.rstrip().endswith(b"OK")
validated_runs["final-spec"] = dict(path=str(path.relative_to(ROOT)), count=741, metadata_sha256=digest(path.read_bytes()), raw_sha256=digest(raw_output))
result = dict(source_sha256=FINAL, protected_total=len(before),
              protected_unchanged=len(before)-len(changed), changed=sorted(changed),
              integration_protected_total=len(integration_before),
              integration_protected_unchanged=len(integration_before)-len(integration_changed),
              reverse_guard_sha256=reverse, successor_validation=manifests,
              preserved_ast_blocks=list(preserved), trace_rows=42, frozen_sha256=frozen,
              freeze_has_no_skip_scan=True, independently_validated_testing_runs=validated_runs, input_stable=True)
print(json.dumps(result, ensure_ascii=False, indent=2))
