"""Independent finite S3.14 model audit; no test-oracle imports."""
from pathlib import Path
from collections import Counter
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
fixture = ROOT / 'docs/test-fixtures/s3-verification-authority-v1.json'
data = json.loads(fixture.read_text())
checks = 0

def require(value, label):
    global checks
    checks += 1
    if not value:
        raise AssertionError(label)

def materialize(case):
    value = json.loads(json.dumps(data['base']))
    for patch in case['patches']:
        parent = value
        for part in patch['path'][:-1]:
            parent = parent[part]
        parent[patch['path'][-1]] = json.loads(json.dumps(patch['value']))
    return value

def assess(value):
    q = value['request']; source = value['input']; authority = value['authorities'].get(q['authority'])
    authority_bad = authority is None
    if authority is not None:
        authority_bad = any(q[k] != authority[k] for k in ('principal','tenant','platform','account','definition','adapter','source_kind','entity'))
        authority_bad |= any(q[k] != source[k] for k in ('job','attempt','fencing'))
        authority_bad |= q['authority_revision'] != authority['revision'] or authority['write_state'] != 'enabled' or authority['implementation_trust'] != 'eligible'
        authority_bad |= any(q[k] not in authority[collection] for k,collection in [('check','checks'),('slot','slots'),('implementation','implementations'),('config_policy','config_policies'),('operation','operations')])
    admission = value['admission']; source_bad = admission is None
    if admission is not None:
        root = value['roots'].get(admission['root']); source_bad = root is None
        if root is not None:
            source_bad |= any(not(q[k] == source[k] == admission[k]) for k in ('tenant','account','job','attempt','fencing','definition','adapter','slot','input_revision'))
            source_bad |= any(root[k] != q[k] for k in ('tenant','platform','account','definition','adapter','source_kind','entity'))
            source_bad |= root['role'] != 'independent_source_admission' or root['state'] != 'trusted'
            source_bad |= admission['root_revision'] != root['revision'] or admission['state'] != 'committed' or admission['trust'] != 'trusted'
            source_bad |= admission['trust_epoch'] != source['trust_epoch'] or admission['members'] != source['members'] or admission['values'] != source['values']
            source_bad |= not admission['evidence_readable'] or admission['producer_execution'] != value['producer_execution']
            source_bad |= admission['producer_execution']['status'] != 'succeeded' or not admission['producer_execution']['committed']
            source_bad |= admission['verification_actor'] != root['principal']
            source_bad |= admission['producer_config'] != value['producer_config']
            source_bad |= admission['lineage']['steps'] != value['lineage_rule']['steps']
            if value['lineage_rule']['paginate_ancestor']:
                source_bad |= not admission['lineage']['pagination_complete'] or any(admission['lineage'][k] for k in ('truncated','load_error','session_error'))
            required = set(value['controlled_source_rule']['required_assertions'])
            source_bad |= not required.issubset(root['assertions']) or not required.issubset(admission['assertions'])
            source_bad |= q['slot'] not in root['slots']
            source_bad |= any(value['controlled_source_rule'][k] != q[k] for k in ('definition','adapter','slot'))
    rows = source['values']; operation = q['check']
    if operation == 'non_empty':
        content = 'pass' if rows else 'fail'
    elif operation == 'required_fields':
        policy = value['field_policy']; fields = value['verify']['required_fields']
        if not policy['version'] or not set(policy['required_fields']).issubset(fields) or any(f not in policy['allowed_fields'] for f in fields):
            content = 'policy_unavailable'
        else:
            valid = True
            for _, row in rows:
                for field in fields:
                    rule = policy['allowed_fields'][field]
                    if field not in row:
                        valid = False
                    elif row[field] is None:
                        valid &= rule['nullable']
                    else:
                        valid &= rule['kind'] == 'string' and type(row[field]) is str and len(row[field]) >= rule['min_length']
            content = 'pass' if valid else 'fail'
    elif operation == 'persist_count_equals_source':
        p = value['persist']; receipts = p['receipts']; members = [m for r in receipts for m in r['members']]
        valid = value['verify']['source'] == p['source'] and value['verify']['persisted'] == p['step'] + '.accepted_count'
        valid &= Counter(members) == Counter(source['members']) and all(n == 1 for n in Counter(members).values())
        valid &= len({r['receipt'] for r in receipts}) == len(receipts)
        valid &= all(r['persist'] == p['step'] and r['origin'] == p['origin'] and r['accepted'] > 0 and r['accepted'] == len(r['members']) == r['inserted'] + r['updated'] + r['unchanged'] for r in receipts)
        valid &= len(rows) == p['accepted_count'] == sum(r['accepted'] for r in receipts)
        content = 'pass' if valid else 'fail'
    else:
        content = 'policy_unavailable'
    return ['authority_denied' if authority_bad else 'eligible', 'source_denied' if source_bad else 'admitted', content]

