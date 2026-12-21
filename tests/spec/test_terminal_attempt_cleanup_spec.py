"""S3.5d fixed M0 specification oracle; no service/reducer is executed."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes, protected_input_bytes
import csv
import hashlib
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'docs/test-fixtures/s3-terminal-attempt-cleanup-v1.json'
F = json.loads(P.read_text(encoding='utf-8'))
CASES = {c['case_id']: c for c in F['cases']}


def source(case):
    return {**F['baseline_source'], **case['source_changes']}


def legal_layout(s):
    rows = s['steps']
    if not 1 <= len(rows) <= 100 or len({r['step_id'] for r in rows}) != len(rows):
        return False
    if any(type(r['version']) is not int or r['version'] < 0 for r in rows):
        return False
    states = [r['state'] for r in rows]
    if any(x in ('running', 'waiting_human') for x in states):
        return False
    if not s['attempt_started'] and any(x not in ('pending','cancelled') for x in states):
        return False
    if 'uncertain' in states and not s.get('historical_quarantine', True):
        return False
    # s* p* | s* (f|u) c* p* | s* c+ p*
    alphabet = {'succeeded':'s','failed':'f','uncertain':'u','cancelled':'c','pending':'p'}
    if any(x not in alphabet for x in states):
        return False
    return re.fullmatch('s*(?:p*|[fu]c*p*|c+p*)', ''.join(alphabet[x] for x in states)) is not None


def classification(case):
    s, events = source(case), case['events']
    if (not s['structure_valid'] or not 1 <= len(events) <= 100
            or any(set(e) != {'step_id','sequence','event_id','digest','type'}
                   or e['type'] != 'step.cancelled' for e in events)):
        return 'reject', 'structure', []
    if not all(s[k] for k in ('authenticated','agent_identity','visible','historical_binding')):
        return 'reject', 'identity', []
    if s['key'] == 'committed':
        return ('read_cache', None, []) if s['cache'] == 'same' else ('reject','key_conflict',[])
    if (s['original_outcome'] not in ('failed','uncertain') or not s['stop_required']
            or s['window_config'] != 'valid' or s['qualification_revoked']
            or not s['closed_at'] <= s['database_now'] < s['expires_at']
            or s['confirmed'] or s['sealed']):
        return 'reject', 'qualification', []
    if not legal_layout(s):
        return 'reject', 'layout', []
    seen_ids, seen_sequences = set(), set()
    by_id = {e['event_id']: e for e in s['history']}
    by_seq = {e['sequence']: e for e in s['history']}
    new = []
    for e in events:
        if e['event_id'] in seen_ids or e['sequence'] in seen_sequences:
            return 'reject', 'identity_conflict', []
        seen_ids.add(e['event_id']); seen_sequences.add(e['sequence'])
        old_id, old_seq = by_id.get(e['event_id']), by_seq.get(e['sequence'])
        if old_id is not None or old_seq is not None:
            if not (old_id is old_seq and old_id is not None
                    and all(old_id[k] == e[k] for k in ('event_id','sequence','digest'))):
                return 'reject','identity_conflict',[]
        else:
            new.append(e)
    # Conflict is checked throughout before any sequence-gap verdict.
    if any(events[i]['sequence'] + 1 != events[i+1]['sequence'] for i in range(len(events)-1)):
        return 'reject','sequence_gap',[]
    if new and [e['sequence'] for e in new] != list(range(s['watermark']+1,s['watermark']+1+len(new))):
        return 'reject','sequence_gap',[]
    pending = [r['step_id'] for r in s['steps'] if r['state'] == 'pending']
    if [e['step_id'] for e in new] != pending[:len(new)] or len(new) > len(pending):
        return 'reject','step_order',[]
    return ('append', None, new) if new else ('read_history', None, [])


class TerminalAttemptCleanupSpecTests(unittest.TestCase):
    def test_fixture_identity_and_unapproved_scope(self):
        self.assertEqual(hashlib.sha256(P.read_bytes()).hexdigest(), FIXTURE_SHA256)
        self.assertEqual(F['fixture_id'], 's3-terminal-attempt-cleanup-v1')
        self.assertEqual(F['classification'], 'synthetic_only')
        self.assertTrue(F['facts_are_trusted_spec_symbols_not_wire_claims'])
        self.assertTrue(F['logical_database_times_are_synthetic_not_default_policy'])
        self.assertTrue(F['errors_are_spec_symbols_not_wire_codes'])
        self.assertEqual(F['requirement_chain'], ['REQ-EXEC-001','AC-EXEC-001-01','T-EXEC-001-01'])
        self.assertEqual(len(CASES),85)
        self.assertEqual(len(CASES),len(F['cases']))

    def test_every_fixed_oracle_from_independent_raw_facts(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):
                disposition, reason, _ = classification(c)
                self.assertEqual((c['expected']['disposition'],c['expected']['reason']), (disposition,reason))

    def test_exact_resource_deltas_and_no_new_execution_authority(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):
                s,e=source(c),c['expected']
                _,_,new=classification(c)
                count=len(new)
                expected={**F['zero_deltas'],'step_version_total':count,'event_append_count':count,'watermark':count}
                self.assertEqual(e['deltas'],expected)
                self.assertEqual(e['watermark_after'],s['watermark']+count)
                self.assertFalse(e['new_execution_authority'])
                expected_response = None if e['disposition']=='reject' else (s['cached_response_watermark'] if e['disposition']=='read_cache' else s['watermark']+count)
                self.assertEqual(e['response_watermark'],expected_response)
                for invariant in ('original_outcome_unchanged','current_holder_unchanged','quarantine_unchanged'):
                    self.assertTrue(e[invariant])

    def test_history_continuity_and_four_terminal_snapshots(self):
        combos=set()
        for c in F['cases']:
            s=source(c)
            self.assertEqual([e['sequence'] for e in s['history']],list(range(1,s['watermark']+1)),c['case_id'])
            self.assertEqual(len({e['event_id'] for e in s['history']}),s['watermark'])
            if c['category']=='acceptance':
                combos.add((s['original_outcome'],s['terminal_job_state'],s['terminal_lock_state']))
        self.assertEqual(combos,{('failed','queued','released'),('failed','failed','released'),('failed','uncertain','quarantined'),('uncertain','uncertain','quarantined')})
        b=F['baseline_source']
        self.assertEqual([e['type'] for e in b['history']],['attempt.started','step.started','step.succeeded','step.started','step.failed','attempt.failed'])
        self.assertEqual(b['watermark'],6)

    def test_never_started_and_100_item_boundary(self):
        for key in ('all_pending_never_started','max_100_steps_100_events'):
            s=source(CASES[key])
            self.assertFalse(s['attempt_started'])
            self.assertEqual(s['watermark'],1)
            self.assertEqual([e['type'] for e in s['history']],['attempt.failed'])
            self.assertTrue(all(x['state']=='pending' for x in s['steps']))
        self.assertEqual(CASES['max_100_steps_100_events']['expected']['deltas']['event_append_count'],100)
        self.assertEqual(CASES['too_many_events']['expected']['reason'],'structure')
        self.assertEqual(CASES['too_many_steps']['expected']['reason'],'layout')

    def test_window_independent_from_confirmation_and_lease(self):
        for key in ('window_exact_closed_at','confirmation_expired_cleanup_valid','old_execution_lease_expired'):
            self.assertEqual(CASES[key]['expected']['disposition'],'append')
        for key in ('before_closed','exact_expiry','after_expiry','window_missing','window_invalid','qualification_revoked','confirmation_valid_cleanup_expired'):
            self.assertEqual(CASES[key]['expected']['reason'],'qualification')
        s=source(CASES['missing_window_does_not_erase_unknown'])
        self.assertEqual((s['original_outcome'],s['current_job_state'],s['current_lock_state']),('uncertain','uncertain','quarantined'))

    def test_current_authentication_and_complete_historical_binding(self):
        for c in F['cases']:
            if c['category']=='identity' and c['case_id']!='credential_rotation_same_subject':
                self.assertEqual(c['expected']['reason'],'identity')
        self.assertEqual({source(c).get('mismatched_binding') for c in F['cases'] if c['case_id'].startswith('wrong_') and c['category']=='identity'}, {'tenant','agent','account','job','attempt','fencing','stop_generation','workflow_version'})
        self.assertEqual(CASES['same_key_cached_identity_revoked']['expected']['reason'],'identity')
        self.assertEqual(CASES['same_key_wrong_historical_subject']['expected']['reason'],'identity')

    def test_layout_and_only_earliest_pending_prefix(self):
        for key in ('active_running_rejects_cleanup','active_waiting_human_rejects_cleanup','pending_before_failed_layout','duplicate_step_layout','started_history_required','negative_step_version','uncertain_step_without_historical_quarantine'):
            self.assertEqual(CASES[key]['expected']['reason'],'layout')
        for key in ('skip_first_pending','unknown_step','rewrite_failed','later_step_invalid_rolls_back_first','new_event_repeat_cancelled','all_succeeded_new_cancel_rejected'):
            self.assertEqual(CASES[key]['expected']['reason'],'step_order')
            self.assertEqual(CASES[key]['expected']['deltas'],F['zero_deltas'])

    def test_structure_then_conflict_then_gap_and_zero_partial_writes(self):
        self.assertEqual(CASES['malformed_same_key_cannot_replay']['expected']['reason'],'structure')
        self.assertEqual(CASES['malformed_beats_conflict_gap']['expected']['reason'],'structure')
        self.assertEqual(CASES['replay_digest_conflict_before_gap']['expected']['reason'],'identity_conflict')
        for c in F['cases']:
            if c['expected']['disposition']=='reject':
                self.assertEqual(c['expected']['deltas'],F['zero_deltas'])

    def test_same_key_cache_new_key_prefix_and_confirmed_gate(self):
        self.assertEqual(CASES['same_key_cached_after_confirmation_expiry']['expected']['disposition'],'read_cache')
        self.assertEqual(CASES['same_key_different_content']['expected']['reason'],'key_conflict')
        cached=CASES['same_key_response_snapshot_older_than_current_watermark']
        self.assertEqual((cached['expected']['response_watermark'],cached['expected']['watermark_after']),(7,8))
        self.assertEqual(cached['expected']['deltas'],F['zero_deltas'])
        self.assertEqual(CASES['new_key_full_replay']['expected']['disposition'],'read_history')
        for key in ('never_started_partial_history_replay','never_started_all_cancelled_history_replay'):
            self.assertFalse(source(CASES[key])['attempt_started'])
            self.assertEqual(CASES[key]['expected']['disposition'],'read_history')
        self.assertEqual(CASES['never_started_second_batch']['expected']['deltas']['event_append_count'],1)
        self.assertEqual(CASES['new_key_replay_plus_new']['expected']['deltas']['event_append_count'],1)
        for key in ('new_key_full_replay_expired','new_key_full_replay_confirmed'):
            self.assertEqual(CASES[key]['expected']['reason'],'qualification')

    def test_complete_competition_and_new_holder_incident_preservation(self):
        for key in ('cleanup_then_complete_old_watermark','cleanup_then_complete_latest_watermark'):
            c=CASES[key];s=source(c)
            self.assertEqual(s['followup_complete_sequence']==c['expected']['watermark_after'],key.endswith('latest_watermark'))
        self.assertEqual(CASES['complete_then_cleanup_rejected']['expected']['reason'],'qualification')
        for key in ('new_holder_other_job','incident_quarantine_new_holder','job_already_reconciled'):
            self.assertEqual(CASES[key]['expected']['disposition'],'append')
            self.assertEqual(CASES[key]['expected']['deltas']['account_version'],0)
            self.assertEqual(CASES[key]['expected']['deltas']['attempt_version'],0)

    def test_context_and_full_acceptance_remain_not_run(self):
        self.assertEqual(len(F['context_only_cases']),18)
        self.assertTrue(all((c['status'],c['evidence'])==('planned','not_run') for c in F['context_only_cases']))
        with io.StringIO(normalize_traceability_bytes((ROOT/'docs/traceability.csv').read_bytes()).decode('utf-8')) as h: rows=list(csv.DictReader(h))
        self.assertEqual(len(rows),42)
        self.assertTrue(all((r['status'],r['evidence'])==('planned','not_run') for r in rows))

    def test_adr_and_main_specs_reference_cleanup_boundary(self):
        adr=(ROOT/'docs/adr/0022-terminal-attempt-cleanup.md').read_text(encoding='utf-8')
        for text in ('pending→cancelled','closed_at <= now < cleanup_expires_at','旧 attempt version 为0增量','不能称业务 Red/Green','不采样成新确认'):
            self.assertIn(text,adr)
        for path in ('README.md','docs/01-requirements.md','docs/03-architecture.md','docs/04-domain-and-data.md','docs/05-workflow-spec.md','docs/06-security.md','docs/07-test-and-acceptance.md','docs/08-delivery-roadmap.md','docs/09-operations.md','docs/contracts/agent-protocol.md','docs/m0-review.md'):
            self.assertIn('0022-terminal-attempt-cleanup.md',(ROOT/path).read_text(encoding='utf-8'),path)

    def test_business_wire_example_trace_and_historical_adr_bytes_unchanged(self):
        for path,digest in PROTECTED_INPUTS.items():
            self.assertEqual(hashlib.sha256(protected_input_bytes(ROOT, path)).hexdigest(),digest,path)
        self.assertEqual({str(p.relative_to(ROOT)) for p in (ROOT/'src').rglob('*.py')},{p for p in PROTECTED_INPUTS if p.startswith('src/') and p.endswith('.py')})


FIXTURE_SHA256 = '69f32f9ce04847b44807935a8fcc1cdf08d331f210fd767ca937376e9bfadc29'
PROTECTED_INPUTS ={'docs/contracts/openapi.json': '484b8b7c2e09ccf4fdeaa0cfa558ca4b7f8176bc478b1efa5a2e83f2e5aba4a7', 'docs/contracts/workflow.schema.json': '917318a766e3a5865fcec7c92597cf202772cd4f58d022b0df338adba79009bb', 'src/shadow_rpa/workflow/workflow.schema.json': '917318a766e3a5865fcec7c92597cf202772cd4f58d022b0df338adba79009bb', 'docs/contracts/examples/collection.workflow.json': '3f09b1264f72e9113b31d1dd1ac8d50b01b3d5388662626f2dc4d5d8e9f412b6', 'docs/traceability.csv': 'de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c', 'src/shadow_rpa/__init__.py': '39c4c3de235e8ea6bb10707c05142b7d49e0a6b560dbf60c21f421374bf22f4d', 'src/shadow_rpa/domain/__init__.py': 'ed94f6feac2bd4672692ccc82966b6654cd3170ea7f0721bab4a8cf90eb63f3b', 'src/shadow_rpa/domain/common.py': '5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de', 'src/shadow_rpa/domain/orders.py': '4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13', 'src/shadow_rpa/domain/products.py': '6a33ee816439ac622d6887cfb5efd8be7882b38d3b76b31817a45fc6e0c998e3', 'src/shadow_rpa/execution/__init__.py': '27ed8f8d11d27f482746aa64ac632943e05b3e544d19edcea9bc337cb820dd11', 'src/shadow_rpa/execution/persist_coverage.py': '51605bcf59e4cf96723f250217c237e875d4f29eebb3b5621e58af985cfba370', 'src/shadow_rpa/execution/event_sequence.py': '581d5e1ca081c9c27d65602877193ee4004e35be54839d7cbf78d372ce0a4091', 'src/shadow_rpa/execution/state_machine.py': '6873fbeb7d1fe92ebf4a0b7915ad0aa50a9e13d8e980893ff672a8b0e40e7f18', 'src/shadow_rpa/execution/step_batch.py': 'f945b69fe64e9b405cd6c9f9758363a87d1c0075610f4f489ee34c4a87a758a5', 'src/shadow_rpa/execution/step_event.py': 'd1917374d7d2f86bc29f5bf10143b0478bafa8a1bc57fef729814796509271e1', 'src/shadow_rpa/workflow/__init__.py': 'dd6cdc033c03ac3e253aaee594fa4f1a5eed3789c9b0e7f62c2fe50e99f67f45', 'src/shadow_rpa/workflow/validation.py': '8201519443b0aed0c69ee51812598fc76d89c08df6bf460b36f2e2dbd631551e', 'docs/adr/0012-execution-lifecycle-decisions.md': '2a0b7855a9799a3786424b9d6c01de56bd6184d985641c0e0db977c6bd931c92', 'docs/adr/0014-step-batch-projection.md': '147db39aa81b178d5aee06f181aa36a01128d1d0eafebf24ced910f1b9bf7f7a', 'docs/adr/0019-attempt-event-and-retry-matrix.md': '014d3e32ae29d9ad19b975bb2e5c55d32f95436911358d46da94ea381bc94459', 'docs/adr/0020-terminal-attempt-confirmation.md': '8efa7a49d8ba224e8e5c5181a5b1cf78f07f6db7021a8d1b09085803d3a3697b', 'docs/adr/0021-safety-incident-admission-and-recovery.md': 'b02652c46020b36362951e378e1750a1e861379d197c03cf58097f66b34b4974', 'src/shadow_rpa/execution/non_empty.py': '0ec0fd9129012d040f164230def4d2930bc4c440aae6f6f10499cd5ef39bf04e', 'src/shadow_rpa/execution/persist_count.py': '1ccb924010934464839103a448e61a58e55812c429d017484fdd825f743a912e', 'src/shadow_rpa/execution/required_fields.py': '1688e95139e44277fa7df0d7cef75b625ff819ae49a6c730eb4f833a8b935929', 'src/shadow_rpa/execution/native_correspondence.py': '31e2d03ce12103b33e4792d116db7b1897eec74986a4e6147fd210050ef5e179', 'src/shadow_rpa/execution/synthetic_row.py': 'dd99040425155ff5fa82d05b4babe5f24a8b4c01fc946fb39af864b294eae2ae', 'src/shadow_rpa/execution/synthetic_source.py': '9c31ac24a589cc95fdb7ed1e1a5b70bcd4b8036562e25954e18fa860c8a493c5', 'src/shadow_rpa/browser/__init__.py': 'fc329f355248f15d566d7bf0099a9f885ebd811f9faa98200d9fe38558b6aea2', 'src/shadow_rpa/browser/_faults.py': '68f5dc95de41f936e50f28956046487df6042646deb51e385a9743c5b8349edb', 'src/shadow_rpa/browser/_fixture.py': '670444b306d767bc378a479d570beece2e211cbabda93e19d9e3df3aec4b51f1', 'src/shadow_rpa/browser/_network.py': '195145f8b967df34dde9d23f5e5c517bb41824a420189b0b860e9a78278a60e2', 'src/shadow_rpa/browser/boundary.py': 'bd42dc6bffd319c17a9a29b9d0c9a913dd8dec437f1ab3742e976fd051b361fe', 'src/shadow_rpa/collection/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/collection/bounded.py': '062f55d4a9bb0b6d133fb489763f30df4f3d7aaa6f716a0d3a4ba8e00bc4bcb9', 'src/shadow_rpa/control/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/control/ingestion.py': '53506d5a56b7c058cbdfcedb68ac0d1087196f411f104d13b0bd9b2c28f461ed', 'src/shadow_rpa/control/mysql_store.py': '3a0a737c8805241f9e7196cd99709c3d0b4bd6e1bfffd9aa772548a7a840c56e', 'src/shadow_rpa/control/migrations.py': 'ad0b25f898b050770183776f8356d5d141510abb16582c5ebdd5772733750fee', 'src/shadow_rpa/cli/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'src/shadow_rpa/cli/main.py': 'd220a065c6173dea1964d2e99a64833d73dd354eba2f70e7b9e3da6ec5ab1e5a'}

if __name__ == '__main__':
    unittest.main()
