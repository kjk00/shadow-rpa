"""REQ-DATA-002 / T-DATA-002-01: ADR-0029 occurrence-coverage sub-gate.

The caller has independently established all identity, origin, trust and membership facts.
These tests grant no authentication, provenance, verification, lifecycle or UAT acceptance.
"""
from __future__ import annotations

import copy
import dataclasses
import importlib
import importlib.util
import json
from pathlib import Path
from types import MappingProxyType
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / 'docs/test-fixtures/s3-persist-member-coverage-v1.json').read_text(encoding='utf-8'))
MODULE = 'shadow_rpa.execution.persist_coverage'
MISSING = 'REQ-DATA-002 missing ADR-0029 persist-member coverage API'
DECISION_FIELDS = ('eligible', 'coverage', 'error_code')
COVERAGE_FIELDS = ('step_id', 'receipt_ids', 'input_count', 'accepted_count')
M1 = '00000000-0000-0000-0000-000000000001'
M2 = '00000000-0000-0000-0000-000000000002'
M3 = '00000000-0000-0000-0000-000000000003'
R1 = '33333333-3333-3333-3333-333333333333'
R2 = '44444444-4444-4444-4444-444444444444'
O1 = '11111111-1111-1111-1111-111111111111'
O2 = '22222222-2222-2222-2222-222222222222'
REG = 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'

class StringChild(str): pass
class IntChild(int): pass
class DictChild(dict): pass
class ListChild(list): pass
class TupleChild(tuple): pass

class HostileKey:
    armed = False

    def __hash__(self):
        if self.armed:
            raise AssertionError('unvalidated key was hashed')
        return 12345

    def __eq__(self, other):
        raise AssertionError('unvalidated key was compared')

class HostileMember:
    def __hash__(self):
        raise AssertionError('unvalidated member was hashed')

    def __eq__(self, other):
        raise AssertionError('unvalidated member was compared')

def persist(step='persist_a', origin=O1, members=None, registration=REG, revision=1, epoch=1):
    return {'step_id': step, 'origin_id': origin, 'registration_id': registration,
            'registration_revision': revision, 'trust_epoch': epoch,
            'member_ids': [M1, M2] if members is None else members}

def receipt(rid=R1, step='persist_a', origin=O1, members=None, registration=REG,
            revision=1, epoch=1, accepted=2, inserted=1, updated=0, unchanged=1):
    return {'receipt_id': rid, 'step_id': step, 'origin_id': origin,
            'registration_id': registration, 'registration_revision': revision,
            'trust_epoch': epoch, 'member_ids': [M1, M2] if members is None else members,
            'accepted_count': accepted, 'inserted_count': inserted,
            'updated_count': updated, 'unchanged_count': unchanged}

def output(step='persist_a', receipt_ids=None, accepted=2):
    return {'step_id': step, 'receipt_ids': [R1] if receipt_ids is None else receipt_ids,
            'accepted_count': accepted}

def two_persist_case():
    case = next(c for c in FIXTURE['cases'] if c['case_id'] == 'valid_two_persist_same_registration')
    return copy.deepcopy(case['persists']), copy.deepcopy(case['receipts']), copy.deepcopy(case['outputs']), case['member_budget']

