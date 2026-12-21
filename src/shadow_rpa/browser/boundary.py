"""M1 controlled browser boundary public module (ADR-0045 / ADR-0048).

Only the 16 names in ``__all__`` are public. Result types and ``BoundaryRun`` /
``PageHandle`` cannot be constructed by callers; they are created by the
boundary itself and are immutable. The module never logs and never echoes raw
URLs, paths, page content or exception text.
"""
from __future__ import annotations

import os
import re
import signal
import stat
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import _faults, _fixture, _network

__all__ = [
    "start_boundary_run",
    "check_network_target",
    "BoundaryScope",
    "BoundaryPolicy",
    "SystemBoundaryClock",
    "ManualBoundaryClock",
    "CancelSignal",
    "BoundaryStartResult",
    "BoundaryRun",
    "PageHandle",
    "PageOpenResult",
    "NavigationResult",
    "PageProbe",
    "CleanupResult",
    "BlockedAttempt",
    "NetworkTargetDecision",
]

_EXPECTED_BROWSER_VERSION = "160.0.8195.19"
_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)
_BROWSER_ARGS = [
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
_POLICY_RANGES = {
    "max_pages": (1, 100),
    "max_startup_ms": (1, 60000),
    "max_navigation_ms": (1, 60000),
    "max_load_wait_ms": (1, 30000),
    "max_probe_ms": (1, 30000),
    "max_total_ms": (1, 300000),
    "max_cleanup_ms": (1, 30000),
    "max_browser_processes": (1, 8),
}


# ---------------------------------------------------------------------------
# Sealed types and exact types
# ---------------------------------------------------------------------------


class _SealedMeta(type):
    def __new__(mcls, name, bases, namespace, **kwargs):
        for base in bases:
            if base.__dict__.get("_sealed_type", False):
                raise TypeError(f"{name} cannot subclass a sealed type")
        return super().__new__(mcls, name, bases, namespace, **kwargs)

    def __call__(cls, *args, **kwargs):
        raise TypeError(f"{cls.__name__} is not constructible")


class _Sealed(metaclass=_SealedMeta):
    __slots__ = ()

    def __new__(cls, *args: object, **kwargs: object) -> object:
        raise TypeError(f"{cls.__name__} is not constructible")

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    def __copy__(self) -> object:
        raise TypeError(f"{type(self).__name__} is not copyable")

    def __deepcopy__(self, memo: object) -> object:
        raise TypeError(f"{type(self).__name__} is not copyable")

    def __replace__(self, **changes: object) -> object:
        raise TypeError(f"{type(self).__name__} is not copyable")

    def __reduce__(self) -> object:
        raise TypeError(f"{type(self).__name__} is not serializable")

    def __reduce_ex__(self, protocol: object) -> object:
        raise TypeError(f"{type(self).__name__} is not serializable")


class _ExactMeta(type):
    def __new__(mcls, name, bases, namespace, **kwargs):
        for base in bases:
            if base.__dict__.get("_exact_type", False):
                raise TypeError(f"{name} cannot subclass {base.__name__}")
        return super().__new__(mcls, name, bases, namespace, **kwargs)


def _new_sealed(cls: type, **values: object) -> Any:
    obj = object.__new__(cls)
    for key, value in values.items():
        object.__setattr__(obj, key, value)
    return obj


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class BoundaryScope:
    run_id: str
    tenant_id: str
    account_id: str
    job_id: str
    attempt_id: str
    platform: str
    shop_external_id: str


@dataclass(frozen=True, slots=True, kw_only=True)
class BoundaryPolicy:
    max_pages: int
    max_startup_ms: int
    max_navigation_ms: int
    max_load_wait_ms: int
    max_probe_ms: int
    max_total_ms: int
    max_cleanup_ms: int
    max_browser_processes: int


class SystemBoundaryClock(metaclass=_ExactMeta):
    __slots__ = ()
    _exact_type = True

    def __init__(self) -> None:
        pass

    def monotonic_ms(self) -> int:
        return time.monotonic_ns() // 1_000_000


class ManualBoundaryClock(metaclass=_ExactMeta):
    __slots__ = ("_lock", "_value_ms")
    _exact_type = True

    def __init__(self, *, initial_ms: int) -> None:
        if type(initial_ms) is not int:
            raise TypeError("initial_ms must be a native int")
        if initial_ms < 0:
            raise ValueError("initial_ms must be non-negative")
        object.__setattr__(self, "_lock", threading.Lock())
        object.__setattr__(self, "_value_ms", initial_ms)

    def monotonic_ms(self) -> int:
        with self._lock:
            return self._value_ms

    def advance_ms(self, *, delta_ms: int) -> None:
        if type(delta_ms) is not int:
            raise TypeError("delta_ms must be a native int")
        if delta_ms < 0:
            raise ValueError("delta_ms must be non-negative")
        with self._lock:
            self._value_ms += delta_ms


class CancelSignal(metaclass=_ExactMeta):
    __slots__ = ("_lock", "_cancelled")
    _exact_type = True

    def __init__(self) -> None:
        object.__setattr__(self, "_lock", threading.Lock())
        object.__setattr__(self, "_cancelled", False)

    def cancel(self) -> None:
        with self._lock:
            self._cancelled = True

    def is_cancelled(self) -> bool:
        with self._lock:
            return self._cancelled


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------


class CleanupResult(_Sealed):
    __slots__ = ("closed", "error_code", "remaining", "run_id")
    _sealed_type = True

    def __repr__(self) -> str:
        return (
            f"CleanupResult(closed={self.closed!r}, error_code={self.error_code!r}, "
            f"remaining={self.remaining!r}, run_id={self.run_id!r})"
        )


class BlockedAttempt(_Sealed):
    __slots__ = ("run_id", "page_index", "category", "phase")
    _sealed_type = True

    def __repr__(self) -> str:
        return (
            f"BlockedAttempt(run_id={self.run_id!r}, page_index={self.page_index!r}, "
            f"category={self.category!r}, phase={self.phase!r})"
        )


class NetworkTargetDecision(_Sealed):
    __slots__ = ("allowed", "error_code", "category")
    _sealed_type = True

    def __repr__(self) -> str:
        return (
            f"NetworkTargetDecision(allowed={self.allowed!r}, "
            f"error_code={self.error_code!r}, category={self.category!r})"
        )


class PageOpenResult(_Sealed):
    __slots__ = ("passed", "error_code", "page")
    _sealed_type = True

    def __repr__(self) -> str:
        return (
            f"PageOpenResult(passed={self.passed!r}, error_code={self.error_code!r}, "
            f"page={self.page!r})"
        )


class NavigationResult(_Sealed):
    __slots__ = ("passed", "status", "error_code", "category", "run_id", "page_index")
    _sealed_type = True

    def __repr__(self) -> str:
        return (
            f"NavigationResult(passed={self.passed!r}, status={self.status!r}, "
            f"error_code={self.error_code!r}, category={self.category!r}, "
            f"run_id={self.run_id!r}, page_index={self.page_index!r})"
        )


class PageProbe(_Sealed):
    __slots__ = (
        "passed",
        "status",
        "error_code",
        "reason_code",
        "run_id",
        "page_index",
        "session_state",
        "shop_matches",
        "load_complete",
        "structure_valid",
        "end_of_pages",
        "is_true_zero",
        "rows",
    )
    _sealed_type = True

    def __repr__(self) -> str:
        return (
            f"PageProbe(passed={self.passed!r}, status={self.status!r}, "
            f"error_code={self.error_code!r}, reason_code={self.reason_code!r}, "
            f"run_id={self.run_id!r}, page_index={self.page_index!r}, "
            f"session_state={self.session_state!r}, shop_matches={self.shop_matches!r}, "
            f"load_complete={self.load_complete!r}, structure_valid={self.structure_valid!r}, "
            f"end_of_pages={self.end_of_pages!r}, is_true_zero={self.is_true_zero!r}, "
            f"rows={self.rows!r})"
        )


class BoundaryStartResult(_Sealed):
    __slots__ = ("passed", "error_code", "run_id", "cleanup", "_run")
    _sealed_type = True

    def take_run(self) -> "BoundaryRun | None":
        return self._run

    def __repr__(self) -> str:
        return (
            f"BoundaryStartResult(passed={self.passed!r}, error_code={self.error_code!r}, "
            f"run_id={self.run_id!r}, cleanup={self.cleanup!r})"
        )


class PageHandle(_Sealed):
    __slots__ = ("_identity", "_run_id", "_page_index")
    _sealed_type = True

    @property
    def run_id(self) -> str:
        return self._run_id

    @property
    def page_index(self) -> int:
        return self._page_index

    def __eq__(self, other: object) -> bool:
        if type(other) is not PageHandle:
            return NotImplemented
        return self._identity is other._identity and self._page_index == other._page_index

    def __hash__(self) -> int:
        return hash((id(self._identity), self._page_index))

    def __repr__(self) -> str:
        return f"PageHandle(run_id={self._run_id!r}, page_index={self._page_index!r})"


# ---------------------------------------------------------------------------
# Helpers: validation, results, clock, environment
# ---------------------------------------------------------------------------


def _has_control(value: str) -> bool:
    return any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value)


