"""M0 synthetic-oracle consistency, not an incident reducer or business acceptance."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes, protected_input_bytes
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
ADR = '0021-safety-incident-admission-and-recovery.md'
FIXTURE = ROOT/'docs/test-fixtures/s3-safety-incident-v1.json'
F = json.loads(FIXTURE.read_text(encoding='utf-8'))
CASES = {c['case_id']: c for c in F['cases']}

def source(case):
    return {**F['baseline'], **case['input_changes']}

def qualified(s):
    # These are bounded synthetic service facts, never wire claims or live authorization.
    return (s['credential'] in ('valid_agent','valid_rotated_agent')
            and s['binding']=='exact_historical_chain')

def trusted(s):
    return s['risk']=='verified_new' and s['material']=='bounded_verifiable'

def new_committed_fact(s):
    return (s['operation']=='report' and qualified(s) and trusted(s)
            and s['risk_identity']=='new' and s['commit']=='committed')

class SafetyIncidentStaticSpecTests(unittest.TestCase):
    def test_frozen_synthetic_scope_and_trace(self):
        self.assertEqual(hashlib.sha256(FIXTURE.read_bytes()).hexdigest(), FIXTURE_SHA256)
        self.assertEqual(F['fixture_id'],'s3-safety-incident-v1')
        self.assertEqual(F['classification'],'synthetic_only')
        self.assertEqual(F['requirement_chain'],['REQ-EXEC-004','AC-EXEC-004-02','T-EXEC-004-02'])
        self.assertEqual(set(F['related_requirements']),
            {'REQ-EXEC-001','REQ-EXEC-003','REQ-EXEC-005','REQ-AGT-001','REQ-DATA-002','REQ-TEN-001'})
        self.assertIs(F['facts_are_verified_service_spec_symbols_not_wire_claims'],True)
        with io.StringIO(normalize_traceability_bytes((ROOT/'docs/traceability.csv').read_bytes()).decode('utf-8')) as h:
            rows=list(csv.DictReader(h))
        self.assertEqual(len(rows),42)
        self.assertTrue(all((r['status'],r['evidence'])==('planned','not_run') for r in rows))

    def test_fixed_matrix_shape_and_coverage(self):
        self.assertEqual(len(F['cases']),71)
        self.assertEqual(len(CASES),len(F['cases']))
        expected={'identity':13,'trust':7,'admission':10,'rejected_batch':8,'current_holder':6,
                  'claim_order':2,'idempotency':10,'recovery':6,'persistence':6,'retention':3}
        self.assertEqual({k:sum(c['category']==k for c in F['cases']) for k in expected},expected)
        self.assertEqual({c['category'] for c in F['cases']},set(expected))
        self.assertEqual(len({c['case_id'] for c in F['cases']}),71)
        for c in F['cases']:
            self.assertTrue(c['contract_rule'])
            self.assertLessEqual(set(c['input_changes']),set(F['baseline']))
            self.assertEqual(set(c),{'case_id','category','input_changes','contract_rule','expected'})
            self.assertIs(type(source(c)['current_barrier']),bool)

    def test_admission_classification_from_independent_input_facts(self):
        # Compare the fixed oracle to the specification predicates; no business API is run.
        for c in F['cases']:
            s=source(c)
            with self.subTest(c['case_id']):
                if not qualified(s):
                    disposition='reject'
                elif s['operation']=='query':
                    disposition='query'
                elif not trusted(s):
                    disposition='reject'
                elif s['commit'] in ('database_unavailable','rollback','crash_before_commit'):
                    disposition='commit_failed'
                elif s['commit']=='unknown':
                    disposition='commit_unknown'
                elif s['risk_identity']=='new':
                    disposition='record'
                elif s['key']=='same_content' and s['refusal_cache']!='reconstructed_after_safety_commit':
                    disposition='read_cache'
                else:
                    disposition='read_existing'
                self.assertEqual(c['expected']['disposition'],disposition)
                if s['risk_identity']=='same':
                    self.assertIn(s['incident_state'],('open','resolved'))

    def test_identity_and_untrusted_claims_never_write_or_read_foreign_safety(self):
        for c in F['cases']:
            s,e=source(c),c['expected']
            if not qualified(s) or (s['operation']=='report' and not trusted(s)):
                with self.subTest(c['case_id']):
                    self.assertEqual(e['disposition'],'reject')
                    self.assertFalse(e['durable_incident_confirmed'])
                    self.assertTrue(all(v==0 for v in e['deltas'].values()))
        self.assertEqual(source(CASES['revoked_before_cache'])['key'],'same_content')
        for binding in ('wrong_tenant','wrong_account','wrong_job','wrong_attempt','wrong_agent',
                        'current_token_not_historical_token','original_binding_missing'):
            self.assertEqual(CASES[binding]['expected']['disposition'],'reject')

    def test_resource_deltas_derived_without_using_expected_disposition(self):
        active={'original_running','new_leased','new_running','other_job_running','waiting_human'}
        unchanged={'original_confirmation_version','job_version','step_version','ordinary_watermark',
                   'ordinary_events','receipts','artifacts','fencing_token','attempts_started','retry_budget','new_attempts'}
        for c in F['cases']:
            s,e=source(c),c['expected']
            fresh=new_committed_fact(s)
            expected_delta={k:0 for k in unchanged}
            expected_delta.update(incident_records=int(fresh),account_safety_version=int(fresh),
                current_attempt_version=int(fresh and s['current_attempt'] in active and not s['current_barrier']))
            unknown=(qualified(s) and trusted(s) and s['operation']=='report' and s['commit']=='unknown')
            if unknown:
                for name in ('incident_records','account_safety_version','current_attempt_version'):
                    expected_delta[name]=None
            with self.subTest(c['case_id']):
                self.assertEqual(e['deltas'],expected_delta)
                for name,value in e['deltas'].items():
                    self.assertTrue(type(value) is int or (unknown and name in
                        ('incident_records','account_safety_version','current_attempt_version') and value is None))
                self.assertEqual(e['account_guard_after'],'unknown' if unknown else 'quarantined' if fresh else s['account_guard'])
                self.assertEqual(e['current_barrier_after'],
                    'unknown' if unknown else True if fresh and s['current_attempt'] in active else s['current_barrier'])

    def test_source_state_pairs_and_unknown_observation_are_possible(self):
        for c in F['cases']:
            s=source(c)
            with self.subTest(c['case_id']):
                if s['current_attempt']!='none':
                    self.assertIn(s['account_guard'],('held','quarantined'))
                if s['current_attempt']=='new_leased':
                    self.assertEqual(s['current_job'],'leased')
                if s['current_attempt']=='waiting_human':
                    self.assertEqual(s['current_job'],'waiting_human')
                if s['current_attempt']=='original_running':
                    self.assertEqual((s['original_attempt'],s['original_job'],s['current_job']),
                                     ('running','running','running'))
                if s['incident_state']=='open' or s['original_job']=='uncertain':
                    self.assertEqual(s['account_guard'],'quarantined')
        unknown=CASES['commit_outcome_unknown']['expected']
        self.assertIsNone(unknown['deltas']['incident_records'])
        self.assertEqual(unknown['account_guard_after'],'unknown')
        self.assertEqual(unknown['current_barrier_after'],'unknown')
        self.assertFalse(unknown['durable_incident_confirmed'])
        self.assertFalse(unknown['ordinary_rejection_confirmed'])

    def test_history_and_no_execution_cleanup_or_browser_stop_claim(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):
                e=c['expected']
                self.assertIs(e['agent_must_stop'],True)
                self.assertIs(e['history_unchanged'],True)
                for name in ('new_execution_authority','cleanup_authority','browser_stopped_proven',
                             'ordinary_request_accepted'):
                    self.assertIs(e[name],False)
        for name in ('expired_execution_lease','advanced_current_token','sealed_ledger',
                     'expired_confirmation_window','confirmed_attempt','uncertain_original','job_reconciled'):
            self.assertEqual(CASES[name]['expected']['disposition'],'record')

    def test_locked_current_holder_claim_order_and_cancellation_state(self):
        for name in ('barrier_new_leased','barrier_new_running','barrier_other_job_running',
                     'barrier_waiting_human','barrier_cancellation_job','claim_commits_first','active_original'):
            self.assertEqual(CASES[name]['expected']['deltas']['current_attempt_version'],1)
        self.assertEqual(CASES['existing_barrier_new_risk']['expected']['deltas']['current_attempt_version'],0)
        self.assertEqual(CASES['existing_barrier_new_risk']['expected']['deltas']['account_safety_version'],1)
        cancel=source(CASES['barrier_cancellation_job'])
        self.assertEqual((cancel['current_job'],cancel['current_attempt']),('cancel_requested','new_running'))
        first=CASES['incident_commits_first']['expected']
        self.assertEqual(first['deltas']['current_attempt_version'],0)
        self.assertEqual(first['account_guard_after'],'quarantined')
        for key in ('new_attempts','attempts_started','fencing_token','retry_budget'):
            self.assertEqual(first['deltas'][key],0)

    def test_original_batch_rollback_separate_safety_scope_and_refusal_cache(self):
        for c in F['cases']:
            s,e=source(c),c['expected']
            self.assertEqual(s['safety_key_scope'],'distinct_incident_operation')
            if s['outer_request'] not in ('not_applicable','valid','later_claim_blocked','cached_result'):
                self.assertEqual(s['ordinary_transaction'],'rolled_back_locks_released',c['case_id'])
            else:
                self.assertEqual(s['ordinary_transaction'],'not_started',c['case_id'])
            if s['outer_request'] not in ('not_applicable','valid','later_claim_blocked','cached_result'):
                durable=(qualified(s) and trusted(s) and s['commit'] not in
                         ('database_unavailable','rollback','unknown','crash_before_commit'))
                cache=s['refusal_cache'] in ('after_safety_commit','reconstructed_after_safety_commit')
                self.assertEqual(e['ordinary_rejection_confirmed'],durable and cache,c['case_id'])
                self.assertEqual(e['deltas']['ordinary_events'],0)
                expected_refusal_snapshot=(qualified(s) and trusted(s) and s['refusal_snapshot_persisted_with_safety']
                    and e['disposition'] in ('record','read_existing','read_cache'))
                self.assertEqual(e['refusal_snapshot_persisted'],expected_refusal_snapshot,c['case_id'])
                self.assertEqual(e['refusal_association_persisted'],expected_refusal_snapshot,c['case_id'])
                self.assertEqual(e['original_refusal_kind'],s['outer_request'] if e['ordinary_rejection_confirmed'] else None)
                self.assertIs(e['original_refusal_recomputed'],False)
                self.assertIs(e['original_cache_overwritten'],False)
                self.assertEqual(e['original_cache_after'],
                    'reconstructed_from_snapshot' if s['refusal_cache']=='reconstructed_after_safety_commit'
                    else s['original_cache'])
                if s['original_cache'].startswith('present_'):
                    self.assertNotEqual(s['refusal_cache'],'reconstructed_after_safety_commit')
                if s['refusal_cache']=='reconstructed_after_safety_commit':
                    self.assertEqual(s['original_cache'],'absent')
                    self.assertTrue(s['refusal_snapshot_persisted_with_safety'])
                    self.assertFalse(e['original_refusal_recomputed'])
        before=CASES['crash_before_commit']['expected']
        between=CASES['crash_after_safety_before_refusal_cache']['expected']
        replay=CASES['replay_after_safety_before_refusal_cache']['expected']
        self.assertFalse(before['durable_incident_confirmed'])
        self.assertTrue(between['durable_incident_confirmed'])
        self.assertFalse(between['ordinary_rejection_confirmed'])
        self.assertEqual(replay['deltas']['incident_records'],0)
        self.assertTrue(replay['ordinary_rejection_confirmed'])
        self.assertTrue(between['refusal_snapshot_persisted'])
        self.assertFalse(between['ordinary_rejection_confirmed'])
        self.assertTrue(replay['refusal_snapshot_persisted'])
        self.assertEqual(CASES['new_key_same_risk_refusal_association']['expected']['deltas']['incident_records'],0)

    def test_two_identities_and_resolved_old_fact_do_not_requarantine(self):
        for c in F['cases']:
            s,e=source(c),c['expected']
            if qualified(s) and trusted(s) and s['risk_identity']=='same':
                self.assertEqual(e['deltas']['incident_records'],0,c['case_id'])
                self.assertEqual(e['deltas']['account_safety_version'],0,c['case_id'])
                if s['incident_state']=='resolved':
                    self.assertEqual(e['account_guard_after'],s['account_guard'])
        for name in ('same_key_conflict_new_risk','cache_hit_independent_new_risk','new_risk_after_resolution'):
            self.assertEqual(CASES[name]['expected']['deltas']['incident_records'],1)
        self.assertEqual(source(CASES['same_key_conflict_new_risk'])['outer_request'],'idempotency_conflict')

    def test_recovery_observation_and_durable_claims(self):
        for c in F['cases']:
            s,e=source(c),c['expected']
            durable=(qualified(s) and ((s['operation']=='query' and s['query'] in ('registered','resolved'))
                or (s['operation']=='report' and trusted(s) and s['commit'] not in
                    ('database_unavailable','rollback','unknown','crash_before_commit'))))
            self.assertEqual(e['durable_incident_confirmed'],durable,c['case_id'])
            self.assertEqual(e['query_read_only'],s['operation']=='query')
            if s['operation']=='query':
                self.assertTrue(all(v==0 for v in e['deltas'].values()),c['case_id'])
        for observation in ('processing','not_found','unavailable','invisible'):
            self.assertFalse(CASES['query_'+observation]['expected']['durable_incident_confirmed'])
        self.assertEqual(CASES['retention_missing_new_risk']['expected']['disposition'],'record')
        self.assertEqual(CASES['binding_material_cleaned']['expected']['disposition'],'reject')

    def test_runtime_contexts_remain_unexecuted(self):
        contexts=F['context_only_cases']
        self.assertEqual(len(contexts),18)
        self.assertEqual(len({c['case_id'] for c in contexts}),18)
        self.assertTrue(all((c['status'],c['evidence'])==('planned','not_run') for c in contexts))
        self.assertTrue(all(c['expected_observation'] for c in contexts))
        for name in ('crash_before_commit','crash_after_safety_before_refusal','claim_first','incident_first',
                     'all_required_writes_atomic','authorized_reconciliation_race','browser_stop_delivery'):
            self.assertIn(name,{c['case_id'] for c in contexts})

    def test_main_specification_links_are_synchronized(self):
        for path in ('README.md','docs/01-requirements.md','docs/03-architecture.md',
                     'docs/04-domain-and-data.md','docs/05-workflow-spec.md','docs/06-security.md',
                     'docs/07-test-and-acceptance.md','docs/08-delivery-roadmap.md','docs/09-operations.md',
                     'docs/contracts/agent-protocol.md','docs/m0-review.md'):
            with self.subTest(path):
                self.assertIn(ADR,(ROOT/path).read_text(encoding='utf-8'))

    def test_business_wire_and_trace_inputs_stay_byte_identical(self):
        self.assertEqual(len(PROTECTED_INPUTS),36)
        for path,digest in PROTECTED_INPUTS.items():
            self.assertEqual(hashlib.sha256(protected_input_bytes(ROOT, path)).hexdigest(),digest,path)
        self.assertEqual({str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*.py')},
                         {p for p in PROTECTED_INPUTS if p.endswith('.py')})

FIXTURE_SHA256 = '5ddd2786baff87745ad848eac858bec78df93387aae8a623c811efec7db331fe'
PROTECTED_INPUTS ={'docs/contracts/openapi.json': '1a8e0ae70183d4c75be7746965750407b660238ec30bc80c3913479287b05e6f', 'docs/contracts/workflow.schema.json': '917318a766e3a5865fcec7c92597cf202772cd4f58d022b0df338adba79009bb', 'src/shadow_rpa/workflow/workflow.schema.json': '917318a766e3a5865fcec7c92597cf202772cd4f58d022b0df338adba79009bb', 'docs/traceability.csv': 'de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c', 'src/shadow_rpa/__init__.py': '39c4c3de235e8ea6bb10707c05142b7d49e0a6b560dbf60c21f421374bf22f4d', 'src/shadow_rpa/domain/__init__.py': 'ed94f6feac2bd4672692ccc82966b6654cd3170ea7f0721bab4a8cf90eb63f3b', 'src/shadow_rpa/domain/common.py': '5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de', 'src/shadow_rpa/domain/orders.py': '4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13', 'src/shadow_rpa/domain/products.py': '6a33ee816439ac622d6887cfb5efd8be7882b38d3b76b31817a45fc6e0c998e3', 'src/shadow_rpa/execution/__init__.py': '27ed8f8d11d27f482746aa64ac632943e05b3e544d19edcea9bc337cb820dd11', 'src/shadow_rpa/execution/persist_coverage.py': '51605bcf59e4cf96723f250217c237e875d4f29eebb3b5621e58af985cfba370', 'src/shadow_rpa/execution/event_sequence.py': '581d5e1ca081c9c27d65602877193ee4004e35be54839d7cbf78d372ce0a4091', 'src/shadow_rpa/execution/state_machine.py': '6873fbeb7d1fe92ebf4a0b7915ad0aa50a9e13d8e980893ff672a8b0e40e7f18', 'src/shadow_rpa/execution/step_batch.py': 'f945b69fe64e9b405cd6c9f9758363a87d1c0075610f4f489ee34c4a87a758a5', 'src/shadow_rpa/execution/step_event.py': 'd1917374d7d2f86bc29f5bf10143b0478bafa8a1bc57fef729814796509271e1', 'src/shadow_rpa/workflow/__init__.py': 'dd6cdc033c03ac3e253aaee594fa4f1a5eed3789c9b0e7f62c2fe50e99f67f45', 'src/shadow_rpa/workflow/validation.py': '8201519443b0aed0c69ee51812598fc76d89c08df6bf460b36f2e2dbd631551e', 'src/shadow_rpa/execution/non_empty.py': '0ec0fd9129012d040f164230def4d2930bc4c440aae6f6f10499cd5ef39bf04e', 'src/shadow_rpa/execution/persist_count.py': '1ccb924010934464839103a448e61a58e55812c429d017484fdd825f743a912e', 'src/shadow_rpa/execution/required_fields.py': '1688e95139e44277fa7df0d7cef75b625ff819ae49a6c730eb4f833a8b935929', 'src/shadow_rpa/execution/native_correspondence.py': '31e2d03ce12103b33e4792d116db7b1897eec74986a4e6147fd210050ef5e179', 'src/shadow_rpa/execution/synthetic_row.py': 'dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae', 'src/shadow_rpa/execution/synthetic_source.py': '9c31ac24a589cc95fdb7ed1e1a5b70bcd4b8036562e25954e18fa860c8a493c5', 'src/shadow_rpa/browser/__init__.py': 'fc329f355248f15d566d7bf0099a9f885ebd811f9faa98200d9fe38558b6aea2', 'src/shadow_rpa/browser/_faults.py': '68f5dc95de41f936e50f28956046487df6042646deb51e385a9743c5b8349edb', 'src/shadow_rpa/browser/_fixture.py': '670444b306d767bc378a479d570beece2e211cbabda93e19d9e3df3aec4b51f1', 'src/shadow_rpa/browser/_network.py': '195145f8b967df34dde9d23f5e5c517bb41824a420189b0b860e9a78278a60e2', 'src/shadow_rpa/browser/boundary.py': 'bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe', 'src/shadow_rpa/collection/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/collection/bounded.py': '062f55d4a9bb0b6d133fb489763f30df4f3d7aaa6f716a0d3a4ba8e00bc4bcb9', 'src/shadow_rpa/control/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/control/ingestion.py': '53506d5a56b7c058cbdfcedb68ac0d1087196f411f104d13b0bd9b2c28f461ed', 'src/shadow_rpa/control/mysql_store.py': '3a0a737c8805241f9e7196cd99709c3d0b4bd6e1bfffd9aa772548a7a840c56e', 'src/shadow_rpa/control/migrations.py': 'ad0b25f898b050770183776f8356d5d141510abb16582c5ebdd5772733750fee', 'src/shadow_rpa/cli/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/cli/main.py': 'd220a065c6173dea1964d2e99a64833d73dd354eba2f70e7b9e3da6ec5ab1e5a'}

if __name__=='__main__':
    unittest.main()
