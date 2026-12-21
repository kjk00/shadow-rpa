"""Author fixed S3.7 synthetic vectors; expected deltas are explicitly selected."""
import copy
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
BASE=dict(operation='submit',credential='valid_agent',historical_binding='exact',
    candidate_context='verified_T1',original_structure='valid',original_admission='valid',original_identity_sequence='valid',
    prefix='legal_failed_before_first_invalid',evidence='independent_verified_same_result',
    execution_start='committed_start',risk='none',original_attempt='running',original_job='running',
    historical_role='original',current_holder='original',token_binding='exact',account_guard='held',existing_incident_barrier=False,lease_at_stop='valid',stop_required=False,
    stop_generation=None,cancel_command=False,fact_identity='new',request_association='new',
    transport_key='new',receipt_exists=False,receipt_lifecycle='open',saved_receipt_outcome='stop_recorded',commit='committed',
    cache='not_written',query_observation='committed',original_refusal='projection',
    t1_authoritative_job='running',t1_authoritative_attempt='running',t1_watermark=2,
    t1_step_state='running',t1_step_version=1,t1_started_marker=True,
    t1_scratch_sequence=['step.failed','invalid.step.started'],
    t2_watermark=2,t2_step_state='running',t2_step_version=1,t2_started_marker=True,
    t2_closure_source='none',t1_history=[],t2_history=[],account_bound_attempt='original')
ZERO={k:0 for k in ('stop_receipts','receipt_candidate_associations','original_key_recovery_index','original_attempt_version',
    'job_version','step_version','account_version','current_new_attempt_version','ordinary_events',
    'ordinary_watermark','receipts','artifacts','fencing_token','attempts_started','new_attempts',
    'cancel_commands','incidents','confirmation_metadata','cleanup_qualifications')}

def expected(disposition='stop_recorded',**changes):
    d=dict(ZERO)
    if disposition=='stop_recorded':d.update(stop_receipts=1,receipt_candidate_associations=1,original_key_recovery_index=1,original_attempt_version=1)
    e=dict(disposition=disposition,deltas=d,stop_required_after=True,stop_generation_after='new-generation',
        receipt_commit_confirmed=True,receipt_snapshot_outcome='stop_recorded',stop_barrier_commit_confirmed=True,
        refusal_snapshot_confirmed=True,ordinary_cache_confirmed=False,
        stop_transport_response='current_receipt_response',
        ordinary_refusal_after='projection',cache_outcome='pending_separate_transaction',
        independent_risk_handoff_required=False,agent_must_stop=True,
        ordinary_request_accepted=False,new_execution_authority=False,
        closure_authority=False,cleanup_authority=False,browser_stopped_proven=False,
        external_result_settled_proven=False,history_unchanged=True)
    e['ordinary_snapshot_after']=dict(job='running',attempt='running',watermark=2,step_state='running',step_version=1,started_marker=True)
    if disposition=='already_closed':e['receipt_snapshot_outcome']='already_closed'
    e.update(changes);return e