def _valid_text(value: object) -> bool:
    return (
        type(value) is str
        and 1 <= len(value) <= 128
        and value == value.strip()
        and not _has_control(value)
    )


def _scope_valid(scope: BoundaryScope) -> bool:
    for name in ("run_id", "tenant_id", "account_id", "job_id", "attempt_id"):
        value = getattr(scope, name)
        if type(value) is not str or _UUID_RE.fullmatch(value) is None:
            return False
    for name in ("platform", "shop_external_id"):
        if not _valid_text(getattr(scope, name)):
            return False
    return True


def _policy_valid(policy: BoundaryPolicy) -> bool:
    for name, (low, high) in _POLICY_RANGES.items():
        value = getattr(policy, name)
        if type(value) is not int or value < low or value > high:
            return False
    return True


def _cleanup_result(
    closed: bool,
    error_code: str | None,
    remaining: tuple[str, ...],
    run_id: str | None,
) -> CleanupResult:
    return _new_sealed(
        CleanupResult,
        closed=closed,
        error_code=error_code,
        remaining=tuple(remaining),
        run_id=run_id,
    )


def _start_failure(
    error_code: str,
    run_id: str | None,
    cleanup: CleanupResult,
) -> BoundaryStartResult:
    return _new_sealed(
        BoundaryStartResult,
        passed=False,
        error_code=error_code,
        run_id=run_id,
        cleanup=cleanup,
        _run=None,
    )


def _early_start_failure(error_code: str, run_id: str | None) -> BoundaryStartResult:
    cleanup = _cleanup_result(True, None, (), run_id)
    return _start_failure(error_code, run_id, cleanup)


def _page_open_failure(error_code: str) -> PageOpenResult:
    return _new_sealed(
        PageOpenResult, passed=False, error_code=error_code, page=None
    )


def _nav_result(
    passed: bool,
    status: str,
    error_code: str | None,
    category: str | None,
    run_id: str,
    page_index: int | None,
) -> NavigationResult:
    return _new_sealed(
        NavigationResult,
        passed=passed,
        status=status,
        error_code=error_code,
        category=category,
        run_id=run_id,
        page_index=page_index,
    )


def _probe_result(
    state: "_RunState",
    passed: bool,
    status: str,
    error_code: str | None,
    reason_code: str | None,
    page_index: int | None,
    *,
    session_state: str | None = None,
    shop_matches: bool | None = None,
    load_complete: bool = False,
    structure_valid: bool = False,
    end_of_pages: bool | None = None,
    is_true_zero: bool = False,
    rows: tuple[str, ...] = (),
) -> PageProbe:
    return _new_sealed(
        PageProbe,
        passed=passed,
        status=status,
        error_code=error_code,
        reason_code=reason_code,
        run_id=state.run_id,
        page_index=page_index,
        session_state=session_state,
        shop_matches=shop_matches,
        load_complete=load_complete,
        structure_valid=structure_valid,
        end_of_pages=end_of_pages,
        is_true_zero=is_true_zero,
        rows=tuple(rows),
    )


# Active run id registry (process-local).
_ACTIVE_LOCK = threading.Lock()
_ACTIVE_RUNS: dict[str, object] = {}
_PLACEHOLDER = object()


def _release_active(run_id: str, run: object | None) -> None:
    with _ACTIVE_LOCK:
        current = _ACTIVE_RUNS.get(run_id)
        if run is None:
            if current is _PLACEHOLDER:
                del _ACTIVE_RUNS[run_id]
        elif current is run:
            del _ACTIVE_RUNS[run_id]


# Shared Playwright driver (sync API allows one active driver per thread).
class _PlaywrightPool:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pw: Any = None
        self._refs = 0

    def acquire(self) -> Any:
        with self._lock:
            if self._pw is None:
                from playwright.sync_api import sync_playwright

                self._pw = sync_playwright().start()
            self._refs += 1
            return self._pw

    def release(self) -> None:
        pw = None
        with self._lock:
            if self._refs > 0:
                self._refs -= 1
            if self._refs == 0 and self._pw is not None:
                pw = self._pw
                self._pw = None
        if pw is not None:
            try:
                pw.stop()
            except Exception:
                pass


_PW_POOL = _PlaywrightPool()
_VERSION_CACHE: dict[str, bool] = {}
_VERSION_LOCK = threading.Lock()


def _qualified_browsers_root() -> Path | None:
    env = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if env and env != "0":
        return Path(env).resolve()
    try:
        import playwright
    except Exception:
        return None
    return (
        Path(playwright.__file__).resolve().parent
        / "driver"
        / "package"
        / ".local-browsers"
    ).resolve()


def _path_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent)
        return True
    except ValueError:
        return False


