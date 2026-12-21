"""REQ-EXEC-001 / T-EXEC-001-01: ADR-0011 single-event pure plans.

Reviewed synthetic cases and explicit contract boundaries are the oracle.
No test grants HTTP, lease, evidence authenticity or persistence acceptance.
"""
from __future__ import annotations

import copy
import dataclasses
import importlib
import importlib.util
import json
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / "docs/test-fixtures/s3-step-event-v1.json").read_text(encoding="utf-8"))
MODULE = "shadow_rpa.execution.step_event"
FIELDS = ("accepted", "state", "version", "stop_required", "quarantine_required", "error_code")
COMMON = ("attempt_accepts_step_events", "step_belongs_to_attempt")
EDGES = (
    ("step.started", "pending", ("step_is_current", "sequence_is_next", "step_start_allowed")),
    ("step.succeeded", "running", ("step_is_current", "step_success_verified")),
    ("step.waiting_human", "running", ("step_is_current", "human_wait_defined")),
    ("step.resumed", "waiting_human", ("step_is_current", "human_probe_passed")),
    ("step.failed", "running", ("step_is_current", "known_failure")),
    ("step.failed", "waiting_human", ("step_is_current", "known_failure")),
    ("step.uncertain", "running", ("step_is_current", "unknown_result")),
    ("step.uncertain", "waiting_human", ("step_is_current", "unknown_result")),
    ("step.cancelled", "pending", ("cancel_authorized",)),
    ("step.cancelled", "running", ("step_is_current", "safe_stop_confirmed", "result_known")),
    ("step.cancelled", "waiting_human", ("step_is_current", "safe_stop_confirmed", "result_known")),
)


class StringChild(str):
    pass


class IntChild(int):
    pass


class DictChild(dict):
    pass


def base(kind="step.started", state="pending"):
    values = copy.deepcopy(FIXTURE["cases"][0]["input"])
    values["event"]["type"] = kind
    values["current_step"]["state"] = state
    values["cancel_requested"] = kind == "step.cancelled" and state == "pending"
    return values


