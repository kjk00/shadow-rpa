from copy import deepcopy
import json
from pathlib import Path

H=[{'sequence':1,'type':'attempt.started'},{'sequence':2,'type':'step.started','step_id':'a'}]
T1=dict(history=H,job='running',attempt='running',step='running',step_version=1,watermark=2,started=True,attempt_version=7,stop=False,stop_generation=None,auth='valid',tenant='original',ownership='exact',structure='valid',ledger='continuous',admission='valid',lease='current',fencing='exact',account='held_original',incident=False)
P=dict(events=[{'sequence':3,'type':'step.failed','step_id':'a','result':'known_failure'},{'sequence':4,'type':'invalid.pending_cleanup','step_id':'a'}],proof='verified_same_result',real_start='committed',first_invalid=1)
C=dict(phase='committed',auth='valid',lease='current',fencing='exact',account='held_original',locks='held',reservation='original',existing_key='absent',digest='same',proof='valid')
T2=dict(history=H,job='running',attempt='running',step='running',step_version=1,watermark=2,started=True,attempt_version=8,stop=True,stop_generation='handoff-first-stop',account='held_original',holder='original',service_auth='valid',agent_auth='valid',tenant='original',ownership='exact',proof='valid',handoff='pending',claim='current',cas='current',budget='available',key='marker_same',receipt='absent',cache='absent',fault='none',risk='none')
ZERO={k:0 for k in ('handoffs','stop_facts','candidate_associations','key_markers','attempt_version','audit','outbox','receipts','refusal_cache','handoff_updates','ordinary_steps','ordinary_job','ordinary_ledger','ordinary_watermark','account','data','new_holder')}
CASES=[]
def base_expected(mode):
    return dict(outcome='handoff_committed' if mode=='request' else 'finalized',deltas=deepcopy(ZERO),handoff_state='pending' if mode=='request' else 'finalized',durable_stop=True,stop_after=True,attempt_version_after=8,marker='pending' if mode=='request' else 'finalized',cache='absent',refusal='original_step_order_rejection',agent_response='pending_handoff' if mode=='request' else 'internal_only',fallback_adr24=False,escalate=False,risk_adr21=False,ordinary_snapshot_source='T1' if mode=='request' else 'T2',execution_authority=False,lease_renewal=False,retry_authority=False,closure_authority=False,cleanup_authority=False,safe_proven=False,browser_stopped_proven=False,external_result_settled_proven=False)
def add(name,rule,mode='request',t1=None,p=None,c=None,t2=None,e=None,d=None):
    x=dict(case_id=name,rule=rule,operation=mode,t1=deepcopy(T1),projection=deepcopy(P),commit=deepcopy(C),t2=deepcopy(T2),expected=base_expected(mode))
    for key,changes in [('t1',t1),('projection',p),('commit',c),('t2',t2)]:
        if changes:x[key].update(deepcopy(changes))
    if mode=='request':x['expected']['deltas'].update(handoffs=1,stop_facts=1,candidate_associations=1,key_markers=1,attempt_version=1,audit=1,outbox=1)
    elif mode=='worker':x['expected']['deltas'].update(receipts=1,refusal_cache=0,handoff_updates=1,audit=1,outbox=1)
    else:x['expected'].update(outcome='query_pending',handoff_state='pending',marker='pending',cache='absent',agent_response='pending_handoff')
    if e:x['expected'].update(deepcopy(e))
    if d:x['expected']['deltas'].update(d)
    if mode=='request' and not x['expected']['durable_stop'] and x['expected']['outcome']!='commit_unknown':
        x['t2'].update(stop=False,attempt_version=7,stop_generation=None,handoff='absent')
    CASES.append(x)

