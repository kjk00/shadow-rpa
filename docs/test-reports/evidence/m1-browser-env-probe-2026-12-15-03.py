#!/usr/bin/env python3
"""M1 first-slice project-bound browser dependency probe (2026-12-15, phase 03).

Records the result of ADR-0046 decisions 1-3: the optional agent dependency group,
project-local Chromium installation, and whether the platform sandbox can be enabled
in this execution environment. It does not modify the repository (other than writing
this probe's own evidence JSON), does not use shared browser caches or system Chrome,
and never treats a `--no-sandbox` / sandbox-disabled launch as qualifying evidence.
"""
from __future__ import annotations

import hashlib
import http.server
import importlib.metadata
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
PREFIX = "docs/test-reports/evidence/m1-browser-env-probe-2026-12-15-03"
BROWSERS_REL = (
    ".venv/lib/python3.12/site-packages/playwright/driver/package/.local-browsers"
)
MARKER = "M1-PROJECT-PROBE-MARKER-2026-12-15"


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def run(arguments: list[str], *, timeout: int = 60, cwd: Path | None = None, env: dict[str, str] | None = None) -> dict[str, object]:
    started = utc()
    try:
        completed = subprocess.run(
            arguments,
            cwd=str(cwd or ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
            env=env,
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


def playwright_launch_observation(*, sandbox: bool) -> dict[str, object]:
    """Run a project-bound Playwright launch against a controlled loopback page.

    sandbox=False exercises Playwright's default (chromium_sandbox=False, i.e. --no-sandbox);
    it is recorded only as a non-qualifying diagnostic. sandbox=True is the only qualifying
    configuration for ADR-0046 decision 3.
    """
    server = thread = None
    result: dict[str, object] = {
        "sandbox_enabled": sandbox,
        "qualification": "qualifying_sandbox_enabled" if sandbox else "non_qualifying_sandbox_disabled",
        "status": "not_run",
    }
    env = dict(os.environ)
    env["PLAYWRIGHT_BROWSERS_PATH"] = "0"
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "0"
    try:
        server, thread, port = start_loopback()
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            result["executable_path"] = playwright.chromium.executable_path
            started = utc()
            try:
                browser = playwright.chromium.launch(chromium_sandbox=sandbox, headless=True)
                try:
                    result["browser_version"] = browser.version
                    page = browser.new_page()
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="load", timeout=15000)
                    marker_present = page.locator("#marker").inner_text(timeout=5000) == MARKER
                    result["navigation"] = {
                        "url": f"http://127.0.0.1:{port}/",
                        "marker_present": marker_present,
                    }
                    result["status"] = "passed" if marker_present else "failed"
                finally:
                    browser.close()
            except Exception as exception:  # noqa: BLE001 - evidence records the real failure
                result["status"] = "failed"
                result["error_type"] = type(exception).__name__
                result["error_message"] = str(exception)[:1500]
            result["started_at_utc"] = started
            result["finished_at_utc"] = utc()
        result.update(stop_loopback(server, thread, port))
        server = thread = None
    except Exception as exception:  # noqa: BLE001
        result["status"] = "blocked"
        result["detail"] = repr(exception)
    finally:
        if server is not None:
            try:
                server.shutdown()
                server.server_close()
            except OSError:
                pass
        if thread is not None and thread.is_alive():
            thread.join(timeout=2)
    return result


def direct_binary_probe(binary: Path, url: str) -> dict[str, object]:
    """Direct default-sandbox launch of the project headless shell (no --no-sandbox)."""
    temp_profile = tempfile.mkdtemp(prefix="shadow-rpa-m1-project-probe-")
    try:
        arguments = [
            str(binary),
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
        ]
        observed = run(arguments, timeout=30)
        text = str(observed.get("output", ""))
        observed["marker_present"] = MARKER in text
        observed["sandbox_initialization_failed"] = "sandbox initialization failed" in text
        observed["status"] = (
            "observed"
            if observed["exit_code"] == 0 and observed["marker_present"]
            else "blocked"
            if observed["sandbox_initialization_failed"]
            else "failed"
        )
        return observed
    finally:
        shutil.rmtree(temp_profile, ignore_errors=True)


def main() -> int:
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "0"
    started = utc()
    output_path = ROOT / (PREFIX + ".json")
    if output_path.exists():
        raise FileExistsError(output_path)
    observations: dict[str, object] = {}

    python = ROOT / ".venv" / "bin" / "python"
    observations["python_venv"] = {
        "path": str(python.relative_to(ROOT)),
        "exists": python.exists(),
        "version": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
    }

    pyproject = ROOT / "pyproject.toml"
    lock = ROOT / "poetry.lock"
    observations["dependency_inputs"] = {
        "pyproject_sha256": digest(pyproject.read_bytes()),
        "poetry_lock_sha256": digest(lock.read_bytes()),
        "playwright_pin": "playwright==1.66.0",
        "playwright_group": "agent (optional)",
    }
    poetry = shutil.which("poetry") or str(Path.home() / ".local" / "bin" / "poetry")
    observations["poetry_check_lock"] = run([poetry, "check", "--lock"], timeout=60)

    try:
        observations["playwright_python_package"] = {
            "status": "passed",
            "version": importlib.metadata.version("playwright"),
            "distribution_path": str(importlib.metadata.distribution("playwright").locate_file("")),
            "greenlet_version": importlib.metadata.version("greenlet"),
        }
    except importlib.metadata.PackageNotFoundError as exception:
        observations["playwright_python_package"] = {"status": "blocked", "detail": repr(exception)}

    browsers_root = ROOT / BROWSERS_REL
    revisions = sorted(
        path.name for path in browsers_root.iterdir()
        if path.is_dir() and not path.name.startswith(".")
    ) if browsers_root.is_dir() else []
    observations["project_browsers_root"] = {
        "path": BROWSERS_REL,
        "exists": browsers_root.is_dir(),
        "revisions": revisions,
        "dirlock_present": (browsers_root / "__dirlock").is_dir(),
        "installation_complete_markers": sorted(
            str(path.parent.name)
            for path in browsers_root.glob("*/INSTALLATION_COMPLETE")
        ) if browsers_root.is_dir() else [],
        "links_entries": sorted(
            path.name for path in (browsers_root / ".links").iterdir()
        ) if (browsers_root / ".links").is_dir() else [],
    }

    headless_shell = browsers_root / "chromium_headless_shell-1259/chrome-headless-shell-mac-arm64/chrome-headless-shell"
    full_chromium = browsers_root / "chromium-1259/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
    for name, binary in (("headless_shell", headless_shell), ("full_chromium", full_chromium)):
        if binary.is_file():
            observations[f"binary_{name}"] = {
                "path": str(binary.relative_to(ROOT)),
                "size_bytes": binary.stat().st_size,
                "sha256": digest_file(binary),
                "version": run([str(binary), "--version"], timeout=20),
            }
        else:
            observations[f"binary_{name}"] = {"status": "missing", "path": str(binary.relative_to(ROOT))}

    observations["playwright_default_launch_sandbox_disabled_diagnostic"] = playwright_launch_observation(sandbox=False)
    observations["playwright_sandboxed_launch"] = playwright_launch_observation(sandbox=True)

    server = thread = None
    try:
        server, thread, port = start_loopback()
        url = f"http://127.0.0.1:{port}/"
        if headless_shell.is_file():
            observations["direct_headless_shell_default_sandbox"] = direct_binary_probe(headless_shell, url)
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

    sandbox_ok = observations["playwright_sandboxed_launch"].get("status") == "passed"
    observations["ready_conclusion"] = {
        "dependency_and_project_browser_source_satisfied": (
            observations["playwright_python_package"].get("status") == "passed"
            and observations["playwright_python_package"].get("version") == "1.66.0"
            and bool(observations["project_browsers_root"].get("installation_complete_markers"))
        ),
        "default_sandbox_verified": sandbox_ok,
        "ready": False,
        "blocking_items": [
            (
                "platform Chromium sandbox rejected in current execution environment "
                "(sandbox initialization failed: Operation not permitted); must be verified on a host "
                "not restricted by the agent tool sandbox; --no-sandbox is not accepted"
            ) if not sandbox_ok else "",
            "network isolation (DNS/connection pre-rejection, service worker/WebSocket/background channels) unverified",
            "ADR-0045 browser-boundary contract not independently reviewed/frozen",
            "B01-B15 behavior tests not written; behavior Red not observed",
        ],
    }
    observations["ready_conclusion"]["blocking_items"] = [
        item for item in observations["ready_conclusion"]["blocking_items"] if item
    ]
    observations["scope_note"] = (
        "Project-bound Playwright 1.66.0 and project-local Chromium 1259 installation are recorded here. "
        "Playwright's default launch (chromium_sandbox=False) passes --no-sandbox and is non-qualifying. "
        "A sandbox-enabled launch in this execution environment fails; M1 remains blocked/not Ready. "
        "This probe is not business Red/Green, not a business approval, and not a slice Ready decision."
    )
    observations["started_at_utc"] = started
    observations["finished_at_utc"] = utc()
    output_path.write_text(json.dumps(observations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": output_path.relative_to(ROOT).as_posix(),
        "output_sha256": digest(output_path.read_bytes()),
        "playwright_version": observations["playwright_python_package"].get("version"),
        "project_revisions": observations["project_browsers_root"]["revisions"],
        "default_launch_diagnostic": observations["playwright_default_launch_sandbox_disabled_diagnostic"].get("status"),
        "sandboxed_launch": observations["playwright_sandboxed_launch"].get("status"),
        "direct_sandbox": observations["direct_headless_shell_default_sandbox"].get("status"),
        "dependency_satisfied": observations["ready_conclusion"]["dependency_and_project_browser_source_satisfied"],
        "default_sandbox_verified": sandbox_ok,
        "ready": False,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
