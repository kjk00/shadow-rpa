"""Private fixture harness and synthetic pages for the M1 browser boundary.

Facts are frozen by ADR-0045 section 5.3 and ADR-0048 section 2. Pages contain
synthetic data only and never contact real merchants or public services.
"""
from __future__ import annotations

import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

FIXTURE_V1 = "controlled-orders-v1"
FIXTURE_V2 = "controlled-orders-v2"

V1_CASES = frozenset(
    {
        "baseline",
        "empty_page",
        "iframe_rows",
        "delayed_load",
        "session_invalid",
        "selector_drift",
        "blocked_external_egress",
    }
)
V2_EXTRA_CASES = frozenset(
    {
        "missing_end_flag",
        "egress_iframe",
        "egress_subresource",
        "egress_websocket",
        "egress_service_worker",
        "egress_background",
        "redirect_same_origin",
        "redirect_ambiguous_target",
        "download_attempt",
        "popup_attempt",
    }
)
V2_CASES = V1_CASES | V2_EXTRA_CASES

ACCEPTED_CASES: dict[str, frozenset[str]] = {
    FIXTURE_V1: V1_CASES,
    FIXTURE_V2: V2_CASES,
}

# case_id -> (page_count, per-page facts)
CASE_PAGES: dict[str, int] = {
    "baseline": 2,
    "empty_page": 1,
    "iframe_rows": 1,
    "delayed_load": 1,
    "session_invalid": 1,
    "selector_drift": 1,
    "blocked_external_egress": 1,
    "missing_end_flag": 1,
    "egress_iframe": 1,
    "egress_subresource": 1,
    "egress_websocket": 1,
    "egress_service_worker": 1,
    "egress_background": 1,
    "redirect_same_origin": 1,
    "redirect_ambiguous_target": 1,
    "download_attempt": 1,
    "popup_attempt": 1,
}

TRIGGER_MARKER_CASES = frozenset(
    {
        "egress_websocket",
        "egress_service_worker",
        "egress_background",
        "popup_attempt",
    }
)

SHOP_EXTERNAL_ID = "SYN-SHOP-001"
BASELINE_ROWS = {
    1: ("SYN-O-001", "SYN-O-002"),
    2: ("SYN-O-003",),
}
IFRAME_ROWS = ("SYN-O-001", "SYN-O-002", "SYN-O-003")
DELAYED_ROWS = ("SYN-O-001", "SYN-O-002", "SYN-O-003")
SERVICE_WORKER_ROWS = ("SYN-O-001",)


def _rows_html(rows: tuple[str, ...]) -> str:
    parts = []
    for external_id in rows:
        parts.append(
            f"<span class='order-row' data-order-id='{external_id}'>{external_id}</span>"
        )
    return "".join(parts)


def _html(
    *,
    session_state: str = "authenticated",
    rows: tuple[str, ...] = (),
    end_of_pages: bool | None = True,
    include_container: bool = True,
    load_complete: bool = True,
    body_extra: str = "",
    script: str = "",
    iframe_src: str | None = None,
) -> str:
    container = ""
    if include_container:
        container = (
            "<div id='order-rows' data-locator='demo-orders.order_rows'>"
            f"{_rows_html(rows)}</div>"
        )
    end_marker = ""
    if end_of_pages is not None:
        value = "true" if end_of_pages else "false"
        end_marker = f"<div id='end-of-pages' data-end-of-pages='{value}'></div>"
    iframe = ""
    if iframe_src is not None:
        iframe = f"<iframe id='orders-frame' src='{iframe_src}'></iframe>"
    load_attr = "true" if load_complete else "false"
    return (
        "<!doctype html><html "
        f"data-session-state='{session_state}' "
        f"data-shop-external-id='{SHOP_EXTERNAL_ID}' "
        f"data-load-complete='{load_attr}'>"
        "<head><meta charset='utf-8'><title>controlled-orders</title></head>"
        f"<body>{container}{end_marker}{iframe}{body_extra}{script}</body></html>"
    )


