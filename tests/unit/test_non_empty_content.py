"""REQ-DATA-002 / T-DATA-002-01: ADR-0032 bounded given-content behavior.

No test result establishes source authenticity, authority, witness or execution rights.
"""
from __future__ import annotations

import copy
import dataclasses
import importlib
import importlib.util
from types import MappingProxyType
import unittest

MODULE = 'shadow_rpa.execution.non_empty'
MISSING = 'REQ-DATA-002 missing ADR-0032 non_empty content API'
SOURCE = 'steps.collect.rows'
M1 = '00000000-0000-0000-0000-000000000001'
M2 = 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'
M3 = 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb'
BUDGETS = dict(row_budget=10, node_budget=1000, text_budget=1000,
               depth_budget=100, integer_bit_budget=100)
FIELDS = ('passed', 'row_count', 'error_code')


class DictChild(dict): pass
class ListChild(list): pass
class StringChild(str): pass
class IntChild(int): pass
class FloatChild(float): pass


class Trap:
    """Construction may hash a key; assessment must not touch its hooks."""
    def __init__(self):
        self.armed = False
        self.calls = []

    def hit(self, name):
        if self.armed:
            self.calls.append(name)
            raise AssertionError('input hook executed: ' + name)
        return 1234567

    def __hash__(self): return self.hit('hash')
    def __eq__(self, other): return self.hit('eq')
    def __len__(self): return self.hit('len')
    def __iter__(self): return self.hit('iter')
    def __bool__(self): return self.hit('bool')
    def __str__(self):
        self.hit('str')
        return 'SYN-PRIVATE'
    def __repr__(self):
        self.hit('repr')
        return 'SYN-PRIVATE'
    def __int__(self): return self.hit('int')
    def __float__(self): return self.hit('float')


class TrapMeta(type):
    def __eq__(self, other):
        raise AssertionError('metaclass eq executed')
    def __hash__(self):
        raise AssertionError('metaclass hash executed')


class MetaTrap(metaclass=TrapMeta): pass


def snap(values=None, members=None):
    values = [{}] if values is None else values
    members = [M1, M2, M3][:len(values)] if members is None else members
    return {'source_ref': SOURCE, 'member_ids': list(members),
            'rows': [{'occurrence_id': member, 'value': value}
                     for member, value in zip(members, values)]}


