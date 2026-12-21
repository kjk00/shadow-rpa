"""Independent read-only reconstruction of S3.24 guard maintenance."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
E = 'docs/test-reports/evidence/'
def load(path):
    return json.loads((ROOT / path).read_text())
def sha(data):
    return hashlib.sha256(data).hexdigest()
def current(path):
    return sha((ROOT / path).read_bytes())

start = datetime.now(timezone.utc).isoformat()
base = load(E + 's3-synthetic-row-shared-integration-baseline-2026-12-12.json')['sha256']
row = 'src/shadow_rpa/execution/synthetic_row.py'
final = 'dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae'
assert current(row) == final
direct = ['tests/spec/test_' + name + '_spec.py' for name in ('rejected_batch_stop', 'safety_incident', 'step_service_linkage', 'terminal_attempt_cleanup')]
pointers = [('handoff', 'tests/spec/test_durable_rejection_handoff_spec.py'), ('budget', 'tests/spec/test_attempt_receipt_budget_spec.py')]
reverse = {}
for path in direct:
    text = (ROOT / path).read_text()
    assert text.count(final) == 1
    reverse[path] = sha(text.replace(final, base[row]).encode())
    assert reverse[path] == base[path]

manifests = {}
for kind, path in pointers:
    new = E + 's3-synthetic-row-shared-' + kind + '-successor-protected-inputs-v2-2026-12-12.json'
    old = E + 's3-synthetic-row-shared-' + kind + '-successor-protected-inputs-2026-12-12.json'
    baseline_path = E + 's3-synthetic-row-' + kind + '-successor-protected-inputs-v2-2026-12-12.json'
    text = (ROOT / path).read_text()
    assert text.count(new) == 1
    reverse[path] = sha(text.replace(new, baseline_path).encode())
    assert reverse[path] == base[path]
    previous, successor = load(old), load(new)
    refinement = successor.pop('s324_freeze_refinement')
    assert refinement['previous_manifest'] == old and refinement['previous_manifest_sha256'] == current(old)
    changed = {key for key in previous['sha256'] if successor['sha256'][key] != previous['sha256'][key]}
    expected = {row, direct[0]}
    if kind == 'budget':
        expected.add(pointers[0][1])
    assert changed == expected
    assert all(current(key) == digest for key, digest in successor['sha256'].items())
    successor['sha256'] = previous['sha256']
    assert successor == previous
    manifests[new] = dict(sha256=current(new), changed_sha256_keys=sorted(changed), historical_manifest_sha256=current(old))

after = {path: current(path) for path in base}
changed = {path for path in base if after[path] != base[path]}
assert changed == {row, *direct, *(path for _, path in pointers)}
record = dict(
    scope='Independent inverse reconstruction; only authorized source plus six necessary guards differ from 106-input baseline',
    command=[sys.executable, '-B', 'docs/test-reports/evidence/s3-synthetic-row-shared-review-continuation-guards-2026-12-12.py'],
    started_utc=start, finished_utc=datetime.now(timezone.utc).isoformat(), exit_code=0,
    baseline_count=len(base), unchanged_count=len(base)-len(changed), changed=sorted(changed),
    inverse_sha256=reverse, manifest_audit=manifests, current_inputs=after,
    script_sha256=sha(Path(__file__).read_bytes()),
)
target = ROOT / (E + 's3-synthetic-row-shared-review-continuation-guards-2026-12-12.json')
with target.open('x') as stream:
    json.dump(record, stream, ensure_ascii=False, indent=2)
    stream.write('\n')
print('PASS independent guards audit: 99/106 unchanged; six guards reverse to original bytes; two successors only source/transitive hashes and revision annotation')
