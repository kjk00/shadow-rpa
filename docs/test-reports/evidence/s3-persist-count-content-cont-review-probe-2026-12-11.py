"""Independent ADR-0033 content assertions; no test helper or oracle imports."""
from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from shadow_rpa.execution.persist_count import assess_persist_count

SOURCE = 'steps.read.rows'
PERSISTED = 'steps.write.accepted_count'
LIMITS = dict(expected_source=SOURCE, expected_persisted=PERSISTED,
              row_budget=100, node_budget=1000, text_budget=1000,
              depth_budget=100, integer_bit_budget=100, member_budget=200)
CHECKS = []

def identity(n):
    return f'{n:08x}-1234-1234-1234-123456789abc'

def snapshot(n=3, split=False):
    members = [identity(100+i) for i in range(n)]
    source = dict(source_ref=SOURCE, member_ids=members[:],
                  rows=[dict(occurrence_id=m, value={'x': 1}) for m in members])
    persist = dict(step_id='write', source_ref=SOURCE, origin_id=identity(1),
                   registration_id=identity(2), registration_revision=1,
                   trust_epoch=1, member_ids=members[:])
    partitions = [[m] for m in members] if split else [members] if members else []
    receipts = [dict(receipt_id=identity(1000+i), step_id='write',
                     origin_id=identity(1), registration_id=identity(2),
                     registration_revision=1, trust_epoch=1, member_ids=part[:],
                     accepted_count=len(part), inserted_count=0, updated_count=0,
                     unchanged_count=len(part)) for i, part in enumerate(partitions)]
    output = dict(step_id='write', receipt_ids=[r['receipt_id'] for r in receipts],
                  accepted_count=n)
    return [source, persist, receipts, output]

def check(label, args, code=None, count=None, **limits):
    result = assess_persist_count(*args, **dict(LIMITS, **limits))
    actual = (result.passed, result.source_count, result.accepted_count, result.error_code)
    expected = (True, count, count, None) if code is None else (False, None, None, code)
    assert actual == expected, (label, actual, expected)
    assert not hasattr(result, '__dict__')
    assert tuple(f.name for f in dataclasses.fields(result)) == (
        'passed', 'source_count', 'accepted_count', 'error_code')
    CHECKS.append(label)

class Poison:
    armed = False
    calls = 0
    def hit(self):
        if self.armed:
            self.calls += 1
            raise AssertionError('unknown input method called')
        return 77
    def __hash__(self): return self.hit()
    def __eq__(self, other): return self.hit()
    def __len__(self): return self.hit()
    def __iter__(self): self.hit(); return iter(())
    def __bool__(self): self.hit(); return False
    def __str__(self): self.hit(); return ''
    def __repr__(self): self.hit(); return ''

def run():
    for n in range(9):
        for split in (False, True):
            args = snapshot(n, split)
            check(f'complete-{n}-{split}', args, count=n)
            args[0]['rows'].reverse(); args[1]['member_ids'].reverse()
            args[2].reverse(); args[3]['receipt_ids'].reverse()
            check(f'permuted-{n}-{split}', args, count=n)

    for position, fields in ((1, ('step_id', 'source_ref', 'origin_id', 'registration_id',
                                  'registration_revision', 'trust_epoch', 'member_ids')),
                             (2, ('receipt_id', 'step_id', 'origin_id', 'registration_id',
                                  'registration_revision', 'trust_epoch', 'member_ids',
                                  'accepted_count', 'inserted_count', 'updated_count', 'unchanged_count')),
                             (3, ('step_id', 'receipt_ids', 'accepted_count'))):
        for field in fields:
            args = snapshot(); obj = Poison(); obj.armed = True
            (args[2][0] if position == 2 else args[position])[field] = obj
            check(f'poison-value-{position}-{field}', args, 'INVALID_PERSIST_COUNT_INPUT')
            assert obj.calls == 0

    for position in (1, 2, 3):
        args = snapshot(); row = args[2][0] if position == 2 else args[position]
        obj = Poison(); row[obj] = row.pop(next(iter(row))); obj.armed = True
        check(f'poison-key-{position}', args, 'INVALID_PERSIST_COUNT_INPUT')
        assert obj.calls == 0

    args = snapshot(); poison = Poison(); args[1][poison] = args[1].pop('step_id'); poison.armed = True
    check('member-budget-before-malformed-key', args, 'MEMBER_BUDGET_EXCEEDED', member_budget=0)
    assert poison.calls == 0
    args = snapshot(); args[2][0]['registration_revision'] = 1 << 200
    args[3]['accepted_count'] = object()
    check('raw-integer-before-later-output-type', args, 'COUNT_INTEGER_BUDGET_EXCEEDED')
    args = snapshot(); args[2][0]['receipt_id'] = object(); args[3]['extra'] = 1
    check('output-width-before-receipt-fields', args, 'INVALID_PERSIST_COUNT_INPUT', member_budget=0)
    args = snapshot(); args[2].append({})
    check('last-receipt-width-before-member-budget', args, 'INVALID_PERSIST_COUNT_INPUT', member_budget=0)

    for position in (1, 2):
        for field in ('registration_revision', 'trust_epoch'):
            for raw in (1 << 99, 1 << 100):
                args = snapshot(); args[1][field] = raw; args[2][0][field] = raw
                check(f'raw-int-{position}-{field}-{raw.bit_length()}', args,
                      None if raw.bit_length() == 100 else 'COUNT_INTEGER_BUDGET_EXCEEDED', count=3)
    for field in ('accepted_count', 'inserted_count', 'updated_count', 'unchanged_count'):
        args = snapshot(); args[2][0][field] = 1 << 100
        check(f'raw-count-bit-{field}', args, 'COUNT_INTEGER_BUDGET_EXCEEDED')

    for budget in ('row_budget', 'node_budget', 'text_budget', 'depth_budget', 'integer_bit_budget', 'member_budget'):
        obj = Poison(); obj.armed = True
        check(f'poison-budget-{budget}', [None]*4, 'INVALID_PERSIST_COUNT_INPUT', **{budget:obj})
        assert obj.calls == 0
    args = snapshot(0)
    check('zero-all-noninteger-budgets-zero', args, count=0, row_budget=0,
          node_budget=0, text_budget=0, depth_budget=0, member_budget=0, integer_bit_budget=1)
    args = snapshot(); args[1]['source_ref'] = 'steps.other.rows'; args[3]['accepted_count'] = 0
    check('original-output-before-late-source', args, 'OUTPUT_MISMATCH')
    args = snapshot(); args[0]['rows'][-1]['value']['tail'] = object(); args[1] = object()
    check('complete-source-before-count-shape', args, 'INVALID_NON_EMPTY_CONTENT')
    args = snapshot(); args[1]['member_ids'][-1] = identity(9000); args[2][0]['member_ids'][-1] = identity(9000)
    check('same-count-distinct-members', args, 'SOURCE_MEMBERSHIP_MISMATCH')

if __name__ == '__main__':
    paths = [Path(__file__).resolve(), ROOT/'docs/adr/0033-persist-count-content-assessment.md',
             ROOT/'tests/unit/test_persist_count_content.py']
    paths += sorted(p for p in (ROOT/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    def hashes():
        return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    before=hashes(); start=datetime.now(timezone.utc).isoformat(); run(); after=hashes()
    assert before == after
    print(json.dumps(dict(utc_start=start, utc_end=datetime.now(timezone.utc).isoformat(),
                         checks=len(CHECKS), failures=0, labels=CHECKS,
                         inputs_before=before, inputs_after=after), indent=2))
