"""Generate explicit synthetic input/expectation data; never business code."""
from copy import deepcopy
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[3]
registry={}
for n in range(1,1002):
    registry[f'r{n:04d}']={'tenant':'tenant-original','attempt':'attempt-original','batch':f'b{n:04d}','entity':'order' if n%2 else 'product','content_digest':f'records-{n:04d}','persist_origin_symbol':'persist-A' if n%2 else 'persist-B','accepted':1,'inserted':1,'updated':0,'unchanged':0}
registry['r-new']={'tenant':'tenant-original','attempt':'attempt-original','batch':'batch-new','entity':'order','content_digest':'records-new','accepted':1,'inserted':1,'updated':0,'unchanged':0}
registry['r-other']={'tenant':'tenant-original','attempt':'attempt-original','batch':'batch-other','entity':'product','content_digest':'records-other','accepted':1,'inserted':1,'updated':0,'unchanged':0}
registry['r-foreign']={'tenant':'tenant-foreign','attempt':'attempt-foreign','batch':'batch-foreign','entity':'order','content_digest':'records-foreign','accepted':1,'inserted':1,'updated':0,'unchanged':0}
registry['r0002']['content_digest']='records-0001'
registry['r0002']['entity']='order'
snapshots={}
for n in (0,1,998,999,1000,1001):
    snapshots[f'count-{n}']={'receipt_ids':[f'r{i:04d}' for i in range(1,n+1)],'committed_batch_order':[f'b{i:04d}' for i in range(1,n+1)],'used_counter':n,'attempt_version':7,'event_watermark':2,'job':'running','attempt':'running','account':'held_original','stop':False}
snapshots['counter-too-high']=dict(deepcopy(snapshots['count-999']),used_counter=1000)
snapshots['counter-too-low']=dict(deepcopy(snapshots['count-1000']),used_counter=999)
snapshots['duplicate-member']=deepcopy(snapshots['count-999']);snapshots['duplicate-member']['receipt_ids'].append('r0001');snapshots['duplicate-member']['committed_batch_order'].append('b0001');snapshots['duplicate-member']['used_counter']=1000
snapshots['same-digest-two-batches']=deepcopy(snapshots['count-1']);snapshots['same-digest-two-batches']['receipt_ids'].append('r0002');snapshots['same-digest-two-batches']['committed_batch_order'].append('b0002');snapshots['same-digest-two-batches']['used_counter']=2

