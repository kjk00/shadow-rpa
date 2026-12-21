"""REQ-DATA-002 independent given-native-snapshot oracle for frozen ADR36."""
from __future__ import annotations
import copy
import dataclasses
from decimal import Decimal
import importlib
import importlib.util
from types import MappingProxyType
import unittest

MODULE='shadow_rpa.execution.native_correspondence'
SOURCE='steps.normalize.rows'
LF=chr(10)
BUDGETS=dict(row_budget=10,node_budget=20000,text_budget=20000,depth_budget=2000,integer_bit_budget=100)
def uid(n): return f'{n:08x}-0000-0000-0000-000000000000'
def snapshot(values=None):
    values=[{'secret':'SYN-PRIVATE'}] if values is None else values
    return dict(source_ref=SOURCE,member_ids=[uid(i+1) for i in range(len(values))],rows=[dict(occurrence_id=uid(i+1),value=v) for i,v in enumerate(values)])
class IntChild(int): pass
class StrChild(str): pass
class DictChild(dict): pass
class ListChild(list): pass
class Trap:
    def __init__(self): self.armed,self.calls=False,[]
    def hit(self,name):
        if self.armed: self.calls.append(name); raise AssertionError('input hook '+name)
        return 987654
    def __hash__(self): return self.hit('hash')
    def __eq__(self,other): return self.hit('eq')
    def __len__(self): return self.hit('len')
    def __iter__(self): return self.hit('iter')
    def __bool__(self): return self.hit('bool')
    def __repr__(self): self.hit('repr'); return 'SYN-PRIVATE'
    def __str__(self): self.hit('str'); return 'SYN-PRIVATE'
    def __int__(self): return self.hit('int')
class TrapMeta(type):
    def __hash__(self): raise AssertionError('metaclass hash')
    def __eq__(self,other): raise AssertionError('metaclass eq')
class MetaTrap(metaclass=TrapMeta): pass

