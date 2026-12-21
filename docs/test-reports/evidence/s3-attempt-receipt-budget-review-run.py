"""Run a review check with raw output and stable-input metadata."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[3]
kind, suffix = sys.argv[1:3]
commands = {
    'audit': ['.venv/bin/python', 'docs/test-reports/evidence/s3-attempt-receipt-budget-review-independent-audit.py'],
    'target': ['.venv/bin/python', '-m', 'unittest', 'discover', '-s', 'tests/spec', '-p', 'test_attempt_receipt_budget_spec.py'],
}
manifest_path = root / 'docs/test-reports/evidence/s3-attempt-receipt-budget-test-protected-inputs-2026-12-09.json'
manifest = json.loads(manifest_path.read_text())
paths = [
    'docs/adr/0026-attempt-receipt-budget.md',
    'docs/test-fixtures/s3-attempt-receipt-budget-v1.json',
    'docs/test-plans/s3-attempt-receipt-budget-v1.md',
    'tests/spec/test_attempt_receipt_budget_spec.py',
    'docs/test-reports/evidence/s3-attempt-receipt-budget-review-independent-audit.py',
    'docs/test-reports/evidence/s3-attempt-receipt-budget-test-protected-inputs-2026-12-09.json',
    *manifest['sha256'],
]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def inputs():
    return {p: sha(root / p) for p in sorted(set(paths))}
before = inputs()
start = datetime.now(timezone.utc).isoformat()
proc = subprocess.run(commands[kind], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
end = datetime.now(timezone.utc).isoformat()
after = inputs()
prefix = f's3-attempt-receipt-budget-review-{kind}{suffix}'
output = root / 'docs/test-reports/evidence' / f'{prefix}.txt'
output.write_bytes(proc.stdout)
bad = {p: {'expected': expected, 'actual': sha(root / p)} for p, expected in manifest['sha256'].items() if sha(root / p) != expected}
sources = sorted(str(p.relative_to(root)) for p in (root / 'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
meta = {
    'classification': 'independent_review_static_only_not_business_TDD_or_runtime_acceptance',
    'command': commands[kind], 'start_utc': start, 'end_utc': end, 'exit_code': proc.returncode,
    'inputs_before': before, 'inputs_after': after, 'inputs_unchanged': before == after,
    'output_path': str(output.relative_to(root)), 'output_sha256': sha(output),
    'protected_count': len(manifest['sha256']), 'protected_mismatches': bad,
    'exact_src_files': sources, 'exact_src_set_matches': sources == manifest['exact_src_files'],
}
(output.parent / f'{prefix}-metadata.txt').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + chr(10))
print(proc.stdout.decode(errors='replace'))
print(json.dumps({k: v for k, v in meta.items() if k not in ('inputs_before', 'inputs_after', 'exact_src_files')}, ensure_ascii=False))
sys.exit(proc.returncode or int(before != after or bool(bad) or sources != manifest['exact_src_files']))
