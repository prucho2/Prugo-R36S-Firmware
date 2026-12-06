#!/usr/bin/env python3
"""Assemble TEST01 on a regular local file, with the owner's boot prefix.
Never opens physical storage. Never uploads the original vendor boot chain.
Requires completed TEST01 kernel and filesystem artifacts, not service images.
"""
import argparse
import hashlib
import os
import re
import stat
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'diagnostic'))
from repack_boot import repack
from build_boot_diag import FAT12, END, BOOT, FACTORY_HASH, check_uimage

ROOT_OFFSET=5309952*512
ROOT_SIZE=2097152*512
HOME_OFFSET=7407104*512
HOME_SIZE=5242880*512
IMAGE_SIZE=30719967*512

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def verify_manifest(folder, names):
    entries={}
    for line in (folder/'SHA256SUMS').read_text().splitlines():
        m=re.fullmatch(r'([0-9a-f]{64}) [ *]([A-Za-z0-9_.-]+)',line)
        if not m or m[2] in entries:
            raise ValueError('bad checksum manifest')
        entries[m[2]]=m[1]
    for name in names:
        p=folder/name
        if not p.is_file() or name not in entries or digest(p)!=entries[name]:
            raise ValueError('checksum mismatch: '+name)

def verify_ext(p,size,label):
    if p.stat().st_size!=size:
        raise ValueError('wrong filesystem extent: '+str(p))
    with p.open('rb') as f:
        f.seek(1024)
        b=f.read(1024)
    if b[56:58]!=b'\x53\xef' or b[120:136].rstrip(b'\0')!=label:
        raise ValueError('wrong filesystem label or type: '+str(p))

def copy_sparse(out,src,offset):
    out.seek(offset)
    with src.open('rb') as f:
        while True:
            data=f.read(1024*1024)
            if not data: break
            if data.count(0)==len(data):
                out.seek(len(data),os.SEEK_CUR)
            else:
                out.write(data)

def range_hash(path, offset, size):
    h=hashlib.sha256()
    with path.open('rb') as f:
        f.seek(offset)
        while size:
            data=f.read(min(size,1024*1024))
            if not data: raise ValueError('truncated image')
            size-=len(data)
            h.update(data)
    return h.hexdigest()

def assemble(prefix_path,kernel_dir,fs_dir,output):
    if not prefix_path.is_file() or not stat.S_ISREG(prefix_path.stat().st_mode):
        raise ValueError('expected regular prefix file')
    prefix=prefix_path.read_bytes()
    if hashlib.sha256(prefix).hexdigest()!=FACTORY_HASH:
        raise ValueError('not the owner-verified Gaminja factory prefix')
    verify_manifest(kernel_dir,['uImage','uInitrd','board.dtb','zImage','kernel-config.txt','init'])
    verify_manifest(fs_dir,['rootfs.ext4','home.ext4'])
    # Verify this is the intended final target, not the earlier service image.
    dt=kernel_dir.joinpath('board.dtb').read_bytes()
    if b'Prugo Gaminja TEST01\0' not in dt or b'prugo,gaminja-py32-gamepad\0' not in dt:
        raise ValueError('wrong target board DTB')
    cfg=kernel_dir.joinpath('kernel-config.txt').read_text()
    for opt in ('DRM_LIMA','DRM_SUN6I_MIPI_DSI','MFD_AXP20X_RSB','REGULATOR_AXP20X','BLK_DEV_LOOP','USB_G_SERIAL'):
        if f'CONFIG_{opt}=y\n' not in cfg:
            raise ValueError('missing target kernel option: '+opt)
    kernel=kernel_dir.joinpath('uImage').read_bytes()
    initrd=kernel_dir.joinpath('uInitrd').read_bytes()
    check_uimage(kernel,2); check_uimage(initrd,3)
    verify_ext(fs_dir/'rootfs.ext4',ROOT_SIZE,b'PRUGO_ROOT')
    verify_ext(fs_dir/'home.ext4',HOME_SIZE,b'PRUGO_HOME')
    boot=repack(prefix,kernel,initrd)
    # Preserve all stock boot bytes through the end of the boot FAT. Do not
    # include the partial original SquashFS after END in the 34 MiB prefix.
    # Unused emusystem/GAMES extents are empty, no copyrighted ROMs.
    with output.open('xb') as f:
        f.write(boot[:END])
        copy_sparse(f,fs_dir/'rootfs.ext4',ROOT_OFFSET)
        copy_sparse(f,fs_dir/'home.ext4',HOME_OFFSET)
        f.truncate(IMAGE_SIZE)
    with output.open('rb') as f:
        first=f.read(END)
    # FAT12 expects full original prefix size; pad verification buffer only.
    fat=FAT12(first+bytes(len(prefix)-len(first)))
    if first[:BOOT]!=prefix[:BOOT] or fat.read(b'UIMAGE     ')!=kernel or fat.read(b'UINITRD    ')!=initrd:
        raise ValueError('boot readback mismatch')
    for name,off,size in [('rootfs.ext4',ROOT_OFFSET,ROOT_SIZE),('home.ext4',HOME_OFFSET,HOME_SIZE)]:
        if range_hash(output,off,size)!=digest(fs_dir/name):
            raise ValueError('filesystem readback mismatch: '+name)
    assert output.stat().st_size==IMAGE_SIZE
    print('TEST01 experimental image:',output)
    print('Bytes:',IMAGE_SIZE)
    print('SHA256:',digest(output))
    print('Offline verification only; physical operation not verified.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('factory_prefix',type=Path)
    p.add_argument('kernel_artifact_directory',type=Path)
    p.add_argument('filesystem_artifact_directory',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    assemble(a.factory_prefix,a.kernel_artifact_directory,a.filesystem_artifact_directory,a.output)
