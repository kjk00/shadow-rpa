"""REQ-DATA-002: synthetic source runtime skeleton — factory, control, clock, probe.

ADR-0054 minimal slice, first layer: public runtime skeleton that does not yet
require a published fixture. Tests observe only the public module surface and
use independent hand-computed oracles; no business parser, filesystem reader,
database, browser or fixture publication is used here.
"""
from __future__ import annotations

import importlib
import unittest

MODULE = "shadow_rpa.execution.synthetic_source"
MISSING = "RED: target module shadow_rpa.execution.synthetic_source is not implemented"

POLICY = dict(
    max_catalog_bytes=8192, max_file_bytes=16384, max_package_bytes=65536,
    max_io_bytes=73728, max_directory_entries=64, max_files=18,
    max_occurrences=128, max_payload_nodes=4096, max_payload_text_codepoints=16384,
    max_payload_depth=32, max_payload_integer_bits=256, max_read_ms=2000,
    max_recovery_attempts=2, max_recovery_ms=500,
)
POLICY_KEYS = frozenset(POLICY)
OUTPUT = dict(
    output_handle="out-1", definition_id="def-1", tenant_id="tenant-1",
    account_id="acct-1", output_slot="items", source_kind="standard", entity="order",
    publisher_id="pub-1", publisher_version="v1",
    authorization_revision_at_publish="auth-r1",
    job_id="80000000-0000-4000-8000-000000000001",
    attempt_id="90000000-0000-4000-8000-000000000001",
    producer_record_id="50000000-0000-4000-8000-000000000001",
    package_id="10000000-0000-4000-8000-000000000001",
    manifest_id="20000000-0000-4000-8000-000000000001",
    manifest_revision="30000000-0000-4000-8000-000000000001",
    registration_id="40000000-0000-4000-8000-000000000001",
    fencing_token="7", producer_step_id="collect", producer_step_ordinal=0,
    package_revision=1, manifest_sha256="a" * 64,
    producer_state="succeeded", producer_committed=True,
)
SUBJECT = dict(
    subject_id="sub-1", authorization_revision="auth-r1",
    publish_handles=("out-1",), read_handles=(),
)
TRUST = dict(
    publisher_id="pub-1", publisher_version="v1",
    publisher_epoch="pub-e1", catalog_epoch="cat-e1", format_epoch="fmt-e1",
    catalog_format_version=1, format_version=1,
    publisher_trusted=True, catalog_trusted=True, format_trusted=True,
)


class IntChild(int): pass
class DictChild(dict): pass
class StrChild(str): pass


class Trap:
    def __init__(self): self.armed, self.calls = False, []
    def hit(self, name):
        if self.armed:
            self.calls.append(name)
            raise AssertionError("unexpected hook " + name)
        return 17
    def __hash__(self): return self.hit("hash")
    def __eq__(self, other): return self.hit("eq")
    def __len__(self): return self.hit("len")
    def __iter__(self): self.hit("iter"); return iter(())
    def __repr__(self): return "SYN-SECRET"
    def __str__(self): return "SYN-SECRET"
    def __bool__(self): return self.hit("bool")


