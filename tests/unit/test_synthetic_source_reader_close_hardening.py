"""REQ-DATA-002: synthetic reader close isolation — ADR-0058 C01–C09/E01–E02.

Oracles are taken from the frozen independent blueprint and hand-built decision
tuples. Fixture helpers are imported from the unchanged reader test module;
the tests never derive expectations from the runtime under test.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
import uuid
from unittest import mock

from tests.unit.test_synthetic_source_reader import (
    BUNDLES, HANDLES, POLICY, _control, _module, _output, _publish, _same_value,
)

MODULE = "shadow_rpa.execution.synthetic_source"
ROOT = Path(__file__).resolve().parents[2]
UNAVAILABLE = "SYNTHETIC_SOURCE_UNAVAILABLE"
SNAPSHOT = "SYNTHETIC_SNAPSHOT_CHANGED"
PACKAGE = "SYNTHETIC_PACKAGE_INVALID"
MISSING = "RED: synthetic reader close isolation is not implemented"

CLOSE_SITES = (
    (1, "catalog_fd"), (2, "manifest_fd"), (3, "package_fd"),
    (4, "shard_fd-first"), (5, "shard_fd-second"), (6, "shards_fd"),
    (7, "final_fd"), (8, "final-package_fd"), (9, "final-shards_fd"),
    (10, "final-shard_fd-first"), (11, "final-shard_fd-second"),
)


class ReaderCloseIsolationTests(unittest.TestCase):
    def setUp(self):
        try:
            self.module = _module()
        except AssertionError:
            raise AssertionError(MISSING)
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="shadow-rpa-reader-close-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _context(self, *, label="nonzero", publish_kwargs=None):
        module = self.module
        selected = BUNDLES[label]
        suffix = uuid.uuid4().hex
        catalog_root = os.path.join(self.tmp, "catalog-" + suffix)
        package_root = os.path.join(self.tmp, "package-" + suffix)
        clock = module.SyntheticClock(mode="manual", initial_ns=0)
        probe = module.SyntheticProbe(script=())
        decision = module.create_synthetic_runtime(
            catalog_root=catalog_root, package_root=package_root,
            control=_control(module), clock=clock, probe=probe,
            policy=dict(POLICY))
        self.assertTrue(decision.passed, decision.error_code)
        runtime = decision.take_runtime()
        self.addCleanup(runtime.close)
        _publish(catalog_root, package_root, selected, **(publish_kwargs or {}))
        return dict(runtime=runtime, catalog_root=catalog_root,
                    package_root=package_root, label=label, probe=probe,
                    output=_output(selected, HANDLES[label]))

    def _read(self, context):
        return context["runtime"].read(
            subject_id="fixture-reader",
            output_handle=context["output"]["output_handle"])

    def _assert_complete(self, decision, label):
        self.assertEqual(
            (decision.state, decision.passed, decision.error_code,
             decision.can_retry_original),
            ("read_complete", True, None, False))
        self.assertIs(type(decision).__module__, self.module.__name__)
        rows = decision.copy_rows()
        expected = BUNDLES[label]["expected"]["rows"]
        self.assertEqual(_same_value(rows, expected), [])
        self.assertIsNot(rows, decision.copy_rows())

    def _assert_rejected(self, decision, code):
        self.assertEqual(
            (decision.state, decision.passed, decision.error_code,
             decision.can_retry_original),
            ("rejected", False, code, False))
        self.assertIsNone(decision.copy_rows())

    def _run_injected(self, context, ordinal, *, mutate=None, mutate_on_open=None):
        original_close = os.close
        original_open_at = self.module._open_at
        state = {"count": 0, "fired": 0, "opens": []}

        def fake_open_at(root_fd, components, *, directory=False, initial=True):
            if mutate_on_open is not None and mutate_on_open(
                    root_fd, components, directory, initial):
                mutate()
            fd, stats = original_open_at(
                root_fd, components, directory=directory, initial=initial)
            state["opens"].append((fd, root_fd, components, directory, initial))
            return fd, stats

        def fake_close(fd):
            state["count"] += 1
            if state["count"] == ordinal and state["fired"] == 0:
                state["fired"] += 1
                original_close(fd)
                raise OSError("injected reader close failure")
            return original_close(fd)

        with mock.patch.object(self.module, "_open_at", new=fake_open_at):
            with mock.patch.object(self.module.os, "close", new=fake_close):
                if mutate is not None:
                    mutate()
                decision = self._read(context)
        self.assertEqual(state["fired"], 0 if ordinal == 0 else 1)
        return decision, state

    def _paths(self, context):
        catalog = json.loads(BUNDLES[context["label"]]["catalog_text"])
        manifest = json.loads(BUNDLES[context["label"]]["manifest_text"])
        package_id = catalog["package_id"]
        revision = str(catalog["package_revision"])
        return dict(
            catalog=os.path.join(context["catalog_root"], package_id, revision + ".json"),
            shard=os.path.join(context["package_root"], package_id, revision,
                              "shards", manifest["shards"][0]["shard_id"] + ".jsonl"),
        )

    # ---- C00: independent close-order probe --------------------------------
    def test_c00_close_ordinal_probe(self):
        context = self._context()
        decision, state = self._run_injected(context, 0)
        self._assert_complete(decision, context["label"])
        self.assertEqual(state["count"], 11)
        self.assertEqual(state["fired"], 0)
        self.assertGreaterEqual(len(state["opens"]), 11)
        for fd, _, _, _, _ in state["opens"]:
            self.assertIsInstance(fd, int)

    # ---- C01–C09: success path with one close failure ----------------------
    def test_c01_to_c09_success_paths_survive_close_failure(self):
        for ordinal, site in CLOSE_SITES:
            with self.subTest(ordinal=ordinal, site=site):
                context = self._context()
                decision, state = self._run_injected(context, ordinal)
                self._assert_complete(decision, context["label"])
                self.assertEqual(state["count"], 11)
                self.assertEqual(state["fired"], 1)

    # ---- E01: snapshot first error is not masked ---------------------------
    def test_e01_snapshot_first_error_is_preserved(self):
        context = self._context()

        def mutate():
            with open(self._paths(context)["catalog"], "ab") as handle:
                handle.write(b"\n")

        def on_final_catalog(root_fd, components, directory, initial):
            return (not initial and len(components) == 2
                    and components[1].endswith(".json"))

        decision, state = self._run_injected(
            context, 7, mutate=mutate, mutate_on_open=on_final_catalog)
        self._assert_rejected(decision, SNAPSHOT)
        self.assertEqual(state["fired"], 1)

    # ---- E02: package first error is not masked ----------------------------
    def test_e02_package_first_error_is_preserved(self):
        context = self._context()

        def mutate():
            with open(self._paths(context)["shard"], "ab") as handle:
                handle.write(b"\n")

        decision, state = self._run_injected(context, 4, mutate=mutate)
        self._assert_rejected(decision, PACKAGE)
        self.assertEqual(state["fired"], 1)


if __name__ == "__main__":
    unittest.main()
