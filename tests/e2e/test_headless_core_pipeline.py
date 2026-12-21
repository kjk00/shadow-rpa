"""M1 headless CLI composition end-to-end tests (E01-E16).

Black-box behavior tests for ADR-0052 r2.  They run inside the isolated Linux
container with the real Playwright Chromium and a real MySQL 8.4 instance;
expectations come from the frozen fixture and ADR-0045/0049/0050/0051/0052,
never from the implementation under test.

Before the target package exists these tests fail with an explicit
missing-module Red; browser/driver/database failures are environment Red.
"""
from __future__ import annotations

import contextlib
import copy
import datetime as dt
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from decimal import Decimal
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads(
    (ROOT / "docs/test-fixtures/controlled-browser-v1.json").read_text(encoding="utf-8")
)
IDENTITY = FIXTURE["identity"]
BASELINE = FIXTURE["baseline"]["orders"]
EXPECTED = {row["expected"]["external_id"]: row["expected"] for row in BASELINE}
FIRST = FIXTURE["baseline"]["expected_receipts"]["first_run"]
REPEAT = FIXTURE["baseline"]["expected_receipts"]["repeat_run"]
REQUEST_SHA256 = "2d5f1feeadcb4fa50aca26f6a9a11fc98e67cac92c724f72ec868277ce010657"

try:
    from shadow_rpa.cli import main as _cli_module  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - Red phase path
    if exc.name in {"shadow_rpa.cli", "shadow_rpa.cli.main"}:
        _cli_module = None
    else:
        raise
_cli_main = None if _cli_module is None else _cli_module.main

try:
    from shadow_rpa.browser import _faults  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - test seam missing
    _faults = None
    FAULT_IMPORT_ERROR = exc
else:
    FAULT_IMPORT_ERROR = None

MISSING_CLI = (
    "RED: target module shadow_rpa.cli.main is not implemented; "
    "spec Ready is recorded in ADR-0052"
)
HOST = os.environ.get("SHADOW_MYSQL_TEST_HOST", "127.0.0.1")
PORT = int(os.environ.get("SHADOW_MYSQL_TEST_PORT", "0") or "0")
USER = os.environ.get("SHADOW_MYSQL_TEST_USER", "")
PASSWORD = os.environ.get("SHADOW_MYSQL_TEST_PASSWORD", "")
DATABASE = os.environ.get("SHADOW_MYSQL_TEST_DATABASE", "")

OUTPUT_KEYS = {
    "schema_version", "command", "status", "error_code", "reason_code",
    "run_id", "tenant_id", "job_id", "attempt_id", "batch_id",
    "collection", "ingestion", "cleanup",
}
TABLES = (
    "schema_migration", "ingestion_attempt_budget", "ingestion_receipt",
    "ingestion_idempotency", "order_record", "audit_event", "outbox_event",
)
UUID_RE = re.compile(
    r"\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\Z"
)


def utc_now():
    return dt.datetime.now(dt.timezone.utc)


def parse_db_time(value):
    if isinstance(value, dt.datetime):
        return value.replace(tzinfo=dt.timezone.utc)
    return dt.datetime.fromisoformat(str(value)).replace(tzinfo=dt.timezone.utc)


def admin_connect():
    return pymysql.connect(
        host=HOST, port=PORT, user=USER, password=PASSWORD, database=None,
        charset="utf8mb4", autocommit=True, connect_timeout=5,
    )


def db_connect(database):
    return pymysql.connect(
        host=HOST, port=PORT, user=USER, password=PASSWORD, database=database,
        charset="utf8mb4", autocommit=True, connect_timeout=5,
    )


def base_config(database: str, *, case_id="baseline", source="source.json",
                port=None, identity=None):
    ident = copy.deepcopy(IDENTITY if identity is None else identity)
    ident["idempotency_key"] = "KEY-0001"
    return {
        "schema_version": 1,
        "fixture_id": "controlled-orders-v1",
        "case_id": case_id,
        "identity": ident,
        "collection": {"max_pages": 10, "max_records": 100, "max_total_ms": 60000},
        "source_rows_path": source,
        "mysql": {
            "host": HOST,
            "port": PORT if port is None else port,
            "user": USER,
            "database": database,
            "connect_timeout_ms": 5000,
        },
    }


