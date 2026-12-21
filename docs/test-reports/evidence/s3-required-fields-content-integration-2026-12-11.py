"""S3.17 integration checks with original evidence readback."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
PREFIX = E / 's3-required-fields-content-integration-final-2026-12-11'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
paths = [ROOT / name for name in ('README.md', 'CONTRIBUTING.md', 'pyproject.toml',
    'poetry.lock', 'Dockerfile', 'compose.yaml', '.dockerignore', 'tools/check_m0.py')]
paths += [p for folder in ('src', 'tests') for p in (ROOT / folder).rglob('*')
          if p.is_file() and '__pycache__' not in p.parts]
paths += list((ROOT / 'docs').rglob('*.md'))
paths += [p for p in E.glob('s3-required-fields-content-*')
          if p.is_file() and not p.name.startswith(PREFIX.name)]
digest = lambda: {str(p.relative_to(ROOT)): sha(p) for p in sorted(set(paths))}
meta = dict(classification='integration_not_full_ac_or_production_acceptance',
    started_utc=datetime.now(timezone.utc).isoformat(), inputs_before=digest(), commands=[],
    preparation_failures='Two authorization collector quoting errors (functions parse and Python unterminated literal) occurred before any file mutation or tests; corrected before authorization. Not behavior Red.')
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
checks = []
for label in ('red', 'green', 'final'):
    m = json.loads((E / ('s3-required-fields-content-test-'+label+'-2026-12-11.metadata.json')).read_text())
    assert m['inputs_unchanged']
    for c in m['commands']:
        assert sha(ROOT / c['output_path']) == c['output_sha256']
        checks.append(c['output_path'])
        if label == 'final':
            assert c['exit_code'] == 0
    if label == 'final':
        for path, value in m['inputs_after'].items():
            assert sha(ROOT / path) == value, path
meta['verified_raw_outputs'] = checks
meta['inputs_after'] = digest()
meta['inputs_unchanged'] = meta['inputs_before'] == meta['inputs_after']
meta['finished_utc'] = datetime.now(timezone.utc).isoformat()
with Path(str(PREFIX)+'.metadata.json').open('x') as stream:
    json.dump(meta, stream, ensure_ascii=False, indent=2)
    stream.write(chr(10))
assert meta['inputs_unchanged']
assert all(c['exit_code'] == 0 for c in meta['commands'])
