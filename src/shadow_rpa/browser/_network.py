"""Private URL policy helpers for the M1 controlled browser boundary.

Implements ADR-0045 sections 5.1, 5.2 and 5.4 as pure functions. No DNS
resolution or network connection is performed here.
"""
from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass

_IPV4_LOOPBACK = ipaddress.IPv4Network("127.0.0.0/8")
_IPV4_MAPPED_NETWORK = ipaddress.IPv6Network("::ffff:0:0/96")
_IPV6_LOOPBACK = ipaddress.IPv6Address("::1")
_IPV6_UNSPECIFIED = ipaddress.IPv6Address("::")
_TRANSITION_NETWORKS = (
    ipaddress.IPv6Network("2002::/16"),  # 6to4
    ipaddress.IPv6Network("2001::/32"),  # Teredo
    ipaddress.IPv6Network("64:ff9b::/96"),  # NAT64
)
_IPV4_SPECIAL_PURPOSE = (
    ipaddress.IPv4Network("192.0.0.0/24"),  # IETF protocol assignments
    ipaddress.IPv4Network("192.31.196.0/24"),  # AS112-v4
    ipaddress.IPv4Network("192.52.193.0/24"),  # AMT
    ipaddress.IPv4Network("192.88.99.0/24"),  # deprecated 6to4 relay anycast
    ipaddress.IPv4Network("192.175.48.0/24"),  # direct delegation AS112
)
_IPV6_GLOBAL_UNICAST = ipaddress.IPv6Network("2000::/3")
_IPV6_SPECIAL_PURPOSE = (
    ipaddress.IPv6Network("2001::/23"),  # IETF protocol assignments
    ipaddress.IPv6Network("2001:db8::/32"),  # documentation
    ipaddress.IPv6Network("2002::/16"),  # 6to4
    ipaddress.IPv6Network("2620:4f:8000::/48"),  # direct delegation AS112
    ipaddress.IPv6Network("3fff::/20"),  # documentation
)
_PAGE_QUERY_RE = re.compile(r"page=([1-9][0-9]*)")


@dataclass(frozen=True, slots=True)
class ParsedTarget:
    ok: bool
    error_category: str | None = None
    scheme: str | None = None
    host_kind: str | None = None  # "ipv4" | "ipv6" | "domain"
    host: str | None = None
    port: int | None = None
    explicit_port: bool = False
    path: str = ""
    query: str | None = None
    fragment: str | None = None


def has_control_chars(value: str) -> bool:
    return any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value)


def _error(category: str) -> ParsedTarget:
    return ParsedTarget(ok=False, error_category=category)


def _normalize_host(host_raw: str) -> tuple[str, str] | None:
    if not host_raw or host_raw.endswith("."):
        return None
    if host_raw.startswith(".") or ".." in host_raw:
        return None
    if len(host_raw) > 253:
        return None
    if any(ord(ch) > 127 for ch in host_raw):
        return None
    if any(ch.isspace() or ch == "\\" or ch == "%" for ch in host_raw):
        return None
    lower = host_raw.lower()
    labels = lower.split(".")
    if any(label == "" for label in labels):
        return None
    if any(label.startswith("xn--") for label in labels):
        return None
    if all(ch.isdigit() or ch == "." for ch in lower):
        parts = lower.split(".")
        if len(parts) != 4:
            return None
        canonical: list[str] = []
        for part in parts:
            if not part or not part.isdigit():
                return None
            if len(part) > 1 and part.startswith("0"):
                return None
            value = int(part)
            if value > 255:
                return None
            canonical.append(str(value))
        return ("ipv4", ".".join(canonical))
    if any(label.startswith("0x") for label in labels):
        return None
    for label in labels:
        if len(label) == 0 or len(label) > 63:
            return None
        if label[0] == "-" or label[-1] == "-":
            return None
        if any(
            not (ch.isascii() and (ch.islower() or ch.isdigit() or ch == "-"))
            for ch in label
        ):
            return None
    return ("domain", lower)


