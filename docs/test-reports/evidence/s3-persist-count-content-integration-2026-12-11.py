"""Final integration checks and independent evidence readback for S3.16."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
PREFIX = E / 's3-persist-count-content-integration-final-2026-12-11'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
paths = [ROOT / name for name in ('README.md','CONTRIBUTING.md','pyproject.toml','poetry.lock',
    'Dockerfile','compose.yaml','.dockerignore','tools/check_m0.py')]
paths += [p for folder in ('src','tests') for p in (ROOT/folder).rglob('*')
    if p.is_file() and '__pycache__' not in p.parts]
paths += list((ROOT/'docs').rglob('*.md'))
paths += [p for p in E.glob('s3-persist-count-content-*')
    if p.is_file() and not p.name.startswith(PREFIX.name)]
digest = lambda: {str(p.relative_to(ROOT)): sha(p) for p in sorted(set(paths))}
meta = dict(classification='integration_not_full_ac_or_production_acceptance',
    started_utc=datetime.now(timezone.utc).isoformat(), inputs_before=digest(), commands=[],
    earlier_preparation_failure='Initial integration M0 exit0 (176 OK/1 warning/0 failures) retained in integration-2026-12-11-m0.txt; wrapper then raised FileNotFoundError because poetry was absent from PATH. Existing /Users/jj/.local/bin/poetry independently checked exit0; final collector uses that absolute path. Not behavior Red.')
for label,command in (('m0',[sys.executable,'-B','tools/check_m0.py']),
                       ('poetry',['/Users/jj/.local/bin/poetry','check','--lock']),
                       ('diff',['git','diff','--check'])):
    started=datetime.now(timezone.utc).isoformat()
    result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
    output=Path(str(PREFIX)+'-'+label+'.txt')
    assert not output.exists(), output
    output.write_text(result.stdout+result.stderr)
    meta['commands'].append(dict(label=label,command=command,started_utc=started,
        finished_utc=datetime.now(timezone.utc).isoformat(),exit_code=result.returncode,
        output_path=str(output.relative_to(ROOT)),output_sha256=sha(output)))
    print(label,result.returncode,(result.stdout+result.stderr)[-300:])
checks=[]
for name in ('s3-persist-count-content-test-red-2026-12-11.metadata.json',
             's3-persist-count-content-cont-test-initial-2026-12-11.metadata.json'):
    m=json.loads((E/name).read_text())
    assert m['inputs_unchanged']
    for c in m['commands']:
        assert sha(ROOT/c['output_path']) == c['output_sha256']
        checks.append(c['output_path'])
    if 'initial' in name:
        for path,value in m['inputs_after'].items():
            if path.startswith('src/') or path=='tests/unit/test_persist_count_content.py':
                assert sha(ROOT/path)==value,path
m=json.loads((E/'s3-persist-count-content-cont-test-final-2026-12-11.metadata.json').read_text())
assert m['exit_code']==0 and m['inputs_unchanged'] and m['inventory_verified']
assert sha(ROOT/m['output_path'])==m['output_sha256']
checks.append(m['output_path'])
for path,value in m['inputs_after'].items():
    assert sha(ROOT/path)==value,path
m=json.loads((E/'s3-persist-count-content-cont-review-probe-2026-12-11.metadata.json').read_text())
assert m['exit_code']==0
assert sha(E/'s3-persist-count-content-cont-review-probe-2026-12-11.py')==m['runner_sha256']
assert sha(E/'s3-persist-count-content-cont-review-probe-2026-12-11.raw.txt')==m['raw_sha256']
checks.append('review independent probe raw')
meta['verified_raw_outputs']=checks
meta['inputs_after']=digest()
meta['inputs_unchanged']=meta['inputs_before']==meta['inputs_after']
meta['finished_utc']=datetime.now(timezone.utc).isoformat()
destination=Path(str(PREFIX)+'.metadata.json')
assert not destination.exists()
destination.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
assert meta['inputs_unchanged']
assert all(c['exit_code']==0 for c in meta['commands'])
