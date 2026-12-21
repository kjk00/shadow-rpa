"""S3.18 synthetic contract oracle; no reader, authority or transaction is implemented."""
import io
from tools.m0_trace_migration import normalize_traceability_bytes
import copy
import csv
import hashlib
import json
import math
from pathlib import Path
import unittest

from shadow_rpa.execution.non_empty import assess_non_empty
from shadow_rpa.execution.persist_count import assess_persist_count
from shadow_rpa.execution.required_fields import assess_required_fields

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / 'docs/test-fixtures/s3-content-read-boundary-v1.json'
F = json.loads(FIXTURE.read_text())
COUNT = 'persist_count_equals_source'
BASE_DEPS = ('output', 'manifest', 'fragments', 'admission', 'registration',
             'root_implementation', 'reader_implementation', 'mapping_implementation',
             'publication_implementation', 'format_implementation')


def exact(value):
    """Test-only projection of small native fixture trees, including type and order.

    This is not a production adapter, generic serializer, budgeted scanner or
    authority proof. Fixtures contain only bounded native JSON values.
    """
    kind = type(value)
    if kind is dict:
        return ('dict', tuple((exact(k), exact(v)) for k, v in value.items()))
    if kind is list:
        return ('list', tuple(exact(v) for v in value))
    if kind is float:
        if not math.isfinite(value):
            raise ValueError('fixture contains non-finite float')
        return ('float', value.hex())
    if kind is bool:
        return ('bool', value)
    if kind is int:
        return ('int', value)
    if kind is str:
        return ('str', value)
    if value is None:
        return ('null',)
    raise ValueError('fixture contains unsupported type')


def same(a, b):
    return exact(a) == exact(b)


def facts(case):
    result = copy.deepcopy(F['baseline'])
    for change in case['input_changes']:
        target = result
        for key in change['path'][:-1]:
            target = target[key]
        target[change['path'][-1]] = copy.deepcopy(change['value'])
    return result


def fixed_identity(s):
    f, q, d, p = s['fixed'], s['request'], s['directory'], s['producer']
    return (same(f, s['definition_record'])
            and f['entity'] == f['slot']['entity']
            and f['source_ref'] == 'steps.' + f['slot']['producer'] + '.' + f['slot']['output']
            and q['authenticated_subject'] == 'control1'
            and q['tenant'] == f['slot']['tenant']
            and same(q['slot'], f['slot'])
            and q['definition'] == f['definition'] == f['slot']['definition']
            and q['source_ref'] == f['source_ref'] and q['check'] == f['check']
            and same(d['slot'], f['slot']) and same(p['slot'], f['slot'])
            and d['producer_record'] == p['id'] and p['state'] == 'committed_succeeded'
            and d['output_id'] == p['output_id'] and d['revision'] == p['revision'])


def original_rows(s):
    # Independent immutable original catalog; never derived from returned rows.
    return [r for fragment in s['originals'] for r in fragment['rows']]


def source_gate(s):
    a, r, g, f, d = s['admission'], s['root'], s['registration'], s['fixed'], s['directory']
    rows = original_rows(s)
    rule = s['lineage_rule']
    return (fixed_identity(s) and same(a['slot'], f['slot'])
            and same(r['scope'], f['slot']) and same(g['slot'], f['slot'])
            and a['root'] == r['id'] and a['rule'] == r['rule']
            and a['output_id'] == d['output_id'] and a['output_revision'] == d['revision']
            and rule['definition'] == f['definition'] and rule['source_ref'] == f['source_ref']
            and set(rule['required_assertions']) <= set(r['required_assertions'])
            and set(rule['required_assertions']) <= set(a['assertions'])
            and a['trust_state'] == r['evidence_state'] == g['trust_state'] == 'eligible'
            and a['trust_epoch'] > 0 and r['evidence_epoch'] > 0
            and same(a['members'], [row['occurrence_id'] for row in rows])
            and same(a['values'], [row['value'] for row in rows])
            and same(g['members'], a['members']) and same(g['values'], a['values']))


def resources_gate(s):
    r, f = s['resources'], s['fixed']
    limits = r['limits']
    return (r['policy'] == 'read-policy1'
            and r['configured_subject'] in r['allowed_subjects']
            and same(r['scope'], f['slot'])
            and set(limits) == {'raw_bytes','fragments','enumerations','rows','nodes','text','depth','integer_bits','members'}
            and set(r['used']) == {'raw_bytes','fragments','enumerations'}
            and r['used']['fragments'] >= len(s['originals'])
            and all(type(v) is int and v >= 0 for v in limits.values())
            and all(type(v) is int and 0 <= v <= limits[k] for k, v in r['used'].items()))