add('running_known_failed_commits','合法known failure前缀及原事务提交')
wait=H+[{'sequence':3,'type':'step.waiting_human','step_id':'a'}]
waiting=dict(history=wait,job='waiting_human',attempt='waiting_human',step='waiting_human',step_version=2,watermark=3)
resume=[{'sequence':4,'type':'step.resumed','step_id':'a'},{'sequence':5,'type':'step.failed','step_id':'a','result':'known_failure'},{'sequence':6,'type':'invalid.pending_cleanup','step_id':'a'}]
add('waiting_resumed_failed_keeps_committed_wait','scratch resume不可回写T1',t1=waiting,p=dict(events=resume,first_invalid=2),t2=waiting)
cancel=[{'sequence':3,'type':'step.cancelled','step_id':'a','result':'known_cancelled','safe_stop':True,'result_known':True},{'sequence':4,'type':'invalid.pending_cleanup','step_id':'a'}]
add('active_cancelled_qualified','active cancelled须safe_stop/result_known',p=dict(events=cancel))
add('waiting_active_cancelled_qualified','waiting取消保留waiting源态',t1=waiting,p=dict(events=[dict(cancel[0],sequence=4),dict(cancel[1],sequence=5)]),t2=waiting)
add('cancel_requested_does_not_replace_first_stop','取消命令不是attempt首stop',t1=dict(job='cancel_requested'),t2=dict(job='cancel_requested'))
add('existing_stop_preserves_generation','已有stop原generation不增加版本',t1=dict(stop=True,stop_generation='existing-stop',inflight_terminal_verified=True),t2=dict(attempt_version=7,stop_generation='existing-stop'),e=dict(attempt_version_after=7),d=dict(attempt_version=0))
pending=dict(history=H[:1],step='pending',step_version=0,watermark=1,started=False)
newstart=[{'sequence':2,'type':'step.started','step_id':'a'},{'sequence':3,'type':'step.failed','step_id':'a','result':'known_failure'},{'sequence':4,'type':'invalid.pending_cleanup','step_id':'a'}]
add('scratch_start_independent_real_start','新scratch started需独立真实启动证明',t1=pending,p=dict(events=newstart,first_invalid=2,real_start='independent_verified'),t2=pending)

# No commit: expected zero writes, no new stop guarantee. ADR24 remains separate.
def nohandoff(name,rule,**kw):
    e=dict(outcome='no_handoff',handoff_state='absent',durable_stop=False,stop_after=False,attempt_version_after=7,marker='absent',cache='absent',refusal=None,agent_response='ordinary_rejection',fallback_adr24=True)
    e.update(kw.pop('e',{}));add(name,rule,e=e,d=ZERO,**kw)
for field,value in [('structure','invalid'),('ledger','duplicate_identity'),('ledger','gap'),('admission','closed'),('auth','revoked'),('tenant','other'),('ownership','wrong'),('lease','expired'),('fencing','stale'),('account','new_holder'),('incident',True)]:
    nohandoff('T1_'+field+'_'+str(value).lower(),'T1完整结构/身份/活动准入先行',t1={field:value})
nohandoff('no_stop_trigger_before_semantic_error','合法非stop前缀不能形成known-stop候选',p=dict(events=[dict(P['events'][0],type='step.waiting_human'),P['events'][1]]))
nohandoff('first_invalid_before_known_failure','非法项后失败不能形成前缀',p=dict(events=list(reversed(P['events'])),first_invalid=0))
nohandoff('unknown_result_not_known_stop','unknown结果转ADR21',p=dict(events=[dict(P['events'][0],result='unknown'),P['events'][1]]),e=dict(risk_adr21=True))
nohandoff('unverified_proof','Agent自报不能形成可信proof',p=dict(proof='agent_claim'))
nohandoff('contradictory_proof_before_commit','可信矛盾转ADR21',p=dict(proof='contradictory'),e=dict(risk_adr21=True))
nohandoff('scratch_start_without_real_start','未提交started不是durable真实启动',t1=pending,p=dict(events=newstart,first_invalid=2,real_start='scratch_only'),t2=pending)
nohandoff('cancelled_missing_safe_stop','active cancelled缺safe_stop不合格',p=dict(events=[dict(cancel[0],safe_stop=False),cancel[1]]))
nohandoff('cancelled_missing_result_known','active cancelled缺result_known不合格',p=dict(events=[dict(cancel[0],result_known=False),cancel[1]]))
nohandoff('pending_cancelled_cleanup','pending清扫不作真实active取消',t1=pending,p=dict(events=cancel),t2=pending)
for field,value in [('auth','revoked'),('lease','expired'),('fencing','stale'),('account','new_holder'),('locks','released'),('reservation','lost'),('proof','revoked')]:
    nohandoff('commit_guard_'+field,'提交决策仍须普通权限/锁/key有效',c={field:value})
