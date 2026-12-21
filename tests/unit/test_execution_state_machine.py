"""REQ-EXEC-001 / T-EXEC-001-01: pure execution state transition core.

This file intentionally tests only the ADR-0008 no-I/O boundary. It does not
exercise persistence, event delivery, lease/fencing, crash recovery, or Agent
protocol behavior.
"""

from __future__ import annotations

import copy
import importlib
import importlib.util
from itertools import product
import unittest


MODULE = "shadow_rpa.execution.state_machine"


JOB_EDGES = (
    ("queued", "leased", ("authorized_agent", "capability_match", "account_available", "next_eligible", "attempt_created")),
    ("queued", "cancelled", ("cancel_authorized", "no_valid_attempt")),
    ("leased", "running", ("valid_lease", "attempt_started")),
    ("leased", "queued", ("attempt_proven_not_started", "no_side_effects", "safe_to_retry", "retry_budget_remaining", "attempt_closed")),
    ("leased", "cancel_requested", ("cancel_authorized",)),
    ("leased", "failed", ("known_failure",)),
    ("leased", "uncertain", ("unknown_result",)),
    ("running", "waiting_human", ("human_wait_defined",)),
    ("running", "queued", ("no_unresolved_side_effects", "safe_to_retry", "retry_budget_remaining", "attempt_closed")),
    ("running", "cancel_requested", ("cancel_authorized",)),
    ("running", "succeeded", ("all_required_steps_succeeded", "final_verification_passed")),
    ("running", "failed", ("known_failure",)),
    ("running", "uncertain", ("unknown_result",)),
    ("waiting_human", "running", ("valid_lease", "human_probe_passed")),
    ("waiting_human", "cancel_requested", ("cancel_authorized",)),
    ("waiting_human", "failed", ("known_failure",)),
    ("waiting_human", "uncertain", ("unknown_result",)),
    ("cancel_requested", "cancelled", ("safe_stop_confirmed", "result_known")),
    ("cancel_requested", "succeeded", ("success_evidence_complete",)),
    ("cancel_requested", "failed", ("known_failure",)),
    ("cancel_requested", "uncertain", ("unknown_result",)),
    ("uncertain", "succeeded", ("reconciliation_authorized", "reconciliation_evidence", "success_evidence_complete")),
    ("uncertain", "failed", ("reconciliation_authorized", "reconciliation_evidence", "known_failure")),
    ("uncertain", "cancelled", ("reconciliation_authorized", "reconciliation_evidence", "safe_stop_confirmed")),
)

STEP_EDGES = (
    ("pending", "running", ("step_is_current", "sequence_is_next", "step_start_allowed")),
    ("pending", "cancelled", ("cancel_authorized",)),
    ("running", "succeeded", ("step_success_verified",)),
    ("running", "waiting_human", ("human_wait_defined",)),
    ("running", "failed", ("known_failure",)),
    ("running", "uncertain", ("unknown_result",)),
    ("running", "cancelled", ("safe_stop_confirmed", "result_known")),
    ("waiting_human", "running", ("human_probe_passed",)),
    ("waiting_human", "failed", ("known_failure",)),
    ("waiting_human", "uncertain", ("unknown_result",)),
    ("waiting_human", "cancelled", ("safe_stop_confirmed", "result_known")),
)

JOB_STATES = (
    "queued", "leased", "running", "waiting_human",
    "cancel_requested", "succeeded", "failed", "cancelled", "uncertain",
)
STEP_STATES = (
    "pending", "running", "waiting_human", "succeeded",
    "failed", "cancelled", "uncertain",
)
TERMINAL_JOB_STATES = ("succeeded", "failed", "cancelled")
TERMINAL_STEP_STATES = ("succeeded", "failed", "cancelled")


def all_guards(names: tuple[str, ...]) -> dict[str, bool]:
    return {name: True for name in names}


