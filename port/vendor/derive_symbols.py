#!/usr/bin/env python3
"""Recover kallsyms from a raw arm64 Image without requiring BTF."""
import sys
import struct
from pathlib import Path
from collections import defaultdict

IMAGE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("Image")
data = IMAGE.read_bytes()
assert data[0x38:0x3c] == b"ARM\x64"
image_size = struct.unpack_from("<Q", data, 0x10)[0]

# kallsyms
A=8; TOKENS=256; MAXT=256; WINDOW=4*1024*1024; TAIL=0x40000
TYPES=set(b'aAbBcCdDeEfFgGiInNpPrRsStTuUvVwW?-'); REQ={'_text','_end','load_module'}
def up(x):return(x+A-1)&~(A-1)
def u16(o):return struct.unpack_from('<H',data,o)[0]
def u32(o):return struct.unpack_from('<I',data,o)[0]
def i32(o):return struct.unpack_from('<i',data,o)[0]
def u64(o):return struct.unpack_from('<Q',data,o)[0]
def token_at(start,digit):
    if start%A:return None
    toks=[];offs=[];starts=[];p=start
    for _ in range(TOKENS):
        starts.append(p);e=data.find(b'\0',p,min(len(data),p+MAXT+1))
        if e<0 or e==p:return None
        if any(not 0x20<=c<=0x7e for c in data[p:e]):return None
        offs.append(p-start);toks.append(data[p:e]);p=e+1
    if starts[48]!=digit:return None
    for c in b'0123456789_abcdefghijklmnopqrstuvwxyzT':
        if toks[c]!=bytes([c]):return None
    ix=up(p)
    if any(data[p:ix]) or ix+512>len(data):return None
    for i,v in enumerate(offs):
        if u16(ix+2*i)!=v:return None
    return toks,start,ix
needle=b''.join(bytes([x,0]) for x in range(48,58));tables=[];pos=0
while True:
    d=data.find(needle,pos)
    if d<0:break
    p=up(max(0,d-48*(MAXT+1)))
    while p<=d:
        r=token_at(p,d)
        if r:tables.append(r)
        p+=A
    pos=d+1
print('TOKEN TABLES',[(hex(t[1]),hex(t[2])) for t in tables])

def markers(start,limit):
    if start%A or start+8>limit:return []
    a,b=u32(start),u32(start+4)
    if a or not 0x200<=b<=0x40000:return []
    out=[a,b];p=start+8
    while len(out)<4096 and p+4<=limit:
        v=u32(p);d=v-out[-1]
        if not 0x200<=d<=0x40000:break
        out.append(v);p+=4
    return out if len(out)>=8 else []

def spans(names,count,marks,mo,uleb):
    if not count or len(marks)!=(count+255)//256:return None
    out=[];p=names
    for i in range(count):
        if i%256==0 and p-names!=marks[i//256]:return None
        if p>=len(data):return None
        ln=data[p];p+=1
        if uleb and ln&128:
            if p>=len(data):return None
            hi=data[p];p+=1
            if hi&128:return None
            ln=(ln&127)|(hi<<7)
        if not ln or ln>0x3fff or p+ln>len(data):return None
        out.append((p,ln));p+=ln
    if up(p)!=mo or any(data[p:mo]):return None
    return out

def names_decode(sp,toks):
    out=[];ns=set()
    for p,l in sp:
        x=b''.join(toks[i] for i in data[p:p+l])
        if not x or x[0] not in TYPES or not x[1:] or any(not 0x21<=c<=0x7e for c in x[1:]):return None
        n=x[1:].decode('ascii');out.append((x[0],n));ns.add(n)
    return out if REQ<=ns else None
name_tables=[]
for toks,tab,ix in tables:
    lo=up(max(0,tab-WINDOW));mc=[];p=lo
    while p+8<=tab:
        m=markers(p,tab)
        if m:mc.append((p,m))
        p+=A
    print('MARKERS',[(hex(p),len(m),hex(m[-1])) for p,m in mc])
    for mo,m in mc:
        mn=(len(m)-1)*256+1;mx=len(m)*256;approx=mo-m[-1];lo=max(0,approx-TAIL);n=(approx//A)*A
        while n>=lo:
            cnt=u32(n)
            if mn<=cnt<=mx and data[n+4:n+8]==b'\0'*4:
                seen=set()
                for uleb in (True,False):
                    sp=spans(n+8,cnt,m,mo,uleb)
                    if not sp:continue
                    key=tuple(sp)
                    if key in seen:continue
                    seen.add(key)
                    dec=names_decode(sp,toks)
                    if dec:name_tables.append((n,n+8,mo,dec))
            if n<lo+A:break
            n-=A
print('NAME TABLES',[(hex(n),len(d),hex(m)) for n,_,m,d in name_tables])

def decode_addr(num,names,tab,ix):
    cnt=len(names);oldbase=num-A;oldoff=oldbase-up(cnt*4);newoff=up(ix+512);newbase=up(newoff+cnt*4)
    for layout,off,base in [('pre-6.4',oldoff,oldbase),('6.4+',newoff,newbase)]:
        if off<0 or base+8>len(data) or off+cnt*4>base or any(data[off+cnt*4:base]):continue
        rel=u64(base)
        if rel>>48!=0xffff or rel%4096:continue
        raw=[i32(off+4*j) for j in range(cnt)];neg=sum(x<0 for x in raw)
        if neg*2>=cnt:aa=[rel-1-x if x<0 else x for x in raw]
        else:aa=[rel+(x&0xffffffff) for x in raw]
        if any(aa[i]>aa[i+1] for i in range(cnt-1)):continue
        es=list(zip(aa,[x[0] for x in names],[x[1] for x in names]));one=lambda n:[a for a,k,x in es if x==n]
        if len(one('_text'))!=1 or len(one('_end'))!=1 or one('_text')[0]!=rel or one('_end')[0]-rel!=image_size:continue
        yield layout,es
cands=[]
for num,names,mo,dec in name_tables:
    for tab,ix in [(t[1],t[2]) for t in tables]:
        cands.extend(decode_addr(num,dec,tab,ix))
print('KALLSYMS CANDIDATES',[(x[0],len(x[1])) for x in cands])
if not cands:raise SystemExit('no kallsyms')
if len(cands)>1:
    # Prefer pre-6.4 candidate with exact BTF length from embedded blob strings.
    for c in cands:
        one=lambda n:[a for a,k,x in c[1] if x==n]
        if c[0]=='pre-6.4' and len(one('__start_BTF'))==1: cands=[c];break
layout,entries=cands[0]
sy=defaultdict(list)
for a,k,n in entries:sy[n].append(a)
print('SELECTED',layout,len(entries))
for n in ['_text','_end','do_timer_create','copy_process','selinux_state','panic_on_warn','root_user','init_user_ns','init_ucounts','init_groups','__tracepoint_sys_exit','__start_BTF','__stop_BTF']:
    print('SYM',n,[hex(x) for x in sy.get(n,[])])
Path(r'kallsyms.txt').write_text('\n'.join(f'{a:016x} {chr(k)} {n}' for a,k,n in entries)+'\n')
