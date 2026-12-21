"""Run M0 static checks and preserve distinct output/metadata per invocation."""
from pathlib import Path
import ast
import datetime
import hashlib
import json
import platform
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
TEST=ROOT/'tests/spec/test_terminal_attempt_cleanup_spec.py'
protected=ast.literal_eval(TEST.read_text().split('PROTECTED_INPUTS = ',1)[1].split(chr(10)+chr(10)+'if __name__',1)[0])
paths=list(protected)+['docs/adr/0022-terminal-attempt-cleanup.md','docs/test-fixtures/s3-terminal-attempt-cleanup-v1.json','docs/test-plans/s3-terminal-attempt-cleanup-v1.md','tests/spec/test_terminal_attempt_cleanup_spec.py']
def hashes():return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
phase=sys.argv[1]
command=['.venv/bin/python','-m','unittest','discover','-s','tests/spec']
if phase.startswith('target'):command+=['-p','test_terminal_attempt_cleanup_spec.py']
command+=['-v']
start=datetime.datetime.now(datetime.timezone.utc)
identity=start.strftime('%Y%m%dT%H%M%S%fZ')
stem=ROOT/'docs/test-reports/evidence'/('s3-terminal-attempt-cleanup-'+phase+'-'+identity)
before=hashes();r=subprocess.run(command,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);after=hashes();end=datetime.datetime.now(datetime.timezone.utc)
output=Path(str(stem)+'.txt');output.write_text(r.stdout)
data=dict(scope='M0 static specification checks only; no business Red/Green',phase=phase,command=command,started_at=start.isoformat(),ended_at=end.isoformat(),exit_code=r.returncode,python=platform.python_version(),platform=platform.platform(),inputs_before=before,inputs_after=after,inputs_unchanged=before==after,output_path=str(output.relative_to(ROOT)),output_sha256=hashlib.sha256(output.read_bytes()).hexdigest())
Path(str(stem)+'-metadata.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+chr(10));print(r.stdout[-5000:]);print('EVIDENCE',str(stem.relative_to(ROOT)));sys.exit(r.returncode)
