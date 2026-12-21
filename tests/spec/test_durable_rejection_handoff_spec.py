"""S3.8 independent synthetic specification checks; no business implementation or TDD."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes, protected_input_bytes
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[2]
FIXTURE=ROOT/'docs/test-fixtures/s3-durable-rejection-handoff-v1.json'
F=json.loads(FIXTURE.read_text(encoding='utf-8'))
CASES={c['case_id']:c for c in F['cases']}
ACTIVE={'running','waiting_human'}

def history_snapshot(history):
    state='pending';version=0;started=False;attempt='running'
    assert history and history[0]=={'sequence':1,'type':'attempt.started'}
    assert sum(x['type']=='attempt.started' for x in history)==1
    for seq,event in enumerate(history,1):
        assert event['sequence']==seq
        kind=event['type']
        if kind.startswith('step.'):
            assert event['step_id']=='a'
            target=kind[5:]
            assert (state,target) in {('pending','started'),('running','waiting_human'),('running','failed'),('running','cancelled'),('waiting_human','cancelled'),('waiting_human','resumed')}
            state={'started':'running','resumed':'running'}.get(target,target)
            started|=target=='started';version+=1
            if target=='waiting_human':attempt='waiting_human'
            if target=='resumed':attempt='running'
        elif kind in ('attempt.failed','attempt.uncertain'):
            assert attempt in ACTIVE;attempt=kind[8:]
        else:assert kind=='attempt.started'
    return dict(step=state,step_version=version,watermark=len(history),started=started,attempt=attempt)

def t1_admitted(t):
    return (t['auth']=='valid' and t['tenant']=='original' and t['ownership']=='exact'
        and t['structure']=='valid' and t['ledger']=='continuous' and t['admission']=='valid'
        and t['attempt'] in ACTIVE and t['job'] in (t['attempt'],'cancel_requested')
        and t['lease']=='current' and t['fencing']=='exact' and t['account']=='held_original' and not t['incident']
        and (not t['stop'] or t.get('inflight_terminal_verified',False)))

def lawful_prefix(c):
    t,p=c['t1'],c['projection'];bad=p['first_invalid'];events=p['events']
    if bad is None or bad<=0 or bad>=len(events):return False
    if not events[bad]['type'].startswith('invalid.'):return False
    if p['proof']!='verified_same_result':return False
    if not (t['started'] or p['real_start']=='independent_verified'):return False
    state=t['step'];trigger=False
    for offset,event in enumerate(events[:bad],t['watermark']+1):
        if event['sequence']!=offset or event.get('step_id')!='a':return False
        kind=event['type']
        if kind=='step.started' and state=='pending':state='running'
        elif kind=='step.resumed' and state=='waiting_human':state='running'
        elif kind=='step.failed' and state=='running' and event.get('result')=='known_failure':
            state='failed';trigger=True
        elif kind=='step.cancelled' and state in ACTIVE and event.get('safe_stop') is True and event.get('result_known') is True:
            state='cancelled';trigger=True
        else:return False
    return trigger

def commit_admitted(c):
    return all(c[k]==v for k,v in dict(auth='valid',lease='current',fencing='exact',account='held_original',locks='held',reservation='original',proof='valid',tenant='original',ownership='exact',incident=False,public_pair='active_original').items())

def expected_from_facts(c):
    t,p,k,s=c['t1'],c['projection'],c['commit'],c['t2'];mode=c['operation'];d=dict(F['zero_deltas'])
    e=dict(outcome='handoff_committed' if mode=='request' else 'finalized',deltas=d,handoff_state='pending' if mode=='request' else 'finalized',durable_stop=True,stop_after=True,attempt_version_after=8,marker='pending' if mode=='request' else 'finalized',cache='absent',refusal=F['original_refusal'],agent_response='pending_handoff' if mode=='request' else 'internal_only',fallback_adr24=False,escalate=False,risk_adr21=False,ordinary_snapshot_source='T1' if mode=='request' else 'T2',execution_authority=False,lease_renewal=False,retry_authority=False,closure_authority=False,cleanup_authority=False,safe_proven=False,browser_stopped_proven=False,external_result_settled_proven=False)
    if mode=='request':
        if k['existing_key'] in ('pending_marker','finalized_marker'):
            e.update(ordinary_snapshot_source='T2',attempt_version_after=s['attempt_version'])
            if s['agent_auth']!='valid' or s['tenant']!='original' or s['ownership']!='exact':
                e.update(outcome='recovery_denied',refusal=None,agent_response='denied');return e
            if k['digest']!='same':
                e.update(outcome='key_conflict',handoff_state='absent',marker='preserved_existing',refusal=None,agent_response='key_conflict')
            else:
                e['outcome']='existing_marker'
                if k['existing_key']=='finalized_marker':e.update(handoff_state='finalized',marker='finalized',cache=s['cache'],agent_response='saved_refusal' if s['cache']=='saved_refusal' else 'pending_cache')
            return e
        if k['existing_key']=='ordinary_response' and s['agent_auth']=='valid' and s['tenant']=='original' and s['ownership']=='exact':
            e['ordinary_snapshot_source']='T2'
            e.update(outcome='existing_response',handoff_state='absent',durable_stop=False,stop_after=False,attempt_version_after=7,marker='preserved_existing',refusal=None,agent_response='preserved_existing_response');return e
        if not t1_admitted(t) or not lawful_prefix(c) or not commit_admitted(k):
            e.update(outcome='no_handoff',handoff_state='absent',durable_stop=False,stop_after=False,attempt_version_after=7,marker='absent',refusal=None,agent_response='ordinary_rejection',fallback_adr24=t1_admitted(t) and lawful_prefix(c) and not commit_admitted(k))
            if p['first_invalid'] is None:e.update(agent_response='ordinary_path',fallback_adr24=False)
            e['risk_adr21']=p['proof']=='contradictory' or any(x.get('result')=='unknown' for x in p['events'])
            return e
        if k['phase'] in ('rollback','database_unavailable','crash_before_commit'):
            e.update(outcome='commit_not_confirmed',handoff_state='absent',durable_stop=False,stop_after=False,attempt_version_after=7,marker='absent',refusal=None,agent_response='no_committed_handoff_response',fallback_adr24=True);return e
        if k['phase']=='unknown':
            e.update(outcome='commit_unknown',handoff_state='unknown',durable_stop=False,stop_after='unknown',attempt_version_after='unknown',marker='unknown',refusal=None,agent_response='resolve_commit_status')
            for name in ('handoffs','stop_facts','candidate_associations','key_markers','attempt_version','audit','outbox'):d[name]=None
            return e
        d.update(handoffs=1,stop_facts=int(t.get('fact_identity')!='same'),candidate_associations=1,key_markers=1,attempt_version=int(not t['stop']),audit=1,outbox=1)
        e['attempt_version_after']=t['attempt_version']+int(not t['stop'])
        if k['phase']=='committed_response_lost':e['agent_response']='response_lost'
        return e
    e.update(durable_stop=s['stop'],stop_after=s['stop'],attempt_version_after=s['attempt_version'])
    if mode=='query':
        e.update(outcome='query_pending',handoff_state='pending',marker='pending',agent_response='pending_handoff')
        if s['agent_auth']!='valid' or s['tenant']!='original' or s['ownership']!='exact':
            e.update(outcome='query_denied',refusal=None,agent_response='denied')
        elif s['handoff']=='absent':
            e.update(outcome='query_not_found',handoff_state='absent',marker='absent',refusal=None,agent_response='not_found')
        elif s['handoff']=='finalized':
            e.update(outcome='query_finalized' if s['cache']=='saved_refusal' else 'query_finalized_cache_pending',handoff_state='finalized',marker='finalized',cache=s['cache'],agent_response='saved_refusal' if s['cache']=='saved_refusal' else 'pending_cache')
        return e
    if s['service_auth']!='valid' or s['tenant']!='original' or s['ownership']!='exact' or s['claim']!='current' or s['cas']!='current':
        e.update(outcome='worker_deferred',handoff_state='pending',marker='pending');return e
    escalation=(s['proof']!='valid' or s['key']=='different_digest' or s['receipt']=='contradictory' or s['budget']=='exhausted' or s['risk']!='none'
        or not s['stop'] or (s['attempt'] in ACTIVE and (s['holder']!='original' or not (s['account']=='held_original' or s['account']=='quarantined_original' and s.get('existing_incident_verified',False)) or s.get('token_binding','exact')!='exact'))
        or s['cache']=='different_response')
    if escalation:
        d.update(handoff_updates=1,audit=1,outbox=1)
        e.update(outcome='escalation',handoff_state='escalation',marker='pending',escalate=True,risk_adr21=s['proof']=='contradictory' or s['receipt']=='contradictory' or s['risk']!='none')
        if s['cache']=='different_response':e['cache']='preserved_conflict'
        return e
    if mode=='cache_worker':
        assert s['handoff']=='finalized' and s['receipt']=='same_saved'
        d['refusal_cache']=1;e.update(outcome='cache_committed',cache='saved_refusal');return e
    if s['handoff']=='finalized':
        e['outcome']='already_finalized';e['cache']=s['cache'];return e
    if s['fault'] in ('crash_before_commit','rollback','commit_unknown'):
        e.update(outcome='worker_commit_unknown' if s['fault']=='commit_unknown' else 'worker_deferred',handoff_state='unknown' if s['fault']=='commit_unknown' else 'pending',marker='unknown' if s['fault']=='commit_unknown' else 'pending',cache='unknown' if s['fault']=='commit_unknown' else 'absent')
        if s['fault']=='commit_unknown':
            for name in ('receipts','refusal_cache','handoff_updates','audit','outbox'):d[name]=None
        return e
    d.update(receipts=int(s['receipt']!='same_saved'),handoff_updates=1,audit=1,outbox=1)
    if s['fault']=='response_lost':e['agent_response']='internal_response_lost'
    return e

class DurableRejectionHandoffSpecTests(unittest.TestCase):
    def test_fixture_identity_scope_and_requirement_chain(self):
        self.assertEqual(hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),FIXTURE_SHA256)
        self.assertEqual(F['fixture_id'],'s3-durable-rejection-handoff-v1')
        self.assertEqual(F['classification'],'synthetic_only')
        self.assertEqual(F['requirement_chain'],['REQ-EXEC-001','AC-EXEC-001-01','T-EXEC-001-01'])
        self.assertTrue(F['facts_are_verified_service_symbols_not_agent_wire_claims'])
        self.assertEqual(len(CASES),94);self.assertEqual(len(F['cases']),94)

    def test_explicit_expectations_match_independent_fact_predicates(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):self.assertEqual(expected_from_facts(c),c['expected'])

    def test_all_T1_T2_committed_histories_reconstruct(self):
        for c in F['cases']:
            for key in ('t1','t2'):
                with self.subTest(c['case_id'],key=key):
                    s=c[key];actual=history_snapshot(s['history'])
                    self.assertEqual(actual,{k:s[k] for k in actual})
                    if s['attempt'] in ACTIVE:self.assertIn(s['job'],(s['attempt'],'cancel_requested'))
                    if s['stop']:self.assertIsNotNone(s['stop_generation'])

    def test_scratch_resume_never_replaces_authoritative_wait(self):
        c=CASES['waiting_resumed_failed_keeps_committed_wait']
        self.assertEqual([x['type'] for x in c['projection']['events']],['step.resumed','step.failed','invalid.pending_cleanup'])
        self.assertEqual(c['t1']['history'],c['t2']['history'])
        self.assertEqual((c['t2']['step'],c['t2']['watermark'],c['t2']['step_version']),('waiting_human',3,2))

    def test_new_scratch_started_requires_independent_real_start(self):
        for name in ('scratch_start_independent_real_start','scratch_start_without_real_start'):
            c=CASES[name];self.assertFalse(c['t1']['started']);self.assertFalse(c['t2']['started'])
            self.assertEqual(c['t1']['history'],[{'sequence':1,'type':'attempt.started'}])
            self.assertEqual(c['expected']['deltas']['ordinary_steps'],0)
        self.assertTrue(lawful_prefix(CASES['scratch_start_independent_real_start']))
        self.assertFalse(lawful_prefix(CASES['scratch_start_without_real_start']))

    def test_request_commit_boundary_and_failure_have_no_new_guarantee(self):
        for c in F['cases']:
            if c['operation']!='request':continue
            e=c['expected']
            if c['case_id'].startswith('commit_guard_') or e['outcome']=='commit_not_confirmed':
                self.assertFalse(e['durable_stop']);self.assertEqual(e['deltas'],F['zero_deltas'])
            if e['outcome']=='handoff_committed':
                self.assertTrue(t1_admitted(c['t1']));self.assertTrue(lawful_prefix(c));self.assertTrue(commit_admitted(c['commit']))
                self.assertEqual((e['deltas']['handoffs'],e['deltas']['key_markers'],e['deltas']['audit'],e['deltas']['outbox']),(1,1,1,1))

    def test_handoff_unknown_is_not_success_or_rollback(self):
        e=CASES['commit_unknown']['expected']
        self.assertFalse(e['durable_stop']);self.assertEqual(e['stop_after'],'unknown')
        self.assertIsNone(e['deltas']['attempt_version']);self.assertEqual(e['agent_response'],'resolve_commit_status')

    def test_marker_replays_and_digest_conflicts_do_not_reproject(self):
        for name in ('same_key_pending_marker_replay','same_key_finalized_marker_replay','same_key_different_digest','ordinary_immutable_response_wins'):
            self.assertEqual(CASES[name]['expected']['deltas'],F['zero_deltas'])
        self.assertEqual(CASES['same_key_different_digest']['expected']['marker'],'preserved_existing')

    def test_all_ordinary_and_unrelated_resources_remain_zero(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):
                for name in ('ordinary_steps','ordinary_job','ordinary_ledger','ordinary_watermark','account','data','new_holder'):
                    self.assertEqual(c['expected']['deltas'][name],0)

    def test_worker_never_repeats_first_stop_or_changes_closed_history(self):
        for c in F['cases']:
            if c['operation']!='request':self.assertEqual(c['expected']['deltas']['attempt_version'],0)
        for name in ('worker_closed_failed_history_preserved','worker_new_running_holder_untouched','worker_closed_uncertain_keeps_quarantine'):
            c=CASES[name];self.assertEqual(c['t2']['history'][-1]['sequence'],3)
            self.assertIn(c['t2']['attempt'],('failed','uncertain'));self.assertEqual(c['expected']['attempt_version_after'],9)

    def test_worker_current_service_auth_and_agent_auth_are_distinct(self):
        self.assertEqual(CASES['worker_agent_revoked']['expected']['outcome'],'finalized')
        self.assertEqual(CASES['query_denied_agent_auth']['expected']['outcome'],'query_denied')
        self.assertEqual(CASES['worker_service_auth_revoked']['expected']['outcome'],'worker_deferred')
        self.assertTrue(CASES['worker_service_auth_revoked']['expected']['durable_stop'])

    def test_stale_claim_cas_and_budget_cannot_finalize(self):
        for name in ('worker_claim_stale','worker_claim_expired','worker_cas_stale'):
            self.assertEqual(CASES[name]['expected']['deltas'],F['zero_deltas'])
            self.assertEqual(CASES[name]['expected']['handoff_state'],'pending')
        self.assertEqual(CASES['worker_escalates_budget_exhausted']['expected']['handoff_state'],'escalation')

    def test_proof_loss_contradiction_and_new_risk_preserve_old_refusal(self):
        for c in F['cases']:
            if c['expected']['escalate']:
                self.assertEqual(c['expected']['refusal'],F['original_refusal'])
                self.assertEqual(c['expected']['deltas']['receipts'],0)
                self.assertEqual(c['expected']['deltas']['attempt_version'],0)
        self.assertTrue(CASES['worker_escalates_proof_contradictory']['expected']['risk_adr21'])

    def test_finalized_and_cache_are_separate_transactions(self):
        e=CASES['worker_materializes_original_refusal']['expected']
        self.assertEqual((e['deltas']['receipts'],e['deltas']['handoff_updates'],e['deltas']['refusal_cache']),(1,1,0))
        self.assertEqual(e['cache'],'absent')
        e=CASES['worker_cache_from_saved_decision']['expected']
        self.assertEqual((e['deltas']['receipts'],e['deltas']['handoff_updates'],e['deltas']['refusal_cache']),(0,0,1))
        self.assertEqual(CASES['worker_finalized_cache_pending']['expected']['cache'],'absent')

    def test_no_new_execution_safety_or_lifecycle_authority(self):
        for c in F['cases']:
            for flag in ('execution_authority','lease_renewal','retry_authority','closure_authority','cleanup_authority','safe_proven','browser_stopped_proven','external_result_settled_proven'):
                self.assertIs(c['expected'][flag],False)

    def test_protected_inputs_and_exact_source_set_unchanged(self):
        m=json.loads((ROOT/'docs/test-reports/evidence/s3-claim-recovery-jcs-successor-2026-12-21.json').read_text())
        self.assertEqual(m['manifest_id'],'claim-response-recovery-jcs-successor-2026-12-21-v1')
        for name,digest in m['sha256'].items():
            with self.subTest(name):self.assertEqual(hashlib.sha256(protected_input_bytes(ROOT, name)).hexdigest(),digest)
        self.assertEqual(sorted(str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts),m['exact_src_files'])

    def test_trace_and_runtime_acceptance_stay_planned_not_run(self):
        rows=list(csv.DictReader(normalize_traceability_bytes((ROOT/'docs/traceability.csv').read_bytes()).decode('utf-8').splitlines()))
        self.assertEqual(len(rows),42)
        for row in rows:self.assertEqual((row['status'],row['evidence']),('planned','not_run'))
        self.assertEqual(len(F['planned_runtime_contexts']),20)
        self.assertEqual({x['status'] for x in F['planned_runtime_contexts']},{'planned/not_run'})

    def test_H1_snapshot_and_H2_receipt_never_recompute_original_decision(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):
                t,h=c['t1'],c['planned_handoff_snapshot']
                for key in ('job','attempt','step','step_version','watermark','started'):
                    self.assertEqual(h[key],t[key])
                self.assertEqual(h['attempt_version'],t['attempt_version']+int(not t['stop']))
                self.assertEqual(h['outcome'],'stop_recorded')
                r=c['expected_receipt_snapshot']
                if r is not None:
                    self.assertEqual(r,c['saved_receipt_snapshot'] or dict(h,origin='H1'))
                    self.assertEqual(r['outcome'],'stop_recorded')
                self.assertEqual(c['phase_mapping']['commit'],'H1 original transaction decision')

    def test_postcommit_history_has_no_new_ordinary_actions(self):
        for c in F['cases']:
            if c['operation'] not in ('worker','cache_worker'):continue
            with self.subTest(c['case_id']):
                before,after=c['t1']['history'],c['t2']['history']
                self.assertEqual(after[:len(before)],before)
                for event in after[len(before):]:
                    self.assertIn(event['type'],('attempt.failed','attempt.uncertain'))
                if c['t2']['stop']:
                    expected=c['handoff_snapshot']['attempt_version']+len(after)-len(before)
                    self.assertEqual(c['t2']['attempt_version'],expected)

    def test_cross_key_fact_identity_and_existing_stop_are_distinct(self):
        e=CASES['new_key_same_fact_existing_stop']['expected']
        self.assertEqual((e['deltas']['handoffs'],e['deltas']['candidate_associations'],e['deltas']['stop_facts'],e['deltas']['attempt_version']),(1,1,0,0))
        self.assertTrue(CASES['existing_stop_preserves_generation']['t1']['inflight_terminal_verified'])

    def test_handoff_recovery_does_not_reapply_ordinary_admission(self):
        from copy import deepcopy
        c=deepcopy(CASES['same_key_pending_marker_replay'])
        c['t1']['lease']='expired'
        self.assertEqual(expected_from_facts(c)['outcome'],'existing_marker')

    def test_H1_current_tenant_ownership_risk_pair_are_explicit(self):
        for c in F['cases']:
            self.assertTrue({'tenant','ownership','incident','public_pair'} <= set(c['commit']))

    def test_no_qualification_does_not_authorize_ADR24_fallback(self):
        for name in ('T1_structure_invalid','T1_ledger_gap','unverified_proof','scratch_start_without_real_start'):
            self.assertFalse(CASES[name]['expected']['fallback_adr24'])

    def test_worker_service_scope_precedes_saved_context(self):
        from copy import deepcopy
        c=deepcopy(CASES['worker_materializes_original_refusal'])
        c['t2']['tenant']='other'
        self.assertEqual(expected_from_facts(c)['outcome'],'worker_deferred')

    def test_uncommitted_plan_is_not_a_persistent_H1_snapshot(self):
        for name in ('T1_structure_invalid','rollback','commit_unknown'):
            self.assertIsNone(CASES[name]['handoff_snapshot'])

    def test_prior_H2_receipt_is_not_prior_ADR24_history(self):
        self.assertEqual(CASES['worker_finalized_replay_zero']['saved_receipt_snapshot']['origin'],'H2_prior_materialization')

    def test_finalized_query_does_not_invent_absent_cache(self):
        from copy import deepcopy
        c=deepcopy(CASES['query_finalized_refusal']);c['t2']['cache']='absent'
        self.assertEqual(expected_from_facts(c)['cache'],'absent')
        c=deepcopy(CASES['same_key_finalized_marker_replay']);c['t2']['cache']='absent'
        self.assertEqual(expected_from_facts(c)['cache'],'absent')

    def test_adr25_explicitly_preserves_old_route_and_pending_decisions(self):
        text=(ROOT/'docs/adr/0025-durable-rejection-handoff.md').read_text()
        for phrase in ('拟定','ADR-0024','scratch','marker','CAS','finalized','cache','SAFE','planned/not_run'):
            self.assertIn(phrase,text)
        self.assertEqual(F['internal_states_not_public_job_states'],['pending','finalized','escalation'])

FIXTURE_SHA256='b6b3498d90d575bc6937f28b1326f632f3cbb00bcf933ba29e316d89b64c8f50'
