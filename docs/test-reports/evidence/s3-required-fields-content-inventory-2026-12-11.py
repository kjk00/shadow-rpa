"""Maintain exact inventories only after actual S3.17 addition failures."""
import ast
from datetime import datetime, timezone
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
MODULE = 'src/shadow_rpa/execution/required_fields.py'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
baseline_path = E / 's3-required-fields-content-review-baseline-2026-12-11.json'
baseline = json.loads(baseline_path.read_text())['files']
for path, item in baseline.items():
    assert sha(ROOT / path) == item['sha256'], path
initial = json.loads((E/'s3-required-fields-content-test-green-2026-12-11.metadata.json').read_text())
raw = (E/'s3-required-fields-content-test-green-2026-12-11-spec.txt').read_text()
assert 'Ran 733 tests' in raw and 'FAILED (failures=6)' in raw
module_sha = sha(ROOT / MODULE)
assert initial['inputs_after'][MODULE] == module_sha
record = dict(classification='source_inventory_maintenance_not_behavior_red',
    utc=datetime.now(timezone.utc).isoformat(), module=MODULE, module_sha256=module_sha,
    baseline_sha256=sha(baseline_path), changed_guards={}, successor_manifests={})

def guard(path, text):
    before = baseline[path]['text']
    assert (ROOT / path).read_text() == before, path
    record['changed_guards'][path] = dict(before_sha256=baseline[path]['sha256'],
        after_sha256=hashlib.sha256(text.encode()).hexdigest(),
        diff=''.join(difflib.unified_diff(before.splitlines(True),text.splitlines(True),
            fromfile=path+' (before)',tofile=path+' (after)')))
    (ROOT / path).write_text(text)

for name in ('safety_incident','terminal_attempt_cleanup','step_service_linkage','rejected_batch_stop'):
    path = 'tests/spec/test_'+name+'_spec.py'
    before = baseline[path]['text']
    node = next(n.value for n in ast.parse(before).body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='PROTECTED_INPUTS' for t in n.targets))
    old = ast.literal_eval(node)
    assert MODULE not in old and node.lineno == node.end_lineno
    lines = before.splitlines(True)
    line = lines[node.end_lineno-1]
    position = node.end_col_offset-1
    assert line[position] == '}'
    lines[node.end_lineno-1] = line[:position]+', '+repr(MODULE)+': '+repr(module_sha)+line[position:]
    after = ''.join(lines)
    if name == 'safety_incident':
        pattern='self.assertEqual(len(PROTECTED_INPUTS),'+str(len(old))+')'
        assert after.count(pattern)==1
        after=after.replace(pattern,'self.assertEqual(len(PROTECTED_INPUTS),'+str(len(old)+1)+')')
    guard(path,after)

for kind,name in (('handoff','durable_rejection_handoff'),('budget','attempt_receipt_budget')):
    old_path='docs/test-reports/evidence/s3-persist-count-content-'+kind+'-successor-protected-inputs-2026-12-11.json'
    new_path='docs/test-reports/evidence/s3-required-fields-content-'+kind+'-successor-protected-inputs-2026-12-11.json'
    new=json.loads(baseline[old_path]['text'])
    old_count=len(new['sha256'])
    assert MODULE not in new['sha256']
    updates=['tests/spec/test_rejected_batch_stop_spec.py']
    if kind=='budget':updates.append('tests/spec/test_durable_rejection_handoff_spec.py')
    for path in updates:new['sha256'][path]=sha(ROOT/path)
    new['sha256'][MODULE]=module_sha
    new['exact_src_files']=sorted(new['exact_src_files']+[MODULE])
    new['s317_successor']=dict(created_utc=datetime.now(timezone.utc).isoformat(),
        previous_manifest=old_path,previous_manifest_sha256=sha(ROOT/old_path),
        reason='ADR-0034 authorized pure module; only inventory addition and necessary guard hash propagation.',
        updated_guard_hashes=updates)
    assert not (ROOT/new_path).exists()
    (ROOT/new_path).write_text(json.dumps(new,ensure_ascii=False,indent=2)+'\n')
    for path,digest in new['sha256'].items():assert sha(ROOT/path)==digest,path
    path='tests/spec/test_'+name+'_spec.py'
    text=baseline[path]['text']
    assert text.count(old_path)==1
    text=text.replace(old_path,new_path)
    pattern="self.assertEqual(len(m['sha256']),"+str(old_count)+')'
    if kind=='budget':
        assert text.count(pattern)==1
        text=text.replace(pattern,"self.assertEqual(len(m['sha256']),"+str(old_count+1)+')')
    else:assert pattern not in text
    guard(path,text)
    record['successor_manifests'][new_path]=dict(previous_manifest=old_path,
        previous_sha256=sha(ROOT/old_path),sha256=sha(ROOT/new_path),
        added_paths=[MODULE],updated_guard_hashes=updates)

for path,item in baseline.items():
    if path not in record['changed_guards']:assert sha(ROOT/path)==item['sha256'],path
record['unchanged_baseline_files']=[p for p in baseline if p not in record['changed_guards']]
actual=sorted(str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*')
    if p.is_file() and '__pycache__' not in p.parts)
assert actual==sorted([p for p in baseline if p.startswith('src/')]+[MODULE])
record['exact_src_files']=actual
destination=E/'s3-required-fields-content-inventory-2026-12-11.json'
assert not destination.exists()
destination.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print('Six inventory guards maintained; old source, manifests and trace unchanged.')