def read_gate(s):
    if not fixed_identity(s) or not resources_gate(s):
        return False
    f, d, m, q = s['fixed'], s['directory'], s['manifest'], s['read']
    pub, registry, form = s['publication'], s['publisher_registry'], s['format_registry']
    if not (same(m['slot'], f['slot']) and same(pub['scope'], f['slot'])
            and same(registry['scope'], f['slot'])
            and pub['subject'] == registry['subject']
            and pub['implementation'] == registry['implementation']
            and registry['evidence_state'] == 'eligible'
            and registry['evidence_epoch'] > 0
            and pub['committed_record'] == m['publication_record']
            and (pub['manifest_id'], pub['revision']) == (m['id'], m['revision'])
            and (d['manifest_id'], d['manifest_revision']) == (m['id'], m['revision'])
            and (q['manifest_id'], q['manifest_revision']) == (m['id'], m['revision'])
            and (m['output_id'], m['output_revision']) == (d['output_id'], d['revision'])
            and form['evidence_state'] == 'eligible' and same(form['scope'], f['slot'])
            and form['id'] == m['format'] == f['format']
            and form['empty_representation'] == m['empty_representation']
            and form['row_order'] == 'manifest_then_fragment'):
        return False
    reader = s['reader_registry']
    if not (q['subject'] == reader['subject'] and q['implementation'] == reader['implementation']
            and same(reader['scope'], f['slot']) and reader['operation_state'] == 'authorized'
            and reader['evidence_state'] == 'eligible'):
        return False
    manifest_ids = [fragment['id'] for fragment in m['fragments']]
    originals, returned = s['originals'], q['fragments']
    original_ids, returned_ids = [v['id'] for v in originals], [v['id'] for v in returned]
    closure = s['storage_closure']
    if not (len(manifest_ids) == len(set(manifest_ids))
            and len(original_ids) == len(set(original_ids))
            and len(returned_ids) == len(set(returned_ids))
            and set(manifest_ids) == set(original_ids) == set(returned_ids)
            and same(m['order'], manifest_ids)
            and same(closure['fragment_ids'], manifest_ids)
            and closure['output_id'] == d['output_id'] and closure['revision'] == d['revision']
            and q['end_token'] == closure['end_token']
            and len(q['fragment_status']) == len(returned) and all(v == 'ok' for v in q['fragment_status'])):
        return False
    by_id, returned_by_id = {v['id']: v for v in originals}, {v['id']: v for v in returned}
    rows = []
    for part in m['fragments']:
        original = by_id[part['id']]
        if not (original['revision'] == part['revision']
                and same(original['slot'], f['slot'])
                and original['output_id'] == d['output_id'] and original['output_revision'] == d['revision']
                and same(returned_by_id[part['id']], original)):
            return False
        rows.extend(original['rows'])
    members = [v['occurrence_id'] for v in rows]
    if not (len(members) == len(set(members)) and same(members, m['members'])
            and same(s['admission']['members'], m['members'])):
        return False
    deps = dependencies(s)
    if any(q['read_start'][key] != q['read_end'][key] for key in deps):
        return False
    if f['check'] == COUNT:
        c = s['count']; index = c['receipt_index']; p = c['persist']
        originals, returned = c['original_receipts'], c['read_receipts']
        ids, got = [r['receipt_id'] for r in originals], [r['receipt_id'] for r in returned]
        registration = s['registration']
        if not (same(index['slot'], f['slot'])
                and p['origin_id'] == registration['origin_id']
                and p['registration_id'] == registration['id']
                and p['registration_revision'] == registration['revision']
                and p['trust_epoch'] == registration['trust_epoch']
                and same(p['member_ids'], registration['members']) and index['step_id'] == p['step_id']
                and index['origin_id'] == p['origin_id'] and index['revision'] > 0
                and c['producer_state'] == 'committed_succeeded'
                and p['step_id'] == f['persisted'][6:-15] and p['source_ref'] == f['source_ref']
                and len(ids) == len(set(ids)) and len(got) == len(set(got))
                and len(index['members']) == len(set(index['members']))
                and set(ids) == set(got) == set(index['members'])
                and c['read_end_token'] == index['end_token']):
            return False
        by_receipt = {r['receipt_id']: r for r in originals}
        if any(not same(r, by_receipt[r['receipt_id']]) for r in returned):
            return False
    return True


def dependencies(s):
    deps = list(BASE_DEPS)
    if s['fixed']['check'] == 'required_fields':
        deps.append('field_policy')
    if s['fixed']['check'] == COUNT:
        deps.extend(('persist', 'receipt_set', 'receipts'))
    return deps