for phase in ('rollback','database_unavailable','crash_before_commit'):
    nohandoff(phase,'commit前不保证持久stop',c=dict(phase=phase),e=dict(outcome='commit_not_confirmed',agent_response='no_committed_handoff_response'))
unknown={k:None for k in ('handoffs','stop_facts','candidate_associations','key_markers','attempt_version','audit','outbox')}
add('commit_unknown','提交未知不得猜测成败',c=dict(phase='unknown'),e=dict(outcome='commit_unknown',handoff_state='unknown',durable_stop=False,stop_after='unknown',attempt_version_after='unknown',marker='unknown',refusal=None,agent_response='resolve_commit_status'),d=unknown)
add('response_lost_after_commit','提交后响应丢失仍有stop/handoff',c=dict(phase='committed_response_lost'),e=dict(agent_response='response_lost'))
add('same_key_pending_marker_replay','同digest从marker恢复不重投影',c=dict(existing_key='pending_marker'),e=dict(outcome='existing_marker',attempt_version_after=8),d=ZERO)
add('same_key_finalized_marker_replay','已finalized恢复原拒因',c=dict(existing_key='finalized_marker'),e=dict(outcome='existing_marker',handoff_state='finalized',marker='finalized',cache='saved_refusal',agent_response='saved_refusal'),d=ZERO)
nohandoff('same_key_different_digest','原key不同digest不覆写',c=dict(existing_key='pending_marker',digest='different'),e=dict(outcome='key_conflict',agent_response='key_conflict',marker='preserved_existing',fallback_adr24=False,durable_stop=True,stop_after=True,attempt_version_after=8))
nohandoff('ordinary_immutable_response_wins','既存普通响应不能被handoff覆盖',c=dict(existing_key='ordinary_response'),e=dict(outcome='existing_response',agent_response='preserved_existing_response',marker='preserved_existing',fallback_adr24=False))

add('worker_materializes_original_refusal','内部worker物化既有裁决',mode='worker')
add('worker_agent_revoked','Agent撤销不能取消已提交stop',mode='worker',t2=dict(agent_auth='revoked'))
add('worker_old_lease_expired','后续worker不重新要求旧Agent lease',mode='worker',t2=dict(agent_lease='expired'))
add('worker_current_job_waiting_preserved','T2当前waiting不可替代原拒因',mode='worker',t1=waiting,p=dict(events=resume,first_invalid=2),t2=dict(history=wait,job='waiting_human',attempt='waiting_human',step='waiting_human',step_version=2,watermark=3,attempt_version=9),e=dict(attempt_version_after=9))
closedhistory=H+[{'sequence':3,'type':'attempt.failed'}]
closed=dict(history=closedhistory,job='failed',attempt='failed',watermark=3,attempt_version=9,account='released',holder='none')
add('worker_closed_failed_history_preserved','closed只恢复原裁决不改历史',mode='worker',t2=closed,e=dict(attempt_version_after=9))
add('worker_new_running_holder_untouched','closed原attempt与同job新holder分开',mode='worker',t2=dict(closed,job='running',account='held_new',holder='new'),e=dict(attempt_version_after=9))
uncertain=dict(closed,history=H+[{'sequence':3,'type':'attempt.uncertain'}],job='uncertain',attempt='uncertain',account='quarantined_original',holder='original_historical')
add('worker_closed_uncertain_keeps_quarantine','历史uncertain隔离不解除',mode='worker',t2=uncertain,e=dict(attempt_version_after=9))
add('worker_existing_receipt_no_duplicate','已持久receipt不增加重复',mode='worker',t2=dict(receipt='same_saved'),d=dict(receipts=0))
add('worker_finalized_replay_zero','已finalized重复只读',mode='worker',t2=dict(handoff='finalized',receipt='same_saved',cache='saved_refusal',key='finalized_same'),d=ZERO,e=dict(outcome='already_finalized',cache='saved_refusal'))
for field,value in [('service_auth','revoked'),('claim','stale'),('claim','expired'),('cas','stale')]:
    add('worker_'+field+'_'+value,'当前内部身份及claim/CAS必须有效',mode='worker',t2={field:value},d=ZERO,e=dict(outcome='worker_deferred',handoff_state='pending',marker='pending',cache='absent'))
