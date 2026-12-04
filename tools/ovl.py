"""GAME1 압축 오버레이: u32 해제크기, [u16 flag(하위8비트)] 1=리터럴 hw, 0=참조(dist<<5|len-2, hw단위)"""
import struct
def dec(d,lb=5):
    n=struct.unpack_from('<I',d)[0];p=4;PRE=4096*2;out=bytearray(PRE)
    while len(out)-PRE<n:
        f=d[p]|d[p+1]<<8;p+=2
        for b in range(8):
            if len(out)-PRE>=n: break
            if f>>b&1: out+=d[p:p+2];p+=2
            else:
                r=d[p]|d[p+1]<<8;p+=2
                L=(r&((1<<lb)-1))+2;D=(r>>lb)*2
                for _ in range(L*2): out.append(out[-D] if D else 0)
    return bytes(out[PRE:PRE+n]),p
if __name__=='__main__':
    ram=open('work/ram.bin','rb').read()
    for n in('KOK','KAZ','BTL','MENU'):
        d=open('work/ext/GAME1/%s.BIN'%n,'rb').read()
        o,p=dec(d);open('work/%s.dec'%n,'wb').write(o)
        print(n,hex(len(o)),'used',hex(p),'of',hex(len(d)))
        if n=='KOK': 
            r=ram[0xa1f50:0xa1f50+len(o)];print('match',sum(a==b for a,b in zip(o,r))/len(o), next(i for i in range(len(o)) if o[i]!=r[i]))

def enc(data,prefix_zero=True):
    """최적 파싱(토큰 수 최소). hw 단위, dist 1..2047, len 2..33"""
    import numpy as np
    n=struct.unpack('<%dH'%(len(data)//2),data) if len(data)%2==0 else struct.unpack('<%dH'%((len(data)+1)//2),data+b'\0')
    N=len(n);head={};prev=[-1]*N
    best=[(0,0)]*N
    for i in range(N-1):
        k=(n[i]<<16)|n[i+1]
        j=head.get(k,-1);bl=0;bd=0;tries=0;mx=min(33,N-i)
        while j>=0 and i-j<=2047 and tries<400:
            if bl==0 or n[j+bl if j+bl<N else j]==n[i+bl if i+bl<N else i]:
                l=2
                while l<mx and n[j+l]==n[i+l]: l+=1
                if l>bl:
                    bl=l;bd=i-j
                    if l==mx: break
            j=prev[j];tries+=1
        best[i]=(bl,bd)
        prev[i]=head.get(k,-1);head[k]=i
    INF=1<<60;c=[0]*(N+1);ch=[1]*N
    # 토큰 동일비용 → 가장 먼 도달이 항상 최적은 아님; DP
    for i in range(N-1,-1,-1):
        b=c[i+1];t=1
        L=best[i][0]
        for l in range(2,L+1):
            if c[i+l]<b: b=c[i+l];t=l
        c[i]=b+1;ch[i]=t
    out=bytearray(struct.pack('<I',len(data)));i=0
    while i<N:
        f=0;body=bytearray()
        for b in range(8):
            if i>=N: f|=0; break
            if ch[i]==1: f|=1<<b; body+=struct.pack('<H',n[i]);i+=1
            else: body+=struct.pack('<H',best[i][1]<<5|ch[i]-2);i+=ch[i]
        out+=struct.pack('<H',f)+body
    return bytes(out)
