"""REQ-WF-001 / AC-WF-001-00: M0 JSON scan boundary.

The checker must inspect project JSON documents while excluding tool metadata
and recovery/archive trees from both the diagnostics and the OK total.
"""

from __future__ import annotations

import re
import os
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXCLUDED_PARTS = {".venv", ".git", ".legacy"}
JSON_PREFIX = "OK   JSON parsed: "


class M0JsonScanBoundaryTests(unittest.TestCase):
    def test_project_json_scan_excludes_virtualenv_git_and_legacy_paths(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(ROOT / "tools/check_m0.py")],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

        expected = set()
        for current_dir, dirs, filenames in os.walk(ROOT, topdown=True):
            dirs[:] = [name for name in dirs if name not in EXCLUDED_PARTS]
            for filename in filenames:
                if filename.endswith(".json"):
                    path = Path(current_dir) / filename
                    if path.is_file():
                        expected.add(path.relative_to(ROOT).as_posix())
        json_lines = [
            line for line in completed.stdout.splitlines() if line.startswith(JSON_PREFIX)
        ]
        observed = {line.removeprefix(JSON_PREFIX) for line in json_lines}

        self.assertEqual(observed, expected)
        self.assertTrue(expected, "the repository must contain project JSON documents")
        self.assertFalse(
            any(any(part in line.split("/") for part in EXCLUDED_PARTS) for line in json_lines),
            "excluded paths must not appear in JSON diagnostics",
        )

        summary = re.search(r"^SUMMARY ok=(\d+) warnings=\d+ failures=\d+$", completed.stdout, re.MULTILINE)
        self.assertIsNotNone(summary, completed.stdout)
        ok_lines = [line for line in completed.stdout.splitlines() if line.startswith("OK   ")]
        self.assertEqual(int(summary.group(1)), len(ok_lines))


if __name__ == "__main__":
    unittest.main()