CASES=[]
def add(name,category,changes=None,oracle=None,rule='ADR24'):
    changes=changes or {};oracle=oracle or expected()
    if changes.get('prefix')=='legal_active_cancelled_before_first_invalid':
        changes['t1_scratch_sequence']=['step.cancelled','invalid.step.started']
    # Select explicitly bounded single-step history contexts, never derive business behavior.
    if changes.get('original_attempt')=='waiting_human' and category!='state_rejection':
        wait=dict(t1_authoritative_job='waiting_human',t1_authoritative_attempt='waiting_human',t1_watermark=3,t1_step_state='waiting_human',t1_step_version=2,t2_watermark=3,t2_step_state='waiting_human',t2_step_version=2)
        wait.update(changes);changes=wait
    if changes.get('original_attempt') in ('failed','uncertain'):
        changes=dict(t2_watermark=3,t2_closure_source='attempt.'+changes['original_attempt'],**changes)
        if changes.get('current_holder')=='new_running':changes['original_job']='running'
        if changes.get('current_holder')=='none':
            changes['account_guard']='quarantined' if changes['original_attempt']=='uncertain' else 'released'
            if changes['original_attempt']=='uncertain':changes['current_holder']='original_historical'
    s={**BASE,**changes}
    changes['account_bound_attempt']='none' if s['account_guard']=='released' else 'new' if s['current_holder'] in ('new_running','other_job_leased') else 'original'
    def history(step_state,closed_source):
        types=['attempt.started']
        if step_state!='pending':types.append('step.started')
        if step_state=='waiting_human':types.append('step.waiting_human')
        elif step_state in ('succeeded','cancelled'):types.append('step.'+step_state)
        if closed_source.startswith('attempt.'):types.append(closed_source)
        return [dict(sequence=i+1,type=t,step_id='a' if t.startswith('step.') else None) for i,t in enumerate(types)]
    changes['t1_history']=history(s['t1_step_state'],'none')
    changes['t2_history']=history(s['t2_step_state'],s['t2_closure_source'])
    s.update(changes)
    oracle['ordinary_snapshot_after']=dict(job=s['original_job'],attempt=s['original_attempt'],watermark=s['t2_watermark'],step_state=s['t2_step_state'],step_version=s['t2_step_version'],started_marker=s['t2_started_marker'])
    if oracle['receipt_commit_confirmed'] and s['operation']=='submit':
        oracle['deltas']['receipt_candidate_associations']=int(s['request_association']!='same')
        oracle['refusal_snapshot_confirmed']=True
        oracle['ordinary_refusal_after']=s['original_refusal']
    CASES.append(dict(case_id=name,category=category,input_changes=changes,contract_rule=rule,expected=oracle))

def unchanged(disposition='reject',**changes):
    args=dict(deltas=dict(ZERO),stop_required_after=False,stop_generation_after=None,
        receipt_commit_confirmed=False,receipt_snapshot_outcome=None,stop_barrier_commit_confirmed=False,
        refusal_snapshot_confirmed=False,ordinary_refusal_after=None,cache_outcome='no_new_cache')
    args['stop_transport_response']='no_receipt_response'
    args.update(changes)
    return expected(disposition,**args)

# Case authoring is completed only after the proposed ADR is stable.
# Fixed expected outcomes deliberately selected per row, independent of test predicates.
add('known_failed_prefix','trigger')
add('known_active_cancelled_prefix','trigger',dict(prefix='legal_active_cancelled_before_first_invalid'))
add('waiting_failed_keeps_public_source','trigger',dict(original_attempt='waiting_human',original_job='waiting_human'))
add('waiting_active_cancelled_keeps_source','trigger',dict(prefix='legal_active_cancelled_before_first_invalid',original_attempt='waiting_human',original_job='waiting_human'))
add('cancel_command_still_first_stop_write','trigger',dict(original_job='cancel_requested',cancel_command=True))
add('cancel_waiting_source_still_first_stop_write','trigger',dict(original_attempt='waiting_human',original_job='cancel_requested',cancel_command=True))
add('started_in_rolled_back_prefix_has_independent_execution_binding','trigger',dict(execution_start='independently_verified_real_start',t1_watermark=1,t1_step_state='pending',t1_step_version=0,t1_started_marker=False,t1_scratch_sequence=['step.started','step.failed','invalid.step.started'],t2_watermark=1,t2_step_state='pending',t2_step_version=0,t2_started_marker=False))
add('scratch_resumed_failed_does_not_rewrite_authoritative_wait','trigger',dict(original_attempt='waiting_human',original_job='waiting_human',t1_authoritative_job='waiting_human',t1_authoritative_attempt='waiting_human',t1_watermark=3,t1_step_state='waiting_human',t1_step_version=2,t1_scratch_sequence=['step.resumed','step.failed','invalid.pending_cleanup'],t2_watermark=3,t2_step_state='waiting_human',t2_step_version=2))
add('lease_expired_between_T1_and_T2','trigger',dict(lease_at_stop='expired'))
add('incident_won_T2_same_old_binding_preserved','state',dict(account_guard='quarantined',existing_incident_barrier=True))
add('incident_won_T2_same_old_binding_existing_stop','state',dict(account_guard='quarantined',existing_incident_barrier=True,stop_required=True,stop_generation='old-generation'),expected(deltas={**ZERO,'stop_receipts':1,'original_key_recovery_index':1},stop_generation_after='old-generation'))
add('T2_quarantine_without_verified_existing_incident_is_inconsistent','state_rejection',dict(account_guard='quarantined'),unchanged('reconciliation_required'))
add('new_risk_after_T2_existing_incident_has_priority','risk',dict(account_guard='quarantined',existing_incident_barrier=True,risk='verified_new_risk'),unchanged('independent_risk_handoff',independent_risk_handoff_required=True))
for value in ('malformed_suffix','over_100','mixed_attempt_event','not_step_only'):
    add('T1_structure_'+value,'trigger_rejection',dict(original_structure=value),unchanged())