def _version_ok(exe_path: str) -> bool:
    with _VERSION_LOCK:
        cached = _VERSION_CACHE.get(exe_path)
    if cached is not None:
        return cached
    ok = False
    try:
        proc = subprocess.run(
            [exe_path, "--version"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        text = (proc.stdout or "") + " " + (proc.stderr or "")
        ok = proc.returncode == 0 and _EXPECTED_BROWSER_VERSION in text
    except Exception:
        ok = False
    with _VERSION_LOCK:
        _VERSION_CACHE[exe_path] = ok
    return ok


def _qualify_browser(pw: Any) -> bool:
    try:
        exe = pw.chromium.executable_path
    except Exception:
        return False
    if type(exe) is not str or not exe:
        return False
    path = Path(exe)
    if not path.is_file():
        return False
    root = _qualified_browsers_root()
    if root is None or not _path_within(path, root):
        return False
    return _version_ok(exe)


def _check_network_namespace() -> bool:
    try:
        route = Path("/proc/net/route").read_text(encoding="utf-8", errors="replace")
        ipv6_route = Path("/proc/net/ipv6_route").read_text(
            encoding="utf-8", errors="replace"
        )
        dev = Path("/proc/net/dev").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    route_lines = [line for line in route.splitlines()[1:] if line.strip()]
    if route_lines:
        return False
    for line in ipv6_route.splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) < 10 or parts[-1] != "lo":
            return False
    if "lo:" not in dev:
        return False
    return True


def _sample_state_clock(state: "_RunState") -> tuple[bool, int]:
    try:
        value = state.clock.monotonic_ms()
    except Exception:
        return (False, 0)
    if type(value) is not int or value < 0 or value < state.last_clock_ms:
        return (False, 0)
    state.last_clock_ms = value
    return (True, value)


# ---------------------------------------------------------------------------
# Filesystem / process helpers
# ---------------------------------------------------------------------------


def _lstat_identity(path: str) -> dict[str, int]:
    st = os.lstat(path)
    return {
        "dev": int(st.st_dev),
        "ino": int(st.st_ino),
        "uid": int(st.st_uid),
        "mode": int(stat.S_IMODE(st.st_mode)),
    }


def _identity_looks_valid(identity: dict[str, int], *, expected_uid: int) -> bool:
    return identity.get("uid") == expected_uid and identity.get("mode") == 0o700


def _verify_directory_identity(path: str, identity: dict[str, int] | None) -> bool:
    if identity is None:
        return False
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        return False
    return (
        int(st.st_dev) == identity.get("dev")
        and int(st.st_ino) == identity.get("ino")
        and int(st.st_uid) == identity.get("uid")
    )


def _is_within(path: str, parent: str) -> bool:
    try:
        return os.path.commonpath([os.path.abspath(path), os.path.abspath(parent)]) == os.path.abspath(parent)
    except ValueError:
        return False


def _remove_tree_contents(dir_fd: int) -> None:
    for name in os.listdir(dir_fd):
        st = os.lstat(name, dir_fd=dir_fd)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
            os.unlink(name, dir_fd=dir_fd)
            continue
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        child_fd = os.open(name, flags, dir_fd=dir_fd)
        try:
            _remove_tree_contents(child_fd)
        finally:
            os.close(child_fd)
        os.rmdir(name, dir_fd=dir_fd)


def _remove_tree(path: str) -> None:
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    dir_fd = os.open(path, flags)
    try:
        _remove_tree_contents(dir_fd)
    finally:
        os.close(dir_fd)


def _socket_inode(server: Any) -> int | None:
    srv = getattr(server, "server", None)
    if srv is None:
        return None
    sock = getattr(srv, "socket", None)
    if sock is None:
        return None
    try:
        fd = sock.fileno()
    except Exception:
        return None
    if fd < 0:
        return None
    try:
        return int(os.fstat(fd).st_ino)
    except OSError:
        return None


_DEAD_PROCESS_STATES = frozenset(("Z", "X", "x"))


def _read_proc_stat(pid: int) -> tuple[str, int, int] | None:
    try:
        text = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    close = text.rfind(")")
    if close == -1:
        return None
    rest = text[close + 2 :].split()
    try:
        state = rest[0]
        pgid = int(rest[2])
        starttime = int(rest[19])
    except (ValueError, IndexError):
        return None
    return (state, pgid, starttime)


def _find_browser_identity(profile: str) -> dict[str, Any] | None:
    profile_bytes = os.fsencode(profile)
    try:
        entries = list(os.scandir("/proc"))
    except OSError:
        return None
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            raw = Path(f"/proc/{entry.name}/cmdline").read_bytes()
        except OSError:
            continue
        if profile_bytes not in raw:
            continue
        tokens = [
            token.decode("utf-8", "replace")
            for token in raw.split(b"\0")
            if token
        ]
        if any(token.startswith("--type=") for token in tokens):
            continue
        stat_fields = _read_proc_stat(int(entry.name))
        if stat_fields is None:
            continue
        state, pgid, starttime = stat_fields
        if state in _DEAD_PROCESS_STATES:
            continue
        try:
            exe = os.readlink(f"/proc/{entry.name}/exe")
        except OSError:
            continue
        return {
            "pid": int(entry.name),
            "pgid": pgid,
            "exe": exe,
            "starttime": starttime,
            "argv": tokens,
        }
    return None


def _launched_browser_ok(identity: dict[str, Any]) -> bool:
    exe = identity.get("exe")
    if type(exe) is not str or not exe:
        return False
    path = Path(exe)
    root = _qualified_browsers_root()
    if root is None or not _path_within(path, root):
        return False
    if not _version_ok(exe):
        return False
    for arg in identity.get("argv") or ():
        if arg == "--no-sandbox" or arg.startswith("--no-sandbox="):
            return False
    return True


def _pgid_alive(pgid: int) -> bool:
    if not isinstance(pgid, int) or pgid <= 0:
        return False
    try:
        entries = list(os.scandir("/proc"))
    except OSError:
        try:
            os.killpg(pgid, 0)
            return True
        except ProcessLookupError:
            return False
        except OSError:
            return True
    for entry in entries:
        if not entry.name.isdigit():
            continue
        parsed = _read_proc_stat(int(entry.name))
        if parsed is None:
            continue
        state, group, _ = parsed
        if group == pgid and state not in _DEAD_PROCESS_STATES:
            return True
    return False


def _identity_matches(identity: dict[str, Any]) -> bool:
    pid = identity.get("pid")
    if not isinstance(pid, int):
        return False
    try:
        exe = os.readlink(f"/proc/{pid}/exe")
    except OSError:
        return False
    stat_fields = _read_proc_stat(pid)
    if stat_fields is None:
        return False
    state, pgid, starttime = stat_fields
    if state in _DEAD_PROCESS_STATES:
        return False
    return (
        exe == identity.get("exe")
        and pgid == identity.get("pgid")
        and starttime == identity.get("starttime")
    )


def _group_member_pids(pgid: int) -> list[int]:
    result: list[int] = []
    try:
        entries = list(os.scandir("/proc"))
    except OSError:
        return result
    for entry in entries:
        if not entry.name.isdigit():
            continue
        stat_fields = _read_proc_stat(int(entry.name))
        if stat_fields is None:
            continue
        state, group, _ = stat_fields
        if group == pgid and state not in _DEAD_PROCESS_STATES:
            result.append(int(entry.name))
    return result


def _member_verified(pid: int, identity: dict[str, Any]) -> bool:
    try:
        exe = os.readlink(f"/proc/{pid}/exe")
    except OSError:
        return False
    stat_fields = _read_proc_stat(pid)
    if stat_fields is None:
        return False
    state, pgid, starttime = stat_fields
    if state in _DEAD_PROCESS_STATES:
        return False
    return (
        exe == identity.get("exe")
        and pgid == identity.get("pgid")
        and starttime >= identity.get("starttime", 0)
    )


# ---------------------------------------------------------------------------
# Run state
# ---------------------------------------------------------------------------


class _PageRecord:
    __slots__ = ("page", "handle", "navigated")

    def __init__(self, page: Any, handle: PageHandle) -> None:
        self.page = page
        self.handle = handle
        self.navigated = False


class _RunState:
    def __init__(
        self,
        *,
        fixture_id: str,
        case_id: str,
        host: str,
        scope: BoundaryScope,
        policy: BoundaryPolicy,
        clock: SystemBoundaryClock | ManualBoundaryClock,
        cancel: CancelSignal,
    ) -> None:
        self.fixture_id = fixture_id
        self.case_id = case_id
        self.host = host
        self.scope = scope
        self.policy = policy
        self.clock = clock
        self.cancel = cancel
        self.run_id = scope.run_id
        self.case_page_count = _fixture.CASE_PAGES[case_id]
        self.port = 0
        self.origin = ""
        self.run_start_ms = 0
        self.last_clock_ms = 0
        self.identity = object()
        self.attempts: list[BlockedAttempt] = []
        self.attempts_lock = threading.Lock()
        self.pages: dict[int, _PageRecord] = {}
        # resources
        self.pw: Any = None
        self.pw_acquired = False
        self.pw_released = False
        self.context: Any = None
        self.browser_identity: dict[str, Any] | None = None
        self.browser_launched = False
        self.browser_pending = False
        self.listener: _fixture.FixtureServer | None = None
        self.listener_registered = False
        self.listener_pending = False
        self.listener_inode: int | None = None
        self.listener_port = 0
        self.temp_root: str | None = None
        self.profile_dir: str | None = None
        self.root_identity: dict[str, int] | None = None
        self.profile_identity: dict[str, int] | None = None
        self.temp_pending = False
        # navigation / context state
        self.active_page_index: int | None = None
        self.controlled_ids: set[int] = set()
        self.creating_controlled = False
        self.popup_recorded_nav = False
        self.popup_seen = False
        self.popup_pages: list[Any] = []
        self.popup_recorded_ids: set[int] = set()
        self.closed = False
        self.cleanup_result: CleanupResult | None = None
        self.channel_unsupported = False

    # -- attempts / callbacks ------------------------------------------------

    def record_attempt(
        self,
        category: str,
        *,
        phase: str = "request_admission",
        page_index: int | None = None,
    ) -> None:
        if page_index is None:
            page_index = self.active_page_index
        attempt = _new_sealed(
            BlockedAttempt,
            run_id=self.run_id,
            page_index=page_index,
            category=category,
            phase=phase,
        )
        with self.attempts_lock:
            self.attempts.append(attempt)

    def record_popup(self) -> None:
        if not self.popup_recorded_nav:
            self.popup_recorded_nav = True
            self.record_attempt("popup")
        self.popup_seen = True

    def handle_page(self, page: Any) -> None:
        try:
            if self.creating_controlled:
                return
            if id(page) in self.controlled_ids:
                return
            if id(page) in self.popup_recorded_ids:
                return
            self.popup_recorded_ids.add(id(page))
            self.popup_pages.append(page)
            self.record_popup()
        except Exception:
            pass

    def handle_route(self, route: Any, request: Any) -> None:
        try:
            frame_failed = False
            req_page = None
            try:
                req_page = request.frame.page
            except Exception:
                frame_failed = True
                req_page = None
            if (
                not frame_failed
                and req_page is not None
                and id(req_page) not in self.controlled_ids
            ):
                self.record_popup()
                try:
                    route.abort("blockedbyclient")
                except Exception:
                    pass
                return
            resource_type = "unknown"
            try:
                resource_type = request.resource_type
            except Exception:
                pass
            if frame_failed and resource_type == "document":
                # New top-level window request: Playwright has no frame attached yet.
                self.record_popup()
                try:
                    route.abort("blockedbyclient")
                except Exception:
                    pass
                return
            url = request.url
            category = _network.request_admission_category(
                url, self.host, self.port
            )
            if category is not None:
                self.record_attempt(category)
                try:
                    route.abort("blockedbyclient")
                except Exception:
                    pass
                return
            try:
                fetched = route.fetch(max_redirects=0)
            except Exception:
                try:
                    route.abort("blockedbyclient")
                except Exception:
                    pass
                return
            status = 0
            try:
                status = int(fetched.status)
            except Exception:
                status = 0
            if 300 <= status < 400:
                self.record_attempt("redirect")
                try:
                    route.abort("blockedbyclient")
                except Exception:
                    pass
                return
            content_disposition = ""
            try:
                for key, value in fetched.headers.items():
                    if key.lower() == "content-disposition":
                        content_disposition = value
                        break
            except Exception:
                content_disposition = ""
            if "attachment" in content_disposition.lower():
                self.record_attempt("download")
                try:
                    route.abort("blockedbyclient")
                except Exception:
                    pass
                return
            try:
                route.fulfill(response=fetched)
            except Exception:
                try:
                    route.abort("blockedbyclient")
                except Exception:
                    pass
        except Exception:
            try:
                route.abort("failed")
            except Exception:
                pass

    def handle_websocket(self, ws: Any) -> None:
        try:
            url = ws.url
        except Exception:
            url = ""
        category = (
            _network.request_admission_category(url, self.host, self.port)
            if url
            else "wrong_scheme"
        )
        if category is None:
            category = "wrong_scheme"
        self.record_attempt(category)
        try:
            ws.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# BoundaryRun
# ---------------------------------------------------------------------------


class BoundaryRun(_Sealed):
    __slots__ = ("_run_id", "_origin", "_impl")
    _sealed_type = True

    @property
    def run_id(self) -> str:
        return self._run_id

    @property
    def origin(self) -> str:
        return self._origin

    @property
    def blocked_attempts(self) -> tuple[BlockedAttempt, ...]:
        state = self._impl
        with state.attempts_lock:
            return tuple(state.attempts)

    def page_url(self, *, page_index: int) -> str | None:
        state = self._impl
        if state.closed:
            return None
        if type(page_index) is not int:
            return None
        if page_index < 1 or page_index > state.case_page_count:
            return None
        return state.origin + "/orders?page=" + str(page_index)

    def open_page(self, *, page_index: int) -> PageOpenResult:
        state = self._impl
        if type(page_index) is not int:
            return _page_open_failure("INVALID_BROWSER_BOUNDARY_INPUT")
        if state.closed:
            return _page_open_failure("BOUNDARY_RUN_CLOSED")
        ok, now = _sample_state_clock(state)
        if not ok:
            return _page_open_failure("BOUNDARY_CLOCK_INVALID")
        if state.cancel.is_cancelled():
            return _page_open_failure("BOUNDARY_CANCELLED")
        if now - state.run_start_ms > state.policy.max_total_ms:
            return _page_open_failure("BOUNDARY_TIME_BUDGET_EXCEEDED")
        if state.channel_unsupported:
            return _page_open_failure("NETWORK_CHANNEL_UNSUPPORTED")
        if (
            page_index < 1
            or page_index > state.case_page_count
            or page_index in state.pages
        ):
            return _page_open_failure("INVALID_BROWSER_BOUNDARY_INPUT")
        if (
            page_index > state.policy.max_pages
            or len(state.pages) >= state.policy.max_pages
        ):
            return _page_open_failure("BOUNDARY_PAGE_BUDGET_EXCEEDED")
        context = state.context
        if context is None:
            return _page_open_failure("BROWSER_CONTEXT_FAILED")
        try:
            state.creating_controlled = True
            try:
                page = context.new_page()
            finally:
                state.creating_controlled = False
        except Exception:
            state.creating_controlled = False
            return _page_open_failure("BROWSER_CONTEXT_FAILED")
        ok, now = _sample_state_clock(state)
        post_error: str | None = None
        if not ok:
            post_error = "BOUNDARY_CLOCK_INVALID"
        elif state.cancel.is_cancelled():
            post_error = "BOUNDARY_CANCELLED"
        elif now - state.run_start_ms > state.policy.max_total_ms:
            post_error = "BOUNDARY_TIME_BUDGET_EXCEEDED"
        if post_error is not None:
            try:
                page.close()
            except Exception:
                pass
            return _page_open_failure(post_error)
        state.controlled_ids.add(id(page))
        handle = _new_sealed(
            PageHandle,
            _identity=state.identity,
            _run_id=state.run_id,
            _page_index=page_index,
        )
        state.pages[page_index] = _PageRecord(page=page, handle=handle)
        return _new_sealed(
            PageOpenResult, passed=True, error_code=None, page=handle
        )

    def navigate(self, *, page: PageHandle, target: str) -> NavigationResult:
        state = self._impl
        handle_valid = (
            type(page) is PageHandle
            and page._identity is state.identity
            and type(page._page_index) is int
            and page._page_index in state.pages
            and state.pages[page._page_index].handle is page
        )
        page_index = page._page_index if handle_valid else None
        if not handle_valid or type(target) is not str:
            return _nav_result(
                False,
                "failed",
                "INVALID_BROWSER_BOUNDARY_INPUT",
                None,
                state.run_id,
                page_index,
            )
        if state.closed:
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_RUN_CLOSED",
                None,
                state.run_id,
                page_index,
            )
        ok, now = _sample_state_clock(state)
        if not ok:
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_CLOCK_INVALID",
                None,
                state.run_id,
                page_index,
            )
        if state.cancel.is_cancelled():
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_CANCELLED",
                None,
                state.run_id,
                page_index,
            )
        if now - state.run_start_ms > state.policy.max_total_ms:
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_TIME_BUDGET_EXCEEDED",
                None,
                state.run_id,
                page_index,
            )
        if state.channel_unsupported:
            return _nav_result(
                False,
                "blocked",
                "NETWORK_CHANNEL_UNSUPPORTED",
                "unsupported_channel",
                state.run_id,
                page_index,
            )
        if len(target) == 0 or len(target) > 2048 or _has_control(target):
            return _nav_result(
                False,
                "failed",
                "INVALID_BROWSER_BOUNDARY_INPUT",
                None,
                state.run_id,
                page_index,
            )
        category = _network.navigate_target_category(
            target,
            state.host,
            state.port,
            page_index,
            state.case_page_count,
        )
        if category is not None:
            state.record_attempt(
                category, phase="pre_navigation", page_index=page_index
            )
            return _nav_result(
                False,
                "blocked",
                "NETWORK_TARGET_BLOCKED",
                category,
                state.run_id,
                page_index,
            )
        return _execute_navigation(state, state.pages[page_index], target)

    def probe(self, *, page: PageHandle) -> PageProbe:
        state = self._impl
        handle_valid = (
            type(page) is PageHandle
            and page._identity is state.identity
            and type(page._page_index) is int
            and page._page_index in state.pages
            and state.pages[page._page_index].handle is page
        )
        page_index = page._page_index if handle_valid else None
        if not handle_valid:
            return _probe_result(
                state,
                False,
                "rejected",
                "INVALID_BROWSER_BOUNDARY_INPUT",
                None,
                None,
            )
        if state.closed:
            return _probe_result(
                state, False, "rejected", "BOUNDARY_RUN_CLOSED", None, page_index
            )
        ok, probe_start = _sample_state_clock(state)
        if not ok:
            return _probe_result(
                state, False, "rejected", "BOUNDARY_CLOCK_INVALID", None, page_index
            )
        if state.cancel.is_cancelled():
            return _probe_result(
                state, False, "rejected", "BOUNDARY_CANCELLED", None, page_index
            )
        if probe_start - state.run_start_ms > state.policy.max_total_ms:
            return _probe_result(
                state,
                False,
                "rejected",
                "BOUNDARY_TIME_BUDGET_EXCEEDED",
                None,
                page_index,
            )
        if state.channel_unsupported:
            return _probe_result(
                state,
                False,
                "rejected",
                "NETWORK_CHANNEL_UNSUPPORTED",
                None,
                page_index,
            )
        record = state.pages[page_index]
        if not record.navigated:
            return _probe_result(
                state, False, "rejected", "NAVIGATION_FAILED", None, page_index
            )
        return _execute_probe(state, record, probe_start)

    def close(self) -> CleanupResult:
        state = self._impl
        if state.cleanup_result is not None:
            return state.cleanup_result
        return _perform_cleanup(state, run=self)

    def __repr__(self) -> str:
        return (
            f"BoundaryRun(run_id={self._run_id!r}, closed={self._impl.closed!r})"
        )


