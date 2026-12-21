"""Independent ADR34 implementation risk probe; synthetic given values only."""
from datetime import datetime, timezone
from pathlib import Path
import dataclasses
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from shadow_rpa.execution.required_fields import assess_required_fields

SOURCE = 'steps.standard.rows'
ORDER = ['external_id', 'status', 'total_amount', 'currency',
         'source_created_at', 'source_created_at_raw', 'source_updated_at',
         'source_updated_at_raw', 'source_timezone']
PRODUCT = ['external_id', 'title', 'price', 'currency', 'source_updated_at',
           'source_updated_at_raw', 'source_timezone']
STAMP = '2024-02-29T23:59:59Z'
checks = 0
started = datetime.now(timezone.utc).isoformat()
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def row(entity='order'):
    base = dict(external_id='review-only', currency='ZZZ',
                source_updated_at=STAMP, source_updated_at_raw=STAMP,
                source_timezone='UTC')
    if entity == 'order':
        base.update(status='unknown-platform-status', total_amount='0.0000',
                    source_created_at=STAMP, source_created_at_raw=STAMP)
    else:
        base.update(title='review-private-title', price='0.0000')
    return base

def snap(values):
    ids = [f'{n+1:08x}-0000-0000-0000-000000000000' for n in range(len(values))]
    return dict(source_ref=SOURCE, member_ids=ids,
                rows=[dict(occurrence_id=i, value=v) for i, v in zip(ids, values)])

def call(value, entity_kind='order', **changes):
    config = dict(expected_source=SOURCE, entity=entity_kind,
                  policy_version=entity_kind+'_canonical_utc_v1',
                  required_fields=list(ORDER if entity_kind == 'order' else PRODUCT),
                  row_budget=100, node_budget=100000, text_budget=100000,
                  depth_budget=5000, integer_bit_budget=1000)
    config.update(changes)
    return assess_required_fields(value, **config)

def check(value, code=None, entity_kind='order', **changes):
    global checks
    result = call(value, entity_kind=entity_kind, **changes)
    expected = (True, len(value['rows']), None) if code is None else (False, None, code)
    assert (result.passed, result.row_count, result.error_code) == expected, (checks, code)
    assert tuple(f.name for f in dataclasses.fields(result)) == ('passed', 'row_count', 'error_code')
    assert not hasattr(result, '__dict__')
    checks += 1
    return result

for entity, fields in [('order', ORDER), ('product', PRODUCT)]:
    check(snap([row(entity)]), entity_kind=entity)
    check(snap([]), entity_kind=entity, row_budget=0, node_budget=0, text_budget=0,
          depth_budget=0, integer_bit_budget=0)
    for field in fields:
        r = row(entity); del r[field]
        check(snap([r]), 'REQUIRED_FIELD_MISSING', entity_kind=entity)
        for bad in (None, '', 0, False, [], {}):
            r = row(entity); r[field] = bad
            check(snap([r]), 'INVALID_REQUIRED_FIELD_VALUE', entity_kind=entity)
    for extra in ('page', 'tenant_id', 'provenance', 'unexpected'):
        check(snap([]), 'FIELD_POLICY_UNAVAILABLE', entity_kind=entity,
              required_fields=fields+[extra])
    for version in ('unknown', 'order_canonical_utc_v1' if entity == 'product' else 'product_canonical_utc_v1'):
        check(snap([]), 'FIELD_POLICY_UNAVAILABLE', entity_kind=entity, policy_version=version)
    r = row(entity); r.update(tenant_id=None, account_id='not-authenticated', provenance={'page': None})
    check(snap([r]), entity_kind=entity)

# Canonical amount checks independently enumerate all supported integer widths.
for width in range(1, 17):
    r = row(); r['total_amount'] = '9'*width+'.0001'
    check(snap([r]))
for bad in ('00.0000', '01.0000', '0.000', '0.00000', '-0.0000', '+0.0000',
            '1e1.0000', '1'*17+'.0000', '１.0000', '1.００００', '1.0000\n'):
    r = row(); r['total_amount'] = bad
    check(snap([r]), 'INVALID_REQUIRED_FIELD_VALUE')

# Time limits, true Gregorian dates and explicit capability failures.
for stamp in ('0001-01-01T00:00:00Z', '2000-02-29T00:00:00Z',
              '9999-12-31T23:59:59.999999Z'):
    r = row(); r['source_updated_at'] = r['source_updated_at_raw'] = stamp
    check(snap([r]))
for digits in range(1, 7):
    r = row(); fraction = '123456'[:digits]
    r.update(source_updated_at='2024-02-29T23:59:59.'+fraction.ljust(6, '0')+'Z',
             source_updated_at_raw='2024-02-29T23:59:59.'+fraction+'Z')
    check(snap([r]))