for value in ('expired_lease','not_held','wrong_fencing','quarantined','closed','sealed','source_pair_mismatch','not_started'):
    add('T1_admission_'+value,'trigger_rejection',dict(original_admission=value),unchanged())
for value in ('id_conflict','sequence_conflict','gap','duplicate_id','reordered'):
    add('T1_ledger_'+value,'trigger_rejection',dict(original_identity_sequence=value),unchanged())
for value in ('first_item_invalid','pending_cleanup_only','stop_after_first_invalid','no_stop_prefix','no_semantic_rejection'):
    add('prefix_'+value,'trigger_rejection',dict(prefix=value),unchanged())
add('rolled_back_start_is_not_durable_start_evidence','trigger_rejection',dict(execution_start='scratch_only',t1_watermark=1,t1_step_state='pending',t1_step_version=0,t1_started_marker=False,t1_scratch_sequence=['step.started','step.failed','invalid.step.started'],t2_watermark=1,t2_step_state='pending',t2_step_version=0,t2_started_marker=False),unchanged())
for value in ('same_key_cache_only','different_body_cache_only'):
    add('no_candidate_'+value,'trigger_rejection',dict(candidate_context=value,transport_key='same' if value.startswith('same') else 'different_content'),unchanged())
add('independent_stop_key_conflict_without_T1_context_does_not_create_candidate','trigger_rejection',dict(candidate_context='none',transport_key='different_content'),unchanged())
for value in ('revoked','expired','user_token','wrong_agent_purpose'):
    add('credential_'+value,'identity',dict(credential=value),unchanged())
for value in ('wrong_tenant','wrong_account','wrong_job','wrong_attempt','wrong_agent','wrong_historical_token','missing_chain'):
    add('binding_'+value,'identity',dict(historical_binding=value),unchanged())
add('rotated_valid_original_subject','identity',dict(credential='valid_rotated_agent'))
add('revoked_before_existing_receipt_replay','identity',dict(credential='revoked',fact_identity='same',receipt_exists=True,stop_required=True,stop_generation='old-generation'),unchanged(stop_required_after=True,stop_generation_after='old-generation'))
add('revoked_before_query','identity',dict(credential='revoked',operation='query'),unchanged())
for value in ('raw_boolean','retryable_label','client_time','wrong_result_binding','unbounded_unparseable','unverified_source','missing_evidence'):
    add('evidence_'+value,'trust',dict(evidence=value),unchanged())
for value in ('verified_unknown','verified_contradiction','verified_new_risk'):
    add('risk_'+value,'risk',dict(risk=value),unchanged('independent_risk_handoff',independent_risk_handoff_required=True))