def repeat_identity():
    ident = copy.deepcopy(IDENTITY)
    ident.update({
        "job_id": REPEAT["job_id"],
        "attempt_id": REPEAT["attempt_id"],
        "batch_id": REPEAT["batch_id"],
        "observed_at": REPEAT["observed_at"],
    })
    return ident


def pages_for(case_id: str):
    if case_id == "baseline":
        pages = {}
        for row in BASELINE:
            pages.setdefault(str(row["source"]["page"]), []).append(
                copy.deepcopy(row["source"]))
        return pages
    if case_id in ("iframe_rows", "delayed_load"):
        rows = []
        for row in BASELINE:
            source = copy.deepcopy(row["source"])
            source["page"] = 1
            rows.append(source)
        return {"1": rows}
    return {}


def write_case(folder: Path, database: str, *, case_id="baseline",
               identity=None, port=None):
    cfg = base_config(database, case_id=case_id, identity=identity, port=port)
    rows = {
        "schema_version": 1,
        "fixture_id": "controlled-orders-v1",
        "case_id": case_id,
        "pages": pages_for(case_id),
    }
    config_path = folder / ("config-" + uuid.uuid4().hex[:8] + ".json")
    rows_path = folder / ("rows-" + uuid.uuid4().hex[:8] + ".json")
    config_path.write_text(json.dumps(cfg), encoding="utf-8")
    rows_path.write_text(json.dumps(rows), encoding="utf-8")
    cfg["source_rows_path"] = str(rows_path)
    config_path.write_text(json.dumps(cfg), encoding="utf-8")
    return str(config_path)


def run_subprocess(config_path: str, *, password=PASSWORD):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["SHADOW_RPA_MYSQL_PASSWORD"] = password
    process = subprocess.run(
        [sys.executable, "-B", "-m", "shadow_rpa.cli.main",
         "ingest-orders", "--config", config_path],
        capture_output=True, env=env, cwd=ROOT, timeout=120,
    )
    return process


def parse_output(test: unittest.TestCase, process, exit_code: int):
    test.assertEqual(process.returncode, exit_code)
    test.assertEqual(process.stderr, b"",
                     process.stderr.decode("utf-8", "replace"))
    text = process.stdout.decode("utf-8")
    test.assertEqual(text.count("\n"), 1)
    document = json.loads(text)
    test.assertEqual(set(document), OUTPUT_KEYS)
    test.assertEqual(text, json.dumps(
        document, sort_keys=True, ensure_ascii=False,
        separators=(",", ":"), allow_nan=False,
    ) + "\n")
    test.assertEqual(document["schema_version"], 1)
    test.assertEqual(document["command"], "ingest-orders")
    return document


def call_in_process(argv, *, password=PASSWORD):
    stdout, stderr = io.StringIO(), io.StringIO()
    env = {"SHADOW_RPA_MYSQL_PASSWORD": password}
    with contextlib.redirect_stderr(stderr):
        code = _cli_main(argv, stdout=stdout, env=env)
    return code, stdout.getvalue(), stderr.getvalue()


def assert_refusal(test: unittest.TestCase, document, *, status, error_code,
                   reason_code=None, identity=False):
    test.assertEqual(document["status"], status)
    test.assertEqual(document["error_code"], error_code)
    test.assertEqual(document["reason_code"], reason_code)
    for key in ("tenant_id", "job_id", "attempt_id", "batch_id"):
        if identity:
            test.assertIsInstance(document[key], str)
        else:
            test.assertIsNone(document[key])
    test.assertIsNone(document["ingestion"])


def assert_cleanup_ok(test: unittest.TestCase, document, run_id=None):
    cleanup = document["cleanup"]
    test.assertIsInstance(cleanup, dict)
    test.assertEqual(set(cleanup), {"closed", "error_code", "remaining", "run_id"})
    test.assertIs(cleanup["closed"], True)
    test.assertIsNone(cleanup["error_code"])
    test.assertEqual(cleanup["remaining"], [])
    if run_id is not None:
        test.assertEqual(cleanup["run_id"], run_id)