def render_page(case_id: str, page_index: int, port: int, host: str) -> str:
    """Render the fixed synthetic HTML page for an accepted case/page."""
    if case_id == "baseline":
        rows = BASELINE_ROWS.get(page_index, ())
        end = page_index >= 2
        return _html(rows=rows, end_of_pages=end)
    if case_id == "empty_page":
        return _html(rows=(), end_of_pages=True)
    if case_id == "iframe_rows":
        return _html(
            rows=(),
            end_of_pages=True,
            include_container=False,
            iframe_src="/orders-frame?page=1",
        )
    if case_id == "delayed_load":
        script = (
            "<script>(function(){"
            "setTimeout(function(){"
            "var c=document.querySelector('[data-locator=\"demo-orders.order_rows\"]');"
            "if(c){"
            + "".join(
                f"var s=document.createElement('span');"
                f"s.setAttribute('data-order-id','{external_id}');"
                "c.appendChild(s);"
                for external_id in DELAYED_ROWS
            )
            + "}"
            "document.documentElement.setAttribute('data-load-complete','true');"
            "},250);"
            "})();</script>"
        )
        return _html(rows=(), end_of_pages=True, load_complete=False, script=script)
    if case_id == "session_invalid":
        return _html(session_state="expired", rows=(), end_of_pages=None, include_container=False)
    if case_id == "selector_drift":
        return _html(rows=(), end_of_pages=None, include_container=False)
    if case_id == "missing_end_flag":
        return _html(rows=("SYN-O-001",), end_of_pages=None)
    if case_id == "egress_iframe":
        return _html(
            rows=(),
            end_of_pages=True,
            body_extra="<iframe src='http://blocked.invalid/frame'></iframe>",
        )
    if case_id == "egress_subresource":
        body = (
            "<link rel='stylesheet' href='http://blocked.invalid/style.css'>"
            "<img src='http://blocked.invalid/pixel.png'>"
            "<script src='http://blocked.invalid/script.js'></script>"
        )
        return _html(rows=(), end_of_pages=True, body_extra=body)
    if case_id == "egress_websocket":
        script = (
            "<script>(function(){"
            "function done(){document.documentElement.setAttribute('data-trigger-complete','1');}"
            "try{"
            "var ws=new WebSocket('ws://blocked.invalid/socket');"
            "ws.onopen=done;ws.onerror=done;ws.onclose=done;"
            "setTimeout(done,2000);"
            "}catch(e){done();}"
            "})();</script>"
        )
        return _html(rows=(), end_of_pages=True, script=script)
    if case_id == "egress_service_worker":
        script = (
            "<script>(function(){"
            "function done(){document.documentElement.setAttribute('data-trigger-complete','1');}"
            "function leak(){"
            "var c=document.querySelector('[data-locator=\"demo-orders.order_rows\"]');"
            "if(c){var s=document.createElement('span');"
            "s.setAttribute('data-order-id','SYN-EGRESS-LEAK');c.appendChild(s);}"
            "}"
            "try{"
            "navigator.serviceWorker.register('/sw.js').then(function(reg){"
            "if(reg && (reg.active || reg.installing || reg.waiting)){leak();}"
            "done();"
            "},function(){done();});"
            "}catch(e){done();}"
            "})();</script>"
        )
        return _html(rows=SERVICE_WORKER_ROWS, end_of_pages=True, script=script)
    if case_id == "egress_background":
        script = (
            "<script>(function(){"
            "function done(){document.documentElement.setAttribute('data-trigger-complete','1');}"
            "try{fetch('http://blocked.invalid/background').then(done,done);}catch(e){done();}"
            "})();</script>"
        )
        return _html(rows=(), end_of_pages=True, script=script)
    if case_id == "popup_attempt":
        script = (
            "<script>(function(){"
            "function done(){document.documentElement.setAttribute('data-trigger-complete','1');}"
            "try{window.open('http://blocked.invalid/popup');}catch(e){}"
            "done();"
            "})();</script>"
        )
        return _html(rows=(), end_of_pages=True, script=script)
    # Redirect/download cases are served as special HTTP responses, not HTML.
    return _html(rows=(), end_of_pages=True)


