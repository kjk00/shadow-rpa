"""Record unique reviewer execution output and pre/post identities."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import uuid

root = Path(__file__).resolve().parents[3]
out = root/'docs/test-reports/evidence'
test = 'tests/spec/test_rejected_batch_stop_spec.py'
protected = {}
for item in ast.parse((root/test).read_text()).body:
    if isinstance(item, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PROTECTED_INPUTS' for t in item.targets):
        protected = ast.literal_eval(item.value)
inputs = sorted(set(protected) | {test, 'docs/adr/0024-rejected-batch-stop-and-recovery.md', 'docs/test-fixtures/s3-rejected-batch-stop-v1.json', 'docs/test-plans/s3-rejected-batch-stop-v1.md', 'docs/test-reports/s3-rejected-batch-stop-2026-12-08.md', str(Path(__file__).relative_to(root)), 'docs/test-reports/evidence/s3-rejected-batch-stop-review-audit.py'})
def hashes():
    return {p: hashlib.sha256((root/p).read_bytes()).hexdigest() for p in inputs}
mode = sys.argv[1]
commands = {'target': ['.venv/bin/python', '-m', 'unittest', 'discover', '-s', 'tests/spec', '-p', 'test_rejected_batch_stop_spec.py', '-v'], 'audit': ['.venv/bin/python', 'docs/test-reports/evidence/s3-rejected-batch-stop-review-audit.py']}
command = commands[mode]
start = datetime.now(timezone.utc)
identity = start.strftime('%Y%m%dT%H%M%S%fZ') + '-' + uuid.uuid4().hex[:8]
base = out/('s3-rejected-batch-stop-review-' + identity + '-' + mode)
before = hashes()
result = subprocess.run(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
after = hashes()
end = datetime.now(timezone.utc)
raw_path = base.with_suffix('.raw.txt')
with raw_path.open('xb') as h:
    h.write(result.stdout)
metadata = {'classification': 'synthetic_static_review_only', 'command': command, 'cwd': str(root), 'started_utc': start.isoformat(), 'ended_utc': end.isoformat(), 'exit_code': result.returncode, 'inputs_before': before, 'inputs_after': after, 'inputs_unchanged': before == after, 'protected_input_count': len(protected), 'protected_inputs_match_expected': all(before[p] == digest for p, digest in protected.items()), 'raw_output': str(raw_path.relative_to(root)), 'raw_output_bytes': len(result.stdout), 'raw_output_sha256': hashlib.sha256(result.stdout).hexdigest(), 'business_tdd': 'not_run', 'real_database_concurrency_crash': 'not_run', 'production_acceptance': 'not_run'}
with base.with_suffix('.metadata.json').open('x') as h:
    json.dump(metadata, h, ensure_ascii=False, indent=2)
print(json.dumps({'metadata': str(base.with_suffix('.metadata.json').relative_to(root)), 'raw': str(raw_path.relative_to(root)), 'exit_code': result.returncode, 'inputs_unchanged': before == after, 'protected_input_count': len(protected), 'protected_inputs_match_expected': metadata['protected_inputs_match_expected']}, ensure_ascii=False))
print(result.stdout.decode()[-6000:])
raise SystemExit(result.returncode or int(before != after))
