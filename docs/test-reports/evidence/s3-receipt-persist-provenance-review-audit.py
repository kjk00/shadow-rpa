"""Independent M0 invariant audit; imports no test oracle or business implementation."""
import collections
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
F = json.loads((ROOT / 'docs/test-fixtures/s3-receipt-persist-provenance-v1.json').read_text())
O, R = F['origins'], F['receipt_registry']
checks = 0


def check(value, label):
    global checks
    checks += 1
    if not value:
        raise AssertionError(label)


fields = ('tenant', 'account', 'job', 'attempt', 'workflow_version', 'definition',
          'step', 'ordinal', 'entity', 'source_ref', 'input_run')
check(len({c['case_id'] for c in F['cases']}) == len(F['cases']), 'unique cases')
for name, origin in O.items():
    check(set(origin) == set(fields), ('origin tuple', name))
    check(origin['entity'] in ('order', 'product'), ('entity', name))
    check(isinstance(origin['ordinal'], int) and origin['ordinal'] > 0, ('ordinal', name))
check(O['pA']['source_ref'] == O['pB']['source_ref'], 'shared source adversary')
check(O['pA']['step'] != O['pB']['step'], 'different persist adversary')
check(len({r['batch'] for r in R.values()}) == len(R), 'unique batch identities')
for rid, receipt in R.items():
    for key in ('accepted', 'inserted', 'updated', 'unchanged'):
        check(type(receipt[key]) is int and receipt[key] >= 0, (rid, key))
    check(receipt['accepted'] == sum(receipt[k] for k in ('inserted', 'updated', 'unchanged')), (rid, 'count equation'))
    check(receipt['accepted'] > 0, (rid, 'no zero receipt'))

