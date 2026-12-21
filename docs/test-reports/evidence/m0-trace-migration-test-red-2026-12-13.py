"""Retain a direct migration-gate failure before parent integration."""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
command = [
    ".venv/bin/python", "-B", "-m", "unittest", "discover",
    "-s", "tests/spec", "-p", "test_m0_trace_migration.py",
    "-k", "current_traceability", "-v",
]
started = datetime.now(timezone.utc).isoformat()
result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
ended = datetime.now(timezone.utc).isoformat()
raw = ROOT / "docs/test-reports/evidence/m0-trace-migration-test-red-2026-12-13.txt"
output = (result.stdout + result.stderr).encode("utf-8")
with raw.open("xb") as handle:
    handle.write(output)
metadata = {
    "command": " ".join(command),
    "started_utc": started,
    "ended_utc": ended,
    "exit_code": result.returncode,
    "raw_path": raw.relative_to(ROOT).as_posix(),
    "raw_sha256": hashlib.sha256(output).hexdigest(),
    "classification": "expected current trace still has the pre-migration M0 planned/not_run values",
}
meta = ROOT / "docs/test-reports/evidence/m0-trace-migration-test-red-2026-12-13.json"
with meta.open("x", encoding="utf-8") as handle:
    json.dump(metadata, handle, ensure_ascii=False, indent=2)
    handle.write("\n")
print(json.dumps(metadata, ensure_ascii=False))
raise SystemExit(0 if result.returncode == 1 else 1)
