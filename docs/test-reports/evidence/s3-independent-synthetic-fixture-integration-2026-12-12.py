"""Collect bounded S3.25 integration checks and protected input identities."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

E = Path('docs/test-reports/evidence')
PREFIX = 's3-independent-synthetic-fixture-integration-final-2026-12-12'
BASE = E / 's3-independent-synthetic-fixture-integration-baseline-2026-12-12.json'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def now():
    return datetime.now(timezone.utc).isoformat()

baseline = json.loads(BASE.read_text())['sha256']
assert all(digest(Path(name)) == old for name, old in baseline.items())
names = set(baseline)
for folder in (Path('docs'), E):
    names.update(str(p) for p in folder.rglob('*independent-synthetic-fixture*') if p.is_file())
names.update(('README.md', 'docs/01-requirements.md', 'docs/03-architecture.md',
              'docs/06-security.md', 'docs/07-test-and-acceptance.md',
              'docs/08-delivery-roadmap.md', 'docs/09-operations.md', 'docs/m0-review.md',
              'docs/adr/0042-independent-synthetic-fixture-publication.md'))
before = {name: digest(Path(name)) for name in sorted(names)}
validated = {}
for label in ('prepare', 'spec'):
    path = E / ('s3-independent-synthetic-fixture-' + label + '-01-2026-12-12.json')
    value = json.loads(path.read_text())
    assert value['exit_code'] == 0 and value['input_stable'] and value['before'] == value['after']
    assert all(before[name] == sha for name, sha in value['after'].items())
    raw = path.with_suffix('.txt')
    assert digest(raw) == value['raw_sha256']
    if label == 'prepare':
        assert len(value['primitives']) == 18 and all(item['state'] == 'pass' for item in value['primitives'])
        assert len(value['bundles']) == 2 and len(value['visibility']) == 4
        assert value['cleanup'] == dict(state='removed', registered_objects_remaining=0, root_absent=True)
        assert all(value[key] is False for key in ('qualified_publication', 'runtime_present', 'control_present', 'capability_transferable'))
    else:
        assert b'Ran 741 tests in' in raw.read_bytes() and raw.read_bytes().rstrip().endswith(b'OK')
        assert value['business_green'] is False
    validated[label] = dict(metadata=str(path), metadata_sha256=digest(path), raw_sha256=digest(raw))
started = now()
runs = []
for label, command in (('m0', ['.venv/bin/python', '-B', 'tools/check_m0.py']),
                       ('diff', ['git', 'diff', '--check'])):
    start = now()
    run = subprocess.run(command, capture_output=True, timeout=60)
    finish = now()
    raw = E / (PREFIX + '-' + label + '.txt')
    with raw.open('xb') as stream:
        stream.write(run.stdout + run.stderr)
    runs.append(dict(command=command, started_utc=start, finished_utc=finish,
                     exit_code=run.returncode, raw_file=str(raw), raw_sha256=digest(raw)))
    print(label, run.returncode, raw.read_text()[-600:])
after = {name: digest(Path(name)) for name in sorted(names)}
assert before == after
assert all(after[name] == old for name, old in baseline.items())
metadata = dict(started_utc=started, finished_utc=now(), before=before, after=after,
                input_stable=True, protected_total=len(baseline), protected_unchanged=len(baseline),
                runs=runs, fixture_preparation_only=True, runtime_present=False,
                independently_executed_evidence_validated=validated,
                control_present=False, qualified_publication=False, reader_ready=False,
                business_tests=0, acceptance='M0 fixture and platform preparation only; complete AC/trace and production acceptance unchanged')
target = E / (PREFIX + '.json')
with target.open('x') as stream:
    json.dump(metadata, stream, ensure_ascii=False, indent=2)
    stream.write('\n')
print(json.dumps(dict(metadata=str(target), protected_unchanged=len(baseline), input_count=len(before))))
assert all(run['exit_code'] == 0 for run in runs)
