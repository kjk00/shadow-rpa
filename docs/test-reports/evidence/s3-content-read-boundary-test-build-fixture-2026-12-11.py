"""Construct explicit synthetic fixtures, without running any contract model."""
import copy
import json
import sys
from pathlib import Path

DEST=Path(sys.argv[1] if len(sys.argv)>1 else 'docs/test-fixtures/s3-content-read-boundary-v1.json')
def uid(n): return f'{n:08x}-0000-0000-0000-000000000000'
SLOT=dict(tenant='t1',account='a1',job='j1',attempt='at1',fencing='7',definition='D1',producer='normalize',ordinal=2,output='rows',source_kind='standard',entity='order')
TIME='2026-12-11T00:00:00Z'
ORDER=['external_id','status','total_amount','currency','source_created_at','source_created_at_raw','source_updated_at','source_updated_at_raw','source_timezone']
def row(): return dict(external_id='SYN-ORDER',status='other',total_amount='12.3400',currency='CNY',source_created_at=TIME,source_created_at_raw=TIME,source_updated_at=TIME,source_updated_at_raw=TIME,source_timezone='UTC',tenant_id='t1',account_id='a1',provenance={'page':None},extra={'flag':True,'integer':1,'floating':1.0,'signed_zero':-0.0})
VALUES=[row(),row()] # equal values, distinct occurrence identities
MEMBERS=[uid(1),uid(2)]
FRAGMENTS=[dict(id='f1',revision=1,slot=SLOT,output_id='out1',output_revision=1,rows=[dict(occurrence_id=MEMBERS[0],value=VALUES[0])],boundary='end-f1-v1'),dict(id='f2',revision=1,slot=SLOT,output_id='out1',output_revision=1,rows=[dict(occurrence_id=MEMBERS[1],value=VALUES[1])],boundary='end-f2-v1')]
SNAPSHOT=dict(source_ref='steps.normalize.rows',member_ids=MEMBERS,rows=[dict(occurrence_id=m,value=v) for m,v in zip(MEMBERS,VALUES)])
PERSIST=dict(step_id='save',source_ref='steps.normalize.rows',origin_id=uid(10),registration_id=uid(11),registration_revision=1,trust_epoch=1,member_ids=MEMBERS)
RECEIPTS=[dict(receipt_id=uid(20+i),step_id='save',origin_id=uid(10),registration_id=uid(11),registration_revision=1,trust_epoch=1,member_ids=[member],accepted_count=1,inserted_count=1,updated_count=0,unchanged_count=0) for i,member in enumerate(MEMBERS)]
OUTPUT=dict(step_id='save',receipt_ids=[r['receipt_id'] for r in RECEIPTS],accepted_count=2)
READSET=dict(output=1,manifest=1,fragments=1,admission=1,registration=1,root_implementation=1,reader_implementation=1,mapping_implementation=1,publication_implementation=1,format_implementation=1,field_policy=1,persist=1,receipt_set=1,receipts=1)
BASE=dict(
 fixed=dict(slot=SLOT,definition='D1',source_ref='steps.normalize.rows',check='required_fields',entity='order',policy_version='order_canonical_utc_v1',required_fields=ORDER,persisted='steps.save.accepted_count',adapter='mapping1',format='native-canonical-v1'),
 request=dict(slot=SLOT,definition='D1',source_ref='steps.normalize.rows',check='required_fields',authenticated_subject='control1',tenant='t1'),
 directory=dict(slot=SLOT,output_id='out1',revision=1,producer_record='producer1',manifest_id='manifest1',manifest_revision=1),
 producer=dict(id='producer1',slot=SLOT,state='committed_succeeded',output_id='out1',revision=1),
 publisher_registry=dict(subject='publisher1',scope=SLOT,implementation='pubimpl1',evidence_state='eligible',evidence_epoch=1,operation_state='authorized'),
 publication=dict(subject='publisher1',scope=SLOT,implementation='pubimpl1',manifest_id='manifest1',revision=1,committed_record='published1'),
 manifest=dict(id='manifest1',revision=1,slot=SLOT,output_id='out1',output_revision=1,format='native-canonical-v1',fragments=[dict(id='f1',revision=1),dict(id='f2',revision=1)],members=MEMBERS,order=['f1','f2'],empty_representation='zero_fragments',publication_record='published1'),
 originals=FRAGMENTS,
 storage_closure=dict(output_id='out1',revision=1,fragment_ids=['f1','f2'],end_token='enumeration-end1'),
 admission=dict(slot=SLOT,output_id='out1',output_revision=1,members=MEMBERS,values=VALUES,root='root1',rule='rule1',assertions=['execution_origin','platform_authenticity','pagination_end'],trust_state='eligible',trust_epoch=1),
 root=dict(id='root1',rule='rule1',scope=SLOT,required_assertions=['execution_origin','platform_authenticity','pagination_end'],evidence_state='eligible',evidence_epoch=1,operation_state='authorized'),
 registration=dict(slot=SLOT,origin_id=uid(10),id=uid(11),revision=1,members=MEMBERS,values=VALUES,trust_state='eligible',trust_epoch=1),
 reader_registry=dict(subject='reader1',scope=SLOT,implementation='readimpl1',operation_state='authorized',evidence_state='eligible'),
 mapping_registry=dict(id='mapping1',scope=SLOT,format='native-canonical-v1',operation_state='authorized',evidence_state='eligible'),
 format_registry=dict(id='native-canonical-v1',scope=SLOT,evidence_state='eligible',mapping='mapping1',empty_representation='zero_fragments',row_order='manifest_then_fragment'),
 read=dict(subject='reader1',implementation='readimpl1',manifest_id='manifest1',manifest_revision=1,fragments=FRAGMENTS,fragment_status=['ok','ok'],end_token='enumeration-end1',read_start=READSET,read_end=READSET),
 adapted=dict(mapping='mapping1',snapshot=SNAPSHOT,persist=PERSIST,receipts=RECEIPTS,output=OUTPUT,envelope_metadata=dict(tenant='t1',account='a1',output_id='out1')),
 resources=dict(policy='read-policy1',configured_subject='config1',allowed_subjects=['config1'],scope=SLOT,limits=dict(raw_bytes=200000,fragments=10,enumerations=10,rows=10,nodes=20000,text=20000,depth=20,integer_bits=100,members=100),used=dict(raw_bytes=2000,fragments=2,enumerations=2)),
 count=dict(persist=PERSIST,persist_output=OUTPUT,receipt_index=dict(slot=SLOT,step_id='save',origin_id=uid(10),revision=1,members=[r['receipt_id'] for r in RECEIPTS],end_token='receipt-end1'),original_receipts=RECEIPTS,read_receipts=RECEIPTS,read_end_token='receipt-end1',producer_state='committed_succeeded'),
 authority=dict(subject='recompute1',scope=SLOT,check='required_fields',prepare='authorized',bind='authorized',evidence_state='eligible'),
 commit=dict(auth='current',tenant='t1',lease='current',held='exact',fencing='7',step='running',ordinary='accepted',write_result='committed',current_readset=READSET,current_operation=dict(reader='authorized',mapping='authorized',recompute='authorized',publisher='authorized',source_root='authorized',grant_group='open'),current_trust=dict(admission='eligible',registration='eligible',root_implementation='eligible',reader_implementation='eligible',mapping_implementation='eligible',publication_implementation='eligible',format_implementation='eligible',recompute_implementation='eligible'),global_watermark=10,other_p_receipts=[]),
 recovery=dict(configured_subject='config1',allowed_subjects=['config1'],max_attempts=2,total_time=10,elapsed=0,attempts=0,key='original',lookup='not_started'),
 client_claims=dict(trusted=True,complete=True,count=2,hash='agent-hash',receipt_ids=[r['receipt_id'] for r in RECEIPTS])
)
CASES=[]
ALL=dict(source=True,read=True,adapt=True,content=True,candidate=True,bind=True,recovery='none',ordinary_writes=1)
def at(obj,path):
 for k in path: obj=obj[k]
 return obj
