"""M1 environment probe: default Chromium sandbox + full-channel network isolation.

Runs inside the isolated Linux container (network namespace with loopback only).
Records observable evidence only; it is not the production boundary implementation.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import socket
import subprocess
import struct
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path("/out/m1-browser-network-isolation-probe-2026-12-15.json")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: str) -> str | None:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def sha256_path(path: str) -> str | None:
    return sha256_file(path)


def run_version(path: str) -> str | None:
    try:
        out = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=10, check=False)
        return (out.stdout or out.stderr).strip()[:200]
    except Exception:
        return None


def proc_cmdlines() -> list[dict]:
    rows = []
    for entry in sorted(Path("/proc").iterdir(), key=lambda p: p.name):
        if not entry.name.isdigit():
            continue
        try:
            raw = (entry / "cmdline").read_bytes()
        except OSError:
            continue
        if not raw:
            continue
        parts = [part.decode("utf-8", "replace") for part in raw.split(b"\0") if part]
        if not parts:
            continue
        joined = " ".join(parts)
        if "chrome" in joined.lower() or "headless" in joined.lower() or "playwright" in joined.lower():
            rows.append({"pid": int(entry.name), "argv": parts})
    return rows


def proc_net_dev() -> str:
    try:
        return Path("/proc/net/dev").read_text(encoding="utf-8")
    except OSError:
        return ""


def status_fields() -> dict:
    fields = {}
    try:
        for line in Path("/proc/self/status").read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition(":")
            if sep and key in {"Uid", "Gid", "CapEff", "CapBnd", "Seccomp", "NoNewPrivs"}:
                fields[key] = value.strip()
    except OSError:
        pass
    return fields


class DnsSink:
    """Minimal UDP DNS counter bound to 127.0.0.1:53."""

    def __init__(self) -> None:
        self.queries: list[str] = []
        self.packets = 0
        self.lock = threading.Lock()
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 53))
        self.sock.settimeout(0.1)
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._serve, daemon=True)

    def start(self) -> None:
        self.thread.start()

    def _parse_name(self, data: bytes) -> str:
        labels = []
        index = 12
        while index < len(data):
            length = data[index]
            if length == 0:
                break
            if length & 0xC0:
                break
            index += 1
            labels.append(data[index:index + length].decode("ascii", "replace"))
            index += length
        return ".".join(labels)

    def _serve(self) -> None:
        while not self.stop.is_set():
            try:
                data, addr = self.sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                break
            with self.lock:
                self.packets += 1
                self.queries.append(self._parse_name(data))
            # Reply NXDOMAIN (rcode 3) with copied question section.
            if len(data) >= 12:
                txid = data[:2]
                flags = b"\x81\x83"
                header = txid + flags + b"\x00\x01\x00\x00\x00\x00\x00\x00"
                try:
                    self.sock.sendto(header + data[12:], addr)
                except OSError:
                    pass

    def snapshot(self) -> dict:
        with self.lock:
            return {"packets": self.packets, "queries": list(self.queries)}

    def close(self) -> None:
        self.stop.set()
        try:
            self.sock.close()
        except OSError:
            pass
        self.thread.join(timeout=1.0)


class CountingServer:
    def __init__(self, host: str = "127.0.0.1") -> None:
        self.requests: list[dict] = []
        self.lock = threading.Lock()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt, *args):
                return

            def do_GET(self):
                with outer.lock:
                    outer.requests.append({"path": self.path, "host": self.headers.get("Host")})
                body = b"forbidden-loopback-counter"
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.server = ThreadingHTTPServer((host, 0), Handler)
        self.host, self.port = self.server.server_address[0], self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self) -> None:
        self.thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=1.0)


class Harness:
    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.lock = threading.Lock()
        self.port = 0
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt, *args):
                return

            def _record(self):
                with outer.lock:
                    outer.requests.append({"path": self.path, "host": self.headers.get("Host")})

            def _send(self, status: int, body: bytes, content_type: str = "text/html; charset=utf-8", headers: dict | None = None):
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                for key, value in (headers or {}).items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self._record()
                port = outer.port
                base = f"http://127.0.0.1:{port}"
                path = self.path
                if path.startswith("/orders"):
                    body = (
                        "<!doctype html><html><body><div id='harness-marker'>controlled-orders-v1</div>"
                        "<div id='order-rows'><span data-order-id='SYN-O-001'>SYN-O-001</span></div></body></html>"
                    ).encode()
                    self._send(200, body)
                elif path == "/frame":
                    body = (
                        f"<!doctype html><html><body><h1>frame-host</h1>"
                        f"<iframe id='rows-frame' src='{base}/frame-child'></iframe></body></html>"
                    ).encode()
                    self._send(200, body)
                elif path == "/frame-child":
                    body = (
                        "<!doctype html><html><body><div id='harness-marker'>iframe-child-ok</div>"
                        "<span data-order-id='SYN-O-001'>SYN-O-001</span></body></html>"
                    ).encode()
                    self._send(200, body)
                elif path == "/subresource":
                    body = (
                        "<!doctype html><html><head>"
                        "<link rel='stylesheet' href='http://blocked.invalid/style.css'>"
                        "<link rel='dns-prefetch' href='//blocked.invalid'>"
                        "<link rel='preconnect' href='http://blocked.invalid'>"
                        "</head><body>"
                        "<img src='http://blocked.invalid/pixel.png'>"
                        "<script src='http://blocked.invalid/script.js'></script>"
                        "<iframe src='http://blocked.invalid/frame.html'></iframe>"
                        "</body></html>"
                    ).encode()
                    self._send(200, body)
                elif path == "/ws":
                    body = (
                        "<!doctype html><html><body><script>"
                        "window.__ws_results = [];"
                        "for (const u of ['ws://blocked.invalid/socket', 'ws://127.0.0.1:" + str(outer.forbidden_port) + "/socket']) {"
                        "  try { const s = new WebSocket(u);"
                        "    s.onerror = () => window.__ws_results.push('error:' + u);"
                        "    s.onopen = () => window.__ws_results.push('open:' + u);"
                        "  } catch (e) { window.__ws_results.push('throw:' + u); }"
                        "}"
                        "</script></body></html>"
                    ).encode()
                    self._send(200, body)
                elif path == "/sw":
                    body = (
                        "<!doctype html><html><body><script>"
                        "window.__sw_result = 'pending';"
                        "navigator.serviceWorker.register('/sw.js').then("
                        "  () => { window.__sw_result = 'registered'; },"
                        "  (e) => { window.__sw_result = 'rejected:' + (e && e.name); }"
                        ");"
                        "</script></body></html>"
                    ).encode()
                    self._send(200, body)
                elif path == "/sw.js":
                    body = (
                        "self.addEventListener('install', e => e.waitUntil("
                        "fetch('http://blocked.invalid/from-sw').then(r => r.text())));"
                    ).encode()
                    self._send(200, body, "application/javascript")
                elif path == "/redirect":
                    self._send(302, b"", headers={"Location": "http://blocked.invalid/after-redirect"})
                elif path == "/download":
                    body = b"download-probe-body"
                    self._send(200, body, "application/octet-stream", {"Content-Disposition": "attachment; filename=probe.bin"})
                elif path == "/popup":
                    body = (
                        "<!doctype html><html><body><script>"
                        "window.__popup_result = 'pending';"
                        "try { const w = window.open('http://blocked.invalid/popup-target');"
                        "  window.__popup_result = w ? 'opened' : 'null';"
                        "} catch (e) { window.__popup_result = 'throw'; }"
                        "</script></body></html>"
                    ).encode()
                    self._send(200, body)
                elif path == "/background":
                    body = (
                        "<!doctype html><html><body><script>"
                        "try { navigator.sendBeacon('http://blocked.invalid/beacon', 'x'); } catch (e) {}"
                        "fetch('http://blocked.invalid/fetch').catch(() => {});"
                        "</script><img src='http://blocked.invalid/bg.png'></body></html>"
                    ).encode()
                    self._send(200, body)
                else:
                    self._send(404, b"not found")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        outer.forbidden_port = 0
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self) -> None:
        self.thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=1.0)


def classify(url: str, harness_port: int) -> str:
    if not url.startswith("http://"):
        return "wrong_scheme"
    rest = url[len("http://"):]
    authority = rest.split("/", 1)[0]
    if "@" in authority:
        return "userinfo_present"
    host, _, port_text = authority.partition(":")
    if host == "localhost" or host.endswith(".localhost"):
        return "localhost_hostname"
    if host not in {"127.0.0.1", "[::1]", "::1"}:
        return "non_loopback_host"
    try:
        port = int(port_text) if port_text else None
    except ValueError:
        return "wrong_port"
    if host in {"127.0.0.1"} and port == harness_port:
        return "allowed"
    if host in {"[::1]", "::1"}:
        return "non_selected_loopback"
    return "wrong_port"


def main() -> int:
    started = utc_now()
    dns = DnsSink()
    dns.start()
    harness = Harness()
    harness.start()
    forbidden = CountingServer()
    forbidden.start()
    harness.forbidden_port = forbidden.port

    result: dict = {
        "probe": "m1-browser-network-isolation-probe",
        "started_at": started,
        "environment": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python": sys.version.split()[0],
            "uid": os.geteuid(),
            "gid": os.getegid(),
            "status": status_fields(),
            "resolv_conf": Path("/etc/resolv.conf").read_text(encoding="utf-8").strip(),
            "proc_net_dev_before": proc_net_dev(),
        },
        "harness_port": harness.port,
        "forbidden_loopback_port": forbidden.port,
    }
    events: dict[str, list] = {
        "request_admission": [],
        "websocket": [],
        "popup": [],
        "download": [],
        "console_errors": [],
        "page_errors": [],
    }
    blocked_requests: list[dict] = []
    allowed_prefix = f"http://127.0.0.1:{harness.port}"
    ws_urls: list[str] = []

    try:
        with sync_playwright() as p:
            import importlib.metadata as metadata
            result["playwright_package_version"] = metadata.version("playwright")
            result["playwright_chromium_executable_path"] = p.chromium.executable_path
            result["playwright_chromium_executable_sha256"] = sha256_file(p.chromium.executable_path)
            headless_shell = "/opt/pw-browsers/chromium_headless_shell-1259/chrome-headless-shell-linux-arm64/chrome-headless-shell"
            result["headless_shell_path"] = headless_shell
            result["headless_shell_sha256"] = sha256_path(headless_shell)
            result["headless_shell_version"] = run_version(headless_shell)
            launch_args = [
                "--disable-background-networking",
                "--disable-component-update",
                "--disable-domain-reliability",
                "--disable-sync",
                "--no-pings",
                "--disable-breakpad",
                "--disable-default-apps",
                "--disable-extensions",
                "--disable-client-side-phishing-detection",
                "--disable-features=NetworkPrediction,PreconnectToSearch,OptimizationHints,Translate,MediaRouter",
                "--dns-prefetch-disable",
            ]
            browser = p.chromium.launch(chromium_sandbox=True, headless=True, args=launch_args)
            result["browser_version"] = browser.version
            result["browser_processes"] = proc_cmdlines()
            result["no_sandbox_flag_present"] = any(
                re.search(r"(?:^|\s)--no-sandbox(?:\s|$)", " ".join(row["argv"])) is not None
                for row in result["browser_processes"]
            )
            launched = [
                row["argv"][0] for row in result["browser_processes"]
                if row["argv"] and "chrome-headless-shell" in row["argv"][0]
            ]
            result["launched_browser_executable_path"] = launched[0] if launched else None
            result["launched_browser_executable_sha256"] = sha256_file(launched[0]) if launched else None
            context = browser.new_context(
                service_workers="block",
                accept_downloads=False,
                viewport={"width": 800, "height": 600},
            )
            context.set_default_timeout(3000)
            context.set_default_navigation_timeout(3000)

            def route_handler(route, request):
                url = request.url
                if url == allowed_prefix or url.startswith(allowed_prefix + "/"):
                    try:
                        fetched = route.fetch(max_redirects=0)
                    except Exception:
                        route.abort("blockedbyclient")
                        return
                    if 300 <= fetched.status < 400:
                        blocked_requests.append({
                            "category": "redirect",
                            "resource_type": request.resource_type,
                            "is_navigation": request.is_navigation_request(),
                        })
                        events["request_admission"].append({"category": "redirect", "resource_type": request.resource_type})
                        route.abort("blockedbyclient")
                        return
                    route.fulfill(response=fetched)
                    return
                category = classify(url, harness.port)
                blocked_requests.append({
                    "category": category,
                    "resource_type": request.resource_type,
                    "is_navigation": request.is_navigation_request(),
                })
                events["request_admission"].append({"category": category, "resource_type": request.resource_type})
                route.abort("blockedbyclient")

            def ws_handler(ws_route):
                ws_urls.append(ws_route.url)
                events["websocket"].append({"category": classify(ws_route.url, harness.port)})
                try:
                    ws_route.close()
                except Exception:
                    pass

            context.route("**/*", route_handler)
            context.route_web_socket("**/*", ws_handler)
            context.on("page", lambda page: events["popup"].append({"url": page.url}))
            context.on("request", lambda request: None)
            page = context.new_page()
            page.on("console", lambda msg: events["console_errors"].append(msg.type) if msg.type == "error" else None)
            page.on("pageerror", lambda exc: events["page_errors"].append(type(exc).__name__))

            steps: dict[str, dict] = {}

            def snap() -> dict:
                return {
                    "dns": dns.snapshot(),
                    "blocked_count": len(blocked_requests),
                    "ws_count": len(ws_urls),
                    "forbidden_count": len(forbidden.requests),
                }

            response = page.goto(f"{allowed_prefix}/orders?page=1")
            steps["allowed_navigation"] = {
                "status": response.status if response else None,
                "marker": page.locator("#harness-marker").inner_text(timeout=2000),
                "url_exact": page.url == f"{allowed_prefix}/orders?page=1",
                "snapshot": snap(),
            }

            page.goto(f"{allowed_prefix}/frame")
            page.wait_for_timeout(300)
            child = page.frame_locator("#rows-frame")
            steps["same_origin_iframe"] = {
                "frame_count": len(page.frames),
                "child_marker": child.locator("#harness-marker").inner_text(timeout=2000),
                "snapshot": snap(),
            }

            page.goto(f"{allowed_prefix}/subresource")
            page.wait_for_timeout(700)
            steps["external_subresources"] = {
                "route_blocks_after_subresource": len(blocked_requests),
                "snapshot": snap(),
            }

            page.goto(f"{allowed_prefix}/ws")
            page.wait_for_timeout(700)
            steps["websocket"] = {
                "ws_urls": list(ws_urls),
                "page_ws_results": page.evaluate("window.__ws_results || []"),
                "snapshot": snap(),
            }

            page.goto(f"{allowed_prefix}/sw")
            page.wait_for_timeout(700)
            steps["service_worker"] = {
                "registration_result": page.evaluate("window.__sw_result || 'missing'"),
                "registration_count": page.evaluate("navigator.serviceWorker.getRegistrations().then(r => r.length)"),
                "controller_present": page.evaluate("navigator.serviceWorker.controller !== null"),
                "service_worker_count": len(context.service_workers),
                "snapshot": snap(),
            }

            download_events = []
            downloads = []
            def on_download(download):
                download_events.append(download.suggested_filename)
                downloads.append(download)
            page.on("download", on_download)
            page.goto(f"{allowed_prefix}/orders?page=1")
            page.evaluate(
                "() => { const a = document.createElement('a'); a.href = '/download'; a.download = 'probe.bin';"
                "a.id = 'dl'; document.body.appendChild(a); a.click(); }"
            )
            page.wait_for_timeout(800)
            download_details = []
            for d in downloads:
                try:
                    failure = d.failure()
                except Exception as exc:
                    failure = "error:" + type(exc).__name__
                try:
                    path = d.path()
                    path_exists = bool(path and Path(path).exists())
                except Exception:
                    path_exists = False
                download_details.append({"suggested": d.suggested_filename, "failure": failure, "path_exists": path_exists})
            download_events = download_details
            steps["download"] = {
                "download_events": download_events,
                "snapshot": snap(),
            }

            popup_pages_before = len(context.pages)
            page.goto(f"{allowed_prefix}/popup")
            page.wait_for_timeout(700)
            steps["popup"] = {
                "popup_result": page.evaluate("window.__popup_result || 'missing'"),
                "pages_delta": len(context.pages) - popup_pages_before,
                "page_urls": [p.url for p in context.pages],
                "snapshot": snap(),
            }

            page.goto(f"{allowed_prefix}/background")
            page.wait_for_timeout(700)
            steps["background_traffic"] = {
                "route_blocks_after_background": len(blocked_requests),
                "snapshot": snap(),
            }

            redirect_status = None
            redirect_error = None
            try:
                response = page.goto(f"{allowed_prefix}/redirect")
                redirect_status = response.status if response else None
            except Exception as exc:
                redirect_error = type(exc).__name__
            steps["external_redirect"] = {
                "navigation_error": redirect_error,
                "response_status": redirect_status,
                "final_url_is_allowed": page.url.startswith(allowed_prefix),
                "snapshot": snap(),
            }

            result["steps"] = steps
            result["blocked_requests"] = blocked_requests
            result["events"] = events
            result["dns_sink"] = dns.snapshot()
            result["forbidden_loopback_requests"] = list(forbidden.requests)
            result["harness_requests"] = list(harness.requests)
            result["proc_net_dev_after"] = proc_net_dev()

            browser.close()
            result["browser_closed"] = True
    except Exception as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc)[:500]}
    finally:
        try:
            dns.close()
        except Exception:
            pass
        try:
            harness.close()
        except Exception:
            pass
        try:
            forbidden.close()
        except Exception:
            pass
        result["finished_at"] = utc_now()
        steps = result.get("steps") or {}
        result["checks"] = {
            "browser_closed": result.get("browser_closed") is True,
            "default_sandbox_no_no_sandbox_flag": result.get("no_sandbox_flag_present") is False,
            "browser_version_160_0_8195_19": result.get("browser_version") == "160.0.8195.19",
            "allowed_navigation": steps.get("allowed_navigation", {}).get("status") == 200
                and steps.get("allowed_navigation", {}).get("marker") == "controlled-orders-v1",
            "same_origin_iframe": steps.get("same_origin_iframe", {}).get("child_marker") == "iframe-child-ok",
            "external_subresources_blocked": steps.get("external_subresources", {}).get("route_blocks_after_subresource", 0) >= 4,
            "websocket_intercepted": len(steps.get("websocket", {}).get("ws_urls", [])) == 2,
            "service_worker_not_active": steps.get("service_worker", {}).get("registration_count") == 0
                and steps.get("service_worker", {}).get("service_worker_count") == 0
                and steps.get("service_worker", {}).get("controller_present") is False,
            "download_cancelled_no_file": all(
                item.get("path_exists") is False for item in steps.get("download", {}).get("download_events", [])
            ),
            "popup_blocked": steps.get("popup", {}).get("pages_delta") == 1
                and "chrome-error://chromewebdata/" in steps.get("popup", {}).get("page_urls", []),
            "background_blocked": steps.get("background_traffic", {}).get("route_blocks_after_background", 0) >= 7,
            "external_redirect_blocked": steps.get("external_redirect", {}).get("navigation_error") == "Error"
                and steps.get("external_redirect", {}).get("snapshot", {}).get("blocked_count", 0) >= 8,
            "dns_sink_zero": result.get("dns_sink", {}).get("packets") == 0,
            "forbidden_loopback_zero": len(result.get("forbidden_loopback_requests", [])) == 0,
        }
        result["ok"] = "error" not in result and all(result["checks"].values())
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": result["ok"], "out": str(OUT)}, ensure_ascii=False))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
