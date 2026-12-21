"""Test-only deterministic fault injection seam for the M1 browser boundary.

Private module (ADR-0048 section 3). It is not part of the public boundary API
and must not be exported from ``shadow_rpa.browser``. Faults are one-shot and
only take effect when explicitly armed by a test.
"""
from __future__ import annotations

import threading

__all__ = ["arm_fault", "clear_faults"]

_ALLOWED_FAULTS = frozenset(
    {
        "harness_bind_failure",
        "browser_launch_failure",
        "live_browser_instances",
        "cleanup_partial_temp_profile",
        "cleanup_clock_invalid",
    }
)

_LOCK = threading.Lock()
_ARMED: set[str] = set()
_LIVE_BROWSER_INSTANCES: int | None = None


def _require_native_int(value: object, label: str) -> int:
    if type(value) is not int:
        raise TypeError(f"{label} must be a native int")
    return value


def arm_fault(name: str, *, count: int = 1) -> None:
    """Arm one one-shot fault for the next matching boundary call."""
    if type(name) is not str:
        raise TypeError("fault name must be a native str")
    if name not in _ALLOWED_FAULTS:
        raise ValueError("unknown fault name")
    count_value = _require_native_int(count, "count")
    if count_value < 1:
        raise ValueError("count must be >= 1")
    global _LIVE_BROWSER_INSTANCES
    with _LOCK:
        if name == "live_browser_instances":
            _LIVE_BROWSER_INSTANCES = count_value
        else:
            _ARMED.add(name)


def clear_faults() -> None:
    """Clear every armed fault."""
    global _LIVE_BROWSER_INSTANCES
    with _LOCK:
        _ARMED.clear()
        _LIVE_BROWSER_INSTANCES = None


def _consume(name: str) -> bool:
    """Consume a one-shot boolean fault (internal use only)."""
    with _LOCK:
        if name in _ARMED:
            _ARMED.discard(name)
            return True
        return False


def _consume_live_browser_instances() -> int | None:
    """Consume the one-shot live browser instance override (internal use only)."""
    global _LIVE_BROWSER_INSTANCES
    with _LOCK:
        value = _LIVE_BROWSER_INSTANCES
        _LIVE_BROWSER_INSTANCES = None
        return value
