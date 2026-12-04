"""모든 필드 대사를 실제 대사창에 띄워 쪽마다 저장. python saytest.py 나눔수 번호 (PORT=...)  시작 상태 work/room.st"""
import sys,os,struct,pickle,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from play import *
import iso,events
from ctxt import table
D=iso.Disc('Chrono Trigger (Korean).bin')
RL=next(l for n,l,z,_,_ in D.walk() if n=='/ROM.BIN')
chunk=lambda c:b''.join(D.read(RL+c*32+i) for i in range(32))
CODE='''
import zlib
def g(a,n=1): return mem_read(a,n)
def say(a):
    own=g(0x8002e16d)[0]
    mem_write(0x8002e12b,bytes([a&255,a>>8,0x15]));mem_write(0x80010a00+own,bytes([1]))
    for x in(0x8002e132,0x8002e12e,0x8002e12a,0x8002e130): mem_write(x,bytes(1))
    mem_write(0x8002e129,bytes([1]))
def one(a):
    say(a);pages=[];last=None;st=0;n=0;seen=None
    while n<2400:
        step(1);n+=1
        if n>3 and g(0x8002e129)[0]==0: break
        d,w,h,p=frame["data"],frame["w"],frame["h"],frame["pitch"]
        bp=PB
        r=b"".join(d[y*p+12*bp:y*p+268*bp] for y in range(136,232))
        c=r[:(88*256)*bp]
        if c==last: st+=1
        else: st=0;last=c
        if st==8 and r!=seen: seen=r;pages.append(r)
        if st>=12:
            held.add(BTN["a"]);step(3);held.discard(BTN["a"]);step(3);n+=6;st=0
    step(20)
    return n,[zlib.compress(x,1) for x in pages]
'''
if __name__=='__main__':
    N,K=int(sys.argv[1]),int(sys.argv[2]);out={}
    L=[]
    for a,n,c in events.EV:
        s={}
        ch=chunk(c)
        for i in range(n):
            p=struct.unpack_from('<H',ch,(a&0xffff)+2*i)[0]
            if ch[p] and p not in s: s[p]=i;L.append((c,a,i))
    L=L[K::N][:int(sys.argv[3]) if len(sys.argv)>3 else None];cur=None;print(len(L))
    PB=4
    import zlib,base64
    load('room');e.run(30);t0=time.time()
    for k,(c,a,i) in enumerate(L):
        if c!=cur:
            b=chunk(c);cur=c
            for x in range(0,65536,4096): w(0x80150000+x,b[x:x+4096].hex())
        r=e.ev(CODE.replace('PB',str(PB))+'''
import base64
n,pg=one(%d)
result=[n,[base64.b64encode(x).decode() for x in pg]]
'''%((a&0xffff)+2*i))
        out[a,i]=(r[0],[base64.b64decode(x) for x in r[1]])
        if r[0]>=2400: load('room');e.run(30);cur=None
        if k%100==99 or k==len(L)-1: pickle.dump(out,open('work/say%d.pkl'%K,'wb'));print(k+1,len(L),int(time.time()-t0),flush=True)
