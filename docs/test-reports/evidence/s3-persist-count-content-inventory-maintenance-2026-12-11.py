"""One-shot S3.16 exact-source inventory maintenance after six actual failures."""
import ast
from datetime import datetime, timezone
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / 'docs/test-reports/evidence'
BASELINE = EVIDENCE / 's3-persist-count-content-review-baseline-2026-12-11.json'
MODULE = 'src/shadow_rpa/execution/persist_count.py'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
baseline = json.loads(BASELINE.read_text())['files']
resumable_guards = {'tests/spec/test_'+name+'_spec.py' for name in
    ('safety_incident', 'terminal_attempt_cleanup', 'step_service_linkage', 'rejected_batch_stop')}
for path, item in baseline.items():
    if path not in resumable_guards:
        assert sha(ROOT / path) == item['sha256'], path
module_sha = sha(ROOT / MODULE)
assert module_sha == '1ccb924010934464839103a448e61a58e55812c429d017484fdd825f743a912e'
raw = (EVIDENCE / 's3-persist-count-content-cont-test-initial-2026-12-11-spec.txt').read_text()
assert 'Ran 733 tests' in raw and 'FAILED (failures=6)' in raw
record = dict(classification='source_inventory_maintenance_not_behavior_red',
    utc=datetime.now(timezone.utc).isoformat(), module=MODULE, module_sha256=module_sha,
    baseline_sha256=sha(BASELINE), changed_guards={}, successor_manifests={},
    preparation_failure='First maintenance run exited 1 at handoff count-assertion assumption; four direct guards and the new handoff manifest were already written. Handoff has no count assertion. Resumed only after exact expected-text checks; not behavior Red.')

def write_guard(path, text):
    before = baseline[path]['text']
    assert (ROOT / path).read_text() in (before, text), path
    (ROOT / path).write_text(text)
    record['changed_guards'][path] = dict(before_sha256=baseline[path]['sha256'],
        after_sha256=sha(ROOT / path), diff=''.join(difflib.unified_diff(
            before.splitlines(True), text.splitlines(True), fromfile=path+' (before)', tofile=path+' (after)')))

for name in ('safety_incident', 'terminal_attempt_cleanup', 'step_service_linkage', 'rejected_batch_stop'):
    path = 'tests/spec/test_'+name+'_spec.py'
    before = baseline[path]['text']
    assignment = next(n for n in ast.parse(before).body if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == 'PROTECTED_INPUTS' for t in n.targets))
    old = ast.literal_eval(assignment.value)
    assert MODULE not in old
    new = dict(old, **{MODULE: module_sha})
    lines = before.splitlines(True)
    prefix = lines[assignment.lineno-1].split('=',1)[0]+'='
    lines[assignment.lineno-1:assignment.end_lineno] = [prefix+repr(new)+'\n']
    after = ''.join(lines)
    if name == 'safety_incident':
        assert after.count('self.assertEqual(len(PROTECTED_INPUTS),18)') == 1
        after = after.replace('self.assertEqual(len(PROTECTED_INPUTS),18)',
                              'self.assertEqual(len(PROTECTED_INPUTS),19)')
    write_guard(path, after)

for kind, test_name, old_count in (('handoff','durable_rejection_handoff',38),
                                    ('budget','attempt_receipt_budget',52)):
    old_path = 'docs/test-reports/evidence/s3-non-empty-content-'+kind+'-successor-protected-inputs-2026-12-11.json'
    new_path = 'docs/test-reports/evidence/s3-persist-count-content-'+kind+'-successor-protected-inputs-2026-12-11.json'
    old = json.loads(baseline[old_path]['text'])
    new = json.loads(baseline[old_path]['text'])
    assert len(old['sha256']) == old_count and MODULE not in old['sha256']
    updates = ['tests/spec/test_rejected_batch_stop_spec.py']
    if kind == 'budget':
        updates.append('tests/spec/test_durable_rejection_handoff_spec.py')
    for path in updates:
        assert path in new['sha256']
        new['sha256'][path] = sha(ROOT / path)
    new['sha256'][MODULE] = module_sha
    new['exact_src_files'] = sorted(old['exact_src_files'] + [MODULE])
    new['s316_successor'] = dict(created_utc=datetime.now(timezone.utc).isoformat(),
        previous_manifest=old_path, previous_manifest_sha256=sha(ROOT / old_path),
        reason='ADR-0033 authorized pure module; exact inventories and necessary transitive guard digests only.',
        updated_guard_hashes=updates)
    if (ROOT / new_path).exists():
        existing = json.loads((ROOT / new_path).read_text())
        new['s316_successor']['created_utc'] = existing['s316_successor']['created_utc']
        assert existing == new, new_path
    else:
        (ROOT / new_path).write_text(json.dumps(new,ensure_ascii=False,indent=2)+'\n')
    for path, digest in new['sha256'].items():
        assert sha(ROOT / path) == digest, path
    path = 'tests/spec/test_'+test_name+'_spec.py'
    before = baseline[path]['text']
    assert before.count(old_path) == 1
    after = before.replace(old_path,new_path)
    old_assert = "self.assertEqual(len(m['sha256']),"+str(old_count)+')'
    if kind == 'budget':
        assert after.count(old_assert) == 1
        after = after.replace(old_assert,"self.assertEqual(len(m['sha256']),"+str(old_count+1)+')')
    else:
        assert after.count(old_assert) == 0
    write_guard(path,after)
    record['successor_manifests'][new_path] = dict(previous_manifest=old_path,
        previous_sha256=sha(ROOT / old_path), sha256=sha(ROOT / new_path),
        added_protected_paths=[MODULE], added_source_paths=[MODULE], updated_guard_hashes=updates)

for path,item in baseline.items():
    if path not in record['changed_guards']:
        assert sha(ROOT / path) == item['sha256'], path
actual = sorted(str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*')
    if p.is_file() and '__pycache__' not in p.parts)
assert actual == sorted([p for p in baseline if p.startswith('src/')] + [MODULE])
record['unchanged_baseline_files'] = [p for p in baseline if p not in record['changed_guards']]
record['exact_src_files'] = actual
destination = EVIDENCE / 's3-persist-count-content-inventory-maintenance-2026-12-11.json'
assert not destination.exists()
destination.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print('Maintained six guards; preserved old manifests, all old source, trace, and confirmation guard.')