for case in data['cases']:
    current = materialize(case)
    require(assess(current) == case['expected'], case['case_id'])
    previous = assess(current)
    current['client_claim'] = {'trusted': False, 'signed': False, 'sha': 'irrelevant', 'count': -1}
    require(assess(current) == previous, case['case_id'] + ':client-claim-independent')

for case in data['binding_cases']:
    q = case['proposed']; old = case['existing']
    collisions = [x for x in old if x['slot'] == q['slot'] or x['event'] == q['event'] or x['witness'] == q['witness']]
    result = 'reuse_original' if q in old else 'binding_conflict' if collisions else 'insert_once'
    require(result == case['expected'], case['case_id'])

for case in data['trust_cases']:
    q = case['current']; revoked = {k for k,v in q.items() if v != 'eligible' and k.endswith('trust')}
    require((not revoked) == case['expected_new_complete_uses_existing'], case['case_id'] + ':complete')
    require((not revoked and q['authority_write'] == 'enabled') == case['expected_new_bind'], case['case_id'] + ':bind')
    require(case['historical_fact_preserved'], case['case_id'] + ':history')

for case in data['histories']:
    committed = False; candidate = False; write = True
    for action in case['actions']:
        if action == 'recompute': candidate = True
        elif action in ('later_item_rejected','required_write_fails'): candidate = False
        elif action == 'authority_write_revoke': write = False
        elif action == 'bind_and_commit' and candidate and write: committed = True; candidate = False
    for key,v in case['expected'].items():
        require(v == (False if key == 'scratch_effective' else int(committed)), case['case_id'] + ':' + key)

for case in data['replay_cases']:
    if case['auth'] != 'current' or case['owner'] != 'original': r = 'identity_denied'
    elif case['key'] == 'committed': r = 'saved_response' if case['digest'] == 'same' else 'key_conflict'
    else: r = 'ordinary_admission_required' if case['ordinary'] == 'eligible' else 'ordinary_denied'
    require(r == case['expected'], case['case_id'])
for case in data['admission_operations']:
    if case['key'] == 'committed': r = 'saved_response'
    elif case['ordinary'] != 'current': r = 'ordinary_denied'
    else: r = {'none':'create_once','same':'reuse_original','different':'slot_conflict'}[case['same_slot']]
    require(r == case['expected'], case['case_id'])
for case in data['registration_linkage']:
    r = not case['registration_required_now'] and not case['has_registration']
    r |= case['has_registration'] and case['slot_matches'] and case['current_trust'] == 'eligible'
    require(r == case['expected'], case['case_id'])

sections = ('cases','histories','binding_cases','trust_cases','replay_cases','registration_linkage','admission_operations')
ids = [c['case_id'] for section in sections for c in data[section]]
require(len(ids) == len(set(ids)) == 86, 'case-inventory')
protected = json.loads((ROOT / 'docs/test-reports/evidence/s3-verification-authority-review-protected-baseline-2026-12-10.json').read_text())
for path, sha in protected.items():
    current = (ROOT/path).read_bytes()
    if path == 'docs/contracts/agent-protocol.md': current = current.split('## 22. S3.14'.encode())[0][:-1]
    require(hashlib.sha256(current).hexdigest() == sha, path + ':protected')
print(json.dumps({'cases':len(ids),'assertions':checks,'failures':0,'protected_files':len(protected),'fixture_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest(),'scope':'independent synthetic registry/content/transaction projection audit'},indent=2))
