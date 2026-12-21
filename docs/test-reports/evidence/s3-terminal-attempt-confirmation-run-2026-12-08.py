"""Capture S3.5b static-specification evidence without business-test claims."""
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
paths = [
    "docs/adr/0020-terminal-attempt-confirmation.md",
    "docs/test-fixtures/s3-terminal-attempt-confirmation-v1.json",
    "tests/spec/test_terminal_attempt_confirmation_spec.py",
    "docs/test-plans/s3-terminal-attempt-confirmation-v1.md",
    "docs/contracts/openapi.json", "docs/contracts/workflow.schema.json",
    "docs/traceability.csv", "pyproject.toml", "poetry.lock",
    "docs/01-requirements.md", "docs/03-architecture.md",
    "docs/04-domain-and-data.md", "docs/05-workflow-spec.md",
    "docs/07-test-and-acceptance.md", "docs/08-delivery-roadmap.md",
    "docs/m0-review.md", "docs/contracts/agent-protocol.md", "README.md",
]


def hashes():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
            for p in paths if (ROOT / p).exists()}


before = hashes()
started = datetime.now(timezone.utc).isoformat()
result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
ended = datetime.now(timezone.utc).isoformat()
output = result.stdout.decode("utf-8", errors="replace")
base = ROOT / "docs/test-reports/evidence"
log = base / ("s3-terminal-attempt-confirmation-" + phase + "-2026-12-08.txt")
log.write_bytes(result.stdout)
summary_path = base / "s3-terminal-attempt-confirmation-checks-2026-12-08.json"
summary = (json.loads(summary_path.read_text()) if summary_path.exists()
           else {"scope": "M0 static specification only; not business Red/Green", "runs": []})
count = re.search(r"Ran ([0-9]+) tests?", output)
after = hashes()
summary["runs"].append(dict(
    phase=phase, command=command, started_at=started, ended_at=ended,
    exit_code=result.returncode, python=platform.python_version(), executable=sys.executable,
    platform=platform.platform(), inputs_before=before, inputs_after=after,
    unittest_methods=int(count[1]) if count else None,
    failure_headers=re.findall(r"^FAIL: (.+)$", output, re.MULTILINE),
    output_path=str(log.relative_to(ROOT)), output_sha256=hashlib.sha256(result.stdout).hexdigest()))
summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("phase=" + phase + "; exit_code=" + str(result.returncode))
print("changed_inputs=" + str([p for p in before if before[p] != after.get(p)]))
print("".join(output.splitlines(keepends=True)[-8:]))
sys.exit(result.returncode)
