"""Author synthetic specification inputs and fixed oracle; not an incident implementation."""
import json
from pathlib import Path
from collections import Counter

base = dict(operation='report', credential='valid_agent', binding='exact_historical_chain',
    risk='verified_new', material='bounded_verifiable', lease='expired', confirmation_window='expired',
    ledger='sealed', original_attempt='failed_confirmed', original_job='failed',
    current_attempt='none', current_job='none', current_barrier=False, account_guard='released',
    key='fresh', risk_identity='new', incident_state='absent', commit='committed',
    outer_request='not_applicable', query='not_applicable', retention='available',
    ordinary_transaction='not_started', safety_key_scope='distinct_incident_operation',
    refusal_cache='after_safety_commit',refusal_snapshot='immutable_pre_rollback_decision',
    refusal_snapshot_persisted_with_safety=True,original_cache='absent')
cases=[]
def qualified(s):
    return s['credential'] in ('valid_agent','valid_rotated_agent') and s['binding']=='exact_historical_chain'
def trusted(s):
    return s['risk']=='verified_new' and s['material']=='bounded_verifiable'

def add(cid, category, changes, disposition, rule):
    changes=dict(changes)
    if changes.get('outer_request',base['outer_request']) not in ('not_applicable','valid','later_claim_blocked','cached_result'):
        changes.setdefault('ordinary_transaction','rolled_back_locks_released')
    current=changes.get('current_attempt',base['current_attempt'])
    if current!='none':
        changes.setdefault('account_guard','held')
        if current=='new_leased': changes['current_job']='leased'
        if current=='waiting_human': changes['current_job']='waiting_human'
    s={**base, **changes}
    record=disposition=='record'
    active=s['current_attempt'] in ('original_running','new_leased','new_running','other_job_running','waiting_human')
    delta=dict(incident_records=int(record),account_safety_version=int(record),
        current_attempt_version=int(record and active and not s['current_barrier']),
        original_confirmation_version=0,job_version=0,step_version=0,ordinary_watermark=0,
        ordinary_events=0,receipts=0,artifacts=0,fencing_token=0,attempts_started=0,retry_budget=0,new_attempts=0)
    if disposition=='commit_unknown':
        for field in ('incident_records','account_safety_version','current_attempt_version'):
            delta[field]=None
    confirmed_outer=(s['outer_request'] not in ('not_applicable','valid','later_claim_blocked','cached_result')
        and disposition not in ('commit_failed','commit_unknown')
        and s['credential'] in ('valid_agent','valid_rotated_agent')
        and s['binding']=='exact_historical_chain' and s['risk']=='verified_new'
        and s['material']=='bounded_verifiable' and s['refusal_cache'] in ('after_safety_commit','reconstructed_after_safety_commit'))
    expected=dict(disposition=disposition,deltas=delta,
        account_guard_after='unknown' if disposition=='commit_unknown' else 'quarantined' if record else s['account_guard'],
        current_barrier_after='unknown' if disposition=='commit_unknown' else True if record and active else s['current_barrier'],
        durable_incident_confirmed=disposition in ('record','read_existing','read_cache') or
            (disposition=='query' and s['query'] in ('registered','resolved')),
        ordinary_rejection_confirmed=confirmed_outer,ordinary_request_accepted=False,
        agent_must_stop=True,new_execution_authority=False,cleanup_authority=False,
        browser_stopped_proven=False,history_unchanged=True,query_read_only=s['operation']=='query',
        original_refusal_recomputed=False,original_cache_overwritten=False,
        original_cache_after='reconstructed_from_snapshot' if s['refusal_cache']=='reconstructed_after_safety_commit' else s['original_cache'],
        refusal_snapshot_persisted=bool(qualified(s) and trusted(s) and s['outer_request'] not in
            ('not_applicable','valid','later_claim_blocked','cached_result') and
            disposition in ('record','read_existing','read_cache')) ,
        refusal_association_persisted=bool(qualified(s) and trusted(s) and s['outer_request'] not in
            ('not_applicable','valid','later_claim_blocked','cached_result') and
            disposition in ('record','read_existing','read_cache')),
        original_refusal_kind=s['outer_request'] if confirmed_outer else None)
    cases.append(dict(case_id=cid,category=category,input_changes=changes,contract_rule=rule,expected=expected))

for cid,changes in [
    ('revoked_credential',dict(credential='revoked')),('expired_credential',dict(credential='expired')),
    ('user_token_wrong_purpose',dict(credential='valid_user')),('tenant_invisible',dict(binding='tenant_invisible')),
    ('wrong_tenant',dict(binding='wrong_tenant')),('wrong_account',dict(binding='wrong_account')),
    ('wrong_job',dict(binding='wrong_job')),('wrong_attempt',dict(binding='wrong_attempt')),
    ('wrong_agent',dict(binding='wrong_agent')),('current_token_not_historical_token',dict(binding='current_token_instead_of_historical')),
    ('original_binding_missing',dict(binding='missing')),
    ('revoked_before_cache',dict(credential='revoked',key='same_content',incident_state='open',account_guard='quarantined'))]:
    add(cid,'identity',changes,'reject','current Agent identity and exact original historical ownership precede all reads/writes')
