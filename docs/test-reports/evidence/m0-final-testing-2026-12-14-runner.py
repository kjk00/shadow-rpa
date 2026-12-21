from __future__ import annotations

import csv
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import shlex
import subprocess
import sys
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[3]
PREFIX = "docs/test-reports/evidence/m0-final-testing-2026-12-14-"
BASELINE_SHA256 = "de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c"
EXIT_REPORT = b"docs/test-reports/m0-technical-exit-2026-12-13.md"
TARGETS = {
    (b"REQ-WF-001", b"AC-WF-001-00", b"T-WF-001-00", b"M0", b"tests/spec/test_traceability_contract.py"),
    (b"REQ-EXEC-001", b"AC-EXEC-001-00", b"T-EXEC-001-00", b"M0", b"tests/spec/test_state_spec_consistency.py"),
    (b"REQ-OPS-001", b"AC-OPS-001-00", b"T-OPS-001-00", b"M0", b"tests/spec/test_proposed_operating_targets.py"),
}


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def snapshot() -> dict[str, str]:
    paths = [ROOT / name for name in ("AGENTS.md", "README.md", "pyproject.toml", "poetry.lock")]
    for directory in ("docs", "src", "tests", "tools"):
        for current, directories, filenames in os.walk(ROOT / directory, topdown=True):
            directories[:] = sorted(name for name in directories if name not in {".git", ".legacy", ".venv", "__pycache__"})
            for filename in sorted(filenames):
                path = Path(current) / filename
                relative = path.relative_to(ROOT)
                if path.suffix not in {".py", ".md", ".json", ".csv"} or path.is_symlink():
                    continue
                if "evidence" in relative.parts and "protected" not in filename and "manifest" not in filename and relative.as_posix() != PREFIX + "runner.py":
                    continue
                paths.append(path)
    return {path.relative_to(ROOT).as_posix(): digest(path.read_bytes()) for path in sorted(set(paths)) if path.is_file()}


def independent_trace_check() -> dict[str, object]:
    baseline = (ROOT / "docs/test-fixtures/m0-traceability-pre-migration.csv").read_bytes()
    current = (ROOT / "docs/traceability.csv").read_bytes()
    baseline_lines = baseline.splitlines(keepends=True)
    current_lines = current.splitlines(keepends=True)
    assert digest(baseline) == BASELINE_SHA256, "immutable baseline SHA mismatch"
    assert len(baseline_lines) == len(current_lines) == 43, "expected header and 42 data rows"
    assert baseline_lines[0] == current_lines[0], "header bytes changed"
    reversed_lines = [current_lines[0]]
    unchanged = 0
    changes = []
    found = set()
    for line_index, (original, actual) in enumerate(zip(baseline_lines[1:], current_lines[1:]), 1):
        ending = b"\r\n" if original.endswith(b"\r\n") else b"\n" if original.endswith(b"\n") else b""
        original_body = original[:-len(ending)] if ending else original
        cells = original_body.split(b",")
        assert len(cells) == 9, f"baseline row {line_index}: column count"
        key = tuple(cells[index] for index in (0, 1, 2, 4, 6))
        if key in TARGETS:
            assert key not in found, "duplicate target key"
            found.add(key)
            assert cells[7:] == [b"planned", b"not_run"], "baseline target state"
            expected = b",".join(cells[:7] + [b"passed", EXIT_REPORT]) + ending
            assert actual == expected, f"target row {line_index}: unexpected byte mutation"
            actual_body = actual[:-len(ending)] if ending else actual
            actual_cells = actual_body.split(b",")
            reversed_lines.append(b",".join(actual_cells[:7] + [b"planned", b"not_run"]) + ending)
            changes.append({"data_row": line_index, "requirement_id": cells[0].decode(), "changed_columns": ["status", "evidence"]})
        else:
            assert actual == original, f"business row {line_index}: byte mutation"
            assert cells[7:] == [b"planned", b"not_run"], "business acceptance upgraded"
            reversed_lines.append(actual)
            unchanged += 1
    assert found == TARGETS and unchanged == 39, "target or unchanged row count"
    restored = b"".join(reversed_lines)
    assert restored == baseline, "reverse migration differs from baseline bytes"
    assert digest(restored) == BASELINE_SHA256, "reverse baseline SHA mismatch"
    assert (ROOT / EXIT_REPORT.decode()).is_file(), "bound exit report missing"
    rows = list(csv.DictReader(io.StringIO(current.decode("utf-8"))))
    missing = [row["planned_test_path"] for row in rows if not (ROOT / row["planned_test_path"]).is_file()]
    return {
        "checked_at_utc": utc(),
        "baseline_sha256": digest(baseline),
        "current_trace_sha256": digest(current),
        "reverse_sha256": digest(restored),
        "reverse_bytes_equal_baseline": restored == baseline,
        "unchanged_business_rows": unchanged,
        "changed_cells": 6,
        "changed_rows": changes,
        "missing_planned_test_paths": missing,
        "exit_report_sha256": digest((ROOT / EXIT_REPORT.decode()).read_bytes()),
        "method": "Independent exact byte comparison; does not import production migration helper or test expectations. Report existence is not a final signature.",
    }


