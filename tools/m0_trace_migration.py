"""Narrow historical normalization for the authorized M0 trace migration."""
from __future__ import annotations

import hashlib
from pathlib import Path

_BASELINE_SHA256 = "de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c"
_EXIT_REPORT = b"docs/test-reports/m0-technical-exit-2026-12-13.md"
_MIGRATION_KEYS = {
    (b"REQ-WF-001", b"AC-WF-001-00", b"T-WF-001-00", b"M0", b"tests/spec/test_traceability_contract.py"),
    (b"REQ-EXEC-001", b"AC-EXEC-001-00", b"T-EXEC-001-00", b"M0", b"tests/spec/test_state_spec_consistency.py"),
    (b"REQ-OPS-001", b"AC-OPS-001-00", b"T-OPS-001-00", b"M0", b"tests/spec/test_proposed_operating_targets.py"),
}


def _authorized_documents() -> tuple[bytes, bytes]:
    baseline_path = Path(__file__).resolve().parents[1] / "docs/test-fixtures/m0-traceability-pre-migration.csv"
    baseline = baseline_path.read_bytes()
    if hashlib.sha256(baseline).hexdigest() != _BASELINE_SHA256:
        raise ValueError("the immutable M0 trace baseline identity is invalid")

    changed = 0
    migrated_lines: list[bytes] = []
    for line in baseline.splitlines(keepends=True):
        ending = b"\r\n" if line.endswith(b"\r\n") else b"\n" if line.endswith(b"\n") else b""
        body = line[:-len(ending)] if ending else line
        cells = body.split(b",")
        key = tuple(cells[index] for index in (0, 1, 2, 4, 6)) if len(cells) == 9 else None
        if key in _MIGRATION_KEYS:
            if cells[7:] != [b"planned", b"not_run"]:
                raise ValueError("the M0 baseline target row is not in its authorized original state")
            cells[7:] = [b"passed", _EXIT_REPORT]
            body = b",".join(cells)
            changed += 1
        migrated_lines.append(body + ending)
    if changed != len(_MIGRATION_KEYS):
        raise ValueError("the M0 baseline does not contain each authorized row exactly once")
    return baseline, b"".join(migrated_lines)


def normalize_traceability_bytes(data: bytes) -> bytes:
    """Return the pre-migration bytes for either exact authorized document.

    This exists only so historical guards can keep checking their original
    baseline. Any other input, including partial or broader edits, is rejected.
    """
    if not isinstance(data, bytes):
        raise ValueError("traceability input must be bytes")
    baseline, migrated = _authorized_documents()
    if data == baseline or data == migrated:
        return baseline
    raise ValueError("traceability bytes exceed the exact three-row M0 migration")


def protected_input_bytes(root: Path, relative_path: str) -> bytes:
    """Read an old protected input with only the authorized trace exception."""
    data = (root / relative_path).read_bytes()
    if relative_path == "docs/traceability.csv":
        return normalize_traceability_bytes(data)
    return data
