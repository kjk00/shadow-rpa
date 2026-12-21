"""S3.17 inventory-only maintenance after independently captured failures."""
import ast
from datetime import datetime, timezone
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
BASELINE = E / 's3-required-fields-content-review-baseline-2026-12-11.json'
MODULE = 'src/shadow_rpa/execution/required_fields.py'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
baseline = json.loads(BASELINE.read_text())['files']
for path, item in baseline.items():
    assert sha(ROOT / path) == item['sha256'], path
raw = (E / 's3-required-fields-content-test-green-2026-12-11-spec.txt').read_text()
assert 'Ran 733 tests' in raw and 'FAILED (failures=6)' in raw
green = json.loads((E / 's3-required-fields-content-test-green-2026-12-11.metadata.json').read_text())
assert green['inputs_unchanged']
assert all(c['exit_code'] == 0 for c in green['commands'] if c['label'] != 'spec')
assert sha(ROOT / MODULE) == green['inputs_after'][MODULE]
record = dict(classification='source_inventory_maintenance_not_behavior_red',
              utc=datetime.now(timezone.utc).isoformat(), module=MODULE,
              module_sha256=sha(ROOT / MODULE), baseline_sha256=sha(BASELINE),
              changed_guards={}, successor_manifests={})

def write_guard(path, after):
    before = baseline[path]['text']
    assert (ROOT / path).read_text() == before, path
    (ROOT / path).write_text(after)
    record['changed_guards'][path] = dict(
        before_sha256=baseline[path]['sha256'], after_sha256=sha(ROOT / path),
        diff=''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                     fromfile=path+' (before)', tofile=path+' (after)')))

for name in ('safety_incident', 'terminal_attempt_cleanup', 'step_service_linkage', 'rejected_batch_stop'):
    path = 'tests/spec/test_'+name+'_spec.py'
    before = baseline[path]['text']
    assignment = next(n for n in ast.parse(before).body if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == 'PROTECTED_INPUTS' for t in n.targets))
    protected = ast.literal_eval(assignment.value)
    assert MODULE not in protected
    protected[MODULE] = sha(ROOT / MODULE)
    lines = before.splitlines(True)
    prefix = lines[assignment.lineno-1].split('=', 1)[0]+'='
    lines[assignment.lineno-1:assignment.end_lineno] = [prefix+repr(protected)+chr(10)]
    after = ''.join(lines)
    if name == 'safety_incident':
        old = 'self.assertEqual(len(PROTECTED_INPUTS),19)'
        assert after.count(old) == 1
        after = after.replace(old, 'self.assertEqual(len(PROTECTED_INPUTS),20)')
    write_guard(path, after)

for kind, name, old_count in (('handoff', 'durable_rejection_handoff', 39),
                               ('budget', 'attempt_receipt_budget', 53)):
    old_path = 'docs/test-reports/evidence/s3-persist-count-content-'+kind+'-successor-protected-inputs-2026-12-11.json'
    new_path = 'docs/test-reports/evidence/s3-required-fields-content-'+kind+'-successor-protected-inputs-2026-12-11.json'
    manifest = json.loads(baseline[old_path]['text'])
    assert len(manifest['sha256']) == old_count and MODULE not in manifest['sha256']
    updates = ['tests/spec/test_rejected_batch_stop_spec.py']
    if kind == 'budget':
        updates.append('tests/spec/test_durable_rejection_handoff_spec.py')
    for path in updates:
        assert path in manifest['sha256']
        manifest['sha256'][path] = sha(ROOT / path)
    manifest['sha256'][MODULE] = sha(ROOT / MODULE)
    manifest['exact_src_files'] = sorted(manifest['exact_src_files'] + [MODULE])
    manifest['s317_successor'] = dict(created_utc=datetime.now(timezone.utc).isoformat(),
        previous_manifest=old_path, previous_manifest_sha256=sha(ROOT / old_path),
        reason='ADR-0034 authorized pure module; exact inventories and transitive guard digests only.',
        updated_guard_hashes=updates)
    for path, digest in manifest['sha256'].items():
        assert sha(ROOT / path) == digest, path
    with (ROOT / new_path).open('x') as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.write(chr(10))
    path = 'tests/spec/test_'+name+'_spec.py'
    before = baseline[path]['text']
    assert before.count(old_path) == 1
    after = before.replace(old_path, new_path)
    old_assert = "self.assertEqual(len(m['sha256']),"+str(old_count)+')'
    if kind == 'budget':
        assert after.count(old_assert) == 1
        after = after.replace(old_assert, "self.assertEqual(len(m['sha256']),"+str(old_count+1)+')')
    else:
        assert after.count(old_assert) == 0
    write_guard(path, after)
    record['successor_manifests'][new_path] = dict(previous_manifest=old_path,
        previous_sha256=sha(ROOT / old_path), sha256=sha(ROOT / new_path),
        added_protected_paths=[MODULE], added_source_paths=[MODULE], updated_guard_hashes=updates)

for path, item in baseline.items():
    if path not in record['changed_guards']:
        assert sha(ROOT / path) == item['sha256'], path
actual = sorted(str(p.relative_to(ROOT)) for p in (ROOT / 'src').rglob('*')
                if p.is_file() and '__pycache__' not in p.parts)
assert actual == sorted([p for p in baseline if p.startswith('src/')] + [MODULE])
record['unchanged_baseline_files'] = [p for p in baseline if p not in record['changed_guards']]
record['exact_src_files'] = actual
with (E / 's3-required-fields-content-inventory-maintenance-2026-12-11.json').open('x') as stream:
    json.dump(record, stream, ensure_ascii=False, indent=2)
    stream.write(chr(10))
print('Maintained six guards; preserved old manifests, all old source, trace and confirmation guard.')
