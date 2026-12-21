"""Capture finite local baseline checks; no business code or infrastructure writes."""
from __future__ import annotations

import hashlib
import json
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/test-reports/evidence"
RUN_ID = sys.argv[1] if len(sys.argv) > 1 else ""
if RUN_ID not in {"", "final-01"}:
    raise SystemExit("unsupported finite capture ID")
SUFFIX = "-" + RUN_ID if RUN_ID else ""
INPUTS = [
    "docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md",
    "docs/test-plans/m0-baseline-acceptance-v1.md",
    "docs/02-quality-attributes.md", "docs/07-test-and-acceptance.md",
    "docs/traceability.csv", "tools/check_m0.py",
    "docs/00-project-charter.md", "docs/01-requirements.md",
    "docs/03-architecture.md", "docs/04-domain-and-data.md",
    "docs/05-workflow-spec.md", "docs/08-delivery-roadmap.md",
    "docs/09-operations.md", "docs/adr/0008-execution-state-transition-core.md",
    "tests/spec/test_traceability_contract.py",
    "tests/spec/test_state_spec_consistency.py",
    "tests/spec/test_proposed_operating_targets.py",
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identities() -> dict[str, str]:
    paths = {ROOT / item for item in INPUTS}
    for directory in ("src", "tests", "docs/contracts"):
        paths.update(path for path in (ROOT / directory).rglob("*") if path.is_file() and "__pycache__" not in path.parts)
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(paths)}


before = identities()
commands = [("target-wf", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-p", "test_traceability_contract.py", "-v"]),
            ("target-exec", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-p", "test_state_spec_consistency.py", "-v"]),
            ("target-ops", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-p", "test_proposed_operating_targets.py", "-v"]),
            ("unit", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/unit"]),
            ("spec", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/spec"]),
            ("m0", [sys.executable, "-B", "tools/check_m0.py"])]
results = []
for name, command in commands:
    started = datetime.now(timezone.utc).isoformat()
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    ended = datetime.now(timezone.utc).isoformat()
    raw = OUT / f"m0-baseline-acceptance-{name}{SUFFIX}-2026-12-13.txt"
    with raw.open("x", encoding="utf-8") as handle:
        handle.write(completed.stdout + completed.stderr)
    results.append({"name": name, "command": shlex.join(command), "started_utc": started, "ended_utc": ended, "exit_code": completed.returncode, "raw_path": raw.relative_to(ROOT).as_posix(), "raw_sha256": digest(raw)})
    print(name, completed.returncode, (completed.stdout + completed.stderr).splitlines()[-4:])
after = identities()
metadata = OUT / f"m0-baseline-acceptance-results{SUFFIX}-2026-12-13.json"
with metadata.open("x", encoding="utf-8") as handle:
    json.dump({"runner_sha256": digest(Path(__file__)), "inputs_before": before, "inputs_after": after, "inputs_stable": before == after, "results": results}, handle, ensure_ascii=False, indent=2)
    handle.write("\n")
print("inputs_stable", before == after, "metadata", metadata.relative_to(ROOT))
raise SystemExit(0 if before == after and all(item["exit_code"] == 0 for item in results) else 1)
