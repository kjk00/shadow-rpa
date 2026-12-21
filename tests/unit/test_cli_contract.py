"""M1 headless CLI composition black-box unit tests (C01-C16).

Only the Python standard library is used so the same file runs on the host and
inside the dependency-minimal Docker checks image.  Expectations come from
ADR-0052 r2 and the frozen fixture, never from the implementation under test.

Before the target package exists these tests fail with an explicit
missing-module Red; environment/dependency errors are not business Red.
"""
from __future__ import annotations

import ast
import contextlib
import copy
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
CLI_DIR = SRC / "shadow_rpa" / "cli"
MAIN_PATH = CLI_DIR / "main.py"
INIT_PATH = CLI_DIR / "__init__.py"
FIXTURE = json.loads(
    (ROOT / "docs/test-fixtures/controlled-browser-v1.json").read_text(encoding="utf-8")
)
IDENTITY = FIXTURE["identity"]

try:
    from shadow_rpa.cli import main as _cli_module  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - Red phase path
    if exc.name in {"shadow_rpa.cli", "shadow_rpa.cli.main"}:
        _cli_module = None
    else:
        raise
_cli_main = None if _cli_module is None else _cli_module.main

MISSING_CLI = (
    "RED: target module shadow_rpa.cli.main is not implemented; "
    "spec Ready is recorded in ADR-0052"
)

OUTPUT_KEYS = {
    "schema_version", "command", "status", "error_code", "reason_code",
    "run_id", "tenant_id", "job_id", "attempt_id", "batch_id",
    "collection", "ingestion", "cleanup",
}
IDENTITY_KEYS = ("tenant_id", "job_id", "attempt_id", "batch_id")
VALID_ENV = {"SHADOW_RPA_MYSQL_PASSWORD": "synthetic-secret-value"}
BASELINE_HASHES = {
    "pyproject.toml": "2b12de7f7c9784bec0368222e3124ba539f286a249d84470b7409d67d0dae49b",
    "poetry.lock": "806e00e4da1805e0483e13ba4dd1d86dafb91ce41dcf6269bd5eee3bfe0a9979",
    "Dockerfile": "08ab2d15dcba4d1b517bc5e27d8626f195675ac275af6cf454df9a379c4b755a",
}
ALLOWED_STDLIB = {
    "__future__", "ast", "collections", "contextlib", "copy", "dataclasses",
    "datetime", "decimal", "hashlib", "io", "json", "math", "os", "pathlib", "re",
    "sys", "time", "typing", "uuid",
}
ALLOWED_PROJECT_MODULES = {
    "shadow_rpa.browser.boundary",
    "shadow_rpa.collection.bounded",
    "shadow_rpa.control.ingestion",
    "shadow_rpa.control.mysql_store",
    "shadow_rpa.domain.orders",
}


def valid_config() -> dict:
    return {
        "schema_version": 1,
        "fixture_id": "controlled-orders-v1",
        "case_id": "baseline",
        "identity": {
            "tenant_id": IDENTITY["tenant_id"],
            "account_id": IDENTITY["account_id"],
            "job_id": IDENTITY["job_id"],
            "attempt_id": IDENTITY["attempt_id"],
            "platform": IDENTITY["platform"],
            "shop_external_id": IDENTITY["shop_external_id"],
            "batch_id": IDENTITY["batch_id"],
            "idempotency_key": "KEY-0001",
            "observed_at": IDENTITY["observed_at"],
        },
        "collection": {"max_pages": 10, "max_records": 100, "max_total_ms": 60000},
        "source_rows_path": "source.json",
        "mysql": {
            "host": "127.0.0.1",
            "port": 3306,
            "user": "app_user",
            "database": "synthetic_db",
            "connect_timeout_ms": 5000,
        },
    }


def source_rows() -> dict:
    pages: dict[str, list[dict]] = {}
    for row in FIXTURE["baseline"]["orders"]:
        pages.setdefault(str(row["source"]["page"]), []).append(
            copy.deepcopy(row["source"])
        )
    return {
        "schema_version": 1,
        "fixture_id": "controlled-orders-v1",
        "case_id": "baseline",
        "pages": pages,
    }


def write_json(path: Path, document) -> None:
    path.write_text(json.dumps(document), encoding="utf-8")


