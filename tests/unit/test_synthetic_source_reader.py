"""REQ-DATA-002: synthetic reader minimal slice — bounded single read.

ADR-0054 second layer. The fixture is published by an independent test-side
publisher into the live runtime roots using no-replace primitives; the tests
never call runtime.publish and never derive oracles from runtime output.
"""
from __future__ import annotations

import ast
import ctypes
import importlib
import inspect
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
import unittest
import uuid

MODULE = "shadow_rpa.execution.synthetic_source"
ROOT = Path(__file__).resolve().parents[2]
BLUEPRINT_PATH = ROOT / "docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json"
BLUEPRINT = json.loads(BLUEPRINT_PATH.read_text())
BUNDLES = {item["label"]: item for item in BLUEPRINT["bundles"]}
HANDLES = {"nonzero": "out-nonzero", "zero": "out-zero"}
MISSING = "RED: synthetic reader bounded read is not implemented"

POLICY = dict(
    max_catalog_bytes=8192, max_file_bytes=16384, max_package_bytes=65536,
    max_io_bytes=131072, max_directory_entries=64, max_files=32,
    max_occurrences=128, max_payload_nodes=4096, max_payload_text_codepoints=16384,
    max_payload_depth=32, max_payload_integer_bits=256, max_read_ms=5000,
    max_recovery_attempts=2, max_recovery_ms=500,
)


def _module():
    try:
        return importlib.import_module(MODULE)
    except ImportError:
        raise AssertionError(MISSING)


def _catalog(bundle):
    return json.loads(bundle["catalog_text"])


def _manifest(bundle):
    return json.loads(bundle["manifest_text"])


def _output(bundle, handle):
    catalog = _catalog(bundle)
    binding = catalog["output_binding"]
    return dict(
        output_handle=handle,
        definition_id=binding["definition_id"],
        tenant_id=binding["tenant_id"],
        account_id=binding["account_id"],
        output_slot=binding["output_slot"],
        source_kind=binding["source_kind"],
        entity=binding["entity"],
        publisher_id=catalog["publisher_id"],
        publisher_version=catalog["publisher_version"],
        authorization_revision_at_publish=catalog["authorization_revision_at_publish"],
        job_id=binding["job_id"],
        attempt_id=binding["attempt_id"],
        producer_record_id=catalog["producer_record_id"],
        package_id=catalog["package_id"],
        manifest_id=catalog["manifest_id"],
        manifest_revision=catalog["manifest_revision"],
        registration_id=catalog["registration_id"],
        fencing_token=binding["fencing_token"],
        producer_step_id=binding["producer_step_id"],
        producer_step_ordinal=binding["producer_step_ordinal"],
        package_revision=catalog["package_revision"],
        manifest_sha256=catalog["manifest_sha256"],
        producer_state="succeeded",
        producer_committed=True,
    )


def _control(module, *, reader_handles=None, trust_overrides=None):
    outputs = tuple(
        _output(BUNDLES[label], handle) for label, handle in HANDLES.items())
    publisher = dict(
        subject_id="fixture-publisher",
        authorization_revision="publish-fixture-r1",
        publish_handles=tuple(HANDLES.values()),
        read_handles=(),
    )
    reader = dict(
        subject_id="fixture-reader",
        authorization_revision="current-r1",
        publish_handles=(),
        read_handles=(tuple(HANDLES.values()) if reader_handles is None else reader_handles),
    )
    trust = dict(
        publisher_id="fixture-publisher",
        publisher_version="fixture-preparation-v1",
        publisher_epoch="publisher-e1",
        catalog_epoch="catalog-e1",
        format_epoch="format-e1",
        catalog_format_version=1,
        format_version=1,
        publisher_trusted=True,
        catalog_trusted=True,
        format_trusted=True,
    )
    if trust_overrides:
        trust.update(trust_overrides)
    return module.SyntheticControlFixture(
        subjects=(publisher, reader), outputs=outputs, trust=(trust,))


