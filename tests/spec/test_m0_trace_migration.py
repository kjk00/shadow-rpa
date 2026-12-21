"""T-M0-TRACE-MIGRATION: exact reversible three-row byte migration only."""
from __future__ import annotations

import io
from tools.m0_trace_migration import normalize_traceability_bytes
import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASELINE_PATH = ROOT / "docs/test-fixtures/m0-traceability-pre-migration.csv"
CURRENT_PATH = ROOT / "docs/traceability.csv"
BASELINE_SHA256 = "de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c"
EXIT_REPORT = b"docs/test-reports/m0-technical-exit-2026-12-13.md"
EXIT_REPORT_PATH = ROOT / EXIT_REPORT.decode("ascii")
MIGRATION = {
    (b"REQ-WF-001", b"AC-WF-001-00", b"T-WF-001-00", b"M0", b"tests/spec/test_traceability_contract.py"),
    (b"REQ-EXEC-001", b"AC-EXEC-001-00", b"T-EXEC-001-00", b"M0", b"tests/spec/test_state_spec_consistency.py"),
    (b"REQ-OPS-001", b"AC-OPS-001-00", b"T-OPS-001-00", b"M0", b"tests/spec/test_proposed_operating_targets.py"),
}


def baseline_bytes() -> bytes:
    return BASELINE_PATH.read_bytes()


def expected_migration(source: bytes) -> bytes:
    """Construct the sole allowed result without calling the migration helper."""
    lines = source.splitlines(keepends=True)
    changed = 0
    output: list[bytes] = []
    for line in lines:
        newline = b"\r\n" if line.endswith(b"\r\n") else b"\n" if line.endswith(b"\n") else b""
        body = line[:-len(newline)] if newline else line
        cells = body.split(b",")
        key = tuple(cells[index] for index in (0, 1, 2, 4, 6)) if len(cells) == 9 else None
        if key in MIGRATION:
            if cells[7:] != [b"planned", b"not_run"]:
                raise AssertionError(f"baseline target row has unexpected state: {key!r}")
            cells[7:] = [b"passed", EXIT_REPORT]
            body = b",".join(cells)
            changed += 1
        output.append(body + newline)
    if changed != len(MIGRATION):
        raise AssertionError(f"expected {len(MIGRATION)} exact baseline rows, found {changed}")
    return b"".join(output)


class M0TraceMigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.baseline = baseline_bytes()
        if hashlib.sha256(cls.baseline).hexdigest() != BASELINE_SHA256:
            raise AssertionError("pre-migration fixture identity differs from the authorized baseline")
        cls.migrated = expected_migration(cls.baseline)

    def test_current_traceability_is_the_unique_exact_three_row_migration(self) -> None:
        actual = CURRENT_PATH.read_bytes()
        self.assertEqual(actual, self.migrated, "only the three approved M0 status/evidence cells may change")

    def test_every_migrated_row_points_to_an_existing_exit_report(self) -> None:
        self.assertTrue(EXIT_REPORT_PATH.is_file(), "passed M0 evidence must point to a real report")
        for line in CURRENT_PATH.read_bytes().splitlines()[1:4]:
            self.assertTrue(line.endswith(b",passed," + EXIT_REPORT), line)

    def test_helper_round_trips_only_the_two_authorized_byte_documents(self) -> None:
        from tools.m0_trace_migration import normalize_traceability_bytes

        self.assertEqual(normalize_traceability_bytes(self.baseline), self.baseline)
        self.assertEqual(normalize_traceability_bytes(self.migrated), self.baseline)

    def test_helper_rejects_every_single_cell_change_outside_the_allowlist(self) -> None:
        from tools.m0_trace_migration import normalize_traceability_bytes

        rows = self.baseline.splitlines(keepends=True)
        mutations: list[tuple[str, bytes]] = []
        for line_index, line in enumerate(rows):
            body, ending = line[:-1], b"\n"
            if line.endswith(b"\r\n"):
                body, ending = line[:-2], b"\r\n"
            elif not line.endswith(b"\n"):
                body, ending = line, b""
            cells = body.split(b",")
            key = tuple(cells[index] for index in (0, 1, 2, 4, 6)) if len(cells) == 9 else None
            for column in range(len(cells)):
                if key in MIGRATION and column in (7, 8):
                    continue
                changed = list(cells)
                changed[column] += b"-tampered"
                altered = list(rows)
                altered[line_index] = b",".join(changed) + ending
                mutations.append((f"row={line_index} column={column}", b"".join(altered)))
        for label, candidate in mutations:
            with self.subTest(mutation=label):
                with self.assertRaises(ValueError):
                    normalize_traceability_bytes(candidate)

    def test_helper_rejects_partial_extra_and_structural_migrations(self) -> None:
        from tools.m0_trace_migration import normalize_traceability_bytes

        lines = self.baseline.splitlines(keepends=True)
        one = []
        for line in lines:
            cells = line.rstrip(b"\n").split(b",")
            key = tuple(cells[index] for index in (0, 1, 2, 4, 6)) if len(cells) == 9 else None
            if key == next(iter(MIGRATION)):
                cells[7:] = [b"passed", EXIT_REPORT]
                line = b",".join(cells) + b"\n"
            one.append(line)
        candidates = {
            "partial migration": b"".join(one),
            "added row": self.baseline + lines[1],
            "deleted row": b"".join(lines[:-1]),
            "duplicate row": b"".join(lines + [lines[1]]),
            "reordered rows": b"".join([lines[0], lines[2], lines[1], *lines[3:]]),
            "changed header": self.baseline.replace(b"requirement_id", b"requirement_x", 1),
            "changed line endings": self.baseline.replace(b"\n", b"\r\n"),
            "invalid encoding": self.baseline + b"\xff",
            "arbitrary evidence on M0 row": self.migrated.replace(EXIT_REPORT, b"made-up-evidence", 1),
            "fourth passed row": self.migrated.replace(b",planned,not_run\n", b",passed,not_run\n", 1),
            "nonbytes input": self.baseline.decode("utf-8"),
        }
        for line_index, line in enumerate(lines[1:], start=1):
            cells = line.rstrip(b"\n").split(b",")
            key = tuple(cells[index] for index in (0, 1, 2, 4, 6)) if len(cells) == 9 else None
            if key not in MIGRATION:
                continue
            for status in (b"implemented", b"failed", b"blocked"):
                changed = list(cells)
                changed[7] = status
                variant = list(lines)
                variant[line_index] = b",".join(changed) + b"\n"
                candidates[f"{key[2].decode()} status={status.decode()}"] = b"".join(variant)
            for status, evidence in ((b"passed", b"not_run"), (b"passed", b"made-up-evidence"), (b"planned", EXIT_REPORT)):
                changed = list(cells)
                changed[7:] = [status, evidence]
                variant = list(lines)
                variant[line_index] = b",".join(changed) + b"\n"
                candidates[f"{key[2].decode()} status={status.decode()} evidence={evidence.decode()}"] = b"".join(variant)
        for label, candidate in candidates.items():
            with self.subTest(mutation=label):
                with self.assertRaises(ValueError):
                    normalize_traceability_bytes(candidate)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
