"""Independent S3.13 synthetic invariant audit; imports no test oracle."""
from pathlib import Path
from collections import Counter
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
fixture = ROOT / 'docs/test-fixtures/s3-successful-completion-evidence-v1.json'
data = json.loads(fixture.read_text())
checks = 0

def check(condition, label):
    global checks
    checks += 1
    if not condition:
        raise AssertionError(label)

def judge(section, case, result):
    check(result == case['expected'], section + ':' + case['case_id'])

for c in data['identity']:
    f = c['facts']
    denied = f['auth'] != 'current' or f['tenant'] != 'original' or f['agent'] != 'original' or f['attempt'] != 'original'
    if denied:
        r = 'identity_denied'
    elif f['key'] == 'committed':
        r = {'same': 'saved_response', 'different': 'key_conflict'}[f['digest']]
    else:
        r = {'eligible': 'current_evidence_required', 'expired': 'current_admission_denied'}[f['ordinary']]
    judge('identity', c, r)

for c in data['admission']:
    f = c['facts']
    reject = [f['attempt'] != 'running', f['now'] >= f['lease_expires'], f['held_binding'] != 'exact',
              f['fencing'] != 'current', f['stop_required'], f['incident'] != 'none',
              f['active_operations'] != 0, f['safety'] != 'independently_settled']
    reject.append(f['job'] != 'running' and (f['job'] != 'cancel_requested' or f['cancel_exception'] != 'verified'))
    judge('admission', c, not any(reject))

for c in data['steps']:
    f = c['facts']
    required = Counter({name: 'succeeded' for name in f['fixed']})
    actual = {s['step_id']: s['state'] for s in f['actual']}
    judge('steps', c, dict(required) == actual and len(actual) == len(f['actual'])
          and f['final_step_type'] == 'verify' and f['active_operations'] == 0
          and f['published_definition'] == f['attempt_definition'] and f['reported_sequence'] == f['watermark'])

for c in data['receipts']:
    f = c['facts']; receipt_members = Counter(f['authoritative'])
    grouped = Counter(item for members in f['partitions'].values() for item in members)
    result = receipt_members == Counter(f['submitted']) == grouped
    result &= all(n == 1 for n in receipt_members.values()) and len(receipt_members) <= 1000
    result &= set(receipt_members).issubset(f['owned']) and f['coverage'] == 'eligible' and f['input_trust'] == 'current'
    judge('receipts', c, bool(result))

for c in data['witnesses']:
    f = c['facts']
    # Every fixture source is an immutable ordered identity model; equality
    # here also checks extra complete-input evidence omitted by test projection.
    reject = [f['source'] != f['read_source'], f['check_config'] != f['witness_config'],
              f['verifier'] != 'independently_verified', f['trust'] != 'current', f['result'] != 'pass',
              f['event_binding'] != 'authority_validated', f['witness_step'] != f['success_step'],
              f['bound_success_event'] != f['success_event'], not f['checked_before_success_acceptance'],
              f['success_sequence'] > f['final_sequence'],
              f['source']['complete_input_evidence'] != 'independently_verified']
    check(not f['success_event_preexists_check'], c['case_id'] + ':no-future-event-prerequisite')
    if f['check'] == 'persist_count_equals_source':
        p = f['persist']
        reject += [p != f['read_persist'], f['check_config']['source'] != p['source_slot'],
                   f['check_config']['persisted'] != p['step'] + '.accepted_count',
                   len(f['source']['members']) != p['accepted_count']]
        if not f['source']['members']:
            reject += [bool(p['receipts']), p['accepted_count'] != 0, f['upstream_zero_evidence'] != 'independently_verified']
    elif f['check'] == 'non_empty':
        reject.append(not f['source']['members'])
    elif f['check'] == 'required_fields':
        reject.append(f['entity_field_validation'] != 'independently_passed')
        check(len(set(f['check_config']['required_fields'])) == 9, c['case_id'] + ':fields')
        if not f['source']['members']:
            reject.append(f['upstream_zero_evidence'] != 'independently_verified')
    else:
        raise AssertionError('unknown check')
    judge('witnesses', c, not any(reject))
    if c['expected'] and f['check'] == 'persist_count_equals_source':
        p = f['persist']; covered = []
        check(set(p['receipts']) == set(p['counts']) == set(p['occurrences']), c['case_id'] + ':receipt-keys')
        accepted = 0
        for receipt in p['receipts']:
            n, inserted, updated, unchanged = p['counts'][receipt]
            members = p['occurrences'][receipt]
            check(n > 0 and n == inserted + updated + unchanged == len(members), c['case_id'] + ':count')
            accepted += n; covered.extend(members)
        check(accepted == p['accepted_count'], c['case_id'] + ':accepted-sum')
        check(Counter(covered) == Counter(f['source']['members']) and len(covered) == len(set(covered)), c['case_id'] + ':coverage')