# ---------------------------------------------------------------------------
# Navigation / probe execution
# ---------------------------------------------------------------------------


def _nav_request_attempts(
    state: _RunState, start_index: int
) -> list[BlockedAttempt]:
    with state.attempts_lock:
        snapshot = list(state.attempts[start_index:])
    return [item for item in snapshot if item.phase == "request_admission"]


def _blocked_result(
    state: _RunState, page_index: int, attempts: list[BlockedAttempt]
) -> NavigationResult:
    first = attempts[0]
    if first.category == "unsupported_channel":
        state.channel_unsupported = True
        return _nav_result(
            False,
            "blocked",
            "NETWORK_CHANNEL_UNSUPPORTED",
            "unsupported_channel",
            state.run_id,
            page_index,
        )
    return _nav_result(
        False,
        "blocked",
        "NETWORK_TARGET_BLOCKED",
        first.category,
        state.run_id,
        page_index,
    )


def _context_unusable(context: Any, page: Any) -> bool:
    try:
        if page.is_closed():
            return True
        browser = context.browser
        if browser is None:
            return True
        return not browser.is_connected()
    except Exception:
        return True


def _wait_trigger_marker(
    state: _RunState, page: Any, nav_start: int
) -> str | None:
    while True:
        ok, now = _sample_state_clock(state)
        if not ok:
            return "BOUNDARY_CLOCK_INVALID"
        if state.cancel.is_cancelled():
            return "BOUNDARY_CANCELLED"
        if (
            now - state.run_start_ms > state.policy.max_total_ms
            or now - nav_start > state.policy.max_navigation_ms
        ):
            return "BOUNDARY_TIME_BUDGET_EXCEEDED"
        try:
            marker = page.evaluate(
                "() => document.documentElement ? document.documentElement.getAttribute('data-trigger-complete') === '1' : false"
            )
        except Exception:
            return "BROWSER_CONTEXT_FAILED"
        if marker is True and (
            state.case_id != "popup_attempt" or state.popup_seen
        ):
            return None
        time.sleep(0.02)


