"""Private MySQL schema migrations for the control-plane ingestion slice.

This module is intentionally private (not exported from
``shadow_rpa.control``). It only defines immutable migration metadata and the
checksum formula from ADR-0050 r4. It imports no database driver and performs
no I/O; ``shadow_rpa.control.mysql_store.apply_migrations`` executes it.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

__all__ = []  # private module; no public exports


SCHEMA_MIGRATION_STATEMENT = """
CREATE TABLE IF NOT EXISTS schema_migration (
    version INT NOT NULL,
    name VARCHAR(128) NOT NULL,
    checksum CHAR(64) NOT NULL,
    applied_at DATETIME(6) NOT NULL,
    PRIMARY KEY (version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
""".strip()


V1_NAME = "v1_order_ingestion_schema"

V1_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS ingestion_attempt_budget (
        tenant_id CHAR(36) NOT NULL,
        attempt_id CHAR(36) NOT NULL,
        receipt_count INT NOT NULL,
        updated_at DATETIME(6) NOT NULL,
        PRIMARY KEY (tenant_id, attempt_id),
        CONSTRAINT ck_ingestion_attempt_budget_receipt_count
            CHECK (receipt_count >= 0 AND receipt_count <= 1000)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
    """.strip(),
    """
    CREATE TABLE IF NOT EXISTS ingestion_receipt (
        receipt_id CHAR(36) NOT NULL,
        tenant_id CHAR(36) NOT NULL,
        account_id CHAR(36) NOT NULL,
        platform VARCHAR(64) NOT NULL,
        shop_external_id VARCHAR(256) NOT NULL,
        job_id CHAR(36) NOT NULL,
        attempt_id CHAR(36) NOT NULL,
        batch_id VARCHAR(128) NOT NULL,
        entity VARCHAR(16) NOT NULL,
        content_sha256 CHAR(64) NOT NULL,
        request_sha256 CHAR(64) NOT NULL,
        inserted_count INT NOT NULL,
        updated_count INT NOT NULL,
        unchanged_count INT NOT NULL,
        accepted_count INT NOT NULL,
        rejected_count INT NOT NULL DEFAULT 0,
        confirmed_at DATETIME(6) NOT NULL,
        PRIMARY KEY (receipt_id),
        UNIQUE KEY uq_ingestion_receipt_batch (tenant_id, attempt_id, batch_id),
        CONSTRAINT ck_ingestion_receipt_entity CHECK (entity = 'order'),
        CONSTRAINT ck_ingestion_receipt_rejected_count CHECK (rejected_count = 0),
        CONSTRAINT ck_ingestion_receipt_counts CHECK (
            inserted_count >= 0
            AND updated_count >= 0
            AND unchanged_count >= 0
            AND accepted_count >= 0
            AND accepted_count = inserted_count + updated_count + unchanged_count
        )
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
    """.strip(),
    """
    CREATE TABLE IF NOT EXISTS ingestion_idempotency (
        tenant_id CHAR(36) NOT NULL,
        scope VARCHAR(32) NOT NULL,
        idempotency_key VARCHAR(128) NOT NULL,
        request_sha256 CHAR(64) NOT NULL,
        receipt_id CHAR(36) NOT NULL,
        created_at DATETIME(6) NOT NULL,
        PRIMARY KEY (tenant_id, scope, idempotency_key),
        CONSTRAINT ck_ingestion_idempotency_scope CHECK (scope = 'order_ingestion'),
        CONSTRAINT fk_ingestion_idempotency_receipt
            FOREIGN KEY (receipt_id) REFERENCES ingestion_receipt (receipt_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
    """.strip(),
    """
    CREATE TABLE IF NOT EXISTS order_record (
        tenant_id CHAR(36) NOT NULL,
        account_id CHAR(36) NOT NULL,
        external_id VARCHAR(256) NOT NULL,
        platform VARCHAR(64) NOT NULL,
        shop_external_id VARCHAR(256) NOT NULL,
        status VARCHAR(64) NOT NULL,
        total_amount DECIMAL(20,4) NOT NULL,
        currency CHAR(3) NOT NULL,
        source_created_at DATETIME(6) NOT NULL,
        source_created_at_raw VARCHAR(128) NOT NULL,
        source_updated_at DATETIME(6) NOT NULL,
        source_updated_at_raw VARCHAR(128) NOT NULL,
        source_timezone VARCHAR(64) NOT NULL,
        provenance JSON NOT NULL,
        updated_at DATETIME(6) NOT NULL,
        PRIMARY KEY (tenant_id, account_id, external_id),
        CONSTRAINT ck_order_record_total_amount CHECK (total_amount >= 0)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
    """.strip(),
    """
    CREATE TABLE IF NOT EXISTS audit_event (
        audit_id CHAR(36) NOT NULL,
        tenant_id CHAR(36) NOT NULL,
        action VARCHAR(64) NOT NULL,
        target VARCHAR(128) NOT NULL,
        result VARCHAR(32) NOT NULL,
        request_id CHAR(64) NOT NULL,
        created_at DATETIME(6) NOT NULL,
        reason VARCHAR(128) NULL,
        evidence_ref VARCHAR(128) NULL,
        PRIMARY KEY (audit_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
    """.strip(),
    """
    CREATE TABLE IF NOT EXISTS outbox_event (
        event_id CHAR(36) NOT NULL,
        tenant_id CHAR(36) NOT NULL,
        aggregate_id VARCHAR(128) NOT NULL,
        event_type VARCHAR(64) NOT NULL,
        event_version INT NOT NULL DEFAULT 1,
        payload JSON NOT NULL,
        attempts INT NOT NULL DEFAULT 0,
        next_attempt_at DATETIME(6) NOT NULL,
        published_at DATETIME(6) NULL,
        created_at DATETIME(6) NOT NULL,
        PRIMARY KEY (event_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
    """.strip(),
)


def _checksum(version: int, name: str, statements: tuple[str, ...]) -> str:
    document = {
        "version": version,
        "name": name,
        "statements": list(statements),
    }
    encoded = json.dumps(
        document,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class _Migration:
    version: int
    name: str
    statements: tuple[str, ...]
    checksum: str


V1_CHECKSUM = _checksum(1, V1_NAME, V1_STATEMENTS)

MIGRATIONS = (
    _Migration(version=1, name=V1_NAME, statements=V1_STATEMENTS, checksum=V1_CHECKSUM),
)

MAX_VERSION = 1
