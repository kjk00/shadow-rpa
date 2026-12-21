"""Capture synthetic contract checks after explicit primary-agent freeze only."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
LABEL=sys.argv[1]
FREEZE=Path(sys.argv[2])
assert FREEZE.is_file(), 'primary-agent frozen identities are required'
freeze=json.loads(FREEZE.read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
# This argument file is a run identity, never a source/reading trust root.
assert freeze['classification']=='M0_synthetic_contract_freeze_not_business_API_ready'
for p,digest in freeze['sha256'].items(): assert sha(ROOT/p)==digest,p
assert sys.version_info[:2]==(3,12)
ast.parse((ROOT/'tests/spec/test_content_read_boundary_spec.py').read_text())
def paths():
    out=[ROOT/p for p in ('docs/traceability.csv','pyproject.toml','poetry.lock','tools/check_m0.py','docs/contracts/openapi.json','docs/contracts/agent-protocol.md','docs/contracts/workflow.schema.json')]
    out.extend(ROOT/p for p in freeze['sha256'])
    out.extend(p for p in (ROOT/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    out.extend((ROOT/'tests/unit').glob('*.py'));out.extend((ROOT/'tests/spec').glob('*.py'))
    return sorted(set(out))
def hashes(): return {str(p.relative_to(ROOT)):sha(p) for p in paths()}
prefix=ROOT/('docs/test-reports/evidence/s3-content-read-boundary-test-'+LABEL+'-2026-12-11')
metadata=Path(str(prefix)+'.metadata.json'); assert not metadata.exists()
meta=dict(classification='synthetic_only_not_business_TDD_or_service_acceptance',started_utc=datetime.now(timezone.utc).isoformat(),python=sys.version,freeze_path=str(FREEZE),freeze_sha256=sha(FREEZE),inputs_before=hashes(),commands=[])
for name,cmd in [('target',[sys.executable,'-B','-m','unittest','discover','-s','tests/spec','-p','test_content_read_boundary_spec.py','-v']),('spec',[sys.executable,'-B','-m','unittest','discover','-s','tests/spec','-q'])]:
    started=datetime.now(timezone.utc).isoformat()
    result=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True)
    raw=Path(str(prefix)+'-'+name+'.txt')
    with raw.open('x') as f: f.write(result.stdout+result.stderr)
    meta['commands'].append(dict(name=name,command=cmd,started_utc=started,finished_utc=datetime.now(timezone.utc).isoformat(),exit_code=result.returncode,output_path=str(raw.relative_to(ROOT)),output_sha256=sha(raw)))
    print(name,'exit',result.returncode,(result.stdout+result.stderr)[-500:])
meta.update(inputs_after=hashes(),finished_utc=datetime.now(timezone.utc).isoformat())
meta['inputs_unchanged']=meta['inputs_before']==meta['inputs_after']
with metadata.open('x') as f: json.dump(meta,f,ensure_ascii=False,indent=2);f.write(chr(10))
assert meta['inputs_unchanged'], 'inputs changed during run'
# Exit zero says evidence captured; each command outcome is separately recorded.