zero={'receipts':0,'budget':0,'business_commit_groups':0,'event_ledger':0,'event_watermark':0,'step':0,'job':0,'attempt_lifecycle_version':0,'account':0,'stop':0,'retry_budget':0,'lease':0,'fencing':0}
cases=[]
def make(name,snapshot='count-999',outcome='new_receipt',**changes):
    c={'case_id':name,'operation':'records','snapshot':snapshot,'request':{'auth':'valid','tenant':'original','ownership':'exact','structure':'valid','content_check':'valid','lease':'current','account':'held_original','fencing':'exact','stop':False,'cancel_requested':False,'incident':False,'attempt':'running','key':'absent','key_request_digest':'same','batch':'batch-new','entity':'order','content_digest':'records-new','request_digest':'request-new','records_count':1,'encoded_bytes':128,'row_result':'inserted'},'commit':{'phase':'committed','auth':'valid','tenant':'original','attempt':'running','lease':'current','account':'held_original','fencing':'exact','stop':False,'cancel_requested':False,'incident':False,'ownership':'exact'},'expected':{'outcome':outcome,'deltas':dict(zero),'receipt':None,'budget_after':snapshots[snapshot]['used_counter'],'data_and_receipts_preserved':True,'new_execution_authority':False,'safe_proven':False,'ordinary_attempt_closed':False,'cache_response':'none','receipt_set_gate':'not_evaluated'}}
    for key,value in changes.items():
        obj,field=key.split('__',1);c[obj][field]=value
    if c['request']['key']=='saved_receipt':
        c['saved_key']={'request_digest':'request-original','batch':'b0001','entity':'order','content_digest':'records-0001','response_receipt':'r0001'}
        if c['request']['key_request_digest']=='same':
            c['request'].update(batch='b0001',entity='order',content_digest='records-0001',request_digest='request-original')
    elif c['request']['key']=='saved_budget_refusal':
        c['saved_key']={'request_digest':'request-new','batch':'batch-new','entity':'order','content_digest':'records-new','response_refusal':'budget_exhausted','decision_used':1000}
    c['proposed_receipt']={'receipt_id':'r-new','tenant':'tenant-original','attempt':'attempt-original','batch':c['request']['batch'],'entity':c['request']['entity'],'content_digest':c['request']['content_digest'],'accepted':c['request']['records_count'],'inserted':c['request']['records_count'] if c['request']['row_result']=='inserted' else 0,'updated':c['request']['records_count'] if c['request']['row_result']=='updated' else 0,'unchanged':c['request']['records_count'] if c['request']['row_result']=='unchanged' else 0}
    if outcome=='new_receipt':
        c['expected']['deltas'].update(receipts=1,budget=1,business_commit_groups=1);c['expected'].update(receipt='r-new',budget_after=snapshots[snapshot]['used_counter']+1,cache_response='new_receipt_saved')
    elif outcome=='batch_replay':c['expected'].update(receipt='r0001',cache_response='same_receipt_new_key')
    elif outcome=='key_replay':c['expected'].update(receipt='r0001',cache_response='saved_receipt')
    elif outcome=='refusal_key_replay':c['expected']['cache_response']='saved_budget_refusal'
    elif outcome=='commit_unknown':
        for k in ('receipts','budget','business_commit_groups'):c['expected']['deltas'][k]=None
        c['expected'].update(budget_after='unknown',cache_response='resolve_original_key_and_batch')
    elif outcome=='source_inconsistent':c['expected']['cache_response']='hold_for_authorized_reconciliation'
    cases.append(c);return c

