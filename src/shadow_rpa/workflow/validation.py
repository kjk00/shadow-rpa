"""Pure local validation for the versioned workflow definition DSL.

This module validates a parsed Python representation of JSON. It does not load
adapters, resolve runtime inputs, execute steps, or authorize publication.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry
from referencing.exceptions import NoSuchResource


@dataclass(frozen=True, slots=True)
class WorkflowIssue:
    """A stable, redacted validation diagnostic."""

    path: str
    code: str


@dataclass(frozen=True, slots=True)
class WorkflowValidationResult:
    """Immutable validation outcome; valid is exactly an empty issue list."""

    issues: tuple[WorkflowIssue, ...]

    @property
    def valid(self) -> bool:
        return not self.issues


_ORDER_FIELDS = frozenset(
    {
        "external_id",
        "status",
        "total_amount",
        "currency",
        "source_created_at",
        "source_created_at_raw",
        "source_updated_at",
        "source_updated_at_raw",
        "source_timezone",
    }
)
_PRODUCT_FIELDS = frozenset(
    {
        "external_id",
        "title",
        "price",
        "currency",
        "source_updated_at",
        "source_updated_at_raw",
        "source_timezone",
    }
)
_INPUT_OPTIONS = frozenset({"format", "max_length", "minimum", "maximum"})
_RAW_ROWS = frozenset({"extract", "paginate"})
_SCHEMA_RESOURCE = "workflow.schema.json"


def _unavailable_resource(uri: str) -> Any:
    # The bundled schema has no remote references. Any retrieval indicates an
    # unexpected schema change and is denied without making a network request.
    raise NoSuchResource(ref=uri)


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    resource = files(__package__).joinpath(_SCHEMA_RESOURCE)
    schema = json.loads(resource.read_text(encoding="utf-8"))
    return Draft202012Validator(
        schema,
        format_checker=FormatChecker(formats=["uuid"]),
        registry=Registry(retrieve=_unavailable_resource),
    )


def _is_native_json_value(value: Any) -> bool:
    """Check exact JSON-native types, finite numbers, string keys and cycles.

    The explicit stack avoids recursion limits on deeply nested input. Container
    identities are tracked only while on the current traversal path, so shared
    but acyclic containers remain valid JSON values.
    """

    active: set[int] = set()
    stack: list[tuple[bool, Any]] = [(True, value)]
    while stack:
        entering, current = stack.pop()
        if not entering:
            active.remove(id(current))
            continue

        kind = type(current)
        if current is None or kind in (str, bool, int):
            continue
        if kind is float:
            if not math.isfinite(current):
                return False
            continue
        if kind not in (dict, list):
            return False

        identity = id(current)
        if identity in active:
            return False
        active.add(identity)
        stack.append((False, current))
        if kind is dict:
            if any(type(key) is not str for key in current):
                return False
            for child in reversed(tuple(current.values())):
                stack.append((True, child))
        else:
            for child in reversed(current):
                stack.append((True, child))
    return True


def _issue(path: str, code: str) -> WorkflowValidationResult:
    return WorkflowValidationResult((WorkflowIssue(path=path, code=code),))


def _step_reference(reference: str) -> tuple[str, str]:
    # Schema validation has already constrained the reference grammar.
    _, step_id, output = reference.split(".")
    return step_id, output


def _input_reference(reference: str) -> str:
    return reference.removeprefix("inputs.")


def _output_kind(step_type: str, output: str) -> str | None:
    if output == "rows":
        if step_type in _RAW_ROWS:
            return "raw_rows"
        if step_type == "normalize":
            return "normalized_rows"
    if output == "accepted_count" and step_type == "persist":
        return "accepted_count"
    return None


def _validate_references(definition: dict[str, Any]) -> WorkflowValidationResult | None:
    inputs = {item["name"] for item in definition["inputs"]}
    steps = definition["steps"]
    index_by_id = {step["step_id"]: index for index, step in enumerate(steps)}
    step_by_id = {step["step_id"]: step for step in steps}

    for index, step in enumerate(steps):
        step_type = step["type"]
        config = step["config"]

        if step_type == "navigate":
            for key in sorted(config["params"]):
                name = _input_reference(config["params"][key]["ref"])
                if name not in inputs:
                    return _issue(f"/steps/{index}/config/params/*/ref", "UNKNOWN_INPUT_REFERENCE")

        references: list[tuple[str, str, frozenset[str]]] = []
        if step_type == "normalize":
            references.append((config["source"]["ref"], "/source/ref", frozenset({"raw_rows"})))
        elif step_type == "persist":
            references.append((config["source"]["ref"], "/source/ref", frozenset({"normalized_rows"})))
        elif step_type == "verify":
            check = config["check"]
            if check == "non_empty":
                allowed = frozenset({"raw_rows", "normalized_rows"})
            else:
                allowed = frozenset({"normalized_rows"})
            references.append((config["source"]["ref"], "/source/ref", allowed))
            if check == "persist_count_equals_source":
                references.append((config["persisted"]["ref"], "/persisted/ref", frozenset({"accepted_count"})))

        for reference, suffix, allowed in references:
            referenced_step_id, output = _step_reference(reference)
            target_index = index_by_id.get(referenced_step_id)
            path = f"/steps/{index}/config{suffix}"
            if target_index is None or target_index >= index:
                return _issue(path, "INVALID_STEP_REFERENCE")
            target = step_by_id[referenced_step_id]
            if _output_kind(target["type"], output) not in allowed:
                return _issue(path, "REFERENCE_TYPE_MISMATCH")
    return None


def _validate_semantics(definition: dict[str, Any]) -> WorkflowValidationResult | None:
    seen_inputs: set[str] = set()
    for index, input_definition in enumerate(definition["inputs"]):
        name = input_definition["name"]
        if name in seen_inputs:
            return _issue(f"/inputs/{index}/name", "DUPLICATE_INPUT_NAME")
        seen_inputs.add(name)

        input_type = input_definition["type"]
        options = input_definition.keys() & _INPUT_OPTIONS
        invalid_options = (
            input_type == "string" and bool(options & {"minimum", "maximum"})
        ) or (
            input_type == "integer" and bool(options & {"format", "max_length"})
        ) or (input_type == "boolean" and bool(options) )
        if invalid_options:
            return _issue(f"/inputs/{index}", "INPUT_OPTIONS_INVALID")
        if (
            input_type == "integer"
            and "minimum" in input_definition
            and "maximum" in input_definition
            and input_definition["minimum"] > input_definition["maximum"]
        ):
            return _issue(f"/inputs/{index}", "INPUT_RANGE_INVALID")

    steps = definition["steps"]
    seen_steps: set[str] = set()
    for index, step in enumerate(steps):
        step_id = step["step_id"]
        if step_id in seen_steps:
            return _issue(f"/steps/{index}/step_id", "DUPLICATE_STEP_ID")
        seen_steps.add(step_id)

    if steps[-1]["type"] != "verify":
        return _issue("/steps", "FINAL_VERIFY_REQUIRED")

    max_duration = definition["execution"]["max_duration_seconds"]
    max_records = definition["execution"]["max_records"]
    for index, step in enumerate(steps):
        if step["timeout_seconds"] > max_duration:
            return _issue(f"/steps/{index}/timeout_seconds", "STEP_BUDGET_EXCEEDED")
        if step["type"] in {"extract", "paginate"} and step["config"]["max_records"] > max_records:
            return _issue(f"/steps/{index}/config/max_records", "RECORD_BUDGET_EXCEEDED")

    reference_issue = _validate_references(definition)
    if reference_issue is not None:
        return reference_issue

    persist_steps: list[tuple[int, dict[str, Any]]] = []
    count_checks_by_persist: dict[str, list[int]] = {}
    for index, step in enumerate(steps):
        if step["type"] == "persist":
            source_ref = step["config"]["source"]["ref"]
            required = _ORDER_FIELDS if step["config"]["entity"] == "order" else _PRODUCT_FIELDS
            has_field_guard = any(
                guard["type"] == "verify"
                and guard["config"]["check"] == "required_fields"
                and guard["config"]["source"]["ref"] == source_ref
                and required.issubset(guard["config"]["required_fields"])
                for guard in steps[:index]
            )
            if not has_field_guard:
                return _issue(f"/steps/{index}/config/source", "FIELD_VERIFICATION_REQUIRED")
            persist_steps.append((index, step))

        if step["type"] == "verify" and step["config"]["check"] == "persist_count_equals_source":
            config = step["config"]
            persisted_ref = config["persisted"]["ref"]
            persisted_id, _ = _step_reference(persisted_ref)
            persisted = next(candidate for candidate in steps if candidate["step_id"] == persisted_id)
            if config["source"]["ref"] != persisted["config"]["source"]["ref"]:
                return _issue(f"/steps/{index}/config/persisted/ref", "PERSIST_SOURCE_MISMATCH")
            count_checks_by_persist.setdefault(persisted_id, []).append(index)

    for index, step in persist_steps:
        if not any(check_index > index for check_index in count_checks_by_persist.get(step["step_id"], ())):
            return _issue(f"/steps/{index}", "COUNT_VERIFICATION_REQUIRED")

    return None


def validate_workflow(definition: Any) -> WorkflowValidationResult:
    """Validate a parsed workflow definition and return one redacted issue at most.

    Only exact native JSON value types are accepted. Schema validation always
    uses this package's fixed Draft 2020-12 schema with remote retrieval denied.
    """

    if not _is_native_json_value(definition):
        return _issue("", "INVALID_JSON_VALUE")

    try:
        validator = _validator()
        if next(validator.iter_errors(definition), None) is not None:
            return _issue("", "SCHEMA_INVALID")
    except Exception:
        # Validation diagnostics intentionally never include third-party error
        # details; unexpected schema failures fail closed as a fixed issue.
        return _issue("", "SCHEMA_INVALID")

    semantic_issue = _validate_semantics(definition)
    return semantic_issue or WorkflowValidationResult(())
