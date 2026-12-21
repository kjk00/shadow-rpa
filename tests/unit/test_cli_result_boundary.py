"""Independent ADR-0053 public-main behavior tests; no live browser or database."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from shadow_rpa.browser.boundary import BoundaryRun, BoundaryStartResult, CleanupResult
from shadow_rpa.cli import main as cli
from shadow_rpa.collection.bounded import CollectionResult

RUN_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
IDENTITY = {
    "tenant_id": "11111111-1111-4111-8111-111111111111",
    "account_id": "22222222-2222-4222-8222-222222222222",
    "job_id": "33333333-3333-4333-8333-333333333333",
    "attempt_id": "44444444-4444-4444-8444-444444444444",
    "platform": "synthetic", "shop_external_id": "shop-local",
    "batch_id": "batch-local", "idempotency_key": "local-key",
    "observed_at": "2026-12-16T00:00:00Z",
}
SECRET = "synthetic-sensitive-marker-never-echo"
KEYS = {
    "schema_version", "command", "status", "error_code", "reason_code",
    "run_id", "tenant_id", "job_id", "attempt_id", "batch_id",
    "collection", "ingestion", "cleanup",
}


def dto(cls, **fields):
    """Build artificial public-slot fixtures, never production constructor output."""
    result = object.__new__(cls)
    for name, value in fields.items():
        object.__setattr__(result, name, value)
    return result


def collection_fields(status="succeeded", error_code=None, reason_code=None):
    return dict(status=status, error_code=error_code, reason_code=reason_code,
                run_id=RUN_ID, orders=(), pages_observed=(1,),
                accepted_count=0, field_issues=())


def cleanup_fields(**changes):
    fields = dict(closed=True, error_code=None, remaining=(), run_id=RUN_ID)
    fields.update(changes)
    return fields


class Pretender:
    def __init__(self, fields, claimed_class=None):
        self._fields = fields
        self._claimed_class = claimed_class
        self.reads = []

    @property
    def __class__(self):
        self.reads.append("__class__")
        return self._claimed_class or Pretender

    def __getattr__(self, name):
        self.reads.append(name)
        try:
            return self._fields[name]
        except KeyError:
            raise AttributeError(name) from None


class CountingEnv(dict):
    def __init__(self):
        super().__init__(SHADOW_RPA_MYSQL_PASSWORD=SECRET)
        self.reads = []

    def get(self, key, default=None):
        self.reads.append(key)
        return super().get(key, default)


class CliResultBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="cli-result-boundary-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / "config.json"
        self.source = self.root / "source.json"
        self.config.write_text(json.dumps({
            "schema_version": 1, "fixture_id": "controlled-orders-v1",
            "case_id": "empty_page", "identity": IDENTITY,
            "collection": {"max_pages": 10, "max_records": 100,
                           "max_total_ms": 60000},
            "source_rows_path": "source.json",
            "mysql": {"host": "127.0.0.1", "port": 3306, "user": "local",
                      "database": "synthetic", "connect_timeout_ms": 5000},
        }), encoding="utf-8")
        self.source.write_text(json.dumps({
            "schema_version": 1, "fixture_id": "controlled-orders-v1",
            "case_id": "empty_page", "pages": {},
        }), encoding="utf-8")
        self.run = dto(BoundaryRun, _run_id=RUN_ID)
        self.good_cleanup = dto(CleanupResult, **cleanup_fields())
        self.good_collection = dto(CollectionResult, **collection_fields())
        self.env = CountingEnv()

    def invoke(self, *, result=None, cleanup=None, start_passed=True,
               start_cleanup=None, collect_error=None, close_error=None,
               extra_patch=None, early=False):
        result = self.good_collection if result is None else result
        cleanup = self.good_cleanup if cleanup is None else cleanup
        start_cleanup = self.good_cleanup if start_cleanup is None else start_cleanup
        start = dto(BoundaryStartResult, passed=start_passed,
                    error_code=None if start_passed else "NAVIGATION_FAILED",
                    run_id=RUN_ID, cleanup=start_cleanup,
                    _run=self.run if start_passed else None)
        stdout, stderr = io.StringIO(), io.StringIO()
        events = []

        def do_collect(**kwargs):
            events.append("collect")
            self.assertIs(kwargs["run"], self.run)
            if collect_error is not None:
                raise collect_error
            return result

        def do_close(run):
            events.append("close")
            self.assertIs(run, self.run)
            if close_error is not None:
                raise close_error
            return cleanup

        with contextlib.ExitStack() as stack:
            started = stack.enter_context(patch.object(cli, "start_boundary_run", return_value=start))
            collected = stack.enter_context(patch.object(cli, "collect_bounded_orders", side_effect=do_collect))
            closed = stack.enter_context(patch.object(BoundaryRun, "close", autospec=True, side_effect=do_close))
            migrated = stack.enter_context(patch.object(cli, "apply_migrations", side_effect=AssertionError("unexpected database migration")))
            ingested = stack.enter_context(patch.object(cli, "ingest_order_batch", side_effect=AssertionError("unexpected database ingestion")))
            stored = stack.enter_context(patch.object(cli, "MySqlIngestionStore", side_effect=AssertionError("unexpected database store")))
            if extra_patch is not None:
                stack.enter_context(extra_patch)
            stack.enter_context(contextlib.redirect_stderr(stderr))
            code = cli.main(["ingest-orders", "--config", str(self.config)],
                            stdout=stdout, env=self.env)
        raw = stdout.getvalue()
        document = json.loads(raw)
        self.assertEqual(set(document), KEYS)
        self.assertEqual(document["schema_version"], 1)
        self.assertEqual(document["command"], "ingest-orders")
        self.assertEqual(raw, json.dumps(document, sort_keys=True, ensure_ascii=False,
                                        separators=(",", ":"), allow_nan=False) + "\n")
        self.assertEqual(stderr.getvalue(), "")
        for forbidden in (SECRET, str(self.root), "https://secret.invalid", "Traceback"):
            self.assertNotIn(forbidden, raw)
        self.assertIsNone(document["ingestion"])
        for mock in (migrated, ingested, stored):
            mock.assert_not_called()
        if early:
            started.assert_not_called()
            self.assertEqual(self.env.reads, [])
            for key in ("tenant_id", "job_id", "attempt_id", "batch_id", "run_id",
                        "collection", "cleanup"):
                self.assertIsNone(document[key])
        else:
            started.assert_called_once()
            self.assertEqual(self.env.reads, ["SHADOW_RPA_MYSQL_PASSWORD"])
            self.assertEqual(document["run_id"], RUN_ID)
            for key in ("tenant_id", "job_id", "attempt_id", "batch_id"):
                self.assertEqual(document[key], IDENTITY[key])
        if early or not start_passed:
            collected.assert_not_called()
            closed.assert_not_called()
            self.assertEqual(events, [])
        else:
            collected.assert_called_once()
            closed.assert_called_once_with(self.run)
            self.assertEqual(events, ["collect", "close"])
        return code, document

    def assert_internal(self, result):
        code, document = result
        self.assertEqual((code, document["status"], document["error_code"]),
                         (1, "failed", "CLI_INTERNAL_ERROR"))
        self.assertIsNone(document["collection"])
        self.assertIsNone(document["reason_code"])

    def assert_cleanup_failed(self, result):
        code, document = result
        self.assertEqual((code, document["status"], document["error_code"]),
                         (6, "failed", "CLI_CLEANUP_FAILED"))
        self.assertIsNone(document["cleanup"])
        self.assertIsNone(document["reason_code"])

    def test_d01_same_shape_success_collection_rejected(self):
        for claimed in (None, CollectionResult):
            with self.subTest(claimed_class=claimed):
                self.env = CountingEnv()
                fake = Pretender(collection_fields(), claimed)
                self.assert_internal(self.invoke(result=fake))
                self.assertEqual(fake.reads, [])

    def test_d02_same_shape_failed_collection_does_not_echo(self):
        fake = Pretender(collection_fields("failed", SECRET))
        self.assert_internal(self.invoke(result=fake))
        self.assertEqual(fake.reads, [])

    def test_d03_same_shape_waiting_collection_rejected(self):
        fake = Pretender(collection_fields("waiting_human", reason_code="login"))
        self.assert_internal(self.invoke(result=fake))
        self.assertEqual(fake.reads, [])

    def test_d04_same_shape_canceled_collection_rejected(self):
        fake = Pretender(collection_fields("canceled", "COLLECTION_CANCELLED"))
        self.assert_internal(self.invoke(result=fake))
        self.assertEqual(fake.reads, [])

    def test_d05_same_shape_success_cleanup_rejected(self):
        for claimed in (None, CleanupResult):
            with self.subTest(claimed_class=claimed):
                self.env = CountingEnv()
                fake = Pretender(cleanup_fields(), claimed)
                result = self.invoke(cleanup=fake)
                self.assert_cleanup_failed(result)
                self.assertIsNotNone(result[1]["collection"])
                self.assertEqual(fake.reads, [])

    def test_d06_same_shape_failed_cleanup_does_not_echo(self):
        fake = Pretender(cleanup_fields(closed=False, error_code=SECRET,
                                       remaining=("https://secret.invalid",)))
        self.assert_cleanup_failed(self.invoke(cleanup=fake))
        self.assertEqual(fake.reads, [])

    def test_d07_start_failure_fake_cleanup_has_priority(self):
        fake = Pretender(cleanup_fields(), CleanupResult)
        self.assert_cleanup_failed(self.invoke(start_passed=False, start_cleanup=fake))
        self.assertEqual(fake.reads, [])

    def test_d08_invalid_cleanup_beats_invalid_collection(self):
        fake_collection = Pretender(collection_fields())
        fake_cleanup = Pretender(cleanup_fields())
        result = self.invoke(result=fake_collection, cleanup=fake_cleanup)
        self.assert_cleanup_failed(result)
        self.assertIsNone(result[1]["collection"])
        self.assertEqual(fake_collection.reads, [])
        self.assertEqual(fake_cleanup.reads, [])

    def test_d09_real_dtos_keep_empty_success(self):
        code, document = self.invoke()
        self.assertEqual((code, document["status"], document["error_code"]),
                         (0, "succeeded", None))
        self.assertEqual(document["collection"], {
            "status": "succeeded", "error_code": None, "reason_code": None,
            "run_id": RUN_ID, "pages_observed": [1], "accepted_count": 0,
            "field_issues": [],
        })
        self.assertEqual(document["cleanup"], {
            "closed": True, "error_code": None, "remaining": [], "run_id": RUN_ID,
        })

    def test_d10_real_collection_failure_preserved(self):
        result = dto(CollectionResult, **collection_fields("failed", "PAGE_LIMIT_EXCEEDED"))
        code, document = self.invoke(result=result)
        self.assertEqual((code, document["status"], document["error_code"]),
                         (3, "failed", "PAGE_LIMIT_EXCEEDED"))
        self.assertEqual(document["collection"]["status"], "failed")

    def test_d11_collection_exception_still_closes_once(self):
        self.assert_internal(self.invoke(collect_error=RuntimeError(SECRET)))

    def test_d12_close_exception_has_cleanup_priority(self):
        result = self.invoke(close_error=RuntimeError(SECRET))
        self.assert_cleanup_failed(result)
        self.assertIsNotNone(result[1]["collection"])

    def assert_config_invalid(self, result):
        code, document = result
        self.assertEqual((code, document["status"], document["error_code"]),
                         (2, "failed", "CLI_CONFIG_INVALID"))

    def deep_json(self):
        depth = sys.getrecursionlimit() + 200
        while depth < 131000:
            raw = b"[" * depth + b"0" + b"]" * depth
            self.assertLess(len(raw), 262144)
            try:
                json.loads(raw)
            except RecursionError:
                return raw
            depth *= 2
        self.fail("JSON decoder did not reach RecursionError within file budget")

    def test_d13_real_deep_config_is_config_invalid(self):
        self.config.write_bytes(self.deep_json())
        self.assert_config_invalid(self.invoke(early=True))

    def test_d14_real_deep_source_is_config_invalid(self):
        self.source.write_bytes(self.deep_json())
        self.assert_config_invalid(self.invoke(early=True))

    def test_d15_decode_recursion_error_classified_at_both_inputs(self):
        original_load = cli._load_json
        for failed_call in (1, 2):
            with self.subTest(input="config" if failed_call == 1 else "source"):
                self.env = CountingEnv()
                calls = []

                def decode(path, limit):
                    calls.append(None)
                    if len(calls) == failed_call:
                        raise RecursionError(SECRET)
                    return original_load(path, limit)

                self.assert_config_invalid(self.invoke(early=True,
                    extra_patch=patch.object(cli, "_load_json", side_effect=decode)))
                self.assertEqual(len(calls), failed_call)

    def test_d16_ordinary_runtime_error_stays_internal(self):
        self.assert_internal(self.invoke(early=True,
            extra_patch=patch("builtins.open", side_effect=RuntimeError(SECRET))))
        self.env = CountingEnv()
        self.assert_internal(self.invoke(collect_error=RuntimeError(SECRET)))