add('credential_rotation_same_agent','identity',dict(credential='valid_rotated_agent'),'record','valid rotation preserves original authenticated subject')
for cid,risk,material in [
    ('raw_uncertain_reason','client_uncertain_reason','bounded_verifiable'),
    ('retryable_flag','client_retryable','bounded_verifiable'),
    ('self_verified_boolean','client_verified_boolean','bounded_verifiable'),
    ('unconfirmed_artifact','unconfirmed_artifact','bounded_verifiable'),
    ('foreign_artifact','foreign_artifact','bounded_verifiable'),
    ('unparseable_material','unverifiable','unparseable'),('unbounded_material','unverifiable','over_budget')]:
    add(cid,'trust',dict(risk=risk,material=material),'reject','raw claims and unverified evidence never authorize resource isolation')
for cid,changes in [
    ('expired_execution_lease',{}),('advanced_current_token',dict(lease='historical_token_advanced')),
    ('sealed_ledger',dict(ledger='sealed')),('expired_confirmation_window',dict(confirmation_window='expired')),
    ('confirmed_attempt',dict(original_attempt='failed_confirmed')),
    ('uncertain_original',dict(original_attempt='uncertain_confirmed',original_job='uncertain',account_guard='quarantined')),
    ('job_reconciled',dict(original_job='reconciled_succeeded')),
    ('active_original',dict(original_attempt='running',original_job='running',current_attempt='original_running',current_job='running',ledger='open')),
    ('released_account_no_lock_row',dict(account_guard='no_row')),
    ('already_quarantined_new_fact',dict(account_guard='quarantined'))]:
    add(cid,'admission',changes,'record','new verified risk receives independent limited safety admission; history stays unchanged')
for rejection in ('schema','mixed_batch','event_conflict','sequence_gap','lease_expired','ledger_sealed','idempotency_conflict'):
    add('rejected_batch_'+rejection,'rejected_batch',dict(outer_request=rejection),'record',
        'ordinary transaction rolls back and releases locks, then distinct safety scope commits before definitive refusal')
add('rejected_batch_unextractable','rejected_batch',dict(outer_request='schema',material='unparseable',risk='unverifiable'),
    'reject','unparseable ordinary bytes do not prove a trusted risk was received')
for current in ('new_leased','new_running','other_job_running','waiting_human'):
    add('barrier_'+current,'current_holder',dict(current_attempt=current,current_job='running'),'record',
        'account-locked current holder gets durable action barrier, not a claim that browser stopped')
add('barrier_cancellation_job','current_holder',dict(current_attempt='new_running',current_job='cancel_requested'),'record',
    'cancel_requested is a job state; its active attempt still receives safety barrier')
add('existing_barrier_new_risk','current_holder',dict(current_attempt='new_running',current_job='running',current_barrier=True,account_guard='quarantined'),
    'record','new risk advances account safety once; existing current barrier metadata does not advance twice')
add('claim_commits_first','claim_order',dict(current_attempt='new_leased',current_job='leased'),'record',
    'incident locks and reloads new holder established by prior claim')
add('incident_commits_first','claim_order',dict(current_attempt='none',outer_request='later_claim_blocked'),'record',
    'later claim sees quarantine and consumes no attempt/token/budget')
for cid,changes,disposition in [
    ('same_key_same_content',dict(key='same_content',original_cache='present_saved_response',risk_identity='same',incident_state='open',account_guard='quarantined'),'read_cache'),
    ('lost_response_same_key',dict(key='same_content',original_cache='present_saved_response',risk_identity='same',incident_state='open',account_guard='quarantined',commit='response_lost_after_commit'),'read_cache'),
    ('new_key_same_risk',dict(key='fresh',risk_identity='same',incident_state='open',account_guard='quarantined'),'read_existing'),
    ('new_key_same_risk_refusal_association',dict(key='fresh',risk_identity='same',incident_state='open',account_guard='quarantined',outer_request='sequence_gap'),'read_existing'),
    ('same_key_conflict_same_risk',dict(key='different_content',original_cache='present_idempotency_conflict',risk_identity='same',incident_state='open',account_guard='quarantined',outer_request='idempotency_conflict'),'read_existing'),
    ('same_key_conflict_new_risk',dict(key='different_content',original_cache='present_idempotency_conflict',risk_identity='new',outer_request='idempotency_conflict'),'record'),
    ('cache_hit_independent_new_risk',dict(key='same_content',original_cache='present_saved_response',risk_identity='new',outer_request='cached_result'),'record'),
    ('resolved_old_fact_replay',dict(key='same_content',original_cache='present_saved_response',risk_identity='same',incident_state='resolved'),'read_cache'),
    ('resolved_old_fact_new_key',dict(key='fresh',risk_identity='same',incident_state='resolved'),'read_existing'),
    ('new_risk_after_resolution',dict(key='fresh',risk_identity='new',incident_state='resolved'),'record')]:
    add(cid,'idempotency',changes,disposition,'transport key and verified risk identity differ; immutable old response is never overwritten')
