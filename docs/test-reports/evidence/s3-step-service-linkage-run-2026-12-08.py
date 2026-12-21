"""Preserve each M0 static run under a unique filename."""
import ast
import datetime
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
TEST=ROOT/'tests/spec/test_step_service_linkage_spec.py'
protected=ast.literal_eval(TEST.read_text().split('PROTECTED_INPUTS=',1)[1].split(chr(10)+chr(10)+'if __name__',1)[0])
paths=list(protected)+['docs/adr/0023-step-service-state-linkage.md','docs/test-fixtures/s3-step-service-linkage-v1.json','docs/test-plans/s3-step-service-linkage-v1.md','tests/spec/test_step_service_linkage_spec.py']
def hashes():return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
phase=sys.argv[1];cmd=['.venv/bin/python','-m','unittest','discover','-s','tests/spec']
if phase.startswith('target'):cmd+=['-p','test_step_service_linkage_spec.py']
cmd+=['-v'];start=datetime.datetime.now(datetime.timezone.utc);stem=ROOT/'docs/test-reports/evidence'/('s3-step-service-linkage-'+phase+'-'+start.strftime('%Y%m%dT%H%M%S%fZ'));before=hashes();r=subprocess.run(cmd,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);after=hashes();end=datetime.datetime.now(datetime.timezone.utc);out=Path(str(stem)+'.txt');out.write_text(r.stdout)
metadata=dict(scope='M0 static only; no business Red/Green or service readiness claim',phase=phase,command=cmd,started_at=start.isoformat(),ended_at=end.isoformat(),exit_code=r.returncode,python=platform.python_version(),platform=platform.platform(),inputs_before=before,inputs_after=after,inputs_unchanged=before==after,output_path=str(out.relative_to(ROOT)),output_sha256=hashlib.sha256(out.read_bytes()).hexdigest());Path(str(stem)+'-metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+chr(10));print(r.stdout[-7000:]);print('EVIDENCE',stem.relative_to(ROOT));sys.exit(r.returncode)
