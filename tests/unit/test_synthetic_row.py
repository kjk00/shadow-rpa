"""REQ-DATA-002: independent bytes-to-row behavior for frozen ADR-0039."""
from __future__ import annotations

import dataclasses
import importlib
import importlib.util
import math
from types import MappingProxyType
import unittest

MODULE = 'shadow_rpa.execution.synthetic_row'
UID = '00000001-0000-0000-0000-000000000000'
OTHER = '00000002-0000-0000-0000-000000000000'
POLICY = dict(max_bytes=100000, max_nodes=20000, max_text_codepoints=20000,
              max_depth=2000, max_integer_bits=20000)
INPUT = 'INVALID_SYNTHETIC_ROW_INPUT'
FORMAT = 'INVALID_SYNTHETIC_ROW_FORMAT'
ENCODING = 'INVALID_SYNTHETIC_ROW_ENCODING'
BYTE = 'SYNTHETIC_ROW_BYTE_BUDGET_EXCEEDED'
DEPTH = 'SYNTHETIC_ROW_DEPTH_EXCEEDED'
NODE = 'SYNTHETIC_ROW_NODE_BUDGET_EXCEEDED'
TEXT = 'SYNTHETIC_ROW_TEXT_BUDGET_EXCEEDED'
INTEGER = 'SYNTHETIC_ROW_INTEGER_BUDGET_EXCEEDED'
OCCURRENCE = 'SYNTHETIC_ROW_OCCURRENCE_MISMATCH'

def line(value=b'{}', occurrence=UID):
    return b'{"occurrence_id":"' + occurrence.encode('ascii') + b'","value":' + value + b'}\n'

class IntChild(int): pass
class StrChild(str): pass
class BytesChild(bytes): pass
class DictChild(dict): pass

class Trap:
    def __init__(self): self.armed, self.calls = False, []
    def hit(self, name):
        if self.armed:
            self.calls.append(name)
            raise AssertionError('unexpected input hook: ' + name)
        return 7919
    def __hash__(self): return self.hit('hash')
    def __eq__(self, other): return self.hit('eq')
    def __len__(self): return self.hit('len')
    def __iter__(self): self.hit('iter'); return iter(())
    def __bool__(self): return self.hit('bool')
    def __repr__(self): self.hit('repr'); return 'SYN-PRIVATE'
    def __str__(self): self.hit('str'); return 'SYN-PRIVATE'
    def __int__(self): return self.hit('int')

class TrapMeta(type):
    def __hash__(self): raise AssertionError('metaclass hash')
    def __eq__(self, other): raise AssertionError('metaclass eq')
class MetaTrap(metaclass=TrapMeta): pass

