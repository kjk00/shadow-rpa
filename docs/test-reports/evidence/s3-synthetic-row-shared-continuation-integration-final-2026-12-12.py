"""Record final S3.24 checks without overwriting earlier evidence."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd()
E = Path('docs/test-reports/evidence')
PREFIX = 's3-synthetic-row-shared-continuation-integration-final-2026-12-12'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def now():
    return datetime.now(timezone.utc).isoformat()

baseline = json.loads((E / 's3-synthetic-row-shared-integration-baseline-2026-12-12.json').read_text())['sha256']
names = set(baseline)
names.update(str(path) for path in E.glob('s3-synthetic-row-shared-*') if path.is_file())
names.update(('README.md', 'docs/08-delivery-roadmap.md', 'docs/m0-review.md',
              'docs/01-requirements.md', 'docs/03-architecture.md', 'docs/07-test-and-acceptance.md',
              'docs/adr/0041-shared-synthetic-row-core.md',
              'docs/test-plans/s3-synthetic-row-shared-v1.md',
              'docs/reviews/s3-synthetic-row-shared-2026-12-12.md',
              'docs/test-reports/s3-synthetic-row-shared-2026-12-12.md',
              'docs/test-reports/s3-synthetic-row-shared-development-continuation-2026-12-12.md',
              'tests/unit/test_synthetic_row_shared.py', 'tools/check_m0.py'))
before = {name: sha(Path(name)) for name in sorted(names)}
started = now()
runs = []
for label, command in (('m0', ['.venv/bin/python', '-B', 'tools/check_m0.py']),
                       ('diff', ['git', 'diff', '--check'])):
    start = now()
    result = subprocess.run(command, capture_output=True, timeout=60)
    finish = now()
    raw = result.stdout + result.stderr
    output = E / (PREFIX + '-' + label + '.txt')
    with output.open('xb') as stream:
        stream.write(raw)
    runs.append(dict(command=command, started_utc=start, finished_utc=finish,
                     exit_code=result.returncode, raw_file=str(output), raw_sha256=sha(output)))
    print(label, result.returncode, raw.decode()[-700:])
after = {name: sha(Path(name)) for name in sorted(names)}
assert before == after
changed = sorted(name for name in baseline if before[name] != baseline[name])
assert len(changed) == 7
validated = {}
for phase, suffix, count in (('target', '01', 35), ('public', '01', 38),
                              ('unit', '01', 974), ('spec', '02', 741)):
    path = E / ('s3-synthetic-row-shared-testing-green-' + phase + '-continuation' + suffix + '-2026-12-12.json')
    meta = json.loads(path.read_text())
    raw = path.with_suffix('.txt').read_bytes()
    assert meta['exit_code'] == 0 and meta['input_stable'] and meta['before'] == meta['after']
    assert meta['raw_sha256'] == hashlib.sha256(raw).hexdigest()
    assert ('Ran ' + str(count) + ' tests in').encode() in raw and raw.rstrip().endswith(b'OK')
    assert all(before[name] == digest for name, digest in meta['after'].items())
    validated[phase] = dict(metadata=str(path), metadata_sha256=sha(path), count=count)
record = dict(started_utc=started, finished_utc=now(), runs=runs, before=before, after=after,
              input_stable=True, protected_baseline_total=len(baseline),
              protected_unchanged=len(baseline)-len(changed), protected_changed=changed,
              independently_executed_tests_validated=validated,
              acceptance='Local pure core only; full AC/trace, reader/time/runtime and production acceptance unchanged')
target = E / (PREFIX + '.json')
with target.open('x') as stream:
    json.dump(record, stream, ensure_ascii=False, indent=2)
    stream.write('\n')
print(json.dumps(dict(metadata=str(target), input_count=len(before), baseline_unchanged=record['protected_unchanged'])))
assert all(run['exit_code'] == 0 for run in runs)