def make(name,category,patches=(),**expected):
 CASES.append(dict(case_id=name,category=category,input_changes=[dict(path=list(p),value=copy.deepcopy(v)) for p,v in patches],expected={**ALL,**expected}))
def fail(name,cat,patches,gate):
 e={gate:False,'candidate':False,'bind':False,'ordinary_writes':0}
 if gate=='read': e['adapt']=False
 make(name,cat,patches,**e)
def change(path,value): return [(path,value)]
make('complete_two_equal_value_occurrences','positive')
# Fixed identity gates invalidate source/read independently, even if content remains true.
for name,path,value in [('different_definition',('request','definition'),'D2'),('different_attempt',('request','slot','attempt'),'at2'),('different_source',('request','source_ref'),'steps.other.rows'),('unsubmitted_producer',('producer','state'),'scratch'),('wrong_producer_output',('producer','output_id'),'out2'),('wrong_manifest_slot',('manifest','slot','tenant'),'t2'),('client_chosen_manifest',('read','manifest_id'),'agent-list')]:
 make(name,'identity',change(path,value),source=False if name not in ('client_chosen_manifest','wrong_manifest_slot') else True,read=False,adapt=False,candidate=False,bind=False,ordinary_writes=0)
for name,path,value in [('missing_admission',('admission','root'),'missing'),('missing_pagination_assertion',('admission','assertions'),['execution_origin','platform_authenticity']),('admission_wrong_members',('admission','members'),[uid(1),uid(3)]),('root_wrong_scope',('root','scope','account'),'a2'),('admission_revoked',('admission','trust_state'),'revoked'),('registration_revoked',('registration','trust_state'),'revoked')]:
 fail(name,'source',change(path,value),'source')