make('first_receipt','count-0')
make('next_receipt','count-1')
make('penultimate_receipt','count-998')
make('last_slot_commits','count-999')
make('full_budget_rejects_new_batch','count-1000','budget_exhausted')
make('overfull_snapshot_does_not_hide_evidence','count-1001','source_inconsistent')
make('counter_high_mismatch','counter-too-high','source_inconsistent')
make('counter_low_mismatch','counter-too-low','source_inconsistent')
make('duplicate_receipt_membership','duplicate-member','source_inconsistent')
make('new_batch_same_content_counts','count-1',request__content_digest='records-0001')
make('new_batch_all_updated_counts','count-999',request__row_result='updated')
make('new_batch_all_unchanged_counts','count-999',request__row_result='unchanged')
make('new_product_shares_last_slot','count-999',request__entity='product')
make('product_cannot_get_second_budget','count-1000','budget_exhausted',request__entity='product')
make('records_500_one_receipt','count-999',request__records_count=500,request__encoded_bytes=2097152)
make('records_501_rejected','count-999','invalid_request',request__records_count=501)
make('encoded_size_exceeds_limit','count-999','invalid_request',request__encoded_bytes=2097153)
make('records_zero_is_not_zero_persist','count-999','invalid_request',request__records_count=0)
make('record_validation_failure','count-999','invalid_request',request__structure='invalid_record')
make('content_digest_mismatch_rejected','count-999','invalid_request',request__content_check='mismatch')
make('duplicate_external_id_whole_batch_rejected','count-999','invalid_request',request__structure='duplicate_external_id')
make('batch_replay_at_full_budget','count-1000','batch_replay',request__batch='b0001',request__content_digest='records-0001')
make('batch_replay_before_full_budget','count-1','batch_replay',request__batch='b0001',request__content_digest='records-0001')
make('batch_same_digest_different_entity_conflicts','count-1000','batch_conflict',request__batch='b0001',request__entity='product',request__content_digest='records-0001')
make('batch_different_digest_conflicts','count-1000','batch_conflict',request__batch='b0001',request__content_digest='changed-records')
make('new_key_replay_expired_lease_rejected','count-1000','admission_rejected',request__batch='b0001',request__content_digest='records-0001',request__lease='expired')
make('new_key_replay_stop_rejected','count-1000','admission_rejected',request__batch='b0001',request__content_digest='records-0001',request__stop=True)
make('new_key_replay_cancel_rejected','count-1000','admission_rejected',request__batch='b0001',request__content_digest='records-0001',request__cancel_requested=True)
make('batch_reuse_commit_lease_expired','count-1000','commit_guard_rejected',request__batch='b0001',request__content_digest='records-0001',commit__lease='expired')
make('batch_reuse_commit_cancelled','count-1000','commit_guard_rejected',request__batch='b0001',request__content_digest='records-0001',commit__cancel_requested=True)
make('same_key_saved_response_at_full','count-1000','key_replay',request__key='saved_receipt')
make('same_key_saved_response_after_lease_expired','count-1000','key_replay',request__key='saved_receipt',request__lease='expired')
make('same_key_saved_response_after_stop','count-1000','key_replay',request__key='saved_receipt',request__stop=True)
make('same_key_saved_response_after_cancel','count-1000','key_replay',request__key='saved_receipt',request__cancel_requested=True)
make('same_key_saved_response_closed_attempt','count-1000','key_replay',request__key='saved_receipt',request__attempt='failed',request__lease='expired',request__account='released')
make('same_key_saved_response_new_holder','count-1000','key_replay',request__key='saved_receipt',request__account='held_other',request__lease='expired')
make('same_key_saved_response_source_inconsistent','counter-too-low','key_replay',request__key='saved_receipt')
make('same_key_saved_refusal_immutable','count-1000','refusal_key_replay',request__key='saved_budget_refusal',request__lease='expired')
make('same_key_changed_request_conflicts','count-999','key_conflict',request__key='saved_receipt',request__key_request_digest='different')
make('same_key_same_records_new_batch_conflicts','count-999','key_conflict',request__key='saved_receipt',request__key_request_digest='different',request__content_digest='records-0001')
for field,value in (('auth','revoked'),('tenant','foreign'),('ownership','wrong')):
    make('same_key_denied_'+field,'count-1000','identity_denied',**{'request__key':'saved_receipt','request__'+field:value})
for field,value in (('auth','revoked'),('tenant','foreign'),('ownership','wrong'),('lease','expired'),('account','released'),('fencing','stale'),('stop',True),('incident',True),('attempt','failed')):
    make('ordinary_denied_'+field,'count-999','identity_denied' if field in ('auth','tenant','ownership') else 'admission_rejected',**{'request__'+field:value})
for field,value in (('auth','revoked'),('tenant','foreign'),('attempt','failed'),('lease','expired'),('account','released'),('fencing','stale'),('stop',True),('incident',True),('ownership','wrong')):
    make('commit_guard_'+field,'count-999','commit_guard_rejected',**{'commit__'+field:value})
make('rollback_does_not_reserve_slot','count-999','commit_rolled_back',commit__phase='rollback')
make('crash_before_commit_no_receipt','count-999','commit_rolled_back',commit__phase='crash_before_commit')
make('commit_unknown_no_assumed_slot','count-999','commit_unknown',commit__phase='unknown')
make('response_lost_committed_receipt_preserved','count-999',commit__phase='committed_response_lost')
make('same_content_two_existing_batches_remain_two','same-digest-two-batches','batch_replay',request__batch='b0001',request__content_digest='records-0001')
make('cancel_before_records_rejects_new_key','count-999','admission_rejected',request__cancel_requested=True)
make('cancel_during_records_commit_rejects','count-999','commit_guard_rejected',commit__cancel_requested=True)