for field,value in [('proof','missing'),('proof','revoked'),('proof','contradictory'),('key','different_digest'),('receipt','contradictory'),('budget','exhausted'),('risk','new_verified_unknown')]:
    add('worker_escalates_'+field+'_'+value,'保留停止/证据并升级不可重算',mode='worker',t2={field:value},d=dict(receipts=0,refusal_cache=0),e=dict(outcome='escalation',handoff_state='escalation',marker='pending',cache='absent',escalate=True,risk_adr21=field=='risk' or value=='contradictory'))
for fault in ('crash_before_commit','rollback','commit_unknown'):
    d=ZERO if fault!='commit_unknown' else {k:(None if k in ('receipts','refusal_cache','handoff_updates','audit','outbox') else 0) for k in ZERO}
    add('worker_'+fault,'worker提交状态不影响此前durable stop',mode='worker',t2=dict(fault=fault),d=d,e=dict(outcome='worker_commit_unknown' if fault=='commit_unknown' else 'worker_deferred',handoff_state='unknown' if fault=='commit_unknown' else 'pending',marker='unknown' if fault=='commit_unknown' else 'pending',cache='unknown' if fault=='commit_unknown' else 'absent'))
add('worker_response_lost_after_finalized','worker完成后响应丢失重复查旧裁决',mode='worker',t2=dict(fault='response_lost'),e=dict(agent_response='internal_response_lost'))
add('query_pending_marker','授权Agent只读pending状态',mode='query')
add('query_finalized_refusal','授权Agent读取已保存原拒因',mode='query',t2=dict(handoff='finalized',key='finalized_same',receipt='same_saved',cache='saved_refusal'),e=dict(outcome='query_finalized',handoff_state='finalized',marker='finalized',cache='saved_refusal',agent_response='saved_refusal'))
for field,value in [('agent_auth','revoked'),('tenant','other'),('ownership','wrong')]:
    add('query_denied_'+field,'当前Agent身份租户所有权先于缓存',mode='query',t2={field:value},e=dict(outcome='query_denied',refusal=None,agent_response='denied'))
add('query_not_found_not_permission','未找到不证明未执行/SAFE/重试',mode='query',t2=dict(handoff='absent',key='absent',stop=False,attempt_version=7,stop_generation=None),e=dict(outcome='query_not_found',handoff_state='absent',durable_stop=False,stop_after=False,attempt_version_after=7,marker='absent',refusal=None,agent_response='not_found'))