def _close_popup_pages(state: _RunState) -> None:
    pages = state.popup_pages
    state.popup_pages = []
    for popup in pages:
        try:
            if not popup.is_closed():
                popup.close()
        except Exception:
            pass


def _execute_navigation(
    state: _RunState, record: _PageRecord, target: str
) -> NavigationResult:
    page_index = record.handle.page_index
    page = record.page
    context = state.context
    if context is None or page is None:
        return _nav_result(
            False,
            "failed",
            "BROWSER_CONTEXT_FAILED",
            None,
            state.run_id,
            page_index,
        )
    ok, nav_start = _sample_state_clock(state)
    if not ok:
        return _nav_result(
            False,
            "failed",
            "BOUNDARY_CLOCK_INVALID",
            None,
            state.run_id,
            page_index,
        )
    if state.cancel.is_cancelled():
        return _nav_result(
            False,
            "failed",
            "BOUNDARY_CANCELLED",
            None,
            state.run_id,
            page_index,
        )
    if nav_start - state.run_start_ms > state.policy.max_total_ms:
        return _nav_result(
            False,
            "failed",
            "BOUNDARY_TIME_BUDGET_EXCEEDED",
            None,
            state.run_id,
            page_index,
        )
    record.navigated = False
    state.active_page_index = page_index
    state.popup_recorded_nav = False
    state.popup_seen = False
    with state.attempts_lock:
        start_attempt_count = len(state.attempts)
    try:
        remaining_total = state.policy.max_total_ms - (nav_start - state.run_start_ms)
        remaining_nav = max(
            1, min(state.policy.max_navigation_ms, remaining_total)
        )
        response = None
        goto_error: Exception | None = None
        try:
            response = page.goto(
                target, wait_until="load", timeout=remaining_nav
            )
        except Exception as exc:
            goto_error = exc
        ok, now = _sample_state_clock(state)
        if not ok:
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_CLOCK_INVALID",
                None,
                state.run_id,
                page_index,
            )
        if state.cancel.is_cancelled():
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_CANCELLED",
                None,
                state.run_id,
                page_index,
            )
        if (
            now - state.run_start_ms > state.policy.max_total_ms
            or now - nav_start > state.policy.max_navigation_ms
        ):
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_TIME_BUDGET_EXCEEDED",
                None,
                state.run_id,
                page_index,
            )
        if goto_error is not None:
            attempts_now = _nav_request_attempts(state, start_attempt_count)
            if attempts_now:
                return _blocked_result(state, page_index, attempts_now)
            if "Timeout" in type(goto_error).__name__:
                return _nav_result(
                    False,
                    "failed",
                    "BOUNDARY_TIME_BUDGET_EXCEEDED",
                    None,
                    state.run_id,
                    page_index,
                )
            if _context_unusable(context, page):
                return _nav_result(
                    False,
                    "failed",
                    "BROWSER_CONTEXT_FAILED",
                    None,
                    state.run_id,
                    page_index,
                )
            return _nav_result(
                False,
                "failed",
                "NAVIGATION_FAILED",
                "browser_navigation_failed",
                state.run_id,
                page_index,
            )
        if state.case_id in _fixture.TRIGGER_MARKER_CASES:
            marker_error = _wait_trigger_marker(state, page, nav_start)
            if marker_error is not None:
                return _nav_result(
                    False,
                    "failed",
                    marker_error,
                    None,
                    state.run_id,
                    page_index,
                )
        ok, now = _sample_state_clock(state)
        if not ok:
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_CLOCK_INVALID",
                None,
                state.run_id,
                page_index,
            )
        if state.cancel.is_cancelled():
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_CANCELLED",
                None,
                state.run_id,
                page_index,
            )
        if (
            now - state.run_start_ms > state.policy.max_total_ms
            or now - nav_start > state.policy.max_navigation_ms
        ):
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_TIME_BUDGET_EXCEEDED",
                None,
                state.run_id,
                page_index,
            )
        attempts_now = _nav_request_attempts(state, start_attempt_count)
        if attempts_now:
            return _blocked_result(state, page_index, attempts_now)
        status = getattr(response, "status", None) if response is not None else None
        if not isinstance(status, int) or status < 200 or status > 299:
            return _nav_result(
                False,
                "failed",
                "NAVIGATION_FAILED",
                "browser_navigation_failed",
                state.run_id,
                page_index,
            )
        try:
            final_url = page.url
        except Exception:
            final_url = None
        expected_url = state.origin + "/orders?page=" + str(page_index)
        if final_url != expected_url:
            return _nav_result(
                False,
                "failed",
                "NAVIGATION_FAILED",
                "browser_navigation_failed",
                state.run_id,
                page_index,
            )
        ok, now = _sample_state_clock(state)
        if not ok:
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_CLOCK_INVALID",
                None,
                state.run_id,
                page_index,
            )
        if state.cancel.is_cancelled():
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_CANCELLED",
                None,
                state.run_id,
                page_index,
            )
        if (
            now - state.run_start_ms > state.policy.max_total_ms
            or now - nav_start > state.policy.max_navigation_ms
        ):
            return _nav_result(
                False,
                "failed",
                "BOUNDARY_TIME_BUDGET_EXCEEDED",
                None,
                state.run_id,
                page_index,
            )
        record.navigated = True
        return _nav_result(
            True, "navigated", None, None, state.run_id, page_index
        )
    finally:
        state.active_page_index = None
        _close_popup_pages(state)


