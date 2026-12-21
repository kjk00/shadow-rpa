"""S3.5b static oracle checks; no reducer, HTTP, or business-test claim."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes, protected_input_bytes
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / 'docs/test-fixtures/s3-terminal-attempt-confirmation-v1.json'
F = json.loads(FIXTURE_PATH.read_text(encoding='utf-8'))
CASES = {c['case_id']: c for c in F['cases']}


def snapshot(case):
    return {**F['baseline_snapshot'], **case['snapshot_changes']}


class TerminalAttemptConfirmationSpecTests(unittest.TestCase):
    def test_frozen_fixture_scope_and_trace(self):
        self.assertEqual(hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest(),
                         'bb4075cdadcd52aa9d0559c1661d4c0d35b265ede65d3950f4b82dd44cf19490')
        self.assertEqual(F['fixture_id'], 's3-terminal-attempt-confirmation-v1')
        self.assertEqual(F['classification'], 'synthetic_only')
        self.assertEqual(F['requirement_chain'], ['REQ-EXEC-001','AC-EXEC-001-01','T-EXEC-001-01'])
        self.assertEqual(set(F['related_requirements']), {'REQ-EXEC-003','REQ-EXEC-004','REQ-EXEC-005','REQ-AGT-001','REQ-DATA-002'})
        self.assertTrue(F['facts_are_trusted_spec_symbols_not_wire_claims'])
        self.assertTrue(F['time_values_are_synthetic_not_default_policy'])
        self.assertIn('not a wire null', F['overlay_convention'])
        with io.StringIO(normalize_traceability_bytes((ROOT/'docs/traceability.csv').read_bytes()).decode('utf-8')) as h:
            rows=list(csv.DictReader(h))
        self.assertEqual(len(rows),42)
        self.assertTrue(all((r['status'],r['evidence'])==('planned','not_run') for r in rows))

    def test_case_coverage_and_four_original_snapshots(self):
        self.assertEqual(len(CASES),66)
        self.assertEqual(len(CASES),len(F['cases']))
        self.assertEqual({d:sum(c['expected']['disposition']==d for c in F['cases'])
                          for d in ('confirm','read_confirmation','read_idempotency','reject')},
                         {'confirm':17,'read_confirmation':1,'read_idempotency':4,'reject':44})
        self.assertEqual({(snapshot(CASES[k])['original_outcome'],snapshot(CASES[k])['terminal_job_state'],snapshot(CASES[k])['terminal_account_lock_state'])
                          for k in ('failed_first_confirmation','failed_final_job_snapshot','failed_attempt_uncertain_job','uncertain_first_confirmation')},
                         {('failed','queued','released'),('failed','failed','released'),('failed','uncertain','quarantined'),('uncertain','uncertain','quarantined')})
        self.assertEqual({c['category'] for c in F['cases']}, {'outcome','identity','window','later_state','evidence','idempotency','sealed_ledger'})

    def test_outcomes_bindings_and_authentication(self):
        for key in ('failed_cannot_confirm_uncertain','failed_cannot_confirm_succeeded','failed_cannot_confirm_cancelled','uncertain_cannot_confirm_failed','uncertain_cannot_confirm_succeeded'):
            self.assertEqual(CASES[key]['expected']['error'],'COMPLETION_CONFLICT')
        for binding in ('tenant','agent','job','account','attempt','historical_fencing','closure_generation'):
            c=CASES['wrong_'+binding]
            self.assertEqual(c['trusted_context']['mismatched_binding'],binding)
            self.assertEqual(c['expected']['disposition'],'reject')
        for key in ('revoked_credential_cannot_confirm','revoked_credential_cannot_replay_cache'):
            self.assertEqual(CASES[key]['expected']['error'],'authentication_denied')
        self.assertEqual(CASES['credential_rotation_same_subject']['expected']['disposition'],'confirm')
        self.assertEqual(CASES['current_fence_cannot_replace_old_fence']['expected']['disposition'],'reject')

    def test_window_boundaries_and_unknown_closure_survival(self):
        self.assertEqual(CASES['window_exact_closed_at']['expected']['disposition'],'confirm')
        for key in ('window_before_closed_at','window_exact_expires_at','window_after_expires_at','window_missing_disables_confirmation','window_invalid_disables_confirmation','client_time_cannot_extend_window'):
            self.assertEqual(CASES[key]['expected']['disposition'],'reject')
        self.assertEqual(CASES['old_execution_lease_expired']['expected']['disposition'],'confirm')
        c=CASES['window_missing_uncertain_preserves_quarantine']
        s=snapshot(c)
        self.assertEqual((s['original_outcome'],s['current_job_state'],s['current_account_lock_state']),('uncertain','uncertain','quarantined'))
        self.assertTrue(c['trusted_context']['original_closure_still_committed'])
        self.assertEqual(c['expected']['disposition'],'reject')

    def test_historical_responses_and_all_resource_deltas(self):
        for c in F['cases']:
            with self.subTest(c['case_id']):
                s,e=snapshot(c),c['expected']
                deltas=dict(F['zero_deltas'])
                if e['disposition']=='confirm':
                    deltas.update(attempt_version=1,confirmation_writes=1)
                self.assertEqual(e['deltas'],deltas)
                self.assertEqual(e['attempt_version_after'],s['attempt_version']+deltas['attempt_version'])
                self.assertEqual(e['attempt_outcome_after'],s['original_outcome'])
                for key in ('original_outcome_unchanged','current_job_unchanged','current_account_lock_unchanged','steps_unchanged'):
                    self.assertTrue(e[key])
                self.assertFalse(e['new_execution_authority'])
                if e['disposition']!='reject':
                    self.assertEqual(e['response'],{'attempt_id':s['attempt'],'attempt_state':s['original_outcome'],
                        'job_state':s['terminal_job_state'],'account_lock_state':s['terminal_account_lock_state'],
                        'final_event_sequence':s['ledger_watermark']})
                    self.assertIs(e['ledger_sealed'],True)
                else:
                    self.assertIsNone(e['response'])
                    self.assertEqual(e['ledger_sealed'],'unchanged')
        for key in ('job_has_new_attempt','account_has_other_job','job_authorized_reconciliation_succeeded','job_authorized_reconciliation_failed'):
            self.assertEqual(CASES[key]['expected']['disposition'],'confirm')
        self.assertFalse(CASES['leased_closed_before_started']['trusted_context']['attempt_started_committed'])

    def test_evidence_receipts_and_watermark(self):
        rejected=('missing_original_evidence','client_error_not_original_evidence','wrong_terminal_evidence_binding',
                  'old_watermark_rejected','future_watermark_rejected','foreign_receipt_rejected',
                  'unknown_receipt_rejected','unconfirmed_receipt_rejected','foreign_artifact_rejected',
                  'available_related_evidence_omitted')
        for key in rejected:
            self.assertEqual(CASES[key]['expected']['disposition'],'reject')
        for key in ('empty_receipt_subset','no_available_artifacts_allowed','latest_cleanup_watermark_confirmed'):
            self.assertEqual(CASES[key]['expected']['disposition'],'confirm')

    def test_key_replay_sealing_and_context_boundaries(self):
        for key in ('same_key_same_request_committed','same_key_expired_window_replay','same_key_revoked_eligibility_replay','lost_response_same_key_replay'):
            self.assertEqual(CASES[key]['expected']['disposition'],'read_idempotency')
        self.assertEqual(CASES['same_key_different_request']['expected']['error'],'IDEMPOTENCY_CONFLICT')
        self.assertEqual(CASES['new_key_different_confirmation']['expected']['error'],'COMPLETION_CONFLICT')
        self.assertEqual(CASES['new_key_same_confirmation']['expected']['disposition'],'read_confirmation')
        for key in ('new_key_same_confirmation_expired','new_key_same_confirmation_revoked'):
            self.assertEqual(CASES[key]['expected']['disposition'],'reject')
        for key in ('new_event_after_confirmation','records_after_confirmation','late_inflight_result_uses_incident','new_unknown_not_suppressed_by_seal'):
            self.assertEqual(CASES[key]['expected']['error'],'ledger_sealed')
        for key in ('late_inflight_result_uses_incident','new_unknown_not_suppressed_by_seal'):
            self.assertTrue(CASES[key]['trusted_context']['independent_incident_required'])
        self.assertEqual(len(F['context_only_cases']),11)
        self.assertTrue(all((c['status'],c['evidence'])==('planned','not_run') for c in F['context_only_cases']))

    def test_wire_and_business_inputs_unchanged(self):
        # Constants captured before this slice; no evidence-file dependency in Docker.
        expected=PROTECTED_INPUTS
        for path,digest in expected.items():
            self.assertEqual(hashlib.sha256(protected_input_bytes(ROOT, path)).hexdigest(),digest,path)
        self.assertEqual(len(expected),17)


PROTECTED_INPUTS = {'docs/contracts/openapi.json': '484b8b7c2e09ccf4fdeaa0cfa558ca4b7f8176bc478b1efa5a2e83f2e5aba4a7', 'docs/contracts/workflow.schema.json': '917318a766e3a5865fcec7c92597cf202772cd4f58d022b0df338adba79009bb', 'src/shadow_rpa/workflow/workflow.schema.json': '917318a766e3a5865fcec7c92597cf202772cd4f58d022b0df338adba79009bb', 'docs/traceability.csv': 'de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c', 'src/shadow_rpa/__init__.py': '39c4c3de235e8ea6bb10707c05142b7d49e0a6b560dbf60c21f421374bf22f4d', 'src/shadow_rpa/domain/__init__.py': 'ed94f6feac2bd4672692ccc82966b6654cd3170ea7f0721bab4a8cf90eb63f3b', 'src/shadow_rpa/domain/common.py': '5254b2f4a5130a9b50e6473a21bb7e1013838e0f245065243b567aae159141de', 'src/shadow_rpa/domain/orders.py': '4e9d1e975256ea91b2fd666d59958dd94e5c66e1ef02ce1c7ae3aaf4b4260e13', 'src/shadow_rpa/domain/products.py': '6a33ee816439ac622d6887cfb5efd8be7882b38d3b76b31817a45fc6e0c998e3', 'src/shadow_rpa/execution/__init__.py': '27ed8f8d11d27f482746aa64ac632943e05b3e544d19edcea9bc337cb820dd11', 'src/shadow_rpa/execution/persist_coverage.py': '51605bcf59e4cf96723f250217c237e875d4f29eebb3b5621e58af985cfba370', 'src/shadow_rpa/execution/event_sequence.py': '581d5e1ca081c9c27d65602877193ee4004e35be54839d7cbf78d372ce0a4091', 'src/shadow_rpa/execution/state_machine.py': '6873fbeb7d1fe92ebf4a0b7915ad0aa50a9e13d8e980893ff672a8b0e40e7f18', 'src/shadow_rpa/execution/step_batch.py': 'f945b69fe64e9b405cd6c9f9758363a87d1c0075610f4f489ee34c4a87a758a5', 'src/shadow_rpa/execution/step_event.py': 'd1917374d7d2f86bc29f5bf10143b0478bafa8a1bc57fef729814796509271e1', 'src/shadow_rpa/workflow/__init__.py': 'dd6cdc033c03ac3e253aaee594fa4f1a5eed3789c9b0e7f62c2fe50e99f67f45', 'src/shadow_rpa/workflow/validation.py': '8201519443b0aed0c69ee51812598fc76d89c08df6bf460b36f2e2dbd631551e'}

if __name__=='__main__':
    unittest.main()