# Finalized means receipt/association, never ordinary cache completion.
add('worker_finalized_cache_pending','finalized不代表cache已写',mode='worker',t2=dict(handoff='finalized',receipt='same_saved'),d=ZERO,e=dict(outcome='already_finalized'))
add('worker_cache_from_saved_decision','另事务仅从原裁决写cache',mode='cache_worker',t2=dict(handoff='finalized',receipt='same_saved'),d=dict(refusal_cache=1),e=dict(outcome='cache_committed',handoff_state='finalized',marker='finalized',cache='saved_refusal',agent_response='internal_only'))
add('worker_cache_conflict_escalates','cache冲突保留旧响应并升级',mode='cache_worker',t2=dict(handoff='finalized',receipt='same_saved',cache='different_response'),d=dict(handoff_updates=1,audit=1,outbox=1),e=dict(outcome='escalation',handoff_state='escalation',marker='pending',cache='preserved_conflict',escalate=True,agent_response='internal_only'))
add('worker_active_new_holder_escalates','active原attempt已换holder不可篡改新holder',mode='worker',t2=dict(account='held_new',holder='new'),d=dict(receipts=0,refusal_cache=0),e=dict(outcome='escalation',handoff_state='escalation',marker='pending',escalate=True))
add('worker_stop_missing_escalates','stop丢失不得worker补写或假接收',mode='worker',t2=dict(stop=False,stop_generation=None),d=dict(receipts=0,refusal_cache=0),e=dict(outcome='escalation',handoff_state='escalation',marker='pending',escalate=True,stop_after=False,durable_stop=False))
add('worker_old_handoff_receipt_immutable','已有ADR24同事实接收不改旧快照',mode='worker',t2=dict(receipt='same_saved',receipt_snapshot='prior_stop_snapshot'),d=dict(receipts=0))



add('new_key_same_fact_existing_stop','跨原key同事实复用fact但追加本请求关联',t1=dict(stop=True,stop_generation='existing-stop',inflight_terminal_verified=True,fact_identity='same'),t2=dict(attempt_version=7,stop_generation='existing-stop'),d=dict(stop_facts=0,attempt_version=0),e=dict(attempt_version_after=7))
add('worker_existing_incident_quarantine','同原holder/token既存incident隔离只读保留',mode='worker',t2=dict(account='quarantined_original',existing_incident_verified=True))
add('worker_unverified_quarantine_escalates','未经核实quarantine不能伪造接收',mode='worker',t2=dict(account='quarantined_original'),d=dict(receipts=0,refusal_cache=0),e=dict(outcome='escalation',handoff_state='escalation',marker='pending',escalate=True))
add('worker_wrong_token_escalates','旧worker不能作用于更换token',mode='worker',t2=dict(token_binding='stale'),d=dict(receipts=0,refusal_cache=0),e=dict(outcome='escalation',handoff_state='escalation',marker='pending',escalate=True))


for field,value in [('tenant','other'),('ownership','wrong'),('incident',True),('public_pair','closed')]:
    nohandoff('commit_guard_'+field,'H1当前租户归属风险配对仍须合法',c={field:value})
add('marker_recovery_old_lease_expired','marker恢复不要求旧普通lease',c=dict(existing_key='pending_marker'),t1=dict(lease='expired'),e=dict(outcome='existing_marker'),d=ZERO)
add('marker_recovery_closed_newholder','当前closed新holder不改原marker裁决',c=dict(existing_key='pending_marker'),t2=dict(closed,job='running',account='held_new',holder='new'),e=dict(outcome='existing_marker'),d=ZERO)
add('marker_recovery_revoked_agent_denied','当前Agent撤销不能读marker',c=dict(existing_key='pending_marker'),t2=dict(agent_auth='revoked'),e=dict(outcome='recovery_denied',refusal=None,agent_response='denied'),d=ZERO)
for field,value in [('tenant','other'),('ownership','wrong')]:
    add('worker_scope_denied_'+field,'维护服务作用域及历史绑定必须正确',mode='worker',t2={field:value},d=ZERO,e=dict(outcome='worker_deferred',handoff_state='pending',marker='pending'))


add('marker_finalized_cache_pending','接收finalized但cache尚未提交时同key恢复',c=dict(existing_key='finalized_marker'),t2=dict(handoff='finalized',receipt='same_saved',cache='absent'),e=dict(outcome='existing_marker',handoff_state='finalized',marker='finalized',cache='absent',agent_response='pending_cache'),d=ZERO)
add('query_finalized_cache_pending','查询finalized不得假报cache已存在',mode='query',t2=dict(handoff='finalized',receipt='same_saved',cache='absent'),e=dict(outcome='query_finalized_cache_pending',handoff_state='finalized',marker='finalized',cache='absent',agent_response='pending_cache'))