for query,changes in [('registered',dict(incident_state='open',account_guard='quarantined')),
    ('resolved',dict(incident_state='resolved')),('processing',{}),('not_found',{}),('unavailable',{}),
    ('invisible',dict(binding='tenant_invisible'))]:
    add('query_'+query,'recovery',dict(operation='query',query=query,**changes),
        'reject' if query=='invisible' else 'query','recovery query is read-only and never authorizes continuing or releasing safety holds')
for cid,commit,disposition in [('database_unavailable','database_unavailable','commit_failed'),
    ('required_write_rollback','rollback','commit_failed'),('commit_outcome_unknown','unknown','commit_unknown'),
    ('crash_before_commit','crash_before_commit','commit_failed')]:
    add(cid,'persistence',dict(commit=commit,outer_request='event_conflict',current_attempt='new_running',current_job='running'),
        disposition,'failed or unknown safety transaction gives no durable promise and no confirmed original refusal')
add('crash_after_safety_before_refusal_cache','persistence',dict(refusal_cache='missing_after_safety_commit',outer_request='event_conflict'),
    'record','safety can be durable while original refusal cache is absent; two transactions are not atomic together')
add('replay_after_safety_before_refusal_cache','persistence',dict(key='same_content',risk_identity='same',incident_state='open',
    account_guard='quarantined',original_cache='absent',refusal_cache='reconstructed_after_safety_commit',outer_request='event_conflict',
    ),
    'read_existing','same risk dedupes after intermediate crash; reconstruct original refusal separately after safety verification')
add('retention_missing_new_risk','retention',dict(retention='configuration_missing'),'record',
    'misconfiguration cannot discard unresolved verified risk or erase hold')
add('binding_material_cleaned','retention',dict(retention='binding_removed',binding='missing'),'reject',
    'missing historical chain cannot be guessed; stop and use independently authorized escalation')
add('resolved_tombstone_retained','retention',dict(retention='resolved_dedupe_tombstone',risk_identity='same',incident_state='resolved',key='fresh'),
    'read_existing','retained verified dedupe identity prevents old resolved fact becoming a new hold')
contexts=[
    ('real_authentication','valid/revoked Agent and tenant checks use real credentials'),
    ('trusted_evidence_issuance','issuer/source authenticity and stable evidence identity are server verified'),
    ('same_key_parallel','same key concurrency returns one immutable result'),
    ('cross_key_unique_fact','different keys commit at most one verified risk identity'),
    ('all_required_writes_atomic','incident/account/current holder/audit/outbox rollback together'),
    ('crash_before_commit','no receipt or partial safety writes'),
    ('crash_after_safety_before_refusal','safety durable while ordinary refusal cache absent; replay dedupes'),
    ('crash_after_commit_response_lost','same key/query recovers committed record without external replay'),
    ('rejected_batch_safety_failure','ordinary refusal must not conceal uncommitted risk'),
    ('claim_first','incident reloads newly claimed holder under account lock'),
    ('incident_first','later claim creates no attempt or budget use'),
    ('authentication_revocation_race','cache/query cannot bypass revocation'),
    ('query_not_found_invisible','absence or invisibility never clears risk nor grants action'),
    ('retention_configuration_failure','unresolved evidence and dedupe tombstones are preserved'),
    ('browser_stop_delivery','durable barrier differs from remote browser stopping'),
    ('authorized_reconciliation_race','new risk prevents stale all-clear release'),
    ('network_partition','local stop cannot promise immediate server knowledge'),
    ('budget_and_retry_limits','sizes/retention/retry/backoff/escalation freeze separately')]
fixture=dict(fixture_id='s3-safety-incident-v1',classification='synthetic_only',
    requirement_chain=['REQ-EXEC-004','AC-EXEC-004-02','T-EXEC-004-02'],
    related_requirements=['REQ-EXEC-001','REQ-EXEC-003','REQ-EXEC-005','REQ-AGT-001','REQ-DATA-002','REQ-TEN-001'],
    scope='M0 static safety admission/report recovery specification; no reducer/HTTP/business Green',
    facts_are_verified_service_spec_symbols_not_wire_claims=True,
    overlay_convention='input_changes shallowly overlay baseline; synthetic labels are not wire enums or policy defaults',
    baseline=base,cases=cases,context_only_cases=[dict(case_id=cid,expected_observation=desc,status='planned',evidence='not_run') for cid,desc in contexts])
ROOT=Path(__file__).resolve().parents[3]
(ROOT/'docs/test-fixtures/s3-safety-incident-v1.json').write_text(json.dumps(fixture,ensure_ascii=False,indent=2)+chr(10))
print('cases',len(cases),'categories',dict(Counter(c['category'] for c in cases)),
      'dispositions',dict(Counter(c['expected']['disposition'] for c in cases)))