def _no_replace_rename(source, target):
    libc = ctypes.CDLL(None, use_errno=True)
    source_b, target_b = os.fsencode(source), os.fsencode(target)
    if sys.platform == "darwin":
        result = libc.renameatx_np(-100, source_b, -100, target_b, 4)
    else:
        if not hasattr(libc, "renameat2"):
            raise AssertionError("no no-replace rename primitive on this platform")
        result = libc.renameat2(-100, source_b, -100, target_b, 1)
    if result != 0:
        raise OSError(ctypes.get_errno(), "no-replace rename failed")


def _write_exclusive(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            view = view[written:]
    finally:
        os.close(fd)


def _publish(catalog_root, package_root, bundle, *, catalog_text=None,
             manifest_text=None, shard_texts=None, extra_package_file=False,
             omit_shards_dir=False):
    catalog = _catalog(bundle)
    manifest = _manifest(bundle)
    catalog_bytes = (bundle["catalog_text"] if catalog_text is None else catalog_text).encode("utf-8")
    manifest_bytes = (bundle["manifest_text"] if manifest_text is None else manifest_text).encode("utf-8")
    shard_map = {} if shard_texts is None else dict(shard_texts)
    package_id = catalog["package_id"]
    revision = catalog["package_revision"]

    package_parent = os.path.join(package_root, package_id)
    os.mkdir(package_parent, 0o700)
    staging = os.path.join(package_parent, ".stage-" + uuid.uuid4().hex)
    os.mkdir(staging, 0o700)
    _write_exclusive(os.path.join(staging, "manifest.json"), manifest_bytes)
    if not omit_shards_dir:
        shards_dir = os.path.join(staging, "shards")
        os.mkdir(shards_dir, 0o700)
        for shard in manifest["shards"]:
            raw = shard_map.get(shard["shard_id"])
            if raw is None:
                raw = next(item["raw_text"] for item in bundle["shards"]
                           if item["shard_id"] == shard["shard_id"])
            _write_exclusive(os.path.join(shards_dir, shard["shard_id"] + ".jsonl"), raw.encode("utf-8"))
    if extra_package_file:
        _write_exclusive(os.path.join(staging, "extra.txt"), b"extra")
    _no_replace_rename(staging, os.path.join(package_parent, str(revision)))

    catalog_parent = os.path.join(catalog_root, package_id)
    os.mkdir(catalog_parent, 0o700)
    catalog_stage = os.path.join(catalog_parent, ".stage-" + uuid.uuid4().hex + ".json")
    _write_exclusive(catalog_stage, catalog_bytes)
    _no_replace_rename(catalog_stage, os.path.join(catalog_parent, str(revision) + ".json"))


def _same_value(actual, expected, path="$", errors=None):
    if errors is None:
        errors = []
    if type(actual) is not type(expected):
        errors.append(path + ": type " + type(actual).__name__)
        return errors
    if isinstance(expected, dict):
        if list(actual) != list(expected):
            errors.append(path + ": keys")
        for key in expected:
            if key in actual:
                _same_value(actual[key], expected[key], path + "/" + str(key), errors)
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            errors.append(path + ": length")
        for index, item in enumerate(expected):
            if index < len(actual):
                _same_value(actual[index], item, path + "/" + str(index), errors)
    elif isinstance(expected, float):
        if not (actual == expected and math.copysign(1.0, actual) == math.copysign(1.0, expected)):
            errors.append(path + ": float")
    elif actual != expected:
        errors.append(path + ": value")
    return errors


class _Context:
    def __init__(self, runtime, catalog_root, package_root, control, clock, probe, output):
        self.runtime = runtime
        self.catalog_root = catalog_root
        self.package_root = package_root
        self.control = control
        self.clock = clock
        self.probe = probe
        self.output = output


class SyntheticSourceReaderTests(unittest.TestCase):
    def setUp(self):
        self.module = _module()
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="shadow-rpa-reader-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _context(self, *, label="nonzero", publish=True, policy=None, clock=None,
                 probe=None, control=None, reader_handles=None, trust_overrides=None,
                 publish_kwargs=None):
        module = self.module
        selected = BUNDLES[label]
        suffix = uuid.uuid4().hex
        catalog_root = os.path.join(self.tmp, "catalog-" + suffix)
        package_root = os.path.join(self.tmp, "package-" + suffix)
        control = control or _control(
            module, reader_handles=reader_handles, trust_overrides=trust_overrides)
        clock = clock or module.SyntheticClock(mode="manual", initial_ns=0)
        probe = probe or module.SyntheticProbe(script=())
        decision = module.create_synthetic_runtime(
            catalog_root=catalog_root, package_root=package_root,
            control=control, clock=clock, probe=probe,
            policy=dict(POLICY) if policy is None else policy)
        self.assertTrue(decision.passed, decision.error_code)
        runtime = decision.take_runtime()
        self.addCleanup(runtime.close)
        if publish:
            _publish(catalog_root, package_root, selected,
                     **(publish_kwargs or {}))
        handle = HANDLES[label]
        return _Context(runtime, catalog_root, package_root,
                        control, clock, probe, _output(selected, handle))

    def _read(self, context, *, subject_id="fixture-reader", handle=None):
        return context.runtime.read(
            subject_id=subject_id,
            output_handle=context.output["output_handle"] if handle is None else handle)

    def _assert_complete(self, decision, label):
        self.assertIs(type(decision).__module__, self.module.__name__)
        self.assertEqual((decision.state, decision.passed, decision.error_code),
                         ("read_complete", True, None))
        self.assertFalse(decision.can_retry_original)
        rows = decision.copy_rows()
        expected = BUNDLES[label]["expected"]["rows"]
        self.assertEqual(_same_value(rows, expected), [], _same_value(rows, expected))
        self.assertIsNot(rows, decision.copy_rows())
        for row in rows:
            self.assertIs(type(row), dict)
            self.assertEqual(list(row), ["occurrence_id", "value"])

    def _assert_rejected(self, decision, code):
        self.assertFalse(decision.passed)
        self.assertEqual(decision.error_code, code)
        self.assertIsNone(decision.copy_rows())
        self.assertFalse(decision.can_retry_original)

    # ---- R06/R11/R12/R16/R21: successful read and independent oracle -------
    def test_nonzero_rows_are_exact_and_copy_is_independent(self):
        context = self._context()
        self._assert_complete(self._read(context), "nonzero")

    def test_zero_bundle_is_a_real_empty_result(self):
        context = self._context(label="zero")
        self._assert_complete(self._read(context), "zero")

    def test_trace_is_sanitized_independent_and_has_required_fields(self):
        probe = self.module.SyntheticProbe(script=())
        context = self._context(probe=probe)
        self._assert_complete(self._read(context), "nonzero")
        trace = probe.copy_trace()
        self.assertIs(type(trace), list)
        self.assertTrue(trace)
        required = {"run_id", "stage", "ordinal", "file_role", "shard_ordinal",
                    "requested_bytes", "returned_bytes", "counters", "error_code",
                    "effect_ordinal"}
        for event in trace:
            self.assertIs(type(event), dict)
            self.assertTrue(required <= set(event), sorted(required - set(event)))
            self.assertIsNot(event, probe.copy_trace()[0])
        trace.append({"stage": "mutated"})
        self.assertNotIn("mutated", [event.get("stage") for event in probe.copy_trace()])

    # ---- R05/R07: scope and trust -----------------------------------------
    def test_unknown_subject_or_output_is_source_unavailable(self):
        context = self._context()
        self._assert_rejected(
            context.runtime.read(subject_id="unknown", output_handle=HANDLES["nonzero"]),
            "SYNTHETIC_SOURCE_UNAVAILABLE")
        self._assert_rejected(
            context.runtime.read(subject_id="fixture-reader", output_handle="unknown"),
            "SYNTHETIC_SOURCE_UNAVAILABLE")

    def test_reader_without_read_scope_is_source_unavailable(self):
        context = self._context(reader_handles=())
        self._assert_rejected(self._read(context), "SYNTHETIC_SOURCE_UNAVAILABLE")

    def test_initial_trust_false_is_trust_unavailable(self):
        context = self._context(trust_overrides={"publisher_trusted": False})
        self._assert_rejected(self._read(context), "SYNTHETIC_TRUST_UNAVAILABLE")

    # ---- R08: safe localization -------------------------------------------
    def test_symlinked_catalog_path_is_source_unavailable_without_content_read(self):
        context = self._context()
        catalog = os.path.join(context.catalog_root, "10000000-0000-4000-8000-000000000001", "1.json")
        os.unlink(catalog)
        os.symlink(os.path.join(context.package_root, "10000000-0000-4000-8000-000000000001", "1", "manifest.json"), catalog)
        self._assert_rejected(self._read(context), "SYNTHETIC_SOURCE_UNAVAILABLE")
        stages = [event["stage"] for event in context.probe.copy_trace()]
        self.assertNotIn("catalog_read", stages)

    def test_fifo_catalog_after_valid_fixture_is_snapshot_changed(self):
        probe = self.module.SyntheticProbe(script=(
            {"stage": "before_final_snapshot", "ordinal": 0,
             "action": "barrier", "argument": "swap-fifo"},))
        context = self._context(probe=probe)
        catalog = os.path.join(context.catalog_root, "10000000-0000-4000-8000-000000000001", "1.json")
        result = {}
        reader = threading.Thread(
            target=lambda: result.update(decision=self._read(context)), daemon=True)
        reader.start()
        self.assertTrue(probe.wait_until_barrier(name="swap-fifo", timeout_ms=2000))
        os.unlink(catalog)
        os.mkfifo(catalog, 0o600)
        probe.release_barrier(name="swap-fifo")
        reader.join(timeout=3)
        self.assertFalse(reader.is_alive())
        self._assert_rejected(result["decision"], "SYNTHETIC_SNAPSHOT_CHANGED")

    # ---- R09/R10/R15: bounded metadata ------------------------------------
    def test_catalog_duplicate_key_is_package_invalid(self):
        bundle = BUNDLES["nonzero"]
        bad = bundle["catalog_text"].replace(
            '"format_version":1,', '"format_version":1,"format_version":1,', 1)
        context = self._context(publish_kwargs={"catalog_text": bad})
        self._assert_rejected(self._read(context), "SYNTHETIC_PACKAGE_INVALID")

    def test_unsupported_version_after_valid_schema_is_format_unsupported(self):
        bundle = BUNDLES["nonzero"]
        bad = bundle["catalog_text"].replace('"format_version":1', '"format_version":2', 1)
        context = self._context(publish_kwargs={"catalog_text": bad})
        self._assert_rejected(self._read(context), "SYNTHETIC_FORMAT_UNSUPPORTED")

    def test_huge_integer_lexeme_is_package_invalid_without_int_conversion(self):
        bundle = BUNDLES["nonzero"]
        bad = bundle["catalog_text"].replace(
            '"package_revision":1', '"package_revision":' + "9" * 5000, 1)
        context = self._context(publish_kwargs={"catalog_text": bad})
        self._assert_rejected(self._read(context), "SYNTHETIC_PACKAGE_INVALID")

    def test_manifest_hash_mismatch_is_package_invalid(self):
        context = self._context()
        manifest_path = os.path.join(context.package_root,
                                     "10000000-0000-4000-8000-000000000001", "1", "manifest.json")
        data = Path(manifest_path).read_bytes().replace(b'"format_version":1', b'"format_version":0')
        stage = manifest_path + ".stage"
        Path(stage).write_bytes(data)
        os.replace(stage, manifest_path)
        self._assert_rejected(self._read(context), "SYNTHETIC_PACKAGE_INVALID")

    # ---- R11/R12: closure and true zero ------------------------------------
    def test_extra_package_entry_is_package_invalid(self):
        context = self._context(publish_kwargs={"extra_package_file": True})
        self._assert_rejected(self._read(context), "SYNTHETIC_PACKAGE_INVALID")

    def test_missing_shards_directory_is_not_true_zero(self):
        context = self._context(label="zero", publish_kwargs={"omit_shards_dir": True})
        self._assert_rejected(self._read(context), "SYNTHETIC_PACKAGE_INVALID")

    def test_shard_hash_mismatch_is_package_invalid(self):
        bundle = BUNDLES["nonzero"]
        shard_id = bundle["shards"][0]["shard_id"]
        bad = {shard_id: bundle["shards"][0]["raw_text"].replace('"flag":true', '"flag":false')}
        context = self._context(publish_kwargs={"shard_texts": bad})
        self._assert_rejected(self._read(context), "SYNTHETIC_PACKAGE_INVALID")

    def test_occurrence_mismatch_is_package_invalid(self):
        bundle = BUNDLES["nonzero"]
        shard_id = bundle["shards"][0]["shard_id"]
        bad = {shard_id: bundle["shards"][0]["raw_text"].replace(
            "70000000-0000-4000-8000-000000000001",
            "70000000-0000-4000-8000-000000000009", 1)}
        context = self._context(publish_kwargs={"shard_texts": bad})
        self._assert_rejected(self._read(context), "SYNTHETIC_PACKAGE_INVALID")

    # ---- R13/R16: exact budgets -------------------------------------------
    def test_exact_io_budget_succeeds_and_one_byte_less_fails(self):
        bundle = BUNDLES["nonzero"]
        catalog_bytes = len(bundle["catalog_text"].encode())
        manifest_bytes = len(bundle["manifest_text"].encode())
        shard_bytes = sum(len(item["raw_text"].encode()) for item in bundle["shards"])
        exact = 2 * catalog_bytes + manifest_bytes + shard_bytes
        policy = dict(POLICY, max_io_bytes=exact)
        context = self._context(policy=policy)
        self._assert_complete(self._read(context), "nonzero")
        short = self._context(policy=dict(POLICY, max_io_bytes=exact - 1))
        self._assert_rejected(self._read(short), "SYNTHETIC_BUDGET_EXCEEDED")

    def test_exact_shared_payload_budgets_succeed_and_one_less_fails(self):
        totals = BUNDLES["nonzero"]["expected"]["payload_totals"]
        policy = dict(
            POLICY, max_payload_nodes=totals["nodes"],
            max_payload_text_codepoints=totals["text_codepoints"],
            max_payload_depth=totals["max_depth"],
            max_payload_integer_bits=totals["max_integer_bits"])
        context = self._context(policy=policy)
        self._assert_complete(self._read(context), "nonzero")
        for key, value in (("max_payload_nodes", totals["nodes"] - 1),
                           ("max_payload_text_codepoints", totals["text_codepoints"] - 1)):
            short = self._context(policy=dict(policy, **{key: value}))
            self._assert_rejected(self._read(short), "SYNTHETIC_BUDGET_EXCEEDED")

    # ---- R18/R19/R20/R22: controlled time, barrier and final gate ----------
    def test_manual_clock_advance_at_barrier_exceeds_deadline(self):
        clock = self.module.SyntheticClock(mode="manual", initial_ns=0)
        probe = self.module.SyntheticProbe(script=(
            {"stage": "root_locate", "ordinal": 0,
             "action": "barrier", "argument": "hold"},))
        policy = dict(POLICY, max_read_ms=1)
        context = self._context(clock=clock, probe=probe, policy=policy)
        result = {}
        reader = threading.Thread(
            target=lambda: result.update(decision=self._read(context)), daemon=True)
        reader.start()
        self.assertTrue(probe.wait_until_barrier(name="hold", timeout_ms=2000))
        clock.advance(delta_ns=1_000_000)
        probe.release_barrier(name="hold")
        reader.join(timeout=3)
        self.assertFalse(reader.is_alive())
        self._assert_rejected(result["decision"], "SYNTHETIC_BUDGET_EXCEEDED")

    def test_overlapping_read_is_rejected_without_new_budget(self):
        probe = self.module.SyntheticProbe(script=(
            {"stage": "root_locate", "ordinal": 0,
             "action": "barrier", "argument": "overlap"},))
        context = self._context(probe=probe)
        result = {}
        reader = threading.Thread(
            target=lambda: result.update(decision=self._read(context)), daemon=True)
        reader.start()
        self.assertTrue(probe.wait_until_barrier(name="overlap", timeout_ms=2000))
        self._assert_rejected(self._read(context), "SYNTHETIC_SOURCE_UNAVAILABLE")
        probe.release_barrier(name="overlap")
        reader.join(timeout=3)
        self.assertFalse(reader.is_alive())
        self._assert_complete(result["decision"], "nonzero")

    def test_trust_revoked_at_final_gate_is_snapshot_changed(self):
        probe = self.module.SyntheticProbe(script=(
            {"stage": "before_final_qualification", "ordinal": 0,
             "action": "barrier", "argument": "revoke"},))
        context = self._context(probe=probe)
        result = {}
        reader = threading.Thread(
            target=lambda: result.update(decision=self._read(context)), daemon=True)
        reader.start()
        self.assertTrue(probe.wait_until_barrier(name="revoke", timeout_ms=2000))
        context.control.replace_trust(
            publisher_id="fixture-publisher",
            publisher_version="fixture-preparation-v1",
            publisher_epoch="publisher-e2", catalog_epoch="catalog-e2",
            format_epoch="format-e2", publisher_trusted=True,
            catalog_trusted=True, format_trusted=True)
        probe.release_barrier(name="revoke")
        reader.join(timeout=3)
        self.assertFalse(reader.is_alive())
        self._assert_rejected(result["decision"], "SYNTHETIC_SNAPSHOT_CHANGED")

    def test_catalog_replaced_after_initial_read_is_snapshot_changed(self):
        probe = self.module.SyntheticProbe(script=(
            {"stage": "before_final_snapshot", "ordinal": 0,
             "action": "barrier", "argument": "swap-catalog"},))
        context = self._context(probe=probe)
        catalog = os.path.join(context.catalog_root,
                               "10000000-0000-4000-8000-000000000001", "1.json")
        result = {}
        reader = threading.Thread(
            target=lambda: result.update(decision=self._read(context)), daemon=True)
        reader.start()
        self.assertTrue(probe.wait_until_barrier(name="swap-catalog", timeout_ms=2000))
        data = Path(catalog).read_bytes()
        stage = catalog + ".stage"
        Path(stage).write_bytes(data.replace(b'"package_revision":1', b'"package_revision":2'))
        os.replace(stage, catalog)
        probe.release_barrier(name="swap-catalog")
        reader.join(timeout=3)
        self.assertFalse(reader.is_alive())
        self._assert_rejected(result["decision"], "SYNTHETIC_SNAPSHOT_CHANGED")

    # ---- R29/R30: disabled operations and public core boundary -------------
    def test_publish_and_recover_remain_disabled(self):
        context = self._context()
        self._assert_complete(self._read(context), "nonzero")
        publish = context.runtime.publish(
            subject_id="fixture-publisher", output_handle=HANDLES["nonzero"], bundle={})
        recover = context.runtime.recover_original(
            subject_id="fixture-publisher", output_handle=HANDLES["nonzero"])
        self.assertEqual((publish.state, publish.passed, publish.error_code),
                         ("rejected", False, "SYNTHETIC_SOURCE_UNAVAILABLE"))
        self.assertEqual((recover.state, recover.passed, recover.error_code),
                         ("unknown", False, "SYNTHETIC_SOURCE_UNAVAILABLE"))
        self.assertFalse(publish.can_retry_original)
        self.assertFalse(recover.can_retry_original)

    def test_public_row_api_and_private_core_reuse_are_unchanged(self):
        module = self.module
        row_module = importlib.import_module("shadow_rpa.execution.synthetic_row")
        signature = inspect.signature(row_module.decode_synthetic_row)
        self.assertEqual(list(signature.parameters),
                         ["raw", "expected_occurrence_id", "policy"])
        source = Path(module.__file__).read_text()
        tree = ast.parse(source)
        imported = set()
        called = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "shadow_rpa.execution.synthetic_row":
                imported.update(item.name for item in node.names)
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                called.add(node.func.id)
        self.assertIn("_decode_synthetic_row_shared", imported)
        self.assertIn("_RowLedger", imported)
        self.assertIn("_RowCheckpoint", imported)
        self.assertNotIn("decode_synthetic_row", called)


if __name__ == "__main__":
    unittest.main()
