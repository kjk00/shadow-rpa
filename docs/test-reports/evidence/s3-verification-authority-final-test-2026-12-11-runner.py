"""Capture local S3.14 checks; no runtime service or business acceptance."""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
PREFIX = ROOT / 'docs/test-reports/evidence/s3-verification-authority-final-test-2026-12-11-'
CORE = [
    'docs/adr/0031-verification-authority-and-witness-binding.md',
    'docs/test-fixtures/s3-verification-authority-v1.json',
    'tests/spec/test_verification_authority_spec.py',
    'docs/test-plans/s3-verification-authority-v1.md',
]
INPUTS = sorted(set(CORE + ['docs/traceability.csv'] + [
    str(path.relative_to(ROOT))
    for directory in ('src', 'tests')
    for path in (ROOT / directory).rglob('*.py')
]))

def now():
    return datetime.now(timezone.utc).isoformat()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def identities():
    return {path: sha(ROOT / path) for path in INPUTS}

meta = {'classification': 'independent_local_checks_not_business_tdd_or_production_acceptance',
        'started_utc': now(), 'inputs': identities(), 'commands': []}
old_name = 'docs/test-reports/evidence/s3-verification-authority-unknown-recovery-2026-12-11-final.metadata.json'
old = json.loads((ROOT / old_name).read_text())
meta['previous_final_evidence'] = {
    'path': old_name, 'sha256': sha(ROOT / old_name),
    'core_inputs_match_current': {path: old['inputs'][path] == sha(ROOT / path) for path in CORE},
    'input_stability_recorded': old['inputs'] == old['inputs_after'],
    'raw_outputs_match_recorded_sha': {
        command['output_path']: sha(ROOT / command['output_path']) == command['output_sha256']
        for command in old['commands']
    },
}
fixture = json.loads((ROOT / CORE[1]).read_text())
with (ROOT / 'docs/traceability.csv').open(newline='') as stream:
    trace = list(csv.DictReader(stream))
sections = ('cases', 'histories', 'binding_cases', 'trust_cases', 'replay_cases',
            'registration_linkage', 'admission_operations', 'successor_cases',
            'submission_unknown_cases')
ids = [case['case_id'] for section in sections for case in fixture[section]]
meta['inventory'] = {'case_counts': {section: len(fixture[section]) for section in sections},
                     'case_total': len(ids), 'case_ids_unique': len(ids) == len(set(ids)),
                     'trace_rows': len(trace),
                     'trace_all_planned_not_run': all(
                         row['status'] == 'planned' and row['evidence'] == 'not_run' for row in trace),
                     'runtime_contexts': fixture.get('runtime_contexts', fixture.get('runtime_context', 'missing'))}
commands = [
    ('target', ['.venv/bin/python', '-B', '-m', 'unittest', 'discover', '-s', 'tests/spec',
                '-p', 'test_verification_authority_spec.py', '-v']),
    ('full-spec', ['.venv/bin/python', '-B', '-m', 'unittest', 'discover', '-s', 'tests/spec', '-q']),
    ('unit', ['.venv/bin/python', '-B', '-m', 'unittest', 'discover', '-s', 'tests/unit', '-q']),
]
for label, command in commands:
    record = {'label': label, 'command': command, 'started_utc': now()}
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    output_path = Path(str(PREFIX) + label + '.txt')
    output_path.write_text(result.stdout + result.stderr)
    record.update(exit_code=result.returncode, finished_utc=now(),
                  output_path=str(output_path.relative_to(ROOT)), output_sha256=sha(output_path))
    meta['commands'].append(record)
    print(label, result.returncode, (result.stdout + result.stderr)[-300:])
meta['inputs_after'] = identities()
meta['inputs_unchanged'] = meta['inputs'] == meta['inputs_after']
meta['finished_utc'] = now()
Path(str(PREFIX) + 'metadata.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'inventory': meta['inventory'], 'inputs_unchanged': meta['inputs_unchanged'],
                  'previous_final_evidence': meta['previous_final_evidence']}, ensure_ascii=False, indent=2))
