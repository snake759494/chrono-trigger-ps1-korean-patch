"""대사 뱅크(64KB 청크) 생성: ROM.BIN 청크 7~10"""
import struct,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import codec
from ctxt import rom,table,decode
EV=[(0x18f000,81,10),(0x1ed000,78,10),(0x1ee700,39,10),(0x1eee00,145,10),(0x36ac10,3,9),(0x36ad10,187,9),(0x370000,900,7),(0x377000,1203,0x37),(0x385000,768,8),(0x38f000,106,8),(0x39b000,529,9),(0x3cbc00,542,10)]
def build():
    ch={k:bytearray(65536) for k in(7,8,9,10,0x37)};TAIL=0xf2c8;ch[0x37][TAIL:]=rom[0x370000+TAIL:0x380000];used={k:[] for k in ch}
    for a,n,c in EV: used[c].append((a&0xffff,(a&0xffff)+2*n))
    strs={k:[] for k in ch}
    for a,n,c in EV:
        ptrs=table(a,n);key={}
        for i,p in enumerate(ptrs): key.setdefault(p,'%06X:%d'%(a,i))
        for i,p in enumerate(ptrs):
            t=codec.TR.get(key[p])
            if t is None:
                # 다른 표가 같은 주소를 가리키는 경우/빈 문자열
                t='';assert not decode(p)[0] or True
                if decode(p)[0]: t=ALT.get(p,'')
                if decode(p)[0] and not t: print('번역없음',key[p],decode(p)[0][:40])
            else: ALT[p]=t
            b=codec.enc(t)
            if not t.endswith('{0300}'): b+=b'\0'
            strs[c].append((a+2*i,b))
    for c in ch:
        free=[];p=0
        for s,e in sorted(used[c]): free.append([p,s]);p=e
        free.append([p,TAIL if c==0x37 else 65535]);free=[f for f in free if f[1]>f[0]]
        seen={};tot=0
        for at,b in sorted(strs[c],key=lambda x:-len(x[1])):
            if b not in seen:
                f=next((f for f in free if f[1]-f[0]>=len(b)),None)
                assert f,('chunk full',c)
                seen[b]=f[0];ch[c][f[0]:f[0]+len(b)]=b;f[0]+=len(b);tot+=len(b)
            struct.pack_into('<H',ch[c],at&0xffff,seen[b])
        print('청크',c,'문자열',tot,'남음',sum(f[1]-f[0] for f in free))
    return ch
ALT={}
if __name__=='__main__': build()