def adapt_gate(s, read):
    if not read:
        return False
    f, a, mapping = s['fixed'], s['adapted'], s['mapping_registry']
    if not (a['mapping'] == mapping['id'] == f['adapter']
            and mapping['format'] == f['format'] and same(mapping['scope'], f['slot'])
            and mapping['operation_state'] == 'authorized' and mapping['evidence_state'] == 'eligible'
            and s['format_registry']['mapping'] == mapping['id']):
        return False
    by_id = {v['id']: v for v in s['originals']}
    rows = [row for ident in s['manifest']['order'] for row in by_id[ident]['rows']]
    expected = dict(source_ref=f['source_ref'], member_ids=s['manifest']['members'], rows=rows)
    metadata = dict(tenant=f['slot']['tenant'], account=f['slot']['account'], output_id=s['directory']['output_id'])
    if not same(a['snapshot'], expected) or not same(a['envelope_metadata'], metadata):
        return False
    if f['check'] == COUNT:
        c = s['count']
        by_receipt = {r['receipt_id']: r for r in c['original_receipts']}
        original_receipts = [by_receipt[ident] for ident in c['receipt_index']['members']]
        return (same(a['persist'], c['persist']) and same(a['receipts'], original_receipts)
                and same(a['output'], c['persist_output']))
    return True


def content_gate(s):
    # Existing exact pure APIs recompute actual supplied content. They receive
    # no source/read/authority outcome and cannot make those gates pass.
    f, a, lim = s['fixed'], s['adapted'], s['resources']['limits']
    budgets = dict(row_budget=lim['rows'], node_budget=lim['nodes'], text_budget=lim['text'],
                   depth_budget=lim['depth'], integer_bit_budget=lim['integer_bits'])
    if f['check'] == 'non_empty':
        return assess_non_empty(a['snapshot'], expected_source=f['source_ref'], **budgets).passed
    if f['check'] == 'required_fields':
        return assess_required_fields(a['snapshot'], expected_source=f['source_ref'], entity=f['entity'],
                                      policy_version=f['policy_version'], required_fields=f['required_fields'], **budgets).passed
    if f['check'] == COUNT:
        return assess_persist_count(a['snapshot'], a['persist'], a['receipts'], a['output'],
                                    expected_source=f['source_ref'], expected_persisted=f['persisted'],
                                    member_budget=lim['members'], **budgets).passed
    return False


def model(s):
    """Private synthetic decision. It never accepts or reads expected verdicts."""
    source, read, content = source_gate(s), read_gate(s), content_gate(s)
    adapted = adapt_gate(s, read)
    a, f, c = s['authority'], s['fixed'], s['commit']
    registered = s['authority_registry']
    authority = (a['subject'] == registered['subject']
                 and a['implementation'] == registered['implementation']
                 and same(registered['scope'], f['slot'])
                 and any(same(f, config) for config in registered['configurations'])
                 and same(a['scope'], f['slot']) and a['check'] == f['check']
                 and a['prepare'] == 'authorized' and a['evidence_state'] == 'eligible')
    candidate = source and read and adapted and content and authority
    current = (c['auth'] == 'current' and c['tenant'] == f['slot']['tenant']
               and c['lease'] == 'current' and c['held'] == 'exact'
               and c['fencing'] == f['slot']['fencing'] and c['step'] == 'running'
               and a['bind'] == 'authorized'
               and all(c['current_operation'].get(key) == 'authorized' for key in ('reader','mapping','recompute'))
               and all(c['current_trust'].get(key) == 'eligible' for key in
                       ('admission','registration','root_implementation','reader_implementation',
                        'mapping_implementation','publication_implementation','format_implementation','recompute_implementation'))
               and all(c['current_readset'][key] == s['read']['read_end'][key] for key in dependencies(s)))
    ready = candidate and current and c['ordinary'] == 'accepted'
    bind = ready and c['write_result'] == 'committed'
    recovery = 'none'
    if ready and c['write_result'] == 'unknown':
        recovery = 'reconcile_original_key'
    elif not read and s['recovery']['lookup'] == 'read_retry_requested':
        r = s['recovery']
        authorized = (c['auth'] == 'current' and c['tenant'] == f['slot']['tenant']
                      and c['lease'] == 'current' and c['held'] == 'exact'
                      and c['fencing'] == f['slot']['fencing'] and c['step'] == 'running'
                      and same(s['reader_registry']['scope'], f['slot'])
                      and s['reader_registry']['operation_state'] == 'authorized'
                      and s['reader_registry']['evidence_state'] == 'eligible'
                      and c['current_operation'].get('reader') == 'authorized')
        bounded = (authorized and r['configured_subject'] in r['allowed_subjects'] and r['key'] == 'original'
                   and type(r['max_attempts']) is int and 0 <= r['attempts'] < r['max_attempts']
                   and type(r['total_time']) is int and 0 <= r['elapsed'] < r['total_time'])
        recovery = 'bounded_full_read_original_key' if bounded else 'authorized_reconciliation'
    writes = None if ready and c['write_result'] == 'unknown' else int(bind)
    return dict(source=source,read=read,adapt=adapted,content=content,candidate=candidate,
                bind=bind,recovery=recovery,ordinary_writes=writes)


