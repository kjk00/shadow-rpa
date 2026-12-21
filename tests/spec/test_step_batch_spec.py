"""Static S3.3c contract checks; never behavior Red evidence."""
from __future__ import annotations
import io
from tools.m0_trace_migration import normalize_traceability_bytes
import csv
import hashlib
import itertools
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[2]
ADR='0014-step-batch-projection.md'
EXPECTED_FIELDS={'accepted','changes','last_planned_sequence','stop_required','quarantine_required','error_code'}

class StepBatchSpecTests(unittest.TestCase):
    def setUp(self):
        self.fixture=json.loads((ROOT/'docs/test-fixtures/s3-step-batch-v1.json').read_text(encoding='utf-8'))

    def test_reviewed_fixture_identity_requirement_chain_and_encoding(self):
        path=ROOT/'docs/test-fixtures/s3-step-batch-v1.json'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),'77ab03c38b0d2012b8d7d48ba437216d29820890672b315a19f72bb437d2ddbc')
        self.assertEqual(self.fixture['fixture_id'],'s3-step-batch-v1')
        self.assertEqual(self.fixture['requirement_chain'],['REQ-EXEC-001','AC-EXEC-001-01','T-EXEC-001-01'])
        self.assertEqual(self.fixture['api'],'shadow_rpa.execution.step_batch.plan_step_event_batch')
        self.assertIn('tuple[EventSummary]',self.fixture['summary_encoding'])
        # status is historical metadata at fixture generation, not business approval.
        self.assertEqual(self.fixture['status'],'oracle_draft_pending_independent_ready')
        for name in ('docs/adr/'+ADR,'docs/test-plans/s3-step-batch-v1.md'):
            text=(ROOT/name).read_text(encoding='utf-8')
            for token in (*self.fixture['requirement_chain'],'planned/not_run'):self.assertIn(token,text)

    def test_fixture_matrix_and_complete_expected_outputs(self):
        cases=self.fixture['cases'];self.assertEqual(len(cases),250);self.assertEqual(len({c['case_id'] for c in cases}),250)
        self.assertEqual(sum(c['expected']['accepted'] for c in cases),38)
        events={'step.started','step.waiting_human','step.resumed','step.succeeded','step.failed','step.uncertain','step.cancelled'}
        states={'pending','running','waiting_human','succeeded','failed','uncertain','cancelled'}
        matrix=[c for c in cases if c['case_id'].startswith('matrix_')]
        self.assertEqual(len(matrix),49)
        self.assertEqual({(c['input']['events'][0]['type'],c['input']['snapshot']['steps'][0]['state']) for c in matrix},set(itertools.product(events,states)))
        for case in cases:
            self.assertEqual(set(case),{'case_id','input','expected','contract_rule'})
            self.assertEqual(set(case['input']),{'snapshot','new_events','events','evidences','cancel_requested'})
            self.assertEqual(set(case['expected']),EXPECTED_FIELDS);self.assertTrue(case['contract_rule'])
            expected=case['expected']
            if expected['accepted']:
                self.assertIsNone(expected['error_code']);self.assertEqual(len(expected['changes']),len(case['input']['new_events']))
                for row in expected['changes']:
                    self.assertEqual(set(row),{'step_id','from_state','from_version','state','version'})
                    self.assertEqual(row['version'],row['from_version']+1)
            else:
                self.assertEqual(expected['changes'],[]);self.assertIs(expected['stop_required'],True)

    def test_complete_traceability_and_contexts_remain_unaccepted(self):
        with io.StringIO(normalize_traceability_bytes((ROOT/'docs/traceability.csv').read_bytes()).decode('utf-8')) as handle:rows=list(csv.DictReader(handle))
        self.assertEqual(len(rows),42)
        for row in rows:self.assertEqual((row['status'],row['evidence']),('planned','not_run'))
        contexts=self.fixture['context_only_cases'];self.assertEqual(len(contexts),7);self.assertEqual(len({c['case_id'] for c in contexts}),7)
        for context in contexts:self.assertEqual((context['status'],context['evidence']),('planned','not_run'))

    def test_scope_priority_crosslinks_and_http_boundary_stay_explicit(self):
        text=(ROOT/'docs/adr'/ADR).read_text(encoding='utf-8')
        for token in ('INVALID_BATCH_SNAPSHOT','INVALID_CANCEL_CONTEXT','INVALID_NEW_EVENTS','IDEMPOTENCY_CONFLICT','EVENT_SEQUENCE_GAP','INVALID_STEP_EVENT','INVALID_EVENT_EVIDENCE','BATCH_BINDING_MISMATCH','EVENT_STEP_MISMATCH','NOOP_TRANSITION','INVALID_STATE','EVENT_OUT_OF_ORDER','EVENT_BLOCKED_BY_STOP','TRANSITION_GUARD_FAILED','inflight_result_authorized','cleanup_authorized','不接收原始 data/occurred_at','不能自行证明跨 attempt 隔离','独立持久安全屏障'):
            self.assertIn(token,text)
        for name in ('01-requirements.md','04-domain-and-data.md','07-test-and-acceptance.md','08-delivery-roadmap.md','contracts/agent-protocol.md','adr/0004-slice-readiness.md'):
            self.assertIn(ADR,(ROOT/'docs'/name).read_text(encoding='utf-8'))
        wire=json.loads((ROOT/'docs/contracts/openapi.json').read_text(encoding='utf-8'))['components']['schemas']['ExecutionEvent']['properties']
        self.assertNotIn('facts',wire);self.assertNotIn('payload_sha256',wire);self.assertIn('data',wire);self.assertIn('occurred_at',wire)

if __name__=='__main__':unittest.main()
