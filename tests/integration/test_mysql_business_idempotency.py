"""M1 MySQL business idempotency integration tests (M01-M19, M21).

Black-box behavior tests for the frozen contract in
docs/adr/0050-m1-control-plane-order-ingestion-contract.md r4 and
docs/adr/0051-m1-mysql-environment-and-dependency-decision.md r2.
They require the optional control dependency group (PyMySQL/cryptography) and
a real MySQL 8.4 container configured through SHADOW_MYSQL_TEST_* variables.
Expectations come from the fixed fixture and ADR-0050, never from the
implementation under test.

Before the target package exists these tests fail with an explicit missing-module
Red; missing driver/database/permission failures are environment Red.
"""
from __future__ import annotations

import contextlib
import json
import os
import socket
import threading
import time
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pymysql

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads(
    (ROOT / "docs/test-fixtures/controlled-browser-v1.json").read_text(encoding="utf-8")
)
IDENTITY = FIXTURE["identity"]
BASELINE_EXPECTED = [row["expected"] for row in FIXTURE["baseline"]["orders"]]
FIRST_RUN = FIXTURE["baseline"]["expected_receipts"]["first_run"]
REPEAT_RUN = FIXTURE["baseline"]["expected_receipts"]["repeat_run"]

CONTENT_SHA256 = "492430528bf779ce8c02027621f89bad043c330805a2fbc02a723c8e26e55806"
REQUEST_SHA256 = "2d5f1feeadcb4fa50aca26f6a9a11fc98e67cac92c724f72ec868277ce010657"

try:
    from shadow_rpa.control import ingestion  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - Red phase path
    if exc.name in {"shadow_rpa.control", "shadow_rpa.control.ingestion"}:
        ingestion = None
    else:
        raise

try:
    from shadow_rpa.control import mysql_store  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - Red phase path
    if exc.name in {"shadow_rpa.control", "shadow_rpa.control.mysql_store"}:
        mysql_store = None
    else:
        raise

HOST = os.environ.get("SHADOW_MYSQL_TEST_HOST", "127.0.0.1")
PORT = int(os.environ.get("SHADOW_MYSQL_TEST_PORT", "0") or "0")
USER = os.environ.get("SHADOW_MYSQL_TEST_USER", "")
PASSWORD = os.environ.get("SHADOW_MYSQL_TEST_PASSWORD", "")
DATABASE = os.environ.get("SHADOW_MYSQL_TEST_DATABASE", "")


def parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def format_utc(value: datetime) -> str:
    normalized = value.astimezone(timezone.utc)
    if normalized.microsecond:
        return normalized.isoformat(timespec="microseconds").replace("+00:00", "Z")
    return normalized.isoformat(timespec="seconds").replace("+00:00", "Z")


def make_context(
    *,
    tenant=IDENTITY["tenant_id"],
    account=IDENTITY["account_id"],
    job=IDENTITY["job_id"],
    attempt=IDENTITY["attempt_id"],
    batch=IDENTITY["batch_id"],
    platform=IDENTITY["platform"],
    shop=IDENTITY["shop_external_id"],
    observed_at=IDENTITY["observed_at"],
    key="KEY-0001",
):
    return ingestion.IngestionContext(
        tenant_id=UUID(tenant),
        account_id=UUID(account),
        platform=platform,
        shop_external_id=shop,
        job_id=UUID(job),
        attempt_id=UUID(attempt),
        batch_id=batch,
        idempotency_key=key,
        observed_at=parse_utc(observed_at),
    )


def make_order(
    exp,
    context,
    *,
    page=None,
    fixture_id="controlled-orders-v1",
    case_id="baseline",
    provenance_overrides=None,
    **overrides,
):
    prov = {
        "platform": context.platform,
        "shop_external_id": context.shop_external_id,
        "job_id": str(context.job_id),
        "attempt_id": str(context.attempt_id),
        "observed_at": format_utc(context.observed_at),
        "batch_id": context.batch_id,
        "page": exp["provenance"]["page"] if page is None else page,
    }
    if fixture_id is not None:
        prov["fixture_id"] = fixture_id
    if case_id is not None:
        prov["case_id"] = case_id
    if provenance_overrides:
        prov.update(provenance_overrides)
    values = dict(
        tenant_id=context.tenant_id,
        account_id=context.account_id,
        external_id=exp["external_id"],
        status=exp["status"],
        total_amount=Decimal(exp["total_amount"]),
        currency=exp["currency"],
        source_created_at=parse_utc(exp["source_created_at"]),
        source_created_at_raw=exp["source_created_at_raw"],
        source_updated_at=parse_utc(exp["source_updated_at"]),
        source_updated_at_raw=exp["source_updated_at_raw"],
        source_timezone=exp["source_timezone"],
        provenance=prov,
    )
    values.update(overrides)
    from shadow_rpa.domain.orders import CanonicalOrder

    return CanonicalOrder(**values)


def baseline_orders(context):
    return tuple(make_order(exp, context) for exp in BASELINE_EXPECTED)


