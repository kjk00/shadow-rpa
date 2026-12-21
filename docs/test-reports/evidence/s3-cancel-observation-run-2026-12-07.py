"""Capture exact local check output and input identities for this contract slice."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
phase = sys.argv[1]
command = sys.argv[2:]
paths = {p for folder in ['src', 'tests'] for p in (ROOT / folder).rglob('*.py')}
paths.update(p for p in (ROOT / 'docs/test-fixtures').glob('*.json'))
paths.update(ROOT / p for p in ['docs/contracts/openapi.json',
                              'docs/test-plans/s3-cancel-observation-v1.md',
                              'docs/traceability.csv', 'pyproject.toml', 'poetry.lock'])

def hashes():
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}

before = hashes()
started = datetime.now(timezone.utc).isoformat()
result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
ended = datetime.now(timezone.utc).isoformat()
base = ROOT / ('docs/test-reports/evidence/s3-cancel-observation-' + phase + '-2026-12-07')
log = base.with_suffix('.txt')
log.write_bytes(result.stdout)
meta = dict(command=command, started_at=started, ended_at=ended, exit_code=result.returncode,
            platform=platform.platform(), runner_python=platform.python_version(),
            inputs_before=before, inputs_after=hashes(),
            output_path=str(log.relative_to(ROOT)),
            output_sha256=hashlib.sha256(result.stdout).hexdigest())
base.with_name(base.name + '-metadata').with_suffix('.json').write_text(
    json.dumps(meta, indent=2) + chr(10), encoding='utf-8')
output = result.stdout.decode('utf-8', errors='replace')
print('phase=' + phase + '; exit_code=' + str(result.returncode))
print('changed_inputs=' + str([p for p in before if before[p] != meta['inputs_after'][p]]))
print(''.join(output.splitlines(keepends=True)[-6:]))
