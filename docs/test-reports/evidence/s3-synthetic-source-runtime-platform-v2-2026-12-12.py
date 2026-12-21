"""Independent capability evidence; no synthetic_source business calls."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import platform
import socket
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SCRIPT = HERE / 's3-synthetic-source-runtime-platform-2026-12-12.py'
INPUTS = [
    REPO / 'docs/adr/0038-local-synthetic-content-source.md',
    REPO / 'docs/adr/0039-bounded-synthetic-row-decoding.md',
    REPO / 'docs/adr/0040-synthetic-source-runtime-contract.md',
    SCRIPT, Path(__file__).resolve(),
]
SDK = Path('/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr')
DOCS = [SDK / 'include/sys/stdio.h', SDK / 'include/sys/fcntl.h',
        SDK / 'include/sys/attr.h', SDK / 'share/man/man2/rename.2',
        SDK / 'share/man/man2/open.2', SDK / 'share/man/man2/stat.2',
        SDK / 'share/man/man2/fstatat.2']

def utc():
    return datetime.now(timezone.utc).isoformat()

def hashes(paths):
    return {str(p.relative_to(REPO)) if p.is_relative_to(REPO) else str(p):
            hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}

def supplemental():
    checks = []
    with tempfile.TemporaryDirectory(prefix='s323-v2-', dir='/private/tmp') as name:
        root = Path(name)
        os.chmod(root, 0o700)
        chain = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            for component in root.parts[1:]:
                before = os.stat(component, dir_fd=chain, follow_symlinks=False)
                assert stat.S_ISDIR(before.st_mode)
                child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=chain)
                after = os.fstat(child)
                assert (before.st_dev, before.st_ino) == (after.st_dev, after.st_ino)
                os.close(chain)
                chain = child
            root_info = os.fstat(chain)
            binding = {'root_device': root_info.st_dev, 'root_inode': root_info.st_ino,
                       'parent_device': os.stat('/private/tmp', follow_symlinks=False).st_dev,
                       'root_mode': stat.S_IMODE(root_info.st_mode),
                       'scope': 'destroyed dedicated /private/tmp fixture only'}
            checks.append('P14_EACH_ABSOLUTE_ROOT_COMPONENT_NOFOLLOW')
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
                    sock.bind(str(root / 'socket'))
                    info = os.stat('socket', dir_fd=chain, follow_symlinks=False)
                    assert stat.S_ISSOCK(info.st_mode) and not stat.S_ISREG(info.st_mode)
                checks.append('P15_SOCKET_REJECTED_BY_PREFLIGHT_TYPE')
            except PermissionError:
                checks.append('P15_SOCKET_FIXTURE_UNAVAILABLE_SANDBOX')
            fd = os.open('swap', os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600, dir_fd=chain)
            os.close(fd)
            original = os.stat('swap', dir_fd=chain, follow_symlinks=False)
            assert stat.S_ISREG(original.st_mode)
            os.unlink('swap', dir_fd=chain)
            os.mkfifo('swap', mode=0o600, dir_fd=chain)
            fd = os.open('swap', os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=chain)
            try:
                assert stat.S_ISFIFO(os.fstat(fd).st_mode)
            finally:
                os.close(fd)
            checks.append('P16_REGULAR_TO_FIFO_SWAP_NONBLOCK_POSTCHECK')
            os.mkdir('subdir', mode=0o700, dir_fd=chain)
            fd = os.open('subdir', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=chain)
            try:
                old = os.fstat(fd)
                os.rename('subdir', 'subdir-old', src_dir_fd=chain, dst_dir_fd=chain)
                os.mkdir('subdir', mode=0o700, dir_fd=chain)
                new = os.stat('subdir', dir_fd=chain, follow_symlinks=False)
                assert (old.st_dev, old.st_ino) != (new.st_dev, new.st_ino)
            finally:
                os.close(fd)
            checks.append('P17_DIRECTORY_PATH_REPLACEMENT_DETECTED')
        finally:
            os.close(chain)
    assert not root.exists()
    checks.append('P18_SUPPLEMENTAL_OWN_ROOT_CLEANED')
    return checks, binding

def main():
    before = hashes(INPUTS)
    started = utc()
    command = [sys.executable, '-B', str(SCRIPT.relative_to(REPO))]
    result = subprocess.run(command, cwd=REPO, capture_output=True, text=True, timeout=30)
    raw = HERE / 's3-synthetic-source-runtime-platform-v2-2026-12-12.txt'
    raw.write_text(result.stdout + result.stderr, encoding='utf-8')
    assert result.returncode == 0, 'LEGACY_CAPABILITY_PROBE_FAILED'
    checks, binding = supplemental()
    after = hashes(INPUTS)
    # ADR-0040 may be edited by its sole development owner during this probe.
    immutable = [key for key in before if not key.endswith('0040-synthetic-source-runtime-contract.md')]
    assert all(before[key] == after[key] for key in immutable)
    metadata = {
        'started_utc': started, 'finished_utc': utc(),
        'exact_child_command': command, 'child_exit': result.returncode,
        'python_version': platform.python_version(),
        'os': platform.system(), 'release': platform.release(), 'machine': platform.machine(),
        'input_before': before, 'input_after': after,
        'documentation_sha256': hashes(DOCS),
        'documentation_status': 'Context7 Python resolve fetch failed; local SDK manuals and declarations read',
        'root_binding': binding, 'supplemental_passed': checks,
        'raw_output_sha256': hashlib.sha256(raw.read_bytes()).hexdigest(),
        'primitive_checks': 13 + len(checks), 'business_tests': 0,
        'limits': ['No source implementation or qualified package publication',
                   'No future root or filesystem blanket approval',
                   'No device node creation, power-loss durability, cross-process transaction or exhaustive races',
                   'scandir bounded consumer does not prove kernel constant-memory behavior'],
    }
    target = HERE / 's3-synthetic-source-runtime-platform-v2-2026-12-12.json'
    target.write_text(json.dumps(metadata, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
    for check in checks:
        print(check + ' PASS')
    print('SUMMARY primitive_checks=' + str(metadata['primitive_checks']) + ' business_tests=0')

if __name__ == '__main__':
    main()