def complete(name,snapshot,ids,outcome='succeeded',gate='valid',**extras):
    c={'case_id':name,'operation':'complete_receipt_gate_only','snapshot':snapshot,'request':{'outcome':outcome,'receipt_ids':ids,'auth':'valid','tenant':'original','ownership':'exact'},'expected':{'outcome':'receipt_set_valid_other_gates_required' if gate=='valid' else 'receipt_set_rejected','deltas':dict(zero),'budget_after':snapshots[snapshot]['used_counter'],'data_and_receipts_preserved':True,'new_execution_authority':False,'safe_proven':False,'ordinary_attempt_closed':False,'receipt_set_gate':gate}}
    c['request'].update(extras);cases.append(c)
complete('success_empty_without_persist','count-0',[])
complete('success_exact_1000','count-1000',deepcopy(snapshots['count-1000']['receipt_ids']))
complete('success_exact_reordered','count-1000',list(reversed(snapshots['count-1000']['receipt_ids'])))
complete('success_missing_receipt','count-1000',deepcopy(snapshots['count-999']['receipt_ids']),gate='rejected')
complete('success_same_count_wrong_members','count-1000',deepcopy(snapshots['count-999']['receipt_ids'])+['r1001'],gate='rejected')
complete('success_extra_unknown_receipt','count-1',['r0001','missing-receipt'],gate='rejected')
complete('success_duplicate_receipt','count-1',['r0001','r0001'],gate='rejected')
complete('success_foreign_receipt','count-1',['r-foreign'],gate='rejected')
complete('success_overfull_must_not_truncate','count-1001',deepcopy(snapshots['count-1000']['receipt_ids']),gate='rejected')
for outcome in ('failed','cancelled','uncertain'):
    complete(outcome+'_subset_keeps_all_confirmed','count-1000',['r0001'],outcome=outcome)
complete('uncertain_empty_subset_retains_1000','count-1000',[],outcome='uncertain')
complete('failed_foreign_subset_rejected','count-1000',['r-foreign'],outcome='failed',gate='rejected')
complete('complete_shape_1001_ids_rejected','count-1000',deepcopy(snapshots['count-1001']['receipt_ids']),gate='rejected')

cases.append({'case_id':'verified_zero_persist_no_api','operation':'zero_persist','snapshot':'count-1000','verified_zero_input':True,'expected':{'outcome':'no_records_request','deltas':dict(zero),'budget_after':1000,'receipt_ids':[],'accepted_count':0,'data_and_receipts_preserved':True,'new_execution_authority':False,'safe_proven':False,'ordinary_attempt_closed':False}})
cases.append({'case_id':'abnormal_empty_page_not_verified_zero','operation':'zero_persist','snapshot':'count-0','verified_zero_input':False,'expected':{'outcome':'zero_not_proven','deltas':dict(zero),'budget_after':0,'receipt_ids':[],'accepted_count':0,'data_and_receipts_preserved':True,'new_execution_authority':False,'safe_proven':False,'ordinary_attempt_closed':False}})

races=[]
for first,second in (('A','B'),('B','A')):
    races.append({'race_id':f'last_slot_{first}_then_{second}','before_snapshot':'count-999','kind':'distinct_batches','order':[first,second],'requests':{'A':{'batch':'batch-new','receipt':'r-new','entity':'order','content_digest':'records-new'},'B':{'batch':'batch-other','receipt':'r-other','entity':'product','content_digest':'records-other'}},'committed_history':[{'request':first,'before_used':999,'outcome':'new_receipt','after_used':1000,'added_receipt':'r-new' if first=='A' else 'r-other'},{'request':second,'before_used':1000,'outcome':'budget_exhausted','after_used':1000,'added_receipt':None}],'expected_new_receipts':['r-new' if first=='A' else 'r-other'],'expected_final_used':1000,'expected_ordinary_lifecycle_changes':0})
