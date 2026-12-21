"""Independent finite ADR35 model probes, never a storage or authority proof."""
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'src'))
ns = runpy.run_path(str(ROOT/'tests/spec/test_content_read_boundary_spec.py'))
base = ns['F']['baseline']
model = ns['model']
checks = 0
started = datetime.now(timezone.utc).isoformat()
sha = lambda p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest()

def fixture(): return copy.deepcopy(base)
def observe(s, **expected):
    global checks
    before = ns['exact'](s)
    result = model(s)
    assert before == ns['exact'](s), 'mutated input'
    for key, value in expected.items():
        assert type(result[key]) is type(value) and result[key] == value, (checks, key)
    checks += 1
    return result

observe(fixture(), source=True, read=True, adapt=True, content=True, candidate=True, bind=True)
for key in ('admission', 'registration', 'root_implementation', 'reader_implementation',
            'mapping_implementation', 'publication_implementation',
            'format_implementation', 'recompute_implementation'):
    s = fixture(); del s['commit']['current_trust'][key]
    observe(s, candidate=True, bind=False, ordinary_writes=0)
    s = fixture(); s['commit']['current_trust'][key] = 'revoked'
    observe(s, candidate=True, bind=False, ordinary_writes=0)

s = fixture(); s['root']['required_assertions'] = ['execution_origin']
s['admission']['assertions'] = ['execution_origin']
observe(s, source=False, content=True, candidate=False, bind=False)
for key in ('definition', 'source_ref', 'entity', 'policy_version'):
    s = fixture(); s['fixed'][key] = 'other'
    observe(s, source=False, read=False, candidate=False, bind=False)

for key in ('subject', 'implementation'):
    s = fixture(); s['authority'][key] = 'self-selected'
    observe(s, source=True, read=True, content=True, candidate=False, bind=False)

for owner in ('publisher_registry', 'format_registry'):
    s = fixture(); s[owner]['evidence_state'] = 'revoked'
    observe(s, read=False, content=True, candidate=False, bind=False)
for owner in ('publisher_registry', 'root'):
    s = fixture(); s[owner]['operation_state'] = 'revoked'
    observe(s, source=True, read=True, candidate=True, bind=True)

# The content APIs can still pass a lossy but self-consistent native tree.
for key, value in [('flag', 1), ('integer', 1.0), ('floating', 1), ('signed_zero', 0.0)]:
    s = fixture(); s['adapted']['snapshot']['rows'][1]['value']['extra'][key] = value
    observe(s, source=True, read=True, adapt=False, content=True, candidate=False, bind=False)
s = fixture(); row = s['adapted']['snapshot']['rows'][1]['value']
s['adapted']['snapshot']['rows'][1]['value'] = dict(reversed(list(row.items())))
observe(s, read=True, adapt=False, content=True, bind=False)
s = fixture(); del s['adapted']['snapshot']['rows'][1]['value']['provenance']
observe(s, read=True, adapt=False, content=True, bind=False)

# A local complete manifest cannot manufacture missing platform pagination proof.
s = fixture(); s['admission']['assertions'] = ['execution_origin', 'platform_authenticity']
observe(s, source=False, read=True, adapt=True, content=True, bind=False)
s = fixture(); s['read']['fragments'].reverse()
observe(s, read=True, adapt=True, content=True, bind=True)
s = fixture(); s['manifest']['members'][1] = '00000009-0000-0000-0000-000000000000'
observe(s, source=True, read=False, content=True, bind=False)

for key, value in [('auth', 'revoked'), ('tenant', 'other'), ('lease', 'expired'),
                   ('held', 'other'), ('fencing', '8'), ('step', 'succeeded')]:
    s = fixture(); s['read']['fragment_status'][0] = 'timeout'
    s['recovery']['lookup'] = 'read_retry_requested'; s['commit'][key] = value
    observe(s, read=False, bind=False, recovery='authorized_reconciliation', ordinary_writes=0)

for key in ('output', 'manifest', 'fragments', 'admission', 'registration',
            'publication_implementation', 'format_implementation'):
    s = fixture(); s['commit']['current_readset'][key] += 1
    observe(s, candidate=True, bind=False)
s = fixture(); s['commit']['global_watermark'] = 100
s['commit']['other_p_receipts'] = ['other-p-receipt']; s['commit']['current_readset']['receipt_set'] = 2
observe(s, candidate=True, bind=True)
s = fixture(); s['commit']['write_result'] = 'unknown'
observe(s, candidate=True, bind=False, ordinary_writes=None, recovery='reconcile_original_key')

for gate in ('reader_operation', 'mapping_operation', 'recompute_operation'):
    result = ns['schedule_model'](['bind', 'revoke_'+gate])
    assert result == dict(bound=True, historical_events=1, new_complete=True)
    checks += 1
for gate in ('publication_trust', 'format_trust', 'reader_trust'):
    result = ns['schedule_model'](['bind', 'revoke_'+gate])
    assert result == dict(bound=True, historical_events=1, new_complete=False)
    checks += 1

print(json.dumps(dict(classification='independent_finite_synthetic_model_review_not_runtime_validation',
                     started_utc=started, finished_utc=datetime.now(timezone.utc).isoformat(),
                     checks=checks, failures=0,
                     inputs_sha256={p:sha(p) for p in
                                    ['docs/adr/0035-authoritative-content-read-boundary.md',
                                     'docs/test-fixtures/s3-content-read-boundary-v1.json',
                                     'tests/spec/test_content_read_boundary_spec.py']}), indent=2))
