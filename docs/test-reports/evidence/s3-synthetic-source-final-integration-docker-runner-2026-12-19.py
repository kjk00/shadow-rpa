#!/usr/bin/env python3
"""Run and record the S3.25 synthetic-source final integration Docker gates."""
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


def run_step(command: list[str]) -> dict:
    started = utc_now()
    proc = subprocess.run(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
    )
    return {
        "command": command,
        "started_utc": started,
        "finished_utc": utc_now(),
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
    }


def main() -> int:
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    input_files = list(baseline["baseline_sha256"].keys())
    before = {name: sha256(ROOT / name) for name in input_files}

    steps = [
        run_step(["docker", "compose", "build", "--no-cache", "checks"]),
        run_step(["docker", "compose", "run", "--rm", "checks"]),
    ]
    inspect = run_step(
        ["docker", "inspect", "--format", "{{.Id}}|{{.Created}}", "shadow-rpa-checks:latest"]
    )
    image_id, image_created = (inspect["stdout"].strip().split("|", 1) + [""])[:2]

    raw_text = "\n".join(
        f"=== {step['command'][-1]} ===\n{step['stdout']}" for step in steps
    )
    raw_path = EVIDENCE / f"{PREFIX}-docker.txt"
    raw_path.write_text(raw_text, encoding="utf-8")

    after = {name: sha256(ROOT / name) for name in input_files}
    metadata = {
        "started_utc": steps[0]["started_utc"],
        "finished_utc": steps[-1]["finished_utc"],
        "kind": "final_integration_docker_checks",
        "node": baseline["node"],
        "command": "docker compose build --no-cache checks && docker compose run --rm checks",
        "steps": [
            {key: value for key, value in step.items() if key != "stdout"} for step in steps
        ],
        "exit_code": 0 if all(step["exit_code"] == 0 for step in steps) else 1,
        "image": {
            "repository": "shadow-rpa-checks:latest",
            "id": image_id[:12],
            "full_id": image_id,
            "created_at": image_created,
        },
        "evidence": {
            "path": f"docs/test-reports/evidence/{PREFIX}-docker.txt",
            "sha256": sha256(raw_path),
        },
        "before": before,
        "after": after,
        "input_stable": before == after,
        "boundary": baseline["boundary"],
        "note": "Image rebuilt with --no-cache; container ran unit/spec/M0 with v18 manifests in context.",
    }
    metadata_path = EVIDENCE / f"{PREFIX}-docker.metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"docker exit={metadata['exit_code']} image={image_id[:12]}")
    print(f"metadata: {metadata_path.name} sha256={sha256(metadata_path)}")
    print(f"input_stable: {metadata['input_stable']}")
    return metadata["exit_code"] or (0 if metadata["input_stable"] else 1)


if __name__ == "__main__":
    raise SystemExit(main())
