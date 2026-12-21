"""M1 bounded order collection and standard mapping public module (ADR-0049 r3).

Only the 5 names in ``__all__`` are public. The collection layer drives an
already-started ``BoundaryRun``, matches browser-observed row ids to immutable
source rows, applies the verified order normalization and enforces page,
record and total-time budgets. It never closes the run, never logs and never
echoes raw source values, URLs, paths or exception text.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any

from shadow_rpa.browser.boundary import (
    BoundaryRun,
    CancelSignal,
    ManualBoundaryClock,
    PageHandle,
    PageProbe,
    SystemBoundaryClock,
)
from shadow_rpa.domain.common import FieldIssue, InvalidInput
from shadow_rpa.domain.orders import CanonicalOrder, RecordScope, normalize_order

__all__ = [
    "CollectionBudget",
    "CollectionRequest",
    "SourceRows",
    "CollectionResult",
    "collect_bounded_orders",
]

_ALLOWED_FIXTURE = "controlled-orders-v1"
_ALLOWED_CASES = frozenset(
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

_MAPPED_BOUNDARY_ERRORS = {
    "BOUNDARY_CANCELLED": ("canceled", "COLLECTION_CANCELLED"),
    "BOUNDARY_CLOCK_INVALID": ("failed", "COLLECTION_CLOCK_INVALID"),
    "BOUNDARY_TIME_BUDGET_EXCEEDED": ("failed", "COLLECTION_TIME_BUDGET_EXCEEDED"),
    "BOUNDARY_PAGE_BUDGET_EXCEEDED": ("failed", "PAGE_LIMIT_EXCEEDED"),
}
_PASSTHROUGH_BOUNDARY_ERRORS = frozenset(
    {
        "ADAPTER_STRUCTURE_ERROR",
        "NETWORK_TARGET_BLOCKED",
        "NAVIGATION_FAILED",
        "NETWORK_CHANNEL_UNSUPPORTED",
        "BOUNDARY_RUN_CLOSED",
        "INVALID_BROWSER_BOUNDARY_INPUT",
        "BROWSER_CONTEXT_FAILED",
    }
)


class _SealedMeta(type):
    def __new__(mcls, name, bases, namespace, **kwargs):
        for base in bases:
            if base.__dict__.get("_sealed_type", False):
                raise TypeError(f"{name} cannot be subclassed")
        return super().__new__(mcls, name, bases, namespace, **kwargs)

    def __call__(cls, *args, **kwargs):
        raise TypeError(f"{cls.__name__} cannot be constructed directly")


class _Sealed(metaclass=_SealedMeta):
    __slots__ = ()

    def __new__(cls, *args, **kwargs):
        raise TypeError(f"{cls.__name__} cannot be constructed directly")

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    def __copy__(self):
        raise TypeError(f"{type(self).__name__} cannot be copied")

    def __deepcopy__(self, memo):
        raise TypeError(f"{type(self).__name__} cannot be copied")

    def __replace__(self, **changes):
        raise TypeError(f"{type(self).__name__} cannot be replaced")

    def __reduce__(self):
        raise TypeError(f"{type(self).__name__} cannot be serialized")

    def __reduce_ex__(self, protocol):
        raise TypeError(f"{type(self).__name__} cannot be serialized")


def _new_sealed(cls, **values):
    instance = object.__new__(cls)
    for name, value in values.items():
        object.__setattr__(instance, name, value)
    return instance


@dataclass(frozen=True, slots=True, kw_only=True)
class CollectionBudget:
    max_pages: int
    max_records: int
    max_total_ms: int

    def __post_init__(self) -> None:
        for name in ("max_pages", "max_records", "max_total_ms"):
            value = getattr(self, name)
            if type(value) is not int:
                raise TypeError(f"{name} must be a native int")
        if not 1 <= self.max_pages <= 100:
            raise ValueError("max_pages must be in 1..100")
        if not 1 <= self.max_records <= 10000:
            raise ValueError("max_records must be in 1..10000")
        if not 1 <= self.max_total_ms <= 300000:
            raise ValueError("max_total_ms must be in 1..300000")


@dataclass(frozen=True, slots=True, kw_only=True)
class CollectionRequest:
    fixture_id: str
    case_id: str
    scope: RecordScope
    budget: CollectionBudget

    def __post_init__(self) -> None:
        if type(self.fixture_id) is not str:
            raise TypeError("fixture_id must be a native str")
        if type(self.case_id) is not str:
            raise TypeError("case_id must be a native str")
        if type(self.scope) is not RecordScope:
            raise TypeError("scope must be an exact RecordScope")
        if type(self.budget) is not CollectionBudget:
            raise TypeError("budget must be an exact CollectionBudget")


def _freeze_value(value: object) -> object:
    if value is None or type(value) in (bool, int, float, str):
        return value
    if type(value) is dict:
        frozen: dict[str, object] = {}
        for key, item in value.items():
            if type(key) is not str:
                raise TypeError("mapping keys must be native str")
            frozen[key] = _freeze_value(item)
        return MappingProxyType(frozen)
    if type(value) in (list, tuple):
        return tuple(_freeze_value(item) for item in value)
    raise TypeError("unsupported source row value type")


class SourceRows:
    __slots__ = ("_pages",)

    def __init__(self) -> None:
        raise TypeError("use SourceRows.from_pages")

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("SourceRows is immutable")

    @classmethod
    def from_pages(cls, pages: object) -> "SourceRows":
        if type(pages) is not dict:
            raise TypeError("pages must be a native dict")
        frozen: dict[int, tuple[Mapping[str, object], ...]] = {}
        for page_index, rows in pages.items():
            if type(page_index) is not int:
                raise TypeError("page keys must be native int")
            if page_index < 1:
                raise ValueError("page keys must be >= 1")
            if type(rows) not in (list, tuple):
                raise TypeError("page rows must be a native list or tuple")
            frozen_rows = []
            for row in rows:
                if type(row) is not dict:
                    raise TypeError("source rows must be native dict")
                frozen_rows.append(_freeze_value(row))
            frozen[page_index] = tuple(frozen_rows)
        instance = object.__new__(cls)
        object.__setattr__(instance, "_pages", MappingProxyType(frozen))
        return instance

    def rows_for_page(self, page_index: int) -> tuple[Mapping[str, object], ...]:
        if type(page_index) is not int or page_index < 1:
            return ()
        return self._pages.get(page_index, ())

    def __repr__(self) -> str:
        return f"SourceRows(pages={tuple(sorted(self._pages))!r})"


class CollectionResult(_Sealed):
    __slots__ = (
        "status",
        "error_code",
        "reason_code",
        "run_id",
        "orders",
        "pages_observed",
        "accepted_count",
        "field_issues",
    )
    _sealed_type = True

    def __repr__(self) -> str:
        return (
            "CollectionResult("
            f"status={self.status!r}, error_code={self.error_code!r}, "
            f"reason_code={self.reason_code!r}, run_id={self.run_id!r}, "
            f"accepted_count={self.accepted_count!r}, "
            f"pages_observed={self.pages_observed!r})"
        )

    __str__ = __repr__

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "error_code": self.error_code,
            "reason_code": self.reason_code,
            "run_id": self.run_id,
            "orders": [order.to_dict() for order in self.orders],
            "pages_observed": list(self.pages_observed),
            "accepted_count": self.accepted_count,
            "field_issues": [
                {"field": issue.field, "code": issue.code}
                for issue in self.field_issues
            ],
        }


def _result(
    status: str,
    error_code: str | None,
    reason_code: str | None,
    run_id: str | None,
    *,
    orders: tuple[CanonicalOrder, ...] = (),
    pages_observed: tuple[int, ...] = (),
    accepted_count: int = 0,
    field_issues: tuple[FieldIssue, ...] = (),
) -> CollectionResult:
    return _new_sealed(
        CollectionResult,
        status=status,
        error_code=error_code,
        reason_code=reason_code,
        run_id=run_id,
        orders=orders,
        pages_observed=pages_observed,
        accepted_count=accepted_count,
        field_issues=field_issues,
    )


def _map_boundary_error(error_code: object) -> tuple[str, str]:
    if type(error_code) is str:
        mapped = _MAPPED_BOUNDARY_ERRORS.get(error_code)
        if mapped is not None:
            return mapped
        if error_code in _PASSTHROUGH_BOUNDARY_ERRORS:
            return ("failed", error_code)
    return ("failed", "BOUNDARY_OPERATION_FAILED")


def _sample_clock(clock: Any, last: int | None) -> int | None:
    try:
        value = clock.monotonic_ms()
    except Exception:
        return None
    if type(value) is not int or value < 0:
        return None
    if last is not None and value < last:
        return None
    return value


def _waiting_human_matches(probe: PageProbe, *, run_id: str, page_index: int) -> bool:
    return (
        probe.passed is False
        and probe.status == "waiting_human"
        and probe.error_code is None
        and probe.reason_code == "login"
        and probe.run_id == run_id
        and probe.page_index == page_index
        and probe.session_state == "expired"
        and probe.shop_matches is None
        and probe.load_complete is False
        and probe.structure_valid is False
        and probe.rows == ()
        and probe.is_true_zero is False
        and probe.end_of_pages is None
    )


def _probe_matches(probe: PageProbe, *, run_id: str, page_index: int) -> bool:
    if not (
        probe.passed is True
        and probe.status in ("rows", "true_zero")
        and probe.error_code is None
        and probe.reason_code is None
        and probe.run_id == run_id
        and probe.page_index == page_index
        and probe.session_state == "authenticated"
        and probe.shop_matches is True
        and probe.load_complete is True
        and probe.structure_valid is True
        and type(probe.end_of_pages) is bool
        and type(probe.is_true_zero) is bool
        and type(probe.rows) is tuple
        and all(type(item) is str for item in probe.rows)
    ):
        return False
    if probe.status == "true_zero":
        return (
            probe.rows == ()
            and probe.is_true_zero is True
            and probe.end_of_pages is True
        )
    return probe.rows != () and probe.is_true_zero is False


def collect_bounded_orders(
    *,
    run: BoundaryRun,
    request: CollectionRequest,
    source_rows: SourceRows,
    clock: SystemBoundaryClock | ManualBoundaryClock,
    cancel: CancelSignal,
    start_page: int = 1,
) -> CollectionResult:
    run_valid = type(run) is BoundaryRun
    run_id = run.run_id if run_valid else None
    if (
        not run_valid
        or type(request) is not CollectionRequest
        or type(source_rows) is not SourceRows
        or type(clock) not in (SystemBoundaryClock, ManualBoundaryClock)
        or type(cancel) is not CancelSignal
        or type(start_page) is not int
        or not 1 <= start_page <= 100
        or type(request.fixture_id) is not str
        or type(request.case_id) is not str
        or type(request.scope) is not RecordScope
        or type(request.budget) is not CollectionBudget
    ):
        return _result(
            "failed", "INVALID_COLLECTION_INPUT", None, run_id
        )
    if (
        request.fixture_id != _ALLOWED_FIXTURE
        or request.case_id not in _ALLOWED_CASES
    ):
        return _result(
            "failed", "INVALID_COLLECTION_INPUT", None, run_id
        )

    if cancel.is_cancelled():
        return _result(
            "canceled", "COLLECTION_CANCELLED", None, run_id
        )
    t0 = _sample_clock(clock, None)
    if t0 is None:
        return _result(
            "failed", "COLLECTION_CLOCK_INVALID", None, run_id
        )
    last = t0
    budget = request.budget
    pages_observed: list[int] = []
    accepted: list[CanonicalOrder] = []
    seen_ids: set[str] = set()

    def check_priority() -> tuple[str, str] | None:
        nonlocal last
        if cancel.is_cancelled():
            return ("canceled", "COLLECTION_CANCELLED")
        sample = _sample_clock(clock, last)
        if sample is None:
            return ("failed", "COLLECTION_CLOCK_INVALID")
        last = sample
        if sample - t0 > budget.max_total_ms:
            return ("failed", "COLLECTION_TIME_BUDGET_EXCEEDED")
        return None

    def finish(
        status: str,
        error_code: str | None,
        reason_code: str | None,
        *,
        orders: tuple[CanonicalOrder, ...] = (),
        field_issues: tuple[FieldIssue, ...] = (),
    ) -> CollectionResult:
        pages_tuple = tuple(pages_observed)
        override = check_priority()
        if override is not None:
            override_status, override_code = override
            return _result(
                override_status,
                override_code,
                None,
                run_id,
                orders=(),
                pages_observed=pages_tuple,
                accepted_count=0,
                field_issues=(),
            )
        accepted_count = len(orders) if status == "succeeded" else 0
        return _result(
            status,
            error_code,
            reason_code,
            run_id,
            orders=orders if status == "succeeded" else (),
            pages_observed=pages_tuple,
            accepted_count=accepted_count,
            field_issues=field_issues if status == "failed" else (),
        )

    page_index = start_page
    while True:
        check = check_priority()
        if check is not None:
            return finish(check[0], check[1], None)
        if len(pages_observed) >= budget.max_pages:
            return finish("failed", "PAGE_LIMIT_EXCEEDED", None)
        target = run.page_url(page_index=page_index)
        check = check_priority()
        if check is not None:
            return finish(check[0], check[1], None)
        if type(target) is not str:
            return finish("failed", "BOUNDARY_OPERATION_FAILED", None)
        opened = run.open_page(page_index=page_index)
        check = check_priority()
        if check is not None:
            return finish(check[0], check[1], None)
        if not opened.passed:
            status, code = _map_boundary_error(opened.error_code)
            return finish(status, code, None)
        if type(opened.page) is not PageHandle:
            return finish("failed", "BOUNDARY_OPERATION_FAILED", None)
        page = opened.page
        navigation = run.navigate(page=page, target=target)
        check = check_priority()
        if check is not None:
            return finish(check[0], check[1], None)
        if not navigation.passed:
            status, code = _map_boundary_error(navigation.error_code)
            return finish(status, code, None)
        probe = run.probe(page=page)
        pages_observed.append(page_index)
        check = check_priority()
        if check is not None:
            return finish(check[0], check[1], None)
        if _waiting_human_matches(probe, run_id=run_id, page_index=page_index):
            return finish("waiting_human", None, "login")
        if probe.status == "waiting_human":
            return finish("failed", "BOUNDARY_OPERATION_FAILED", None)
        if not probe.passed:
            status, code = _map_boundary_error(probe.error_code)
            return finish(status, code, None)
        if not _probe_matches(probe, run_id=run_id, page_index=page_index):
            return finish("failed", "BOUNDARY_OPERATION_FAILED", None)
        if probe.status == "true_zero":
            return finish("succeeded", None, None, orders=tuple(accepted))
        source_rows_for_page = source_rows.rows_for_page(page_index)
        if any(
            not (
                type(row.get("page")) is int
                and row.get("page") == page_index
            )
            for row in source_rows_for_page
        ):
            return finish("failed", "SOURCE_PAGE_MISMATCH", None)
        page_ids: set[str] = set()
        for row in source_rows_for_page:
            external_id = row.get("external_id")
            if type(external_id) is str and external_id:
                if external_id in seen_ids or external_id in page_ids:
                    return finish("failed", "DUPLICATE_EXTERNAL_ID", None)
                page_ids.add(external_id)
        source_ids = tuple(row.get("external_id") for row in source_rows_for_page)
        if source_ids != probe.rows:
            return finish("failed", "SOURCE_ROW_MISMATCH", None)
        if len(accepted) + len(source_rows_for_page) > budget.max_records:
            return finish("failed", "RECORD_LIMIT_EXCEEDED", None)
        issues: list[FieldIssue] = []
        normalized: list[CanonicalOrder] = []
        for row in source_rows_for_page:
            outcome = normalize_order(row, scope=request.scope)
            if isinstance(outcome, InvalidInput):
                issues.extend(outcome.issues)
            elif isinstance(outcome, CanonicalOrder):
                normalized.append(outcome)
            else:
                issues.append(FieldIssue(field="row", code="INVALID_INPUT"))
        if issues:
            return finish(
                "failed",
                "ROW_VALIDATION_FAILED",
                None,
                field_issues=tuple(issues),
            )
        for order in normalized:
            provenance = dict(order.provenance)
            provenance["fixture_id"] = request.fixture_id
            provenance["case_id"] = request.case_id
            accepted.append(replace(order, provenance=provenance))
            seen_ids.add(order.external_id)
        check = check_priority()
        if check is not None:
            return finish(check[0], check[1], None)
        if probe.end_of_pages is True:
            return finish("succeeded", None, None, orders=tuple(accepted))
        page_index += 1
