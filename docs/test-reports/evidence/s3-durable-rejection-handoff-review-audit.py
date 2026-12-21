"""Independent S3.8 data audit; no test oracle or business imports."""
from collections import Counter
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
fixture = json.loads((ROOT / 'docs/test-fixtures/s3-durable-rejection-handoff-v1.json').read_text())
counts = Counter()
failures = []

def check(ok, case, rule):
    counts['assertions'] += 1
    if not ok:
        failures.append({'case': case, 'rule': rule})

def history(snapshot, case, when):
    ledger = snapshot['history']
    check([r['sequence'] for r in ledger] == list(range(1, len(ledger) + 1)), case, when + ': continuous committed history')
    check(len(ledger) == snapshot['watermark'], case, when + ': committed watermark')
    check(bool(ledger) and ledger[0]['type'] == 'attempt.started', case, when + ': real attempt start')
    check(sum(r['type'] == 'attempt.started' for r in ledger) == 1, case, when + ': unique attempt start')
    state, version, started = 'pending', 0, False
    allowed = {
        'step.started': {'pending'}, 'step.waiting_human': {'running'},
        'step.resumed': {'waiting_human'}, 'step.failed': {'running', 'waiting_human'},
        'step.uncertain': {'running', 'waiting_human'}, 'step.succeeded': {'running'},
        'step.cancelled': {'pending', 'running', 'waiting_human'},
    }
    for record in ledger:
        action = record['type']
        if not action.startswith('step.'):
            continue
        check(record.get('step_id') in fixture['workflow_steps'], case, when + ': fixed step owner')
        check(state in allowed.get(action, set()), case, when + ': legal source for ' + action)
        state = 'running' if action in {'step.started', 'step.resumed'} else action.removeprefix('step.')
        version += 1
        started |= action == 'step.started'
    check((state, version, started) == (snapshot['step'], snapshot['step_version'], snapshot['started']), case, when + ': reconstruct step/version/start')
    if snapshot['attempt'] in {'failed', 'uncertain'}:
        check(ledger[-1]['type'] == 'attempt.' + snapshot['attempt'], case, when + ': terminal event consumes sequence')
    if snapshot['attempt'] == 'waiting_human':
        check(state == 'waiting_human' and version >= 2 and len(ledger) >= 3, case, when + ': real waiting source')

def prefix_qualification(c):
    t, p = c['t1'], c['projection']
    state = t['step']
    found, valid = False, True
    first_bad = None
    for i, event in enumerate(p['events']):
        action = event['type']
        if action.startswith('invalid.'):
            first_bad = i
            break
        if event.get('step_id') not in fixture['workflow_steps']:
            valid = False
        if action == 'step.started':
            valid &= state == 'pending' and not t['stop']
            state = 'running'
        elif action == 'step.resumed':
            valid &= state == 'waiting_human' and not t['stop']
            state = 'running'
        elif action == 'step.waiting_human':
            valid &= state == 'running' and not t['stop']
            state = 'waiting_human'
        elif action == 'step.failed':
            valid &= state in {'running', 'waiting_human'} and event.get('result') == 'known_failure'
            found |= valid
            state = 'failed'
        elif action == 'step.cancelled':
            active = state in {'running', 'waiting_human'}
            valid &= state in {'pending', 'running', 'waiting_human'}
            found |= bool(valid and active and event.get('safe_stop') and event.get('result_known'))
            state = 'cancelled'
        else:
            valid = False
    admission = (t['structure'] == 'valid' and t['ledger'] == 'continuous' and
                 t['admission'] == 'valid' and t['auth'] == 'valid' and
                 t['tenant'] == 'original' and t['ownership'] == 'exact' and
                 t['lease'] == 'current' and t['fencing'] == 'exact' and
                 t['account'] == 'held_original' and not t['incident'] and
                 t['attempt'] in {'running', 'waiting_human'} and
                 t['job'] in {t['attempt'], 'cancel_requested'})
    proof = p['proof'] == 'verified_same_result' and p['real_start'] in {'committed', 'independent_verified'}
    inflight = not t['stop'] or t.get('inflight_terminal_verified') is True
    return bool(admission and proof and inflight and found and valid and first_bad is not None), first_bad

