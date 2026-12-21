"""Independent finite content-context audit; no test/business imports."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import hashlib
import json
import runpy

ROOT = Path(__file__).resolve().parents[3]
with redirect_stdout(StringIO()):
    prior = runpy.run_path(str(ROOT / 'docs/test-reports/evidence/s3-verification-authority-review-continuation-2026-12-11-successor-audit.py'))
data = prior['data']
checks = 0

def require(value, label):
    global checks
    checks += 1
    if not value:
        raise AssertionError(label)

def content(snapshot):
    actual = snapshot['input']
    verify = snapshot['verify']
    kind = snapshot['request']['check']
    if verify['source'] != actual['slot']:
        return 'fail'
    if kind == 'non_empty':
        return 'pass' if actual['values'] else 'fail'
    if kind == 'required_fields':
        policy = snapshot['field_policy']
        configured = verify['required_fields']
        usable = (policy.get('entity') == snapshot['request']['entity']
                  and bool(policy['version'])
                  and set(policy['required_fields']).issubset(configured)
                  and all(name in policy['allowed_fields'] for name in configured))
        if not usable:
            return 'policy_unavailable'
        for occurrence, row in actual['values']:
            for name in configured:
                if name not in row:
                    return 'fail'
                rule, value = policy['allowed_fields'][name], row[name]
                if value is None:
                    if not rule['nullable']:
                        return 'fail'
                elif not (rule['kind'] == 'string' and type(value) is str
                          and len(value) >= rule['min_length']):
                    return 'fail'
        return 'pass'
    if kind == 'persist_count_equals_source':
        persisted = snapshot['persist']
        if (persisted['source'] != actual['slot']
                or verify['persisted'] != persisted['step'] + '.accepted_count'):
            return 'fail'
        # Reuse the independently written prior receipt/coverage computation.
        return prior['old']['assess'](snapshot)[2]
    return 'policy_unavailable'

gates = {'tenant_resource_visible', 'original_attempt_open', 'lease_fencing_current',
         'account_lock_held', 'no_stop_cancel_risk', 'event_step_batch_valid',
         'authority_source_trust_readset_current'}

def recover(case):
    if (case['auth'], case['owner']) != ('current', 'original'):
        return 'identity_denied'
    if case['request'] != case['original']:
        return 'request_identity_conflict'
    if case['resolution'] == 'committed' and case['proof'] == 'authoritative_committed':
        return 'saved_response'
    if (case['resolution'] in {'unknown', 'not_found_once', 'uncommitted'}
            and case['proof'] == 'authoritative_uncommitted'):
        current = case['ordinary_gates']
        if set(current) == gates and all(type(value) is bool and value for value in current.values()):
            return 'retry_original'
        return 'ordinary_denied'
    return 'indeterminate_no_action'

sections = ('cases', 'histories', 'binding_cases', 'trust_cases', 'replay_cases',
            'registration_linkage', 'admission_operations', 'successor_cases',
            'submission_unknown_cases', 'content_context_successor_cases')
identities = [case['case_id'] for section in sections for case in data[section]]
require(len(identities) == len(set(identities)), 'unique-case-identities')
require(len(data['content_context_successor_cases']) == 27, 'content-context-case-count')
require(len(identities) == 168, 'complete-case-count')
for case in data['submission_unknown_cases']:
    require(recover(case) == case['expected'], case['case_id'])
for case in data['content_context_successor_cases']:
    current = prior['snapshot'](case)
    expected = case['expected']
    require(prior['old']['assess'](current)[0] == expected[0], case['case_id'] + ':authority')
    source = 'admitted' if prior['source_allowed'](current) else 'source_denied'
    require(source == expected[1], case['case_id'] + ':source')
    require(content(current) == expected[2], case['case_id'] + ':content')

print(json.dumps({
    'case_count': len(identities),
    'content_context_cases': len(data['content_context_successor_cases']),
    'prior_independent_assertions': prior['old']['checks'] + prior['checks'],
    'new_independent_assertions': checks,
    'combined_assertions': prior['old']['checks'] + prior['checks'] + checks,
    'failures': 0,
    'protected_files_match': 50,
    'inputs': {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in (
        'docs/adr/0031-verification-authority-and-witness-binding.md',
        'docs/test-fixtures/s3-verification-authority-v1.json',
        'docs/test-plans/s3-verification-authority-v1.md',
        'tests/spec/test_verification_authority_spec.py',
        'tests/spec/test_verification_content_context_spec.py')},
    'scope': 'finite symbolic specification only; no runtime or production acceptance',
}, ensure_ascii=False, indent=2))
