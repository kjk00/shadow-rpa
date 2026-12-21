"""Independent M0 audit: no test oracle or business imports."""
import csv, hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
F=json.loads((ROOT/'docs/test-fixtures/s3-origin-context-grant-v1.json').read_text())
n=0
def check(value,label):
 global n
 n+=1
 if not value: raise AssertionError(label)
check(len({c['case_id'] for c in F['cases']})==len(F['cases']),'unique cases')
for c in F['cases']:
 label,f,e,cat=c['case_id'],c['facts'],c['expected'],c['category']
 if cat=='register':
  want=dict(auth='valid',tenant='original',agent='original',attempt='original',definition='fixed',producer='published_normalize',entity='matching',source='matching',input_attempt='original',members='independently_verified',count='service_verified',trust='current',verification_actor='control_plane_verifier',execution_provenance='independently_verified')
  bad=[k for k,v in want.items() if f[k]!=v]
  check((e['registration']=='eligible_other_gates_required')==(not bad),label)
 elif cat=='registration_reuse':
  same=f['members']=='same' and f['entity']=='same' and f['execution_identity']=='same'
  result='denied' if f['input_trust']!='current' else 'original_registration' if same else 'registration_conflict'
  check(e['registration']==result,label)
  check(e['registration_delta']==0 and e['original_immutable'] is True,(label,'history'))
 elif cat=='issue':
  identity=f['auth']=='valid' and f['owner']=='original_agent'
  if f['key']=='committed': result='identity_denied' if not identity else 'saved_grant_response' if f['digest']=='same' else 'key_conflict'
  else:
   gates=(identity,f['attempt']=='original',f['fencing']=='exact',f['origin']=='registered_exact',f['registration_revision']=='exact',f['trust_epoch']=='current',f['persist_eligibility']=='current',f['ordinary_admission'],f.get('group_state','issued')=='issued')
   result='denied' if not all(gates) else 'existing_canonical_context' if f.get('existing_group','absent')=='present' else 'grant_eligible_other_gates_required'
  check(e['issue']==result,label)
  check(e['new_group_delta']==int(result=='grant_eligible_other_gates_required'),(label,'group cardinality'))
 elif cat=='resolve':
  want=dict(auth='valid',tenant='original',agent='original',attempt='original',fencing='exact',definition='fixed',handle='known',origin='exact',trust_epoch='current')
  check((e['lookup']=='bound_context_other_gates_required')==all(f[k]==v for k,v in want.items()),label)
 elif cat=='submit':
  if not(f['auth']=='valid' and f['visible'] and f['historical_owner']): result='identity_denied'
  elif f['saved_key']: result='saved_response' if f['digest']=='same' and f['exact_handle'] else 'key_conflict'
  else:
   gates=(f['ordinary_admission'],f['lease']=='current',not f['stop'],f['context_state'] in ('issued','closed'),f['registration_revision']=='exact',f['trust_epoch']=='current',f['authorization_revision']=='current',f['input_revision']=='current',f['handle_generation']=='current')
   if not all(gates): result='denied'
   elif f['batch']=='committed': result='original_receipt' if f['origin']=='same' else 'batch_origin_conflict'
   elif f['context_state']!='issued' or f['persist_eligibility']!='current': result='denied'
   else: result='new_batch_eligible_other_gates_required'
  check(e['submit']==result,label)
  delta=int(result=='new_batch_eligible_other_gates_required')
  check(e['receipt_delta']==delta and e['business_delta']==delta,(label,'proposed atomic deltas'))
  check(e['execution_authority_proven'] is False,(label,'partial gate'))
 elif cat=='state':
  check(e['receipt_evidence_trusted']==(f['registered_trust_epoch']==f['current_trust_epoch']),(label,'trust independent from grant'))
  check(e['historical_receipts_preserved'] is True,(label,'retained history'))
  check(e['ordinary_reopen_allowed'] is False and e['alias_separate_authority'] is False,(label,'no bypass'))
 elif cat=='transaction':
  delta=None if f['phase']=='unknown' else int(f['phase']=='committed')
  for key in ('grant','response','audit','outbox'): check(e[key]==delta,(label,key))
  for key in ('business','receipt','budget','step','lifecycle'): check(e[key]==0,(label,key))
  check(e['must_resolve_original_key']==(f['phase']=='unknown'),(label,'unknown preserved'))
  check(e['reissue_new_identity_allowed'] is False,(label,'original identity'))
 else: raise AssertionError(('unhandled category',cat))