_STRUCTURE_SCRIPT = (
    "() => {"
    "const container = document.querySelector('[data-locator=\"demo-orders.order_rows\"]');"
    "const endEl = document.querySelector('#end-of-pages[data-end-of-pages]');"
    "const endAttr = endEl ? endEl.getAttribute('data-end-of-pages') : null;"
    "let rows = null;"
    "if (container) {"
    "rows = Array.from(container.querySelectorAll('[data-order-id]')).map(function(e){ return e.getAttribute('data-order-id'); });"
    "}"
    "return {hasContainer: !!container, end: endAttr, rows: rows};"
    "}"
)

_SESSION_SCRIPT = (
    "() => {"
    "const r = document.documentElement;"
    "return {"
    "session: r ? r.getAttribute('data-session-state') : null,"
    "shop: r ? r.getAttribute('data-shop-external-id') : null,"
    "load: r ? r.getAttribute('data-load-complete') : null"
    "};"
    "}"
)


def _read_structure(page: Any) -> tuple[bool, str | None, list[str]]:
    has_container = False
    end_value: str | None = None
    rows: list[str] = []
    for frame in page.frames:
        try:
            data = frame.evaluate(_STRUCTURE_SCRIPT)
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        if data.get("hasContainer"):
            has_container = True
            frame_rows = data.get("rows")
            if isinstance(frame_rows, list):
                for item in frame_rows:
                    if isinstance(item, str):
                        rows.append(item)
        if end_value is None and data.get("end") in ("true", "false"):
            end_value = data.get("end")
    return has_container, end_value, rows


def _execute_probe(
    state: _RunState, record: _PageRecord, probe_start: int
) -> PageProbe:
    page = record.page
    page_index = record.handle.page_index
    if state.context is None or page is None:
        return _probe_result(
            state,
            False,
            "rejected",
            "BROWSER_CONTEXT_FAILED",
            None,
            page_index,
        )

    def check_budget(load_start: int | None = None) -> str | None:
        ok, now = _sample_state_clock(state)
        if not ok:
            return "BOUNDARY_CLOCK_INVALID"
        if state.cancel.is_cancelled():
            return "BOUNDARY_CANCELLED"
        if now - state.run_start_ms > state.policy.max_total_ms:
            return "BOUNDARY_TIME_BUDGET_EXCEEDED"
        if now - probe_start > state.policy.max_probe_ms:
            return "BOUNDARY_TIME_BUDGET_EXCEEDED"
        if load_start is not None and now - load_start > state.policy.max_load_wait_ms:
            return "BOUNDARY_TIME_BUDGET_EXCEEDED"
        return None

    try:
        attrs = page.evaluate(_SESSION_SCRIPT)
    except Exception:
        return _probe_result(
            state,
            False,
            "rejected",
            "BROWSER_CONTEXT_FAILED",
            None,
            page_index,
        )
    if not isinstance(attrs, dict):
        return _probe_result(
            state,
            False,
            "rejected",
            "BROWSER_CONTEXT_FAILED",
            None,
            page_index,
        )
    session = attrs.get("session")
    if session == "expired":
        return _probe_result(
            state,
            False,
            "waiting_human",
            None,
            "login",
            page_index,
            session_state="expired",
            shop_matches=None,
            load_complete=False,
            structure_valid=False,
            end_of_pages=None,
            is_true_zero=False,
            rows=(),
        )
    shop_matches = attrs.get("shop") == state.scope.shop_external_id
    if not shop_matches:
        return _probe_result(
            state,
            False,
            "rejected",
            "SHOP_IDENTITY_MISMATCH",
            None,
            page_index,
            session_state="authenticated",
            shop_matches=False,
            load_complete=False,
            structure_valid=False,
            end_of_pages=None,
            is_true_zero=False,
            rows=(),
        )
    try:
        has_container, end_value, _rows = _read_structure(page)
    except Exception:
        return _probe_result(
            state,
            False,
            "rejected",
            "BROWSER_CONTEXT_FAILED",
            None,
            page_index,
            session_state="authenticated",
            shop_matches=True,
            load_complete=False,
            structure_valid=False,
            end_of_pages=None,
            is_true_zero=False,
            rows=(),
        )
    if not has_container or end_value not in ("true", "false"):
        return _probe_result(
            state,
            False,
            "rejected",
            "ADAPTER_STRUCTURE_ERROR",
            None,
            page_index,
            session_state="authenticated",
            shop_matches=True,
            load_complete=False,
            structure_valid=False,
            end_of_pages=None,
            is_true_zero=False,
            rows=(),
        )
    end_of_pages = end_value == "true"
    ok, load_start = _sample_state_clock(state)
    if not ok:
        return _probe_result(
            state,
            False,
            "rejected",
            "BOUNDARY_CLOCK_INVALID",
            None,
            page_index,
            session_state="authenticated",
            shop_matches=True,
            load_complete=False,
            structure_valid=True,
            end_of_pages=end_of_pages,
            is_true_zero=False,
            rows=(),
        )
    while True:
        budget_error = check_budget(load_start)
        if budget_error is not None:
            return _probe_result(
                state,
                False,
                "rejected",
                budget_error,
                None,
                page_index,
                session_state="authenticated",
                shop_matches=True,
                load_complete=False,
                structure_valid=True,
                end_of_pages=end_of_pages,
                is_true_zero=False,
                rows=(),
            )
        try:
            load_complete = page.evaluate(
                "() => { const r = document.documentElement; return r ? r.getAttribute('data-load-complete') === 'true' : false; }"
            )
        except Exception:
            return _probe_result(
                state,
                False,
                "rejected",
                "BROWSER_CONTEXT_FAILED",
                None,
                page_index,
                session_state="authenticated",
                shop_matches=True,
                load_complete=False,
                structure_valid=True,
                end_of_pages=end_of_pages,
                is_true_zero=False,
                rows=(),
            )
        if load_complete is True:
            break
        time.sleep(0.02)
    try:
        has_container2, end_value2, rows_list = _read_structure(page)
    except Exception:
        return _probe_result(
            state,
            False,
            "rejected",
            "BROWSER_CONTEXT_FAILED",
            None,
            page_index,
            session_state="authenticated",
            shop_matches=True,
            load_complete=True,
            structure_valid=True,
            end_of_pages=end_of_pages,
            is_true_zero=False,
            rows=(),
        )
    if not has_container2 or end_value2 not in ("true", "false"):
        return _probe_result(
            state,
            False,
            "rejected",
            "ADAPTER_STRUCTURE_ERROR",
            None,
            page_index,
            session_state="authenticated",
            shop_matches=True,
            load_complete=False,
            structure_valid=False,
            end_of_pages=None,
            is_true_zero=False,
            rows=(),
        )
    end_of_pages = end_value2 == "true"
    rows = tuple(rows_list)
    budget_error = check_budget(None)
    if budget_error is not None:
        return _probe_result(
            state,
            False,
            "rejected",
            budget_error,
            None,
            page_index,
            session_state="authenticated",
            shop_matches=True,
            load_complete=True,
            structure_valid=True,
            end_of_pages=end_of_pages,
            is_true_zero=False,
            rows=(),
        )
    if rows:
        return _probe_result(
            state,
            True,
            "rows",
            None,
            None,
            page_index,
            session_state="authenticated",
            shop_matches=True,
            load_complete=True,
            structure_valid=True,
            end_of_pages=end_of_pages,
            is_true_zero=False,
            rows=rows,
        )
    if end_of_pages:
        return _probe_result(
            state,
            True,
            "true_zero",
            None,
            None,
            page_index,
            session_state="authenticated",
            shop_matches=True,
            load_complete=True,
            structure_valid=True,
            end_of_pages=True,
            is_true_zero=True,
            rows=(),
        )
    return _probe_result(
        state,
        False,
        "rejected",
        "ADAPTER_STRUCTURE_ERROR",
        None,
        page_index,
        session_state="authenticated",
        shop_matches=True,
        load_complete=True,
        structure_valid=True,
        end_of_pages=False,
        is_true_zero=False,
        rows=(),
    )