for c in data['verify_inventory']:
    f = c['facts']; declared = Counter(f['declared'])
    valid = bool(declared) and declared == Counter(f['witnesses']) == Counter(f['events'])
    valid &= all(n == 1 for n in declared.values()) and f['final_step'] in declared
    valid &= len(f['checks']) == len(declared) and set(f['checks']) <= {'non_empty', 'required_fields', 'persist_count_equals_source'}
    valid &= bool(f['persists']) or not f['receipts']
    judge('verify_inventory', c, bool(valid))

for c in data['cancellation']:
    f = c['facts']
    r = True
    if f['cancel_requested']:
        r = f['observation'] == 'confirmed' and f['command_binding'] == f['observation_binding'] == 'exact'
        r &= f['trusted_before_observation'] == 'verified'
        r &= max(f['all_success_sequences']) <= f['observed_sequence'] <= f['final_sequence']
    judge('cancellation', c, bool(r))

schedule_expectations = {
    ('records_commit', 'complete_attempt'): ['receipt_added', 'reject_stale_readset'],
    ('complete_attempt', 'records_commit'): ['success_committed', 'records_denied_closed'],
    ('trust_revoke', 'complete_attempt'): ['trust_revoked', 'success_denied_trust'],
    ('complete_attempt', 'trust_revoke'): ['success_committed', 'historical_success_preserved'],
    ('group_revoke', 'complete_attempt'): ['group_revoked', 'success_committed'],
    ('lease_expire', 'complete_attempt'): ['lease_expired', 'success_denied_lease'],
    ('unrelated_event', 'complete_attempt'): ['watermark_advanced', 'reject_stale_watermark'],
    ('unrelated_event', 'refresh_watermark', 'complete_attempt'): ['watermark_advanced', 'watermark_refreshed', 'success_committed'],
}
for c in data['schedules']:
    judge('schedules', c, schedule_expectations[tuple(c['facts']['actions'])])
for c in data['recovery']:
    r = {'rolled_back': 'no_success_persisted', 'committed': 'recover_original_response',
         'unknown': 'reconcile_original_identity'}[c['facts']['commit']]
    judge('recovery', c, r)

effects = {'job_version', 'attempt_version', 'lock_version', 'completion_record', 'complete_outbox'}
for c in data['resource_effects']:
    for resource, value in c['expected'].items():
        check(value == int(c['facts']['mode'] == 'new_committed' and resource in effects), c['case_id'] + ':' + resource)

sections = ('identity', 'admission', 'steps', 'receipts', 'witnesses', 'verify_inventory', 'cancellation', 'schedules', 'recovery', 'resource_effects')
ids = [c['case_id'] for section in sections for c in data[section]]
check(len(ids) == len(set(ids)) == 109, 'exact unique case inventory')
protected = json.loads((ROOT / 'docs/test-reports/evidence/s3-successful-completion-review-protected-baseline-2026-12-10.json').read_text())
for path, expected in protected.items():
    current = (ROOT / path).read_bytes()
    if path == 'docs/contracts/agent-protocol.md':
        current = current.split('## 21. S3.13'.encode())[0][:-1]
    check(hashlib.sha256(current).hexdigest() == expected, path + ':protected')
print(json.dumps({'cases': len(ids), 'assertions': checks, 'failures': 0,
                  'fixture_sha256': hashlib.sha256(fixture.read_bytes()).hexdigest(),
                  'protected_files': len(protected), 'scope': 'synthetic specification audit only'}, indent=2))