def assert_run_id(test: unittest.TestCase, document):
    run_id = document["run_id"]
    test.assertIsInstance(run_id, str)
    test.assertRegex(run_id, UUID_RE)
    test.assertEqual(document["collection"]["run_id"], run_id)
    assert_cleanup_ok(test, document, run_id)
    return run_id


def clean_boundary_dirs():
    for path in Path("/tmp").glob("shadow-rpa-boundary-*"):
        shutil.rmtree(path, ignore_errors=True)


def assert_no_residue(test: unittest.TestCase):
    for _ in range(10):
        leftovers = [p.name for p in Path("/tmp").glob("shadow-rpa-boundary-*")]
        processes = []
        for entry in Path("/proc").iterdir():
            if not entry.name.isdigit():
                continue
            try:
                cmdline = (entry / "cmdline").read_bytes().lower()
            except OSError:
                continue
            if b"chrome" in cmdline or b"chromium" in cmdline or b"headless_shell" in cmdline:
                processes.append(entry.name)
        if not leftovers and not processes:
            return
        time.sleep(0.1)
    test.fail(f"browser/boundary residue: dirs={leftovers} processes={processes}")


class CliE2ETests(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)
        if not (PORT and USER and DATABASE):
            self.fail("SHADOW_MYSQL_TEST_* environment variables are not configured")
        self.started = utc_now()
        self._databases = []
        self.tmp = tempfile.TemporaryDirectory(prefix="m1-cli-e2e-")
        self.addCleanup(self.tmp.cleanup)

    def tearDown(self):
        if _faults is not None:
            _faults.clear_faults()
        for name in list(self._databases):
            conn = admin_connect()
            try:
                with conn.cursor() as cur:
                    cur.execute(f"DROP DATABASE IF EXISTS `{name}`")
            finally:
                conn.close()

    def fresh_database(self):
        name = "m1cli_" + uuid.uuid4().hex[:12]
        conn = admin_connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 "
                    "COLLATE utf8mb4_0900_ai_ci")
        finally:
            conn.close()
        self._databases.append(name)
        return name

    def query(self, database, sql, params=None):
        conn = db_connect(database)
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchall()
        finally:
            conn.close()

    def execute(self, database, sql, params=None):
        conn = db_connect(database)
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params)
        finally:
            conn.close()

    def tables(self, database):
        return sorted(row[0] for row in self.query(database, "SHOW TABLES"))

    def assert_no_tables(self, database):
        self.assertEqual(self.tables(database), [])

    def snapshot(self, database):
        result = {}
        for table in TABLES:
            try:
                rows = self.query(database, f"SELECT * FROM `{table}`")
            except pymysql.err.ProgrammingError:
                rows = ()
            result[table] = sorted(tuple(str(item) for item in row) for row in rows)
        return result

    def run_case(self, database, *, case_id="baseline", identity=None,
                 port=None, expected_exit=0):
        path = write_case(Path(self.tmp.name), database, case_id=case_id,
                          identity=identity, port=port)
        process = run_subprocess(path)
        return parse_output(self, process, expected_exit)

    def assert_order_rows(self, database, *, case_id="baseline",
                          identity=None, page_overrides=None):
        ident = copy.deepcopy(IDENTITY if identity is None else identity)
        rows = self.query(
            database,
            "SELECT tenant_id, account_id, external_id, platform, shop_external_id, "
            "status, total_amount, currency, source_created_at, source_created_at_raw, "
            "source_updated_at, source_updated_at_raw, source_timezone, provenance, "
            "updated_at FROM order_record ORDER BY external_id",
        )
        self.assertEqual(len(rows), 3)
        for row in rows:
            external_id = row[2]
            expected = copy.deepcopy(EXPECTED[external_id])
            prov = expected["provenance"]
            prov["case_id"] = case_id
            for key in ("platform", "shop_external_id", "job_id", "attempt_id",
                        "batch_id", "observed_at"):
                prov[key] = ident[key]
            if page_overrides is not None:
                prov["page"] = page_overrides[external_id]
            self.assertEqual(row[0], expected["tenant_id"])
            self.assertEqual(row[1], expected["account_id"])
            self.assertEqual(row[3], ident["platform"])
            self.assertEqual(row[4], ident["shop_external_id"])
            self.assertEqual(row[5], expected["status"])
            self.assertEqual(row[6], Decimal(expected["total_amount"]))
            self.assertEqual(row[7], expected["currency"])
            self.assertEqual(row[8].strftime("%Y-%m-%dT%H:%M:%SZ"),
                             expected["source_created_at"])
            self.assertEqual(row[9], expected["source_created_at_raw"])
            self.assertEqual(row[10].strftime("%Y-%m-%dT%H:%M:%SZ"),
                             expected["source_updated_at"])
            self.assertEqual(row[11], expected["source_updated_at_raw"])
            self.assertEqual(row[12], expected["source_timezone"])
            self.assertEqual(json.loads(row[13]), prov)
            updated = parse_db_time(row[14])
            self.assertLessEqual(self.started - dt.timedelta(seconds=5), updated)
            self.assertLessEqual(updated, utc_now() + dt.timedelta(seconds=5))

    def assert_receipt(self, database, *, counts, batch_id, number=1):
        rows = self.query(
            database,
            "SELECT batch_id, inserted_count, updated_count, unchanged_count, "
            "accepted_count, rejected_count, confirmed_at FROM ingestion_receipt "
            "ORDER BY confirmed_at",
        )
        self.assertEqual(len(rows), number)
        batch, inserted, updated, unchanged, accepted, rejected, confirmed = rows[-1]
        self.assertEqual(batch, batch_id)
        self.assertEqual((inserted, updated, unchanged, accepted, rejected), counts)
        self.assertEqual(accepted, inserted + updated + unchanged)
        self.assertLessEqual(self.started - dt.timedelta(seconds=5),
                             parse_db_time(confirmed))

    def test_e01_first_run_success(self):
        database = self.fresh_database()
        document = self.run_case(database)
        self.assertEqual(document["status"], "succeeded")
        self.assertIsNone(document["error_code"])
        self.assertIsNone(document["reason_code"])
        self.assertEqual(document["tenant_id"], IDENTITY["tenant_id"])
        self.assertEqual(document["job_id"], IDENTITY["job_id"])
        self.assertEqual(document["attempt_id"], IDENTITY["attempt_id"])
        self.assertEqual(document["batch_id"], IDENTITY["batch_id"])
        assert_run_id(self, document)
        collection = document["collection"]
        self.assertEqual(set(collection), {
            "status", "error_code", "reason_code", "run_id",
            "pages_observed", "accepted_count", "field_issues"})
        self.assertEqual(collection["status"], "succeeded")
        self.assertIsNone(collection["error_code"])
        self.assertIsNone(collection["reason_code"])
        self.assertEqual(collection["pages_observed"], [1, 2])
        self.assertEqual(collection["accepted_count"], 3)
        self.assertEqual(collection["field_issues"], [])
        ingestion = document["ingestion"]
        self.assertEqual(set(ingestion), {
            "status", "error_code", "created_new_receipt", "receipt"})
        self.assertEqual(ingestion["status"], "succeeded")
        self.assertIsNone(ingestion["error_code"])
        self.assertIs(ingestion["created_new_receipt"], True)
        receipt = ingestion["receipt"]
        self.assertEqual(set(receipt), {
            "receipt_id", "batch_id", "entity", "inserted_count",
            "updated_count", "unchanged_count", "accepted_count"})
        self.assertRegex(receipt["receipt_id"], UUID_RE)
        self.assertEqual(receipt["batch_id"], IDENTITY["batch_id"])
        self.assertEqual(receipt["entity"], "order")
        self.assertEqual((receipt["inserted_count"], receipt["updated_count"],
                          receipt["unchanged_count"], receipt["accepted_count"]),
                         (3, 0, 0, 3))
        self.assertEqual(
            self.tables(database),
            sorted(TABLES),
        )
        self.assertEqual(len(self.query(database, "SELECT * FROM schema_migration")), 1)
        self.assert_order_rows(database)
        self.assert_receipt(database, counts=(3, 0, 0, 3, 0), batch_id=IDENTITY["batch_id"])
        idempotency = self.query(
            database,
            "SELECT tenant_id, scope, idempotency_key, request_sha256, receipt_id "
            "FROM ingestion_idempotency",
        )
        self.assertEqual(len(idempotency), 1)
        self.assertEqual(idempotency[0][1:4],
                         ("order_ingestion", "KEY-0001", REQUEST_SHA256))
        self.assertEqual(idempotency[0][4], receipt["receipt_id"])
        budget = self.query(database, "SELECT tenant_id, attempt_id, receipt_count "
                                      "FROM ingestion_attempt_budget")
        self.assertEqual(len(budget), 1)
        self.assertEqual((budget[0][0], budget[0][1], budget[0][2]),
                         (IDENTITY["tenant_id"], IDENTITY["attempt_id"], 1))
        audit = self.query(
            database,
            "SELECT action, target, result, request_id, evidence_ref "
            "FROM audit_event")[0]
        self.assertEqual(audit[0], "ingestion.order_batch.committed")
        self.assertEqual(audit[1], receipt["receipt_id"])
        self.assertEqual(audit[2], "succeeded")
        self.assertEqual(audit[3], REQUEST_SHA256)
        self.assertEqual(audit[4], receipt["receipt_id"])
        outbox = self.query(
            database,
            "SELECT aggregate_id, event_type, event_version, payload, attempts, "
            "published_at FROM outbox_event")[0]
        self.assertEqual(outbox[0], receipt["receipt_id"])
        self.assertEqual(outbox[1], "ingestion.order_batch.committed")
        self.assertEqual(outbox[2], 1)
        self.assertEqual(len(json.loads(outbox[3])), 9)
        self.assertEqual(outbox[4], 0)
        self.assertIsNone(outbox[5])
        assert_no_residue(self)

    def test_e02_identical_rerun_is_noop(self):
        database = self.fresh_database()
        first = write_case(Path(self.tmp.name), database)
        parse_output(self, run_subprocess(first), 0)
        before = self.snapshot(database)
        original_receipt_id = self.query(
            database, "SELECT receipt_id FROM ingestion_receipt")[0][0]
        second = write_case(Path(self.tmp.name), database)
        document = parse_output(self, run_subprocess(second), 0)
        self.assertEqual(document["status"], "succeeded")
        self.assertIs(document["ingestion"]["created_new_receipt"], False)
        self.assertEqual(document["ingestion"]["receipt"]["receipt_id"],
                         original_receipt_id)
        self.assertEqual(self.snapshot(database), before)
        assert_run_id(self, document)
        assert_no_residue(self)

    def test_e03_rerun_with_new_identity(self):
        database = self.fresh_database()
        parse_output(self, run_subprocess(write_case(Path(self.tmp.name), database)), 0)
        before = self.snapshot(database)
        ident = repeat_identity()
        path = write_case(Path(self.tmp.name), database, identity=ident)
        cfg = json.loads(Path(path).read_text(encoding="utf-8"))
        cfg["identity"]["idempotency_key"] = "KEY-0002"
        Path(path).write_text(json.dumps(cfg), encoding="utf-8")
        document = parse_output(self, run_subprocess(path), 0)
        self.assertEqual(document["status"], "succeeded")
        self.assertIs(document["ingestion"]["created_new_receipt"], True)
        receipt = document["ingestion"]["receipt"]
        self.assertEqual((receipt["inserted_count"], receipt["updated_count"],
                          receipt["unchanged_count"], receipt["accepted_count"]),
                         (0, 0, 3, 3))
        self.assertEqual(len(self.query(database, "SELECT * FROM order_record")), 3)
        self.assert_order_rows(database, identity=ident,
                               page_overrides={row["external_id"]: row["page"]
                                               for row in REPEAT["expected_latest_provenance"]})
        self.assert_receipt(database, counts=(0, 0, 3, 3, 0),
                            batch_id=REPEAT["batch_id"], number=2)
        for table in ("ingestion_idempotency", "ingestion_attempt_budget",
                      "audit_event", "outbox_event"):
            self.assertEqual(len(self.query(database, f"SELECT * FROM `{table}`")), 2)
        self.assertNotEqual(self.snapshot(database)["ingestion_receipt"],
                            before["ingestion_receipt"])

    def test_e04_selector_drift(self):
        database = self.fresh_database()
        document = self.run_case(database, case_id="selector_drift", expected_exit=3)
        assert_refusal(self, document, status="failed",
                       error_code="ADAPTER_STRUCTURE_ERROR", identity=True)
        self.assertRegex(document["run_id"], UUID_RE)
        self.assertEqual(document["collection"]["status"], "failed")
        self.assertEqual(document["collection"]["error_code"], "ADAPTER_STRUCTURE_ERROR")
        self.assertEqual(document["collection"]["pages_observed"], [1])
        self.assertEqual(document["collection"]["accepted_count"], 0)
        assert_cleanup_ok(self, document, document["run_id"])
        self.assert_no_tables(database)

    def test_e05_session_invalid(self):
        database = self.fresh_database()
        document = self.run_case(database, case_id="session_invalid", expected_exit=4)
        assert_refusal(self, document, status="waiting_human",
                       error_code=None, reason_code="login", identity=True)
        self.assertEqual(document["collection"]["status"], "waiting_human")
        self.assertEqual(document["collection"]["reason_code"], "login")
        self.assertIsNone(document["collection"]["error_code"])
        self.assertEqual(document["collection"]["pages_observed"], [1])
        assert_cleanup_ok(self, document, document["run_id"])
        self.assert_no_tables(database)

    def test_e06_empty_page(self):
        database = self.fresh_database()
        document = self.run_case(database, case_id="empty_page")
        self.assertEqual(document["status"], "succeeded")
        self.assertIsNone(document["error_code"])
        self.assertIsNone(document["ingestion"])
        self.assertEqual(document["collection"]["status"], "succeeded")
        self.assertEqual(document["collection"]["accepted_count"], 0)
        self.assertEqual(document["collection"]["pages_observed"], [1])
        assert_run_id(self, document)
        self.assert_no_tables(database)

    def test_e07_invalid_input_before_side_effects(self):
        database = self.fresh_database()
        folder = Path(self.tmp.name)
        cfg = base_config(database)
        cfg["unknown"] = "unexpected"
        bad_path = folder / "bad-config.json"
        bad_path.write_text(json.dumps(cfg), encoding="utf-8")
        process = run_subprocess(str(bad_path), password=PASSWORD)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(process.stderr, b"")
        document = parse_output(self, process, 2)
        assert_refusal(self, document, status="failed", error_code="CLI_CONFIG_INVALID")
        good_path = write_case(folder, database)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env.pop("SHADOW_RPA_MYSQL_PASSWORD", None)
        process = subprocess.run(
            [sys.executable, "-B", "-m", "shadow_rpa.cli.main",
             "ingest-orders", "--config", good_path],
            capture_output=True, env=env, cwd=ROOT, timeout=120)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(process.stderr, b"")
        document = parse_output(self, process, 2)
        assert_refusal(self, document, status="failed",
                       error_code="CLI_CREDENTIAL_MISSING", identity=True)
        process = subprocess.run(
            [sys.executable, "-B", "-m", "shadow_rpa.cli.main"],
            capture_output=True, env=env, cwd=ROOT, timeout=120)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(process.stderr, b"")
        document = parse_output(self, process, 2)
        assert_refusal(self, document, status="failed", error_code="CLI_ARGUMENT_INVALID")
        self.assert_no_tables(database)

    def test_e08_cleanup_failure_blocks_ingestion(self):
        if _faults is None:
            self.fail(f"test seam shadow_rpa.browser._faults unavailable: {FAULT_IMPORT_ERROR}")
        database = self.fresh_database()
        path = write_case(Path(self.tmp.name), database)
        _faults.arm_fault("cleanup_partial_temp_profile")
        self.addCleanup(clean_boundary_dirs)
        code, raw, err = call_in_process(
            ["ingest-orders", "--config", path])
        self.assertEqual(code, 6)
        self.assertEqual(err, "")
        document = json.loads(raw)
        self.assertEqual(set(document), OUTPUT_KEYS)
        assert_refusal(self, document, status="failed", error_code="CLI_CLEANUP_FAILED",
                       identity=True)
        self.assertEqual(document["collection"]["status"], "succeeded")
        self.assertEqual(document["collection"]["accepted_count"], 3)
        cleanup = document["cleanup"]
        self.assertEqual(set(cleanup), {"closed", "error_code", "remaining", "run_id"})
        self.assertIs(cleanup["closed"], False)
        self.assertEqual(cleanup["error_code"], "CLEANUP_INCOMPLETE")
        self.assertEqual(cleanup["remaining"], ["temp_profile"])
        self.assertEqual(cleanup["run_id"], document["run_id"])
        self.assert_no_tables(database)

    def test_e09_startup_failure(self):
        if _faults is None:
            self.fail(f"test seam shadow_rpa.browser._faults unavailable: {FAULT_IMPORT_ERROR}")
        database = self.fresh_database()
        path = write_case(Path(self.tmp.name), database)
        _faults.arm_fault("browser_launch_failure")
        code, raw, err = call_in_process(["ingest-orders", "--config", path])
        self.assertEqual(code, 3)
        self.assertEqual(err, "")
        document = json.loads(raw)
        self.assertEqual(set(document), OUTPUT_KEYS)
        assert_refusal(self, document, status="failed",
                       error_code="BROWSER_LAUNCH_FAILED", identity=True)
        self.assertRegex(document["run_id"], UUID_RE)
        self.assertIsNone(document["collection"])
        assert_cleanup_ok(self, document, document["run_id"])
        self.assert_no_tables(database)
        for marker in ("example.invalid", "Traceback", "Exception"):
            self.assertNotIn(marker, raw)

    def test_e10_migration_checksum_mismatch(self):
        database = self.fresh_database()
        self.execute(database,
                     "CREATE TABLE schema_migration (version INT NOT NULL, "
                     "name VARCHAR(128) NOT NULL, checksum CHAR(64) NOT NULL, "
                     "applied_at DATETIME(6) NOT NULL, PRIMARY KEY (version))")
        self.execute(database,
                     "INSERT INTO schema_migration VALUES (1, %s, %s, UTC_TIMESTAMP(6))",
                     ("v1_order_ingestion_schema", "0" * 64))
        document = self.run_case(database, expected_exit=5)
        self.assertEqual(document["status"], "failed")
        self.assertEqual(document["error_code"], "MIGRATION_CHECKSUM_MISMATCH")
        self.assertIsNone(document["ingestion"])
        self.assertEqual(document["collection"]["status"], "succeeded")
        assert_cleanup_ok(self, document, document["run_id"])
        self.assertEqual(self.tables(database), ["schema_migration"])

    def test_e11_ingestion_conflict_rolls_back(self):
        database = self.fresh_database()
        parse_output(self, run_subprocess(write_case(Path(self.tmp.name), database)), 0)
        self.execute(database,
                     "UPDATE order_record SET platform=%s WHERE external_id=%s",
                     ("other-platform", "SYN-O-001"))
        before = self.snapshot(database)
        path = write_case(Path(self.tmp.name), database, identity=repeat_identity())
        cfg = json.loads(Path(path).read_text(encoding="utf-8"))
        cfg["identity"]["idempotency_key"] = "KEY-0002"
        Path(path).write_text(json.dumps(cfg), encoding="utf-8")
        document = parse_output(self, run_subprocess(path), 5)
        self.assertEqual(document["status"], "failed")
        self.assertEqual(document["error_code"], "DATA_VERSION_CONFLICT")
        self.assertEqual(document["collection"]["status"], "succeeded")
        ingestion = document["ingestion"]
        self.assertEqual(set(ingestion), {
            "status", "error_code", "created_new_receipt", "receipt"})
        self.assertEqual(ingestion["status"], "failed")
        self.assertEqual(ingestion["error_code"], "DATA_VERSION_CONFLICT")
        self.assertIs(ingestion["created_new_receipt"], False)
        self.assertIsNone(ingestion["receipt"])
        assert_cleanup_ok(self, document, document["run_id"])
        self.assertEqual(self.snapshot(database), before)

    def test_e12_blocked_external_egress(self):
        database = self.fresh_database()
        document = self.run_case(database, case_id="blocked_external_egress",
                                 expected_exit=3)
        assert_refusal(self, document, status="failed",
                       error_code="NETWORK_TARGET_BLOCKED", identity=True)
        self.assertEqual(document["collection"]["pages_observed"], [])
        self.assertEqual(document["collection"]["accepted_count"], 0)
        assert_cleanup_ok(self, document, document["run_id"])
        self.assert_no_tables(database)
        self.assertNotIn("example.invalid", json.dumps(document))

    def test_e13_delayed_load_success(self):
        database = self.fresh_database()
        document = self.run_case(database, case_id="delayed_load")
        self.assertEqual(document["status"], "succeeded")
        self.assertEqual(document["collection"]["pages_observed"], [1])
        self.assertEqual(document["collection"]["accepted_count"], 3)
        self.assertIs(document["ingestion"]["created_new_receipt"], True)
        self.assert_receipt(database, counts=(3, 0, 0, 3, 0), batch_id=IDENTITY["batch_id"])
        self.assert_order_rows(database, case_id="delayed_load",
                               page_overrides={external_id: 1 for external_id in EXPECTED})
        assert_run_id(self, document)
        assert_no_residue(self)

    def test_e14_iframe_rows_success(self):
        database = self.fresh_database()
        document = self.run_case(database, case_id="iframe_rows")
        self.assertEqual(document["status"], "succeeded")
        self.assertEqual(document["collection"]["pages_observed"], [1])
        self.assertEqual(document["collection"]["accepted_count"], 3)
        self.assertIs(document["ingestion"]["created_new_receipt"], True)
        self.assert_receipt(database, counts=(3, 0, 0, 3, 0), batch_id=IDENTITY["batch_id"])
        self.assert_order_rows(database, case_id="iframe_rows",
                               page_overrides={external_id: 1 for external_id in EXPECTED})
        assert_run_id(self, document)
        assert_no_residue(self)

    def test_e15_migration_newer_than_code(self):
        database = self.fresh_database()
        self.execute(database,
                     "CREATE TABLE schema_migration (version INT NOT NULL, "
                     "name VARCHAR(128) NOT NULL, checksum CHAR(64) NOT NULL, "
                     "applied_at DATETIME(6) NOT NULL, PRIMARY KEY (version))")
        self.execute(database,
                     "INSERT INTO schema_migration VALUES (2, %s, %s, UTC_TIMESTAMP(6))",
                     ("future", "0" * 64))
        document = self.run_case(database, expected_exit=5)
        self.assertEqual(document["status"], "failed")
        self.assertEqual(document["error_code"], "MIGRATION_NEWER_THAN_CODE")
        self.assertIsNone(document["ingestion"])
        self.assertEqual(document["collection"]["status"], "succeeded")
        assert_cleanup_ok(self, document, document["run_id"])
        self.assertEqual(self.tables(database), ["schema_migration"])

    def test_e16_migration_connection_failure(self):
        database = self.fresh_database()
        document = self.run_case(database, port=1, expected_exit=5)
        self.assertEqual(document["status"], "failed")
        self.assertEqual(document["error_code"], "MIGRATION_FAILED")
        self.assertIsNone(document["ingestion"])
        self.assertEqual(document["collection"]["status"], "succeeded")
        assert_cleanup_ok(self, document, document["run_id"])
        self.assert_no_tables(database)


if __name__ == "__main__":
    unittest.main()
