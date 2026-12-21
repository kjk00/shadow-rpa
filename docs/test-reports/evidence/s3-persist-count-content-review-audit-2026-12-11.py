"""Independent ADR33 probes; no unit-test helpers or internal mocks."""
from __future__ import annotations
from copy import deepcopy
from dataclasses import FrozenInstanceError, fields
import inspect


def uuid(n):
    return f'00000000-0000-0000-0000-{n:012x}'


def fixture(n=2):
    members = [uuid(i + 1) for i in range(n)]
    source = {'source_ref': 'steps.collect.rows', 'member_ids': members.copy(),
              'rows': [{'occurrence_id': m, 'value': {}} for m in members]}
    p = {'step_id': 'save', 'source_ref': 'steps.collect.rows', 'origin_id': uuid(10001),
         'registration_id': uuid(10002), 'registration_revision': 1, 'trust_epoch': 1,
         'member_ids': members.copy()}
    rs = []
    for i, m in enumerate(members):
        rs.append({'receipt_id': uuid(20000 + i), 'step_id': 'save',
                   'origin_id': p['origin_id'], 'registration_id': p['registration_id'],
                   'registration_revision': 1, 'trust_epoch': 1, 'member_ids': [m],
                   'accepted_count': 1, 'inserted_count': 0, 'updated_count': 0,
                   'unchanged_count': 1})
    out = {'step_id': 'save', 'receipt_ids': [r['receipt_id'] for r in rs], 'accepted_count': n}
    return [source, p, rs, out]


