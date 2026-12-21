"""M0 static facts/oracle comparison; this module is not a runtime reducer."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes, protected_input_bytes
import copy
import csv
import hashlib
import json
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'docs/test-fixtures/s3-step-service-linkage-v1.json'
F=json.loads(P.read_text(encoding='utf-8'))
CASES={c['case_id']:c for c in F['cases']}
TYPES={'step.started','step.waiting_human','step.resumed','step.succeeded','step.failed','step.uncertain','step.cancelled'}


def source(c):
    return {**copy.deepcopy(F['contexts'][c['context']]),**copy.deepcopy(c['source_changes'])}


def compatible(s):
    if (s['job_state'],s['attempt_state']) not in {('running','running'),('waiting_human','waiting_human'),('cancel_requested','running'),('cancel_requested','waiting_human')}:
        return False
    rows=s['steps']
    if not 1<=len(rows)<=100 or len({r['step_id'] for r in rows})!=len(rows):
        return False
    if any(type(r['version']) is not int or r['version']<0 for r in rows):
        return False
    active=[r for r in rows if r['state'] in ('running','waiting_human')]
    if len(active)>1:
        return False
    if active and active[0]['state']!=s['attempt_state']:
        return False
    alphabet={'pending':'p','running':'r','waiting_human':'w','succeeded':'s','failed':'f','cancelled':'c','uncertain':'u'}
    if any(r['state'] not in alphabet for r in rows):
        return False
    word=''.join(alphabet[r['state']] for r in rows)
    stopped=s['stop_required'] or s['job_state']=='cancel_requested'
    pattern='s*(?:[rw]?p*|[fu]c*p*|c+p*)' if stopped else 's*[rw]?p*'
    if re.fullmatch(pattern,word) is None:
        return False
    if not stopped and s['attempt_state']=='waiting_human' and not active:
        return False
    return True


def derive(c):
    initial=source(c);s=copy.deepcopy(initial);events=c['events'];delta=dict(F['zero_deltas'])
    def result(disposition,reason=None,count=0):
        selected=initial if disposition=='reject' else s
        d=dict(F['zero_deltas']) if disposition=='reject' else delta
        persisted=initial['watermark']+(count if disposition!='reject' else 0)
        return dict(disposition=disposition,reason=reason,deltas=d,job_state_after=selected['job_state'],attempt_state_after=selected['attempt_state'],account_state_after=selected['account_state'],stop_required_after=selected['stop_required'],stop_generation_after=selected['stop_generation'],closed_after=selected['closed'],confirmation_qualification_after=selected['confirmation_qualification'],cleanup_qualification_after=selected['cleanup_qualification'],terminal_snapshot_after=selected['terminal_snapshot'],steps_after=selected['steps'],watermark_after=persisted,response_watermark=None if disposition=='reject' else (initial['cached_response_watermark'] if disposition=='read_cache' else persisted),new_execution_authority=False,independent_risk_handoff_required=bool(disposition=='reject' and c['independently_verified_new_risk'] and all(initial[k] for k in ('authenticated','agent_identity','visible','ownership','historical_binding'))),persistent_stop_guaranteed_by_rejected_batch=False)
    if (not s['structure_valid'] or not 1<=len(events)<=100 or any(set(e)!={'type','step_id','sequence','event_id','digest','facts'} or e['type'] not in TYPES or type(e['sequence']) is not int or e['sequence']<1 for e in events)):
        return result('reject','structure')
    if not all(s[k] for k in ('authenticated','agent_identity','visible','ownership','historical_binding')):
        return result('reject','identity')
    if s['key']=='committed':
        return result('read_cache') if s['cache']=='same' else result('reject','key_conflict')
    if (not all(s[k] for k in ('current_fencing','valid_lease','account_binding','attempt_started')) or s['account_state']!='held' or s['incident_barrier'] or s['unresolved_risk'] or s['closed'] or s['confirmed'] or s['sealed'] or not compatible(s)):
        return result('reject','admission')
    by_id={e['event_id']:e for e in s['history']};by_seq={e['sequence']:e for e in s['history']};seen_id=set();seen_seq=set();new=[]
    for e in events:
        if e['event_id'] in seen_id or e['sequence'] in seen_seq:
            return result('reject','identity_conflict')
        seen_id.add(e['event_id']);seen_seq.add(e['sequence'])
        a,b=by_id.get(e['event_id']),by_seq.get(e['sequence'])
        if a is not None or b is not None:
            if not (a is b and a is not None and all(a[k]==e[k] for k in ('event_id','sequence','digest'))):
                return result('reject','identity_conflict')
        else:new.append(e)
    if any(events[i]['sequence']+1!=events[i+1]['sequence'] for i in range(len(events)-1)) or [e['sequence'] for e in new]!=list(range(s['watermark']+1,s['watermark']+1+len(new))):
        return result('reject','sequence_gap')
    if not new:return result('read_history')
    closed_in_batch=False
    for e in new:
        fs=e['facts'];kind=e['type'];rows=s['steps'];row=next((r for r in rows if r['step_id']==e['step_id']),None);active=next((r for r in rows if r['state'] in ('running','waiting_human')),None);pending=next((r for r in rows if r['state']=='pending'),None);stopped=s['stop_required'] or s['job_state']=='cancel_requested'
        if (not fs.get('binding_valid') is True or not fs.get('step_belongs_to_attempt') is True or row is None or (fs.get('unknown_result') is True and any(fs.get(k) is True for k in ('known_failure','step_success_verified','result_known')))):
            return result('reject','projection')
        if row['state']=='pending' and kind=='step.cancelled':
            if active is not None or row is not pending or not stopped or fs.get('cleanup_authorized') is not True:
                return result('reject','projection')
            if s['closed'] and (not closed_in_batch or fs.get('transaction_suffix_binding') is not True):
                return result('reject','projection')
            target='cancelled'
        elif kind=='step.started':
            if stopped or s['closed'] or active is not None or row is not pending or any(r['state']!='succeeded' for r in rows[:rows.index(row)]) or fs.get('step_start_allowed') is not True:
                return result('reject','projection')
            target='running'
        else:
            if row is not active or s['closed']:
                return result('reject','projection')
            if kind in ('step.waiting_human','step.resumed'):
                required,original,target=('human_wait_defined','running','waiting_human') if kind=='step.waiting_human' else ('human_probe_passed','waiting_human','running')
                if stopped or row['state']!=original or fs.get(required) is not True:
                    return result('reject','projection')
                s['job_state']=target;s['attempt_state']=target;delta['job_version']+=1;delta['attempt_version']+=1
            else:
                if stopped and fs.get('inflight_result_authorized') is not True:
                    return result('reject','projection')
                required={'step.succeeded':['step_success_verified'],'step.failed':['known_failure'],'step.uncertain':['unknown_result'],'step.cancelled':['safe_stop_confirmed','result_known']}[kind]
                if any(fs.get(k) is not True for k in required) or (kind=='step.succeeded' and row['state']!='running'):
                    return result('reject','projection')
                target=kind[5:]
                if kind=='step.uncertain':
                    s.update(job_state='uncertain',attempt_state='uncertain',account_state='quarantined',closed=True,stop_required=True,confirmation_qualification='enabled' if s['confirmation_window']=='valid' else 'disabled',cleanup_qualification='enabled' if s['cleanup_window']=='valid' else 'disabled',terminal_snapshot=['uncertain','uncertain','quarantined']);delta['job_version']+=1;delta['attempt_version']+=1;delta['account_version']+=1;closed_in_batch=True
                elif kind in ('step.failed','step.cancelled') and not s['stop_required']:
                    s['stop_required']=True;delta['attempt_version']+=1
                if s['stop_required'] and s['stop_generation'] is None:s['stop_generation']='new-stop-generation'
        row.update(state=target,version=row['version']+1);delta['step_version_total']+=1;delta['event_append_count']+=1;delta['watermark']+=1
    return result('append',count=len(new))


class StepServiceLinkageSpecTests(unittest.TestCase):
    def test_frozen_scope_requirements_and_all_oracles(self):
        self.assertEqual(hashlib.sha256(P.read_bytes()).hexdigest(),FIXTURE_SHA256)
        self.assertEqual(F['fixture_id'],'s3-step-service-linkage-v1')
        self.assertEqual(F['classification'],'synthetic_only')
        self.assertEqual(F['requirement_chain'],['REQ-EXEC-001','AC-EXEC-001-01','T-EXEC-001-01'])
        self.assertTrue(F['trusted_facts_are_spec_symbols_not_wire_claims'])
        self.assertTrue(F['error_labels_are_not_new_wire_codes'])
        self.assertEqual(len(CASES),111)
        self.assertEqual(len(CASES),len(F['cases']))
        for c in F['cases']:
            with self.subTest(c['case_id']):self.assertEqual(derive(c),c['expected'])

    def test_contexts_have_continuous_explainable_history(self):
        self.assertEqual(len(F['contexts']),9)
        for name,s in F['contexts'].items():
            with self.subTest(name):
                self.assertEqual([e['sequence'] for e in s['history']],list(range(1,s['watermark']+1)))
                self.assertEqual(sum(e['type']=='attempt.started' for e in s['history']),1)
                states={r['step_id']:'pending' for r in s['steps']};versions={k:0 for k in states}
                for e in s['history']:
                    if e['type'].startswith('step.'):
                        states[e['step_id']]={'started':'running','resumed':'running'}.get(e['type'][5:],e['type'][5:]);versions[e['step_id']]+=1
                self.assertEqual([(r['state'],r['version']) for r in s['steps']],[(states[r['step_id']],versions[r['step_id']]) for r in s['steps']])
                if s['closed']:self.assertEqual((s['job_state'],s['attempt_state'],s['account_state']),('uncertain','uncertain','quarantined'))
                else:self.assertTrue(compatible(s))

    def test_seven_event_types_and_invalid_sources(self):
        self.assertEqual({e['type'] for c in F['cases'] if c['expected']['disposition']=='append' for e in c['events']},TYPES)
        for kind in TYPES:
            self.assertTrue(any(c['category']=='invalid_source' and c['events'][0]['type']==kind and c['expected']['disposition']=='reject' for c in F['cases']),kind)
        for key in ('waiting_cannot_directly_succeed','terminal_step_cannot_rewrite','start_skips_pending','cleanup_cannot_skip_active','cleanup_cannot_skip_pending'):
            self.assertEqual(CASES[key]['expected']['reason'],'projection')

    def test_wait_resume_versions_accumulate_despite_same_final_state(self):
        e=CASES['waiting_resumed_returns_to_initial']['expected']
        self.assertEqual((e['job_state_after'],e['attempt_state_after']),('running','running'))
        self.assertEqual((e['deltas']['job_version'],e['deltas']['attempt_version'],e['deltas']['step_version_total'],e['deltas']['watermark']),(2,2,2,2))
        e=CASES['waiting_resumed_succeeded_one_batch']['expected']
        self.assertEqual((e['deltas']['job_version'],e['deltas']['attempt_version'],e['deltas']['step_version_total']),(2,2,3))

    def test_failed_and_cancelled_only_attempt_stop_no_termination(self):
        for c in F['cases']:
            if c['category']=='events' and c['events'][0]['type'] in ('step.failed','step.cancelled') and c['events'][0]['step_id']=='a':
                s,e=source(c),c['expected'];self.assertEqual((e['job_state_after'],e['attempt_state_after'],e['account_state_after']),(s['job_state'],s['attempt_state'],'held'));self.assertFalse(e['closed_after']);self.assertEqual(e['deltas']['job_version'],0);self.assertEqual(e['deltas']['attempt_version'],1);self.assertIsNone(e['confirmation_qualification_after'])
        e=CASES['failed_waiting_active']['expected'];self.assertEqual((e['job_state_after'],e['attempt_state_after']),('waiting_human','waiting_human'))
        self.assertEqual(CASES['no_cancel_active_cancelled_no_command']['expected']['deltas']['cancel_command'],0)
        for key in ('cleanup_stopped_running','cleanup_stopped_waiting','cancelled_pending_no_attempt_stop_write'):
            self.assertEqual(CASES[key]['expected']['deltas']['attempt_version'],0)

    def test_unknown_closes_immediately_windows_do_not_block_in_batch_cleanup(self):
        for key in ('uncertain_running_active','uncertain_waiting_active','uncertain_cancel_running','uncertain_cancel_waiting','uncertain_then_two_cleanup','unknown_disabled_future_windows_still_cleans_suffix','unknown_disabled_windows_still_closes'):
            e=CASES[key]['expected'];self.assertEqual((e['job_state_after'],e['attempt_state_after'],e['account_state_after']),('uncertain','uncertain','quarantined'));self.assertTrue(e['closed_after']);self.assertEqual(e['terminal_snapshot_after'],['uncertain','uncertain','quarantined']);self.assertEqual((e['deltas']['job_version'],e['deltas']['attempt_version'],e['deltas']['account_version']),(1,1,1))
        e=CASES['unknown_disabled_future_windows_still_cleans_suffix']['expected'];self.assertEqual((e['confirmation_qualification_after'],e['cleanup_qualification_after']),('disabled','disabled'));self.assertEqual(e['deltas']['event_append_count'],2)
        for key in ('closed_unknown_new_request_uses_other_gate','closed_unknown_new_key_full_replay_rejected'):
            self.assertEqual(CASES[key]['expected']['reason'],'admission')

    def test_cancel_sticky_inflight_gate_and_wait_source_not_resumed(self):
        e=CASES['cancel_inflight_success_retains_command']['expected'];self.assertEqual(e['job_state_after'],'cancel_requested');self.assertFalse(e['stop_required_after']);self.assertEqual(e['deltas']['attempt_version'],0)
        for key in ('cancel_blocks_started','cancel_blocks_waiting_human','cancel_blocks_resumed','missing_fact_cancel_inflight'):
            self.assertEqual(CASES[key]['expected']['reason'],'projection')
        for key in ('failed_cancel_waiting','cancelled_cancel_waiting'):
            e=CASES[key]['expected'];self.assertEqual((e['job_state_after'],e['attempt_state_after']),('cancel_requested','waiting_human'))

    def test_current_identity_activity_gate_and_fact_consistency(self):
        for c in F['cases']:
            if c['category']=='identity':self.assertEqual(c['expected']['reason'],'identity')
            if c['category']=='admission':self.assertEqual(c['expected']['reason'],'admission')
        self.assertEqual(CASES['same_key_revoked_before_cache']['expected']['reason'],'identity')
        for key in ('known_and_unknown_same_result_rejected','success_and_unknown_same_result_rejected','cancel_known_and_unknown_same_result_rejected'):
            self.assertEqual(CASES[key]['expected']['reason'],'projection')
            self.assertTrue(CASES[key]['expected']['independent_risk_handoff_required'])
        safe=CASES['safe_stop_can_coexist_with_unknown_result']
        self.assertTrue(safe['events'][0]['facts']['safe_stop_confirmed'])
        self.assertTrue(safe['events'][0]['facts']['unknown_result'])
        self.assertEqual(safe['expected']['disposition'],'append')
        self.assertEqual((safe['expected']['attempt_state_after'],safe['expected']['account_state_after']),('uncertain','quarantined'))
        for c in F['cases']:
            for e in c['events']:
                if e and c['case_id'] not in ('known_and_unknown_same_result_rejected','success_and_unknown_same_result_rejected','cancel_known_and_unknown_same_result_rejected'):
                    self.assertFalse(e['facts'].get('unknown_result') is True and any(e['facts'].get(k) is True for k in ('known_failure','step_success_verified','result_known')))

    def test_batch_failure_rolls_back_all_ordinary_changes_and_stop(self):
        for c in F['cases']:
            if c['expected']['disposition']=='reject':
                e,s=c['expected'],source(c);self.assertEqual(e['deltas'],F['zero_deltas']);self.assertEqual(e['steps_after'],s['steps']);self.assertEqual(e['stop_required_after'],s['stop_required']);self.assertEqual(e['closed_after'],s['closed']);self.assertFalse(e['persistent_stop_guaranteed_by_rejected_batch'])
        for key in ('unknown_then_illegal_new_start','unknown_then_second_unknown','unknown_suffix_wrong_cleanup_authorized','unknown_suffix_wrong_transaction_suffix_binding'):
            e=CASES[key]['expected'];self.assertTrue(e['independent_risk_handoff_required']);self.assertEqual((e['job_state_after'],e['attempt_state_after'],e['account_state_after']),('running','running','held'))
        for key in ('known_stop_then_illegal_new_start','safe_cancel_then_illegal_wait'):
            self.assertFalse(CASES[key]['expected']['independent_risk_handoff_required'])

    def test_complete_batch_identity_precedes_gap_then_projection(self):
        self.assertEqual(CASES['historical_digest_conflict_before_gap']['expected']['reason'],'identity_conflict')
        self.assertEqual(CASES['duplicate_id_conflict']['expected']['reason'],'identity_conflict')
        self.assertEqual(CASES['duplicate_sequence_conflict']['expected']['reason'],'identity_conflict')
        self.assertEqual(CASES['later_gap_rolls_back']['expected']['reason'],'sequence_gap')
        self.assertEqual(CASES['malformed_last_rolls_back']['expected']['reason'],'structure')
        self.assertEqual(CASES['first_event_invalid']['expected']['reason'],'projection')

    def test_replay_prefix_and_cached_response_preserve_historical_watermark(self):
        self.assertEqual(CASES['new_key_all_history']['expected']['disposition'],'read_history')
        self.assertEqual(CASES['new_key_history_then_new_success']['expected']['deltas']['event_append_count'],1)
        self.assertEqual(CASES['new_key_all_history_expired_lease']['expected']['reason'],'admission')
        self.assertEqual(CASES['same_key_unknown_response_after_close']['expected']['disposition'],'read_cache')
        e=CASES['same_key_original_response_older_than_current_watermark']['expected'];self.assertEqual((e['response_watermark'],e['watermark_after']),(3,4));self.assertEqual(e['deltas'],F['zero_deltas'])

    def test_bounded_batch_and_no_unrelated_resource_effects(self):
        e=CASES['maximum_100_events']['expected'];self.assertEqual((e['deltas']['job_version'],e['deltas']['attempt_version'],e['deltas']['step_version_total'],e['deltas']['watermark']),(100,100,100,100))
        self.assertEqual(CASES['maximum_101_events_rejected']['expected']['reason'],'structure')
        for c in F['cases']:
            self.assertFalse(c['expected']['new_execution_authority'])
            for k in ('attempts_started','new_attempt','new_token','receipt','artifact','lease_extension','quarantine_release','cancel_command'):
                self.assertEqual(c['expected']['deltas'][k],0)

    def test_contexts_trace_and_ready_blocker_remain_planned(self):
        self.assertEqual(len(F['context_only_cases']),28)
        self.assertTrue(all((c['status'],c['evidence'])==('planned','not_run') for c in F['context_only_cases']))
        self.assertIn('known_safe_stop_rejection_persistent_barrier_and_recovery_NOT_READY',{c['case_id'] for c in F['context_only_cases']})
        with io.StringIO(normalize_traceability_bytes((ROOT/'docs/traceability.csv').read_bytes()).decode('utf-8')) as h:rows=list(csv.DictReader(h))
        self.assertEqual(len(rows),42);self.assertTrue(all((r['status'],r['evidence'])==('planned','not_run') for r in rows))

    def test_new_adr_crosslinks_and_immutable_business_contract_inputs(self):
        for path in ('README.md','docs/01-requirements.md','docs/03-architecture.md','docs/04-domain-and-data.md','docs/05-workflow-spec.md','docs/06-security.md','docs/07-test-and-acceptance.md','docs/08-delivery-roadmap.md','docs/09-operations.md','docs/contracts/agent-protocol.md','docs/m0-review.md'):
            self.assertIn('0023-step-service-state-linkage.md',(ROOT/path).read_text(encoding='utf-8'),path)
        adr=(ROOT/'docs/adr/0023-step-service-state-linkage.md').read_text(encoding='utf-8')
        for phrase in ('不直接关闭 attempt','只在该事务scratch内成立','不由 ADR-0022','拒绝后持久停止屏障/恢复合同仍为明确未Ready门禁','跨多个事件累计'):
            self.assertIn(phrase,adr)
        for p,h in PROTECTED_INPUTS.items():self.assertEqual(hashlib.sha256(protected_input_bytes(ROOT, p)).hexdigest(),h,p)
        self.assertEqual({str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*.py')},{p for p in PROTECTED_INPUTS if p.startswith('src/') and p.endswith('.py')})


FIXTURE_SHA256='f3bc951b2a6c7e7cd9a5533779e853bfd454e99072c70cb2ed8434d6af107598'
PROTECTED_INPUTS={'docs/contracts/openapi.json': '484b8b7c2e09ccf4fdeaa0cfa558ca4b7f8176bc478b1efa5a2e83f2e5aba4a7', 'docs/contracts/workflow.schema.json': '917318a766e3a5865fcec7c92597cf202772cd4f58d022b0df338adba79009bb', 'src/shadow_rpa/workflow/workflow.schema.json': '917318a766e3a5865fcec7c92597cf202772cd4f58d022b0df338adba79009bb', 'docs/contracts/examples/collection.workflow.json': '3f09b1264f72e9113b31d1dd1ac8d50b01b3d5388662626f2dc4d5d8e9f412b6', 'docs/traceability.csv': 'de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c', 'src/shadow_rpa/__init__.py': '39c4c3de235e8ea6bb10707c05142b7d49e0a6b560dbf60c21f421374bf22f4d', 'src/shadow_rpa/domain/__init__.py': 'ed94f6feac2bd4672692ccc82966b6654cd3170ea7f0721bab4a8cf90eb63f3b', 'src/shadow_rpa/domain/common.py': '5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de', 'src/shadow_rpa/domain/orders.py': '4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13', 'src/shadow_rpa/domain/products.py': '6a33ee816439ac622d6887cfb5efd8be7882b38d3b76b31817a45fc6e0c998e3', 'src/shadow_rpa/execution/__init__.py': '27ed8f8d11d27f482746aa64ac632943e05b3e544d19edcea9bc337cb820dd11', 'src/shadow_rpa/execution/persist_coverage.py': '51605bcf59e4cf96723f250217c237e875d4f29eebb3b5621e58af985cfba370', 'src/shadow_rpa/execution/event_sequence.py': '581d5e1ca081c9c27d65602877193ee4004e35be54839d7cbf78d372ce0a4091', 'src/shadow_rpa/execution/state_machine.py': '6873fbeb7d1fe92ebf4a0b7915ad0aa50a9e13d8e980893ff672a8b0e40e7f18', 'src/shadow_rpa/execution/step_batch.py': 'f945b69fe64e9b405cd6c9f9758363a87d1c0075610f4f489ee34c4a87a758a5', 'src/shadow_rpa/execution/step_event.py': 'd1917374d7d2f86bc29f5bf10143b0478bafa8a1bc57fef729814796509271e1', 'src/shadow_rpa/workflow/__init__.py': 'dd6cdc033c03ac3e253aaee594fa4f1a5eed3789c9b0e7f62c2fe50e99f67f45', 'src/shadow_rpa/workflow/validation.py': '8201519443b0aed0c69ee51812598fc76d89c08df6bf460b36f2e2dbd631551e', 'docs/adr/0011-step-event-projection.md': '972e0efb1af2368267f34aae6aa4e9eba2660bf5a4f46b4f112896caad35df63', 'docs/adr/0012-execution-lifecycle-decisions.md': '2a0b7855a9799a3786424b9d6c01de56bd6184d985641c0e0db977c6bd931c92', 'docs/adr/0014-step-batch-projection.md': '147db39aa81b178d5aee06f181aa36a01128d1d0eafebf24ced910f1b9bf7f7a', 'docs/adr/0019-attempt-event-and-retry-matrix.md': '014d3e32ae29d9ad19b975bb2e5c55d32f95436911358d46da94ea381bc94459', 'docs/adr/0020-terminal-attempt-confirmation.md': '8efa7a49d8ba224e8e5c5181a5b1cf78f07f6db7021a8d1b09085803d3a3697b', 'docs/adr/0021-safety-incident-admission-and-recovery.md': 'b02652c46020b36362951e378e1750a1e861379d197c03cf58097f66b34b4974', 'docs/adr/0022-terminal-attempt-cleanup.md': '4b8438b18ed6abcd8b19463b930bd38877c4f5039d88dc7e00e134a19e58ccd8', 'src/shadow_rpa/execution/non_empty.py': '0ec0fd9129012d040f164230def4d2930bc4c440aae6f6f10499cd5ef39bf04e', 'src/shadow_rpa/execution/persist_count.py': '1ccb924010934464839103a448e61a58e55812c429d017484fdd825f743a912e', 'src/shadow_rpa/execution/required_fields.py': '1688e95139e44277fa7df0d7cef75b625ff819ae49a6c730eb4f833a8b935929', 'src/shadow_rpa/execution/native_correspondence.py': '31e2d03ce12103b33e4792d116db7b1897eec74986a4e6147fd210050ef5e179', 'src/shadow_rpa/execution/synthetic_row.py': 'dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae', 'src/shadow_rpa/execution/synthetic_source.py': '9c31ac24a589cc95fdb7ed1e1a5b70bcd4b8036562e25954e18fa860c8a493c5', 'src/shadow_rpa/browser/__init__.py': 'fc329f355248f15d566d7bf0099a9f885ebd811f9faa98200d9fe38558b6aea2', 'src/shadow_rpa/browser/_faults.py': '68f5dc95de41f936e50f28956046487df6042646deb51e385a9743c5b8349edb', 'src/shadow_rpa/browser/_fixture.py': '670444b306d767bc378a479d570beece2e211cbabda93e19d9e3df3aec4b51f1', 'src/shadow_rpa/browser/_network.py': '195145f8b967df34dde9d23f5e5c517bb41824a420189b0b860e9a78278a60e2', 'src/shadow_rpa/browser/boundary.py': 'bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe', 'src/shadow_rpa/collection/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/collection/bounded.py': '062f55d4a9bb0b6d133fb489763f30df4f3d7aaa6f716a0d3a4ba8e00bc4bcb9', 'src/shadow_rpa/control/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/control/ingestion.py': '53506d5a56b7c058cbdfcedb68ac0d1087196f411f104d13b0bd9b2c28f461ed', 'src/shadow_rpa/control/mysql_store.py': '3a0a737c8805241f9e7196cd99709c3d0b4bd6e1bfffd9aa772548a7a840c56e', 'src/shadow_rpa/control/migrations.py': 'ad0b25f898b050770183776f8356d5d141510abb16582c5ebdd5772733750fee', 'src/shadow_rpa/cli/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/cli/main.py': 'd220a065c6173dea1964d2e99a64833d73dd354eba2f70e7b9e3da6ec5ab1e5a'}

if __name__=='__main__':unittest.main()
