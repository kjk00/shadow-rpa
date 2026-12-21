"""Independent S3.24 risk probes; run only after observed Red and implementation."""
import math
from shadow_rpa.execution import synthetic_row as m

UID = "00000001-0000-0000-0000-000000000000"
STOP = "SYNTHETIC_ROW_CHECKPOINT_STOPPED"
CLOSED = "SYNTHETIC_ROW_CONTEXT_CLOSED"
FORMAT = "INVALID_SYNTHETIC_ROW_FORMAT"
INTEGER = "SYNTHETIC_ROW_INTEGER_BUDGET_EXCEEDED"
TEXT = "SYNTHETIC_ROW_TEXT_BUDGET_EXCEEDED"
INPUT = "INVALID_SYNTHETIC_ROW_INPUT"
POLICY = dict(max_bytes=100000, max_nodes=20000, max_text_codepoints=20000,
              max_depth=5000, max_integer_bits=20000)
calls = 0


def raw(value):
    return b'{"occurrence_id":"' + UID.encode("ascii") + b'","value":' + value + b'}\n'


def contexts(stop=None, **limits):
    return m._RowLedger(policy=dict(POLICY, **limits)), m._RowCheckpoint(stop_before_step=stop)


def decode(value, ledger, checkpoint, code=None):
    global calls
    result = m._decode_synthetic_row_shared(value, expected_occurrence_id=UID,
                                             ledger=ledger, checkpoint=checkpoint)
    calls += 1
    assert (result.passed, result.error_code) == (code is None, code)
    if code is not None:
        assert result.copy_row() is None
    return result


# Exact hand-counted nodes/text/depth/bits, then every permitted interruption prefix.
value = br'{"z":[{"a":"\u0061\ud83d\ude00"},true,false,null,-0.0,123],"e":{}}'
sample = raw(value)
limits = dict(max_nodes=13, max_text_codepoints=5, max_depth=3, max_integer_bits=7)
ledger, checkpoint = contexts(**limits)
result = decode(sample, ledger, checkpoint)
assert (ledger.nodes_used, ledger.text_codepoints_used, ledger.failed) == (13, 5, False)
copied = result.copy_row()["value"]
assert tuple(copied) == ("z", "e")
assert copied["z"][:4] == [{"a": "a😀"}, True, False, None]
assert math.copysign(1.0, copied["z"][4]) == -1.0
assert type(copied["z"][5]) is int and copied["z"][5] == 123
trace = checkpoint.copy_trace()
assert sum(item[0] == "freeze_node" for item in trace) == 13
assert sum(item[0] == "freeze_before" for item in trace) == 4
assert sum(item[0] == "freeze_after" for item in trace) == 4
for cutoff in range(len(trace)):
    interrupted, control = contexts(stop=cutoff, **limits)
    decode(sample, interrupted, control, STOP)
    assert interrupted.failed and control.stopped
    assert control.steps_completed == cutoff
    assert control.copy_trace() == trace[:cutoff]
    fresh = m._RowCheckpoint(stop_before_step=0)
    decode(b"not JSON", interrupted, fresh, CLOSED)
    assert (fresh.steps_completed, fresh.stopped, fresh.copy_trace()) == (0, False, ())
complete, control = contexts(stop=len(trace), **limits)
decode(sample, complete, control)
assert not control.stopped

# A second failure preserves spent costs and the first immutable result.
ledger, checkpoint = contexts(max_nodes=6, max_text_codepoints=5)
first = decode(raw(b'{"x":"ab"}'), ledger, checkpoint)
decode(raw(b'{"x":"ab"}'), ledger, checkpoint, TEXT)
assert (ledger.nodes_used, ledger.text_codepoints_used, ledger.failed) == (6, 5, True)
assert first.copy_row()["value"] == {"x": "ab"}

# Hand-written numeric grammar, type and signed-zero expectations.
numeric = ((b"0", 0, None), (b"-0", 0, None), (b"1", None, INTEGER),
           (b"01", None, FORMAT), (b"-01", None, FORMAT),
           (b"1e", None, FORMAT), (b"0.e1", None, FORMAT),
           (b"+1", None, FORMAT), (b".1", None, FORMAT),
           (b"1e+3", 1000.0, None), (b"-0e-99999", -0.0, None),
           (b"1" + b"0" * 5000 + b"e-5000", 1.0, None))
for token, expected, code in numeric:
    ledger, checkpoint = contexts(max_integer_bits=0)
    decision = decode(raw(b'{"x":' + token + b'}'), ledger, checkpoint, code)
    if code is None:
        actual = decision.copy_row()["value"]["x"]
        assert type(actual) is type(expected) and actual == expected
        if type(expected) is float and expected == 0.0:
            assert math.copysign(1.0, actual) == math.copysign(1.0, expected)
    else:
        assert ledger.failed

# Iterative deep construction/freeze/copy, beyond usual recursion limits.
depth = 4000
ledger, checkpoint = contexts(max_depth=depth + 1, max_nodes=depth + 3,
                              max_text_codepoints=1, max_integer_bits=0)
decision = decode(raw(b'{"x":' + b'[' * depth + b'0' + b']' * depth + b'}'),
                  ledger, checkpoint)
assert sum(item[0] == "freeze_node" for item in checkpoint.copy_trace()) == depth + 3
copied = decision.copy_row()["value"]["x"]
for _ in range(depth):
    assert type(copied) is list and len(copied) == 1
    copied = copied[0]
assert type(copied) is int and copied == 0


class HostileMeta(type):
    def __eq__(self, other):
        raise AssertionError("unexpected metaclass equality")
    def __hash__(self):
        raise AssertionError("unexpected metaclass hashing")


class Hostile(metaclass=HostileMeta):
    def __repr__(self):
        raise AssertionError("unexpected repr")
    def __len__(self):
        raise AssertionError("unexpected length")


for field in ("raw", "expected_occurrence_id", "ledger", "checkpoint"):
    ledger, checkpoint = contexts()
    args = dict(raw=sample, expected_occurrence_id=UID, ledger=ledger, checkpoint=checkpoint)
    args[field] = Hostile()
    decision = m._decode_synthetic_row_shared(**args)
    calls += 1
    assert (decision.passed, decision.error_code) == (False, INPUT)
    assert (ledger.nodes_used, ledger.text_codepoints_used, ledger.failed) == (0, 0, False)
    assert checkpoint.copy_trace() == ()

print("PASS independent risk probes; decode_calls=" + str(calls)
      + "; exhaustive_cutoffs=" + str(len(trace))
      + "; deep_containers=" + str(depth))