a,alias,other=F['aliases']
check(a['context_id']!=alias['context_id'],'distinct aliases')
for k in ('group','generation','canonical_origin','registration','registration_revision'): check(a[k]==alias[k],('fixed alias binding',k))
check(a['canonical_origin']!=other['canonical_origin'] and a['registration']==other['registration'],'distinct persist same input')
h=F['group_history']; state=h['initial']['state'];gen=h['initial']['generation'];rev=h['initial']['authorization_revision']
for t in h['transitions']:
 if t['operation']=='close' and state=='issued':state='closed';rev+=1
 elif t['operation']=='revoke' and state!='revoked':state='revoked';gen+=1;rev+=1
 elif t['operation']!='repeat_revoke':raise AssertionError('unknown transition')
 check((state,gen,rev)==(t['state'],t['generation'],t['authorization_revision']),'group state/generation/revision')
 check(t['trust_epoch']==h['initial']['trust_epoch'],'authorization does not change source trust')
 check(t['old_alias_new_key_allowed']==('committed_batch_only' if state=='closed' else False),'shared alias rights')
for schedule in F['group_revocation_schedules']:
 revoked,gen,receipts,observed=False,1,[],[]
 for action in schedule['actions']:
  if action=='group_revoke_commit':revoked=True;gen+=1;observed.append('group_revoked')
  elif action=='records_commit':
   observed.append('records_denied' if revoked else 'new_receipt_committed')
   if not revoked:receipts.append('r1')
  else:raise AssertionError('unknown group schedule action')
 check(observed==schedule['expected_outcomes'],schedule['schedule_id'])
 check(receipts==schedule['final_receipts'] and gen==schedule['final_generation'],'grant ordered history')
 check(schedule['input_trust_unchanged'] is True and schedule['receipt_evidence_trusted'] is True,'separate grant/source trust')
for h in F['serialized_schedules']:
 trusted,receipts,observed=True,[],[]
 for action in h['actions']:
  if action=='input_trust_revoke_commit': trusted=False;observed.append('trust_revoked')
  elif action=='records_commit':
   observed.append('new_receipt_committed' if trusted else 'records_denied')
   if trusted:receipts.append('r1')
  else:raise AssertionError(('unhandled action',action))
 check(observed==h['expected_outcomes'],h['schedule_id'])
 check(receipts==h['final_receipts'] and h['final_trust']=='revoked',(h['schedule_id'],'members preserved'))
 check(h['new_execution_authority'] is False,(h['schedule_id'],'no authority'))
# Extra review-only symbolic group revocation orders, not actual concurrency.
for order in (('records','revoke'),('revoke','records')):
 state,generation,revision,receipts='issued',1,1,[]
 for action in order:
  if action=='revoke':state='revoked';generation+=1;revision+=1
  elif state=='issued':receipts.append('r1')
 check(generation==2 and revision==2,'one group revoke')
 for handle in (a,alias):check(handle['generation']!=generation,'all old aliases stale')
 check(receipts==(['r1'] if order[0]=='records' else []),'grant revoke retains prior receipt')
 check(a['canonical_origin']==alias['canonical_origin'],'revocation does not change origin')
rows=list(csv.DictReader((ROOT/'docs/traceability.csv').read_text().splitlines()))
check(len(rows)==42 and all((r['status'],r['evidence'])==('planned','not_run') for r in rows),'trace unexecuted')
m=json.loads((ROOT/'docs/test-reports/evidence/s3-origin-context-grant-review-protected-inputs.txt').read_text())
for name,digest in m['sha256'].items():check(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,('protected',name))
src=sorted(str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
check(src==m['src_files'],'source exact set')
print(json.dumps(dict(cases=len(F['cases']),assertions=n,failures=0,fixture_input_trust_histories=len(F['serialized_schedules']),fixture_group_revoke_histories=len(F['group_revocation_schedules']),group_transitions=len(F['group_history']['transitions']),extra_review_grant_histories=2,protected_files=len(m['sha256']),source_files=len(src),classification='M0 synthetic static invariants only')))
