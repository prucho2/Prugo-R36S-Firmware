#!/usr/bin/env python3
"""Generate a local 34 MiB test prefix from the verified user-owned dump.
Never opens a physical disk. Preserves the stock boot chain and kernel.
The output is a diagnostic prefix, not a goodluckOS installation image.
"""
import argparse, hashlib, struct, zlib
from pathlib import Path

FACTORY_HASH='58090a956adba5575155e92a2ee92b37f4f3c8177f156a8d5340b39b63a4fcb5'
BOOT=50688*512
END=67072*512
SIZE=34*1024*1024

def cpio(init):
    entries=[('dev',0o40755,b'',0,0),('proc',0o40555,b'',0,0),('sys',0o40555,b'',0,0),('dev/console',0o20600,b'',5,1),('dev/null',0o20666,b'',1,3),('dev/fb0',0o20600,b'',29,0),('init',0o100755,init,0,0),('TRAILER!!!',0,b'',0,0)]
    out=bytearray()
    for i,(name,mode,data,major,minor) in enumerate(entries,1):
        n=name.encode()+b'\0'
        fields=(i,mode,0,0,2 if mode&0o170000==0o040000 else 1,0,len(data),0,0,major,minor,len(n),0)
        out+=b'070701'+''.join(f'{v:08x}' for v in fields).encode()+n
        out+=bytes((-len(out))%4);out+=data;out+=bytes((-len(out))%4)
    out+=bytes((-len(out))%512)
    return bytes(out)

def uimage(data):
    h=struct.pack('>7I4B32s',0x27051956,0,0,len(data),0,0,zlib.crc32(data),5,2,3,0,b'Prugo read-only diagnostic')
    return h[:4]+struct.pack('>I',zlib.crc32(h))+h[8:]+data

def check_uimage(data,typ):
    h=data[:64];f=struct.unpack('>7I4B32s',h)
    if f[0]!=0x27051956 or f[7:11]!=(5,2,typ,0) or f[3]!=len(data)-64 or zlib.crc32(h[:4]+bytes(4)+h[8:])!=f[1] or zlib.crc32(data[64:])!=f[6]:
        raise ValueError('invalid legacy uImage')
    return data[64:]

class FAT12:
    def __init__(self,raw):
        self.raw=raw
        b=raw[BOOT:END]
        bps,spc,res,nf,nroot,total,media,spf=struct.unpack_from('<HBHBHHBH',b,11)
        if (bps,spc,res,nf,nroot,total,media,spf)!=(512,8,1,2,512,16384,248,8):
            raise ValueError('unexpected boot FAT geometry')
        self.fat0=BOOT+res*bps;self.fatsize=spf*bps;self.root=self.fat0+nf*self.fatsize;self.data=self.root+nroot*32;self.cluster=spc*bps;self.ncluster=(END-self.data)//self.cluster
        if raw[self.fat0:self.fat0+self.fatsize]!=raw[self.fat0+self.fatsize:self.fat0+2*self.fatsize]:raise ValueError('FAT copies differ')
    def entry(self,name):
        for p in range(self.root,self.data,32):
            e=self.raw[p:p+32]
            if e[0]==0:break
            if e[:11]==name and not e[11]&0x18:return p,*struct.unpack_from('<HI',e,26)
        raise ValueError(f'file not found: {name!r}')
    def next(self,c):
        p=self.fat0+c+c//2;v=struct.unpack_from('<H',self.raw,p)[0]
        return v>>4 if c&1 else v&0xfff
    def setnext(self,c,v):
        for base in (self.fat0,self.fat0+self.fatsize):
            p=base+c+c//2;old=struct.unpack_from('<H',self.raw,p)[0]
            new=(old&15)|(v<<4) if c&1 else (old&0xf000)|v
            struct.pack_into('<H',self.raw,p,new)
    def chain(self,c):
        out=[];seen=set()
        while c<0xff8:
            if c<2 or c>=self.ncluster+2 or c in seen:raise ValueError('invalid FAT chain')
            out.append(c);seen.add(c);c=self.next(c)
        return out
    def pos(self,c):return self.data+(c-2)*self.cluster
    def read(self,name):
        _,c,n=self.entry(name);chain=self.chain(c)
        if (n+self.cluster-1)//self.cluster!=len(chain):raise ValueError('size and chain differ')
        return b''.join(self.raw[self.pos(c):self.pos(c)+self.cluster] for c in chain)[:n]
    def replace(self,name,data):
        p,c,n=self.entry(name);chain=self.chain(c);needed=(len(data)+self.cluster-1)//self.cluster
        if not 0<needed<=len(chain):raise ValueError('replacement will not fit')
        for i,c in enumerate(chain):
            q=self.pos(c);chunk=data[i*self.cluster:(i+1)*self.cluster]
            self.raw[q:q+self.cluster]=chunk.ljust(self.cluster,b'\0')
            if i==needed-1:self.setnext(c,0xfff)
            elif i>=needed:self.setnext(c,0)
        struct.pack_into('<I',self.raw,p+28,len(data))

def build(factory,init):
    if len(factory)!=SIZE or hashlib.sha256(factory).hexdigest()!=FACTORY_HASH:raise ValueError('not the verified original 34 MiB dump')
    if len(init)<52 or init[:6]!=b'\x7fELF\x01\x01' or struct.unpack_from('<HH',init,16)!=(2,40):raise ValueError('init must be a 32-bit little-endian ARM executable')
    if len(init)>1024*1024:raise ValueError('init too large')
    raw=bytearray(factory);fat=FAT12(raw);kernel=fat.read(b'UIMAGE     ');check_uimage(kernel,2);check_uimage(fat.read(b'UINITRD    '),3)
    fat.replace(b'UINITRD    ',uimage(cpio(init)))
    verify=FAT12(raw)
    if verify.read(b'UIMAGE     ')!=kernel or check_uimage(verify.read(b'UINITRD    '),3)!=cpio(init):raise ValueError('verification failed')
    if raw[:BOOT]!=factory[:BOOT] or raw[END:]!=factory[END:]:raise ValueError('unexpected modifications outside boot FAT')
    return bytes(raw)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('factory',type=Path);p.add_argument('init',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    if a.output.resolve() in (a.factory.resolve(),a.init.resolve()):raise ValueError('output must be a separate file')
    image=build(a.factory.read_bytes(),a.init.read_bytes())
    with a.output.open('xb') as f:f.write(image)
    print(f'{a.output}: {len(image)} bytes; SHA256 {hashlib.sha256(image).hexdigest()}')
if __name__=='__main__':main()
