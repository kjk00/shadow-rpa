"""REQ-EXEC-001 / T-EXEC-001-01: ADR-0014 pure batch plans.

Reviewed fixture expectations are immutable oracle data, not implementation output.
These tests do not grant service, fact-provenance, database or UAT acceptance.
"""
from __future__ import annotations

import copy
import dataclasses
import importlib
import importlib.util
import itertools
import json
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
import unittest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / 'docs/test-fixtures/s3-step-batch-v1.json').read_text(encoding='utf-8'))
MODULE = 'shadow_rpa.execution.step_batch'
MISSING = 'REQ-EXEC-001 missing ADR-0014 step-batch projection API'
FIELDS = ('accepted', 'changes', 'last_planned_sequence', 'stop_required', 'quarantine_required', 'error_code')
CHANGE_FIELDS = ('step_id', 'from_state', 'from_version', 'state', 'version')
EDGES = (
    ('step.started', 'pending', ('step_start_allowed',)),
    ('step.waiting_human', 'running', ('human_wait_defined',)),
    ('step.resumed', 'waiting_human', ('human_probe_passed',)),
    ('step.succeeded', 'running', ('step_success_verified',)),
    ('step.failed', 'running', ('known_failure',)),
    ('step.failed', 'waiting_human', ('known_failure',)),
    ('step.uncertain', 'running', ('unknown_result',)),
    ('step.uncertain', 'waiting_human', ('unknown_result',)),
    ('step.cancelled', 'running', ('safe_stop_confirmed', 'result_known')),
    ('step.cancelled', 'waiting_human', ('safe_stop_confirmed', 'result_known')),
)

class StringChild(str): pass
class IntChild(int): pass
class DictChild(dict): pass
class ListChild(list): pass
class TupleChild(tuple): pass

def prepare(raw):
    values = copy.deepcopy(raw)
    summary = importlib.import_module('shadow_rpa.execution.event_sequence').EventSummary
    if type(values['new_events']) is list:
        values['new_events'] = tuple(summary(**row) for row in values['new_events'])
    return values

def base(kind='step.started', state='pending', stop=False, quarantine=False):
    values = prepare(FIXTURE['cases'][0]['input'])
    for key in ('new_events', 'events', 'evidences'): values[key] = values[key][:1]
    values['snapshot']['steps'][0]['state'] = state
    values['snapshot'].update(stop_required=stop, quarantine_required=quarantine)
    values['events'][0]['type'] = kind
    return values

def summary_set(values, key, value):
    row = values['new_events'][0]
    values['new_events'] = (dataclasses.replace(row, **{key: value}),) + values['new_events'][1:]

def scope_row(values, scope):
    return {
        'snapshot': values['snapshot'], 'step': values['snapshot']['steps'][0],
        'event': values['events'][0], 'evidence': values['evidences'][0],
        'facts': values['evidences'][0]['facts'],
    }[scope]

def put_scope(values, scope, replacement):
    if scope == 'step': values['snapshot']['steps'][0] = replacement
    elif scope == 'event': values['events'][0] = replacement
    elif scope == 'evidence': values['evidences'][0] = replacement
    elif scope == 'facts': values['evidences'][0]['facts'] = replacement
    else: values[scope] = replacement

def scope_error(scope):
    return 'INVALID_BATCH_SNAPSHOT' if scope in ('snapshot', 'step', 'steps') else 'INVALID_STEP_EVENT' if scope in ('event', 'events') else 'INVALID_NEW_EVENTS' if scope == 'new_events' else 'INVALID_EVENT_EVIDENCE'

