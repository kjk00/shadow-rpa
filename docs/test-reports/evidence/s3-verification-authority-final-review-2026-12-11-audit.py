"""Independent final audit plus review-only recovery combinations.

No test oracle or business implementation is imported. Existing independent
review models are executed against current input rather than edited in place.
"""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import copy
import csv
import itertools
import json
import runpy

ROOT = Path(__file__).resolve().parents[3]
with redirect_stdout(StringIO()):
    audit = runpy.run_path(str(ROOT / 'docs/test-reports/evidence/s3-verification-authority-review-continuation-2026-12-11-successor-audit.py'))

data = audit['data']
checks = 0

def require(value, label):
    global checks
    checks += 1
    if not value:
        raise AssertionError(label)

RECOVERY_GATES = frozenset(('tenant_resource_visible', 'original_attempt_open',
    'lease_fencing_current', 'account_lock_held', 'no_stop_cancel_risk',
    'event_step_batch_valid', 'authority_source_trust_readset_current'))

def recover(case):
    if (case['auth'], case['owner']) != ('current', 'original'):
        return 'identity_denied'
    if case['original'] != case['request']:
        return 'request_identity_conflict'
    pair = (case['resolution'], case['proof'])
    if pair == ('committed', 'authoritative_committed'):
        return 'saved_response'
    retry_pairs = {(state, 'authoritative_uncommitted')
                   for state in ('unknown', 'not_found_once', 'uncommitted')}
    if pair not in retry_pairs:
        return 'indeterminate_no_action'
    gates = case['ordinary_gates']
    return ('retry_original' if frozenset(gates) == RECOVERY_GATES
            and all(value is True for value in gates.values()) else 'ordinary_denied')

for case in data['submission_unknown_cases']:
    require(recover(case) == case['expected'], case['case_id'])

def content_context(value):
    """Independently bind given content to its fixed source and entity rule."""
    request, verify = value['request'], value['verify']
    # The given actual input slot anchors mathematics; a self-selected request
    # slot still fails separate authority/source gates.
    if verify['source'] != value['input']['slot']:
        return 'fail'
    if request['check'] == 'required_fields':
        if value['field_policy'].get('entity') != request['entity']:
            return 'policy_unavailable'
    if request['check'] == 'persist_count_equals_source':
        if value['persist']['source'] != value['input']['slot']:
            return 'fail'
    return audit['old']['assess'](value)[2]

for case in data['content_context_successor_cases']:
    value = audit['snapshot'](case)
    require(audit['old']['assess'](value)[0] == case['expected'][0], case['case_id'] + ':authority')
    require(('admitted' if audit['source_allowed'](value) else 'source_denied')
            == case['expected'][1], case['case_id'] + ':source')
    require(content_context(value) == case['expected'][2], case['case_id'] + ':content')

# Missing source admission and revoked authority do not erase the mathematics
# of given rows; their separate gates still prevent a usable witness.
for check in ('non_empty', 'required_fields', 'persist_count_equals_source'):
    value = copy.deepcopy(data['base'])
    value['request']['check'] = check
    value['admission'] = None
    value['authorities']['recompute1']['write_state'] = 'revoked'
    require(content_context(value) == 'pass', check + ':separate-content')
    require(audit['old']['assess'](value)[0] == 'authority_denied', check + ':authority-denied')
    require(not audit['source_allowed'](value), check + ':source-denied')

all_sections = ('cases', 'histories', 'binding_cases', 'trust_cases', 'replay_cases',
                'registration_linkage', 'admission_operations', 'successor_cases',
                'submission_unknown_cases', 'content_context_successor_cases')
all_ids = [case['case_id'] for section in all_sections for case in data[section]]
require(len(all_ids) == len(set(all_ids)) == 168, 'all-successor-identities')

seed = copy.deepcopy(next(case for case in data['submission_unknown_cases']
                         if case['expected'] == 'retry_original'))

# Every ordinary gate independently blocks a new submission. Reject missing,
# false, and merely truthy values; never infer a production retry budget.
for gate in seed['ordinary_gates']:
    for mutation in ('missing', False, 0, 1, 'true', None):
        changed = copy.deepcopy(seed)
        if mutation == 'missing':
            del changed['ordinary_gates'][gate]
        else:
            changed['ordinary_gates'][gate] = mutation
        require(recover(changed) == 'ordinary_denied', gate + ':' + repr(mutation))

# Confirm only the declared non-contradictory proof/state combinations permit
# retry/readback. Ordinary gates are deliberately false for historical reads.
for resolution, proof in itertools.product(
        ('unknown', 'not_found_once', 'uncommitted', 'committed'),
        ('none', 'authoritative_uncommitted', 'authoritative_committed')):
    changed = copy.deepcopy(seed)
    changed.update(resolution=resolution, proof=proof)
    if resolution == 'committed' and proof == 'authoritative_committed':
        changed['ordinary_gates'] = {key: False for key in seed['ordinary_gates']}
        expected = 'saved_response'
    elif resolution != 'committed' and proof == 'authoritative_uncommitted':
        expected = 'retry_original'
    else:
        expected = 'indeterminate_no_action'
    require(recover(changed) == expected, resolution + ':' + proof)

# Identity precedes both recovery routes; changing any component never creates
# a second event or request. These are review-only combinations, not new ACs.
for route in ('committed', 'uncommitted'):
    for principal in ('stale_auth', 'other_owner', 'both'):
        changed = copy.deepcopy(seed)
        changed.update(resolution=route, proof='authoritative_' + route)
        if principal in ('stale_auth', 'both'):
            changed['auth'] = 'revoked'
        if principal in ('other_owner', 'both'):
            changed['owner'] = 'other'
        require(recover(changed) == 'identity_denied', route + ':' + principal)
    for field in ('key', 'event', 'digest'):
        changed = copy.deepcopy(seed)
        changed.update(resolution=route, proof='authoritative_' + route)
        changed['request'][field] = 'review-only-different'
        require(recover(changed) == 'request_identity_conflict', route + ':' + field)

with (ROOT / 'docs/traceability.csv').open() as source:
    trace = list(csv.DictReader(source))
require(len(trace) == 42, 'trace-count')
require(all((row['status'], row['evidence']) == ('planned', 'not_run')
            for row in trace), 'all-traces-planned-not-run')
require(len(data['runtime_contexts']) == 7, 'runtime-context-count')
require(all(row['status'] == 'planned/not_run' for row in data['runtime_contexts']),
        'runtime-contexts-planned-not-run')

print(json.dumps({
    'original_and_successor_fixture_cases': 121,
    'unknown_recovery_fixture_cases': 20,
    'content_context_fixture_cases': 27,
    'total_fixture_cases': 168,
    'original_audit_assertions': audit['old']['checks'],
    'successor_audit_assertions': audit['checks'],
    'additional_review_assertions': checks,
    'combined_assertions': audit['old']['checks'] + audit['checks'] + checks,
    'failures': 0,
    'protected_files': 50,
    'scope': 'finite synthetic static specification audit; not business TDD or runtime acceptance',
    'limits': ['canonical content API, source proof format and resource limits remain unresolved',
               'no real authority, database, transport, concurrency or recovery budget exercised',
               '42 acceptance traces and 7 runtime contexts remain planned/not_run'],
}, ensure_ascii=False, indent=2))
