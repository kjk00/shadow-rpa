#!/usr/bin/env python3
"""Dependency-free checks for the M0 documentation baseline."""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OPENAPI = DOCS / "contracts" / "openapi.json"
WORKFLOW_SCHEMA = DOCS / "contracts" / "workflow.schema.json"
WORKFLOW_EXAMPLE = DOCS / "contracts" / "examples" / "collection.workflow.json"
TRACEABILITY = DOCS / "traceability.csv"
STATUSES = {"planned", "implemented", "passed", "failed", "blocked"}
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$", re.I)
LINK_RE = re.compile(r"!?(?:\[[^\]]*\])\(([^)]+)\)")
EXCLUDED_SCAN_DIRS = {".git", ".legacy", ".venv"}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.ok_count = 0

    def ok(self, msg: str) -> None:
        self.ok_count += 1
        print(f"OK   {msg}")

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)
        print(f"WARN {msg}")

    def fail(self, msg: str) -> None:
        self.errors.append(msg)
        print(f"FAIL {msg}")


def files_with_suffix(suffix: str):
    for current_dir, dirs, filenames in os.walk(ROOT, topdown=True):
        dirs[:] = [name for name in dirs if name not in EXCLUDED_SCAN_DIRS]
        for filename in filenames:
            if filename.endswith(suffix):
                path = Path(current_dir) / filename
                if path.is_file():
                    yield path


def check_links(report: Report) -> None:
    checked = 0
    failures = 0
    for path in files_with_suffix(".md"):
        text = path.read_text(encoding="utf-8")
        for raw in LINK_RE.findall(text):
            target = raw.strip().split("#", 1)[0].strip().strip("<>")
            if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            checked += 1
            if not (path.parent / unquote(target)).resolve().exists():
                failures += 1
                report.fail(f"missing relative link: {path.relative_to(ROOT)} -> {target}")
    if not failures:
        report.ok(f"markdown relative links checked ({checked})")


def load_json(path: Path, report: Report):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report.fail(f"invalid JSON: {path.relative_to(ROOT)} ({exc})")
        return None
    report.ok(f"JSON parsed: {path.relative_to(ROOT)}")
    return value


def project_json(report: Report) -> dict[Path, object]:
    values = {}
    for path in files_with_suffix(".json"):
        value = load_json(path, report)
        if value is not None:
            values[path] = value
    return values


def pointer(document: object, ref: str):
    if not ref.startswith("#/"):
        raise KeyError(ref)
    value = document
    for token in ref[2:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict) and token in value:
            value = value[token]
        elif isinstance(value, list) and token.isdigit() and int(token) < len(value):
            value = value[int(token)]
        else:
            raise KeyError(ref)
    return value


def walk(value: object, path: str = "$"):
    yield path, value
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk(child, f"{path}[{index}]")


def check_openapi(report: Report, values: dict[Path, object]) -> None:
    if not OPENAPI.exists():
        report.fail(f"missing OpenAPI contract: {OPENAPI.relative_to(ROOT)}")
        return
    doc = values.get(OPENAPI)
    if not isinstance(doc, dict):
        report.fail("OpenAPI document must be an object")
        return
    if doc.get("openapi") != "3.1.0":
        report.fail("OpenAPI must declare version 3.1.0")
    else:
        report.ok("OpenAPI version is 3.1.0")
    refs = [(where, value["$ref"]) for where, value in walk(doc) if isinstance(value, dict) and isinstance(value.get("$ref"), str)]
    bad = 0
    external_checked = 0
    for where, ref in refs:
        if ref.startswith("#/"):
            try:
                pointer(doc, ref)
            except KeyError:
                report.fail(f"OpenAPI missing local $ref target: {where} -> {ref}")
                bad += 1
            continue
        target, fragment = ref.split("#", 1) if "#" in ref else (ref, "")
        if not target.startswith("./"):
            report.fail(f"OpenAPI reference is not local or relative: {where} -> {ref}")
            bad += 1
            continue
        external_path = (OPENAPI.parent / target).resolve()
        if not external_path.exists() or ROOT not in external_path.parents:
            report.fail(f"OpenAPI external $ref target missing: {where} -> {ref}")
            bad += 1
            continue
        try:
            external_doc = json.loads(external_path.read_text(encoding="utf-8"))
            if fragment:
                pointer(external_doc, "#" + fragment)
            external_checked += 1
        except (OSError, UnicodeError, json.JSONDecodeError, KeyError):
            report.fail(f"OpenAPI external $ref target invalid: {where} -> {ref}")
            bad += 1
    if not bad:
        report.ok(f"OpenAPI $ref targets checked ({len(refs)}; external={external_checked})")
    required = {
        "/agents/claim",
        "/agents/attempts/{attempt_id}/heartbeat",
        "/agents/attempts/{attempt_id}/events",
        "/agents/attempts/{attempt_id}/records",
        "/agents/attempts/{attempt_id}/complete",
        "/agents/attempts/{attempt_id}",
        "/agents/attempts/{attempt_id}/artifacts/uploads",
        "/agents/artifacts/{artifact_id}/confirm",
    }
    paths = doc.get("paths", {})
    missing = sorted(required - set(paths)) if isinstance(paths, dict) else sorted(required)
    if missing:
        for path in missing:
            report.fail(f"OpenAPI required Agent path missing: {path}")
    else:
        report.ok("OpenAPI required Agent and artifact paths are present")


