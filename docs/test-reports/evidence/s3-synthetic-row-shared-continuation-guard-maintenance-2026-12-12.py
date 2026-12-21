"""Maintain only authorized S3.24 source hashes and transitive identities."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd()
E = Path('docs/test-reports/evidence')
ROW = 'src/shadow_rpa/execution/synthetic_row.py'
OLD = '97796a14d6537b71d744b5a2cba226d3b239dd824e5a69ecc99eaaf815335d7a'
FINAL = 'dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae'
BASE = json.loads((E / 's3-synthetic-row-shared-integration-baseline-2026-12-12.json').read_text())['sha256']
DIRECT = ['tests/spec/test_' + name + '_spec.py' for name in (
    'rejected_batch_stop', 'safety_incident', 'step_service_linkage', 'terminal_attempt_cleanup')]
POINTERS = [('handoff', 'tests/spec/test_durable_rejection_handoff_spec.py'),
            ('budget', 'tests/spec/test_attempt_receipt_budget_spec.py')]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def current(name):
    return sha(Path(name).read_bytes())

assert current(ROW) == FINAL
stamp = datetime.now(timezone.utc).isoformat()
before = {name: current(name) for name in BASE}
written, reverse, historical = {}, {}, {}
planned = {}
for name in DIRECT:
    original = Path(name).read_text()
    assert original.count(OLD) == 1
    updated = original.replace(OLD, FINAL)
    reverse[name] = sha(updated.replace(FINAL, BASE[ROW]).encode())
    assert reverse[name] == BASE[name]
    planned[name] = updated.encode()

for kind, guard in POINTERS:
    old_path = str(E / ('s3-synthetic-row-shared-' + kind + '-successor-protected-inputs-2026-12-12.json'))
    new_path = str(E / ('s3-synthetic-row-shared-' + kind + '-successor-protected-inputs-v2-2026-12-12.json'))
    assert not Path(new_path).exists()
    original = Path(old_path).read_bytes()
    historical[old_path] = sha(original)
    manifest = json.loads(original)
    assert manifest['sha256'][ROW] == OLD
    changed = []
    for name, digest in manifest['sha256'].items():
        actual = FINAL if name == ROW else sha(planned[name]) if name in planned else current(name)
        if actual != digest:
            manifest['sha256'][name] = actual
            changed.append(name)
    expected = {ROW, DIRECT[0]}
    if kind == 'budget':
        expected.add(POINTERS[0][1])
    assert set(changed) == expected
    manifest['s324_freeze_refinement'] = dict(
        created_utc=stamp, previous_manifest=old_path, previous_manifest_sha256=sha(original),
        reason='Authorized elimination of uncheckpointed wide-container skip scan; only current source and necessary transitive guard identities updated. Historical manifests and failures preserved.',
        modified_sha256_keys=changed, source_before=OLD, source_after=FINAL)
    planned[new_path] = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode()
    text = Path(guard).read_text()
    assert text.count(old_path) == 1
    planned[guard] = text.replace(old_path, new_path).encode()
    baseline_path = str(E / ('s3-synthetic-row-' + kind + '-successor-protected-inputs-v2-2026-12-12.json'))
    reverse[guard] = sha(planned[guard].decode().replace(new_path, baseline_path).encode())
    assert reverse[guard] == BASE[guard]

for name, data in planned.items():
    if name.endswith('.json'):
        with Path(name).open('xb') as stream:
            stream.write(data)
    else:
        Path(name).write_bytes(data)
    written[name] = current(name)
assert all(current(name) == digest for name, digest in historical.items())
after = {name: current(name) for name in BASE}
changed = {name for name in BASE if after[name] != BASE[name]}
assert changed == {ROW, *DIRECT, *(guard for _, guard in POINTERS)}
assert all(after[name] == before[name] for name in BASE if name not in changed)
report = dict(utc=stamp, source_before=OLD, source_after=FINAL,
              reverse_to_original_baseline_sha256=reverse, historical_manifest_sha256=historical,
              written_sha256=written, baseline_total=len(BASE), baseline_changed=sorted(changed),
              baseline_unchanged=len(BASE)-len(changed), before=before, after=after)
target = E / 's3-synthetic-row-shared-continuation-guard-maintenance-2026-12-12.json'
with target.open('x') as stream:
    json.dump(report, stream, ensure_ascii=False, indent=2)
    stream.write('\n')
print(json.dumps(dict(metadata=str(target), changed_guards=len(reverse), baseline_unchanged=report['baseline_unchanged'], written_sha256=written), indent=2))
