"""Independent narrow inventory-maintenance audit against preimplementation bytes."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
E = ROOT/'docs/test-reports/evidence'
sha = lambda p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
baseline = json.loads((E/'s3-required-fields-content-review-baseline-2026-12-11.json').read_text())['files']
MODULE = 'src/shadow_rpa/execution/required_fields.py'
names = ('safety_incident', 'terminal_attempt_cleanup', 'step_service_linkage', 'rejected_batch_stop')
changed = []
def assignment(text):
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'PROTECTED_INPUTS' for t in n.targets))
    lines = text.splitlines(True)
    clean = ''.join(lines[:node.lineno-1]+['PROTECTED_INPUTS = {}'+chr(10)]+lines[node.end_lineno:])
    return ast.literal_eval(node.value), clean

for name in names:
    p = 'tests/spec/test_'+name+'_spec.py'
    old, old_body = assignment(baseline[p]['text'])
    new, new_body = assignment((ROOT/p).read_text())
    assert new == dict(old, **{MODULE: sha(MODULE)}), p
    if name == 'safety_incident':
        new_body = new_body.replace('self.assertEqual(len(PROTECTED_INPUTS),20)',
                                    'self.assertEqual(len(PROTECTED_INPUTS),19)')
    assert new_body == old_body, p
    for protected, digest in new.items(): assert sha(protected) == digest, protected
    changed.append(p)

for kind, name in [('handoff', 'durable_rejection_handoff'), ('budget', 'attempt_receipt_budget')]:
    old_path = 'docs/test-reports/evidence/s3-persist-count-content-'+kind+'-successor-protected-inputs-2026-12-11.json'
    new_path = 'docs/test-reports/evidence/s3-required-fields-content-'+kind+'-successor-protected-inputs-2026-12-11.json'
    old = json.loads(baseline[old_path]['text'])
    new = json.loads((ROOT/new_path).read_text())
    assert sha(old_path) == baseline[old_path]['sha256']
    assert set(new) == set(old)|{'s317_successor'}
    assert set(new['sha256']) == set(old['sha256'])|{MODULE}
    expected_updates = ['tests/spec/test_rejected_batch_stop_spec.py']
    if kind == 'budget': expected_updates += ['tests/spec/test_durable_rejection_handoff_spec.py']
    assert {p for p in old['sha256'] if new['sha256'][p] != old['sha256'][p]} == set(expected_updates)
    for protected, digest in new['sha256'].items(): assert sha(protected) == digest, protected
    assert new['exact_src_files'] == sorted(old['exact_src_files']+[MODULE])
    for key in set(old)-{'sha256', 'exact_src_files'}: assert old[key] == new[key], key
    assert new['s317_successor']['previous_manifest'] == old_path
    assert new['s317_successor']['previous_manifest_sha256'] == sha(old_path)
    assert new['s317_successor']['updated_guard_hashes'] == expected_updates
    p = 'tests/spec/test_'+name+'_spec.py'
    new_body = (ROOT/p).read_text().replace(new_path, old_path)
    if kind == 'budget':
        new_body = new_body.replace("self.assertEqual(len(m['sha256']),54)",
                                    "self.assertEqual(len(m['sha256']),53)")
    assert new_body == baseline[p]['text'], p
    changed.append(p)

for p, item in baseline.items():
    if p not in changed: assert sha(p) == item['sha256'], p
actual = sorted(str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*')
                if p.is_file() and '__pycache__' not in p.parts)
assert actual == sorted([p for p in baseline if p.startswith('src/')]+[MODULE])
red = json.loads((E/'s3-required-fields-content-test-red-2026-12-11.metadata.json').read_text())
assert {p for p, digest in red['inputs_after'].items() if sha(p) != digest} == set(changed)
assert len(changed) == 6
print(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),
                     classification='independent_inventory_audit_not_business_behavior',
                     exact_changed_guards=changed, all_old_source_unchanged=True,
                     trace_unchanged=True, confirmation_guard_unchanged=True,
                     old_manifests_unchanged=True, only_added_source=MODULE,
                     module_sha256=sha(MODULE), noncache_source_files=len(actual),
                     frozen_red_inputs=59, frozen_behavior_test_unchanged=True), indent=2))