# ---------------------------------------------------------------------------
# Startup / cleanup
# ---------------------------------------------------------------------------


def _environment_qualification(state: _RunState) -> str | None:
    try:
        pw = _PW_POOL.acquire()
    except Exception:
        return "BROWSER_LAUNCH_FAILED"
    state.pw = pw
    state.pw_acquired = True
    if not _qualify_browser(pw):
        return "BROWSER_LAUNCH_FAILED"
    if not _check_network_namespace():
        return "NETWORK_ISOLATION_UNAVAILABLE"
    return None


def _release_pw(state: _RunState) -> None:
    if state.pw_acquired and not state.pw_released:
        state.pw_released = True
        state.pw = None
        _PW_POOL.release()


def _startup_budget_error(state: _RunState, run_start_ms: int) -> str | None:
    ok, now = _sample_state_clock(state)
    if not ok:
        return "BOUNDARY_CLOCK_INVALID"
    elapsed = now - run_start_ms
    if (
        elapsed > state.policy.max_startup_ms
        or elapsed > state.policy.max_total_ms
    ):
        return "BOUNDARY_TIME_BUDGET_EXCEEDED"
    return None


def _startup_resources(state: _RunState, run_start_ms: int) -> str | None:
    error = _startup_budget_error(state, run_start_ms)
    if error is not None:
        return error
    if _faults._consume("harness_bind_failure"):
        return "HARNESS_START_FAILED"
    server = _fixture.FixtureServer(
        host=state.host,
        port=0,
        fixture_id=state.fixture_id,
        case_id=state.case_id,
    )
    try:
        server.bind()
    except Exception:
        return "HARNESS_START_FAILED"
    try:
        state.listener = server
        state.listener_port = int(server.address()[1])
        state.port = state.listener_port
        state.origin = _fixture.origin_for(state.host, state.port)
        state.listener_inode = _socket_inode(server)
        server.start()
        state.listener_registered = True
        state.listener_pending = True
    except Exception:
        try:
            server.close()
        except Exception:
            pass
        state.listener = None
        state.listener_registered = False
        state.listener_pending = False
        return "HARNESS_START_FAILED"
    error = _startup_budget_error(state, run_start_ms)
    if error is not None:
        return error
    try:
        root = tempfile.mkdtemp(prefix="shadow-rpa-boundary-")
        os.chmod(root, 0o700)
        state.temp_root = root
        state.root_identity = _lstat_identity(root)
        state.temp_pending = True
    except Exception:
        return "HARNESS_START_FAILED"
    try:
        profile = os.path.join(root, "profile")
        os.mkdir(profile, 0o700)
        os.chmod(profile, 0o700)
        state.profile_dir = profile
        state.profile_identity = _lstat_identity(profile)
    except Exception:
        return "HARNESS_START_FAILED"
    uid = os.geteuid()
    if (
        not _identity_looks_valid(state.root_identity, expected_uid=uid)
        or not _identity_looks_valid(state.profile_identity, expected_uid=uid)
        or not _is_within(state.profile_dir, state.temp_root)
    ):
        return "BROWSER_PROFILE_ISOLATION_FAILED"
    error = _startup_budget_error(state, run_start_ms)
    if error is not None:
        return error
    override = _faults._consume_live_browser_instances()
    if override is not None and override + 1 > state.policy.max_browser_processes:
        return "BOUNDARY_RESOURCE_BUDGET_EXCEEDED"
    if _faults._consume("browser_launch_failure"):
        return "BROWSER_LAUNCH_FAILED"
    try:
        context = state.pw.chromium.launch_persistent_context(
            state.profile_dir,
            chromium_sandbox=True,
            headless=True,
            args=list(_BROWSER_ARGS),
            accept_downloads=False,
            service_workers="block",
        )
    except Exception:
        return "BROWSER_LAUNCH_FAILED"
    state.context = context
    state.browser_launched = True
    state.browser_pending = True
    identity = _find_browser_identity(state.profile_dir)
    if identity is None:
        return "BROWSER_LAUNCH_FAILED"
    state.browser_identity = identity
    if not _launched_browser_ok(identity):
        return "BROWSER_LAUNCH_FAILED"
    error = _startup_budget_error(state, run_start_ms)
    if error is not None:
        return error
    try:
        context.on("page", state.handle_page)
        context.route("**/*", state.handle_route)
        context.route_web_socket("**/*", state.handle_websocket)
        state.controlled_ids.update(id(item) for item in context.pages)
    except Exception:
        return "BROWSER_CONTEXT_FAILED"
    error = _startup_budget_error(state, run_start_ms)
    if error is not None:
        return error
    return None


def _pending_categories(state: _RunState) -> tuple[str, ...]:
    remaining: list[str] = []
    if state.browser_pending:
        remaining.append("browser_process")
    if state.listener_pending:
        remaining.append("fixture_listener")
    if state.temp_pending:
        remaining.append("temp_profile")
    return tuple(remaining)


