"""Capture M0 safety-incident static checks; never a business Red/Green claim."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'docs/test-reports/evidence'
PREFIX = 's3-safety-incident-'
phase, command = sys.argv[1], sys.argv[2:]
protected = ['docs/contracts/openapi.json', 'docs/contracts/workflow.schema.json',
             'src/shadow_rpa/workflow/workflow.schema.json', 'docs/traceability.csv']
protected += sorted(str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*.py'))
inputs = protected + ['pyproject.toml', 'poetry.lock',
    'docs/adr/0021-safety-incident-admission-and-recovery.md',
    'docs/test-fixtures/s3-safety-incident-v1.json',
    'docs/test-plans/s3-safety-incident-v1.md',
    'tests/spec/test_safety_incident_spec.py']

def hashes(paths):
    return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
            for p in paths if (ROOT/p).exists()}

if phase == 'baseline-unit':
    (BASE/(PREFIX+'protected-inputs-2026-12-08.json')).write_text(
        json.dumps(hashes(protected), indent=2)+'\n', encoding='utf-8')
before=hashes(inputs)
started=datetime.now(timezone.utc).isoformat()
result=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
ended=datetime.now(timezone.utc).isoformat()
output=result.stdout.decode('utf-8',errors='replace')
log=BASE/(PREFIX+phase+'-2026-12-08.txt')
log.write_bytes(result.stdout)
summary_path=BASE/(PREFIX+'checks-2026-12-08.json')
summary=(json.loads(summary_path.read_text()) if summary_path.exists() else
         {'scope':'M0 static specification; not business Red/Green','runs':[]})
count=re.search(r'Ran ([0-9]+) tests?',output)
after=hashes(inputs)
summary['runs'].append(dict(phase=phase,command=command,started_at=started,ended_at=ended,
    exit_code=result.returncode,python=platform.python_version(),executable=sys.executable,
    platform=platform.platform(),inputs_before=before,inputs_after=after,
    unittest_methods=int(count[1]) if count else None,
    failure_headers=re.findall(r'^FAIL: (.+)$',output,re.MULTILINE),
    output_path=str(log.relative_to(ROOT)),output_sha256=hashlib.sha256(result.stdout).hexdigest()))
summary_path.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('phase='+phase+'; exit_code='+str(result.returncode))
print('changed_inputs='+str([p for p in before if before[p]!=after.get(p)]))
print(''.join(output.splitlines(keepends=True)[-8:]))
sys.exit(result.returncode)