class SyntheticRowTests(unittest.TestCase):
    def api(self):
        try: spec = importlib.util.find_spec(MODULE)
        except ModuleNotFoundError: spec = None
        self.assertIsNotNone(spec, 'REQ-DATA-002 missing ADR39 synthetic row API')
        module = importlib.import_module(MODULE)
        self.assertTrue(callable(getattr(module, 'decode_synthetic_row', None)))
        self.assertIsInstance(getattr(module, 'SyntheticRowDecision', None), type)
        return module
    def call(self, module, raw=None, *, expected=UID, policy=None, **limits):
        if raw is None: raw = line()
        if policy is None: policy = dict(POLICY, **limits)
        return module.decode_synthetic_row(raw, expected_occurrence_id=expected, policy=policy)
    def decision(self, module, result, code=None):
        self.assertIs(type(result), module.SyntheticRowDecision)
        self.assertIs(type(result.passed), bool)
        self.assertEqual((result.passed, result.error_code), (code is None, code))
        self.assertFalse(hasattr(result, '__dict__'))
        for secret in ('SYN-PRIVATE', 'secret', UID, OTHER, 'occurrence_id', 'value'):
            self.assertNotIn(secret, repr(result)); self.assertNotIn(secret, str(result))
        if code is not None: self.assertIsNone(result.copy_row())
        return result
    def ok(self, module, raw=None, **kwargs):
        return self.decision(module, self.call(module, raw, **kwargs))
    def bad(self, module, raw, code, **kwargs):
        return self.decision(module, self.call(module, raw, **kwargs), code)

    def test_api_required_arguments(self):
        m = self.api()
        for kwargs in ({}, {'expected_occurrence_id': UID}, {'policy': dict(POLICY)}):
            with self.subTest(keys=tuple(kwargs)), self.assertRaises(TypeError):
                m.decode_synthetic_row(line(), **kwargs)
        with self.assertRaises(TypeError):
            m.decode_synthetic_row(expected_occurrence_id=UID, policy=dict(POLICY))
        with self.assertRaises(TypeError): m.decode_synthetic_row(line(), UID, dict(POLICY))

    def test_empty_payload_and_metadata_exemption(self):
        m = self.api()
        result = self.ok(m, max_nodes=1, max_text_codepoints=0, max_depth=0, max_integer_bits=0)
        self.assertEqual(result.copy_row(), {'occurrence_id': UID, 'value': {}})
        self.assertEqual(tuple(result.copy_row()), ('occurrence_id', 'value'))

    def test_policy_exact_shape_and_native_type(self):
        m = self.api()
        for value in ([], (), DictChild(POLICY), MappingProxyType(POLICY), False):
            with self.subTest(type=type(value).__name__): self.bad(m, line(), INPUT, policy=value)
        for key in POLICY:
            missing = dict(POLICY); del missing[key]
            self.bad(m, line(), INPUT, policy=missing)
        self.bad(m, line(), INPUT, policy=dict(POLICY, unknown=0))
        renamed = dict(POLICY); renamed[StrChild('max_bytes')] = renamed.pop('max_bytes')
        self.bad(m, line(), INPUT, policy=renamed)

    def test_policy_native_nonnegative_integer_limits(self):
        m = self.api()
        for key in POLICY:
            for variant, value in enumerate((True, False, -1, 1.0, '1', None, IntChild(1), MetaTrap())):
                with self.subTest(key=key, variant=variant):
                    self.bad(m, line(), INPUT, policy=dict(POLICY, **{key: value}))

    def test_unknown_inputs_and_policy_keys_never_run_hooks(self):
        m = self.api()
        for where in ('raw', 'expected', 'policy', 'value', 'key'):
            trap = Trap(); policy = dict(POLICY)
            raw, expected, selected = line(), UID, policy
            if where == 'raw': raw = trap
            elif where == 'expected': expected = trap
            elif where == 'policy': selected = trap
            elif where == 'value': policy['max_nodes'] = trap
            else:
                del policy['max_nodes']; policy[trap] = 1
            trap.armed = True
            self.decision(m, m.decode_synthetic_row(raw, expected_occurrence_id=expected, policy=selected), INPUT)
            self.assertEqual(trap.calls, [])
        self.bad(m, MetaTrap(), INPUT)

    def test_expected_uuid_exact_native_and_absolute_end(self):
        m = self.api()
        for value in ('', UID+'\n', UID+' ', 'ABCDEF01-2345-6789-abcd-ef0123456789',
                      UID.replace('-', ''), UID[:-1]+'g', StrChild(UID), 1, None):
            self.bad(m, line(), INPUT, expected=value)
        self.ok(m, line(occurrence='abcdef01-2345-6789-abcd-ef0123456789'),
                expected='abcdef01-2345-6789-abcd-ef0123456789')

    def test_raw_exact_bytes_no_conversion(self):
        m = self.api()
        for value in ('{}\n', bytearray(line()), memoryview(line()), BytesChild(line()), iter((line(),)), False):
            self.bad(m, value, INPUT)
        self.decision(m, m.decode_synthetic_row(None, expected_occurrence_id=UID, policy=dict(POLICY)), INPUT)

    def test_byte_budget_zero_exact_and_over(self):
        m = self.api(); raw = line()
        self.ok(m, raw, max_bytes=len(raw))
        self.bad(m, raw, BYTE, max_bytes=len(raw)-1)
        self.bad(m, raw, BYTE, max_bytes=0)

    def test_parameter_then_bytes_then_framing_then_encoding(self):
        m = self.api()
        self.bad(m, b'\xff\r', INPUT, policy=dict(POLICY, max_nodes=True))
        self.bad(m, b'\xff\r', BYTE, max_bytes=0)
        self.bad(m, b'\xff\r', FORMAT)
        self.bad(m, b'\xff\n', ENCODING, max_nodes=0)

    def test_framing_single_lf_and_no_raw_cr_or_internal_lf(self):
        m = self.api()
        for raw in (b'', b'\n', line()[:-1], line()+b'\n', line().replace(b'\n', b'\r\n'),
                    line()+line(), b'\n'+line(), line().replace(b'"value"', b'\r"value"')):
            self.bad(m, raw, FORMAT)

    def test_space_tab_and_escaped_linebreaks(self):
        m = self.api()
        raw = b' \t{ "value" : '+br'{"s":"a\nb\rc\t"}'+b', "occurrence_id" : "'+UID.encode()+b'" }\t \n'
        self.assertEqual(self.ok(m, raw).copy_row()['value'], {'s': 'a\nb\rc\t'})
        for raw in (b'\x0b'+line(), line().replace(b':{}', b':\x0c{}'), line().replace(b':{}', b':{}\x0b')):
            self.bad(m, raw, FORMAT)

    def test_strict_utf8_bom_overlong_and_surrogate(self):
        m = self.api()
        for payload in (b'\xff', b'\xc0\xaf', b'\xe2\x82', b'\x80', b'\xed\xa0\x80', b'\xf4\x90\x80\x80'):
            self.bad(m, line(b'{"x":"'+payload+b'"}'), ENCODING)
        self.bad(m, b'\xef\xbb\xbf'+line(), ENCODING)

    def test_envelope_order_and_escaped_names(self):
        m = self.api()
        raw = br'{"v\u0061lue":{"b":2,"a":1},"occurrence\u005fid":"'+UID.encode()+b'"}\n'
        row = self.ok(m, raw).copy_row()
        self.assertEqual(tuple(row), ('occurrence_id', 'value'))
        self.assertEqual(tuple(row['value']), ('b', 'a'))

    def test_envelope_exact_keys_and_value_object(self):
        m = self.api()
        for raw in (b'{}\n', b'{"value":{}}\n', b'{"occurrence_id":"'+UID.encode()+b'"}\n',
                    line().replace(b'"value":{}', b'"value":{},"extra":0'),
                    line().replace(b'"value":{}', b'"other":{}')): self.bad(m, raw, FORMAT)
        for value in (b'null', b'[]', b'0', b'"x"', b'true'): self.bad(m, line(value), FORMAT)

    def test_occurrence_metadata_format_not_coerced(self):
        m = self.api()
        for token in (b'null', b'1', b'true', b'[]', b'{}', b'""', b'"'+UID.encode()+b' "',
                      b'"'+UID.encode()+br'\n"', b'"ABCDEF01-2345-6789-abcd-ef0123456789"'):
            self.bad(m, b'{"occurrence_id":'+token+b',"value":{}}\n', FORMAT)

    def test_duplicate_envelope_and_payload_decoded_keys(self):
        m = self.api()
        self.bad(m, line().replace(b'"value":{}', br'"value":{},"v\u0061lue":{}'), FORMAT)
        for value in (b'{"a":1,"a":2}', br'{"a":1,"\u0061":2}',
                      br'{"nested":{"a":1,"\u0061":2}}',
                      r'{"😀":1,"\ud83d\ude00":2}'.encode()): self.bad(m, line(value), FORMAT)

    def test_invalid_json_trailing_truncated_and_nonobject(self):
        m = self.api()
        for raw in (b'[]\n', b'null\n', b'1\n', line()[:-2]+b',}\n', line()[:-2]+b'\n',
                    line()[:-1]+b'{}\n', line()[:-1]+b' garbage\n', line(b'{"x":1,}'),
                    line(b'{"x":[1,]}'), line(b'{"x" 1}'), line(b'{"x":}')): self.bad(m, raw, FORMAT)

    def test_invalid_strings_escapes_controls_and_nonjson_numbers(self):
        m = self.api()
        for value in (br'{"x":"\q"}', br'{"x":"\u12xz"}', b'{"x":"\x00"}',
                      b'{"x":"unterminated}', b'{"x":NaN}', b'{"x":Infinity}',
                      b'{"x":-Infinity}', b'{"x":+1}', b'{"x":01}', b'{"x":.1}',
                      b'{"x":1.}', b'{"x":1e}', b'{"x":--1}', b'{"x":0x10}',
                      b'{"x":truefalse}'): self.bad(m, line(value), FORMAT)

    def test_native_scalars_exact_types_order_and_no_normalization(self):
        m = self.api()
        raw = line('{"z":[null,false,true,0,-3,1.0,-2.5,"汉字","é"],"a":{}}'.encode())
        value = self.ok(m, raw).copy_row()['value']
        self.assertEqual(tuple(value), ('z', 'a'))
        expected = [None, False, True, 0, -3, 1.0, -2.5, '汉字', 'é']
        self.assertEqual(value['z'], expected)
        for actual, original in zip(value['z'], expected): self.assertIs(type(actual), type(original))
        self.assertIs(type(value), dict); self.assertIs(type(value['z']), list)
        self.assertEqual(value['z'][-1], 'e\u0301')

    def test_integer_zero_negative_zero_and_boolean_distinct(self):
        m = self.api()
        value = self.ok(m, line(b'{"v":[0,-0,true,false]}'), max_integer_bits=0).copy_row()['value']['v']
        self.assertEqual(value, [0, 0, True, False])
        self.assertEqual([type(v) for v in value], [int, int, bool, bool])

    def test_float_signed_zero_rounding_and_underflow(self):
        m = self.api()
        value = self.ok(m, line(b'{"v":[-0.0,-0e0,0.0,9007199254740993.0,1e-99999,-1e-99999,5e-324]}'),
                        max_integer_bits=0).copy_row()['value']['v']
        self.assertTrue(all(type(v) is float for v in value))
        self.assertEqual([math.copysign(1.0, v) for v in value[:3]], [-1.0, -1.0, 1.0])
        self.assertEqual(value[3], 9007199254740992.0)
        self.assertEqual(value[4:6], [0.0, -0.0]); self.assertEqual(math.copysign(1.0, value[5]), -1.0)
        self.assertEqual(value[6], float.fromhex('0x0.0000000000001p-1022'))

    def test_float_overflow_and_long_exponents(self):
        m = self.api()
        for token in (b'1e309', b'-1e309', b'9e'+b'9'*5000): self.bad(m, line(b'{"x":'+token+b'}'), FORMAT)
        value = self.ok(m, line(b'{"x":-1e-'+b'9'*5000+b'}')).copy_row()['value']['x']
        self.assertIs(type(value), float); self.assertEqual(value, 0.0)
        self.assertEqual(math.copysign(1.0, value), -1.0)

    def test_unicode_pair_is_one_codepoint_and_lone_surrogate_preserved(self):
        m = self.api()
        value = self.ok(m, line(br'{"x":["\ud83d\ude00","\ud800","\udc00","\ud800a","\ud800\ud800"]}')).copy_row()['value']['x']
        self.assertEqual(value, ['😀', '\ud800', '\udc00', '\ud800a', '\ud800\ud800'])
        self.assertEqual([len(v) for v in value], [1, 1, 1, 2, 2])
        self.assertEqual(self.ok(m, line('{"x":"😀"}'.encode())).copy_row()['value']['x'], value[0])

    def test_payload_key_and_array_order_preserved(self):
        m = self.api()
        value = self.ok(m, line(b'{"b":{"z":0,"a":1},"a":[3,2,1],"unknown":{"tail":null}}')).copy_row()['value']
        self.assertEqual(tuple(value), ('b', 'a', 'unknown')); self.assertEqual(tuple(value['b']), ('z', 'a'))
        self.assertEqual(value['a'], [3, 2, 1]); self.assertEqual(value['unknown'], {'tail': None})

    def test_small_tree_exact_budgets_and_each_exceeded(self):
        m = self.api(); raw = line(b'{"x":[null,3]}')
        limits = dict(max_nodes=5, max_text_codepoints=1, max_depth=2, max_integer_bits=2)
        self.ok(m, raw, **limits)
        for field, value, code in (('max_nodes', 4, NODE), ('max_text_codepoints', 0, TEXT),
                                   ('max_depth', 1, DEPTH), ('max_integer_bits', 1, INTEGER)):
            self.bad(m, raw, code, **dict(limits, **{field: value}))
        self.bad(m, line(), NODE, max_nodes=0)

    def test_depth_key_value_and_depth_before_node(self):
        m = self.api()
        self.bad(m, line(b'{"":null}'), DEPTH, max_depth=0, max_nodes=1)
        self.ok(m, line(b'{"":null}'), max_depth=1, max_nodes=3, max_text_codepoints=0)
        self.bad(m, line(b'{"x":[0]}'), DEPTH, max_depth=1, max_nodes=3)
        self.bad(m, line(b'{"x":[0]}'), NODE, max_depth=2, max_nodes=3)

    def test_nodes_text_accumulate_across_containers(self):
        m = self.api(); raw = line(b'{"a":[null],"b":{"c":"d"}}')
        # root + a + list + null + b + dict + c + d = 8 nodes; a,b,c,d = 4 text.
        self.ok(m, raw, max_nodes=8, max_text_codepoints=4, max_depth=2)
        self.bad(m, raw, NODE, max_nodes=7, max_text_codepoints=4)
        self.bad(m, raw, TEXT, max_nodes=8, max_text_codepoints=3)

    def test_text_decoded_codepoints_not_encoded_bytes(self):
        m = self.api()
        for raw in (line(br'{"x":"\ud83d\ude00"}'), line('{"x":"😀"}'.encode()),
                    line(br'{"x":"\ud800"}'), line(br'{"x":"\u0061"}')):
            self.ok(m, raw, max_text_codepoints=2); self.bad(m, raw, TEXT, max_text_codepoints=1)
        self.ok(m, line(b'{"":""}'), max_text_codepoints=0)

    def test_integer_bit_zero_exact_over_and_negative(self):
        m = self.api()
        for token, expected in ((b'255', 255), (b'-255', -255)):
            value = self.ok(m, line(b'{"x":'+token+b'}'), max_integer_bits=8).copy_row()['value']['x']
            self.assertIs(type(value), int); self.assertEqual(value, expected)
            self.bad(m, line(b'{"x":'+token+b'}'), INTEGER, max_integer_bits=7)
        self.bad(m, line(b'{"x":1}'), INTEGER, max_integer_bits=0)

    def test_valid_long_integer_bypasses_interpreter_decimal_digit_limit(self):
        m = self.api(); token = b'1'+b'0'*5000
        value = self.ok(m, line(b'{"x":'+token+b'}'), max_integer_bits=20000).copy_row()['value']['x']
        self.assertIs(type(value), int); self.assertTrue(value == 10**5000)
        self.bad(m, line(b'{"x":'+token+b'}'), INTEGER, max_integer_bits=8)

    def test_number_scanned_before_integer_budget_and_fraction_is_float(self):
        m = self.api()
        for token in (b'999999999999999999999999999.0', b'999999999999999999999999999e-20'):
            value = self.ok(m, line(b'{"x":'+token+b'}'), max_integer_bits=0).copy_row()['value']['x']
            self.assertIs(type(value), float)
        for token in (b'999999x', b'999999.', b'999999e+', b'999999z'):
            self.bad(m, line(b'{"x":'+token+b'}'), FORMAT, max_integer_bits=0)

    def test_token_budget_stops_before_later_syntax_and_unknown_token_is_format(self):
        m = self.api()
        self.bad(m, line(b'{"x":[0,?]}'), NODE, max_nodes=3)
        self.bad(m, line(b'{"x":[?]}'), FORMAT, max_nodes=3, max_depth=1)
        self.bad(m, line(b'{"x":"ab'), TEXT, max_text_codepoints=2)
        self.bad(m, line(br'{"x":"\q"}'), FORMAT, max_text_codepoints=1)
        self.bad(m, line(b'{"a":0,"a"'), FORMAT)

    def test_occurrence_mismatch_last_after_tail_format_and_budget(self):
        m = self.api()
        self.bad(m, line(occurrence=OTHER), OCCURRENCE)
        self.bad(m, line(b'{"x":1}', occurrence=OTHER), INTEGER, max_integer_bits=0)
        self.bad(m, line(occurrence=OTHER)[:-1]+b' trailing\n', FORMAT)
        self.bad(m, line(b'{"tail":?}', occurrence=OTHER), FORMAT)

    def test_envelope_textual_order_determines_first_discovered_error(self):
        m = self.api()
        self.bad(m, b'{"occurrence_id":1,"value":{"x":1}}\n', FORMAT, max_integer_bits=0)
        self.bad(m, b'{"value":{"x":1},"occurrence_id":1}\n', INTEGER, max_integer_bits=0)

    def test_deep_1500_iterative_decode_freeze_and_copy(self):
        m = self.api(); depth = 1500
        raw = line(b'{"x":'+b'['*depth+b'0'+b']'*depth+b'}')
        result = self.ok(m, raw, max_depth=1501, max_nodes=1503, max_text_codepoints=1, max_integer_bits=0)
        for row in (result.copy_row(), result.copy_row()):
            value = row['value']['x']
            for _ in range(depth):
                self.assertIs(type(value), list); self.assertEqual(len(value), 1); value = value[0]
            self.assertIs(type(value), int); self.assertEqual(value, 0)
        self.bad(m, raw, DEPTH, max_depth=1500)

    def test_wide_container_incremental_node_limit(self):
        m = self.api(); raw = line(b'{"x":['+b','.join([b'0']*2000)+b']}')
        self.ok(m, raw, max_nodes=2003, max_text_codepoints=1, max_depth=2, max_integer_bits=0)
        self.bad(m, raw, NODE, max_nodes=2002)

    def test_frozen_slots_redacted_repr_and_identity_equality_hash(self):
        m = self.api(); raw = line(b'{"secret":"SYN-PRIVATE"}')
        a, b = self.ok(m, raw), self.ok(m, raw)
        self.assertIsNot(a, b); self.assertNotEqual(a, b); self.assertEqual(a, a)
        self.assertEqual(hash(a), hash(a)); self.assertEqual(len({a, b}), 2)
        for field in ('passed', 'error_code', 'unknown'):
            with self.assertRaises((dataclasses.FrozenInstanceError, AttributeError, TypeError)): setattr(a, field, None)
        self.assertIsNone(self.bad(m, line(b'{"secret":?}'), FORMAT).copy_row())

    def test_repeated_copy_independent_native_containers_and_policy_detached(self):
        m = self.api(); raw = line(b'{"x":[{"a":1},{"a":1}],"y":{"b":[]}}'); policy = dict(POLICY)
        result = self.ok(m, raw, policy=policy); first, second = result.copy_row(), result.copy_row()
        self.assertIsNot(first, second); self.assertIsNot(first['value'], second['value'])
        self.assertIsNot(first['value']['x'], second['value']['x'])
        self.assertIsNot(first['value']['x'][0], first['value']['x'][1])
        first['value']['x'][0]['a'] = 'changed'; first['value']['y']['b'].append('SYN-PRIVATE')
        first['occurrence_id'] = OTHER; policy.clear(); third = result.copy_row()
        expected = {'occurrence_id': UID, 'value': {'x': [{'a': 1}, {'a': 1}], 'y': {'b': []}}}
        self.assertEqual(second, expected); self.assertEqual(third, expected)
        self.assertIsNot(second['value']['y']['b'], third['value']['y']['b'])
        self.assertEqual(raw, line(b'{"x":[{"a":1},{"a":1}],"y":{"b":[]}}'))

if __name__ == '__main__': unittest.main()