# Freeze explicit phase identities and immutable snapshot sources.
for x in CASES:
    t,e=x['t1'],x['expected']
    if x['case_id']=='same_key_finalized_marker_replay':x['t2'].update(handoff='finalized',receipt='same_saved',cache='saved_refusal',key='finalized_same')
    for field,value in dict(tenant='original',ownership='exact',incident=False,public_pair='active_original').items():x['commit'].setdefault(field,value)
    if e['outcome']=='no_handoff':e['fallback_adr24']=x['case_id'].startswith('commit_guard_')
    if x['commit']['existing_key']!='absent':
        e['ordinary_snapshot_source']='T2'
        if x['commit']['existing_key'] in ('pending_marker','finalized_marker'):e['attempt_version_after']=x['t2']['attempt_version']
    x['phase_mapping']={'T1':'H0 committed ordinary source','commit':'H1 original transaction decision','T2':'H2 later materialization observation'}
    if x['case_id']=='commit_unknown':
        x['t2'].update(stop=None,attempt_version=None,stop_generation=None,handoff='unknown',observation='commit_unknown')
    if x['case_id']=='worker_current_job_waiting_preserved':
        x['t2']['attempt_version']=8;e['attempt_version_after']=8
    if x['case_id'] in ('worker_existing_receipt_no_duplicate','worker_old_handoff_receipt_immutable'):
        t.update(stop=True,stop_generation='existing-stop',inflight_terminal_verified=True)
        x['t2'].update(attempt_version=7,stop_generation='existing-stop');e['attempt_version_after']=7
    snapshot={key:t[key] for key in ('job','attempt','step','step_version','watermark','started')}
    snapshot.update(outcome='stop_recorded',stop=True,stop_generation=t['stop_generation'] if t['stop'] else 'handoff-first-stop',attempt_version=t['attempt_version']+int(not t['stop']))
    x['planned_handoff_snapshot']=snapshot
    known=(x['operation']!='request' and x['t2']['handoff']!='absent') or e['outcome'] in ('handoff_committed','existing_marker','key_conflict','recovery_denied')
    x['handoff_snapshot']=snapshot if known else None
    x['saved_receipt_snapshot']=dict(snapshot,origin='ADR24' if x['case_id'] in ('worker_existing_receipt_no_duplicate','worker_old_handoff_receipt_immutable') else 'H2_prior_materialization') if x['t2']['receipt']=='same_saved' else None
    x['expected_receipt_snapshot']=None
    if x['operation'] in ('worker','cache_worker','query') and (e['outcome'] in ('finalized','already_finalized','cache_committed','query_finalized','query_finalized_cache_pending') or x['t2']['receipt']=='same_saved'):
        x['expected_receipt_snapshot']=x['saved_receipt_snapshot'] or dict(snapshot,origin='H1')

F=dict(fixture_id='s3-durable-rejection-handoff-v1',classification='synthetic_only',fallback_adr24_means='may_revalidate_qualified_T1_under_ADR24_no_authority_or_commit_guarantee',requirement_chain=['REQ-EXEC-001','AC-EXEC-001-01','T-EXEC-001-01'],workflow_steps=['a'],original_refusal='original_step_order_rejection',facts_are_verified_service_symbols_not_agent_wire_claims=True,internal_states_not_public_job_states=['pending','finalized','escalation'],zero_deltas=ZERO,cases=CASES,planned_runtime_contexts=[dict(id='RT-HANDOFF-%02d'%i,status='planned/not_run') for i in range(1,21)])
Path('docs/test-fixtures/s3-durable-rejection-handoff-v1.json').write_text(json.dumps(F,ensure_ascii=False,indent=2)+'\n')
print('Wrote fixed cases:',len(CASES))