add('verified_risk_even_T1_structure_rejected','risk',dict(risk='verified_unknown',original_structure='malformed_suffix'),unchanged('independent_risk_handoff',independent_risk_handoff_required=True))
add('unverified_risk_does_not_fake_incident','trust',dict(risk='unverified_claim',evidence='raw_boolean'),unchanged())
add('existing_stop_same_generation_no_attempt_increment','state',dict(stop_required=True,stop_generation='old-generation'),expected(deltas={**ZERO,'stop_receipts':1,'original_key_recovery_index':1},stop_generation_after='old-generation'))
for value in ('failed','uncertain'):
    add('closed_original_'+value,'state',dict(original_attempt=value,original_job='queued' if value=='failed' else value,current_holder='none',token_binding='historical_only',stop_required=True,stop_generation='closed-generation'),expected('already_closed',deltas={**ZERO,'stop_receipts':1,'original_key_recovery_index':1},stop_generation_after='closed-generation',stop_barrier_commit_confirmed=False))
add('closed_original_succeeded_reveals_same_result_contradiction','risk',dict(original_attempt='succeeded',original_job='succeeded',current_holder='none',token_binding='historical_only',account_guard='released',stop_required=False,t2_step_state='succeeded',t2_step_version=2,t2_watermark=3,t2_closure_source='complete.succeeded',risk='verified_contradiction'),unchanged('independent_risk_handoff',independent_risk_handoff_required=True))
add('closed_original_cancelled','state',dict(prefix='legal_active_cancelled_before_first_invalid',original_attempt='cancelled',original_job='cancelled',current_holder='none',token_binding='historical_only',account_guard='released',stop_required=True,stop_generation='closed-generation',cancel_command=True,t2_step_state='cancelled',t2_step_version=2,t2_watermark=3,t2_closure_source='complete.cancelled'),expected('already_closed',deltas={**ZERO,'stop_receipts':1,'original_key_recovery_index':1},stop_generation_after='closed-generation',stop_barrier_commit_confirmed=False))
add('closed_original_new_holder_untouched','state',dict(original_attempt='failed',original_job='queued',current_holder='new_running',token_binding='advanced',stop_required=True,stop_generation='closed-generation'),expected('already_closed',deltas={**ZERO,'stop_receipts':1,'original_key_recovery_index':1},stop_generation_after='closed-generation',stop_barrier_commit_confirmed=False))
add('closed_original_other_job_holder_untouched','state',dict(original_attempt='failed',historical_role='retired',original_job='failed',current_holder='other_job_leased',token_binding='advanced',stop_required=True,stop_generation='closed-generation'),expected('already_closed',deltas={**ZERO,'stop_receipts':1,'original_key_recovery_index':1},stop_generation_after='closed-generation',stop_barrier_commit_confirmed=False))
for value in ('new_running','other_job_leased','none'):
    add('active_original_inconsistent_holder_'+value,'state_rejection',dict(current_holder=value),unchanged('reconciliation_required'))
add('active_original_token_inconsistent','state_rejection',dict(token_binding='advanced'),unchanged('reconciliation_required'))
add('active_original_job_inconsistent','state_rejection',dict(original_job='waiting_human'),unchanged('reconciliation_required'))
add('leased_original_not_the_eligible_active_result','state_rejection',dict(original_attempt='leased',original_job='leased'),unchanged('reconciliation_required'))
for key in ('same','new'):
    add('same_fact_'+key+'_key','idempotency',dict(fact_identity='same',transport_key=key,request_association='same',receipt_exists=True,stop_required=True,stop_generation='old-generation'),expected('read_existing',deltas=dict(ZERO),stop_generation_after='old-generation'))
