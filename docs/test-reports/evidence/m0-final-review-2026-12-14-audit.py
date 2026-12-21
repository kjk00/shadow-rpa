import csv
import hashlib
import io
import itertools
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.m0_trace_migration import normalize_traceability_bytes


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(relative):
    return (ROOT / relative).read_bytes()


def reconstruct_guard(relative, expected):
    original = read(relative).decode()
    text = re.sub(r'^from tools\.m0_trace_migration import .*\n', '', original, flags=re.M)
    text = text.replace('v3-2026-12-13', 'v2-2026-12-12')
    pattern = r'normalize_traceability_bytes\((\(ROOT\s*/\s*[\'"]docs/traceability.csv[\'"]\)|path)\.read_bytes\(\)\)\.decode\(([\'"])utf-8\2\)'
    matches = list(re.finditer(pattern, text))
    for remove_io, quote, open_spacing, hasher_spacing, open_style, read_style in itertools.product(
        (True, False), ('"', "'"), ('', ' '), ('', ' '),
        ('newline_first', 'encoding_first', 'encoding_only', 'newline_only', 'bare'),
        ('encoding', 'bare'),
    ):
        candidate = text.replace('import io\n', '', 1) if remove_io else text
        candidate = re.sub(
            r'protected_input_bytes\(ROOT, (\w+)\)',
            lambda match: '(ROOT' + hasher_spacing + '/' + hasher_spacing + match[1] + ').read_bytes()',
            candidate,
        )
        wrapper = r'io\.StringIO\(' + pattern + r'\)'
        arguments = {
            'newline_first': 'newline=' + quote + quote + ',' + open_spacing + 'encoding=' + quote + 'utf-8' + quote,
            'encoding_first': 'encoding=' + quote + 'utf-8' + quote + ',' + open_spacing + 'newline=' + quote + quote,
            'encoding_only': 'encoding=' + quote + 'utf-8' + quote,
            'newline_only': 'newline=' + quote + quote,
            'bare': '',
        }
        candidate = re.sub(
            wrapper,
            lambda match: match[1] + '.open(' + arguments[open_style] + ')',
            candidate,
        )
        candidate = re.sub(pattern, lambda match: match[1] + ('.read_text(encoding=' + quote + 'utf-8' + quote + ')' if read_style == 'encoding' else '.read_text()'), candidate)
        if digest(candidate.encode()) == expected:
            return {'restored': True, 'baseline_sha256': expected, 'trace_read_sites': len(matches)}
    return {'restored': False, 'baseline_sha256': expected, 'trace_read_sites': len(matches)}


