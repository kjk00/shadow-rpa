"""Independent real public-API risk probes; no mocked internal decisions."""
from dataclasses import asdict
import json
import math
import tracemalloc

from shadow_rpa.execution.native_correspondence import assess_native_correspondence

SOURCE = 'steps.review_probe.rows'
POLICY = dict(expected_source=SOURCE, row_budget=20, node_budget=600000,
              text_budget=100000, depth_budget=7000, integer_bit_budget=2048)
COUNT = 0

def snap(values):
    ids = [f'{i+1:08x}-0000-0000-0000-000000000000' for i in range(len(values))]
    return dict(source_ref=SOURCE, member_ids=ids,
                rows=[dict(occurrence_id=identity, value=value)
                      for identity, value in zip(ids, values)])

def check(label, left, right, code=None, **overrides):
    global COUNT
    policy = dict(POLICY, **overrides)
    result = assess_native_correspondence(left, right, **policy)
    expected = dict(passed=code is None, row_count=len(left['rows']) if code is None else None,
                    error_code=code)
    assert asdict(result) == expected, (label, asdict(result), expected)
    COUNT += 1
    print('PASS', label, json.dumps(asdict(result), sort_keys=True))
    return result

# Dense alias reuse across rows must remain equivalent to independently
# materialized occurrences, and the last appearance remains checked.
shared = {'provenance': {'label': '\ud800', 'number': -(2 ** 1023)}, 'zero': -0.0}
left = snap([{'v': [shared, shared]}, {'v': shared}, {'v': shared}])
def independent():
    return {'provenance': {'label': '\ud800', 'number': -(2 ** 1023)}, 'zero': -0.0}
right = snap([{'v': [independent(), independent()]},
              {'v': independent()}, {'v': independent()}])
check('cross_row_aliases_equivalent', left, right)
right['rows'][-1]['value']['v']['zero'] = 0.0
check('last_alias_signedzero_detected', left, right, 'CONTENT_MISMATCH')
right['rows'][-1]['value']['v']['zero'] = -0.0
right['rows'][-1]['value']['v']['provenance']['number'] = -(2 ** 1023) + 1
check('last_alias_large_integer_exact', left, right, 'CONTENT_MISMATCH')
check('integer_exact_bit_boundary', snap([{'n': -(2 ** 1023)}]),
      snap([{'n': -(2 ** 1023)}]), integer_bit_budget=1024)
check('integer_one_bit_over_original', snap([{'n': -(2 ** 1023)}]),
      snap([{}]), 'ORIGINAL_CONTENT_INTEGER_BUDGET_EXCEEDED', integer_bit_budget=1023)
check('integer_one_bit_over_adapted', snap([{}]), snap([{'n': -(2 ** 1023)}]),
      'ADAPTED_CONTENT_INTEGER_BUDGET_EXCEEDED', integer_bit_budget=1023)

# Frozen hand-written scalar alternatives; the public call supplies neither
# oracle nor a recursive mirror of the comparator implementation.
for label, a, b in [
    ('unicode_key_normalization', {'é': 1}, {'e\u0301': 1}),
    ('surrogate_key_exact', {'\ud800': 0}, {'\ud801': 0}),
    ('subnormal_sign', {'v': math.ulp(0.0)}, {'v': -math.ulp(0.0)}),
    ('float_nextafter', {'v': 1.0}, {'v': math.nextafter(1.0, 2.0)}),
    ('nested_bool_int', {'v': [{'n': True}]}, {'v': [{'n': 1}]}),
    ('nested_int_float', {'v': [{'n': 1}]}, {'v': [{'n': 1.0}]}),
    ('unknown_nested_key_retained', {'v': {'future': None}}, {'v': {}}),
    ('nested_dict_order', {'v': {'first': [], 'second': {}}},
                          {'v': {'second': {}, 'first': []}}),
]:
    check(label, snap([a]), snap([b]), 'CONTENT_MISMATCH')

# Complete validation precedes obvious sequence/size differences, even with
# a legal empty original or a source mismatch later in the original gates.
bad = snap([{}, {}, {'tail': float('nan')}])
check('adapted_tail_error_beats_empty_member_difference', snap([]), bad,
      'ADAPTED_INVALID_NON_EMPTY_CONTENT')
bad = snap([{}, {'tail': [None] * 100}]); bad['source_ref'] = 'steps.other.rows'
check('original_payload_budget_beats_source_and_adapted_error', bad, None,
      'ORIGINAL_CONTENT_NODE_BUDGET_EXCEEDED', node_budget=10)
left = snap([{'v': 1}, {'v': 2}, {'v': 3}])
right = snap([{'v': 999}, {'v': 2}, {'v': 3}]); right['rows'][1:] = reversed(right['rows'][1:])
check('late_occurrence_difference_beats_first_payload', left, right,
      'ROW_OCCURRENCE_SEQUENCE_MISMATCH')

class Hook:
    armed = False
    calls = 0
    def __hash__(self):
        if self.armed:
            type(self).calls += 1
            raise AssertionError('hash hook executed')
        return 12345
    def __eq__(self, other):
        type(self).calls += 1
        raise AssertionError('equality hook executed')
    def __repr__(self):
        type(self).calls += 1
        raise AssertionError('repr hook executed')
    __str__ = __repr__

for side in ('original', 'adapted'):
    key = Hook(); bad = snap([{}, {'payload': {key: None}}]); key.armed = True
    check(side + '_late_hostile_key', bad if side == 'original' else snap([{}]),
          bad if side == 'adapted' else None, side.upper() + '_INVALID_NON_EMPTY_CONTENT')
    assert Hook.calls == 0

# Depth 6000 exercises the actual comparator beyond Python recursion limits.
a = b = None
for _ in range(6000):
    a = [a]; b = [b]
left, right = snap([{'v': a}]), snap([{'v': b}])
check('depth_6000_exact', left, right, depth_budget=6001)
check('depth_6000_rejected_one_less', left, right,
      'ORIGINAL_CONTENT_DEPTH_EXCEEDED', depth_budget=6000)
tail = b
for _ in range(5999):
    tail = tail[0]
tail[0] = False
check('depth_6000_terminal_difference', left, right, 'CONTENT_MISMATCH')

# Inputs are allocated before tracing; only the actual API's extra allocation
# is measured. This is local supporting evidence, not a production target.
memory = []
for width in (20000, 200000):
    left, right = snap([{'wide': [None] * width}]), snap([{'wide': [None] * width}])
    tracemalloc.start()
    check('width_' + str(width), left, right, node_budget=width + 3,
          text_budget=4, depth_budget=2, integer_bit_budget=0, row_budget=1)
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    memory.append(dict(width=width, current_bytes=current, peak_bytes=peak))
assert max(item['peak_bytes'] for item in memory) < 65536, memory
print('SUMMARY', json.dumps(dict(public_api_checks=COUNT, hooks=Hook.calls,
                                 wide_local_peak_measurements=memory), sort_keys=True))
