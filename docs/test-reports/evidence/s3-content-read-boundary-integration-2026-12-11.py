"""Read back S3.18 synthetic checks and run final integration checks."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
PREFIX = E / 's3-content-read-boundary-integration-final-2026-12-11'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
paths = [ROOT / name for name in ('README.md', 'CONTRIBUTING.md', 'pyproject.toml',
    'poetry.lock', 'Dockerfile', 'compose.yaml', '.dockerignore', 'tools/check_m0.py')]
paths += [p for folder in ('src', 'tests') for p in (ROOT / folder).rglob('*')
          if p.is_file() and '__pycache__' not in p.parts]
paths += list((ROOT / 'docs').rglob('*.md'))
paths += [p for p in E.glob('s3-content-read-boundary-*')
          if p.is_file() and not p.name.startswith(PREFIX.name)]
digest = lambda: {str(p.relative_to(ROOT)): sha(p) for p in sorted(set(paths))}
meta = dict(classification='M0_synthetic_integration_not_business_TDD_or_production',
    started_utc=datetime.now(timezone.utc).isoformat(), inputs_before=digest(), commands=[])
baseline = json.loads((E / 's3-content-read-boundary-integration-baseline-2026-12-11.metadata.json').read_text())
assert baseline['inputs_unchanged']
for path, value in baseline['inputs_after'].items():
    assert sha(ROOT / path) == value, path
for command in baseline['commands']:
    assert command['exit_code'] == 0
    assert sha(ROOT / command['output_path']) == command['output_sha256']
meta['preserved_baseline_inputs'] = len(baseline['inputs_after'])
freeze = json.loads((E / 's3-content-read-boundary-freeze-2026-12-11.json').read_text())
for path, value in freeze['sha256'].items():
    assert sha(ROOT / path) == value, path
meta['frozen_inputs_verified'] = freeze['sha256']
test = json.loads((E / 's3-content-read-boundary-test-initial-2026-12-11.metadata.json').read_text())
assert test['inputs_unchanged']
for path, value in test['inputs_after'].items():
    assert sha(ROOT / path) == value, path
for c in test['commands']:
    assert c['exit_code'] == 0
    assert sha(ROOT / c['output_path']) == c['output_sha256']
probe = json.loads((E / 's3-content-read-boundary-review-probe-2026-12-11.metadata.json').read_text())
assert probe['exit_code'] == 0
assert sha(ROOT / probe['raw_path']) == probe['raw_sha256']
assert sha(E / 's3-content-read-boundary-review-probe-2026-12-11.py') == probe['runner_sha256']
meta['verified_test_outputs'] = [c['output_path'] for c in test['commands']]
meta['verified_independent_probe'] = probe['raw_path']
for label, command in (('m0', [sys.executable, '-B', 'tools/check_m0.py']),
                       ('poetry', ['/Users/jj/.local/bin/poetry', 'check', '--lock']),
                       ('diff', ['git', 'diff', '--check'])):
    started = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    output = Path(str(PREFIX)+'-'+label+'.txt')
    with output.open('x') as stream:
        stream.write(result.stdout+result.stderr)
    meta['commands'].append(dict(label=label, command=command, started_utc=started,
        finished_utc=datetime.now(timezone.utc).isoformat(), exit_code=result.returncode,
        output_path=str(output.relative_to(ROOT)), output_sha256=sha(output)))
    print(label, result.returncode, (result.stdout+result.stderr)[-300:])
meta['inputs_after'] = digest()
meta['inputs_unchanged'] = meta['inputs_before'] == meta['inputs_after']
meta['finished_utc'] = datetime.now(timezone.utc).isoformat()
with Path(str(PREFIX)+'.metadata.json').open('x') as stream:
    json.dump(meta, stream, ensure_ascii=False, indent=2)
    stream.write(chr(10))
assert meta['inputs_unchanged']
assert all(c['exit_code'] == 0 for c in meta['commands'])