def make_case(tmp: Path, *, config=None, rows=None, raw_config=None,
              raw_rows=None, relative_source=True):
    config_path = tmp / "config.json"
    rows_path = tmp / "source.json"
    if raw_config is not None:
        config_path.write_bytes(raw_config)
    else:
        write_json(config_path, valid_config() if config is None else config)
    if raw_rows is not None:
        rows_path.write_bytes(raw_rows)
    else:
        write_json(rows_path, source_rows() if rows is None else rows)
    return str(config_path)


def argv_for(config_path: str) -> list[str]:
    return ["ingest-orders", "--config", config_path]


def call_main(argv, *, env=VALID_ENV):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stderr(stderr):
        code = _cli_main(argv, stdout=stdout, env=env)
    return code, stdout.getvalue(), stderr.getvalue()


def assert_output(test: unittest.TestCase, raw: str, *, code: int,
                  error_code: str, status: str = "failed",
                  reason_code=None, identity: bool = False):
    test.assertIsInstance(raw, str)
    test.assertEqual(raw.count("\n"), 1)
    test.assertTrue(raw.endswith("\n"))
    document = json.loads(raw)
    test.assertIsInstance(document, dict)
    test.assertEqual(set(document), OUTPUT_KEYS)
    test.assertEqual(raw, json.dumps(
        document, sort_keys=True, ensure_ascii=False,
        separators=(",", ":"), allow_nan=False,
    ) + "\n")
    test.assertEqual(document["schema_version"], 1)
    test.assertEqual(document["command"], "ingest-orders")
    test.assertEqual(document["status"], status)
    test.assertEqual(document["error_code"], error_code)
    test.assertEqual(document["reason_code"], reason_code)
    for key in IDENTITY_KEYS:
        if identity:
            test.assertIsInstance(document[key], str)
            test.assertTrue(document[key])
        else:
            test.assertIsNone(document[key])
    test.assertIsNone(document["run_id"])
    test.assertIsNone(document["collection"])
    test.assertIsNone(document["ingestion"])
    test.assertIsNone(document["cleanup"])
    return document


def imported_modules(tree: ast.AST) -> set[str]:
    result = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                result.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            result.add(node.module)
    return result


def call_names(tree: ast.AST) -> list[str]:
    result = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name):
            result.append(func.id)
        elif isinstance(func, ast.Attribute):
            result.append(func.attr)
    return result