add('same_fact_new_qualified_original_request_adds_association','idempotency',dict(fact_identity='same',receipt_exists=True,stop_required=True,stop_generation='old-generation'),expected('read_existing',deltas={**ZERO,'original_key_recovery_index':1},stop_generation_after='old-generation'))
add('new_fact_existing_stop_new_receipt_only','idempotency',dict(stop_required=True,stop_generation='old-generation'),expected(deltas={**ZERO,'stop_receipts':1,'original_key_recovery_index':1},stop_generation_after='old-generation'))
add('same_fact_terminal_tombstone_no_reisolation','idempotency',dict(fact_identity='same',receipt_exists=True,receipt_lifecycle='retained_tombstone',request_association='same',original_attempt='failed',original_job='queued',current_holder='new_running',token_binding='advanced',stop_required=True,stop_generation='closed-generation'),expected('read_existing',deltas=dict(ZERO),stop_generation_after='closed-generation'))
add('already_closed_receipt_replays_its_original_snapshot','idempotency',dict(fact_identity='same',receipt_exists=True,saved_receipt_outcome='already_closed',request_association='same',original_attempt='failed',original_job='queued',current_holder='new_running',token_binding='advanced',stop_required=True,stop_generation='closed-generation'),expected('read_existing',deltas=dict(ZERO),stop_generation_after='closed-generation',receipt_snapshot_outcome='already_closed',stop_barrier_commit_confirmed=False))
add('independent_stop_key_conflict_new_fact_preserves_old_stop_response','idempotency',dict(transport_key='different_content'),expected(stop_transport_response='preserve_stop_key_conflict'))
add('independent_stop_key_conflict_same_fact_preserves_old_stop_response','idempotency',dict(transport_key='different_content',fact_identity='same',receipt_exists=True,request_association='same',stop_required=True,stop_generation='old-generation'),expected('read_existing',deltas=dict(ZERO),stop_generation_after='old-generation',stop_transport_response='preserve_stop_key_conflict'))
add('T1_qualified_then_original_cache_wins_race','cache',dict(cache='original_immutable_response_wins'),expected(ordinary_cache_confirmed=True,cache_outcome='preserve_original_response'))
add('T1_qualified_then_different_digest_cache_wins_race','cache',dict(cache='conflicting_digest_wins',request_association='digest_conflict'),expected(deltas={**ZERO,'stop_receipts':1,'original_attempt_version':1},refusal_snapshot_confirmed=False,ordinary_refusal_after=None,ordinary_cache_confirmed=True,cache_outcome='preserve_key_conflict'))
add('T1_qualified_then_different_digest_association_exists','cache',dict(request_association='digest_conflict',cache='not_written'),expected(deltas={**ZERO,'stop_receipts':1,'original_attempt_version':1},refusal_snapshot_confirmed=False,ordinary_refusal_after=None,cache_outcome='preserve_association_conflict'))
for value in ('written_from_saved_snapshot','reconstructed_from_saved_snapshot'):
    add('cache_'+value,'cache',dict(cache=value),expected(ordinary_cache_confirmed=True,cache_outcome='saved_original_refusal'))
add('T2_state_does_not_replace_original_refusal','cache',dict(original_refusal='original_step_order_rejection',lease_at_stop='expired'),expected(ordinary_refusal_after='original_step_order_rejection'))
for value in ('database_unavailable','rollback','crash_before_commit'):
    add('stop_transaction_'+value,'transaction',dict(commit=value),unchanged('commit_failed'))
add('stop_transaction_outcome_unknown','transaction',dict(commit='unknown'),unchanged('commit_unknown',deltas={**ZERO,'stop_receipts':None,'receipt_candidate_associations':None,'original_key_recovery_index':None,'original_attempt_version':None},stop_required_after='unknown',stop_generation_after='unknown'))
add('response_lost_after_stop_commit_before_cache','recovery',dict(cache='response_lost'),expected())
add('crash_after_stop_commit_before_cache','recovery',dict(cache='crash_after_stop_commit'),expected())
add('same_fact_recovery_after_response_lost','recovery',dict(fact_identity='same',receipt_exists=True,request_association='same',transport_key='same',stop_required=True,stop_generation='old-generation',cache='reconstructed_from_saved_snapshot'),expected('read_existing',deltas=dict(ZERO),stop_generation_after='old-generation',ordinary_cache_confirmed=True,cache_outcome='saved_original_refusal'))
for observation in ('committed','not_found','in_progress','unavailable'):
    found=observation=='committed'
    add('query_'+observation,'query',dict(operation='query',query_observation=observation,receipt_exists=found,stop_required=found,stop_generation='old-generation' if found else None),expected('query',deltas=dict(ZERO),stop_required_after=found,stop_generation_after='old-generation' if found else None,receipt_commit_confirmed=found,receipt_snapshot_outcome='stop_recorded' if found else None,stop_barrier_commit_confirmed=found,refusal_snapshot_confirmed=found,ordinary_refusal_after='projection' if found else None,cache_outcome='query_receipt_cache_pending' if found else 'query_'+observation,stop_transport_response='query_only'))
