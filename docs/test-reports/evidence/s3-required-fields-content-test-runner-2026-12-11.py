"""Capture independent ADR34 TDD evidence, preserving every prior run."""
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
PREFIX=ROOT/('docs/test-reports/evidence/s3-required-fields-content-test-'+LABEL+'-2026-12-11')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def source_files(): return sorted(p for p in (ROOT/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
def inputs():
    core=[ROOT/p for p in ('docs/adr/0034-required-fields-content-assessment.md','docs/test-plans/s3-required-fields-content-v1.md','docs/traceability.csv','tools/check_m0.py')]
    return sorted(set(core+source_files()+list((ROOT/'tests/unit').glob('*.py'))+list((ROOT/'tests/spec').glob('*.py'))))
def hashes(): return {str(p.relative_to(ROOT)):sha(p) for p in inputs()}
assert sys.version_info[:2]==(3,12)
assert importlib.util.find_spec('jsonschema') is not None
ready=json.loads((ROOT/'docs/test-reports/evidence/s3-required-fields-content-ready-2026-12-11.json').read_text())
module=ROOT/'src/shadow_rpa/execution/required_fields.py'
test=ROOT/'tests/unit/test_required_fields_content.py'
tree=ast.parse(test.read_text())
assert sha(ROOT/'docs/adr/0034-required-fields-content-assessment.md')=='fda168ced820b0ee519981d3a5f3100dd6b2bd2d7b3d9e4fc29de126f8c58d76'
assert sha(ROOT/'docs/test-plans/s3-required-fields-content-v1.md')=='5c46c786b7cf697d96e15954a370b37e6dbf6ceb139440aa4a5a65b0dfe4a0c7'
assert sha(test)=='ac6093619a29f52a13cdcb66be0a0d0ad7a09bb04a11376373c03af299190fe6'
count=sum(isinstance(n,ast.FunctionDef) and n.name.startswith('test_') for n in ast.walk(tree))
assert count==37
if LABEL=='red': assert not module.exists()
metadata=Path(str(PREFIX)+'.metadata.json'); assert not metadata.exists()
meta=dict(classification='local_given_content_TDD_not_service_or_production',label=LABEL,started_utc=datetime.now(timezone.utc).isoformat(),python=sys.version,module_absent_before=not module.exists(),test_methods=count,preflight='AST/native environment/frozen identities checked',ready_sha256=sha(ROOT/'docs/test-reports/evidence/s3-required-fields-content-ready-2026-12-11.json'),inputs_before=hashes(),exact_src_files_before=[str(p.relative_to(ROOT)) for p in source_files()],commands=[])
commands=[('target',[sys.executable,'-B','-m','unittest','discover','-s','tests/unit','-p','test_required_fields_content.py','-v'])]
if LABEL in ('green','final'):
    commands += [('unit',[sys.executable,'-B','-m','unittest','discover','-s','tests/unit','-q']),('spec',[sys.executable,'-B','-m','unittest','discover','-s','tests/spec','-q'])]
for label,command in commands:
    started=datetime.now(timezone.utc).isoformat(); result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
    path=Path(str(PREFIX)+'-'+label+'.txt')
    with path.open('x') as stream: stream.write(result.stdout+result.stderr)
    meta['commands'].append(dict(label=label,command=command,started_utc=started,finished_utc=datetime.now(timezone.utc).isoformat(),exit_code=result.returncode,output_path=str(path.relative_to(ROOT)),output_sha256=sha(path)))
    print(label+': exit '+str(result.returncode)+'; '+path.read_text()[-350:])
meta.update(inputs_after=hashes(),exact_src_files_after=[str(p.relative_to(ROOT)) for p in source_files()],finished_utc=datetime.now(timezone.utc).isoformat())
meta['inputs_unchanged']=meta['inputs_before']==meta['inputs_after']
with metadata.open('x') as stream: json.dump(meta,stream,ensure_ascii=False,indent=2); stream.write(chr(10))
assert meta['inputs_unchanged']
if LABEL=='red':
    raw=Path(str(PREFIX)+'-target.txt').read_text()
    assert meta['commands'][0]['exit_code']==1
    assert 'FAILED (failures=37)' in raw and 'errors=' not in raw
    assert raw.count('AssertionError: unexpectedly None : REQ-DATA-002 missing ADR34 required_fields content API')==37
