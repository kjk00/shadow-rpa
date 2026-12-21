"""S3.7 synthetic static oracle checks, never a service reducer or business TDD."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes, protected_input_bytes
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[2]
FIXTURE=ROOT/'docs/test-fixtures/s3-rejected-batch-stop-v1.json'
F=json.loads(FIXTURE.read_text(encoding='utf-8'))
CASES={c['case_id']:c for c in F['cases']}
ACTIVE={'running','waiting_human'}
CLOSED={'failed','uncertain','succeeded','cancelled'}

def source(c):
    return {**F['baseline'],**c['input_changes']}

def qualified(s):
    return s['credential'] in ('valid_agent','valid_rotated_agent') and s['historical_binding']=='exact'

def candidate(s):
    return (s['candidate_context']=='verified_T1' and s['original_structure']=='valid'
        and s['original_admission']=='valid' and s['original_identity_sequence']=='valid'
        and s['prefix'] in ('legal_failed_before_first_invalid','legal_active_cancelled_before_first_invalid')
        and s['evidence']=='independent_verified_same_result'
        and s['execution_start'] in ('committed_start','independently_verified_real_start'))

def coherent_active(s):
    return (s['original_attempt'] in ACTIVE
        and s['original_job'] in (s['original_attempt'],'cancel_requested')
        and s['current_holder']=='original' and s['token_binding']=='exact'
        and (s['account_guard']=='held' or (s['account_guard']=='quarantined' and s['existing_incident_barrier'])))

def derive(c):
    s=source(c);d=dict(F['zero_deltas'])
    e=dict(disposition='reject',deltas=d,stop_required_after=s['stop_required'],
        stop_generation_after=s['stop_generation'],receipt_commit_confirmed=False,
        receipt_snapshot_outcome=None,stop_barrier_commit_confirmed=False,
        refusal_snapshot_confirmed=False,ordinary_cache_confirmed=False,ordinary_refusal_after=None,
        stop_transport_response='no_receipt_response',
        cache_outcome='no_new_cache',independent_risk_handoff_required=False,
        agent_must_stop=True,ordinary_request_accepted=False,new_execution_authority=False,
        closure_authority=False,cleanup_authority=False,browser_stopped_proven=False,
        external_result_settled_proven=False,history_unchanged=True)
    e['ordinary_snapshot_after']=dict(job=s['original_job'],attempt=s['original_attempt'],watermark=s['t2_watermark'],step_state=s['t2_step_state'],step_version=s['t2_step_version'],started_marker=s['t2_started_marker'])
    if not qualified(s):return e
    if s['operation']=='query':
        e.update(disposition='query',stop_transport_response='query_only')
        found=s['receipt_exists'] and s['query_observation']=='committed'
        if found:
            e.update(receipt_commit_confirmed=True,receipt_snapshot_outcome=s['saved_receipt_outcome'],
                stop_barrier_commit_confirmed=s['saved_receipt_outcome']=='stop_recorded',
                refusal_snapshot_confirmed=True,ordinary_refusal_after=s['original_refusal'],
                ordinary_cache_confirmed=s['cache']=='written_from_saved_snapshot',
                cache_outcome='query_receipt_original_key_conflict' if s['request_association']=='digest_conflict' else 'query_receipt_and_cache' if s['cache']=='written_from_saved_snapshot' else 'query_receipt_cache_pending')
        else:e['cache_outcome']='query_'+s['query_observation']
        return e
    if s['risk'] in ('verified_unknown','verified_contradiction','verified_new_risk'):
        e.update(disposition='independent_risk_handoff',independent_risk_handoff_required=True)
        return e
    if not candidate(s):return e
    existing=s['fact_identity']=='same' and s['receipt_exists']
    if not existing and not coherent_active(s) and s['original_attempt'] not in CLOSED:
        e['disposition']='reconciliation_required';return e
    mutates=(not existing or s['request_association']=='new')
    if mutates and s['commit'] in ('database_unavailable','rollback','crash_before_commit'):
        e['disposition']='commit_failed';return e
    if mutates and s['commit']=='unknown':
        e.update(disposition='commit_unknown',stop_required_after='unknown',stop_generation_after='unknown')
        for k in ('stop_receipts','receipt_candidate_associations','original_key_recovery_index','original_attempt_version'):d[k]=None
        return e
    if existing:outcome=s['saved_receipt_outcome'];e['disposition']='read_existing'
    elif s['original_attempt'] in CLOSED:outcome='already_closed';e['disposition']='already_closed'
    else:outcome='stop_recorded';e['disposition']='stop_recorded'
    d['stop_receipts']=int(not existing)
    d['receipt_candidate_associations']=int(s['request_association']!='same')
    d['original_key_recovery_index']=int(s['request_association']=='new')
    if not existing and coherent_active(s) and not s['stop_required']:
        d['original_attempt_version']=1;e['stop_required_after']=True
        e['stop_generation_after']=s['stop_generation'] or 'new-generation'
    association=s['request_association']!='digest_conflict'
    e.update(receipt_commit_confirmed=True,receipt_snapshot_outcome=outcome,
        stop_barrier_commit_confirmed=outcome=='stop_recorded',refusal_snapshot_confirmed=True,
        ordinary_refusal_after=s['original_refusal'],
        stop_transport_response='preserve_stop_key_conflict' if s['transport_key']=='different_content' else 'current_receipt_response')
    if s['cache']=='original_immutable_response_wins':
        e.update(ordinary_cache_confirmed=True,cache_outcome='preserve_original_response')
    elif s['cache']=='conflicting_digest_wins':
        e.update(ordinary_cache_confirmed=True,cache_outcome='preserve_key_conflict')
    elif not association:e['cache_outcome']='preserve_association_conflict'
    elif s['cache'] in ('written_from_saved_snapshot','reconstructed_from_saved_snapshot'):
        e.update(ordinary_cache_confirmed=True,cache_outcome='saved_original_refusal')
    else:e['cache_outcome']='pending_separate_transaction'
    return e

class RejectedBatchStopStaticSpecTests(unittest.TestCase):
    def test_frozen_fixture_requirement_chain_and_static_only(self):
        self.assertEqual(hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),FIXTURE_SHA256)
        self.assertEqual(F['fixture_id'],'s3-rejected-batch-stop-v1')
        self.assertEqual(F['classification'],'synthetic_only')
        self.assertEqual(F['requirement_chain'],['REQ-EXEC-001','AC-EXEC-001-01','T-EXEC-001-01'])
        self.assertTrue(F['facts_are_verified_service_spec_symbols_not_wire_claims'])
        self.assertTrue(F['candidate_T1_and_current_T2_are_distinct'])
        self.assertTrue(F['error_labels_are_not_wire_codes'])
        self.assertEqual(len(CASES),105);self.assertEqual(len(F['cases']),105)

    def test_all_explicit_oracles_from_independent_service_fact_predicates(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):self.assertEqual(derive(c),c['expected'])

    def test_matrix_shape_and_source_domains(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):
                self.assertEqual(set(c),{'case_id','category','input_changes','contract_rule','expected'})
                self.assertLessEqual(set(c['input_changes']),set(F['baseline']))
                self.assertTrue(c['contract_rule'])
                self.assertIs(type(source(c)['stop_required']),bool)
                self.assertIs(type(source(c)['existing_incident_barrier']),bool)
                if source(c)['stop_required']:self.assertIsNotNone(source(c)['stop_generation'])

    def test_minimal_T1_trigger_excludes_earlier_errors_and_late_material(self):
        negatives=[c for c in F['cases'] if c['category']=='trigger_rejection']
        self.assertEqual(len(negatives),26)
        for c in negatives:
            self.assertFalse(candidate(source(c)));self.assertEqual(c['expected']['disposition'],'reject')
            self.assertEqual(c['expected']['deltas'],F['zero_deltas'])
        for name in ('known_failed_prefix','known_active_cancelled_prefix','started_in_rolled_back_prefix_has_independent_execution_binding'):
            self.assertTrue(candidate(source(CASES[name])))
        self.assertFalse(candidate(source(CASES['rolled_back_start_is_not_durable_start_evidence'])))

    def test_current_auth_and_historical_binding_precede_cache_query(self):
        for c in F['cases']:
            if not qualified(source(c)):
                self.assertEqual(c['expected']['disposition'],'reject');self.assertEqual(c['expected']['deltas'],F['zero_deltas'])
        self.assertEqual(CASES['rotated_valid_original_subject']['expected']['disposition'],'stop_recorded')
        for n in ('revoked_before_existing_receipt_replay','revoked_before_query'):
            self.assertEqual(CASES[n]['expected']['disposition'],'reject')

    def test_failed_cancelled_and_cancel_command_do_not_create_public_outcomes(self):
        for name in ('known_failed_prefix','known_active_cancelled_prefix','waiting_failed_keeps_public_source','waiting_active_cancelled_keeps_source','cancel_command_still_first_stop_write','cancel_waiting_source_still_first_stop_write'):
            d=CASES[name]['expected']['deltas'];self.assertEqual(d['original_attempt_version'],1)
            for key in ('job_version','step_version','cancel_commands','ordinary_events','ordinary_watermark','account_version'):self.assertEqual(d[key],0)
        for c in F['cases']:self.assertFalse(c['expected']['closure_authority'])

    def test_T2_expired_lease_is_stop_only_and_quarantine_preserves_existing_risk(self):
        e=CASES['lease_expired_between_T1_and_T2']['expected'];self.assertEqual(e['deltas']['original_attempt_version'],1)
        for name in ('incident_won_T2_same_old_binding_preserved','incident_won_T2_same_old_binding_existing_stop'):
            s,e=source(CASES[name]),CASES[name]['expected'];self.assertEqual(s['account_guard'],'quarantined')
            self.assertEqual((e['deltas']['account_version'],e['deltas']['incidents']),(0,0))
        self.assertEqual(CASES['incident_won_T2_same_old_binding_existing_stop']['expected']['deltas']['original_attempt_version'],0)

    def test_closed_original_and_new_holder_are_distinct_from_invalid_active_holder(self):
        for c in F['cases']:
            s,e=source(c),c['expected']
            if e['disposition']=='already_closed':
                self.assertIn(s['original_attempt'],CLOSED);self.assertEqual(e['deltas']['original_attempt_version'],0)
                self.assertEqual(e['receipt_snapshot_outcome'],'already_closed')
            if c['category']=='state_rejection':self.assertEqual(e['disposition'],'reconciliation_required')
            self.assertEqual(e['deltas']['current_new_attempt_version'],0)
        self.assertEqual(source(CASES['closed_original_new_holder_untouched'])['current_holder'],'new_running')
        self.assertEqual(CASES['active_original_inconsistent_holder_new_running']['expected']['deltas'],F['zero_deltas'])

    def test_verified_unknown_and_contradiction_require_ADR21_without_faking_execution(self):
        for c in F['cases']:
            s,e=source(c),c['expected']
            if s['risk'].startswith('verified_') and qualified(s):
                self.assertEqual(e['disposition'],'independent_risk_handoff');self.assertTrue(e['independent_risk_handoff_required'])
                self.assertEqual(e['deltas'],F['zero_deltas']);self.assertFalse(e['receipt_commit_confirmed'])
        self.assertFalse(CASES['unverified_risk_does_not_fake_incident']['expected']['independent_risk_handoff_required'])

    def test_fact_dedupe_and_new_original_request_association_are_separate(self):
        for n in ('same_fact_same_key','same_fact_new_key'):
            self.assertEqual(CASES[n]['expected']['deltas'],F['zero_deltas'])
        d=CASES['same_fact_new_qualified_original_request_adds_association']['expected']['deltas']
        self.assertEqual((d['stop_receipts'],d['original_key_recovery_index'],d['original_attempt_version']),(0,1,0))
        d=CASES['new_fact_existing_stop_new_receipt_only']['expected']['deltas']
        self.assertEqual((d['stop_receipts'],d['original_key_recovery_index'],d['original_attempt_version']),(1,1,0))
        self.assertEqual(CASES['existing_stop_same_generation_no_attempt_increment']['expected']['stop_generation_after'],'old-generation')

    def test_original_snapshot_never_recomputed_from_current_closed_state(self):
        e=CASES['same_fact_terminal_tombstone_no_reisolation']['expected']
        self.assertEqual(e['receipt_snapshot_outcome'],'stop_recorded')
        self.assertEqual(source(CASES['same_fact_terminal_tombstone_no_reisolation'])['original_attempt'],'failed')
        e=CASES['already_closed_receipt_replays_its_original_snapshot']['expected']
        self.assertEqual(e['receipt_snapshot_outcome'],'already_closed')
        self.assertEqual(CASES['T2_state_does_not_replace_original_refusal']['expected']['ordinary_refusal_after'],'original_step_order_rejection')

    def test_rolled_back_wait_resume_start_never_become_authoritative_history(self):
        c=CASES['scratch_resumed_failed_does_not_rewrite_authoritative_wait']
        s,e=source(c),c['expected']
        self.assertEqual(s['t1_scratch_sequence'],['step.resumed','step.failed','invalid.pending_cleanup'])
        self.assertEqual(e['ordinary_snapshot_after'],dict(job='waiting_human',attempt='waiting_human',watermark=3,step_state='waiting_human',step_version=2,started_marker=True))
        self.assertEqual((e['deltas']['step_version'],e['deltas']['job_version'],e['deltas']['ordinary_watermark']),(0,0,0))
        for name in ('started_in_rolled_back_prefix_has_independent_execution_binding','rolled_back_start_is_not_durable_start_evidence'):
            e=CASES[name]['expected'];self.assertEqual(e['ordinary_snapshot_after']['step_state'],'pending')
            self.assertFalse(e['ordinary_snapshot_after']['started_marker'])
            self.assertEqual(e['ordinary_snapshot_after']['watermark'],1)
        self.assertEqual(CASES['started_in_rolled_back_prefix_has_independent_execution_binding']['expected']['deltas']['original_attempt_version'],1)
        self.assertEqual(CASES['rolled_back_start_is_not_durable_start_evidence']['expected']['deltas']['original_attempt_version'],0)

    def test_T1_T2_lifecycle_and_step_histories_are_explainable(self):
        self.assertEqual(F['fixed_workflow_steps'],['a'])
        for c in F['cases']:
            s=source(c)
            if c['category']=='state_rejection':continue
            with self.subTest(c['case_id']):
                for prefix in ('t1','t2'):
                    history=s[prefix+'_history'];state='pending';version=0
                    self.assertEqual([e['sequence'] for e in history],list(range(1,len(history)+1)))
                    self.assertEqual(history[0]['type'],'attempt.started')
                    self.assertEqual(sum(e['type']=='attempt.started' for e in history),1)
                    for event in history:
                        if event['type'].startswith('step.'):
                            self.assertEqual(event['step_id'],'a')
                            target=event['type'][5:]
                            self.assertIn((state,target),{('pending','started'),('running','waiting_human'),('running','succeeded'),('running','cancelled')})
                            state='running' if target=='started' else target;version+=1
                    self.assertEqual(len(history),s[prefix+'_watermark'])
                    self.assertEqual((state,version),(s[prefix+'_step_state'],s[prefix+'_step_version']))
                    self.assertEqual(any(e['type']=='step.started' for e in history),s[prefix+'_started_marker'])
                if s['t1_authoritative_attempt']=='waiting_human':self.assertEqual(s['t1_step_state'],'waiting_human')
                if s['original_attempt']=='waiting_human':
                    self.assertEqual(s['t2_step_state'],'waiting_human')
                    self.assertGreaterEqual(s['t2_step_version'],2)
                    self.assertGreaterEqual(s['t2_watermark'],3)
                if s['original_attempt'] in ('failed','uncertain'):
                    self.assertGreaterEqual(s['t2_watermark'],3)
                    self.assertEqual(s['t2_history'][-1]['type'],'attempt.'+s['original_attempt'])
                if s['original_attempt'] in ('succeeded','cancelled'):
                    self.assertEqual(s['t2_step_state'],s['original_attempt'])
                    self.assertGreaterEqual(s['t2_step_version'],2)
                    self.assertGreaterEqual(s['t2_watermark'],3)
                    self.assertEqual(s['t2_closure_source'],'complete.'+s['original_attempt'])
                    if s['original_attempt']=='cancelled':self.assertTrue(s['cancel_command'])
                if s['current_holder']=='new_running':self.assertEqual(s['original_job'],'running')
                if s['original_attempt']=='uncertain':
                    self.assertEqual((s['account_guard'],s['current_holder'],s['account_bound_attempt']),('quarantined','original_historical','original'))
                    self.assertFalse(s['existing_incident_barrier'])
                elif s['original_attempt'] in CLOSED and s['current_holder']=='none':
                    self.assertEqual((s['account_guard'],s['account_bound_attempt']),('released','none'))
                if s['current_holder'] in ('new_running','other_job_leased'):
                    self.assertEqual((s['account_guard'],s['token_binding'],s['account_bound_attempt']),('held','advanced','new'))
                if candidate(s):
                    scratch=s['t1_scratch_sequence'];first_invalid=next(i for i,t in enumerate(scratch) if t.startswith('invalid.'))
                    required='step.failed' if s['prefix']=='legal_failed_before_first_invalid' else 'step.cancelled'
                    self.assertIn(required,scratch[:first_invalid])
                    state=s['t1_step_state']
                    for kind in scratch[:first_invalid]:
                        target=kind[5:]
                        self.assertIn((state,target),{('pending','started'),('waiting_human','resumed'),('running','failed'),('waiting_human','failed'),('running','cancelled'),('waiting_human','cancelled')})
                        state='running' if target in ('started','resumed') else target

    def test_digest_and_cache_competitors_cannot_overwrite_immutable_originals(self):
        for n in ('T1_qualified_then_different_digest_cache_wins_race','T1_qualified_then_different_digest_association_exists'):
            e=CASES[n]['expected'];self.assertEqual(e['deltas']['stop_receipts'],1)
            self.assertEqual(e['deltas']['original_key_recovery_index'],0);self.assertTrue(e['refusal_snapshot_confirmed'])
            self.assertEqual(e['deltas']['receipt_candidate_associations'],1)
            self.assertEqual(e['ordinary_refusal_after'],'projection')
        self.assertEqual(CASES['T1_qualified_then_original_cache_wins_race']['expected']['cache_outcome'],'preserve_original_response')
        for n in ('independent_stop_key_conflict_new_fact_preserves_old_stop_response','independent_stop_key_conflict_same_fact_preserves_old_stop_response'):
            e=CASES[n]['expected'];self.assertEqual(e['stop_transport_response'],'preserve_stop_key_conflict')
            self.assertTrue(e['receipt_commit_confirmed'])
        q=CASES['query_conflicting_original_key_still_reads_own_receipt_snapshot']['expected']
        self.assertTrue(q['refusal_snapshot_confirmed']);self.assertEqual(q['cache_outcome'],'query_receipt_original_key_conflict')
        self.assertEqual(q['deltas']['original_key_recovery_index'],0)

    def test_commit_failure_unknown_and_post_commit_crashes_are_distinct(self):
        for c in F['cases']:
            if c['category']=='transaction':
                e=c['expected'];self.assertFalse(e['receipt_commit_confirmed']);self.assertFalse(e['refusal_snapshot_confirmed'])
                if e['disposition']=='commit_unknown':
                    self.assertIsNone(e['deltas']['original_attempt_version']);self.assertEqual(e['stop_required_after'],'unknown')
                else:self.assertEqual(e['deltas'],F['zero_deltas'])
        for n in ('response_lost_after_stop_commit_before_cache','crash_after_stop_commit_before_cache'):
            e=CASES[n]['expected'];self.assertTrue(e['receipt_commit_confirmed']);self.assertTrue(e['refusal_snapshot_confirmed']);self.assertFalse(e['ordinary_cache_confirmed'])

    def test_queries_and_recovery_never_imply_current_execution_or_browser_stopped(self):
        for c in F['cases']:
            e=c['expected'];self.assertTrue(e['agent_must_stop']);self.assertTrue(e['history_unchanged'])
            for k in ('ordinary_request_accepted','new_execution_authority','closure_authority','cleanup_authority','browser_stopped_proven','external_result_settled_proven'):self.assertFalse(e[k])
            if source(c)['operation']=='query':self.assertEqual(e['deltas'],F['zero_deltas'])
        self.assertFalse(CASES['query_not_found']['expected']['receipt_commit_confirmed'])
        self.assertTrue(CASES['query_committed']['expected']['receipt_commit_confirmed'])
        self.assertFalse(CASES['query_committed']['expected']['ordinary_cache_confirmed'])

    def test_all_unrelated_resources_are_zero_and_trace_runtime_contexts_stay_planned(self):
        changed={'stop_receipts','receipt_candidate_associations','original_key_recovery_index','original_attempt_version'}
        for c in F['cases']:
            for k,v in c['expected']['deltas'].items():
                if k not in changed:self.assertEqual(v,0,(c['case_id'],k))
        self.assertEqual(len(F['context_only_cases']),24)
        self.assertTrue(all((x['status'],x['evidence'])==('planned','not_run') for x in F['context_only_cases']))
        with io.StringIO(normalize_traceability_bytes((ROOT/'docs/traceability.csv').read_bytes()).decode('utf-8')) as h:rows=list(csv.DictReader(h))
        self.assertEqual(len(rows),42);self.assertTrue(all((x['status'],x['evidence'])==('planned','not_run') for x in rows))

    def test_ADR_crosslinks_protected_inputs_and_implementation_gates(self):
        name='0024-rejected-batch-stop-and-recovery.md'
        adr=(ROOT/'docs/adr'/name).read_text(encoding='utf-8')
        for phrase in ('首个语义非法项之前','两事务不原子','不重算原拒因','active step.cancelled不是KNOWN失败','未提交active步骤','保留同一原attempt/token所有权绑定'):
            self.assertIn(phrase,adr)
        for p in ('README.md','docs/01-requirements.md','docs/03-architecture.md','docs/04-domain-and-data.md','docs/05-workflow-spec.md','docs/06-security.md','docs/07-test-and-acceptance.md','docs/08-delivery-roadmap.md','docs/09-operations.md','docs/contracts/agent-protocol.md','docs/m0-review.md'):
            self.assertIn(name,(ROOT/p).read_text(encoding='utf-8'),p)
        for p,h in PROTECTED_INPUTS.items():self.assertEqual(hashlib.sha256(protected_input_bytes(ROOT, p)).hexdigest(),h,p)
        paths={str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        self.assertEqual(paths,{p for p in PROTECTED_INPUTS if p.startswith('src/')})


FIXTURE_SHA256='3b172aaa351327506751b570da484c38c781c857048b630134816452e1089ee7'
PROTECTED_INPUTS={'docs/contracts/openapi.json': '484b8b7c2e09ccf4fdeaa0cfa558ca4b7f8176bc478b1efa5a2e83f2e5aba4a7', 'docs/contracts/workflow.schema.json': '917318a766e3a5865fcec7c92597cf202772cd4f58d022b0df338adba79009bb', 'src/shadow_rpa/workflow/workflow.schema.json': '917318a766e3a5865fcec7c92597cf202772cd4f58d022b0df338adba79009bb', 'docs/contracts/examples/collection.workflow.json': '3f09b1264f72e9113b31d1dd1ac8d50b01b3d5388662626f2dc4d5d8e9f412b6', 'docs/traceability.csv': 'de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c', 'src/shadow_rpa/__init__.py': '39c4c3de235e8ea6bb10707c05142b7d49e0a6b560dbf60c21f421374bf22f4d', 'src/shadow_rpa/domain/__init__.py': 'ed94f6feac2bd4672692ccc82966b6654cd3170ea7f0721bab4a8cf90eb63f3b', 'src/shadow_rpa/domain/common.py': '5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de', 'src/shadow_rpa/domain/orders.py': '4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13', 'src/shadow_rpa/domain/products.py': '6a33ee816439ac622d6887cfb5efd8be7882b38d3b76b31817a45fc6e0c998e3', 'src/shadow_rpa/execution/__init__.py': '27ed8f8d11d27f482746aa64ac632943e05b3e544d19edcea9bc337cb820dd11', 'src/shadow_rpa/execution/persist_coverage.py': '51605bcf59e4cf96723f250217c237e875d4f29eebb3b5621e58af985cfba370', 'src/shadow_rpa/execution/event_sequence.py': '581d5e1ca081c9c27d65602877193ee4004e35be54839d7cbf78d372ce0a4091', 'src/shadow_rpa/execution/state_machine.py': '6873fbeb7d1fe92ebf4a0b7915ad0aa50a9e13d8e980893ff672a8b0e40e7f18', 'src/shadow_rpa/execution/step_batch.py': 'f945b69fe64e9b405cd6c9f9758363a87d1c0075610f4f489ee34c4a87a758a5', 'src/shadow_rpa/execution/step_event.py': 'd1917374d7d2f86bc29f5bf10143b0478bafa8a1bc57fef729814796509271e1', 'src/shadow_rpa/workflow/__init__.py': 'dd6cdc033c03ac3e253aaee594fa4f1a5eed3789c9b0e7f62c2fe50e99f67f45', 'src/shadow_rpa/workflow/validation.py': '8201519443b0aed0c69ee51812598fc76d89c08df6bf460b36f2e2dbd631551e', 'docs/adr/0011-step-event-projection.md': '972e0efb1af2368267f34aae6aa4e9eba2660bf5a4f46b4f112896caad35df63', 'docs/adr/0012-execution-lifecycle-decisions.md': '2a0b7855a9799a3786424b9d6c01de56bd6184d985641c0e0db977c6bd931c92', 'docs/adr/0014-step-batch-projection.md': '147db39aa81b178d5aee06f181aa36a01128d1d0eafebf24ced910f1b9bf7f7a', 'docs/adr/0019-attempt-event-and-retry-matrix.md': '014d3e32ae29d9ad19b975bb2e5c55d32f95436911358d46da94ea381bc94459', 'docs/adr/0020-terminal-attempt-confirmation.md': '8efa7a49d8ba224e8e5c5181a5b1cf78f07f6db7021a8d1b09085803d3a3697b', 'docs/adr/0021-safety-incident-admission-and-recovery.md': 'b02652c46020b36362951e378e1750a1e861379d197c03cf58097f66b34b4974', 'docs/adr/0022-terminal-attempt-cleanup.md': '4b8438b18ed6abcd8b19463b930bd38877c4f5039d88dc7e00e134a19e58ccd8', 'docs/adr/0023-step-service-state-linkage.md': '60babbed4904c896546c92bba59a4411123e786546f41a6b0e8107f859a145ef', 'src/shadow_rpa/execution/non_empty.py': '0ec0fd9129012d040f164230def4d2930bc4c440aae6f6f10499cd5ef39bf04e', 'src/shadow_rpa/execution/persist_count.py': '1ccb924010934464839103a448e61a58e55812c429d017484fdd825f743a912e', 'src/shadow_rpa/execution/required_fields.py': '1688e95139e44277fa7df0d7cef75b625ff819ae49a6c730eb4f833a8b935929', 'src/shadow_rpa/execution/native_correspondence.py': '31e2d03ce12103b33e4792d116db7b1897eec74986a4e6147fd210050ef5e179', 'src/shadow_rpa/execution/synthetic_row.py': 'dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae', 'src/shadow_rpa/execution/synthetic_source.py': '9c31ac24a589cc95fdb7ed1e1a5b70bcd4b8036562e25954e18fa860c8a493c5', 'src/shadow_rpa/browser/__init__.py': 'fc329f355248f15d566d7bf0099a9f885ebd811f9faa98200d9fe38558b6aea2', 'src/shadow_rpa/browser/_faults.py': '68f5dc95de41f936e50f28956046487df6042646deb51e385a9743c5b8349edb', 'src/shadow_rpa/browser/_fixture.py': '670444b306d767bc378a479d570beece2e211cbabda93e19d9e3df3aec4b51f1', 'src/shadow_rpa/browser/_network.py': '195145f8b967df34dde9d23f5e5c517bb41824a420189b0b860e9a78278a60e2', 'src/shadow_rpa/browser/boundary.py': 'bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe', 'src/shadow_rpa/collection/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/collection/bounded.py': '062f55d4a9bb0b6d133fb489763f30df4f3d7aaa6f716a0d3a4ba8e00bc4bcb9', 'src/shadow_rpa/control/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/control/ingestion.py': '53506d5a56b7c058cbdfcedb68ac0d1087196f411f104d13b0bd9b2c28f461ed', 'src/shadow_rpa/control/mysql_store.py': '3a0a737c8805241f9e7196cd99709c3d0b4bd6e1bfffd9aa772548a7a840c56e', 'src/shadow_rpa/control/migrations.py': 'ad0b25f898b050770183776f8356d5d141510abb16582c5ebdd5772733750fee', 'src/shadow_rpa/cli/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/cli/main.py': 'd220a065c6173dea1964d2e99a64833d73dd354eba2f70e7b9e3da6ec5ab1e5a'}
