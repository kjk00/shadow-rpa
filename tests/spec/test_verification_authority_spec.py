"""S3.14 independent registry/content/transaction models, not runtime services."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes
import csv
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
F = json.loads((ROOT / 'docs/test-fixtures/s3-verification-authority-v1.json').read_text())
BINDING = ('tenant', 'account', 'job', 'attempt', 'fencing', 'definition', 'adapter', 'slot', 'input_revision')


def synthetic_occurrence_snapshot_valid(actual):
    """Validate only this fixture's [occurrence, object-row] representation."""
    members = actual['members']; rows = actual['values']
    if type(members) is not list or type(rows) is not list:
        return False
    if not all(type(member) is str and member for member in members):
        return False
    if len(set(members)) != len(members) or len(rows) != len(members):
        return False
    if not all(type(row) is list and len(row) == 2
               and type(row[0]) is str and row[0] and type(row[1]) is dict for row in rows):
        return False
    row_members = [row[0] for row in rows]
    return len(set(row_members)) == len(row_members) and set(row_members) == set(members)


def materialize(case):
    snapshot = json.loads(json.dumps(F['base']))
    for patch in case['patches']:
        target = snapshot
        for key in patch['path'][:-1]:
            target = target[key]
        target[patch['path'][-1]] = json.loads(json.dumps(patch['value']))
    return snapshot


def authority_outcome(snapshot):
    request = snapshot['request']; authority = snapshot['authorities'].get(request['authority'])
    if authority is None:
        return 'authority_denied'
    equal = ('principal', 'tenant', 'platform', 'account', 'definition', 'adapter', 'source_kind', 'entity')
    valid = (all(request[key] == authority[key] for key in equal)
             and all(request[key] == snapshot['input'][key] for key in ('job', 'attempt', 'fencing'))
             and request['authority_revision'] == authority['revision']
             and authority['write_state'] == 'enabled'
             and authority['implementation_trust'] == 'eligible'
             and request['check'] in authority['checks']
             and request['slot'] in authority['slots']
             and request['implementation'] in authority['implementations']
             and request['config_policy'] in authority['config_policies']
             and request['operation'] in authority['operations'])
    return 'eligible' if valid else 'authority_denied'


def source_outcome(snapshot):
    admission = snapshot['admission']; request = snapshot['request']; actual = snapshot['input']
    if admission is None:
        return 'source_denied'
    root = snapshot['roots'].get(admission['root']); rule = snapshot['controlled_source_rule']
    if root is None:
        return 'source_denied'
    required = set(rule['required_assertions'])
    valid = (all(admission[key] == request[key] == actual[key] for key in BINDING)
             and all(root[key] == request[key] for key in ('tenant', 'platform', 'account', 'definition', 'adapter', 'source_kind', 'entity'))
             and root['role'] == 'independent_source_admission' and root['state'] == 'trusted'
             and admission['root_revision'] == root['revision']
             and admission['state'] == 'committed' and admission['trust'] == 'trusted'
             and admission['trust_epoch'] == actual['trust_epoch']
             and actual['members'] == admission['members'] and actual['values'] == admission['values']
             and synthetic_occurrence_snapshot_valid(actual)
             and admission['evidence_readable']
             and admission['producer_execution'] == snapshot['producer_execution']
             and admission['producer_execution']['status'] == 'succeeded'
             and admission['producer_execution']['committed']
             and all(snapshot['producer_execution'][key] == request[key] for key in ('attempt', 'definition'))
             and snapshot['producer_execution']['step'] == rule['producer_step'] == snapshot['producer_config']['step']
             and snapshot['producer_execution']['source_slot'] == rule['producer_output_slot'] == request['slot']
             and admission['verification_actor'] == root['principal']
             and admission['producer_config'] == snapshot['producer_config']
             and admission['lineage']['steps'] == snapshot['lineage_rule']['steps']
             and all(admission['lineage'][key] == snapshot['lineage_rule'][key] == rule[key] == request[key]
                     for key in ('source_kind', 'entity'))
             and admission['lineage']['paginate_ancestor'] == snapshot['lineage_rule']['paginate_ancestor']
             and (not snapshot['lineage_rule']['paginate_ancestor'] or
                  admission['lineage']['pagination_complete']
                  and not any(admission['lineage'][key] for key in ('truncated', 'load_error', 'session_error')))
             and required <= set(root['assertions']) and required <= set(admission['assertions'])
             and request['slot'] in root['slots']
             and all(rule[key] == request[key] for key in ('definition', 'adapter', 'slot')))
    return 'admitted' if valid else 'source_denied'


