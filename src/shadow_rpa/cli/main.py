"""Headless composition root for the local synthetic order ingestion pipeline.

This module validates arguments and files, starts the controlled browser
boundary, drives bounded collection, closes the boundary, and only then runs
control-plane migration and ingestion.  It writes exactly one canonical JSON
object to stdout and never writes to stderr.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import uuid
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any, TextIO
from uuid import UUID

from shadow_rpa.browser.boundary import (
    BoundaryPolicy,
    BoundaryRun,
    BoundaryScope,
    CancelSignal,
    CleanupResult,
    SystemBoundaryClock,
    start_boundary_run,
)
from shadow_rpa.collection.bounded import (
    CollectionBudget,
    CollectionRequest,
    CollectionResult,
    SourceRows,
    collect_bounded_orders,
)
from shadow_rpa.control.ingestion import IngestionContext, ingest_order_batch
from shadow_rpa.control.mysql_store import (
    MySqlConnectionConfig,
    MySqlIngestionStore,
    MigrationError,
    apply_migrations,
)
from shadow_rpa.domain.orders import RecordScope

__all__ = ["main"]

_UUID_RE = re.compile(
    r"\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\Z")
_TIME_RE = re.compile(
    r"\A[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,6})?Z\Z")
_KEY_RE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_PAGE_RE = re.compile(r"\A[1-9][0-9]{0,2}\Z")
_KEY = "SHADOW_RPA_MYSQL_PASSWORD"
_CASES = frozenset({
    "baseline", "empty_page", "iframe_rows", "delayed_load",
    "session_invalid", "selector_drift", "blocked_external_egress",
})
_MIGRATION_CODES = frozenset({
    "MIGRATION_FAILED", "MIGRATION_CHECKSUM_MISMATCH",
    "MIGRATION_NEWER_THAN_CODE",
})
_MISSING = object()
_JSON_KEYS = {
    "schema_version", "command", "status", "error_code", "reason_code",
    "run_id", "tenant_id", "job_id", "attempt_id", "batch_id",
    "collection", "ingestion", "cleanup",
}


class _ConfigError(Exception):
    pass


def _native_text(value: object, low: int, high: int, *, strip: bool = False):
    if type(value) is not str or not low <= len(value) <= high:
        raise _ConfigError()
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise _ConfigError()
    if strip and value != value.strip():
        raise _ConfigError()
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise _ConfigError() from None
    return value


def _native_int(value: object, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise _ConfigError()
    return value


def _exact_keys(value: object, keys: set[str]) -> dict:
    if type(value) is not dict or set(value) != keys:
        raise _ConfigError()
    return value


def _finite_float(value: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("non-finite number")
    return result


def _reject_constant(value: str):
    raise ValueError("non-JSON constant")


def _no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _validate_json_strings(value: object) -> None:
    if type(value) is str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise _ConfigError() from None
        return
    if type(value) is float:
        if not math.isfinite(value):
            raise _ConfigError()
        return
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise _ConfigError()
            _validate_json_strings(key)
            _validate_json_strings(item)
        return
    if type(value) is list:
        for item in value:
            _validate_json_strings(item)


def _load_json(path: str, limit: int):
    if not os.path.isfile(path) or os.stat(path).st_size > limit:
        raise _ConfigError()
    with open(path, "rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise _ConfigError()
    document = json.loads(
        data.decode("utf-8"), object_pairs_hook=_no_duplicates,
        parse_constant=_reject_constant, parse_float=_finite_float,
    )
    _validate_json_strings(document)
    return document


def _uuid(value: object) -> str:
    text = _native_text(value, 36, 36)
    if not _UUID_RE.fullmatch(text) or str(UUID(text)) != text:
        raise _ConfigError()
    return text


def _observed_at(value: object) -> datetime:
    text = _native_text(value, 20, 27)
    if not _TIME_RE.fullmatch(text):
        raise _ConfigError()
    result = datetime.fromisoformat(text[:-1] + "+00:00")
    if result.tzinfo is None or result.utcoffset() != timezone.utc.utcoffset(result):
        raise _ConfigError()
    return result


def _parse_config(document: object) -> dict:
    config = _exact_keys(document, {
        "schema_version", "fixture_id", "case_id", "identity",
        "collection", "source_rows_path", "mysql",
    })
    if _native_int(config["schema_version"], 1, 1) != 1:
        raise _ConfigError()
    if type(config["fixture_id"]) is not str or config["fixture_id"] != "controlled-orders-v1":
        raise _ConfigError()
    case_id = _native_text(config["case_id"], 1, 64)
    if case_id not in _CASES:
        raise _ConfigError()
    identity = _exact_keys(config["identity"], {
        "tenant_id", "account_id", "job_id", "attempt_id", "platform",
        "shop_external_id", "batch_id", "idempotency_key", "observed_at",
    })
    for key in ("tenant_id", "account_id", "job_id", "attempt_id"):
        _uuid(identity[key])
    _native_text(identity["platform"], 1, 64, strip=True)
    _native_text(identity["shop_external_id"], 1, 128, strip=True)
    _native_text(identity["batch_id"], 1, 128, strip=True)
    key_text = identity["idempotency_key"]
    if type(key_text) is not str or not _KEY_RE.fullmatch(key_text):
        raise _ConfigError()
    _validate_json_strings(key_text)
    observed = _observed_at(identity["observed_at"])
    collection = _exact_keys(config["collection"],
                             {"max_pages", "max_records", "max_total_ms"})
    _native_int(collection["max_pages"], 1, 100)
    _native_int(collection["max_records"], 1, 10000)
    _native_int(collection["max_total_ms"], 1, 300000)
    source_path = _native_text(config["source_rows_path"], 1, 4096)
    mysql = _exact_keys(config["mysql"], {
        "host", "port", "user", "database", "connect_timeout_ms",
    })
    _native_text(mysql["host"], 1, 255)
    _native_int(mysql["port"], 1, 65535)
    _native_text(mysql["user"], 1, 128)
    _native_text(mysql["database"], 1, 64)
    _native_int(mysql["connect_timeout_ms"], 100, 60000)
    return {
        "case_id": case_id, "identity": identity, "observed": observed,
        "collection": collection, "source_path": source_path, "mysql": mysql,
    }


def _parse_rows(document: object, config: dict) -> dict[int, list[dict]]:
    rows = _exact_keys(document, {
        "schema_version", "fixture_id", "case_id", "pages",
    })
    if _native_int(rows["schema_version"], 1, 1) != 1:
        raise _ConfigError()
    if type(rows["fixture_id"]) is not str or rows["fixture_id"] != "controlled-orders-v1":
        raise _ConfigError()
    if type(rows["case_id"]) is not str or rows["case_id"] != config["case_id"]:
        raise _ConfigError()
    pages = rows["pages"]
    if type(pages) is not dict:
        raise _ConfigError()
    result: dict[int, list[dict]] = {}
    for text, items in pages.items():
        if type(text) is not str or not _PAGE_RE.fullmatch(text):
            raise _ConfigError()
        number = int(text)
        if not 1 <= number <= 100 or type(items) is not list:
            raise _ConfigError()
        if any(type(item) is not dict for item in items):
            raise _ConfigError()
        result[number] = items
    try:
        SourceRows.from_pages(result)
    except (TypeError, ValueError):
        raise _ConfigError() from None
    return result


def _payload(ctx: dict, status: str, error_code, reason_code=None) -> dict:
    return {
        "schema_version": 1,
        "command": "ingest-orders",
        "status": status,
        "error_code": error_code,
        "reason_code": reason_code,
        "run_id": ctx["run_id"],
        "tenant_id": ctx["identity"].get("tenant_id") if ctx["identity"] else None,
        "job_id": ctx["identity"].get("job_id") if ctx["identity"] else None,
        "attempt_id": ctx["identity"].get("attempt_id") if ctx["identity"] else None,
        "batch_id": ctx["identity"].get("batch_id") if ctx["identity"] else None,
        "collection": ctx["collection"],
        "ingestion": ctx["ingestion"],
        "cleanup": ctx["cleanup"],
    }


def _write(stream: TextIO, payload: dict) -> None:
    stream.write(json.dumps(
        payload, sort_keys=True, ensure_ascii=False,
        separators=(",", ":"), allow_nan=False,
    ) + "\n")


def _cleanup_summary(value: object):
    if type(value) is not CleanupResult:
        return None
    if type(getattr(value, "closed", None)) is not bool:
        return None
    error_code = getattr(value, "error_code", _MISSING)
    remaining = getattr(value, "remaining", _MISSING)
    run_id = getattr(value, "run_id", _MISSING)
    if error_code is not None and type(error_code) is not str:
        return None
    if type(remaining) is not tuple:
        return None
    if any(type(item) is not str for item in remaining):
        return None
    if run_id is not None and type(run_id) is not str:
        return None
    return {
        "closed": value.closed,
        "error_code": error_code,
        "remaining": list(remaining),
        "run_id": run_id,
    }


def _cleanup_ok(value: object, expected_run_id) -> bool:
    summary = _cleanup_summary(value)
    if summary is None:
        return False
    return (
        summary["closed"] is True
        and summary["error_code"] is None
        and summary["remaining"] == []
        and summary["run_id"] == expected_run_id
    )


def _collection_summary(value: object):
    if type(value) is not CollectionResult:
        return None
    status = getattr(value, "status", _MISSING)
    if status not in ("succeeded", "failed", "waiting_human", "canceled"):
        return None
    error_code = getattr(value, "error_code", _MISSING)
    reason_code = getattr(value, "reason_code", _MISSING)
    run_id = getattr(value, "run_id", _MISSING)
    pages = getattr(value, "pages_observed", _MISSING)
    accepted = getattr(value, "accepted_count", _MISSING)
    issues = getattr(value, "field_issues", _MISSING)
    if error_code is not None and type(error_code) is not str:
        return None
    if reason_code is not None and type(reason_code) is not str:
        return None
    if type(run_id) is not str or type(pages) is not tuple:
        return None
    if any(type(page) is not int for page in pages) or type(accepted) is not int:
        return None
    if type(issues) is not tuple:
        return None
    for issue in issues:
        if (type(getattr(issue, "field", None)) is not str
                or type(getattr(issue, "code", None)) is not str):
            return None
    return {
        "status": status,
        "error_code": error_code,
        "reason_code": reason_code,
        "run_id": run_id,
        "pages_observed": list(pages),
        "accepted_count": accepted,
        "field_issues": [
            {"field": issue.field, "code": issue.code} for issue in issues
        ],
    }


def _ingestion_summary(value: object):
    if value is None:
        return None
    try:
        document = value.to_dict()
    except Exception:
        return None
    if type(document) is not dict or set(document) != {
            "status", "error_code", "created_new_receipt", "receipt"}:
        return None
    if document["status"] not in ("succeeded", "failed"):
        return None
    if type(document["created_new_receipt"]) is not bool:
        return None
    if document["status"] == "failed":
        if type(document["error_code"]) is not str or not document["error_code"]:
            return None
        if document["receipt"] is not None:
            return None
    else:
        if document["error_code"] is not None:
            return None
        receipt = document["receipt"]
        if receipt is not None:
            if type(receipt) is not dict or set(receipt) != {
                    "receipt_id", "batch_id", "entity", "inserted_count",
                    "updated_count", "unchanged_count", "accepted_count"}:
                return None
            if any(type(receipt[key]) is not str for key in
                   ("receipt_id", "batch_id", "entity")):
                return None
            if any(type(receipt[key]) is not int for key in
                   ("inserted_count", "updated_count", "unchanged_count",
                    "accepted_count")):
                return None
    return document


def _identity_output(identity: dict) -> dict:
    return {
        "tenant_id": identity["tenant_id"],
        "job_id": identity["job_id"],
        "attempt_id": identity["attempt_id"],
        "batch_id": identity["batch_id"],
    }


def _argv_syntax(argv) -> bool:
    return (len(argv) == 3 and argv[0] == "ingest-orders"
            and argv[1] == "--config")


def _argv_path_text_ok(argv) -> bool:
    try:
        _native_text(argv[2], 1, 4096)
    except _ConfigError:
        return False
    return True


def _execute(argv, env, ctx: dict) -> tuple[int, dict]:
    if not _argv_syntax(argv):
        return 2, _payload(ctx, "failed", "CLI_ARGUMENT_INVALID")
    try:
        config_text = _native_text(argv[2], 1, 4096)
    except _ConfigError:
        return 2, _payload(ctx, "failed", "CLI_ARGUMENT_INVALID")
    config_path = os.path.abspath(config_text)
    try:
        config = _parse_config(_load_json(config_path, 262144))
        relative = config["source_path"]
        rows_path = relative if os.path.isabs(relative) else os.path.join(
            os.path.dirname(config_path), relative)
        rows = _parse_rows(_load_json(os.path.abspath(rows_path), 2097152), config)
    except (_ConfigError, OSError, UnicodeError, ValueError, TypeError, RecursionError):
        return 2, _payload(ctx, "failed", "CLI_CONFIG_INVALID")
    ctx["identity"] = _identity_output(config["identity"])
    password = env.get(_KEY, _MISSING)
    if password is _MISSING or type(password) is not str:
        return 2, _payload(ctx, "failed", "CLI_CREDENTIAL_MISSING")

    identity = config["identity"]
    collection = config["collection"]
    clock = SystemBoundaryClock()
    cancel = CancelSignal()
    scope = BoundaryScope(
        run_id=str(uuid.uuid4()),
        tenant_id=identity["tenant_id"],
        account_id=identity["account_id"],
        job_id=identity["job_id"],
        attempt_id=identity["attempt_id"],
        platform=identity["platform"],
        shop_external_id=identity["shop_external_id"],
    )
    policy = BoundaryPolicy(
        max_pages=collection["max_pages"],
        max_startup_ms=10000,
        max_navigation_ms=5000,
        max_load_wait_ms=3000,
        max_probe_ms=3000,
        max_total_ms=collection["max_total_ms"],
        max_cleanup_ms=5000,
        max_browser_processes=1,
    )
    start = start_boundary_run(
        fixture_id="controlled-orders-v1", case_id=config["case_id"],
        host="127.0.0.1", scope=scope, policy=policy, clock=clock, cancel=cancel,
    )
    start_run_id = start.run_id if type(start.run_id) is str else None
    ctx["run_id"] = start_run_id
    start_summary = _cleanup_summary(start.cleanup)
    ctx["cleanup"] = start_summary
    start_cleanup_ok = _cleanup_ok(start.cleanup, start.run_id)
    if not start.passed:
        if not start_cleanup_ok:
            return 6, _payload(ctx, "failed", "CLI_CLEANUP_FAILED")
        error_code = start.error_code
        if type(error_code) is not str or not error_code:
            return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
        return 3, _payload(ctx, "failed", error_code)
    run = start.take_run()
    if type(run) is not BoundaryRun:
        return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
    ctx["run_id"] = run.run_id

    collection_result = None
    try:
        request = CollectionRequest(
            fixture_id="controlled-orders-v1",
            case_id=config["case_id"],
            scope=RecordScope(
                tenant_id=UUID(identity["tenant_id"]),
                account_id=UUID(identity["account_id"]),
                platform=identity["platform"],
                shop_external_id=identity["shop_external_id"],
                job_id=UUID(identity["job_id"]),
                attempt_id=UUID(identity["attempt_id"]),
                batch_id=identity["batch_id"],
                observed_at=config["observed"],
            ),
            budget=CollectionBudget(
                max_pages=collection["max_pages"],
                max_records=collection["max_records"],
                max_total_ms=collection["max_total_ms"],
            ),
        )
        source_rows = SourceRows.from_pages(rows)
        collection_result = collect_bounded_orders(
            run=run, request=request, source_rows=source_rows,
            clock=clock, cancel=cancel, start_page=1,
        )
        ctx["collection"] = _collection_summary(collection_result)
    except Exception:
        ctx["collection"] = None

    try:
        cleanup = run.close()
        cleanup_summary = _cleanup_summary(cleanup)
        cleanup_ok = _cleanup_ok(cleanup, run.run_id)
    except Exception:
        cleanup_summary = None
        cleanup_ok = False
    ctx["cleanup"] = cleanup_summary
    if not cleanup_ok:
        return 6, _payload(ctx, "failed", "CLI_CLEANUP_FAILED")

    summary = ctx["collection"]
    if summary is None:
        return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
    status = summary["status"]
    if status == "canceled":
        return 3, _payload(ctx, "failed", "COLLECTION_CANCELLED")
    if status == "failed":
        if type(summary["error_code"]) is not str or not summary["error_code"]:
            return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
        return 3, _payload(ctx, "failed", summary["error_code"])
    if status == "waiting_human":
        if (summary["error_code"] is not None
                or summary["reason_code"] != "login"):
            return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
        return 4, _payload(ctx, "waiting_human", None, "login")
    if status != "succeeded":
        return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")

    orders = getattr(collection_result, "orders", None)
    if type(orders) is not tuple:
        return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
    if not orders:
        return 0, _payload(ctx, "succeeded", None)

    mysql = config["mysql"]
    connection = MySqlConnectionConfig(
        host=mysql["host"], port=mysql["port"], user=mysql["user"],
        password=password, database=mysql["database"],
        connect_timeout_ms=mysql["connect_timeout_ms"],
    )
    try:
        apply_migrations(connection)
    except MigrationError as exc:
        if exc.code not in _MIGRATION_CODES:
            return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
        return 5, _payload(ctx, "failed", exc.code)
    except Exception:
        return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
    try:
        ingestion_context = IngestionContext(
            tenant_id=UUID(identity["tenant_id"]),
            account_id=UUID(identity["account_id"]),
            platform=identity["platform"],
            shop_external_id=identity["shop_external_id"],
            job_id=UUID(identity["job_id"]),
            attempt_id=UUID(identity["attempt_id"]),
            batch_id=identity["batch_id"],
            idempotency_key=identity["idempotency_key"],
            observed_at=config["observed"],
        )
        result = ingest_order_batch(
            port=MySqlIngestionStore(connection), context=ingestion_context,
            orders=orders,
        )
        ingestion = _ingestion_summary(result)
        ctx["ingestion"] = ingestion
        if ingestion is None:
            return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
        if ingestion["status"] == "succeeded":
            return 0, _payload(ctx, "succeeded", None)
        return 5, _payload(ctx, "failed", ingestion["error_code"])
    except Exception:
        ctx["ingestion"] = None
        return 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")


def main(
    argv: Sequence[str] | None = None,
    *,
    stdout: TextIO | None = None,
    env: Mapping[str, str] | None = None,
) -> int:
    """Run the headless ingest-orders command and return its exit code."""
    stream = sys.stdout if stdout is None else stdout
    ctx: dict[str, Any] = {
        "identity": None, "run_id": None, "collection": None,
        "ingestion": None, "cleanup": None,
    }
    try:
        effective_argv = list(sys.argv[1:]) if argv is None else argv
        if (type(effective_argv) not in (list, tuple)
                or any(type(item) is not str for item in effective_argv)
                or not _argv_syntax(effective_argv)
                or not _argv_path_text_ok(effective_argv)):
            code, payload = 2, _payload(ctx, "failed", "CLI_ARGUMENT_INVALID")
        elif env is not None and not isinstance(env, Mapping):
            code, payload = 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
        else:
            code, payload = _execute(
                effective_argv, os.environ if env is None else env, ctx)
    except Exception:
        code, payload = 1, _payload(ctx, "failed", "CLI_INTERNAL_ERROR")
    try:
        _write(stream, payload)
    except Exception:
        pass
    return code


if __name__ == "__main__":
    raise SystemExit(main())
