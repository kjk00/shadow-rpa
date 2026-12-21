"""Independently verify inventory maintenance, then run final S3.16 spec."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "docs/test-reports/evidence"
PREFIX = EV / "s3-persist-count-content-cont-test-final-2026-12-11"
MODULE = "src/shadow_rpa/execution/persist_count.py"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
initial = json.loads((EV / "s3-persist-count-content-cont-test-initial-2026-12-11.metadata.json").read_text())
baseline = json.loads((EV / "s3-persist-count-content-review-baseline-2026-12-11.json").read_text())["files"]
maintenance = json.loads((EV / "s3-persist-count-content-inventory-maintenance-2026-12-11.json").read_text())
module_sha = sha(ROOT / MODULE)
assert module_sha == initial["inputs_before"][MODULE]
changes = []
for name in ("safety_incident", "terminal_attempt_cleanup", "step_service_linkage", "rejected_batch_stop"):
    path = "tests/spec/test_" + name + "_spec.py"
    before = baseline[path]["text"]
    assert hashlib.sha256(before.encode()).hexdigest() == initial["inputs_before"][path]
    assignment = next(n for n in ast.parse(before).body if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == "PROTECTED_INPUTS" for t in n.targets))
    values = ast.literal_eval(assignment.value)
    assert MODULE not in values
    values[MODULE] = module_sha
    lines = before.splitlines(True)
    prefix = lines[assignment.lineno - 1].split("=", 1)[0] + "="
    lines[assignment.lineno - 1:assignment.end_lineno] = [prefix + repr(values) + "\n"]
    expected = "".join(lines)
    if name == "safety_incident":
        assert expected.count("self.assertEqual(len(PROTECTED_INPUTS),18)") == 1
        expected = expected.replace("self.assertEqual(len(PROTECTED_INPUTS),18)", "self.assertEqual(len(PROTECTED_INPUTS),19)")
    assert (ROOT / path).read_text() == expected, path
    changes.append(path)
for kind, guard_name, count in (("handoff", "durable_rejection_handoff", 38), ("budget", "attempt_receipt_budget", 52)):
    old = "docs/test-reports/evidence/s3-non-empty-content-" + kind + "-successor-protected-inputs-2026-12-11.json"
    new = old.replace("s3-non-empty-content", "s3-persist-count-content")
    previous = json.loads((ROOT / old).read_text())
    current = json.loads((ROOT / new).read_text())
    assert sha(ROOT / old) == baseline[old]["sha256"]
    updates = ["tests/spec/test_rejected_batch_stop_spec.py"]
    if kind == "budget":
        updates += ["tests/spec/test_durable_rejection_handoff_spec.py"]
    expected_hashes = dict(previous["sha256"])
    assert len(expected_hashes) == count
    for path in updates:
        expected_hashes[path] = sha(ROOT / path)
    expected_hashes[MODULE] = module_sha
    assert current["sha256"] == expected_hashes
    assert current["exact_src_files"] == sorted(previous["exact_src_files"] + [MODULE])
    for key in previous:
        if key not in ("sha256", "exact_src_files"):
            assert current[key] == previous[key], key
    assert set(current) == set(previous) | {"s316_successor"}
    assert current["s316_successor"]["previous_manifest"] == old
    assert current["s316_successor"]["previous_manifest_sha256"] == sha(ROOT / old)
    assert current["s316_successor"]["updated_guard_hashes"] == updates
    for path, digest in current["sha256"].items():
        assert sha(ROOT / path) == digest, path
    guard = "tests/spec/test_" + guard_name + "_spec.py"
    expected = baseline[guard]["text"].replace(old, new)
    if kind == "budget":
        expected = expected.replace("self.assertEqual(len(m['sha256']),52)", "self.assertEqual(len(m['sha256']),53)")
    assert (ROOT / guard).read_text() == expected, guard
    changes.append(guard)
assert set(changes) == set(maintenance["changed_guards"])
for path, digest in initial["inputs_before"].items():
    if path not in changes:
        assert sha(ROOT / path) == digest, path
for path, item in baseline.items():
    if path not in changes:
        assert sha(ROOT / path) == item["sha256"], path

def inputs():
    paths = [ROOT / p for p in initial["inputs_before"]]
    paths += [ROOT / p for p in maintenance["successor_manifests"]]
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(paths)}

meta = dict(classification="independent_final_spec_and_inventory_verification_not_service_acceptance",
            started_utc=datetime.now(timezone.utc).isoformat(), python=sys.version,
            inventory_verified=True, changed_guards=changes,
            target_and_unit_reused_from="s3-persist-count-content-cont-test-initial-2026-12-11.metadata.json",
            source_and_unit_inputs_unchanged_since_initial=True, inputs_before=inputs())
command = [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-q"]
result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
path = Path(str(PREFIX) + "-spec.txt")
with path.open("x") as stream:
    stream.write(result.stdout + result.stderr)
meta.update(command=command, exit_code=result.returncode, output_path=str(path.relative_to(ROOT)),
            output_sha256=sha(path), inputs_after=inputs(), finished_utc=datetime.now(timezone.utc).isoformat())
meta["inputs_unchanged"] = meta["inputs_before"] == meta["inputs_after"]
with Path(str(PREFIX) + ".metadata.json").open("x") as stream:
    json.dump(meta, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
print(path.read_text())
assert meta["inputs_unchanged"]
assert result.returncode == 0