class NativeCorrespondenceTests(unittest.TestCase):
    def api(self):
        try: spec=importlib.util.find_spec(MODULE)
        except ModuleNotFoundError: spec=None
        self.assertIsNotNone(spec,'REQ-DATA-002 missing ADR36 native correspondence API')
        m=importlib.import_module(MODULE)
        self.assertTrue(callable(getattr(m,'assess_native_correspondence',None)))
        self.assertIsInstance(getattr(m,'NativeCorrespondenceDecision',None),type)
        return m
    def call(self,m,original,adapted,**kwargs):
        config=dict(BUDGETS,expected_source=SOURCE);config.update(kwargs)
        return m.assess_native_correspondence(original,adapted,**config)
    def result(self,m,result,count=None,code=None):
        self.assertIs(type(result),m.NativeCorrespondenceDecision)
        self.assertEqual(tuple(f.name for f in dataclasses.fields(result)),('passed','row_count','error_code'))
        self.assertEqual((result.passed,result.row_count,result.error_code),(code is None,count,code))
        self.assertIs(type(result.passed),bool)
        if count is not None: self.assertIs(type(result.row_count),int)
        self.assertFalse(hasattr(result,'__dict__'))
        for value in ('SYN-PRIVATE',SOURCE,uid(1),'secret'): self.assertNotIn(value,repr(result))
    def reject(self,m,original,adapted,code,**kwargs):
        self.result(m,self.call(m,original,adapted,**kwargs),code=code)
    def test_api_frozen_slots_redacted(self):
        m=self.api();result=self.call(m,snapshot(),snapshot());self.result(m,result,1)
        for key in ('passed','row_count','error_code'):
            with self.assertRaises((dataclasses.FrozenInstanceError,AttributeError)):setattr(result,key,None)
    def test_required_arguments_no_defaults(self):
        m=self.api();config=dict(BUDGETS,expected_source=SOURCE)
        for key in config:
            kwargs=dict(config);del kwargs[key]
            with self.subTest(key=key),self.assertRaises(TypeError):m.assess_native_correspondence(snapshot(),snapshot(),**kwargs)
        with self.assertRaises(TypeError):m.assess_native_correspondence(snapshot(),**config)
    def test_parameters_native_before_both_snapshots(self):
        m=self.api()
        for key in BUDGETS:
            for i,value in enumerate((True,False,-1,1.0,'1',None,IntChild(1),MetaTrap())):
                with self.subTest(key=key,variant=i):self.reject(m,None,None,'INVALID_CORRESPONDENCE_INPUT',**{key:value})
        for i,value in enumerate((None,StrChild(SOURCE),'',SOURCE+LF,SOURCE+' ','steps.'+'s'*129+'.rows','steps.save.accepted_count',MetaTrap())):
            with self.subTest(variant=i):self.reject(m,None,None,'INVALID_CORRESPONDENCE_INPUT',expected_source=value)
    def test_expected_source_maximum_and_no_coercion(self):
        m=self.api();ref='steps.'+'s'*128+'.rows';left=snapshot();right=snapshot();left['source_ref']=right['source_ref']=ref
        self.result(m,self.call(m,left,right,expected_source=ref),1)
    def test_complete_original_before_any_adapted_error(self):
        m=self.api();left=snapshot([{}, {'tail':object()}]);self.reject(m,left,None,'ORIGINAL_INVALID_NON_EMPTY_CONTENT')
        left=snapshot();left['source_ref']='steps.other.rows';self.reject(m,left,None,'ORIGINAL_SOURCE_REFERENCE_MISMATCH')
        self.reject(m,None,snapshot(),'ORIGINAL_INVALID_NON_EMPTY_INPUT')
    def test_complete_adapted_before_member_or_payload_difference(self):
        m=self.api();left=snapshot([{'x':1},{}]);right=snapshot([{'x':2},{'tail':object()}]);right['member_ids'].reverse()
        self.reject(m,left,right,'ADAPTED_INVALID_NON_EMPTY_CONTENT')
        self.reject(m,snapshot(),None,'ADAPTED_INVALID_NON_EMPTY_INPUT')
    def test_side_specific_metadata_and_source_codes(self):
        m=self.api()
        for side,prefix in ((0,'ORIGINAL_'),(1,'ADAPTED_')):
            for variant in ('source','member_uuid','row_envelope','row_value','extra_envelope'):
                left,right=snapshot(),snapshot();bad=(left,right)[side]
                if variant=='source':bad['source_ref']='steps.other.rows';code='SOURCE_REFERENCE_MISMATCH'
                elif variant=='member_uuid':bad['member_ids'][0]+=LF;code='INVALID_NON_EMPTY_INPUT'
                elif variant=='row_envelope':bad['rows'][0]['unknown']=0;code='INVALID_NON_EMPTY_INPUT'
                elif variant=='row_value':bad['rows'][0]['value']=[];code='INVALID_NON_EMPTY_INPUT'
                else:bad['extra']=0;code='INVALID_NON_EMPTY_INPUT'
                with self.subTest(side=side,variant=variant):self.reject(m,left,right,prefix+code)
    def test_duplicate_and_bijection_prefixed(self):
        m=self.api()
        for side,prefix in ((0,'ORIGINAL_'),(1,'ADAPTED_')):
            for variant in ('members','rows','bijection'):
                left,right=snapshot([{},{}]),snapshot([{},{}]);bad=(left,right)[side]
                if variant=='members':bad['member_ids'][1]=uid(1);code='DUPLICATE_OCCURRENCE'
                elif variant=='rows':bad['rows'][1]['occurrence_id']=uid(1);code='DUPLICATE_OCCURRENCE'
                else:bad['member_ids'][1]=uid(3);code='OCCURRENCE_MISMATCH'
                with self.subTest(side=side,variant=variant):self.reject(m,left,right,prefix+code)
    def test_empty_zero_budgets_and_empty_object_row(self):
        m=self.api();self.result(m,self.call(m,snapshot([]),snapshot([]),**dict.fromkeys(BUDGETS,0)),0)
        self.result(m,self.call(m,snapshot([{}]),snapshot([{}]),row_budget=1,node_budget=1,text_budget=0,depth_budget=0,integer_bit_budget=0),1)
        self.reject(m,snapshot([]),snapshot(),'ADAPTED_ROW_BUDGET_EXCEEDED',row_budget=0)
    def test_member_sequence_length_identity_and_order(self):
        m=self.api()
        self.reject(m,snapshot([]),snapshot([{}]),'MEMBER_SEQUENCE_MISMATCH')
        left,right=snapshot([{},{}]),snapshot([{},{}]);right['member_ids'].reverse();self.reject(m,left,right,'MEMBER_SEQUENCE_MISMATCH')
        left,right=snapshot([{}]),snapshot([{}]);right['member_ids'][0]=right['rows'][0]['occurrence_id']=uid(2)
        self.reject(m,left,right,'MEMBER_SEQUENCE_MISMATCH')
    def test_row_occurrence_sequence_before_any_payload(self):
        m=self.api();left=snapshot([{'x':1},{'x':2}]);right=snapshot([{'x':9},{'x':2}]);right['rows'].reverse()
        self.reject(m,left,right,'ROW_OCCURRENCE_SEQUENCE_MISMATCH')
        right['member_ids'].reverse();self.reject(m,left,right,'MEMBER_SEQUENCE_MISMATCH')
    def test_independent_member_and_row_orders_preserved(self):
        m=self.api();left,right=snapshot([{'x':1},{'x':1}]),snapshot([{'x':1},{'x':1}]);left['member_ids'].reverse();right['member_ids'].reverse()
        self.result(m,self.call(m,left,right),2)
    def test_envelope_key_order_ignored_payload_order_preserved(self):
        m=self.api();left=snapshot([{'a':1,'b':2}]);right=dict(reversed(list(snapshot([{'a':1,'b':2}]).items())))
        right['rows'][0]=dict(reversed(list(right['rows'][0].items())));self.result(m,self.call(m,left,right),1)
        right['rows'][0]['value']={'b':2,'a':1};self.reject(m,left,right,'CONTENT_MISMATCH')
    def test_native_scalars_unicode_surrogate_exact(self):
        m=self.api();values=[None,False,True,0,-3,1.0,-2.5,0.0,-0.0,'','汉字','e\u0301','\ud800']
        self.result(m,self.call(m,snapshot([{'v':values}]),snapshot([{'v':list(values)}])),1)
        for left,right in ((True,1),(False,0),(1,1.0),(-0.0,0.0),(1,2),(True,False),(1.0,1.5),('é','e\u0301'),('\ud800','\ud801'),(None,'')):
            self.reject(m,snapshot([{'v':left}]),snapshot([{'v':right}]),'CONTENT_MISMATCH')
    def test_payload_container_type_length_and_sequence(self):
        m=self.api()
        for left,right in (({},[]),([],{}),([1],[1,2]),({'a':1},{'a':1,'b':2}),({'a':1},{'b':1}),([1,2],[2,1]),({'a':[{'x':1}]},{'a':[{'x':2}]})):
            self.reject(m,snapshot([{'v':left}]),snapshot([{'v':right}]),'CONTENT_MISMATCH')
    def test_tail_rows_unknown_payload_and_metadata_checked(self):
        m=self.api();left=snapshot([{}, {'provenance':{'page':None},'unknown':{'x':1}}]);right=copy.deepcopy(left)
        right['rows'][1]['value']['unknown']['x']=2;self.reject(m,left,right,'CONTENT_MISMATCH')
        right=copy.deepcopy(left);del right['rows'][1]['value']['unknown'];self.reject(m,left,right,'CONTENT_MISMATCH')
        right=copy.deepcopy(left);right['rows'][1]['value']={'unknown':{'x':1},'provenance':{'page':None}};self.reject(m,left,right,'CONTENT_MISMATCH')
    def test_alias_topology_not_content_identity(self):
        m=self.api();shared={'n':None};left=snapshot([{'a':shared,'b':shared}]);right=snapshot([{'a':{'n':None},'b':{'n':None}}])
        self.result(m,self.call(m,left,right,node_budget=9,text_budget=4,depth_budget=2,integer_bit_budget=0),1)
        self.result(m,self.call(m,left,left,node_budget=9,text_budget=4,depth_budget=2,integer_bit_budget=0),1)
        self.reject(m,left,right,'ORIGINAL_CONTENT_NODE_BUDGET_EXCEEDED',node_budget=8)
    def test_per_side_budget_exact_not_shared(self):
        m=self.api();left=snapshot([{'x':[None,3]}]);right=snapshot([{'x':[None,3]}])
        self.result(m,self.call(m,left,right,row_budget=1,node_budget=5,text_budget=1,depth_budget=2,integer_bit_budget=2),1)
        for key,value,code in (('node_budget',4,'NODE'),('text_budget',0,'TEXT'),('depth_budget',1,'DEPTH'),('integer_bit_budget',1,'INTEGER')):
            self.reject(m,left,right,'ORIGINAL_CONTENT_'+code+('_EXCEEDED' if code=='DEPTH' else '_BUDGET_EXCEEDED'),**{key:value})
    def test_adapted_budget_errors_before_correspondence(self):
        m=self.api();left=snapshot([{}])
        for key,value,right,code in (('node_budget',4,{'x':[None,3]},'CONTENT_NODE_BUDGET_EXCEEDED'),('text_budget',0,{'x':None},'CONTENT_TEXT_BUDGET_EXCEEDED'),('depth_budget',0,{'x':None},'CONTENT_DEPTH_EXCEEDED'),('integer_bit_budget',1,{'x':3},'CONTENT_INTEGER_BUDGET_EXCEEDED')):
            self.reject(m,left,snapshot([right]),'ADAPTED_'+code,**{key:value})
    def test_cross_row_budget_cumulative_and_row_limit(self):
        m=self.api();left=snapshot([{'x':[None,3]},{'x':[None,3]}]);right=snapshot([{'x':[None,3]},{'x':[None,3]}])
        self.result(m,self.call(m,left,right,row_budget=2,node_budget=10,text_budget=2,depth_budget=2,integer_bit_budget=2),2)
        self.reject(m,left,right,'ORIGINAL_CONTENT_NODE_BUDGET_EXCEEDED',node_budget=9)
        self.reject(m,left,right,'ORIGINAL_CONTENT_TEXT_BUDGET_EXCEEDED',text_budget=1)
        self.reject(m,left,right,'ORIGINAL_ROW_BUDGET_EXCEEDED',row_budget=1)
    def test_wide_container_lower_bound_precedes_bad_tail(self):
        m=self.api();left=snapshot([{'wide':[None]*100+[object()]}]);self.reject(m,left,None,'ORIGINAL_CONTENT_NODE_BUDGET_EXCEEDED',node_budget=10)
        trap=Trap();payload={trap:0};trap.armed=True
        self.reject(m,snapshot([payload]),snapshot(),'ORIGINAL_CONTENT_NODE_BUDGET_EXCEEDED',node_budget=1)
        self.assertEqual(trap.calls,[])
    def test_deep_iterative_correspondence_beyond_recursion(self):
        m=self.api();left=right=None
        for _ in range(1500):left=[left];right=[right]
        a,b=snapshot([{'tail':left}]),snapshot([{'tail':right}]);self.result(m,self.call(m,a,b),1)
        self.reject(m,a,b,'ORIGINAL_CONTENT_DEPTH_EXCEEDED',depth_budget=1499)
        tail=right
        for _ in range(1499):tail=tail[0]
        tail[0]=False;self.reject(m,a,b,'CONTENT_MISMATCH')
    def test_cycles_same_identity_never_bypass_validation(self):
        m=self.api();cycle={};cycle['self']=cycle;value=snapshot([cycle])
        self.reject(m,value,value,'ORIGINAL_INVALID_NON_EMPTY_CONTENT')
        self.reject(m,snapshot(),value,'ADAPTED_INVALID_NON_EMPTY_CONTENT')
    def test_nonfinite_and_unsupported_values_both_sides(self):
        m=self.api()
        for side,prefix in ((0,'ORIGINAL_'),(1,'ADAPTED_')):
            for i,value in enumerate((float('nan'),float('inf'),float('-inf'),object(),Decimal('1'),IntChild(1),StrChild('x'),DictChild(),ListChild(),MetaTrap())):
                left,right=snapshot([{}]),snapshot([{}]);(left,right)[side]['rows'][0]['value']['tail']=value
                with self.subTest(side=side,variant=i):self.reject(m,left,right,prefix+'INVALID_NON_EMPTY_CONTENT')
    def test_native_envelopes_no_mapping_or_iterator_adapters(self):
        m=self.api()
        for i,value in enumerate((DictChild(snapshot()),MappingProxyType(snapshot()),iter([snapshot()]))):
            with self.subTest(variant=i):self.reject(m,value,snapshot(),'ORIGINAL_INVALID_NON_EMPTY_INPUT')
        value=snapshot();value['member_ids']=ListChild(value['member_ids']);self.reject(m,snapshot(),value,'ADAPTED_INVALID_NON_EMPTY_INPUT')
    def test_hostile_parameters_keys_values_no_hooks(self):
        m=self.api()
        for position in ('budget','source','snapshot','source_key','member','row_key','payload_key','payload_value'):
            trap=Trap();left,right=snapshot(),snapshot();kwargs={};code='ORIGINAL_INVALID_NON_EMPTY_INPUT'
            if position=='budget':kwargs['node_budget']=trap;code='INVALID_CORRESPONDENCE_INPUT'
            elif position=='source':kwargs['expected_source']=trap;code='INVALID_CORRESPONDENCE_INPUT'
            elif position=='snapshot':left=trap
            elif position=='source_key':left[trap]=left.pop('source_ref')
            elif position=='member':left['member_ids'][0]=trap
            elif position=='row_key':row=left['rows'][0];row[trap]=row.pop('value')
            elif position=='payload_key':row=left['rows'][0]['value'];row[trap]=row.pop('secret');code='ORIGINAL_INVALID_NON_EMPTY_CONTENT'
            else:left['rows'][0]['value']['secret']=trap;code='ORIGINAL_INVALID_NON_EMPTY_CONTENT'
            trap.armed=True
            with self.subTest(position=position):self.reject(m,left,right,code,**kwargs)
            self.assertEqual(trap.calls,[])
    def test_unknown_metaclass_no_equality_or_hash(self):
        m=self.api();self.reject(m,None,None,'INVALID_CORRESPONDENCE_INPUT',expected_source=MetaTrap())
        self.reject(m,MetaTrap(),snapshot(),'ORIGINAL_INVALID_NON_EMPTY_INPUT')
        self.reject(m,snapshot(),snapshot([{'v':MetaTrap()}]),'ADAPTED_INVALID_NON_EMPTY_CONTENT')
    def test_success_failure_input_unchanged_no_live_reference(self):
        m=self.api();left,right=snapshot(),snapshot();before_left,before_right=copy.deepcopy(left),copy.deepcopy(right)
        result=self.call(m,left,right);self.result(m,result,1);self.assertEqual(left,before_left);self.assertEqual(right,before_right)
        left['rows'].clear();right['member_ids'].clear();self.result(m,result,1)
        left,right=snapshot([{'v':1}]),snapshot([{'v':2}]);before_left,before_right=copy.deepcopy(left),copy.deepcopy(right)
        self.reject(m,left,right,'CONTENT_MISMATCH');self.assertEqual(left,before_left);self.assertEqual(right,before_right)

if __name__=='__main__':unittest.main()