def make_request(context, orders):
    records = [order.to_dict() for order in orders]
    payload = json.dumps(
        records, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    import hashlib

    content = hashlib.sha256(payload).hexdigest()
    request_object = {
        "entity": "order",
        "scope": "order_ingestion",
        "context": {
            "tenant_id": str(context.tenant_id),
            "account_id": str(context.account_id),
            "platform": context.platform,
            "shop_external_id": context.shop_external_id,
            "job_id": str(context.job_id),
            "attempt_id": str(context.attempt_id),
            "batch_id": context.batch_id,
            "observed_at": format_utc(context.observed_at),
        },
        "content_sha256": content,
    }
    request_payload = json.dumps(
        request_object, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return ingestion.OrderIngestionRequest(
        context=context,
        orders=tuple(orders),
        content_sha256=content,
        request_sha256=hashlib.sha256(request_payload).hexdigest(),
    )


def admin_connect():
    return pymysql.connect(
        host=HOST,
        port=PORT,
        user=USER,
        password=PASSWORD,
        database=None,
        charset="utf8mb4",
        autocommit=True,
        connect_timeout=5,
    )


def db_connect(database, *, autocommit=True):
    return pymysql.connect(
        host=HOST,
        port=PORT,
        user=USER,
        password=PASSWORD,
        database=database,
        charset="utf8mb4",
        autocommit=autocommit,
        connect_timeout=5,
    )


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class MySqlIngestionIntegrationTests(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        self.assertIsNotNone(
            ingestion, "target module shadow_rpa.control.ingestion is missing (Red)"
        )
        self.assertIsNotNone(
            mysql_store, "target module shadow_rpa.control.mysql_store is missing (Red)"
        )
        if not DATABASE or not USER or not PORT:
            self.fail("SHADOW_MYSQL_TEST_* environment variables are not configured")

    # helpers -----------------------------------------------------------------
    def config_for(self, database):
        return mysql_store.MySqlConnectionConfig(
            host=HOST,
            port=PORT,
            user=USER,
            password=PASSWORD,
            database=database,
            connect_timeout_ms=5000,
        )

    @contextlib.contextmanager
    def fresh_database(self, *, migrate=True):
        name = "m1test_" + uuid.uuid4().hex[:16]
        conn = admin_connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
                )
        finally:
            conn.close()
        config = self.config_for(name)
        try:
            if migrate:
                mysql_store.apply_migrations(config)
            yield config, name
        finally:
            conn = admin_connect()
            try:
                with conn.cursor() as cur:
                    cur.execute(f"DROP DATABASE IF EXISTS `{name}`")
            finally:
                conn.close()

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

    def snapshot(self, database):
        out = {}
        for table in (
            "ingestion_attempt_budget",
            "ingestion_receipt",
            "ingestion_idempotency",
            "order_record",
            "audit_event",
            "outbox_event",
        ):
            out[table] = self.query(database, f"SELECT * FROM {table} ORDER BY 1")
        return out

    def now_window(self):
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        return now - timedelta(seconds=10), now + timedelta(seconds=30)

    def assert_recent_utc(self, value, label):
        low, high = self.now_window()
        self.assertIsInstance(value, datetime, label)
        self.assertGreaterEqual(value, low, label)
        self.assertLessEqual(value, high, label)

    def ingest(self, store, context, orders):
        return ingestion.ingest_order_batch(port=store, context=context, orders=tuple(orders))

    def seed_receipts(
        self,
        database,
        *,
        tenant,
        account,
        job,
        attempt,
        count,
        platform="demo-commerce",
        shop="SYN-SHOP-001",
        batch_prefix="SEED",
        receipt_count=None,
        budget_updated_at=None,
    ):
        rows = []
        base_time = datetime(2026, 12, 1, 0, 0, 0)
        for i in range(count):
            rows.append(
                (
                    str(uuid.uuid4()),
                    tenant,
                    account,
                    platform,
                    shop,
                    job,
                    attempt,
                    f"{batch_prefix}-{i:04d}",
                    "order",
                    "a" * 64,
                    "b" * 64,
                    1,
                    0,
                    0,
                    1,
                    0,
                    base_time,
                )
            )
        conn = db_connect(database, autocommit=False)
        try:
            with conn.cursor() as cur:
                if rows:
                    cur.executemany(
                        "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
                        "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, "
                        "request_sha256, inserted_count, updated_count, unchanged_count, accepted_count, "
                        "rejected_count, confirmed_at) VALUES "
                        "(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                        rows,
                    )
                cur.execute(
                    "INSERT INTO ingestion_attempt_budget (tenant_id, attempt_id, receipt_count, updated_at) "
                    "VALUES (%s,%s,%s,%s)",
                    (
                        tenant,
                        attempt,
                        count if receipt_count is None else receipt_count,
                        budget_updated_at or base_time,
                    ),
                )
            conn.commit()
        finally:
            conn.close()

    def insert_budget(self, database, tenant, attempt, receipt_count, updated_at=None):
        self.execute(
            database,
            "INSERT INTO ingestion_attempt_budget (tenant_id, attempt_id, receipt_count, updated_at) "
            "VALUES (%s,%s,%s,%s)",
            (tenant, attempt, receipt_count, updated_at or datetime(2026, 12, 1, 0, 0, 0)),
        )

    def insert_receipt_row(
        self,
        database,
        *,
        tenant,
        account,
        job,
        attempt,
        batch,
        receipt_id=None,
        platform="demo-commerce",
        shop="SYN-SHOP-001",
        entity="order",
        inserted=1,
        updated=0,
        unchanged=0,
        accepted=1,
        rejected=0,
        content_sha="a" * 64,
        request_sha="b" * 64,
        confirmed_at=None,
    ):
        rid = receipt_id or str(uuid.uuid4())
        self.execute(
            database,
            "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
            "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, request_sha256, "
            "inserted_count, updated_count, unchanged_count, accepted_count, rejected_count, confirmed_at) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                rid,
                tenant,
                account,
                platform,
                shop,
                job,
                attempt,
                batch,
                entity,
                content_sha,
                request_sha,
                inserted,
                updated,
                unchanged,
                accepted,
                rejected,
                confirmed_at or datetime(2026, 12, 1, 0, 0, 0),
            ),
        )
        return rid

    def run_parallel(self, calls):
        barrier = threading.Barrier(len(calls))
        outcomes = [None] * len(calls)

        def worker(index, fn):
            barrier.wait()
            try:
                outcomes[index] = ("ok", fn())
            except Exception as exc:  # noqa: BLE001 - test records unexpected exceptions
                outcomes[index] = ("error", f"{type(exc).__name__}: {exc}")

        threads = [
            threading.Thread(target=worker, args=(i, fn)) for i, fn in enumerate(calls)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=60)
            self.assertFalse(thread.is_alive(), "concurrent ingest thread did not finish")
        return outcomes

    # M01 ---------------------------------------------------------------------
    def test_m01_migrations(self) -> None:
        name1 = "m1test_" + uuid.uuid4().hex[:16]
        name2 = "m1test_" + uuid.uuid4().hex[:16]
        conn = admin_connect()
        try:
            with conn.cursor() as cur:
                for name in (name1, name2):
                    cur.execute(
                        f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
                    )
        finally:
            conn.close()
        try:
            config1 = self.config_for(name1)
            status = mysql_store.apply_migrations(config1)
            self.assertEqual(status.applied_versions, (1,))
            self.assertEqual(status.current_version, 1)
            self.assertEqual(
                status.to_dict(), {"applied_versions": [1], "current_version": 1}
            )
            expected_tables = {
                "schema_migration",
                "ingestion_attempt_budget",
                "ingestion_receipt",
                "ingestion_idempotency",
                "order_record",
                "audit_event",
                "outbox_event",
            }
            tables = {
                row[0]
                for row in self.query(
                    name1,
                    "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s",
                    (name1,),
                )
            }
            self.assertEqual(tables, expected_tables)
            for table in expected_tables:
                engine, collation = self.query(
                    name1,
                    "SELECT ENGINE, TABLE_COLLATION FROM information_schema.TABLES "
                    "WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
                    (name1, table),
                )[0]
                self.assertEqual(engine, "InnoDB", table)
                self.assertTrue(str(collation).startswith("utf8mb4"), table)
            columns = self.query(
                name1,
                "SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE, NUMERIC_PRECISION, NUMERIC_SCALE, "
                "DATETIME_PRECISION, COLLATION_NAME FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA=%s",
                (name1,),
            )
            for table, column, data_type, num_p, num_s, dt_p, collation in columns:
                if data_type in {"char", "varchar"}:
                    self.assertEqual(collation, "utf8mb4_bin", f"{table}.{column}")
                if data_type == "decimal":
                    self.assertEqual((num_p, num_s), (20, 4), f"{table}.{column}")
                if data_type == "datetime":
                    self.assertEqual(dt_p, 6, f"{table}.{column}")

            version_rows = self.query(
                name1,
                "SELECT version, name, checksum, applied_at FROM schema_migration",
            )
            self.assertEqual(len(version_rows), 1)
            version, name, checksum, applied_at = version_rows[0]
            self.assertEqual(version, 1)
            self.assertEqual(name, "v1_order_ingestion_schema")
            self.assertRegex(checksum, r"^[0-9a-f]{64}$")
            self.assert_recent_utc(applied_at, "schema_migration.applied_at")

            repeat = mysql_store.apply_migrations(config1)
            self.assertEqual(repeat.applied_versions, ())
            self.assertEqual(repeat.current_version, 1)
            self.assertEqual(
                len(self.query(name1, "SELECT * FROM schema_migration")), 1
            )

            config2 = self.config_for(name2)
            mysql_store.apply_migrations(config2)
            checksum2 = self.query(
                name2, "SELECT checksum FROM schema_migration WHERE version=1"
            )[0][0]
            self.assertEqual(checksum2, checksum)

            # checksum mismatch
            self.execute(
                name1, "UPDATE schema_migration SET checksum=%s WHERE version=1", ("0" * 64,)
            )
            with self.assertRaises(mysql_store.MigrationError) as ctx:
                mysql_store.apply_migrations(config1)
            self.assertEqual(ctx.exception.code, "MIGRATION_CHECKSUM_MISMATCH")
            tables_after = {
                row[0]
                for row in self.query(
                    name1,
                    "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s",
                    (name1,),
                )
            }
            self.assertEqual(tables_after, expected_tables)
            self.assertEqual(
                self.query(name1, "SELECT version, checksum FROM schema_migration"),
                ((1, "0" * 64),),
            )

            # restore checksum, then newer version in DB
            self.execute(
                name1,
                "UPDATE schema_migration SET checksum=%s WHERE version=1",
                (checksum,),
            )
            self.execute(
                name1,
                "INSERT INTO schema_migration (version, name, checksum, applied_at) "
                "VALUES (2, 'future', %s, UTC_TIMESTAMP(6))",
                ("c" * 64,),
            )
            with self.assertRaises(mysql_store.MigrationError) as ctx2:
                mysql_store.apply_migrations(config1)
            self.assertEqual(ctx2.exception.code, "MIGRATION_NEWER_THAN_CODE")
            self.assertEqual(
                sorted(r[0] for r in self.query(name1, "SELECT version FROM schema_migration")),
                [1, 2],
            )
            tables_after2 = {
                row[0]
                for row in self.query(
                    name1,
                    "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s",
                    (name1,),
                )
            }
            self.assertEqual(tables_after2, expected_tables)

            # connection failure maps to MIGRATION_FAILED without echoing password
            bad_pw = "SYN-WRONG-PASSWORD-DO-NOT-ECHO"
            bad_config = mysql_store.MySqlConnectionConfig(
                host=HOST,
                port=PORT,
                user=USER,
                password=bad_pw,
                database=name1,
                connect_timeout_ms=1000,
            )
            with self.assertRaises(mysql_store.MigrationError) as ctx3:
                mysql_store.apply_migrations(bad_config)
            self.assertEqual(ctx3.exception.code, "MIGRATION_FAILED")
            self.assertNotIn(bad_pw, repr(ctx3.exception))
            self.assertNotIn(bad_pw, str(ctx3.exception))

            with self.assertRaises(TypeError):
                mysql_store.apply_migrations(object())
            with self.assertRaises(TypeError):
                mysql_store.apply_migrations(
                    type("Cfg", (), {"host": HOST, "port": PORT, "user": USER, "password": PASSWORD,
                                     "database": name1, "connect_timeout_ms": 5000})()
                )
        finally:
            conn = admin_connect()
            try:
                with conn.cursor() as cur:
                    for name in (name1, name2):
                        cur.execute(f"DROP DATABASE IF EXISTS `{name}`")
            finally:
                conn.close()

    # M02 ---------------------------------------------------------------------
    def test_m02_schema_constraint_behavior(self) -> None:
        with self.fresh_database() as (_config, db):
            tenant = IDENTITY["tenant_id"]
            account = IDENTITY["account_id"]
            job = IDENTITY["job_id"]
            attempt = IDENTITY["attempt_id"]
            budget_ts = datetime(2026, 12, 1, 0, 0, 0)
            receipt_id = str(uuid.uuid4())

            def expect_error(sql, params, codes):
                with self.assertRaises(pymysql.err.MySQLError) as ctx:
                    self.execute(db, sql, params)
                self.assertIn(ctx.exception.args[0], codes)

            base_receipt = dict(
                tenant=tenant,
                account=account,
                job=job,
                attempt=attempt,
                batch="SYN-BATCH-001",
                receipt_id=receipt_id,
            )
            self.insert_receipt_row(db, **base_receipt)

            # CHECK / NOT NULL / UNIQUE on ingestion_receipt
            expect_error(
                "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
                "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, request_sha256, "
                "inserted_count, updated_count, unchanged_count, accepted_count, rejected_count, confirmed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), tenant, account, "demo-commerce", "SYN-SHOP-001", job, attempt,
                 "B-entity", "product", "a" * 64, "b" * 64, 1, 0, 0, 1, 0, budget_ts),
                {3819},
            )
            expect_error(
                "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
                "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, request_sha256, "
                "inserted_count, updated_count, unchanged_count, accepted_count, rejected_count, confirmed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), tenant, account, "demo-commerce", "SYN-SHOP-001", job, attempt,
                 "B-rejected", "order", "a" * 64, "b" * 64, 1, 0, 0, 1, 1, budget_ts),
                {3819},
            )
            expect_error(
                "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
                "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, request_sha256, "
                "inserted_count, updated_count, unchanged_count, accepted_count, rejected_count, confirmed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), tenant, account, "demo-commerce", "SYN-SHOP-001", job, attempt,
                 "B-mismatch", "order", "a" * 64, "b" * 64, 1, 0, 0, 2, 0, budget_ts),
                {3819},
            )
            expect_error(
                "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
                "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, request_sha256, "
                "inserted_count, updated_count, unchanged_count, accepted_count, rejected_count, confirmed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), tenant, account, "demo-commerce", "SYN-SHOP-001", job, attempt,
                 "B-negative", "order", "a" * 64, "b" * 64, -1, 1, 0, 0, 0, budget_ts),
                {3819},
            )
            expect_error(
                "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
                "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, request_sha256, "
                "inserted_count, updated_count, unchanged_count, accepted_count, rejected_count, confirmed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), tenant, account, "demo-commerce", "SYN-SHOP-001", job, attempt,
                 "B-entity-null", None, "a" * 64, "b" * 64, 1, 0, 0, 1, 0, budget_ts),
                {1048},
            )
            expect_error(
                "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
                "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, request_sha256, "
                "inserted_count, updated_count, unchanged_count, accepted_count, rejected_count, confirmed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), tenant, account, "demo-commerce", "SYN-SHOP-001", job, attempt,
                 "B-rejected-null", "order", "a" * 64, "b" * 64, 1, 0, 0, 1, None, budget_ts),
                {1048},
            )
            expect_error(
                "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
                "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, request_sha256, "
                "inserted_count, updated_count, unchanged_count, accepted_count, rejected_count, confirmed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), tenant, account, "demo-commerce", "SYN-SHOP-001", job, attempt,
                 "B-accepted-null", "order", "a" * 64, "b" * 64, 1, 0, 0, None, 0, budget_ts),
                {1048},
            )
            expect_error(
                "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
                "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, request_sha256, "
                "inserted_count, updated_count, unchanged_count, accepted_count, rejected_count, confirmed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), tenant, account, "demo-commerce", "SYN-SHOP-001", job, attempt,
                 "SYN-BATCH-001", "order", "a" * 64, "b" * 64, 1, 0, 0, 1, 0, budget_ts),
                {1062},
            )
            expect_error(
                "INSERT INTO ingestion_receipt (receipt_id, tenant_id, account_id, platform, "
                "shop_external_id, job_id, attempt_id, batch_id, entity, content_sha256, request_sha256, "
                "inserted_count, updated_count, unchanged_count, accepted_count, rejected_count, confirmed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (receipt_id, tenant, account, "demo-commerce", "SYN-SHOP-001", job, attempt,
                 "B-dup-pk", "order", "a" * 64, "b" * 64, 1, 0, 0, 1, 0, budget_ts),
                {1062},
            )

            # budget constraints
            self.insert_budget(db, tenant, attempt, 0)
            for value, code in ((-1, 3819), (1001, 3819), (None, 1048)):
                expect_error(
                    "UPDATE ingestion_attempt_budget SET receipt_count=%s WHERE tenant_id=%s AND attempt_id=%s",
                    (value, tenant, attempt),
                    {code},
                )
            expect_error(
                "INSERT INTO ingestion_attempt_budget (tenant_id, attempt_id, receipt_count, updated_at) "
                "VALUES (%s,%s,%s,%s)",
                (None, str(uuid.uuid4()), 0, budget_ts),
                {1048},
            )

            # order_record constraints
            order_sql = (
                "INSERT INTO order_record (tenant_id, account_id, external_id, platform, shop_external_id, "
                "status, total_amount, currency, source_created_at, source_created_at_raw, source_updated_at, "
                "source_updated_at_raw, source_timezone, provenance, updated_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
            )
            expect_error(
                order_sql,
                (tenant, account, "SYN-NEG", "demo-commerce", "SYN-SHOP-001", "paid", Decimal("-1.0000"),
                 "CNY", budget_ts, "raw", budget_ts, "raw", "Asia/Shanghai", "{}", budget_ts),
                {3819},
            )
            expect_error(
                order_sql,
                (tenant, account, "SYN-NULL-AMT", "demo-commerce", "SYN-SHOP-001", "paid", None,
                 "CNY", budget_ts, "raw", budget_ts, "raw", "Asia/Shanghai", "{}", budget_ts),
                {1048},
            )

            # idempotency constraints / FK
            idem_sql = (
                "INSERT INTO ingestion_idempotency (tenant_id, scope, idempotency_key, request_sha256, "
                "receipt_id, created_at) VALUES (%s,%s,%s,%s,%s,%s)"
            )
            expect_error(
                idem_sql,
                (tenant, None, "KEY-NULL-SCOPE", "a" * 64, receipt_id, budget_ts),
                {1048},
            )
            expect_error(
                idem_sql,
                (tenant, "order_ingestion", "KEY-ORPHAN", "a" * 64, str(uuid.uuid4()), budget_ts),
                {1452},
            )
            expect_error(
                idem_sql,
                (tenant, "order_ingestion", "KEY-NULL-RECEIPT", "a" * 64, None, budget_ts),
                {1048},
            )
            self.execute(
                db,
                "INSERT INTO ingestion_idempotency (tenant_id, scope, idempotency_key, request_sha256, "
                "receipt_id, created_at) VALUES (%s,%s,%s,%s,%s,%s)",
                (tenant, "order_ingestion", "KEY-DUP", "a" * 64, receipt_id, budget_ts),
            )
            expect_error(
                idem_sql,
                (tenant, "order_ingestion", "KEY-DUP", "c" * 64, receipt_id, budget_ts),
                {1062},
            )

    # M03 ---------------------------------------------------------------------
    def test_m03_first_ingest_baseline(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            context = make_context(key="KEY-0001")
            orders = baseline_orders(context)
            before = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=10)
            result = self.ingest(store, context, orders)
            after = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=30)

            self.assertEqual(result.status, "succeeded")
            self.assertIsNone(result.error_code)
            self.assertIs(result.created_new_receipt, True)
            receipt = result.receipt
            self.assertIs(type(receipt), ingestion.IngestionReceipt)
            receipt_dict = receipt.to_dict()
            self.assertEqual(
                set(receipt_dict),
                {
                    "receipt_id",
                    "batch_id",
                    "entity",
                    "inserted_count",
                    "updated_count",
                    "unchanged_count",
                    "accepted_count",
                },
            )
            self.assertEqual(receipt_dict["batch_id"], "SYN-BATCH-001")
            self.assertEqual(receipt_dict["entity"], "order")
            self.assertEqual(receipt_dict["inserted_count"], FIRST_RUN["inserted_count"])
            self.assertEqual(receipt_dict["updated_count"], FIRST_RUN["updated_count"])
            self.assertEqual(receipt_dict["unchanged_count"], FIRST_RUN["unchanged_count"])
            self.assertEqual(receipt_dict["accepted_count"], FIRST_RUN["accepted_count"])
            parsed_uuid = uuid.UUID(receipt_dict["receipt_id"])
            self.assertEqual(str(parsed_uuid), receipt_dict["receipt_id"])
            self.assertEqual(parsed_uuid.version, 4)
            self.assertEqual(
                result.to_dict(),
                {
                    "status": "succeeded",
                    "error_code": None,
                    "created_new_receipt": True,
                    "receipt": receipt_dict,
                },
            )
            self.assertEqual(
                repr(result),
                "IngestionResult(status='succeeded', error_code=None, created_new_receipt=True)",
            )

            # order_record rows
            rows = self.query(
                db,
                "SELECT tenant_id, account_id, external_id, status, total_amount, currency, "
                "source_created_at, source_created_at_raw, source_updated_at, source_updated_at_raw, "
                "source_timezone, provenance, updated_at FROM order_record ORDER BY external_id",
            )
            self.assertEqual(len(rows), FIRST_RUN["stored_row_count"])
            expected_rows = sorted(BASELINE_EXPECTED, key=lambda row: row["external_id"])
            for row, expected in zip(rows, expected_rows):
                self.assertEqual(row[0], expected["tenant_id"])
                self.assertEqual(row[1], expected["account_id"])
                self.assertEqual(row[2], expected["external_id"])
                self.assertEqual(row[3], expected["status"])
                self.assertEqual(row[4], Decimal(expected["total_amount"]))
                self.assertEqual(row[5], expected["currency"])
                self.assertEqual(row[6], parse_utc(expected["source_created_at"]).replace(tzinfo=None))
                self.assertEqual(row[7], expected["source_created_at_raw"])
                self.assertEqual(row[8], parse_utc(expected["source_updated_at"]).replace(tzinfo=None))
                self.assertEqual(row[9], expected["source_updated_at_raw"])
                self.assertEqual(row[10], expected["source_timezone"])
                self.assertEqual(json.loads(row[11]), expected["provenance"])
                self.assertGreaterEqual(row[12], before)
                self.assertLessEqual(row[12], after)

            # receipt row
            receipt_rows = self.query(
                db,
                "SELECT receipt_id, tenant_id, account_id, platform, shop_external_id, job_id, attempt_id, "
                "batch_id, entity, content_sha256, request_sha256, inserted_count, updated_count, "
                "unchanged_count, accepted_count, rejected_count, confirmed_at FROM ingestion_receipt",
            )
            self.assertEqual(len(receipt_rows), 1)
            r = receipt_rows[0]
            self.assertEqual(r[0], receipt_dict["receipt_id"])
            self.assertEqual(r[1], IDENTITY["tenant_id"])
            self.assertEqual(r[2], IDENTITY["account_id"])
            self.assertEqual(r[3], IDENTITY["platform"])
            self.assertEqual(r[4], IDENTITY["shop_external_id"])
            self.assertEqual(r[5], IDENTITY["job_id"])
            self.assertEqual(r[6], IDENTITY["attempt_id"])
            self.assertEqual(r[7], IDENTITY["batch_id"])
            self.assertEqual(r[8], "order")
            self.assertEqual(r[9], CONTENT_SHA256)
            self.assertEqual(r[10], REQUEST_SHA256)
            self.assertEqual((r[11], r[12], r[13], r[14], r[15]), (3, 0, 0, 3, 0))
            self.assert_recent_utc(r[16], "confirmed_at")

            # idempotency row
            idem = self.query(
                db,
                "SELECT tenant_id, scope, idempotency_key, request_sha256, receipt_id, created_at "
                "FROM ingestion_idempotency",
            )
            self.assertEqual(len(idem), 1)
            self.assertEqual(
                idem[0][:5],
                (
                    IDENTITY["tenant_id"],
                    "order_ingestion",
                    "KEY-0001",
                    REQUEST_SHA256,
                    receipt_dict["receipt_id"],
                ),
            )
            self.assert_recent_utc(idem[0][5], "idempotency.created_at")

            # budget row
            budget = self.query(
                db,
                "SELECT tenant_id, attempt_id, receipt_count, updated_at FROM ingestion_attempt_budget",
            )
            self.assertEqual(len(budget), 1)
            self.assertEqual(budget[0][:3], (IDENTITY["tenant_id"], IDENTITY["attempt_id"], 1))
            self.assert_recent_utc(budget[0][3], "budget.updated_at")

            # audit row
            audit = self.query(
                db,
                "SELECT audit_id, tenant_id, action, target, result, request_id, created_at, reason, evidence_ref "
                "FROM audit_event",
            )
            self.assertEqual(len(audit), 1)
            a = audit[0]
            self.assertRegex(a[0], r"^[0-9a-f-]{36}$")
            self.assertEqual(uuid.UUID(a[0]).version, 4)
            self.assertNotEqual(a[0], receipt_dict["receipt_id"])
            self.assertEqual(a[1], IDENTITY["tenant_id"])
            self.assertEqual(a[2], "ingestion.order_batch.committed")
            self.assertEqual(a[3], receipt_dict["receipt_id"])
            self.assertEqual(a[4], "succeeded")
            self.assertEqual(a[5], REQUEST_SHA256)
            self.assert_recent_utc(a[6], "audit.created_at")
            self.assertIsNone(a[7])
            self.assertEqual(a[8], receipt_dict["receipt_id"])

            # outbox row
            outbox = self.query(
                db,
                "SELECT event_id, tenant_id, aggregate_id, event_type, event_version, payload, attempts, "
                "next_attempt_at, published_at, created_at FROM outbox_event",
            )
            self.assertEqual(len(outbox), 1)
            o = outbox[0]
            self.assertRegex(o[0], r"^[0-9a-f-]{36}$")
            self.assertEqual(uuid.UUID(o[0]).version, 4)
            self.assertNotEqual(o[0], receipt_dict["receipt_id"])
            self.assertNotEqual(o[0], a[0])
            self.assertEqual(o[1], IDENTITY["tenant_id"])
            self.assertEqual(o[2], receipt_dict["receipt_id"])
            self.assertEqual(o[3], "ingestion.order_batch.committed")
            self.assertEqual(o[4], 1)
            self.assertEqual(
                json.loads(o[5]),
                {
                    "receipt_id": receipt_dict["receipt_id"],
                    "batch_id": "SYN-BATCH-001",
                    "entity": "order",
                    "inserted_count": 3,
                    "updated_count": 0,
                    "unchanged_count": 0,
                    "accepted_count": 3,
                    "tenant_id": IDENTITY["tenant_id"],
                    "attempt_id": IDENTITY["attempt_id"],
                },
            )
            self.assertEqual(o[6], 0)
            self.assert_recent_utc(o[7], "outbox.next_attempt_at")
            self.assertIsNone(o[8])
            self.assert_recent_utc(o[9], "outbox.created_at")
            self.assertEqual(o[7], o[9])

    # M04 ---------------------------------------------------------------------
    def test_m04_replay_same_key_same_content(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            context = make_context(key="KEY-0001")
            orders = baseline_orders(context)
            first = self.ingest(store, context, orders)
            self.assertEqual(first.status, "succeeded")
            snapshot = self.snapshot(db)

            second = self.ingest(store, context, orders)
            self.assertEqual(second.status, "succeeded")
            self.assertIs(second.created_new_receipt, False)
            self.assertEqual(second.receipt.to_dict(), first.receipt.to_dict())
            self.assertEqual(self.snapshot(db), snapshot)

    # M05 ---------------------------------------------------------------------
    def test_m05_same_key_different_content(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            context = make_context(key="KEY-0001")
            orders = baseline_orders(context)
            self.assertEqual(self.ingest(store, context, orders).status, "succeeded")
            snapshot = self.snapshot(db)

            changed_ctx = make_context(
                batch="SYN-BATCH-002", observed_at="2026-12-02T02:00:00Z", key="KEY-0001"
            )
            changed_orders = (
                make_order(
                    BASELINE_EXPECTED[0],
                    changed_ctx,
                    status="refunded",
                    source_updated_at=parse_utc("2026-12-02T02:00:00Z"),
                    source_updated_at_raw="2026-12-02T10:00:00+08:00",
                ),
                make_order(BASELINE_EXPECTED[1], changed_ctx),
                make_order(BASELINE_EXPECTED[2], changed_ctx),
            )
            conflict = self.ingest(store, changed_ctx, changed_orders)
            self.assertEqual(conflict.status, "failed")
            self.assertEqual(conflict.error_code, "IDEMPOTENCY_CONFLICT")
            self.assertIsNone(conflict.receipt)
            self.assertIs(conflict.created_new_receipt, False)
            self.assertEqual(self.snapshot(db), snapshot)

    # M06 ---------------------------------------------------------------------
    def test_m06_same_batch_new_key_reuse(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            context = make_context(key="KEY-0001")
            orders = baseline_orders(context)
            first = self.ingest(store, context, orders)
            self.assertEqual(first.status, "succeeded")
            snapshot = self.snapshot(db)

            reuse_ctx = make_context(key="KEY-0002")
            reuse = self.ingest(store, reuse_ctx, baseline_orders(reuse_ctx))
            self.assertEqual(reuse.status, "succeeded")
            self.assertIs(reuse.created_new_receipt, False)
            self.assertEqual(reuse.receipt.to_dict(), first.receipt.to_dict())

            after = self.snapshot(db)
            for table in (
                "ingestion_attempt_budget",
                "ingestion_receipt",
                "order_record",
                "audit_event",
                "outbox_event",
            ):
                self.assertEqual(after[table], snapshot[table], table)
            idem_before = snapshot["ingestion_idempotency"]
            idem_after = after["ingestion_idempotency"]
            self.assertEqual(len(idem_before), 1)
            self.assertEqual(len(idem_after), 2)
            self.assertEqual(idem_after[0], idem_before[0])
            new_row = idem_after[1]
            self.assertEqual(
                new_row[:5],
                (
                    IDENTITY["tenant_id"],
                    "order_ingestion",
                    "KEY-0002",
                    REQUEST_SHA256,
                    first.receipt.receipt_id,
                ),
            )
            self.assert_recent_utc(new_row[5], "reuse idempotency.created_at")

    # M07 ---------------------------------------------------------------------
    def test_m07_same_batch_conflicts(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            context = make_context(key="KEY-0001")
            orders = baseline_orders(context)
            self.assertEqual(self.ingest(store, context, orders).status, "succeeded")
            snapshot = self.snapshot(db)

            # same batch, new key, different content
            diff_ctx = make_context(key="KEY-0003")
            diff_orders = tuple(
                make_order(
                    exp,
                    diff_ctx,
                    **({"status": "canceled"} if exp["external_id"] == "SYN-O-001" else {}),
                )
                for exp in BASELINE_EXPECTED
            )
            conflict = self.ingest(store, diff_ctx, diff_orders)
            self.assertEqual(conflict.status, "failed")
            self.assertEqual(conflict.error_code, "BATCH_CONFLICT")
            self.assertIsNone(conflict.receipt)
            self.assertEqual(self.snapshot(db), snapshot)

            # same batch, new key, different account attribution
            other_account = str(uuid.uuid4())
            attr_ctx = make_context(account=other_account, key="KEY-0004")
            attr_orders = tuple(make_order(exp, attr_ctx) for exp in BASELINE_EXPECTED)
            conflict2 = self.ingest(store, attr_ctx, attr_orders)
            self.assertEqual(conflict2.status, "failed")
            self.assertEqual(conflict2.error_code, "BATCH_CONFLICT")
            self.assertEqual(self.snapshot(db), snapshot)

    # M08 ---------------------------------------------------------------------
    def test_m08_cross_tenant_and_account_isolation(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            base_ctx = make_context(key="KEY-0001")
            self.assertEqual(self.ingest(store, base_ctx, baseline_orders(base_ctx)).status, "succeeded")

            other_tenant = "77777777-7777-4777-8777-777777777777"
            tenant_ctx = make_context(tenant=other_tenant, key="KEY-TENANT")
            tenant_result = self.ingest(store, tenant_ctx, baseline_orders(tenant_ctx))
            self.assertEqual(tenant_result.status, "succeeded")
            self.assertIs(tenant_result.created_new_receipt, True)
            self.assertEqual(tenant_result.receipt.inserted_count, 3)
            self.assertEqual(
                len(
                    self.query(
                        db,
                        "SELECT * FROM order_record WHERE tenant_id=%s AND account_id=%s",
                        (other_tenant, IDENTITY["account_id"]),
                    )
                ),
                3,
            )
            self.assertEqual(
                self.query(
                    db,
                    "SELECT receipt_count FROM ingestion_attempt_budget WHERE tenant_id=%s AND attempt_id=%s",
                    (other_tenant, IDENTITY["attempt_id"]),
                ),
                ((1,),),
            )
            self.assertEqual(
                len(
                    self.query(
                        db,
                        "SELECT * FROM order_record WHERE tenant_id=%s",
                        (IDENTITY["tenant_id"],),
                    )
                ),
                3,
            )

            other_account = "88888888-8888-4888-8888-888888888888"
            account_ctx = make_context(
                account=other_account, batch="SYN-BATCH-002", key="KEY-ACCOUNT"
            )
            account_result = self.ingest(store, account_ctx, baseline_orders(account_ctx))
            self.assertEqual(account_result.status, "succeeded")
            self.assertEqual(account_result.receipt.inserted_count, 3)
            self.assertEqual(
                len(
                    self.query(
                        db,
                        "SELECT * FROM order_record WHERE tenant_id=%s AND account_id=%s",
                        (IDENTITY["tenant_id"], other_account),
                    )
                ),
                3,
            )
            self.assertEqual(
                self.query(
                    db,
                    "SELECT receipt_count FROM ingestion_attempt_budget WHERE tenant_id=%s AND attempt_id=%s",
                    (IDENTITY["tenant_id"], IDENTITY["attempt_id"]),
                ),
                ((2,),),
            )

    # M09 ---------------------------------------------------------------------
    def test_m09_cross_shop_and_platform_conflicts(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            base_ctx = make_context(key="KEY-0001")
            self.assertEqual(self.ingest(store, base_ctx, baseline_orders(base_ctx)).status, "succeeded")
            snapshot = self.snapshot(db)

            shop_ctx = make_context(
                shop="SYN-SHOP-002", batch="SYN-BATCH-002", key="KEY-0002"
            )
            shop_result = self.ingest(store, shop_ctx, baseline_orders(shop_ctx))
            self.assertEqual(shop_result.status, "failed")
            self.assertEqual(shop_result.error_code, "DATA_VERSION_CONFLICT")
            self.assertIsNone(shop_result.receipt)
            self.assertEqual(self.snapshot(db), snapshot)

            platform_ctx = make_context(
                platform="demo-commerce-2", batch="SYN-BATCH-003", key="KEY-0003"
            )
            platform_result = self.ingest(store, platform_ctx, baseline_orders(platform_ctx))
            self.assertEqual(platform_result.status, "failed")
            self.assertEqual(platform_result.error_code, "DATA_VERSION_CONFLICT")
            self.assertEqual(self.snapshot(db), snapshot)

    # M10 ---------------------------------------------------------------------
    def test_m10_newer_version_updates(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            base_ctx = make_context(key="KEY-0001")
            self.assertEqual(self.ingest(store, base_ctx, baseline_orders(base_ctx)).status, "succeeded")
            old_updated = self.query(
                db, "SELECT updated_at FROM order_record WHERE external_id='SYN-O-001'"
            )[0][0]

            new_ctx = make_context(
                attempt="99999999-9999-4999-8999-999999999999",
                batch="SYN-BATCH-002",
                observed_at="2026-12-02T03:00:00Z",
                key="KEY-0002",
            )
            newer_order = make_order(
                BASELINE_EXPECTED[0],
                new_ctx,
                page=2,
                status="refunded",
                total_amount=Decimal("12.3100"),
                source_updated_at=parse_utc("2026-12-02T02:00:00Z"),
                source_updated_at_raw="2026-12-02T10:00:00+08:00",
            )
            result = self.ingest(store, new_ctx, (newer_order,))
            self.assertEqual(result.status, "succeeded")
            self.assertIs(result.created_new_receipt, True)
            self.assertEqual(result.receipt.inserted_count, 0)
            self.assertEqual(result.receipt.updated_count, 1)
            self.assertEqual(result.receipt.unchanged_count, 0)
            self.assertEqual(result.receipt.accepted_count, 1)

            row = self.query(
                db,
                "SELECT status, total_amount, source_updated_at, source_updated_at_raw, provenance, updated_at "
                "FROM order_record WHERE tenant_id=%s AND account_id=%s AND external_id='SYN-O-001'",
                (IDENTITY["tenant_id"], IDENTITY["account_id"]),
            )[0]
            self.assertEqual(row[0], "refunded")
            self.assertEqual(row[1], Decimal("12.3100"))
            self.assertEqual(row[2], parse_utc("2026-12-02T02:00:00Z").replace(tzinfo=None))
            self.assertEqual(row[3], "2026-12-02T10:00:00+08:00")
            prov = json.loads(row[4])
            self.assertEqual(prov["attempt_id"], new_ctx.attempt_id.__str__())
            self.assertEqual(prov["batch_id"], "SYN-BATCH-002")
            self.assertEqual(prov["page"], 2)
            self.assertGreater(row[5], old_updated)

    # M11 ---------------------------------------------------------------------
    def test_m11_repeat_run_same_version_unchanged(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            base_ctx = make_context(key="KEY-0001")
            first = self.ingest(store, base_ctx, baseline_orders(base_ctx))
            self.assertEqual(first.status, "succeeded")
            self.assertEqual(first.receipt.inserted_count, 3)
            old_rows = {
                row[0]: row
                for row in self.query(
                    db,
                    "SELECT external_id, status, total_amount, currency, source_created_at, "
                    "source_created_at_raw, source_updated_at, source_updated_at_raw, source_timezone, "
                    "updated_at FROM order_record",
                )
            }

            repeat_ctx = make_context(
                job=REPEAT_RUN["job_id"],
                attempt=REPEAT_RUN["attempt_id"],
                batch=REPEAT_RUN["batch_id"],
                observed_at=REPEAT_RUN["observed_at"],
                key="KEY-0002",
            )
            expected_pages = {
                row["external_id"]: row["page"] for row in REPEAT_RUN["expected_latest_provenance"]
            }
            repeat_orders = tuple(
                make_order(
                    exp,
                    repeat_ctx,
                    page=expected_pages[exp["external_id"]],
                    fixture_id="controlled-orders-v1",
                    case_id="baseline",
                )
                for exp in BASELINE_EXPECTED
            )
            result = self.ingest(store, repeat_ctx, repeat_orders)
            self.assertEqual(result.status, "succeeded")
            self.assertIs(result.created_new_receipt, True)
            self.assertEqual(result.receipt.inserted_count, REPEAT_RUN["inserted_count"])
            self.assertEqual(result.receipt.updated_count, REPEAT_RUN["updated_count"])
            self.assertEqual(result.receipt.unchanged_count, REPEAT_RUN["unchanged_count"])
            self.assertEqual(result.receipt.accepted_count, REPEAT_RUN["accepted_count"])
            self.assertEqual(
                len(self.query(db, "SELECT * FROM order_record")),
                REPEAT_RUN["stored_row_count"],
            )
            self.assertEqual(
                self.query(
                    db,
                    "SELECT rejected_count FROM ingestion_receipt WHERE receipt_id=%s",
                    (result.receipt.receipt_id,),
                ),
                ((0,),),
            )

            latest = {
                row["external_id"]: row for row in REPEAT_RUN["expected_latest_provenance"]
            }
            rows = {
                row[0]: row
                for row in self.query(
                    db,
                    "SELECT external_id, status, total_amount, currency, source_created_at, "
                    "source_created_at_raw, source_updated_at, source_updated_at_raw, source_timezone, "
                    "provenance, updated_at FROM order_record",
                )
            }
            for external_id, expected in latest.items():
                row = rows[external_id]
                old = old_rows[external_id]
                self.assertEqual(row[1:9], old[1:9], external_id)
                prov = json.loads(row[9])
                for field in ("job_id", "attempt_id", "batch_id", "observed_at", "page"):
                    self.assertEqual(prov[field], expected[field], f"{external_id}.{field}")
                self.assertEqual(prov["platform"], "demo-commerce")
                self.assertEqual(prov["shop_external_id"], "SYN-SHOP-001")
                self.assertEqual(prov["fixture_id"], "controlled-orders-v1")
                self.assertEqual(prov["case_id"], "baseline")
                self.assertGreater(row[10], old[9], external_id)

            self.assertEqual(
                self.query(
                    db,
                    "SELECT receipt_count FROM ingestion_attempt_budget WHERE tenant_id=%s AND attempt_id=%s",
                    (IDENTITY["tenant_id"], REPEAT_RUN["attempt_id"]),
                ),
                ((1,),),
            )
            self.assertEqual(
                self.query(
                    db,
                    "SELECT COUNT(*) FROM ingestion_receipt WHERE tenant_id=%s AND attempt_id=%s",
                    (IDENTITY["tenant_id"], REPEAT_RUN["attempt_id"]),
                ),
                ((1,),),
            )
            self.assertEqual(
                self.query(
                    db,
                    "SELECT COUNT(*) FROM ingestion_idempotency WHERE idempotency_key='KEY-0002'",
                ),
                ((1,),),
            )
            self.assertEqual(
                self.query(db, "SELECT COUNT(*) FROM audit_event WHERE tenant_id=%s", (IDENTITY["tenant_id"],)),
                ((2,),),
            )
            self.assertEqual(
                self.query(db, "SELECT COUNT(*) FROM outbox_event WHERE tenant_id=%s", (IDENTITY["tenant_id"],)),
                ((2,),),
            )

    # M12 ---------------------------------------------------------------------
    def test_m12_same_version_different_content_conflict(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            base_ctx = make_context(key="KEY-0001")
            self.assertEqual(self.ingest(store, base_ctx, baseline_orders(base_ctx)).status, "succeeded")
            snapshot = self.snapshot(db)

            ctx = make_context(
                attempt="99999999-9999-4999-8999-999999999999",
                batch="SYN-BATCH-002",
                observed_at="2026-12-02T03:00:00Z",
                key="KEY-0002",
            )
            conflicting = make_order(BASELINE_EXPECTED[0], ctx, status="canceled")
            result = self.ingest(store, ctx, (conflicting,))
            self.assertEqual(result.status, "failed")
            self.assertEqual(result.error_code, "DATA_VERSION_CONFLICT")
            self.assertIsNone(result.receipt)
            self.assertEqual(self.snapshot(db), snapshot)
            self.assertEqual(
                self.query(
                    db,
                    "SELECT COUNT(*) FROM ingestion_attempt_budget WHERE attempt_id=%s",
                    (ctx.attempt_id.__str__(),),
                ),
                ((0,),),
            )

    # M13 ---------------------------------------------------------------------
    def test_m13_older_version_unchanged_no_overwrite(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            base_ctx = make_context(key="KEY-0001")
            self.assertEqual(self.ingest(store, base_ctx, baseline_orders(base_ctx)).status, "succeeded")
            old_updated = self.query(
                db, "SELECT updated_at FROM order_record WHERE external_id='SYN-O-001'"
            )[0][0]

            old_ctx = make_context(
                attempt="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
                batch="SYN-BATCH-002",
                observed_at="2026-12-02T04:00:00Z",
                key="KEY-0002",
            )
            older = make_order(
                BASELINE_EXPECTED[0],
                old_ctx,
                page=2,
                status="refunded",
                total_amount=Decimal("99.9900"),
                source_updated_at=parse_utc("2026-11-29T01:20:00Z"),
                source_updated_at_raw="2026-11-29T09:20:00+08:00",
            )
            result = self.ingest(store, old_ctx, (older,))
            self.assertEqual(result.status, "succeeded")
            self.assertIs(result.created_new_receipt, True)
            self.assertEqual(result.receipt.inserted_count, 0)
            self.assertEqual(result.receipt.updated_count, 0)
            self.assertEqual(result.receipt.unchanged_count, 1)
            self.assertEqual(result.receipt.accepted_count, 1)

            row = self.query(
                db,
                "SELECT status, total_amount, source_created_at, source_created_at_raw, source_updated_at, "
                "source_updated_at_raw, source_timezone, provenance, updated_at FROM order_record "
                "WHERE external_id='SYN-O-001'",
            )[0]
            expected = BASELINE_EXPECTED[0]
            self.assertEqual(row[0], expected["status"])
            self.assertEqual(row[1], Decimal(expected["total_amount"]))
            self.assertEqual(row[2], parse_utc(expected["source_created_at"]).replace(tzinfo=None))
            self.assertEqual(row[3], expected["source_created_at_raw"])
            self.assertEqual(row[4], parse_utc(expected["source_updated_at"]).replace(tzinfo=None))
            self.assertEqual(row[5], expected["source_updated_at_raw"])
            self.assertEqual(row[6], expected["source_timezone"])
            prov = json.loads(row[7])
            self.assertEqual(prov["attempt_id"], old_ctx.attempt_id.__str__())
            self.assertEqual(prov["batch_id"], "SYN-BATCH-002")
            self.assertEqual(prov["page"], 2)
            self.assertGreater(row[8], old_updated)

            self.assertEqual(
                self.query(
                    db,
                    "SELECT receipt_count FROM ingestion_attempt_budget WHERE attempt_id=%s",
                    (old_ctx.attempt_id.__str__(),),
                ),
                ((1,),),
            )

    # M14 ---------------------------------------------------------------------
    def test_m14_receipt_budget_boundaries(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            attempt_a = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
            self.seed_receipts(
                db,
                tenant=IDENTITY["tenant_id"],
                account=IDENTITY["account_id"],
                job=IDENTITY["job_id"],
                attempt=attempt_a,
                count=999,
            )
            ctx = make_context(attempt=attempt_a, key="KEY-1000")
            orders = baseline_orders(ctx)
            result = self.ingest(store, ctx, orders)
            self.assertEqual(result.status, "succeeded")
            self.assertIs(result.created_new_receipt, True)
            self.assertEqual(result.receipt.inserted_count, 3)
            self.assertEqual(
                self.query(
                    db,
                    "SELECT receipt_count FROM ingestion_attempt_budget WHERE attempt_id=%s",
                    (attempt_a,),
                ),
                ((1000,),),
            )
            self.assertEqual(
                self.query(
                    db,
                    "SELECT COUNT(*) FROM ingestion_receipt WHERE tenant_id=%s AND attempt_id=%s",
                    (IDENTITY["tenant_id"], attempt_a),
                ),
                ((1000,),),
            )
            snapshot = self.snapshot(db)

            # new batch at full budget
            over_ctx = make_context(
                attempt=attempt_a, batch="SYN-BATCH-002", key="KEY-1001"
            )
            over_result = self.ingest(store, over_ctx, baseline_orders(over_ctx))
            self.assertEqual(over_result.status, "failed")
            self.assertEqual(over_result.error_code, "RECEIPT_BUDGET_EXCEEDED")
            self.assertIsNone(over_result.receipt)
            self.assertEqual(self.snapshot(db), snapshot)

            # replay same key at full budget
            replay = self.ingest(store, ctx, orders)
            self.assertEqual(replay.status, "succeeded")
            self.assertIs(replay.created_new_receipt, False)
            self.assertEqual(replay.receipt.to_dict(), result.receipt.to_dict())
            self.assertEqual(self.snapshot(db), snapshot)

            # same batch new key reuse at full budget
            reuse_ctx = make_context(attempt=attempt_a, key="KEY-1002")
            reuse = self.ingest(store, reuse_ctx, baseline_orders(reuse_ctx))
            self.assertEqual(reuse.status, "succeeded")
            self.assertIs(reuse.created_new_receipt, False)
            self.assertEqual(reuse.receipt.to_dict(), result.receipt.to_dict())
            after_reuse = self.snapshot(db)
            self.assertEqual(after_reuse["ingestion_receipt"], snapshot["ingestion_receipt"])
            self.assertEqual(after_reuse["ingestion_attempt_budget"], snapshot["ingestion_attempt_budget"])
            self.assertEqual(after_reuse["audit_event"], snapshot["audit_event"])
            self.assertEqual(after_reuse["outbox_event"], snapshot["outbox_event"])
            self.assertEqual(after_reuse["order_record"], snapshot["order_record"])
            self.assertEqual(
                len(after_reuse["ingestion_idempotency"]),
                len(snapshot["ingestion_idempotency"]) + 1,
            )

            # new attempt has independent budget starting from 0 -> 1
            attempt_b = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
            ctx_b = make_context(attempt=attempt_b, key="KEY-2000")
            result_b = self.ingest(store, ctx_b, baseline_orders(ctx_b))
            self.assertEqual(result_b.status, "succeeded")
            self.assertIs(result_b.created_new_receipt, True)
            self.assertEqual(result_b.receipt.inserted_count, 0)
            self.assertEqual(result_b.receipt.unchanged_count, 3)
            self.assertEqual(result_b.receipt.accepted_count, 3)
            self.assertEqual(
                self.query(
                    db,
                    "SELECT receipt_count FROM ingestion_attempt_budget WHERE attempt_id=%s",
                    (attempt_b,),
                ),
                ((1,),),
            )

    # M15 ---------------------------------------------------------------------
    def test_m15_budget_inconsistency(self) -> None:
        # budget=1 but zero receipts
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            attempt = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
            self.insert_budget(db, IDENTITY["tenant_id"], attempt, 1)
            snapshot = self.snapshot(db)
            ctx = make_context(attempt=attempt, key="KEY-0001")
            result = self.ingest(store, ctx, baseline_orders(ctx))
            self.assertEqual(result.status, "failed")
            self.assertEqual(result.error_code, "INGESTION_STATE_INCONSISTENT")
            self.assertIsNone(result.receipt)
            self.assertIs(result.created_new_receipt, False)
            self.assertEqual(self.snapshot(db), snapshot)

        # budget=0 but one receipt exists
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            attempt = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"
            self.insert_receipt_row(
                db,
                tenant=IDENTITY["tenant_id"],
                account=IDENTITY["account_id"],
                job=IDENTITY["job_id"],
                attempt=attempt,
                batch="SEED-0000",
            )
            self.insert_budget(db, IDENTITY["tenant_id"], attempt, 0)
            snapshot = self.snapshot(db)
            ctx = make_context(attempt=attempt, batch="SYN-BATCH-002", key="KEY-0001")
            result = self.ingest(store, ctx, baseline_orders(ctx))
            self.assertEqual(result.status, "failed")
            self.assertEqual(result.error_code, "INGESTION_STATE_INCONSISTENT")
            self.assertEqual(self.snapshot(db), snapshot)

    # M16 ---------------------------------------------------------------------
    def test_m16_concurrency_same_batch_and_last_slot(self) -> None:
        for round_index in range(3):
            with self.subTest(scenario="same_batch", round=round_index):
                with self.fresh_database() as (config, _db):
                    store = mysql_store.MySqlIngestionStore(config)
                    ctx_a = make_context(key="KEY-A1")
                    ctx_b = make_context(key="KEY-A2")
                    orders_a = baseline_orders(ctx_a)
                    orders_b = baseline_orders(ctx_b)
                    outcomes = self.run_parallel(
                        [
                            lambda: self.ingest(store, ctx_a, orders_a),
                            lambda: self.ingest(store, ctx_b, orders_b),
                        ]
                    )
                    for status, payload in outcomes:
                        self.assertEqual(status, "ok", payload)
                    results = [payload for _s, payload in outcomes]
                    self.assertTrue(all(r.status == "succeeded" for r in results), results)
                    receipt_ids = {r.receipt.receipt_id for r in results}
                    self.assertEqual(len(receipt_ids), 1)
                    created_flags = sorted(r.created_new_receipt for r in results)
                    self.assertEqual(created_flags, [False, True])
                    db = config.database
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM ingestion_receipt"), ((1,),)
                    )
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM ingestion_attempt_budget"), ((1,),)
                    )
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM audit_event"), ((1,),)
                    )
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM outbox_event"), ((1,),)
                    )
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM ingestion_idempotency"), ((2,),)
                    )
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM order_record"), ((3,),)
                    )

            with self.subTest(scenario="last_budget_slot", round=round_index):
                with self.fresh_database() as (config, db):
                    store = mysql_store.MySqlIngestionStore(config)
                    attempt = "ffffffff-ffff-4fff-8fff-ffffffffffff"
                    self.seed_receipts(
                        db,
                        tenant=IDENTITY["tenant_id"],
                        account=IDENTITY["account_id"],
                        job=IDENTITY["job_id"],
                        attempt=attempt,
                        count=999,
                    )
                    ctx_a = make_context(attempt=attempt, batch="SYN-BATCH-A", key="KEY-A")
                    ctx_b = make_context(attempt=attempt, batch="SYN-BATCH-B", key="KEY-B")
                    orders_a = (make_order(BASELINE_EXPECTED[0], ctx_a),)
                    orders_b = (make_order(BASELINE_EXPECTED[1], ctx_b),)
                    outcomes = self.run_parallel(
                        [
                            lambda: self.ingest(store, ctx_a, orders_a),
                            lambda: self.ingest(store, ctx_b, orders_b),
                        ]
                    )
                    for status, payload in outcomes:
                        self.assertEqual(status, "ok", payload)
                    results = [payload for _s, payload in outcomes]
                    succeeded = [r for r in results if r.status == "succeeded"]
                    failed = [r for r in results if r.status == "failed"]
                    self.assertEqual(len(succeeded), 1, results)
                    self.assertEqual(len(failed), 1, results)
                    self.assertIs(succeeded[0].created_new_receipt, True)
                    self.assertEqual(failed[0].error_code, "RECEIPT_BUDGET_EXCEEDED")
                    self.assertIsNone(failed[0].receipt)
                    self.assertEqual(
                        self.query(
                            db,
                            "SELECT receipt_count FROM ingestion_attempt_budget WHERE attempt_id=%s",
                            (attempt,),
                        ),
                        ((1000,),),
                    )
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM ingestion_receipt"), ((1000,),)
                    )
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM audit_event"), ((1,),)
                    )
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM outbox_event"), ((1,),)
                    )
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM ingestion_idempotency"), ((1,),)
                    )
                    self.assertEqual(
                        self.query(db, "SELECT COUNT(*) FROM order_record"), ((1,),)
                    )

    # M17 ---------------------------------------------------------------------
    def test_m17_mid_transaction_failure_rolls_back_everything(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            base_ctx = make_context(key="KEY-0001")
            self.assertEqual(self.ingest(store, base_ctx, baseline_orders(base_ctx)).status, "succeeded")
            snapshot = self.snapshot(db)

            new_attempt = "99999999-9999-4999-8999-999999999999"
            conflict_ctx = make_context(
                attempt=new_attempt,
                batch="SYN-BATCH-002",
                shop="SYN-SHOP-002",
                observed_at="2026-12-02T03:00:00Z",
                key="KEY-0002",
            )
            existing_variant = make_order(BASELINE_EXPECTED[0], conflict_ctx)
            new_order = make_order(
                BASELINE_EXPECTED[0],
                conflict_ctx,
                external_id="SYN-O-004",
                status="paid",
                total_amount=Decimal("1.0000"),
                source_created_at=parse_utc("2026-12-01T00:00:00Z"),
                source_created_at_raw="2026-12-01T08:00:00+08:00",
                source_updated_at=parse_utc("2026-12-01T00:00:00Z"),
                source_updated_at_raw="2026-12-01T08:00:00+08:00",
                page=1,
            )
            result = self.ingest(store, conflict_ctx, (existing_variant, new_order))
            self.assertEqual(result.status, "failed")
            self.assertEqual(result.error_code, "DATA_VERSION_CONFLICT")
            self.assertEqual(self.snapshot(db), snapshot)
            self.assertEqual(
                self.query(
                    db,
                    "SELECT COUNT(*) FROM order_record WHERE external_id='SYN-O-004'",
                ),
                ((0,),),
            )
            self.assertEqual(
                self.query(
                    db,
                    "SELECT COUNT(*) FROM ingestion_attempt_budget WHERE attempt_id=%s",
                    (new_attempt,),
                ),
                ((0,),),
            )
            self.assertEqual(
                self.query(
                    db,
                    "SELECT COUNT(*) FROM ingestion_receipt WHERE attempt_id=%s",
                    (new_attempt,),
                ),
                ((0,),),
            )
            self.assertEqual(
                self.query(
                    db,
                    "SELECT COUNT(*) FROM ingestion_idempotency WHERE idempotency_key='KEY-0002'",
                ),
                ((0,),),
            )

            # invalid order in batch -> INVALID_INGESTION_INPUT, no DB touch
            invalid_ctx = make_context(
                attempt="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
                batch="SYN-BATCH-003",
                observed_at="2026-12-02T04:00:00Z",
                key="KEY-0003",
            )
            valid_new = make_order(BASELINE_EXPECTED[0], invalid_ctx, external_id="SYN-O-005")
            invalid = make_order(BASELINE_EXPECTED[0], invalid_ctx, external_id="SYN-O-006", status="")
            invalid_result = self.ingest(store, invalid_ctx, (valid_new, invalid))
            self.assertEqual(invalid_result.status, "failed")
            self.assertEqual(invalid_result.error_code, "INVALID_INGESTION_INPUT")
            self.assertEqual(self.snapshot(db), snapshot)
            self.assertEqual(
                self.query(
                    db,
                    "SELECT COUNT(*) FROM ingestion_attempt_budget WHERE attempt_id=%s",
                    (invalid_ctx.attempt_id.__str__(),),
                ),
                ((0,),),
            )

    # M18 ---------------------------------------------------------------------
    def test_m18_storage_failure_mapping_and_exact_types(self) -> None:
        secret = "SYN-WRONG-PASSWORD-DO-NOT-ECHO"
        unreachable = mysql_store.MySqlConnectionConfig(
            host="127.0.0.1",
            port=free_port(),
            user=USER,
            password=secret,
            database=DATABASE,
            connect_timeout_ms=500,
        )
        store = mysql_store.MySqlIngestionStore(unreachable)
        self.assertNotIn(secret, repr(store))
        self.assertTrue(isinstance(store, ingestion.OrderIngestionPort))

        context = make_context(key="KEY-0001")
        request = make_request(context, baseline_orders(context))
        result = store.ingest(request)
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error_code, "INGESTION_STORAGE_FAILED")
        self.assertIsNone(result.receipt)
        self.assertIs(result.created_new_receipt, False)
        rendered = repr(result) + str(result) + json.dumps(result.to_dict())
        self.assertNotIn(secret, rendered)
        self.assertNotIn("Connection refused", rendered)
        self.assertNotIn("127.0.0.1", rendered)

        for bad in (
            object(),
            SimpleNamespace(
                context=context,
                orders=request.orders,
                content_sha256=request.content_sha256,
                request_sha256=request.request_sha256,
            ),
            None,
        ):
            invalid = store.ingest(bad)
            self.assertEqual(invalid.status, "failed")
            self.assertEqual(invalid.error_code, "INVALID_INGESTION_INPUT")
            self.assertIsNone(invalid.receipt)

        with self.assertRaises(TypeError):
            mysql_store.MySqlIngestionStore(object())
        with self.assertRaises(TypeError):
            mysql_store.MySqlIngestionStore(
                type("Cfg", (), {"host": HOST, "port": PORT, "user": USER, "password": PASSWORD,
                                 "database": DATABASE, "connect_timeout_ms": 5000})()
            )

    # M19 ---------------------------------------------------------------------
    def test_m19_sql_metacharacters_and_no_secret_echo(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            tenant = "12121212-1212-4212-8212-121212121212"
            account = "23232323-2323-4323-8323-232323232323"
            attempt = "34343434-3434-4434-8434-343434343434"
            ctx = make_context(tenant=tenant, account=account, attempt=attempt, key="KEY-0001")
            hostile_id = "SYN-O-001'; DROP TABLE order_record;--"
            hostile_status = "a'); DELETE FROM ingestion_receipt;--"
            hostile_raw = "2026-11-30T09:15:00+08:00' OR '1'='1"
            order = make_order(
                BASELINE_EXPECTED[0],
                ctx,
                external_id=hostile_id,
                status=hostile_status,
                source_created_at_raw=hostile_raw,
                source_updated_at_raw=hostile_raw,
                page=1,
            )
            result = self.ingest(store, ctx, (order,))
            self.assertEqual(result.status, "succeeded")
            self.assertEqual(result.receipt.inserted_count, 1)
            stored = self.query(
                db,
                "SELECT external_id, status, source_created_at_raw, source_updated_at_raw "
                "FROM order_record WHERE tenant_id=%s AND external_id=%s",
                (tenant, hostile_id),
            )
            self.assertEqual(stored, ((hostile_id, hostile_status, hostile_raw, hostile_raw),))
            tables = {
                row[0]
                for row in self.query(
                    db,
                    "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s",
                    (db,),
                )
            }
            self.assertEqual(len(tables), 7)

            conflict_ctx = make_context(
                tenant=tenant, account=account, attempt=attempt,
                batch="SYN-BATCH-002", observed_at="2026-12-02T03:00:00Z", key="KEY-0001",
            )
            changed = make_order(
                BASELINE_EXPECTED[0], conflict_ctx,
                external_id=hostile_id, status="refunded",
                source_created_at_raw=hostile_raw, source_updated_at_raw=hostile_raw, page=1,
            )
            idem_conflict = self.ingest(store, conflict_ctx, (changed,))
            self.assertEqual(idem_conflict.error_code, "IDEMPOTENCY_CONFLICT")
            for payload in (
                repr(idem_conflict),
                str(idem_conflict),
                json.dumps(idem_conflict.to_dict()),
            ):
                self.assertNotIn(hostile_id, payload)
                self.assertNotIn(hostile_status, payload)
                self.assertNotIn(hostile_raw, payload)
                self.assertNotIn(PASSWORD, payload)

            batch_conflict_ctx = make_context(
                tenant=tenant, account=account, attempt=attempt,
                key="KEY-0002",
            )
            batch_conflict = self.ingest(
                store,
                batch_conflict_ctx,
                (make_order(BASELINE_EXPECTED[0], batch_conflict_ctx,
                            external_id=hostile_id, status="refunded",
                            source_created_at_raw=hostile_raw,
                            source_updated_at_raw=hostile_raw, page=1),),
            )
            self.assertEqual(batch_conflict.error_code, "BATCH_CONFLICT")
            for payload in (
                repr(batch_conflict),
                str(batch_conflict),
                json.dumps(batch_conflict.to_dict()),
            ):
                self.assertNotIn(hostile_id, payload)
                self.assertNotIn(hostile_status, payload)
                self.assertNotIn(hostile_raw, payload)
                self.assertNotIn(PASSWORD, payload)

            other_shop_ctx = make_context(
                tenant=tenant, account=account, attempt=attempt,
                batch="SYN-BATCH-002", shop="SYN-SHOP-002",
                observed_at="2026-12-02T05:00:00Z", key="KEY-0003",
            )
            version_conflict = self.ingest(
                store,
                other_shop_ctx,
                (make_order(BASELINE_EXPECTED[0], other_shop_ctx,
                            external_id=hostile_id, status="refunded",
                            source_created_at_raw=hostile_raw,
                            source_updated_at_raw=hostile_raw, page=1),),
            )
            self.assertEqual(version_conflict.error_code, "DATA_VERSION_CONFLICT")
            for payload in (
                repr(version_conflict),
                str(version_conflict),
                json.dumps(version_conflict.to_dict()),
            ):
                self.assertNotIn(hostile_id, payload)
                self.assertNotIn(hostile_status, payload)
                self.assertNotIn(hostile_raw, payload)
                self.assertNotIn(PASSWORD, payload)

    # M21 ---------------------------------------------------------------------
    def test_m21_lock_wait_timeout_maps_to_storage_failed(self) -> None:
        with self.fresh_database() as (config, db):
            store = mysql_store.MySqlIngestionStore(config)
            attempt = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
            locked_at = datetime(2026, 12, 1, 0, 0, 0)
            self.insert_budget(db, IDENTITY["tenant_id"], attempt, 0, locked_at)
            ctx = make_context(attempt=attempt, key="KEY-0001")
            orders = baseline_orders(ctx)

            lock_conn = db_connect(db, autocommit=False)
            try:
                with lock_conn.cursor() as cur:
                    cur.execute(
                        "SELECT receipt_count FROM ingestion_attempt_budget "
                        "WHERE tenant_id=%s AND attempt_id=%s FOR UPDATE",
                        (IDENTITY["tenant_id"], attempt),
                    )
                    self.assertEqual(cur.fetchone()[0], 0)
                started = time.monotonic()
                result = self.ingest(store, ctx, orders)
                elapsed = time.monotonic() - started
            finally:
                try:
                    lock_conn.rollback()
                finally:
                    lock_conn.close()

            self.assertEqual(result.status, "failed")
            self.assertEqual(result.error_code, "INGESTION_STORAGE_FAILED")
            self.assertIsNone(result.receipt)
            self.assertIs(result.created_new_receipt, False)
            self.assertGreaterEqual(elapsed, 8.0)
            self.assertLessEqual(elapsed, 25.0)
            self.assertEqual(
                self.query(
                    db,
                    "SELECT receipt_count, updated_at FROM ingestion_attempt_budget WHERE attempt_id=%s",
                    (attempt,),
                ),
                ((0, locked_at),),
            )
            for table in (
                "ingestion_receipt",
                "ingestion_idempotency",
                "order_record",
                "audit_event",
                "outbox_event",
            ):
                self.assertEqual(
                    self.query(db, f"SELECT COUNT(*) FROM {table}"), ((0,),), table
                )

            retry = self.ingest(store, ctx, orders)
            self.assertEqual(retry.status, "succeeded")
            self.assertIs(retry.created_new_receipt, True)
            self.assertEqual(retry.receipt.inserted_count, 3)
            self.assertEqual(
                self.query(
                    db,
                    "SELECT receipt_count FROM ingestion_attempt_budget WHERE attempt_id=%s",
                    (attempt,),
                ),
                ((1,),),
            )


if __name__ == "__main__":
    unittest.main()