add('query_cache_is_a_distinct_fact','query',dict(operation='query',receipt_exists=True,stop_required=True,stop_generation='old-generation',cache='written_from_saved_snapshot'),expected('query',deltas=dict(ZERO),stop_generation_after='old-generation',ordinary_cache_confirmed=True,cache_outcome='query_receipt_and_cache',stop_transport_response='query_only'))
add('query_conflicting_original_key_still_reads_own_receipt_snapshot','query',dict(operation='query',receipt_exists=True,request_association='digest_conflict',stop_required=True,stop_generation='old-generation'),expected('query',deltas=dict(ZERO),stop_generation_after='old-generation',cache_outcome='query_receipt_original_key_conflict',stop_transport_response='query_only'))

CONTEXTS=['T1_rollback_release_all_key_and_resource_locks','T2_reauthenticate_and_reverify_evidence',
 'T2_account_before_original_job_attempt_lock_order','T2_receipt_and_stop_and_association_atomic',
 'ordinary_cache_separate_transaction_crash_recovery','real_identity_and_fact_issuer_revocation',
 'stable_fact_identity_normalization_and_retention','active_stop_before_attempt_failed_valid_lease',
 'active_cancelled_does_not_mint_KNOWN','attempt_failed_SAFE_missing_goes_uncertain',
 'attempt_failed_no_retransmission_of_rolled_back_step','attempt_failure_keeps_step_rows_unchanged',
 'expired_lease_attempt_terminal_handoff_NOT_READY','active_step_repair_after_rollback_NOT_READY',
 'complete_success_cancelled_requires_all_terminal_steps','ADR22_forbids_active_attempt_cleanup',
 'new_claim_cannot_pass_original_held_lock','closed_original_with_new_holder_never_stops_new_holder',
 'unknown_or_contradiction_ADR21_real_transaction','authenticated_query_and_replay_do_not_grant_execution',
 'MySQL_concurrency_CAS_deadlock_crash_outbox','HTTP_error_order_and_query_shape',
 'browser_inflight_platform_results_and_business_UAT','Docker_new_build_and_production_acceptance']
F=dict(fixture_id='s3-rejected-batch-stop-v1',classification='synthetic_only',
 fixed_workflow_steps=['a'],
 requirement_chain=['REQ-EXEC-001','AC-EXEC-001-01','T-EXEC-001-01'],
 related_requirements=['REQ-EXEC-003','REQ-EXEC-004','REQ-EXEC-005','REQ-AGT-001','REQ-DATA-002','REQ-TEN-001'],
 facts_are_verified_service_spec_symbols_not_wire_claims=True,
 candidate_T1_and_current_T2_are_distinct=True,error_labels_are_not_wire_codes=True,
 baseline=BASE,zero_deltas=ZERO,cases=CASES,
 context_only_cases=[dict(case_id=x,status='planned',evidence='not_run') for x in CONTEXTS])
if __name__=='__main__':
    p=ROOT/'docs/test-fixtures/s3-rejected-batch-stop-v1.json'
    p.write_text(json.dumps(F,ensure_ascii=False,indent=2)+'\n')
    print(len(CASES),'fixed vectors;',len(CONTEXTS),'planned contexts;',p.relative_to(ROOT))
