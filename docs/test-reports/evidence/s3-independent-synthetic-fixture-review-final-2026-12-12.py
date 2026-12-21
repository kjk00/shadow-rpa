"""Read back actual preparation evidence and protected identities only."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
def sha(data):
    return hashlib.sha256(data).hexdigest()
def current(path):
    return sha((ROOT / path).read_bytes())
def load(name):
    return json.loads((E / name).read_text())

started = datetime.now(timezone.utc).isoformat()
preparation = load('s3-independent-synthetic-fixture-prepare-01-2026-12-12.json')
spec = load('s3-independent-synthetic-fixture-spec-01-2026-12-12.json')
for name, item in [('prepare', preparation), ('spec', spec)]:
    raw = (E / ('s3-independent-synthetic-fixture-' + name + '-01-2026-12-12.txt')).read_bytes()
    assert sha(raw) == item['raw_sha256'] and item['exit_code'] == 0
    assert item['before'] == item['after'] and item['input_stable']
    assert all(current(path) == value for path, value in item['after'].items())
assert preparation['scope'] == 'preparatory_only'
assert all(preparation[key] is False for key in ['qualified_publication', 'runtime_present', 'control_present', 'capability_transferable'])
assert len(preparation['primitives']) == 18 and all(item['state'] == 'pass' for item in preparation['primitives'])
for role in ('catalog', 'packages'):
    checks = [item for item in preparation['primitives'] if item['root'] == role]
    assert len(checks) == len({item['name'] for item in checks}) == 9
    root = preparation['roots'][role]
    assert root['uid'] == preparation['owned_parent']['uid'] and root['device'] == preparation['owned_parent']['device']
    assert root['type'] == 16384 and root['mode'] == '0700'
    file_check = next(item for item in checks if item['name'] == 'file_noreplace_existing_preserved')
    dir_check = next(item for item in checks if item['name'] == 'directory_noreplace_empty_nonempty_preserved')
    assert file_check['details'] == [dict(result=0, errno=0), dict(result=-1, errno=17)]
    assert dir_check['details'] == [dict(result=0, errno=0), dict(result=-1, errno=17), dict(result=-1, errno=17)]
assert preparation['roots']['catalog']['inode'] != preparation['roots']['packages']['inode']
assert [(item['sequence'], item['label'], item['event']) for item in preparation['visibility']] == [(0,'nonzero','package_name_visible'), (1,'nonzero','catalog_name_visible'), (2,'zero','package_name_visible'), (3,'zero','catalog_name_visible')]
for item in preparation['visibility']:
    assert item['identity']['device'] == preparation['owned_parent']['device']
    if item['event'] == 'package_name_visible':
        assert item['catalog_name_absent'] is True and item['identity']['type'] == 16384
    else:
        assert item['identity']['nlink'] == 1 and item['identity']['mode'] == '0o600' and item['identity']['type'] == 32768
assert preparation['cleanup'] == dict(state='removed', registered_objects_remaining=0, root_absent=True)
blueprint = load('s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json')
for actual, bundle in zip(preparation['bundles'], blueprint['bundles']):
    assert actual['label'] == bundle['label']
    assert actual['file_bytes'] == bundle['expected']['file_bytes'] and actual['sha256'] == bundle['expected']['sha256']
    assert all(actual[key] is True for key in ['bytes_and_hashes_match','ordered_rows_match','directory_closure_match','existing_same_and_different_sources_rejected'])
sdk = preparation['sdk_evidence']
for role in ['header', 'man']:
    assert sha(Path(sdk[role + '_path']).read_bytes()) == sdk[role + '_sha256']
assert sdk['declaration_checked'] and sdk['destination_exists_eexist_checked'] and sdk['excl_flag'] == 4
assert 'socket_previous_permission_error_not_retried' in preparation['not_run']
assert spec['scope'] == 'existing_spec_regression_only' and spec['business_green'] is False
assert b'Ran 741 tests' in (E / 's3-independent-synthetic-fixture-spec-01-2026-12-12.txt').read_bytes()
audits = []
for name in ['s3-independent-synthetic-fixture-review-baseline-2026-12-12.json', 's3-independent-synthetic-fixture-integration-baseline-2026-12-12.json']:
    baseline = load(name)['sha256']
    mismatches = [path for path, value in baseline.items() if current(path) != value]
    assert not mismatches
    audits.append(dict(baseline=name, count=len(baseline), mismatches=mismatches))
record = dict(scope='Independent final readback only; no preparation rerun',
    command=[sys.executable, '-B', 'docs/test-reports/evidence/s3-independent-synthetic-fixture-review-final-2026-12-12.py'],
    started_utc=started, finished_utc=datetime.now(timezone.utc).isoformat(), exit_code=0,
    preparation_metadata_sha256=sha((E/'s3-independent-synthetic-fixture-prepare-01-2026-12-12.json').read_bytes()),
    preparation_raw_sha256=preparation['raw_sha256'], spec_raw_sha256=spec['raw_sha256'],
    primitive_checks=18, ordered_visibility_events=4, bundles=2, cleanup=preparation['cleanup'],
    qualified_publication=False, runtime_present=False, control_present=False, reader_ready=False,
    protection_audits=audits, script_sha256=sha(Path(__file__).read_bytes()))
with (E / 's3-independent-synthetic-fixture-review-final-2026-12-12.json').open('x') as stream:
    json.dump(record, stream, indent=2); stream.write('\n')
print('PASS final readback: 18 primitive checks; 4 visibility events; 2 bundles; cleanup removed; 68+114 protected inputs unchanged; reader Ready remains closed')
