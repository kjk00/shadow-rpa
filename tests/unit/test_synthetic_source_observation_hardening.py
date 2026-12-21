"""REQ-DATA-002: synthetic runtime observation hardening — ADR-0057 O01–O09.

Oracles are taken from the frozen independent blueprint, hand-built byte facts and
the frozen ADR-0055 state table. The tests never derive expectations from the
runtime under test.
"""
from __future__ import annotations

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
MISSING = "RED: synthetic runtime observation hardening is not implemented"

POLICY = dict(
    max_catalog_bytes=8192, max_file_bytes=16384, max_package_bytes=65536,
    max_io_bytes=131072, max_directory_entries=64, max_files=32,
    max_occurrences=128, max_payload_nodes=4096, max_payload_text_codepoints=16384,
    max_payload_depth=32, max_payload_integer_bits=256, max_read_ms=5000,
    max_recovery_attempts=2, max_recovery_ms=500,
)


def _module():
    try:
        import importlib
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


class ObservationHardeningTests(unittest.TestCase):
    def setUp(self):
        self.module = _module()
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="shadow-rpa-observation-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _context(self, *, label="nonzero", policy=None, probe=None, script=()):
        module = self.module
        suffix = uuid.uuid4().hex
        catalog_root = os.path.join(self.tmp, "catalog-" + suffix)
        package_root = os.path.join(self.tmp, "package-" + suffix)
        control = _control(module)
        clock = module.SyntheticClock(mode="manual", initial_ns=0)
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

    def _publish(self, context, expected, *, bundle=None):
        decision = context["runtime"].publish(
            subject_id="fixture-publisher",
            output_handle=HANDLES[context["label"]],
            bundle=_bundle(context["label"]) if bundle is None else bundle)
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

    def _assert_no_stage_names(self, context):
        for root in (context["catalog_root"], context["package_root"]):
            for dirpath, dirnames, filenames in os.walk(root):
                for name in dirnames + filenames:
                    self.assertFalse(name.startswith(".stage-"),
                                     os.path.join(dirpath, name))

    def _assert_no_stage_residue(self, context):
        for root in (context["catalog_root"], context["package_root"]):
            for dirpath, dirnames, filenames in os.walk(root):
                for name in dirnames + filenames:
                    self.assertFalse(name.startswith(".stage-"),
                                     os.path.join(dirpath, name))
                self.assertNotIn("shards", dirnames)
                self.assertFalse([name for name in filenames if name.endswith(".jsonl")])

    def _assert_published_bytes(self, context):
        selected = BUNDLES[context["label"]]
        paths = self._paths(context)
        self.assertEqual(
            Path(paths["catalog"]).read_bytes(),
            selected["catalog_text"].encode("utf-8"))
        manifest = _manifest(selected)
        self.assertEqual(
            sorted(os.listdir(paths["package"])), ["manifest.json", "shards"])
        self.assertEqual(
            Path(paths["package"], "manifest.json").read_bytes(),
            selected["manifest_text"].encode("utf-8"))
        expected_shards = []
        for shard in manifest["shards"]:
            raw = next(item["raw_text"] for item in selected["shards"]
                       if item["shard_id"] == shard["shard_id"])
            expected_shards.append(shard["shard_id"] + ".jsonl")
            self.assertEqual(
                Path(paths["package"], "shards", shard["shard_id"] + ".jsonl").read_bytes(),
                raw.encode("utf-8"))
        self.assertEqual(
            sorted(os.listdir(os.path.join(paths["package"], "shards"))),
            sorted(expected_shards))

    def _snapshot_published(self, context):
        paths = self._paths(context)
        snapshot = {"catalog": Path(paths["catalog"]).read_bytes()}
        for dirpath, _, filenames in os.walk(paths["package"]):
            for name in filenames:
                full = os.path.join(dirpath, name)
                snapshot[os.path.relpath(full, paths["package"])] = Path(full).read_bytes()
        return snapshot

    def _inject_tree(self, root_fd, directories, *, file_name=None, data=b"nested",
                     symlink=None):
        """Create a controlled tree relative to root_fd without path joins."""
        opened = []
        current = root_fd
        try:
            for name in directories:
                try:
                    os.mkdir(name, 0o700, dir_fd=current)
                except FileExistsError:
                    pass
                fd = os.open(
                    name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=current)
                opened.append(fd)
                current = fd
            if file_name is not None:
                fd = os.open(
                    file_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    0o600, dir_fd=current)
                try:
                    os.write(fd, data)
                finally:
                    os.close(fd)
            if symlink is not None:
                target, link_name = symlink
                os.symlink(target, link_name, dir_fd=current)
        finally:
            for fd in reversed(opened):
                try:
                    os.close(fd)
                except OSError:
                    pass

    @staticmethod
    def _fd_count():
        base = "/proc/self/fd" if os.path.isdir("/proc/self/fd") else "/dev/fd"
        os.listdir(base)
        return len(os.listdir(base))

    # ---- O01: _root_ok fstat OSError maps to SNAPSHOT ----------------------
    def test_o01_root_ok_closed_root_fd_is_snapshot_changed(self):
        for index in (0, 1):
            with self.subTest(root_index=index):
                context = self._context(script=self._script(
                    ("package_before_publish", 0, "barrier", "close-root")))
                runtime = context["runtime"]

                def close_root():
                    os.close(runtime._roots[index])

                decision = self._publish_at_barrier(context, "close-root", close_root)
                self._assert_decision(
                    decision, ("rejected", False, SNAPSHOT, False))
                paths = self._paths(context)
                self.assertFalse(os.path.exists(paths["package"]))
                self.assertFalse(os.path.exists(paths["catalog"]))
                self._assert_no_stage_residue(context)
                events = {event["stage"]: event
                          for event in context["probe"].copy_trace()}
                self.assertEqual(
                    events["package_before_publish"]["error_code"], SNAPSHOT)
                self._recover(context, ("unknown", False, UNAVAILABLE, False))

    # ---- O02: _recover catches arbitrary Exception -------------------------
    def test_o02_recover_catches_arbitrary_verify_exception(self):
        for exc in (AssertionError, RuntimeError):
            with self.subTest(exc=exc.__name__):
                context = self._context()
                self._publish(context, ("published", True, None, False))
                calls = []

                def fake(self_, output, identity, state, t0, marker,
                         _exc=exc, _calls=calls):
                    _calls.append(1)
                    raise _exc("injected verify failure")

                with mock.patch.object(
                        self.module.SyntheticRuntime,
                        "_verify_published_facts", new=fake):
                    try:
                        decision = context["runtime"].recover_original(
                            subject_id="fixture-publisher",
                            output_handle=HANDLES[context["label"]])
                    except Exception as error:
                        self.fail("recover_original leaked %r" % (error,))
                self.assertEqual(len(calls), 1)
                self._assert_decision(
                    decision, ("unknown", False, UNAVAILABLE, False))

    # ---- O03: _write_staged close isolation --------------------------------
    def test_o03_write_staged_close_error_is_swallowed(self):
        original_write = self.module.SyntheticRuntime._write_staged
        original_close = os.close
        for role in ("manifest", "catalog"):
            with self.subTest(role=role):
                context = self._context()
                roles = []
                arm = {"armed": False, "fired": 0}

                def fake_write(self_, parent_fd, name, data, state, role_, t0,
                               _roles=roles, _role=role, _arm=arm):
                    _roles.append(role_)
                    if role_ == _role:
                        _arm["armed"] = True
                    return original_write(
                        self_, parent_fd, name, data, state, role_, t0)

                def fake_close(fd, _arm=arm, _orig=original_close):
                    if _arm["armed"]:
                        _arm["armed"] = False
                        _arm["fired"] += 1
                        _orig(fd)
                        raise OSError("injected write-staged close failure")
                    return _orig(fd)

                with mock.patch.object(
                        self.module.SyntheticRuntime, "_write_staged", new=fake_write):
                    with mock.patch.object(
                            self.module.os, "close", new=fake_close):
                        decision = context["runtime"].publish(
                            subject_id="fixture-publisher",
                            output_handle=HANDLES[context["label"]],
                            bundle=_bundle(context["label"]))
                self.assertEqual(roles.count(role), 1)
                self.assertEqual(arm["fired"], 1)
                self.assertFalse(arm["armed"])
                self._assert_decision(
                    decision, ("published", True, None, False))
                self._assert_published_bytes(context)
                self._recover(context, ("committed_same", True, None, False))

    # ---- O04: _stage_package shards_fd close isolation ---------------------
    def test_o04_stage_package_close_error_is_swallowed(self):
        original_write = self.module.SyntheticRuntime._write_staged
        original_close = os.close
        context = self._context()
        shard_parents = []
        fired = {"count": 0}

        def fake_write(self_, parent_fd, name, data, state, role_, t0):
            if role_ == "shard":
                shard_parents.append(parent_fd)
            return original_write(
                self_, parent_fd, name, data, state, role_, t0)

        def fake_close(fd, _parents=shard_parents, _fired=fired,
                       _orig=original_close):
            if _parents and fd == _parents[0] and _fired["count"] == 0:
                _fired["count"] += 1
                _orig(fd)
                raise OSError("injected shards_fd close failure")
            return _orig(fd)

        with mock.patch.object(
                self.module.SyntheticRuntime, "_write_staged", new=fake_write):
            with mock.patch.object(self.module.os, "close", new=fake_close):
                decision = context["runtime"].publish(
                    subject_id="fixture-publisher",
                    output_handle=HANDLES[context["label"]],
                    bundle=_bundle(context["label"]))
        self.assertEqual(len(shard_parents), 2)
        self.assertEqual(len(set(shard_parents)), 1)
        self.assertEqual(fired["count"], 1)
        self._assert_decision(decision, ("published", True, None, False))
        self._assert_published_bytes(context)
        self._assert_no_stage_names(context)

    # ---- O05: _verify_published_facts close isolation ----------------------
    def test_o05_verify_published_facts_close_error_is_swallowed(self):
        original_verify = self.module.SyntheticRuntime._verify_published_facts
        original_close = os.close
        for action in ("recover", "reuse"):
            with self.subTest(action=action):
                context = self._context()
                self._publish(context, ("published", True, None, False))
                before = self._snapshot_published(context)
                arm = {"armed": 0, "fired": 0}
                verify_calls = []

                def fake_verify(self_, output, identity, state, t0, marker,
                                _arm=arm, _calls=verify_calls):
                    _calls.append(1)
                    _arm["armed"] += 1
                    return original_verify(
                        self_, output, identity, state, t0, marker)

                def fake_close(fd, _arm=arm, _orig=original_close):
                    if _arm["armed"] and not _arm["fired"]:
                        _arm["armed"] = 0
                        _arm["fired"] += 1
                        _orig(fd)
                        raise OSError("injected verify close failure")
                    return _orig(fd)

                with mock.patch.object(
                        self.module.SyntheticRuntime,
                        "_verify_published_facts", new=fake_verify):
                    with mock.patch.object(
                            self.module.os, "close", new=fake_close):
                        if action == "recover":
                            decision = context["runtime"].recover_original(
                                subject_id="fixture-publisher",
                                output_handle=HANDLES[context["label"]])
                        else:
                            decision = context["runtime"].publish(
                                subject_id="fixture-publisher",
                                output_handle=HANDLES[context["label"]],
                                bundle=_bundle(context["label"]))
                self.assertEqual(len(verify_calls), 1)
                self.assertEqual(arm["fired"], 1)
                if action == "recover":
                    self._assert_decision(
                        decision, ("committed_same", True, None, False))
                else:
                    self._assert_decision(
                        decision, ("reused", True, None, False))
                self.assertEqual(self._snapshot_published(context), before)

    # ---- O06: nested cleanup and symlink safety ----------------------------
    def test_o06_nested_cleanup_and_symlink_safety(self):
        sentinel_dir = os.path.join(self.tmp, "sentinel-" + uuid.uuid4().hex)
        os.mkdir(sentinel_dir, 0o700)
        sentinel_file = os.path.join(sentinel_dir, "keep.txt")
        Path(sentinel_file).write_bytes(b"sentinel")
        context = self._context(script=self._script(
            ("package_before_publish", 0, "raise_before_effect", None)))
        original_write = self.module.SyntheticRuntime._write_staged
        roles = []
        created = {"tree": False, "symlink": False}

        def fake_write(self_, parent_fd, name, data, state, role, t0,
                       _roles=roles, _sentinel=sentinel_dir, _created=created):
            _roles.append(role)
            if role == "manifest":
                self._inject_tree(
                    parent_fd, ("deep", "l1", "l2"),
                    file_name="file.txt", data=b"nested")
                _created["tree"] = True
                self._inject_tree(
                    parent_fd, ("deep", "l1"),
                    symlink=(_sentinel, "outside_link"))
                _created["symlink"] = True
            return original_write(
                self_, parent_fd, name, data, state, role, t0)

        with mock.patch.object(
                self.module.SyntheticRuntime, "_write_staged", new=fake_write):
            decision = context["runtime"].publish(
                subject_id="fixture-publisher",
                output_handle=HANDLES[context["label"]],
                bundle=_bundle(context["label"]))
        self.assertEqual(roles.count("manifest"), 1)
        self.assertTrue(created["tree"])
        self.assertTrue(created["symlink"])
        self._assert_decision(decision, ("rejected", False, UNAVAILABLE, False))
        self._assert_no_stage_residue(context)
        self.assertEqual(Path(sentinel_file).read_bytes(), b"sentinel")
        self.assertEqual(os.listdir(sentinel_dir), ["keep.txt"])
        paths = self._paths(context)
        for parent in (paths["catalog_parent"], paths["package_parent"]):
            self.assertTrue(os.path.isdir(parent))
            self.assertEqual(os.listdir(parent), [])

    # ---- O07: bounded cleanup depth ----------------------------------------
    def test_o07_cleanup_depth_boundary(self):
        original_write = self.module.SyntheticRuntime._write_staged
        cases = (
            ("depth8", tuple("d%d" % i for i in range(1, 8))),
            ("depth10", tuple("d%d" % i for i in range(1, 10))),
        )
        for name, directories in cases:
            with self.subTest(case=name):
                context = self._context(script=self._script(
                    ("package_before_publish", 0, "raise_before_effect", None)))
                roles = []

                def fake_write(self_, parent_fd, file_name, data, state, role, t0,
                               _roles=roles, _dirs=directories):
                    _roles.append(role)
                    if role == "manifest":
                        self._inject_tree(
                            parent_fd, _dirs, file_name="file.txt", data=b"bounded")
                    return original_write(
                        self_, parent_fd, file_name, data, state, role, t0)

                with mock.patch.object(
                        self.module.SyntheticRuntime, "_write_staged", new=fake_write):
                    decision = context["runtime"].publish(
                        subject_id="fixture-publisher",
                        output_handle=HANDLES[context["label"]],
                        bundle=_bundle(context["label"]))
                self.assertEqual(roles.count("manifest"), 1)
                self._assert_decision(
                    decision, ("rejected", False, UNAVAILABLE, False))
                paths = self._paths(context)
                if name == "depth8":
                    self._assert_no_stage_residue(context)
                    self.assertEqual(os.listdir(paths["catalog_parent"]), [])
                    self.assertEqual(os.listdir(paths["package_parent"]), [])
                else:
                    entries = os.listdir(paths["package_parent"])
                    stages = [entry for entry in entries
                              if entry.startswith(".stage-")]
                    self.assertEqual(len(stages), 1)
                    deep_file = os.path.join(
                        paths["package_parent"], stages[0], *directories, "file.txt")
                    self.assertTrue(os.path.isfile(deep_file))

    # ---- O08: retry ledger regression guard --------------------------------
    def test_o08_retry_ledger_regression_guard(self):
        context = self._context(script=self._script(
            ("package_before_publish", 0, "raise_before_effect", None)))
        runtime = context["runtime"]
        self._publish(context, ("rejected", False, UNAVAILABLE, False))
        ledger = runtime._ledgers[HANDLES[context["label"]]]
        self.assertEqual(ledger["phase"], "not_committed")
        self.assertIs(ledger["retryable"], True)
        before_io = ledger["io_bytes"]
        before_write = ledger["write_bytes"]
        context["control"].replace_trust(
            publisher_id="fixture-publisher",
            publisher_version="fixture-preparation-v1",
            publisher_epoch="publisher-e2", catalog_epoch="catalog-e2",
            format_epoch="format-e2", publisher_trusted=True,
            catalog_trusted=True, format_trusted=True)
        self._publish(context, ("rejected", False, SNAPSHOT, False))
        self.assertEqual(ledger["phase"], "not_committed")
        self.assertIs(ledger["retryable"], True)
        self.assertEqual(ledger["io_bytes"], before_io)
        self.assertEqual(ledger["write_bytes"], before_write)
        self._recover(context, ("unknown", False, SNAPSHOT, False))
        ledger["retryable"] = False
        self._publish(context, ("rejected", False, SNAPSHOT, False))
        self.assertEqual(ledger["phase"], "not_committed")
        self.assertIs(ledger["retryable"], False)

    # ---- O09: fd leak regression guard -------------------------------------
    def test_o09_second_ensure_parent_failure_leaks_no_fd(self):
        original = self.module.SyntheticRuntime._ensure_parent
        context = self._context()
        calls = []

        def fake(self_, root_fd, name, _calls=calls):
            _calls.append(name)
            if len(_calls) == 2:
                raise OSError("injected second parent failure")
            return original(self_, root_fd, name)

        self._fd_count()
        before = self._fd_count()
        with mock.patch.object(
                self.module.SyntheticRuntime, "_ensure_parent", new=fake):
            decision = context["runtime"].publish(
                subject_id="fixture-publisher",
                output_handle=HANDLES[context["label"]],
                bundle=_bundle(context["label"]))
        after = self._fd_count()
        self.assertEqual(len(calls), 2)
        self.assertEqual(after, before)
        self._assert_decision(decision, ("rejected", False, UNAVAILABLE, False))
        self._assert_no_stage_residue(context)
        self._publish(context, ("published", True, None, False))


if __name__ == "__main__":
    unittest.main()
