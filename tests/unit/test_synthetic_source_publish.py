"""REQ-DATA-002: synthetic publish/recover minimal slice — ADR-0055 RT-23–RT-28.

Oracles are taken from the frozen independent blueprint and hand-built bytes.
The tests never derive expectations from the runtime under test.
"""
from __future__ import annotations

import ast
import ctypes
import importlib
import inspect
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import threading
import unittest
import uuid
from unittest import mock

MODULE = "shadow_rpa.execution.synthetic_source"
ROOT = Path(__file__).resolve().parents[2]
BLUEPRINT = json.loads(
    (ROOT / "docs/test-reports/evidence/s3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json").read_text())
BUNDLES = {item["label"]: item for item in BLUEPRINT["bundles"]}
HANDLES = {"nonzero": "out-nonzero", "zero": "out-zero"}
UNAVAILABLE = "SYNTHETIC_SOURCE_UNAVAILABLE"
TRUST = "SYNTHETIC_TRUST_UNAVAILABLE"
BUDGET = "SYNTHETIC_BUDGET_EXCEEDED"
PACKAGE = "SYNTHETIC_PACKAGE_INVALID"
SNAPSHOT = "SYNTHETIC_SNAPSHOT_CHANGED"
CONFLICT = "SYNTHETIC_REGISTRATION_CONFLICT"
FORMAT = "SYNTHETIC_FORMAT_UNSUPPORTED"
MISSING = "RED: synthetic publish/recover operation ledger is not implemented"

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
    binding = _catalog(bundle)["output_binding"]
    catalog = _catalog(bundle)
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


def _bundle(label="nonzero", *, catalog_bytes=None, manifest_bytes=None, shard_texts=None):
    selected = BUNDLES[label]
    manifest = _manifest(selected)
    shards = []
    for shard in manifest["shards"]:
        raw = shard_texts.get(shard["shard_id"]) if shard_texts else None
        if raw is None:
            raw = next(item["raw_text"] for item in selected["shards"]
                       if item["shard_id"] == shard["shard_id"])
        shards.append((uuid.UUID(shard["shard_id"]), raw.encode("utf-8")))
    return dict(
        catalog_bytes=(selected["catalog_text"].encode("utf-8")
                       if catalog_bytes is None else catalog_bytes),
        manifest_bytes=(selected["manifest_text"].encode("utf-8")
                        if manifest_bytes is None else manifest_bytes),
        shards=tuple(shards),
    )


def _mutated_catalog(label, **changes):
    data = json.loads(BUNDLES[label]["catalog_text"])
    data.update(changes)
    return json.dumps(data, separators=(",", ":")).encode("utf-8")


def _control(module, *, trust_overrides=None, authorization="publish-fixture-r1"):
    outputs = tuple(_output(BUNDLES[label], handle) for label, handle in HANDLES.items())
    publisher = dict(
        subject_id="fixture-publisher", authorization_revision=authorization,
        publish_handles=tuple(HANDLES.values()), read_handles=(),
    )
    reader = dict(
        subject_id="fixture-reader", authorization_revision="current-r1",
        publish_handles=(), read_handles=tuple(HANDLES.values()),
    )
    proxy = dict(
        subject_id="proxy-publisher", authorization_revision="proxy-r1",
        publish_handles=(HANDLES["nonzero"],), read_handles=(),
    )
    trust = dict(
        publisher_id="fixture-publisher", publisher_version="fixture-preparation-v1",
        publisher_epoch="publisher-e1", catalog_epoch="catalog-e1",
        format_epoch="format-e1", catalog_format_version=1, format_version=1,
        publisher_trusted=True, catalog_trusted=True, format_trusted=True,
    )
    if trust_overrides:
        trust.update(trust_overrides)
    return module.SyntheticControlFixture(
        subjects=(publisher, reader, proxy), outputs=outputs, trust=(trust,))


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


class _EvilKey(str):
    def __eq__(self, other):
        raise AssertionError("str subclass key __eq__ hook triggered")

    def __hash__(self):
        return str.__hash__(self)


class _Evil:
    def __eq__(self, other):
        raise AssertionError("__eq__ hook triggered")

    def __hash__(self):
        raise AssertionError("__hash__ hook triggered")

    def __len__(self):
        raise AssertionError("__len__ hook triggered")

    def __iter__(self):
        raise AssertionError("__iter__ hook triggered")

    def __bool__(self):
        raise AssertionError("__bool__ hook triggered")

    def __repr__(self):
        raise AssertionError("__repr__ hook triggered")

    def __str__(self):
        raise AssertionError("__str__ hook triggered")


class SyntheticPublishRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.module = _module()
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="shadow-rpa-publish-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _context(self, *, label="nonzero", policy=None, clock=None, probe=None,
                 control=None, script=()):
        module = self.module
        suffix = uuid.uuid4().hex
        catalog_root = os.path.join(self.tmp, "catalog-" + suffix)
        package_root = os.path.join(self.tmp, "package-" + suffix)
        control = control or _control(module)
        clock = clock or module.SyntheticClock(mode="manual", initial_ns=0)
        probe = probe or module.SyntheticProbe(script=script)
        decision = module.create_synthetic_runtime(
            catalog_root=catalog_root, package_root=package_root,
            control=control, clock=clock, probe=probe,
            policy=dict(POLICY) if policy is None else dict(policy))
        self.assertTrue(decision.passed, decision.error_code)
        return dict(
            runtime=decision.take_runtime(), catalog_root=catalog_root,
            package_root=package_root, control=control, clock=clock,
            probe=probe, label=label,
        )

    def _publish(self, context, bundle=None, *, subject_id="fixture-publisher",
                 output_handle=None, state="published", passed=True, code=None,
                 can_retry=False):
        output_handle = output_handle or HANDLES[context["label"]]
        decision = context["runtime"].publish(
            subject_id=subject_id, output_handle=output_handle,
            bundle=_bundle(context["label"]) if bundle is None else bundle)
        self.assertEqual(
            (decision.state, decision.passed, decision.error_code,
             decision.can_retry_original),
            (state, passed, code, can_retry))
        return decision

    def _recover(self, context, *, subject_id="fixture-publisher", output_handle=None,
                 state="committed_same", passed=True, code=None, can_retry=False):
        output_handle = output_handle or HANDLES[context["label"]]
        decision = context["runtime"].recover_original(
            subject_id=subject_id, output_handle=output_handle)
        self.assertEqual(
            (decision.state, decision.passed, decision.error_code,
             decision.can_retry_original),
            (state, passed, code, can_retry))
        return decision

    def _paths(self, context):
        catalog = _catalog(BUNDLES[context["label"]])
        revision = catalog["package_revision"]
        return dict(
            catalog=os.path.join(context["catalog_root"], catalog["package_id"],
                                 str(revision) + ".json"),
            package=os.path.join(context["package_root"], catalog["package_id"], str(revision)),
        )

    @staticmethod
    def _script(*items):
        return tuple(dict(stage=stage, ordinal=ordinal, action=action, argument=argument)
                     for stage, ordinal, action, argument in items)

    # P01–P10: publish happy path, exact types, qualification and budgets.
    def test_p01_public_api_decision_and_overlap_surface(self):
        context = self._context()
        runtime = context["runtime"]
        publish_sig = inspect.signature(runtime.publish)
        recover_sig = inspect.signature(runtime.recover_original)
        self.assertEqual(list(publish_sig.parameters), ["subject_id", "output_handle", "bundle"])
        self.assertEqual(list(recover_sig.parameters), ["subject_id", "output_handle"])
        self.assertTrue(all(p.kind is inspect.Parameter.KEYWORD_ONLY
                            for p in publish_sig.parameters.values()))
        self.assertTrue(all(p.kind is inspect.Parameter.KEYWORD_ONLY
                            for p in recover_sig.parameters.values()))
        decision = self._publish(context)
        self.assertEqual(decision.state, "published")
        self.assertTrue(getattr(decision, "__slots__", None))
        with self.assertRaises(Exception):
            decision.state = "changed"
        self.assertEqual(hash(decision), hash(decision))
        self.assertNotIn("catalog_bytes", repr(decision))
        self.assertNotIn("shards", str(decision))
        self.assertFalse(hasattr(decision, "copy_rows"))

    def test_p02_bundle_exact_types_and_no_unknown_hooks(self):
        context = self._context()
        for label, bundle in (
            ("empty", {}),
            ("extra", dict(_bundle(), extra=b"x")),
            ("subclass", type("DictSub", (dict,), {})(_bundle())),
            ("list", [_bundle()]),
            ("bytes_subclass", dict(_bundle(), catalog_bytes=type(
                "BytesSub", (bytes,), {})(_bundle()["catalog_bytes"]))),
            ("shards_list", dict(_bundle(), shards=list(_bundle()["shards"]))),
            ("item_list", dict(_bundle(), shards=(list(_bundle()["shards"][0]),))),
            ("uuid_string", dict(_bundle(), shards=(
                (str(_bundle()["shards"][0][0]), _bundle()["shards"][0][1]),))),
            ("str_subclass_key", {
                "catalog_bytes": _bundle()["catalog_bytes"],
                "manifest_bytes": _bundle()["manifest_bytes"],
                "shards": _bundle()["shards"],
                _EvilKey("extra"): b"x",
            }),
            ("str_subclass_only_key", {
                _EvilKey("catalog_bytes"): _bundle()["catalog_bytes"],
                _EvilKey("manifest_bytes"): _bundle()["manifest_bytes"],
                _EvilKey("shards"): _bundle()["shards"],
            }),
        ):
            with self.subTest(label=label):
                self._publish(context, bundle, state="rejected", passed=False,
                              code=UNAVAILABLE)
        self._publish(context, _Evil(), state="rejected", passed=False, code=UNAVAILABLE)

    def test_p03_publisher_identity_scope_and_gate_precedence(self):
        context = self._context()
        for subject in ("fixture-reader", "proxy-publisher", "unknown-subject"):
            with self.subTest(subject=subject):
                self._publish(context, subject_id=subject, state="rejected",
                              passed=False, code=UNAVAILABLE)
        self._publish(context)

    def test_p04_initial_trust_gate(self):
        for field in ("publisher_trusted", "catalog_trusted", "format_trusted"):
            with self.subTest(field=field):
                context = self._context(control=_control(
                    self.module, trust_overrides={field: False}))
                self._publish(context, state="rejected", passed=False, code=TRUST)
                self.assertFalse(os.path.exists(self._paths(context)["catalog"]))

    def test_p05_schema_format_and_binding_errors(self):
        context = self._context()
        self._publish(context,
                      _bundle(catalog_bytes=_mutated_catalog("nonzero", format_version=2)),
                      state="rejected", passed=False, code=FORMAT)
        self._publish(context,
                      _bundle(catalog_bytes=_mutated_catalog("nonzero", registration_id="bad")),
                      state="rejected", passed=False, code=PACKAGE)
        self._publish(context, _bundle(manifest_bytes=b"{}"),
                      state="rejected", passed=False, code=PACKAGE)
        self._publish(context)

    def test_p06_shared_row_ledger_cumulative_budget(self):
        policy = dict(POLICY, max_payload_nodes=1)
        context = self._context(policy=policy)
        self._publish(context, state="rejected", passed=False, code=BUDGET)
        self.assertFalse(os.path.exists(self._paths(context)["catalog"]))
        source = Path(self.module.__file__).read_text()
        tree = ast.parse(source)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "shadow_rpa.execution.synthetic_row":
                imported.update(alias.name for alias in node.names)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id == "json.loads":
                    self.fail("publish must not use json.loads as business parser")
        self.assertIn("_decode_synthetic_row_shared", imported)

    def test_p07_deadline_and_byte_budgets_are_separate(self):
        probe = self.module.SyntheticProbe(script=self._script(
            ("package_before_publish", 0, "advance_time", 1_000_000)))
        context = self._context(policy=dict(POLICY, max_read_ms=1), probe=probe)
        self._publish(context, state="rejected", passed=False, code=BUDGET)
        context = self._context(policy=dict(POLICY, max_io_bytes=1))
        self._publish(context, state="rejected", passed=False, code=BUDGET)
        context = self._context(policy=dict(POLICY, max_catalog_bytes=1))
        self._publish(context, state="rejected", passed=False, code=BUDGET)
        context = self._context()
        self._publish(context)
        counters = [event["counters"] for event in context["probe"].copy_trace()]
        self.assertTrue(any("write_bytes" in counter and "io_bytes" in counter
                            for counter in counters))

    def test_p08_permissions_and_readback_without_effect(self):
        context = self._context()
        self._publish(context)
        paths = self._paths(context)
        self.assertEqual(stat.S_IMODE(os.stat(paths["catalog"]).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(paths["package"]).st_mode), 0o700)
        manifest = os.path.join(paths["package"], "manifest.json")
        self.assertEqual(stat.S_IMODE(os.stat(manifest).st_mode), 0o600)
        self.assertEqual(Path(paths["catalog"]).read_bytes(),
                         BUNDLES["nonzero"]["catalog_text"].encode("utf-8"))

    def test_p09_two_effect_points_and_gate_trace_order(self):
        context = self._context()
        self._publish(context)
        stages = [event["stage"] for event in context["probe"].copy_trace()]
        self.assertLess(stages.index("package_before_publish"),
                        stages.index("package_after_publish"))
        self.assertLess(stages.index("package_after_publish"),
                        stages.index("catalog_before_publish"))
        self.assertLess(stages.index("catalog_before_publish"),
                        stages.index("catalog_after_publish"))

    def test_p10_no_replace_capability_failure_is_disabled(self):
        context = self._context()
        with mock.patch.object(self.module, "_publish_no_replace", create=True,
                               side_effect=OSError("capability failed")):
            self._publish(context, state="rejected", passed=False, code=UNAVAILABLE)
        self.assertFalse(os.path.exists(self._paths(context)["catalog"]))
        self.assertFalse(os.path.exists(self._paths(context)["package"]))

    # P11–P17: reuse, conflict, ledger lifecycle.
    def test_p11_same_fact_reuses_original_registration(self):
        context = self._context()
        self._publish(context)
        catalog_path = self._paths(context)["catalog"]
        before = os.stat(catalog_path)
        self._publish(context, state="reused")
        after = os.stat(catalog_path)
        self.assertEqual((before.st_dev, before.st_ino), (after.st_dev, after.st_ino))

    def test_p12_different_fact_conflicts_without_overwrite(self):
        context = self._context()
        self._publish(context)
        catalog_path = self._paths(context)["catalog"]
        before = Path(catalog_path).read_bytes()
        different = before + b"\n"
        self._publish(context, _bundle(catalog_bytes=different),
                      state="conflict", passed=False, code=CONFLICT)
        self.assertEqual(Path(catalog_path).read_bytes(), before)

    def test_p13_orphan_cannot_be_patched(self):
        context = self._context()
        catalog = _catalog(BUNDLES["nonzero"])
        package_parent = os.path.join(context["package_root"], catalog["package_id"])
        os.mkdir(package_parent, 0o700)
        revision_dir = os.path.join(package_parent, str(catalog["package_revision"]))
        os.mkdir(revision_dir, 0o700)
        _write_exclusive(os.path.join(revision_dir, "manifest.json"),
                         BUNDLES["nonzero"]["manifest_text"].encode("utf-8"))
        os.mkdir(os.path.join(revision_dir, "shards"), 0o700)
        decision = context["runtime"].publish(
            subject_id="fixture-publisher", output_handle=HANDLES["nonzero"],
            bundle=_bundle())
        self.assertEqual(decision.passed, False)
        self.assertIn(decision.state, ("unknown", "conflict"))
        self.assertFalse(os.path.exists(self._paths(context)["catalog"]))

    def test_p14_single_original_ledger_per_output(self):
        context = self._context(script=self._script(
            ("before_response", 0, "drop_response", None)))
        self._publish(context, state="unknown", passed=False, code=UNAVAILABLE)
        self._publish(context, state="rejected", passed=False, code=UNAVAILABLE)

    def test_p15_completed_replay_uses_remaining_ledger_budget(self):
        context = self._context()
        self._publish(context)
        context["clock"].advance(delta_ns=6_000_000_000)
        self._publish(context, state="rejected", passed=False, code=BUDGET)

    def test_p16_other_output_has_independent_ledger(self):
        context = self._context()
        self._publish(context)
        other = _bundle("zero")
        decision = context["runtime"].publish(
            subject_id="fixture-publisher", output_handle=HANDLES["zero"], bundle=other)
        self.assertEqual(decision.state, "published")
        self.assertTrue(decision.passed)

    def test_p17_close_destroys_ledger_availability(self):
        context = self._context()
        self._publish(context)
        self.assertIsNone(context["runtime"].close())
        self._recover(context, state="unknown", passed=False, code=UNAVAILABLE)

    # P18–P28: recover and overlap.
    def test_p18_no_ledger_recover_is_unknown_with_zero_lookup(self):
        context = self._context()
        self._recover(context, state="unknown", passed=False, code=UNAVAILABLE)
        self.assertNotIn("recovery_before_lookup",
                         [event["stage"] for event in context["probe"].copy_trace()])

    def test_p19_recover_requires_current_publish_qualification(self):
        context = self._context()
        self._publish(context)
        context["control"].replace_subject(
            subject_id="fixture-publisher", authorization_revision="publish-fixture-r2",
            publish_handles=tuple(HANDLES.values()), read_handles=())
        self._recover(context, state="unknown", passed=False, code=SNAPSHOT)

    def test_p20_recover_attempts_and_cumulative_limit(self):
        context = self._context(policy=dict(POLICY, max_recovery_attempts=0),
                                script=self._script(
                                    ("package_before_publish", 0, "raise_before_effect", None)))
        self._publish(context, state="rejected", passed=False, code=UNAVAILABLE)
        self._recover(context, state="unknown", passed=False, code=BUDGET)
        self.assertNotIn("recovery_before_lookup",
                         [event["stage"] for event in context["probe"].copy_trace()])

    def test_p21_recover_uses_original_publish_t0(self):
        context = self._context()
        self._publish(context)
        context["clock"].advance(delta_ns=6_000_000_000)
        self._recover(context, state="unknown", passed=False, code=BUDGET)

    def test_p22_committed_same_recover(self):
        context = self._context()
        self._publish(context)
        decision = self._recover(context)
        self.assertIsNone(decision.error_code)
        self.assertFalse(decision.can_retry_original)
        self.assertFalse(hasattr(decision, "copy_rows"))

    def test_p23_recover_committed_conflict(self):
        context = self._context()
        self._publish(context)
        catalog_path = self._paths(context)["catalog"]
        Path(catalog_path).write_bytes(
            BUNDLES["nonzero"]["catalog_text"].encode("utf-8") + b"\n")
        self._recover(context, state="conflict", passed=False, code=CONFLICT)

    def test_p24_not_committed_only_with_full_negative_proof(self):
        context = self._context(script=self._script(
            ("package_before_publish", 0, "raise_before_effect", None)))
        self._publish(context, state="rejected", passed=False, code=UNAVAILABLE)
        self.assertFalse(os.path.exists(self._paths(context)["package"]))
        self._recover(context, state="not_committed", passed=False,
                      code=UNAVAILABLE, can_retry=True)

    def test_p25_effects_after_failure_are_unknown(self):
        context = self._context(script=self._script(
            ("package_after_publish", 0, "raise_after_effect", None)))
        self._publish(context, state="unknown", passed=False, code=UNAVAILABLE)
        self._recover(context, state="unknown", passed=False, code=UNAVAILABLE)

    def test_p26_lost_response_is_unknown(self):
        context = self._context(script=self._script(
            ("before_response", 0, "drop_response", None)))
        self._publish(context, state="unknown", passed=False, code=UNAVAILABLE)
        self.assertTrue(os.path.exists(self._paths(context)["catalog"]))
        self._recover(context, state="committed_same")

    def test_p27_retry_flag_requires_current_gate(self):
        context = self._context(script=self._script(
            ("package_before_publish", 0, "raise_before_effect", None)))
        self._publish(context, state="rejected", passed=False, code=UNAVAILABLE)
        context["control"].replace_trust(
            publisher_id="fixture-publisher", publisher_version="fixture-preparation-v1",
            publisher_epoch="publisher-e2", catalog_epoch="catalog-e2",
            format_epoch="format-e2", publisher_trusted=True,
            catalog_trusted=True, format_trusted=False)
        self._recover(context, state="unknown", passed=False, code=SNAPSHOT,
                      can_retry=False)

    def test_p28_publish_recover_overlap_and_trace_redaction(self):
        context = self._context(script=self._script(
            ("package_before_publish", 0, "barrier", "hold-publish")))
        result = {}

        def worker():
            result["decision"] = context["runtime"].publish(
                subject_id="fixture-publisher", output_handle=HANDLES["nonzero"],
                bundle=_bundle())

        thread = threading.Thread(target=worker)
        thread.start()
        try:
            self.assertTrue(context["probe"].wait_until_barrier(
                name="hold-publish", timeout_ms=5000))
            decision = context["runtime"].recover_original(
                subject_id="fixture-publisher", output_handle=HANDLES["nonzero"])
            self.assertEqual((decision.state, decision.passed, decision.error_code),
                             ("unknown", False, UNAVAILABLE))
        finally:
            context["probe"].release_barrier(name="hold-publish")
            thread.join(timeout=10)
        self.assertFalse(thread.is_alive())
        self.assertEqual(result["decision"].state, "published")
        for event in context["probe"].copy_trace():
            serialized = json.dumps(event)
            for forbidden in ("catalog_bytes", "manifest_bytes", "sha256", "/tmp/"):
                self.assertNotIn(forbidden, serialized)


if __name__ == "__main__":
    unittest.main()
