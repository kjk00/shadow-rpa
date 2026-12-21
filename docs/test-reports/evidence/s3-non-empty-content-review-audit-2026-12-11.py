"""Independent ADR-0032 review probes; imports no test oracle."""
from dataclasses import FrozenInstanceError, fields
import importlib
import json
import math

module = importlib.import_module('shadow_rpa.execution.non_empty')
SOURCE = 'steps.collect.rows'
MEMBER = '00000000-0000-0000-0000-000000000001'
OTHER = '00000000-0000-0000-0000-000000000002'
checks = 0


def require(condition, label):
    global checks
    checks += 1
    if not condition:
        raise AssertionError(label)


def snapshot(value=None):
    return {'source_ref': SOURCE, 'member_ids': [MEMBER],
            'rows': [{'occurrence_id': MEMBER, 'value': {} if value is None else value}]}


def assess(value, **changes):
    limits = dict(expected_source=SOURCE, row_budget=10, node_budget=100,
                  text_budget=100, depth_budget=10, integer_bit_budget=16)
    limits.update(changes)
    return module.assess_non_empty(value, **limits)


def expect(label, value, expected, **changes):
    result = assess(value, **changes)
    require((result.passed, result.row_count, result.error_code) == expected, label)
    return result


PASS = (True, 1, None)
FAIL = lambda code: (False, None, code)
expect('one empty object is a row', snapshot(), PASS)
empty = {'source_ref': SOURCE, 'member_ids': [], 'rows': []}
expect('empty is content false', empty, (False, 0, 'EMPTY_ROWS'),
       row_budget=0, node_budget=0, text_budget=0, depth_budget=0, integer_bit_budget=0)
expect('row prebudget excludes element scan', snapshot(), FAIL('ROW_BUDGET_EXCEEDED'), row_budget=0)
expect('root costs one node', snapshot(), FAIL('CONTENT_NODE_BUDGET_EXCEEDED'), node_budget=0)
expect('empty root boundary', snapshot(), PASS, node_budget=1, depth_budget=0, text_budget=0)

tree = {'x': [None, True, 2, -4, 1.5, '中']}
expect('manual nine nodes two text depth two', snapshot(tree), PASS,
       node_budget=9, text_budget=2, depth_budget=2, integer_bit_budget=3)
expect('one node short', snapshot(tree), FAIL('CONTENT_NODE_BUDGET_EXCEEDED'), node_budget=8)
expect('one text short', snapshot(tree), FAIL('CONTENT_TEXT_BUDGET_EXCEEDED'), text_budget=1)
expect('one depth short', snapshot(tree), FAIL('CONTENT_DEPTH_EXCEEDED'), depth_budget=1)
expect('one integer bit short', snapshot(tree), FAIL('CONTENT_INTEGER_BUDGET_EXCEEDED'), integer_bit_budget=2)
expect('zero integer no magnitude bit', snapshot({'z': 0}), PASS, integer_bit_budget=0)
expect('false is content bool', snapshot({'z': False}), PASS, integer_bit_budget=0)
for label, number in [('nan', math.nan), ('positive-infinity', math.inf), ('negative-infinity', -math.inf)]:
    expect(label, snapshot({'n': number}), FAIL('INVALID_NON_EMPTY_CONTENT'))

class Hostile:
    def __repr__(self):
        raise AssertionError('repr hook')
    def __bool__(self):
        raise AssertionError('bool hook')
    def __iter__(self):
        raise AssertionError('iter hook')
    def __len__(self):
        raise AssertionError('len hook')
    def __eq__(self, other):
        raise AssertionError('eq hook')

class ListChild(list):
    def __iter__(self):
        raise AssertionError('subclass iter hook')

hostile = Hostile()
expect('arbitrary payload object without hooks', snapshot({'bad': hostile}), FAIL('INVALID_NON_EMPTY_CONTENT'))
expect('lower bound before bad unvisited child', snapshot({'bad': hostile}),
       FAIL('CONTENT_NODE_BUDGET_EXCEEDED'), node_budget=1)