for case in F['cases']:
    f, e, cat = case['facts'], case['expected'], case['category']
    label = case['case_id']
    if cat == 'origin':
        violations = [k for k in fields if f['candidate_origin'].get(k) != f['expected_origin'].get(k)]
        if f['definition_type'] != 'persist': violations.append('type')
        if f['evidence'] != 'service_verified': violations.append('trust')
        check((e['origin_gate'] == 'valid') == (not violations), label)
    elif cat == 'admission':
        allowed = all((f['current_persist_eligible'], f['input_evidence'] == 'current', f['origin_trust'] == 'valid'))
        check((e['admission_gate'] == 'origin_admission_valid_other_gates_required') == allowed, label)
        check(e['execution_authority_proven'] is False, (label, 'partial gate'))
    elif cat == 'batch':
        saved = R[f['stored_receipt']]
        trusted = saved['origin'] in O and f['submitted_origin'] in O and f['origin_evidence'] == 'service_verified'
        same = trusted and all(O[saved['origin']][k] == O[f['submitted_origin']][k] for k in fields)
        if not f['ordinary_admission']: wanted = 'ordinary_admission_rejected'
        elif not trusted: wanted = 'batch_origin_unverified'
        elif not same: wanted = 'batch_origin_conflict'
        elif not f['content_equal']: wanted = 'batch_content_conflict'
        else: wanted = 'original_receipt'
        check(e['batch_gate'] == wanted, label)
        for key in ('receipt_delta', 'business_delta', 'budget_delta'): check(e[key] == 0, (label, key))
    elif cat == 'key':
        if not all(f[k] for k in ('auth', 'visible', 'historical_owner')): wanted = 'identity_denied'
        elif not f['digest_equal']: wanted = 'key_conflict'
        else: wanted = 'saved_response'
        check(e['recovery'] == wanted, label)
        check(e['origin_rebound'] is False, (label, 'immutable origin'))
        for key in ('receipt_delta', 'business_delta', 'budget_delta'): check(e[key] == 0, (label, key))
    elif cat == 'completion':
        authoritative, submitted = f['authoritative_receipts'], f['submitted_receipts']
        valid = len(authoritative) == len(set(authoritative)) and len(submitted) == len(set(submitted))
        valid = valid and set(submitted).issubset(authoritative)
        for rid in authoritative + submitted:
            if rid not in R:
                valid = False
                continue
            owner = O.get(R[rid]['origin'], R[rid])
            valid = valid and (owner['tenant'], owner['attempt']) == ('tenant-A', 'attempt-A')
        if f['outcome'] == 'succeeded':
            valid = valid and set(authoritative) == set(submitted) and f.get('origin_trust', 'valid') == 'valid'
            assigned = collections.Counter()
            for p, output in f['step_outputs'].items():
                ids = output['receipt_ids']
                expected = {rid for rid in authoritative if rid in R and R[rid]['origin'] == p}
                valid = valid and p in O and len(ids) == len(set(ids)) and set(ids) == expected
                count = sum(R[rid]['accepted'] for rid in expected)
                valid = valid and type(output['source_count']) is int and output['source_count'] >= 0
                valid = valid and output['source_count_evidence'] == 'service_verified_same_source'
                valid = valid and output['accepted'] == count == output['source_count']
                assigned.update(ids)
            valid = valid and assigned == collections.Counter(authoritative)
            valid = valid and all(rid in R and R[rid]['origin'] in O for rid in authoritative)
            wanted = 'receipt_partition_valid_other_gates_required' if valid else 'receipt_partition_rejected'
        else:
            wanted = 'receipt_subset_valid_other_gates_required' if valid else 'receipt_partition_rejected'
        check(e['receipt_gate'] == wanted, label)
        check(e['success_proven'] is False, (label, 'no complete proof'))
    elif cat == 'zero':
        valid = f['origin'] in O and f['origin_evidence'] == 'service_verified' and f['source_evidence'] == 'verified_zero' and f['receipt_ids'] == [] and f['records_api_called'] is False and f['accepted'] == 0
        check((e['zero_gate'] == 'zero_gate_valid_other_gates_required') == valid, label)
        check(e['success_proven'] is False, (label, 'zero not complete'))
    elif cat == 'transaction':
        deltas = e['group_deltas']
        check(set(deltas) == {'business', 'receipt', 'origin', 'membership', 'key_response', 'audit', 'outbox'}, (label, 'atomic resources'))
        wanted = None if f['phase'] == 'unknown' else (1 if f['phase'] == 'committed' and f['commit_evidence'] == 'valid' and f['ordinary_admission_at_commit'] else 0)
        for value in deltas.values(): check(value == wanted, (label, 'one commit group'))
        for k in ('lifecycle_delta', 'event_delta', 'step_delta'): check(e[k] == 0, (label, k))
        check(e['new_execution_authority'] is False and e['prior_data_preserved'] is True, (label, 'limits'))
    elif cat == 'migration':
        check(R[f['existing_receipt']]['origin'] is None, (label, 'missing history'))
        for k in ('new_ingestion_allowed', 'success_allowed', 'infer_from_current_step_allowed'): check(e[k] is False, (label, k))
        check(e['prior_data_preserved'] is True, (label, 'history retained'))
    else:
        raise AssertionError(('unhandled category', cat))

# Extra independent symbolic serial histories, not a database or concurrency test.
histories = 0
for proposals in (('pA', 'pA'), ('pA', 'pB'), ('pB', 'pA')):
    committed = None
    receipt_count = 0
    for origin in proposals:
        if committed is None:
            committed = origin
            receipt_count += 1
        else:
            check((origin == committed) == (proposals[0] == proposals[1]), 'same/other origin replay or conflict')
        check(receipt_count == 1, 'one batch one receipt')
        check(committed == proposals[0], 'winner origin immutable')
    histories += 1
rows = list(csv.DictReader((ROOT / 'docs/traceability.csv').read_text().splitlines()))
check(len(rows) == 42 and all((r['status'], r['evidence']) == ('planned', 'not_run') for r in rows), 'trace unchanged')
manifest = json.loads((ROOT / 'docs/test-reports/evidence/s3-receipt-persist-provenance-review-protected-inputs.txt').read_text())
for name, digest in manifest['sha256'].items():
    check(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, ('protected', name))
src = sorted(str(p.relative_to(ROOT)) for p in (ROOT / 'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
check(src == manifest['src_files'], 'exact source files')
print(json.dumps({'cases': len(F['cases']), 'assertions': checks, 'failures': 0, 'extra_symbolic_histories': histories, 'protected_files': len(manifest['sha256']), 'source_files': len(src), 'classification': 'M0 synthetic static invariants only'}))
