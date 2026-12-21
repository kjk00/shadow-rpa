"""Capture independent static review runs and immutable input identities."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'docs/test-reports/evidence'
MANIFEST = 'docs/test-reports/evidence/s3-durable-rejection-handoff-test-protected-inputs-2026-12-09.json'
protected = json.loads((ROOT / MANIFEST).read_text())
inputs = sorted(set(protected['sha256']) | {
    MANIFEST,
    'docs/adr/0025-durable-rejection-handoff.md',
    'docs/test-fixtures/s3-durable-rejection-handoff-v1.json',
    'docs/test-plans/s3-durable-rejection-handoff-v1.md',
    'tests/spec/test_durable_rejection_handoff_spec.py',
    'docs/test-reports/evidence/s3-durable-rejection-handoff-review-audit.py',
    str(Path(__file__).relative_to(ROOT)),
})

def hashes():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in inputs}

mode = sys.argv[1]
commands = {
    'target': ['.venv/bin/python', '-m', 'unittest', 'discover', '-s', 'tests/spec', '-p', 'test_durable_rejection_handoff_spec.py', '-v'],
    'audit': ['.venv/bin/python', 'docs/test-reports/evidence/s3-durable-rejection-handoff-review-audit.py'],
}
command = commands[mode]
start = datetime.now(timezone.utc)
base = OUT / ('s3-durable-rejection-handoff-review-' + start.strftime('%Y%m%dT%H%M%S%fZ') + '-' + uuid.uuid4().hex[:8] + '-' + mode)
before = hashes()
result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
after = hashes()
end = datetime.now(timezone.utc)
raw = base.with_suffix('.raw.txt')
with raw.open('xb') as handle:
    handle.write(result.stdout)
actual_src = sorted(str(p.relative_to(ROOT)) for p in (ROOT / 'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
metadata = {
    'classification': 'independent_synthetic_static_review_only',
    'command': command, 'cwd': str(ROOT),
    'started_utc': start.isoformat(), 'ended_utc': end.isoformat(),
    'exit_code': result.returncode, 'inputs_before': before, 'inputs_after': after,
    'inputs_unchanged': before == after,
    'protected_input_count': len(protected['sha256']),
    'protected_inputs_match_expected': all(before[p] == digest for p, digest in protected['sha256'].items()),
    'exact_src_files_match': actual_src == sorted(protected['exact_src_files']),
    'actual_src_files': actual_src,
    'raw_output': str(raw.relative_to(ROOT)), 'raw_output_bytes': len(result.stdout),
    'raw_output_sha256': hashlib.sha256(result.stdout).hexdigest(),
    'business_tdd': 'not_run', 'real_database_concurrency_crash': 'not_run',
    'production_acceptance': 'not_run',
}
with base.with_suffix('.metadata.json').open('x') as handle:
    json.dump(metadata, handle, ensure_ascii=False, indent=2)
print(json.dumps({'metadata': str(base.with_suffix('.metadata.json').relative_to(ROOT)), 'raw': str(raw.relative_to(ROOT)), 'exit_code': result.returncode, 'inputs_unchanged': before == after, 'protected_inputs_match_expected': metadata['protected_inputs_match_expected'], 'exact_src_files_match': metadata['exact_src_files_match']}, ensure_ascii=False))
print(result.stdout.decode()[-8000:])
raise SystemExit(result.returncode or int(before != after) or int(not metadata['protected_inputs_match_expected']) or int(not metadata['exact_src_files_match']))
