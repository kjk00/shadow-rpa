"""M20 host-orchestrated evidence: MySQL restart persistence and replay continuity.

Runs against an isolated mysql:8.4 container (pinned by digest) bound to
127.0.0.1 on a dynamic port. The container is stopped and started again with
the same container (same local writable layer) to verify committed rows survive
a real MySQL restart and that idempotent replay / batch reuse / budget
continuity behave per ADR-0050 r4. The container is removed at the end.
"""
from __future__ import annotations

import hashlib
import json
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/Users/jj/ai-project/lunwenxiugai/shadow-rpa")
EVID = ROOT / "docs/test-reports/evidence"
IMAGE = "sha256:a81d043930e51745522bd5c430961cf8286f0a23f0a9a2a6e0108f7ea71b0902"
CONTAINER = "m1-control-ingestion-m20-20261216"
ROOT_PASSWORD = "synthetic-m20-root-pass"
DATABASE = "synthetic_ingest"
OUT = EVID / "m1-control-plane-order-ingestion-m20-restart-2026-12-16.json"

sys.path.insert(0, str(ROOT / "src"))

from shadow_rpa.control import ingestion, mysql_store  # noqa: E402
from shadow_rpa.domain.orders import CanonicalOrder  # noqa: E402
import pymysql  # noqa: E402


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def run(args, *, timeout=120):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)


def wait_ready(port: int):
    started = time.time()
    attempts = 0
    last_error = None
    while time.time() - started < 90:
        attempts += 1
        try:
            conn = pymysql.connect(
                host="127.0.0.1",
                port=port,
                user="root",
                password=ROOT_PASSWORD,
                database=DATABASE,
                connect_timeout=2,
            )
            conn.close()
            return {"ready": True, "attempts": attempts, "seconds": round(time.time() - started, 3)}
        except Exception as exc:  # noqa: BLE001
            last_error = f"{type(exc).__name__}"
            time.sleep(1)
    return {"ready": False, "attempts": attempts, "seconds": round(time.time() - started, 3), "last_error": last_error}


def parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def make_context(fixture, *, key, batch=None, attempt=None):
    identity = fixture["identity"]
    return ingestion.IngestionContext(
        tenant_id=__import__("uuid").UUID(identity["tenant_id"]),
        account_id=__import__("uuid").UUID(identity["account_id"]),
        platform=identity["platform"],
        shop_external_id=identity["shop_external_id"],
        job_id=__import__("uuid").UUID(identity["job_id"]),
        attempt_id=__import__("uuid").UUID(attempt or identity["attempt_id"]),
        batch_id=batch or identity["batch_id"],
        idempotency_key=key,
        observed_at=parse_utc(identity["observed_at"]),
    )


def make_orders(fixture, context):
    orders = []
    for row in fixture["baseline"]["orders"]:
        exp = row["expected"]
        prov = {
            "platform": context.platform,
            "shop_external_id": context.shop_external_id,
            "job_id": str(context.job_id),
            "attempt_id": str(context.attempt_id),
            "observed_at": context.observed_at.isoformat().replace("+00:00", "Z"),
            "batch_id": context.batch_id,
            "page": exp["provenance"]["page"],
            "fixture_id": "controlled-orders-v1",
            "case_id": "baseline",
        }
        orders.append(
            CanonicalOrder(
                tenant_id=context.tenant_id,
                account_id=context.account_id,
                external_id=exp["external_id"],
                status=exp["status"],
                total_amount=__import__("decimal").Decimal(exp["total_amount"]),
                currency=exp["currency"],
                source_created_at=parse_utc(exp["source_created_at"]),
                source_created_at_raw=exp["source_created_at_raw"],
                source_updated_at=parse_utc(exp["source_updated_at"]),
                source_updated_at_raw=exp["source_updated_at_raw"],
                source_timezone=exp["source_timezone"],
                provenance=prov,
            )
        )
    return tuple(orders)


