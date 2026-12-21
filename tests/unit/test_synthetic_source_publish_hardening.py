"""REQ-DATA-002: synthetic publish effect identity hardening — ADR-0056 H01–H14.

Oracles are taken from the frozen independent blueprint, hand-built byte facts and
the frozen ADR-0055 state table. The tests never derive expectations from the
runtime under test.
"""
from __future__ import annotations

import ast
import importlib
import inspect
import json
import os
from pathlib import Path
import shutil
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
MISSING = "RED: synthetic publish effect identity hardening is not implemented"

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


def _bundle(label="nonzero"):
    selected = BUNDLES[label]
    manifest = _manifest(selected)
    shards = []
    for shard in manifest["shards"]:
        raw = next(item["raw_text"] for item in selected["shards"]
                   if item["shard_id"] == shard["shard_id"])
        shards.append((uuid.UUID(shard["shard_id"]), raw.encode("utf-8")))
    return dict(
        catalog_bytes=selected["catalog_text"].encode("utf-8"),
        manifest_bytes=selected["manifest_text"].encode("utf-8"),
        shards=tuple(shards),
    )


def _control(module):
    outputs = tuple(_output(BUNDLES[label], handle) for label, handle in HANDLES.items())
    publisher = dict(
        subject_id="fixture-publisher", authorization_revision="publish-fixture-r1",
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
    return module.SyntheticControlFixture(
        subjects=(publisher, reader, proxy), outputs=outputs, trust=(trust,))


class PublishEffectIdentityHardeningTests(unittest.TestCase):
    def setUp(self):
        self.module = _module()
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="shadow-rpa-hardening-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _context(self, *, label="nonzero", policy=None, probe=None, script=()):
        module = self.module
        suffix = uuid.uuid4().hex
        catalog_root = os.path.join(self.tmp, "catalog-" + suffix)
        package_root = os.path.join(self.tmp, "package-" + suffix)
        clock = module.SyntheticClock(mode="manual", initial_ns=0)
        probe = probe or module.SyntheticProbe(script=script)
        decision = module.create_synthetic_runtime(
            catalog_root=catalog_root, package_root=package_root,
            control=_control(module), clock=clock, probe=probe,
            policy=dict(POLICY) if policy is None else dict(policy))
        self.assertTrue(decision.passed, decision.error_code)
        return dict(
            runtime=decision.take_runtime(), catalog_root=catalog_root,
            package_root=package_root, clock=clock, probe=probe, label=label,
        )

    @staticmethod
    def _script(*items):
        return tuple(dict(stage=stage, ordinal=ordinal, action=action, argument=argument)
                     for stage, ordinal, action, argument in items)

    def _paths(self, context):
        catalog = _catalog(BUNDLES[context["label"]])
        revision = catalog["package_revision"]
        return dict(
            catalog=os.path.join(context["catalog_root"], catalog["package_id"],
                                 str(revision) + ".json"),
            package=os.path.join(context["package_root"], catalog["package_id"], str(revision)),
            catalog_parent=os.path.join(context["catalog_root"], catalog["package_id"]),
            package_parent=os.path.join(context["package_root"], catalog["package_id"]),
        )

    def _assert_decision(self, decision, expected):
        self.assertEqual(
            (decision.state, decision.passed, decision.error_code,
             decision.can_retry_original),
            expected)
        self.assertIs(type(decision).__module__, self.module.__name__)
        self.assertFalse(hasattr(decision, "copy_rows"))

    def _publish(self, context, expected):
        decision = context["runtime"].publish(
            subject_id="fixture-publisher",
            output_handle=HANDLES[context["label"]],
            bundle=_bundle(context["label"]))
        self._assert_decision(decision, expected)
        return decision

    def _recover(self, context, expected):
        decision = context["runtime"].recover_original(
            subject_id="fixture-publisher",
            output_handle=HANDLES[context["label"]])
        self._assert_decision(decision, expected)
        return decision

    def _publish_at_barrier(self, context, barrier, action):
        result = {}

        def worker():
            result["decision"] = context["runtime"].publish(
                subject_id="fixture-publisher",
                output_handle=HANDLES[context["label"]],
                bundle=_bundle(context["label"]))

        thread = threading.Thread(target=worker)
        thread.start()
        try:
            self.assertTrue(context["probe"].wait_until_barrier(
                name=barrier, timeout_ms=5000))
            action()
        finally:
            context["probe"].release_barrier(name=barrier)
            thread.join(timeout=10)
        self.assertFalse(thread.is_alive())
        return result["decision"]

    def _assert_no_stage_residue(self, context):
        for root in (context["catalog_root"], context["package_root"]):
            for dirpath, dirnames, filenames in os.walk(root):
                for name in dirnames + filenames:
                    self.assertFalse(name.startswith(".stage-"),
                                     os.path.join(dirpath, name))
                self.assertNotIn("shards", dirnames)
                self.assertFalse([name for name in filenames if name.endswith(".jsonl")])

    # ---- H01: static guard and public surface ------------------------------
    def test_h01_static_guard_fd_bound_primitive_and_public_surface(self):
        module = self.module
        self.assertEqual(module.__all__, [
            "RuntimeCreationDecision", "SyntheticRuntime", "SyntheticControlFixture",
            "SyntheticClock", "SyntheticProbe", "create_synthetic_runtime"])
        context = self._context()
        runtime = context["runtime"]
        self.assertEqual(
            list(inspect.signature(runtime.publish).parameters),
            ["subject_id", "output_handle", "bundle"])
        self.assertEqual(
            list(inspect.signature(runtime.recover_original).parameters),
            ["subject_id", "output_handle"])
        self.assertEqual(
            list(inspect.signature(runtime.read).parameters),
            ["subject_id", "output_handle"])
        self.assertTrue(all(
            p.kind is inspect.Parameter.KEYWORD_ONLY
            for p in inspect.signature(runtime.read).parameters.values()))
        self.assertEqual(list(inspect.signature(runtime.close).parameters), [])
        factory = inspect.signature(module.create_synthetic_runtime)
        self.assertEqual(
            list(factory.parameters),
            ["catalog_root", "package_root", "control", "clock", "probe",
             "policy", "kwargs"])
        self.assertTrue(all(
            p.kind in (inspect.Parameter.KEYWORD_ONLY,
                       inspect.Parameter.VAR_KEYWORD)
            for p in factory.parameters.values()))
        source = Path(module.__file__).read_text()
        tree = ast.parse(source)
        functions = {node.name: node for node in tree.body
                     if isinstance(node, ast.FunctionDef)}
        fn = functions["_publish_no_replace"]
        self.assertEqual([arg.arg for arg in fn.args.args],
                         ["parent_fd", "source_name", "target_name"])
        self.assertEqual([arg.arg for arg in fn.args.kwonlyargs], ["directory"])
        self.assertEqual(fn.args.posonlyargs, [])
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant):
                self.assertNotEqual(node.value, -100,
                                    "AT_FDCWD must not be used for publish effects")
            if (isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub)
                    and isinstance(node.operand, ast.Constant)
                    and node.operand.value == 100):
                self.fail("AT_FDCWD (-100) must not be used for publish effects")
            if isinstance(node, ast.Name):
                self.assertNotEqual(node.id, "AT_FDCWD",
                                    "AT_FDCWD must not be used for publish effects")
        rename_calls = 0
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in ("renameatx_np", "renameat2")):
                rename_calls += 1
                self.assertGreaterEqual(len(node.args), 3)
                self.assertIsInstance(node.args[0], ast.Name)
                self.assertEqual(node.args[0].id, "parent_fd")
                self.assertIsInstance(node.args[2], ast.Name)
                self.assertEqual(node.args[2].id, "parent_fd")
        self.assertGreaterEqual(rename_calls, 2)
        publish_node = None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == "_publish":
                publish_node = node
                break
        self.assertIsNotNone(publish_node)
        for inner in ast.walk(publish_node):
            if isinstance(inner, ast.Attribute):
                self.assertNotIn(inner.attr, ("_package_root", "_catalog_root"),
                                 "publish must not build paths from root strings")

    # ---- H02: root path replacement does not redirect effects --------------
    def test_h02_root_path_replacement_has_zero_redirection(self):
        context = self._context()
        moved = {
            "catalog": context["catalog_root"] + "-moved",
            "package": context["package_root"] + "-moved",
        }
        for key in ("catalog", "package"):
            os.rename(context[key + "_root"], moved[key])
            os.mkdir(context[key + "_root"], 0o700)
        self._publish(context, ("published", True, None, False))
        self.assertEqual(os.listdir(context["catalog_root"]), [])
        self.assertEqual(os.listdir(context["package_root"]), [])
        catalog = _catalog(BUNDLES["nonzero"])
        revision = str(catalog["package_revision"])
        package_dir = os.path.join(moved["package"], catalog["package_id"], revision)
        catalog_file = os.path.join(moved["catalog"], catalog["package_id"],
                                    revision + ".json")
        self.assertEqual(sorted(os.listdir(package_dir)), ["manifest.json", "shards"])
        self.assertEqual(Path(catalog_file).read_bytes(),
                         BUNDLES["nonzero"]["catalog_text"].encode("utf-8"))
        read = context["runtime"].read(
            subject_id="fixture-reader", output_handle=HANDLES["nonzero"])
        self.assertEqual((read.state, read.passed, read.error_code),
                         ("read_complete", True, None))
        self.assertEqual(read.copy_rows(), BUNDLES["nonzero"]["expected"]["rows"])
        self._recover(context, ("committed_same", True, None, False))

    # ---- H03–H05: package parent replaced / removed before package effect ---
    def test_h03_package_parent_replaced_with_empty_dir_is_snapshot_changed(self):
        context = self._context(script=self._script(
            ("package_before_publish", 0, "barrier", "swap-package-parent")))
        parent = self._paths(context)["package_parent"]
        old = parent + "-old"

        def swap():
            os.rename(parent, old)
            os.mkdir(parent, 0o700)

        decision = self._publish_at_barrier(context, "swap-package-parent", swap)
        self._assert_decision(decision, ("rejected", False, SNAPSHOT, False))
        self.assertEqual(os.listdir(parent), [])
        self.assertEqual(os.listdir(old), [])
        self.assertFalse(os.path.exists(self._paths(context)["catalog"]))
        self._recover(context, ("not_committed", False, UNAVAILABLE, True))
        events = {event["stage"]: event for event in context["probe"].copy_trace()}
        self.assertEqual(events["package_before_publish"]["error_code"], SNAPSHOT)

    def test_h04_package_parent_replaced_by_symlink_or_file_is_snapshot_changed(self):
        for kind in ("symlink", "file"):
            with self.subTest(kind=kind):
                context = self._context(script=self._script(
                    ("package_before_publish", 0, "barrier", "swap-package-parent-" + kind)))
                parent = self._paths(context)["package_parent"]
                old = parent + "-old"
                target = os.path.join(self.tmp, "target-" + uuid.uuid4().hex)
                os.mkdir(target, 0o700)

                def swap():
                    os.rename(parent, old)
                    if kind == "symlink":
                        os.symlink(target, parent)
                    else:
                        with open(parent, "wb") as handle:
                            handle.write(b"sentinel")

                decision = self._publish_at_barrier(
                    context, "swap-package-parent-" + kind, swap)
                self._assert_decision(decision, ("rejected", False, SNAPSHOT, False))
                self.assertEqual(os.listdir(old), [])
                if kind == "symlink":
                    self.assertTrue(os.path.islink(parent))
                    self.assertEqual(os.listdir(target), [])
                else:
                    self.assertEqual(Path(parent).read_bytes(), b"sentinel")
                self.assertFalse(os.path.exists(self._paths(context)["catalog"]))
                events = {event["stage"]: event
                          for event in context["probe"].copy_trace()}
                self.assertEqual(
                    events["package_before_publish"]["error_code"], SNAPSHOT)
                self._recover(context, ("unknown", False, UNAVAILABLE, False))

    def test_h05_package_parent_removed_is_snapshot_changed_and_retryable(self):
        context = self._context(script=self._script(
            ("package_before_publish", 0, "barrier", "remove-package-parent")))
        parent = self._paths(context)["package_parent"]
        old = parent + "-old"

        decision = self._publish_at_barrier(
            context, "remove-package-parent", lambda: os.rename(parent, old))
        self._assert_decision(decision, ("rejected", False, SNAPSHOT, False))
        self.assertEqual(os.listdir(old), [])
        self.assertFalse(os.path.exists(self._paths(context)["catalog"]))
        self._recover(context, ("not_committed", False, UNAVAILABLE, True))
        self._publish(context, ("published", True, None, False))
        self.assertTrue(os.path.exists(self._paths(context)["catalog"]))
        self.assertTrue(os.path.exists(self._paths(context)["package"]))

    # ---- H06–H07: catalog parent replaced before catalog effect ------------
    def test_h06_catalog_parent_replaced_with_empty_dir_is_unknown_snapshot(self):
        context = self._context(script=self._script(
            ("catalog_before_publish", 0, "barrier", "swap-catalog-parent")))
        parent = self._paths(context)["catalog_parent"]
        old = parent + "-old"

        def swap():
            os.rename(parent, old)
            os.mkdir(parent, 0o700)

        decision = self._publish_at_barrier(context, "swap-catalog-parent", swap)
        self._assert_decision(decision, ("unknown", False, SNAPSHOT, False))
        self.assertEqual(os.listdir(parent), [])
        self.assertEqual(os.listdir(old), [])
        self.assertTrue(os.path.exists(self._paths(context)["package"]))
        self.assertFalse(os.path.exists(self._paths(context)["catalog"]))
        self._recover(context, ("unknown", False, UNAVAILABLE, False))
        events = {event["stage"]: event for event in context["probe"].copy_trace()}
        self.assertEqual(events["catalog_before_publish"]["error_code"], SNAPSHOT)

    def test_h07_catalog_parent_replaced_by_symlink_is_unknown_snapshot(self):
        context = self._context(script=self._script(
            ("catalog_before_publish", 0, "barrier", "symlink-catalog-parent")))
        parent = self._paths(context)["catalog_parent"]
        old = parent + "-old"
        target = os.path.join(self.tmp, "target-" + uuid.uuid4().hex)
        os.mkdir(target, 0o700)

        def swap():
            os.rename(parent, old)
            os.symlink(target, parent)

        decision = self._publish_at_barrier(
            context, "symlink-catalog-parent", swap)
        self._assert_decision(decision, ("unknown", False, SNAPSHOT, False))
        self.assertTrue(os.path.islink(parent))
        self.assertEqual(os.listdir(target), [])
        self.assertEqual(os.listdir(old), [])
        self.assertTrue(os.path.exists(self._paths(context)["package"]))
        events = {event["stage"]: event
                  for event in context["probe"].copy_trace()}
        self.assertEqual(events["catalog_before_publish"]["error_code"], SNAPSHOT)
        self._recover(context, ("unknown", False, UNAVAILABLE, False))

    # ---- H08–H09: probe failures clean staging completely ------------------
    def test_h08_pre_effect_failure_cleans_all_staging(self):
        context = self._context(script=self._script(
            ("package_before_publish", 0, "raise_before_effect", None)))
        self._publish(context, ("rejected", False, UNAVAILABLE, False))
        self._assert_no_stage_residue(context)
        self.assertTrue(os.path.isdir(self._paths(context)["package_parent"]))
        self.assertTrue(os.path.isdir(self._paths(context)["catalog_parent"]))
        self.assertFalse(os.path.exists(self._paths(context)["package"]))
        self.assertFalse(os.path.exists(self._paths(context)["catalog"]))
        self._recover(context, ("not_committed", False, UNAVAILABLE, True))

    def test_h09_catalog_effect_failure_cleans_catalog_stage(self):
        context = self._context(script=self._script(
            ("catalog_before_publish", 0, "raise_before_effect", None)))
        self._publish(context, ("unknown", False, UNAVAILABLE, False))
        self.assertEqual(os.listdir(self._paths(context)["catalog_parent"]), [])
        self.assertTrue(os.path.exists(self._paths(context)["package"]))
        self.assertFalse(os.path.exists(self._paths(context)["catalog"]))
        self._recover(context, ("unknown", False, UNAVAILABLE, False))

    # ---- H10–H12: raw/arbitrary exception windows --------------------------
    def test_h10_post_effect_staging_exception_is_unknown(self):
        original = self.module.SyntheticRuntime._write_staged
        for exc in (OSError, ValueError, TypeError, AssertionError):
            with self.subTest(exc=exc.__name__):
                context = self._context()
                roles = []

                def fake(self_, parent_fd, name, data, state, role, t0,
                         _exc=exc, _roles=roles):
                    _roles.append(role)
                    if role == "catalog":
                        raise _exc("injected catalog staging failure")
                    return original(self_, parent_fd, name, data, state, role, t0)

                with mock.patch.object(self.module.SyntheticRuntime,
                                       "_write_staged", new=fake):
                    self._publish(context, ("unknown", False, UNAVAILABLE, False))
                self.assertEqual(roles.count("catalog"), 1)
                self.assertTrue(os.path.exists(self._paths(context)["package"]))
                self.assertEqual(os.listdir(self._paths(context)["catalog_parent"]), [])
                self.assertFalse(os.path.exists(self._paths(context)["catalog"]))
                self._recover(context, ("unknown", False, UNAVAILABLE, False))
                for event in context["probe"].copy_trace():
                    self.assertIn("error_code", event)
                    serialized = json.dumps(event)
                    for forbidden in ("/tmp/", "catalog_bytes", "manifest_bytes", "sha256",
                                      context["catalog_root"], context["package_root"],
                                      self.tmp):
                        self.assertNotIn(forbidden, serialized)

    def test_h11_pre_effect_staging_exception_is_rejected_and_retryable(self):
        original = self.module.SyntheticRuntime._write_staged
        for exc in (OSError, ValueError, TypeError, AssertionError):
            with self.subTest(exc=exc.__name__):
                context = self._context()
                roles = []

                def fake(self_, parent_fd, name, data, state, role, t0,
                         _exc=exc, _roles=roles):
                    _roles.append(role)
                    if role == "manifest":
                        raise _exc("injected package staging failure")
                    return original(self_, parent_fd, name, data, state, role, t0)

                with mock.patch.object(self.module.SyntheticRuntime,
                                       "_write_staged", new=fake):
                    self._publish(context, ("rejected", False, UNAVAILABLE, False))
                self.assertEqual(roles, ["manifest"])
                self._assert_no_stage_residue(context)
                self._recover(context, ("not_committed", False, UNAVAILABLE, True))
                self._publish(context, ("published", True, None, False))
                self.assertTrue(os.path.exists(self._paths(context)["catalog"]))

    def test_h12_ensure_parent_exception_does_not_leave_pending_ledger(self):
        original = self.module.SyntheticRuntime._ensure_parent
        for fail_on in (1, 2):
            with self.subTest(fail_on=fail_on):
                context = self._context()
                calls = []

                def fake(self_, root_fd, name, _fail_on=fail_on, _calls=calls):
                    _calls.append(name)
                    if len(_calls) == _fail_on:
                        raise OSError("injected parent failure")
                    return original(self_, root_fd, name)

                with mock.patch.object(self.module.SyntheticRuntime,
                                       "_ensure_parent", new=fake):
                    self._publish(context, ("rejected", False, UNAVAILABLE, False))
                self.assertEqual(calls, [_catalog(BUNDLES["nonzero"])["package_id"]] * fail_on)
                self._assert_no_stage_residue(context)
                self._recover(context, ("not_committed", False, UNAVAILABLE, True))
                self._publish(context, ("published", True, None, False))
                self.assertTrue(os.path.exists(self._paths(context)["catalog"]))

    # ---- H13: budget failure code priority before/after effect -------------
    def test_h13_budget_failure_code_priority(self):
        catalog_probe = self.module.SyntheticProbe(script=self._script(
            ("catalog_before_publish", 0, "advance_time", 1_000_000)))
        context = self._context(policy=dict(POLICY, max_read_ms=1), probe=catalog_probe)
        self._publish(context, ("unknown", False, UNAVAILABLE, False))
        self.assertTrue(os.path.exists(self._paths(context)["package"]))
        self.assertFalse(os.path.exists(self._paths(context)["catalog"]))
        package_probe = self.module.SyntheticProbe(script=self._script(
            ("package_before_publish", 0, "advance_time", 1_000_000)))
        context = self._context(policy=dict(POLICY, max_read_ms=1), probe=package_probe)
        self._publish(context, ("rejected", False, BUDGET, False))
        self.assertFalse(os.path.exists(self._paths(context)["package"]))
        self._assert_no_stage_residue(context)

    # ---- H14: trace redaction and failure decision surface -----------------
    def test_h14_trace_redaction_and_decision_surface(self):
        context = self._context(script=self._script(
            ("package_before_publish", 0, "raise_before_effect", None)))
        decision = self._publish(context, ("rejected", False, UNAVAILABLE, False))
        self.assertTrue(getattr(decision, "__slots__", None))
        with self.assertRaises(Exception):
            decision.state = "changed"
        self.assertEqual(hash(decision), hash(decision))
        self.assertNotIn("catalog_bytes", repr(decision))
        self.assertNotIn("shards", str(decision))
        trace = context["probe"].copy_trace()
        self.assertTrue(trace)
        for event in trace:
            self.assertIn("error_code", event)
            serialized = json.dumps(event)
            for forbidden in ("/tmp/", "catalog_bytes", "manifest_bytes", "sha256",
                              "Traceback", "OSError",
                              context["catalog_root"], context["package_root"],
                              self.tmp):
                self.assertNotIn(forbidden, serialized)
        self.assertNotIn("recovery_before_lookup",
                         [event["stage"] for event in trace])


if __name__ == "__main__":
    unittest.main()
