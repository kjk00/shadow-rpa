from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
PREFIX = "docs/test-reports/evidence/m0-final-integration-2026-12-14-"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    phase = sys.argv[1]
    if not re.fullmatch(r"[a-z0-9-]+", phase):
        raise ValueError("invalid evidence phase")
    metadata_path = ROOT / (PREFIX + phase + ".json")
    if metadata_path.exists():
        raise FileExistsError(metadata_path)
    started = datetime.now(timezone.utc).isoformat()
    initial = json.loads((ROOT / "docs/test-reports/evidence/m0-final-testing-2026-12-14-initial-results.json").read_text())
    protected = {
        path: identity for path, identity in initial["inputs_after"].items()
        if path.startswith(("src/", "tests/", "tools/", "docs/contracts/", "docs/test-fixtures/"))
        or path in {"AGENTS.md", "pyproject.toml", "poetry.lock", "docs/traceability.csv"}
        or ("/evidence/" in path and ("protected" in path or "manifest" in path))
    }
    paths = [ROOT / path for path in protected]
    paths += [ROOT / "README.md", ROOT / "docs/m0-review.md", ROOT / "docs/project-status-and-estimates-2026-12-13.md"]
    paths += [ROOT / ("docs/" + name) for name in ("07-test-and-acceptance.md", "08-delivery-roadmap.md")]
    paths += [ROOT / ("docs/adr/" + name) for name in ("0043-m0-baseline-acceptance-and-m1-entry.md", "0044-m0-trace-migration-and-technical-exit.md")]
    paths += [ROOT / "docs/test-reports/m0-technical-exit-2026-12-13.md", ROOT / "docs/test-reports/m0-final-verification-2026-12-14.md", ROOT / "docs/reviews/m0-final-integration-2026-12-14.md", Path(__file__).resolve()]
    before = {path.relative_to(ROOT).as_posix(): digest(path) for path in paths}
    protected_changes = [path for path, identity in protected.items() if before[path] != identity]
    commands = []
    for name, arguments in (("static", [".venv/bin/python", "-B", "tools/check_m0.py"]), ("diff", ["git", "diff", "--check"])):
        command_started = datetime.now(timezone.utc).isoformat()
        result = subprocess.run(arguments, cwd=ROOT, capture_output=True)
        raw = result.stdout + result.stderr
        output_path = ROOT / (PREFIX + phase + "-" + name + ".txt")
        with output_path.open("xb") as output:
            output.write(raw)
        commands.append({"arguments": arguments, "started_at_utc": command_started, "finished_at_utc": datetime.now(timezone.utc).isoformat(), "exit_code": result.returncode, "output": output_path.relative_to(ROOT).as_posix(), "output_sha256": digest(output_path), "summary": raw.decode(errors="replace").splitlines()[-1:]})
    whitespace = []
    for path in paths:
        if path.suffix != ".md":
            continue
        for line_number, line in enumerate(path.read_text().splitlines(), 1):
            if line.rstrip(" \t") != line:
                whitespace.append({"path": path.relative_to(ROOT).as_posix(), "line": line_number})
    after = {path.relative_to(ROOT).as_posix(): digest(path) for path in paths}
    payload = {"started_at_utc": started, "finished_at_utc": datetime.now(timezone.utc).isoformat(), "commands": commands, "protected_count": len(protected), "protected_changes_from_initial": protected_changes, "inputs_before": before, "inputs_after": after, "stable_inputs": before == after, "markdown_trailing_whitespace": whitespace, "boundary": "Technical integration recheck only. Metadata is generated after scan; no UAT, production acceptance, new business TDD, or M1 Ready claim."}
    with metadata_path.open("x") as output:
        json.dump(payload, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps({"metadata": str(metadata_path.relative_to(ROOT)), "commands": commands, "protected_count": len(protected), "protected_changes": protected_changes, "stable_inputs": before == after, "whitespace": whitespace}, ensure_ascii=False))
    return 0 if all(command["exit_code"] == 0 for command in commands) and not protected_changes and before == after and not whitespace else 1


if __name__ == "__main__":
    raise SystemExit(main())