for bad in ('1900-02-29T00:00:00Z', '0000-01-01T00:00:00Z',
            '2024-04-31T00:00:00Z', '2024-02-29T24:00:00Z',
            '2024-02-29T23:59:60Z', '２０２４-02-29T00:00:00Z',
            '2024-02-29T00:00:00.000000Z', STAMP+'\n'):
    r = row(); r['source_updated_at'] = bad
    check(snap([r]), 'INVALID_REQUIRED_FIELD_VALUE')
for zone in ('+00:00', '-00:00', '+23:59', '-23:59'):
    r = row(); r['source_updated_at_raw'] = STAMP[:-1]+zone
    check(snap([r]), 'FIELD_POLICY_UNAVAILABLE')
for zone in ('+24:00', '-24:00', '+00:60', '+0:00', '+0000'):
    r = row(); r['source_updated_at_raw'] = STAMP[:-1]+zone
    check(snap([r]), 'INVALID_REQUIRED_FIELD_VALUE')
for tz in ('UTC\n', 'utc', ' ', 'not-an-IANA-name', 'Asia/Shanghai', 'x'*1000):
    r = row(); r['source_timezone'] = tz
    check(snap([r]), 'FIELD_POLICY_UNAVAILABLE')
r = row(); r['source_updated_at_raw'] = STAMP[:-1]+'.000000Z'
check(snap([r]))
r = row(); r['source_updated_at_raw'] = '2024-02-29T23:59:58Z'
check(snap([r]), 'SOURCE_TIME_VALUE_MISMATCH')

# Precise stage ordering and complete tail scans.
first = row(); first['source_created_at_raw'] = '2024-02-29T23:59:58Z'
last = row(); last['currency'] = 'bad'
check(snap([first, last]), 'INVALID_REQUIRED_FIELD_VALUE')
check(snap([first, {}]), 'REQUIRED_FIELD_MISSING')
r = row(); r['external_id'] = None; del r['source_timezone']
check(snap([r]), 'REQUIRED_FIELD_MISSING')
r = row(); r['external_id'] = ''; r['source_timezone'] = 'elsewhere'
check(snap([r]), 'INVALID_REQUIRED_FIELD_VALUE', required_fields=list(reversed(ORDER)))
r = row(); r['tail'] = object()
check(snap([r]), 'INVALID_NON_EMPTY_CONTENT', policy_version='unknown')
check(snap([]), 'FIELD_POLICY_UNAVAILABLE', required_fields=['page'])
check(snap([]), 'REQUIRED_FIELD_SET_INCOMPLETE', required_fields=['external_id'])
bad = snap([row()]); bad['source_ref'] = 'steps.other.rows'
check(bad, 'SOURCE_REFERENCE_MISMATCH', policy_version='unknown')
bad = snap([row()]); bad['rows'][0]['occurrence_id'] = '00000002-0000-0000-0000-000000000000'
check(bad, 'OCCURRENCE_MISMATCH', policy_version='unknown')

# Iterative deep traversal, alias accounting and no untrusted hooks.
deep = None
for _ in range(2500): deep = [deep]
r = row(); r['deep'] = deep
check(snap([r]))
cycle = {}; cycle['self'] = cycle
r = row(); r['cycle'] = cycle
check(snap([r]), 'INVALID_NON_EMPTY_CONTENT')
class TrapMeta(type):
    def __eq__(cls, other): raise AssertionError('metaclass eq hook')
    def __hash__(cls): raise AssertionError('metaclass hash hook')
class Trap(metaclass=TrapMeta):
    armed = False
    def fail(self, *args):
        if self.armed: raise AssertionError('user hook')
        return 123456
    __hash__ = __eq__ = __len__ = __iter__ = __bool__ = __repr__ = __str__ = fail
for param in ('entity', 'policy_version', 'expected_source', 'required_fields',
              'row_budget', 'node_budget', 'text_budget', 'depth_budget', 'integer_bit_budget'):
    trap = Trap(); trap.armed = True
    check(None, 'INVALID_REQUIRED_FIELDS_INPUT', **{param: trap})
for placement in ('key', 'value'):
    trap = Trap(); r = row()
    if placement == 'key': r[trap] = None
    else: r['tail'] = trap
    trap.armed = True
    check(snap([r]), 'INVALID_NON_EMPTY_CONTENT')

result = check(snap([row()]))
try: result.row_count = 9
except (dataclasses.FrozenInstanceError, AttributeError): pass
else: raise AssertionError('mutable decision')
assert type(result.passed) is bool and type(result.row_count) is int
for secret in ('review-only', 'not-authenticated', SOURCE, 'external_id'):
    assert secret not in repr(result)

print(json.dumps(dict(classification='independent_synthetic_given_content_risk_probe',
                     started_utc=started, finished_utc=datetime.now(timezone.utc).isoformat(),
                     checks=checks, failures=0,
                     module_sha256=sha(ROOT/'src/shadow_rpa/execution/required_fields.py'),
                     adr_sha256=sha(ROOT/'docs/adr/0034-required-fields-content-assessment.md'),
                     frozen_behavior_test_sha256=sha(ROOT/'tests/unit/test_required_fields_content.py')),
                 indent=2))