def content_outcome(snapshot):
    actual = snapshot['input']; rows = actual['values']; check = snapshot['request']['check']
    # Complete occurrence/content identity is a distinct source-admission gate.
    if snapshot['verify']['source'] != actual['slot']:
        return 'fail'
    if check == 'non_empty':
        return 'pass' if len(rows) > 0 else 'fail'
    if check == 'required_fields':
        policy = snapshot['field_policy']; fields = snapshot['verify']['required_fields']
        if (policy.get('entity') != snapshot['request']['entity']
                or not policy['version'] or not set(policy['required_fields']) <= set(fields)
                or any(field not in policy['allowed_fields'] for field in fields)):
            return 'policy_unavailable'
        for _, row in rows:
            for field in fields:
                if field not in row:
                    return 'fail'
                rule = policy['allowed_fields'][field]; value = row[field]
                if value is None:
                    if not rule['nullable']:
                        return 'fail'
                elif rule['kind'] != 'string' or type(value) is not str or len(value) < rule['min_length']:
                    return 'fail'
        return 'pass'
    if check != 'persist_count_equals_source':
        return 'policy_unavailable'
    p = snapshot['persist']; verify = snapshot['verify']; receipts = p['receipts']
    if verify['source'] != p['source'] or verify['persisted'] != p['step'] + '.accepted_count':
        return 'fail'
    members = [member for receipt in receipts for member in receipt['members']]
    valid = (len(actual['members']) == len(set(actual['members']))
             and len(members) == len(set(members)) and set(members) == set(actual['members'])
             and len(receipts) == len({receipt['receipt'] for receipt in receipts})
             and all(receipt['persist'] == p['step'] and receipt['origin'] == p['origin']
                     and receipt['accepted'] > 0
                     and receipt['accepted'] == len(receipt['members'])
                     and receipt['accepted'] == receipt['inserted'] + receipt['updated'] + receipt['unchanged']
                     for receipt in receipts)
             and len(rows) == p['accepted_count'] == sum(receipt['accepted'] for receipt in receipts))
    return 'pass' if valid else 'fail'


def admission_operation_outcome(snapshot, case):
    # This operation model assumes current authentication/original ownership,
    # as the historical admission_operations cases did; replay tests cover that gate.
    if case['key'] == 'committed':
        return 'saved_response'
    if case['ordinary'] != 'current':
        return 'ordinary_denied'
    admission = snapshot['admission']; root = snapshot['roots'].get(admission['root'])
    if (root is None or root['write_state'] != 'enabled'
            or root['ordinary_admission'] != 'current'
            or source_outcome(snapshot) != 'admitted'):
        return 'source_authorization_denied'
    return {'none': 'create_once', 'same': 'reuse_original',
            'different': 'slot_conflict'}[case['same_slot']]


ORDINARY_RECOVERY_GATES = frozenset({
    'tenant_resource_visible', 'original_attempt_open', 'lease_fencing_current',
    'account_lock_held', 'no_stop_cancel_risk', 'event_step_batch_valid',
    'authority_source_trust_readset_current',
})


def submission_unknown_outcome(case):
    """Finite recovery projection; this defines no automatic retry budget."""
    if case['auth'] != 'current' or case['owner'] != 'original':
        return 'identity_denied'
    if case['request'] != case['original']:
        return 'request_identity_conflict'
    if case['resolution'] == 'committed' and case['proof'] == 'authoritative_committed':
        return 'saved_response'
    if (case['proof'] == 'authoritative_uncommitted'
            and case['resolution'] in {'unknown', 'not_found_once', 'uncommitted'}):
        gates = case['ordinary_gates']
        if (set(gates) != ORDINARY_RECOVERY_GATES
                or any(type(value) is not bool or not value for value in gates.values())):
            return 'ordinary_denied'
        return 'retry_original'
    return 'indeterminate_no_action'