make('source_root_operation_revoked_keeps_history','source',change(('root','operation_state'),'revoked'))
make('publisher_operation_revoked_keeps_manifest','publication',change(('publisher_registry','operation_state'),'revoked'))
for name,path,value in [('publisher_scope_mismatch',('publisher_registry','scope','account'),'a2'),('publication_unregistered',('publication','committed_record'),'absent'),('publication_implementation_mismatch',('publication','implementation'),'agentimpl'),('publication_trust_revoked',('publisher_registry','evidence_state'),'revoked'),('format_trust_revoked',('format_registry','evidence_state'),'revoked'),('manifest_members_same_count_different',('manifest','members'),[uid(1),uid(3)]),('manifest_from_returned_subset',('manifest','fragments'),[dict(id='f1',revision=1)])]:
 fail(name,'publication',change(path,value),'read')
for name,patches in [('missing_fragment',change(('read','fragments'),[FRAGMENTS[0]])),('extra_fragment',change(('read','fragments'),FRAGMENTS+[dict(FRAGMENTS[0],id='f3')])),('duplicate_fragment',change(('read','fragments'),[FRAGMENTS[0],FRAGMENTS[0]])),('fragment_revision_mixed',change(('read','fragments',1,'revision'),2)),('tail_fragment_timeout',change(('read','fragment_status',1),'timeout')),('client_false_end_token',change(('read','end_token'),'client-has-more-false')),('fragment_truncated',change(('read','fragments',1,'rows'),[])),('same_count_wrong_occurrence',change(('read','fragments',1,'rows',0,'occurrence_id'),uid(3))),('duplicate_occurrence',change(('read','fragments',1,'rows',0,'occurrence_id'),uid(1))),('returned_value_changed',change(('read','fragments',1,'rows',0,'value','status'),'modified')),('read_mixed_revisions',change(('read','read_end','manifest'),2))]:
 fail(name,'fragments',patches,'read')