def parse_target(raw: str) -> ParsedTarget:
    """Strictly parse an absolute http/https URL without DNS resolution."""
    scheme_index = raw.find("://")
    if scheme_index <= 0:
        return _error("wrong_scheme")
    scheme = raw[:scheme_index]
    if scheme not in ("http", "https"):
        return _error("wrong_scheme")
    rest = raw[scheme_index + 3 :]
    cut = len(rest)
    for separator in "/?#":
        position = rest.find(separator)
        if position != -1 and position < cut:
            cut = position
    authority = rest[:cut]
    tail = rest[cut:]
    if authority == "":
        return _error("missing_host")
    if "@" in authority:
        return _error("userinfo_present")
    if any(ch.isspace() or ch == "\\" for ch in authority):
        return _error("ambiguous_host")
    port_raw: str | None = None
    explicit_port = False
    if authority.startswith("["):
        end = authority.find("]")
        if end == -1:
            return _error("ambiguous_host")
        host_raw = authority[1:end]
        remainder = authority[end + 1 :]
        if remainder == "":
            pass
        elif remainder.startswith(":"):
            port_raw = remainder[1:]
            explicit_port = True
        else:
            return _error("ambiguous_host")
        if (
            not host_raw
            or "%" in host_raw
            or any(ch.isspace() for ch in host_raw)
            or any(ch not in "0123456789abcdefABCDEF:." for ch in host_raw)
        ):
            return _error("ambiguous_host")
        try:
            address = ipaddress.IPv6Address(host_raw)
        except ValueError:
            return _error("ambiguous_host")
        host_kind = "ipv6"
        host = address.compressed.lower()
    else:
        if "[" in authority or "]" in authority or "%" in authority:
            return _error("ambiguous_host")
        if authority.count(":") > 1:
            return _error("ambiguous_host")
        if ":" in authority:
            host_raw, port_raw = authority.split(":", 1)
            explicit_port = True
        else:
            host_raw = authority
        if host_raw == "":
            return _error("missing_host")
        normalized = _normalize_host(host_raw)
        if normalized is None:
            return _error("ambiguous_host")
        host_kind, host = normalized
    port: int | None = None
    if explicit_port:
        if port_raw is None or port_raw == "":
            return _error("wrong_port")
        if not port_raw.isascii() or not port_raw.isdigit():
            return _error("wrong_port")
        port_value = int(port_raw)
        if port_value < 1 or port_value > 65535:
            return _error("wrong_port")
        port = port_value
    fragment: str | None = None
    if "#" in tail:
        tail, _, fragment = tail.partition("#")
    query: str | None = None
    if "?" in tail:
        path, _, query = tail.partition("?")
    else:
        path = tail
    return ParsedTarget(
        ok=True,
        scheme=scheme,
        host_kind=host_kind,
        host=host,
        port=port,
        explicit_port=explicit_port,
        path=path,
        query=query,
        fragment=fragment,
    )


def _ipv4_public_category(address: ipaddress.IPv4Address) -> str | None:
    if address in _IPV4_LOOPBACK:
        return "loopback_forbidden"
    if any(address in network for network in _IPV4_SPECIAL_PURPOSE):
        return "non_public_address"
    if (
        not address.is_global
        or address.is_private
        or address.is_reserved
        or address.is_multicast
        or address.is_loopback
        or address.is_link_local
        or address.is_unspecified
    ):
        return "non_public_address"
    return None


def _embedded_ipv4(address: ipaddress.IPv6Address) -> ipaddress.IPv4Address | None:
    mapped = address.ipv4_mapped
    if mapped is not None:
        return mapped
    if int(address) >> 32 == 0:
        return ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)
    return None


def _ipv6_public_category(address: ipaddress.IPv6Address) -> str | None:
    if address == _IPV6_LOOPBACK:
        return "loopback_forbidden"
    if address in _IPV4_MAPPED_NETWORK or int(address) >> 32 == 0:
        embedded = _embedded_ipv4(address)
        if embedded is not None and embedded in _IPV4_LOOPBACK:
            return "loopback_forbidden"
        return "non_public_address"
    for network in _TRANSITION_NETWORKS:
        if address in network:
            return "non_public_address"
    if address not in _IPV6_GLOBAL_UNICAST:
        return "non_public_address"
    for network in _IPV6_SPECIAL_PURPOSE:
        if address in network:
            return "non_public_address"
    if (
        address == _IPV6_UNSPECIFIED
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_private
        or address.is_reserved
        or not address.is_global
    ):
        return "non_public_address"
    return None


def _public_host_category(host_kind: str, host: str) -> str | None:
    if host_kind == "domain":
        if host == "localhost" or host.endswith(".localhost"):
            return "localhost_hostname"
        return None
    if host_kind == "ipv4":
        return _ipv4_public_category(ipaddress.IPv4Address(host))
    if host_kind == "ipv6":
        return _ipv6_public_category(ipaddress.IPv6Address(host))
    return "ambiguous_host"


