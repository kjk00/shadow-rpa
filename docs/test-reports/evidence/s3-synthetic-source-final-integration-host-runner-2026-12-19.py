#!/usr/bin/env python3
"""Run and record the S3.25 synthetic-source final integration host gates."""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "docs" / "test-reports" / "evidence"
PREFIX = "s3-synthetic-source-final-integration-2026-12-19"
BASELINE = EVIDENCE / "s3-synthetic-source-final-integration-baseline-2026-12-19.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    input_files = list(baseline["baseline_sha256"].keys())
    before = {name: sha256(ROOT / name) for name in input_files}

    runs = [
        (
            "targets",
            [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/unit",
             "-p", "test_synthetic_source_*.py", "-v"],
            f"{PREFIX}-targets.txt",
        ),
        (
            "full_unit",
            [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/unit"],
            f"{PREFIX}-unit.txt",
        ),
        (
            "full_spec",
            [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/spec"],
            f"{PREFIX}-spec.txt",
        ),
        (
            "m0",
            [".venv/bin/python", "-B", "tools/check_m0.py"],
            f"{PREFIX}-m0.txt",
        ),
        (
            "diff_check",
            ["git", "diff", "--check"],
            f"{PREFIX}-diff.txt",
        ),
    ]

    started = utc_now()
    results = []
    for label, command, raw_name in runs:
        run_started = utc_now()
        proc = subprocess.run(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
        )
        run_finished = utc_now()
        raw_path = EVIDENCE / raw_name
        raw_path.write_text(proc.stdout, encoding="utf-8")
        results.append({
            "label": label,
            "command": command,
            "started_utc": run_started,
            "finished_utc": run_finished,
            "exit_code": proc.returncode,
            "raw_file": f"docs/test-reports/evidence/{raw_name}",
            "raw_sha256": sha256(raw_path),
        })
        print(f"{label}: exit={proc.returncode} raw={raw_name}")
    finished = utc_now()

    after = {name: sha256(ROOT / name) for name in input_files}
    metadata = {
        "started_utc": started,
        "finished_utc": finished,
        "kind": "final_integration_host_gates",
        "node": baseline["node"],
        "scope": baseline["scope"],
        "boundary": baseline["boundary"],
        "baseline_file": "docs/test-reports/evidence/s3-synthetic-source-final-integration-baseline-2026-12-19.json",
        "baseline_sha256": sha256(BASELINE),
        "runs": results,
        "before": before,
        "after": after,
        "input_stable": before == after,
    }
    metadata_path = EVIDENCE / f"{PREFIX}-host-gates.metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"metadata: {metadata_path.name} sha256={sha256(metadata_path)}")
    print(f"input_stable: {metadata['input_stable']}")
    return 0 if all(item["exit_code"] == 0 for item in results) and metadata["input_stable"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
