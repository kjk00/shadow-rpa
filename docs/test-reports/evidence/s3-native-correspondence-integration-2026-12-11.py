"""Final S3.19 integration evidence and independent raw-output readback."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
PREFIX = E / 's3-native-correspondence-integration-final-2026-12-11'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
frozen = json.loads((E / 's3-native-correspondence-ready-2026-12-11.json').read_text())
for path, value in frozen['sha256'].items():
    assert sha(ROOT / path) == value
assert sha(ROOT / 'tests/unit/test_native_correspondence.py') == '9ecaa4d48e24d6ef9b44f4159a877e175f7dab2d38c278d91b62af0950ce84a6'
assert sha(ROOT / 'src/shadow_rpa/execution/native_correspondence.py') == '31e2d03ce12103b33e4792d116db7b1897eec74986a4e6147fd210050ef5e179'
verified = []
for label in ('red', 'green'):
    data = json.loads((E / f's3-native-correspondence-test-{label}-2026-12-11.metadata.json').read_text())
    assert data['inputs_unchanged']
    for command in data['commands']:
        assert sha(ROOT / command['output_path']) == command['output_sha256']
        verified.append(command['output_path'])
data = json.loads((E / 's3-native-correspondence-test-final-spec-2-2026-12-11.metadata.json').read_text())
assert data['exit_code'] == 0 and data['inputs_unchanged']
assert sha(ROOT / data['output_path']) == data['output_sha256']
verified.append(data['output_path'])
for name, value in data['inputs_after'].items():
    assert sha(ROOT / name) == value, name
probe = json.loads((E / 's3-native-correspondence-review-probe-successor-2026-12-11.metadata.json').read_text())
assert probe['exit_code'] == 0
assert sha(ROOT / probe['raw_output']) == probe['raw_sha256']
paths = [ROOT / p for p in ('README.md', 'CONTRIBUTING.md', 'pyproject.toml', 'poetry.lock',
    'Dockerfile', 'compose.yaml', '.dockerignore', 'tools/check_m0.py')]
paths += [p for folder in ('src', 'tests') for p in (ROOT / folder).rglob('*')
          if p.is_file() and '__pycache__' not in p.parts]
paths += list((ROOT / 'docs').rglob('*.md'))
paths += [p for p in E.glob('s3-native-correspondence-*')
          if p.is_file() and not p.name.startswith(PREFIX.name)]
digest = lambda: {str(p.relative_to(ROOT)): sha(p) for p in sorted(set(paths))}
meta = dict(classification='local_pure_API_integration_not_full_AC_or_production_acceptance',
    started_utc=datetime.now(timezone.utc).isoformat(), inputs_before=digest(),
    verified_raw_outputs=verified, verified_probe=probe['raw_output'], commands=[])
for label, command in (('m0', [sys.executable, '-B', 'tools/check_m0.py']),
                       ('poetry', ['/Users/jj/.local/bin/poetry', 'check', '--lock']),
                       ('diff', ['git', 'diff', '--check'])):
    started = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    output = Path(str(PREFIX) + '-' + label + '.txt')
    with output.open('x') as stream:
        stream.write(result.stdout + result.stderr)
    meta['commands'].append(dict(label=label, command=command, started_utc=started,
        finished_utc=datetime.now(timezone.utc).isoformat(), exit_code=result.returncode,
        output_path=str(output.relative_to(ROOT)), output_sha256=sha(output)))
    print(label, result.returncode, (result.stdout + result.stderr)[-350:])
meta['inputs_after'] = digest()
meta['inputs_unchanged'] = meta['inputs_before'] == meta['inputs_after']
meta['finished_utc'] = datetime.now(timezone.utc).isoformat()
with Path(str(PREFIX) + '.metadata.json').open('x') as stream:
    json.dump(meta, stream, ensure_ascii=False, indent=2)
    stream.write(chr(10))
assert meta['inputs_unchanged']
assert all(c['exit_code'] == 0 for c in meta['commands'])
