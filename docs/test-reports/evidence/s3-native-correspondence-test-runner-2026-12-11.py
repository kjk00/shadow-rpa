"""Capture frozen ADR36 behavior evidence, without overwriting prior runs."""
import ast
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
LABEL=sys.argv[1]
PREFIX=ROOT/('docs/test-reports/evidence/s3-native-correspondence-test-'+LABEL+'-2026-12-11')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ADR='docs/adr/0036-native-content-correspondence.md'
PLAN='docs/test-plans/s3-native-correspondence-v1.md'
TEST='tests/unit/test_native_correspondence.py'
EXPECTED={ADR:'64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5',PLAN:'7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048',TEST:'9ecaa4d48e24d6ef9b44f4159a877e175f7dab2d38c278d91b62af0950ce84a6'}
READY=ROOT/'docs/test-reports/evidence/s3-native-correspondence-ready-2026-12-11.json'
MODULE=ROOT/'src/shadow_rpa/execution/native_correspondence.py'
assert sys.version_info[:2]==(3,12)
assert importlib.util.find_spec('jsonschema') is not None
assert READY.is_file()
for p,h in EXPECTED.items():assert sha(ROOT/p)==h,p
methods=sum(isinstance(n,ast.FunctionDef) and n.name.startswith('test_') for n in ast.walk(ast.parse((ROOT/TEST).read_text())))
assert methods==28
if LABEL=='red':assert not MODULE.exists()
def source_files():return sorted(p for p in (ROOT/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
def paths():
 out=source_files()+list((ROOT/'tests/spec').glob('*.py'))+list((ROOT/'tests/unit').glob('*.py'))
 out.extend(ROOT/p for p in (ADR,PLAN,'docs/traceability.csv','tools/check_m0.py','pyproject.toml','poetry.lock','docs/contracts/openapi.json','docs/contracts/agent-protocol.md','docs/contracts/workflow.schema.json'))
 return sorted(set(out))
def hashes():return {str(p.relative_to(ROOT)):sha(p) for p in paths()}
metadata=Path(str(PREFIX)+'.metadata.json');assert not metadata.exists()
meta=dict(classification='given_native_value_correspondence_TDD_not_service_acceptance',label=LABEL,started_utc=datetime.now(timezone.utc).isoformat(),python=sys.version,ready_sha256=sha(READY),module_absent_before=not MODULE.exists(),test_methods=methods,inputs_before=hashes(),exact_src_files_before=[str(p.relative_to(ROOT)) for p in source_files()],commands=[])
commands=[('target',[sys.executable,'-B','-m','unittest','discover','-s','tests/unit','-p','test_native_correspondence.py','-v'])]
if LABEL in ('green','final'):
 commands.extend([('unit',[sys.executable,'-B','-m','unittest','discover','-s','tests/unit','-q']),('spec',[sys.executable,'-B','-m','unittest','discover','-s','tests/spec','-q'])])
for name,command in commands:
 started=datetime.now(timezone.utc).isoformat();result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
 path=Path(str(PREFIX)+'-'+name+'.txt')
 with path.open('x') as f:f.write(result.stdout+result.stderr)
 meta['commands'].append(dict(name=name,command=command,started_utc=started,finished_utc=datetime.now(timezone.utc).isoformat(),exit_code=result.returncode,output_path=str(path.relative_to(ROOT)),output_sha256=sha(path)))
 print(name, 'exit', result.returncode,(result.stdout+result.stderr)[-450:])
meta.update(inputs_after=hashes(),exact_src_files_after=[str(p.relative_to(ROOT)) for p in source_files()],finished_utc=datetime.now(timezone.utc).isoformat())
meta['inputs_unchanged']=meta['inputs_before']==meta['inputs_after']
with metadata.open('x') as f:json.dump(meta,f,ensure_ascii=False,indent=2);f.write(chr(10))
assert meta['inputs_unchanged']
if LABEL=='red':
 raw=Path(str(PREFIX)+'-target.txt').read_text()
 assert meta['commands'][0]['exit_code']==1
 assert 'FAILED (failures=28)' in raw and 'errors=' not in raw
 assert raw.count('AssertionError: unexpectedly None : REQ-DATA-002 missing ADR36 native correspondence API')==28