class NonEmptyContentTests(unittest.TestCase):
    def api(self):
        try:
            spec = importlib.util.find_spec(MODULE)
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(spec, MISSING)
        module = importlib.import_module(MODULE)
        self.assertTrue(callable(getattr(module, 'assess_non_empty', None)), MISSING)
        self.assertIsInstance(getattr(module, 'NonEmptyDecision', None), type, MISSING)
        return module

    def call(self, module, value, *, expected_source=SOURCE, **budgets):
        limits = dict(BUDGETS)
        limits.update(budgets)
        return module.assess_non_empty(value, expected_source=expected_source, **limits)

    def assert_decision(self, module, result, passed, count, code):
        self.assertIs(type(result), module.NonEmptyDecision)
        self.assertEqual(tuple(field.name for field in dataclasses.fields(result)), FIELDS)
        self.assertIs(type(result.passed), bool)
        if count is not None:
            self.assertIs(type(result.row_count), int)
        self.assertEqual((result.passed, result.row_count, result.error_code), (passed, count, code))
        self.assertFalse(hasattr(result, '__dict__'))
        self.assertNotIn('SYN-PRIVATE', repr(result))
        self.assertNotIn(SOURCE, repr(result))
        self.assertNotIn(M1, repr(result))

    def reject(self, module, value, code, **kwargs):
        self.assert_decision(module, self.call(module, value, **kwargs), False, None, code)

    def test_module_api_and_exact_immutable_decision(self):
        module = self.api()
        result = self.call(module, snap())
        self.assert_decision(module, result, True, 1, None)
        for field in FIELDS:
            with self.assertRaises((dataclasses.FrozenInstanceError, AttributeError)):
                setattr(result, field, None)

    def test_one_empty_object_is_a_row_and_equal_content_keeps_occurrences(self):
        module = self.api()
        for value, count in ((snap(), 1), (snap([{}, {}]), 2)):
            self.assert_decision(module, self.call(module, value), True, count, None)

    def test_valid_empty_set_has_zero_count_but_no_pass(self):
        module = self.api()
        self.assert_decision(module, self.call(module, snap([], []), row_budget=0,
                             node_budget=0, text_budget=0, depth_budget=0,
                             integer_bit_budget=0), False, 0, 'EMPTY_ROWS')

    def test_all_budgets_are_explicit_strict_nonnegative_integers(self):
        module = self.api()
        for key in BUDGETS:
            for index, invalid in enumerate((True, False, -1, 1.0, None, '1', IntChild(1))):
                with self.subTest(budget=key, variant=index):
                    self.reject(module, snap(), 'INVALID_NON_EMPTY_INPUT', **{key: invalid})
            limits = dict(BUDGETS)
            del limits[key]
            with self.assertRaises(TypeError):
                module.assess_non_empty(snap(), expected_source=SOURCE, **limits)

    def test_source_syntax_is_complete_ascii_and_not_trimmed(self):
        module = self.api()
        valid = ('steps.a.rows', 'steps.A_9-z.rows', 'steps.' + 'a' * 128 + '.rows')
        for source in valid:
            value = snap(); value['source_ref'] = source
            self.assert_decision(module, self.call(module, value, expected_source=source), True, 1, None)
        bad = ('', 'collect.rows', 'steps.1a.rows', 'steps.a.accepted_count',
               'steps.a.rows' + chr(10), ' steps.a.rows', 'steps.é.rows',
               'steps.' + 'a' * 129 + '.rows', StringChild(SOURCE), None)
        for index, source in enumerate(bad):
            with self.subTest(variant=index):
                self.reject(module, snap(), 'INVALID_NON_EMPTY_INPUT', expected_source=source)
                value = snap(); value['source_ref'] = source
                self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')

    def test_envelope_and_lists_are_exact_native_shapes(self):
        module = self.api()
        for index, value in enumerate((None, [], DictChild(snap()), MappingProxyType(snap()))):
            with self.subTest(outer=index): self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')
        for key in ('source_ref', 'member_ids', 'rows'):
            value = snap(); del value[key]
            self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')
        value = snap(); value['trusted'] = True
        self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')
        for key in ('member_ids', 'rows'):
            for index, replacement in enumerate(((), ListChild(), iter(()), None)):
                with self.subTest(key=key, variant=index):
                    value = snap(); value[key] = replacement
                    self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')

    def test_row_budget_uses_both_lengths_before_scanning_elements(self):
        module = self.api()
        self.reject(module, snap(), 'ROW_BUDGET_EXCEEDED', row_budget=0)
        value = snap(); value['member_ids'] = [None, None]
        self.reject(module, value, 'ROW_BUDGET_EXCEEDED', row_budget=1)
        value = snap(); value['rows'] = [None, None]
        self.reject(module, value, 'ROW_BUDGET_EXCEEDED', row_budget=1)
        self.assert_decision(module, self.call(module, snap([{}, {}]), row_budget=2), True, 2, None)

    def test_member_and_row_occurrence_uuid_formats_are_strict(self):
        module = self.api()
        bad = ('', M2.upper(), M1 + chr(10), M1 + ' ', M1.replace('-', ''), 1,
               StringChild(M1), 'g' * 8 + M1[8:])
        for index, member in enumerate(bad):
            with self.subTest(variant=index):
                value = snap(); value['member_ids'][0] = member
                self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')
                value = snap(); value['rows'][0]['occurrence_id'] = member
                self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')

    def test_every_row_wrapper_and_value_root_is_checked(self):
        module = self.api()
        bad_rows = (None, (), DictChild(occurrence_id=M1, value={}),
                    {'occurrence_id': M1}, {'occurrence_id': M1, 'value': {}, 'extra': 1},
                    {'occurrence_id': M1, 'value': []},
                    {'occurrence_id': M1, 'value': DictChild()})
        for index, row in enumerate(bad_rows):
            with self.subTest(variant=index):
                value = snap(); value['rows'][0] = row
                self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')

    def test_all_metadata_precedes_any_payload_validation(self):
        module = self.api()
        value = snap([{'bad': object()}, {}]); value['rows'][1]['occurrence_id'] = 'bad'
        self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')
        value = snap([{'bad': object()}, {}]); value['member_ids'][1] = 'bad'
        self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')

    def test_supported_native_scalars_nested_lists_and_objects(self):
        module = self.api()
        payload = {'': [None, True, False, 0, 1, -1, 1.5, -0.0, '', '汉字', {}, []]}
        self.assert_decision(module, self.call(module, snap([payload])), True, 1, None)

    def test_invalid_payload_types_and_subclasses_do_not_convert(self):
        module = self.api()
        bad = (object(), b'bytes', {1, 2}, (), iter(()), MappingProxyType({}),
               DictChild(), ListChild(), StringChild('value'), IntChild(1), FloatChild(1.0))
        for index, value in enumerate(bad):
            with self.subTest(variant=index):
                self.reject(module, snap([{'x': value}]), 'INVALID_NON_EMPTY_CONTENT')
        for value in (float('nan'), float('inf'), -float('inf')):
            self.reject(module, snap([{'x': value}]), 'INVALID_NON_EMPTY_CONTENT')

    def test_payload_dict_keys_must_be_native_strings(self):
        module = self.api()
        for index, key in enumerate((1, None, False, StringChild('k'))):
            with self.subTest(variant=index):
                self.reject(module, snap([{key: None}]), 'INVALID_NON_EMPTY_CONTENT')

    def test_hostile_unknown_keys_and_values_never_execute_hooks(self):
        module = self.api()
        for position in ('envelope', 'row', 'payload_key', 'payload_value', 'budget', 'source'):
            trap = Trap()
            value = snap(); kwargs = {}
            code = 'INVALID_NON_EMPTY_INPUT'
            if position == 'envelope': value = {trap: 1, 'rows': [], 'member_ids': []}
            elif position == 'row': value['rows'][0] = {trap: 1, 'value': {}}
            elif position == 'payload_key': value['rows'][0]['value'] = {trap: None}; code = 'INVALID_NON_EMPTY_CONTENT'
            elif position == 'payload_value': value['rows'][0]['value'] = {'x': trap}; code = 'INVALID_NON_EMPTY_CONTENT'
            elif position == 'budget': kwargs['row_budget'] = trap
            else: kwargs['expected_source'] = trap
            trap.armed = True
            with self.subTest(position=position): self.reject(module, value, code, **kwargs)
            self.assertEqual(trap.calls, [])

    def test_unknown_metaclass_equality_and_hash_never_execute(self):
        module = self.api()
        value = MetaTrap()
        self.reject(module, snap([{'x': value}]), 'INVALID_NON_EMPTY_CONTENT')
        self.reject(module, value, 'INVALID_NON_EMPTY_INPUT')
        self.reject(module, snap(), 'INVALID_NON_EMPTY_INPUT', node_budget=value)

    def test_node_budget_counts_row_roots_dict_keys_and_list_elements(self):
        module = self.api()
        self.assert_decision(module, self.call(module, snap(), node_budget=1), True, 1, None)
        self.reject(module, snap(), 'CONTENT_NODE_BUDGET_EXCEEDED', node_budget=0)
        value = snap([{'k': [None, None]}])  # root, key, list, two nulls = 5
        self.assert_decision(module, self.call(module, value, node_budget=5), True, 1, None)
        self.reject(module, value, 'CONTENT_NODE_BUDGET_EXCEEDED', node_budget=4)
        self.assert_decision(module, self.call(module, snap([{}, {}]), node_budget=2), True, 2, None)
        self.reject(module, snap([{}, {}]), 'CONTENT_NODE_BUDGET_EXCEEDED', node_budget=1)

    def test_text_budget_counts_keys_and_values_in_codepoints_across_rows(self):
        module = self.api()
        value = snap([{'k': '汉😀'}, {'z': ''}])  # k + two codepoints + z = 4
        self.assert_decision(module, self.call(module, value, text_budget=4), True, 2, None)
        self.reject(module, value, 'CONTENT_TEXT_BUDGET_EXCEEDED', text_budget=3)
        self.assert_decision(module, self.call(module, snap([{'': ''}]), text_budget=0), True, 1, None)
        self.assert_decision(module, self.call(module, snap([{'x': '\ud800'}]), text_budget=2), True, 1, None)
        self.reject(module, snap([{'x': '\ud800'}]), 'CONTENT_TEXT_BUDGET_EXCEEDED', text_budget=1)

    def test_depth_has_root_zero_and_includes_object_keys(self):
        module = self.api()
        self.assert_decision(module, self.call(module, snap(), depth_budget=0), True, 1, None)
        self.reject(module, snap([{'k': None}]), 'CONTENT_DEPTH_EXCEEDED', depth_budget=0)
        value = snap([{'k': [[None]]}])  # null depth3
        self.assert_decision(module, self.call(module, value, depth_budget=3), True, 1, None)
        self.reject(module, value, 'CONTENT_DEPTH_EXCEEDED', depth_budget=2)

    def test_integer_magnitude_budget_does_not_treat_bool_as_int(self):
        module = self.api()
        self.assert_decision(module, self.call(module, snap([{'x': [0, True, False]}]), integer_bit_budget=0), True, 1, None)
        for value in (1, -1):
            self.assert_decision(module, self.call(module, snap([{'x': value}]), integer_bit_budget=1), True, 1, None)
            self.reject(module, snap([{'x': value}]), 'CONTENT_INTEGER_BUDGET_EXCEEDED', integer_bit_budget=0)
        for value in (2 ** 99, -(2 ** 99)):
            self.assert_decision(module, self.call(module, snap([{'x': value}]), integer_bit_budget=100), True, 1, None)
            self.reject(module, snap([{'x': value}]), 'CONTENT_INTEGER_BUDGET_EXCEEDED', integer_bit_budget=99)

    def test_node_lower_bound_precedes_unvisited_bad_children(self):
        module = self.api()
        self.reject(module, snap([{1: object()}]), 'CONTENT_NODE_BUDGET_EXCEEDED', node_budget=2)
        self.reject(module, snap([{'k': [object()]}]), 'CONTENT_NODE_BUDGET_EXCEEDED', node_budget=3)
        self.reject(module, snap([{'k': None}]), 'CONTENT_NODE_BUDGET_EXCEEDED', node_budget=1, depth_budget=0)

    def test_visited_invalid_type_and_cycle_precede_depth_and_node(self):
        module = self.api()
        self.reject(module, snap([{'k': object()}]), 'INVALID_NON_EMPTY_CONTENT', depth_budget=1)
        loop = {}; loop['k'] = loop
        self.reject(module, snap([loop]), 'INVALID_NON_EMPTY_CONTENT', depth_budget=1)
        self.reject(module, snap([{1: None}]), 'INVALID_NON_EMPTY_CONTENT', node_budget=3)

    def test_nonancestor_aliases_are_allowed_and_charged_per_occurrence(self):
        module = self.api()
        shared = {'k': 'x'}
        value = snap([{'a': shared, 'b': shared}])  # 9 nodes, 6 text codepoints
        self.assert_decision(module, self.call(module, value, node_budget=9, text_budget=6), True, 1, None)
        self.reject(module, value, 'CONTENT_NODE_BUDGET_EXCEEDED', node_budget=8)
        self.reject(module, value, 'CONTENT_TEXT_BUDGET_EXCEEDED', text_budget=5)
        shared = {'k': None}; value = snap([shared, shared])
        self.assert_decision(module, self.call(module, value, node_budget=6), True, 2, None)
        self.reject(module, value, 'CONTENT_NODE_BUDGET_EXCEEDED', node_budget=5)

    def test_dict_and_list_ancestor_cycles_are_content_errors(self):
        module = self.api()
        loop = {}; loop['self'] = loop
        self.reject(module, snap([loop]), 'INVALID_NON_EMPTY_CONTENT')
        loop = []; loop.append(loop)
        self.reject(module, snap([{'self': loop}]), 'INVALID_NON_EMPTY_CONTENT')

    def test_deep_valid_payload_does_not_use_python_recursion_limit(self):
        module = self.api()
        chain = None
        for _ in range(1500): chain = [chain]
        self.assert_decision(module, self.call(module, snap([{'deep': chain}]), node_budget=2000,
                                              depth_budget=2000), True, 1, None)
        self.reject(module, snap([{'deep': chain}]), 'CONTENT_DEPTH_EXCEEDED', node_budget=2000,
                    depth_budget=1499)

    def test_occurrence_duplicates_precede_set_mismatch_and_source(self):
        module = self.api()
        value = snap([{}, {}]); value['member_ids'] = [M1, M1]
        value['source_ref'] = 'steps.other.rows'
        self.reject(module, value, 'DUPLICATE_OCCURRENCE')
        value = snap([{}, {}]); value['rows'][1]['occurrence_id'] = M1
        self.reject(module, value, 'DUPLICATE_OCCURRENCE')

    def test_occurrence_exact_set_allows_reorder_but_rejects_equal_count_substitution(self):
        module = self.api()
        value = snap([{}, {}]); value['member_ids'].reverse()
        self.assert_decision(module, self.call(module, value), True, 2, None)
        value['member_ids'] = [M1, M3]
        self.reject(module, value, 'OCCURRENCE_MISMATCH')
        value = snap(); value['member_ids'] = []
        self.reject(module, value, 'OCCURRENCE_MISMATCH')
        value = snap([], [M1])
        self.reject(module, value, 'OCCURRENCE_MISMATCH')

    def test_fixed_source_mismatch_including_empty_set_is_rejected(self):
        module = self.api()
        for value in (snap(), snap([], [])):
            value['source_ref'] = 'steps.other.rows'
            self.reject(module, value, 'SOURCE_REFERENCE_MISMATCH')

    def test_payload_rejects_before_occurrence_or_source_and_checks_tail(self):
        module = self.api()
        value = snap([{}, {'SYN-PRIVATE': object()}]); value['member_ids'] = [M1, M1]
        value['source_ref'] = 'steps.other.rows'
        self.reject(module, value, 'INVALID_NON_EMPTY_CONTENT')
        value = snap([{}, {'huge': 'SYN-PRIVATE'}])
        self.reject(module, value, 'CONTENT_TEXT_BUDGET_EXCEEDED', text_budget=4)

    def test_payload_depth_first_order_is_deterministic(self):
        module = self.api()
        first = {'a': {'x': 'long'}, 'b': object()}
        self.reject(module, snap([first]), 'CONTENT_TEXT_BUDGET_EXCEEDED', text_budget=2)
        second = {'b': object(), 'a': {'x': 'long'}}
        self.reject(module, snap([second]), 'INVALID_NON_EMPTY_CONTENT', text_budget=2)

    def test_input_unchanged_and_result_keeps_no_mutable_snapshot(self):
        module = self.api()
        value = snap([{'secret': 'SYN-PRIVATE', 'nested': [None, True, 42]}])
        before = copy.deepcopy(value)
        result = self.call(module, value)
        self.assert_decision(module, result, True, 1, None)
        self.assertEqual(value, before)
        value['rows'].clear(); value['member_ids'].clear(); value['source_ref'] = 'steps.changed.rows'
        self.assert_decision(module, result, True, 1, None)
        rejected = snap([{'secret': 'SYN-PRIVATE'}]); before = copy.deepcopy(rejected)
        self.reject(module, rejected, 'CONTENT_TEXT_BUDGET_EXCEEDED', text_budget=0)
        self.assertEqual(rejected, before)


if __name__ == '__main__':
    unittest.main()