make('arrival_reordered_reassembled_fixed_order','fragments',change(('read','fragments'),list(reversed(FRAGMENTS))))
make('agent_claims_ignored','publication',[(('client_claims','trusted'),False),(('client_claims','complete'),False),(('client_claims','count'),999),(('client_claims','hash'),'other')])
# Exact identity-aware type/order preservation, independent from content validity.
for name,patches in [('bool_to_int',change(('adapted','snapshot','rows',0,'value','extra','flag'),1)),('int_to_float',change(('adapted','snapshot','rows',0,'value','extra','integer'),1.0)),('signed_zero_changed',change(('adapted','snapshot','rows',0,'value','extra','signed_zero'),0.0)),('dict_order_changed',change(('adapted','snapshot','rows',0,'value','extra'),dict(reversed(list(VALUES[0]['extra'].items()))))),('row_order_changed',change(('adapted','snapshot','rows'),list(reversed(SNAPSHOT['rows'])))),('occurrence_order_changed',change(('adapted','snapshot','member_ids'),list(reversed(MEMBERS)))),('tail_row_removed',[(('adapted','snapshot','rows'),SNAPSHOT['rows'][:1]),(('adapted','snapshot','member_ids'),MEMBERS[:1])]),('unknown_field_removed',change(('adapted','snapshot','rows',0,'value'),{k:v for k,v in VALUES[0].items() if k!='extra'})),('metadata_removed',change(('adapted','snapshot','rows',0,'value'),{k:v for k,v in VALUES[0].items() if k!='provenance'})),('value_metadata_moved_outside',[(('adapted','snapshot','rows',0,'value'),{k:v for k,v in VALUES[0].items() if k!='provenance'}),(('adapted','envelope_metadata','provenance'),{'page':None})]),('amount_rewritten',change(('adapted','snapshot','rows',0,'value','total_amount'),'99.0000')),('unknown_mapping',change(('adapted','mapping'),'unregistered')),('unknown_format',change(('format_registry','id'),'unknown'))]:
 fail(name,'adaptation',patches,'adapt')
fail('wrong_envelope_tenant','adaptation',change(('adapted','envelope_metadata','tenant'),'t2'),'adapt')
fail('illegal_value_defaulted','adaptation',change(('adapted','snapshot','rows',0,'value','status'),None),'adapt'); CASES[-1]['expected']['content']=False
for name,path,value in [('resource_policy_missing',('resources','policy'),None),('resource_policy_unowned',('resources','configured_subject'),'agent'),('raw_bytes_exceeded',('resources','used','raw_bytes'),200001),('enumeration_budget_exceeded',('resources','used','enumerations'),11),('fragment_budget_exceeded',('resources','used','fragments'),11)]:
 fail(name,'resources',change(path,value),'read')
make('node_budget_exceeded','resources',change(('resources','limits','nodes'),0),content=False,candidate=False,bind=False,ordinary_writes=0)
# Empty form is a complete fixed output/manifest/closure, never inferred from reads.
def empty_changes(check):
 out=[]
 for path,value in [(('fixed','check'),check),(('request','check'),check),(('authority','check'),check),(('manifest','fragments'),[]),(('manifest','members'),[]),(('manifest','order'),[]),(('originals'),[]),(('storage_closure','fragment_ids'),[]),(('admission','members'),[]),(('admission','values'),[]),(('registration','members'),[]),(('registration','values'),[]),(('read','fragments'),[]),(('read','fragment_status'),[]),(('adapted','snapshot','member_ids'),[]),(('adapted','snapshot','rows'),[]),(('count','persist','member_ids'),[]),(('count','persist_output','receipt_ids'),[]),(('count','persist_output','accepted_count'),0),(('count','receipt_index','members'),[]),(('count','original_receipts'),[]),(('count','read_receipts'),[]),(('adapted','persist','member_ids'),[]),(('adapted','receipts'),[]),(('adapted','output','receipt_ids'),[]),(('adapted','output','accepted_count'),0)]:
  out.append((path if isinstance(path,tuple) else (path,),value))
 return out
make('authoritative_zero_required_fields','empty',empty_changes('required_fields'))
make('authoritative_zero_non_empty_content_fails','empty',empty_changes('non_empty'),content=False,candidate=False,bind=False,ordinary_writes=0)
make('authoritative_zero_count','empty',empty_changes('persist_count_equals_source'))
make('zero_source_missing_pagination_proof','empty',empty_changes('required_fields')+change(('admission','assertions'),['execution_origin']),source=False,candidate=False,bind=False,ordinary_writes=0)
make('zero_unconfirmed_producer','empty',empty_changes('required_fields')+change(('producer','state'),'not_found'),source=False,read=False,adapt=False,candidate=False,bind=False,ordinary_writes=0)
fail('empty_query_does_not_prove_zero','empty',[(('read','fragments'),[]),(('read','fragment_status'),[]),(('adapted','snapshot','rows'),[]),(('adapted','snapshot','member_ids'),[])],'read')
# Count dataset: index and original output never constructed from returned receipts.
COUNT=[(('fixed','check'),'persist_count_equals_source'),(('request','check'),'persist_count_equals_source'),(('authority','check'),'persist_count_equals_source')]
make('count_complete_includes_lost_response_receipt','count',COUNT+change(('client_claims','receipt_ids'),[uid(20)]))
for name,patches in [('count_missed_receipt',change(('count','read_receipts'),[RECEIPTS[0]])),('count_extra_receipt',change(('count','read_receipts'),RECEIPTS+[dict(RECEIPTS[0],receipt_id=uid(99))])),('count_duplicate_receipt',change(('count','read_receipts'),[RECEIPTS[0],RECEIPTS[0]])),('count_index_wrong_p',change(('count','receipt_index','step_id'),'other')),('count_index_wrong_origin',change(('count','receipt_index','origin_id'),uid(99))),('count_index_same_count_wrong_member',change(('count','receipt_index','members'),[uid(20),uid(99)])),('count_scan_not_complete',change(('count','read_end_token'),'query-empty')),('count_original_output_missing',change(('count','producer_state'),'not_found'))]:
 fail(name,'count',COUNT+patches,'read')
