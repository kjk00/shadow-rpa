"""REQ-EXEC-001 / T-EXEC-001-01: ADR-0009 summary-only behavior.

Expected results come from reviewed synthetic vectors and explicit contract
boundaries. These tests do not verify HTTP, hashing, authentication or storage.
"""

from __future__ import annotations

import copy
from decimal import Decimal
import importlib
import importlib.util
import json
from pathlib import Path
from types import MappingProxyType
import unittest


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / "docs/test-fixtures/s3-event-sequence-v1.json").read_text(encoding="utf-8"))
MODULE = "shadow_rpa.execution.event_sequence"
KEYS = ("event_id", "sequence", "payload_sha256")


def event(sequence: int) -> dict:
    return {
        "event_id": f"00000000-0000-0000-0000-{sequence:012x}",
        "sequence": sequence,
        "payload_sha256": f"{sequence:064x}",
    }


def materialize(case: dict) -> tuple[list, list]:
    catalog = FIXTURE["catalog"]
    values = {scope: [copy.deepcopy(catalog[ref]) for ref in case[scope]] for scope in ("confirmed", "incoming")}
    for edit in case.get("edits", []):
        del values[edit["scope"]][edit["index"]][edit["delete"]]
    return values["confirmed"], values["incoming"]


class EventSequenceTests(unittest.TestCase):
    def api(self):
        try:
            spec = importlib.util.find_spec(MODULE)
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(spec, "REQ-EXEC-001 missing ADR-0009 event summary assessment API")
        module = importlib.import_module(MODULE)
        self.assertTrue(callable(getattr(module, "assess_event_batch", None)), "Missing assess_event_batch")
        for name in ("EventSummary", "EventBatchDecision"):
            self.assertIsInstance(getattr(module, name, None), type, f"Missing {name} value type")
        return module

    def assert_decision(self, result, *, accepted, last, ids=(), new=(), error=None):
        self.assertIs(type(result.accepted), bool)
        self.assertIs(result.accepted, accepted)
        self.assertEqual(result.last_accepted_sequence, last)
        if last is not None:
            self.assertIs(type(result.last_accepted_sequence), int)
        self.assertIs(type(result.accepted_event_ids), tuple)
        self.assertIs(type(result.new_events), tuple)
        self.assertEqual(result.accepted_event_ids, tuple(ids))
        self.assertEqual(result.error_code, error)
        self.assertEqual(
            tuple((row.event_id, row.sequence, row.payload_sha256) for row in result.new_events),
            tuple((row["event_id"], row["sequence"], row["payload_sha256"]) for row in new),
        )
        for row in result.new_events:
            self.assertIs(type(row.event_id), str)
            self.assertIs(type(row.sequence), int)
            self.assertIs(type(row.payload_sha256), str)

    def assert_invalid_summary(self, assess, row):
        for scope in ("history", "batch"):
            with self.subTest(scope=scope):
                if scope == "history":
                    result = assess([row], [event(2)])
                    self.assert_decision(result, accepted=False, last=None, error="INVALID_EVENT_HISTORY")
                else:
                    result = assess([event(1)], [row])
                    self.assert_decision(result, accepted=False, last=1, error="INVALID_EVENT_BATCH")

    def check_fixture(self, case):
        module = self.api()
        confirmed, incoming = materialize(case)
        before = copy.deepcopy((confirmed, incoming))
        expected = case["expected"]
        result = module.assess_event_batch(confirmed, incoming)
        self.assertIs(type(result), module.EventBatchDecision)
        self.assert_decision(
            result, accepted=expected["accepted"], last=expected["last"],
            ids=tuple(FIXTURE["catalog"][ref]["event_id"] for ref in expected["ack_refs"]),
            new=tuple(FIXTURE["catalog"][ref] for ref in expected["new_refs"]),
            error=expected["error"],
        )
        self.assertEqual((confirmed, incoming), before)
        for row in result.new_events:
            self.assertIs(type(row), module.EventSummary)
        if not expected["accepted"]:
            for row in confirmed + incoming:
                self.assertNotIn(row["event_id"], repr(result))
                if "payload_sha256" in row:
                    self.assertNotIn(row["payload_sha256"], repr(result))

    def test_native_list_and_tuple_inputs_are_accepted(self):
        assess = self.api().assess_event_batch
        for history_container in (list, tuple):
            for batch_container in (list, tuple):
                with self.subTest(history=history_container, batch=batch_container):
                    result = assess(history_container([event(1)]), batch_container([event(1), event(2)]))
                    self.assert_decision(result, accepted=True, last=2, ids=(event(1)["event_id"], event(2)["event_id"]), new=(event(2),))

    def test_exact_maximum_batch_of_one_hundred_is_accepted(self):
        assess = self.api().assess_event_batch
        rows = [event(sequence) for sequence in range(1, 101)]
        result = assess([], rows)
        self.assert_decision(result, accepted=True, last=100, ids=tuple(row["event_id"] for row in rows), new=rows)

    def test_one_hundred_and_one_is_rejected_without_truncation(self):
        assess = self.api().assess_event_batch
        rows = [event(sequence) for sequence in range(2, 103)]
        before = copy.deepcopy(rows)
        self.assert_decision(assess([event(1)], rows), accepted=False, last=1, error="INVALID_EVENT_BATCH")
        self.assertEqual(rows, before)

    def test_history_is_not_limited_to_the_request_batch_limit(self):
        assess = self.api().assess_event_batch
        history = [event(sequence) for sequence in range(1, 151)]
        new = [event(sequence) for sequence in range(151, 251)]
        self.assert_decision(assess(history, new), accepted=True, last=250, ids=tuple(row["event_id"] for row in new), new=new)
        self.assert_decision(assess(history, [event(2), event(3)]), accepted=True, last=150, ids=(event(2)["event_id"], event(3)["event_id"]))

    def test_non_native_containers_are_rejected(self):
        assess = self.api().assess_event_batch

        class ListChild(list):
            pass

        class TupleChild(tuple):
            pass

        invalid = (None, True, 1, "private-container-marker", {}, {"x"}, MappingProxyType({}), ListChild(), TupleChild())
        for value in invalid:
            with self.subTest(container=type(value)):
                self.assert_decision(assess(value, [event(1)]), accepted=False, last=None, error="INVALID_EVENT_HISTORY")
                self.assert_decision(assess([event(1)], value), accepted=False, last=1, error="INVALID_EVENT_BATCH")

    def test_generators_and_iterators_are_not_consumed(self):
        assess = self.api().assess_event_batch
        for scope in ("history", "batch"):
            consumed = []

            def generate():
                consumed.append(True)
                yield event(1)

            generator = generate()
            iterator = iter([event(1)])
            try:
                for value in (generator, iterator):
                    with self.subTest(scope=scope, input=type(value)):
                        if scope == "history":
                            self.assert_decision(assess(value, [event(1)]), accepted=False, last=None, error="INVALID_EVENT_HISTORY")
                        else:
                            self.assert_decision(assess([], value), accepted=False, last=0, error="INVALID_EVENT_BATCH")
                self.assertEqual(consumed, [])
                self.assertEqual(next(iterator), event(1))
            finally:
                generator.close()

    def test_summary_must_be_a_native_dict(self):
        assess = self.api().assess_event_batch

        class DictChild(dict):
            pass

        for row in (None, True, 1, "private-row-marker", [], (), MappingProxyType(event(1)), DictChild(event(1))):
            with self.subTest(row=type(row)):
                self.assert_invalid_summary(assess, row)

    def test_every_required_summary_field_is_mandatory(self):
        assess = self.api().assess_event_batch
        for field in KEYS:
            row = event(1)
            del row[field]
            with self.subTest(field=field):
                self.assert_invalid_summary(assess, row)

    def test_extra_fields_are_rejected_without_echoing_private_values(self):
        assess = self.api().assess_event_batch
        marker = "private-extra-field-marker"
        row = event(1) | {"private": {"value": marker}}
        self.assert_invalid_summary(assess, row)
        for result in (assess([row], [event(2)]), assess([event(1)], [row])):
            self.assertNotIn(marker, repr(result))

    def test_keys_must_be_exact_native_strings(self):
        assess = self.api().assess_event_batch

        class StringChild(str):
            pass

        for field in KEYS:
            row = {StringChild(key) if key == field else key: value for key, value in event(1).items()}
            with self.subTest(field=field):
                self.assert_invalid_summary(assess, row)
        row = event(1)
        row[1] = row.pop("sequence")
        self.assert_invalid_summary(assess, row)

    def test_uuid_format_and_native_string_boundaries(self):
        assess = self.api().assess_event_batch

        class StringChild(str):
            pass

        valid = "abcdef01-abcd-abcd-abcd-abcdef012345"
        invalid = (
            None, True, 1, b"uuid", [], {"private": "marker"}, StringChild(valid),
            "", valid.upper(), valid.replace("-", ""), valid[:-1], valid + "0",
            valid + "\n", valid + "\r\n", " " + valid, valid + " ", "g" + valid[1:],
            "ａ" + valid[1:], valid[:8] + "_" + valid[9:],
        )
        for value in invalid:
            with self.subTest(value=value):
                self.assert_invalid_summary(assess, event(1) | {"event_id": value})

    def test_digest_format_and_native_string_boundaries(self):
        assess = self.api().assess_event_batch

        class StringChild(str):
            pass

        for value in (None, True, 1, b"a" * 64, [], {}, StringChild("a" * 64), "", "a" * 63, "a" * 65, "A" * 64, "g" * 64, "a" * 64 + "\n", "a" * 64 + "\r\n", " " + "a" * 63, "ａ" * 64):
            with self.subTest(value=value):
                self.assert_invalid_summary(assess, event(1) | {"payload_sha256": value})

    def test_sequence_requires_positive_native_integer(self):
        assess = self.api().assess_event_batch

        class IntChild(int):
            pass

        for value in (None, True, False, 0, -1, 1.0, 0.5, "1", [], {}, Decimal(1), IntChild(1)):
            with self.subTest(value=value):
                self.assert_invalid_summary(assess, event(1) | {"sequence": value})

    def test_large_positive_sequence_is_a_gap_rather_than_invalid_shape(self):
        assess = self.api().assess_event_batch
        row = event(1) | {"sequence": 2 ** 128}
        self.assert_decision(assess([], [row]), accepted=False, last=0, error="EVENT_SEQUENCE_GAP")

    def test_late_batch_collision_precedes_earlier_new_sequence_gap(self):
        assess = self.api().assess_event_batch
        self.assert_decision(assess([], [event(3), event(4), event(3)]), accepted=False, last=0, error="IDEMPOTENCY_CONFLICT")

    def test_success_snapshots_survive_mutation_of_both_inputs(self):
        assess = self.api().assess_event_batch
        history = [event(1)]
        rows = [event(1), event(2), event(3)]
        before = copy.deepcopy((history, rows))
        result = assess(history, rows)
        self.assertEqual((history, rows), before)
        for row in history + rows:
            row.clear()
            row["private"] = ["private-mutation-marker"]
        history.clear()
        rows.clear()
        self.assert_decision(result, accepted=True, last=3, ids=tuple(event(sequence)["event_id"] for sequence in (1, 2, 3)), new=(event(2), event(3)))
        self.assertNotIn("private-mutation-marker", repr(result))

    def test_decisions_are_frozen_and_slotted_on_success_and_each_rejection(self):
        module = self.api()
        results = (
            module.assess_event_batch([], [event(1)]),
            module.assess_event_batch(None, [event(1)]),
            module.assess_event_batch([event(1)], []),
            module.assess_event_batch([event(1)], [event(1) | {"payload_sha256": "f" * 64}]),
            module.assess_event_batch([event(1)], [event(3)]),
        )
        for result in results:
            with self.subTest(error=result.error_code):
                self.assertIs(type(result), module.EventBatchDecision)
                self.assertFalse(hasattr(result, "__dict__"))
                for field in ("accepted", "last_accepted_sequence", "accepted_event_ids", "new_events", "error_code", "private"):
                    with self.subTest(field=field):
                        with self.assertRaises((AttributeError, TypeError)):
                            setattr(result, field, ["private-mutability-marker"])

    def test_new_summaries_are_frozen_and_slotted(self):
        module = self.api()
        result = module.assess_event_batch([], [event(1)])
        self.assert_decision(result, accepted=True, last=1, ids=(event(1)["event_id"],), new=(event(1),))
        summary = result.new_events[0]
        self.assertIs(type(summary), module.EventSummary)
        self.assertFalse(hasattr(summary, "__dict__"))
        for field in (*KEYS, "private"):
            with self.subTest(field=field):
                with self.assertRaises((AttributeError, TypeError)):
                    setattr(summary, field, ["private-summary-marker"])

    def test_cyclic_invalid_values_are_rejected_without_recursive_retention(self):
        assess = self.api().assess_event_batch
        row = event(1)
        row["payload_sha256"] = row
        for result in (assess([row], [event(2)]), assess([event(1)], [row])):
            self.assertFalse(result.accepted)
            self.assertEqual(result.accepted_event_ids, ())
            self.assertEqual(result.new_events, ())
            self.assertNotIn(row["event_id"], repr(result))
        self.assertIs(row["payload_sha256"], row)

    def test_public_package_exports_new_and_existing_state_machine_apis(self):
        module = self.api()
        package = importlib.import_module("shadow_rpa.execution")
        for name in ("assess_event_batch", "EventSummary", "EventBatchDecision"):
            self.assertIs(getattr(package, name, None), getattr(module, name))
        state_machine = importlib.import_module("shadow_rpa.execution.state_machine")
        for name in ("transition_job", "transition_step", "TransitionResult", "JOB_STATES", "STEP_STATES"):
            self.assertIs(getattr(package, name, None), getattr(state_machine, name))


def fixture_test(case):
    def test(self):
        self.check_fixture(case)
    test.__doc__ = f"Reviewed fixture: {case['case_id']}"
    return test


for _case in FIXTURE["cases"]:
    setattr(EventSequenceTests, "test_fixture_" + _case["case_id"], fixture_test(_case))


if __name__ == "__main__":
    unittest.main()
