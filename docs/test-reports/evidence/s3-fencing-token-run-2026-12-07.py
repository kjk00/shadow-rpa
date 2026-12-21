"""Capture exact commands and frozen inputs for the ADR-0018 local checks."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
phase, command = sys.argv[1], sys.argv[2:]
paths = {p for folder in ["src", "tests"] for p in (ROOT / folder).rglob("*.py")}
paths.update((ROOT / "docs/test-fixtures").glob("*.json"))
paths.update(ROOT / p for p in [
    "docs/contracts/openapi.json", "docs/contracts/workflow.schema.json",
    "docs/test-plans/s3-fencing-token-v1.md", "docs/traceability.csv",
    "pyproject.toml", "poetry.lock",
])


def hashes():
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


before = hashes()
started = datetime.now(timezone.utc).isoformat()
result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
ended = datetime.now(timezone.utc).isoformat()
base = ROOT / ("docs/test-reports/evidence/s3-fencing-token-" + phase + "-2026-12-07")
log = base.with_suffix(".txt")
log.write_bytes(result.stdout)
output = result.stdout.decode("utf-8", errors="replace")
count = re.search(r"Ran ([0-9]+) tests?", output)
failures = re.search(r"failures=([0-9]+)", output)
errors = re.search(r"errors=([0-9]+)", output)
meta = dict(command=command, started_at=started, ended_at=ended, exit_code=result.returncode,
            platform=platform.platform(), runner_python=platform.python_version(),
            runner_executable=sys.executable, inputs_before=before, inputs_after=hashes(),
            unittest_methods=int(count[1]) if count else None,
            failures=int(failures[1]) if failures else 0, errors=int(errors[1]) if errors else 0,
            failure_headers=re.findall(r"^FAIL: (.+)$", output, re.MULTILINE),
            output_path=str(log.relative_to(ROOT)),
            output_sha256=hashlib.sha256(result.stdout).hexdigest())
base.with_name(base.name + "-metadata").with_suffix(".json").write_text(
    json.dumps(meta, indent=2) + "\n", encoding="utf-8")
print("phase=" + phase + "; exit_code=" + str(result.returncode))
print("changed_inputs=" + str([p for p in before if before[p] != meta["inputs_after"][p]]))
print("".join(output.splitlines(keepends=True)[-8:]))