fail('count_original_counter_changed','count',COUNT+change(('count','read_receipts',0,'inserted_count'),0),'read')
fail('count_adapter_counter_rewritten','count',COUNT+change(('adapted','receipts',0,'inserted_count'),0),'adapt'); CASES[-1]['expected']['content']=False
fail('count_output_rebuilt_from_subset','count',COUNT+[(('adapted','output','receipt_ids'),[uid(20)]),(('adapted','output','accepted_count'),1)],'adapt'); CASES[-1]['expected']['content']=False
make('count_original_bad_decomposition','count',COUNT+[(('count','original_receipts',0,'inserted_count'),0),(('count','read_receipts',0,'inserted_count'),0),(('adapted','receipts',0,'inserted_count'),0)],content=False,candidate=False,bind=False,ordinary_writes=0)
make('count_read_order_irrelevant_fixed_adapter_order','count',COUNT+change(('count','read_receipts'),list(reversed(RECEIPTS))))
make('required_fields_does_not_need_future_receipts','count',[(('count','receipt_index','members'),[]),(('count','read_receipts'),[]),(('count','original_receipts'),[])])
# Related readset revisions prevent candidate commit, unrelated mutations do not.
for dep in READSET:
 if dep in ('persist','receipt_set','receipts'): continue
 make('commit_changed_'+dep,'commit',change(('commit','current_readset',dep),2),bind=False,ordinary_writes=0)
for dep in ('persist','receipt_set','receipts'):
 make('count_commit_changed_'+dep,'commit',COUNT+change(('commit','current_readset',dep),2),bind=False,ordinary_writes=0)
make('unrelated_watermark_other_p_changes','commit',[(('commit','global_watermark'),999),(('commit','other_p_receipts'),[uid(99)]),(('commit','current_readset','receipt_set'),2)])
for kind in ('reader','mapping','recompute'):
 make('commit_operation_revoked_'+kind,'commit',change(('commit','current_operation',kind),'revoked'),bind=False,ordinary_writes=0)
for kind in ('publisher','source_root','grant_group'):
 make('commit_historical_operation_only_'+kind,'commit',change(('commit','current_operation',kind),'revoked'))
for kind in BASE['commit']['current_trust']:
 make('commit_evidence_revoked_'+kind,'commit',change(('commit','current_trust',kind),'revoked'),bind=False,ordinary_writes=0)
for name,path,value in [('commit_auth_revoked',('commit','auth'),'revoked'),('commit_tenant_changed',('commit','tenant'),'t2'),('commit_lease_expired',('commit','lease'),'expired'),('commit_held_changed',('commit','held'),'other'),('commit_fencing_changed',('commit','fencing'),'8'),('commit_step_terminal',('commit','step'),'succeeded'),('later_event_rejected',('commit','ordinary'),'rejected'),('mandatory_write_rolled_back',('commit','write_result'),'rollback')]:
 make(name,'commit',change(path,value),bind=False,ordinary_writes=0)
