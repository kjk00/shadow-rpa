"""Capture local pure-content evidence without changing business source."""
import ast
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
LABEL=sys.argv[1]
PREFIX=ROOT/('docs/test-reports/evidence/s3-persist-count-content-test-'+LABEL+'-2026-12-11')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sources():
    return sorted(p for p in (ROOT/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
def digests(paths): return {str(p.relative_to(ROOT)):sha(p) for p in paths}
core=[ROOT/'docs/adr/0033-persist-count-content-assessment.md',
      ROOT/'docs/test-plans/s3-persist-count-content-v1.md',
      ROOT/'tests/unit/test_persist_count_content.py']
source=sources()
tree=ast.parse(core[-1].read_text())
assert sys.version_info[:2]==(3,12),'Requires existing Python 3.12 environment'
assert importlib.util.find_spec('jsonschema') is not None,'Existing dependency unavailable'
absent=importlib.util.find_spec('shadow_rpa.execution.persist_count') is None
meta=dict(classification='local_bounded_pure_behavior_tdd_not_service_uat_or_production',
    label=LABEL,started_utc=datetime.now(timezone.utc).isoformat(),python=sys.version,
    module_absent_before=absent,inputs_before=digests(core+source),
    exact_src_files_before=[str(p.relative_to(ROOT)) for p in source],
    preflight=dict(ast_parse='passed',existing_dependency='available',
        test_methods=sum(isinstance(n,ast.FunctionDef) and n.name.startswith('test_') for n in ast.walk(tree))))
if LABEL=='red': assert absent,'Red requires missing module'
commands=[('target',[sys.executable,'-B','-m','unittest','discover','-s','tests/unit','-p','test_persist_count_content.py','-v'])]
if LABEL in ('green','final'):
    commands += [('unit',[sys.executable,'-B','-m','unittest','discover','-s','tests/unit','-q']),
                 ('spec',[sys.executable,'-B','-m','unittest','discover','-s','tests/spec','-q'])]
meta['commands']=[]
for label,command in commands:
    started=datetime.now(timezone.utc).isoformat()
    result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
    output=result.stdout+result.stderr
    path=Path(str(PREFIX)+'-'+label+'.txt'); path.write_text(output)
    meta['commands'].append(dict(label=label,command=command,started_utc=started,
        finished_utc=datetime.now(timezone.utc).isoformat(),exit_code=result.returncode,
        output_path=str(path.relative_to(ROOT)),output_sha256=sha(path)))
    print(label+': exit '+str(result.returncode)+'; '+output[-400:])
meta['exact_src_files_after']=[str(p.relative_to(ROOT)) for p in sources()]
meta['inputs_after']=digests(core+sources())
meta['inputs_unchanged']=meta['inputs_before']==meta['inputs_after']
meta['finished_utc']=datetime.now(timezone.utc).isoformat()
Path(str(PREFIX)+'.metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
assert meta['inputs_unchanged'],'Execution inputs changed'
if LABEL=='red':
    raw=Path(str(PREFIX)+'-target.txt').read_text()
    assert meta['commands'][0]['exit_code']==1
    assert 'FAILED (failures=38)' in raw and 'errors=' not in raw
    assert raw.count('AssertionError: unexpectedly None : REQ-DATA-002 missing ADR33 persist_count content API')==38
