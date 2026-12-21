#!/usr/bin/env python3
"""M1 browser environment probe phase 02 (2026-12-15).

Follow-up diagnostic to the phase-01 probe: records that default Chromium
sandbox initialization failed in this execution environment and observes
whether the shared-cache headless shell can launch with --no-sandbox.
Still non-qualifying: no Playwright binding, no network isolation evidence.
"""
from __future__ import annotations

import hashlib
import http.server
import json
import shutil
import socket
import subprocess
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PREFIX = "docs/test-reports/evidence/m1-browser-env-probe-2026-12-15"
PHASE01 = ROOT / (PREFIX + ".json")
OUTPUT = ROOT / (PREFIX + "-02.json")
BINARY = (
    Path.home()
    / "Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell"
)
MARKER = "M1-PROBE-MARKER-2026-12-15"


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        body = (
            "<!doctype html><html><head><meta charset='utf-8'><title>probe</title></head>"
            f"<body><p id='marker'>{MARKER}</p></body></html>"
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


def smoke(host: str) -> dict[str, object]:
    result: dict[str, object] = {
        "host": host,
        "qualification": "non_qualifying_local_observation_not_project_dependency",
        "flags": ["--no-sandbox", "--headless", "--disable-gpu"],
        "status": "blocked",
    }
    if not BINARY.is_file():
        result["detail"] = "binary_missing"
        return result
    family = socket.AF_INET6 if ":" in host else socket.AF_INET

    class Server(http.server.ThreadingHTTPServer):
        address_family = family

    server = None
    profile = None
    thread = None
    try:
        server = Server((host, 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        profile = tempfile.mkdtemp(prefix="shadow-rpa-m1-probe2-")
        url = f"http://[{host}]:{port}/" if ":" in host else f"http://127.0.0.1:{port}/"
        arguments = [
            str(BINARY),
            "--no-sandbox",
            "--headless",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-background-networking",
            "--disable-component-update",
            "--disable-sync",
            "--metrics-recording-only",
            f"--user-data-dir={profile}",
            "--dump-dom",
            url,
        ]
        started = utc()
        try:
            completed = subprocess.run(
                arguments, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30, check=False
            )
            exit_code: int | None = completed.returncode
            raw = completed.stdout
            error = None
        except (subprocess.TimeoutExpired, OSError) as exception:
            exit_code, raw, error = None, b"", repr(exception)
        finished = utc()
        text = raw.decode("utf-8", errors="replace")
        result["launch_navigation"] = {
            "started_at_utc": started,
            "finished_at_utc": finished,
            "exit_code": exit_code,
            "runner_error": error,
            "output_sha256": digest(raw),
            "marker_present": MARKER in text,
            "output_excerpt": text[:800],
        }
        result["status"] = "observed" if exit_code == 0 and MARKER in text else "failed"
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
        server = None
        probe = socket.socket(family, socket.SOCK_STREAM)
        probe.settimeout(0.5)
        try:
            result["listener_closed"] = probe.connect_ex((host, port)) != 0
        finally:
            probe.close()
    except OSError as exception:
        result["status"] = "blocked"
        result["detail"] = repr(exception)
    finally:
        if server is not None:
            try:
                server.shutdown()
                server.server_close()
            except OSError:
                pass
        if profile:
            shutil.rmtree(profile, ignore_errors=True)
            result["temp_profile_removed"] = not Path(profile).exists()
    return result


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    if not PHASE01.is_file():
        raise FileNotFoundError(PHASE01)
    started = utc()
    data = {
        "phase01_path": PHASE01.relative_to(ROOT).as_posix(),
        "phase01_sha256": digest(PHASE01.read_bytes()),
        "phase01_summary": {
            "sandbox_restricted_launch_exit_code": -5,
            "sandbox_restricted_launch_detail": "sandbox initialization failed: Operation not permitted; GPU process exited unexpectedly: exit_code=5",
            "interpretation": "default Chromium sandbox initialization was denied by the current execution environment; this is an environment observation, not proof that a project-qualified browser cannot run on the host",
        },
        "diagnostic_no_sandbox_ipv4": smoke("127.0.0.1"),
        "diagnostic_no_sandbox_ipv6": smoke("::1"),
        "scope_note": (
            "--no-sandbox is a diagnostic flag only; it weakens browser isolation and must not be treated as an accepted "
            "production or test-boundary setting without an explicit implementation ADR decision. These observations remain "
            "non-qualifying local primitives, not Playwright/Chromium Ready evidence and not business Red/Green."
        ),
        "ready_conclusion": "still_not_ready",
        "started_at_utc": started,
        "finished_at_utc": utc(),
    }
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": OUTPUT.relative_to(ROOT).as_posix(),
        "output_sha256": digest(OUTPUT.read_bytes()),
        "ipv4": data["diagnostic_no_sandbox_ipv4"]["status"],
        "ipv6": data["diagnostic_no_sandbox_ipv6"]["status"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
