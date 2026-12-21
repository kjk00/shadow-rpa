"""Independent final specification regression and immutable evidence verification."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
PREFIX = ROOT / 'docs/test-reports/evidence/s3-non-empty-content-test-final-2026-12-11'
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def stamp():
    return datetime.now(timezone.utc).isoformat()

evidence = ROOT / 'docs/test-reports/evidence'
red_path = evidence / 's3-non-empty-content-test-red-2026-12-11.metadata.json'
green_path = evidence / 's3-non-empty-content-test-green-2026-12-11.metadata.json'
red, green = (json.loads(p.read_text()) for p in (red_path, green_path))
inventory_path = evidence / 's3-non-empty-content-inventory-maintenance-2026-12-11.json'
inventory = json.loads(inventory_path.read_text())
review_path = evidence / 's3-non-empty-content-review-final-inventory-2026-12-11.json'
review = json.loads(review_path.read_text())
checks = {}
for label, meta in [('red', red), ('green', green)]:
    checks[label + '_inputs_stable_at_execution'] = meta['inputs_before'] == meta['inputs_after']
    for item in meta['commands']:
        checks[label + '_' + item['label'] + '_raw_identity'] = sha(ROOT/item['output_path']) == item['output_sha256']
for name in ['docs/adr/0032-non-empty-content-assessment.md', 'docs/test-plans/s3-non-empty-content-v1.md', 'tests/unit/test_non_empty_content.py']:
    checks['frozen:' + name] = sha(ROOT/name) == red['inputs_before'][name] == green['inputs_before'][name]
checks['green_source_still_identical'] = all(sha(ROOT/name) == digest for name, digest in green['inputs_before'].items() if name.startswith('src/'))
checks['red_missing_module_and_exit1'] = red['module_absent_before'] and red['commands'][0]['exit_code'] == 1
checks['red_30_failures_0_errors'] = 'FAILED (failures=30)' in (ROOT/red['commands'][0]['output_path']).read_text()
checks['green_target_and_unit_exit0'] = all(c['exit_code'] == 0 for c in green['commands'] if c['label'] in ('target', 'unit'))
checks['initial_spec_6_inventory_failures'] = 'FAILED (failures=6)' in (ROOT/green['commands'][2]['output_path']).read_text()
checks['six_guard_after_identities'] = len(inventory['changed_guards']) == 6 and all(sha(ROOT/p) == d['after_sha256'] for p,d in inventory['changed_guards'].items())
confirmation = 'tests/spec/test_terminal_attempt_confirmation_spec.py'
checks['confirmation_guard_unchanged'] = sha(ROOT/confirmation) == review['guards'][confirmation]['before_sha256'] == review['guards'][confirmation]['after_sha256']
successors = {}
for label, allowed in [('handoff', ['tests/spec/test_rejected_batch_stop_spec.py']), ('budget', ['tests/spec/test_durable_rejection_handoff_spec.py', 'tests/spec/test_rejected_batch_stop_spec.py'])]:
    previous = review['successors'][label]
    old_path, new_path = (ROOT/previous[k] for k in ('previous_manifest','successor_manifest'))
    old, new = (json.loads(p.read_text()) for p in (old_path,new_path))
    added = sorted(set(new['sha256']) - set(old['sha256']))
    changed = sorted(k for k in old['sha256'] if old['sha256'][k] != new['sha256'].get(k))
    metadata_old = {k:v for k,v in old.items() if k not in ('sha256','exact_src_files')}
    metadata_new = {k:v for k,v in new.items() if k not in ('sha256','exact_src_files','s315_successor')}
    successors[label] = {'old_path':str(old_path.relative_to(ROOT)), 'old_sha256':sha(old_path), 'new_path':str(new_path.relative_to(ROOT)), 'new_sha256':sha(new_path), 'added_hash_paths':added, 'changed_hash_paths':changed, 'old_hash_count':len(old['sha256']), 'new_hash_count':len(new['sha256']), 'historical_metadata_unchanged':metadata_old == metadata_new}
    checks[label + '_old_manifest_identity'] = sha(old_path) == previous['previous_manifest_sha256'] == new['s315_successor']['previous_manifest_sha256']
    checks[label + '_only_authorized_hash_deltas'] = added == ['src/shadow_rpa/execution/non_empty.py'] and changed == sorted(allowed) and set(old['sha256']) <= set(new['sha256'])
    checks[label + '_historical_metadata_stable'] = metadata_old == metadata_new
    checks[label + '_current_hashes_match'] = all(sha(ROOT/p) == h for p,h in new['sha256'].items())

paths = set()
for directory in ['src', 'tests', 'docs/adr', 'docs/contracts', 'docs/test-fixtures', 'docs/test-plans']:
    paths.update(p for p in (ROOT/directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
paths.update(p for p in (ROOT/'docs').glob('*') if p.is_file())
paths.update([ROOT/'README.md', ROOT/'CONTRIBUTING.md', ROOT/'pyproject.toml', ROOT/'poetry.lock', red_path, green_path, inventory_path, review_path, Path(__file__)])
paths.update(ROOT/c['output_path'] for m in (red, green) for c in m['commands'])
paths.update(ROOT/s[k] for s in successors.values() for k in ('old_path','new_path'))
paths = sorted(paths)
before = {str(p.relative_to(ROOT)):sha(p) for p in paths}
meta = {'classification':'independent_final_spec_regression_not_service_or_uat', 'started_utc':stamp(), 'python':sys.version, 'identity_checks':checks, 'successors':successors, 'inputs_before':before}
assert all(checks.values()), [k for k,v in checks.items() if not v]
command = [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests/spec', '-q']
started = stamp()
result = subprocess.run(command, cwd=ROOT, capture_output=True)
raw_path = Path(str(PREFIX) + '-spec.raw.txt')
raw_path.write_bytes(result.stdout + result.stderr)
meta['command'] = {'argv':command, 'started_utc':started, 'finished_utc':stamp(), 'exit_code':result.returncode, 'output_path':str(raw_path.relative_to(ROOT)), 'output_sha256':sha(raw_path)}
meta['inputs_after'] = {str(p.relative_to(ROOT)):sha(p) for p in paths}
meta['inputs_unchanged'] = before == meta['inputs_after']
meta['finished_utc'] = stamp()
Path(str(PREFIX) + '.metadata.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + chr(10))
print(raw_path.read_text())
print('identity checks:', len(checks), 'passed:', all(checks.values()), 'inputs stable:', meta['inputs_unchanged'])
assert meta['inputs_unchanged'], 'Inputs changed during regression'
assert result.returncode == 0, 'Specification regression failed; retained complete output'