make('commit_unknown_reconcile_same_key','recovery',change(('commit','write_result'),'unknown'),bind=False,recovery='reconcile_original_key',ordinary_writes=None)
make('read_failed_bounded_retry','recovery',change(('read','fragment_status',1),'timeout'),read=False,adapt=False,candidate=False,bind=False,recovery='bounded_full_read_original_key',ordinary_writes=0)
# Prior read-failure examples do not trigger automatic retry: recovery lookup is not_started by default.
CASES[-1]['input_changes'].append(dict(path=['recovery','lookup'],value='read_retry_requested'))
make('read_failed_no_retry_budget','recovery',[(('read','fragment_status',1),'timeout'),(('recovery','lookup'),'read_retry_requested'),(('recovery','max_attempts'),0)],read=False,adapt=False,candidate=False,bind=False,recovery='authorized_reconciliation',ordinary_writes=0)
make('unknown_lookup_not_found_no_new_key','recovery',[(('commit','write_result'),'unknown'),(('recovery','lookup'),'not_found')],bind=False,recovery='reconcile_original_key',ordinary_writes=None)
# Pre-freeze independent oracle review, not execution-driven changes.
next(c for c in CASES if c['case_id']=='admission_wrong_members')['expected'].update(read=False,adapt=False)
next(c for c in CASES if c['case_id']=='unknown_format')['expected']['read']=False
BASE['definition_record']=copy.deepcopy(BASE['fixed'])
BASE['lineage_rule']=dict(definition='D1',source_ref='steps.normalize.rows',required_assertions=['execution_origin','platform_authenticity','pagination_end'])
BASE['authority']['implementation']='recomputeimpl1'
BASE['authority_registry']=dict(subject='recompute1',implementation='recomputeimpl1',scope=copy.deepcopy(SLOT),configurations=[dict(copy.deepcopy(BASE['fixed']),check=check) for check in ('required_fields','non_empty','persist_count_equals_source')])
# Checks are separate fixed published workflows in these legitimate variants.
for c in CASES:
 for patch in list(c['input_changes']):
  if patch['path']==['fixed','check']:
   c['input_changes'].append(dict(path=['definition_record','check'],value=patch['value']))
make('root_and_admission_omit_required_pagination','source',[(('root','required_assertions'),['execution_origin']),(('admission','assertions'),['execution_origin'])],source=False,candidate=False,bind=False,ordinary_writes=0)
make('fixed_source_not_from_published_D','identity',[(('fixed','source_ref'),'steps.other.rows'),(('request','source_ref'),'steps.other.rows')],source=False,read=False,adapt=False,content=False,candidate=False,bind=False,ordinary_writes=0)
make('fixed_entity_not_from_published_D','identity',[(('fixed','entity'),'product'),(('fixed','policy_version'),'product_canonical_utc_v1')],source=False,read=False,adapt=False,content=False,candidate=False,bind=False,ordinary_writes=0)
origin_changes=COUNT+[(('count','persist','origin_id'),uid(90)),(('count','receipt_index','origin_id'),uid(90)),(('adapted','persist','origin_id'),uid(90))]
for i in range(2):
 for owner in ('count','adapted'):
  for collection in (('original_receipts','read_receipts') if owner=='count' else ('receipts',)):
   origin_changes.append(((owner,collection,i,'origin_id'),uid(90)))
fail('count_all_consistent_but_wrong_source_origin','count',origin_changes,'read')
reg_changes=COUNT+[(('count','persist','registration_id'),uid(91)),(('adapted','persist','registration_id'),uid(91))]
for i in range(2):
 for owner in ('count','adapted'):
  for collection in (('original_receipts','read_receipts') if owner=='count' else ('receipts',)):
   reg_changes.append(((owner,collection,i,'registration_id'),uid(91)))
fail('count_all_consistent_but_wrong_registration','count',reg_changes,'read')
for name,path,value in [('authority_unregistered_subject',('authority','subject'),'agent'),('authority_unknown_implementation',('authority','implementation'),'unknown'),('authority_wrong_config_policy',('authority_registry','configurations',0,'policy_version'),'other')]:
 make(name,'authority',change(path,value),candidate=False,bind=False,ordinary_writes=0)
# Include published check changes for the count counterexamples appended above.
for c in CASES:
 if any(p['path']==['fixed','check'] for p in c['input_changes']) and not any(p['path']==['definition_record','check'] for p in c['input_changes']):
  c['input_changes'].append(dict(path=['definition_record','check'],value=next(p['value'] for p in c['input_changes'] if p['path']==['fixed','check'])))
