"""Preserve S3.7 static runs and their exact input identities; never runtime evidence."""
import datetime
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'docs/test-reports/evidence/s3-rejected-batch-stop-protected-inputs-2026-12-08.json'
PROTECTED = json.loads(BASE.read_text())['sha256']
NEW = ['docs/adr/0024-rejected-batch-stop-and-recovery.md',
       'docs/test-fixtures/s3-rejected-batch-stop-v1.json',
       'docs/test-plans/s3-rejected-batch-stop-v1.md',
       'tests/spec/test_rejected_batch_stop_spec.py']
LINKED = ['README.md','docs/01-requirements.md','docs/03-architecture.md',
          'docs/04-domain-and-data.md','docs/05-workflow-spec.md','docs/06-security.md',
          'docs/07-test-and-acceptance.md','docs/08-delivery-roadmap.md',
          'docs/09-operations.md','docs/contracts/agent-protocol.md','docs/m0-review.md']

def hashes():
    paths = sorted(set(PROTECTED) | set(LINKED) | {str(p.relative_to(ROOT)) for parent, glob in (('tests/spec','*.py'),('docs/test-fixtures','*.json')) for p in (ROOT / parent).glob(glob)} | {p for p in NEW if (ROOT / p).exists()} | {str(Path(__file__).relative_to(ROOT))})
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}

phase = sys.argv[1]
if phase.startswith('target'):
    cmd = ['.venv/bin/python', '-m', 'unittest', 'discover', '-s', 'tests/spec', '-p', 'test_rejected_batch_stop_spec.py', '-v']
elif phase.startswith('full-spec'):
    cmd = ['.venv/bin/python', '-m', 'unittest', 'discover', '-s', 'tests/spec', '-v']
else:
    raise SystemExit('phase must start target or full-spec')
start = datetime.datetime.now(datetime.timezone.utc)
stem = ROOT / 'docs/test-reports/evidence' / ('s3-rejected-batch-stop-' + phase + '-' + start.strftime('%Y%m%dT%H%M%S%fZ'))
before = hashes()
r = subprocess.run(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
after = hashes()
end = datetime.datetime.now(datetime.timezone.utc)
out = Path(str(stem) + '.txt')
out.write_text(r.stdout)
metadata = dict(scope='M0 synthetic static only; no business Red/Green, runtime or service readiness claim', phase=phase, command=cmd, started_at_utc=start.isoformat(), ended_at_utc=end.isoformat(), exit_code=r.returncode, python=platform.python_version(), platform=platform.platform(), inputs_before=before, inputs_after=after, inputs_unchanged=before == after, protected_match_baseline=all(before[p] == h and after[p] == h for p, h in PROTECTED.items()), output_path=str(out.relative_to(ROOT)), output_sha256=hashlib.sha256(out.read_bytes()).hexdigest())
Path(str(stem) + '-metadata.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n')
print(r.stdout[-8000:])
print('EVIDENCE', stem.relative_to(ROOT))
sys.exit(r.returncode)
