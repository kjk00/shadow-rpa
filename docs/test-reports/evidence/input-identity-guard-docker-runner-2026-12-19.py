#!/usr/bin/env python3
"""Docker checks evidence for ADR-0059 input-identity guard (no-cache rebuild)."""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "docs" / "test-reports" / "evidence"
PREFIX = "input-identity-guard"
GUARD = "tools/input_identity_guard.py"
TEST = "tests/spec/test_input_identity_guard_spec.py"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_step(command: list[str]) -> dict:
    started = utc_now()
    proc = subprocess.run(
        command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8",
    )
    return {
        "command": command,
        "started_utc": started,
        "finished_utc": utc_now(),
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
    }


def main() -> int:
    before = {GUARD: sha256(ROOT / GUARD), TEST: sha256(ROOT / TEST)}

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
    raw_path = EVIDENCE / f"{PREFIX}-docker-2026-12-19.txt"
    raw_path.write_text(raw_text, encoding="utf-8")

    after = {GUARD: sha256(ROOT / GUARD), TEST: sha256(ROOT / TEST)}
    metadata = {
        "started_utc": steps[0]["started_utc"],
        "finished_utc": steps[-1]["finished_utc"],
        "kind": "input_identity_guard_docker_checks",
        "node": "ADR-0059 input identity three-way guard",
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
            "path": f"docs/test-reports/evidence/{PREFIX}-docker-2026-12-19.txt",
            "sha256": sha256(raw_path),
        },
        "identity_before": before,
        "identity_after": after,
        "input_stable": before == after,
        "note": "Image rebuilt with --no-cache; !tools/ and !tests/ admit the new guard and spec test into the checks context.",
        "boundary": "Pure engineering guard; no product source, runner, frozen evidence, protected manifest, business AC/trace changed; no commit/publish/.legacy.",
    }
    metadata_path = EVIDENCE / f"{PREFIX}-docker-2026-12-19.metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"docker exit={metadata['exit_code']} image={image_id[:12]}")
    print(f"metadata: {metadata_path.name} sha256={sha256(metadata_path)}")
    print(f"input_stable: {metadata['input_stable']}")
    return metadata["exit_code"] or (0 if metadata["input_stable"] else 1)


if __name__ == "__main__":
    raise SystemExit(main())
