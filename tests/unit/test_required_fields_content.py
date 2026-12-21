"""REQ-DATA-002 independent ADR34 given-content oracle; no production claims."""
from __future__ import annotations
import copy
import dataclasses
import importlib
import importlib.util
from types import MappingProxyType
import unittest

MODULE='shadow_rpa.execution.required_fields'
SOURCE='steps.normalize.rows'
TIME='2026-12-11T00:00:00Z'
LF=chr(10)
ORDER=('external_id','status','total_amount','currency','source_created_at','source_created_at_raw','source_updated_at','source_updated_at_raw','source_timezone')
PRODUCT=('external_id','title','price','currency','source_updated_at','source_updated_at_raw','source_timezone')
BUDGETS=dict(row_budget=10,node_budget=20000,text_budget=20000,depth_budget=2000,integer_bit_budget=100)
def uid(n): return f'{n:08x}-0000-0000-0000-000000000000'
def order(): return dict(external_id='ORDER-SYN',status='unknown-status',total_amount='12.3400',currency='CNY',source_created_at=TIME,source_created_at_raw=TIME,source_updated_at=TIME,source_updated_at_raw=TIME,source_timezone='UTC')
def product(): return dict(external_id='PRODUCT-SYN',title='SYN-PRIVATE',price='0.0000',currency='USD',source_updated_at=TIME,source_updated_at_raw=TIME,source_timezone='UTC')
def snapshot(values=None):
    values=[order()] if values is None else values
    return dict(source_ref=SOURCE,member_ids=[uid(i+1) for i in range(len(values))],rows=[dict(occurrence_id=uid(i+1),value=v) for i,v in enumerate(values)])
class IntChild(int): pass
class StrChild(str): pass
class DictChild(dict): pass
class ListChild(list): pass
class Trap:
    def __init__(self): self.armed,self.calls=False,[]
    def hit(self,name):
        if self.armed:
            self.calls.append(name); raise AssertionError('input hook '+name)
        return 456789
    def __hash__(self): return self.hit('hash')
    def __eq__(self,other): return self.hit('eq')
    def __len__(self): return self.hit('len')
    def __iter__(self): return self.hit('iter')
    def __bool__(self): return self.hit('bool')
    def __int__(self): return self.hit('int')
    def __repr__(self): self.hit('repr'); return 'SYN-PRIVATE'
    def __str__(self): self.hit('str'); return 'SYN-PRIVATE'
class TrapMeta(type):
    def __eq__(self,other): raise AssertionError('metaclass eq')
    def __hash__(self): raise AssertionError('metaclass hash')
class MetaTrap(metaclass=TrapMeta): pass