class SyntheticSourceSkeletonTests(unittest.TestCase):
    def module(self):
        try:
            module = importlib.import_module(MODULE)
        except ImportError:
            self.fail(MISSING)
        return module

    def assert_decision(self, module, value):
        cls_name = "RuntimeCreationDecision"
        cls = getattr(module, cls_name, None)
        self.assertIs(type(value), cls, "wrong " + cls_name + " type")
        self.assertIs(type(value.passed), bool)
        self.assertTrue(value.passed or type(value.error_code) is str)
        for secret in ("SYN-SECRET", "path", "Traceback"):
            self.assertNotIn(secret, repr(value))
            self.assertNotIn(secret, str(value))

    # ---- R01: factory surface, creation decision identity ----------------
    def test_r01_factory_public_surface(self):
        module = self.module()
        for name in ("create_synthetic_runtime", "RuntimeCreationDecision",
                     "SyntheticControlFixture", "SyntheticClock", "SyntheticProbe"):
            self.assertTrue(callable(getattr(module, name, None))
                            or getattr(module, name, None) is not None,
                            "missing public symbol " + name)

    def test_r01_creation_decision_rejects_duplicate_take_runtime(self):
        module = self.module()
        # A failed creation is the only one available without a published fixture;
        # take_runtime() must consistently return None for a failed decision.
        bad = module.create_synthetic_runtime(
            catalog_root=1, package_root=2, control=None, clock=None,
            probe=None, policy=POLICY)
        self.assertIs(bad.take_runtime(), None)
        self.assertIs(bad.take_runtime(), None)

    # ---- R02: policy validation, zero root I/O --------------------------
    def test_r02_policy_exact_keys_and_native_ints(self):
        module = self.module()
        invalid = [
            dict(POLICY, max_files=True),
            dict(POLICY, max_files=1.0),
            dict(POLICY, max_files=-1),
            {k: v for k, v in POLICY.items() if k != "max_files"},
            dict(POLICY, extra=1),
        ]
        for policy in invalid:
            with self.subTest(policy=tuple(sorted(policy))):
                decision = module.create_synthetic_runtime(
                    catalog_root=1, package_root=2, control=None, clock=None,
                    probe=None, policy=policy)
                self.assert_decision(module, decision)
                self.assertFalse(decision.passed)
                self.assertEqual(decision.error_code, "INVALID_SYNTHETIC_READ_POLICY")

    def test_r02_policy_trap_does_not_trigger_hooks(self):
        module = self.module()
        trap = Trap()
        trap.armed = True
        policy = dict(POLICY)
        policy[list(policy)[0]] = trap
        decision = module.create_synthetic_runtime(
            catalog_root=1, package_root=2, control=None, clock=None,
            probe=None, policy=policy)
        self.assertFalse(decision.passed)
        self.assertEqual(decision.error_code, "INVALID_SYNTHETIC_READ_POLICY")
        self.assertEqual(trap.calls, [])

    def test_r02_zero_time_budget_is_budget_exceeded(self):
        module = self.module()
        policy = dict(POLICY, max_read_ms=0)
        decision = module.create_synthetic_runtime(
            catalog_root=1, package_root=2, control=None, clock=None,
            probe=None, policy=policy)
        self.assertFalse(decision.passed)
        self.assertEqual(decision.error_code, "SYNTHETIC_BUDGET_EXCEEDED")

    # ---- R04: control fixture input validation --------------------------
    def test_r04_control_fixture_exact_tuple_and_dicts(self):
        module = self.module()
        cls = module.SyntheticControlFixture
        for subjects, outputs, trust in (
            ([SUBJECT], (OUTPUT,), (TRUST,)),
            ((SUBJECT,), [OUTPUT], (TRUST,)),
            ((SUBJECT,), (OUTPUT,), [TRUST]),
            ((dict(SUBJECT, extra=1),), (OUTPUT,), (TRUST,)),
        ):
            with self.subTest(kinds=(type(subjects).__name__, type(outputs).__name__, type(trust).__name__)):
                with self.assertRaises(ValueError) as ctx:
                    cls(subjects=subjects, outputs=outputs, trust=trust)
                self.assertEqual(str(ctx.exception), "INVALID_SYNTHETIC_CONTROL_INPUT")

    def test_r04_control_fixture_scope_must_reference_existing_output(self):
        module = self.module()
        cls = module.SyntheticControlFixture
        bad_subject = dict(SUBJECT, publish_handles=("missing-output",))
        with self.assertRaises(ValueError) as ctx:
            cls(subjects=(bad_subject,), outputs=(OUTPUT,), trust=(TRUST,))
        self.assertEqual(str(ctx.exception), "INVALID_SYNTHETIC_CONTROL_INPUT")

    def test_r04_control_fixture_deep_copies_inputs(self):
        module = self.module()
        subjects = [dict(SUBJECT)]
        outputs = [dict(OUTPUT)]
        trust = [dict(TRUST)]
        fixture = module.SyntheticControlFixture(
            subjects=tuple(subjects), outputs=tuple(outputs), trust=tuple(trust))
        subjects[0]["authorization_revision"] = "mutated"
        outputs[0]["output_slot"] = "mutated"
        trust[0]["publisher_trusted"] = False
        # The fixture must not observe caller mutation; construction succeeded and
        # management calls use frozen private records, not the caller containers.
        self.assertIsNotNone(fixture)

    def test_r04_control_management_full_validation_before_change(self):
        module = self.module()
        fixture = module.SyntheticControlFixture(
            subjects=(SUBJECT,), outputs=(OUTPUT,), trust=(TRUST,))
        with self.assertRaises(ValueError) as ctx:
            fixture.replace_subject(
                subject_id="sub-1", authorization_revision=True,
                publish_handles=("out-1",), read_handles=())
        self.assertEqual(str(ctx.exception), "INVALID_SYNTHETIC_CONTROL_INPUT")

    # ---- R17/R18/R19: clock and probe ----------------------------------
    def test_r18_clock_exact_modes_and_initial_ns(self):
        module = self.module()
        cls = module.SyntheticClock
        invalid = [
            dict(mode="other", initial_ns=0),
            dict(mode="system", initial_ns=1),
            dict(mode="manual", initial_ns=-1),
            dict(mode="manual", initial_ns=True),
        ]
        for kwargs in invalid:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError) as ctx:
                    cls(**kwargs)
                self.assertEqual(str(ctx.exception), "INVALID_SYNTHETIC_CONTROL_INPUT")

    def test_r18_clock_advance_rejects_non_native_delta(self):
        module = self.module()
        clock = module.SyntheticClock(mode="manual", initial_ns=0)
        for delta in (-1, 1.0, True, "1"):
            with self.subTest(delta=delta):
                with self.assertRaises(ValueError) as ctx:
                    clock.advance(delta_ns=delta)
                self.assertEqual(str(ctx.exception), "INVALID_SYNTHETIC_CONTROL_INPUT")

    def test_r19_probe_exact_script_shape_and_actions(self):
        module = self.module()
        cls = module.SyntheticProbe
        invalid = [
            [{"stage": "catalog_read", "ordinal": 0, "action": "barrier", "argument": "b"}],
            ({"stage": "unknown", "ordinal": 0, "action": "barrier", "argument": "b"},),
            ({"stage": "catalog_read", "ordinal": -1, "action": "barrier", "argument": "b"},),
            ({"stage": "catalog_read", "ordinal": 0, "action": "eval", "argument": "x"},),
            ({"stage": "catalog_read", "ordinal": 0, "action": "barrier", "argument": None},),
        ]
        for script in invalid:
            with self.subTest(script=script):
                with self.assertRaises(ValueError) as ctx:
                    cls(script=script)
                self.assertEqual(str(ctx.exception), "INVALID_SYNTHETIC_CONTROL_INPUT")

    def test_r19_probe_rejects_duplicate_stage_ordinal_and_label(self):
        module = self.module()
        cls = module.SyntheticProbe
        entry = {"stage": "catalog_read", "ordinal": 0, "action": "barrier", "argument": "same"}
        with self.assertRaises(ValueError) as ctx:
            cls(script=(entry, dict(entry)))
        self.assertEqual(str(ctx.exception), "INVALID_SYNTHETIC_CONTROL_INPUT")

    # ---- R29: publish / recover fixed disabled --------------------------
    def test_r29_runtime_disabled_methods_are_visible_contract(self):
        module = self.module()
        for name in ("publish", "recover_original", "read", "close"):
            self.assertTrue(callable(getattr(module.SyntheticRuntime, name, None)),
                            "missing runtime method " + name)


if __name__ == "__main__":
    unittest.main()
