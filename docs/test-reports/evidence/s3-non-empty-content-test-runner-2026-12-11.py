"""Capture ADR-0032 local behavior evidence without installing or changing src."""
from datetime import datetime, timezone
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
LABEL = sys.argv[1]
PREFIX = ROOT / ('docs/test-reports/evidence/s3-non-empty-content-test-' + LABEL + '-2026-12-11')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
core = [ROOT/'docs/adr/0032-non-empty-content-assessment.md',
        ROOT/'docs/test-plans/s3-non-empty-content-v1.md',
        ROOT/'tests/unit/test_non_empty_content.py']
source = sorted(p for p in (ROOT/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
inputs = {str(p.relative_to(ROOT)): sha(p) for p in core+source}
module_absent = importlib.util.find_spec('shadow_rpa.execution.non_empty') is None
ast.parse(core[-1].read_text())
meta = {'classification': 'local_pure_behavior_tdd_not_service_or_uat',
        'label': LABEL, 'started_utc': datetime.now(timezone.utc).isoformat(),
        'python': sys.version, 'module_absent_before': module_absent,
        'inputs_before': inputs, 'exact_src_files': [str(p.relative_to(ROOT)) for p in source],
        'preflight': {'ast_parse': 'passed', 'json_parse': json.loads('{"ok":true}')['ok']}}
if LABEL == 'red':
    assert module_absent, 'Red requires absent target implementation'
commands = [('target', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests/unit',
                         '-p', 'test_non_empty_content.py', '-v'])]
if LABEL == 'green':
    commands += [('unit', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests/unit', '-q']),
                 ('spec', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests/spec', '-q'])]
meta['commands'] = []
for label, command in commands:
    started = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    output = result.stdout + result.stderr
    path = Path(str(PREFIX) + '-' + label + '.txt')
    path.write_text(output)
    meta['commands'].append({'label': label, 'command': command, 'started_utc': started,
        'finished_utc': datetime.now(timezone.utc).isoformat(), 'exit_code': result.returncode,
        'output_path': str(path.relative_to(ROOT)), 'output_sha256': sha(path)})
    print(label + ': exit ' + str(result.returncode) + '; ' + output[-300:])
meta['inputs_after'] = {str(p.relative_to(ROOT)): sha(p) for p in core+source}
meta['inputs_unchanged'] = meta['inputs_before'] == meta['inputs_after']
meta['finished_utc'] = datetime.now(timezone.utc).isoformat()
Path(str(PREFIX) + '.metadata.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + chr(10))
assert meta['inputs_unchanged'], 'Execution inputs changed'
if LABEL == 'red':
    assert meta['commands'][0]['exit_code'] == 1
else:
    assert all(item['exit_code'] == 0 for item in meta['commands'])
