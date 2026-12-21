#!/usr/bin/env python3
"""M1 first-slice environment readiness probe (2026-12-15).

Read-only environment observation for docs/test-plans/m1-controlled-browser-boundary-v1.md.
It does not install dependencies, modify the repository, or start long-lived services.
Every observation is recorded with its own status; a passing platform primitive is
never promoted to Playwright/Chromium isolation Ready evidence.
"""
from __future__ import annotations

import hashlib
import http.server
import importlib.util
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PREFIX = "docs/test-reports/evidence/m1-browser-env-probe-2026-12-15"
PLAYWRIGHT_CACHE = Path.home() / "Library" / "Caches" / "ms-playwright"
CHROMIUM_REVISIONS = ("chromium-1255", "chromium_headless_shell-1255")


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(arguments: list[str], *, timeout: int = 30, cwd: Path | None = None) -> dict[str, object]:
    started = utc()
    try:
        completed = subprocess.run(
            arguments,
            cwd=str(cwd or ROOT),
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
    marker = "M1-PROBE-MARKER-2026-12-15"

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

    def log_message(self, format: str, *args: object) -> None:  # silence stderr
        return


def loopback_primitive(host: str) -> dict[str, object]:
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    result: dict[str, object] = {"host": host, "status": "blocked", "steps": []}
    server = None
    thread = None
    try:
        class Server(http.server.ThreadingHTTPServer):
            address_family = family

        server = Server((host, 0), MarkerHandler)
        server.timeout = 5
        port = server.server_address[1]
        result["port"] = port
        result["steps"].append({"step": "bind", "ok": True, "address": f"{host}:{port}"})
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        import urllib.request

        with urllib.request.urlopen(f"http://[{host}]:{port}/" if ":" in host else f"http://{host}:{port}/", timeout=5) as response:
            body = response.read().decode("utf-8")
        result["steps"].append({"step": "http_get_loopback", "ok": MarkerHandler.marker in body, "status": response.status})
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
        server = None
        probe = socket.socket(family, socket.SOCK_STREAM)
        probe.settimeout(0.5)
        try:
            refused = probe.connect_ex((host, port)) != 0
        finally:
            probe.close()
        result["steps"].append({"step": "listener_closed", "ok": refused})
        ok = all(step.get("ok") for step in result["steps"])
        result["status"] = "passed" if ok else "failed"
    except OSError as exception:
        result["error"] = repr(exception)
        result["steps"].append({"step": "error", "ok": False, "detail": repr(exception)})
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


def browser_smoke(binary: Path, host: str) -> dict[str, object]:
    """Non-qualifying local observation: run an existing cached Chromium binary only."""
    result: dict[str, object] = {
        "binary": str(binary),
        "qualification": "non_qualifying_local_observation_not_project_dependency",
        "status": "not_run",
    }
    if not binary.is_file():
        result["status"] = "blocked"
        result["detail"] = "binary_missing"
        return result
    family = socket.AF_INET6 if ":" in host else socket.AF_INET

    class Server(http.server.ThreadingHTTPServer):
        address_family = family

    server = None
    temp_profile = None
    try:
        server = Server((host, 0), MarkerHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        temp_profile = tempfile.mkdtemp(prefix="shadow-rpa-m1-probe-")
        url = f"http://[{host}]:{port}/" if ":" in host else f"http://{host}:{port}/"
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
        result["launch_navigation"] = {
            "command": observed["command"],
            "started_at_utc": observed["started_at_utc"],
            "finished_at_utc": observed["finished_at_utc"],
            "exit_code": observed["exit_code"],
            "runner_error": observed["runner_error"],
            "output_sha256": observed["output_sha256"],
            "marker_present": MarkerHandler.marker in text,
            "output_excerpt": text[:500],
        }
        result["status"] = "observed" if observed["exit_code"] == 0 and MarkerHandler.marker in text else "failed"
        server.shutdown()
        server.server_close()
        server = None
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
        if temp_profile:
            shutil.rmtree(temp_profile, ignore_errors=True)
            result["temp_profile_removed"] = not Path(temp_profile).exists()
    return result


def main() -> int:
    started = utc()
    output_path = ROOT / (PREFIX + ".json")
    if output_path.exists():
        raise FileExistsError(output_path)
    observations: dict[str, object] = {}

    python = ROOT / ".venv" / "bin" / "python"
    observations["python_venv"] = {
        "path": str(python.relative_to(ROOT)) if python.exists() else None,
        "exists": python.exists(),
        "version": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "node": platform.node(),
    }

    poetry = shutil.which("poetry") or str(Path.home() / ".local" / "bin" / "poetry")
    poetry_version = run([poetry, "--version"], timeout=20)
    poetry_check = run([poetry, "check", "--lock"], timeout=60)
    observations["poetry"] = {
        "path": poetry,
        "on_path": shutil.which("poetry") is not None,
        "version": poetry_version,
        "lock_check": poetry_check,
    }

    pyproject = ROOT / "pyproject.toml"
    lock = ROOT / "poetry.lock"
    observations["dependency_inputs"] = {
        "pyproject_sha256": digest(pyproject.read_bytes()),
        "poetry_lock_sha256": digest(lock.read_bytes()),
        "pyproject_dependencies": "jsonschema (==4.26.0), referencing (==0.37.0)",
        "playwright_declared": "playwright" in pyproject.read_text(encoding="utf-8"),
    }

    spec = importlib.util.find_spec("playwright")
    observations["playwright_python_package"] = {
        "status": "passed" if spec is not None else "blocked",
        "module_path": getattr(spec, "origin", None),
        "detail": "not installed in project .venv" if spec is None else "installed",
    }
    observations["browser_cache"] = {
        "cache_dir_exists": PLAYWRIGHT_CACHE.is_dir(),
        "revisions_present": [name for name in CHROMIUM_REVISIONS if (PLAYWRIGHT_CACHE / name).is_dir()],
        "origin_note": "cache link points to another local project environment, not this repository's .venv or dependency lock",
    }
    for name in CHROMIUM_REVISIONS:
        binary = next((PLAYWRIGHT_CACHE / name).rglob("chrome-headless-shell")) if name.startswith("chromium_headless") else None
        if name == "chromium-1255":
            binary = next((PLAYWRIGHT_CACHE / name).rglob("Google Chrome for Testing"), None)
        if binary is not None and binary.is_file():
            version = run([str(binary), "--version"], timeout=20)
            observations[f"version_{name}"] = version

    system_chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    if system_chrome.is_file():
        observations["system_chrome_version"] = run([str(system_chrome), "--version"], timeout=20)

    observations["loopback_ipv4"] = loopback_primitive("127.0.0.1")
    observations["loopback_ipv6"] = loopback_primitive("::1")

    headless_shell = next((PLAYWRIGHT_CACHE / "chromium_headless_shell-1255").rglob("chrome-headless-shell"), None)
    if headless_shell is not None and headless_shell.is_file():
        observations["cached_chromium_ipv4_smoke"] = browser_smoke(headless_shell, "127.0.0.1")
        observations["cached_chromium_ipv6_smoke"] = browser_smoke(headless_shell, "::1")
    else:
        observations["cached_chromium_ipv4_smoke"] = {"status": "blocked", "detail": "binary_missing"}
        observations["cached_chromium_ipv6_smoke"] = {"status": "blocked", "detail": "binary_missing"}

    observations["network_isolation"] = {
        "status": "not_run",
        "dns_pre_connect_rejection": "not_run: no project-bound Playwright context or selected isolation mechanism",
        "service_worker_websocket_background_channels": "not_run: no project-bound browser context/routing to observe",
        "reason": "project .venv lacks the playwright package; running the shared-cache binary cannot prove Playwright routing or channel isolation",
    }
    observations["implementation_contract"] = {
        "status": "blocked",
        "detail": "no M1 browser-boundary implementation ADR freezing exact API signatures, error codes, budgets and time seams exists yet",
    }
    observations["ready_conclusion"] = {
        "ready": False,
        "blocking_items": [
            "playwright python package absent from project .venv and not declared in pyproject/poetry.lock",
            "no project-qualified Chromium revision/source binding",
            "DNS/connection pre-rejection and service worker/WebSocket/background channel isolation unverified",
            "M1 browser-boundary implementation ADR with exact API/error/budget/time contract not frozen",
        ],
    }
    observations["scope_note"] = (
        "This probe records environment facts only. Cached Chromium observations are non-qualifying local primitives; "
        "they are not Playwright/Chromium Ready evidence, not business Red/Green, and not a business approval."
    )
    observations["started_at_utc"] = started
    observations["finished_at_utc"] = utc()
    output_path.write_text(json.dumps(observations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": output_path.relative_to(ROOT).as_posix(),
        "output_sha256": digest(output_path.read_bytes()),
        "ready": observations["ready_conclusion"]["ready"],
        "playwright": observations["playwright_python_package"]["status"],
        "loopback_ipv4": observations["loopback_ipv4"]["status"],
        "loopback_ipv6": observations["loopback_ipv6"]["status"],
        "cached_chromium_ipv4": observations["cached_chromium_ipv4_smoke"]["status"],
        "cached_chromium_ipv6": observations["cached_chromium_ipv6_smoke"]["status"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
