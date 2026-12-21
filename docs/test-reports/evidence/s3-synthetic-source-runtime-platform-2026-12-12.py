"""S3.23 local capability probes only; never a reader/publisher implementation."""
from __future__ import annotations
import ctypes
import errno
import os
from pathlib import Path
import stat
import sys
import tempfile
import threading

OUTCOMES=[]

def record(name, passed=True):
    assert passed
    OUTCOMES.append(name)
    print(name + ' PASS', flush=True)

def identity(info):
    return info.st_dev, info.st_ino

def write(root_fd, name, content):
    fd=os.open(name, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC, 0o600, dir_fd=root_fd)
    try:
        os.fchmod(fd, 0o600)
        used=0
        while used<len(content):
            n=os.write(fd, content[used:])
            assert n>0
            used+=n
    finally:
        os.close(fd)

def read(root_fd, name):
    before=os.stat(name,dir_fd=root_fd,follow_symlinks=False)
    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=root_fd)
    try:
        after=os.fstat(fd)
        assert stat.S_ISREG(after.st_mode) and after.st_nlink==1 and identity(before)==identity(after)
        data=os.read(fd,128)
        assert os.read(fd,1)==b''
        return data
    finally:
        os.close(fd)

def nofollow_reject(root_fd, name, flags):
    try:
        fd=os.open(name,flags|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=root_fd)
    except OSError as error:
        assert error.errno in (errno.ELOOP,errno.ENOTDIR)
        return
    os.close(fd)
    raise AssertionError('NOFOLLOW_NOT_ENFORCED')

