"""M1 MySQL 8.4 environment probe for ADR-0051 (local synthetic evidence only).

Runs against an isolated local Docker container from the pinned mysql:8.4 image
and a temporary Python 3.12 virtual environment containing the candidate driver
PyMySQL==1.2.4 plus cryptography==51.0.1 (with cffi==2.1.1, pycparser==3.12).
The probe uses only synthetic credentials and a temporary database; it does not
read project secrets, modify repository code, or import implementation modules.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import importlib.metadata
import json
import os
import platform
import socket
import subprocess
import sys
import time
import uuid
from decimal import Decimal
from pathlib import Path

import pymysql
import cryptography

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/test-reports/evidence/m1-mysql-env-probe-2026-12-16.json"
CONTAINER = "m1-mysql-probe-2026-12-16"
IMAGE = "mysql:8.4"
ROOT_PASSWORD = "synthetic-root-pw"
APP_USER = "synthetic_app"
APP_PASSWORD = "synthetic-app-pw"
PLAIN_USER = "synthetic_plain"
PLAIN_PASSWORD = "synthetic-plain-pw"
NOCRYPT_PYTHON = "/tmp/m1-mysql-driver-probe-venv-nocrypto/bin/python"
DATABASE = "synthetic_ingest"


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def snapshot_project() -> dict:
    out = {}
    for rel in ("pyproject.toml", "poetry.lock"):
        path = ROOT / rel
        out[rel] = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
    site_packages = ROOT / ".venv/lib/python3.12/site-packages"
    out["project_venv_has_pymysql"] = (site_packages / "pymysql").exists()
    out["project_venv_has_cryptography"] = (site_packages / "cryptography").exists()
    return out


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def run(cmd: list[str], *, timeout: int = 60) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def connect(*, user: str, password: str, database: str | None, port: int, timeout: int = 5):
    return pymysql.connect(
        host="127.0.0.1", port=port, user=user, password=password,
        database=database, charset="utf8mb4", autocommit=True,
        connect_timeout=timeout, read_timeout=30, write_timeout=30,
        cursorclass=pymysql.cursors.Cursor,
    )


def wait_ready(port: int, *, timeout: float = 90.0) -> dict:
    deadline = time.monotonic() + timeout
    attempts = 0
    last_error = None
    while time.monotonic() < deadline:
        attempts += 1
        try:
            conn = connect(user="root", password=ROOT_PASSWORD, database=None, port=port, timeout=3)
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
            conn.close()
            return {"ready": True, "attempts": attempts, "seconds": round(timeout - (deadline - time.monotonic()), 3)}
        except Exception as exc:  # noqa: BLE001 - probe records the environment failure
            last_error = f"{type(exc).__name__}: {exc}"
            time.sleep(1.0)
    return {"ready": False, "attempts": attempts, "last_error": last_error}


def scalar(conn, sql: str, params=None):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        row = cur.fetchone()
        return None if row is None else row[0]


def main() -> int:
    started = utcnow()
    result: dict = {
        "probe": "m1-mysql-environment-2026-12-16",
        "classification": "m1_mysql_environment_ready_probe",
        "started_utc": started,
        "host": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "executable": sys.executable,
        },
        "driver_probe_environment": {
            "temporary_venv": sys.prefix.startswith("/tmp/m1-mysql-driver-probe-venv"),
            "packages": {
                name: importlib.metadata.version(name)
                for name in ("PyMySQL", "cryptography", "cffi", "pycparser")
            },
            "pymysql_requires_dist": importlib.metadata.requires("PyMySQL"),
            "pymysql_version_string": pymysql.VERSION_STRING,
            "cryptography_version": cryptography.__version__,
            "no_cryptography_probe_venv": {
                "python": NOCRYPT_PYTHON,
                "packages": {"PyMySQL": "1.2.4"},
                "cryptography_installed": False,
            },
        },
        "project_environment_before": snapshot_project(),
        "checks": [],
        "notes": [],
        "synthetic_credentials_only": True,
    }

    def check(name: str, ok: bool, detail=None) -> None:
        result["checks"].append({"name": name, "ok": bool(ok), "detail": detail})

    image = run(["docker", "image", "inspect", IMAGE, "--format", "{{.Id}}|{{json .RepoDigests}}|{{.Os}}/{{.Architecture}}"])
    image_info = image.stdout.strip()
    result["image"] = {
        "ref": IMAGE,
        "inspect": image_info,
        "inspect_exit": image.returncode,
    }
    docker_version = run(["docker", "version", "--format", "{{.Server.Version}}"])
    result["docker_server_version"] = docker_version.stdout.strip()
    if image.returncode != 0:
        check("docker_image_present", False, image.stderr.strip())
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return 1

    port = free_port()
    run_args = [
        "docker", "run", "-d", "--rm", "--name", CONTAINER,
        "-p", f"127.0.0.1:{port}:3306",
        "-e", f"MYSQL_ROOT_PASSWORD={ROOT_PASSWORD}",
        "-e", f"MYSQL_DATABASE={DATABASE}",
        IMAGE,
    ]
    result["container_run_args_redacted"] = [
        arg if not arg.startswith("MYSQL_ROOT_PASSWORD=") else "MYSQL_ROOT_PASSWORD=<synthetic-redacted>"
        for arg in run_args
    ]
    run_started = utcnow()
    run_proc = run(run_args)
    run_finished = utcnow()
    result["container_start"] = {
        "started_utc": run_started,
        "finished_utc": run_finished,
        "exit_code": run_proc.returncode,
        "stdout": run_proc.stdout.strip(),
        "stderr": run_proc.stderr.strip(),
    }
    if run_proc.returncode != 0:
        check("container_started", False, run_proc.stderr.strip())
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return 1
    container_id = run_proc.stdout.strip()
    result["container_id"] = container_id[:12]
    result["container_port"] = port

    try:
        ready = wait_ready(port)
        result["readiness"] = ready
        check("container_ready", ready["ready"], ready)

        conn = connect(user="root", password=ROOT_PASSWORD, database=DATABASE, port=port)
        try:
            server = {}
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT VERSION(), @@version_comment, @@sql_mode, @@time_zone, "
                    "@@system_time_zone, @@transaction_isolation, @@character_set_server, "
                    "@@collation_server, @@innodb_deadlock_detect, @@innodb_lock_wait_timeout"
                )
                row = cur.fetchone()
                keys = [
                    "version", "version_comment", "sql_mode", "time_zone",
                    "system_time_zone", "transaction_isolation", "character_set_server",
                    "collation_server", "innodb_deadlock_detect", "innodb_lock_wait_timeout",
                ]
                server = dict(zip(keys, row))
            result["server"] = server
            check("server_version_8_4_13", str(server["version"]).startswith("8.4.13"), server["version"])
            check("strict_sql_mode", "STRICT_TRANS_TABLES" in str(server["sql_mode"]), server["sql_mode"])
            check("deadlock_detection_on", str(server["innodb_deadlock_detect"]) in {"1", "ON"}, server["innodb_deadlock_detect"])
            check("charset_utf8mb4", server["character_set_server"] == "utf8mb4", server["character_set_server"])

            with conn.cursor() as cur:
                cur.execute("CREATE USER %s@'%%' IDENTIFIED WITH caching_sha2_password BY %s", (APP_USER, APP_PASSWORD))
                cur.execute(f"GRANT ALL PRIVILEGES ON `{DATABASE}`.* TO %s@'%%'", (APP_USER,))
                cur.execute("SELECT plugin FROM mysql.user WHERE user=%s", (APP_USER,))
                plugin = cur.fetchone()[0]
                cur.execute("CREATE USER %s@'%%' IDENTIFIED WITH caching_sha2_password BY %s", (PLAIN_USER, PLAIN_PASSWORD))
                cur.execute(f"GRANT ALL PRIVILEGES ON `{DATABASE}`.* TO %s@'%%'", (PLAIN_USER,))
            result["app_user_auth_plugin"] = plugin
            check("app_user_caching_sha2", plugin == "caching_sha2_password", plugin)
        finally:
            conn.close()

        # Connect as the non-root app user via PyMySQL (caching_sha2 full auth path).
        app_conn = connect(user=APP_USER, password=APP_PASSWORD, database=DATABASE, port=port)
        try:
            check("app_user_pymysql_connect", scalar(app_conn, "SELECT 1") == 1)
            with app_conn.cursor() as cur:
                cur.execute("SET SESSION time_zone='+00:00'")
                cur.execute("SET SESSION transaction_isolation='READ-COMMITTED'")
                cur.execute("SET SESSION innodb_lock_wait_timeout=10")
                cur.execute("SELECT @@time_zone, @@transaction_isolation, @@innodb_lock_wait_timeout")
                tz, iso, lwt = cur.fetchone()
            check("session_settings", (tz == "+00:00" and iso == "READ-COMMITTED" and int(lwt) == 10), [tz, iso, lwt])
            with app_conn.cursor() as cur:
                cur.execute("SHOW SESSION STATUS LIKE 'Ssl_cipher'")
                ssl_row = cur.fetchone()
            ssl_cipher = None if ssl_row is None else ssl_row[1]
            result["connection_tls"] = {"ssl_cipher": ssl_cipher, "tls_used": bool(ssl_cipher)}
            check("opportunistic_tls_default", bool(ssl_cipher), ssl_cipher)

            # Fresh caching_sha2 user: plaintext full auth without cryptography must fail,
            # and succeed with cryptography installed.
            nocrypt_code = (
                "import pymysql\n"
                f"pymysql.connect(host='127.0.0.1', port={port}, user={PLAIN_USER!r}, "
                f"password={PLAIN_PASSWORD!r}, database={DATABASE!r}, charset='utf8mb4', "
                "ssl_disabled=True, connect_timeout=5)\n"
            )
            nocrypt_proc = run([NOCRYPT_PYTHON, "-c", nocrypt_code], timeout=30)
            nocrypt_tail = "\n".join((nocrypt_proc.stderr or "").strip().splitlines()[-3:])
            result["plaintext_without_cryptography"] = {
                "exit_code": nocrypt_proc.returncode,
                "error_tail": nocrypt_tail,
            }
            check(
                "plaintext_requires_cryptography",
                nocrypt_proc.returncode != 0 and "cryptography" in (nocrypt_proc.stderr or "").lower(),
                result["plaintext_without_cryptography"],
            )
            plain_conn = pymysql.connect(
                host="127.0.0.1", port=port, user=PLAIN_USER, password=PLAIN_PASSWORD,
                database=DATABASE, charset="utf8mb4", autocommit=True, connect_timeout=5,
                ssl_disabled=True,
            )
            try:
                with plain_conn.cursor() as cur:
                    cur.execute("SHOW SESSION STATUS LIKE 'Ssl_cipher'")
                    plain_ssl_row = cur.fetchone()
                    plain_cipher = None if plain_ssl_row is None else plain_ssl_row[1]
                    cur.execute("SELECT 1")
                    plain_ok = cur.fetchone()[0] == 1
            finally:
                plain_conn.close()
            result["plaintext_with_cryptography"] = {"ssl_cipher": plain_cipher, "select_1": plain_ok}
            check(
                "plaintext_connection_with_cryptography",
                plain_ok and not plain_cipher,
                result["plaintext_with_cryptography"],
            )

            with app_conn.cursor() as cur:
                cur.execute("DROP TABLE IF EXISTS probe_child")
                cur.execute("DROP TABLE IF EXISTS probe_parent")
                cur.execute(
                    """
                    CREATE TABLE probe_parent (
                      id CHAR(36) NOT NULL PRIMARY KEY,
                      ext VARCHAR(64) NOT NULL COLLATE utf8mb4_bin,
                      amount DECIMAL(20,4) NOT NULL CHECK (amount >= 0),
                      ts DATETIME(6) NOT NULL,
                      payload JSON NOT NULL,
                      UNIQUE KEY uq_ext (ext)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE probe_child (
                      cid CHAR(36) NOT NULL PRIMARY KEY,
                      parent_id CHAR(36) NOT NULL,
                      count INT NOT NULL DEFAULT 0 CHECK (count BETWEEN 0 AND 1000),
                      updated_at DATETIME(6) NOT NULL,
                      CONSTRAINT fk_probe_child_parent FOREIGN KEY (parent_id) REFERENCES probe_parent(id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin
                    """
                )
                cur.execute(
                    "SELECT COLUMN_NAME, DATA_TYPE, NUMERIC_PRECISION, NUMERIC_SCALE, DATETIME_PRECISION, COLLATION_NAME "
                    "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=%s AND TABLE_NAME='probe_parent'",
                    (DATABASE,),
                )
                cols = {r[0]: r[1:] for r in cur.fetchall()}
            result["probe_columns"] = {k: [None if v is None else str(x) for x in v] for k, v in cols.items()}
            check(
                "column_types",
                cols["amount"][:3] == ("decimal", 20, 4)
                and cols["ts"][3] == 6
                and cols["ext"][4] == "utf8mb4_bin"
                and cols["payload"][0] == "json",
                {k: [None if y is None else str(y) for y in v] for k, v in cols.items()},
            )

            # Decimal / DATETIME(6) / JSON / case-sensitive collation roundtrip.
            parent_id = str(uuid.uuid4())
            ts_value = dt.datetime(2026, 12, 2, 0, 0, 0, 123456)
            with app_conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO probe_parent (id, ext, amount, ts, payload) VALUES (%s, %s, %s, %s, %s)",
                    (parent_id, "SYN-Shop-A", Decimal("9999999999999999.9999"), ts_value, json.dumps({"k": "中文", "n": 1}, ensure_ascii=False)),
                )
                cur.execute("SELECT amount, ts, payload FROM probe_parent WHERE id=%s", (parent_id,))
                amount, ts, payload = cur.fetchone()
            check(
                "decimal_datetime_json_roundtrip",
                amount == Decimal("9999999999999999.9999")
                and ts == ts_value
                and json.loads(payload) == {"k": "中文", "n": 1},
                [str(amount), ts.isoformat(), payload],
            )
            with app_conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO probe_parent (id, ext, amount, ts, payload) VALUES (%s, %s, %s, %s, %s)",
                    (str(uuid.uuid4()), "syn-shop-a", Decimal("0.0000"), ts_value, "{}"),
                )
                cur.execute("SELECT COUNT(*) FROM probe_parent WHERE ext=%s", ("SYN-Shop-A",))
                exact = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM probe_parent")
                total = cur.fetchone()[0]
                cur.execute("SELECT amount FROM probe_parent WHERE ext=%s", ("syn-shop-a",))
                zero_amount = cur.fetchone()[0]
            check("utf8mb4_bin_case_sensitive_unique", exact == 1 and total == 2, {"exact": exact, "total": total})
            check("decimal_zero_roundtrip", zero_amount == Decimal("0.0000"), str(zero_amount))

            # CHECK / NOT NULL / UNIQUE / FK rejections.
            budget_ts = dt.datetime(2026, 12, 2, 1, 2, 3, 456789)

            def expect_error(sql: str, params, expected_codes: set[int]) -> tuple[bool, object]:
                try:
                    with app_conn.cursor() as cur:
                        cur.execute(sql, params)
                    return False, "no_error"
                except pymysql.err.MySQLError as exc:
                    code = exc.args[0] if exc.args else None
                    return code in expected_codes, {"code": code, "message": str(exc)[:120]}

            ok_neg, d_neg = expect_error(
                "INSERT INTO probe_parent (id, ext, amount, ts, payload) VALUES (%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), "neg", Decimal("-1.0000"), ts_value, "{}"),
                {3819},
            )
            check("check_constraint_rejects_negative", ok_neg, d_neg)
            ok_null, d_null = expect_error(
                "INSERT INTO probe_parent (id, ext, amount, ts, payload) VALUES (%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), None, Decimal("1.0000"), ts_value, "{}"),
                {1048},
            )
            check("not_null_rejects_null", ok_null, d_null)
            ok_dup, d_dup = expect_error(
                "INSERT INTO probe_parent (id, ext, amount, ts, payload) VALUES (%s,%s,%s,%s,%s)",
                (str(uuid.uuid4()), "SYN-Shop-A", Decimal("1.0000"), ts_value, "{}"),
                {1062},
            )
            check("unique_rejects_duplicate", ok_dup, d_dup)
            ok_fk, d_fk = expect_error(
                "INSERT INTO probe_child (cid, parent_id, count, updated_at) VALUES (%s,%s,%s,%s)",
                (str(uuid.uuid4()), str(uuid.uuid4()), 0, budget_ts),
                {1452},
            )
            check("foreign_key_rejects_orphan", ok_fk, d_fk)
            ok_chk2, d_chk2 = expect_error(
                "INSERT INTO probe_child (cid, parent_id, count, updated_at) VALUES (%s,%s,%s,%s)",
                (str(uuid.uuid4()), parent_id, 1001, budget_ts),
                {3819},
            )
            check("check_constraint_rejects_range", ok_chk2, d_chk2)

            # ON DUPLICATE KEY UPDATE no-op keeps count and updated_at unchanged.
            with app_conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO probe_child (cid, parent_id, count, updated_at) VALUES (%s,%s,%s,%s)",
                    ("budget-row", parent_id, 7, budget_ts),
                )
                cur.execute("UPDATE probe_child SET count=0 WHERE cid='budget-row'")
            with app_conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO probe_child (cid, parent_id, count, updated_at) VALUES (%s,%s,%s,%s) "
                    "ON DUPLICATE KEY UPDATE count = count",
                    ("budget-row", parent_id, 0, dt.datetime(2026, 12, 2, 5, 5, 5, 5)),
                )
                cur.execute("SELECT count, updated_at FROM probe_child WHERE cid='budget-row'")
                count_after, updated_after = cur.fetchone()
            check(
                "on_duplicate_key_noop",
                count_after == 0 and updated_after == budget_ts,
                {"count": count_after, "updated_at": updated_after.isoformat()},
            )

            # Rollback leaves no rows.
            rollback_id = str(uuid.uuid4())
            app_conn.autocommit(False)
            try:
                with app_conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO probe_parent (id, ext, amount, ts, payload) VALUES (%s,%s,%s,%s,%s)",
                        (rollback_id, "rollback-row", Decimal("1.0000"), ts_value, "{}"),
                    )
                app_conn.rollback()
            finally:
                app_conn.autocommit(True)
            check("transaction_rollback_removes_row", scalar(app_conn, "SELECT COUNT(*) FROM probe_parent WHERE id=%s", (rollback_id,)) == 0)

            # FOR UPDATE lock wait timeout (1205) and deadlock detection (1213).
            lock_conn = connect(user=APP_USER, password=APP_PASSWORD, database=DATABASE, port=port)
            wait_conn = connect(user=APP_USER, password=APP_PASSWORD, database=DATABASE, port=port)
            try:
                lock_conn.autocommit(False)
                wait_conn.autocommit(False)
                with lock_conn.cursor() as cur:
                    cur.execute("SET SESSION innodb_lock_wait_timeout=1")
                    cur.execute("SELECT count FROM probe_child WHERE cid='budget-row' FOR UPDATE")
                lock_started = time.monotonic()
                wait_code = None
                with wait_conn.cursor() as cur:
                    cur.execute("SET SESSION innodb_lock_wait_timeout=1")
                    try:
                        cur.execute("SELECT count FROM probe_child WHERE cid='budget-row' FOR UPDATE")
                    except pymysql.err.MySQLError as exc:
                        wait_code = exc.args[0] if exc.args else None
                lock_elapsed = round(time.monotonic() - lock_started, 3)
                for conn_obj in (wait_conn, lock_conn):
                    try:
                        conn_obj.rollback()
                    except pymysql.err.MySQLError:
                        pass
                check("lock_wait_timeout_1205", wait_code == 1205, {"code": wait_code, "elapsed_s": lock_elapsed})
            finally:
                lock_conn.close()
                wait_conn.close()

            # Deadlock: two transactions lock two rows in opposite order.
            import threading
            with app_conn.cursor() as cur:
                cur.execute("DELETE FROM probe_child WHERE cid IN ('dl-a','dl-b')")
                cur.execute(
                    "INSERT INTO probe_child (cid, parent_id, count, updated_at) VALUES ('dl-a', %s, 1, %s), ('dl-b', %s, 2, %s)",
                    (parent_id, budget_ts, parent_id, budget_ts),
                )
            c1 = connect(user=APP_USER, password=APP_PASSWORD, database=DATABASE, port=port)
            c2 = connect(user=APP_USER, password=APP_PASSWORD, database=DATABASE, port=port)
            deadlock_codes: list[int | None] = []
            try:
                c1.autocommit(False)
                c2.autocommit(False)
                with c1.cursor() as cur:
                    cur.execute("SELECT count FROM probe_child WHERE cid='dl-a' FOR UPDATE")
                with c2.cursor() as cur:
                    cur.execute("SELECT count FROM probe_child WHERE cid='dl-b' FOR UPDATE")
                err1: list[int | None] = []

                def c1_second() -> None:
                    try:
                        with c1.cursor() as cur:
                            cur.execute("SELECT count FROM probe_child WHERE cid='dl-b' FOR UPDATE")
                        err1.append(None)
                    except pymysql.err.MySQLError as exc:
                        err1.append(exc.args[0] if exc.args else None)

                t = threading.Thread(target=c1_second)
                t.start()
                time.sleep(0.5)
                err2 = None
                try:
                    with c2.cursor() as cur:
                        cur.execute("SELECT count FROM probe_child WHERE cid='dl-a' FOR UPDATE")
                except pymysql.err.MySQLError as exc:
                    err2 = exc.args[0] if exc.args else None
                t.join(timeout=10)
                deadlock_codes = [err1[0] if err1 else None, err2]
                try:
                    c1.rollback()
                except pymysql.err.MySQLError:
                    pass
                try:
                    c2.rollback()
                except pymysql.err.MySQLError:
                    pass
            finally:
                c1.close()
                c2.close()
            check("deadlock_1213_observed", 1213 in deadlock_codes, deadlock_codes)

            # UTC_TIMESTAMP(6) is UTC and microsecond precision.
            now_row = scalar(app_conn, "SELECT UTC_TIMESTAMP(6)")
            delta = abs((now_row.replace(tzinfo=dt.timezone.utc) - dt.datetime.now(dt.timezone.utc)).total_seconds())
            check("utc_timestamp_is_utc", delta < 5.0, {"utc_timestamp": now_row.isoformat(), "delta_s": round(delta, 3)})

            # Restart persistence: commit a marker, restart container, verify.
            marker = str(uuid.uuid4())
            with app_conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO probe_parent (id, ext, amount, ts, payload) VALUES (%s,%s,%s,%s,%s)",
                    (marker, "restart-marker", Decimal("12.3000"), ts_value, json.dumps({"persist": True})),
                )
            started_before = run(["docker", "inspect", CONTAINER, "--format", "{{.State.StartedAt}}|{{.State.Running}}"]).stdout.strip()
            restart_started = utcnow()
            restart_proc = run(["docker", "restart", CONTAINER], timeout=90)
            restart_finished = utcnow()
            ready_after = wait_ready(port)
            started_after = run(["docker", "inspect", CONTAINER, "--format", "{{.State.StartedAt}}|{{.State.Running}}"]).stdout.strip()
            app_conn_after = connect(user=APP_USER, password=APP_PASSWORD, database=DATABASE, port=port)
            try:
                with app_conn_after.cursor() as cur:
                    cur.execute("SELECT amount, ts FROM probe_parent WHERE id=%s", (marker,))
                    persisted = cur.fetchone()
            finally:
                app_conn_after.close()
            result["restart"] = {
                "started_utc": restart_started,
                "finished_utc": restart_finished,
                "exit_code": restart_proc.returncode,
                "state_before": started_before,
                "state_after": started_after,
                "ready_after": ready_after,
                "persisted_row": None if persisted is None else [str(persisted[0]), persisted[1].isoformat()],
            }
            check(
                "restart_persistence",
                restart_proc.returncode == 0
                and ready_after["ready"]
                and started_before != started_after
                and persisted == (Decimal("12.3000"), ts_value),
                result["restart"],
            )
        finally:
            app_conn.close()
    finally:
        stop = run(["docker", "stop", "-t", "10", CONTAINER], timeout=30)
        remaining = run(["docker", "ps", "-a", "--filter", f"name=^{CONTAINER}$", "--format", "{{.Names}}"])
        result["container_stop"] = {
            "exit_code": stop.returncode,
            "stderr": stop.stderr.strip(),
            "remaining_container_names": [line for line in remaining.stdout.splitlines() if line.strip()],
        }
        check(
            "container_removed_after_stop",
            stop.returncode == 0 and not result["container_stop"]["remaining_container_names"],
            result["container_stop"],
        )

    result["project_environment_after"] = snapshot_project()
    result["project_environment_unchanged"] = (
        result["project_environment_before"] == result["project_environment_after"]
    )
    check("project_environment_unchanged", result["project_environment_unchanged"], result["project_environment_before"])
    result["finished_utc"] = utcnow()
    result["all_checks_passed"] = all(c["ok"] for c in result["checks"])
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if result["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
