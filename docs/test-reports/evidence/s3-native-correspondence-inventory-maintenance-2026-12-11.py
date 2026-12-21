"""Maintain exact inventories only after the first recorded S3.19 Green."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
module = 'src/shadow_rpa/execution/native_correspondence.py'
green = json.loads((E / 's3-native-correspondence-test-green-2026-12-11.metadata.json').read_text())
assert green['inputs_unchanged']
assert [c['exit_code'] for c in green['commands']] == [0, 0, 1]
for command in green['commands']:
    assert sha(ROOT / command['output_path']) == command['output_sha256']
raw = (ROOT / green['commands'][2]['output_path']).read_text()
assert 'FAILED (failures=6)' in raw and 'errors=' not in raw
frozen = json.loads((E / 's3-native-correspondence-ready-2026-12-11.json').read_text())
for name, value in frozen['sha256'].items():
    assert sha(ROOT / name) == value
guards = [
    'tests/spec/test_safety_incident_spec.py',
    'tests/spec/test_terminal_attempt_cleanup_spec.py',
    'tests/spec/test_step_service_linkage_spec.py',
    'tests/spec/test_rejected_batch_stop_spec.py',
    'tests/spec/test_durable_rejection_handoff_spec.py',
    'tests/spec/test_attempt_receipt_budget_spec.py',
]
before = {name: sha(ROOT / name) for name in guards}
module_sha = sha(ROOT / module)
for name in guards[:4]:
    path = ROOT / name
    source = path.read_text()
    node = next(n.value for n in ast.parse(source).body
                if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PROTECTED_INPUTS' for t in n.targets))
    old = ast.get_source_segment(source, node)
    assert module not in ast.literal_eval(node)
    new = old.rstrip()[:-1].rstrip().rstrip(',') + ', ' + repr(module) + ': ' + repr(module_sha) + '}'
    assert source.count(old) == 1
    path.write_text(source.replace(old, new, 1))
created = []
for kind, guard, changed in (
    ('handoff', guards[4], [guards[3]]),
    ('budget', guards[5], [guards[3], guards[4]]),
):
    old_name = f's3-required-fields-content-{kind}-successor-protected-inputs-2026-12-11.json'
    new_name = f's3-native-correspondence-{kind}-successor-protected-inputs-2026-12-11.json'
    old_path, new_path = E / old_name, E / new_name
    assert not new_path.exists()
    path = ROOT / guard
    source = path.read_text()
    assert source.count(old_name) == 1
    source = source.replace(old_name, new_name, 1)
    if kind == 'budget':
        assert source.count("len(m['sha256']),54") == 1
        source = source.replace("len(m['sha256']),54", "len(m['sha256']),55", 1)
    path.write_text(source)
    data = json.loads(old_path.read_text())
    for name, value in data['sha256'].items():
        if name not in changed:
            assert sha(ROOT / name) == value, name
    data['sha256'][module] = module_sha
    for name in changed:
        data['sha256'][name] = sha(ROOT / name)
    data['exact_src_files'] = sorted(data['exact_src_files'] + [module])
    data['s319_successor'] = dict(created_utc=datetime.now(timezone.utc).isoformat(),
        previous_manifest=str(old_path.relative_to(ROOT)), previous_manifest_sha256=sha(old_path),
        reason='ADR-0036 authorized single pure module; exact inventory addition and necessary transitive guard hashes only.',
        updated_guard_hashes=changed)
    with new_path.open('x') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write(chr(10))
    created.append(str(new_path.relative_to(ROOT)))
baseline = json.loads((E / 's3-native-correspondence-integration-baseline-2026-12-11.metadata.json').read_text())
for name, value in baseline['inputs_after'].items():
    if name not in guards:
        assert sha(ROOT / name) == value, name
with (E / 's3-native-correspondence-inventory-maintenance-2026-12-11.metadata.json').open('x') as stream:
    json.dump(dict(created_utc=datetime.now(timezone.utc).isoformat(),
        classification='inventory_maintenance_not_behavior_fix', guards_before=before,
        guards_after={name: sha(ROOT / name) for name in guards},
        new_module_sha256=module_sha, new_manifests=created,
        all_other_baseline_inputs_unchanged=True), stream, indent=2)
    stream.write(chr(10))
print('Maintained six exact inventories; preserved all other baseline inputs and historical manifests.')