def check_workflow(report: Report, values: dict[Path, object]) -> None:
    if not WORKFLOW_SCHEMA.exists():
        report.fail(f"missing workflow JSON Schema: {WORKFLOW_SCHEMA.relative_to(ROOT)}")
    elif not isinstance(values.get(WORKFLOW_SCHEMA), dict):
        report.fail("workflow JSON Schema must be a JSON object")
    else:
        report.ok("workflow JSON Schema is a JSON object")
    if not WORKFLOW_EXAMPLE.exists():
        report.fail(f"missing workflow example: {WORKFLOW_EXAMPLE.relative_to(ROOT)}")
        return
    example = values.get(WORKFLOW_EXAMPLE)
    if not isinstance(example, dict):
        report.fail("workflow example must be a JSON object")
        return
    before = len(report.errors)
    if example.get("schema_version") != "1.0":
        report.fail("workflow example schema_version must be 1.0")
    if not isinstance(example.get("workflow_id"), str) or not UUID_RE.fullmatch(example["workflow_id"]):
        report.fail("workflow example workflow_id must be a UUID")
    version = example.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        report.fail("workflow example version must be a positive integer")
    execution = example.get("execution")
    if not isinstance(execution, dict):
        report.fail("workflow example execution object is missing")
    else:
        for name, low, high in (("max_duration_seconds", 1, 7200), ("max_records", 1, 10000)):
            value = execution.get(name)
            if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
                report.fail(f"workflow example execution.{name} must be in [{low}, {high}]")
    steps = example.get("steps")
    if not isinstance(steps, list) or not 1 <= len(steps) <= 100:
        report.fail("workflow example steps must contain 1..100 entries")
    else:
        ids = []
        for index, step in enumerate(steps):
            if not isinstance(step, dict):
                report.fail(f"workflow example step {index} must be an object")
                continue
            step_id = step.get("step_id")
            ids.append(step_id)
            if not isinstance(step_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,127}", step_id):
                report.fail(f"workflow example step {index} has invalid id")
            timeout = step.get("timeout_seconds")
            if not isinstance(timeout, int) or isinstance(timeout, bool) or not 1 <= timeout <= 900:
                report.fail(f"workflow example step {index} timeout_seconds must be in [1, 900]")
        if len(ids) != len(set(ids)):
            report.fail("workflow example step ids must be unique")
        if not isinstance(steps[-1], dict) or steps[-1].get("type") != "verify":
            report.fail("workflow example last step must be verify")
    if len(report.errors) == before:
        report.ok("workflow example basic boundaries passed")


def check_traceability(report: Report) -> None:
    if not TRACEABILITY.exists():
        report.fail(f"missing traceability CSV: {TRACEABILITY.relative_to(ROOT)}")
        return
    try:
        with TRACEABILITY.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            required = {"requirement_id", "acceptance_id", "test_id", "priority", "milestone", "spec_path", "planned_test_path", "status", "evidence"}
            missing = required - set(reader.fieldnames or [])
            if missing:
                report.fail(f"traceability columns missing: {', '.join(sorted(missing))}")
                return
            rows = list(reader)
    except (OSError, UnicodeError, csv.Error) as exc:
        report.fail(f"invalid traceability CSV ({exc})")
        return
    if not rows:
        report.fail("traceability CSV has no data rows")
        return
    row_errors = 0
    seen: set[str] = set()
    for line, row in enumerate(rows, start=2):
        test_id = row.get("test_id", "")
        if not test_id or test_id in seen:
            report.fail(f"traceability line {line} has missing or duplicate test_id")
            row_errors += 1
        seen.add(test_id)
        if row.get("status") not in STATUSES:
            report.fail(f"traceability line {line} has invalid status: {row.get('status')}")
            row_errors += 1
        if row.get("status") == "planned" and row.get("evidence") != "not_run":
            report.fail(f"traceability line {line} planned row must use evidence=not_run")
            row_errors += 1
        for field in ("spec_path", "planned_test_path"):
            raw = row.get(field, "")
            if not raw or raw.startswith(("/", "~")) or ".." in Path(raw).parts:
                report.fail(f"traceability line {line} has unsafe {field}: {raw}")
                row_errors += 1
            elif field == "spec_path" and not (ROOT / raw).exists():
                report.fail(f"traceability line {line} spec_path does not exist: {raw}")
                row_errors += 1
            elif field == "planned_test_path" and row.get("status") in {"implemented", "passed"} and not (ROOT / raw).exists():
                report.fail(f"traceability line {line} implemented/passed test path does not exist: {raw}")
                row_errors += 1
    if not row_errors:
        report.ok(f"traceability rows checked ({len(rows)})")
    missing_planned = sum(1 for row in rows if not (ROOT / row["planned_test_path"]).exists())
    if missing_planned:
        report.warn(f"{missing_planned} planned test paths are absent; expected before implementation")


def main() -> int:
    report = Report()
    print(f"M0 checks: {ROOT}")
    check_links(report)
    values = project_json(report)
    check_openapi(report, values)
    check_workflow(report, values)
    check_traceability(report)
    print(f"SUMMARY ok={report.ok_count} warnings={len(report.warnings)} failures={len(report.errors)}")
    return 1 if report.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
