from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
PREFIX = "docs/test-reports/evidence/m0-final-testing-2026-12-14-"


def main() -> int:
    initial_path = ROOT / (PREFIX + "initial-results.json")
    initial = json.loads(initial_path.read_text(encoding="utf-8"))
    helper_path = ROOT / (PREFIX + "runner.py")
    assert hashlib.sha256(helper_path.read_bytes()).hexdigest() == initial["inputs_after"][helper_path.relative_to(ROOT).as_posix()], "initial collector changed"
    spec = importlib.util.spec_from_file_location("initial_collector", helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    result_path = ROOT / (PREFIX + "final-results.json")
    if result_path.exists():
        raise FileExistsError(result_path)
    started = helper.utc()
    before = helper.snapshot()
    fixed = {"AGENTS.md", "pyproject.toml", "poetry.lock", "docs/traceability.csv", "docs/test-fixtures/m0-traceability-pre-migration.csv"}

    def protected(path: str) -> bool:
        return path.startswith(("src/", "tests/", "tools/", "docs/contracts/")) or path in fixed or ("/evidence/" in path and ("protected" in Path(path).name or "manifest" in Path(path).name))

    def differences(left: dict[str, str], right: dict[str, str]) -> list[dict[str, object]]:
        return [{"path": path, "before_sha256": left.get(path), "after_sha256": right.get(path)} for path in sorted(left.keys() | right.keys()) if left.get(path) != right.get(path)]

    baseline = initial["inputs_after"]
    cross_phase = differences(baseline, before)
    protected_before = {path: identity for path, identity in baseline.items() if protected(path)}
    protected_now = {path: identity for path, identity in before.items() if protected(path)}
    protection_changes = differences(protected_before, protected_now)
    commands = []
    for label, pattern in (("migration", "test_m0_trace_migration.py"), ("wf", "test_traceability_contract.py"), ("exec", "test_state_spec_consistency.py"), ("ops", "test_proposed_operating_targets.py")):
        commands.append((label, [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-p", pattern, "-q"]))
    commands.extend([
        ("spec", [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-q"]),
        ("m0", [".venv/bin/python", "-B", "tools/check_m0.py"]),
        ("whitespace", ["git", "diff", "--check"]),
    ])
    results = []
    for label, arguments in commands:
        output_path = ROOT / (PREFIX + "final-" + label + ".txt")
        command_started = helper.utc()
        with output_path.open("xb") as output:
            try:
                completed = subprocess.run(arguments, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, timeout=120, check=False)
                exit_code, error = completed.returncode, None
            except (subprocess.TimeoutExpired, OSError) as exception:
                exit_code, error = None, repr(exception)
                output.write(("\nRUNNER ERROR: " + error + "\n").encode())
        finished = helper.utc()
        raw = output_path.read_bytes()
        text = raw.decode("utf-8", errors="replace")
        count = re.search(r"Ran (\d+) tests? in", text)
        summary = re.search(r"SUMMARY ok=(\d+) warnings=(\d+) failures=(\d+)", text)
        result = {
            "command": shlex.join(arguments), "name": label,
            "started_at_utc": command_started, "finished_at_utc": finished,
            "exit_code": exit_code, "runner_error": error,
            "test_count": int(count.group(1)) if count else None,
            "unittest_ok_line": bool(re.search(r"^OK$", text, re.M)),
            "m0_counts": dict(zip(("ok", "warnings", "failures"), map(int, summary.groups()))) if summary else None,
            "warning_lines": [line for line in text.splitlines() if line.startswith("WARN ")],
            "output_path": output_path.relative_to(ROOT).as_posix(), "output_sha256": helper.digest(raw),
        }
        results.append(result)
        print(json.dumps({key: result[key] for key in ("name", "exit_code", "test_count", "m0_counts")}), flush=True)
    try:
        trace = {"exit_code": 0, "result": helper.independent_trace_check()}
    except Exception as exception:
        trace = {"exit_code": 1, "error": repr(exception), "checked_at_utc": helper.utc()}
    after = helper.snapshot()
    protected_after = {path: identity for path, identity in after.items() if protected(path)}
    protected_final_changes = differences(protected_before, protected_after)
    during = differences(before, after)
    payload = {
        "evidence_id": "m0-final-testing-2026-12-14-final",
        "runner_command": ".venv/bin/python -B " + PREFIX + "final-runner.py",
        "runner_sha256": helper.digest(Path(__file__).read_bytes()),
        "initial_metadata_sha256": helper.digest(initial_path.read_bytes()),
        "started_at_utc": started, "finished_at_utc": helper.utc(),
        "cwd": str(ROOT), "python": sys.version, "executable": sys.executable,
        "commands": results, "independent_trace": trace,
        "inputs_before": before, "inputs_after": after,
        "initial_to_final_changes": cross_phase, "changed_during_final": during,
        "protected_initial": protected_before, "protected_final_before": protected_now, "protected_final_after": protected_after,
        "protected_changes_before": protection_changes, "protected_changes_after": protected_final_changes,
        "protection_scope": "All captured src/tests/tools files, docs/contracts including examples and Agent protocol, AGENTS.md, pyproject.toml, poetry.lock, trace, fixed migration fixture and all 29 captured protected/manifest evidence files. File additions/removals within captured suffixes are compared; snapshot suffix/exclusion limits remain those of initial evidence.",
        "unit_rerun": False,
        "unit_reason": "Initial 974/974 result retained; final work is document verification, protected code/tests/contracts/lock/trace identities compared explicitly. Changes would block this conclusion.",
        "boundary": "This results JSON and subsequent report append are not included in this M0 scan. Primary agent will run closing static checks after final signature wording. Input snapshots are not atomic and do not prove absence of transient changes.",
        "not_executed": initial["not_executed"][:-1] + ["closing static scan after final signature by primary agent"],
    }
    with result_path.open("x", encoding="utf-8") as output:
        json.dump(payload, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps({"protected_count": len(protected_before), "protected_changes_before": protection_changes, "protected_changes_after": protected_final_changes, "changed_during_final": during, "initial_to_final_paths": [item["path"] for item in cross_phase], "trace_exit_code": trace["exit_code"]}, ensure_ascii=False), flush=True)
    return 0 if all(result["exit_code"] == 0 for result in results) and trace["exit_code"] == 0 and not protection_changes and not protected_final_changes and not during else 1


if __name__ == "__main__":
    raise SystemExit(main())