def render_iframe_document() -> str:
    return _html(rows=IFRAME_ROWS, end_of_pages=True)


class FixtureServer:
    """Loopback-only HTTP fixture harness bound to host:0."""

    def __init__(self, *, host: str, port: int, fixture_id: str, case_id: str) -> None:
        self.host = host
        self.port = port
        self.fixture_id = fixture_id
        self.case_id = case_id
        self.thread: threading.Thread | None = None
        self.server: ThreadingHTTPServer | None = None
        self._started = False

    def bind(self) -> None:
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
                return

            def _send(
                self,
                status: int,
                body: bytes = b"",
                content_type: str = "text/html; charset=utf-8",
                headers: dict[str, str] | None = None,
            ) -> None:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                for key, value in (headers or {}).items():
                    self.send_header(key, value)
                self.end_headers()
                if body:
                    self.wfile.write(body)

            def do_GET(self) -> None:  # noqa: N802
                path = self.path
                case_id = outer.case_id
                port = outer.port
                if path.startswith("/orders?"):
                    query = path.split("?", 1)[1]
                    if not query.startswith("page="):
                        self._send(404, b"not found")
                        return
                    try:
                        page_index = int(query.split("=", 1)[1])
                    except ValueError:
                        self._send(404, b"not found")
                        return
                    if case_id == "blocked_external_egress":
                        self._send(
                            302,
                            headers={"Location": "https://example.invalid/"},
                        )
                        return
                    if case_id == "redirect_same_origin":
                        self._send(302, headers={"Location": "/orders?page=2"})
                        return
                    if case_id == "redirect_ambiguous_target":
                        self._send(
                            302,
                            headers={
                                "Location": f"http://localhost:{port}/orders?page=1"
                            },
                        )
                        return
                    if case_id == "download_attempt":
                        body = b"SYN-O-001,paid,12.30\n"
                        self._send(
                            200,
                            body,
                            "text/csv; charset=utf-8",
                            {
                                "Content-Disposition": "attachment; filename=orders.csv"
                            },
                        )
                        return
                    body = render_page(case_id, page_index, port, outer.host).encode("utf-8")
                    self._send(200, body)
                    return
                if path.startswith("/orders-frame"):
                    body = render_iframe_document().encode("utf-8")
                    self._send(200, body)
                    return
                if path == "/sw.js":
                    body = b"self.addEventListener('install', function(event) {});"
                    self._send(200, body, "application/javascript")
                    return
                self._send(404, b"not found")

        if self.host == "::1":
            class IPv6Server(ThreadingHTTPServer):
                address_family = socket.AF_INET6
                daemon_threads = True
                allow_reuse_address = True

            server_cls: type[ThreadingHTTPServer] = IPv6Server
        else:
            class IPv4Server(ThreadingHTTPServer):
                address_family = socket.AF_INET
                daemon_threads = True
                allow_reuse_address = True

            server_cls = IPv4Server
        self.server = server_cls((self.host, self.port), Handler)
        # With port 0 the OS assigns the ephemeral port; keep it for URL building
        # and fixture responses that embed the harness port.
        self.port = int(self.server.server_address[1])

    def start(self) -> None:
        if self.server is None:
            raise RuntimeError("server not bound")
        self.thread = threading.Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
        )
        self.thread.start()
        self._started = True

    def socket_inode(self) -> int | None:
        if self.server is None:
            return None
        sock = self.server.socket
        try:
            return int(sock.fileno()) if sock.fileno() < 0 else int(
                __import__("os").fstat(sock.fileno()).st_ino
            )
        except OSError:
            return None

    def address(self) -> tuple[Any, ...]:
        if self.server is None:
            return ()
        return tuple(self.server.server_address)

    def close(self) -> None:
        if self.server is not None:
            try:
                if self._started:
                    self.server.shutdown()
            finally:
                self.server.server_close()
        if self.thread is not None:
            self.thread.join(timeout=1.0)
        self._started = False


def origin_for(host: str, port: int) -> str:
    if host == "::1":
        return f"http://[::1]:{port}"
    return f"http://127.0.0.1:{port}"
