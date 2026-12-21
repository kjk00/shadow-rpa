"""Independent final S3.14 audit; no test-oracle or business imports."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import hashlib
import json
import runpy

ROOT = Path(__file__).resolve().parents[3]
with redirect_stdout(StringIO()):
    prior = runpy.run_path(str(ROOT / 'docs/test-reports/evidence/s3-verification-authority-review-continuation-2026-12-11-successor-audit.py'))
data = json.loads((ROOT / 'docs/test-fixtures/s3-verification-authority-v1.json').read_text(encoding='utf-8'))
checks = 0

def require(condition, label):
    global checks
    checks += 1
    if not condition:
        raise AssertionError(label)

required_gates = frozenset({
    'tenant_resource_visible', 'original_attempt_open', 'lease_fencing_current',
    'account_lock_held', 'no_stop_cancel_risk', 'event_step_batch_valid',
    'authority_source_trust_readset_current',
})

def outcome(case):
    # A bounded symbolic projection of ADR-0031 §6/§7. It does not perform
    # transport/database work and deliberately invents no retry budget.
    if case['auth'] != 'current' or case['owner'] != 'original':
        return 'identity_denied'
    if case['request'] != case['original']:
        return 'request_identity_conflict'
    if case['resolution'] == 'committed' and case['proof'] == 'authoritative_committed':
        return 'saved_response'
    if (case['proof'] == 'authoritative_uncommitted'
            and case['resolution'] in {'unknown', 'not_found_once', 'uncommitted'}):
        gates = case['ordinary_gates']
        if (set(gates) != required_gates
                or any(type(value) is not bool or not value for value in gates.values())):
            return 'ordinary_denied'
        return 'retry_original'
    return 'indeterminate_no_action'

unknown = data['submission_unknown_cases']
require(len(unknown) == 20, 'unknown-case-count')
require(len({case['case_id'] for case in unknown}) == 20, 'unknown-case-identity')
require(data['historical_case_counts']['pre_unknown_recovery'] == 121, 'historical-case-count')
prior_sections = ('cases', 'histories', 'binding_cases', 'trust_cases', 'replay_cases', 'registration_linkage', 'admission_operations', 'successor_cases')
prior_ids = [case['case_id'] for section in prior_sections for case in data[section]]
all_ids = prior_ids + [case['case_id'] for case in unknown]
require(len(prior_ids) == 121, 'prior-case-count')
require(len(all_ids) == len(set(all_ids)) == 141, 'all-case-identity')

for case in unknown:
    require(outcome(case) == case['expected'], case['case_id'])

# Explicit category checks prevent a vacuous all-deny model.
counts = {name: sum(outcome(case) == name for case in unknown)
          for name in ('indeterminate_no_action', 'retry_original', 'ordinary_denied',
                       'saved_response', 'identity_denied', 'request_identity_conflict')}
require(counts['indeterminate_no_action'] >= 3, 'unknown-no-action-category')
require(counts['retry_original'] >= 3, 'authoritative-uncommitted-retry-category')
require(counts['ordinary_denied'] >= 2, 'recovery-gate-denial-category')
require(counts['saved_response'] >= 1, 'committed-recovery-category')
require(counts['identity_denied'] >= 2, 'identity-denial-category')
require(counts['request_identity_conflict'] >= 4, 'request-conflict-category')

# Recovery cases carry no invented retry count/time budget/API field.
for case in unknown:
    require(not any(key in case for key in
                    ('retry_count', 'retry_budget', 'max_attempts', 'deadline',
                     'timeout_seconds', 'total_retry_window')),
            case['case_id'] + ':no-invented-budget')

# Reuse the already independent 121-case successor audit and require its
# positive-path/binding/occurrence assertions to have passed.
require(prior['checks'] == 118, 'prior-successor-audit-assertion-count')

expected_hashes = {
    'docs/adr/0031-verification-authority-and-witness-binding.md': 'a8ba453ee0f8fe090396563515dc86274c044faec4e049a15f64b0166e3fe77f',
    'docs/test-fixtures/s3-verification-authority-v1.json': '29b02c1ffe42e576abcad262fbe295db8329123d8acef07135b5285f96124f20',
    'docs/test-plans/s3-verification-authority-v1.md': '7688b62d1d523d12bfda249740fc2781f46765493fbdc9c485e3c73815c8b771',
    'tests/spec/test_verification_authority_spec.py': 'dbd33204944ff28890bdf724a609807bf2362260d4f8957172ff3fa282e5966c',
}
for path, expected in expected_hashes.items():
    require(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected, path + ':input-hash')

print(json.dumps({
    'historical_and_successor_cases': 121,
    'submission_unknown_cases': 20,
    'total_unique_cases': 141,
    'historical_independent_assertions': 235,
    'prior_successor_assertions': 118,
    'unknown_recovery_case_comparisons': 20,
    'final_audit_assertions': checks,
    'combined_assertions': 235 + 118 + checks,
    'failures': 0,
    'outcomes': counts,
    'input_hashes_match': True,
    'scope': 'finite synthetic specification audit; no runtime service, database, transport, or production acceptance',
    'limits': [
        'canonical raw/standard row shape and immutable encoding remain unresolved',
        'no retry count or time budget is specified or inferred',
        'authoritative uncommitted proof is modeled, not produced by a real store',
        '42 acceptance traces and runtime contexts remain planned/not_run',
    ],
}, ensure_ascii=False, indent=2))
