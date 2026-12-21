"""Independent ADR26 static audit; imports no test oracle or business module."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
f = json.loads((ROOT / 'docs/test-fixtures/s3-attempt-receipt-budget-v1.json').read_text())
registry = f['receipt_registry']
checks = 0

def check(condition, detail):
    global checks
    checks += 1
    assert condition, detail

check(f['receipt_limit'] == 1000, 'limit from existing CompleteRequest')
identities = set()
for rid, r in registry.items():
    identity = (r['tenant'], r['attempt'], r['batch'])
    check(identity not in identities, ('duplicate registry batch', rid))
    identities.add(identity)
    check(r['entity'] in ('order', 'product'), rid)
    check(all(type(r[k]) is int and r[k] >= 0 for k in ('accepted', 'inserted', 'updated', 'unchanged')), rid)
    check(r['accepted'] == r['inserted'] + r['updated'] + r['unchanged'], rid)
check(all(f'r{i:04}' in registry for i in range(1, 1002)), 'all 1001 boundary members explicit')

def source_ok(s):
    ids = s['receipt_ids']
    if not len(ids) == len(set(ids)) == s['used_counter'] <= 1000:
        return False
    if any(rid not in registry or (registry[rid]['tenant'], registry[rid]['attempt'])
           != ('tenant-original', 'attempt-original') for rid in ids):
        return False
    batches = [registry[rid]['batch'] for rid in ids]
    return len(batches) == len(set(batches)) and batches == s['committed_batch_order']

for n in (0, 1, 998, 999, 1000, 1001):
    s = f['snapshots'][f'count-{n}']
    check(s['receipt_ids'] == [f'r{i:04}' for i in range(1, n + 1)], ('boundary members', n))
    check(s['used_counter'] == n, ('boundary count', n))
    check(s['committed_batch_order'] == [registry[rid]['batch'] for rid in s['receipt_ids']], ('batch identity', n))

def identity_ok(q):
    return q['auth'] == 'valid' and q.get('tenant', 'original') == 'original' and q['ownership'] == 'exact'

def admission_ok(q):
    return (q['lease'] == 'current' and q['account'] == 'held_original' and q['fencing'] == 'exact'
            and not any(q.get(k, False) for k in ('stop', 'cancel_requested', 'incident'))
            and q.get('attempt', 'running') in ('leased', 'running'))

def records_decision(c, s):
    q = c['request']
    if not identity_ok(q):
        return 'identity_denied', None
    if q['key'] != 'absent':
        saved = c['saved_key']
        if q['request_digest'] != saved['request_digest']:
            return 'key_conflict', None
        return ('key_replay', saved['response_receipt']) if 'response_receipt' in saved else ('refusal_key_replay', None)
    if (q['structure'] != 'valid' or q['content_check'] != 'valid'
            or not 1 <= q['records_count'] <= 500 or q['encoded_bytes'] > 2 * 1024 * 1024):
        return 'invalid_request', None
    if not admission_ok(q):
        return 'admission_rejected', None
    if not source_ok(s):
        return 'source_inconsistent', None
    matches = [(rid, registry[rid]) for rid in s['receipt_ids'] if registry[rid]['batch'] == q['batch']]
    if matches:
        rid, old = matches[0]
        if (old['entity'], old['content_digest']) != (q['entity'], q['content_digest']):
            return 'batch_conflict', None
        if not identity_ok(c['commit']) or not admission_ok(c['commit']):
            return 'commit_guard_rejected', None
        return 'batch_replay', rid
    if len(s['receipt_ids']) == 1000:
        return 'budget_exhausted', None
    commit = c['commit']
    if not identity_ok(commit) or not admission_ok(commit):
        return 'commit_guard_rejected', None
    if commit['phase'] in ('rollback', 'crash_before_commit'):
        return 'commit_rolled_back', None
    if commit['phase'] == 'unknown':
        return 'commit_unknown', None
    check(commit['phase'] in ('committed', 'committed_response_lost'), c['case_id'])
    return 'new_receipt', c['proposed_receipt']['receipt_id']

case_ids = set()
for c in f['cases']:
    name = c['case_id']
    check(name not in case_ids, ('duplicate case', name))
    case_ids.add(name)
    s = f['snapshots'][c['snapshot']]
    e = c['expected']
    check(e['data_and_receipts_preserved'] is True, name)
    check(all(e[k] is False for k in ('new_execution_authority', 'safe_proven', 'ordinary_attempt_closed')), name)
    for k, v in e['deltas'].items():
        if k not in ('receipts', 'budget', 'business_commit_groups'):
            check(v == 0, (name, 'unrelated resource changed', k))
    if c['operation'] == 'records':
        outcome, receipt = records_decision(c, s)
        check(e['outcome'] == outcome, (name, e['outcome'], outcome))
        check(e['receipt'] == receipt, (name, 'receipt'))
        change = 1 if outcome == 'new_receipt' else None if outcome == 'commit_unknown' else 0
        check(all(e['deltas'][k] == change for k in ('receipts', 'budget', 'business_commit_groups')), name)
        after = 'unknown' if change is None else s['used_counter'] + change
        check(e['budget_after'] == after, (name, 'budget after'))
        if outcome == 'new_receipt':
            r, q = c['proposed_receipt'], c['request']
            check(r['receipt_id'] not in s['receipt_ids'], (name, 'new proposal shadows historical member'))
            check(r['batch'] not in s['committed_batch_order'], (name, 'new proposal shadows historical batch'))
            check((r['tenant'], r['attempt']) == ('tenant-original', 'attempt-original'), name)
            check((r['batch'], r['entity'], r['content_digest']) == (q['batch'], q['entity'], q['content_digest']), name)
            check(r['accepted'] == q['records_count'] == r['inserted'] + r['updated'] + r['unchanged'], name)
            count_field = {'inserted': 'inserted', 'updated': 'updated', 'unchanged': 'unchanged'}[q['row_result']]
            check(r[count_field] == r['accepted'], name)
        if outcome in ('key_replay', 'batch_replay'):
            check(receipt in s['receipt_ids'], name)
            r = registry[receipt]
            check((r['entity'], r['content_digest']) == (c['request']['entity'], c['request']['content_digest']), name)
        check(e['receipt_set_gate'] == 'not_evaluated', name)
        cache = {'new_receipt': 'new_receipt_saved', 'key_replay': 'saved_receipt', 'batch_replay': 'same_receipt_new_key',
                 'refusal_key_replay': 'saved_budget_refusal', 'source_inconsistent': 'hold_for_authorized_reconciliation',
                 'commit_unknown': 'resolve_original_key_and_batch'}.get(outcome, 'none')
        check(e['cache_response'] == cache, name)
    elif c['operation'] == 'complete_receipt_gate_only':
        q = c['request']
        ids = q['receipt_ids']
        valid = identity_ok(q) and source_ok(s) and len(ids) <= 1000 and len(ids) == len(set(ids)) and set(ids) <= set(s['receipt_ids'])
        if q['outcome'] == 'succeeded':
            valid = valid and set(ids) == set(s['receipt_ids'])
        check(e['receipt_set_gate'] == ('valid' if valid else 'rejected'), name)
        check(e['outcome'] == ('receipt_set_valid_other_gates_required' if valid else 'receipt_set_rejected'), name)
        check(e['budget_after'] == s['used_counter'], name)
        check(all(v == 0 for v in e['deltas'].values()), name)
    else:
        check(c['operation'] == 'zero_persist', name)
        check(e['outcome'] == ('no_records_request' if c['verified_zero_input'] else 'zero_not_proven'), name)
        check(e['receipt_ids'] == [] and e['accepted_count'] == 0, name)
        check(e['budget_after'] == s['used_counter'], name)
        check(all(v == 0 for v in e['deltas'].values()), name)

for race in f['serialized_schedules']:
    members = set(f['snapshots'][race['before_snapshot']]['receipt_ids'])
    batches = {registry[rid]['batch']: rid for rid in members}
    added = []
    check([row['request'] for row in race['committed_history']] == race['order'], race['race_id'])
    for row, request_id in zip(race['committed_history'], race['order']):
        q = race['requests'][request_id]
        check(row['before_used'] == len(members), race['race_id'])
        if race['kind'] == 'rollback_first' and request_id == race['order'][0]:
            result = 'rollback'
        elif q['batch'] in batches:
            result = 'batch_replay'
            old = registry[batches[q['batch']]]
            check((old['entity'], old['content_digest']) == (q['entity'], q['content_digest']), race['race_id'])
        elif len(members) == 1000:
            result = 'budget_exhausted'
        else:
            result = 'new_receipt'
            members.add(q['receipt'])
            batches[q['batch']] = q['receipt']
            added.append(q['receipt'])
        check(row['outcome'] == result, race['race_id'])
        check(row['added_receipt'] == (q['receipt'] if result == 'new_receipt' else None), race['race_id'])
        check(row['after_used'] == len(members) <= 1000, race['race_id'])
    check(added == race['expected_new_receipts'], race['race_id'])
    check(len(members) == race['expected_final_used'], race['race_id'])
    check(race['expected_ordinary_lifecycle_changes'] == 0, race['race_id'])

for race in f['cancel_order_schedules']:
    cancelled = race['cancel_initial']
    before = set(f['snapshots'][race['before_snapshot']]['receipt_ids'])
    members = set(before)
    for action in race['actions']:
        if action == 'cancel_committed':
            cancelled = True
        else:
            check(action == 'new_key_records', race['order_id'])
            outcome = 'admission_rejected' if cancelled else 'new_receipt'
            if not cancelled:
                members.add('r-new')
    check(outcome == race['expected_records_outcome'], race['order_id'])
    check(members - before == set(race['expected_new_receipts']), race['order_id'])
    check(len(members) == race['expected_final_used'], race['order_id'])
    check(cancelled == race['expected_cancel_final'], race['order_id'])

for race in f['complete_order_schedules']:
    initial = set(f['snapshots'][race['before_snapshot']]['receipt_ids'])
    members = set(initial)
    closed = False
    results = []
    for action in race['actions']:
        if action == 'new_key_records':
            result = 'admission_rejected' if closed else 'new_receipt'
            if not closed:
                check(len(members) < 1000, race['order_id'])
                members.add(race['new_receipt'])
        elif action == 'complete_stale_receipt_gate':
            result = 'receipt_set_valid_other_gates_required' if initial == members else 'receipt_set_rejected'
        elif action == 'complete_fresh_receipt_gate':
            result = 'receipt_set_valid_other_gates_required'
        else:
            check(action == 'complete_all_other_gates_verified', race['order_id'])
            closed = True
            result = 'complete_closed'
        results.append(result)
    check(results == race['expected_outcomes'], race['order_id'])
    check(len(members) == race['expected_final_used'], race['order_id'])
    check(closed == race['expected_closed'], race['order_id'])

check(all(c['status'] == 'planned/not_run' for c in f['planned_runtime_contexts']), 'runtime statuses')
print(json.dumps({'classification': 'independent_static_spec_audit_not_runtime_or_business_TDD',
 'registry_total': len(registry), 'boundary_receipts': 1001, 'cases': len(case_ids),
 'serialized_schedules': len(f['serialized_schedules']), 'cancel_schedules': len(f['cancel_order_schedules']),
 'complete_schedules': len(f['complete_order_schedules']),
 'invariant_assertions': checks, 'failures': 0}, indent=2))
