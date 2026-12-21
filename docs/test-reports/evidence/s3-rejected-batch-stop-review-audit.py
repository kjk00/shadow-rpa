"""Independent S3.7 invariant audit; never imports test derive or service code."""
from collections import Counter
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
f = json.loads((ROOT / 'docs/test-fixtures/s3-rejected-batch-stop-v1.json').read_text())
counts = Counter()
failures = []

def check(ok, case, rule):
    counts['assertions'] += 1
    if not ok:
        failures.append({'case': case, 'rule': rule})

for c in f['cases']:
    name = c['case_id']
    s = dict(f['baseline'], **c['input_changes'])
    e = c['expected']
    valid_t1 = (s['candidate_context'] == 'verified_T1' and s['original_structure'] == 'valid'
                and s['original_admission'] == 'valid' and s['original_identity_sequence'] == 'valid'
                and s['prefix'] in {'legal_failed_before_first_invalid', 'legal_active_cancelled_before_first_invalid'}
                and s['execution_start'] in {'committed_start', 'independently_verified_real_start'}
                and s['evidence'] == 'independent_verified_same_result')
    category = ('readonly' if s['operation'] == 'query' else 'verified_T1' if valid_t1 else 'invalid_request')
    counts[category] += 1
    counts['disposition_' + e['disposition']] += 1
    # Every vector has actual ordinary histories. Invalid source-state vectors are
    # deliberately not required to have a legal public T2 source pair.
    for when in ('t1', 't2'):
        history = s[when + '_history']
        check([h['sequence'] for h in history] == list(range(1, len(history)+1)), name, when + ': contiguous ordinary ledger')
        check(len(history) == s[when + '_watermark'], name, when + ': ledger equals watermark')
        check(bool(history) and history[0]['type'] == 'attempt.started', name, when + ': starts once')
        check(sum(h['type'] == 'attempt.started' for h in history) == 1, name, when + ': unique attempt start')
        state, version, begun = 'pending', 0, False
        for h in history:
            if not h['type'].startswith('step.'):
                continue
            check(h['step_id'] in f['fixed_workflow_steps'], name, when + ': fixed step identity')
            action = h['type'].split('.', 1)[1]
            allowed = {'started': {'pending'}, 'waiting_human': {'running'}, 'resumed': {'waiting_human'},
                       'succeeded': {'running'}, 'failed': {'running', 'waiting_human'},
                       'uncertain': {'running', 'waiting_human'}, 'cancelled': {'pending', 'running', 'waiting_human'}}
            check(state in allowed.get(action, set()), name, when + ': legal step source for ' + action)
            state = 'running' if action in ('started', 'resumed') else action
            begun = begun or action == 'started'
            version += 1
        check((state, version, begun) == (s[when+'_step_state'], s[when+'_step_version'], s[when+'_started_marker']), name, when + ': complete state/version/start projection')
    check(s['t2_history'][:len(s['t1_history'])] == s['t1_history'], name, 'T2 extends immutable committed T1 history')
    if valid_t1:
        check(s['t1_authoritative_attempt'] in {'running', 'waiting_human'}, name, 'T1 active attempt')
        check(s['t1_authoritative_job'] in {s['t1_authoritative_attempt'], 'cancel_requested'}, name, 'T1 legal job pair')
        if s['t1_authoritative_attempt'] == 'waiting_human':
            check(s['t1_step_state'] == 'waiting_human' and s['t1_step_version'] >= 2 and s['t1_watermark'] >= 3, name, 'T1 wait has genuine start and wait history')
        scratch = s['t1_scratch_sequence']
        first_bad = next((i for i, action in enumerate(scratch) if action.startswith('invalid.')), None)
        check(first_bad is not None, name, 'T1 semantic refusal has first invalid item')
        legal_prefix = scratch[:first_bad] if first_bad is not None else []
        needed = 'step.failed' if s['prefix'] == 'legal_failed_before_first_invalid' else 'step.cancelled'
        check(needed in legal_prefix, name, 'T1 explicit scratch agrees with qualified stop kind')
        state = s['t1_step_state']
        for action in legal_prefix:
            check((state, action) in {('pending', 'step.started'), ('running', 'step.failed'), ('waiting_human', 'step.failed'), ('running', 'step.cancelled'), ('waiting_human', 'step.cancelled'), ('waiting_human', 'step.resumed')}, name, 'scratch source for ' + action)
            state = {'step.started': 'running', 'step.resumed': 'running'}.get(action, action.split('.', 1)[1])
        if 'step.started' in legal_prefix:
            check(s['execution_start'] == 'independently_verified_real_start', name, 'rolled back started requires independent real execution binding')
    if c['category'] != 'state_rejection':
        if s['original_attempt'] in {'running', 'waiting_human'}:
            check(s['original_job'] in {s['original_attempt'], 'cancel_requested'}, name, 'T2 current public pair')
            if s['original_attempt'] == 'waiting_human':
                check(s['t2_step_state'] == 'waiting_human' and s['t2_watermark'] >= 3 and s['t2_step_version'] >= 2, name, 'T2 actual waiting history')
        if s['original_attempt'] in {'failed', 'uncertain'}:
            check(s['t2_history'][-1]['type'] == 'attempt.' + s['original_attempt'], name, 'closed attempt consumes a real ordinary terminal event')
            check(s['t2_watermark'] > s['t1_watermark'], name, 'attempt terminal event consumes original proposed sequence')
            check(s['t2_closure_source'] == 'attempt.' + s['original_attempt'], name, 'closed provenance explicit')
        if s['original_attempt'] in {'succeeded', 'cancelled'}:
            check(s['t2_step_state'] in {'succeeded', 'failed', 'uncertain', 'cancelled'}, name, 'complete sees every fixed single step terminal')
            check(s['t2_closure_source'] == 'complete.' + s['original_attempt'], name, 'complete closure provenance')
            if s['original_attempt'] == 'cancelled':
                check(s['cancel_command'] and s['prefix'] == 'legal_active_cancelled_before_first_invalid', name, 'cancel complete command plus compatible T1 result')
            elif s['prefix'] == 'legal_failed_before_first_invalid':
                check(s['risk'] == 'verified_contradiction' and e['disposition'] == 'independent_risk_handoff', name, 'same-result failed versus success goes ADR21')
        if s['current_holder'] == 'new_running':
            check(s['original_attempt'] in {'failed', 'uncertain', 'succeeded', 'cancelled'} and s['original_job'] == 'running', name, 'new attempt same job follows actual old closure')
        if s['original_attempt'] in {'failed', 'succeeded', 'cancelled'} and s['current_holder'] == 'none':
            check(s['account_guard'] == 'released' and s['account_bound_attempt'] == 'none', name, 'safe closed attempt without holder has released lock')
        if s['original_attempt'] == 'uncertain' and s['current_holder'] not in {'new_running', 'other_job_leased'}:
            check(s['account_guard'] == 'quarantined' and s['current_holder'] == 'original_historical' and s['token_binding'] == 'historical_only' and s['account_bound_attempt'] == 'original', name, 'unknown closure preserves quarantined original historical binding')
            check(not s['existing_incident_barrier'], name, 'attempt unknown closure does not invent ADR21 incident')
        if s['current_holder'] in {'new_running', 'other_job_leased'}:
            check(s['account_guard'] == 'held' and s['token_binding'] == 'advanced' and s['account_bound_attempt'] == 'new', name, 'real new holder owns held advanced token')
    # stop operation never changes the committed ordinary T2 snapshot.
    check(e['ordinary_snapshot_after'] == {'job': s['original_job'], 'attempt': s['original_attempt'], 'watermark': s['t2_watermark'], 'step_state': s['t2_step_state'], 'step_version': s['t2_step_version'], 'started_marker': s['t2_started_marker']}, name, 'ordinary snapshot untouched')
    permitted = {'stop_receipts', 'receipt_candidate_associations', 'original_key_recovery_index', 'original_attempt_version'}
    check(all(v == 0 for k, v in e['deltas'].items() if k not in permitted), name, 'all unrelated resources/version zero')
    check(e['history_unchanged'] and e['agent_must_stop'], name, 'no history rewrite or execution resumption')
    check(not any(e[k] for k in ['ordinary_request_accepted', 'new_execution_authority', 'closure_authority', 'cleanup_authority', 'browser_stopped_proven', 'external_result_settled_proven']), name, 'no extra safety/closure authority')
    if s['operation'] == 'query':
        check(all(v == 0 for v in e['deltas'].values()), name, 'query is readonly')
    if e['receipt_commit_confirmed'] and s['operation'] != 'query':
        check(valid_t1, name, 'receipt requires independently qualified T1')
        check(e['refusal_snapshot_confirmed'] and e['ordinary_refusal_after'] == s['original_refusal'], name, 'receipt preserves immutable original refusal snapshot')
        check(e['deltas']['receipt_candidate_associations'] == (0 if s['request_association'] == 'same' else 1), name, 'each qualified context has immutable receipt association')
        if s['request_association'] == 'digest_conflict':
            check(e['deltas']['original_key_recovery_index'] == 0, name, 'different digest cannot overwrite original single-key index')
        if s['transport_key'] == 'different_content':
            check(e['stop_transport_response'] == 'preserve_stop_key_conflict', name, 'stop transport conflict preserves old response')
        if s['fact_identity'] == 'same' and s['receipt_exists']:
            check(e['deltas']['stop_receipts'] == 0 and e['receipt_snapshot_outcome'] == s['saved_receipt_outcome'] and e['deltas']['original_attempt_version'] == 0, name, 'same fact keeps original snapshot and version')
        elif s['original_attempt'] in {'failed', 'uncertain', 'succeeded', 'cancelled'}:
            check(e['receipt_snapshot_outcome'] == 'already_closed' and e['deltas']['original_attempt_version'] == 0, name, 'closed old attempt is historical only')
        else:
            check(s['current_holder'] == 'original' and s['token_binding'] == 'exact', name, 'active stop only original owner/token')
            check(s['account_guard'] == 'held' or (s['account_guard'] == 'quarantined' and s['existing_incident_barrier']), name, 'quarantine requires verified existing incident basis')
            check(e['deltas']['original_attempt_version'] == (0 if s['stop_required'] else 1), name, 'only first stop increments old attempt exactly once')
    print(json.dumps({'case': name, 'classification': category, 'disposition': e['disposition']}, ensure_ascii=False))

check(len(f['cases']) == 105, 'matrix', 'fixed vector count')
check(len(f['context_only_cases']) == 24 and all((c['status'], c['evidence']) == ('planned', 'not_run') for c in f['context_only_cases']), 'runtime contexts', '24 runtime contexts remain planned/not_run')
with (ROOT/'docs/traceability.csv').open(newline='') as h:
    trace = list(csv.DictReader(h))
check(len(trace) == 42 and all((r['status'], r['evidence']) == ('planned', 'not_run') for r in trace), 'trace', '42 complete traces remain planned/not_run')
print(json.dumps({'summary': dict(counts), 'fixed_vectors': len(f['cases']), 'context_only': len(f['context_only_cases']), 'complete_traces': len(trace), 'failures': failures}, ensure_ascii=False, indent=2))
raise SystemExit(bool(failures))