for c in fixture['cases']:
    name, op = c['case_id'], c['operation']
    t, p, commit, now, e = (c[k] for k in ('t1', 'projection', 'commit', 't2', 'expected'))
    counts['operation_' + op] += 1
    counts['outcome_' + e['outcome']] += 1
    history(t, name, 'H0')
    history(now, name, 'H2')
    check(now['history'][:len(t['history'])] == t['history'], name, 'H2 preserves immutable H0 prefix')
    eligible, first_bad = prefix_qualification(c)
    check(first_bad == p['first_invalid'], name, 'explicit first semantic invalid agrees with event sequence')
    check(all(e[k] is False for k in ('execution_authority', 'lease_renewal', 'retry_authority', 'closure_authority', 'cleanup_authority', 'safe_proven', 'browser_stopped_proven', 'external_result_settled_proven')), name, 'handoff never grants execution/SAFE/closure authority')
    check(all(e['deltas'][k] == 0 for k in ('ordinary_steps', 'ordinary_job', 'ordinary_ledger', 'ordinary_watermark', 'account', 'data', 'new_holder')), name, 'all unrelated ordinary and account resources unchanged')
    if e['refusal'] is not None:
        check(e['refusal'] == fixture['original_refusal'], name, 'original decision immutable')
    if op == 'request':
        current = all(commit[k] == v for k, v in {
            'auth': 'valid', 'lease': 'current', 'fencing': 'exact',
            'account': 'held_original', 'locks': 'held', 'reservation': 'original',
            'proof': 'valid', 'tenant': 'original', 'ownership': 'exact',
            'public_pair': 'active_original',
        }.items()) and not commit['incident']
        if e['outcome'] == 'handoff_committed':
            check(eligible and current and commit['existing_key'] == 'absent', name, 'only qualified live original request can commit')
            check(commit['phase'] in {'committed', 'committed_response_lost'}, name, 'confirmed original transaction commit')
            check(e['deltas']['handoffs'] == e['deltas']['key_markers'] == 1, name, 'handoff and marker same commit')
            check(e['deltas']['candidate_associations'] == 1 and e['deltas']['stop_facts'] == int(t.get('fact_identity') != 'same'), name, 'new candidate association distinct from cross-key fact identity')
            check(e['deltas']['audit'] == e['deltas']['outbox'] == 1, name, 'audit and outbox same commit')
            check(e['deltas']['attempt_version'] == int(not t['stop']), name, 'first stop version only once')
            check(e['attempt_version_after'] == t['attempt_version'] + int(not t['stop']), name, 'exact committed attempt version')
            check(e['durable_stop'] and e['stop_after'] and e['handoff_state'] == 'pending', name, 'stop durable before materialization')
            check(e['deltas']['receipts'] == e['deltas']['refusal_cache'] == 0, name, 'H1 does not materialize later receipt/cache')
            check(now['history'] == t['history'] and now['stop'] and now['attempt_version'] == e['attempt_version_after'], name, 'H1 changes no ordinary history')
            check([event['sequence'] for event in p['events']] == list(range(t['watermark'] + 1, t['watermark'] + 1 + len(p['events']))), name, 'qualified full request sequence remains continuous')
        elif e['outcome'] in {'no_handoff', 'commit_not_confirmed'}:
            check(e['deltas']['handoffs'] == e['deltas']['key_markers'] == e['deltas']['attempt_version'] == 0, name, 'no partial handoff/marker/stop writes')
            check(not e['durable_stop'] or t['stop'], name, 'rejected request cannot promise new durable stop')
            check((now['stop'], now['attempt_version']) == (t['stop'], t['attempt_version']), name, 'failed H1 has no unexplained H2 first stop')
        elif e['outcome'] == 'commit_unknown':
            check(not e['durable_stop'] and e['stop_after'] == 'unknown' and e['attempt_version_after'] == 'unknown', name, 'unknown commit is not success or rollback')
        elif e['outcome'] in {'existing_marker', 'existing_response', 'key_conflict'}:
            check(all(v == 0 for v in e['deltas'].values()), name, 'original key recovery is read only')
            check(commit['existing_key'] != 'absent', name, 'existing-key result has existing immutable key')
            check(t['auth'] == 'valid' and t['tenant'] == 'original' and t['ownership'] == 'exact', name, 'current Agent identity and historical ownership precede original-key read')
            if e['outcome'] == 'existing_marker':
                check(e['cache'] == now['cache'], name, 'marker replay cannot fabricate cache merely because receipt finalized')
                check(now['agent_auth'] == 'valid' and now['tenant'] == 'original' and now['ownership'] == 'exact', name, 'marker recovery revalidates current Agent access')
        elif e['outcome'] == 'recovery_denied':
            check(all(v == 0 for v in e['deltas'].values()) and e['refusal'] is None, name, 'revoked marker reader learns no saved refusal and writes nothing')
        if e['fallback_adr24']:
            check(eligible, name, 'old stop path can only revalidate an originally qualified candidate')
            check('may_revalidate' in fixture['fallback_adr24_means'], name, 'fallback means later authorization and qualification checks, not acceptance')
    else:
        check(e['deltas']['attempt_version'] == e['deltas']['handoffs'] == e['deltas']['key_markers'] == 0, name, 'maintenance/query never first-stop or create H1')
        if now['handoff'] != 'absent':
            check(now['stop'] or e['outcome'] == 'escalation', name, 'missing durable stop is a source contradiction requiring escalation')
            check(not any(r['type'] in {'step.started', 'step.waiting_human', 'step.resumed'} for r in now['history'][len(t['history']):]), name, 'no ordinary new action after H1 stop')
        if now['attempt'] in {'failed', 'uncertain'}:
            check(now['attempt_version'] >= t['attempt_version'] + int(not t['stop']) + 1, name, 'later terminal event has its own version')
        if now['attempt'] == 'failed' and now['holder'] == 'none':
            check(now['account'] == 'released', name, 'safe failed closure releases original lock')
        if now['attempt'] == 'uncertain' and now['holder'] != 'new':
            check(now['holder'] == 'original_historical' and now['account'] == 'quarantined_original', name, 'unknown closure preserves historical quarantine')
        if now['holder'] == 'new':
            if now['attempt'] in {'failed', 'uncertain', 'succeeded', 'cancelled'}:
                check(now['account'] == 'held_new', name, 'new holder owns its own held lock after genuine old closure')
            else:
                check(e['outcome'] == 'escalation', name, 'active old attempt with new holder cannot be materialized')
        if op == 'query':
            check(all(v == 0 for v in e['deltas'].values()), name, 'query is read only')
            if e['outcome'] not in {'query_denied', 'query_not_found'}:
                check(e['cache'] == now['cache'], name, 'readonly query cannot fabricate completed response cache')
            if now['agent_auth'] != 'valid' or now['tenant'] != 'original' or now['ownership'] != 'exact':
                check(e['outcome'] == 'query_denied' and e['refusal'] is None, name, 'current Agent authorization precedes query data')
        elif e['outcome'] == 'finalized':
            check(now['service_auth'] == 'valid' and now['claim'] == now['cas'] == 'current', name, 'finalize requires current service authority and worker generation')
            check(now['tenant'] == 'original' and now['ownership'] == 'exact', name, 'service maintenance remains tenant and historical binding scoped')
            check(now['proof'] == 'valid' and now['budget'] == 'available' and now['risk'] == 'none', name, 'proof/budget/risk cannot be bypassed')
            check(now['handoff'] == 'pending' and e['handoff_state'] == 'finalized', name, 'only successful materialization finalizes')
            check(e['deltas']['receipts'] == int(now['receipt'] == 'absent'), name, 'fact receipt deduplication')
            check(e['deltas']['refusal_cache'] == 0, name, 'receipt finalize does not imply cache commit')
            if now['attempt'] in {'running', 'waiting_human'}:
                check(now['holder'] == 'original' and now.get('token_binding', 'exact') == 'exact', name, 'active materialization cannot retarget current ownership')
                check(now['job'] in {now['attempt'], 'cancel_requested'}, name, 'active materialization preserves legal public pair')
                check(now['account'] == 'held_original' or (now['account'] == 'quarantined_original' and now.get('existing_incident_verified') is True), name, 'quarantine exception requires existing trusted incident')
        elif e['outcome'] == 'cache_committed':
            check(now['service_auth'] == 'valid' and now['tenant'] == 'original' and now['ownership'] == 'exact', name, 'cache maintenance has current scoped authority')
            check(now['handoff'] == 'finalized' and now['receipt'] == 'same_saved', name, 'cache step follows receipt materialization')
            check(e['deltas']['refusal_cache'] == 1 and e['deltas']['receipts'] == 0 and e['handoff_state'] == 'finalized', name, 'cache alone commits after finalized receipt')
        elif e['outcome'] == 'worker_deferred':
            check(all(v == 0 for v in e['deltas'].values()), name, 'unauthorized/stale/failed worker writes nothing')
        elif e['outcome'] == 'escalation':
            check(e['escalate'] and e['deltas']['receipts'] == e['deltas']['refusal_cache'] == 0, name, 'escalation fabricates no receipt/cache')
            check(e['durable_stop'] == now['stop'] and e['stop_after'] == now['stop'], name, 'escalation neither clears stop nor repairs a missing stop by assertion')
        if now['risk'] == 'new_verified_unknown' or now['proof'] == 'contradictory':
            check(e['risk_adr21'] and e['outcome'] == 'escalation', name, 'trusted new unknown/contradiction uses ADR21 instead of known-stop materialization')
    h1 = c['handoff_snapshot']
    receipt = c['expected_receipt_snapshot']
    if h1 is not None:
        ordinary_keys = ('job', 'attempt', 'step', 'step_version', 'watermark', 'started')
        check(all(h1[k] == t[k] for k in ordinary_keys), name, 'H1 stop snapshot retains H0 ordinary history')
        check(h1['stop'] and h1['attempt_version'] == t['attempt_version'] + int(not t['stop']), name, 'H1 snapshot records first stop version once')
        check(h1['stop_generation'] == (t['stop_generation'] if t['stop'] else 'handoff-first-stop'), name, 'H1 snapshot preserves or first establishes generation')
    if op == 'request' and e['outcome'] in {'no_handoff', 'commit_not_confirmed'}:
        check(h1 is None, name, 'uncommitted H1 cannot expose a durable handoff snapshot')
    if receipt is not None:
        if c['saved_receipt_snapshot'] is not None:
            check(receipt == c['saved_receipt_snapshot'], name, 'saved receipt is immutable')
        else:
            check(h1 is not None and receipt == dict(h1, origin='H1'), name, 'new receipt materializes H1 rather than H2 current state')
        if receipt['origin'] == 'ADR24':
            check(t['stop'], name, 'receipt predating H1 already established its stop')
        check(receipt['outcome'] != 'already_closed', name, 'later old closure does not rewrite original stop disposition')
    print(json.dumps({'case': name, 'operation': op, 'independently_qualified_H0': eligible, 'outcome': e['outcome']}, ensure_ascii=False))

check(len({c['case_id'] for c in fixture['cases']}) == len(fixture['cases']), 'matrix', 'unique vector identities')
contexts = fixture['planned_runtime_contexts']
check(all(c['status'] == 'planned/not_run' for c in contexts), 'contexts', 'all runtime contexts remain planned/not_run')
with (ROOT / 'docs/traceability.csv').open(newline='') as handle:
    trace = list(csv.DictReader(handle))
check(len(trace) == 42 and all(c['status'] == 'planned' and c['evidence'] == 'not_run' for c in trace), 'trace', 'all 42 full traces planned/not_run')
print(json.dumps({'summary': dict(counts), 'vectors': len(fixture['cases']), 'runtime_contexts': len(contexts), 'complete_trace_rows': len(trace), 'failures': failures}, ensure_ascii=False, indent=2))
raise SystemExit(bool(failures))