class ExecutionStateMachineTests(unittest.TestCase):
    def api(self):
        try:
            spec = importlib.util.find_spec(MODULE)
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(spec, "REQ-EXEC-001 missing pure transition module shadow_rpa.execution.state_machine")
        module = importlib.import_module(MODULE)
        self.assertTrue(callable(getattr(module, "transition_job", None)), "Missing transition_job")
        self.assertTrue(callable(getattr(module, "transition_step", None)), "Missing transition_step")
        return module.transition_job, module.transition_step

    def assert_accepted(self, result, target: str, version: int) -> None:
        self.assertIs(type(result.accepted), bool)
        self.assertTrue(result.accepted)
        self.assertEqual(result.state, target)
        self.assertEqual(result.version, version + 1)
        self.assertIsNone(result.error_code)

    def assert_rejected(self, result, state: str, version: object, code: str) -> None:
        self.assertIs(type(result.accepted), bool)
        self.assertFalse(result.accepted)
        self.assertEqual(result.state, state)
        self.assertEqual(result.version, version)
        self.assertEqual(result.error_code, code)

    def test_every_allowed_job_edge_accepts_with_all_guards_and_increments_version(self):
        transition_job, _ = self.api()
        for current, target, required in JOB_EDGES:
            with self.subTest(current=current, target=target):
                result = transition_job(current, target, 7, 7, all_guards(required))
                self.assert_accepted(result, target, 7)

    def test_every_allowed_step_edge_accepts_with_all_guards_and_increments_version(self):
        _, transition_step = self.api()
        for current, target, required in STEP_EDGES:
            with self.subTest(current=current, target=target):
                result = transition_step(current, target, 11, 11, all_guards(required))
                self.assert_accepted(result, target, 11)

    def test_public_state_constants_and_complete_transition_matrices_match_adr(self):
        transition_job, transition_step = self.api()
        module = importlib.import_module(MODULE)
        self.assertEqual(tuple(module.JOB_STATES), JOB_STATES)
        self.assertEqual(tuple(module.STEP_STATES), STEP_STATES)

        job_edges = {(current, target): required for current, target, required in JOB_EDGES}
        for current, target in product(JOB_STATES, repeat=2):
            with self.subTest(kind="job-matrix", current=current, target=target):
                if (current, target) in job_edges:
                    result = transition_job(
                        current, target, 13, 13, all_guards(job_edges[(current, target)]),
                    )
                    self.assert_accepted(result, target, 13)
                elif current == target:
                    result = transition_job(current, target, 13, 13, {})
                    self.assert_rejected(result, current, 13, "NOOP_TRANSITION")
                else:
                    result = transition_job(current, target, 13, 13, {})
                    self.assert_rejected(result, current, 13, "INVALID_STATE")

        step_edges = {(current, target): required for current, target, required in STEP_EDGES}
        for current, target in product(STEP_STATES, repeat=2):
            with self.subTest(kind="step-matrix", current=current, target=target):
                if (current, target) in step_edges:
                    result = transition_step(
                        current, target, 17, 17, all_guards(step_edges[(current, target)]),
                    )
                    self.assert_accepted(result, target, 17)
                elif current == target:
                    result = transition_step(current, target, 17, 17, {})
                    self.assert_rejected(result, current, 17, "NOOP_TRANSITION")
                else:
                    result = transition_step(current, target, 17, 17, {})
                    self.assert_rejected(result, current, 17, "INVALID_STATE")

    def test_each_missing_job_guard_is_rejected_without_mutating_state_or_version(self):
        transition_job, _ = self.api()
        for current, target, required in JOB_EDGES:
            for missing in required:
                with self.subTest(current=current, target=target, missing=missing):
                    guards = all_guards(required)
                    del guards[missing]
                    before = copy.deepcopy(guards)
                    result = transition_job(current, target, 3, 3, guards)
                    self.assert_rejected(result, current, 3, "TRANSITION_GUARD_FAILED")
                    self.assertEqual(guards, before)

    def test_each_missing_step_guard_is_rejected_without_mutating_state_or_version(self):
        _, transition_step = self.api()
        for current, target, required in STEP_EDGES:
            for missing in required:
                with self.subTest(current=current, target=target, missing=missing):
                    guards = all_guards(required)
                    del guards[missing]
                    before = copy.deepcopy(guards)
                    result = transition_step(current, target, 5, 5, guards)
                    self.assert_rejected(result, current, 5, "TRANSITION_GUARD_FAILED")
                    self.assertEqual(guards, before)

    def test_false_guards_are_rejected_with_stable_code(self):
        transition_job, transition_step = self.api()
        for current, target, required in JOB_EDGES:
            for false_guard in required:
                guards = all_guards(required)
                guards[false_guard] = False
                with self.subTest(kind="job", current=current, target=target, false_guard=false_guard):
                    self.assert_rejected(transition_job(current, target, 1, 1, guards), current, 1, "TRANSITION_GUARD_FAILED")
        for current, target, required in STEP_EDGES:
            for false_guard in required:
                guards = all_guards(required)
                guards[false_guard] = False
                with self.subTest(kind="step", current=current, target=target, false_guard=false_guard):
                    self.assert_rejected(transition_step(current, target, 1, 1, guards), current, 1, "TRANSITION_GUARD_FAILED")

    def test_truthy_non_boolean_guard_values_are_rejected(self):
        transition_job, transition_step = self.api()
        for kind, transition, edges in (
            ("job", transition_job, JOB_EDGES),
            ("step", transition_step, STEP_EDGES),
        ):
            for state, target, required in edges:
                for guard in required:
                    for value in (1, "yes", [True], {"ok": True}):
                        guards = all_guards(required)
                        guards[guard] = value
                        with self.subTest(kind=kind, state=state, target=target, guard=guard, value=value):
                            self.assert_rejected(transition(state, target, 1, 1, guards), state, 1, "TRANSITION_GUARD_FAILED")

    def test_non_mapping_guards_are_rejected_without_echoing_inputs(self):
        transition_job, transition_step = self.api()
        marker = "private-guard-container-marker"
        for kind, transition, state, target in (
            ("job", transition_job, "queued", "leased"),
            ("step", transition_step, "pending", "running"),
        ):
            for guards in (None, True, 1, marker, [marker], (marker,)):
                with self.subTest(kind=kind, guards=guards):
                    before = copy.deepcopy(guards)
                    result = transition(state, target, 0, 0, guards)
                    self.assert_rejected(result, state, 0, "TRANSITION_GUARD_FAILED")
                    self.assertEqual(guards, before)
                    self.assertNotIn(marker, repr(result))

    def test_zero_version_is_valid_for_every_allowed_edge(self):
        transition_job, transition_step = self.api()
        for kind, transition, edges in (
            ("job", transition_job, JOB_EDGES),
            ("step", transition_step, STEP_EDGES),
        ):
            for state, target, required in edges:
                with self.subTest(kind=kind, state=state, target=target):
                    result = transition(state, target, 0, 0, all_guards(required))
                    self.assert_accepted(result, target, 0)
                    self.assertIs(type(result.state), str)
                    self.assertIs(type(result.version), int)

    def test_mutable_version_subclasses_are_rejected_and_not_retained(self):
        transition_job, transition_step = self.api()

        class MutableVersion(int):
            pass

        marker = "private-version-subclass-marker"
        for kind, transition, state, target, required in (
            ("job", transition_job, "queued", "leased", JOB_EDGES[0][2]),
            ("step", transition_step, "pending", "running", STEP_EDGES[0][2]),
        ):
            guards = all_guards(required)
            dynamic_version = MutableVersion(0)
            dynamic_version.metadata = [marker]
            cases = (
                ((state, target, dynamic_version, 0, guards), state, None, "INVALID_VERSION"),
                ((state, target, 0, dynamic_version, guards), state, 0, "INVALID_VERSION"),
            )
            for args, safe_state, safe_version, code in cases:
                with self.subTest(kind=kind, code=code, args=args[:4]):
                    result = transition(*args)
                    self.assert_rejected(result, safe_state, safe_version, code)
                    self.assertNotIn(marker, repr(result))
                    if result.state is not None:
                        self.assertIs(type(result.state), str)
                    if result.version is not None:
                        self.assertIs(type(result.version), int)

    def test_retry_edges_use_distinct_leased_and_running_evidence(self):
        transition_job, _ = self.api()
        leased_guards = all_guards(JOB_EDGES[3][2])
        del leased_guards["attempt_proven_not_started"]
        self.assert_rejected(
            transition_job("leased", "queued", 1, 1, leased_guards),
            "leased", 1, "TRANSITION_GUARD_FAILED",
        )

        running_guards = all_guards(JOB_EDGES[8][2])
        running_result = transition_job("running", "queued", 2, 2, running_guards)
        self.assert_accepted(running_result, "queued", 2)

        legacy_guards = {
            "no_side_effects": True,
            "safe_to_retry": True,
            "retry_budget_remaining": True,
            "attempt_closed": True,
        }
        self.assert_rejected(
            transition_job("running", "queued", 2, 2, legacy_guards),
            "running", 2, "TRANSITION_GUARD_FAILED",
        )

    def test_unknown_states_are_rejected_before_guard_analysis(self):
        transition_job, transition_step = self.api()
        self.assert_rejected(transition_job("unknown", "running", 1, 1, {}), None, 1, "INVALID_STATE")
        self.assert_rejected(transition_job("queued", "unknown", 1, 1, {}), "queued", 1, "INVALID_STATE")
        self.assert_rejected(transition_step("unknown", "running", 1, 1, {}), None, 1, "INVALID_STATE")
        self.assert_rejected(transition_step("pending", "unknown", 1, 1, {}), "pending", 1, "INVALID_STATE")

    def test_unlisted_edges_and_terminal_out_edges_are_rejected(self):
        transition_job, transition_step = self.api()
        for current, target in (("queued", "succeeded"), ("leased", "waiting_human"), ("running", "leased"), ("uncertain", "queued")):
            with self.subTest(kind="job", current=current, target=target):
                self.assert_rejected(transition_job(current, target, 2, 2, {}), current, 2, "INVALID_STATE")
        for current in TERMINAL_JOB_STATES:
            with self.subTest(kind="job-terminal", current=current):
                self.assert_rejected(transition_job(current, "queued", 2, 2, {}), current, 2, "INVALID_STATE")
        for current, target in (("pending", "succeeded"), ("running", "pending"), ("uncertain", "running")):
            with self.subTest(kind="step", current=current, target=target):
                self.assert_rejected(transition_step(current, target, 2, 2, {}), current, 2, "INVALID_STATE")
        for current in TERMINAL_STEP_STATES:
            with self.subTest(kind="step-terminal", current=current):
                self.assert_rejected(transition_step(current, "pending", 2, 2, {}), current, 2, "INVALID_STATE")

    def test_same_state_is_a_noop_and_does_not_increment_version(self):
        transition_job, transition_step = self.api()
        for state in JOB_STATES:
            with self.subTest(kind="job", state=state):
                result = transition_job(state, state, 4, 4, {})
                self.assert_rejected(result, state, 4, "NOOP_TRANSITION")
        for state in STEP_STATES:
            with self.subTest(kind="step", state=state):
                result = transition_step(state, state, 4, 4, {})
                self.assert_rejected(result, state, 4, "NOOP_TRANSITION")

    def test_invalid_and_stale_versions_are_rejected_without_state_change(self):
        transition_job, transition_step = self.api()
        invalid_versions = (True, 1.0, "1", -1, 0.5, [], {"version": 1})
        for current_version in invalid_versions:
            with self.subTest(kind="job", current_version=current_version):
                result = transition_job("queued", "leased", current_version, 1, all_guards(JOB_EDGES[0][2]))
                self.assert_rejected(result, "queued", None, "INVALID_VERSION")
            with self.subTest(kind="step", current_version=current_version):
                result = transition_step("pending", "running", current_version, 1, all_guards(STEP_EDGES[0][2]))
                self.assert_rejected(result, "pending", None, "INVALID_VERSION")
        for expected_version in (True, 1.0, "1", -1, 0.5, [], {"version": 1}):
            with self.subTest(kind="job-invalid-expected", expected_version=expected_version):
                result = transition_job("queued", "leased", 3, expected_version, all_guards(JOB_EDGES[0][2]))
                self.assert_rejected(result, "queued", 3, "INVALID_VERSION")
            with self.subTest(kind="step-invalid-expected", expected_version=expected_version):
                result = transition_step("pending", "running", 3, expected_version, all_guards(STEP_EDGES[0][2]))
                self.assert_rejected(result, "pending", 3, "INVALID_VERSION")
        for expected_version in (2, 4):
            with self.subTest(kind="job-stale", expected_version=expected_version):
                result = transition_job("queued", "leased", 3, expected_version, all_guards(JOB_EDGES[0][2]))
                self.assert_rejected(result, "queued", 3, "STALE_VERSION")
            with self.subTest(kind="step-stale", expected_version=expected_version):
                result = transition_step("pending", "running", 3, expected_version, all_guards(STEP_EDGES[0][2]))
                self.assert_rejected(result, "pending", 3, "STALE_VERSION")

    def test_step_start_requires_current_and_next_sequence_guards(self):
        _, transition_step = self.api()
        required = ("step_is_current", "sequence_is_next", "step_start_allowed")
        for guard in required:
            guards = all_guards(required)
            guards[guard] = False
            result = transition_step("pending", "running", 8, 8, guards)
            self.assert_rejected(result, "pending", 8, "TRANSITION_GUARD_FAILED")

    def test_step_uncertain_has_no_outgoing_transition(self):
        _, transition_step = self.api()
        for target in STEP_STATES:
            with self.subTest(target=target):
                result = transition_step("uncertain", target, 1, 1, {})
                if target == "uncertain":
                    self.assert_rejected(result, "uncertain", 1, "NOOP_TRANSITION")
                else:
                    self.assert_rejected(result, "uncertain", 1, "INVALID_STATE")

    def test_invalid_dynamic_state_and_version_values_are_normalized_and_not_echoed(self):
        transition_job, transition_step = self.api()
        marker = "private-transition-marker"

        invalid_state = ["unknown", marker]
        result = transition_job(invalid_state, "leased", 5, 5, {})
        self.assert_rejected(result, None, 5, "INVALID_STATE")
        self.assertIsNot(result.state, invalid_state)
        self.assertNotIn(marker, repr(result))

        invalid_target = {"target": marker}
        result = transition_step("pending", invalid_target, 6, 6, {})
        self.assert_rejected(result, "pending", 6, "INVALID_STATE")
        self.assertIsNot(result.state, invalid_target)
        self.assertNotIn(marker, repr(result))

        invalid_current_version = [marker]
        result = transition_job("queued", "leased", invalid_current_version, 1, all_guards(JOB_EDGES[0][2]))
        self.assert_rejected(result, "queued", None, "INVALID_VERSION")
        self.assertIsNot(result.version, invalid_current_version)
        self.assertNotIn(marker, repr(result))

        invalid_expected_version = {"version": marker}
        result = transition_step("pending", "running", 7, invalid_expected_version, all_guards(STEP_EDGES[0][2]))
        self.assert_rejected(result, "pending", 7, "INVALID_VERSION")
        self.assertIsNot(result.version, invalid_expected_version)
        self.assertNotIn(marker, repr(result))

    def test_results_and_inputs_are_immutable_and_do_not_echo_guard_values(self):
        transition_job, transition_step = self.api()
        guards = all_guards(JOB_EDGES[0][2])
        guards["audit_marker"] = "private-transition-marker"
        before = copy.deepcopy(guards)
        accepted = transition_job("queued", "leased", 1, 1, guards)
        self.assertEqual(guards, before)
        self.assertNotIn("private-transition-marker", repr(accepted))
        with self.assertRaises((AttributeError, TypeError)):
            accepted.state = "running"
        with self.assertRaises((AttributeError, TypeError)):
            accepted.version = 99

        step_guards = all_guards(STEP_EDGES[0][2])
        step_guards["sequence_is_next"] = False
        step_guards["audit_marker"] = "private-transition-marker"
        before = copy.deepcopy(step_guards)
        rejected = transition_step("pending", "running", 1, 1, step_guards)
        self.assert_rejected(rejected, "pending", 1, "TRANSITION_GUARD_FAILED")
        self.assertEqual(step_guards, before)
        self.assertNotIn("private-transition-marker", repr(rejected))
        for field, value in (("accepted", True), ("state", "running"), ("version", 99), ("error_code", "private-transition-marker")):
            with self.subTest(field=field):
                with self.assertRaises((AttributeError, TypeError)):
                    setattr(rejected, field, value)


if __name__ == "__main__":
    unittest.main()