races.append({'race_id':'same_batch_last_slot_two_keys','before_snapshot':'count-999','kind':'same_batch','order':['A','B'],'requests':{'A':{'batch':'batch-new','receipt':'r-new','entity':'order','content_digest':'records-new'},'B':{'batch':'batch-new','receipt':'r-new','entity':'order','content_digest':'records-new'}},'committed_history':[{'request':'A','before_used':999,'outcome':'new_receipt','after_used':1000,'added_receipt':'r-new'},{'request':'B','before_used':1000,'outcome':'batch_replay','after_used':1000,'added_receipt':None}],'expected_new_receipts':['r-new'],'expected_final_used':1000,'expected_ordinary_lifecycle_changes':0})
races.append({'race_id':'rollback_releases_last_slot','before_snapshot':'count-999','kind':'rollback_first','order':['A','B'],'requests':{'A':{'batch':'batch-new','receipt':'r-new','entity':'order','content_digest':'records-new'},'B':{'batch':'batch-other','receipt':'r-other','entity':'product','content_digest':'records-other'}},'committed_history':[{'request':'A','before_used':999,'outcome':'rollback','after_used':999,'added_receipt':None},{'request':'B','before_used':999,'outcome':'new_receipt','after_used':1000,'added_receipt':'r-other'}],'expected_new_receipts':['r-other'],'expected_final_used':1000,'expected_ordinary_lifecycle_changes':0})
stop_orders=[{'order_id':'cancel_then_records','before_snapshot':'count-999','actions':['cancel_committed','new_key_records'],'cancel_initial':False,'expected_records_outcome':'admission_rejected','expected_new_receipts':[],'expected_final_used':999,'expected_cancel_final':True},{'order_id':'records_then_cancel','before_snapshot':'count-999','actions':['new_key_records','cancel_committed'],'cancel_initial':False,'expected_records_outcome':'new_receipt','expected_new_receipts':['r-new'],'expected_final_used':1000,'expected_cancel_final':True}]

complete_orders=[{'order_id':'records_then_complete','before_snapshot':'count-999','actions':['new_key_records','complete_stale_receipt_gate','complete_fresh_receipt_gate'], 'new_receipt':'r-new','expected_outcomes':['new_receipt','receipt_set_rejected','receipt_set_valid_other_gates_required'],'expected_final_used':1000,'expected_closed':False}, {'order_id':'complete_then_records','before_snapshot':'count-999','actions':['complete_all_other_gates_verified','new_key_records'],'new_receipt':'r-new','expected_outcomes':['complete_closed','admission_rejected'],'expected_final_used':999,'expected_closed':True}]

runtime=[{'context_id':f'RT-RECEIPT-{i:02d}','description':name,'status':'planned/not_run'} for i,name in enumerate(('real MySQL last-slot distinct batch contention both orders','same batch two keys receipt uniqueness','same key reservation digest conflict','row receipt budget audit outbox response atomic commit','rollback and deadlock no leaked reservation','commit unknown recovery by original key and batch','current authorization revocation at commit','lease expiry fencing stop incident races','records body validation and byte boundary','counter collection inconsistency holds writes','complete exact set vs final records commit','complete terminalization before new records','cancel observation vs in-flight records policy','response loss authoritative receipt recovery','tenant resource isolation and receipt query','root record budget versus independent receipt budget','retention never reopens consumed budget','zero persist trusted verification and browser failure'),1)]
fixture={'fixture_id':'s3-attempt-receipt-budget-v1','classification':'synthetic_static_only','requirement_chain':['REQ-DATA-002','AC-DATA-002-01','T-DATA-002-01'],'receipt_limit':1000,'facts_are_service_verified_symbols_not_wire_fields':True,'receipt_registry':registry,'snapshots':snapshots,'zero_deltas':zero,'cases':cases,'serialized_schedules':races,'cancel_order_schedules':stop_orders,'complete_order_schedules':complete_orders,'planned_runtime_contexts':runtime}
path=ROOT/'docs/test-fixtures/s3-attempt-receipt-budget-v1.json';path.write_text(json.dumps(fixture,ensure_ascii=False,indent=2)+'\n')
print('cases',len(cases),'schedules',len(races),'runtime',len(runtime))
