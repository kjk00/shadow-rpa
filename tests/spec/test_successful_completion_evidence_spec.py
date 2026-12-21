"""S3.13 independent synthetic specification checks; no service is exercised."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / 'docs/test-fixtures/s3-successful-completion-evidence-v1.json'
F = json.loads(FIXTURE.read_text())
SECTIONS = ('identity', 'admission', 'steps', 'receipts', 'witnesses',
            'verify_inventory', 'cancellation', 'schedules', 'recovery', 'resource_effects')


def rows(section):
    return F[section]


def source_projection(source):
    return (source['slot'], source['attempt'], source['definition'],
            source['registration'], source['revision'], source['trust_epoch'],
            source['content'], frozenset(source['members']))


def persist_projection(persist):
    return (persist['step'], persist['origin'], persist['source_slot'],
            frozenset(persist['receipts']),
            tuple(sorted((key, tuple(value)) for key, value in persist['counts'].items())),
            tuple(sorted((key, frozenset(value)) for key, value in persist['occurrences'].items())),
            persist['accepted_count'])


class SuccessfulCompletionEvidenceSpecTests(unittest.TestCase):
    def test_scope_and_explicit_case_identity(self):
        self.assertEqual(F['classification'], 'synthetic_only')
        self.assertEqual(F['requirement_chain'],
                         ['REQ-DATA-002', 'AC-DATA-002-01', 'T-DATA-002-01'])
        self.assertTrue(F['symbols_are_independently_verified_model_not_wire'])
        identifiers = [case['case_id'] for section in SECTIONS for case in rows(section)]
        self.assertEqual((len(identifiers), len(set(identifiers))), (109, 109))
        self.assertTrue(all(context['status'] == 'planned/not_run' for context in F['runtime_contexts']))
        self.assertEqual(len(F['runtime_contexts']), 8)

    def test_current_identity_precedes_saved_response_and_new_admission(self):
        for c in rows('identity'):
            with self.subTest(c['case_id']):
                f = c['facts']
                if (f['auth'], f['tenant'], f['agent'], f['attempt']) != ('current', 'original', 'original', 'original'):
                    actual = 'identity_denied'
                elif f['key'] == 'committed':
                    actual = 'saved_response' if f['digest'] == 'same' else 'key_conflict'
                else:
                    actual = 'current_evidence_required' if f['ordinary'] == 'eligible' else 'current_admission_denied'
                self.assertEqual(actual, c['expected'])

    def test_running_lease_stop_safety_and_cancel_exception(self):
        for c in rows('admission'):
            with self.subTest(c['case_id']):
                f = c['facts']
                eligible = (f['attempt'] == 'running' and f['now'] < f['lease_expires']
                            and f['held_binding'] == 'exact' and f['fencing'] == 'current'
                            and not f['stop_required'] and f['incident'] == 'none'
                            and f['active_operations'] == 0 and f['safety'] == 'independently_settled'
                            and (f['job'] == 'running' or
                                 f['job'] == 'cancel_requested' and f['cancel_exception'] == 'verified'))
                self.assertEqual(eligible, c['expected'])

    def test_complete_published_step_set_and_watermark(self):
        for c in rows('steps'):
            with self.subTest(c['case_id']):
                f = c['facts']; actual = [step['step_id'] for step in f['actual']]
                eligible = (len(actual) == len(set(actual)) and set(actual) == set(f['fixed'])
                            and all(step['state'] == 'succeeded' for step in f['actual'])
                            and f['final_step_type'] == 'verify'
                            and f['published_definition'] == f['attempt_definition']
                            and f['reported_sequence'] == f['watermark']
                            and f['active_operations'] == 0)
                self.assertEqual(eligible, c['expected'])

    def test_exact_authoritative_receipts_partition_and_current_trust(self):
        for c in rows('receipts'):
            with self.subTest(c['case_id']):
                f = c['facts']; partitions = [receipt for group in f['partitions'].values() for receipt in group]
                eligible = (len(f['authoritative']) <= 1000
                            and len(f['submitted']) == len(set(f['submitted']))
                            and set(f['submitted']) == set(f['authoritative'])
                            and set(f['authoritative']) <= set(f['owned'])
                            and len(partitions) == len(set(partitions))
                            and set(partitions) == set(f['authoritative'])
                            and f['coverage'] == 'eligible' and f['input_trust'] == 'current')
                self.assertEqual(eligible, c['expected'])
        # The write grant state is intentionally absent from evidence validity.
        revoked = next(c for c in rows('receipts') if c['case_id'] == 'group_revoked_preserves_evidence')
        self.assertTrue(revoked['expected'])

    def test_each_verify_has_one_matching_witness_and_success_event(self):
        for c in rows('verify_inventory'):
            with self.subTest(c['case_id']):
                f = c['facts']; declared = set(f['declared'])
                eligible = (bool(declared) and f['final_step'] in declared
                            and len(f['witnesses']) == len(set(f['witnesses']))
                            and set(f['witnesses']) == declared and set(f['events']) == declared
                            and len(f['events']) == len(declared)
                            and len(f['checks']) == len(declared)
                            and all(check in ('non_empty', 'required_fields', 'persist_count_equals_source') for check in f['checks'])
                            and (bool(f['persists']) or not f['receipts']))
                self.assertEqual(eligible, c['expected'])

    def test_witness_source_content_readset_and_causal_event_binding(self):
        for c in rows('witnesses'):
            with self.subTest(c['case_id']):
                f = c['facts']
                eligible = (f['verifier'] == 'independently_verified' and f['result'] == 'pass'
                            and f['trust'] == 'current'
                            and f['check_config'] == f['witness_config']
                            and f['event_binding'] == 'authority_validated'
                            and f['witness_step'] == f['success_step']
                            and f['bound_success_event'] == f['success_event']
                            and f['checked_before_success_acceptance']
                            and f['success_sequence'] <= f['final_sequence']
                            and source_projection(f['source']) == source_projection(f['read_source'])
                            and f['source']['complete_input_evidence'] == 'independently_verified')
                if f['check'] == 'persist_count_equals_source':
                    p = f['persist']
                    eligible = (eligible and persist_projection(p) == persist_projection(f['read_persist'])
                                and f['check_config']['source'] == p['source_slot']
                                and f['check_config']['persisted'] == p['step'] + '.accepted_count'
                                and len(f['source']['members']) == p['accepted_count'])
                    if not f['source']['members']:
                        eligible = (eligible and not p['receipts'] and p['accepted_count'] == 0
                                    and f['upstream_zero_evidence'] == 'independently_verified')
                elif f['check'] == 'non_empty':
                    eligible = eligible and bool(f['source']['members'])
                else:
                    self.assertEqual(f['check'], 'required_fields')
                    eligible = eligible and f['entity_field_validation'] == 'independently_passed'
                    if not f['source']['members']:
                        eligible = eligible and f['upstream_zero_evidence'] == 'independently_verified'
                    self.assertEqual(f['check_config']['required_fields'],
                                     ['external_id', 'status', 'total_amount', 'currency',
                                      'source_created_at', 'source_created_at_raw',
                                      'source_updated_at', 'source_updated_at_raw', 'source_timezone'])
                self.assertEqual(bool(eligible), c['expected'])
                # These checks are modeled before success acceptance, never by
                # demanding that the success event already be committed.
                self.assertFalse(f['success_event_preexists_check'])

    def test_cancel_requires_exact_observation_and_independent_before_material(self):
        for c in rows('cancellation'):
            with self.subTest(c['case_id']):
                f = c['facts']
                eligible = (not f['cancel_requested'] or
                            (f['observation'] == 'confirmed' and f['command_binding'] == 'exact'
                             and f['observation_binding'] == 'exact'
                             and f['trusted_before_observation'] == 'verified'
                             and all(sequence <= f['observed_sequence'] for sequence in f['all_success_sequences'])))
                self.assertEqual(eligible, c['expected'])

    def test_serialized_commit_orders_recheck_related_current_facts(self):
        for c in rows('schedules'):
            with self.subTest(c['case_id']):
                # This is a sequential symbolic history, not a database lock test.
                state = dict(closed=False, trust=True, lease=True, receipts={'r1'}, watermark=9)
                request_receipts = {'r1'}; request_watermark = 9; actual = []
                for action in c['facts']['actions']:
                    if action == 'records_commit':
                        if state['closed']:
                            actual.append('records_denied_closed')
                        else:
                            state['receipts'].add('r2'); actual.append('receipt_added')
                    elif action == 'trust_revoke':
                        state['trust'] = False
                        actual.append('historical_success_preserved' if state['closed'] else 'trust_revoked')
                    elif action == 'group_revoke':
                        actual.append('group_revoked')
                    elif action == 'lease_expire':
                        state['lease'] = False; actual.append('lease_expired')
                    elif action == 'unrelated_event':
                        state['watermark'] += 1; actual.append('watermark_advanced')
                    elif action == 'refresh_watermark':
                        request_watermark = state['watermark']; actual.append('watermark_refreshed')
                    else:
                        self.assertEqual(action, 'complete_attempt')
                        if not state['lease']:
                            actual.append('success_denied_lease')
                        elif not state['trust']:
                            actual.append('success_denied_trust')
                        elif request_watermark != state['watermark']:
                            actual.append('reject_stale_watermark')
                        elif request_receipts != state['receipts']:
                            actual.append('reject_stale_readset')
                        else:
                            state['closed'] = True; actual.append('success_committed')
                self.assertEqual(actual, c['expected'])

    def test_unknown_commit_does_not_authorize_replay_or_new_key(self):
        outcomes = {'rolled_back': 'no_success_persisted', 'unknown': 'reconcile_original_identity',
                    'committed': 'recover_original_response'}
        for c in rows('recovery'):
            self.assertEqual(outcomes[c['facts']['commit']], c['expected'])
        missing = next(c for c in rows('recovery') if c['case_id'] == 'not_found_not_proof')
        self.assertEqual(missing['expected'], 'reconcile_original_identity')

    def test_success_rollback_and_replay_resource_increments(self):
        for c in rows('resource_effects'):
            with self.subTest(c['case_id']):
                increments = dict.fromkeys(c['expected'], 0)
                if c['facts']['mode'] == 'new_committed':
                    for key in ('job_version', 'attempt_version', 'lock_version',
                                'completion_record', 'complete_outbox'):
                        increments[key] = 1
                self.assertEqual(increments, c['expected'])

    def test_full_acceptance_remains_planned(self):
        with io.StringIO(normalize_traceability_bytes((ROOT / 'docs/traceability.csv').read_bytes()).decode('utf-8')) as source:
            trace = list(csv.DictReader(source))
        self.assertEqual(len(trace), 42)
        self.assertTrue(all(row['status'] == 'planned' and row['evidence'] == 'not_run' for row in trace))


if __name__ == '__main__':
    unittest.main()
