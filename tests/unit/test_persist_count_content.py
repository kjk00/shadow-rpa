"""REQ-DATA-002 / T-DATA-002-01: independent ADR33 given-content oracle."""
from __future__ import annotations
import copy
import dataclasses
import importlib
import importlib.util
from types import MappingProxyType
import unittest

MODULE = 'shadow_rpa.execution.persist_count'
SOURCE = 'steps.collect.rows'
PERSISTED = 'steps.save.accepted_count'
FIELDS = ('passed', 'source_count', 'accepted_count', 'error_code')
BUDGETS = dict(row_budget=2000, node_budget=10000, text_budget=10000,
               depth_budget=2000, integer_bit_budget=100, member_budget=4000)
def uid(n): return f'{n:08x}-0000-0000-0000-000000000000'
M1,M2,M3,R1,R2,ORIGIN,REG = map(uid, range(1,8))
class IntChild(int): pass
class StrChild(str): pass
class DictChild(dict): pass
class ListChild(list): pass
class Trap:
    def __init__(self): self.armed,self.calls = False,[]
    def hit(self,name):
        if self.armed:
            self.calls.append(name)
            raise AssertionError('input hook executed: '+name)
        return 7654321
    def __hash__(self): return self.hit('hash')
    def __eq__(self,other): return self.hit('eq')
    def __len__(self): return self.hit('len')
    def __iter__(self): return self.hit('iter')
    def __bool__(self): return self.hit('bool')
    def __int__(self): return self.hit('int')
    def __repr__(self): self.hit('repr'); return 'SYN-PRIVATE'
    def __str__(self): self.hit('str'); return 'SYN-PRIVATE'
class TrapMeta(type):
    def __eq__(self,other): raise AssertionError('metaclass eq executed')
    def __hash__(self): raise AssertionError('metaclass hash executed')
class MetaTrap(metaclass=TrapMeta): pass

def receipt(members,rid=R1):
    return dict(receipt_id=rid,step_id='save',origin_id=ORIGIN,registration_id=REG,
        registration_revision=1,trust_epoch=1,member_ids=list(members),accepted_count=len(members),
        inserted_count=len(members),updated_count=0,unchanged_count=0)
def case(members=None,values=None):
    members = [M1,M2] if members is None else members
    values = [{} for _ in members] if values is None else values
    return [dict(source_ref=SOURCE,member_ids=list(members),
        rows=[dict(occurrence_id=m,value=v) for m,v in zip(members,values)]),
        dict(step_id='save',source_ref=SOURCE,origin_id=ORIGIN,registration_id=REG,
             registration_revision=1,trust_epoch=1,member_ids=list(members)),
        [receipt(members)] if members else [],
        dict(step_id='save',receipt_ids=[R1] if members else [],accepted_count=len(members))]