class PersistMemberCoverageTests(unittest.TestCase):
    def api(self):
        try: spec = importlib.util.find_spec(MODULE)
        except ModuleNotFoundError: spec = None
        self.assertIsNotNone(spec, MISSING)
        module = importlib.import_module(MODULE)
        self.assertTrue(callable(getattr(module, 'assess_persist_coverage', None)), MISSING)
        for name in ('PersistCoverageDecision', 'PersistCoverage'):
            self.assertIsInstance(getattr(module, name, None), type, MISSING)
        return module

    def call(self, module, persists, receipts, outputs, budget):
        return module.assess_persist_coverage(persists, receipts, outputs, member_budget=budget)

    def assert_success(self, module, result, expected):
        self.assertIs(type(result), module.PersistCoverageDecision)
        self.assertEqual(tuple(f.name for f in dataclasses.fields(result)), DECISION_FIELDS)
        self.assertIs(type(result.eligible), bool)
        self.assertTrue(result.eligible)
        self.assertIsNone(result.error_code)
        self.assertIs(type(result.coverage), tuple)
        actual = []
        for row in result.coverage:
            self.assertIs(type(row), module.PersistCoverage)
            self.assertEqual(tuple(f.name for f in dataclasses.fields(row)), COVERAGE_FIELDS)
            self.assertIs(type(row.receipt_ids), tuple)
            self.assertIs(type(row.step_id), str)
            self.assertIs(type(row.input_count), int)
            self.assertIs(type(row.accepted_count), int)
            actual.append({name: getattr(row, name) for name in COVERAGE_FIELDS})
        self.assertEqual(actual, expected)

    def assert_reject(self, module, persists, receipts, outputs, budget, code):
        result = self.call(module, persists, receipts, outputs, budget)
        self.assertIs(type(result), module.PersistCoverageDecision)
        self.assertEqual(tuple(f.name for f in dataclasses.fields(result)), DECISION_FIELDS)
        self.assertIs(type(result.eligible), bool)
        self.assertFalse(result.eligible)
        self.assertEqual(result.coverage, ())
        self.assertEqual(result.error_code, code)
        self.assertNotIn('SYN-PRIVATE', repr(result))
        self.assertNotIn(M1, repr(result))

    def test_public_package_exports_are_identical(self):
        module = self.api(); package = importlib.import_module('shadow_rpa.execution')
        for name in ('assess_persist_coverage', 'PersistCoverageDecision', 'PersistCoverage'):
            self.assertIs(getattr(package, name, None), getattr(module, name))
            self.assertIn(name, package.__all__)

    def test_api_presence_is_checked_separately(self):
        module = self.api()
        self.assertTrue(callable(module.assess_persist_coverage))
        self.assertIsInstance(module.PersistCoverageDecision, type)
        self.assertIsInstance(module.PersistCoverage, type)

    def fixture_case(self, case):
        if case['case_id'] == 'true_zero':
            return ([persist(members=[])], [], [output(receipt_ids=[], accepted=0)], case['member_budget'])
        if case['case_id'] == 'no_persist':
            return ([], [], [], case['member_budget'])
        p, rs, outs, budget = two_persist_case()
        case_id = case['case_id']
        if case_id == 'duplicate_occurrence_equal_count_rejected':
            rs[0]['member_ids'] = [M1, M1]
        elif case_id == 'omitted_occurrence_equal_count_rejected':
            rs[0]['member_ids'] = [M1, M3]
        elif case_id == 'missing_occurrence_rejected':
            rs[0]['member_ids'] = [M1]
        elif case_id == 'origin_binding_mismatch_rejected':
            rs[0]['origin_id'] = O2
        elif case_id == 'registration_members_mismatch_rejected':
            p[1]['member_ids'] = [M1, M3]
        elif case_id == 'receipt_count_decomposition_rejected':
            rs[0]['inserted_count'] = 0
        elif case_id == 'output_mismatch_rejected':
            outs[0]['receipt_ids'] = []
        elif case_id == 'pseudo_zero_nonempty_input':
            p = [persist(members=[M1])]; rs = []; outs = [output(receipt_ids=[], accepted=0)]
        elif case_id == 'member_budget_priority':
            pass
        elif case_id != 'valid_two_persist_same_registration':
            raise AssertionError('unmapped fixture case: ' + case_id)
        return p, rs, outs, case.get('member_budget', budget)

    def test_fixture_mutations_and_oracles_drive_real_api_calls(self):
        module = self.api()
        for case in FIXTURE['cases']:
            with self.subTest(case=case['case_id']):
                p, rs, outs, budget = self.fixture_case(case)
                if 'expected_error' in case:
                    self.assert_reject(module, p, rs, outs, budget, case['expected_error'])
                else:
                    expected = [dict(row, receipt_ids=tuple(row['receipt_ids']))
                                for row in case['expected']['coverage']]
                    self.assert_success(module, self.call(module, p, rs, outs, budget), expected)

    def test_fixture_two_persists_same_registration_each_cover_full_occurrences(self):
        module = self.api(); p, rs, outs, budget = two_persist_case()
        before = copy.deepcopy((p, rs, outs))
        expected = [dict(step_id='persist_a', receipt_ids=(R1,), input_count=2, accepted_count=2),
                    dict(step_id='persist_b', receipt_ids=(R2,), input_count=2, accepted_count=2)]
        self.assert_success(module, self.call(module, p, rs, outs, budget), expected)
        self.assertEqual((p, rs, outs), before)
        self.assertEqual(p[0]['registration_id'], p[1]['registration_id'])
        self.assertEqual(p[0]['member_ids'], p[1]['member_ids'])
        self.assertEqual(sum(row['input_count'] for row in expected), 4)

    def test_member_occurrences_not_content_hashes_define_coverage(self):
        module = self.api()
        # M1 and M2 stand for equal-content rows with distinct occurrence identities.
        result = self.call(module, [persist(members=[M1, M2])],
                           [receipt(members=[M2, M1], accepted=2, inserted=0, updated=0, unchanged=2)],
                           [output(receipt_ids=[R1], accepted=2)], 4)
        self.assert_success(module, result, [dict(step_id='persist_a', receipt_ids=(R1,), input_count=2, accepted_count=2)])

    def test_array_order_is_irrelevant_result_keeps_persist_and_receipt_order(self):
        module = self.api(); p, rs, outs, budget = two_persist_case()
        p.reverse(); rs.reverse(); outs.reverse()
        result = self.call(module, p, rs, outs, budget)
        self.assert_success(module, result, [dict(step_id='persist_b', receipt_ids=(R2,), input_count=2, accepted_count=2),
                                             dict(step_id='persist_a', receipt_ids=(R1,), input_count=2, accepted_count=2)])

    def test_multiple_receipts_sum_counts_and_output_receipt_order_ignored(self):
        module = self.api(); r3 = '55555555-5555-5555-5555-555555555555'; r4 = '66666666-6666-6666-6666-666666666666'
        rs = [receipt(rid=r3, members=[M1], accepted=1, inserted=1, updated=0, unchanged=0),
              receipt(rid=r4, members=[M2], accepted=1, inserted=0, updated=0, unchanged=1)]
        result = self.call(module, [persist()], rs, [output(receipt_ids=[r4, r3], accepted=2)], 4)
        self.assert_success(module, result, [dict(step_id='persist_a', receipt_ids=(r3, r4), input_count=2, accepted_count=2)])

    def test_equal_count_duplicate_or_omission_is_not_coverage(self):
        module = self.api()
        for members in ([M1, M1], [M1, M3]):
            with self.subTest(members=members):
                rs = [receipt(members=members, accepted=2, inserted=2, updated=0, unchanged=0)]
                self.assert_reject(module, [persist()], rs, [output()], 4, 'COVERAGE_MISMATCH')

    def test_same_registration_does_not_allow_cross_persist_receipt_borrowing(self):
        module = self.api(); p, rs, outs, _ = two_persist_case()
        self.assert_reject(module, p, [rs[0]], [outs[1]], 6, 'COVERAGE_MISMATCH')
        wrong = copy.deepcopy(rs); wrong[1]['origin_id'] = O1
        self.assert_reject(module, p, wrong, outs, 8, 'ORIGIN_BINDING_MISMATCH')

    def test_registration_revision_epoch_and_member_snapshot_must_match(self):
        module = self.api()
        for changed in (persist('persist_b', O2, revision=2), persist('persist_b', O2, epoch=2), persist('persist_b', O2, members=[M1, M3])):
            with self.subTest(changed=changed):
                self.assert_reject(module, [persist(), changed], [receipt()], [output()], 6, 'REGISTRATION_MISMATCH')

    def test_receipt_origin_and_accepted_count_decomposition(self):
        module = self.api()
        self.assert_reject(module, [persist()], [receipt(origin=O2)], [output()], 4, 'ORIGIN_BINDING_MISMATCH')
        self.assert_reject(module, [persist()], [receipt(inserted=0, unchanged=1)], [output()], 4, 'RECEIPT_COUNT_MISMATCH')
        self.assert_reject(module, [persist()], [receipt(accepted=1)], [output(accepted=1)], 4, 'RECEIPT_COUNT_MISMATCH')

    def test_empty_receipt_and_repeated_receipt_occurrence_reject(self):
        module = self.api()
        empty = receipt(members=[], accepted=0, inserted=0, updated=0, unchanged=0)
        self.assert_reject(module, [persist()], [empty], [output(accepted=0)], 2, 'RECEIPT_COUNT_MISMATCH')
        r3 = '55555555-5555-5555-5555-555555555555'
        rs = [receipt(members=[M1], accepted=1, inserted=1, updated=0, unchanged=0),
              receipt(rid=r3, members=[M1], accepted=1, inserted=0, updated=0, unchanged=1)]
        self.assert_reject(module, [persist()], rs, [output(receipt_ids=[R1, r3], accepted=2)], 4, 'COVERAGE_MISMATCH')

    def test_outputs_must_exactly_match_full_persist_set_and_Rp(self):
        module = self.api(); p, rs, outs, budget = two_persist_case()
        cases = ([output()], [output(), output('persist_b', [R1])],
                 [output(), output('unknown_step', [R2])],
                 [output(), output('persist_b', [R2], accepted=3)])
        for bad in cases:
            with self.subTest(outputs=bad): self.assert_reject(module, p, rs, bad, budget, 'OUTPUT_MISMATCH')

    def test_true_zero_and_no_persist_are_distinct(self):
        module = self.api()
        self.assert_success(module, self.call(module, [persist(members=[])], [], [output(receipt_ids=[], accepted=0)], 0),
                            [dict(step_id='persist_a', receipt_ids=(), input_count=0, accepted_count=0)])
        self.assert_reject(module, [persist()], [], [output(receipt_ids=[], accepted=0)], 2, 'COVERAGE_MISMATCH')
        self.assert_success(module, self.call(module, [], [], [], 0), [])
        self.assert_reject(module, [], [receipt()], [], 2, 'ORIGIN_BINDING_MISMATCH')
        self.assert_reject(module, [], [], [output()], 0, 'OUTPUT_MISMATCH')

    def test_budget_exhaustion_is_phase_one_before_identity_or_relationship(self):
        module = self.api(); duplicate = receipt(members=[M1, M1], accepted=2)
        self.assert_reject(module, [persist()], [duplicate, copy.deepcopy(duplicate)], [output()], 1, 'MEMBER_BUDGET_EXCEEDED')
        self.assert_reject(module, [persist()], [duplicate, copy.deepcopy(duplicate)], [output()], 6, 'DUPLICATE_IDENTITY')
        self.assert_reject(module, [persist()], [receipt()], [output()], 1, 'MEMBER_BUDGET_EXCEEDED')

    def test_duplicate_identity_precedes_later_relationship_failures(self):
        module = self.api()
        self.assert_reject(module, [persist(), persist('persist_a', O2)], [], [], 4, 'DUPLICATE_IDENTITY')
        rs = [receipt(members=[M1], accepted=1, inserted=1, unchanged=0),
              receipt(members=[M2], accepted=1, inserted=1, unchanged=0)]
        rs[1]['receipt_id'] = R1
        self.assert_reject(module, [persist()], rs, [output(accepted=2)], 4, 'DUPLICATE_IDENTITY')

    def test_strict_native_containers_and_exact_fields(self):
        module = self.api(); p, rs, outs, budget = two_persist_case()
        for bad in (None, (), tuple(p), ListChild(p), MappingProxyType({'x': 1})):
            self.assert_reject(module, bad, rs, outs, budget, 'INVALID_COVERAGE_INPUT')
        for which, sample in ((0, p[0]), (1, rs[0]), (2, outs[0])):
            for bad in (None, True, 'x', DictChild(sample), MappingProxyType(sample)):
                args = [copy.deepcopy(p), copy.deepcopy(rs), copy.deepcopy(outs)]; args[which][0] = bad
                self.assert_reject(module, *args, budget, 'INVALID_COVERAGE_INPUT')
            args = [copy.deepcopy(p), copy.deepcopy(rs), copy.deepcopy(outs)]; args[which][0]['extra'] = 'SYN-PRIVATE'
            self.assert_reject(module, *args, budget, 'INVALID_COVERAGE_INPUT')
            args = [copy.deepcopy(p), copy.deepcopy(rs), copy.deepcopy(outs)]; row = args[which][0]
            row[StringChild('step_id')] = row.pop('step_id')
            self.assert_reject(module, *args, budget, 'INVALID_COVERAGE_INPUT')

    def test_strict_scalar_types_and_complete_identifier_patterns(self):
        module = self.api(); p, rs, outs, budget = two_persist_case()
        for value in (True, False, 1.0, '1', IntChild(1), 0):
            bad = copy.deepcopy(p); bad[0]['registration_revision'] = value
            self.assert_reject(module, bad, rs, outs, budget, 'INVALID_COVERAGE_INPUT')
        for value in (True, False, 2.0, '2', IntChild(2), -1):
            bad = copy.deepcopy(rs); bad[0]['accepted_count'] = value
            self.assert_reject(module, p, bad, outs, budget, 'INVALID_COVERAGE_INPUT')
        for value in (True, 1.0, -1, IntChild(2)):
            self.assert_reject(module, p, rs, outs, value, 'INVALID_COVERAGE_INPUT')
        for value in ('0step', '_step', '-step', 'persist_a\n', '订单', 'a b', 'a' + '_' * 128):
            bad = copy.deepcopy(p); bad[0]['step_id'] = value
            self.assert_reject(module, bad, rs, outs, budget, 'INVALID_COVERAGE_INPUT')
        for value in (REG.upper(), M1 + '\n', M1[:-1], 'g' + M1[1:], ' ' + M1):
            bad = copy.deepcopy(p); bad[0]['member_ids'][0] = value
            self.assert_reject(module, bad, rs, outs, budget, 'INVALID_COVERAGE_INPUT')
        bad = copy.deepcopy(p); bad[0]['member_ids'] = TupleChild(bad[0]['member_ids'])
        self.assert_reject(module, bad, rs, outs, budget, 'INVALID_COVERAGE_INPUT')

    def test_budget_counts_input_and_receipt_reference_occurrences(self):
        module = self.api(); p, rs, outs, budget = two_persist_case()
        self.assert_reject(module, p, rs, outs, 7, 'MEMBER_BUDGET_EXCEEDED')
        self.assert_success(module, self.call(module, p, rs, outs, 8), [
            dict(step_id='persist_a', receipt_ids=(R1,), input_count=2, accepted_count=2),
            dict(step_id='persist_b', receipt_ids=(R2,), input_count=2, accepted_count=2)])
        self.assert_reject(module, [persist() for _ in range(101)], [], [], 1000, 'INVALID_COVERAGE_INPUT')
        too_many = [receipt(rid=f'{i:08x}-0000-0000-0000-000000000000', members=[], accepted=1) for i in range(1001)]
        self.assert_reject(module, [], too_many, [], 0, 'INVALID_COVERAGE_INPUT')
        self.assert_reject(module, [], [], [output(receipt_ids=[]) for _ in range(101)], 0, 'INVALID_COVERAGE_INPUT')

    def test_success_result_is_immutable_detached_and_inputs_unchanged(self):
        module = self.api(); p, rs, outs, budget = two_persist_case(); before = copy.deepcopy((p, rs, outs))
        result = self.call(module, p, rs, outs, budget); frozen = dataclasses.asdict(result)
        self.assertEqual((p, rs, outs), before)
        for obj in (result, *result.coverage):
            self.assertFalse(hasattr(obj, '__dict__')); self.assertTrue(type(obj).__dataclass_params__.frozen)
            for field in dataclasses.fields(obj):
                with self.assertRaises((AttributeError, TypeError)): setattr(obj, field.name, 'SYN-PRIVATE')
            with self.assertRaises((AttributeError, TypeError)): obj.extra = 'SYN-PRIVATE'
        p[0]['member_ids'].clear(); rs.clear(); outs[0]['receipt_ids'].clear()
        self.assertEqual(dataclasses.asdict(result), frozen)

    def test_budget_prescan_avoids_unvalidated_keys_and_member_values(self):
        module = self.api()
        key = HostileKey()
        malformed = {key: 'SYN-PRIVATE', 'member_ids': [HostileMember()]}
        key.armed = True
        self.assert_reject(module, [malformed], [], [], 0, 'MEMBER_BUDGET_EXCEEDED')
        self.assert_reject(module, [malformed], [], [], 1, 'INVALID_COVERAGE_INPUT')
        # Even an earlier malformed row cannot hide a later over-budget native list.
        self.assert_reject(module, [None, persist(members=[HostileMember()])], [], [], 0,
                           'MEMBER_BUDGET_EXCEEDED')
        bad_key = StringChild('member_ids')
        row = {bad_key: [HostileMember()]}
        self.assert_reject(module, [row], [], [], 0, 'INVALID_COVERAGE_INPUT')
        self.assert_reject(module, [persist(members=[HostileMember()])], [], [], 1,
                           'INVALID_COVERAGE_INPUT')

    def test_entire_shape_phase_precedes_identity_and_relationship_phases(self):
        module = self.api()
        malformed_output = output(); malformed_output['extra'] = 'SYN-PRIVATE'
        self.assert_reject(module, [persist(), persist()], [], [malformed_output], 4,
                           'INVALID_COVERAGE_INPUT')
        p, rs, outs, budget = two_persist_case()
        rs[0]['origin_id'] = O2
        rs[1]['accepted_count'] = True
        self.assert_reject(module, p, rs, outs, budget, 'INVALID_COVERAGE_INPUT')

    def test_identity_duplicates_in_every_declared_scope(self):
        module = self.api()
        self.assert_reject(module, [persist(), persist('persist_b', O1)], [], [], 4,
                           'DUPLICATE_IDENTITY')
        self.assert_reject(module, [persist()], [receipt()], [output(), output()], 4,
                           'DUPLICATE_IDENTITY')
        self.assert_reject(module, [persist()], [receipt()], [output(receipt_ids=[R1, R1])], 4,
                           'DUPLICATE_IDENTITY')
        self.assert_reject(module, [persist(members=[M1, M1])], [receipt()], [output()], 4,
                           'COVERAGE_MISMATCH')

    def test_maximum_native_list_boundaries_have_success_and_rejection(self):
        module = self.api()
        members = [f'{i:08x}-0000-0000-0000-000000000000' for i in range(1000)]
        ids = [f'{i:08x}-1111-1111-1111-111111111111' for i in range(1000)]
        rs = [receipt(rid=rid, members=[member], accepted=1, inserted=0, updated=0, unchanged=1)
              for rid, member in zip(ids, members)]
        self.assert_success(module, self.call(module, [persist(members=members)], rs,
                                             [output(receipt_ids=ids, accepted=1000)], 2000),
                            [dict(step_id='persist_a', receipt_ids=tuple(ids), input_count=1000, accepted_count=1000)])
        self.assert_reject(module, [persist(members=members)], rs,
                           [output(receipt_ids=ids + [R1], accepted=1000)], 2000, 'INVALID_COVERAGE_INPUT')
        ps = [persist(step=f'p{i}', origin=f'{i:08x}-2222-2222-2222-222222222222', members=[])
              for i in range(100)]
        outs = [output(step=f'p{i}', receipt_ids=[], accepted=0) for i in range(100)]
        self.assert_success(module, self.call(module, ps, [], outs, 0),
                            [dict(step_id=f'p{i}', receipt_ids=(), input_count=0, accepted_count=0) for i in range(100)])

    def test_illegal_cycles_reject_and_legal_shared_containers_are_allowed(self):
        module = self.api()
        members = []; members.append(members)
        self.assert_reject(module, [persist(members=members)], [], [], 1, 'INVALID_COVERAGE_INPUT')
        circular = persist(); circular['member_ids'] = circular
        self.assert_reject(module, [circular], [], [], 0, 'INVALID_COVERAGE_INPUT')
        p, rs, outs, budget = two_persist_case()
        for row in [*p, *rs]: row['member_ids'] = p[0]['member_ids']
        self.assert_success(module, self.call(module, p, rs, outs, budget), [
            dict(step_id='persist_a', receipt_ids=(R1,), input_count=2, accepted_count=2),
            dict(step_id='persist_b', receipt_ids=(R2,), input_count=2, accepted_count=2)])

if __name__ == '__main__': unittest.main()
