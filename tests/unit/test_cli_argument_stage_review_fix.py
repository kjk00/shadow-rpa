"""Independent review fix for ADR-0052 stage ordering R-02.

Path text validation belongs to stage 1, before the stage 2 env type check.
This test is kept separate from the protected C01-C16 byte set so that the v9
protected-input manifests remain unchanged by the post-review regression.
"""
from __future__ import annotations

import io
import json
import unittest

from shadow_rpa.cli import main as cli_module

OUTPUT_KEYS = {
    "schema_version", "command", "status", "error_code", "reason_code",
    "run_id", "tenant_id", "job_id", "attempt_id", "batch_id",
    "collection", "ingestion", "cleanup",
}


class CliArgumentStageReviewFixTests(unittest.TestCase):
    def test_invalid_path_text_precedes_env_type_error(self) -> None:
        for path in ("", "bad\x00path", "x" * 4097, "\ud800"):
            with self.subTest(path=repr(path)):
                stdout = io.StringIO()
                code = cli_module.main(
                    ["ingest-orders", "--config", path],
                    stdout=stdout,
                    env=object(),
                )
                self.assertEqual(code, 2)
                text = stdout.getvalue()
                self.assertEqual(text.count("\n"), 1)
                document = json.loads(text)
                self.assertEqual(set(document), OUTPUT_KEYS)
                self.assertEqual(document["status"], "failed")
                self.assertEqual(document["error_code"], "CLI_ARGUMENT_INVALID")
                self.assertIsNone(document["reason_code"])
                for key in ("tenant_id", "job_id", "attempt_id", "batch_id",
                            "run_id", "collection", "ingestion", "cleanup"):
                    self.assertIsNone(document[key])
                self.assertEqual(text, json.dumps(
                    document, sort_keys=True, ensure_ascii=False,
                    separators=(",", ":"), allow_nan=False,
                ) + "\n")


if __name__ == "__main__":
    unittest.main()
