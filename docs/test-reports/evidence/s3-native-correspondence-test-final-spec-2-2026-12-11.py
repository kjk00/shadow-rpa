"""Append specification evidence after the audited cardinality correction."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
PREFIX = E / 's3-native-correspondence-test-final-spec-2-2026-12-11'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
utc = lambda: datetime.now(timezone.utc).isoformat()
previous_path = E / 's3-native-correspondence-test-final-spec-2026-12-11.metadata.json'
followup_path = E / 's3-native-correspondence-inventory-cardinality-followup-2026-12-11.json'
previous = json.loads(previous_path.read_text())
followup = json.loads(followup_path.read_text())
assert sys.version_info[:2] == (3, 12)
assert previous['inputs_unchanged'] and previous['exit_code'] == 1
assert sha(previous_path) == followup['preserved_failed_check_metadata_sha256']
assert sha(ROOT / previous['output_path']) == previous['output_sha256']
changed = [name for name, digest in previous['inputs_after'].items() if sha(ROOT / name) != digest]
assert changed == [followup['path']]
assert previous['inputs_after'][followup['path']] == followup['before_sha256']
assert sha(ROOT / followup['path']) == followup['after_sha256']
for name, digest in previous['frozen_sha256'].items():
    assert sha(ROOT / name) == digest
module = 'src/shadow_rpa/execution/native_correspondence.py'
assert sha(ROOT / module) == previous['native_module_sha256']
source_files = sorted(str(p.relative_to(ROOT)) for p in (ROOT / 'src').rglob('*')
                      if p.is_file() and '__pycache__' not in p.parts)
assert source_files == previous['exact_src_files']
protected_paths = set(previous['inputs_after'])
protected_paths.update(str(p.relative_to(ROOT)) for p in (previous_path, followup_path, Path(__file__).resolve()))
protected_paths.add(previous['output_path'])
def hashes():
    return {name: sha(ROOT / name) for name in sorted(protected_paths)}
metadata_path = Path(str(PREFIX) + '.metadata.json')
raw_path = Path(str(PREFIX) + '-spec.txt')
assert not metadata_path.exists() and not raw_path.exists()
before = hashes()
command = [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests/spec', '-q']
started = utc()
result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
finished = utc()
with raw_path.open('x') as stream:
    stream.write(result.stdout + result.stderr)
after = hashes()
meta = dict(classification='final_spec_after_audited_cardinality_correction_not_service_acceptance',
            started_utc=started, finished_utc=finished, python=sys.version, command=command,
            exit_code=result.returncode, output_path=str(raw_path.relative_to(ROOT)),
            output_sha256=sha(raw_path), previous_metadata_sha256=sha(previous_path),
            followup_sha256=sha(followup_path), changed_since_previous=changed,
            frozen_sha256=previous['frozen_sha256'], native_module_sha256=sha(ROOT / module),
            exact_src_files=source_files, inputs_before=before, inputs_after=after,
            inputs_unchanged=before == after, target_and_unit_not_repeated=True)
with metadata_path.open('x') as stream:
    json.dump(meta, stream, ensure_ascii=False, indent=2)
    stream.write(chr(10))
print(result.stdout + result.stderr)
print('exit', result.returncode, 'inputs unchanged', before == after)
assert before == after
assert result.returncode == 0