def check_target_decision(mode: str, target: str) -> tuple[bool, str | None, str | None]:
    """Return (allowed, error_code, category) for check_network_target."""
    if type(mode) is not str or mode not in ("ordinary", "production"):
        return (False, "INVALID_BROWSER_BOUNDARY_INPUT", None)
    if type(target) is not str:
        return (False, "INVALID_BROWSER_BOUNDARY_INPUT", None)
    if not (1 <= len(target) <= 2048) or has_control_chars(target):
        return (False, "INVALID_BROWSER_BOUNDARY_INPUT", None)
    parsed = parse_target(target)
    if not parsed.ok:
        return (False, "NETWORK_TARGET_BLOCKED", parsed.error_category)
    if parsed.host_kind is None or parsed.host is None:
        return (False, "NETWORK_TARGET_BLOCKED", "ambiguous_host")
    category = _public_host_category(parsed.host_kind, parsed.host)
    if category is not None:
        return (False, "NETWORK_TARGET_BLOCKED", category)
    if mode == "production" and parsed.scheme == "http":
        return (False, "NETWORK_TARGET_BLOCKED", "plain_http_forbidden")
    return (True, None, None)


def _is_loopback_host(kind: str, host: str) -> bool:
    if kind == "ipv4":
        return ipaddress.IPv4Address(host) in _IPV4_LOOPBACK
    if kind == "ipv6":
        address = ipaddress.IPv6Address(host)
        if address == _IPV6_LOOPBACK:
            return True
        embedded = _embedded_ipv4(address)
        return embedded is not None and embedded in _IPV4_LOOPBACK
    return False


def _selected_loopback(selected_host: str) -> str:
    if selected_host == "::1":
        return "::1"
    return "127.0.0.1"


def _is_exact_selected_loopback(kind: str, host: str, selected_host: str) -> bool:
    if selected_host == "127.0.0.1":
        return kind == "ipv4" and host == "127.0.0.1"
    return kind == "ipv6" and host == "::1"


def navigate_target_category(
    target: str,
    selected_host: str,
    harness_port: int,
    page_index: int,
    case_page_count: int,
) -> str | None:
    """Return a fixed category if navigate must reject target before navigation."""
    parsed = parse_target(target)
    if not parsed.ok:
        return parsed.error_category
    if parsed.scheme != "http":
        return "wrong_scheme"
    if parsed.host_kind is None or parsed.host is None:
        return "ambiguous_host"
    if parsed.host_kind == "domain":
        if parsed.host == "localhost" or parsed.host.endswith(".localhost"):
            return "localhost_hostname"
        return "non_loopback_host"
    if _is_loopback_host(parsed.host_kind, parsed.host):
        if not _is_exact_selected_loopback(parsed.host_kind, parsed.host, _selected_loopback(selected_host)):
            return "non_selected_loopback"
    else:
        return "non_loopback_host"
    if not parsed.explicit_port or parsed.port != harness_port:
        return "wrong_port"
    if parsed.path != "/orders":
        return "wrong_path"
    if parsed.fragment is not None:
        return "wrong_path"
    if parsed.query is None:
        return "wrong_path"
    match = _PAGE_QUERY_RE.fullmatch(parsed.query)
    if match is None:
        return "wrong_path"
    page_number = int(match.group(1))
    if page_number < 1 or page_number > case_page_count:
        return "wrong_path"
    if page_number != page_index:
        return "wrong_page"
    return None


def request_admission_category(
    url: str, selected_host: str, harness_port: int
) -> str | None:
    """Return None for exact-origin allowed requests, else a fixed category."""
    parsed = parse_target(url)
    if not parsed.ok:
        return parsed.error_category
    if parsed.scheme != "http":
        return "wrong_scheme"
    if parsed.host_kind is None or parsed.host is None:
        return "ambiguous_host"
    if parsed.host_kind == "domain":
        if parsed.host == "localhost" or parsed.host.endswith(".localhost"):
            return "localhost_hostname"
        return "non_loopback_host"
    if _is_loopback_host(parsed.host_kind, parsed.host):
        if not _is_exact_selected_loopback(parsed.host_kind, parsed.host, _selected_loopback(selected_host)):
            return "non_selected_loopback"
    else:
        return "non_loopback_host"
    if not parsed.explicit_port or parsed.port != harness_port:
        return "wrong_port"
    return None
