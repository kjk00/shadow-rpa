from pathlib import Path
import hashlib,json,subprocess,sys
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[3]
label=sys.argv[1]
command=[".venv/bin/python","-m","unittest","discover","-s","tests/spec"]
if label.startswith("target"):command += ["-p","test_attempt_receipt_budget_spec.py"]
command += ["-v"]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest_path=root/"docs/test-reports/evidence/s3-attempt-receipt-budget-test-protected-inputs-2026-12-09.json"
m=json.loads(manifest_path.read_text())
paths=set(m["sha256"])
paths.update(str(p.relative_to(root)) for p in (root/"tests/spec").glob("*.py"))
paths.update(("docs/adr/0026-attempt-receipt-budget.md","docs/test-fixtures/s3-attempt-receipt-budget-v1.json","docs/test-plans/s3-attempt-receipt-budget-v1.md"))
def inputs():return {p:sha(root/p) for p in sorted(paths)}
before=inputs();start=datetime.now(timezone.utc)
proc=subprocess.run(command,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
end=datetime.now(timezone.utc);after=inputs()
output=root/"docs/test-reports/evidence"/f"s3-attempt-receipt-budget-test-{label}-{start.strftime('%Y%m%dT%H%M%S%fZ')}.txt"
output.write_bytes(proc.stdout)
bad={p: {"expected":h,"actual":sha(root/p)} for p,h in m["sha256"].items() if sha(root/p)!=h}
src=sorted(str(p.relative_to(root)) for p in (root/"src").rglob("*") if p.is_file() and "__pycache__" not in p.parts)
meta={"classification":"synthetic_static_only_not_business_tdd","command":command,"start_utc":start.isoformat(),"end_utc":end.isoformat(),"exit_code":proc.returncode,"output_path":str(output.relative_to(root)),"output_sha256":sha(output),"inputs_before":before,"inputs_after":after,"inputs_unchanged":before==after,"protected_manifest_sha256":sha(manifest_path),"protected_count":len(m["sha256"]),"protected_mismatches":bad,"exact_src_files":src,"exact_src_set_matches":src==m["exact_src_files"]}
output.with_suffix(".metadata.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+chr(10))
print(json.dumps({k:meta[k] for k in ("output_path","start_utc","end_utc","exit_code","inputs_unchanged","protected_count","protected_mismatches","exact_src_set_matches")},ensure_ascii=False))
print(proc.stdout.decode(errors="replace"))
sys.exit(proc.returncode or int(before!=after or bool(bad) or src!=m["exact_src_files"]))