def audit():
    started = datetime.now(timezone.utc).isoformat()
    input_names = [
        'docs/traceability.csv',
        'docs/test-fixtures/m0-traceability-pre-migration.csv',
        'tools/m0_trace_migration.py',
        'tests/spec/test_m0_trace_migration.py',
        'docs/adr/0043-m0-baseline-acceptance-and-m1-entry.md',
        'docs/adr/0044-m0-trace-migration-and-technical-exit.md',
    ]
    input_names.extend(str(path.relative_to(ROOT)) for path in (ROOT / 'tests/spec').glob('*.py'))
    inputs_before = {name: digest(read(name)) for name in input_names}
    baseline = read('docs/test-fixtures/m0-traceability-pre-migration.csv')
    current = read('docs/traceability.csv')
    baseline_rows = baseline.splitlines(keepends=True)
    current_rows = current.splitlines(keepends=True)
    assert digest(baseline) == 'de589584497c083ed24318fad973957a93b5f7f101e36ee2c486d9bcb267fc1c'
    changes = []
    for row_index, (before, after) in enumerate(zip(baseline_rows, current_rows)):
        for column_index, (old, new) in enumerate(zip(before.split(b','), after.split(b','))):
            if old != new:
                changes.append([row_index, column_index])
    assert changes == [[row, column] for row in (1, 2, 3) for column in (7, 8)]
    assert len(baseline_rows) == len(current_rows) == 43
    assert baseline_rows[4:] == current_rows[4:]
    assert normalize_traceability_bytes(current) == baseline
    rows = list(csv.DictReader(io.StringIO(current.decode())))
    assert sum(row['status'] == 'passed' for row in rows) == 3
    assert all((row['status'], row['evidence']) == ('planned', 'not_run') for row in rows[3:])
    rejected = 0
    for row_index in range(1, 43):
        cells = current_rows[row_index].rstrip(b'\n').split(b',')
        for column_index in range(9):
            altered_cells = cells[:]
            altered_cells[column_index] += b'-independent-review-mutation'
            altered_rows = current_rows[:]
            altered_rows[row_index] = b','.join(altered_cells) + b'\n'
            try:
                normalize_traceability_bytes(b''.join(altered_rows))
            except ValueError:
                rejected += 1
            else:
                raise AssertionError((row_index, column_index))
    manifests = {}
    discrepancies = []
    for kind in ('budget', 'handoff'):
        path = f'docs/test-reports/evidence/s3-synthetic-row-shared-{kind}-successor-protected-inputs-v3-2026-12-13.json'
        manifest = json.loads(read(path))
        successor = manifest['m0_trace_migration_successor']
        previous = json.loads(read(successor['previous_manifest']))
        assert digest(read(successor['previous_manifest'])) == successor['previous_manifest_sha256']
        changed = [name for name in manifest['sha256'] if manifest['sha256'][name] != previous['sha256'].get(name)]
        assert changed == [entry['path'] for entry in successor['modified_sha256']]
        for name, expected in manifest['sha256'].items():
            data = normalize_traceability_bytes(read(name)) if name == 'docs/traceability.csv' else read(name)
            assert digest(data) == expected, name
        for entry in successor['modified_sha256']:
            assert entry['before'] == previous['sha256'][entry['path']]
            if entry['after'] != manifest['sha256'][entry['path']]:
                discrepancies.append({'manifest': path, 'path': entry['path'], 'recorded_after': entry['after'], 'actual_and_protected': manifest['sha256'][entry['path']]})
        assert {key: value for key, value in manifest.items() if key not in ('sha256', 'm0_trace_migration_successor')} == {key: value for key, value in previous.items() if key != 'sha256'}
        actual_source_files = sorted(str(path.relative_to(ROOT)) for path in (ROOT / 'src').rglob('*') if path.is_file() and '__pycache__' not in path.parts)
        assert actual_source_files == manifest['exact_src_files']
        manifests[kind] = {'sha256': digest(read(path)), 'protected_inputs_verified': len(manifest['sha256']), 'source_files': len(actual_source_files), 'changed_protected_keys': changed, 'previous_manifest_verified': True}
    metadata_paths = [
        'docs/test-reports/evidence/m0-baseline-acceptance-results-final-01-2026-12-13.json',
        'docs/test-reports/evidence/m0-trace-migration-final-2026-12-13.json',
        'docs/test-reports/evidence/m0-technical-exit-review-independent-2026-12-13.json',
    ]
    evidence = {}
    for path in metadata_paths:
        metadata = json.loads(read(path))
        checked = 0
        for item in metadata.get('results', metadata.get('commands', [])):
            output = item.get('raw_path', item.get('output_path'))
            assert digest(read(output)) == item.get('raw_sha256', item.get('output_sha256')), output
            checked += 1
        for item in metadata.get('recorded_raw_outputs', {}).values():
            assert digest(read(item['path'])) == item['sha256'], item['path']
            checked += 1
        current_input_differences = []
        for name, expected in metadata.get('checked_input_sha256', metadata.get('input_sha256', {})).items():
            if digest(read(name)) != expected:
                current_input_differences.append(name)
        evidence[path] = {'sha256': digest(read(path)), 'raw_digests_verified': checked, 'current_input_differences': current_input_differences}
    prior = json.loads(read(metadata_paths[0]))
    assert prior['inputs_before'] == prior['inputs_after']
    changed_guards = {}
    for name, expected in prior['inputs_before'].items():
        if name.startswith('tests/') and digest(read(name)) != expected:
            changed_guards[name] = reconstruct_guard(name, expected)
    assert len(changed_guards) == 23
    assert all(item['restored'] for item in changed_guards.values())
    inputs_after = {name: digest(read(name)) for name in input_names}
    assert inputs_before == inputs_after
    return {
        'started_at_utc': started,
        'finished_at_utc': datetime.now(timezone.utc).isoformat(),
        'scope': 'Independent byte/hash/guard reconstruction audit only; no full test-suite rerun, business TDD, UAT, or milestone upgrade.',
        'inputs_before': inputs_before,
        'inputs_after': inputs_after,
        'inputs_stable': True,
        'trace': {'current_sha256': digest(current), 'baseline_sha256': digest(baseline), 'changed_cells': changes, 'remaining_39_rows_identical': True, 'single_cell_mutations_rejected': rejected},
        'manifests': manifests,
        'manifest_record_discrepancies': discrepancies,
        'historical_evidence': evidence,
        'guard_reverse_reconstruction': changed_guards,
    }


if __name__ == '__main__':
    result = json.dumps(audit(), ensure_ascii=False, indent=2) + '\n'
    if len(sys.argv) == 2 and sys.argv[1] == '--patch':
        target = 'docs/test-reports/evidence/m0-final-review-2026-12-14-initial-audit.json'
        print('*** Begin Patch\n*** Add File: ' + target)
        print(''.join('+' + line + '\n' for line in result.splitlines()), end='')
        print('*** End Patch')
    else:
        print(result, end='')
