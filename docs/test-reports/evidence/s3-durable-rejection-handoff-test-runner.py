from pathlib import Path
import datetime,hashlib,json,platform,subprocess,sys
ROOT=Path(__file__).resolve().parents[3]
# evidence/<file> is below docs/test-reports; root is fourth parent.
ROOT=Path(__file__).resolve().parents[3]
mode=sys.argv[1]
command=['.venv/bin/python','-m','unittest','discover','-s','tests/spec']
if mode.startswith('target'):command+=['-p','test_durable_rejection_handoff_spec.py']
command+=['-v']
manifest=ROOT/'docs/test-reports/evidence/s3-durable-rejection-handoff-test-protected-inputs-2026-12-09.json'
protected=json.loads(manifest.read_text())
paths=set(protected['sha256'])
paths|={str(p.relative_to(ROOT)) for p in (ROOT/'tests/spec').glob('*.py')}
paths|={str(p.relative_to(ROOT)) for p in (ROOT/'docs/test-fixtures').glob('*.json')}
paths|={str(p.relative_to(ROOT)) for p in (ROOT/'docs/adr').glob('*.md')}
paths|={'docs/test-plans/s3-durable-rejection-handoff-v1.md'}
def digest(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def identities():return {p:digest(p) for p in sorted(paths)}
start=datetime.datetime.now(datetime.timezone.utc)
prefix='s3-durable-rejection-handoff-test-'+mode+'-'+start.strftime('%Y%m%dT%H%M%S%fZ')
base=ROOT/'docs/test-reports/evidence'/prefix
before=identities()
assert all(before[p]==h for p,h in protected['sha256'].items())
run=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
end=datetime.datetime.now(datetime.timezone.utc)
raw=base.with_suffix('.txt');raw.write_bytes(run.stdout)
after=identities()
metadata=dict(classification='synthetic_static_only',command=command,started_at_utc=start.isoformat(),ended_at_utc=end.isoformat(),exit_code=run.returncode,python=sys.version,platform=platform.platform(),inputs_before_sha256=before,inputs_after_sha256=after,inputs_stable=before==after,protected_manifest=str(manifest.relative_to(ROOT)),protected_manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),protected_inputs_match=all(after[p]==h for p,h in protected['sha256'].items()),raw_output=str(raw.relative_to(ROOT)),raw_output_sha256=hashlib.sha256(run.stdout).hexdigest())
base.with_suffix('.metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
print(raw.relative_to(ROOT));print(run.stdout.decode());print('inputs_stable=',before==after,'protected_inputs_match=',metadata['protected_inputs_match'])
sys.exit(run.returncode)