def query(database, sql, params=None):
    conn = pymysql.connect(
        host="127.0.0.1",
        port=port,
        user="root",
        password=ROOT_PASSWORD,
        database=database,
        charset="utf8mb4",
        autocommit=True,
        connect_timeout=5,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def snapshot(database):
    out = {}
    for table in (
        "ingestion_attempt_budget",
        "ingestion_receipt",
        "ingestion_idempotency",
        "order_record",
        "audit_event",
        "outbox_event",
    ):
        rows = query(database, f"SELECT * FROM {table} ORDER BY 1")
        out[table] = [
            [value.isoformat() if hasattr(value, "isoformat") else str(value) for value in row]
            for row in rows
        ]
    return out


port = free_port()
docker_args = [
    "docker", "run", "-d",
    "--name", CONTAINER,
    "-p", f"127.0.0.1:{port}:3306",
    "-e", f"MYSQL_ROOT_PASSWORD={ROOT_PASSWORD}",
    "-e", f"MYSQL_DATABASE={DATABASE}",
    IMAGE,
]
result = {
    "classification": "m1_control_plane_order_ingestion_m20_mysql_restart_persistence",
    "container_run_args_redacted": [
        arg if not arg.startswith("MYSQL_ROOT_PASSWORD=") else "MYSQL_ROOT_PASSWORD=<synthetic-redacted>"
        for arg in docker_args
    ],
    "image": IMAGE,
    "container_port": port,
    "started_utc": utcnow(),
}
start_proc = run(docker_args)
result["container_start_exit_code"] = start_proc.returncode
result["container_id"] = start_proc.stdout.strip()[:12]
if start_proc.returncode != 0:
    result["container_start_stderr"] = start_proc.stderr.strip()
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    raise SystemExit(1)

try:
    result["readiness_before"] = wait_ready(port)
    assert result["readiness_before"]["ready"], result["readiness_before"]
    fixture = json.loads((ROOT / "docs/test-fixtures/controlled-browser-v1.json").read_text(encoding="utf-8"))
    config = mysql_store.MySqlConnectionConfig(
        host="127.0.0.1",
        port=port,
        user="root",
        password=ROOT_PASSWORD,
        database=DATABASE,
        connect_timeout_ms=5000,
    )
    migration_status = mysql_store.apply_migrations(config)
    result["migration_status"] = migration_status.to_dict()
    store = mysql_store.MySqlIngestionStore(config)
    ctx = make_context(fixture, key="KEY-0001")
    orders = make_orders(fixture, ctx)
    first = ingestion.ingest_order_batch(port=store, context=ctx, orders=orders)
    result["first_ingest"] = {
        "status": first.status,
        "error_code": first.error_code,
        "created_new_receipt": first.created_new_receipt,
        "receipt": None if first.receipt is None else first.receipt.to_dict(),
    }
    assert first.status == "succeeded" and first.created_new_receipt is True
    before_snapshot = snapshot(DATABASE)
    result["snapshot_before_restart"] = before_snapshot
    started_before = run(["docker", "inspect", CONTAINER, "--format", "{{.State.StartedAt}}|{{.State.Running}}"]).stdout.strip()
    result["container_state_before_restart"] = started_before

    stop_proc = run(["docker", "stop", "-t", "10", CONTAINER], timeout=40)
    result["stop_exit_code"] = stop_proc.returncode
    state_stopped = run(["docker", "inspect", CONTAINER, "--format", "{{.State.Running}}"]).stdout.strip()
    result["container_running_after_stop"] = state_stopped
    start_again = run(["docker", "start", CONTAINER], timeout=60)
    result["restart_start_exit_code"] = start_again.returncode
    result["restart_started_utc"] = utcnow()
    result["readiness_after_restart"] = wait_ready(port)
    assert result["readiness_after_restart"]["ready"], result["readiness_after_restart"]
    started_after = run(["docker", "inspect", CONTAINER, "--format", "{{.State.StartedAt}}|{{.State.Running}}"]).stdout.strip()
    result["container_state_after_restart"] = started_after
    result["started_at_changed"] = started_before.split("|")[0] != started_after.split("|")[0]

    after_snapshot = snapshot(DATABASE)
    result["snapshot_after_restart"] = after_snapshot
    result["snapshot_identical_after_restart"] = before_snapshot == after_snapshot

    replay = ingestion.ingest_order_batch(port=store, context=ctx, orders=orders)
    result["same_key_replay"] = {
        "status": replay.status,
        "error_code": replay.error_code,
        "created_new_receipt": replay.created_new_receipt,
        "receipt": None if replay.receipt is None else replay.receipt.to_dict(),
        "same_receipt_id": replay.receipt is not None and replay.receipt.receipt_id == first.receipt.receipt_id,
    }
    result["snapshot_after_replay_identical"] = snapshot(DATABASE) == before_snapshot

    reuse_ctx = make_context(fixture, key="KEY-0002")
    reuse = ingestion.ingest_order_batch(port=store, context=reuse_ctx, orders=make_orders(fixture, reuse_ctx))
    result["same_batch_new_key_reuse"] = {
        "status": reuse.status,
        "error_code": reuse.error_code,
        "created_new_receipt": reuse.created_new_receipt,
        "receipt": None if reuse.receipt is None else reuse.receipt.to_dict(),
        "same_receipt_id": reuse.receipt is not None and reuse.receipt.receipt_id == first.receipt.receipt_id,
        "budget_after": query(DATABASE, "SELECT receipt_count FROM ingestion_attempt_budget")[0][0],
    }

    new_batch_ctx = make_context(fixture, key="KEY-0003", batch="SYN-BATCH-002")
    new_batch = ingestion.ingest_order_batch(
        port=store, context=new_batch_ctx, orders=make_orders(fixture, new_batch_ctx)
    )
    result["new_batch_ingest"] = {
        "status": new_batch.status,
        "error_code": new_batch.error_code,
        "created_new_receipt": new_batch.created_new_receipt,
        "receipt": None if new_batch.receipt is None else new_batch.receipt.to_dict(),
        "budget_after": query(DATABASE, "SELECT receipt_count FROM ingestion_attempt_budget")[0][0],
        "receipt_count_rows": query(DATABASE, "SELECT COUNT(*) FROM ingestion_receipt")[0][0],
        "idempotency_rows": query(DATABASE, "SELECT COUNT(*) FROM ingestion_idempotency")[0][0],
        "order_rows": query(DATABASE, "SELECT COUNT(*) FROM order_record")[0][0],
    }

    result["checks"] = {
        "migration_v1": result["migration_status"] == {"applied_versions": [1], "current_version": 1},
        "first_ingest_inserted_3": first.receipt is not None and first.receipt.inserted_count == 3,
        "container_restarted": result["started_at_changed"] and state_stopped == "false",
        "snapshot_identical_after_restart": result["snapshot_identical_after_restart"],
        "same_key_replay_no_new_receipt": (
            replay.status == "succeeded"
            and replay.created_new_receipt is False
            and result["same_key_replay"]["same_receipt_id"]
            and result["snapshot_after_replay_identical"]
        ),
        "same_batch_reuse_no_budget_change": (
            reuse.status == "succeeded"
            and reuse.created_new_receipt is False
            and result["same_batch_new_key_reuse"]["same_receipt_id"]
            and result["same_batch_new_key_reuse"]["budget_after"] == 1
        ),
        "new_batch_budget_continues": (
            new_batch.status == "succeeded"
            and new_batch.created_new_receipt is True
            and result["new_batch_ingest"]["budget_after"] == 2
            and result["new_batch_ingest"]["receipt_count_rows"] == 2
            and result["new_batch_ingest"]["idempotency_rows"] == 3
            and result["new_batch_ingest"]["order_rows"] == 3
        ),
    }
    result["all_checks_passed"] = all(result["checks"].values())
    result["finished_utc"] = utcnow()
finally:
    run(["docker", "stop", "-t", "10", CONTAINER], timeout=40)
    run(["docker", "rm", "-f", CONTAINER], timeout=40)
    remaining = run(["docker", "ps", "-a", "--filter", f"name=^{CONTAINER}$", "--format", "{{.Names}}"])
    result["remaining_container_names"] = [x for x in remaining.stdout.splitlines() if x.strip()]
    result["finished_utc"] = utcnow()
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

metadata = {
    "classification": "m1_control_plane_order_ingestion_m20_mysql_restart_persistence_metadata",
    "script_path": str(Path(__file__).relative_to(ROOT)),
    "script_sha256": sha256_file(Path(__file__)),
    "output_path": str(OUT.relative_to(ROOT)),
    "output_sha256": sha256_file(OUT),
    "all_checks_passed": result.get("all_checks_passed"),
    "started_utc": result.get("started_utc"),
    "finished_utc": result.get("finished_utc"),
    "image": IMAGE,
    "container_id": result.get("container_id"),
    "container_port": port,
    "synthetic_credentials_only": True,
    "inputs": {
        "docs/test-fixtures/controlled-browser-v1.json": sha256_file(ROOT / "docs/test-fixtures/controlled-browser-v1.json"),
        "src/shadow_rpa/control/__init__.py": sha256_file(ROOT / "src/shadow_rpa/control/__init__.py"),
        "src/shadow_rpa/control/ingestion.py": sha256_file(ROOT / "src/shadow_rpa/control/ingestion.py"),
        "src/shadow_rpa/control/mysql_store.py": sha256_file(ROOT / "src/shadow_rpa/control/mysql_store.py"),
        "src/shadow_rpa/control/migrations.py": sha256_file(ROOT / "src/shadow_rpa/control/migrations.py"),
        "docs/adr/0050-m1-control-plane-order-ingestion-contract.md": sha256_file(ROOT / "docs/adr/0050-m1-control-plane-order-ingestion-contract.md"),
        "docs/test-plans/m1-control-plane-order-ingestion-v1.md": sha256_file(ROOT / "docs/test-plans/m1-control-plane-order-ingestion-v1.md"),
        "pyproject.toml": sha256_file(ROOT / "pyproject.toml"),
        "poetry.lock": sha256_file(ROOT / "poetry.lock"),
    },
}
(EVID / "m1-control-plane-order-ingestion-m20-restart-2026-12-16.metadata.json").write_text(
    json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps({"checks": result.get("checks"), "all_checks_passed": result.get("all_checks_passed"), "remaining": result.get("remaining_container_names")}, indent=2))
