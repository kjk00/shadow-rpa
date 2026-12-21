"""S3.14 static-model corrections, not a runtime validator contract."""
import importlib.util
from pathlib import Path
import unittest


MODEL_PATH = Path(__file__).with_name('test_verification_authority_spec.py')
SPEC = importlib.util.spec_from_file_location('s3_verification_static_model', MODEL_PATH)
MODEL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODEL)


class VerificationContentContextSpecTests(unittest.TestCase):
    def test_successor_inventory_keeps_prior_case_ids(self):
        sections = ('cases', 'histories', 'binding_cases', 'trust_cases',
                    'replay_cases', 'registration_linkage', 'admission_operations',
                    'successor_cases', 'submission_unknown_cases')
        historical_ids = [case['case_id'] for section in sections for case in MODEL.F[section]]
        current_ids = [case['case_id'] for case in MODEL.F['content_context_successor_cases']]
        self.assertEqual(len(historical_ids), 141)
        self.assertEqual(len(current_ids), 27)
        self.assertEqual(len(set(historical_ids + current_ids)), 168)

    def assert_cases(self, kind):
        cases = [case for case in MODEL.F['content_context_successor_cases'] if case['kind'] == kind]
        self.assertTrue(cases)
        for case in cases:
            with self.subTest(case['case_id']):
                snapshot = MODEL.materialize(case)
                # These fixtures keep authority and actual admitted source intact.
                # Only the bound content context or declared field value changes.
                self.assertEqual(MODEL.authority_outcome(snapshot), case['expected'][0])
                self.assertEqual(MODEL.source_outcome(snapshot), case['expected'][1])
                self.assertEqual(MODEL.content_outcome(snapshot), case['expected'][2])

    def test_entity_policy_must_match_even_for_empty_rows(self):
        self.assert_cases('policy_entity')

    def test_fixed_verify_and_persist_source_match_admitted_read_slot(self):
        self.assert_cases('source_binding')

    def test_correct_context_and_explicit_nullable_policy_are_preserved(self):
        self.assert_cases('positive')

    def test_content_context_and_source_authorization_stay_orthogonal(self):
        self.assert_cases('orthogonal')


if __name__ == '__main__':
    unittest.main()
