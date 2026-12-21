"""Independent finite fixture audit; no business parser or filesystem reader."""
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
BLUEPRINT = E / 's3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json'
def sha(data):
    return hashlib.sha256(data).hexdigest()
def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        assert key not in result
        result[key] = value
    return result
def parse(raw):
    return json.loads(raw, object_pairs_hook=unique_pairs)
def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is dict:
        assert tuple(actual) == tuple(expected)
        for key in actual:
            exact(actual[key], expected[key])
    elif type(actual) is list:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            exact(left, right)
    elif type(actual) is float:
        assert math.isfinite(actual) and actual == expected
        if actual == 0:
            assert math.copysign(1., actual) == math.copysign(1., expected)
    else:
        assert actual == expected

start = datetime.now(timezone.utc).isoformat()
raw_blueprint = BLUEPRINT.read_bytes()
blueprint = parse(raw_blueprint)
assert tuple(blueprint) == ('blueprint_version', 'scope', 'control_facts', 'bundles')
assert blueprint['blueprint_version'] == 1 and type(blueprint['blueprint_version']) is int
assert blueprint['scope'] == 'preparatory_only' and blueprint['control_facts'] == 'placeholders_only'
rows = [
    {'occurrence_id': '70000000-0000-4000-8000-000000000001', 'value': {'x': [None, 3], 'flag': True, 'zero': -0.0}},
    {'occurrence_id': '70000000-0000-4000-8000-000000000002', 'value': {'text': 'A\U0001f600', 'n': 0, 'fraction': 1.5}},
    {'occurrence_id': '70000000-0000-4000-8000-000000000003', 'value': {'x': [None, 3], 'flag': True, 'zero': -0.0}},
]
binding = dict(tenant_id='fixture-tenant', account_id='fixture-account',
               job_id='80000000-0000-4000-8000-000000000001', attempt_id='90000000-0000-4000-8000-000000000001',
               fencing_token='7', definition_id='fixture-definition-v1', producer_step_id='collect_items',
               producer_step_ordinal=0, output_slot='items-nonzero', source_kind='standard', entity='order')