class PersistCountContentTests(unittest.TestCase):
    def api(self):
        try: spec=importlib.util.find_spec(MODULE)
        except ModuleNotFoundError: spec=None
        self.assertIsNotNone(spec,'REQ-DATA-002 missing ADR33 persist_count content API')
        m=importlib.import_module(MODULE)
        self.assertTrue(callable(getattr(m,'assess_persist_count',None)))
        self.assertIsInstance(getattr(m,'PersistCountDecision',None),type)
        return m
    def call(self,m,args,**kwargs):
        limits=dict(BUDGETS,expected_source=SOURCE,expected_persisted=PERSISTED)
        limits.update(kwargs)
        return m.assess_persist_count(*args,**limits)
    def decision(self,m,result,count=None,code=None):
        self.assertIs(type(result),m.PersistCountDecision)
        self.assertEqual(tuple(f.name for f in dataclasses.fields(result)),FIELDS)
        self.assertIs(type(result.passed),bool)
        self.assertEqual((result.passed,result.source_count,result.accepted_count,result.error_code),
                         (code is None,count,count,code))
        if count is not None:
            self.assertIs(type(result.source_count),int)
            self.assertIs(type(result.accepted_count),int)
        self.assertFalse(hasattr(result,'__dict__'))
        for private in ('SYN-PRIVATE',SOURCE,PERSISTED,M1,R1): self.assertNotIn(private,repr(result))
    def reject(self,m,args,code,**kwargs): self.decision(m,self.call(m,args,**kwargs),code=code)

    def test_api_frozen_redacted_result(self):
        m=self.api(); result=self.call(m,case()); self.decision(m,result,2)
        for field in FIELDS:
            with self.assertRaises((dataclasses.FrozenInstanceError,AttributeError)): setattr(result,field,None)
    def test_empty_object_and_identical_distinct_occurrences(self):
        m=self.api(); self.decision(m,self.call(m,case([M1])),1)
        self.decision(m,self.call(m,case(values=[{'same':True},{'same':True}])),2)
    def test_zero_source_with_other_budgets_zero_still_checks_revision_bits(self):
        m=self.api()
        self.decision(m,self.call(m,case([]),row_budget=0,node_budget=0,text_budget=0,
            depth_budget=0,member_budget=0,integer_bit_budget=1),0)
        self.reject(m,case([]),'COUNT_INTEGER_BUDGET_EXCEEDED',integer_bit_budget=0)
    def test_empty_source_does_not_skip_bindings_or_original_output(self):
        m=self.api(); args=case([]); args[1]['source_ref']='steps.other.rows'
        self.reject(m,args,'PERSIST_SOURCE_REFERENCE_MISMATCH')
        args=case([]); args[3]['accepted_count']=1; self.reject(m,args,'OUTPUT_MISMATCH')
        args=case([]); args[0]['source_ref']='steps.other.rows'; self.reject(m,args,'SOURCE_REFERENCE_MISMATCH')
    def test_missing_rows_and_self_reported_count_cannot_replace_values(self):
        m=self.api()
        for source in ({'count':2},{'source_ref':SOURCE,'member_ids':[M1,M2]},
            {'source_ref':SOURCE,'member_ids':[],'rows':[],'passed':True}):
            args=case(); args[0]=source; self.reject(m,args,'INVALID_NON_EMPTY_INPUT')
    def test_multiple_receipts_all_unchanged_and_reordering_valid(self):
        m=self.api(); args=case(); args[0]['member_ids'].reverse(); args[1]['member_ids'].reverse()
        args[2]=[receipt([M2],R2),receipt([M1],R1)]
        for row in args[2]: row['inserted_count'],row['unchanged_count']=0,1
        args[3]['receipt_ids']=[R1,R2]; self.decision(m,self.call(m,args),2)
    def test_all_budget_and_fixed_reference_arguments_required(self):
        m=self.api()
        for key in (*BUDGETS,'expected_source','expected_persisted'):
            kwargs=dict(BUDGETS,expected_source=SOURCE,expected_persisted=PERSISTED); del kwargs[key]
            with self.subTest(key=key),self.assertRaises(TypeError): m.assess_persist_count(*case(),**kwargs)
    def test_budget_strict_native_integers_first_phase(self):
        m=self.api()
        for key in BUDGETS:
            for index,value in enumerate((True,False,-1,1.0,'1',None,IntChild(1),MetaTrap())):
                with self.subTest(key=key,variant=index):
                    self.reject(m,[None]*4,'INVALID_PERSIST_COUNT_INPUT',**{key:value})
    def test_fixed_reference_full_syntax_length_and_native_types(self):
        m=self.api()
        for key,valid in (('expected_source',SOURCE),('expected_persisted',PERSISTED)):
            suffix='.rows' if key=='expected_source' else '.accepted_count'
            for index,value in enumerate((None,StrChild(valid),valid+'\n',valid+' ',
                    valid.replace('.','x',1),'steps.'+'x'*129+suffix)):
                with self.subTest(key=key,variant=index): self.reject(m,case(),'INVALID_PERSIST_COUNT_INPUT',**{key:value})
        self.reject(m,case(),'INVALID_PERSIST_COUNT_INPUT',expected_persisted='steps.save.rows')
    def test_maximum_length_fixed_source_and_persist_valid(self):
        m=self.api(); args=case(); source='steps.'+'s'*128+'.rows'; step='p'*128
        args[0]['source_ref']=args[1]['source_ref']=source
        args[1]['step_id']=args[3]['step_id']=args[2][0]['step_id']=step
        self.decision(m,self.call(m,args,expected_source=source,expected_persisted='steps.'+step+'.accepted_count'),2)
    def test_source_errors_precede_count_adapter_and_member_errors(self):
        m=self.api(); args=case(values=[{}, {'tail':object()}]); args[1:]=[None]*3
        self.reject(m,args,'INVALID_NON_EMPTY_CONTENT',member_budget=0)
        args=case(); args[0]['member_ids']=[M1,M1]; args[1]=None
        self.reject(m,args,'DUPLICATE_OCCURRENCE')
    def test_all_source_metadata_payload_tail_and_occurrences_checked(self):
        m=self.api(); args=case(values=[{}, {'SYN-PRIVATE':object()}]); self.reject(m,args,'INVALID_NON_EMPTY_CONTENT')
        args=case(); args[0]['rows'][1]['value']=[]; self.reject(m,args,'INVALID_NON_EMPTY_INPUT')
        args=case(); args[0]['rows'][1]['occurrence_id']=M3; self.reject(m,args,'OCCURRENCE_MISMATCH')
    def test_row_budget_precedes_element_scan(self):
        m=self.api(); args=case(); args[0]['rows'][1]=None
        self.reject(m,args,'ROW_BUDGET_EXCEEDED',row_budget=1)
        self.decision(m,self.call(m,case(),row_budget=2),2)
    def test_payload_node_text_depth_integer_exact_boundaries(self):
        m=self.api(); args=case([M1],[{'k':[None,3]}]) # root,key,list,null,int = 5
        self.decision(m,self.call(m,args,node_budget=5,text_budget=1,depth_budget=2,integer_bit_budget=2),1)
        for key,value,code in (('node_budget',4,'CONTENT_NODE_BUDGET_EXCEEDED'),
            ('text_budget',0,'CONTENT_TEXT_BUDGET_EXCEEDED'),('depth_budget',1,'CONTENT_DEPTH_EXCEEDED'),
            ('integer_bit_budget',1,'CONTENT_INTEGER_BUDGET_EXCEEDED')): self.reject(m,args,code,**{key:value})
    def test_payload_aliases_cycles_and_deep_iterative_scan(self):
        m=self.api(); shared={'k':None}; args=case(values=[shared,shared])
        self.decision(m,self.call(m,args,node_budget=6,text_budget=2),2)
        self.reject(m,args,'CONTENT_NODE_BUDGET_EXCEEDED',node_budget=5)
        loop={}; loop['x']=loop; self.reject(m,case([M1],[loop]),'INVALID_NON_EMPTY_CONTENT')
        deep=None
        for _ in range(1500): deep=[deep]
        self.decision(m,self.call(m,case([M1],[{'x':deep}])),1)
    def test_fixed_width_envelopes_precede_member_scan(self):
        m=self.api()
        for position,value in ((1,None),(1,{}),(1,DictChild()),(2,()),(2,ListChild()),(3,{}),(3,DictChild())):
            args=case(); args[position]=value; self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT',member_budget=0)
        args=case(); args[2][0]['extra']=1; self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT',member_budget=0)
        args=case(); args[1]['extra']=1; self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT',member_budget=0)
    def test_member_budget_counts_persist_and_receipts_but_not_source(self):
        m=self.api(); self.decision(m,self.call(m,case(),member_budget=4),2)
        self.reject(m,case(),'MEMBER_BUDGET_EXCEEDED',member_budget=3)
        args=case(); args[1]['member_ids'][0]=None; args[2][0]['accepted_count']=2**200
        self.reject(m,args,'MEMBER_BUDGET_EXCEEDED',member_budget=3)
    def test_prescan_skips_missing_or_nonlist_members_until_metadata(self):
        m=self.api(); args=case(); args[1]['member_ids']=None
        self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT',member_budget=2)
        args=case(); del args[1]['member_ids']; args[1]['unknown']=[]
        self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT',member_budget=2)
    def test_exact_keys_reject_trust_labels_and_precomputed_decisions(self):
        m=self.api()
        for position,replacement in ((1,'trusted'),(2,'passed'),(3,'admitted')):
            args=case(); target=args[2][0] if position==2 else args[position]
            key='trust_epoch' if position in (1,2) else 'accepted_count'; target[replacement]=target.pop(key)
            self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT')
        args=case(); args[2]={'eligible':True}; self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT')
    def test_metadata_native_types_formats_and_subclasses(self):
        m=self.api()
        variants=((1,'step_id',StrChild('save')),(1,'source_ref',SOURCE+'\n'),(1,'origin_id',ORIGIN+'\n'),
            (1,'registration_id','ABCDEFAB'+REG[8:]),(1,'registration_revision',True),(1,'trust_epoch',0),
            (1,'member_ids',(M1,M2)),(2,'accepted_count',IntChild(2)),(2,'inserted_count',-1),
            (2,'updated_count',1.0),(2,'unchanged_count',False),(2,'receipt_id',StrChild(R1)),
            (3,'step_id','save\n'),(3,'receipt_ids',ListChild([R1])),(3,'accepted_count',False))
        for index,(position,key,value) in enumerate(variants):
            args=case(); target=args[2][0] if position==2 else args[position]; target[key]=value
            with self.subTest(variant=index): self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT')
    def test_member_and_receipt_uuid_strings_are_native_complete(self):
        m=self.api()
        for value in (None,M1+'\n',StrChild(M1),'ABCDEFAB'+M1[8:]):
            for position in (1,2,3):
                args=case(); target=args[2][0] if position==2 else args[position]
                target['receipt_ids' if position==3 else 'member_ids'][0]=value
                self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT')
    def test_all_raw_integer_fields_bounded_before_relations(self):
        m=self.api()
        for position,fields in ((1,('registration_revision','trust_epoch')),
            (2,('registration_revision','trust_epoch','accepted_count','inserted_count','updated_count','unchanged_count')),
            (3,('accepted_count',))):
            for key in fields:
                args=case(); target=args[2][0] if position==2 else args[position]; target[key]=2**100
                with self.subTest(position=position,key=key): self.reject(m,args,'COUNT_INTEGER_BUDGET_EXCEEDED')
        args=case(); args[1]['registration_revision']=args[2][0]['registration_revision']=2**99
        self.decision(m,self.call(m,args),2)
    def test_raw_bit_budget_does_not_reject_derived_decomposition_sum(self):
        m=self.api(); args=case([M1]); args[2][0].update(inserted_count=1,updated_count=1,unchanged_count=1)
        self.reject(m,args,'RECEIPT_COUNT_MISMATCH',integer_bit_budget=1)
        args=case(); args[2]=[receipt([M1],R1),receipt([M2],R2)]; args[3]['receipt_ids']=[R1,R2]
        self.decision(m,self.call(m,args,integer_bit_budget=2),2)
    def test_field_order_width_before_later_shapes_and_shape_before_later_width(self):
        m=self.api(); args=case(); args[1]['registration_revision']=2**101; args[2][0]['receipt_id']=None
        self.reject(m,args,'COUNT_INTEGER_BUDGET_EXCEEDED')
        args=case(); args[1]['step_id']=None; args[1]['registration_revision']=2**101
        self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT')
    def test_duplicate_receipt_and_output_ids_not_normalized(self):
        m=self.api(); args=case(); args[2]=[receipt([M1]),receipt([M2])]
        self.reject(m,args,'DUPLICATE_IDENTITY')
        args=case(); args[3]['receipt_ids']=[R1,R1]; self.reject(m,args,'DUPLICATE_IDENTITY')
    def test_each_receipt_bound_to_origin_registration_revision_epoch_step(self):
        m=self.api()
        for key,value in (('step_id','other'),('origin_id',uid(8)),('registration_id',uid(9)),
                          ('registration_revision',2),('trust_epoch',2)):
            args=case(); args[2][0][key]=value; self.reject(m,args,'ORIGIN_BINDING_MISMATCH')
    def test_original_receipt_cardinality_and_decomposition(self):
        m=self.api()
        for accepted,inserted,updated,unchanged in ((0,0,0,0),(1,1,0,0),(2,0,0,0),(2,2,1,0)):
            args=case(); args[2][0].update(accepted_count=accepted,inserted_count=inserted,
                updated_count=updated,unchanged_count=unchanged); self.reject(m,args,'RECEIPT_COUNT_MISMATCH')
        args=case([]); args[2]=[receipt([])]; args[3]['receipt_ids']=[R1]
        self.reject(m,args,'RECEIPT_COUNT_MISMATCH')
    def test_nonzero_without_receipts_is_not_zero(self):
        m=self.api(); args=case(); args[2]=[]; args[3].update(receipt_ids=[],accepted_count=0)
        self.reject(m,args,'COVERAGE_MISMATCH')
    def test_equal_count_wrong_members_duplicates_cross_receipt_overlap(self):
        m=self.api()
        for members in ([M1,M3],[M1,M1]):
            args=case(); args[2][0]['member_ids']=members; self.reject(m,args,'COVERAGE_MISMATCH')
        args=case(); args[2]=[receipt([M1],R1),receipt([M1],R2)]; args[3]['receipt_ids']=[R1,R2]
        self.reject(m,args,'COVERAGE_MISMATCH')
        args=case(); args[1]['member_ids']=[M1,M1]; self.reject(m,args,'COVERAGE_MISMATCH')
    def test_original_output_step_ids_and_counts_never_rebuilt(self):
        m=self.api()
        for key,value in (('step_id','other'),('receipt_ids',[]),('receipt_ids',[R2]),
            ('receipt_ids',[R1,R2]),('accepted_count',1),('accepted_count',3)):
            args=case(); args[3][key]=value; self.reject(m,args,'OUTPUT_MISMATCH')
    def test_another_same_source_p_cannot_replace_fixed_p(self):
        m=self.api(); args=case(); args[1]['step_id']=args[2][0]['step_id']=args[3]['step_id']='other'
        self.reject(m,args,'PERSIST_REFERENCE_MISMATCH')
        self.decision(m,self.call(m,args,expected_persisted='steps.other.accepted_count'),2)
    def test_persist_same_source_after_coverage(self):
        m=self.api(); args=case(); args[1]['source_ref']='steps.other.rows'
        self.reject(m,args,'PERSIST_SOURCE_REFERENCE_MISMATCH')
        args[3]['accepted_count']=1; self.reject(m,args,'OUTPUT_MISMATCH')
    def test_self_consistent_different_equal_count_source_members_reject(self):
        m=self.api(); args=case(); args[1]['member_ids']=args[2][0]['member_ids']=[M1,M3]
        self.reject(m,args,'SOURCE_MEMBERSHIP_MISMATCH')
        args=case([]); args[1]['member_ids']=[M1]; args[2]=[receipt([M1])]
        args[3].update(receipt_ids=[R1],accepted_count=1); self.reject(m,args,'SOURCE_MEMBERSHIP_MISMATCH')
    def test_coverage_precedes_fixed_p_and_source_binding(self):
        m=self.api(); args=case(); args[2][0]['inserted_count']=0; args[1]['source_ref']='steps.other.rows'
        self.reject(m,args,'RECEIPT_COUNT_MISMATCH',expected_persisted='steps.other.accepted_count')
        args=case(); args[3]['accepted_count']=1
        self.reject(m,args,'OUTPUT_MISMATCH',expected_persisted='steps.other.accepted_count')
    def test_receipt_and_output_ids_1000_and_1001_limits(self):
        m=self.api(); members=[uid(100+i) for i in range(1000)]; args=case(members)
        args[2]=[receipt([member],uid(2000+i)) for i,member in enumerate(members)]
        args[3]['receipt_ids']=[r['receipt_id'] for r in reversed(args[2])]
        self.decision(m,self.call(m,args),1000)
        args[2].append(receipt([M3],uid(4000))); self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT')
        args=case(); args[3]['receipt_ids']=[R1]*1001; self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT')
    def test_hostile_keys_values_and_metaclasses_no_hooks(self):
        m=self.api()
        for position in ('persist_key','receipt_key','output_key','member','count','source_payload','budget'):
            trap=Trap(); args=case(); kwargs={}; code='INVALID_PERSIST_COUNT_INPUT'
            if position.endswith('_key'):
                target=args[1] if position=='persist_key' else args[2][0] if position=='receipt_key' else args[3]
                target[trap]=target.pop(next(iter(target)))
            elif position=='member': args[1]['member_ids'][0]=trap
            elif position=='count': args[2][0]['accepted_count']=trap
            elif position=='source_payload': args[0]['rows'][0]['value']={'x':trap}; code='INVALID_NON_EMPTY_CONTENT'
            else: kwargs['member_budget']=trap
            trap.armed=True
            with self.subTest(position=position): self.reject(m,args,code,**kwargs)
            self.assertEqual(trap.calls,[])
        args=case(); args[2][0]['accepted_count']=MetaTrap(); self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT')
    def test_non_native_adapters_generators_mappings_rejected(self):
        m=self.api()
        for position,value in ((1,MappingProxyType(case()[1])),(1,DictChild(case()[1])),
            (2,iter(case()[2])),(2,tuple(case()[2])),(3,MappingProxyType(case()[3]))):
            args=case(); args[position]=value; self.reject(m,args,'INVALID_PERSIST_COUNT_INPUT')
    def test_input_unchanged_and_post_call_mutation_cannot_change_result(self):
        m=self.api(); args=case(values=[{'secret':'SYN-PRIVATE'},{}]); before=copy.deepcopy(args)
        result=self.call(m,args); self.decision(m,result,2); self.assertEqual(args,before)
        args[0]['rows'].clear(); args[1]['member_ids'].clear(); args[2].clear(); args[3].clear()
        self.decision(m,result,2)
        args=case(); args[3]['accepted_count']=1; before=copy.deepcopy(args)
        self.reject(m,args,'OUTPUT_MISMATCH'); self.assertEqual(args,before)

if __name__=='__main__': unittest.main()