class VerificationAuthoritySpecTests(unittest.TestCase):
    def test_scope_and_finite_case_identities(self):
        self.assertEqual(F['classification'], 'synthetic_static_only')
        self.assertEqual(F['requirement_chain'], ['REQ-DATA-002', 'AC-DATA-002-01', 'T-DATA-002-01'])
        sections = ('cases', 'histories', 'binding_cases', 'trust_cases', 'replay_cases', 'registration_linkage', 'admission_operations')
        identities = [case['case_id'] for section in sections for case in F[section]]
        self.assertEqual((len(identities), len(set(identities))), (86, 86))
        self.assertEqual(F['base']['field_policy']['classification'], 'synthetic_policy_not_real_entity_acceptance')

    def test_concrete_registry_scope_source_assertions_and_actual_content(self):
        for case in F['cases']:
            with self.subTest(case['case_id']):
                snapshot = materialize(case)
                actual = [authority_outcome(snapshot), source_outcome(snapshot), content_outcome(snapshot)]
                self.assertEqual(actual, case['expected'])

    def test_content_mathematics_does_not_create_source_admission(self):
        cases = {case['case_id']: case for case in F['cases']}
        for ident in ('agent_signature_is_not_authority', 'missing_admission',
                      'root_is_only_agent_signature', 'root_missing_pagination_ability'):
            snapshot = materialize(cases[ident])
            self.assertEqual(content_outcome(snapshot), 'pass')
            self.assertNotEqual((authority_outcome(snapshot), source_outcome(snapshot)), ('eligible', 'admitted'))
        admitted_but_failed = materialize(cases['real_zero_nonempty_fails'])
        self.assertEqual(source_outcome(admitted_but_failed), 'admitted')
        self.assertEqual(content_outcome(admitted_but_failed), 'fail')

    def test_claim_hash_count_and_signed_flag_are_not_content_inputs(self):
        snapshot = materialize(F['cases'][0])
        self.assertEqual(snapshot['client_claim']['count'], 999)
        self.assertEqual(len(snapshot['input']['values']), 2)
        before = (authority_outcome(snapshot), source_outcome(snapshot), content_outcome(snapshot))
        snapshot['client_claim'] = {'signed': False, 'trusted': False, 'count': 0, 'sha': 'changed'}
        self.assertEqual(before, (authority_outcome(snapshot), source_outcome(snapshot), content_outcome(snapshot)))

    def test_front_field_source_has_no_future_persist_dependency(self):
        case = next(case for case in F['cases'] if case['case_id'] == 'synthetic_required_fields_actual_rows')
        snapshot = materialize(case); snapshot['persist'] = None
        self.assertEqual(source_outcome(snapshot), 'admitted')
        self.assertEqual(content_outcome(snapshot), 'pass')
        self.assertNotIn('registration', snapshot['admission'])
        self.assertNotIn('receipt', snapshot['admission'])

    def test_slot_event_and_witness_are_bijectively_bound(self):
        for case in F['binding_cases']:
            with self.subTest(case['case_id']):
                proposed = case['proposed']; existing = case['existing']
                if proposed in existing:
                    actual = 'reuse_original'
                elif any(bound['slot'] == proposed['slot'] or bound['event'] == proposed['event']
                         or bound['witness'] == proposed['witness'] for bound in existing):
                    actual = 'binding_conflict'
                else:
                    actual = 'insert_once'
                self.assertEqual(actual, case['expected'])

    def test_private_candidate_full_batch_binding_and_rejection_histories(self):
        for case in F['histories']:
            with self.subTest(case['case_id']):
                persisted = dict(bound=0, step_version=0, watermark=0, ordinary_outbox=0, scratch_effective=False)
                candidate = False; private_binding = False; write_authority = True
                for action in case['actions']:
                    if action == 'recompute':
                        candidate = True
                    elif action == 'bind_private':
                        private_binding = candidate
                    elif action in ('later_item_rejected', 'required_write_fails'):
                        candidate = private_binding = False
                    elif action == 'authority_write_revoke':
                        write_authority = False
                    elif action == 'bind_and_commit':
                        if candidate and write_authority:
                            for key in ('bound', 'step_version', 'watermark', 'ordinary_outbox'):
                                persisted[key] = 1
                            candidate = private_binding = False
                    else:
                        self.assertIn(action, ('same_key_replay', 'save_stop_handoff'))
                        # Neither a saved response nor an independent safety
                        # transaction persists the private candidate.
                self.assertEqual(persisted, case['expected'])
                self.assertFalse(persisted['scratch_effective'])

    def test_write_authority_source_and_witness_trust_have_distinct_effects(self):
        for case in F['trust_cases']:
            with self.subTest(case['case_id']):
                current = case['current']
                evidence = all(current[key] == 'eligible' for key in
                               ('input_trust', 'root_trust', 'implementation_trust', 'witness_trust'))
                self.assertEqual(evidence, case['expected_new_complete_uses_existing'])
                self.assertEqual(evidence and current['authority_write'] == 'enabled', case['expected_new_bind'])
                self.assertTrue(case['historical_fact_preserved'])

    def test_original_response_recovery_rechecks_identity_but_never_rebinds(self):
        for case in F['replay_cases']:
            with self.subTest(case['case_id']):
                if case['auth'] != 'current' or case['owner'] != 'original':
                    actual = 'identity_denied'
                elif case['key'] == 'committed':
                    actual = 'saved_response' if case['digest'] == 'same' else 'key_conflict'
                else:
                    actual = 'ordinary_admission_required' if case['ordinary'] == 'eligible' else 'ordinary_denied'
                self.assertEqual(actual, case['expected'])

    def test_source_admission_creation_and_reuse_require_current_ordinary_gate(self):
        for case in F['admission_operations']:
            with self.subTest(case['case_id']):
                if case['key'] == 'committed':
                    outcome = 'saved_response'
                elif case['ordinary'] != 'current':
                    outcome = 'ordinary_denied'
                else:
                    outcome = {'none': 'create_once', 'same': 'reuse_original',
                               'different': 'slot_conflict'}[case['same_slot']]
                self.assertEqual(outcome, case['expected'])

    def test_successor_rejects_lineage_and_producer_identity_mismatches(self):
        """Successor cases bind lineage and producer evidence to the request."""
        for case in F['successor_cases']:
            if case['kind'] not in ('lineage_or_producer_binding', 'synthetic_occurrence_identity'):
                continue
            with self.subTest(case['case_id']):
                snapshot = materialize(case)
                self.assertEqual(source_outcome(snapshot), case['expected'])

    def test_successor_requires_current_source_root_policy_for_new_admission(self):
        """Create and same-slot reuse need a currently writable source root."""
        for case in F['successor_cases']:
            if case['kind'] != 'admission_root_policy':
                continue
            with self.subTest(case['case_id']):
                snapshot = materialize(case)
                self.assertEqual(admission_operation_outcome(snapshot, case), case['expected'])

    def test_successor_occurrence_identity_limit_is_explicit(self):
        """Validate fixture pairs while leaving canonical production shape open."""
        self.assertEqual(F['successor_limits']['occurrence_identity'], 'shape_unresolved')
        identities = [case['case_id'] for case in F['successor_cases']]
        self.assertEqual((len(identities), len(set(identities))), (35, 35))
        old = {case['case_id'] for section in ('cases', 'histories', 'binding_cases',
               'trust_cases', 'replay_cases', 'registration_linkage', 'admission_operations')
               for case in F[section]}
        self.assertTrue(old.isdisjoint(identities))
        self.assertEqual(len(old), 86)
        self.assertEqual(len(old | set(identities)), 121)
        for case in F['successor_cases']:
            if case['kind'] == 'synthetic_occurrence_identity':
                with self.subTest(case['case_id']):
                    snapshot = materialize(case)
                    self.assertEqual(content_outcome(snapshot), 'pass')
                    self.assertEqual(source_outcome(snapshot), 'source_denied')

    def test_submission_unknown_recovery_requires_original_identity_and_current_gates(self):
        """Symbolically separate indeterminate, committed and proven-uncommitted outcomes."""
        cases = F['submission_unknown_cases']
        self.assertEqual((len(cases), len({case['case_id'] for case in cases})), (20, 20))
        for case in cases:
            with self.subTest(case['case_id']):
                self.assertEqual(submission_unknown_outcome(case), case['expected'])
        self.assertEqual(F['historical_case_counts']['pre_unknown_recovery'], 121)
        prior_ids = [case['case_id'] for section in
                     ('cases', 'histories', 'binding_cases', 'trust_cases', 'replay_cases',
                      'registration_linkage', 'admission_operations', 'successor_cases')
                     for case in F[section]]
        all_ids = prior_ids + [case['case_id'] for case in cases]
        self.assertEqual((len(prior_ids), len(cases), len(all_ids), len(set(all_ids))),
                         (121, 20, 141, 141))

    def test_early_source_witness_later_resolves_current_registration(self):
        for case in F['registration_linkage']:
            with self.subTest(case['case_id']):
                if not case['registration_required_now'] and not case['has_registration']:
                    valid = True
                else:
                    valid = (case['has_registration'] and case['slot_matches']
                             and case['current_trust'] == 'eligible')
                self.assertEqual(valid, case['expected'])

    def test_full_acceptance_and_real_root_contexts_stay_unexecuted(self):
        with io.StringIO(normalize_traceability_bytes((ROOT / 'docs/traceability.csv').read_bytes()).decode('utf-8')) as source:
            trace = list(csv.DictReader(source))
        self.assertEqual(len(trace), 42)
        self.assertTrue(all((row['status'], row['evidence']) == ('planned', 'not_run') for row in trace))
        self.assertEqual(len(F['runtime_contexts']), 7)
        self.assertTrue(all(context['status'] == 'planned/not_run' for context in F['runtime_contexts']))


if __name__ == '__main__':
    unittest.main()
