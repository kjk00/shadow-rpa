"""REQ-DATA-002: independent shared budgets and interruptible pure parsing."""
from __future__ import annotations

import dataclasses
import importlib
import math
import unittest

MODULE = 'shadow_rpa.execution.synthetic_row'
UID = '00000001-0000-0000-0000-000000000000'
OTHER = '00000002-0000-0000-0000-000000000000'
POLICY = dict(max_bytes=100000, max_nodes=30000, max_text_codepoints=30000,
              max_depth=3000, max_integer_bits=20000)
INPUT = 'INVALID_SYNTHETIC_ROW_INPUT'
FORMAT = 'INVALID_SYNTHETIC_ROW_FORMAT'
ENCODING = 'INVALID_SYNTHETIC_ROW_ENCODING'
BYTE = 'SYNTHETIC_ROW_BYTE_BUDGET_EXCEEDED'
NODE = 'SYNTHETIC_ROW_NODE_BUDGET_EXCEEDED'
TEXT = 'SYNTHETIC_ROW_TEXT_BUDGET_EXCEEDED'
DEPTH = 'SYNTHETIC_ROW_DEPTH_EXCEEDED'
INTEGER = 'SYNTHETIC_ROW_INTEGER_BUDGET_EXCEEDED'
MISMATCH = 'SYNTHETIC_ROW_OCCURRENCE_MISMATCH'
STOPPED = 'SYNTHETIC_ROW_CHECKPOINT_STOPPED'
CLOSED = 'SYNTHETIC_ROW_CONTEXT_CLOSED'


def line(value=b'{}', occurrence=UID):
    return b'{"occurrence_id":"' + occurrence.encode('ascii') + b'","value":' + value + b'}\n'


class IntChild(int): pass
class DictChild(dict): pass
class BytesChild(bytes): pass
class StrChild(str): pass


class Trap:
    def __init__(self): self.armed, self.calls = False, []
    def hit(self, name):
        if self.armed:
            self.calls.append(name)
            raise AssertionError('unexpected hook ' + name)
        return 17
    def __hash__(self): return self.hit('hash')
    def __eq__(self, other): return self.hit('eq')
    def __len__(self): return self.hit('len')
    def __iter__(self): self.hit('iter'); return iter(())
    def __repr__(self): self.hit('repr'); return 'SYN-PRIVATE'
    def __str__(self): self.hit('str'); return 'SYN-PRIVATE'
    def __bool__(self): return self.hit('bool')
    def __int__(self): return self.hit('int')


