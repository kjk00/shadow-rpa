"""S3.11 explicit synthetic constraints; not a service or business TDD."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / 'docs/test-fixtures/s3-origin-context-grant-v1.json'
F = json.loads(FIXTURE.read_text())
CASES = {c['case_id']: c for c in F['cases']}
FIXTURE_SHA256 = '17a2318c71acb5ae38c8c2897f27f2b2a3ec6e32bd27cf79e865e22e0e3b4eb1'


def category(name):
    return [c for c in F['cases'] if c['category'] == name]


def matches(facts, required):
    return all(facts[key] == value for key, value in required.items())


class OriginContextGrantSpecTests(unittest.TestCase):
    def test_fixture_identity_requirement_and_static_scope(self):
        self.assertEqual(hashlib.sha256(FIXTURE.read_bytes()).hexdigest(), FIXTURE_SHA256)
        self.assertEqual(F['requirement_chain'], ['REQ-DATA-002', 'AC-DATA-002-01', 'T-DATA-002-01'])
        self.assertEqual(F['classification'], 'synthetic_only')
        self.assertTrue(F['facts_are_service_verified_symbols_not_wire_fields'])
        self.assertEqual((len(F['cases']), len(CASES)), (76, 76))

    def test_registration_needs_independent_members_and_bound_execution(self):
        required = dict(auth='valid', tenant='original', agent='original', attempt='original',
                        definition='fixed', producer='published_normalize', entity='matching', source='matching',
                        input_attempt='original', members='independently_verified', count='service_verified', trust='current',
                        verification_actor='control_plane_verifier', execution_provenance='independently_verified')
        for c in category('register'):
            with self.subTest(c['case_id']):
                valid = matches(c['facts'], required)
                self.assertEqual(c['expected']['registration'], 'eligible_other_gates_required' if valid else 'denied')

    def test_grant_issue_current_facts_and_saved_key_precedence(self):
        required = dict(auth='valid', owner='original_agent', attempt='original', fencing='exact',
                        origin='registered_exact', registration_revision='exact', trust_epoch='current',
                        persist_eligibility='current', ordinary_admission=True, group_state='issued')
        for c in category('issue'):
            with self.subTest(c['case_id']):
                f = c['facts']
                if f['key'] == 'committed':
                    outcome = ('identity_denied' if f['auth'] != 'valid' or f['owner'] != 'original_agent'
                               else 'saved_grant_response' if f['digest'] == 'same' else 'key_conflict')
                else:
                    outcome = ('existing_canonical_context' if f['existing_group'] == 'present'
                               else 'grant_eligible_other_gates_required') if matches(f, required) else 'denied'
                self.assertEqual(c['expected']['issue'], outcome)
                self.assertEqual(c['expected']['new_group_delta'], int(outcome == 'grant_eligible_other_gates_required'))

    def test_context_lookup_does_not_make_handle_bearer_authority(self):
        required = dict(auth='valid', tenant='original', agent='original', attempt='original', fencing='exact',
                        definition='fixed', handle='known', origin='exact', trust_epoch='current')
        for c in category('resolve'):
            with self.subTest(c['case_id']):
                self.assertEqual(c['expected']['lookup'],
                                 'bound_context_other_gates_required' if matches(c['facts'], required) else 'denied')

    def test_aliases_share_origin_registration_and_group_generation(self):
        a, alias, other = F['aliases']
        self.assertNotEqual(a['context_id'], alias['context_id'])
        fields = ('group', 'generation', 'canonical_origin', 'registration', 'registration_revision')
        self.assertEqual(tuple(a[k] for k in fields), tuple(alias[k] for k in fields))
        self.assertNotEqual(a['canonical_origin'], other['canonical_origin'])
        self.assertEqual(a['registration'], other['registration'])
        self.assertEqual(CASES['original_key_handle_changed']['expected']['submit'], 'key_conflict')
        self.assertEqual(CASES['new_key_old_batch_same_origin_alias']['expected']['submit'], 'original_receipt')

    def test_commit_binding_current_gates_and_new_batch_qualification(self):
        for c in category('submit'):
            with self.subTest(c['case_id']):
                f = c['facts']
                if not (f['auth'] == 'valid' and f['visible'] and f['historical_owner']):
                    outcome = 'identity_denied'
                elif f['saved_key']:
                    outcome = 'saved_response' if f['digest'] == 'same' and f['exact_handle'] else 'key_conflict'
                elif not (f['ordinary_admission'] and f['lease'] == 'current' and not f['stop']
                          and f['context_state'] in ('issued', 'closed')
                          and f['registration_revision'] == 'exact' and f['trust_epoch'] == 'current'
                          and f['authorization_revision'] == 'current' and f['input_revision'] == 'current'
                          and f['handle_generation'] == 'current'):
                    outcome = 'denied'
                elif f['batch'] == 'committed':
                    outcome = 'original_receipt' if f['origin'] == 'same' else 'batch_origin_conflict'
                else:
                    outcome = ('new_batch_eligible_other_gates_required'
                               if f['context_state'] == 'issued' and f['persist_eligibility'] == 'current' else 'denied')
                self.assertEqual(c['expected']['submit'], outcome)
                self.assertEqual(c['expected']['receipt_delta'], int(outcome == 'new_batch_eligible_other_gates_required'))
                self.assertEqual(c['expected']['business_delta'], c['expected']['receipt_delta'])
                self.assertFalse(c['expected']['execution_authority_proven'])

    def test_closed_and_revoked_authorization_do_not_revoke_input_trust(self):
        for c in category('state'):
            with self.subTest(c['case_id']):
                f, e = c['facts'], c['expected']
                self.assertEqual(e['receipt_evidence_trusted'], f['registered_trust_epoch'] == f['current_trust_epoch'])
                self.assertTrue(e['historical_receipts_preserved'])
                self.assertFalse(e['ordinary_reopen_allowed']); self.assertFalse(e['alias_separate_authority'])
        self.assertTrue(CASES['revoked_group_retains_evidence']['expected']['receipt_evidence_trusted'])
        self.assertFalse(CASES['input_trust_revoked_blocks_success']['expected']['receipt_evidence_trusted'])

    def test_registration_slot_cannot_replace_immutable_inputs(self):
        for c in category('registration_reuse'):
            with self.subTest(c['case_id']):
                f, e = c['facts'], c['expected']
                same = all(f[k] == 'same' for k in ('members', 'entity', 'execution_identity'))
                expected = ('denied' if f['input_trust'] != 'current'
                            else 'original_registration' if same else 'registration_conflict')
                self.assertEqual(e['registration'], expected)
                self.assertEqual(e['registration_delta'], 0)
                self.assertTrue(e['original_immutable'])

    def test_group_close_revoke_and_repeat_share_all_aliases(self):
        h = F['group_history']; state = dict(h['initial'])
        for step in h['transitions']:
            if step['operation'] == 'close':
                state.update(state='closed', authorization_revision=state['authorization_revision'] + 1)
            elif step['operation'] == 'revoke':
                state.update(state='revoked', generation=state['generation'] + 1,
                             authorization_revision=state['authorization_revision'] + 1)
            else:
                self.assertEqual(step['operation'], 'repeat_revoke')
            self.assertEqual({k: step[k] for k in state}, state)
            self.assertEqual(state['trust_epoch'], 1)
        for alias in F['aliases'][:2]:
            self.assertNotEqual(alias['generation'], state['generation'])
        self.assertEqual(h['origin_identity'], 'origin-A')
        self.assertEqual(h['registration_revision'], 1)

    def test_two_serialized_group_revocation_orders_keep_input_trust(self):
        self.assertEqual(len(F['group_revocation_schedules']), 2)
        for h in F['group_revocation_schedules']:
            live = True; receipts = []; observed = []; generation = 1
            for action in h['actions']:
                if action == 'group_revoke_commit':
                    live = False; generation += 1; observed.append('group_revoked')
                else:
                    self.assertEqual(action, 'records_commit')
                    observed.append('new_receipt_committed' if live else 'records_denied')
                    if live:
                        receipts.append('r1')
            self.assertEqual(observed, h['expected_outcomes'])
            self.assertEqual(receipts, h['final_receipts'])
            self.assertEqual(generation, h['final_generation'])
            self.assertTrue(h['input_trust_unchanged']); self.assertTrue(h['receipt_evidence_trusted'])

    def test_two_serialized_input_revocation_orders_preserve_prior_commits(self):
        self.assertEqual(len(F['serialized_schedules']), 2)
        for history in F['serialized_schedules']:
            with self.subTest(history['schedule_id']):
                trusted = True; receipts = []; observed = []
                for action in history['actions']:
                    if action == 'input_trust_revoke_commit':
                        trusted = False; observed.append('trust_revoked')
                    else:
                        self.assertEqual(action, 'records_commit')
                        observed.append('new_receipt_committed' if trusted else 'records_denied')
                        if trusted:
                            receipts.append('r1')
                self.assertEqual(observed, history['expected_outcomes'])
                self.assertEqual(receipts, history['final_receipts'])
                self.assertEqual(history['final_trust'], 'revoked')
                self.assertFalse(history['new_execution_authority'])

    def test_grant_atomic_target_rollback_and_unknown(self):
        for c in category('transaction'):
            with self.subTest(c['case_id']):
                phase, e = c['facts']['phase'], c['expected']
                delta = 1 if phase == 'committed' else None if phase == 'unknown' else 0
                for key in ('grant', 'response', 'audit', 'outbox'):
                    self.assertEqual(e[key], delta)
                for key in ('business', 'receipt', 'budget', 'step', 'lifecycle'):
                    self.assertEqual(e[key], 0)
                self.assertEqual(e['must_resolve_original_key'], phase == 'unknown')
                self.assertFalse(e['reissue_new_identity_allowed'])

    def test_runtime_and_trace_remain_unexecuted(self):
        self.assertEqual(len(F['planned_runtime_contexts']), 9)
        self.assertTrue(all(c['status'] == 'planned/not_run' for c in F['planned_runtime_contexts']))
        rows = list(csv.DictReader(normalize_traceability_bytes((ROOT / 'docs/traceability.csv').read_bytes()).decode('utf-8').splitlines()))
        self.assertEqual(len(rows), 42)
        self.assertTrue(all((r['status'], r['evidence']) == ('planned', 'not_run') for r in rows))
        text = (ROOT / 'docs/adr/0028-origin-context-grant.md').read_text()
        for phrase in ('拟定', 'Origin', 'trust_epoch', 'generation', 'Ready', 'planned/not_run'):
            self.assertIn(phrase, text)