def main():
    required=('O_DIRECTORY','O_NOFOLLOW','O_NONBLOCK','O_CLOEXEC')
    if os.name!='posix' or not all(hasattr(os,x) for x in required):
        print('PLATFORM_SAFE_OPEN_DISABLED',flush=True)
        return 2
    with tempfile.TemporaryDirectory(prefix='s323-platform-',dir='/private/tmp') as temp:
        root=Path(temp)
        os.chmod(root,0o700)
        root_fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            assert stat.S_IMODE(os.fstat(root_fd).st_mode)==0o700
            write(root_fd,'regular',b'SYNTHETIC-A')
            assert stat.S_IMODE(os.stat('regular',dir_fd=root_fd,follow_symlinks=False).st_mode)==0o600
            record('P01_PRIVATE_MODES')
            assert read(root_fd,'regular')==b'SYNTHETIC-A'
            record('P02_DIRFD_REGULAR_IDENTITY')
            os.symlink('regular','file-link',dir_fd=root_fd)
            assert stat.S_ISLNK(os.stat('file-link',dir_fd=root_fd,follow_symlinks=False).st_mode)
            nofollow_reject(root_fd,'file-link',os.O_RDONLY)
            record('P03_FILE_SYMLINK_NOFOLLOW')
            os.mkdir('actual-dir',mode=0o700,dir_fd=root_fd)
            os.symlink('actual-dir','dir-link',dir_fd=root_fd)
            nofollow_reject(root_fd,'dir-link',os.O_RDONLY|os.O_DIRECTORY)
            record('P04_DIRECTORY_SYMLINK_NOFOLLOW')
            os.mkfifo('fifo',mode=0o600,dir_fd=root_fd)
            assert stat.S_ISFIFO(os.stat('fifo',dir_fd=root_fd,follow_symlinks=False).st_mode)
            fd=os.open('fifo',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=root_fd)
            try:
                assert not stat.S_ISREG(os.fstat(fd).st_mode)
            finally:
                os.close(fd)
            record('P05_FIFO_NONBLOCK_POSTCHECK')
            os.link('regular','hard',src_dir_fd=root_fd,dst_dir_fd=root_fd,follow_symlinks=False)
            assert os.stat('regular',dir_fd=root_fd,follow_symlinks=False).st_nlink==2
            os.unlink('hard',dir_fd=root_fd)
            assert os.stat('regular',dir_fd=root_fd,follow_symlinks=False).st_nlink==1
            record('P06_HARDLINK_DETECTION')
            os.mkdir('enumerate',mode=0o700,dir_fd=root_fd)
            enum_fd=os.open('enumerate',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=root_fd)
            try:
                for i in range(20): write(enum_fd,str(i),b'X')
                consumed=0
                with os.scandir(enum_fd) as iterator:
                    for entry in iterator:
                        consumed+=1
                        if consumed==3:break
                assert consumed==3
                assert stat.S_ISDIR(os.fstat(enum_fd).st_mode)
            finally:
                os.close(enum_fd)
            record('P07_SCANDIR_BOUNDED_CONSUMPTION')
            fd=os.open('regular',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=root_fd)
            try:
                original=os.fstat(fd)
                os.rename('regular','regular-old',src_dir_fd=root_fd,dst_dir_fd=root_fd)
                write(root_fd,'regular',b'SYNTHETIC-B')
                assert identity(original)!=identity(os.stat('regular',dir_fd=root_fd,follow_symlinks=False))
                assert os.read(fd,128)==b'SYNTHETIC-A'
            finally:
                os.close(fd)
            record('P08_PATH_REPLACEMENT_DETECTED')
            if sys.platform!='darwin':
                print('PLATFORM_NOREPLACE_PUBLICATION_DISABLED',flush=True)
                return 2
            libc=ctypes.CDLL(None,use_errno=True)
            try:
                rename=libc.renameatx_np
            except AttributeError:
                print('PLATFORM_NOREPLACE_PUBLICATION_DISABLED',flush=True)
                return 2
            rename.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
            rename.restype=ctypes.c_int
            def exclusive(source,target):
                ctypes.set_errno(0)
                status=rename(root_fd,source.encode('ascii'),root_fd,target.encode('ascii'),4)
                return status,ctypes.get_errno()
            write(root_fd,'file-stage',b'SYNTHETIC-COMPLETE')
            assert exclusive('file-stage','file-final')[0]==0
            assert read(root_fd,'file-final')==b'SYNTHETIC-COMPLETE'
            write(root_fd,'file-stage-two',b'SYNTHETIC-OTHER')
            assert exclusive('file-stage-two','file-final')==(-1,errno.EEXIST)
            assert read(root_fd,'file-final')==b'SYNTHETIC-COMPLETE'
            assert read(root_fd,'file-stage-two')==b'SYNTHETIC-OTHER'
            record('P09_FILE_NOREPLACE_SINGLE_LINK')
            os.mkdir('dir-stage',mode=0o700,dir_fd=root_fd)
            fd=os.open('dir-stage',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=root_fd)
            try: write(fd,'complete',b'SYNTHETIC-COMPLETE')
            finally:os.close(fd)
            stage_identity=identity(os.stat('dir-stage',dir_fd=root_fd,follow_symlinks=False))
            assert exclusive('dir-stage','dir-final')[0]==0
            assert stage_identity==identity(os.stat('dir-final',dir_fd=root_fd,follow_symlinks=False))
            fd=os.open('dir-final',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=root_fd)
            try:assert read(fd,'complete')==b'SYNTHETIC-COMPLETE'
            finally:os.close(fd)
            os.mkdir('dir-stage-two',mode=0o700,dir_fd=root_fd)
            os.mkdir('dir-existing-empty',mode=0o700,dir_fd=root_fd)
            existing=identity(os.stat('dir-existing-empty',dir_fd=root_fd,follow_symlinks=False))
            remaining=identity(os.stat('dir-stage-two',dir_fd=root_fd,follow_symlinks=False))
            assert exclusive('dir-stage-two','dir-existing-empty')==(-1,errno.EEXIST)
            assert existing==identity(os.stat('dir-existing-empty',dir_fd=root_fd,follow_symlinks=False))
            assert remaining==identity(os.stat('dir-stage-two',dir_fd=root_fd,follow_symlinks=False))
            target_identity=identity(os.stat('dir-final',dir_fd=root_fd,follow_symlinks=False))
            assert exclusive('dir-stage-two','dir-final')==(-1,errno.EEXIST)
            assert target_identity==identity(os.stat('dir-final',dir_fd=root_fd,follow_symlinks=False))
            assert remaining==identity(os.stat('dir-stage-two',dir_fd=root_fd,follow_symlinks=False))
            fd=os.open('dir-final',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=root_fd)
            try:assert read(fd,'complete')==b'SYNTHETIC-COMPLETE'
            finally:os.close(fd)
            record('P10_DIRECTORY_NOREPLACE_EMPTY_AND_NONEMPTY')
            def race(prefix,directory):
                for suffix,content in [('a',b'SYNTHETIC-A'),('b',b'SYNTHETIC-B')]:
                    name=prefix+'-'+suffix
                    if directory:
                        os.mkdir(name,mode=0o700,dir_fd=root_fd)
                        fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=root_fd)
                        try:write(fd,'complete',content)
                        finally:os.close(fd)
                    else:write(root_fd,name,content)
                barrier=threading.Barrier(2)
                results=[]
                def worker(suffix):
                    barrier.wait(timeout=5)
                    results.append(exclusive(prefix+'-'+suffix,prefix+'-final'))
                threads=[threading.Thread(target=worker,args=(suffix,)) for suffix in ('a','b')]
                for thread in threads:thread.start()
                for thread in threads:thread.join(timeout=5)
                assert all(not t.is_alive() for t in threads)
                assert len(results)==2 and sum(code==0 for code,error in results)==1
                assert sum((code,error)==(-1,errno.EEXIST) for code,error in results)==1
                if directory:
                    fd=os.open(prefix+'-final',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=root_fd)
                    try:value=read(fd,'complete')
                    finally:os.close(fd)
                else:value=read(root_fd,prefix+'-final')
                assert value in (b'SYNTHETIC-A',b'SYNTHETIC-B')
            race('race-file',False)
            record('P11_FILE_CONCURRENT_NOREPLACE')
            race('race-dir',True)
            record('P12_DIRECTORY_CONCURRENT_NOREPLACE')
        finally:
            os.close(root_fd)
    assert not root.exists()
    record('P13_OWN_TEMP_ROOT_CLEANED')
    print('SUMMARY capability_checks='+str(len(OUTCOMES))+' business_tests=0',flush=True)
    return 0

if __name__=='__main__':
    try: status=main()
    except Exception as error:
        print('PROBE_FAILURE '+type(error).__name__,flush=True)
        status=1
    raise SystemExit(status)
