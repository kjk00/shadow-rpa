"""Record immutable inputs and actual independent test process evidence."""
from __future__ import annotations
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / 'docs/test-reports/evidence'
INPUTS = (
    'docs/adr/0041-shared-synthetic-row-core.md',
    'docs/test-plans/s3-synthetic-row-shared-v1.md',
    'tests/unit/test_synthetic_row_shared.py',
    'tests/unit/test_synthetic_row.py',
    'src/shadow_rpa/execution/synthetic_row.py',
    'src/shadow_rpa/execution/__init__.py',
    'src/shadow_rpa/__init__.py',
    'pyproject.toml', 'poetry.lock',
)

def identity():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in INPUTS}

def now():
    return datetime.now(timezone.utc).isoformat()

def main():
    phase = sys.argv[1]
    allowed = {
        'red': ['discover', '-s', 'tests/unit', '-p', 'test_synthetic_row_shared.py', '-v'],
        'green-target': ['discover', '-s', 'tests/unit', '-p', 'test_synthetic_row_shared.py', '-v'],
        'green-public': ['discover', '-s', 'tests/unit', '-p', 'test_synthetic_row.py', '-v'],
        'green-unit': ['discover', '-s', 'tests/unit', '-v'],
        'green-spec': ['discover', '-s', 'tests/spec', '-v'],
    }
    suffix = sys.argv[2] if len(sys.argv) == 3 else '01'
    if phase not in allowed or not suffix.isalnum():
        raise SystemExit('INVALID_EVIDENCE_PHASE')
    base = EVIDENCE / ('s3-synthetic-row-shared-testing-' + phase + '-' + suffix + '-2026-12-12')
    if base.with_suffix('.txt').exists() or base.with_suffix('.json').exists():
        raise SystemExit('EVIDENCE_ALREADY_EXISTS')
    # Parse first so a malformed test/harness is never described as missing behavior Red.
    tree = ast.parse((ROOT / 'tests/unit/test_synthetic_row_shared.py').read_text())
    named = [node.name for cls in tree.body if isinstance(cls, ast.ClassDef)
             for node in cls.body if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')]
    command = [str(ROOT / '.venv/bin/python'), '-B', '-m', 'unittest'] + allowed[phase]
    before = identity()
    started = now()
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=60)
    finished = now()
    after = identity()
    raw = result.stdout + result.stderr
    with base.with_suffix('.txt').open('x', encoding='utf-8') as stream:
        stream.write(raw)
    metadata = dict(phase=phase, started_utc=started, finished_utc=finished,
                    command=command, exit_code=result.returncode,
                    named_test_count=len(named), named_tests=named,
                    before=before, after=after, input_stable=before == after,
                    raw_sha256=hashlib.sha256(raw.encode()).hexdigest(),
                    runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with base.with_suffix('.json').open('x', encoding='utf-8') as stream:
        json.dump(metadata, stream, indent=2, ensure_ascii=True); stream.write('\n')
    print(json.dumps(dict(phase=phase, exit_code=result.returncode, input_stable=before == after,
                         named_test_count=len(named), raw_file=base.with_suffix('.txt').name,
                         raw_sha256=metadata['raw_sha256']), ensure_ascii=True))
    print(raw[-900:])

if __name__ == '__main__':
    main()