def main() -> int:
    phase = sys.argv[1] if len(sys.argv) == 2 else "initial"
    if not re.fullmatch(r"[a-z0-9-]+", phase):
        raise ValueError("invalid evidence phase")
    result_path = ROOT / (PREFIX + phase + "-results.json")
    if result_path.exists():
        raise FileExistsError(result_path)
    started = utc()
    before = snapshot()
    commands = [
        ("migration", [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-p", "test_m0_trace_migration.py", "-q"]),
        ("wf", [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-p", "test_traceability_contract.py", "-q"]),
        ("exec", [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-p", "test_state_spec_consistency.py", "-q"]),
        ("ops", [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-p", "test_proposed_operating_targets.py", "-q"]),
        ("spec", [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/spec", "-q"]),
        ("unit", [".venv/bin/python", "-B", "-m", "unittest", "discover", "-s", "tests/unit", "-q"]),
        ("m0", [".venv/bin/python", "-B", "tools/check_m0.py"]),
        ("whitespace", ["git", "diff", "--check"]),
        ("head", ["git", "rev-parse", "HEAD"]),
        ("worktree", ["git", "status", "--short", "--untracked-files=normal"]),
    ]
    results = []
    for name, arguments in commands:
        output_path = ROOT / (PREFIX + phase + "-" + name + ".txt")
        command_started = utc()
        with output_path.open("xb") as output:
            try:
                completed = subprocess.run(arguments, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, timeout=120, check=False)
                exit_code = completed.returncode
                error = None
            except (subprocess.TimeoutExpired, OSError) as exception:
                error = repr(exception)
                output.write(("\nRUNNER ERROR: " + error + "\n").encode())
                exit_code = None
        command_finished = utc()
        raw = output_path.read_bytes()
        text = raw.decode("utf-8", errors="replace")
        tests = re.search(r"Ran (\d+) tests? in ([\d.]+)s", text)
        summary = re.search(r"SUMMARY ok=(\d+) warnings=(\d+) failures=(\d+)", text)
        result = {
            "name": name,
            "command": shlex.join(arguments),
            "cwd": str(ROOT),
            "started_at_utc": command_started,
            "finished_at_utc": command_finished,
            "exit_code": exit_code,
            "runner_error": error,
            "test_count": int(tests.group(1)) if tests else None,
            "unittest_ok_line": bool(re.search(r"^OK$", text, re.M)),
            "m0_counts": dict(zip(("ok", "warnings", "failures"), map(int, summary.groups()))) if summary else None,
            "warning_lines": [line for line in text.splitlines() if line.startswith("WARN ")],
            "output_path": output_path.relative_to(ROOT).as_posix(),
            "output_sha256": digest(raw),
        }
        results.append(result)
        print(json.dumps({key: result[key] for key in ("name", "exit_code", "test_count", "m0_counts")}), flush=True)
    try:
        trace = {"exit_code": 0, "result": independent_trace_check()}
    except Exception as exception:
        trace = {"exit_code": 1, "error": repr(exception), "checked_at_utc": utc()}
    after = snapshot()
    changed = [path for path in sorted(before.keys() | after.keys()) if before.get(path) != after.get(path)]
    payload = {
        "evidence_id": "m0-final-testing-2026-12-14-" + phase,
        "runner_command": shlex.join([".venv/bin/python", "-B", PREFIX + "runner.py", phase]),
        "started_at_utc": started,
        "finished_at_utc": utc(),
        "environment": {"python": sys.version, "executable": sys.executable, "platform": platform.platform(), "dependencies_installed": False},
        "scope": "Existing behavior regression and independent trace byte verification; no new business TDD or UAT claim.",
        "commands": results,
        "independent_trace": trace,
        "inputs_before": before,
        "inputs_after": after,
        "changed_inputs": changed,
        "snapshot_scope": "All .py/.md/.json/.csv under src/tests/tools/docs; evidence limited to existing protected/manifest filenames and this runner; plus AGENTS.md/README.md/pyproject.toml/poetry.lock. Symlinks and .git/.legacy/.venv/__pycache__ excluded. This is not an atomic filesystem snapshot.",
        "not_executed": ["real Chromium/network isolation", "HTTP/MySQL/Redis integration", "real content source validation", "merchant UAT", "capacity/soak/disaster recovery", "release installation", "production acceptance", "final document recheck after integration"],
        "evidence_boundary": "Results JSON and final verification report are produced after the commands; not included in their M0 scan. Concurrent document edits require later review. git diff --check does not check untracked file content.",
    }
    with result_path.open("x", encoding="utf-8") as output:
        json.dump(payload, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps({"results": str(result_path.relative_to(ROOT)), "trace_exit_code": trace["exit_code"], "changed_inputs": changed}), flush=True)
    return 0 if all(result["exit_code"] == 0 for result in results) and trace["exit_code"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