class RequiredFieldsContentTests(unittest.TestCase):
    def api(self):
        try: spec=importlib.util.find_spec(MODULE)
        except ModuleNotFoundError: spec=None
        self.assertIsNotNone(spec,'REQ-DATA-002 missing ADR34 required_fields content API')
        m=importlib.import_module(MODULE)
        self.assertTrue(callable(getattr(m,'assess_required_fields',None)))
        self.assertIsInstance(getattr(m,'RequiredFieldsDecision',None),type)
        return m
    def call(self,m,value,**kwargs):
        config=dict(BUDGETS,expected_source=SOURCE,entity='order',policy_version='order_canonical_utc_v1',required_fields=list(ORDER))
        config.update(kwargs); return m.assess_required_fields(value,**config)
    def result(self,m,value,count=None,code=None):
        self.assertIs(type(value),m.RequiredFieldsDecision)
        self.assertEqual(tuple(f.name for f in dataclasses.fields(value)),('passed','row_count','error_code'))
        self.assertEqual((value.passed,value.row_count,value.error_code),(code is None,count,code))
        self.assertIs(type(value.passed),bool)
        if count is not None: self.assertIs(type(value.row_count),int)
        self.assertFalse(hasattr(value,'__dict__'))
        for secret in ('SYN-PRIVATE',SOURCE,'order_canonical_utc_v1',uid(1),'external_id'): self.assertNotIn(secret,repr(value))
    def reject(self,m,value,code,**kwargs): self.result(m,self.call(m,value,**kwargs),code=code)
    def test_api_frozen_slots_redacted(self):
        m=self.api(); value=self.call(m,snapshot()); self.result(m,value,1)
        for field in ('passed','row_count','error_code'):
            with self.assertRaises((dataclasses.FrozenInstanceError,AttributeError)): setattr(value,field,None)
    def test_order_product_exact_policy(self):
        m=self.api(); self.result(m,self.call(m,snapshot()),1)
        self.result(m,self.call(m,snapshot([product()]),entity='product',policy_version='product_canonical_utc_v1',required_fields=list(PRODUCT)),1)
    def test_arguments_required(self):
        m=self.api(); config=dict(BUDGETS,expected_source=SOURCE,entity='order',policy_version='order_canonical_utc_v1',required_fields=list(ORDER))
        for key in config:
            kwargs=dict(config); del kwargs[key]
            with self.subTest(key=key),self.assertRaises(TypeError): m.assess_required_fields(snapshot(),**kwargs)
    def test_budget_native_nonnegative_before_snapshot(self):
        m=self.api()
        for key in BUDGETS:
            for i,value in enumerate((True,False,-1,1.0,'1',None,IntChild(1),MetaTrap())):
                with self.subTest(key=key,variant=i): self.reject(m,None,'INVALID_REQUIRED_FIELDS_INPUT',**{key:value})
    def test_source_reference_syntax_and_maximum_length(self):
        m=self.api()
        for i,value in enumerate((None,StrChild(SOURCE),SOURCE+LF,SOURCE+' ',SOURCE.replace('.','x',1),'steps.'+'s'*129+'.rows','steps.save.accepted_count')):
            with self.subTest(variant=i): self.reject(m,None,'INVALID_REQUIRED_FIELDS_INPUT',expected_source=value)
        value=snapshot(); ref='steps.'+'s'*128+'.rows'; value['source_ref']=ref
        self.result(m,self.call(m,value,expected_source=ref),1)
    def test_entity_version_identifier_types(self):
        m=self.api()
        for key in ('entity','policy_version'):
            for i,value in enumerate((None,'',StrChild('order'),'order'+LF,'x'*65,'1order','order.v1',MetaTrap())):
                with self.subTest(key=key,variant=i): self.reject(m,None,'INVALID_REQUIRED_FIELDS_INPUT',**{key:value})
    def test_field_list_native_bounds_identifiers(self):
        m=self.api()
        for i,value in enumerate((None,(),iter(ORDER),ListChild(ORDER),[],['x']*65,[None],[StrChild('external_id')],[''],['x'*65],['bad-field'],['external_id'+LF],[MetaTrap()])):
            with self.subTest(variant=i): self.reject(m,None,'INVALID_REQUIRED_FIELDS_INPUT',required_fields=value)
        self.reject(m,snapshot(),'FIELD_POLICY_UNAVAILABLE',required_fields=list(ORDER)+['x'*64])
    def test_duplicate_fields_parameter_error_reordering_valid(self):
        m=self.api(); self.reject(m,None,'INVALID_REQUIRED_FIELDS_INPUT',required_fields=list(ORDER)+['status'])
        self.result(m,self.call(m,snapshot(),required_fields=list(reversed(ORDER))),1)
    def test_unknown_mismatched_plural_policy(self):
        m=self.api()
        for config in (dict(entity='unknown'),dict(policy_version='v2'),dict(entity='orders'),dict(policy_version='orders_canonical_utc_v1'),dict(policy_version='product_canonical_utc_v1'),dict(entity='product',policy_version='order_canonical_utc_v1')):
            self.reject(m,snapshot(),'FIELD_POLICY_UNAVAILABLE',**config)
    def test_extra_unavailable_even_present_none_empty_or_incomplete(self):
        m=self.api()
        for field in ('page','tenant_id','account_id','provenance','nullable_x','title'):
            row=order(); row[field]=None
            for values in ([row],[]): self.reject(m,snapshot(values),'FIELD_POLICY_UNAVAILABLE',required_fields=list(ORDER)+[field])
        self.reject(m,snapshot([]),'FIELD_POLICY_UNAVAILABLE',required_fields=['page'])
    def test_incomplete_declarations_not_repaired_by_row(self):
        m=self.api()
        for fields in (['external_id'],list(ORDER[:-1])):
            for values in ([order()],[]): self.reject(m,snapshot(values),'REQUIRED_FIELD_SET_INCOMPLETE',required_fields=fields)
    def test_empty_all_zero_budgets_still_policy_checked(self):
        m=self.api(); zeros=dict.fromkeys(BUDGETS,0)
        self.result(m,self.call(m,snapshot([]),**zeros),0)
        self.reject(m,snapshot([]),'FIELD_POLICY_UNAVAILABLE',policy_version='unknown',**zeros)
        self.reject(m,snapshot([]),'REQUIRED_FIELD_SET_INCOMPLETE',required_fields=['external_id'],**zeros)
    def test_complete_source_before_policy_or_row_semantics(self):
        m=self.api(); self.reject(m,snapshot([{}, {'tail':object()}]),'INVALID_NON_EMPTY_CONTENT',policy_version='unknown')
        value=snapshot([order(),{}]); value['rows'][1]['occurrence_id']=uid(3); self.reject(m,value,'OCCURRENCE_MISMATCH')
        value=snapshot(); value['source_ref']='steps.other.rows'; self.reject(m,value,'SOURCE_REFERENCE_MISMATCH',policy_version='unknown')
    def test_full_native_snapshot_not_count_or_passed(self):
        m=self.api()
        for value in ({'count':1},{'passed':True},{'source_ref':SOURCE,'member_ids':[uid(1)]},DictChild(snapshot()),MappingProxyType(snapshot())): self.reject(m,value,'INVALID_NON_EMPTY_INPUT')
        value=snapshot(); value['rows'][0]['value']=[]; self.reject(m,value,'INVALID_NON_EMPTY_INPUT')
    def test_all_required_keys_before_any_value(self):
        m=self.api(); row=order(); row['external_id']=None; del row['source_timezone']; self.reject(m,snapshot([row]),'REQUIRED_FIELD_MISSING')
        for entity,fields,maker in (('order',ORDER,order),('product',PRODUCT,product)):
            for field in fields:
                row=maker(); del row[field]; self.reject(m,snapshot([row]),'REQUIRED_FIELD_MISSING',entity=entity,policy_version=entity+'_canonical_utc_v1',required_fields=list(fields))
    def test_each_business_field_none_invalid(self):
        m=self.api()
        for entity,fields,maker in (('order',ORDER,order),('product',PRODUCT,product)):
            for field in fields:
                row=maker(); row[field]=None; self.reject(m,snapshot([row]),'INVALID_REQUIRED_FIELD_VALUE',entity=entity,policy_version=entity+'_canonical_utc_v1',required_fields=list(fields))
    def test_fixed_field_and_rows_order(self):
        m=self.api(); row=order(); row.update(external_id='',source_timezone='Asia/Shanghai'); self.reject(m,snapshot([row]),'INVALID_REQUIRED_FIELD_VALUE',required_fields=list(reversed(ORDER)))
        row=order(); row['source_timezone']='Asia/Shanghai'; self.reject(m,snapshot([row,{}]),'FIELD_POLICY_UNAVAILABLE')
    def test_id_status_title_exact_boundaries(self):
        m=self.api(); row=order(); row.update(external_id=' '*256,status='?'*64); self.result(m,self.call(m,snapshot([row])),1)
        for field,limit in (('external_id',256),('status',64)):
            for value in ('','x'*(limit+1),1,True):
                row=order(); row[field]=value; self.reject(m,snapshot([row]),'INVALID_REQUIRED_FIELD_VALUE')
        row=product(); row['title']=' '*2048; self.result(m,self.call(m,snapshot([row]),entity='product',policy_version='product_canonical_utc_v1',required_fields=list(PRODUCT)),1)
        for value in ('','x'*2049,1,None):
            row=product(); row['title']=value; self.reject(m,snapshot([row]),'INVALID_REQUIRED_FIELD_VALUE',entity='product',policy_version='product_canonical_utc_v1',required_fields=list(PRODUCT))
    def test_money_four_decimal_nonnegative_boundaries(self):
        m=self.api()
        for value in ('0.0000','9999999999999999.9999'):
            row=order(); row['total_amount']=value; self.result(m,self.call(m,snapshot([row])),1)
        for value in ('0','1.0','1.00000','01.0000','-0.0000','+1.0000','1e0',' 1.0000','1.0000'+LF,'10000000000000000.0000','NaN',1,1.0,True):
            for entity,field,maker,fields in (('order','total_amount',order,ORDER),('product','price',product,PRODUCT)):
                row=maker(); row[field]=value; self.reject(m,snapshot([row]),'INVALID_REQUIRED_FIELD_VALUE',entity=entity,policy_version=entity+'_canonical_utc_v1',required_fields=list(fields))
    def test_currency_ascii_upper_exact_no_dictionary(self):
        m=self.api(); row=order(); row['currency']='ZZZ'; self.result(m,self.call(m,snapshot([row])),1)
        for value in ('','cnY','CN','CNYY','ＣＮＹ','CNY'+LF,123):
            row=order(); row['currency']=value; self.reject(m,snapshot([row]),'INVALID_REQUIRED_FIELD_VALUE')
    def test_standard_utc_and_raw_fraction_boundaries(self):
        m=self.api()
        for standard,raw in ((TIME,'2026-12-11T00:00:00.000000Z'),('2024-02-29T12:34:56.100000Z','2024-02-29T12:34:56.1Z'),('0001-01-01T00:00:00Z','0001-01-01T00:00:00Z'),('9999-12-31T23:59:59.999999Z','9999-12-31T23:59:59.999999Z')):
            row=order(); row.update(source_updated_at=standard,source_updated_at_raw=raw); self.result(m,self.call(m,snapshot([row])),1)
        row=order(); row.update(source_created_at='2026-12-12T00:00:00Z',source_created_at_raw='2026-12-12T00:00:00Z'); self.result(m,self.call(m,snapshot([row])),1)
    def test_standard_time_invalid_calendar_precision(self):
        m=self.api()
        for value in ('2023-02-29T00:00:00Z','0000-01-01T00:00:00Z','2026-13-01T00:00:00Z','2026-12-11T24:00:00Z','2026-12-11T00:60:00Z','2026-12-11T00:00:60Z','2026-12-11T00:00:00.1Z','2026-12-11T00:00:00.000000Z','2026-12-11T00:00:00+00:00',TIME+LF,TIME.lower()):
            row=order(); row['source_updated_at']=value; self.reject(m,snapshot([row]),'INVALID_REQUIRED_FIELD_VALUE')
    def test_raw_z_fraction_one_to_six(self):
        m=self.api()
        for digits in range(1,7):
            fraction='1'*digits; row=order(); row.update(source_updated_at='2026-12-11T00:00:00.'+fraction.ljust(6,'0')+'Z',source_updated_at_raw='2026-12-11T00:00:00.'+fraction+'Z'); self.result(m,self.call(m,snapshot([row])),1)
    def test_raw_invalid_calendar_offset_syntax_precision(self):
        m=self.api()
        for value in ('2023-02-29T00:00:00Z','2023-02-29T00:00:00+08:00','2026-12-11T00:00:00','2026-12-11T00:00:00+24:00','2026-12-11T00:00:00+00:60','2026-12-11T00:00:60Z','2026-12-11T00:00:00.1234567Z',TIME+LF,TIME.lower()):
            row=order(); row['source_updated_at_raw']=value; self.reject(m,snapshot([row]),'INVALID_REQUIRED_FIELD_VALUE')
    def test_legal_offset_unavailable_without_conversion(self):
        m=self.api()
        for value in ('2026-12-11T00:00:00+00:00','2026-12-11T00:00:00-00:00','2026-12-11T00:00:00.123456+23:59','0001-01-01T00:00:00+23:59','9999-12-31T23:59:59-23:59'):
            row=order(); row['source_updated_at_raw']=value; self.reject(m,snapshot([row]),'FIELD_POLICY_UNAVAILABLE')
    def test_timezone_other_nonempty_unavailable_not_invalid(self):
        m=self.api()
        for value in ('Asia/Shanghai','unknown-zone','utc','UTC'+LF,' '):
            row=order(); row['source_timezone']=value; self.reject(m,snapshot([row]),'FIELD_POLICY_UNAVAILABLE')
        for value in ('',None,1,True):
            row=order(); row['source_timezone']=value; self.reject(m,snapshot([row]),'INVALID_REQUIRED_FIELD_VALUE')
    def test_created_updated_time_mismatch(self):
        m=self.api()
        for field in ('source_created_at_raw','source_updated_at_raw'):
            row=order(); row[field]='2026-12-11T00:00:01Z'; self.reject(m,snapshot([row]),'SOURCE_TIME_VALUE_MISMATCH')
        row=product(); row['source_updated_at_raw']='2026-12-11T00:00:00.000001Z'; self.reject(m,snapshot([row]),'SOURCE_TIME_VALUE_MISMATCH',entity='product',policy_version='product_canonical_utc_v1',required_fields=list(PRODUCT))
    def test_all_rows_fields_before_any_time_pair(self):
        m=self.api(); first=order(); first['source_created_at_raw']='2026-12-11T00:00:01Z'
        second=order(); second['currency']='bad'; self.reject(m,snapshot([first,second]),'INVALID_REQUIRED_FIELD_VALUE')
        second=order(); second['source_timezone']='Asia/Shanghai'; self.reject(m,snapshot([first,second]),'FIELD_POLICY_UNAVAILABLE')
        self.reject(m,snapshot([first,{}]),'REQUIRED_FIELD_MISSING')
    def test_undeclared_metadata_none_scanned_not_authenticated(self):
        m=self.api(); row=order(); row.update(tenant_id='untrusted',account_id=None,provenance={'page':None},arbitrary={'nullable':None}); self.result(m,self.call(m,snapshot([row])),1)
        self.reject(m,snapshot([row]),'FIELD_POLICY_UNAVAILABLE',required_fields=list(ORDER)+['account_id'])
    def test_node_depth_integer_exact_budget_before_fields(self):
        m=self.api(); value=snapshot([{}]); self.reject(m,value,'REQUIRED_FIELD_MISSING',node_budget=1,text_budget=0,depth_budget=0); self.reject(m,value,'CONTENT_NODE_BUDGET_EXCEEDED',node_budget=0)
        row=order(); row['x']=[None,3]; value=snapshot([row])
        self.result(m,self.call(m,value,node_budget=23,depth_budget=2,integer_bit_budget=2),1)
        self.reject(m,value,'CONTENT_NODE_BUDGET_EXCEEDED',node_budget=22); self.reject(m,value,'CONTENT_DEPTH_EXCEEDED',depth_budget=1); self.reject(m,value,'CONTENT_INTEGER_BUDGET_EXCEEDED',integer_bit_budget=1)
    def test_text_budget_exact_and_cumulative(self):
        m=self.api(); value=snapshot(); row=value['rows'][0]['value']; text=sum(len(k)+len(v) for k,v in row.items())
        self.result(m,self.call(m,value,text_budget=text),1); self.reject(m,value,'CONTENT_TEXT_BUDGET_EXCEEDED',text_budget=text-1); self.reject(m,snapshot([order(),order()]),'CONTENT_TEXT_BUDGET_EXCEEDED',text_budget=text)
    def test_row_budget_precedes_elements_and_duplicate_occurrence(self):
        m=self.api(); value=snapshot([order(),order()]); value['rows'][1]=None; self.reject(m,value,'ROW_BUDGET_EXCEEDED',row_budget=1)
        self.result(m,self.call(m,snapshot([order(),order()]),row_budget=2),2)
        value=snapshot([order(),order()]); value['member_ids'][1]=uid(1); self.reject(m,value,'DUPLICATE_OCCURRENCE')
    def test_cycles_deep_iteration_alias_recharging(self):
        m=self.api(); row=order(); shared={'n':None}; row['a']=shared; row['b']=shared
        self.result(m,self.call(m,snapshot([row]),node_budget=27),1); self.reject(m,snapshot([row]),'CONTENT_NODE_BUDGET_EXCEEDED',node_budget=26)
        cycle={}; cycle['self']=cycle; row=order(); row['tail']=cycle; self.reject(m,snapshot([row]),'INVALID_NON_EMPTY_CONTENT')
        deep=None
        for _ in range(1500): deep=[deep]
        row=order(); row['tail']=deep; self.result(m,self.call(m,snapshot([row])),1)
    def test_payload_tail_objects_subclasses_before_field_errors(self):
        m=self.api()
        for value in (object(),IntChild(1),StrChild('x'),DictChild(),ListChild(),MetaTrap()):
            row=order(); row['external_id']=None; row['tail']=value; self.reject(m,snapshot([row]),'INVALID_NON_EMPTY_CONTENT')
    def test_adapters_and_string_subclasses_not_converted(self):
        m=self.api()
        for value in (DictChild(snapshot()),MappingProxyType(snapshot()),iter([snapshot()])): self.reject(m,value,'INVALID_NON_EMPTY_INPUT')
        row=order(); row['total_amount']=StrChild('1.0000'); self.reject(m,snapshot([row]),'INVALID_NON_EMPTY_CONTENT')
    def test_hostile_keys_values_parameters_metaclass_no_hooks(self):
        m=self.api()
        for position in ('budget','entity','fields','source_key','payload_key','payload_value'):
            trap=Trap(); value=snapshot(); kwargs={}; code='INVALID_REQUIRED_FIELDS_INPUT'
            if position=='budget': kwargs['row_budget']=trap
            elif position=='entity': kwargs['entity']=trap
            elif position=='fields': kwargs['required_fields']=[trap]
            elif position=='source_key': value[trap]=value.pop('source_ref'); code='INVALID_NON_EMPTY_INPUT'
            elif position=='payload_key':
                row=value['rows'][0]['value']; row[trap]=row.pop('external_id'); code='INVALID_NON_EMPTY_CONTENT'
            else: value['rows'][0]['value']['external_id']=trap; code='INVALID_NON_EMPTY_CONTENT'
            trap.armed=True
            with self.subTest(position=position): self.reject(m,value,code,**kwargs)
            self.assertEqual(trap.calls,[])
        self.reject(m,None,'INVALID_REQUIRED_FIELDS_INPUT',entity=MetaTrap())
    def test_success_failure_input_unchanged_no_live_reference(self):
        m=self.api(); value=snapshot([product()]); before=copy.deepcopy(value)
        result=self.call(m,value,entity='product',policy_version='product_canonical_utc_v1',required_fields=list(PRODUCT)); self.result(m,result,1); self.assertEqual(value,before)
        value['rows'].clear(); value['member_ids'].clear(); self.result(m,result,1)
        value=snapshot(); value['rows'][0]['value']['currency']='bad'; before=copy.deepcopy(value); self.reject(m,value,'INVALID_REQUIRED_FIELD_VALUE'); self.assertEqual(value,before)

if __name__=='__main__': unittest.main()
