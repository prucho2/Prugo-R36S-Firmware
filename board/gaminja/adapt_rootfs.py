#!/usr/bin/env python3
"""Produce a Gaminja-only staging tar from a Buildroot rootfs tar.
Never extracts archive contents or touches a block device. No boot authorization.
"""
import argparse
import copy
import hashlib
import io
import json
import tarfile
from pathlib import Path, PurePosixPath

POLICY=Path(__file__).with_name('board-policy.json')
PREFIX='usr/share/prugo/disabled-board/'
MARKER='usr/share/prugo/board-policy.json'

def canonical(name):
    p=PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts:
        raise ValueError('unsafe archive name: '+name)
    return str(p)

def adapt(source,output,policy):
    if Path(source).resolve()==Path(output).resolve():
        raise ValueError('input and output must differ')
    targets=set(policy['staging']['quarantine_files'])
    targets.update('etc/init.d/'+p for p in policy['staging']['quarantine_init'])
    accounts=set(policy['staging']['lock_default_accounts'])
    with tarfile.open(source,'r:*') as src:
        members=src.getmembers()
        names={canonical(m.name) for m in members}
        if MARKER in names or any(n.startswith(PREFIX) for n in names):
            raise ValueError('archive already adapted')
        for required in ('etc/shadow','etc/fstab','etc/inittab'):
            if required not in names:
                raise ValueError('missing '+required)
        moves={n:PREFIX+n for n in targets if n in names}
        # Preserve tar metadata; refuse unusual file kinds for rewritten control files.
        control={'etc/shadow','etc/fstab','etc/inittab','etc/os-release'}
        report={'quarantined':sorted(moves),'locked_accounts':sorted(accounts),'flashable':False}
        with tarfile.open(output,'x',format=tarfile.PAX_FORMAT) as dst:
            directories=set()
            def add_dir(name):
                if name in names or name in directories or name=='.':
                    return
                add_dir(str(PurePosixPath(name).parent))
                d=tarfile.TarInfo(name)
                d.type=tarfile.DIRTYPE
                d.mode=0o755
                dst.addfile(d)
                directories.add(name)
            def add_bytes(m,data):
                m.size=len(data)
                m.pax_headers={k:v for k,v in m.pax_headers.items() if k not in ('size','path','linkpath')}
                dst.addfile(m,io.BytesIO(data))
            for original in members:
                n=canonical(original.name)
                m=copy.copy(original)
                m.pax_headers=dict(original.pax_headers)
                if n in moves:
                    if not m.isfile():
                        raise ValueError('unexpected quarantined file type: '+n)
                    m.name=moves[n]
                    m.mode &= ~0o111
                    m.pax_headers.pop('path',None)
                    add_dir(str(PurePosixPath(m.name).parent))
                if m.islnk() and canonical(m.linkname) in moves:
                    raise ValueError('hardlink into quarantined path: '+m.linkname)
                if n in control:
                    if not m.isfile():
                        raise ValueError('unexpected control file type: '+n)
                    data=src.extractfile(original).read().decode('utf-8')
                    if n=='etc/shadow':
                        lines=[]
                        found=set()
                        for line in data.splitlines():
                            fields=line.split(':')
                            if fields[0] in accounts:
                                if len(fields)<2: raise ValueError('malformed shadow')
                                fields[1]='!'
                                found.add(fields[0])
                            lines.append(':'.join(fields))
                        if found!=accounts:
                            raise ValueError('missing expected default account')
                        data='\n'.join(lines)+'\n'
                    elif n=='etc/fstab':
                        data='\n'.join(l for l in data.splitlines() if not l.lstrip().startswith('/dev/mmcblk'))+'\n'
                    elif n=='etc/inittab':
                        data='\n'.join(l for l in data.splitlines() if not l.startswith('ttyGS0::'))+'\n'
                    elif n=='etc/os-release':
                        data='NAME="Prugo R36S (goodluckOS base)"\nID=prugo-r36s\nPRETTY_NAME="Prugo R36S Gaminja staging"\n'
                    add_bytes(m,data.encode())
                else:
                    dst.addfile(m,src.extractfile(original) if original.isfile() else None)
            add_dir(str(PurePosixPath(MARKER).parent))
            marker=tarfile.TarInfo(MARKER)
            marker.mode=0o644
            add_bytes(marker,(json.dumps(policy,indent=2)+'\n').encode())
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    report=adapt(a.source,a.output,json.loads(POLICY.read_text()))
    print(json.dumps(report,indent=2))
    with a.output.open('rb') as f:
        print('SHA256',hashlib.file_digest(f,'sha256').hexdigest())
if __name__=='__main__': main()