manifest_keys = ('format', 'format_version', 'package_id', 'package_revision', 'manifest_id', 'manifest_revision', 'output_binding', 'shards')
catalog_keys = ('catalog_format', 'catalog_format_version', 'registration_id', 'package_id', 'package_revision', 'manifest_id', 'manifest_revision', 'manifest_sha256', 'format_version', 'package_relative_path', 'output_binding', 'producer_record_id', 'publisher_id', 'publisher_version', 'authorization_revision_at_publish')
checks = []
assert [bundle['label'] for bundle in blueprint['bundles']] == ['nonzero', 'zero']
for index, bundle in enumerate(blueprint['bundles'], 1):
    expected_rows = rows if index == 1 else []
    suffix = str(index)
    manifest, catalog = parse(bundle['manifest_text']), parse(bundle['catalog_text'])
    assert tuple(manifest) == manifest_keys and tuple(catalog) == catalog_keys
    expected_binding = dict(binding, output_slot='items-nonzero' if index == 1 else 'items-zero')
    exact(manifest['output_binding'], expected_binding)
    exact(catalog['output_binding'], expected_binding)
    for document in [manifest, catalog]:
        exact(document['format_version'], 1)
        exact(document['package_revision'], 1)
        assert document['package_id'] == '10000000-0000-4000-8000-00000000000' + suffix
        assert document['manifest_id'] == '20000000-0000-4000-8000-00000000000' + suffix
        assert document['manifest_revision'] == '30000000-0000-4000-8000-00000000000' + suffix
    assert manifest['format'] == 'shadow-rpa.synthetic-package'
    assert catalog['catalog_format'] == 'shadow-rpa.synthetic-catalog'
    exact(catalog['catalog_format_version'], 1)
    assert catalog['registration_id'] == '40000000-0000-4000-8000-00000000000' + suffix
    assert catalog['producer_record_id'] == '50000000-0000-4000-8000-00000000000' + suffix
    assert catalog['publisher_id'] == 'fixture-publisher' and catalog['publisher_version'] == 'fixture-preparation-v1'
    assert catalog['authorization_revision_at_publish'] == 'publish-fixture-r1'
    assert catalog['package_relative_path'] == catalog['package_id'] + '/1'
    files = {'catalog.json': bundle['catalog_text'].encode('ascii'), 'manifest.json': bundle['manifest_text'].encode('ascii')}
    decoded = []
    assert len(manifest['shards']) == len(bundle['shards']) == (2 if index == 1 else 0)
    for ordinal, (declaration, source) in enumerate(zip(manifest['shards'], bundle['shards'])):
        assert tuple(declaration) == ('shard_id', 'ordinal', 'path', 'sha256', 'occurrences')
        exact(declaration['ordinal'], ordinal)
        assert declaration['shard_id'] == source['shard_id'] == '60000000-0000-4000-8000-00000000000' + str(ordinal + 1)
        assert declaration['path'] == 'shards/' + declaration['shard_id'] + '.jsonl'
        file_raw = source['raw_text'].encode('ascii')
        files[declaration['path']] = file_raw
        assert file_raw.endswith(b'\n') and not file_raw.endswith(b'\n\n') and b'\r' not in file_raw
        shard_rows = [parse(line) for line in file_raw.splitlines()]
        assert [row['occurrence_id'] for row in shard_rows] == declaration['occurrences']
        decoded.extend(shard_rows)
        assert sha(file_raw) == declaration['sha256']
    assert catalog['manifest_sha256'] == sha(files['manifest.json'])
    expected = bundle['expected']
    exact(decoded, expected_rows)
    exact(expected['rows'], expected_rows)
    assert expected['occurrence_order'] == [row['occurrence_id'] for row in expected_rows]
    assert expected['package_entries'] == ['manifest.json', 'shards']
    assert expected['shard_paths'] == list(files)[2:]
    assert expected['payload_totals'] == (dict(nodes=25, text_codepoints=33, max_depth=2, max_integer_bits=2) if index == 1 else dict(nodes=0, text_codepoints=0, max_depth=0, max_integer_bits=0))
    assert len(rows[1]['value']['text']) == 2
    for name, value in files.items():
        assert value.endswith(b'\n') and not value.endswith(b'\n\n') and b'\r' not in value
        assert expected['file_bytes'][name] == len(value)
        assert expected['sha256'][name] == sha(value)
    assert set(expected['file_bytes']) == set(expected['sha256']) == set(files)
    assert expected['negative_zero_paths'] == (['/0/value/zero', '/2/value/zero'] if index == 1 else [])
    for declaration in expected['numeric_types']:
        value = expected_rows
        for token in declaration['path'].split('/')[1:]:
            value = value[int(token)] if type(value) is list else value[token]
        assert type(value).__name__ == declaration['type']
    checks.append(dict(label=bundle['label'], lengths={name: len(value) for name, value in files.items()}, sha256={name: sha(value) for name, value in files.items()}, manual_payload_totals=expected['payload_totals'], hand_native_values_and_order=True))
assert BLUEPRINT.read_bytes() == raw_blueprint
record = dict(scope='Independent finite blueprint review only; no qualified publication or business reader',
    started_utc=start, finished_utc=datetime.now(timezone.utc).isoformat(), exit_code=0,
    command=[sys.executable, '-B', 'docs/test-reports/evidence/s3-independent-synthetic-fixture-review-blueprint-2026-12-12.py'],
    blueprint_sha256=sha(raw_blueprint), blueprint_stable=True, checks=checks,
    script_sha256=sha(Path(__file__).read_bytes()), qualified_publication=False, runtime_present=False, control_present=False)
target = E / 's3-independent-synthetic-fixture-review-blueprint-2026-12-12.json'
with target.open('x') as stream:
    json.dump(record, stream, ensure_ascii=False, indent=2); stream.write('\n')
print('PASS independent blueprint: two bundles; manual rows/types/key order/signedzero/25nodes33text; six raw file lengths/hash; distinct occurrence closure')