def schedule_model(operations):
    """Finite serial order oracle, not real concurrency or implementation."""
    revoked = set(); bound = False
    passive = {'publisher_operation','source_root_operation','grant_group_operation'}
    for op in operations:
        if op == 'bind':
            bound = not (revoked - passive)
        else:
            revoked.add(op.removeprefix('revoke_'))
    return dict(bound=bound, historical_events=int(bound),
                new_complete=bound and not any(k.endswith('_trust') for k in revoked))


class ContentReadBoundarySpecTests(unittest.TestCase):
    def test_fixture_scope_and_identity(self):
        self.assertEqual(F['fixture_id'], 's3-content-read-boundary-v1')
        self.assertEqual(F['classification'], 'synthetic_only')
        self.assertEqual(F['requirement_chain'], ['REQ-DATA-002','AC-DATA-002-01','T-DATA-002-01'])
        self.assertEqual(len(F['cases']),144)
        self.assertEqual(len(F['schedules']),22)
        names=[c['case_id'] for group in ('cases','schedules') for c in F[group]]
        self.assertEqual(len(names),len(set(names)))
        self.assertEqual(len(F['external_preconditions']),3)
        self.assertEqual(len(F['unrun']),12)

    def test_independent_fact_matrix(self):
        for case in F['cases']:
            with self.subTest(case['case_id']):
                self.assertEqual(model(facts(case)),case['expected'])

    def test_revocation_binding_serial_orders(self):
        for case in F['schedules']:
            with self.subTest(case['case_id']):
                self.assertEqual(schedule_model(case['operations']),case['expected'])

    def test_exact_projection_preserves_type_order_and_signed_zero(self):
        for left,right in ((True,1),(1,1.0),(-0.0,0.0),({'a':1,'b':2},{'b':2,'a':1}),([1,2],[2,1])):
            self.assertFalse(same(left,right))
        self.assertTrue(same({'a':[True,1,1.0,-0.0,None]}, {'a':[True,1,1.0,-0.0,None]}))

    def test_content_pass_cannot_supply_source_or_read_evidence(self):
        for name,gate in (('missing_admission','source'),('missing_fragment','read'),('publication_trust_revoked','read')):
            case=next(c for c in F['cases'] if c['case_id']==name)
            result=model(facts(case))
            self.assertTrue(result['content']); self.assertFalse(result[gate])
            self.assertFalse(result['candidate']); self.assertFalse(result['bind'])

    def test_expected_values_are_outside_model_input(self):
        for case in F['cases']:
            s=facts(case)
            self.assertNotIn('expected',s)
            altered=copy.deepcopy(case); altered['expected']={'bind':'invented'}
            self.assertEqual(model(s),model(facts(altered)))

    def test_no_input_mutation_and_no_durable_candidate(self):
        for case in F['cases']:
            s=facts(case); before=exact(s); result=model(s)
            self.assertEqual(exact(s),before)
            self.assertEqual(set(result),{'source','read','adapt','content','candidate','bind','recovery','ordinary_writes'})
            self.assertFalse(any(k in result for k in ('witness_id','admission_id','lease','execute')))

    def test_contract_crosslinks_and_trace_remain_planned(self):
        adr=(ROOT/'docs/adr/0035-authoritative-content-read-boundary.md').read_text()
        for number in ('0031','0032','0033','0034'):
            self.assertIn('ADR-'+number,adr)
        for phrase in ('planned/not_run','REQ-DATA-002','R_p','occurrence','SourceAdmission'):
            self.assertIn(phrase,adr)
        with io.StringIO(normalize_traceability_bytes((ROOT/'docs/traceability.csv').read_bytes()).decode('utf-8')) as handle:
            rows=list(csv.DictReader(handle))
        self.assertEqual(len(rows),42)
        self.assertTrue(all((r['status'],r['evidence'])==('planned','not_run') for r in rows))
