"""S3.10 fixed M0 specification checks; no service implementation or business TDD."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / 'docs/test-fixtures/s3-receipt-persist-provenance-v1.json'
F = json.loads(PATH.read_text(encoding='utf-8'))
REG = F['receipt_registry']
ORIGINS = F['origins']
CASES = {c['case_id']: c for c in F['cases']}
FIXTURE_SHA256 = '710c09f723b3e2d0f191ef829ec26ea3a878027ea96e758b8019d336d01110f5'


def cases(category):
    return [c for c in F['cases'] if c['category'] == category]


def original_owner(receipt):
    origin = ORIGINS.get(receipt['origin'], receipt)
    return (origin['tenant'], origin['attempt']) == ('tenant-A', 'attempt-A')


def completion_receipt_gate(facts):
    """Only set/partition/count constraints, never complete success or authority."""
    all_ids, submitted = facts['authoritative_receipts'], facts['submitted_receipts']
    if (len(all_ids) != len(set(all_ids)) or len(submitted) != len(set(submitted))
            or not set(submitted) <= set(all_ids)
            or any(rid not in REG or not original_owner(REG[rid]) for rid in all_ids + submitted)):
        return 'receipt_partition_rejected'
    if facts['outcome'] != 'succeeded':
        return 'receipt_subset_valid_other_gates_required'
    if set(all_ids) != set(submitted) or facts.get('origin_trust', 'valid') != 'valid':
        return 'receipt_partition_rejected'
    if any(REG[rid]['origin'] not in ORIGINS for rid in all_ids):
        return 'receipt_partition_rejected'
    flattened = []
    for origin, output in facts['step_outputs'].items():
        ids = output['receipt_ids']
        actual = {rid for rid in all_ids if REG[rid]['origin'] == origin}
        if (origin not in ORIGINS or len(ids) != len(set(ids)) or set(ids) != actual
                or any(rid not in REG for rid in ids)):
            return 'receipt_partition_rejected'
        accepted = sum(REG[rid]['accepted'] for rid in actual)
        if (output['source_count_evidence'] != 'service_verified_same_source'
                or type(output['source_count']) is not int or output['source_count'] < 0
                or output['accepted'] != accepted or output['source_count'] != accepted):
            return 'receipt_partition_rejected'
        flattened.extend(ids)
    if len(flattened) != len(set(flattened)) or set(flattened) != set(all_ids):
        return 'receipt_partition_rejected'
    return 'receipt_partition_valid_other_gates_required'


class ReceiptPersistProvenanceSpecTests(unittest.TestCase):
    def test_fixture_identity_and_explicit_scope(self):
        self.assertEqual(hashlib.sha256(PATH.read_bytes()).hexdigest(), FIXTURE_SHA256)
        self.assertEqual(F['requirement_chain'], ['REQ-DATA-002', 'AC-DATA-002-01', 'T-DATA-002-01'])
        self.assertEqual(F['classification'], 'synthetic_only')
        self.assertTrue(F['facts_are_verified_service_symbols_not_wire_fields'])
        self.assertEqual((len(F['cases']), len(CASES)), (67, 67))
        self.assertEqual({c['category'] for c in F['cases']},
                         {'origin', 'admission', 'batch', 'key', 'completion', 'zero', 'transaction', 'migration'})

    def test_all_origin_tuple_components_and_verified_evidence(self):
        fields = {'tenant', 'account', 'job', 'attempt', 'workflow_version', 'definition',
                  'step', 'ordinal', 'entity', 'source_ref', 'input_run'}
        self.assertEqual(set(ORIGINS['pA']), fields)
        for c in cases('origin'):
            with self.subTest(c['case_id']):
                f = c['facts']
                valid = (f['candidate_origin'] == f['expected_origin']
                         and f['definition_type'] == 'persist' and f['evidence'] == 'service_verified')
                self.assertEqual(c['expected']['origin_gate'], 'valid' if valid else 'origin_unverified')
        mismatch = [CASES['origin_mismatch_' + field] for field in fields]
        for c in mismatch:
            different = [k for k in fields if c['facts']['candidate_origin'][k] != c['facts']['expected_origin'][k]]
            self.assertEqual(len(different), 1)

    def test_current_persist_and_input_are_required_for_new_batch(self):
        for c in cases('admission'):
            with self.subTest(c['case_id']):
                f = c['facts']
                valid = f['current_persist_eligible'] and f['input_evidence'] == 'current' and f['origin_trust'] == 'valid'
                self.assertEqual(c['expected']['admission_gate'],
                                 'origin_admission_valid_other_gates_required' if valid else 'origin_admission_rejected')
                self.assertFalse(c['expected']['execution_authority_proven'])

    def test_new_key_batch_reuse_keeps_exact_original_origin(self):
        for c in cases('batch'):
            with self.subTest(c['case_id']):
                f = c['facts']; receipt = REG[f['stored_receipt']]
                gate = 'original_receipt'
                if not f['ordinary_admission']:
                    gate = 'ordinary_admission_rejected'
                elif receipt['origin'] not in ORIGINS or f['origin_evidence'] != 'service_verified':
                    gate = 'batch_origin_unverified'
                elif ORIGINS[receipt['origin']] != ORIGINS[f['submitted_origin']]:
                    gate = 'batch_origin_conflict'
                elif not f['content_equal']:
                    gate = 'batch_content_conflict'
                self.assertEqual(c['expected']['batch_gate'], gate)
                for key in ('receipt_delta', 'business_delta', 'budget_delta'):
                    self.assertEqual(c['expected'][key], 0)
        self.assertEqual(CASES['new_key_same_origin_after_step_advanced']['expected']['batch_gate'], 'original_receipt')

    def test_same_source_same_count_does_not_merge_two_persists(self):
        a, b = ORIGINS['pA'], ORIGINS['pB']
        self.assertEqual({k: v for k, v in a.items() if k not in ('step', 'ordinal')},
                         {k: v for k, v in b.items() if k not in ('step', 'ordinal')})
        self.assertNotEqual(a['step'], b['step'])
        self.assertEqual(CASES['same_batch_same_source_other_persist']['expected']['batch_gate'], 'batch_origin_conflict')

    def test_original_key_current_identity_before_read_only_recovery(self):
        for c in cases('key'):
            with self.subTest(c['case_id']):
                f = c['facts']
                outcome = ('identity_denied' if not (f['auth'] and f['visible'] and f['historical_owner'])
                           else 'key_conflict' if not f['digest_equal'] else 'saved_response')
                self.assertEqual(c['expected']['recovery'], outcome)
                self.assertFalse(c['expected']['origin_rebound'])
                self.assertEqual([c['expected'][k] for k in ('receipt_delta', 'business_delta', 'budget_delta')], [0, 0, 0])
        for name in ('key_after_step_advanced', 'key_after_closed', 'key_after_lease_expired',
                     'key_legacy_origin_missing', 'key_after_source_trust_revoked'):
            self.assertEqual(CASES[name]['expected']['recovery'], 'saved_response')

    def test_registry_original_counts_and_unique_batches(self):
        batches = []
        for rid, r in REG.items():
            with self.subTest(rid):
                for key in ('accepted', 'inserted', 'updated', 'unchanged'):
                    self.assertIs(type(r[key]), int); self.assertGreaterEqual(r[key], 0)
                self.assertEqual(r['accepted'], r['inserted'] + r['updated'] + r['unchanged'])
                self.assertGreater(r['accepted'], 0)
                batches.append(r['batch'])
        self.assertEqual(len(batches), len(set(batches)))
        self.assertEqual(sum(REG[r]['accepted'] for r in ('rA1', 'rA2')), 5)
        self.assertEqual(REG['rA2']['unchanged'], 3)

    def test_explicit_global_partition_and_count_gates(self):
        for c in cases('completion'):
            with self.subTest(c['case_id']):
                self.assertEqual(completion_receipt_gate(c['facts']), c['expected']['receipt_gate'])
                self.assertFalse(c['expected']['success_proven'])

    def test_equal_full_set_and_equal_counts_still_reject_swapped_steps(self):
        c = CASES['same_full_set_counts_but_steps_swapped']
        f = c['facts']
        self.assertEqual(set(f['authoritative_receipts']), set(f['submitted_receipts']))
        for output in f['step_outputs'].values():
            self.assertEqual(sum(REG[r]['accepted'] for r in output['receipt_ids']), output['source_count'])
        self.assertEqual(c['expected']['receipt_gate'], 'receipt_partition_rejected')

    def test_true_zero_requires_verified_empty_source_and_empty_partition(self):
        for c in cases('zero'):
            with self.subTest(c['case_id']):
                f = c['facts']
                valid = (f['origin'] in ORIGINS and f['origin_evidence'] == 'service_verified'
                         and f['source_evidence'] == 'verified_zero' and not f['receipt_ids']
                         and not f['records_api_called'] and f['accepted'] == 0)
                self.assertEqual(c['expected']['zero_gate'],
                                 'zero_gate_valid_other_gates_required' if valid else 'zero_not_proven')
                self.assertFalse(c['expected']['success_proven'])

    def test_atomic_group_unknown_and_commit_evidence(self):
        resources = {'business', 'receipt', 'origin', 'membership', 'key_response', 'audit', 'outbox'}
        for c in cases('transaction'):
            with self.subTest(c['case_id']):
                f, e = c['facts'], c['expected']
                delta = None if f['phase'] == 'unknown' else int(
                    f['phase'] == 'committed' and f['commit_evidence'] == 'valid' and f['ordinary_admission_at_commit'])
                self.assertEqual(set(e['group_deltas']), resources)
                self.assertEqual(e['group_deltas'], dict.fromkeys(resources, delta))
                for key in ('lifecycle_delta', 'event_delta', 'step_delta'):
                    self.assertEqual(e[key], 0)
                self.assertFalse(e['new_execution_authority']); self.assertTrue(e['prior_data_preserved'])

    def test_missing_origin_migration_preserves_data_without_inference(self):
        for c in cases('migration'):
            self.assertIsNone(REG[c['facts']['existing_receipt']]['origin'])
            self.assertEqual(c['expected'], dict(new_ingestion_allowed=False, success_allowed=False,
                                                prior_data_preserved=True, infer_from_current_step_allowed=False))
        for outcome in ('failed', 'uncertain'):
            self.assertEqual(CASES[outcome + '_legacy_subset_no_success_claim']['expected']['receipt_gate'],
                             'receipt_subset_valid_other_gates_required')

    def test_draft_runtime_and_trace_boundaries(self):
        self.assertEqual(len(F['planned_runtime_contexts']), 11)
        self.assertTrue(all(r['status'] == 'planned/not_run' for r in F['planned_runtime_contexts']))
        rows = list(csv.DictReader(normalize_traceability_bytes((ROOT / 'docs/traceability.csv').read_bytes()).decode('utf-8').splitlines()))
        self.assertEqual(len(rows), 42)
        self.assertTrue(all((r['status'], r['evidence']) == ('planned', 'not_run') for r in rows))
        adr = (ROOT / 'docs/adr/0027-receipt-persist-provenance.md').read_text()
        for phrase in ('拟定', 'Origin', 'R_p', '当前认证', '来源', 'Ready', 'planned/not_run'):
            self.assertIn(phrase, adr)