def main():
    from shadow_rpa.execution.persist_count import assess_persist_count, PersistCountDecision
    checked = 0
    budgets = dict(expected_source='steps.collect.rows', expected_persisted='steps.save.accepted_count',
                   row_budget=2000, node_budget=10000, text_budget=10000, depth_budget=2000,
                   integer_bit_budget=16, member_budget=4000)

    def check(data, code=None, count=None, **options):
        nonlocal checked
        result = assess_persist_count(*data, **(budgets | options))
        expected = (True, count, count, None) if code is None else (False, None, None, code)
        observed = (result.passed, result.source_count, result.accepted_count, result.error_code)
        assert observed == expected, (checked + 1, observed, expected)
        checked += 1
        return result

    check(fixture(), count=2)
    check(fixture(0), count=0, row_budget=0, node_budget=0, text_budget=0, depth_budget=0,
          integer_bit_budget=1, member_budget=0)
    check(fixture(0), 'COUNT_INTEGER_BUDGET_EXCEEDED', integer_bit_budget=0)
    check(fixture(1), count=1, integer_bit_budget=1, member_budget=2, row_budget=1, node_budget=1)
    check(fixture(), 'MEMBER_BUDGET_EXCEEDED', member_budget=3)
    check(fixture(), count=2, member_budget=4)
    for name in ('row_budget','node_budget','text_budget','depth_budget','integer_bit_budget','member_budget'):
        check(fixture(), 'INVALID_PERSIST_COUNT_INPUT', **{name: True})
    for name, value in [('expected_source','steps.collect.rows\n'),
                        ('expected_persisted','steps.save.accepted_count\n'),
                        ('expected_persisted','steps.save.rows')]:
        check(fixture(), 'INVALID_PERSIST_COUNT_INPUT', **{name:value})

    # Source errors outrank malformed count-side envelopes and only EMPTY_ROWS continues.
    d=fixture(); d[0]['rows'][-1]['value']={'x':object()}; d[1]=None
    check(d, 'INVALID_NON_EMPTY_CONTENT')
    d=fixture(); d[0]['rows'][-1]['occurrence_id']=uuid(999)
    check(d, 'OCCURRENCE_MISMATCH')
    d=fixture(); d[0]['source_ref']='steps.other.rows'; d[1]=None
    check(d, 'SOURCE_REFERENCE_MISMATCH')
    d=fixture(0); del d[0]['rows']; check(d, 'INVALID_NON_EMPTY_INPUT')

    # Phase3a all widths precede 3b/3c, including the last receipt.
    d=fixture(); d[1]['member_ids']=[object()]*10; d[2][-1]['extra']=0
    check(d, 'INVALID_PERSIST_COUNT_INPUT', member_budget=0)
    d=fixture(); d[3]['extra']=0; d[1]['member_ids']=[object()]*10
    check(d, 'INVALID_PERSIST_COUNT_INPUT', member_budget=0)
    d=fixture(); d[2]=d[2]*501; check(d, 'INVALID_PERSIST_COUNT_INPUT')
    d=fixture(); d[1]['member_ids']=[object()]*10
    check(d, 'MEMBER_BUDGET_EXCEEDED', member_budget=0)
    d=fixture(); d[1]['registration_revision']=1<<100000
    check(d, 'COUNT_INTEGER_BUDGET_EXCEEDED')
    d=fixture(); d[2][-1]['unchanged_count']=1<<100000
    check(d, 'COUNT_INTEGER_BUDGET_EXCEEDED')
    d=fixture(); d[3]['accepted_count']=1<<100000
    check(d, 'COUNT_INTEGER_BUDGET_EXCEEDED')
    d=fixture(); d[2][-1]['accepted_count']=True; check(d, 'INVALID_PERSIST_COUNT_INPUT')
    d=fixture(); d[2][-1]['accepted_count']=-1; check(d, 'INVALID_PERSIST_COUNT_INPUT')
    d=fixture(); d[2][-1]['receipt_id'] += '\n'; check(d, 'INVALID_PERSIST_COUNT_INPUT')

    # B-bit original operands may yield a B+2-bit three-way sum: reject by relation, not width.
    d=fixture(1); d[2][0].update(inserted_count=1,updated_count=1,unchanged_count=1)
    check(d, 'RECEIPT_COUNT_MISMATCH', integer_bit_budget=1)
    check(fixture(1000), count=1000)
    d=fixture(1000); d[2].append(deepcopy(d[2][-1])); check(d, 'INVALID_PERSIST_COUNT_INPUT')
    d=fixture(); d[3]['receipt_ids']=[uuid(999)]*1001; check(d, 'INVALID_PERSIST_COUNT_INPUT')

    # Raw original relations precede fixed-p/source/member binding.
    d=fixture(); d[2][1]['receipt_id']=d[2][0]['receipt_id']; check(d,'DUPLICATE_IDENTITY')
    d=fixture(); d[2][1]['origin_id']=uuid(999); check(d,'ORIGIN_BINDING_MISMATCH')
    d=fixture(); d[2][1]['member_ids']=[d[2][0]['member_ids'][0]]; check(d,'COVERAGE_MISMATCH')
    d=fixture(); d[3]['accepted_count']=1; check(d,'OUTPUT_MISMATCH',expected_persisted='steps.other.accepted_count')
    check(fixture(),'PERSIST_REFERENCE_MISMATCH',expected_persisted='steps.other.accepted_count')
    d=fixture(); d[1]['source_ref']='steps.other.rows'; check(d,'PERSIST_SOURCE_REFERENCE_MISMATCH')
    d=fixture(); replacements=[uuid(900),uuid(901)]; d[1]['member_ids']=replacements
    for r,m in zip(d[2],replacements):r['member_ids']=[m]
    check(d,'SOURCE_MEMBERSHIP_MISMATCH')
    d=fixture(); d[0]['member_ids'].reverse(); d[0]['rows'].reverse(); d[2].reverse(); d[3]['receipt_ids'].reverse()
    check(d,count=2)
    d=fixture(); shared={'v':[1]}; d[0]['rows'][0]['value']=shared; d[0]['rows'][1]['value']=shared
    check(d,count=2,node_budget=8,text_budget=2,depth_budget=2)
    check(d,'CONTENT_NODE_BUDGET_EXCEEDED',node_budget=7)
    cyclic={}; cyclic['loop']=cyclic; d=fixture(1);d[0]['rows'][0]['value']=cyclic
    check(d,'INVALID_NON_EMPTY_CONTENT')
    chain={}; root=chain
    for _ in range(1200): nxt={};chain['n']=nxt;chain=nxt
    d=fixture(1);d[0]['rows'][0]['value']=root;check(d,count=1,node_budget=2401,text_budget=1200)

    # Malicious values, keys and metaclasses are armed only after fixture construction.
    hits=[]
    class BadMeta(type):
        def __eq__(self,other):hits.append('meta_eq');raise AssertionError('hook')
        def __hash__(self):hits.append('meta_hash');raise AssertionError('hook')
    class Bad(metaclass=BadMeta):
        def __len__(self):hits.append('len');raise AssertionError('hook')
        def __iter__(self):hits.append('iter');raise AssertionError('hook')
        def __repr__(self):hits.append('repr');raise AssertionError('hook')
        def __bool__(self):hits.append('bool');raise AssertionError('hook')
    d=fixture();d[1]['member_ids']=Bad();check(d,'INVALID_PERSIST_COUNT_INPUT')
    d=fixture();d[2][0]['accepted_count']=Bad();check(d,'INVALID_PERSIST_COUNT_INPUT')
    class Key:
        armed=False
        def __hash__(self):
            if self.armed:hits.append('hash');raise AssertionError('hook')
            return 5
        def __eq__(self,other):
            if self.armed:hits.append('eq');raise AssertionError('hook')
            return False
    d=fixture();key=Key();d[1][key]=d[1].pop('origin_id');key.armed=True
    check(d,'INVALID_PERSIST_COUNT_INPUT')
    check(d,'MEMBER_BUDGET_EXCEEDED',member_budget=0)
    assert hits==[],hits;checked+=1

    d=fixture();before=deepcopy(d);result=check(d,count=2);assert d==before;checked+=1
    d[0]['rows'].clear();d[1]['member_ids'].clear();d[2].clear();d[3]['accepted_count']=0
    assert result==PersistCountDecision(True,2,2,None);checked+=1
    assert tuple(f.name for f in fields(result))==('passed','source_count','accepted_count','error_code');checked+=1
    assert not hasattr(result,'__dict__');checked+=1
    try:result.passed=False
    except FrozenInstanceError:checked+=1
    else:raise AssertionError('result mutable')
    sig=inspect.signature(assess_persist_count)
    assert all(p.default is inspect.Parameter.empty for p in sig.parameters.values());checked+=1
    print(f'Independent ADR33 checks: {checked}; failures: 0')


if __name__=='__main__':main()
