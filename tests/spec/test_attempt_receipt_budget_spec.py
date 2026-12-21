"""S3.9 synthetic specification checks; no business service implementation or TDD."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes, protected_input_bytes
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[2]
PATH=ROOT/'docs/test-fixtures/s3-attempt-receipt-budget-v1.json'
F=json.loads(PATH.read_text())
REG=F['receipt_registry']
CASES={c['case_id']:c for c in F['cases']}

def source_valid(s):
    ids=s['receipt_ids']
    if not(len(ids)==len(set(ids))==s['used_counter']<=F['receipt_limit']):return False
    if any(i not in REG or REG[i]['tenant']!='tenant-original' or REG[i]['attempt']!='attempt-original' for i in ids):return False
    batches=[REG[i]['batch'] for i in ids]
    return len(batches)==len(set(batches)) and batches==s['committed_batch_order']

def identity(q):return q['auth']=='valid' and q['tenant']=='original' and q['ownership']=='exact'
def ordinary(q):
    return q['lease']=='current' and q['account']=='held_original' and q['fencing']=='exact' and not q['stop'] and not q['cancel_requested'] and not q['incident'] and q['attempt']=='running'
def commit_guard(q):
    return q['auth']=='valid' and q['tenant']=='original' and q['attempt']=='running' and q['ownership']=='exact' and q['lease']=='current' and q['account']=='held_original' and q['fencing']=='exact' and not q['stop'] and not q['cancel_requested'] and not q['incident']

def infer_outcome(c):
    s=F['snapshots'][c['snapshot']]
    if c['operation']=='zero_persist':return 'no_records_request' if c['verified_zero_input'] else 'zero_not_proven'
    q=c['request']
    if c['operation']=='complete_receipt_gate_only':
        ids=q['receipt_ids'];valid=(identity(q) and source_valid(s) and len(ids)<=1000 and len(ids)==len(set(ids)) and set(ids)<=set(s['receipt_ids']))
        if q['outcome']=='succeeded':valid=valid and set(ids)==set(s['receipt_ids'])
        return 'receipt_set_valid_other_gates_required' if valid else 'receipt_set_rejected'
    if not identity(q):return 'identity_denied'
    if q['key']!='absent':
        if q['key_request_digest']!='same' or q['request_digest']!=c['saved_key']['request_digest']:return 'key_conflict'
        return 'key_replay' if 'response_receipt' in c['saved_key'] else 'refusal_key_replay'
    if q['structure']!='valid' or q['content_check']!='valid' or not(1<=q['records_count']<=500) or q['encoded_bytes']>2097152:return 'invalid_request'
    if not ordinary(q):return 'admission_rejected'
    if not commit_guard(c['commit']):return 'commit_guard_rejected'
    if not source_valid(s):return 'source_inconsistent'
    prior=[REG[i] for i in s['receipt_ids'] if REG[i]['batch']==q['batch']]
    if prior:
        return 'batch_replay' if (prior[0]['entity'],prior[0]['content_digest'])==(q['entity'],q['content_digest']) else 'batch_conflict'
    if len(s['receipt_ids'])==F['receipt_limit']:return 'budget_exhausted'
    phase=c['commit']['phase']
    if phase in ('rollback','crash_before_commit'):return 'commit_rolled_back'
    if phase=='unknown':return 'commit_unknown'
    return 'new_receipt'

class AttemptReceiptBudgetSpecTests(unittest.TestCase):
    def test_fixture_scope_identity_and_chain(self):
        self.assertEqual(hashlib.sha256(PATH.read_bytes()).hexdigest(),FIXTURE_SHA256)
        self.assertEqual(F['requirement_chain'],['REQ-DATA-002','AC-DATA-002-01','T-DATA-002-01'])
        self.assertEqual(F['receipt_limit'],1000)
        self.assertTrue(F['facts_are_service_verified_symbols_not_wire_fields'])
        self.assertEqual((len(F['cases']),len(CASES)),(85,85))

    def test_explicit_snapshots_reconstruct_receipt_membership(self):
        for n in (0,1,998,999,1000,1001):
            with self.subTest(n=n):
                s=F['snapshots'][f'count-{n}']
                self.assertEqual(s['receipt_ids'],[f'r{i:04d}' for i in range(1,n+1)])
                self.assertEqual(s['committed_batch_order'],[REG[i]['batch'] for i in s['receipt_ids']])
                self.assertEqual(s['used_counter'],n)
                self.assertEqual(len({REG[i]['batch'] for i in s['receipt_ids']}),n)
        self.assertTrue(source_valid(F['snapshots']['count-1000']))
        for bad in ('count-1001','counter-too-high','counter-too-low','duplicate-member'):
            self.assertFalse(source_valid(F['snapshots'][bad]))

    def test_all_explicit_outcomes_match_independent_predicates(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):self.assertEqual(infer_outcome(c),c['expected']['outcome'])

    def test_deltas_are_receipt_atomic_and_lifecycle_zero(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):
                e=c['expected'];d=e['deltas'];kind=e['outcome'];s=F['snapshots'][c['snapshot']]
                for key in ('event_ledger','event_watermark','step','job','attempt_lifecycle_version','account','stop','retry_budget','lease','fencing'):
                    self.assertEqual(d[key],0)
                if kind=='new_receipt':
                    self.assertEqual((d['receipts'],d['budget'],d['business_commit_groups']),(1,1,1))
                    self.assertEqual(e['budget_after'],s['used_counter']+1)
                    self.assertLessEqual(e['budget_after'],1000)
                elif kind=='commit_unknown':
                    self.assertEqual((d['receipts'],d['budget'],d['business_commit_groups']),(None,None,None))
                    self.assertEqual(e['budget_after'],'unknown')
                else:
                    self.assertEqual(d,F['zero_deltas']);self.assertEqual(e['budget_after'],s['used_counter'])
                self.assertTrue(e['data_and_receipts_preserved'])
                for key in ('new_execution_authority','safe_proven','ordinary_attempt_closed'):self.assertFalse(e[key])

    def test_new_receipt_count_equations_and_shared_scope(self):
        for c in F['cases']:
            if c['expected']['outcome']!='new_receipt':continue
            p=c['proposed_receipt'];q=c['request']
            with self.subTest(c['case_id']):
                self.assertEqual(p['accepted'],p['inserted']+p['updated']+p['unchanged'])
                self.assertEqual(p['accepted'],q['records_count'])
                self.assertEqual((p['batch'],p['entity'],p['content_digest']),(q['batch'],q['entity'],q['content_digest']))
        ids=F['snapshots']['count-1000']['receipt_ids']
        self.assertEqual({REG[i]['entity'] for i in ids},{'order','product'})
        self.assertEqual({REG[i]['persist_origin_symbol'] for i in ids},{'persist-A','persist-B'})
        self.assertEqual(CASES['new_product_shares_last_slot']['expected']['budget_after'],1000)
        self.assertEqual(CASES['product_cannot_get_second_budget']['expected']['outcome'],'budget_exhausted')

    def test_new_batch_same_content_and_unchanged_still_consume(self):
        for name in ('new_batch_same_content_counts','new_batch_all_unchanged_counts'):
            self.assertEqual(CASES[name]['expected']['deltas']['budget'],1)
        c=CASES['new_batch_all_unchanged_counts'];self.assertEqual((c['proposed_receipt']['inserted'],c['proposed_receipt']['unchanged']),(0,1))
        self.assertEqual(REG['r0001']['content_digest'],REG['r0002']['content_digest'])
        self.assertEqual(REG['r0001']['entity'],REG['r0002']['entity'])
        self.assertEqual(F['snapshots']['same-digest-two-batches']['used_counter'],2)

    def test_batch_identity_includes_entity_but_not_new_key(self):
        for name in ('batch_replay_at_full_budget','batch_replay_before_full_budget'):
            self.assertEqual(CASES[name]['expected']['receipt'],'r0001');self.assertEqual(CASES[name]['expected']['deltas'],F['zero_deltas'])
        for name in ('batch_same_digest_different_entity_conflicts','batch_different_digest_conflicts'):
            self.assertEqual(CASES[name]['expected']['outcome'],'batch_conflict')

    def test_original_key_recovery_precedes_ordinary_lease_and_budget(self):
        for name in ('same_key_saved_response_at_full','same_key_saved_response_after_lease_expired','same_key_saved_response_after_stop','same_key_saved_response_after_cancel','same_key_saved_response_closed_attempt','same_key_saved_response_new_holder','same_key_saved_response_source_inconsistent'):
            c=CASES[name];self.assertEqual(c['expected']['outcome'],'key_replay')
            self.assertEqual(c['expected']['receipt'],'r0001');self.assertEqual(c['expected']['deltas'],F['zero_deltas'])
            q,k=c['request'],c['saved_key']
            self.assertEqual((q['batch'],q['entity'],q['content_digest'],q['request_digest']),(k['batch'],k['entity'],k['content_digest'],k['request_digest']))
        self.assertEqual(CASES['same_key_saved_refusal_immutable']['expected']['cache_response'],'saved_budget_refusal')
        for field in ('auth','tenant','ownership'):
            self.assertEqual(CASES['same_key_denied_'+field]['expected']['outcome'],'identity_denied')

    def test_full_request_digest_is_distinct_from_records_digest(self):
        c=CASES['same_key_same_records_new_batch_conflicts']
        self.assertEqual(c['request']['content_digest'],c['saved_key']['content_digest'])
        self.assertNotEqual(c['request']['batch'],c['saved_key']['batch'])
        self.assertEqual(c['expected']['outcome'],'key_conflict')

    def test_new_key_batch_reuse_does_not_get_historical_exception(self):
        for suffix in ('expired_lease','stop','cancel'):
            self.assertEqual(CASES['new_key_replay_'+suffix+'_rejected']['expected']['outcome'],'admission_rejected')

    def test_current_commit_gate_does_not_freeze_early_authority(self):
        for c in F['cases']:
            if c['case_id'].startswith('commit_guard_') or c['case_id']=='cancel_during_records_commit_rejects':
                self.assertTrue(ordinary(c['request']));self.assertFalse(commit_guard(c['commit']))
                self.assertEqual(c['expected']['deltas'],F['zero_deltas'])
        for name in ('batch_reuse_commit_lease_expired','batch_reuse_commit_cancelled'):
            self.assertEqual(CASES[name]['expected']['outcome'],'commit_guard_rejected')
            self.assertEqual(CASES[name]['expected']['deltas'],F['zero_deltas'])
        self.assertEqual(CASES['commit_unknown_no_assumed_slot']['expected']['cache_response'],'resolve_original_key_and_batch')

    def test_serialized_last_slot_histories_are_continuous(self):
        for race in F['serialized_schedules']:
            with self.subTest(race['race_id']):
                ids=set(F['snapshots'][race['before_snapshot']]['receipt_ids']);added=[];batches={REG[i]['batch'] for i in ids}
                for step in race['committed_history']:
                    self.assertEqual(step['before_used'],len(ids));q=race['requests'][step['request']]
                    kind=step['outcome']
                    if kind=='new_receipt':
                        self.assertLess(len(ids),1000);self.assertNotIn(q['batch'],batches)
                        self.assertEqual(step['added_receipt'],q['receipt']);ids.add(q['receipt']);added.append(q['receipt']);batches.add(q['batch'])
                    elif kind=='budget_exhausted':self.assertEqual(len(ids),1000);self.assertNotIn(q['batch'],batches);self.assertIsNone(step['added_receipt'])
                    elif kind=='batch_replay':self.assertIn(q['batch'],batches);self.assertIsNone(step['added_receipt'])
                    else:self.assertEqual(kind,'rollback');self.assertIsNone(step['added_receipt'])
                    self.assertEqual(step['after_used'],len(ids));self.assertLessEqual(len(ids),1000)
                self.assertEqual(added,race['expected_new_receipts']);self.assertEqual(len(ids),race['expected_final_used'])
                self.assertEqual(race['expected_ordinary_lifecycle_changes'],0)

    def test_cancel_and_records_both_orders_preserve_committed_receipts(self):
        for schedule in F['cancel_order_schedules']:
            cancel=schedule['cancel_initial'];used=F['snapshots'][schedule['before_snapshot']]['used_counter'];added=[]
            for action in schedule['actions']:
                if action=='cancel_committed':cancel=True
                else:
                    self.assertEqual(action,'new_key_records')
                    outcome='admission_rejected' if cancel else 'new_receipt'
                    if not cancel:used+=1;added.append('r-new')
                    self.assertEqual(outcome,schedule['expected_records_outcome'])
            self.assertEqual((cancel,used,added),(schedule['expected_cancel_final'],schedule['expected_final_used'],schedule['expected_new_receipts']))

    def test_complete_and_records_both_serialized_orders(self):
        for schedule in F['complete_order_schedules']:
            with self.subTest(schedule['order_id']):
                original=set(F['snapshots'][schedule['before_snapshot']]['receipt_ids'])
                ids=set(original);closed=False;observed=[]
                for action in schedule['actions']:
                    if action=='new_key_records':
                        if closed:observed.append('admission_rejected')
                        else:
                            self.assertLess(len(ids),F['receipt_limit'])
                            self.assertNotIn(schedule['new_receipt'],ids)
                            ids.add(schedule['new_receipt']);observed.append('new_receipt')
                    elif action=='complete_stale_receipt_gate':
                        observed.append('receipt_set_valid_other_gates_required' if original==ids else 'receipt_set_rejected')
                    elif action=='complete_fresh_receipt_gate':
                        observed.append('receipt_set_valid_other_gates_required')
                    else:
                        self.assertEqual(action,'complete_all_other_gates_verified')
                        self.assertEqual(original,ids)
                        closed=True;observed.append('complete_closed')
                self.assertEqual(observed,schedule['expected_outcomes'])
                self.assertEqual(len(ids),schedule['expected_final_used'])
                self.assertEqual(closed,schedule['expected_closed'])

    def test_registry_identities_counts_and_proposed_results(self):
        self.assertEqual(len(REG),1004)
        identities=[]
        for rid,r in REG.items():
            with self.subTest(rid):
                identities.append((r['tenant'],r['attempt'],r['batch']))
                self.assertIn(r['entity'],('order','product'))
                for key in ('accepted','inserted','updated','unchanged'):
                    self.assertIs(type(r[key]),int);self.assertGreaterEqual(r[key],0)
                self.assertEqual(r['accepted'],r['inserted']+r['updated']+r['unchanged'])
        self.assertEqual(len(identities),len(set(identities)))
        c=CASES['new_batch_all_updated_counts']
        self.assertEqual((c['proposed_receipt']['inserted'],c['proposed_receipt']['updated'],c['expected']['deltas']['budget']),(0,1,1))

    def test_complete_is_exact_membership_not_count_or_order(self):
        for name in ('success_exact_1000','success_exact_reordered'):
            self.assertEqual(CASES[name]['expected']['receipt_set_gate'],'valid')
        for name in ('success_missing_receipt','success_same_count_wrong_members','success_extra_unknown_receipt','success_duplicate_receipt','success_foreign_receipt','success_overfull_must_not_truncate','complete_shape_1001_ids_rejected'):
            self.assertEqual(CASES[name]['expected']['receipt_set_gate'],'rejected')
        self.assertEqual(len(CASES['success_same_count_wrong_members']['request']['receipt_ids']),1000)
        for outcome in ('failed','cancelled','uncertain'):
            c=CASES[outcome+'_subset_keeps_all_confirmed'];self.assertEqual(c['expected']['budget_after'],1000);self.assertEqual(c['expected']['deltas'],F['zero_deltas'])

    def test_zero_persist_is_not_empty_records_or_success_proof(self):
        self.assertEqual(CASES['verified_zero_persist_no_api']['expected']['outcome'],'no_records_request')
        self.assertEqual(CASES['records_zero_is_not_zero_persist']['expected']['outcome'],'invalid_request')
        self.assertEqual(CASES['abnormal_empty_page_not_verified_zero']['expected']['outcome'],'zero_not_proven')
        self.assertEqual(CASES['verified_zero_persist_no_api']['expected']['budget_after'],1000)

    def test_protected_input_hashes_and_exact_src_set(self):
        m=json.loads((ROOT/'docs/test-reports/evidence/s3-claim-recovery-jcs-successor-2026-12-21.json').read_text())
        self.assertEqual(m['manifest_id'],'claim-response-recovery-jcs-successor-2026-12-21-v1')
        for name,digest in m['sha256'].items():
            with self.subTest(name):self.assertEqual(hashlib.sha256(protected_input_bytes(ROOT, name)).hexdigest(),digest)
        src=sorted(str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        self.assertEqual(src,m['exact_src_files'])

    def test_trace_runtime_and_draft_boundaries_preserved(self):
        rows=list(csv.DictReader(normalize_traceability_bytes((ROOT/'docs/traceability.csv').read_bytes()).decode('utf-8').splitlines()))
        self.assertEqual(len(rows),42)
        self.assertTrue(all((r['status'],r['evidence'])==('planned','not_run') for r in rows))
        self.assertEqual(len(F['planned_runtime_contexts']),18)
        self.assertTrue(all(r['status']=='planned/not_run' for r in F['planned_runtime_contexts']))
        text=(ROOT/'docs/adr/0026-attempt-receipt-budget.md').read_text()
        for phrase in ('拟定','1000','完整请求','entity','effective_stop','同一个MySQL事务','planned/not_run','Ready'):self.assertIn(phrase,text)

FIXTURE_SHA256='6e1390df403b902db1ecc1d28d7a0d49774d65b29b3ffab01121a96d897acb1c'