class StepEventProjectionTests(unittest.TestCase):
    def api(self):
        try:
            spec = importlib.util.find_spec(MODULE)
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(spec, "REQ-EXEC-001 missing ADR-0011 step-event projection API")
        module = importlib.import_module(MODULE)
        self.assertTrue(callable(getattr(module, "project_step_event", None)))
        self.assertIsInstance(getattr(module, "StepEventDecision", None), type)
        return module

    def call(self, module, values):
        return module.project_step_event(
            values["current_step"], values["event"], values["evidence"],
            values["expected_version"], cancel_requested=values["cancel_requested"],
        )

    def assert_decision(self, module, result, expected):
        self.assertIs(type(result), module.StepEventDecision)
        self.assertEqual(tuple(f.name for f in dataclasses.fields(result)), FIELDS)
        self.assertEqual({name: getattr(result, name) for name in FIELDS}, expected)
        for name in ("accepted", "stop_required", "quarantine_required"):
            self.assertIs(type(getattr(result, name)), bool)
        if result.state is not None:
            self.assertIs(type(result.state), str)
        if result.version is not None:
            self.assertIs(type(result.version), int)
        if result.error_code is not None:
            self.assertIs(type(result.error_code), str)

    def reject(self, module, values, error, state="pending", version=7):
        result = self.call(module, values)
        self.assert_decision(module, result, dict(
            accepted=False, state=state, version=version, stop_required=True,
            quarantine_required=False, error_code=error,
        ))
        return result

    def check_case(self, case):
        module = self.api()
        values = copy.deepcopy(case["input"])
        before = copy.deepcopy(values)
        result = self.call(module, values)
        self.assert_decision(module, result, case["expected"])
        self.assertEqual(values, before)
        self.assertNotIn("private-marker", repr(result))
        self.assertNotIn("collect_orders", repr(result))
        self.assertNotIn("00000000-0000-0000-0000-000000000001", repr(result))
        self.assertNotIn("a" * 64, repr(result))

    def test_public_package_exports_are_the_same_objects(self):
        module = self.api()
        package = importlib.import_module("shadow_rpa.execution")
        for name in ("project_step_event", "StepEventDecision"):
            self.assertIs(getattr(package, name, None), getattr(module, name))
            self.assertIn(name, package.__all__)

    def test_each_required_fact_false_rejects_every_allowed_edge(self):
        module = self.api()
        for kind, state, edge_facts in EDGES:
            for fact in COMMON + edge_facts:
                with self.subTest(kind=kind, state=state, fact=fact):
                    values = base(kind, state)
                    values["evidence"]["facts"][fact] = False
                    self.reject(module, values, "TRANSITION_GUARD_FAILED", state)

    def test_required_fact_truthy_nonbooleans_never_grant_each_edge(self):
        module = self.api()
        for kind, state, edge_facts in EDGES:
            for fact in COMMON + edge_facts:
                for bad in (1, "true", [True], None):
                    with self.subTest(kind=kind, state=state, fact=fact, bad_type=type(bad).__name__):
                        values = base(kind, state)
                        values["evidence"]["facts"][fact] = bad
                        self.reject(module, values, "INVALID_EVENT_EVIDENCE", state)

    def test_only_native_dicts_are_accepted_for_all_four_mappings(self):
        module = self.api()
        for scope in ("current_step", "event", "evidence", "facts"):
            initial = base()
            row = initial["evidence"]["facts"] if scope == "facts" else initial[scope]
            for bad in (None, True, 1, [], (), "private-marker", MappingProxyType(row), DictChild(row)):
                with self.subTest(scope=scope, bad_type=type(bad).__name__):
                    values = base()
                    if scope == "facts":
                        values["evidence"]["facts"] = bad
                    else:
                        values[scope] = bad
                    code = {"current_step": "INVALID_STEP_SNAPSHOT", "event": "INVALID_STEP_EVENT"}.get(scope, "INVALID_EVENT_EVIDENCE")
                    self.reject(module, values, code, None if scope == "current_step" else "pending", None if scope == "current_step" else 7)

    def test_dynamic_mappings_and_dict_subclasses_are_never_read(self):
        module = self.api()
        calls = []

        class DynamicMapping(Mapping):
            def __iter__(self): calls.append("iter"); raise AssertionError("dynamic mapping read")
            def __len__(self): calls.append("len"); raise AssertionError("dynamic mapping read")
            def __getitem__(self, key): calls.append("getitem"); raise AssertionError("dynamic mapping read")

        class DynamicDict(dict):
            def get(self, *args): calls.append("get"); raise AssertionError("dynamic dict read")
            def keys(self): calls.append("keys"); raise AssertionError("dynamic dict read")
            def items(self): calls.append("items"); raise AssertionError("dynamic dict read")
            def __getitem__(self, key): calls.append("getitem"); raise AssertionError("dynamic dict read")
            def __iter__(self): calls.append("iter"); raise AssertionError("dynamic dict read")
            def __len__(self): calls.append("len"); raise AssertionError("dynamic dict read")

        for scope in ("current_step", "event", "evidence", "facts"):
            for bad in (DynamicMapping(), DynamicDict(state="running", version=7)):
                values = base()
                if scope == "facts": values["evidence"]["facts"] = bad
                else: values[scope] = bad
                calls.clear()
                code = {"current_step": "INVALID_STEP_SNAPSHOT", "event": "INVALID_STEP_EVENT"}.get(scope, "INVALID_EVENT_EVIDENCE")
                self.reject(module, values, code, None if scope == "current_step" else "pending", None if scope == "current_step" else 7)
                self.assertEqual(calls, [])

    def test_generators_and_iterators_are_not_consumed(self):
        module = self.api()
        for scope in ("current_step", "event", "evidence", "facts"):
            seen = []
            def generate():
                seen.append(True)
                yield ("state", "pending")
            generator = generate()
            iterator = iter([("state", "pending")])
            try:
                for bad in (generator, iterator):
                    values = base()
                    if scope == "facts": values["evidence"]["facts"] = bad
                    else: values[scope] = bad
                    code = {"current_step": "INVALID_STEP_SNAPSHOT", "event": "INVALID_STEP_EVENT"}.get(scope, "INVALID_EVENT_EVIDENCE")
                    self.reject(module, values, code, None if scope == "current_step" else "pending", None if scope == "current_step" else 7)
                self.assertEqual(seen, [])
                self.assertEqual(next(iterator), ("state", "pending"))
            finally:
                generator.close()

    def test_all_required_fields_are_mandatory_and_extras_rejected(self):
        module = self.api()
        for scope, code in (("current_step", "INVALID_STEP_SNAPSHOT"), ("event", "INVALID_STEP_EVENT"), ("evidence", "INVALID_EVENT_EVIDENCE")):
            for key in tuple(base()[scope]) + ("extra",):
                values = base()
                if key == "extra": values[scope][key] = "private-marker"
                else: del values[scope][key]
                state = None if scope == "current_step" and key == "state" else "pending"
                version = None if scope == "current_step" and key == "version" else 7
                with self.subTest(scope=scope, key=key):
                    result = self.reject(module, values, code, state, version)
                    self.assertNotIn("private-marker", repr(result))

    def test_every_mapping_key_must_be_a_native_string(self):
        module = self.api()
        for scope in ("current_step", "event", "evidence", "facts"):
            initial = base()
            row = initial["evidence"]["facts"] if scope == "facts" else initial[scope]
            for field in row:
                values = base()
                target = values["evidence"]["facts"] if scope == "facts" else values[scope]
                changed = {StringChild(k) if k == field else k: v for k, v in target.items()}
                if scope == "facts": values["evidence"]["facts"] = changed
                else: values[scope] = changed
                code = {"current_step": "INVALID_STEP_SNAPSHOT", "event": "INVALID_STEP_EVENT"}.get(scope, "INVALID_EVENT_EVIDENCE")
                with self.subTest(scope=scope, field=field):
                    self.reject(module, values, code, None if scope == "current_step" and field == "state" else "pending", None if scope == "current_step" and field == "version" else 7)

    def test_all_string_fields_reject_string_subclasses(self):
        module = self.api()
        for scope, fields in (("current_step", ("step_id", "state")), ("event", ("step_id", "type", "event_id", "payload_sha256")), ("evidence", ("event_id", "payload_sha256"))):
            for field in fields:
                values = base()
                values[scope][field] = StringChild(values[scope][field])
                code = {"current_step": "INVALID_STEP_SNAPSHOT", "event": "INVALID_STEP_EVENT"}.get(scope, "INVALID_EVENT_EVIDENCE")
                with self.subTest(scope=scope, field=field):
                    self.reject(module, values, code, None if scope == "current_step" and field == "state" else "pending")

    def test_all_integer_fields_reject_non_native_or_out_of_range_values(self):
        module = self.api()
        for scope, field in (("current_step", "version"), ("event", "sequence"), ("evidence", "sequence"), (None, "expected_version")):
            for bad in (True, False, 7.0, "7", None, IntChild(7), -1):
                values = base()
                if scope: values[scope][field] = bad
                else: values[field] = bad
                code = {"current_step": "INVALID_STEP_SNAPSHOT", "event": "INVALID_STEP_EVENT", "evidence": "INVALID_EVENT_EVIDENCE", None: "INVALID_VERSION"}[scope]
                with self.subTest(scope=scope, field=field, bad_type=type(bad).__name__):
                    self.reject(module, values, code, version=None if scope == "current_step" else 7)
        for scope in ("event", "evidence"):
            values = base(); values[scope]["sequence"] = 0
            self.reject(module, values, "INVALID_STEP_EVENT" if scope == "event" else "INVALID_EVENT_EVIDENCE")

    def test_cancel_requires_an_explicit_native_bool(self):
        module = self.api()
        for bad in (None, 0, 1, "false", [], IntChild(0)):
            values = base(); values["cancel_requested"] = bad
            self.reject(module, values, "INVALID_CANCEL_CONTEXT")
        values = base()
        with self.assertRaises(TypeError):
            module.project_step_event(values["current_step"], values["event"], values["evidence"], values["expected_version"])

    def test_step_identifier_ascii_length_and_absolute_end(self):
        module = self.api()
        for good in ("A", "a0_-", "A" + "_" * 127):
            values = base()
            for scope in ("current_step", "event"): values[scope]["step_id"] = good
            self.assertTrue(self.call(module, values).accepted)
        for bad in ("", "A" + "_" * 128, "0step", "_step", "-step", "订单", "é", "a b", " a", "a\n", "a\r", "a\r\n", "a\x00", b"a", None, 1):
            for scope in ("current_step", "event"):
                values = base(); values[scope]["step_id"] = bad
                self.reject(module, values, "INVALID_STEP_SNAPSHOT" if scope == "current_step" else "INVALID_STEP_EVENT")

    def test_uuid_and_digest_exact_canonical_boundaries(self):
        module = self.api()
        uuid = "abcdef01-abcd-abcd-abcd-abcdef012345"
        for field, valid, bads in (
            ("event_id", uuid, (uuid.upper(), uuid.replace("-", ""), uuid[:-1], uuid + "0", " " + uuid, uuid + "\n", uuid + "\r", "g" + uuid[1:], b"uuid", None, 1)),
            ("payload_sha256", "f" * 64, ("F" * 64, "f" * 63, "f" * 65, "g" * 64, "f" * 64 + "\n", " " + "f" * 64, b"hash", None, 1)),
        ):
            values = base()
            for scope in ("event", "evidence"): values[scope][field] = valid
            self.assertTrue(self.call(module, values).accepted)
            for bad in bads:
                for scope in ("event", "evidence"):
                    values = base(); values[scope][field] = bad
                    with self.subTest(scope=scope, field=field, bad_type=type(bad).__name__):
                        self.reject(module, values, "INVALID_STEP_EVENT" if scope == "event" else "INVALID_EVENT_EVIDENCE")
        for uuid in ("00000000-0000-0000-0000-000000000000", "ffffffff-ffff-ffff-ffff-ffffffffffff"):
            values = base()
            for scope in ("event", "evidence"): values[scope]["event_id"] = uuid
            self.assertTrue(self.call(module, values).accepted)

    def test_unknown_boolean_fact_names_are_allowed_without_normalization(self):
        module = self.api()
        values = base()
        values["evidence"]["facts"].update({"": False, "无关": True, " " * 300: False})
        self.assertTrue(self.call(module, values).accepted)
        for bad in (0, 1, None, "false", [], {}, IntChild(1)):
            values = base(); values["evidence"]["facts"]["unrelated"] = bad
            self.reject(module, values, "INVALID_EVENT_EVIDENCE")

    def test_fixture_results_do_not_depend_on_dictionary_insertion_order(self):
        module = self.api()
        def reverse(value):
            if type(value) is dict: return {k: reverse(v) for k, v in reversed(tuple(value.items()))}
            if type(value) is list: return [reverse(v) for v in value]
            return value
        for case in FIXTURE["cases"]:
            with self.subTest(case=case["case_id"]):
                self.assert_decision(module, self.call(module, reverse(copy.deepcopy(case["input"]))), case["expected"])

    def test_frozen_slots_results_are_detached_from_inputs(self):
        module = self.api()
        for accepted in (True, False):
            values = base()
            if not accepted: values["evidence"]["facts"]["step_start_allowed"] = False
            result = self.call(module, values)
            self.assertIs(result.accepted, accepted)
            before = tuple(getattr(result, name) for name in FIELDS)
            self.assertFalse(hasattr(result, "__dict__"))
            for name in FIELDS:
                with self.assertRaises((AttributeError, TypeError)):
                    setattr(result, name, "private-mutation")
            with self.assertRaises((AttributeError, TypeError)):
                result.extra = "private-mutation"
            values["current_step"].update(state="failed", version=99)
            values["event"].clear(); values["evidence"]["facts"].clear()
            self.assertEqual(tuple(getattr(result, name) for name in FIELDS), before)

    def test_invalid_snapshot_preserves_only_native_legal_state_and_version(self):
        module = self.api()
        for bad_state, keep_state in (("private-invalid-state", None), (StringChild("pending"), None), ([], None), (True, None), ("running", "running")):
            for bad_version, keep_version in ((True, None), (IntChild(7), None), (-1, None), ("private-version", None), (0, 0), (7, 7)):
                values = base()
                values["current_step"].update(step_id="bad\n", state=bad_state, version=bad_version)
                result = self.reject(module, values, "INVALID_STEP_SNAPSHOT", keep_state, keep_version)
                self.assertNotIn("private-", repr(result))

    def test_native_dict_dynamic_collision_keys_never_receive_callbacks(self):
        module = self.api()
        callbacks = []

        class CollisionKey:
            def __init__(self, target): self.target = target
            def __hash__(self): callbacks.append("hash"); return hash(self.target)
            def __eq__(self, other): callbacks.append("eq"); return False
            def __repr__(self): callbacks.append("repr"); return "private-dynamic-key"
            def __str__(self): callbacks.append("str"); return "private-dynamic-key"
            def __bool__(self): callbacks.append("bool"); return True

        for target in ("state", "version", "step_id"):
            for replacement in (False, True):
                values = base()
                if replacement: del values["current_step"][target]
                values["current_step"][CollisionKey(target)] = "private-marker"
                callbacks.clear()
                self.reject(module, values, "INVALID_STEP_SNAPSHOT", None if replacement and target == "state" else "pending", None if replacement and target == "version" else 7)
                self.assertEqual(callbacks, [])
        for scope in ("event", "evidence", "facts"):
            values = base()
            row = values["evidence"]["facts"] if scope == "facts" else values[scope]
            row[CollisionKey("state")] = True
            callbacks.clear()
            self.reject(module, values, "INVALID_STEP_EVENT" if scope == "event" else "INVALID_EVENT_EVIDENCE")
            self.assertEqual(callbacks, [])

    def test_dynamic_values_are_never_coerced_compared_or_formatted(self):
        module = self.api()
        callbacks = []

        class DynamicValue:
            def __eq__(self, other): callbacks.append("eq"); raise AssertionError("dynamic equality")
            def __hash__(self): callbacks.append("hash"); raise AssertionError("dynamic hash")
            def __bool__(self): callbacks.append("bool"); raise AssertionError("dynamic truth")
            def __str__(self): callbacks.append("str"); raise AssertionError("dynamic string")
            def __repr__(self): callbacks.append("repr"); raise AssertionError("dynamic repr")
            def __int__(self): callbacks.append("int"); raise AssertionError("dynamic integer")

        positions = [(scope, key) for scope in ("current_step", "event", "evidence") for key in base()[scope]]
        positions += [(None, "cancel_requested"), (None, "expected_version"), ("facts", "step_start_allowed")]
        for scope, field in positions:
            values = base()
            if scope == "facts": values["evidence"]["facts"][field] = DynamicValue()
            elif scope: values[scope][field] = DynamicValue()
            else: values[field] = DynamicValue()
            code = {"current_step": "INVALID_STEP_SNAPSHOT", "event": "INVALID_STEP_EVENT", "evidence": "INVALID_EVENT_EVIDENCE", "facts": "INVALID_EVENT_EVIDENCE"}.get(scope, "INVALID_CANCEL_CONTEXT" if field == "cancel_requested" else "INVALID_VERSION")
            callbacks.clear()
            self.reject(module, values, code, None if scope == "current_step" and field == "state" else "pending", None if scope == "current_step" and field == "version" else 7)
            self.assertEqual(callbacks, [])


def _fixture_test(case):
    def test(self): self.check_case(case)
    test.__doc__ = case["case_id"] + " — " + case["contract_rule"]
    return test

for _case in FIXTURE["cases"]:
    setattr(StepEventProjectionTests, "test_fixture_" + _case["case_id"], _fixture_test(_case))

if __name__ == "__main__":
    unittest.main()