expect('key depth before text', snapshot({'a': None}), FAIL('CONTENT_DEPTH_EXCEEDED'), depth_budget=0, text_budget=0)
expect('nested arbitrary object type is checked', snapshot({'a': [hostile]}),
       FAIL('INVALID_NON_EMPTY_CONTENT'), depth_budget=2)
expect('list subclass rejects without iteration', snapshot({'a': ListChild()}), FAIL('INVALID_NON_EMPTY_CONTENT'))
for budget_name in ('row_budget', 'node_budget', 'text_budget', 'depth_budget', 'integer_bit_budget'):
    for value in (True, -1, 1.0):
        expect('strict budget ' + budget_name, snapshot(), FAIL('INVALID_NON_EMPTY_INPUT'), **{budget_name: value})

alias = []
expect('nonancestor alias counts every occurrence', snapshot({'a': alias, 'b': alias}), PASS, node_budget=5, text_budget=2)
expect('alias does not collapse node charge', snapshot({'a': alias, 'b': alias}),
       FAIL('CONTENT_NODE_BUDGET_EXCEEDED'), node_budget=4)
cycle = []
cycle.append(cycle)
expect('active path cycle', snapshot({'a': cycle}), FAIL('INVALID_NON_EMPTY_CONTENT'))
expect('cycle child lower bound wins before visitation', snapshot({'a': cycle}),
       FAIL('CONTENT_NODE_BUDGET_EXCEEDED'), node_budget=3)

deep = None
for _ in range(1500):
    deep = [deep]
expect('deep input uses iterative traversal', snapshot({'a': deep}), PASS,
       node_budget=1503, depth_budget=1501)
expect('deep input bounded exactly', snapshot({'a': deep}), FAIL('CONTENT_DEPTH_EXCEEDED'),
       node_budget=1503, depth_budget=1500)

two = snapshot()
two['member_ids'].append(OTHER)
two['rows'].append({'occurrence_id': OTHER, 'value': {}})
two['rows'].reverse()
expect('occurrence order may differ', two, (True, 2, None), node_budget=2)
two['rows'][1]['value'] = {'bad': hostile}
expect('tail payload cannot hide behind nonempty', two, FAIL('INVALID_NON_EMPTY_CONTENT'))
two['rows'][1] = {'occurrence_id': OTHER, 'value': {}}
expect('duplicate rows', two, FAIL('DUPLICATE_OCCURRENCE'))
two['member_ids'].append(OTHER)
expect('duplicate member precedes row duplicate', two, FAIL('DUPLICATE_OCCURRENCE'))
wrong = snapshot()
wrong['member_ids'] = [OTHER]
wrong['source_ref'] = 'steps.other.rows'
expect('relationship precedes source', wrong, FAIL('OCCURRENCE_MISMATCH'))
wrong['rows'][0]['value'] = {'bad': hostile}
expect('payload precedes both relationship and source', wrong, FAIL('INVALID_NON_EMPTY_CONTENT'))
wrong['rows'].append({'occurrence_id': OTHER})
expect('all metadata precedes first payload', wrong, FAIL('INVALID_NON_EMPTY_INPUT'))
wrong = snapshot()
wrong['source_ref'] = 'steps.other.rows'
expect('fixed source mismatch', wrong, FAIL('SOURCE_REFERENCE_MISMATCH'))
expect('source syntax not trim', snapshot(), FAIL('INVALID_NON_EMPTY_INPUT'), expected_source=SOURCE + chr(10))

original = snapshot({'sensitive': 'review-only-value'})
result = expect('summary only', original, PASS)
require(tuple(field.name for field in fields(result)) == ('passed', 'row_count', 'error_code'), 'result exact fields')
require(not hasattr(result, '__dict__'), 'result slots')
require('review-only-value' not in repr(result) and MEMBER not in repr(result) and SOURCE not in repr(result), 'no payload metadata in result')
try:
    result.passed = False
except FrozenInstanceError:
    require(True, 'frozen result')
else:
    raise AssertionError('mutable result')
original['rows'].clear()
require((result.passed, result.row_count, result.error_code) == PASS, 'input does not back result')
print(json.dumps({'classification': 'independent_pure_function_review_probes',
                  'assertions': checks, 'failures': 0, 'imports_test_oracle': False}))
