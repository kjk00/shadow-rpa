"""MySQL connection configuration, migrations and ingestion store (ADR-0050 r4).

The MySQL driver is an optional ``control`` dependency group and is imported
lazily inside functions only; importing this module or exercising the pure
value contracts works without the driver installed. No public error message,
``repr`` or ``to_dict`` echoes passwords, DSNs, SQL, raw order values or
driver exception text.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

import shadow_rpa.control.migrations as _migrations
from shadow_rpa.control.ingestion import (
    IngestionReceipt,
    OrderIngestionRequest,
    _failed_result,
    _succeeded_result,
)

__all__ = [
    "MySqlConnectionConfig",
    "MigrationStatus",
    "MigrationError",
    "apply_migrations",
    "MySqlIngestionStore",
]

_VALID_MIGRATION_CODES = frozenset(
    {
        "MIGRATION_FAILED",
        "MIGRATION_CHECKSUM_MISMATCH",
        "MIGRATION_NEWER_THAN_CODE",
    }
)
_SCOPE = "order_ingestion"
_ENTITY = "order"
_AUDIT_ACTION = "ingestion.order_batch.committed"
_OUTBOX_EVENT_TYPE = "ingestion.order_batch.committed"
_MAX_RECEIPTS_PER_ATTEMPT = 1000
_LOCK_WAIT_TIMEOUT_SECONDS = 10


@dataclass(frozen=True, slots=True, kw_only=True)
class MySqlConnectionConfig:
    host: str
    port: int
    user: str
    password: str = field(repr=False)
    database: str
    connect_timeout_ms: int = 5000

    def __post_init__(self) -> None:
        for name in ("host", "user", "password", "database"):
            if type(getattr(self, name)) is not str:
                raise TypeError(f"{name} must be a native str")
        for name in ("port", "connect_timeout_ms"):
            if type(getattr(self, name)) is not int:
                raise TypeError(f"{name} must be a native int")
        if not 1 <= len(self.host) <= 255:
            raise ValueError("host is invalid")
        if not 1 <= self.port <= 65535:
            raise ValueError("port must be in 1..65535")
        if not 1 <= len(self.user) <= 128:
            raise ValueError("user is invalid")
        if not 1 <= len(self.database) <= 64:
            raise ValueError("database is invalid")
        if not 100 <= self.connect_timeout_ms <= 60000:
            raise ValueError("connect_timeout_ms must be in 100..60000")


@dataclass(frozen=True, slots=True, kw_only=True)
class MigrationStatus:
    applied_versions: tuple[int, ...]
    current_version: int

    def __post_init__(self) -> None:
        versions = self.applied_versions
        if type(versions) is not tuple:
            raise TypeError("applied_versions must be an exact tuple")
        previous = 0
        for version in versions:
            if type(version) is not int:
                raise TypeError("applied_versions must contain native ints")
            if version <= previous:
                raise ValueError("applied_versions must be strictly increasing")
            previous = version
        if type(self.current_version) is not int:
            raise TypeError("current_version must be a native int")
        if self.current_version < 0:
            raise ValueError("current_version must be >= 0")

    def to_dict(self) -> dict[str, object]:
        return {
            "applied_versions": list(self.applied_versions),
            "current_version": self.current_version,
        }


class MigrationError(Exception):
    def __init__(self, code: str, message: str) -> None:
        if type(code) is not str:
            raise TypeError("code must be a native str")
        if code not in _VALID_MIGRATION_CODES:
            raise ValueError("invalid migration error code")
        if type(message) is not str:
            raise TypeError("message must be a native str")
        self._code = code
        super().__init__(message)

    @property
    def code(self) -> str:
        return self._code


def _load_driver():
    try:
        import pymysql  # type: ignore
    except Exception:
        return None
    return pymysql


def _connect(pymysql, config: MySqlConnectionConfig):
    return pymysql.connect(
        host=config.host,
        port=config.port,
        user=config.user,
        password=config.password,
        database=config.database,
        charset="utf8mb4",
        connect_timeout=config.connect_timeout_ms / 1000.0,
        autocommit=True,
    )


def apply_migrations(config) -> MigrationStatus:
    if type(config) is not MySqlConnectionConfig:
        raise TypeError("config must be an exact MySqlConnectionConfig")
    pymysql = _load_driver()
    if pymysql is None:
        raise MigrationError("MIGRATION_FAILED", "migration failed")
    try:
        conn = _connect(pymysql, config)
    except Exception:
        raise MigrationError("MIGRATION_FAILED", "migration failed") from None
    try:
        known = {item.version: item for item in _migrations.MIGRATIONS}
        try:
            with conn.cursor() as cur:
                cur.execute(_migrations.SCHEMA_MIGRATION_STATEMENT)
                cur.execute(
                    "SELECT version, checksum FROM schema_migration ORDER BY version"
                )
                rows = cur.fetchall()
        except Exception:
            raise MigrationError("MIGRATION_FAILED", "migration failed") from None
        max_known = max(known)
        existing: set[int] = set()
        for version, checksum in rows:
            if type(version) is not int or type(checksum) is not str:
                raise MigrationError("MIGRATION_FAILED", "migration failed")
            if version > max_known:
                raise MigrationError(
                    "MIGRATION_NEWER_THAN_CODE",
                    "database migration version is newer than code",
                )
            if version in known and checksum != known[version].checksum:
                raise MigrationError(
                    "MIGRATION_CHECKSUM_MISMATCH",
                    "applied migration checksum mismatch",
                )
            existing.add(version)
        applied: list[int] = []
        try:
            for item in _migrations.MIGRATIONS:
                if item.version in existing:
                    continue
                with conn.cursor() as cur:
                    for statement in item.statements:
                        cur.execute(statement)
                    cur.execute(
                        "INSERT INTO schema_migration (version, name, checksum, applied_at) "
                        "VALUES (%s, %s, %s, UTC_TIMESTAMP(6))",
                        (item.version, item.name, item.checksum),
                    )
                applied.append(item.version)
        except Exception:
            raise MigrationError("MIGRATION_FAILED", "migration failed") from None
        return MigrationStatus(
            applied_versions=tuple(applied), current_version=max_known
        )
    finally:
        try:
            conn.close()
        except Exception:
            pass


class _SemanticError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _mysql_error_code(exc: Exception):
    args = getattr(exc, "args", ())
    if args and type(args[0]) is int:
        return args[0]
    return None


def _rollback(conn) -> bool:
    try:
        conn.rollback()
        return True
    except Exception:
        return False


def _execute(conn, sql: str, params=None) -> None:
    with conn.cursor() as cur:
        cur.execute(sql, params)


def _fetchone(conn, sql: str, params=None):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def _start_transaction(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("SET SESSION time_zone='+00:00'")
        cur.execute("SET SESSION transaction_isolation='READ-COMMITTED'")
        cur.execute(
            "SET SESSION innodb_lock_wait_timeout=%s",
            (_LOCK_WAIT_TIMEOUT_SECONDS,),
        )
        cur.execute("SET autocommit=0")
    conn.begin()


def _naive_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _provenance_json(provenance) -> str:
    return json.dumps(
        dict(provenance),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def _load_receipt(conn, receipt_id: str):
    row = _fetchone(
        conn,
        "SELECT receipt_id, batch_id, entity, inserted_count, updated_count, "
        "unchanged_count, accepted_count FROM ingestion_receipt WHERE receipt_id=%s",
        (receipt_id,),
    )
    if row is None:
        return None
    return IngestionReceipt(
        receipt_id=row[0],
        batch_id=row[1],
        entity=row[2],
        inserted_count=row[3],
        updated_count=row[4],
        unchanged_count=row[5],
        accepted_count=row[6],
    )


def _execute_steps(conn, request: OrderIngestionRequest):
    context = request.context
    tenant = str(context.tenant_id)
    account = str(context.account_id)
    attempt = str(context.attempt_id)

    # Step 3: lock and verify the attempt receipt budget row.
    _execute(
        conn,
        "INSERT INTO ingestion_attempt_budget "
        "(tenant_id, attempt_id, receipt_count, updated_at) "
        "VALUES (%s, %s, 0, UTC_TIMESTAMP(6)) "
        "ON DUPLICATE KEY UPDATE receipt_count = receipt_count",
        (tenant, attempt),
    )
    budget_row = _fetchone(
        conn,
        "SELECT receipt_count FROM ingestion_attempt_budget "
        "WHERE tenant_id=%s AND attempt_id=%s FOR UPDATE",
        (tenant, attempt),
    )
    budget_count = budget_row[0] if budget_row is not None else None
    receipt_total_row = _fetchone(
        conn,
        "SELECT COUNT(*) FROM ingestion_receipt WHERE tenant_id=%s AND attempt_id=%s",
        (tenant, attempt),
    )
    receipt_total = receipt_total_row[0] if receipt_total_row is not None else None
    if (
        type(budget_count) is not int
        or type(receipt_total) is not int
        or budget_count < 0
        or budget_count > _MAX_RECEIPTS_PER_ATTEMPT
        or budget_count != receipt_total
    ):
        raise _SemanticError("INGESTION_STATE_INCONSISTENT")

    # Step 4: idempotency key replay/conflict.
    idem_row = _fetchone(
        conn,
        "SELECT request_sha256, receipt_id FROM ingestion_idempotency "
        "WHERE tenant_id=%s AND scope=%s AND idempotency_key=%s FOR UPDATE",
        (tenant, _SCOPE, context.idempotency_key),
    )
    if idem_row is not None:
        if idem_row[0] != request.request_sha256:
            raise _SemanticError("IDEMPOTENCY_CONFLICT")
        receipt = _load_receipt(conn, idem_row[1])
        if receipt is None:
            raise _SemanticError("INGESTION_STATE_INCONSISTENT")
        return _succeeded_result(receipt, False)

    # Step 5: same batch reuse/conflict under a new idempotency key.
    batch_row = _fetchone(
        conn,
        "SELECT receipt_id, entity, request_sha256, account_id, platform, "
        "shop_external_id, job_id FROM ingestion_receipt "
        "WHERE tenant_id=%s AND attempt_id=%s AND batch_id=%s FOR UPDATE",
        (tenant, attempt, context.batch_id),
    )
    if batch_row is not None:
        if (
            batch_row[1] != _ENTITY
            or batch_row[2] != request.request_sha256
            or batch_row[3] != account
            or batch_row[4] != context.platform
            or batch_row[5] != context.shop_external_id
            or batch_row[6] != str(context.job_id)
        ):
            raise _SemanticError("BATCH_CONFLICT")
        receipt = _load_receipt(conn, batch_row[0])
        if receipt is None:
            raise _SemanticError("INGESTION_STATE_INCONSISTENT")
        _execute(
            conn,
            "INSERT INTO ingestion_idempotency "
            "(tenant_id, scope, idempotency_key, request_sha256, receipt_id, created_at) "
            "VALUES (%s, %s, %s, %s, %s, UTC_TIMESTAMP(6))",
            (
                tenant,
                _SCOPE,
                context.idempotency_key,
                request.request_sha256,
                receipt.receipt_id,
            ),
        )
        return _succeeded_result(receipt, False)

    # Step 6: new batch requires a free receipt budget slot.
    if budget_count >= _MAX_RECEIPTS_PER_ATTEMPT:
        raise _SemanticError("RECEIPT_BUDGET_EXCEEDED")

    # Step 7: load and lock existing order rows in ascending external_id order.
    inserted = 0
    updated = 0
    unchanged = 0
    for order in sorted(request.orders, key=lambda item: item.external_id):
        existing = _fetchone(
            conn,
            "SELECT platform, shop_external_id, status, total_amount, currency, "
            "source_created_at, source_created_at_raw, source_updated_at, "
            "source_updated_at_raw, source_timezone FROM order_record "
            "WHERE tenant_id=%s AND account_id=%s AND external_id=%s FOR UPDATE",
            (tenant, account, order.external_id),
        )
        provenance_json = _provenance_json(order.provenance)
        incoming_created = _naive_utc(order.source_created_at)
        incoming_updated = _naive_utc(order.source_updated_at)
        if existing is None:
            _execute(
                conn,
                "INSERT INTO order_record "
                "(tenant_id, account_id, external_id, platform, shop_external_id, "
                "status, total_amount, currency, source_created_at, "
                "source_created_at_raw, source_updated_at, source_updated_at_raw, "
                "source_timezone, provenance, updated_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
                "UTC_TIMESTAMP(6))",
                (
                    tenant,
                    account,
                    order.external_id,
                    context.platform,
                    context.shop_external_id,
                    order.status,
                    order.total_amount,
                    order.currency,
                    incoming_created,
                    order.source_created_at_raw,
                    incoming_updated,
                    order.source_updated_at_raw,
                    order.source_timezone,
                    provenance_json,
                ),
            )
            inserted += 1
            continue
        (
            ex_platform,
            ex_shop,
            ex_status,
            ex_amount,
            ex_currency,
            ex_created,
            ex_created_raw,
            ex_updated,
            ex_updated_raw,
            ex_timezone,
        ) = existing
        if (
            ex_platform != context.platform
            or ex_shop != context.shop_external_id
        ):
            raise _SemanticError("DATA_VERSION_CONFLICT")
        if incoming_updated > ex_updated:
            _execute(
                conn,
                "UPDATE order_record SET status=%s, total_amount=%s, currency=%s, "
                "source_created_at=%s, source_created_at_raw=%s, source_updated_at=%s, "
                "source_updated_at_raw=%s, source_timezone=%s, provenance=%s, "
                "updated_at=UTC_TIMESTAMP(6) "
                "WHERE tenant_id=%s AND account_id=%s AND external_id=%s",
                (
                    order.status,
                    order.total_amount,
                    order.currency,
                    incoming_created,
                    order.source_created_at_raw,
                    incoming_updated,
                    order.source_updated_at_raw,
                    order.source_timezone,
                    provenance_json,
                    tenant,
                    account,
                    order.external_id,
                ),
            )
            updated += 1
        elif incoming_updated == ex_updated:
            same_business = (
                order.status == ex_status
                and order.total_amount == ex_amount
                and order.currency == ex_currency
                and incoming_created == ex_created
                and order.source_created_at_raw == ex_created_raw
                and order.source_updated_at_raw == ex_updated_raw
                and order.source_timezone == ex_timezone
            )
            if not same_business:
                raise _SemanticError("DATA_VERSION_CONFLICT")
            _execute(
                conn,
                "UPDATE order_record SET provenance=%s, updated_at=UTC_TIMESTAMP(6) "
                "WHERE tenant_id=%s AND account_id=%s AND external_id=%s",
                (provenance_json, tenant, account, order.external_id),
            )
            unchanged += 1
        else:
            _execute(
                conn,
                "UPDATE order_record SET provenance=%s, updated_at=UTC_TIMESTAMP(6) "
                "WHERE tenant_id=%s AND account_id=%s AND external_id=%s",
                (provenance_json, tenant, account, order.external_id),
            )
            unchanged += 1

    # Step 8: persist the new receipt, idempotency row, budget, audit and outbox.
    receipt_id = str(uuid.uuid4())
    accepted = inserted + updated + unchanged
    _execute(
        conn,
        "INSERT INTO ingestion_receipt "
        "(receipt_id, tenant_id, account_id, platform, shop_external_id, job_id, "
        "attempt_id, batch_id, entity, content_sha256, request_sha256, "
        "inserted_count, updated_count, unchanged_count, accepted_count, "
        "rejected_count, confirmed_at) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
        "UTC_TIMESTAMP(6))",
        (
            receipt_id,
            tenant,
            account,
            context.platform,
            context.shop_external_id,
            str(context.job_id),
            attempt,
            context.batch_id,
            _ENTITY,
            request.content_sha256,
            request.request_sha256,
            inserted,
            updated,
            unchanged,
            accepted,
            0,
        ),
    )
    _execute(
        conn,
        "INSERT INTO ingestion_idempotency "
        "(tenant_id, scope, idempotency_key, request_sha256, receipt_id, created_at) "
        "VALUES (%s, %s, %s, %s, %s, UTC_TIMESTAMP(6))",
        (
            tenant,
            _SCOPE,
            context.idempotency_key,
            request.request_sha256,
            receipt_id,
        ),
    )
    _execute(
        conn,
        "UPDATE ingestion_attempt_budget SET receipt_count = receipt_count + 1, "
        "updated_at = UTC_TIMESTAMP(6) WHERE tenant_id=%s AND attempt_id=%s",
        (tenant, attempt),
    )
    audit_id = str(uuid.uuid4())
    _execute(
        conn,
        "INSERT INTO audit_event "
        "(audit_id, tenant_id, action, target, result, request_id, created_at, "
        "reason, evidence_ref) "
        "VALUES (%s, %s, %s, %s, %s, %s, UTC_TIMESTAMP(6), %s, %s)",
        (
            audit_id,
            tenant,
            _AUDIT_ACTION,
            receipt_id,
            "succeeded",
            request.request_sha256,
            None,
            receipt_id,
        ),
    )
    event_id = str(uuid.uuid4())
    outbox_payload = json.dumps(
        {
            "receipt_id": receipt_id,
            "batch_id": context.batch_id,
            "entity": _ENTITY,
            "inserted_count": inserted,
            "updated_count": updated,
            "unchanged_count": unchanged,
            "accepted_count": accepted,
            "tenant_id": tenant,
            "attempt_id": attempt,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    _execute(
        conn,
        "INSERT INTO outbox_event "
        "(event_id, tenant_id, aggregate_id, event_type, event_version, payload, "
        "attempts, next_attempt_at, published_at, created_at) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, UTC_TIMESTAMP(6), %s, UTC_TIMESTAMP(6))",
        (
            event_id,
            tenant,
            receipt_id,
            _OUTBOX_EVENT_TYPE,
            1,
            outbox_payload,
            0,
            None,
        ),
    )
    receipt = IngestionReceipt(
        receipt_id=receipt_id,
        batch_id=context.batch_id,
        entity=_ENTITY,
        inserted_count=inserted,
        updated_count=updated,
        unchanged_count=unchanged,
        accepted_count=accepted,
    )
    return _succeeded_result(receipt, True)


def _ingest_request(config: MySqlConnectionConfig, request: OrderIngestionRequest):
    pymysql = _load_driver()
    if pymysql is None:
        return _failed_result("INGESTION_STORAGE_FAILED")
    for attempt_index in (0, 1):
        try:
            conn = _connect(pymysql, config)
        except Exception:
            return _failed_result("INGESTION_STORAGE_FAILED")
        try:
            try:
                _start_transaction(conn)
            except Exception:
                return _failed_result("INGESTION_STORAGE_FAILED")
            try:
                outcome = _execute_steps(conn, request)
            except _SemanticError as exc:
                if not _rollback(conn):
                    return _failed_result("INGESTION_COMMIT_UNKNOWN")
                return _failed_result(exc.code)
            except Exception as exc:
                code = _mysql_error_code(exc)
                if not _rollback(conn):
                    return _failed_result("INGESTION_COMMIT_UNKNOWN")
                if code == 1213 and attempt_index == 0:
                    continue
                return _failed_result("INGESTION_STORAGE_FAILED")
            try:
                conn.commit()
            except Exception:
                return _failed_result("INGESTION_COMMIT_UNKNOWN")
            return outcome
        finally:
            try:
                conn.close()
            except Exception:
                pass
    return _failed_result("INGESTION_STORAGE_FAILED")


class MySqlIngestionStore:
    __slots__ = ("_config",)

    def __init__(self, config) -> None:
        if type(config) is not MySqlConnectionConfig:
            raise TypeError("config must be an exact MySqlConnectionConfig")
        self._config = config

    def __repr__(self) -> str:
        return "MySqlIngestionStore()"

    def ingest(self, request):
        if type(request) is not OrderIngestionRequest:
            return _failed_result("INVALID_INGESTION_INPUT")
        return _ingest_request(self._config, request)
