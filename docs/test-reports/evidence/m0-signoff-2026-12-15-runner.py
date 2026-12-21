#!/usr/bin/env python3
"""M0 final sign-off closing checks (2026-12-15).

Runs the documented closing checks after the sign-off documents are finalized,
captures UTC windows, exit codes, output digests, input identities and an
independent exact-byte trace check. It does not modify code, tests, contracts,
dependencies or traceability; it only writes the evidence prefix below.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import platform
import re
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PREFIX = "docs/test-reports/evidence/m0-signoff-2026-12-15-"
RESULT = ROOT / (PREFIX + "results.json")
BASELINE_SHA256 = "de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c"
EXIT_REPORT = b"docs/test-reports/m0-technical-exit-2026-12-13.md"
TARGETS = {
    (b"REQ-WF-001", b"AC-WF-001-00", b"T-WF-001-00", b"M0", b"tests/spec/test_traceability_contract.py"),
    (b"REQ-EXEC-001", b"AC-EXEC-001-00", b"T-EXEC-001-00", b"M0", b"tests/spec/test_state_spec_consistency.py"),
    (b"REQ-OPS-001", b"AC-OPS-001-00", b"T-OPS-001-00", b"M0", b"tests/spec/test_proposed_operating_targets.py"),
}
FIXED = {
    "AGENTS.md",
    "pyproject.toml",
    "poetry.lock",
    "docs/traceability.csv",
    "docs/test-fixtures/m0-traceability-pre-migration.csv",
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
    return {
        path.relative_to(ROOT).as_posix(): digest(path.read_bytes())
        for path in sorted(set(paths))
        if path.is_file()
    }


def protected(path: str) -> bool:
    return path.startswith(("src/", "tests/", "tools/", "docs/contracts/")) or path in FIXED


def differences(left: dict[str, str], right: dict[str, str]) -> list[dict[str, object]]:
    return [
        {"path": path, "before_sha256": left.get(path), "after_sha256": right.get(path)}
        for path in sorted(left.keys() | right.keys())
        if left.get(path) != right.get(path)
    ]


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
        "method": "Independent exact byte comparison; does not import production migration helper or test expectations.",
    }


def main() -> int:
    if RESULT.exists():
        raise FileExistsError(RESULT)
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
        output_path = ROOT / (PREFIX + name + ".txt")
        command_started = utc()
        with output_path.open("xb") as output:
            try:
                completed = subprocess.run(arguments, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, timeout=180, check=False)
                exit_code: int | None = completed.returncode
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
        links = re.search(r"OK\s+markdown relative links checked \((\d+)\)", text)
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
            "links_checked": int(links.group(1)) if links else None,
            "warning_lines": [line for line in text.splitlines() if line.startswith("WARN ")],
            "output_path": output_path.relative_to(ROOT).as_posix(),
            "output_sha256": digest(raw),
        }
        results.append(result)
        print(json.dumps({key: result[key] for key in ("name", "exit_code", "test_count", "m0_counts", "links_checked")}), flush=True)
    try:
        trace = {"exit_code": 0, "result": independent_trace_check()}
    except AssertionError as exception:
        trace = {"exit_code": 1, "error": repr(exception)}
    after = snapshot()
    fixed_paths = [
        "AGENTS.md", "pyproject.toml", "poetry.lock", "docs/traceability.csv",
        "docs/test-fixtures/m0-traceability-pre-migration.csv", "tools/check_m0.py",
        "tools/m0_trace_migration.py", "tests/spec/test_m0_trace_migration.py",
    ]
    metadata = {
        "phase": "m0-signoff-2026-12-15",
        "runner": Path(__file__).resolve().relative_to(ROOT).as_posix(),
        "runner_sha256": digest(Path(__file__).resolve().read_bytes()),
        "started_at_utc": started,
        "finished_at_utc": utc(),
        "python": sys.version,
        "platform": platform.platform(),
        "cwd": str(ROOT),
        "results": results,
        "independent_trace": trace,
        "inputs_before": before,
        "inputs_after": after,
        "changed_inputs": differences(before, after),
        "protected_before": {path: value for path, value in before.items() if protected(path)},
        "protected_after": {path: value for path, value in after.items() if protected(path)},
        "protected_changes": differences(
            {path: value for path, value in before.items() if protected(path)},
            {path: value for path, value in after.items() if protected(path)},
        ),
        "key_identities": {path: after.get(path) for path in fixed_paths},
        "docs_changed_in_this_round": [
            "README.md",
            "docs/07-test-and-acceptance.md",
            "docs/08-delivery-roadmap.md",
            "docs/m0-review.md",
            "docs/project-status-and-estimates-2026-12-13.md",
            "docs/adr/0044-m0-trace-migration-and-technical-exit.md",
            "docs/test-reports/m0-technical-exit-2026-12-13.md",
        ],
        "scope_note": "Closing verification for the 2026-12-15 main-agent M0 technical sign-off. Docs/evidence only; no business behavior, dependency or trace changes.",
    }
    RESULT.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "result": RESULT.relative_to(ROOT).as_posix(),
        "result_sha256": digest(RESULT.read_bytes()),
        "changed_inputs": len(metadata["changed_inputs"]),
        "protected_changes": len(metadata["protected_changes"]),
        "trace_exit": trace["exit_code"],
    }))
    return 0 if all(item["exit_code"] == 0 for item in results) and trace["exit_code"] == 0 and not metadata["changed_inputs"] and not metadata["protected_changes"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
