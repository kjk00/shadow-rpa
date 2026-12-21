"""Independent byte/manifest audit of S3.16 inventory-only maintenance."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT/'docs/test-reports/evidence'
BASELINE = EVIDENCE/'s3-persist-count-content-review-baseline-2026-12-11.json'
MODULE = 'src/shadow_rpa/execution/persist_count.py'
SHA = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
start = datetime.now(timezone.utc).isoformat()
b = json.loads(BASELINE.read_text())['files']
module_sha = SHA(ROOT/MODULE)
assert module_sha == '1ccb924010934464839103a448e61a58e55812c429d017484fdd825f743a912e'
changes = {}
for name in ('safety_incident', 'terminal_attempt_cleanup', 'step_service_linkage', 'rejected_batch_stop'):
    path = 'tests/spec/test_'+name+'_spec.py'
    current = (ROOT/path).read_text()
    fragment = ', '+repr(MODULE)+': '+repr(module_sha)
    assert current.count(fragment) == 1, path
    normalized = current.replace(fragment, '')
    if name == 'safety_incident':
        assert normalized.count('self.assertEqual(len(PROTECTED_INPUTS),19)') == 1
        normalized = normalized.replace('self.assertEqual(len(PROTECTED_INPUTS),19)',
                                        'self.assertEqual(len(PROTECTED_INPUTS),18)')
    # The parent's assignment reconstruction drops the original single space
    # after '=' when it existed; permit exactly that whitespace difference.
    before = b[path]['text']
    if 'PROTECTED_INPUTS = {' in before:
        assert normalized.count('PROTECTED_INPUTS ={') == 1
        normalized = normalized.replace('PROTECTED_INPUTS ={', 'PROTECTED_INPUTS = {')
    assert normalized == before, path
    changes[path] = dict(kind='new module hash; explicit count if present; assignment whitespace only',
                         baseline_sha256=b[path]['sha256'], current_sha256=SHA(ROOT/path))

manifests = {}
for kind, test_name in (('handoff', 'durable_rejection_handoff'),
                        ('budget', 'attempt_receipt_budget')):
    old_path = 'docs/test-reports/evidence/s3-non-empty-content-'+kind+'-successor-protected-inputs-2026-12-11.json'
    new_path = 'docs/test-reports/evidence/s3-persist-count-content-'+kind+'-successor-protected-inputs-2026-12-11.json'
    assert SHA(ROOT/old_path) == b[old_path]['sha256']
    assert (ROOT/old_path).read_text() == b[old_path]['text']
    old = json.loads(b[old_path]['text']); new = json.loads((ROOT/new_path).read_text())
    assert set(new) == set(old) | {'s316_successor'}
    assert set(new['sha256']) == set(old['sha256']) | {MODULE}
    assert new['sha256'][MODULE] == module_sha
    expected_updates = ['tests/spec/test_rejected_batch_stop_spec.py']
    if kind == 'budget': expected_updates += ['tests/spec/test_durable_rejection_handoff_spec.py']
    actual_updates = sorted(k for k in old['sha256'] if old['sha256'][k] != new['sha256'][k])
    assert actual_updates == sorted(expected_updates)
    for path, digest in new['sha256'].items(): assert SHA(ROOT/path) == digest, path
    assert new['exact_src_files'] == sorted(old['exact_src_files']+[MODULE])
    for key in old:
        if key not in ('sha256', 'exact_src_files'): assert new[key] == old[key], key
    info = new['s316_successor']
    assert info['previous_manifest'] == old_path
    assert info['previous_manifest_sha256'] == SHA(ROOT/old_path)
    assert info['updated_guard_hashes'] == expected_updates
    guard = 'tests/spec/test_'+test_name+'_spec.py'
    current = (ROOT/guard).read_text()
    assert current.count(new_path) == 1
    normalized = current.replace(new_path, old_path)
    if kind == 'budget':
        assert normalized.count("self.assertEqual(len(m['sha256']),53)") == 1
        normalized = normalized.replace("self.assertEqual(len(m['sha256']),53)",
                                        "self.assertEqual(len(m['sha256']),52)")
    assert normalized == b[guard]['text'], guard
    changes[guard] = dict(kind='successor path only; explicit count if present',
                          baseline_sha256=b[guard]['sha256'], current_sha256=SHA(ROOT/guard))
    manifests[new_path] = dict(previous_sha256=SHA(ROOT/old_path),
                               current_sha256=SHA(ROOT/new_path),
                               added_protection=MODULE, updated_hashes=actual_updates,
                               protected_files_verified=len(new['sha256']))
unchanged = []
for path, value in b.items():
    if path not in changes:
        assert (ROOT/path).read_text() == value['text'], path
        assert SHA(ROOT/path) == value['sha256'], path
        unchanged.append(path)
assert len(changes) == 6 and len(unchanged) == 19
actual_src = sorted(str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*')
                    if p.is_file() and '__pycache__' not in p.parts)
assert actual_src == sorted([p for p in b if p.startswith('src/')]+[MODULE])
for p, digest in (
        ('docs/adr/0033-persist-count-content-assessment.md','46e812a208f3359b08df15c087bf7d451232c38a7b26e0e3a1d195ee7eceb8ba'),
        ('tests/unit/test_persist_count_content.py','851622356b7fa0cffcfa7e89300d4d52d8cfcc63b92e9a34c23238ca7a4b72d9')):
    assert SHA(ROOT/p) == digest
initial = (EVIDENCE/'s3-persist-count-content-cont-test-initial-2026-12-11-spec.txt').read_text()
assert 'Ran 733 tests' in initial and 'FAILED (failures=6)' in initial
record = dict(utc_start=start, utc_end=datetime.now(timezone.utc).isoformat(),
              outcome='pass', baseline_sha256=SHA(BASELINE),
              runner_sha256=SHA(Path(__file__)), module_sha256=module_sha,
              changed_guards=changes, unchanged_baseline_paths=unchanged,
              new_manifests=manifests, exact_src_files=actual_src,
              original_six_inventory_failures_preserved=True,
              preparation_failure_note='Parent reports partial first maintenance run from missing handoff count assumption; corrected final state independently byte-verified here, not business Red. This audit first rejected the single assignment-space deletion; rerun permits exactly that nonsemantic difference.')
output = EVIDENCE/'s3-persist-count-content-cont-review-inventory-2026-12-11.json'
with output.open('x') as f:
    json.dump(record, f, indent=2); f.write('\n')
print('PASS: six minimal guards, nineteen unchanged baseline files, two successor manifests; all protected hashes match.')