class C01PublicSurface(unittest.TestCase):
    def target(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)
        return _cli_main

    def test_c01_package_surface(self):
        main = self.target()
        self.assertEqual(INIT_PATH.read_bytes(), b"")
        self.assertTrue(MAIN_PATH.is_file())
        self.assertEqual(_cli_module.__all__, ["main"])
        self.assertTrue(callable(main))

    def test_c01_allowed_imports_only(self):
        self.target()
        tree = ast.parse(MAIN_PATH.read_text(encoding="utf-8"))
        for module in imported_modules(tree):
            allowed = (
                module in ALLOWED_STDLIB
                or any(module == name or module.startswith(name + ".")
                       for name in ALLOWED_STDLIB)
                or module in ALLOWED_PROJECT_MODULES
            )
            self.assertTrue(allowed, f"unexpected import: {module}")
            self.assertNotIn("._", module)
            self.assertNotIn("migrations", module)
            self.assertNotEqual(module, "pymysql")

    def test_c01_no_banned_dynamic_calls_or_env_keys(self):
        self.target()
        source = MAIN_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        names = call_names(tree)
        for banned in ("eval", "exec", "system", "Popen", "check_output"):
            self.assertNotIn(banned, names)
        self.assertNotIn("subprocess", source)
        self.assertNotIn("os.system", source)
        self.assertNotIn("sys.exit", source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if "SHADOW_" in node.value:
                    self.assertEqual(node.value, "SHADOW_RPA_MYSQL_PASSWORD")

    def test_c01_other_packages_do_not_import_cli(self):
        self.target()
        for path in SRC.rglob("*.py"):
            if CLI_DIR in path.parents:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for module in imported_modules(tree):
                self.assertFalse(
                    module == "shadow_rpa.cli" or module.startswith("shadow_rpa.cli."),
                    f"{path} imports the CLI package",
                )


class C02ArgumentTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c02_invalid_argv_vectors(self):
        vectors = [
            [], ["ingest"], ["ingest-orders"], ["--config", "x"],
            ["ingest-orders", "--config"], ["ingest-orders", "--config", "a", "b"],
            ["ingest-orders", "--help"], ["ingest-orders", "--config=x"],
            ["ingest-orders", "--config", ""],
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = make_case(Path(folder))
            for argv in vectors:
                with self.subTest(argv=argv):
                    code, raw, err = call_main(argv)
                    self.assertEqual(code, 2)
                    self.assertEqual(err, "")
                    assert_output(self, raw, code=2, error_code="CLI_ARGUMENT_INVALID")
            code, raw, _ = call_main(["unknown", "--config", path])
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_ARGUMENT_INVALID")

    def test_c02_argv_type_and_bad_path_characters(self):
        with tempfile.TemporaryDirectory() as folder:
            path = make_case(Path(folder))
            for argv in (
                "not-a-list", {"command": "ingest-orders"},
                ["ingest-orders", "--config", 123],
                ["ingest-orders", "--config", None],
                ["ingest-orders", "--config", "bad\x00path"],
                ["ingest-orders", "--config", "bad\npath"],
                ["ingest-orders", "--config", "bad\ud800path"],
                ["ingest-orders", "--config", "a" * 4097],
            ):
                with self.subTest(argv=argv):
                    code, raw, _ = call_main(argv)
                    self.assertEqual(code, 2)
                    assert_output(self, raw, code=2, error_code="CLI_ARGUMENT_INVALID")
            code, raw, _ = call_main(tuple(["unknown", "--config", path]))
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_ARGUMENT_INVALID")

    def test_c02_argv_none_uses_sys_argv(self):
        saved = sys.argv
        try:
            sys.argv = ["shadow-rpa-cli", "unknown"]
            code, raw, _ = call_main(None)
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_ARGUMENT_INVALID")
        finally:
            sys.argv = saved


class C03ConfigInvalidTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def run_config(self, config):
        with tempfile.TemporaryDirectory() as folder:
            path = make_case(Path(folder), config=config)
            return call_main(argv_for(path))

    def test_c03_missing_extra_and_wrong_types(self):
        variants = []
        for key in valid_config():
            cfg = valid_config()
            del cfg[key]
            variants.append(cfg)
        for key in valid_config():
            cfg = valid_config()
            cfg[key + "_extra"] = "unexpected"
            variants.append(cfg)
        cfg = valid_config()
        cfg["schema_version"] = True
        variants.append(cfg)
        cfg = valid_config()
        cfg["schema_version"] = 2
        variants.append(cfg)
        cfg = valid_config()
        cfg["fixture_id"] = "other-fixture"
        variants.append(cfg)
        cfg = valid_config()
        cfg["case_id"] = "missing_required_field"
        variants.append(cfg)
        for index, cfg in enumerate(variants):
            with self.subTest(index=index):
                code, raw, err = self.run_config(cfg)
                self.assertEqual(code, 2)
                self.assertEqual(err, "")
                assert_output(self, raw, code=2, error_code="CLI_CONFIG_INVALID")

    def test_c03_identity_vectors(self):
        variants = []
        for key in ("tenant_id", "account_id", "job_id", "attempt_id"):
            cfg = valid_config()
            cfg["identity"][key] = "AAAAAAAA" + cfg["identity"][key][8:]
            variants.append(cfg)
            cfg = valid_config()
            cfg["identity"][key] = "not-a-uuid"
            variants.append(cfg)
        for key, bad in (
            ("platform", " demo-commerce"), ("platform", "demo\ncommerce"),
            ("shop_external_id", "x" * 129), ("batch_id", "y" * 129),
            ("idempotency_key", "KEY-0001\n"),
            ("observed_at", "2026-12-02T00:00:00+00:00"),
            ("observed_at", "2026-12-02T00:00:00.1234567Z"),
            ("observed_at", "2026-02-30T00:00:00Z"),
        ):
            cfg = valid_config()
            cfg["identity"][key] = bad
            variants.append(cfg)
        for index, cfg in enumerate(variants):
            with self.subTest(index=index):
                code, raw, _ = self.run_config(cfg)
                self.assertEqual(code, 2)
                assert_output(self, raw, code=2, error_code="CLI_CONFIG_INVALID")

    def test_c03_collection_mysql_and_source_path_vectors(self):
        variants = []
        for key, bad in (
            ("max_pages", 0), ("max_pages", 101), ("max_records", 10001),
            ("max_total_ms", 300001), ("max_pages", True),
        ):
            cfg = valid_config()
            cfg["collection"][key] = bad
            variants.append(cfg)
        for key, bad in (
            ("host", ""), ("host", "h\nost"), ("port", 0), ("port", 65536),
            ("user", "u" * 129), ("database", "d" * 65),
            ("connect_timeout_ms", 99), ("connect_timeout_ms", 60001),
        ):
            cfg = valid_config()
            cfg["mysql"][key] = bad
            variants.append(cfg)
        cfg = valid_config()
        cfg["mysql"].pop("user")
        variants.append(cfg)
        cfg = valid_config()
        cfg["mysql"]["password"] = "plaintext"
        variants.append(cfg)
        cfg = valid_config()
        cfg["source_rows_path"] = 123
        variants.append(cfg)
        cfg = valid_config()
        cfg["source_rows_path"] = "bad\x00path"
        variants.append(cfg)
        for index, cfg in enumerate(variants):
            with self.subTest(index=index):
                code, raw, _ = self.run_config(cfg)
                self.assertEqual(code, 2)
                assert_output(self, raw, code=2, error_code="CLI_CONFIG_INVALID")

    def test_c03_raw_file_vectors(self):
        raw_vectors = [
            b"{not json", b"\xff\xfe", b"[]",
            b'{"schema_version":1,"schema_version":1}',
            b'{"schema_version":NaN}',
            b'{"schema_version":1e400}',
            b"x" * (262144 + 1),
        ]
        for raw in raw_vectors:
            with self.subTest(raw=raw[:24]):
                with tempfile.TemporaryDirectory() as folder:
                    path = make_case(Path(folder), raw_config=raw)
                    code, out, _ = call_main(argv_for(path))
                    self.assertEqual(code, 2)
                    assert_output(self, out, code=2, error_code="CLI_CONFIG_INVALID")
        with tempfile.TemporaryDirectory() as folder:
            folder_path = Path(folder)
            make_case(folder_path)
            code, out, _ = call_main(argv_for(str(folder_path / "missing.json")))
            self.assertEqual(code, 2)
            assert_output(self, out, code=2, error_code="CLI_CONFIG_INVALID")
            code, out, _ = call_main(argv_for(str(folder_path)))
            self.assertEqual(code, 2)
            assert_output(self, out, code=2, error_code="CLI_CONFIG_INVALID")


class C04SourceRowsInvalidTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def run_rows(self, rows):
        with tempfile.TemporaryDirectory() as folder:
            path = make_case(Path(folder), rows=rows)
            return call_main(argv_for(path))

    def test_c04_schema_and_pages_vectors(self):
        variants = []
        for key in source_rows():
            rows = source_rows()
            del rows[key]
            variants.append(rows)
        for key in source_rows():
            rows = source_rows()
            rows[key + "_extra"] = "unexpected"
            variants.append(rows)
        rows = source_rows()
        rows["schema_version"] = 2
        variants.append(rows)
        rows = source_rows()
        rows["fixture_id"] = "other"
        variants.append(rows)
        rows = source_rows()
        rows["case_id"] = "empty_page"
        variants.append(rows)
        for pages in (
            [], "pages", {"0": []}, {"01": []}, {"101": []}, {"a": []},
            {"1": "not-array"}, {"1": [["not-an-object"]]},
        ):
            rows = source_rows()
            rows["pages"] = pages
            variants.append(rows)
        for index, rows in enumerate(variants):
            with self.subTest(index=index):
                code, raw, _ = self.run_rows(rows)
                self.assertEqual(code, 2)
                assert_output(self, raw, code=2, error_code="CLI_CONFIG_INVALID")

    def test_c04_raw_source_vectors(self):
        for raw in (b"[]", b"{bad", b"\xff", b'{"schema_version":Infinity}',
                    b'{"schema_version":1e400}', b'{"a":1,"a":2}',
                    b"x" * (2097152 + 1)):
            with self.subTest(raw=raw[:20]):
                with tempfile.TemporaryDirectory() as folder:
                    path = make_case(Path(folder), raw_rows=raw)
                    code, out, _ = call_main(argv_for(path))
                    self.assertEqual(code, 2)
                    assert_output(self, out, code=2, error_code="CLI_CONFIG_INVALID")

    def test_c04_missing_source_file(self):
        with tempfile.TemporaryDirectory() as folder:
            folder_path = Path(folder)
            cfg = valid_config()
            cfg["source_rows_path"] = "missing-source.json"
            path = make_case(Path(folder_path), config=cfg)
            code, out, _ = call_main(argv_for(path))
            self.assertEqual(code, 2)
            assert_output(self, out, code=2, error_code="CLI_CONFIG_INVALID")


class C05CredentialTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c05_missing_password(self):
        with tempfile.TemporaryDirectory() as folder:
            path = make_case(Path(folder))
            for env in ({}, {"OTHER_SECRET": "x"},
                        {"SHADOW_RPA_MYSQL_PASSWORD": 123}):
                with self.subTest(env=env):
                    code, raw, err = call_main(argv_for(path), env=env)
                    self.assertEqual(code, 2)
                    self.assertEqual(err, "")
                    doc = assert_output(
                        self, raw, code=2, error_code="CLI_CREDENTIAL_MISSING",
                        identity=True,
                    )
                    for key in IDENTITY_KEYS:
                        self.assertEqual(doc[key], valid_config()["identity"][key])

    def test_c05_config_error_precedes_credential(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = valid_config()
            cfg["case_id"] = "unknown-case"
            path = make_case(Path(folder), config=cfg)
            code, raw, _ = call_main(argv_for(path), env={})
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_CONFIG_INVALID")


class C06RelativePathTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c06_relative_and_absolute_source_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            path = make_case(Path(folder))
            code, raw, _ = call_main(argv_for(path), env={})
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_CREDENTIAL_MISSING", identity=True)
            absolute = valid_config()
            absolute["source_rows_path"] = str(Path(folder) / "source.json")
            path = make_case(Path(folder), config=absolute)
            code, raw, _ = call_main(argv_for(path), env={})
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_CREDENTIAL_MISSING", identity=True)

    def test_c06_sparse_page_key_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            rows = source_rows()
            rows["pages"] = {"100": []}
            path = make_case(Path(folder), rows=rows)
            code, raw, _ = call_main(argv_for(path), env={})
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_CREDENTIAL_MISSING", identity=True)


class C07NoLeakTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c07_no_sensitive_values_in_output(self):
        with tempfile.TemporaryDirectory() as folder:
            folder_path = Path(folder)
            cfg = valid_config()
            cfg["mysql"]["host"] = "secret-host.invalid"
            cfg["mysql"]["user"] = "SECRET-USER-MARKER"
            cfg["mysql"]["database"] = "SECRET-DATABASE-MARKER"
            path = make_case(folder_path, config=cfg)
            rows = source_rows()
            rows["pages"]["1"][0]["external_id"] = "SECRET-ORDER-MARKER"
            write_json(folder_path / "source.json", rows)
            code, raw, err = call_main(argv_for(path), env={})
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_CREDENTIAL_MISSING", identity=True)
            for marker in ("SECRET", "synthetic-secret-value", "config.json", "SECRET-MARKER"):
                self.assertNotIn(marker, raw)
                self.assertNotIn(marker, err)


class C08CallBoundaryTests(unittest.TestCase):
    def target(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)
        return ast.parse(MAIN_PATH.read_text(encoding="utf-8"))

    def test_c08_collect_call_keywords(self):
        tree = self.target()
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if name == "collect_bounded_orders":
                self.assertEqual(node.args, [])
                self.assertEqual(
                    [kw.arg for kw in node.keywords],
                    ["run", "request", "source_rows", "clock", "cancel", "start_page"],
                )
                for keyword in node.keywords:
                    text = ast.dump(keyword.value)
                    for banned in ("password", "mysql", "config", "store"):
                        self.assertNotIn(banned, text.lower())
            if name == "ingest_order_batch":
                self.assertEqual(node.args, [])
                self.assertEqual([kw.arg for kw in node.keywords],
                                 ["port", "context", "orders"])

    def test_c08_close_after_collect_once(self):
        tree = self.target()
        events = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Name) and func.id == "collect_bounded_orders":
                events.append((node.lineno, "collect"))
            elif isinstance(func, ast.Attribute):
                if func.attr == "collect_bounded_orders":
                    events.append((node.lineno, "collect"))
                elif func.attr == "close" and isinstance(func.value, ast.Name):
                    if func.value.id == "run":
                        events.append((node.lineno, "close"))
        self.assertEqual([kind for _, kind in events if kind == "close"], ["close"])
        self.assertEqual([kind for _, kind in sorted(events)], ["collect", "close"])


class C09SubprocessTests(unittest.TestCase):
    def test_c09_module_entry_invalid_argument(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)
        env = dict(os.environ)
        env["PYTHONPATH"] = str(SRC)
        result = subprocess.run(
            [sys.executable, "-B", "-m", "shadow_rpa.cli.main"],
            capture_output=True, env=env, timeout=30,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, b"")
        text = result.stdout.decode("utf-8")
        self.assertEqual(text.count("\n"), 1)
        document = json.loads(text)
        self.assertEqual(set(document), OUTPUT_KEYS)
        self.assertEqual(document["error_code"], "CLI_ARGUMENT_INVALID")
        self.assertEqual(text, json.dumps(
            document, sort_keys=True, ensure_ascii=False,
            separators=(",", ":"), allow_nan=False,
        ) + "\n")


class C10InternalErrorTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c10_env_type_error(self):
        code, raw, err = call_main(["ingest-orders", "--config", "missing.json"],
                                   env=object())
        self.assertEqual(code, 1)
        self.assertEqual(err, "")
        assert_output(self, raw, code=1, error_code="CLI_INTERNAL_ERROR")

    def test_c10_env_check_order_combinations(self):
        with tempfile.TemporaryDirectory() as folder:
            path = make_case(Path(folder))
            for argv in ([], ["unknown"], ["ingest-orders", "--config"]):
                with self.subTest(argv=argv):
                    code, raw, _ = call_main(argv, env=object())
                    self.assertEqual(code, 2)
                    assert_output(self, raw, code=2,
                                  error_code="CLI_ARGUMENT_INVALID")
            cfg = valid_config()
            cfg["case_id"] = "unknown"
            invalid_path = make_case(Path(folder) / "invalid", config=cfg) \
                if (Path(folder) / "invalid").mkdir() is None else None
            code, raw, _ = call_main(argv_for(invalid_path), env=object())
            self.assertEqual(code, 1)
            assert_output(self, raw, code=1, error_code="CLI_INTERNAL_ERROR")
            code, raw, _ = call_main(argv_for(str(Path(folder) / "absent.json")),
                                     env=object())
            self.assertEqual(code, 1)
            assert_output(self, raw, code=1, error_code="CLI_INTERNAL_ERROR")


class C11CanonicalOutputTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c11_canonical_single_line(self):
        vectors = [([], VALID_ENV), (["unknown"], {}),
                   (["ingest-orders", "--config", "x\x00y"], VALID_ENV)]
        for argv, env in vectors:
            with self.subTest(argv=argv):
                code, raw, _ = call_main(argv, env=env)
                self.assertEqual(code, 2)
                document = assert_output(
                    self, raw, code=2, error_code="CLI_ARGUMENT_INVALID")
                self.assertNotIn("orders", document)
                self.assertEqual(raw.encode("utf-8").decode("utf-8"), raw)


class C12StaticSafetyTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c12_baseline_hashes_and_no_sql(self):
        for path, expected in BASELINE_HASHES.items():
            digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            self.assertEqual(digest, expected, path)
        source = MAIN_PATH.read_text(encoding="utf-8")
        for pattern in (r"\bSELECT\b", r"\bINSERT\s+INTO\b", r"\bCREATE\s+TABLE\b",
                        r"\bDROP\s+TABLE\b"):
            self.assertIsNone(re.search(pattern, source, re.IGNORECASE))

    def test_c12_import_blocker_subprocess(self):
        script = (
            "import sys\n"
            "class Block:\n"
            "    def find_spec(self, name, path=None, target=None):\n"
            "        if name.split('.')[0] in {'pymysql','playwright','cryptography','cffi'}:\n"
            "            raise ImportError(name)\n"
            "        return None\n"
            "sys.meta_path.insert(0, Block())\n"
            "import shadow_rpa.cli.main as m\n"
            "assert m.__all__ == ['main']\n"
        )
        env = dict(os.environ)
        env["PYTHONPATH"] = str(SRC)
        process = subprocess.run(
            [sys.executable, "-B", "-c", script], cwd=ROOT, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
        self.assertEqual(process.returncode, 0, process.stderr.decode("utf-8", "replace"))


class C13EnvPriorityTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c13_explicit_priority(self):
        with tempfile.TemporaryDirectory() as folder:
            path = make_case(Path(folder))
            cases = [
                ([], object(), 2, "CLI_ARGUMENT_INVALID", False),
                (argv_for(path), object(), 1, "CLI_INTERNAL_ERROR", False),
                (argv_for(path), {}, 2,
                 "CLI_CREDENTIAL_MISSING", True),
            ]
            for argv, env, expected_code, expected_error, identity in cases:
                with self.subTest(argv=argv):
                    code, raw, _ = call_main(argv, env=env) if expected_code != 2 \
                        or identity else call_main(argv, env=env)
                    self.assertEqual(code, expected_code)
                    assert_output(self, raw, code=expected_code,
                                  error_code=expected_error, identity=identity)


class C14SurrogateTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c14_surrogates_rejected_in_config_and_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            folder_path = Path(folder)
            cfg = valid_config()
            cfg["identity"]["platform"] = "demo\ud800commerce"
            path = make_case(folder_path / "cfg", config=cfg) \
                if (folder_path / "cfg").mkdir() is None else None
            code, raw, _ = call_main(argv_for(path))
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_CONFIG_INVALID")
        with tempfile.TemporaryDirectory() as folder:
            rows = source_rows()
            rows["pages"]["1"][0]["external_id"] = "SYN-O-\ud800001"
            path = make_case(Path(folder), rows=rows)
            code, raw, _ = call_main(argv_for(path))
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_CONFIG_INVALID")


class C15SymlinkResolutionTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c15_lexical_config_directory_used(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            target = root / "target"
            link_dir = root / "links"
            target.mkdir()
            link_dir.mkdir()
            write_json(target / "source.json", source_rows())
            cfg = valid_config()
            cfg["source_rows_path"] = "source.json"
            write_json(target / "real-config.json", cfg)
            config_link = link_dir / "config.json"
            config_link.symlink_to(target / "real-config.json")
            code, raw, _ = call_main(argv_for(str(config_link)), env={})
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_CONFIG_INVALID")
            (target / "source.json").unlink()
            write_json(link_dir / "source.json", source_rows())
            code, raw, _ = call_main(argv_for(str(config_link)), env={})
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_CREDENTIAL_MISSING",
                          identity=True)

    def test_c15_source_rows_symlink_to_regular_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_json(root / "real-rows.json", source_rows())
            link = root / "source.json"
            link.symlink_to(root / "real-rows.json")
            path = make_case(root)
            code, raw, _ = call_main(argv_for(path), env={})
            self.assertEqual(code, 2)
            assert_output(self, raw, code=2, error_code="CLI_CREDENTIAL_MISSING",
                          identity=True)


class C16ObservedAtTests(unittest.TestCase):
    def setUp(self):
        if _cli_main is None:
            self.fail(MISSING_CLI)

    def test_c16_fractional_seconds_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            for value, expected_error in (
                ("2026-12-02T00:00:00.5Z", "CLI_CREDENTIAL_MISSING"),
                ("2026-12-02T00:00:00.123456Z", "CLI_CREDENTIAL_MISSING"),
                ("2026-12-02T00:00:00.1234567Z", "CLI_CONFIG_INVALID"),
            ):
                with self.subTest(value=value):
                    cfg = valid_config()
                    cfg["identity"]["observed_at"] = value
                    path = make_case(Path(folder), config=cfg)
                    code, raw, _ = call_main(argv_for(path), env={})
                    self.assertEqual(code, 2)
                    assert_output(self, raw, code=2, error_code=expected_error,
                                  identity=expected_error == "CLI_CREDENTIAL_MISSING")


if __name__ == "__main__":
    unittest.main()
