"""S3.25 artificial bytes/current-root preparation; no runtime or control."""
from __future__ import annotations
import ctypes
from datetime import datetime, timezone
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import stat
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / 'docs/test-reports/evidence'
BLUEPRINT = EVIDENCE / 's3-independent-synthetic-fixture-blueprint-v1-2026-12-12.json'
INPUTS = ('docs/adr/0042-independent-synthetic-fixture-publication.md',
          'docs/test-plans/s3-independent-synthetic-fixture-v1.md',
          str(BLUEPRINT.relative_to(ROOT)), str(Path(__file__).relative_to(ROOT)))
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
READ_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
EXPECTED_ROWS = [
    {'occurrence_id': '70000000-0000-4000-8000-000000000001',
     'value': {'x': [None, 3], 'flag': True, 'zero': -0.0}},
    {'occurrence_id': '70000000-0000-4000-8000-000000000002',
     'value': {'text': 'A😀', 'n': 0, 'fraction': 1.5}},
    {'occurrence_id': '70000000-0000-4000-8000-000000000003',
     'value': {'x': [None, 3], 'flag': True, 'zero': -0.0}},
]
PRIMITIVES = ('private_modes_dirfd_regular_nlink1', 'file_directory_symlink_rejection',
              'fifo_nonblocking_postcheck', 'hardlink_nlink2_rejected',
              'target_path_replacement_detected', 'scandir_two_item_user_consumption',
              'file_noreplace_existing_preserved', 'directory_noreplace_empty_nonempty_preserved',
              'probe_material_removed')

def sha(raw): return hashlib.sha256(raw).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()
def identities(): return {name: sha((ROOT / name).read_bytes()) for name in INPUTS}
def ident(i): return (i.st_uid, i.st_dev, i.st_ino, stat.S_IFMT(i.st_mode))
def stable(i): return ident(i) + (i.st_size, i.st_mtime_ns, i.st_ctime_ns, i.st_nlink)

def exact(actual, expected):
    assert type(actual) is type(expected), 'NATIVE_TYPE_MISMATCH'
    if type(expected) is dict:
        assert tuple(actual) == tuple(expected), 'KEY_ORDER_MISMATCH'
        for key in expected: exact(actual[key], expected[key])
    elif type(expected) is list:
        assert len(actual) == len(expected), 'ROW_COUNT_MISMATCH'
        for left, right in zip(actual, expected): exact(left, right)
    elif type(expected) is float:
        assert math.isfinite(actual) and actual == expected, 'FLOAT_MISMATCH'
        if expected == 0.0:
            assert math.copysign(1.0, actual) == math.copysign(1.0, expected), 'ZERO_SIGN_MISMATCH'
    else: assert actual == expected, 'NATIVE_VALUE_MISMATCH'

