#!/usr/bin/env python3
"""M1 first-slice host sandbox verification probe (2026-12-15, phase 04).

Verifies ADR-0046 decision 3 on a host not restricted by the agent tool sandbox:
the project-bound Playwright 1.66.0 + project-local Chromium 1259 must launch with
the platform sandbox enabled (`chromium_sandbox=True`, never `--no-sandbox`) and
navigate to a controlled loopback fixture page. Read-only except for its own JSON.
"""
from __future__ import annotations

import hashlib
import http.server
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PREFIX = "docs/test-reports/evidence/m1-browser-env-probe-2026-12-15-04"
BROWSERS_REL = (
    ".venv/lib/python3.12/site-packages/playwright/driver/package/.local-browsers"
)
MARKER = "M1-HOST-PROBE-MARKER-2026-12-15"


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(arguments: list[str], *, timeout: int = 60) -> dict[str, object]:
    started = utc()
    try:
        completed = subprocess.run(
            arguments,
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
        )
        exit_code: int | None = completed.returncode
        output = completed.stdout
        error = None
    except (subprocess.TimeoutExpired, OSError) as exception:
        exit_code = None
        output = b""
        error = repr(exception)
    finished = utc()
    text = output.decode("utf-8", errors="replace")
    return {
        "command": " ".join(arguments),
        "started_at_utc": started,
        "finished_at_utc": finished,
        "exit_code": exit_code,
        "runner_error": error,
        "output": text.strip()[:2000],
        "output_sha256": digest(output),
    }


class MarkerHandler(http.server.BaseHTTPRequestHandler):
    marker = MARKER

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        body = (
            "<!doctype html><html><head><meta charset='utf-8'><title>probe</title></head>"
            f"<body><p id='marker'>{self.marker}</p></body></html>"
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


def start_loopback() -> tuple[http.server.ThreadingHTTPServer, threading.Thread, int]:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), MarkerHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    return server, thread, port


def stop_loopback(server: http.server.ThreadingHTTPServer, thread: threading.Thread, port: int) -> dict[str, object]:
    server.shutdown()
    thread.join(timeout=5)
    server.server_close()
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.settimeout(0.5)
    try:
        refused = probe.connect_ex(("127.0.0.1", port)) != 0
    finally:
        probe.close()
    return {"listener_closed": refused}


def main() -> int:
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "0"
    started = utc()
    output_path = ROOT / (PREFIX + ".json")
    if output_path.exists():
        raise FileExistsError(output_path)
    observations: dict[str, object] = {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version,
        "executable": sys.executable,
        "note": "Run outside the agent tool sandbox to verify host platform sandbox behavior.",
    }
    browsers_root = ROOT / BROWSERS_REL
    observations["project_browsers_present"] = browsers_root.is_dir()
    observations["installation_complete_markers"] = sorted(
        path.parent.name for path in browsers_root.glob("*/INSTALLATION_COMPLETE")
    ) if browsers_root.is_dir() else []

    server = thread = None
    try:
        server, thread, port = start_loopback()
        url = f"http://127.0.0.1:{port}/"

        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            result: dict[str, object] = {
                "sandbox_enabled": True,
                "qualification": "qualifying_sandbox_enabled",
                "executable_path": playwright.chromium.executable_path,
                "status": "not_run",
            }
            try:
                browser = playwright.chromium.launch(chromium_sandbox=True, headless=True)
                try:
                    result["browser_version"] = browser.version
                    page = browser.new_page()
                    page.goto(url, wait_until="load", timeout=15000)
                    marker_present = page.locator("#marker").inner_text(timeout=5000) == MARKER
                    result["navigation"] = {"url": url, "marker_present": marker_present}
                    result["status"] = "passed" if marker_present else "failed"
                finally:
                    browser.close()
            except Exception as exception:  # noqa: BLE001 - record the real failure
                result["status"] = "failed"
                result["error_type"] = type(exception).__name__
                result["error_message"] = str(exception)[:1500]
            observations["playwright_sandboxed_launch"] = result

        headless_shell = browsers_root / "chromium_headless_shell-1259/chrome-headless-shell-mac-arm64/chrome-headless-shell"
        if headless_shell.is_file():
            temp_profile = tempfile.mkdtemp(prefix="shadow-rpa-m1-host-probe-")
            try:
                observed = run([
                    str(headless_shell),
                    "--headless",
                    "--disable-gpu",
                    "--no-first-run",
                    "--no-default-browser-check",
                    "--disable-background-networking",
                    "--disable-component-update",
                    "--disable-sync",
                    "--metrics-recording-only",
                    f"--user-data-dir={temp_profile}",
                    "--dump-dom",
                    url,
                ], timeout=30)
            finally:
                shutil.rmtree(temp_profile, ignore_errors=True)
            observed["marker_present"] = MARKER in str(observed.get("output", ""))
            observed["sandbox_initialization_failed"] = "sandbox initialization failed" in str(observed.get("output", ""))
            observed["status"] = (
                "observed" if observed["exit_code"] == 0 and observed["marker_present"]
                else "blocked" if observed["sandbox_initialization_failed"] else "failed"
            )
            observations["direct_headless_shell_default_sandbox"] = observed
        else:
            observations["direct_headless_shell_default_sandbox"] = {"status": "blocked", "detail": "binary_missing"}

        observations["direct_probe_loopback"] = stop_loopback(server, thread, port)
        server = thread = None
    finally:
        if server is not None:
            try:
                server.shutdown()
                server.server_close()
            except OSError:
                pass
        if thread is not None and thread.is_alive():
            thread.join(timeout=2)

    playwright_ok = observations.get("playwright_sandboxed_launch", {}).get("status") == "passed"
    direct_ok = observations.get("direct_headless_shell_default_sandbox", {}).get("status") == "observed"
    observations["sandbox_verified"] = bool(playwright_ok and direct_ok)
    observations["scope_note"] = (
        "Host sandbox verification only. It does not verify network isolation channels, does not freeze ADR-0045, "
        "does not write or pass B01-B15 behavior tests, and does not make M1 Ready or grant business approval."
    )
    observations["started_at_utc"] = started
    observations["finished_at_utc"] = utc()
    output_path.write_text(json.dumps(observations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": output_path.relative_to(ROOT).as_posix(),
        "output_sha256": digest(output_path.read_bytes()),
        "playwright_sandboxed_launch": observations.get("playwright_sandboxed_launch", {}).get("status"),
        "direct_headless_shell_default_sandbox": observations.get("direct_headless_shell_default_sandbox", {}).get("status"),
        "sandbox_verified": observations["sandbox_verified"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
