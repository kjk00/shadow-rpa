"""Independently capture final specification checks after inventory maintenance."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / 'docs/test-reports/evidence'
PREFIX = E / 's3-native-correspondence-test-final-spec-2026-12-11'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
utc = lambda: datetime.now(timezone.utc).isoformat()
FROZEN = {
    'docs/adr/0036-native-content-correspondence.md': '64cba4dfff1c7b4f0295a93a0231db8d68f95dd43533539d81aa41ceaf583df5',
    'docs/test-plans/s3-native-correspondence-v1.md': '7286aac3d2bf34f946940eed748ef76b22014f32b0252cd51fa69746fc527048',
    'tests/unit/test_native_correspondence.py': '9ecaa4d48e24d6ef9b44f4159a877e175f7dab2d38c278d91b62af0950ce84a6',
}
MODULE = 'src/shadow_rpa/execution/native_correspondence.py'
MODULE_SHA = '31e2d03ce12103b33e4792d116db7b1897eec74986a4e6147fd210050ef5e179'
assert sys.version_info[:2] == (3, 12)
metadata_path = Path(str(PREFIX) + '.metadata.json')
raw_path = Path(str(PREFIX) + '-spec.txt')
assert not metadata_path.exists() and not raw_path.exists()
green_path = E / 's3-native-correspondence-test-green-2026-12-11.metadata.json'
red_path = E / 's3-native-correspondence-test-red-2026-12-11.metadata.json'
maintenance_path = E / 's3-native-correspondence-inventory-maintenance-2026-12-11.metadata.json'
green = json.loads(green_path.read_text())
red = json.loads(red_path.read_text())
maintenance = json.loads(maintenance_path.read_text())
assert green['inputs_unchanged'] and red['inputs_unchanged']
assert [c['exit_code'] for c in green['commands']] == [0, 0, 1]
assert [c['exit_code'] for c in red['commands']] == [1]
for evidence in (green, red):
    for command in evidence['commands']:
        assert sha(ROOT / command['output_path']) == command['output_sha256']
changed = sorted(name for name, digest in green['inputs_after'].items()
                 if sha(ROOT / name) != digest)
assert changed == sorted(maintenance['guards_after'])
for name in changed:
    assert green['inputs_after'][name] == maintenance['guards_before'][name]
    assert sha(ROOT / name) == maintenance['guards_after'][name]
for name, digest in FROZEN.items():
    assert sha(ROOT / name) == digest
assert sha(ROOT / MODULE) == MODULE_SHA == green['inputs_after'][MODULE]
protected_paths = set(green['inputs_after'])
protected_paths.update(maintenance['new_manifests'])
protected_paths.update(str(p.relative_to(ROOT)) for p in (red_path, green_path, maintenance_path, Path(__file__).resolve()))
for manifest_name in maintenance['new_manifests']:
    manifest = json.loads((ROOT / manifest_name).read_text())
    prior = manifest['s319_successor']
    assert sha(ROOT / prior['previous_manifest']) == prior['previous_manifest_sha256']
    protected_paths.add(prior['previous_manifest'])
    for name, digest in manifest['sha256'].items():
        assert sha(ROOT / name) == digest, name
    assert manifest['sha256'][MODULE] == MODULE_SHA
for evidence in (green, red):
    protected_paths.update(command['output_path'] for command in evidence['commands'])
def hashes():
    return {name: sha(ROOT / name) for name in sorted(protected_paths)}
before = hashes()
source_files = sorted(str(p.relative_to(ROOT)) for p in (ROOT / 'src').rglob('*')
                      if p.is_file() and '__pycache__' not in p.parts)
assert source_files == green['exact_src_files_after']
command = [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests/spec', '-q']
started = utc()
result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
finished = utc()
with raw_path.open('x') as stream:
    stream.write(result.stdout + result.stderr)
after = hashes()
meta = dict(classification='final_spec_after_inventory_maintenance_not_service_acceptance',
            started_utc=started, finished_utc=finished, python=sys.version,
            command=command, exit_code=result.returncode,
            output_path=str(raw_path.relative_to(ROOT)), output_sha256=sha(raw_path),
            red_metadata_sha256=sha(red_path), green_metadata_sha256=sha(green_path),
            maintenance_metadata_sha256=sha(maintenance_path),
            changed_from_first_green=changed, frozen_sha256=FROZEN,
            native_module_sha256=MODULE_SHA, exact_src_files=source_files,
            inputs_before=before, inputs_after=after, inputs_unchanged=before == after,
            target_and_unit_not_repeated=True)
with metadata_path.open('x') as stream:
    json.dump(meta, stream, ensure_ascii=False, indent=2)
    stream.write(chr(10))
print(result.stdout + result.stderr)
print('exit', result.returncode, 'inputs unchanged', before == after)
assert before == after
assert result.returncode == 0
