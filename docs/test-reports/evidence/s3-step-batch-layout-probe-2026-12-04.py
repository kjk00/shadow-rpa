"""Independent ADR-0014 empty-batch layout oracle; not a UAT test.

The acceptance grammar follows the ADR independently of implementation code.
It does not import the production module until main() and never calls its
private helpers to derive expected results. Probe counts are not test methods.
"""
from __future__ import annotations

import dataclasses
import itertools
import json
import re


STATES = ("succeeded", "pending", "running", "waiting_human", "failed", "uncertain", "cancelled")
SYMBOLS = dict(zip(STATES, "SPRW FUC".replace(" ", "")))
NORMAL = re.compile(r"S*(?:R|W)?P*")
STOPPED = re.compile(r"S*(?:F|U)C*P*|S*C+P*")


def main():
    from shadow_rpa.execution.step_batch import plan_step_event_batch

    checked = accepted = 0
    for length in range(1, 6):
        for states in itertools.product(STATES, repeat=length):
            word = "".join(SYMBOLS[state] for state in states)
            for stop, quarantine, cancel in itertools.product((False, True), repeat=3):
                layout = NORMAL.fullmatch(word) is not None or (stop and STOPPED.fullmatch(word) is not None)
                valid = (layout and (not quarantine or stop) and ("uncertain" not in states or quarantine)
                         and (not any(state in ("failed", "uncertain", "cancelled") for state in states) or stop))
                snapshot = dict(steps=[dict(step_id="s"+str(i), state=state, version=0) for i, state in enumerate(states)],
                                last_sequence=1, attempt_started=True, stop_required=stop, quarantine_required=quarantine)
                expected = dict(accepted=bool(valid), changes=(), last_planned_sequence=1 if valid else None,
                                stop_required=stop or cancel if valid else True, quarantine_required=quarantine if valid else False,
                                error_code=None if valid else "INVALID_BATCH_SNAPSHOT")
                result = dataclasses.asdict(plan_step_event_batch(snapshot, (), [], [], cancel_requested=cancel))
                if result != expected:
                    raise AssertionError(dict(states=states, stop=stop, quarantine=quarantine, cancel=cancel, expected=expected, actual=result))
                checked += 1
                accepted += valid
    print(json.dumps(dict(checked=checked, accepted=accepted, rejected=checked-accepted, mismatches=0,
                          scope="ADR-0014 empty-batch complete layouts length 1..5; stop/quarantine/cancel combinations"), sort_keys=True))


if __name__ == "__main__":
    main()