class SharedSyntheticRowTests(unittest.TestCase):
    def api(self):
        module = importlib.import_module(MODULE)
        for name in ('_RowLedger', '_RowCheckpoint', '_decode_synthetic_row_shared'):
            self.assertTrue(callable(getattr(module, name, None)),
                            'REQ-DATA-002 missing ADR41 private API: ' + name)
        return module

    def contexts(self, module, stop=None, **limits):
        return (module._RowLedger(policy=dict(POLICY, **limits)),
                module._RowCheckpoint(stop_before_step=stop))

    def call(self, module, ledger, checkpoint, raw=None, expected=UID):
        return module._decode_synthetic_row_shared(
            line() if raw is None else raw, expected_occurrence_id=expected,
            ledger=ledger, checkpoint=checkpoint)

    def decision(self, module, value, code=None):
        self.assertIs(type(value), module.SyntheticRowDecision)
        self.assertIs(type(value.passed), bool)
        self.assertEqual((value.passed, value.error_code), (code is None, code))
        if code is not None: self.assertIsNone(value.copy_row())
        for secret in ('SYN-PRIVATE', UID, OTHER, 'occurrence_id', 'secret'):
            self.assertNotIn(secret, repr(value)); self.assertNotIn(secret, str(value))
        return value

    def baseline(self, module, raw, **limits):
        ledger, checkpoint = self.contexts(module, **limits)
        result = self.decision(module, self.call(module, ledger, checkpoint, raw))
        trace = checkpoint.copy_trace()
        self.assertEqual(checkpoint.steps_completed, len(trace))
        return ledger, checkpoint, result, trace

    def stages(self, trace, stage):
        return [item for item in trace if item[0] == stage]

    def interrupt_at(self, module, raw, baseline, stage, ordinal, **limits):
        points = [step for name, n, step in baseline if name == stage and n == ordinal]
        self.assertEqual(len(points), 1, 'fixed stage/ordinal must exist exactly once')
        cutoff = points[0]
        ledger, checkpoint = self.contexts(module, stop=cutoff, **limits)
        self.decision(module, self.call(module, ledger, checkpoint, raw), STOPPED)
        self.assertTrue(ledger.failed); self.assertTrue(checkpoint.stopped)
        self.assertEqual(checkpoint.steps_completed, cutoff)
        self.assertEqual(checkpoint.copy_trace(), baseline[:cutoff])
        return ledger, checkpoint

    def test_required_private_signatures(self):
        m = self.api()
        for constructor in (m._RowLedger, m._RowCheckpoint):
            with self.assertRaises(TypeError): constructor()
            with self.assertRaises(TypeError): constructor(None)
        ledger, checkpoint = self.contexts(m)
        with self.assertRaises(TypeError): m._decode_synthetic_row_shared(line())
        with self.assertRaises(TypeError):
            m._decode_synthetic_row_shared(line(), UID, ledger, checkpoint)
        with self.assertRaises(TypeError):
            m._decode_synthetic_row_shared(line(), expected_occurrence_id=UID,
                ledger=ledger, checkpoint=checkpoint, clock=None)

    def test_ledger_constructor_strict_policy_and_fixed_error(self):
        m = self.api()
        variants = [None, (), DictChild(POLICY), dict(POLICY, unknown=0)]
        for key in POLICY:
            missing = dict(POLICY); del missing[key]; variants.append(missing)
            for value in (True, -1, 1.0, IntChild(1), '1'):
                variants.append(dict(POLICY, **{key: value}))
        wrong_key = dict(POLICY)
        wrong_key[StrChild('max_nodes')] = wrong_key.pop('max_nodes')
        variants.append(wrong_key)
        for index, policy in enumerate(variants):
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, '^INVALID_SYNTHETIC_ROW_CONTEXT$'):
                m._RowLedger(policy=policy)

    def test_checkpoint_constructor_strict_cutoff(self):
        m = self.api()
        for cutoff in (True, False, -1, 1.0, '1', IntChild(1), ()):
            with self.subTest(kind=type(cutoff).__name__), self.assertRaisesRegex(ValueError, '^INVALID_SYNTHETIC_ROW_CONTEXT$'):
                m._RowCheckpoint(stop_before_step=cutoff)
        for cutoff in (None, 0, 1, 100):
            checkpoint = m._RowCheckpoint(stop_before_step=cutoff)
            self.assertEqual((checkpoint.steps_completed, checkpoint.stopped, checkpoint.copy_trace()), (0, False, ()))

    def test_unknown_context_inputs_do_not_run_hooks(self):
        m = self.api()
        for where in ('policy', 'policy_value', 'policy_key', 'cutoff'):
            trap = Trap(); policy = dict(POLICY)
            if where == 'policy_key':
                del policy['max_nodes']; policy[trap] = 1
            elif where == 'policy_value': policy['max_nodes'] = trap
            trap.armed = True
            with self.assertRaisesRegex(ValueError, '^INVALID_SYNTHETIC_ROW_CONTEXT$'):
                if where == 'cutoff': m._RowCheckpoint(stop_before_step=trap)
                else: m._RowLedger(policy=trap if where == 'policy' else policy)
            self.assertEqual(trap.calls, [])

    def test_parameter_rejection_preserves_context_and_never_runs_hooks(self):
        m = self.api()
        for where in ('ledger', 'checkpoint', 'raw', 'expected'):
            ledger, checkpoint = self.contexts(m); trap = Trap(); trap.armed = True
            args = dict(raw=line(), expected_occurrence_id=UID, ledger=ledger, checkpoint=checkpoint)
            args[{'expected': 'expected_occurrence_id'}.get(where, where)] = trap
            self.decision(m, m._decode_synthetic_row_shared(**args), INPUT)
            self.assertEqual(trap.calls, [])
            self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used, ledger.failed), (0, 0, False))
            self.assertEqual((checkpoint.steps_completed, checkpoint.stopped, checkpoint.copy_trace()), (0, False, ()))
        for raw in (bytearray(line()), BytesChild(line())):
            ledger, checkpoint = self.contexts(m)
            self.decision(m, self.call(m, ledger, checkpoint, raw), INPUT)
            self.assertFalse(ledger.failed); self.assertEqual(checkpoint.copy_trace(), ())

    def test_context_subclasses_are_not_accepted(self):
        m = self.api()
        class LedgerChild(m._RowLedger): pass
        class CheckpointChild(m._RowCheckpoint): pass
        for ledger, checkpoint in ((LedgerChild(policy=dict(POLICY)), m._RowCheckpoint(stop_before_step=None)),
                                   (m._RowLedger(policy=dict(POLICY)), CheckpointChild(stop_before_step=None))):
            self.decision(m, self.call(m, ledger, checkpoint), INPUT)
            self.assertFalse(ledger.failed); self.assertEqual(checkpoint.copy_trace(), ())

    def test_readonly_slots_redaction_and_identity_contexts(self):
        m = self.api(); ledger, checkpoint = self.contexts(m)
        second, other_checkpoint = self.contexts(m)
        for obj, fields in ((ledger, ('nodes_used', 'text_codepoints_used', 'failed')),
                            (checkpoint, ('steps_completed', 'stopped'))):
            self.assertFalse(hasattr(obj, '__dict__'))
            for field in fields:
                with self.assertRaises((AttributeError, TypeError, dataclasses.FrozenInstanceError)):
                    setattr(obj, field, 9)
            for secret in ('max_nodes', 'max_bytes', UID, 'SYN-PRIVATE'):
                self.assertNotIn(secret, repr(obj)); self.assertNotIn(secret, str(obj))
        self.assertNotEqual(ledger, second); self.assertNotEqual(checkpoint, other_checkpoint)
        self.assertEqual(len({ledger, second, checkpoint, other_checkpoint}), 4)

    def test_policy_snapshot_detached_from_mutation(self):
        m = self.api(); policy = dict(POLICY, max_nodes=1, max_text_codepoints=0)
        ledger = m._RowLedger(policy=policy); checkpoint = m._RowCheckpoint(stop_before_step=None)
        policy.clear()
        self.decision(m, self.call(m, ledger, checkpoint))
        self.decision(m, self.call(m, ledger, checkpoint), NODE)
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used), (1, 0))

    def test_two_rows_nodes_and_text_exact_limits(self):
        m = self.api(); raw = line(b'{"x":[null,3]}')
        ledger, checkpoint = self.contexts(m, max_nodes=10, max_text_codepoints=2)
        self.decision(m, self.call(m, ledger, checkpoint, raw))
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used), (5, 1))
        self.decision(m, self.call(m, ledger, checkpoint, line(b'{"x":[null,3]}', OTHER), OTHER))
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used, ledger.failed), (10, 2, False))

    def test_second_row_node_over_one_poison_no_rollback(self):
        m = self.api(); ledger, checkpoint = self.contexts(m, max_nodes=9, max_text_codepoints=2)
        raw = line(b'{"x":[null,3]}')
        self.decision(m, self.call(m, ledger, checkpoint, raw))
        self.decision(m, self.call(m, ledger, checkpoint, raw), NODE)
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used, ledger.failed), (9, 2, True))

    def test_second_row_text_over_one_poison_no_rollback(self):
        m = self.api(); ledger, checkpoint = self.contexts(m, max_nodes=10, max_text_codepoints=1)
        raw = line(b'{"x":[null,3]}')
        first = self.decision(m, self.call(m, ledger, checkpoint, raw))
        self.decision(m, self.call(m, ledger, checkpoint, raw), TEXT)
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used, ledger.failed), (7, 1, True))
        self.assertEqual(first.copy_row()['value'], {'x': [None, 3]})

    def test_depth_each_root_and_bits_each_integer(self):
        m = self.api(); ledger, checkpoint = self.contexts(m, max_depth=2, max_integer_bits=2)
        for _ in range(3): self.decision(m, self.call(m, ledger, checkpoint, line(b'{"x":[3,-3,3]}')))
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used), (18, 3))
        for field, code in (('max_depth', DEPTH), ('max_integer_bits', INTEGER)):
            low, cp = self.contexts(m, **{field: 1})
            self.decision(m, self.call(m, low, cp, line(b'{"x":[3]}')), code)

    def test_metadata_exempt_and_bytes_are_per_row(self):
        m = self.api(); raw = line(); ledger, checkpoint = self.contexts(
            m, max_bytes=len(raw), max_nodes=2, max_text_codepoints=0, max_depth=0, max_integer_bits=0)
        for _ in range(2): self.decision(m, self.call(m, ledger, checkpoint, raw))
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used), (2, 0))
        low, cp = self.contexts(m, max_bytes=len(raw)-1)
        self.decision(m, self.call(m, low, cp, raw), BYTE)
        self.assertEqual((low.nodes_used, low.text_codepoints_used, low.failed), (0, 0, True))

    def test_failure_closes_ledger_before_any_checkpoint_access(self):
        m = self.api(); ledger, checkpoint = self.contexts(m, max_nodes=0)
        self.decision(m, self.call(m, ledger, checkpoint), NODE)
        old = checkpoint.copy_trace()
        fresh = m._RowCheckpoint(stop_before_step=0)
        self.decision(m, self.call(m, ledger, fresh, b'not JSON'), CLOSED)
        self.assertEqual((fresh.steps_completed, fresh.stopped, fresh.copy_trace()), (0, False, ()))
        self.decision(m, self.call(m, ledger, checkpoint), CLOSED)
        self.assertEqual(checkpoint.copy_trace(), old)

    def test_format_encoding_and_mismatch_poison_and_prior_success_survives(self):
        m = self.api()
        for bad, expected, code in ((b'{}', UID, FORMAT), (b'\xff\n', UID, ENCODING), (line(), OTHER, MISMATCH)):
            ledger, checkpoint = self.contexts(m)
            first = self.decision(m, self.call(m, ledger, checkpoint))
            self.decision(m, self.call(m, ledger, checkpoint, bad, expected), code)
            self.assertTrue(ledger.failed)
            self.assertEqual(first.copy_row(), {'occurrence_id': UID, 'value': {}})

    def test_zero_and_one_cutoff_do_not_consume_rejected_step(self):
        m = self.api()
        for stop, expected_trace in ((0, ()), (1, (('entry', 0, 0),))):
            ledger, checkpoint = self.contexts(m, stop=stop)
            self.decision(m, self.call(m, ledger, checkpoint), STOPPED)
            self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used, ledger.failed), (0, 0, True))
            self.assertEqual((checkpoint.steps_completed, checkpoint.stopped), (stop, True))
            self.assertEqual(checkpoint.copy_trace(), expected_trace)

    def test_stopped_checkpoint_cannot_be_reused_and_closed_has_priority(self):
        m = self.api(); ledger, checkpoint = self.contexts(m, stop=0)
        self.decision(m, self.call(m, ledger, checkpoint), STOPPED)
        self.decision(m, self.call(m, ledger, checkpoint), CLOSED)
        fresh, unused = self.contexts(m)
        self.decision(m, self.call(m, fresh, checkpoint), STOPPED)
        self.assertTrue(fresh.failed); self.assertEqual(checkpoint.copy_trace(), ())
        self.assertEqual(unused.copy_trace(), ())

    def test_trace_native_immutable_ordinals_and_cross_row_continuity(self):
        m = self.api(); ledger, checkpoint = self.contexts(m)
        self.decision(m, self.call(m, ledger, checkpoint))
        first = checkpoint.copy_trace()
        self.assertIs(type(first), tuple)
        self.decision(m, self.call(m, ledger, checkpoint))
        trace = checkpoint.copy_trace(); seen = {}
        for index, item in enumerate(trace):
            self.assertIs(type(item), tuple); self.assertEqual(len(item), 3)
            stage, ordinal, step = item
            self.assertIs(type(stage), str); self.assertIs(type(ordinal), int); self.assertIs(type(step), int)
            self.assertEqual((ordinal, step), (seen.get(stage, 0), index)); seen[stage] = ordinal+1
        self.assertEqual(trace[:len(first)], first)
        self.assertEqual([x[1] for x in self.stages(trace, 'entry')], [0, 1])
        self.assertEqual(checkpoint.steps_completed, len(trace))
        for secret in (UID, 'occurrence_id', 'max_bytes', 'SYN-PRIVATE'): self.assertNotIn(secret, repr(trace))

    def test_complete_exact_cutoff_and_before_result(self):
        m = self.api(); raw = line()
        _, _, _, trace = self.baseline(m, raw)
        self.assertEqual(trace[-1][0], 'before_result')
        ledger, checkpoint = self.contexts(m, stop=len(trace))
        self.decision(m, self.call(m, ledger, checkpoint, raw))
        self.assertFalse(checkpoint.stopped)
        self.interrupt_at(m, raw, trace, 'before_result', 0)

    def test_framing_checks_each_byte_and_interrupts_before_bad_tail(self):
        m = self.api(); raw = line(b'{"x":1}')
        _, _, _, trace = self.baseline(m, raw)
        self.assertEqual(len(self.stages(trace, 'framing_byte')), len(raw))
        ledger, checkpoint = self.interrupt_at(m, raw, trace, 'framing_byte', len(raw)-1)
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used), (0, 0))
        self.assertEqual(self.stages(checkpoint.copy_trace(), 'utf8_before'), [])

    def test_utf8_atomic_before_and_after_boundaries(self):
        m = self.api(); raw = line('{"x":"汉"}'.encode())
        _, _, _, trace = self.baseline(m, raw)
        for stage in ('utf8_before', 'utf8_after'):
            self.assertEqual(len(self.stages(trace, stage)), 1)
            ledger, _ = self.interrupt_at(m, raw, trace, stage, 0)
            self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used), (0, 0))
        ledger, checkpoint = self.contexts(m)
        self.decision(m, self.call(m, ledger, checkpoint, b'\xff\n'), ENCODING)
        self.assertEqual(len(self.stages(checkpoint.copy_trace(), 'utf8_before')), 1)
        self.assertEqual(self.stages(checkpoint.copy_trace(), 'utf8_after'), [])

    def test_long_whitespace_interrupts_inside_syntax_scan(self):
        m = self.api(); raw = b' '*10000 + line()
        _, _, _, trace = self.baseline(m, raw)
        self.assertGreaterEqual(len(self.stages(trace, 'syntax_char')), 10000)
        ledger, checkpoint = self.interrupt_at(m, raw, trace, 'syntax_char', 5000)
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used), (0, 0))
        self.assertEqual(self.stages(checkpoint.copy_trace(), 'string_scan'), [])

    def test_long_string_exact_scan_and_codepoint_counts_and_mid_interrupt(self):
        m = self.api(); raw = line(b'{"x":"'+b'a'*10000+b'"}')
        ledger, _, _, trace = self.baseline(m, raw)
        # occurrence_id + UUID + value = 13+36+5 metadata codepoints.
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used), (3, 10001))
        for stage in ('string_scan', 'string_codepoint'):
            self.assertEqual(len(self.stages(trace, stage)), 10055)
            partial, _ = self.interrupt_at(m, raw, trace, stage, 5055)
            self.assertLessEqual(partial.text_codepoints_used, 5001)
            self.assertLess(partial.text_codepoints_used, 10001)

    def test_unicode_escape_digits_and_surrogate_codepoint_step(self):
        m = self.api(); raw = line(br'{"x":"\ud83d\ude00"}')
        ledger, _, result, trace = self.baseline(m, raw)
        self.assertEqual(result.copy_row()['value'], {'x': '😀'})
        self.assertEqual((ledger.nodes_used, ledger.text_codepoints_used), (3, 2))
        self.assertEqual(len(self.stages(trace, 'escape_digit')), 8)
        self.assertEqual(len(self.stages(trace, 'string_codepoint')), 56)
        for ordinal in (0, 3, 4, 7): self.interrupt_at(m, raw, trace, 'escape_digit', ordinal)

    def test_plain_integer_number_scan_and_digit_counts(self):
        m = self.api(); raw = line(b'{"x":123}')
        _, _, result, trace = self.baseline(m, raw)
        self.assertEqual(result.copy_row()['value'], {'x': 123})
        self.assertEqual(len(self.stages(trace, 'number_scan')), 4)
        self.assertEqual(len(self.stages(trace, 'integer_digit')), 3)
        self.interrupt_at(m, raw, trace, 'number_scan', 2)
        self.interrupt_at(m, raw, trace, 'integer_digit', 2)

    def test_long_integer_scan_and_construction_interruptible(self):
        m = self.api(); token = b'1'+b'0'*5000; raw = line(b'{"x":'+token+b'}')
        _, _, result, trace = self.baseline(m, raw)
        self.assertTrue(result.copy_row()['value']['x'] == 10**5000)
        self.assertEqual(len(self.stages(trace, 'number_scan')), 5002)
        self.assertEqual(len(self.stages(trace, 'integer_digit')), 5001)
        self.interrupt_at(m, raw, trace, 'number_scan', 2500)
        self.interrupt_at(m, raw, trace, 'integer_digit', 2500)

    def test_complete_float_lexeme_before_integer_bits(self):
        m = self.api()
        for token, expected in ((b'123.0', 123.0), (b'1'+b'0'*1000+b'e-1000', 1.0)):
            ledger, _, result, trace = self.baseline(m, line(b'{"x":'+token+b'}'), max_integer_bits=0)
            value = result.copy_row()['value']['x']
            self.assertIs(type(value), float); self.assertEqual(value, expected)
            self.assertEqual(self.stages(trace, 'integer_digit'), [])
            self.assertFalse(ledger.failed)

    def test_malformed_number_and_nonfinite_precede_integer_budget(self):
        m = self.api()
        for token in (b'9'*1000+b'x', b'9'*1000+b'.', b'9'*1000+b'e+', b'1'+b'0'*1000+b'.0'):
            ledger, checkpoint = self.contexts(m, max_integer_bits=0)
            self.decision(m, self.call(m, ledger, checkpoint, line(b'{"x":'+token+b'}')), FORMAT)
            self.assertEqual(self.stages(checkpoint.copy_trace(), 'integer_digit'), [])
        ledger, checkpoint = self.contexts(m, max_integer_bits=0)
        self.decision(m, self.call(m, ledger, checkpoint, line(b'{"x":123}')), INTEGER)

    def test_float_conversion_before_after_and_nonfinite_no_after(self):
        m = self.api(); raw = line(b'{"x":-0.0}')
        _, _, result, trace = self.baseline(m, raw)
        self.assertEqual(math.copysign(1.0, result.copy_row()['value']['x']), -1.0)
        for stage in ('float_before', 'float_after'):
            self.assertEqual(len(self.stages(trace, stage)), 1)
            self.interrupt_at(m, raw, trace, stage, 0)
        ledger, checkpoint = self.contexts(m)
        self.decision(m, self.call(m, ledger, checkpoint, line(b'{"x":1e999}')), FORMAT)
        self.assertEqual(len(self.stages(checkpoint.copy_trace(), 'float_before')), 1)
        self.assertEqual(self.stages(checkpoint.copy_trace(), 'float_after'), [])

    def test_freeze_each_payload_node_and_container_atomic_boundaries(self):
        m = self.api(); raw = line(b'{"x":[null,3]}')
        _, _, _, trace = self.baseline(m, raw)
        self.assertEqual(len(self.stages(trace, 'freeze_node')), 5)
        for stage in ('freeze_before', 'freeze_after'):
            self.assertEqual(len(self.stages(trace, stage)), 2)
            self.interrupt_at(m, raw, trace, stage, 0)
        for ordinal in (0, 2, 4): self.interrupt_at(m, raw, trace, 'freeze_node', ordinal)

    def test_wide_freeze_not_only_one_container_close_step(self):
        m = self.api(); raw = line(b'{"x":['+b','.join([b'null']*1000)+b']}')
        ledger, _, _, trace = self.baseline(m, raw)
        self.assertEqual(ledger.nodes_used, 1003)
        self.assertEqual(len(self.stages(trace, 'freeze_node')), 1003)
        partial, checkpoint = self.interrupt_at(m, raw, trace, 'freeze_node', 500)
        self.assertLessEqual(partial.nodes_used, 1003)
        self.assertEqual(len(self.stages(checkpoint.copy_trace(), 'freeze_node')), 500)

    def test_deep_iterative_parse_freeze_and_copy(self):
        m = self.api(); depth = 1500
        raw = line(b'{"x":'+b'['*depth+b'0'+b']'*depth+b'}')
        ledger, _, result, trace = self.baseline(m, raw, max_depth=1501, max_nodes=1503, max_integer_bits=0)
        self.assertEqual(ledger.nodes_used, 1503)
        self.assertEqual(len(self.stages(trace, 'freeze_node')), 1503)
        value = result.copy_row()['value']['x']
        for _ in range(depth):
            self.assertIs(type(value), list); self.assertEqual(len(value), 1); value = value[0]
        self.assertEqual(value, 0)
        self.interrupt_at(m, raw, trace, 'freeze_node', 750, max_depth=1501, max_nodes=1503, max_integer_bits=0)

    def test_stop_precedes_same_step_budget_but_mismatch_precedes_before_result(self):
        m = self.api(); raw = line(b'{"x":"abc"}')
        _, _, _, trace = self.baseline(m, raw)
        cutoff = [step for stage, ordinal, step in trace if stage == 'string_codepoint' and ordinal == 55][0]
        ledger, checkpoint = self.contexts(m, stop=cutoff, max_text_codepoints=1)
        self.decision(m, self.call(m, ledger, checkpoint, raw), STOPPED)
        self.assertEqual(ledger.text_codepoints_used, 1)
        before_result = [step for stage, ordinal, step in trace if stage == 'before_result'][0]
        ledger, checkpoint = self.contexts(m, stop=before_result)
        self.decision(m, self.call(m, ledger, checkpoint, raw, OTHER), MISMATCH)
        self.assertFalse(checkpoint.stopped)

    def test_independent_ledgers_and_public_wrapper_do_not_share_budget(self):
        m = self.api(); raw = line(b'{"x":1}')
        ledger, checkpoint = self.contexts(m, max_nodes=3, max_text_codepoints=1)
        self.decision(m, self.call(m, ledger, checkpoint, raw))
        self.decision(m, self.call(m, ledger, checkpoint, raw), NODE)
        other, other_checkpoint = self.contexts(m, max_nodes=3, max_text_codepoints=1)
        self.decision(m, self.call(m, other, other_checkpoint, raw))
        for _ in range(2): self.decision(m, m.decode_synthetic_row(raw, expected_occurrence_id=UID,
                policy=dict(POLICY, max_nodes=3, max_text_codepoints=1)))

    def test_success_copy_is_independent_and_does_not_consume_checkpoint(self):
        m = self.api(); raw = line(b'{"secret":[{"x":-0.0}],"z":[]}')
        _, checkpoint, result, trace = self.baseline(m, raw)
        first, second = result.copy_row(), result.copy_row()
        first['value']['secret'][0]['x'] = 'SYN-PRIVATE'; first['value']['z'].append(9)
        self.assertEqual(second['value']['z'], [])
        self.assertIs(type(second['value']['secret'][0]['x']), float)
        self.assertEqual(math.copysign(1.0, second['value']['secret'][0]['x']), -1.0)
        self.assertEqual(checkpoint.copy_trace(), trace)
        self.assertFalse(hasattr(result, '__dict__'))
        with self.assertRaises((dataclasses.FrozenInstanceError, AttributeError, TypeError)):
            result.passed = False


if __name__ == '__main__':
    unittest.main()