class Stand:
    def __init__(self, metadata):
        self.metadata, self.registry = metadata, {}
        self.root_fd = self.tmp_fd = self.basename = None

    def initialize(self):
        fd = os.open('/', DIR_FLAGS)
        try:
            for name in ('private', 'tmp'):
                before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                next_fd = os.open(name, DIR_FLAGS, dir_fd=fd)
                if ident(before) != ident(os.fstat(next_fd)):
                    os.close(next_fd)
                    raise AssertionError('PARENT_IDENTITY_MISMATCH')
                os.close(fd)
                fd = next_fd
            self.tmp_fd, fd = fd, None
            path = tempfile.mkdtemp(prefix='s325-owned-', dir='/private/tmp')
            self.basename = Path(path).name
            before = os.stat(self.basename, dir_fd=self.tmp_fd, follow_symlinks=False)
            self.registry[()] = ident(before)
            assert before.st_uid == os.getuid() and stat.S_IMODE(before.st_mode) == 0o700
            self.root_fd = os.open(self.basename, DIR_FLAGS, dir_fd=self.tmp_fd)
            assert ident(os.fstat(self.root_fd)) == self.registry[()]
            self.metadata['owned_parent'] = self.describe(())
        finally:
            if fd is not None: os.close(fd)

    def open_dir(self, path):
        fd = os.open(self.basename, DIR_FLAGS, dir_fd=self.tmp_fd)
        try:
            assert ident(os.fstat(fd)) == self.registry[()], 'OWNED_PARENT_CHANGED'
            prefix = ()
            for name in path:
                prefix += (name,)
                before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                assert ident(before) == self.registry[prefix], 'REGISTERED_DIRECTORY_CHANGED'
                next_fd = os.open(name, DIR_FLAGS, dir_fd=fd)
                if ident(os.fstat(next_fd)) != ident(before):
                    os.close(next_fd)
                    raise AssertionError('DIRECTORY_RACE')
                os.close(fd)
                fd = next_fd
            return fd
        except BaseException:
            os.close(fd)
            raise

    def describe(self, path):
        uid, dev, ino, kind = self.registry[path]
        return dict(uid=uid, device=dev, inode=ino, type=kind, mode='0700')

    def mkdir(self, path):
        fd = self.open_dir(path[:-1])
        try:
            os.mkdir(path[-1], mode=0o700, dir_fd=fd)
            info = os.stat(path[-1], dir_fd=fd, follow_symlinks=False)
            self.registry[path] = ident(info)
            assert stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700
        finally: os.close(fd)

    def write(self, path, raw):
        fd, target = self.open_dir(path[:-1]), None
        try:
            target = os.open(path[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=fd)
            info = os.fstat(target)
            self.registry[path] = ident(info)
            assert stat.S_IMODE(info.st_mode) == 0o600 and info.st_nlink == 1
            used = 0
            while used < len(raw):
                count = os.write(target, raw[used:])
                assert count > 0, 'SHORT_WRITE_STALLED'
                used += count
        finally:
            if target is not None: os.close(target)
            os.close(fd)

    def read(self, path):
        fd, target = self.open_dir(path[:-1]), None
        try:
            before = os.stat(path[-1], dir_fd=fd, follow_symlinks=False)
            assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1, 'NONREGULAR_OR_LINKED'
            assert before.st_uid == os.getuid() and stat.S_IMODE(before.st_mode) == 0o600
            assert before.st_size <= 8192, 'PREPARATION_FILE_BOUND'
            target = os.open(path[-1], READ_FLAGS, dir_fd=fd)
            assert stable(os.fstat(target)) == stable(before), 'FILE_OPEN_RACE'
            chunks, remaining = [], before.st_size
            while remaining:
                chunk = os.read(target, min(remaining, 256))
                assert chunk, 'PREMATURE_EOF'
                chunks.append(chunk)
                remaining -= len(chunk)
            assert stable(os.fstat(target)) == stable(before), 'FILE_CHANGED'
            assert stable(os.stat(path[-1], dir_fd=fd, follow_symlinks=False)) == stable(before), 'PATH_REPLACED'
            return b''.join(chunks)
        finally:
            if target is not None: os.close(target)
            os.close(fd)

    def entries(self, path):
        fd = self.open_dir(path)
        try:
            names = []
            with os.scandir(fd) as iterator:
                for entry in iterator:
                    assert len(names) < 32, 'PREPARATION_ENTRY_BOUND'
                    names.append(entry.name)
            return names
        finally: os.close(fd)

    def rename(self, source, target, expected_exists=False):
        assert source[:-1] == target[:-1], 'SAME_DIRECTORY_REQUIRED'
        fd = self.open_dir(source[:-1])
        try:
            source_info = stable(os.stat(source[-1], dir_fd=fd, follow_symlinks=False))
            target_info = stable(os.stat(target[-1], dir_fd=fd, follow_symlinks=False)) if expected_exists else None
            ctypes.set_errno(0)
            result = RENAME(fd, source[-1].encode('ascii'), fd, target[-1].encode('ascii'), 4)
            error = ctypes.get_errno()
            if expected_exists:
                assert (result, error) == (-1, errno.EEXIST), 'NOREPLACE_EXISTING_FAILED'
                assert stable(os.stat(source[-1], dir_fd=fd, follow_symlinks=False)) == source_info
                assert stable(os.stat(target[-1], dir_fd=fd, follow_symlinks=False)) == target_info
            else:
                assert result == 0, 'NOREPLACE_UNKNOWN_NO_RETRY'
                updates = {target + key[len(source):]: value for key, value in self.registry.items() if key[:len(source)] == source}
                for key in list(self.registry):
                    if key[:len(source)] == source: del self.registry[key]
                self.registry.update(updates)
            return dict(result=result, errno=error)
        finally: os.close(fd)

    def remove(self, path):
        fd = self.open_dir(path[:-1])
        try:
            info = os.stat(path[-1], dir_fd=fd, follow_symlinks=False)
            assert ident(info) == self.registry[path], 'CLEANUP_IDENTITY_MISMATCH'
            if stat.S_ISDIR(info.st_mode):
                names = self.entries(path)
                for name in names: assert path + (name,) in self.registry, 'CLEANUP_UNREGISTERED_ENTRY'
                for name in names: self.remove(path + (name,))
                assert ident(os.stat(path[-1], dir_fd=fd, follow_symlinks=False)) == self.registry[path]
                os.rmdir(path[-1], dir_fd=fd)
            else: os.unlink(path[-1], dir_fd=fd)
            del self.registry[path]
        finally: os.close(fd)

    def close(self):
        if self.root_fd is not None:
            os.close(self.root_fd)
            self.root_fd = None
        try:
            if self.basename is not None:
                assert ident(os.stat(self.basename, dir_fd=self.tmp_fd, follow_symlinks=False)) == self.registry[()]
                for name in self.entries(()):
                    assert (name,) in self.registry, 'CLEANUP_UNREGISTERED_ROOT'
                    self.remove((name,))
                assert ident(os.stat(self.basename, dir_fd=self.tmp_fd, follow_symlinks=False)) == self.registry[()]
                os.rmdir(self.basename, dir_fd=self.tmp_fd)
                del self.registry[()]
                try: os.stat(self.basename, dir_fd=self.tmp_fd, follow_symlinks=False)
                except FileNotFoundError:
                    self.metadata['cleanup'] = dict(state='removed', registered_objects_remaining=len(self.registry), root_absent=True)
                else: raise AssertionError('CLEANUP_ROOT_REAPPEARED')
        finally:
            if self.tmp_fd is not None:
                os.close(self.tmp_fd)
                self.tmp_fd = None

def record(metadata, role, name, details=None):
    item = next(item for item in metadata['primitives'] if item['root'] == role and item['name'] == name)
    item.update(state='pass', details=details)

def probe(stand, role, metadata):
    root, p = (role,), (role, '_probe')
    stand.mkdir(p)
    stand.write(p + ('regular',), b'SYNTHETIC-A')
    assert stand.read(p + ('regular',)) == b'SYNTHETIC-A'
    record(metadata, role, PRIMITIVES[0])
    fd = stand.open_dir(p)
    try:
        for name, target, flags in (('file-link', 'regular', os.O_RDONLY), ('dir-link', '.', DIR_FLAGS)):
            os.symlink(target, name, dir_fd=fd)
            stand.registry[p + (name,)] = ident(os.stat(name, dir_fd=fd, follow_symlinks=False))
            try: handle = os.open(name, flags | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
            except OSError as error: assert error.errno in (errno.ELOOP, errno.ENOTDIR)
            else:
                os.close(handle)
                raise AssertionError('SYMLINK_FOLLOWED')
        record(metadata, role, PRIMITIVES[1])
        os.mkfifo('fifo', mode=0o600, dir_fd=fd)
        stand.registry[p + ('fifo',)] = ident(os.stat('fifo', dir_fd=fd, follow_symlinks=False))
        assert stat.S_ISFIFO(os.stat('fifo', dir_fd=fd, follow_symlinks=False).st_mode)
        handle = os.open('fifo', READ_FLAGS, dir_fd=fd)
        try: assert not stat.S_ISREG(os.fstat(handle).st_mode)
        finally: os.close(handle)
        record(metadata, role, PRIMITIVES[2])
        os.link('regular', 'hard', src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
        stand.registry[p + ('hard',)] = ident(os.stat('hard', dir_fd=fd, follow_symlinks=False))
        assert os.stat('regular', dir_fd=fd, follow_symlinks=False).st_nlink == 2
        try: stand.read(p + ('regular',))
        except AssertionError as error: assert str(error) == 'NONREGULAR_OR_LINKED'
        else: raise AssertionError('LINKED_FILE_ACCEPTED')
        stand.remove(p + ('hard',))
        assert os.stat('regular', dir_fd=fd, follow_symlinks=False).st_nlink == 1
        record(metadata, role, PRIMITIVES[3])
        handle = os.open('regular', READ_FLAGS, dir_fd=fd)
        try:
            old = ident(os.fstat(handle))
            stand.rename(p + ('regular',), p + ('regular-old',))
            stand.write(p + ('regular',), b'SYNTHETIC-B')
            assert old != ident(os.stat('regular', dir_fd=fd, follow_symlinks=False))
            assert os.read(handle, 11) == b'SYNTHETIC-A'
        finally: os.close(handle)
        record(metadata, role, PRIMITIVES[4])
        with os.scandir(fd) as iterator:
            consumed = 0
            for entry in iterator:
                consumed += 1
                if consumed == 2: break
        assert consumed == 2
        record(metadata, role, PRIMITIVES[5])
    finally: os.close(fd)
    stand.write(p + ('file-stage',), b'COMPLETE')
    result = stand.rename(p + ('file-stage',), p + ('file-final',))
    stand.write(p + ('file-other',), b'DIFFERENT')
    rejected = stand.rename(p + ('file-other',), p + ('file-final',), True)
    assert stand.read(p + ('file-final',)) == b'COMPLETE' and stand.read(p + ('file-other',)) == b'DIFFERENT'
    record(metadata, role, PRIMITIVES[6], [result, rejected])
    stand.mkdir(p + ('dir-stage',))
    stand.write(p + ('dir-stage', 'marker'), b'COMPLETE')
    result = stand.rename(p + ('dir-stage',), p + ('dir-final',))
    stand.mkdir(p + ('dir-other',))
    stand.mkdir(p + ('dir-empty',))
    empty_result = stand.rename(p + ('dir-other',), p + ('dir-empty',), True)
    full_result = stand.rename(p + ('dir-other',), p + ('dir-final',), True)
    assert stand.entries(p + ('dir-empty',)) == []
    assert stand.read(p + ('dir-final', 'marker')) == b'COMPLETE'
    record(metadata, role, PRIMITIVES[7], [result, empty_result, full_result])
    stand.remove(p)
    assert stand.entries(root) == []
    record(metadata, role, PRIMITIVES[8])

def files_for(bundle):
    files = {'manifest.json': bundle['manifest_text'].encode('ascii')}
    for shard in bundle['shards']: files['shards/' + shard['shard_id'] + '.jsonl'] = shard['raw_text'].encode('ascii')
    return files

def validate_blueprint(bundle):
    expected, files = bundle['expected'], files_for(bundle)
    files['catalog.json'] = bundle['catalog_text'].encode('ascii')
    assert set(files) == set(expected['file_bytes']) == set(expected['sha256'])
    for name, raw in files.items():
        assert len(raw) == expected['file_bytes'][name] and sha(raw) == expected['sha256'][name]
        assert raw.endswith(b'\n') and not raw.endswith(b'\n\n') and b'\r' not in raw
    manifest, catalog = json.loads(bundle['manifest_text']), json.loads(bundle['catalog_text'])
    assert catalog['manifest_sha256'] == expected['sha256']['manifest.json']
    assert manifest['output_binding'] == catalog['output_binding']
    assert [item['path'] for item in manifest['shards']] == expected['shard_paths']
    rows, occurrences = [], []
    for ordinal, shard in enumerate(manifest['shards']):
        assert shard['ordinal'] == ordinal
        raw = files[shard['path']]
        assert sha(raw) == shard['sha256']
        decoded = [json.loads(line) for line in raw.splitlines()]
        assert [row['occurrence_id'] for row in decoded] == shard['occurrences']
        rows.extend(decoded)
        occurrences.extend(shard['occurrences'])
    wanted = EXPECTED_ROWS if bundle['label'] == 'nonzero' else []
    exact(rows, wanted)
    exact(expected['rows'], wanted)
    assert occurrences == expected['occurrence_order'] and len(set(occurrences)) == len(occurrences)
    assert expected['payload_totals'] == (dict(nodes=25, text_codepoints=33, max_depth=2, max_integer_bits=2) if wanted else dict(nodes=0, text_codepoints=0, max_depth=0, max_integer_bits=0))
    return manifest, catalog

def fill_package(stand, path, bundle, different=False):
    stand.mkdir(path)
    stand.mkdir(path + ('shards',))
    for name, raw in files_for(bundle).items():
        if different and name == 'manifest.json': raw += b' '
        stand.write(path + tuple(name.split('/')), raw)

def check_package(stand, path, bundle):
    expected = bundle['expected']
    dirs = (path, path + ('shards',))
    snapshots = []
    for directory in dirs:
        fd = stand.open_dir(directory)
        try: snapshots.append(stable(os.fstat(fd)))
        finally: os.close(fd)
    assert set(stand.entries(path)) == set(expected['package_entries'])
    assert set(stand.entries(path + ('shards',))) == {name.split('/')[1] for name in expected['shard_paths']}
    for name, raw in files_for(bundle).items():
        actual = stand.read(path + tuple(name.split('/')))
        assert actual == raw and sha(actual) == expected['sha256'][name]
    rows = []
    for name in expected['shard_paths']:
        rows.extend(json.loads(line) for line in stand.read(path + tuple(name.split('/'))).splitlines())
    exact(rows, EXPECTED_ROWS if bundle['label'] == 'nonzero' else [])
    for directory, snapshot in zip(dirs, snapshots):
        fd = stand.open_dir(directory)
        try: assert stable(os.fstat(fd)) == snapshot, 'DIRECTORY_CHANGED_DURING_CHECK'
        finally: os.close(fd)

def prepare(stand, bundle, metadata):
    manifest, catalog = validate_blueprint(bundle)
    package = manifest['package_id']
    package_parent, catalog_parent = ('packages', package), ('catalog', package)
    stand.mkdir(package_parent)
    stand.mkdir(catalog_parent)
    stage, final = package_parent + ('_stage',), package_parent + ('1',)
    fill_package(stand, stage, bundle)
    check_package(stand, stage, bundle)
    stand.rename(stage, final)
    assert stand.entries(catalog_parent) == []
    metadata['visibility'].append(dict(sequence=len(metadata['visibility']), label=bundle['label'], event='package_name_visible', catalog_name_absent=True, identity=stand.describe(final)))
    raw = bundle['catalog_text'].encode('ascii')
    stand.write(catalog_parent + ('_stage',), raw)
    assert stand.read(catalog_parent + ('_stage',)) == raw
    stand.rename(catalog_parent + ('_stage',), catalog_parent + ('1.json',))
    catalog_fd = stand.open_dir(catalog_parent)
    try:
        catalog_info = os.stat('1.json', dir_fd=catalog_fd, follow_symlinks=False)
        catalog_identity = dict(uid=catalog_info.st_uid, device=catalog_info.st_dev, inode=catalog_info.st_ino, nlink=catalog_info.st_nlink, mode=oct(stat.S_IMODE(catalog_info.st_mode)), type=stat.S_IFMT(catalog_info.st_mode))
    finally:
        os.close(catalog_fd)
    metadata['visibility'].append(dict(sequence=len(metadata['visibility']), label=bundle['label'], event='catalog_name_visible', identity=catalog_identity))
    for suffix, different in (('same', False), ('different', True)):
        trial = package_parent + ('_trial-' + suffix,)
        fill_package(stand, trial, bundle, different)
        stand.rename(trial, final, True)
        check_package(stand, final, bundle)
        assert stand.read(trial + ('manifest.json',)) == bundle['manifest_text'].encode('ascii') + (b' ' if different else b'')
        stand.remove(trial)
        trial_file, trial_bytes = catalog_parent + ('_trial-' + suffix,), raw + (b' ' if different else b'')
        stand.write(trial_file, trial_bytes)
        stand.rename(trial_file, catalog_parent + ('1.json',), True)
        assert stand.read(trial_file) == trial_bytes
        stand.remove(trial_file)
    check_package(stand, final, bundle)
    assert stand.read(catalog_parent + ('1.json',)) == raw
    assert stand.entries(package_parent) == ['1'] and stand.entries(catalog_parent) == ['1.json']
    metadata['bundles'].append(dict(label=bundle['label'], bytes_and_hashes_match=True, ordered_rows_match=True, directory_closure_match=True, existing_same_and_different_sources_rejected=True, file_bytes=bundle['expected']['file_bytes'], sha256=bundle['expected']['sha256']))

def main():
    suffix = sys.argv[1] if len(sys.argv) == 2 else '01'
    assert suffix.isalnum(), 'INVALID_SUFFIX'
    base = EVIDENCE / ('s3-independent-synthetic-fixture-prepare-' + suffix + '-2026-12-12')
    assert not base.with_suffix('.txt').exists() and not base.with_suffix('.json').exists(), 'EVIDENCE_EXISTS'
    metadata = dict(command=[str(ROOT / '.venv/bin/python'), '-B', str(Path(__file__).relative_to(ROOT)), suffix], started_utc=now(), before=identities(), run_id='s325-' + suffix, scope='preparatory_only', qualified_publication=False, runtime_present=False, control_present=False, capability_transferable=False, platform=dict(system=platform.system(), release=platform.release(), machine=platform.machine(), python=platform.python_version()), primitives=[dict(root=role, name=name, state='not_run') for role in ('packages', 'catalog') for name in PRIMITIVES], visibility=[], bundles=[], cleanup=dict(state='not_started'), not_run=['socket_previous_permission_error_not_retried', 'device_nodes', 'concurrent_business_publication', 'current_scope_trust_control_gate', 'runtime_reader_budget_time', 'business_red_green'])
    stand, exit_code = None, 0
    try:
        assert sys.platform == 'darwin', 'PREPARATION_PLATFORM_DISABLED'
        sdk_header = Path('/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/sys/stdio.h')
        sdk_man = Path('/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/share/man/man2/rename.2')
        header_bytes, man_bytes = sdk_header.read_bytes(), sdk_man.read_bytes()
        assert b'#define RENAME_EXCL                     0x00000004' in header_bytes
        assert b'int renameatx_np(int, const char *, int, const char *, unsigned int)' in header_bytes
        assert b'.It Dv RENAME_EXCL' in man_bytes and b'.Dv EEXIST' in man_bytes
        metadata['sdk_evidence'] = dict(header_path=str(sdk_header), header_sha256=sha(header_bytes), man_path=str(sdk_man), man_sha256=sha(man_bytes), declaration_checked=True, excl_flag=4, destination_exists_eexist_checked=True)
        blueprint = json.loads(BLUEPRINT.read_text())
        assert blueprint['scope'] == 'preparatory_only' and blueprint['control_facts'] == 'placeholders_only'
        assert [bundle['label'] for bundle in blueprint['bundles']] == ['nonzero', 'zero']
        for bundle in blueprint['bundles']: validate_blueprint(bundle)
        global RENAME
        libc = ctypes.CDLL(None, use_errno=True)
        RENAME = libc.renameatx_np
        RENAME.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
        RENAME.restype = ctypes.c_int
        stand = Stand(metadata)
        stand.initialize()
        for role in ('packages', 'catalog'):
            stand.mkdir((role,))
            metadata.setdefault('roots', {})[role] = stand.describe((role,))
        for role in ('packages', 'catalog'):
            try:
                probe(stand, role, metadata)
            except Exception as error:
                current = next((item for item in metadata['primitives'] if item['root'] == role and item['state'] == 'not_run'), None)
                if current is not None:
                    current.update(state='fail', code='PRIMITIVE_FAILED', exception_type=type(error).__name__)
                raise
        for bundle in blueprint['bundles']: prepare(stand, bundle, metadata)
    except Exception as error:
        exit_code = 1
        metadata['failure'] = dict(code='PREPARATION_FAILED_NO_RETRY', exception_type=type(error).__name__)
    finally:
        if stand is not None:
            try: stand.close()
            except Exception as error:
                exit_code = 1
                metadata['cleanup'] = dict(state='unremoved_owned_material', code='IDENTITY_OR_CLEANUP_FAILURE', exception_type=type(error).__name__)
        metadata['after'] = identities()
        metadata['input_stable'] = metadata['before'] == metadata['after']
        if not metadata['input_stable']: exit_code = 1
        metadata['finished_utc'], metadata['exit_code'] = now(), exit_code
        lines = ['S3.25 PREPARATORY_ONLY runtime=false control=false qualified_publication=false']
        lines.extend(item['root'] + ' ' + item['name'] + ' ' + item['state'].upper() for item in metadata['primitives'])
        lines.extend(item['label'] + ' ' + item['event'] for item in metadata['visibility'])
        lines.append('cleanup=' + metadata['cleanup']['state'] + ' input_stable=' + str(metadata['input_stable']) + ' exit=' + str(exit_code))
        raw = '\n'.join(lines) + '\n'
        metadata['raw_sha256'] = sha(raw.encode())
        with base.with_suffix('.txt').open('x', encoding='utf8') as stream: stream.write(raw)
        with base.with_suffix('.json').open('x', encoding='utf8') as stream:
            json.dump(metadata, stream, ensure_ascii=True, indent=2)
            stream.write('\n')
        print(raw, end='')
    return exit_code

if __name__ == '__main__': raise SystemExit(main())