class StepBatchProjectionTests(unittest.TestCase):
    def api(self):
        try: spec = importlib.util.find_spec(MODULE)
        except ModuleNotFoundError: spec = None
        self.assertIsNotNone(spec, MISSING)
        module = importlib.import_module(MODULE)
        self.assertTrue(callable(getattr(module, 'plan_step_event_batch', None)), MISSING)
        for name in ('StepBatchDecision', 'StepChange'): self.assertIsInstance(getattr(module, name, None), type, MISSING)
        return module

    def call(self, module, values):
        return module.plan_step_event_batch(values['snapshot'], values['new_events'], values['events'], values['evidences'], cancel_requested=values['cancel_requested'])

    def assert_decision(self, module, result, expected):
        self.assertIs(type(result), module.StepBatchDecision)
        self.assertEqual(tuple(f.name for f in dataclasses.fields(result)), FIELDS)
        self.assertIs(type(result.changes), tuple)
        actual = {}
        for name in FIELDS:
            if name != 'changes': actual[name] = getattr(result, name)
        actual['changes'] = []
        for row in result.changes:
            self.assertIs(type(row), module.StepChange)
            self.assertEqual(tuple(f.name for f in dataclasses.fields(row)), CHANGE_FIELDS)
            item = {name: getattr(row, name) for name in CHANGE_FIELDS}
            for name, value in item.items(): self.assertIs(type(value), int if name in ('version', 'from_version') else str)
            self.assertEqual(row.version, row.from_version + 1)
            actual['changes'].append(item)
        for name in ('accepted', 'stop_required', 'quarantine_required'): self.assertIs(type(getattr(result, name)), bool)
        if result.last_planned_sequence is not None: self.assertIs(type(result.last_planned_sequence), int)
        if result.error_code is not None: self.assertIs(type(result.error_code), str)
        self.assertEqual(actual, expected)

    def reject(self, module, values, code, valid=True, last=1, quarantine=False):
        result = self.call(module, values)
        self.assert_decision(module, result, dict(accepted=False, changes=[], last_planned_sequence=last if valid else None, stop_required=True, quarantine_required=quarantine if valid else False, error_code=code))
        self.assertNotIn('SYN-PRIVATE', repr(result))
        return result

    def check_case(self, case):
        module = self.api()
        values = prepare(case['input'])
        before = copy.deepcopy(values)
        result = self.call(module, values)
        self.assert_decision(module, result, case['expected'])
        self.assertEqual(values, before)
        if not result.accepted:
            for marker in ('SYN-PRIVATE', 'payload_sha256', 'event_id', 'facts'): self.assertNotIn(marker, repr(result))

    def test_public_package_exports_are_identical(self):
        module = self.api()
        package = importlib.import_module('shadow_rpa.execution')
        for name in ('plan_step_event_batch', 'StepBatchDecision', 'StepChange'):
            self.assertIs(getattr(package, name, None), getattr(module, name))
            self.assertIn(name, package.__all__)

    def test_accepted_list_tuple_combinations_keep_order(self):
        module = self.api()
        expected = FIXTURE['cases'][0]['expected']
        for choices in itertools.product((list, tuple), repeat=3):
            values = prepare(FIXTURE['cases'][0]['input'])
            for convert, (container, key) in zip(choices, ((values['snapshot'], 'steps'), (values, 'events'), (values, 'evidences'))): container[key] = convert(container[key])
            self.assert_decision(module, self.call(module, values), expected)

    def test_nonnative_containers_and_plain_summary_list_are_rejected(self):
        module = self.api()
        for scope in ('snapshot', 'steps', 'new_events', 'events', 'evidences'):
            row = base()['snapshot']['steps'] if scope == 'steps' else base()[scope]
            candidates = (None, True, 1, 'SYN-PRIVATE', DictChild(), ListChild(row if type(row) in (list, tuple) else []), TupleChild(row if type(row) in (list, tuple) else ()))
            if scope == 'snapshot': candidates += (MappingProxyType(row),)
            if scope == 'new_events': candidates += (list(row),)
            for index, bad in enumerate(candidates):
                with self.subTest(scope=scope, index=index):
                    values = base()
                    if scope == 'steps': values['snapshot']['steps'] = bad
                    else: values[scope] = bad
                    self.reject(module, values, scope_error(scope), valid=scope not in ('snapshot', 'steps'))

    def test_only_exact_dicts_are_accepted_at_every_mapping(self):
        module = self.api()
        for scope in ('snapshot', 'step', 'event', 'evidence', 'facts'):
            original = scope_row(base(), scope)
            for index, bad in enumerate((None, [], (), True, 0, 'SYN-PRIVATE', DictChild(original), MappingProxyType(original))):
                with self.subTest(scope=scope, index=index):
                    values = base(); put_scope(values, scope, bad)
                    self.reject(module, values, scope_error(scope), valid=scope not in ('snapshot', 'step'))

    def test_every_mapping_key_requires_native_string(self):
        module = self.api()
        for scope in ('snapshot', 'step', 'event', 'evidence', 'facts'):
            for field in scope_row(base(), scope):
                with self.subTest(scope=scope, field=field):
                    values = base(); row = scope_row(values, scope)
                    put_scope(values, scope, {StringChild(k) if k == field else k: v for k,v in row.items()})
                    self.reject(module, values, scope_error(scope), valid=scope not in ('snapshot', 'step'))

    def test_required_mapping_fields_and_extras(self):
        module = self.api()
        for scope in ('snapshot', 'step', 'event', 'evidence'):
            for field in tuple(scope_row(base(), scope)) + ('extra',):
                with self.subTest(scope=scope, field=field):
                    values = base(); row = scope_row(values, scope)
                    if field == 'extra': row[field] = 'SYN-PRIVATE'
                    else: del row[field]
                    self.reject(module, values, scope_error(scope), valid=scope not in ('snapshot', 'step'))

    def test_all_string_fields_reject_subclasses(self):
        module = self.api()
        for scope, fields in (('step', ('step_id','state')), ('event',('step_id','type','event_id','payload_sha256')), ('evidence',('event_id','payload_sha256'))):
            for field in fields:
                values = base(); row = scope_row(values, scope); row[field] = StringChild(row[field])
                self.reject(module, values, scope_error(scope), valid=scope != 'step')
        for field in ('event_id','payload_sha256'):
            values = base(); summary_set(values, field, StringChild(getattr(values['new_events'][0],field)))
            self.reject(module, values, 'INVALID_NEW_EVENTS')

    def test_scalar_integer_and_boolean_fields_require_exact_types(self):
        module = self.api()
        for scope, field, minimum in (('snapshot','last_sequence',1),('step','version',0),('event','sequence',1),('evidence','sequence',1),('summary','sequence',1)):
            for index, bad in enumerate((True, False, None, 2.0, '2', IntChild(2), minimum-1)):
                with self.subTest(scope=scope, field=field, index=index):
                    values = base()
                    if scope == 'summary': summary_set(values, field, bad)
                    else: scope_row(values, scope)[field] = bad
                    self.reject(module, values, 'INVALID_NEW_EVENTS' if scope=='summary' else scope_error(scope), valid=scope not in ('snapshot','step'))
        for field in ('attempt_started','stop_required','quarantine_required','cancel_requested'):
            for index, bad in enumerate((None, 0, 1, 'false', [], IntChild(0))):
                values = base()
                if field=='cancel_requested': values[field]=bad
                else: values['snapshot'][field]=bad
                self.reject(module, values, 'INVALID_CANCEL_CONTEXT' if field=='cancel_requested' else 'INVALID_BATCH_SNAPSHOT', valid=field=='cancel_requested')

    def test_cancel_context_is_mandatory(self):
        module = self.api(); values=base()
        with self.assertRaises(TypeError): module.plan_step_event_batch(values['snapshot'],values['new_events'],values['events'],values['evidences'])

    def test_exact_summary_instances_only_and_missing_members_reject(self):
        module = self.api()
        summary = importlib.import_module('shadow_rpa.execution.event_sequence').EventSummary
        class SummaryChild(summary): pass
        original = base()['new_events'][0]
        for bad in (dataclasses.asdict(original), None, SummaryChild(original.event_id,original.sequence,original.payload_sha256)):
            values=base(); values['new_events']=(bad,); self.reject(module,values,'INVALID_NEW_EVENTS')
        for field in ('event_id','sequence','payload_sha256'):
            damaged=object.__new__(summary)
            for other in ('event_id','sequence','payload_sha256'):
                if other!=field: object.__setattr__(damaged,other,getattr(original,other))
            values=base(); values['new_events']=(damaged,); self.reject(module,values,'INVALID_NEW_EVENTS')

    def test_step_identifier_ascii_length_and_absolute_end(self):
        module=self.api()
        for good in ('A','a0_-','A'+'_'*127):
            values=base(); values['snapshot']['steps'][0]['step_id']=good; values['events'][0]['step_id']=good
            self.assertTrue(self.call(module,values).accepted)
        for bad in ('','A'+'_'*128,'0step','_step','-step','订单','é','a b',' a','a\n','a\r\n','a\x00',b'a',None,1):
            for scope in ('step','event'):
                values=base(); scope_row(values,scope)['step_id']=bad
                self.reject(module,values,scope_error(scope),valid=scope!='step')

    def test_uuid_digest_canonical_boundaries_for_all_three_arrays(self):
        module=self.api(); uuid='abcdef01-abcd-abcd-abcd-abcdef012345'
        for field,good,bads in (('event_id',uuid,(uuid.upper(),uuid.replace('-',''),uuid[:-1],uuid+'0',' '+uuid,uuid+'\n','g'+uuid[1:],None,b'uuid',1)),('payload_sha256','f'*64,('F'*64,'f'*63,'f'*65,'g'*64,'f'*64+'\n',' '+'f'*64,None,b'hash',1))):
            values=base(); summary_set(values,field,good)
            for collection in ('events','evidences'): values[collection][0][field]=good
            self.assertTrue(self.call(module,values).accepted)
            for scope in ('summary','event','evidence'):
                for index,bad in enumerate(bads):
                    with self.subTest(scope=scope,field=field,index=index):
                        values=base()
                        if scope=='summary':summary_set(values,field,bad)
                        else:scope_row(values,scope)[field]=bad
                        self.reject(module,values,'INVALID_NEW_EVENTS' if scope=='summary' else scope_error(scope))
        for good in ('00000000-0000-0000-0000-000000000000','ffffffff-ffff-ffff-ffff-ffffffffffff'):
            values=base();summary_set(values,'event_id',good)
            for collection in ('events','evidences'):values[collection][0]['event_id']=good
            self.assertTrue(self.call(module,values).accepted)

    def test_each_guard_missing_false_and_nonboolean_for_every_allowed_source(self):
        module=self.api()
        for kind,state,edge in EDGES:
            for stop in (False,True):
                if stop and kind in ('step.started','step.waiting_human','step.resumed'):continue
                guard=('step_belongs_to_attempt','inflight_result_authorized' if stop else 'attempt_accepts_step_events')+edge
                for field in guard:
                    for mode in ('missing','false','truthy'):
                        with self.subTest(kind=kind,state=state,stop=stop,field=field,mode=mode):
                            values=base(kind,state,stop);facts=values['evidences'][0]['facts']
                            if mode=='missing':facts.pop(field)
                            else:facts[field]=1 if mode=='truthy' else False
                            self.reject(module,values,'INVALID_EVENT_EVIDENCE' if mode=='truthy' else 'TRANSITION_GUARD_FAILED')
        for field in ('step_belongs_to_attempt','cleanup_authorized'):
            for mode in ('missing','false','truthy'):
                values=base('step.cancelled','pending',True);facts=values['evidences'][0]['facts']
                if mode=='missing':facts.pop(field)
                else:facts[field]=1 if mode=='truthy' else False
                self.reject(module,values,'INVALID_EVENT_EVIDENCE' if mode=='truthy' else 'TRANSITION_GUARD_FAILED')

    def test_unrelated_boolean_facts_and_old_guards_are_ignored(self):
        module=self.api()
        for old in (True,False):
            values=base();values['evidences'][0]['facts'].update({'':False,'无关':True,' '*300:False,'step_is_current':old,'sequence_is_next':old,'cancel_authorized':old})
            self.assertTrue(self.call(module,values).accepted)
        for index,bad in enumerate((0,1,None,'false',[],{},IntChild(1))):
            values=base();values['evidences'][0]['facts']['unused']=bad
            self.reject(module,values,'INVALID_EVENT_EVIDENCE')

    def test_empty_batch_checks_all_valid_layouts_and_barrier_stickiness(self):
        module=self.api()
        layouts=(('pending',),('succeeded',),('succeeded','pending'),('succeeded','running','pending'),('succeeded','waiting_human','pending'),('failed','pending'),('uncertain','cancelled','pending'),('succeeded','cancelled','cancelled','pending'),('succeeded','failed','cancelled','pending'))
        for states in layouts:
            stopped=any(s in ('failed','uncertain','cancelled') for s in states)
            for incident in (False,True):
                values=base();values['snapshot']['steps']=[dict(step_id='s'+str(i),state=s,version=0) for i,s in enumerate(states)]
                values['snapshot'].update(stop_required=stopped or incident,quarantine_required=incident or 'uncertain' in states)
                values.update(new_events=(),events=[],evidences=[])
                self.assert_decision(module,self.call(module,values),dict(accepted=True,changes=[],last_planned_sequence=1,stop_required=stopped or incident,quarantine_required=incident or 'uncertain' in states,error_code=None))

    def test_zero_versions_and_large_native_integer_watermark(self):
        module=self.api();values=base();large=10**100
        values['snapshot']['steps'][0]['version']=0;values['snapshot']['last_sequence']=large
        summary_set(values,'sequence',large+1)
        for collection in ('events','evidences'):values[collection][0]['sequence']=large+1
        result=self.call(module,values)
        self.assert_decision(module,result,dict(accepted=True,changes=[dict(step_id='a',from_state='pending',from_version=0,state='running',version=1)],last_planned_sequence=large+1,stop_required=False,quarantine_required=False,error_code=None))

    def test_batch_boundaries_99_100_101(self):
        module=self.api()
        for count in (99,100,101):
            raw=copy.deepcopy(next(c['input'] for c in FIXTURE['cases'] if c['case_id']=='hundred_steps_hundred_cleanups'))
            if count==101:
                raw['snapshot']['steps'].append(dict(step_id='last',state='pending',version=0))
                self.reject(module,prepare(raw),'INVALID_BATCH_SNAPSHOT',valid=False)
            else:
                raw['snapshot']['steps']=raw['snapshot']['steps'][:count]
                for key in ('new_events','events','evidences'):raw[key]=raw[key][:count]
                result=self.call(module,prepare(raw));self.assertTrue(result.accepted);self.assertEqual(len(result.changes),count);self.assertEqual(result.last_planned_sequence,count+1)
        for field in ('new_events','events','evidences'):
            values=base();values[field]=values[field]*101
            self.reject(module,values,scope_error(field))

    def test_full_stage_conflict_precedes_gap_even_if_gap_is_first(self):
        module=self.api();values=prepare(FIXTURE['cases'][0]['input'])
        a,b,c=values['new_events'];values['new_events']=(dataclasses.replace(a,sequence=99),b,dataclasses.replace(c,event_id=b.event_id))
        self.reject(module,values,'IDEMPOTENCY_CONFLICT')

    def test_empty_batch_still_validates_every_shape_and_context(self):
        module=self.api()
        for scope in ('snapshot','steps','new_events','events','evidences','cancel_requested'):
            values=base();values.update(new_events=(),events=[],evidences=[])
            if scope=='steps':values['snapshot']['steps']=[]
            elif scope=='snapshot':values['snapshot']['attempt_started']=False
            else:values[scope]=None
            self.reject(module,values,'INVALID_CANCEL_CONTEXT' if scope=='cancel_requested' else scope_error(scope),valid=scope not in ('snapshot','steps'))

    def test_fixture_dictionary_insertion_order_is_irrelevant(self):
        module=self.api()
        def reverse(value):
            if type(value) is dict:return {k:reverse(v) for k,v in reversed(tuple(value.items()))}
            if type(value) is list:return [reverse(v) for v in value]
            return value
        for case in FIXTURE['cases']:
            with self.subTest(case=case['case_id']):self.assert_decision(module,self.call(module,prepare(reverse(case['input']))),case['expected'])

    def test_frozen_slots_deep_immutable_results_and_input_detachment(self):
        module=self.api()
        for case_id in ('cross_step_continuous_versions','unknown_at_middle_then_missing_cleanup_guard_rolls_back','rejection_preserves_existing_quarantine'):
            case=next(c for c in FIXTURE['cases'] if c['case_id']==case_id);values=prepare(case['input']);before=copy.deepcopy(values)
            result=self.call(module,values);self.assert_decision(module,result,case['expected']);self.assertEqual(values,before)
            frozen=dataclasses.asdict(result)
            for obj in (result,*result.changes):
                self.assertFalse(hasattr(obj,'__dict__'));self.assertTrue(type(obj).__dataclass_params__.frozen)
                for field in dataclasses.fields(obj):
                    with self.assertRaises((AttributeError,TypeError)):setattr(obj,field.name,'SYN-PRIVATE')
                with self.assertRaises((AttributeError,TypeError)):obj.extra='SYN-PRIVATE'
            values['snapshot']['steps'][0].update(state='SYN-PRIVATE',version=999);values['events'].clear();values['evidences'].clear();values['snapshot'].clear()
            self.assertEqual(dataclasses.asdict(result),frozen)

    def test_dynamic_mappings_and_containers_are_never_read(self):
        module=self.api();calls=[]
        class DynamicMapping(Mapping):
            def __iter__(self):calls.append('iter');raise AssertionError('callback')
            def __len__(self):calls.append('len');raise AssertionError('callback')
            def __getitem__(self,key):calls.append('getitem');raise AssertionError('callback')
        class DynamicDict(dict):
            def get(self,*args):calls.append('get');raise AssertionError('callback')
            def keys(self):calls.append('keys');raise AssertionError('callback')
            def items(self):calls.append('items');raise AssertionError('callback')
            def __getitem__(self,key):calls.append('getitem');raise AssertionError('callback')
            def __iter__(self):calls.append('iter');raise AssertionError('callback')
            def __len__(self):calls.append('len');raise AssertionError('callback')
        class DynamicList(list):
            def __iter__(self):calls.append('iter');raise AssertionError('callback')
            def __len__(self):calls.append('len');raise AssertionError('callback')
            def __getitem__(self,key):calls.append('getitem');raise AssertionError('callback')
        for scope in ('snapshot','step','event','evidence','facts'):
            for bad in (DynamicMapping(),DynamicDict()):
                values=base();put_scope(values,scope,bad);calls.clear()
                self.reject(module,values,scope_error(scope),valid=scope not in ('snapshot','step'));self.assertEqual(calls,[])
        for scope in ('steps','new_events','events','evidences'):
            values=base()
            if scope=='steps':values['snapshot'][scope]=DynamicList()
            else:values[scope]=DynamicList()
            calls.clear();self.reject(module,values,scope_error(scope),valid=scope!='steps');self.assertEqual(calls,[])

    def test_generators_and_iterators_are_not_consumed(self):
        module=self.api()
        for scope in ('snapshot','steps','new_events','events','evidences','step','event','evidence','facts'):
            seen=[]
            def generate():seen.append(True);yield 'sentinel'
            generator=generate();iterator=iter(['sentinel'])
            try:
                for bad in (generator,iterator):
                    values=base()
                    if scope=='steps':values['snapshot']['steps']=bad
                    else:put_scope(values,scope,bad)
                    self.reject(module,values,scope_error(scope),valid=scope not in ('snapshot','steps','step'))
                self.assertEqual(seen,[]);self.assertEqual(next(iterator),'sentinel')
            finally:generator.close()

    def test_dynamic_collision_keys_never_receive_callbacks(self):
        module=self.api();calls=[]
        class CollisionKey:
            def __init__(self,target):self.target=target
            def __hash__(self):calls.append('hash');return hash(self.target)
            def __eq__(self,other):calls.append('eq');return False
            def __bool__(self):calls.append('bool');raise AssertionError('callback')
            def __repr__(self):calls.append('repr');raise AssertionError('callback')
        for scope in ('snapshot','step','event','evidence','facts'):
            for target in tuple(scope_row(base(),scope)):
                for replace in (False,True):
                    values=base();row=scope_row(values,scope)
                    if replace:del row[target]
                    row[CollisionKey(target)]=True;calls.clear()
                    self.reject(module,values,scope_error(scope),valid=scope not in ('snapshot','step'));self.assertEqual(calls,[])

    def test_dynamic_values_are_never_compared_coerced_or_formatted(self):
        module=self.api();calls=[]
        class DynamicValue:
            def __eq__(self,other):calls.append('eq');raise AssertionError('callback')
            def __hash__(self):calls.append('hash');raise AssertionError('callback')
            def __bool__(self):calls.append('bool');raise AssertionError('callback')
            def __str__(self):calls.append('str');raise AssertionError('callback')
            def __repr__(self):calls.append('repr');raise AssertionError('callback')
            def __int__(self):calls.append('int');raise AssertionError('callback')
        for scope in ('snapshot','step','event','evidence','facts'):
            for field in tuple(scope_row(base(),scope)):
                values=base();scope_row(values,scope)[field]=DynamicValue();calls.clear()
                self.reject(module,values,scope_error(scope),valid=scope not in ('snapshot','step'));self.assertEqual(calls,[])
        for field in ('event_id','sequence','payload_sha256'):
            values=base();summary_set(values,field,DynamicValue());calls.clear()
            self.reject(module,values,'INVALID_NEW_EVENTS');self.assertEqual(calls,[])
        values=base();values['cancel_requested']=DynamicValue();calls.clear()
        self.reject(module,values,'INVALID_CANCEL_CONTEXT');self.assertEqual(calls,[])

def _fixture_test(case):
    def test(self):self.check_case(case)
    test.__doc__=case['case_id']+' — '+case['contract_rule']
    return test

for _case in FIXTURE['cases']:
    setattr(StepBatchProjectionTests,'test_fixture_'+_case['case_id'],_fixture_test(_case))

if __name__=='__main__':unittest.main()
