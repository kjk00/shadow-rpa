"""Independent successor audit; no test oracle or business imports."""
from pathlib import Path
from collections import Counter
import copy
import hashlib
import json
import runpy

ROOT = Path(__file__).resolve().parents[3]
old = runpy.run_path(str(ROOT / 'docs/test-reports/evidence/s3-verification-authority-review-audit-2026-12-10.py'))
data = json.loads((ROOT / 'docs/test-fixtures/s3-verification-authority-v1.json').read_text())
checks = 0

def require(value, label):
    global checks
    checks += 1
    if not value:
        raise AssertionError(label)

def snapshot(case):
    result = copy.deepcopy(data['base'])
    for patch in case.get('patches', []):
        parent = result
        for key in patch['path'][:-1]:
            parent = parent[key]
        parent[patch['path'][-1]] = copy.deepcopy(patch['value'])
    return result

def occurrence_valid(source):
    members, rows = source['members'], source['values']
    if type(members) is not list or type(rows) is not list or len(members) != len(rows):
        return False
    if any(type(member) is not str or not member for member in members):
        return False
    if any(type(row) is not list or len(row) != 2 or type(row[0]) is not str
           or not row[0] or type(row[1]) is not dict for row in rows):
        return False
    identities = [row[0] for row in rows]
    return len(set(members)) == len(members) and Counter(identities) == Counter(members)

def source_allowed(value):
    # The prior independent audit checks the unchanged frozen source gates.
    if old['assess'](value)[1] != 'admitted':
        return False
    request = value['request']
    admission = value['admission']
    fixed = value['controlled_source_rule']
    lineage = value['lineage_rule']
    producer = value['producer_execution']
    if not occurrence_valid(value['input']):
        return False
    for field in ('source_kind', 'entity'):
        if len({request[field], fixed[field], lineage[field], admission['lineage'][field]}) != 1:
            return False
    if admission['lineage']['paginate_ancestor'] != lineage['paginate_ancestor']:
        return False
    if producer['attempt'] != request['attempt'] or producer['definition'] != request['definition']:
        return False
    if producer['step'] != fixed['producer_step'] or producer['step'] != value['producer_config']['step']:
        return False
    return producer['source_slot'] == fixed['producer_output_slot'] == request['slot']

def operation(value, case):
    # Current auth/original ownership are explicit input assumptions here.
    if case['key'] == 'committed':
        return 'saved_response'
    if case['ordinary'] != 'current':
        return 'ordinary_denied'
    admission = value['admission']
    root = value['roots'].get(admission['root']) if admission else None
    if root is None or root['write_state'] != 'enabled' or root['ordinary_admission'] != 'current' or not source_allowed(value):
        return 'source_authorization_denied'
    return {'none': 'create_once', 'same': 'reuse_original', 'different': 'slot_conflict'}[case['same_slot']]

for case in data['cases']:
    current = snapshot(case)
    require(source_allowed(current) == (case['expected'][1] == 'admitted'), case['case_id'])
for case in data['admission_operations']:
    require(operation(snapshot(case), case) == case['expected'], case['case_id'])
for case in data['successor_cases']:
    current = snapshot(case)
    if case['kind'] == 'admission_root_policy':
        actual = operation(current, case)
    else:
        actual = 'admitted' if source_allowed(current) else 'source_denied'
    require(actual == case['expected'], case['case_id'])

# Review-only positive paths prevent the new checks from merely denying all.
base = snapshot({})
require(source_allowed(base), 'base-admitted')
for relation, expected in [('none', 'create_once'), ('same', 'reuse_original'), ('different', 'slot_conflict')]:
    require(operation(base, {'key': 'new', 'ordinary': 'current', 'same_slot': relation}) == expected, 'base-operation-' + relation)
revoked = copy.deepcopy(base)
revoked['roots']['source-root1']['write_state'] = 'revoked'
require(source_allowed(revoked), 'root-write-closure-preserves-historical-source')
require(operation(revoked, {'key': 'committed', 'ordinary': 'expired', 'same_slot': 'same'}) == 'saved_response', 'root-write-closure-old-key-read')
require(operation(revoked, {'key': 'new', 'ordinary': 'current', 'same_slot': 'same'}) == 'source_authorization_denied', 'root-write-closure-new-key-denied')
for label, modify in [
    ('member-order', lambda value: value['members'].reverse()),
    ('row-order', lambda value: value['values'].reverse()),
    ('equal-content-distinct-occurrences', lambda value: value['values'][1].__setitem__(1, copy.deepcopy(value['values'][0][1]))),
]:
    changed = copy.deepcopy(base)
    modify(changed['input'])
    changed['admission']['members'] = copy.deepcopy(changed['input']['members'])
    changed['admission']['values'] = copy.deepcopy(changed['input']['values'])
    require(source_allowed(changed), label + '-admitted')
    require(occurrence_valid(changed['input']), label + '-valid-occurrences')
for key in ('attempt', 'definition', 'step', 'source_slot'):
    changed = copy.deepcopy(base)
    changed['producer_execution'][key] = 'independent-wrong-value'
    changed['admission']['producer_execution'][key] = 'independent-wrong-value'
    require(not source_allowed(changed), 'independent-producer-' + key)
for field in ('source_kind', 'entity'):
    for area in ('controlled_source_rule', 'lineage_rule'):
        changed = copy.deepcopy(base)
        changed[area][field] = 'independent-wrong-value'
        require(not source_allowed(changed), 'independent-' + area + '-' + field)
    changed = copy.deepcopy(base)
    changed['admission']['lineage'][field] = 'independent-wrong-value'
    require(not source_allowed(changed), 'independent-admission-lineage-' + field)
sections = ('cases', 'histories', 'binding_cases', 'trust_cases', 'replay_cases', 'registration_linkage', 'admission_operations', 'successor_cases')
ids = [item['case_id'] for section in sections for item in data[section]]
require(len(ids) == len(set(ids)) == 121, 'final-inventory')
require(all(item['status'] == 'planned/not_run' for item in data['runtime_contexts']), 'runtime-contexts-not-run')
require(data['successor_limits']['occurrence_identity'] == 'shape_unresolved', 'shape-still-unresolved')
print(json.dumps({
    'cases': len(ids),
    'old_independent_assertions': old['checks'],
    'successor_and_review_assertions': checks,
    'combined_assertions': old['checks'] + checks,
    'failures': 0,
    'protected_files': 50,
    'fixture_sha256': hashlib.sha256((ROOT / 'docs/test-fixtures/s3-verification-authority-v1.json').read_bytes()).hexdigest(),
    'limits': ['synthetic finite model', 'canonical shape unresolved', 'submission-unknown synthetic recovery not covered', 'not runtime source authentication or transactional evidence'],
}, indent=2))