for name,value in [('all_trust_missing',{}),('publication_trust_missing',{k:v for k,v in BASE['commit']['current_trust'].items() if k!='publication_implementation'})]:
 make(name,'commit',change(('commit','current_trust'),value),bind=False,ordinary_writes=0)
make('reader_operation_missing','commit',change(('commit','current_operation'),{k:v for k,v in BASE['commit']['current_operation'].items() if k!='reader'}),bind=False,ordinary_writes=0)
for name,value in [('all_costs_missing',{}),('fragment_cost_missing',{'raw_bytes':2000,'enumerations':2}),('cost_bool',{'raw_bytes':True,'fragments':2,'enumerations':2}),('fragment_cost_underreported',{'raw_bytes':2000,'fragments':1,'enumerations':2})]:
 fail(name,'resources',change(('resources','used'),value),'read')
for name,path,value in [('retry_auth_revoked',('commit','auth'),'revoked'),('retry_wrong_tenant',('commit','tenant'),'t2'),('retry_expired_lease',('commit','lease'),'expired'),('retry_reader_operation_revoked',('commit','current_operation','reader'),'revoked'),('retry_reader_registry_revoked',('reader_registry','operation_state'),'revoked'),('retry_budget_exhausted',('recovery','attempts'),2),('retry_time_exhausted',('recovery','elapsed'),10),('retry_new_key_denied',('recovery','key'),'new')]:
 make(name,'recovery',[(('read','fragment_status',1),'timeout'),(('recovery','lookup'),'read_retry_requested'),(path,value)],read=False,adapt=False,candidate=False,bind=False,recovery='authorized_reconciliation',ordinary_writes=0)
# A known offset original must never be rewritten merely to enter UTC-only pure policy.
offset_patches=[]
for loc in [('originals',0,'rows',0,'value'),('read','fragments',0,'rows',0,'value'),('admission','values',0),('registration','values',0)]:
 offset_patches.append((loc+('source_updated_at_raw',),'2026-12-11T00:00:00+00:00'))
fail('offset_original_rewritten_to_Z','adaptation',offset_patches,'adapt')
# Payload None cannot be quietly replaced by a valid default.
none_patches=[]
for loc in [('originals',0,'rows',0,'value'),('read','fragments',0,'rows',0,'value'),('admission','values',0),('registration','values',0)]:
 none_patches.append((loc+('status',),None))
fail('original_None_defaulted_to_valid_status','adaptation',none_patches,'adapt')
SCHEDULES=[]
for gate in ('source_trust','publication_trust','reader_trust','mapping_trust','format_trust','reader_operation','mapping_operation','recompute_operation','publisher_operation','source_root_operation','grant_group_operation'):
 for first in (True,False):
  rev='revoke_'+gate; before=not first
  blocked=gate not in ('publisher_operation','source_root_operation','grant_group_operation')
  bound=before or not blocked
  evidence_invalid=gate.endswith('_trust')
  SCHEDULES.append(dict(case_id=gate+('_revocation_first' if first else '_binding_first'),operations=[rev,'bind'] if first else ['bind',rev],expected=dict(bound=bound,historical_events=int(bound),new_complete=bound and not evidence_invalid)))
F=dict(fixture_id='s3-content-read-boundary-v1',classification='synthetic_only',requirement_chain=['REQ-DATA-002','AC-DATA-002-01','T-DATA-002-01'],external_preconditions=['Service-controlled committed directories, publisher/reader/mapping registries, source evidence and format closure proofs below are independently established synthetic premises, not implemented trust roots or Agent claims.','No snapshot, manifest, registry, type mapping or storage protocol in this fixture is a production DTO or a public API.','Only pre-existing pure content functions execute; no real source, service transaction, HTTP, database or browser is exercised.'],baseline=BASE,cases=CASES,schedules=SCHEDULES,unrun=['real_manifest_publication','storage_reader_and_enumeration','lossless_codec','stable_empty_Rp','platform_and_pagination_roots','metadata_authorization','transaction_CAS_and_concurrency','crash_outbox_and_recovery','HTTP_and_complete','Agent_browser_UAT','Docker_new_build','production_acceptance'])
with DEST.open('x') as f: json.dump(F,f,ensure_ascii=False,indent=2); f.write(chr(10))
print('wrote',DEST,'cases',len(CASES),'schedules',len(SCHEDULES))