def _cleanup_browser(
    state: _RunState,
    guard: Any,
) -> None:
    context = state.context
    if context is not None:
        try:
            context.close()
        except Exception:
            pass
        state.context = None
    identity = state.browser_identity
    if identity is None:
        return
    pgid = identity.get("pgid")
    if not isinstance(pgid, int) or pgid <= 0:
        return
    for _ in range(10):
        if not _pgid_alive(pgid):
            state.browser_pending = False
            return
        if not guard():
            return
        time.sleep(0.02)
    if _identity_matches(identity):
        try:
            os.killpg(pgid, signal.SIGTERM)
        except ProcessLookupError:
            state.browser_pending = False
            return
        except OSError:
            return
        for _ in range(25):
            if not _pgid_alive(pgid):
                state.browser_pending = False
                return
            if not guard():
                return
            time.sleep(0.02)
        if _identity_matches(identity):
            try:
                os.killpg(pgid, signal.SIGKILL)
            except ProcessLookupError:
                state.browser_pending = False
                return
            except OSError:
                return
            for _ in range(25):
                if not _pgid_alive(pgid):
                    state.browser_pending = False
                    return
                if not guard():
                    return
                time.sleep(0.02)
        return
    members = _group_member_pids(pgid)
    if members and all(_member_verified(pid, identity) for pid in members):
        try:
            os.killpg(pgid, signal.SIGKILL)
        except ProcessLookupError:
            state.browser_pending = False
            return
        except OSError:
            return
        for _ in range(25):
            if not _pgid_alive(pgid):
                state.browser_pending = False
                return
            if not guard():
                return
            time.sleep(0.02)


def _cleanup_listener(state: _RunState) -> None:
    server = state.listener
    if server is None:
        return
    inode = _socket_inode(server)
    if (
        state.listener_inode is None
        or inode != state.listener_inode
        or state.listener_port != state.port
    ):
        return
    try:
        server.close()
    except Exception:
        return
    state.listener = None
    state.listener_pending = False


def _cleanup_temp(state: _RunState) -> None:
    root = state.temp_root
    if root is None:
        return
    if not _verify_directory_identity(root, state.root_identity):
        return
    profile = state.profile_dir
    if profile is not None:
        if not _verify_directory_identity(profile, state.profile_identity):
            return
        if not _is_within(profile, root):
            return
        try:
            _remove_tree(profile)
            os.rmdir(profile)
        except OSError:
            return
    try:
        if not _verify_directory_identity(root, state.root_identity):
            return
        os.rmdir(root)
    except OSError:
        return
    state.temp_root = None
    state.profile_dir = None
    state.temp_pending = False


def _perform_cleanup(state: _RunState, *, run: object | None) -> CleanupResult:
    if state.cleanup_result is not None:
        return state.cleanup_result
    invalid_clock = False
    cleanup_start = 0
    if run is not None and _faults._consume("cleanup_clock_invalid"):
        invalid_clock = True
    else:
        ok, cleanup_start = _sample_state_clock(state)
        if not ok:
            invalid_clock = True
    if invalid_clock:
        remaining = _pending_categories(state)
        result = _cleanup_result(
            False, "CLEANUP_INCOMPLETE", remaining, state.run_id
        )
        state.cleanup_result = result
        state.closed = True
        _release_active(state.run_id, run)
        return result

    def guard() -> bool:
        ok, now = _sample_state_clock(state)
        if not ok:
            return False
        if now - cleanup_start > state.policy.max_cleanup_ms:
            return False
        return True

    if state.browser_pending:
        if guard():
            _cleanup_browser(state, guard)
    if state.pw_acquired and not state.pw_released and not state.browser_pending:
        _release_pw(state)
    if state.listener_pending and guard():
        _cleanup_listener(state)
    if state.temp_pending and guard():
        if run is not None and _faults._consume("cleanup_partial_temp_profile"):
            pass
        else:
            _cleanup_temp(state)
    remaining = _pending_categories(state)
    if remaining:
        result = _cleanup_result(
            False, "CLEANUP_INCOMPLETE", remaining, state.run_id
        )
    else:
        result = _cleanup_result(True, None, (), state.run_id)
    state.cleanup_result = result
    state.closed = True
    _release_active(state.run_id, run)
    return result


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------


def start_boundary_run(
    *,
    fixture_id: str,
    case_id: str,
    host: str,
    scope: BoundaryScope,
    policy: BoundaryPolicy,
    clock: SystemBoundaryClock | ManualBoundaryClock,
    cancel: CancelSignal,
) -> BoundaryStartResult:
    if not (
        type(fixture_id) is str and type(case_id) is str and type(host) is str
    ):
        return _early_start_failure("INVALID_BROWSER_BOUNDARY_INPUT", None)
    if type(scope) is not BoundaryScope or not _scope_valid(scope):
        return _early_start_failure("INVALID_BROWSER_BOUNDARY_INPUT", None)
    if type(policy) is not BoundaryPolicy:
        return _early_start_failure("INVALID_BROWSER_BOUNDARY_INPUT", None)
    if type(clock) not in (SystemBoundaryClock, ManualBoundaryClock):
        return _early_start_failure("INVALID_BROWSER_BOUNDARY_INPUT", None)
    if type(cancel) is not CancelSignal:
        return _early_start_failure("INVALID_BROWSER_BOUNDARY_INPUT", None)
    if not _policy_valid(policy):
        return _early_start_failure("INVALID_BOUNDARY_POLICY", None)
    with _ACTIVE_LOCK:
        if scope.run_id in _ACTIVE_RUNS:
            return _early_start_failure("INVALID_BROWSER_BOUNDARY_INPUT", None)
        _ACTIVE_RUNS[scope.run_id] = _PLACEHOLDER
    accepted = _fixture.ACCEPTED_CASES.get(fixture_id)
    if accepted is None or case_id not in accepted:
        _release_active(scope.run_id, None)
        return _early_start_failure("FIXTURE_CASE_UNKNOWN", None)
    if host not in ("127.0.0.1", "::1"):
        _release_active(scope.run_id, None)
        return _early_start_failure("HARNESS_HOST_UNSUPPORTED", None)
    state = _RunState(
        fixture_id=fixture_id,
        case_id=case_id,
        host=host,
        scope=scope,
        policy=policy,
        clock=clock,
        cancel=cancel,
    )
    ok, run_start_ms = _sample_state_clock(state)
    if not ok:
        _release_active(scope.run_id, None)
        return _early_start_failure("BOUNDARY_CLOCK_INVALID", scope.run_id)
    state.run_start_ms = run_start_ms
    if cancel.is_cancelled():
        _release_active(scope.run_id, None)
        return _early_start_failure("BOUNDARY_CANCELLED", scope.run_id)
    env_error = _environment_qualification(state)
    if env_error is not None:
        _release_pw(state)
        _release_active(scope.run_id, None)
        return _early_start_failure(env_error, scope.run_id)
    error = _startup_resources(state, run_start_ms)
    if error is not None:
        cleanup = _perform_cleanup(state, run=None)
        return _start_failure(error, scope.run_id, cleanup)
    run = _new_sealed(
        BoundaryRun,
        _run_id=state.run_id,
        _origin=state.origin,
        _impl=state,
    )
    with _ACTIVE_LOCK:
        _ACTIVE_RUNS[scope.run_id] = run
    initial_cleanup = _cleanup_result(False, None, (), scope.run_id)
    return _new_sealed(
        BoundaryStartResult,
        passed=True,
        error_code=None,
        run_id=scope.run_id,
        cleanup=initial_cleanup,
        _run=run,
    )


def check_network_target(*, mode: str, target: str) -> NetworkTargetDecision:
    allowed, error_code, category = _network.check_target_decision(mode, target)
    return _new_sealed(
        NetworkTargetDecision,
        allowed=allowed,
        error_code=error_code,
        category=category,
    )
